"""Progress is server-side, bound to a single RM, revision and case."""
import pytest
from finance import engine
from agents import agent
from database import store
from agents import journey
from test_review import sandbox,act
from test_exchange import pair, send

def advance(r,step,ticket=None,**kw):
    return act(r,'analysis/step',step=step,ticket=ticket,**kw)

def execute(r,until=5,live=False,limits=None):
    results=[]
    ticket=None
    for n in range(1,until+1):
        p=advance(r,n,ticket,live=live,limits=limits if n==1 else None)
        assert p.is_success,p.text[:120]
        x=p.json()
        assert x['step']==n and x['ms']>=0
        ticket=x['ticket']
        results.append(x)
    return results

@pytest.mark.parametrize('i',['SME0009','SME1091','SME0007','SME1333','SME0024','SME1339'])
def test_real_steps_match_single_run(sandbox,i,monkeypatch):
    r=sandbox('rm')
    start=r.post('/api/open',json={'id':i}).json()
    expected=agent.review(i,store.get(i),False)
    result=execute(r)
    f,p,s,q,done=[x['data'] for x in result]
    c=result[-1]['current']
    assert f['cash']==c['cash'] and f['need']==c['need']
    assert len(p['products'])==len(c['products'])
    assert s['valid']+sum(s['denied'].values())==s['tested']
    assert s['best']==expected['board']['best'] and q['mode']=='LOCAL'
    assert [x['kind'] for x in q['tests']]==expected['board']['order']
    assert done['riskCount']==len(expected['board']['risks'])
    assert c['run']['board']==expected['board'] and len(c['run']['stepMs'])==5
    assert c['rev']==start['rev']+1 and c['reviews'][-1]['rev']==c['rev']
    assert not result[-1]['ticket'] and store.usage()['calls']==0
    if i=='SME1091':assert s['tested']==50 and s['valid']==10


def test_readme_household_from_chat_to_reviewed_forecast(sandbox, monkeypatch):
    """Once this owner starts a declaration, step 1 requires submission and RM review."""
    from test_agent6 import chat, packet
    from test_live_conversation import production, provider

    rm, customer = map(production, pair(sandbox, 'SME1339'))
    assert act(customer, 'v6/interview', action='start', live=True, checked=True).is_success
    assert advance(rm, 1, live=False).status_code == 409
    packets = [
        packet('Khoản thiếu trước hạn là [gap].', ['need', 'bill', 'due', 'cash']),
        packet('Khoản thu dự kiến sau hạn trả tiền hàng.', ['incoming', 'payday']),
    ]
    with monkeypatch.context() as model:
        provider(model, packets)
        first = chat(customer, 'Tôi muốn vay 240 triệu để trả tiền hàng 286.954.000 đồng ngày 05/12/2026. '
                               'Trước hạn tôi có sẵn 51.654.000 đồng.')
        assert first.is_success, first.text[:160]
        assert first.json()['intake']['ownPreview']['gap'] == 235_300_000
        assert chat(customer, 'Khách hẹn trả tôi 300 triệu đồng ngày 29/12/2026.').is_success
    assert not packets
    assert act(customer, 'v6/interview', action='submit', checked=True).is_success
    sheet = rm.get('/api/current').json()['intake']
    assert sheet['metrics']['gap']['value'] == 235_300_000
    assert sheet['metrics']['lag']['value'] == 24
    assert advance(rm, 1, live=False).status_code == 409
    assert act(rm, 'v6/interview', action='review', checked=True).is_success
    current = execute(rm)[-1]['current']
    assert (current['deficit'], current['buffer'], current['need']) == (248_246_000, 30_000_000, 279_000_000)
    plan = current['run']['board']['best']
    assert (plan['days'], plan['debt'], plan['minimum']) == (30, 0, 38_708_000)
    assert not customer.get('/api/current').json().get('sent')

def test_no_replay_cross_session_or_role(sandbox):
    r,s=pair(sandbox,'SME1091')
    r2=sandbox('rm')
    r2.post('/api/open',json={'id':'SME1091'})
    t=execute(r,1)[0]['ticket']
    assert advance(s,2,t).status_code==403
    assert advance(r2,2,t).status_code==409
    assert advance(r,3,t).status_code==409
    assert advance(r,2,t,live=True).status_code==409
    assert advance(r,2,t,limits={'defer':0}).status_code==409
    assert advance(r,2,t).is_success
    assert advance(r,2,t).status_code==409
    assert 'reviews' not in s.get('/api/current').json()

def test_stale_ticket_and_revoke(sandbox):
    r,s=pair(sandbox,'SME1091')
    t=execute(r,3)[-1]['ticket']
    x=act(r,'adjust',kind='expense',week=4,amount=500).json()
    assert x['pendingAnalysis'] and not x['reviews']
    assert execute(r)[-1]['current']['reviews'][-1]['need']==4535000000
    assert advance(r,4,t).status_code==409
    t=execute(r,2)[-1]['ticket']
    assert act(s,'consent',give=False).is_success
    assert advance(r,3,t).status_code==403
    assert act(s,'consent',give=True).is_success
    assert not r.get('/api/current').json()['reviews']
    assert advance(r,3,t).status_code==409

