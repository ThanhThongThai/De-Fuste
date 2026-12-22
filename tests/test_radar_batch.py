"""Batch sandbox only. No live service or customer records."""
import pytest
import json

from test_review import sandbox, act
from test_radar_ai import live
from agents import agent
from finance import engine
from radar import radar_ai
from radar import radar_batch
from radar import radar_probes as probes
from database import store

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


def test_preview_keeps_active_case_and_calls_free_and_commit_is_scoped(users,sandbox):
    rm,other,sme,calls=users
    assert rm.get('/api/me').json()['batchEnabled']
    assert sme.get(PATH).status_code==403
    assert post(sme,'preview',rows=[row()]).status_code==403
    assert B not in {x['id'] for x in other.get(PATH).json()}
    assert post(other,'preview',rows=[row(),row(B)]).status_code==404
    assert post(rm,'preview',rows=[row('SME1339')]).is_success
    from test_live_conversation import production
    from test_review import act
    assert act(production(sandbox('sme1339')),'v6/interview',action='start',checked=True,live=True).is_success
    assert post(rm,'preview',rows=[row('SME1339',rev=store.get('SME1339')['rev'])]).status_code==409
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
    answer=dict(timing='pre_existing',effect='lower',path='recovered')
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
    assert calls[0]['event']['week']==calls[1]['event']['week']==4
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


def test_two_week_four_expenses_deepen_a_week_three_gap(users,monkeypatch):
    from test_radar_ai import answer
    rm,observer,sme,calls=users
    preview=post(rm,'preview',rows=[row(),row(amount=400)]).json()
    assert not calls
    assert post(rm,'apply',ticket=preview['ticket']).is_success
    assert radar_ai._jobs.qsize()==1
    def send(payload,live,*,validate,functions=None,**kwargs):
        calls.append(payload)
        if functions:assert 'shift_entry' not in {f['name'] for f in functions}
        return dict(mode='GPT',**validate('without_buffer' if functions else answer(),payload))
    monkeypatch.setattr(agent,'plan',send)
    radar_ai.run_next()
    radar_ai.run_next()
    assert len(calls)==2 and A not in json.dumps(calls)
    assert calls[0]['event']==calls[1]['event']==dict(
        kind='batch',week=4,amount=None,count=2,edits=0,changedTotals=1,
        largestChanges=[dict(week=4,kind='expense',delta=700_000_000)])
    s=rm.get('/api/current').json()['signal']
    assert (s['previousNeed'],s['need'],s['delta'])==(4_035_000_000,4_735_000_000,700_000_000)
    assert (s['first'],s['negative'],s['deficit'],s['buffer'])==(3,8,3_857_704_000,877_044_000)
    assert s['week'] is None and s['amount'] is None and probes.shiftable(s) is None
    review=s['autoReview']
    assert (review['status'],review['timing'],review['batchStartWeek'])==('ready','pre_existing',4)
    assert review['path']=='recovered' and review['outlook']['back']==11
    assert observer.get('/api/current').json()['signal']['autoReview']==review
    assert 'signal' not in sme.get('/api/current').json()
    assert not store.get(A).get('draft') and len(calls)==2


@pytest.mark.parametrize('weeks,anchor,expected',[
    ([4,4],4,'pre_existing'),([6,4],4,'pre_existing'),([12,6,8,2],2,'same_start'),
    ([7,3],3,'same_start'),([],None,'same_start')])
def test_batch_timing_uses_all_changed_totals_before_truncation(weeks,anchor,expected):
    f=engine.compute_forecast(A)
    changes=[dict(kind='expense',week=w,delta=1000-n) for n,w in enumerate(weeks)]
    event=dict(kind='batch',batchCount=len(changes),editedCount=0,batchChanges=changes,
               previousFirst=3,previousNeed=f['need'])
    payload=probes.context(f,event)
    assert payload['event']['week']==anchor
    assert probes.timing(payload)==expected
    assert len(payload['event']['largestChanges'])==min(len(changes),3)
    if len(weeks)>3:
        assert anchor not in {x['week'] for x in payload['event']['largestChanges']}
    assert 'shift_entry' not in probes.available(f,event)
    assert 'week' not in event


def test_moving_or_cancelling_a_row_uses_changed_weekly_totals():
    def entry(week,amount):
        return dict(kind='expense',week=week,amount=amount)
    changes=radar_batch.movement([entry(1,30),entry(4,50)],[entry(1,10),entry(1,20),entry(7,50)])
    assert changes==[dict(kind='expense',week=4,delta=-50_000_000),
                     dict(kind='expense',week=7,delta=50_000_000)]
    event=dict(kind='batch',batchCount=3,editedCount=2,batchChanges=changes,
               previousFirst=3,previousNeed=4_035_000_000)
    payload=probes.context(engine.compute_forecast(A),event)
    assert payload['event']['week']==4 and probes.timing(payload)=='pre_existing'
    for old,timing in [(None,'earlier'),(5,'earlier'),(2,'later')]:
        assert probes.timing(dict(payload,previous=dict(first=old)))==timing
