"""Consent, evidence, immutable submissions and RM review in disposable databases."""
import json
import pytest
from agents import agent
from finance import engine
from intake import interview
from database import store
from test_review import act, sandbox
from test_exchange import pair
from test_interview import FIRST, NEXT, perform, answer
from test_intake_routes import newcomer


def report(r, version=1, **kw):
    return act(r, 'interview/report', version=version, **kw)


def sheet(sandbox):
    r, s = pair(sandbox, interview.THIN)
    assert perform(s, 'start', checked=True).is_success
    answer(s, FIRST)
    answer(s, NEXT)
    assert perform(s, 'submit', checked=True).is_success
    return r,s


def test_verified_figures_and_privacy(sandbox, monkeypatch):
    monkeypatch.setattr(agent, 'plan', lambda *a, **k: pytest.fail('No extra model calls'))
    r,s = sheet(sandbox)
    assert 'report' not in s.get('/api/current').json()['intake']
    assert report(s).status_code == 403
    assert s.get('/api/history').status_code == 403
    assert report(r,2).status_code == 404
    q = report(r).json()
    assert q['live'] and not q['reviewed'] and q['route'] == 'partial'
    assert q['fields']['cash']['turn'] == 1 and q['fields']['bill']['turn'] == 2
    assert q['metrics']['gap']['turns'] == [1,2]
    assert q['metrics']['gap']['display'] == '235.000.000 đ'
    assert q['metrics']['lag']['display'] == 'Thu sau 24 ngày'
    assert q['metrics']['difference']['display'] == '5.000.000 đ'
    assert q['steps'][0]['key'] == 'difference'
    assert not any(x in json.dumps(q) for x in ['51654000','51.654.000','286.954.000','286954000'])
    assert report(r, printing=True).json() == q
    assert len(q['hash']) == 64 and q['previous'] is None
    assert act(r,'review').status_code == 409
    log = r.get('/api/history').json()
    for key in ('Chuyển phiếu','Tạo bản tổng hợp','Xem bản tổng hợp','Yêu cầu in bản tổng hợp'):
        assert any(x['action']==key and q['hash'][:12] in x['info'] for x in log)
    assert not any(x in json.dumps(log) for x in ['235.000.000','240000000','52.000.000',FIRST,NEXT])


def test_v2_needs_customer_confirmation_and_preserves_v1(sandbox):
    r,s = sheet(sandbox)
    old = report(r).json()
    assert perform(s,'submit',checked=True).status_code == 409
    assert perform(r,'follow',topic='cash').is_success
    assert not report(r).json()['live']
    assert perform(s,'submit',checked=True).status_code == 409
    assert perform(r,'review',checked=True).status_code == 409
    answer(s, 'Tôi nhầm, có sẵn 47 triệu.')
    assert report(r,2).status_code == 404
    assert perform(s,'submit',checked=True).is_success
    assert report(r).json() == {**old, 'live':False}
    q = report(r,2).json()
    assert q['previous']==old['hash'] and q['hash']!=old['hash']
    assert q['fields']['cash']['turn']==3 and q['changes'][0]['old']=='52.000.000 đ'
    assert q['metrics']['gap']['display']=='240.000.000 đ' and 'difference' not in q['metrics']
    assert q['trail'][-1]['edits'][0]['value']=='47.000.000 đ'
    assert perform(r,'review',checked=True).is_success
    reviewed = report(r,2).json()
    assert reviewed['reviewer']=='rm' and reviewed['reviewed'] and reviewed['hash']==q['hash']
    assert not s.get('/api/current').json()['sent']
    assert act(r,'review',live=False).is_success
    doc=act(r,'draft',mix=True).json()['draft']
    assert q['hash'][:12] in doc['intakeStamp']
    assert act(r,'decision',action='send').status_code==409
    assert act(r,'decision',action='approve',checked=True).is_success
    assert act(r,'decision',action='send').is_success
    assert 'intakeStamp' not in s.get('/api/current').json()['sent']
    assert perform(s,'reset').is_success and report(r).status_code == 404
    assert store.get(interview.THIN)['intake'] is None
    assert all(any(x['action']==a and q['hash'][:12] in x['info'] for x in r.get('/api/history').json())
               for a in ('Rà soát phiếu','Duyệt nội dung tư vấn','Gửi vào cổng SME','Bắt đầu lại'))


