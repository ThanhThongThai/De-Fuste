"""De Fuste agent. A turn lives in runtime context, durable data in the application store."""
from types import SimpleNamespace
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.runtime import Runtime
from langsmith import tracing_context
from agents import critique
from chat import desk, free_chat
from intake import interview
from database import store
from intake import intake_path

class State(TypedDict,total=False):
    role:str
    step:str
    next:str

def step(fn):
    def run(state:State,runtime:Runtime[SimpleNamespace]):
        t=runtime.context
        t.path.append(fn.__name__)
        return {'step':fn.__name__,'next':fn(t) or ''}
    return run

def identify(t):
    if not t.profile:raise ValueError('Chưa có đồng ý chia sẻ dữ liệu.')
    free_chat.prepare(t)

def listen(t):free_chat.generate(t)
def record(t):free_chat.commit(t)
def verify_intake(t):
    if len(t.out['events'])!=len(t.iv['events'])+1 or t.out['events'][:-1]!=t.iv['events']:
        raise ValueError('Không đối chiếu được lịch sử trao đổi.')
    facts=t.out['facts']
    if not set(facts)<=set(interview.LABELS):raise ValueError('Dữ kiện chưa xác định.')
    interview.derive(facts)
    interview.interview_path(t.out,t.profile)
    intake_path.conclude(t.out,t.profile,t.b.text)

def online(t,fn):
    with store.LOCK:desk.check(t.u,t.b,t.nonce)
    with store.trace_calls() as log:
        try:return fn()
        finally:t.calls.extend(log)
def plan(t):
    t.p=online(t,lambda:desk.plan(t.b.id,t.st,t.b.question,t.last))
def execute(t):
    desk.execute_primary(t)
    critique.check(t.f)
    if getattr(t.b,'deep',False) and t.f and t.p['tool']!='capacity' and not t.result['extra'].get('clarify'):
        return 'countercheck'
    return 'verify'
def countercheck(t):online(t,lambda:critique.select(t))
def probe(t):
    with store.LOCK:
        desk.check(t.u,t.b,t.nonce)
        return 'probe' if critique.test(t) else 'verify'
def verify(t):
    for k,item in t.result['facts'].items():
        if not item.get('source') or not item.get('label'):raise ValueError('missing source')
    if t.p['tool']=='recovery' and t.result['extra'].get('recovery'):
        r=t.result['extra']['recovery']
        rate=t.p['args']['rate']
        if ((rate is not None and r['percent']!=rate) or len(r['curve'])!=26
                or r['negative']!=sum(v<0 for v in r['curve'])
                or r['gap']!=max(0,t.f['buffer']-min(r['curve']))):
            raise ValueError('recovery mismatch')
def write(t):
    t.answer=online(t,lambda:desk.write(t.p,t.result,t.f))
    if t.answer['mode']=='FORMAT':
        t.issues.append(t.answer['issue'])
        t.path.append('repair')
        t.answer=online(t,lambda:desk.write(t.p,t.result,t.f,repair=t.issues[-1]))
        if t.answer['mode']=='FORMAT':
            t.issues.append(t.answer['issue'])
            preview=desk.recovery_calculation(t)
            if preview:
                t.answer=preview
                return
    free_chat.require(t.answer)

def build():
    graph=StateGraph(State,context_schema=SimpleNamespace)
    for fn in (identify,listen,record,verify_intake,plan,execute,countercheck,probe,verify,write):
        graph.add_node(fn.__name__,step(fn))
    graph.add_conditional_edges(START,lambda s:s['role'],dict(sme='identify',rm='plan'))
    for src,dst in [('identify','listen'),('listen','record'),('record','verify_intake'),('verify_intake',END),
                    ('plan','execute'),('countercheck','probe'),('verify','write'),('write',END)]:
        graph.add_edge(src,dst)
    for src,names in [('execute',['countercheck','verify']),('probe',['probe','verify'])]:
        graph.add_conditional_edges(src,lambda s:s['next'],names)
    return graph.compile()

GRAPH=build()
def customer(iv,b,profile):
    t=SimpleNamespace(iv=iv,b=b,profile=profile,path=[])
    with tracing_context(enabled=False):
        GRAPH.invoke({'role':'sme'},context=t)
    return t.out,t.mode

def rm_steps(u,b,setup,calls,issues):
    st,last,nonce=setup
    t=SimpleNamespace(u=u,b=b,st=st,last=last,nonce=nonce,calls=calls,issues=issues,path=[])
    stream=GRAPH.stream({'role':'rm'},context=t,stream_mode='updates')
    while True:
        with tracing_context(enabled=False):
            event=next(stream,None)
        if event is None:break
        if event:
            if 'plan' in event:
                yield desk.event('progress',stage=2,text='Đọc hồ sơ và chạy công cụ',tool=t.p['tool'])
            if 'verify' in event:
                yield desk.event('progress',stage=3,text='Đối chiếu căn cứ và viết nhận định',tool=t.p['tool'])
    return t
