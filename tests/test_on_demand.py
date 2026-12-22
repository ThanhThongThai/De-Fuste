"""Opening, polling and history must not execute financial tools."""
import pytest
from agents import agent
from finance import analysis_tools, engine
from radar import monitor
from database import store
from test_review import sandbox, act
from test_journey import execute, advance
from test_exchange import pair, send


def raw(c):
    assert c['pendingAnalysis'] and not c['run'] and not c['reviews']
    assert not set(c).intersection({'need','first','cash','flow','expense','loss','products',
                                    'decision','financials','board','alertMetrics','deficit','buffer'})
    assert 'assessment' not in c['exchange']


def forbid(*args,**kwargs):
    pytest.fail('Automatic analysis or cached result lookup')


def test_portfolio_open_poll_adjust_and_history_are_read_only(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1091')
    with monkeypatch.context() as m:
        for n in ('compute_forecast','compute_analysis','analysis','summary','forecast'):
            m.setattr(engine,n,forbid)
        for n in ('choose_tool','plan','review','search_options'):
            m.setattr(agent,n,forbid)
        m.setattr(engine,'invalidate',lambda:None)
        with store.connect() as db:db.execute('DELETE FROM fingerprints')
        assert monitor.reload_snapshot(True)
        for path in ('/api/portfolio','/api/export.csv','/api/updates','/api/analysis/history'):
            assert r.get(path).is_success
        for i in ('SME0009','SME0007','SME1091'):
            raw(r.post('/api/open',json={'id':i}).json())
            raw(r.get('/api/current').json())
        assert s.get('/api/current').json()['pendingAnalysis']
        raw(act(r,'adjust',kind='expense',week=2,amount=20).json())
        assert act(r,'draft').status_code==409
        assert act(r,'analysis/restore').status_code==409
        assert not store.usage()['calls']


def test_explicit_only_once_per_run_and_no_reuse(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1091')
    second=sandbox('rm')
    calls=[]
    original=engine.compute_forecast
    def fresh(i):
        calls.append(i)
        return original(i)
    monkeypatch.setattr(engine,'compute_forecast',fresh)
    for name in ('analysis','summary'):
        cached=getattr(engine,name)
        def no_cache(*args,**kwargs):forbid()
        no_cache.__wrapped__=cached.__wrapped__
        monkeypatch.setattr(engine,name,no_cache)
    a=execute(r)[-1]['current']
    assert calls==['SME1091']
    assert 'products' in r.get('/api/current').json()
    raw(second.get('/api/current').json())
    raw(r.post('/api/open',json={'id':a['id']}).json())
    raw(r.get('/api/current').json())
    assert r.get('/api/analysis/history').json()['reviews']==a['reviews']
    assert act(r,'analysis/restore').json()['run']==a['run']
    assert act(s,'analysis/restore').status_code==403
    assert s.get('/api/analysis/history').status_code==403
    assert calls==['SME1091']
    b=execute(r)[-1]['current']
    assert b['run']['key']!=a['run']['key'] and b['need']==a['need']
    assert calls==['SME1091']*2
    raw(act(r,'adjust',kind='expense',week=4,amount=500).json())
    assert act(r,'analysis/restore').status_code==409
    assert execute(r)[-1]['current']['need']==a['need']+500*engine.M
    assert calls==['SME1091']*3


def test_model_calls_precede_tool_and_follow_search(sandbox,monkeypatch):
    r,_=pair(sandbox,'SME1091')
    steps=[]
    orig=analysis_tools.execute
    def pick(payload,live):
        assert live and 'SME1091' not in str(payload)
        steps.append('choose')
        return dict(name='forecast_payments',mode='GPT')
    def execute_tool(i,route):
        steps.append('calculate')
        return orig(i,route)
    def reflect(payload,live):
        steps.append('reflect')
        assert live and payload['search']['tested']==50
        assert payload['observation']['week'] and payload['observation']['expense']>0
        return dict(mode='GPT',question='Khi nào sẽ thu được tiền?',sequence=['due','short'],focus='timing')
    monkeypatch.setattr(agent,'choose_tool',pick)
    monkeypatch.setattr(analysis_tools,'execute',execute_tool)
    monkeypatch.setattr(agent,'plan',reflect)
    run=execute(r,live=True)[-1]['current']['run']
    assert steps==['choose','calculate','reflect']
    assert run['diagnostic']['name']=='forecast_payments'
    assert run['board']['order'][:2]==['due','short']


def test_cancel_or_switch_while_selecting_tool(sandbox,monkeypatch):
    r,_=pair(sandbox,'SME1091')
    def pick(payload,live):
        assert advance(r,1,live=True).status_code==409
        assert act(r,'analysis/cancel').is_success
        return dict(name='forecast_payments',mode='GPT')
    monkeypatch.setattr(agent,'choose_tool',pick)
    monkeypatch.setattr(engine,'compute_forecast',forbid)
    assert advance(r,1,live=True).status_code==409
    raw(r.get('/api/current').json())


def test_no_silent_review_after_accept(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1091')
    first=execute(r)[-1]['current']
    monkeypatch.setattr(agent,'review',forbid)
    monkeypatch.setattr(engine,'compute_forecast',forbid)
    assert send(s,'reply','early',reply=dict(choice='none')).is_success
    raw(send(r,'accept','early').json())
    assert r.get('/api/analysis/history').json()['reviews']==first['reviews']
