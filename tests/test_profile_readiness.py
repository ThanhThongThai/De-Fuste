"""Use the production API with a disposable store. No provider connection."""
import json
import pytest
from test_review import sandbox, act
from test_live_conversation import production
from agents import agent
from database import store
from finance import engine
from intake import readiness, interview
from radar import monitor


def opened(login, case='SME1339', name='rm'):
    c=production(login(name))
    assert c.post('/api/open',json={'id':case}).is_success
    return c


def current(client):
    return client.get('/api/current').json()


@pytest.mark.parametrize('case,route,n',[
    ('SME0009','incomplete',3),('SME1091','incomplete',3),
    ('SME0007','available',5),('SME1339','incomplete',3),('SME1319','incomplete',None)])
def test_document_readiness_does_not_run_a_forecast(sandbox,case,route,n,monkeypatch):
    c=opened(sandbox,case)
    def fail(*args,**kw):pytest.fail('readiness triggered AI or full analysis')
    monkeypatch.setattr(agent,'plan',fail)
    old=store.get(case)
    with monkeypatch.context() as patch:
        patch.setattr(engine,'analysis',fail)
        x=current(c)
    p=x['profileCheck']
    assert p['route']==route and p['total']==len(x['docs'])
    assert p['available']==sum(d['state']=='co_san' for d in x['docs'])
    if n is not None:assert p['available']==n
    assert p['locked']==(route=='intake')
    if not p['portal']:
        assert {'sao_ke','bctc'} <= set(p['missing'])
        assert monitor.screen(case,old)
    assert store.get(case)==old
    assert not p['locked']
    if case=='SME1339':
        assert act(production(sandbox('sme1339')),'v6/interview',action='start',checked=True,live=True).is_success
        x=current(c)
        assert x['profileCheck']['locked']
        assert not {'cash','open','need','financials','run','signal','products'} & x.keys()
        assert not monitor.screen(case,store.get(case))
        assert act(c,'review').status_code==409
        assert act(c,'desk',question='Analyze cash',live=True).status_code==409
        assert act(c,'adjust',kind='expense',week=2,amount=120).status_code==409
        assert act(c,'draft').status_code==409


def test_route_follows_source_not_id_or_number_of_documents(monkeypatch):
    for case,other in [('SME0009','SME1339'),('SME1339','SME0009')]:
        with monkeypatch.context() as m:
            m.setitem(engine.DOCS,case,engine.DOCS[other])
            st=store.default_record(case)
            assert not readiness.locked(case,st)
            st['intake']={'status':'active'}
            assert readiness.locked(case,st)==(other=='SME1339')
            assert readiness.inspect(case,st)['available']==3
    assert readiness.locked(store.NEW_INTAKE,{'intake':{'status':'reviewed'}})
    assert readiness.inspect(store.NEW_INTAKE,{'consent':True}) is None


def test_request_receipt_and_check_cannot_bypass_submission(sandbox):
    r=opened(sandbox)
    s=production(sandbox('sme1339'))
    assert act(s,'v6/interview',action='start',checked=True,live=True).is_success
    assert 'profileCheck' not in current(s)
    assert act(s,'documents',code='sao_ke',action='request').status_code==403
    assert act(r,'documents',code='sao_ke',action='request').is_success
    assert next(d['state'] for d in current(s)['docs'] if d['code']=='sao_ke')=='requested'
    assert act(s,'documents',code='sao_ke',action='submit').is_success
    p=current(r)['profileCheck']
    assert p['pending']==['sao_ke'] and p['available']==3
    assert act(s,'documents',code='sao_ke',action='verify').status_code==403
    assert act(r,'documents',code='sao_ke',action='verify').is_success
    p=current(r)['profileCheck']
    assert p['available']==4 and p['locked'] and p['missing']==['bctc']
    assert act(r,'review').status_code==409
    assert act(s,'consent',give=False).is_success
    assert not {'docs','profileCheck'} & current(r).keys()
    assert act(r,'documents',code='bctc',action='request').status_code==403


