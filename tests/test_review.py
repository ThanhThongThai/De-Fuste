"""Review v3. All scenarios use local math and a disposable state database."""
import os, sqlite3, shutil, tempfile
import pytest
from fastapi.testclient import TestClient

# Standalone execution also needs to be isolated before importing the app.
_tmp=tempfile.TemporaryDirectory()
os.environ.update(VK_PRIVATE=_tmp.name,OPENAI_API_KEY='',VK_CALL_LIMIT='0')
from finance import advisor
import app
from finance import engine
from radar import monitor
import settings
from database import store
from historical_api import archive

@pytest.fixture
def sandbox(monkeypatch,tmp_path):
    monkeypatch.setattr(settings,'PRIVATE',tmp_path)
    monkeypatch.setattr(settings,'DB',tmp_path/'new.sqlite')
    monkeypatch.setenv('VK_CALL_LIMIT','0')
    monkeypatch.setenv('OPENAI_API_KEY','')
    store.init()
    old={k:getattr(engine,k).copy() for k in engine.TABLES}
    prev=monitor._last
    creds=dict(x.split() for x in (tmp_path/'tai-khoan-demo.txt').read_text(encoding='utf-8-sig').splitlines()[1:])
    def login(name):
        client=TestClient(archive,headers={'x-von-kip':'1'})
        assert client.post('/api/login',json=dict(login=name,secret=creds[name])).is_success
        return client
    try:yield login
    finally:
        engine.ADJUSTMENTS.clear()
        engine.install(old)
        monitor._last=prev
        monitor.failed=False

def act(c,endpoint,**body):
    s=c.get('/api/current').json()
    return c.post('/api/'+endpoint,json=dict(id=s['id'],rev=s['rev'],**body))

def test_search_counterproposal():
    i='SME1091'
    a=advisor.finish(i,advisor.search(i),['due','refused','invalid','refused'])
    assert a['tested']==50 and a['valid']==10 and a['best']['total']==57409342
    assert a['order'][:2]==['due','refused'] and 'invalid' not in a['order']
    assert a['baseline']['total']==99437877
    assert a['joint']['kinds']==['due','refused'] and a['joint']['fallback']==a['baseline']
    assert a['joint']['gap']==2516748000
    assert a['best']['cap']==2815200000
    assert a['risks'][0]['fallback']['total']==70643082
    assert a['risks'][0]['gap']==536748000
    assert not a['risks'][1]['fallback']['face']
    assert min(a['curve'])>=engine.summary(i)['buffer']
    # The invoice is removed on its due date, including the already collected share.
    assert a['curve'][-1]==engine.summary(i)['cash'][-1]-a['best']['total']
    x=advisor.search(i,dict(defer=0))['options'][0]
    assert x['total']==engine.early_plan(i,2000*engine.M,100)['total']
    y=advisor.search(i,dict(defer=0,early=0,owner=5000))['options'][0]
    assert y['owner']==4035*engine.M and y['debt']==0
    assert all(not x['debt'] for x in advisor.search('SME0007',dict(owner=5000))['options'])
    assert not advisor.search('SME0024')['options'][0]['debt']
    assert advisor.search('SME0009')['options'][0]['unchecked']

def test_adjust_waits_for_review_and_undo(sandbox):
    r=sandbox('rm')
    sme=sandbox('sme1091')
    assert act(sme,'adjust',kind='income',week=1,amount=500).status_code==403
    assert act(r,'adjust',kind='income',week=27,amount=100).status_code==422
    assert act(r,'review',limits=dict(discount=301)).status_code==422
    v=act(r,'review',limits=dict(defer=0)).json()
    assert v['run']['version']=='vk-4.8'
    assert '70.643.082' in act(r,'draft',mix=True).json()['draft']['text']
    a=act(r,'decision',action='approve',checked=True).json()
    changed=act(r,'adjust',kind='expense',week=4,amount=500).json()
    assert changed['pendingAnalysis'] and not changed['run'] and 'need' not in changed
    assert changed['alert'] and not changed['alert']['seen'] and not changed['draft']
    assert act(r,'analysis/restore').status_code==409
    assert act(r,'ack').json()['alert']['seen']
    result=act(r,'review').json()
    assert result['need']==v['need']+500*engine.M
    engine.ADJUSTMENTS.clear()
    engine.invalidate()
    assert monitor.reload_snapshot(True)
    assert engine.summary(v['id'])['cash']==result['cash']
    assert not result['alert'] and result['run']['mode']=='LOCAL'
    assert not result['draft'] and not result['sent']
    assert result['run']['board']['limits']['defer']==0
    assert r.post('/api/decision',json=dict(id=a['id'],rev=a['rev'],action='send')).status_code==409
    assert act(r,'decision',action='send').status_code==409
    current=sme.get('/api/current').json()
    assert current['need']==result['need'] and all(k not in current for k in ('alert','run','changes'))
    assert sme.get('/api/updates').status_code==403
    assert act(r,'adjust',kind='undo').json()['pendingAnalysis']
    assert act(r,'review').json()['cash']==v['cash']
    assert not store.usage()['calls']
    assert act(r,'adjust',kind='undo').status_code==409

def test_monitor_real_source_copy(sandbox,monkeypatch,tmp_path):
    copy=tmp_path/'copy.db'
    shutil.copyfile(engine.DATA,copy)
    monkeypatch.setattr(engine,'DATA',copy)
    assert monitor.reload_snapshot(True)
    r=sandbox('rm')
    other=store.get('SME0009')['rev']
    old=act(r,'review').json()
    act(r,'draft')
    act(r,'decision',action='approve',checked=True)
    assert act(r,'decision',action='send').json()['sent']
    with sqlite3.connect(copy) as db:
        db.execute("UPDATE weekly_cashflow_forecast SET chi_ky_vong_vnd=chi_ky_vong_vnd+300000000 WHERE sme_id='SME1091' AND cast(tuan as int)=4")
    changed=r.get('/api/current').json()
    assert changed['pendingAnalysis'] and not changed['run'] and 'need' not in changed
    assert changed['alert'] and not store.get('SME1091')['sent']
    new=act(r,'review').json()
    assert new['need']==old['need']+300*engine.M and not new['sent']
    assert store.get('SME0009')['rev']==other
    assert monitor.reload_snapshot(True) and store.get(new['id'])['rev']==new['rev']
    with sqlite3.connect(copy) as db:
        db.execute("DELETE FROM weekly_cashflow_forecast WHERE sme_id='SME1091' AND cast(tuan as int)=4")
    assert r.get('/api/current').status_code==503
    assert engine.summary('SME1091')['need']==new['need']
    assert store.usage()['calls']==0

def test_chat_explains_current_mix(sandbox):
    r=sandbox('rm')
    act(r,'review')
    text='Giải thích tổ hợp dẫn đầu và phương án dự phòng nếu giả định thất bại.'
    answer=act(r,'chat',question=text).json()
    assert answer['tool']=='mix' and '57.409.342' in answer['text']
    assert 'phương án dự phòng' in answer['text'] and answer['grid']['rows']
    assert '57.409.342' not in act(sandbox('sme1091'),'chat',question=text).text
