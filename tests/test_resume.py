"""Conversation regression for an existing household opening a cafe."""
import json
import pytest
from intake import business_context as bc
from finance import engine
from intake import interview as iv
from database import store
from test_review import sandbox,act
from test_exchange import pair
from test_interview import perform,answer
from test_interview_ai import mock_model
from test_intake_routes import newcomer


def linked():
    return bc.snapshot(iv.THIN,store.default_record(iv.THIN))


@pytest.mark.parametrize('drink',['cafe','cà phê','coffee','caphe','cà fê','café'])
def test_new_business_compared_with_own_record(drink):
    p=linked()
    x,_=iv.response(iv.new(p),'mình cần mở quán '+drink,False,profile=p)
    assert x['facts']['purpose']==bc.STARTUP and x['asked']=='sectorCheck'
    assert 'quán cà phê' in x['prompt'] and 'dịch vụ' in x['prompt']
    y,_=iv.response(x,'mở thêm thôi, vẫn làm dịch vụ',False,profile=p)
    assert y['facts']['relationship']==bc.ADDED and y['asked']=='costType'
    assert y['facts']['activity']=='Ăn uống' and y['facts']['specialty']=='Quán cà phê'
    assert p==linked()


def test_tenth_turn_still_asks_for_repayment():
    p=linked()
    x=iv.new(p)
    texts=['xin chào','Tôi là doanh nghiệp nào','mình cần mở quán cafe','mở thêm thôi, vẫn làm dịch vụ',
           'mua máy pha và nhập nguyên liệu','300 triệu','20/12/2026','160 triệu','140 triệu','thu từ dịch vụ cũ']
    for t in texts:
        x,_=iv.response(x,t,False,profile=p)
        assert x['status']=='active' and 'nghiệm thu' not in x['prompt']
    assert len(x['events'])==10 and x['asked']=='debt'
    assert x['facts']['repayment']=='Thu từ hoạt động hiện có'
    x,_=iv.response(x,'không vay',False,profile=p)
    assert x['status']=='ready' and not iv.missing(x['facts'],p)
    assert iv.derive(x['facts'])['gap']['value']==140000000


@pytest.mark.parametrize('said',['đã xác nhận nhưng chỉ bằng lời','bằng mồm','bằng miệng','chỉ nói miệng'])
def test_oral_is_not_a_signed_document(said):
    p=linked()
    x=iv.new(p)
    x.update(asked='serviceProof',facts={'incoming':20000000})
    y,_=iv.response(x,said,False,profile=p)
    assert y['facts']['source']==bc.ORAL and y['facts']['proof']==bc.ORAL
    assert not {'serviceProof','source'} & set(iv.candidates(y,y['facts'],p))
    assert 'bằng lời' in str(iv.insights(y['facts'],{}))


def test_resume_old_five_fields_and_retain_every_turn(sandbox):
    r,s=pair(sandbox,iv.THIN)
    assert perform(s,'start',checked=True).is_success
    for msg in ['Xin chào','Tôi cần vay vốn','Phải trả 300 triệu','Phải trả ngày 20/12/2026',
                'Có sẵn 160 triệu','Khách sẽ trả 20 triệu','Xin chào','Khách trả ngày 17/12/2026','Xin chào','Xin chào']:
        answer(s,msg)
    st=store.get(iv.THIN)
    old=st['intake']
    old.update(status='ready',asked='',prompt='',follow=False)
    old.pop('pauseReason',None)
    assert set(old['facts'])=={'bill','due','cash','incoming','payday'}
    with store.connect() as db:
        db.execute('update states set body=? where id=?',(store.dump(st),iv.THIN))
    v=s.get('/api/current').json()['intake']
    assert v['canContinue'] and v['missing'] and v['pauseReason']=='previous'
    assert perform(r,'resume').status_code==403
    v=perform(s,'resume').json()['intake']
    assert v['status']=='active' and v['events']==old['events'] and len(v['facts'])==5
    assert perform(s,'resume').status_code==409
    v=answer(s,'Mình mở quán cafe, khoản thu chỉ xác nhận bằng lời')
    assert v['facts']['source']['display']==bc.ORAL and 'quán cà phê' in v['prompt']
    v=answer(s,'Mình mở thêm thôi')
    assert 'nghiệm thu' not in v['prompt']
    assert perform(s,'submit',checked=True).is_success
    report=act(r,'interview/report',version=1).json()
    assert report['count']==12 and report['fields']['source']['turn']==11
    assert 'serviceProof' not in [q['key'] for q in report['steps']]
    assert any(x['action']=='Tiếp tục phỏng vấn' for x in r.get('/api/history').json())


