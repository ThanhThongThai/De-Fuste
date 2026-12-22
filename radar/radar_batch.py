"""Opt-in, local RM test ledger. Preview is read-only; publish once per affected case."""
import json
import os
import secrets
import time
from collections import OrderedDict
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from chat import chat_locale
from database import db_backend
from finance import engine
from intake import interview
from agents import journey
from radar import monitor
from radar import radar_ai
import settings
from database import store


class Row(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    id: str = Field(pattern=r'^SME[0-9]{4}$')
    rev: int = Field(ge=1)
    index: int | None = Field(default=None, ge=0, le=99)
    kind: Literal['income', 'expense']
    week: int = Field(ge=1, le=26)
    amount: int = Field(ge=1, le=100000)


class Batch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    rows: list[Row] = Field(min_length=1, max_length=30)


class Confirmation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    ticket: str = Field(pattern=r'^[a-f0-9]{32}$')


# Short-lived, one-use confirmations. Never retain a case body, session secret or draft here.
_pending = OrderedDict()


def enabled():
    return os.environ.get('VK_RADAR_BATCH') == '1' and not db_backend.is_pg()


def require(u):
    if u['role'] != 'rm' or not enabled():
        fail('Chỉ mở trong sổ thử dành cho RM.', 'Only available in the RM test ledger.', 403)


def fail(vi, en, code=422):
    raise HTTPException(code, en if chat_locale.english() else vi)


def remember(u, action, data):
    ticket = secrets.token_hex(16)
    now = time.monotonic()
    while _pending and (len(_pending) >= 128 or next(iter(_pending.values()))[0] <= now):
        _pending.popitem(last=False)
    _pending[ticket] = (now+900, settings.DB, u['token'], action, data)
    return ticket


def case(db, u, i, rev):
    store.authorize(u, i)
    if i not in engine.CASES:
        raise HTTPException(404, 'Không tìm thấy hồ sơ.')
    st = json.loads(db.execute('SELECT body FROM states WHERE id=?', (i,)).fetchone()[0])
    if not st['consent']:
        raise HTTPException(403, 'CONSENT_REQUIRED')
    if st['rev'] != rev or interview.locked(i, st):
        raise HTTPException(409, 'Hồ sơ đã thay đổi. Hãy tải lại trước khi tiếp tục.')
    return st


def estimate(i, changes):
    f = engine._projection(i, changes)
    return {k: f[k] for k in ('need', 'first', 'negative', 'low')}


def movement(before, after):
    # Keep only signed weekly differences. Moving an existing item removes
    # its old effect before adding the revised one. No raw ledger goes to AI.
    totals = {}
    for sign, entries in ((-1, before), (1, after)):
        for x in entries:
            key = (x['week'], x['kind'])
            totals[key] = totals.get(key, 0) + sign*x['amount']*engine.M
    return [dict(week=w, kind=k, delta=v) for (w,k),v in sorted(totals.items()) if v]


def slots(db):
    if not radar_ai.enabled():
        return 0
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='radar_checks'").fetchone()
    reserved = db.execute('SELECT count(*) FROM radar_checks').fetchone()[0] if exists else 0
    available = max(0, radar_ai.limit()//2 - reserved)
    cap = settings.budget()
    if cap is not None:
        available = min(available, max(0, cap-db.execute('SELECT count(*) FROM calls').fetchone()[0])//2)
    return available


def preview(u, rows):
    require(u)
    grouped = {}
    for row in rows:
        grouped.setdefault(row.id, []).append(row)
    plan, results = {}, []
    with store.LOCK, store.connect() as db:
        capacity = slots(db)
        for i, items in grouped.items():
            rev = items[0].rev
            st = case(db, u, i, rev)
            old = st.get('changes', [])
            changes = old.copy()
            edited = set()
            for row in items:
                if row.rev != rev:
                    raise HTTPException(409, 'Hồ sơ đã thay đổi. Hãy tải lại trước khi tiếp tục.')
                entry = dict(kind=row.kind, week=row.week, amount=row.amount)
                if row.index is None:
                    changes.append(entry)
                else:
                    if row.index >= len(old) or row.index in edited or old[row.index] == entry:
                        fail('Mỗi khoản đã lưu chỉ được sửa một lần và phải có thay đổi.',
                             'Change each saved entry at most once and supply a new value.')
                    edited.add(row.index)
                    changes[row.index] = entry
            if len(changes) > 100:
                fail('Mỗi hồ sơ tối đa 100 khoản điều chỉnh.', 'A case can have up to 100 adjustments.')
            if not movement(old, changes):
                fail('Các dòng sửa không làm thay đổi lịch thu chi.', 'The edits leave the cash schedule unchanged.')
            prior, after = estimate(i, old), estimate(i, changes)
            reason = radar_ai.trigger(prior, after)
            status = 'unchanged' if not reason else 'disabled' if not radar_ai.enabled() else 'budget'
            if reason and capacity:
                status = 'eligible'
                capacity -= 1
            results.append(dict(id=i, before=prior, after=after, status=status, reason=reason,
                                count=len(items), edits=len(edited)))
            # A single new entry stays eligible for exact-entry follow-up. Revisions
            # and grouped changes must not be interpreted as one additional payment.
            plan[i] = dict(rev=rev, changes=changes, count=len(items), edits=len(edited),
                           entry=changes[-1] if not edited and len(items)==1 else None)
        return dict(results=results, ticket=remember(u, 'apply', plan))


def publish(u, ticket, action):
    require(u)
    with store.LOCK:
        item = _pending.get(ticket)
        if not item or item[0] <= time.monotonic() or item[1:4] != (settings.DB, u['token'], action):
            fail('Bản xem trước đã hết hiệu lực. Hãy kiểm tra lại.',
                 'The confirmation has expired. Review the entries again.', 409)
        plan = item[4]
        reverse, states = {}, {}
        undo = action == 'undo'
        with store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            # Validate every case against its own stored revision before the first write.
            for i, change in plan.items():
                states[i] = case(db, u, i, change['rev'])
            for i, st in states.items():
                spec = plan[i]
                old = st.get('changes', [])
                prior = estimate(i, old)
                reverse[i] = dict(rev=st['rev']+1, changes=old, count=spec['count'], edits=spec['edits'], entry=None)
                st['changes'] = spec['changes']
                entry = spec['entry']
                kind = 'batch_undo' if undo else entry['kind'] if entry else 'batch'
                label = 'Hoàn tác đợt thử' if undo else 'Cập nhật theo đợt'
                desc = f"{label} · {spec['count']} khoản · {spec['edits']} chỉnh sửa"
                monitor.invalidate_result(i, st, desc, prior['need'], kind, entry, prior_screen=prior,
                                          discard=False, estimate=estimate(i, st['changes']))
                event = st['alert']['radar']
                event['batchCount'] = spec['count']
                event['editedCount'] = spec['edits']
                if not entry:
                    event['batchChanges'] = movement(old, st['changes'])
                store.write_state(db, u, i, st, label, desc)
        # No session resets outside the transaction, cache changes or paid
        # requests until the entire batch is durable.
        del _pending[ticket]
        for i, st in states.items():
            engine.sync_adjustments(i, st['changes'])
            journey.discard(case=i)
        for i, st in states.items():
            radar_ai.schedule(i, st)
        return dict(undo=None if undo else remember(u, 'undo', reverse),
                    revisions={i: st['rev'] for i,st in states.items()})