def test_profile_assistant_binds_only_current_checks(sandbox,monkeypatch):
    r=opened(sandbox)
    s=production(sandbox('sme1339'))
    assert act(s,'v6/interview',action='start',checked=True,live=True).is_success
    before=store.get('SME1339')
    params=dict(question='Which documents are missing? ZuluSecret',live=True,profileOnly=True)
    assert act(s,'v6/chat',**params).status_code==403
    assert act(r,'v6/chat',**dict(params,live=False)).status_code==422
    assert act(r,'v6/chat',**dict(params,question='Open SME0009')).status_code==422
    def plan(payload,live,**kwargs):
        assert live and all(v not in json.dumps(payload) for v in ('ZuluSecret','SME1339','Bình Minh','51654000'))
        return dict(mode='GPT',**kwargs['validate'](dict(primary='documents',secondary='cash_evidence'),payload))
    monkeypatch.setattr(agent,'plan',plan)
    result=act(r,'v6/chat',**params)
    assert result.json()['checks']==['documents','cash_evidence']
    assert store.get('SME1339')==before
    def invalid(payload,live,**kw):
        with pytest.raises(ValueError):
            kw['validate'](dict(primary='forecast',secondary='none'),payload)
        return dict(mode='FORMAT')
    monkeypatch.setattr(agent,'plan',invalid)
    assert act(r,'v6/chat',**params).status_code==503
    def stale(payload,live,**kw):
        assert act(s,'consent',give=False).is_success
        return plan(payload,live,**kw)
    monkeypatch.setattr(agent,'plan',stale)
    assert act(r,'v6/chat',**params).status_code==403


def test_normal_chat_does_not_pass_profile_flag_to_financial_desk(sandbox,monkeypatch):
    from chat import desk
    r=opened(sandbox)
    params=dict(question='Check the funding gap',live=True)
    assert act(production(sandbox('sme1339')),'v6/interview',action='start',checked=True,live=True).is_success
    assert act(r,'v6/chat',**params).status_code==409
    assert act(r,'v6/chat',**params,profileOnly=1).status_code==422
    assert r.post('/api/open',json={'id':'SME0009'}).is_success
    def stop(u,b):
        assert b.deep and 'profileOnly' not in b.model_dump()
        from fastapi import HTTPException
        raise HTTPException(503,'desk probe')
    monkeypatch.setattr(desk,'start',stop)
    assert act(r,'v6/chat',**params).json()['detail']=='desk probe'


def test_unlinked_form_and_stale_checks_never_call_ai(sandbox,monkeypatch):
    r=opened(sandbox,store.NEW_INTAKE)
    monkeypatch.setattr(agent,'plan',lambda *a,**k:pytest.fail('unexpected model call'))
    assert not current(r).get('profileCheck')
    params=dict(question='Which documents are missing?',live=True,profileOnly=True)
    assert act(r,'v6/chat',**params).status_code in (403,409)
    x=r.post('/api/open',json={'id':'SME1339'}).json()
    assert act(r,'documents',action='request',code='sao_ke').is_success
    assert r.post('/api/v6/chat',json=dict(params,id=x['id'],rev=x['rev'])).status_code==409


def test_new_customer_directory_has_no_financial_row_or_cross_role_data(sandbox):
    from test_interview import perform
    rm,restricted,owner=map(sandbox,('rm','rm-vpb','khachmoi'))
    def slot():
        return rm.get('/api/updates?notify=true').json()['newCustomer']
    assert rm.get('/api/me').json()['newCustomer']==slot()==dict(id=store.NEW_INTAKE,phase='idle')
    assert perform(owner,'start',checked=True).is_success
    assert slot()==dict(id=store.NEW_INTAKE,phase='active')
    assert 'newCustomer' not in restricted.get('/api/updates?notify=true').json()
    assert 'newCustomer' not in restricted.get('/api/me').json()
    assert 'newCustomer' not in owner.get('/api/me').json()
    assert len(rm.get('/api/portfolio').json())==1350
    assert store.NEW_INTAKE not in rm.get('/api/updates').json()
    assert perform(owner,'stop').is_success
    assert slot()==dict(id=store.NEW_INTAKE,phase='idle')
