"""Independent cash ledger, threshold search, model contract and live-step isolation."""
import json
import itertools
from decimal import Decimal, ROUND_HALF_UP
import pytest
from agents import agent
from finance import advisor, engine
from agents import journey
from database import store
from finance import stress
from test_review import sandbox, act
from test_planner import fake_api
from test_journey import execute, advance


def load(i,**limits):
    f=engine.compute_analysis(i,engine.compute_forecast(i))
    board=advisor.search(i,limits,facts=f)
    return f,board,stress.Ledger(f,board)


def oracle(f,b,p):
    """Rebuild independent movements from source, never from adjusted balances."""
    x=next(iter(b['options']),{})
    refused='refused' in p['failure']
    def rounded(amount,percent):
        return int((Decimal(amount)*percent/100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    flows=f['flow'].copy()
    costs=[v+rounded(v,p['expense']) for v in f['expense']]
    bal=f['open']
    if x.get('owner') and 'owner' not in p['failure']:bal+=x['owner']
    if x.get('face') and not refused:flows[f['back']-1]-=x['face']
    if p['week']:
        j=p['week']-1
        v=flows[j]
        flows[j]=0
        if j+p['delay']<26:flows[j+p['delay']]+=rounded(v,p['collect'])
    if x.get('face') and not refused:
        flows[engine.week_of(f['id'],x['earlyDate'])-1]+=x['face']-x['cut']
    if x.get('shift') and 'due' not in p['failure']:
        costs[b['due']-1]-=x['shift']
        costs[b['end']-1]+=x['shift']
    if x.get('debt'):
        start=engine.week_of(f['id'],x['draw'])-1+('late' in p['failure'])
        if start<26:flows[start]+=x['debt']
        costs[engine.week_of(f['id'],x['repay'])-1]+=x['debt']+x['cost']
    result=[]
    for v,c in zip(flows,costs):
        bal+=v-c
        result.append(bal)
    return result


@pytest.mark.parametrize('i',['SME0009','SME1091','SME0007','SME1339','SME0024','SME1333'])
def test_sweep_and_rebuild(i):
    f,b,ledger=load(i)
    snapshot=json.dumps([f,b])
    worst,count=ledger.envelope([])
    assert count==26*(2**len(ledger.terms))
    for size in range(len(ledger.terms)+1):
        for terms in itertools.combinations(ledger.terms,size):
            for w in range(1,27):
                for delay,pct,cost in [(0,0,30),(3,73,7),(13,100,1),(0,100,0)]:
                    p=stress.scenario(w,delay,pct,cost,'+'.join(terms) or 'none')
                    row=ledger.simulate(p,curve=True)
                    assert row['cash']==oracle(f,b,p)
                    assert row['minimum']>=worst['minimum']
                    assert row['deficit']==max(0,-min(row['cash']))
                    assert row['gap']==max(0,f['buffer']-min(row['cash']))
    assert worst['cash']==oracle(f,b,worst['params'])
    assert json.dumps([f,b])==snapshot


@pytest.mark.parametrize('i',['SME0009','SME1091','SME0007','SME1339','SME0024'])
def test_integer_thresholds(i):
    f,b,l=load(i)
    w=l.window['sensitive']
    t=l.thresholds(w)
    if l.base['gap']:
        assert t['baseBreach'] and t['firstDelay']==t['minCollect']==t['firstExpense']==None
        return
    def safe(**kwargs):
        return min(oracle(f,b,stress.scenario(w,**kwargs)))>=f['buffer']
    assert t['minCollect']==min(p for p in range(101) if safe(collect=p))
    assert t['firstExpense']==next((v for v in range(1,31) if not safe(expense=v)),None)
    assert t['firstDelay']==next((v for v in range(1,14) if not safe(delay=v)),None)
    if i=='SME0009':assert (w,t['minCollect'],t['firstDelay'])==(21,84,1)


def test_rounding_beyond_and_discount():
    assert stress.rounded_percent(101,50)==51
    f,b,l=load('SME1091')
    w=f['back']
    assert l.amount(w)==f['flow'][w-1]-b['options'][0]['face']
    assert l.simulate(stress.scenario(w,3,70,5,'refused'))['amount']==f['flow'][w-1]
    r=l.simulate(stress.scenario(26,1,50),curve=True)
    assert r['beyond'] and r['received']==0
    assert r['cash']==l.cash[:-1]+[l.cash[-1]-f['flow'][-1]]
    assert stress.same_test(r['params'],stress.scenario(26,collect=0))


def test_no_receipts_and_no_available_plan():
    f,b,_=load('SME0007')
    f['flow']=[0]*26
    ledger=stress.Ledger(f,b)
    assert ledger.window['weeks']==[0]
    assert ledger.local_trial()['week']==0
    assert ledger.envelope([])[1]==1
    with pytest.raises(ValueError):stress.check(stress.scenario(0,delay=1),ledger.window)


@pytest.mark.parametrize('bad',[{'id':'SME0007'},{'week':True},{'week':0},{'week':27},{'expense':31},
                                {'delay':14},{'collect':-1},{'collect':101},{'collect':0},
                                {'failure':'owner'},{'failure':'foo'},{'delay':1.5},{'delay':0}])
def test_reject_bad_parameters(bad):
    w=load('SME1091')[2].window
    with pytest.raises(ValueError):stress.check({**stress.scenario(4,1),**bad},w)


def test_live_feedback_contract(fake_api,monkeypatch):
    monkeypatch.setenv('VK_CALL_LIMIT','3')
    i='SME1091'
    run=agent.review(i,store.default_record(i),True)
    report=run['board']['stress']
    first,second=report['trials']
    assert first['mode']==second['mode']=='GPT'
    req=fake_api['follow']
    assert req['tool_choice']=='required' and req['store'] is False
    assert req['tools'][0]['strict'] and req['tools'][0]['name']=='stress_cashflow'
    assert i not in req['input'] and str(first['minimum']) not in req['input']
    payload=json.loads(req['input'])
    assert set(payload)=={'first','observation','thresholds','window'}
    assert payload['first']==first['params']
    assert payload['observation']['lowWeek']==first['week']
    assert first['params']!=second['params']
    assert store.usage()['calls']==3
    assert 'GPT/4/3/82' in journey.audit_info(run)


@pytest.mark.parametrize('params',[None,{'week':-1},stress.scenario(4,3,82),stress.scenario(4,1,52,33)])
def test_bad_followup_falls_back(fake_api,monkeypatch,params):
    monkeypatch.setenv('VK_CALL_LIMIT','3')
    fake_api['follow_params']=params
    run=agent.review('SME1091',store.default_record('SME1091'),True)
    a,b=run['board']['stress']['trials']
    assert a['mode']=='GPT' and b['mode']=='FORMAT' and not stress.same_test(a['params'],b['params'])
    assert store.usage()['calls']==3


def test_stop_before_extra_call(sandbox,monkeypatch):
    r=sandbox('rm')
    r.post('/api/open',json=dict(id='SME0009'))
    ticket=execute(r,3,True)[-1]['ticket']
    def stop(payload,live):
        assert act(r,'analysis/cancel').is_success
        return dict(mode='GPT',stress=stress.scenario(21,3),question='')
    monkeypatch.setattr(agent,'plan',stop)
    assert advance(r,4,ticket,live=True).status_code==409
    assert not store.get('SME0009').get('run')


def test_report_and_chat_are_current_rm_only(sandbox):
    r=sandbox('rm')
    c=sandbox('sme0009')
    start=r.post('/api/open',json=dict(id='SME0009')).json()
    assert not start.get('run')
    steps=execute(r)
    run=steps[-1]['current']['run']
    s=run['board']['stress']
    assert steps[3]['data']['trials']==s['trials']
    assert 'business' not in start and steps[-1]['current']['business']==dict(months=180,staff=92)
    assert 'business' not in c.get('/api/current').json()
    move=run['board']['deferOnly']
    assert (move['first'],move['firstBalance'])==(8,-4448312000)
    assert (move['low'],move['minimum'])==(9,-4460055000)
    for test in [*run['board']['risks'],*s['trials'],s['worst']]:
        assert len(test['cash'])==26 and min(test['cash'])==test['minimum']
        assert test['cash'].index(test['minimum'])+1==test['week']
        assert sum(v<0 for v in test['cash'])==test['negative']
    assert steps[-1]['data']['boundaryCount']==104
    assert s['reference']=='plan' and s['worst']['minimum']==-15552793816
    assert s['worst']['gap']==steps[-1]['current']['reviews'][-1]['risk']
    question='Kịch bản nào tệ nhất?'
    v=act(r,'chat',question=question).json()
    assert engine.money(s['worst']['gap']) in v['text'] and v['tool']=='challenge'
    assert engine.money(s['worst']['gap']) not in act(c,'chat',question=question).text
    r.post('/api/open',json=dict(id='SME0009'))
    assert 'Bắt đầu suy luận' in act(r,'chat',question=question).json()['text']
    assert store.usage()['calls']==0


def test_replay_real_parameters():
    i='SME0009'
    f,b,l=load(i)
    trials=[l.simulate(stress.scenario(21,1,failure=fail)) for fail in ('due','none')]
    for t in trials:t.update(title=stress.describe(t,l.terms),mode='GPT')
    s=stress.report(f,b,l,trials)
    assert s['priority']==0 and [t['first'] for t in trials]==[4,21]
    assert trials[0]['minimum']==trials[1]['minimum']==-5668028816
    assert trials[0]['gap']==trials[1]['gap']==6013876816
    assert s['worst']['gap']==15898641816
    assert 'Âm từ tuần 4' in stress.answer(s)['text']
