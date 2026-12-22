"""Batch sandbox only. No live service or customer records."""
import pytest
import json

from test_review import sandbox, act
from test_radar_ai import live
import agent
import engine
import radar_ai
import radar_batch
import store

PATH='/api/radar/batch'
A='SME1091'
B='SME0007'
C='SME0458'


def row(i=A,week=4,amount=300,**values):
    return dict(dict(id=i,week=week,amount=amount,rev=1,kind='expense'),**values)


def post(c,action,**args):
    return c.post(PATH+'/'+action,json=args)


@pytest.fixture
def users(live,monkeypatch):
    monkeypatch.setenv('VK_RADAR_BATCH','1')
    return live


def test_opt_in_required(live,monkeypatch):
    monkeypatch.delenv('VK_RADAR_BATCH',raising=False)
    rm,*_=live
    assert rm.get(PATH).status_code==403
    assert post(rm,'preview',rows=[row()]).status_code==403
    assert not rm.get('/api/me').json().get('batchEnabled')


def test_preview_keeps_active_case_and_calls_free_and_commit_is_scoped(users):
    rm,other,sme,calls=users
    assert rm.get('/api/me').json()['batchEnabled']
    assert sme.get(PATH).status_code==403
    assert post(sme,'preview',rows=[row()]).status_code==403
    assert B not in {x['id'] for x in other.get(PATH).json()}
    assert post(other,'preview',rows=[row(),row(B)]).status_code==404
    assert post(rm,'preview',rows=[row('SME1339')]).status_code==409
    prior=[store.get(i) for i in (A,B,C)]
    rows=[row(),row(B,7,500),row(C,7,500)]
    res=post(rm,'preview',rows=rows).json()
    assert [r['status'] for r in res['results']]==['eligible','eligible','unchanged']
    assert [r['after']['need'] for r in res['results']]==[4335000000,3849000000,2476000000]
    assert not calls and radar_ai._jobs.empty()
    assert prior==[store.get(i) for i in (A,B,C)]
    assert post(other,'apply',ticket=res['ticket']).status_code==409
    assert post(sme,'apply',ticket=res['ticket']).status_code==403
    saved=post(rm,'apply',ticket=res['ticket']).json()
    assert rm.get('/api/current').json()['id']==A
    assert post(rm,'apply',ticket=res['ticket']).status_code==409
    assert saved['revisions']=={A:2,B:2,C:2} and radar_ai._jobs.qsize()==2
    assert set(rm.get('/api/updates?group=all&notify=true').json()['unread'])=={A,B,C}
    assert set(other.get('/api/updates?group=all&notify=true').json()['unread'])=={A}
    radar_ai.run_next()
    assert len(calls)==2 and radar_ai.view(store.get(A))['status']=='ready'
    assert not radar_ai.view(store.get(C))
    assert post(other,'undo',ticket=saved['undo']).status_code==409
    assert post(rm,'undo',ticket=saved['undo']).is_success
    radar_ai.run_next()
    assert len(calls)==2 and radar_ai._jobs.empty()
    assert post(rm,'undo',ticket=saved['undo']).status_code==409
    assert all(store.get(i)['changes']==[] for i in (A,B,C))
    assert engine.compute_forecast(A)['need']==4035000000