def test_identity_is_local_only(sandbox,monkeypatch):
    r,s=pair(sandbox,iv.THIN)
    seen=mock_model(monkeypatch,[dict(items=[],focus='sectorCheck',question='Mình mở thêm quán cà phê hay chuyển hẳn từ dịch vụ sang bán cà phê ạ?',basis='Cần tách chi phí của quán.')])
    initial=perform(s,'start',checked=True).json()
    assert initial['name']==engine.ALIASES[iv.THIN] and initial['intake']['identity']['industry']=='Dịch vụ B2B'
    for msg in ['Bạn biết tôi là doanh nghiệp nào không','Hồ sơ của tôi là gì?']:
        result=perform(s,'answer',text=msg,live=True).json()['intake']
        assert result['origin']=='profile' and result['prompt'].count(engine.ALIASES[iv.THIN])==1
    assert not seen
    z=perform(s,'answer',text='Tôi định mở quán cafe',live=True).json()['intake']
    assert z['origin']=='online'
    assert seen[0]['allowed']==['sectorCheck']
    sent=json.dumps(seen,ensure_ascii=False)
    for x in [iv.THIN,engine.ALIASES[iv.THIN],engine.CASES[iv.THIN]['ten_doanh_nghiep']]:assert x not in sent
    assert act(s,'consent',give=False).is_success
    assert 'intake' not in s.get('/api/current').json()


def test_service_questions_rejected_in_coffee_context(monkeypatch):
    p=linked()
    x,_=iv.response(iv.new(p),'Mình cần mở quán cafe',False,profile=p)
    mock_model(monkeypatch,[dict(items=[],focus='costType',question='Bên thuê đã ký nghiệm thu chưa ạ?',basis='Đối chiếu ngày thu.')])
    y,mode=iv.response(x,'Tôi chuyển hẳn',True,profile=p)
    assert mode=='FORMAT' and 'nghiệm thu' not in y['prompt']
    assert y['facts']['relationship']==bc.CHANGED


def test_unlinked_stays_independent(sandbox):
    r,s=newcomer(sandbox)
    v=perform(s,'start',checked=True).json()['intake']
    assert 'identity' not in v
    z=answer(s,'Tôi là doanh nghiệp gì?')
    assert 'chỉ biết' in z['prompt'] and 'Bình Minh' not in z['prompt']
    z=answer(s,'Mình đang muốn mở quán cafe')
    assert 'dịch vụ' not in z['prompt'] and 'song song' not in z['prompt']
    assert z['facts']['purpose']['display']==bc.STARTUP


def test_owner_can_supplement_before_review_only(sandbox):
    r,s=pair(sandbox,iv.THIN)
    perform(s,'start',checked=True)
    answer(s,'Tôi phải trả 300 triệu ngày 20/12, có sẵn 160 triệu.')
    answer(s,'Khách sẽ trả 20 triệu ngày 17/12.')
    first=perform(s,'submit',checked=True).json()['intake']
    assert first['canReopen'] and len(first['facts'])==5
    rm_before=r.get('/api/current').json()
    frozen=act(r,'interview/report',version=1).json()
    assert perform(s,'resume').status_code==409
    assert perform(r,'resume',checked=True).status_code==403
    current=perform(s,'resume',checked=True).json()['intake']
    assert current['awaitingUpdate'] and current['facts']==first['facts']
    assert perform(s,'submit',checked=True).status_code==409
    assert r.post('/api/interview',json=dict(id=iv.THIN,rev=rm_before['rev'],action='review',checked=True)).status_code==409
    assert perform(r,'review',checked=True).status_code==409
    assert not act(r,'interview/report',version=1).json()['live']
    x=answer(s,'Mình cần mở quán cafe. Khoản thu mới được xác nhận bằng lời.')
    assert not x['awaitingUpdate'] and 'quán cà phê' in x['prompt']
    assert x['facts']['source']['display']==bc.ORAL
    assert all(x['facts'][k]==v for k,v in first['facts'].items())
    assert perform(s,'submit',checked=True).is_success
    second=act(r,'interview/report',version=2).json()
    assert second['previous']==frozen['hash']
    assert act(r,'interview/report',version=1).json()['hash']==frozen['hash']
    assert perform(r,'review',checked=True).is_success
    assert perform(s,'resume',checked=True).status_code==409
    assert not s.get('/api/current').json()['intake']['canReopen']
