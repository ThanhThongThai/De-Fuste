"""Durable human gate. The graph carries an opaque ticket and digest, never a draft or session."""
import secrets
from contextlib import contextmanager
from threading import Lock
from typing import TypedDict
from fastapi import HTTPException
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Command
from langsmith import tracing_context
import settings
from database import db_backend

class Review(TypedDict,total=False):
    digest:str
    action:str

def gate(s:Review):
    choice=interrupt(dict(action='review',digest=s['digest']))
    if choice not in ('approve','reject'):raise ValueError('invalid action')
    return dict(action=choice)

_builder=StateGraph(Review)
_builder.add_node('gate',gate)
_builder.add_edge(START,'gate')
_builder.add_edge('gate',END)
_ready=set()
_lock=Lock()

@contextmanager
def graph():
    with tracing_context(enabled=False):
        if db_backend.is_pg():
            from langgraph.checkpoint.postgres import PostgresSaver
            with db_backend.pool().connection() as conn:
                saver=PostgresSaver(conn)
                with _lock:
                    if settings.PRIVATE not in _ready:
                        saver.setup()
                        _ready.add(settings.PRIVATE)
                yield _builder.compile(checkpointer=saver)
        else:
            from langgraph.checkpoint.sqlite import SqliteSaver
            with SqliteSaver.from_conn_string(str(settings.PRIVATE/'approvals.sqlite3')) as saver:
                yield _builder.compile(checkpointer=saver)

def config(token):return {'configurable':{'thread_id':token}}

def begin(digest):
    token=secrets.token_hex(20)
    with graph() as g:
        g.invoke({'digest':digest},config(token))
        if not g.get_state(config(token)).next:raise RuntimeError('review not pending')
    return token

def decide(token,digest,action):
    with graph() as g:
        cfg=config(token)
        before=g.get_state(cfg)
        if before.values.get('digest')!=digest or action not in ('approve','reject'):
            raise HTTPException(409,'Phiên duyệt không khớp bản tư vấn.')
        # A retry after a failed application commit is safe only for the exact same choice.
        if not before.next:
            if before.values.get('action')==action:return
            raise HTTPException(409,'Đã kết thúc phiên duyệt này.')
        g.invoke(Command(resume=action),cfg)
        if g.get_state(cfg).values.get('action')!=action:raise RuntimeError('review interrupted')