def test_unlinked_no_reference_or_new_loan(sandbox):
    r,s = newcomer(sandbox)
    perform(s,'start',checked=True)
    answer(s,'Chị mới mở quán bún bò được 6 tháng.')
    answer(s,'Chị muốn nhập nguyên liệu.')
    answer(s,'Cần trả 80 triệu ngày 12/12, có sẵn 25 triệu')
    answer(s,'Khách trả ngay tại quán.')
    assert report(r).status_code==404
    assert perform(s,'submit').status_code==409
    assert perform(s,'submit',checked=True).is_success
    q=report(r).json()
    assert q['route']=='new' and q['link']=='unlinked' and not q['industry']
    assert q['metrics']['gap']['display']=='55.000.000 đ'
    assert all(x['status']=='declared' for x in q['checks'])
    assert q['steps'][0]['key']=='revenue'
    assert 'sổ' in q['steps'][0]['task']
    assert perform(r,'review',checked=True).json()['intake']['locked']
    assert act(r,'draft').status_code==409
    assert act(s,'consent',give=False).is_success
    assert report(r).status_code==403 and not store.get(store.NEW_INTAKE)['intake']
    assert 'report' not in r.get('/api/current').json()['intake']
    assert 'CIC' not in str(r.get('/api/history').json())


def test_stale_read_forbidden_and_mismatch_not_comparable(sandbox):
    r,s=pair(sandbox,interview.THIN)
    perform(s,'start',checked=True)
    answer(s,'Tôi phải trả 287 triệu ngày 10/12, có sẵn 300 triệu.')
    assert perform(s,'submit',checked=True).is_success
    q=report(r).json()
    assert q['metrics']['gap']['display']=='0 đ'
    assert any(x['field']=='bill' and x['status']=='unknown' for x in q['checks'])
    before=r.get('/api/current').json()
    checked=perform(r,'review',checked=True).json()
    assert all(x['label']!='Chi trọng yếu' for x in checked['intake']['compare'])
    assert r.post('/api/interview/report',json=dict(id=before['id'],rev=before['rev'],version=1)).status_code==409
    assert r.post('/api/interview/report',json=dict(id=store.NEW_INTAKE,rev=before['rev'],version=1)).status_code==409
    assert report(r,version=0).status_code==404


def test_known_partial_info_not_zero_filled(sandbox):
    r,s=pair(sandbox,'SME0007')
    perform(s,'start',checked=True)
    answer(s,'Tôi muốn vay khoảng 200 triệu')
    assert perform(s,'submit',checked=True).is_success
    q=report(r).json()
    assert q['route']=='known' and not q['metrics']
    assert 'Chưa tính được' in q['summary'] and q['fields']['need']['approx']
    assert len(q['steps'])>0
    assert perform(r,'follow',topic='bill').is_success
    assert perform(s,'stop').is_success
    assert report(r).status_code==404 and not store.get('SME0007')['intake']['events']


def test_sales_expenses_and_negative_lag():
    from intake import reports
    facts=dict(qty=150,price=40000,days=26,daily=3000000,rent=15000000,revenue=190000000,
               payday='2026-12-05',due='2026-12-12')
    rows=reports.calculations(facts,interview.derive(facts),reports.evidence(facts,[]))
    assert rows['sales']['display']=='156.000.000 đ' and rows['stock']['display']=='78.000.000 đ'
    assert rows['balance']['display']=='97.000.000 đ'
    assert set(rows['balance']['inputs'])=={'revenue','daily','days','rent'}
    assert rows['lag']['display']=='Thu trước 7 ngày' and rows['variance']['display']=='34.000.000 đ'