def test_risk_planner_only_at_explicit_fourth_step(sandbox,monkeypatch):
    r,_=pair(sandbox,'SME1091')
    calls=[]
    def fake(payload,live):
        calls.append(live)
        assert 'SME1091' not in str(payload)
        return dict(mode='GPT',model='test',sequence=['due','refused'],question='Cần xác minh gì?',test='none')
    monkeypatch.setattr(agent,'plan',fake)
    t=execute(r,3,True)[-1]['ticket']
    assert not calls
    p=advance(r,4,t,live=True).json()
    assert p['data']['selected']==['due','refused']
    assert advance(r,4,t,live=True).status_code==409
    x=advance(r,5,p['ticket'],live=True).json()['current']
    assert x['run']['board']['order'][:2]==['due','refused'] and calls==[True]
    assert store.usage()['calls']==0

def test_exchange_then_change_compare(sandbox):
    r,s=pair(sandbox,'SME1333')
    a=execute(r)[-1]['current']
    assert a['reviews'][-1]['debt'] is None
    send(s,'reply','owner',reply={'choice':'owner','amount':1},sample=True)
    assert send(r,'accept','owner',checked=True).json()['pendingAnalysis']
    b=execute(r)[-1]['current']
    assert b['reviews'][-1]['debt']==361000000 and b['reviews'][-2:][0]==a['reviews'][0]
    x=execute(r,limits=dict(owner=999))[-1]['current']
    assert x['reviews'][-1]['limits']['owner']==1
    assert 'reviews' not in s.get('/api/current').json()

def test_bad_generation_or_timeout(sandbox,monkeypatch):
    r,_=pair(sandbox,'SME0009')
    x=execute(r,2)[-1]
    monkeypatch.setattr(journey,'TTL',-1)
    assert advance(r,3,x['ticket']).status_code==409
    assert advance(r,0).status_code==422
    assert advance(r,6).status_code==422
    assert advance(r,1,live='yes').status_code==422

def test_change_during_model_call_drops_result(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1091')
    t=execute(r,3,True)[-1]['ticket']
    def opening(payload,live):
        assert act(s,'consent',give=False).is_success
        return dict(mode='GPT')
    monkeypatch.setattr(agent,'plan',opening)
    assert advance(r,4,t,live=True).status_code==403
    assert not store.get('SME1091').get('run')

def test_cancelled_run_cannot_be_continued(sandbox):
    r,s=pair(sandbox,'SME0009')
    t=execute(r,3)[-1]['ticket']
    assert act(s,'analysis/cancel').status_code==403
    assert act(r,'analysis/cancel').is_success
    assert advance(r,4,t).status_code==409
    assert not store.get('SME0009')['run']

def test_stop_while_waiting_for_planner_preserves_previous_run(sandbox,monkeypatch):
    r,_=pair(sandbox,'SME1091')
    saved=execute(r)[-1]['current']
    t=execute(r,3,True)[-1]['ticket']
    def stop_during_plan(payload,live):
        assert live and act(r,'analysis/cancel').is_success
        return dict(mode='GPT',sequence=['due'])
    monkeypatch.setattr(agent,'plan',stop_during_plan)
    assert advance(r,4,t,live=True).status_code==409
    cur=r.get('/api/current').json()
    assert cur['rev']==saved['rev'] and cur['pendingAnalysis'] and not cur['run']
    restored=act(r,'analysis/restore').json()
    assert restored['run']==saved['run'] and restored['reviews']==saved['reviews']
    assert advance(r,5,t,live=True).status_code==409
    assert store.usage()['calls']==0

def test_step_source_and_charge_evidence(sandbox):
    r,s=pair(sandbox,'SME0009')
    execute(r)
    assert send(s,'reply',reply=dict(choice='invoice',amount=6000,date='2027-04-22'),sample=True).is_success
    send(r,'accept',checked=True)
    x=execute(r)
    assert x[1]['data']['provided']['amount']==6_000_000_000
    top=x[2]['data']['best']
    assert top['total']==215782816
    assert x[2]['data']['rates']['days']>0

def test_rolling_history(sandbox):
    r,_=pair(sandbox,'SME1091')
    for _ in range(9):last=act(r,'review',live=False).json()
    assert len(last['reviews'])==8
    assert [x['rev'] for x in last['reviews']]==list(range(last['rev']-7,last['rev']+1))

def test_demo_and_full_views(sandbox):
    r,s=pair(sandbox,'SME1091')
    demo=['SME0009','SME1091','SME0007','SME1339']
    def ids(client,path='portfolio',group='demo'):
        res=client.get('/api/'+path,params={'group':group})
        assert res.is_success
        if path=='export.csv':return [v.split(',')[0] for v in res.text.splitlines()[1:]]
        if path=='updates':return list(res.json())
        return [x['id'] for x in res.json()]
    scoped=sandbox('rm-vpb')
    for path in ('portfolio','updates','export.csv'):
        assert ids(r,path)==demo
        assert ids(scoped,path)==['SME1091','SME1339']
        assert len(ids(r,path,'all'))==1350
        assert s.get('/api/'+path+'?group=demo').status_code==403
        assert r.get('/api/'+path+'?group=other').status_code==422
    assert len(r.get('/api/portfolio').json())==1350
    assert act(s,'consent',give=False).is_success
    for path in ('portfolio','updates','export.csv'):
        assert ids(r,path)==['SME0009','SME0007','SME1339']
        assert len(ids(r,path,'all'))==1349
    assert act(s,'consent',give=True).is_success
