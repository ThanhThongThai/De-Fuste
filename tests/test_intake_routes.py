"""Route by authorization and linked data. No live external calls."""
from collections import Counter
from pathlib import Path
import json
import pytest
from intake import business_context as bc
from finance import engine
from database import store
from intake import interview as iv
from test_review import sandbox,act
from test_exchange import pair
from test_interview import perform,answer
from test_interview_ai import mock_model


def newcomer(sandbox):
    s=sandbox('khachmoi')
    r=sandbox('rm')
    assert r.post('/api/open',json={'id':store.NEW_INTAKE}).is_success
    return r,s


def test_source_routes_and_account_evidence():
    profiles={i:bc.snapshot(i,store.default_record(i)) for i in engine.CASES}
    assert store.NEW_INTAKE not in profiles and len(profiles)==1350
    assert Counter(x['route'] for x in profiles.values())=={'partial':906,'known':444}
    assert sum(p['link']=='account' for p in profiles.values())==433
    assert profiles['SME1339']['route']=='partial' and profiles['SME1339']['link']=='account'
    assert profiles['SME0007']['route']=='known' and profiles['SME0007']['link']=='unknown'
    assert 'thay đổi' in bc.opening(profiles['SME0007'])
    assert profiles['SME0009']['route']=='partial'
    assert profiles['SME1339']['public']['months']==10
    assert 'ứng trước' in bc.opening(profiles['SME1339'])
    assert bc.snapshot('SME1339',dict(consent=False)) is None
    s=store.default_record('SME1339')
    s['docs'].update(sao_ke='received',bctc='checked')
    assert bc.snapshot('SME1339',s)['route']=='partial'
    s['docs']['sao_ke']='checked'
    assert bc.snapshot('SME1339',s)['route']=='known'