@pytest.mark.parametrize('target',['record','event','facts','trace','delete'])
def test_modified_record_blocks_read_and_review(sandbox,target):
    r,s=sheet(sandbox)
    state=store.get(interview.THIN)
    data=state['intake']
    if target=='record':data['reports'][0]['summary']='corrupt'
    if target=='event':data['events'][0]['text']='corrupt'
    if target=='facts':data['facts']['cash']=500
    if target=='trace':data['trace']['1']['basis']='corrupt'
    if target=='delete':data['reports']=[]
    with store.connect() as db:
        db.execute('update states set body=? where id=?',(store.dump(state),interview.THIN))
    assert r.get('/api/current').json()['intake']['report']['invalid']
    assert report(r).status_code==409
    assert perform(r,'review',checked=True).status_code==409
    assert act(s,'consent',give=False).is_success


def test_replay_legacy_without_side_effects(sandbox):
    r,s=sheet(sandbox)
    state=store.get(interview.THIN)
    for k in ('reports','sealed','session','trace'):
        state['intake'].pop(k)
    with store.connect() as db:
        db.execute('update states set body=? where id=?',(store.dump(state),interview.THIN))
    assert r.get('/api/current').json()['intake']['report']['version']==0
    q=report(r,0).json()
    assert not q['submitted'] and 'hash' not in q and q['summary']
    assert store.get(interview.THIN)==state
    assert perform(r,'review',checked=True).is_success
    assert report(r,0).json()['reviewer']=='rm'


def test_reference_update_keeps_frozen_report(sandbox,monkeypatch):
    r,s=sheet(sandbox)
    old=report(r).json()
    monkeypatch.setitem(engine.CASES[interview.THIN],'tien_kha_dung_vnd','0')
    assert r.get('/api/current').json()['intake']['report']['changed']
    assert report(r).json()=={**old, 'changed':True}
    assert perform(r,'review',checked=True).json()['intake']['compare'][0]['base']==0


def test_audit_links_exact_call_without_leaking_usage(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    perform(s,'start',checked=True)
    monkeypatch.setenv('VK_CALL_LIMIT','3')
    def simulated(*args,**kwargs):
        n=store.reserve('synthetic')
        store.finish(n,'FORMAT',127,29)
        return dict(mode='FORMAT')
    monkeypatch.setattr(agent,'plan',simulated)
    with store.trace_calls() as outside:
        earlier=store.reserve('other')
        store.finish(earlier,'GPT',15,20)
        z=perform(s,'answer',text='Chị mở quán bún bò, nhập thêm nguyên liệu.',live=True).json()
    assert z['intake']['fallback'] and outside==[earlier]
    assert 'trace' not in z['intake']
    assert perform(s,'submit',checked=True).is_success
    rec=store.get(store.NEW_INTAKE)['intake']['trace']['1']
    assert rec['result']=='FORMAT' and rec['calls']==[earlier+1] and len(rec['promptHash'])==64
    assert any('API '+str(earlier+1) in row['info'] for row in r.get('/api/history').json())
    assert 'calls' not in report(r).json()['trail'][0]
    assert store.usage()['calls']==2


def test_retailer_collection_mode_first(sandbox):
    r,s=newcomer(sandbox)
    perform(s,'start',checked=True)
    answer(s,'Chị mở quán bún bò được 6 tháng.')
    answer(s,'Chị muốn nhập nguyên liệu.')
    answer(s,'Cần trả 80 triệu ngày 12/12, có sẵn 25 triệu')
    assert perform(s,'submit',checked=True).is_success
    q=report(r).json()
    assert q['steps'][0]['key']=='collectionMethod'
    assert all('hợp đồng' not in x['task'] for x in q['steps'])