def test_one_new_review_for_several_entries_and_edit_replaces_amount(users,monkeypatch):
    rm,_,_,calls=users
    a=act(rm,'adjust',kind='expense',week=4,amount=25).json()
    entries=next(x['entries'] for x in rm.get(PATH+'?group=demo').json() if x['id']==A)
    assert entries==[dict(kind='expense',week=4,amount=25)]
    rows=[row(index=0,rev=a['rev']),row(kind='income',week=6,amount=100,rev=a['rev'])]
    p=post(rm,'preview',rows=rows).json()
    assert p['results'][0]['after']['need']==4335000000
    assert post(rm,'apply',ticket=p['ticket']).is_success
    case=rm.get('/api/current').json()
    assert case['signal']['kind']=='batch' and case['signal']['batchCount']==2
    assert case['signal']['editedCount']==1 and case['signal']['amount'] is None
    assert case['signal']['delta']==275000000
    assert len(case['changes'])==2 and case['changes'][0]['amount']==300
    assert case['rev']==a['rev']+1 and radar_ai._jobs.qsize()==1
    answer=dict(timing='same_start',effect='lower',path='recovered')
    from test_radar_ai import answer as fixture
    def send(payload,live,*,validate,functions=None,**kwargs):
        calls.append(payload)
        if functions:assert 'shift_entry' not in {f['name'] for f in functions}
        return dict(mode='GPT',**validate('without_buffer' if functions else {**fixture(),**answer},payload))
    monkeypatch.setattr(agent,'plan',send)
    radar_ai.run_next()
    assert radar_ai.view(store.get(A))['status']=='ready'
    assert len(calls)==2 and A not in json.dumps(calls)
    assert calls[0]['event']['count']==2 and calls[0]['event']['amount'] is None
    assert calls[0]['event']['largestChanges']==[
        dict(kind='expense',week=4,delta=275_000_000),dict(kind='income',week=6,delta=100_000_000)]


@pytest.mark.parametrize('error', ['stale','withdrawn','failure'])
def test_all_or_none_at_commit(users,monkeypatch,error):
    rm,_,sme,calls=users
    preview=post(rm,'preview',rows=[row(B),row()]).json()
    if error=='stale':act(rm,'adjust',kind='income',amount=10,week=9)
    if error=='withdrawn':assert act(sme,'consent',give=False).is_success
    original=store.write_state
    if error=='failure':
        def fail(db,u,i,*args):
            if i==A:raise ValueError('failed transaction')
            return original(db,u,i,*args)
        monkeypatch.setattr(store,'write_state',fail)
    before=[store.get(i) for i in (A,B)]
    assert post(rm,'apply',ticket=preview['ticket']).status_code in (409,403,422)
    assert [store.get(i) for i in (A,B)]==before
    assert not store.events(B) and not calls and radar_ai._jobs.empty()


def test_no_undo_over_intervening_change(users):
    rm,_,_,_=users
    preview=post(rm,'preview',rows=[row(),row(B)]).json()
    saved=post(rm,'apply',ticket=preview['ticket']).json()
    act(rm,'adjust',kind='income',amount=10,week=9)
    assert post(rm,'undo',ticket=saved['undo']).status_code==409
    assert len(store.get(A)['changes'])==2 and len(store.get(B)['changes'])==1


def test_invalid_inputs_and_budget(users,monkeypatch):
    rm,_,_,calls=users
    for rows in ([],[row()]*31,[row(index=0)],[row(week=0)],[row(week=27)],
                 [row(amount=0)],[row(amount=1.5)],[row(amount=True)],[row(amount=100001)],
                 [row(kind='undo')],[row(kind='edit')],[row(week='1')]):
        assert post(rm,'preview',rows=rows).status_code==422
    monkeypatch.setenv('VK_RADAR_AI_LIMIT','2')
    p=post(rm,'preview',rows=[row(),row(B,7,500)]).json()
    assert [r['status'] for r in p['results']]==['eligible','budget']
    monkeypatch.setenv('VK_RADAR_AI_LIMIT','0')
    assert post(rm,'preview',rows=[row()]).json()['results'][0]['status']=='disabled'
    assert not calls and not store.get(A).get('changes')


def test_moving_an_entry_reverses_its_old_week_without_double_counting(users):
    rm,_,_,calls=users
    a=act(rm,'adjust',week=3,kind='expense',amount=10).json()
    r=row(index=0,rev=a['rev'],week=8,amount=10)
    assert post(rm,'preview',rows=[r,r]).status_code==422
    p=post(rm,'preview',rows=[r]).json()
    assert post(rm,'apply',ticket=p['ticket']).is_success
    c=rm.get('/api/current').json()
    assert c['signal']['batchChanges']==[dict(kind='expense',week=3,delta=-10000000),
                                          dict(kind='expense',week=8,delta=10000000)]
    assert c['changes']==[dict(kind='expense',week=8,amount=10)]
    assert not calls and radar_ai._jobs.empty()