def test_same_message_different_context(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    rm,linked=pair(sandbox,'SME1339')
    data=json.loads((Path(__file__).resolve().parents[1]/'docs'/'kiem-thu-api-44.json').read_text(encoding='utf8'))
    turns=data['turns']
    seen=mock_model(monkeypatch,[t['returned'] for t in turns])
    assert turns[0]['message']==turns[1]['message']
    for n,(manager,client) in enumerate([(r,s),(rm,linked)]):
        t=turns[n]
        header=perform(client,'start',checked=True).json()['intake']
        response=perform(client,'answer',text=t['message'],live=True).json()['intake']
        assert response['origin']=='online' and response['prompt']==t['question']
        assert seen[n]==t['request']
        check=manager.get('/api/current').json()['intake']
        assert 'basis' not in response and 'checks' not in response
        if n==0:
            assert check['route']=='new' and 'profile' not in check
            assert 'bán hàng' in header['prompt'] and 'sectorCheck' not in seen[0]['allowed']
            assert check['checks'][0]['status']=='declared'
            assert set(seen[0]['profile'])=={'intakeMode','reported','comparison'}
        else:
            assert check['route']=='partial' and 'dịch vụ cho doanh nghiệp' in header['prompt']
            assert seen[1]['allowed']==['sectorCheck']
            assert check['checks'][0]['status']=='conflict'
    assert len(seen)==2


def test_intake_only_consent_revision_and_no_fake_forecast(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    assert not s.get('/api/current').json()['consent']
    assert not r.get('/api/current').json()['consent']
    assert perform(s,'answer',text='Tôi bán phở').status_code==403
    assert perform(s,'start').status_code==422
    assert not store.get(store.NEW_INTAKE)['consent']
    assert perform(r,'start',checked=True).status_code==403
    assert act(s,'consent',give=True).status_code==422
    assert perform(s,'start',checked=True).is_success
    stale=s.get('/api/current').json()
    assert stale['consent'] and stale['intake']['locked']
    answer(s,'Chị mới mở quán bún bò được 6 tháng.')
    assert perform(s,'start',checked=True).status_code==409
    assert s.post('/api/interview',json=dict(id=stale['id'],rev=stale['rev'],action='answer',text='Vay 30 triệu')).status_code==409
    answer(s,'Chị muốn nhập nguyên liệu')
    answer(s,'Cần trả 80 triệu ngày 12/12, có sẵn 25 triệu')
    latest=answer(s,'Khách trả ngay tại quán.')
    assert 'ngày nào' not in latest['prompt'] and 'đơn' in latest['prompt']
    rm=r.get('/api/current').json()['intake']
    assert rm['metrics']['gap']['value']==55000000
    assert rm['facts']['tradingAge']['display']=='6 tháng'
    assert all(x['status']=='declared' for x in rm['checks'])
    assert perform(s,'submit',checked=True).is_success
    assert perform(r,'follow',topic='debt').is_success
    answer(s,'Không vay')
    assert perform(s,'submit',checked=True).is_success
    checked=perform(r,'review',checked=True).json()
    assert checked['intake']['locked'] and checked['intake']['compare']==[]
    for client in (s,r):
        current=client.get('/api/current').json()
        assert all(k not in current for k in ('need','cash','products','open','docs','sent'))
        assert act(client,'chat',question='Khi nào tôi thiếu tiền?').status_code==409
    assert act(r,'review',live=False).status_code==409
    assert act(r,'draft').status_code==409
    assert perform(s,'reset').is_success
    assert not s.get('/api/current').json()['consent']
    assert not store.get(store.NEW_INTAKE)['intake']


def test_new_case_separate_and_revocable(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    assert store.NEW_INTAKE not in [x['id'] for x in r.get('/api/portfolio').json()]
    assert len(r.get('/api/portfolio?group=demo').json())==4
    assert store.NEW_INTAKE not in r.get('/api/export.csv').text
    assert s.post('/api/open',json={'id':'SME1339'}).status_code==404
    for login in ('sme1339','rm-vpb'):
        assert sandbox(login).post('/api/open',json={'id':store.NEW_INTAKE}).status_code==404
    assert perform(s,'start',checked=True).is_success
    seen=mock_model(monkeypatch,[])
    a=perform(s,'answer',text='Bạn biết gì về tôi?',live=True).json()['intake']
    assert a['origin']=='profile' and 'chỉ biết' in a['prompt'] and not seen
    answer(s,'Tôi bán phở')
    assert act(s,'consent',give=False).is_success
    assert not r.get('/api/current').json()['intake']['facts']
    assert perform(s,'start',checked=True).is_success
    assert not r.get('/api/current').json()['intake']['events']
    assert perform(s,'stop').is_success and not store.get(store.NEW_INTAKE)['consent']


def test_new_cannot_claim_existing_data(sandbox,monkeypatch):
    _,s=newcomer(sandbox)
    perform(s,'start',checked=True)
    mock_model(monkeypatch,[dict(focus='purpose',items=[],question='Theo hồ sơ đã có, chị định chi khoản gì?',basis='Cần làm rõ mục đích của khoản chi.')])
    x=perform(s,'answer',text='Chị bán phở',live=True).json()['intake']
    assert x['origin']=='fallback' and 'hồ sơ' not in x['prompt']


def test_new_role_is_idempotent(sandbox):
    _,s=newcomer(sandbox)
    perform(s,'start',checked=True)
    answer(s,'Tôi bán phở')
    before=store.get(store.NEW_INTAKE)
    store.init()
    assert store.get(store.NEW_INTAKE)==before
    assert sandbox('khachmoi').get('/api/current').json()['intake']['facts']['activity']['display']=='Ăn uống'


def test_link_metadata_upgrade_preserves_reviews_and_conversations(sandbox,monkeypatch,tmp_path):
    import sqlite3, shutil
    from radar import monitor
    dbfile=tmp_path/'casebook.sqlite'
    shutil.copyfile(engine.DATA,dbfile)
    monkeypatch.setattr(engine,'DATA',dbfile)
    assert monitor.reload_snapshot(True)
    r=sandbox('rm')
    act(r,'review',live=False)
    act(r,'draft')
    act(r,'decision',action='approve',checked=True)
    assert act(r,'decision',action='send').json()['sent']
    targets=['SME1339','SME1091','SME0007','SME0009']
    before={i:store.get(i) for i in targets}
    with store.connect() as db:
        for i in targets:
            fields=[store.digest(store.dump(engine.PRODUCTS))]+[getattr(engine,k).get(i,[]) for k in ('CASES','WEEKS','DOCS','AR','AP','ORDERS','MONTH')]
            if i in ('SME1091','SME0009'):fields.append(engine.LINKS.get(i,[]))
            db.execute('update fingerprints set stamp=? where id=?',(store.digest(store.dump(fields)),i))
    with sqlite3.connect(dbfile) as db:
        db.execute("update bank_accounts set ngan_hang='Khác' where sme_id in ('SME1091','SME1339')")
    assert monitor.reload_snapshot(True)
    assert monitor.reload_snapshot(True)
    assert 'SME1091' not in engine.LINKS
    assert all(store.get(i)==before[i] for i in targets)
    with sqlite3.connect(dbfile) as db:
        db.execute("update weekly_cashflow_forecast set chi_ky_vong_vnd=chi_ky_vong_vnd+10000000 where sme_id='SME1091' and tuan='1'")
    assert monitor.reload_snapshot(True)
    assert store.get('SME1091')['rev']==before['SME1091']['rev']+1
    assert store.get('SME1091')['alert'] and not store.get('SME1091')['sent']
    assert store.get('SME1339')==before['SME1339']
