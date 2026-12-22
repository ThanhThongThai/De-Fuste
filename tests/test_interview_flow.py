"""Readiness is a business checkpoint. It never disables the customer's composer."""
import copy
from test_review import sandbox,act
from test_exchange import pair
from test_interview import answer,perform
from intake import business_context as bc, interview as iv
from database import store
from intake import reports


def linked():
    return bc.snapshot(iv.THIN,store.default_record(iv.THIN))


def tell(x,text):
    return iv.response(x,text,False,profile=linked())[0]


def test_long_dialogue_and_manual_submission(sandbox):
    rm,s=pair(sandbox,iv.THIN)
    assert perform(s,'start',checked=True).is_success
    answer(s,'Tôi muốn vay 200 triệu để mở quán cafe')
    for _ in range(42):
        v=answer(s,'Xin chào')
    assert v['canContinue'] and len(v['events'])==43 and v['status']=='active'
    assert 'need' in v['facts'] and 'bill' not in v['facts']
    v=answer(s,'Tổng chi phí mở quán 300 triệu, tôi có sẵn 100 triệu')
    assert v['ownPreview']['gap']==200000000
    assert v['missing'] and 'reports' not in v
    assert perform(s,'submit',checked=False).status_code==409
    assert perform(s,'submit',checked=True).is_success
    assert perform(s,'answer',text='Xin chào').status_code==409
    record=act(rm,'interview/report',version=1).json()
    assert record['count']==44 and reports.verify(iv.THIN,store.get(iv.THIN)['intake'])
    assert perform(s,'resume',checked=True).is_success
    assert len(answer(s,'Xin chào')['events'])==45


def test_redirect_from_old_unproductive_thread():
    p=linked()
    x=iv.new(p)
    x.update(asked='repayment',counts={'bill':2,'costType':1,'repayment':1},deferred=['costType'],
             facts=dict(specialty='Quán cà phê',activity='Ăn uống',fundingActivity='Ăn uống',relationship=bc.ADDED,
                        purpose=bc.STARTUP,need=140000000,cash=160000000,due='2026-12-20'))
    for q in ['Vì sao phải hỏi?', 'Tôi chưa hiểu câu hỏi này', 'Bạn giải thích được không?']:
        x=tell(x,q)
    saved=copy.deepcopy(x)
    v=iv.view(iv.THIN,dict(store.default_record(iv.THIN),intake=x),False)
    assert 'tổng số phải chi' in v['guide'] and x==saved
    x=tell(x,'300 triệu')
    assert x['facts']['bill']==300000000 and x['asked']=='costType'
    x=tell(x,'cả hai')
    assert x['asked']=='repayment'
    x=tell(x,'thu từ dịch vụ cũ')
    assert x['asked']=='debt'
    x=tell(x,'không có khoản vay')
    assert x['status']=='ready' and not iv.missing(x['facts'],p)
    y=tell(x,'Tôi nhầm, tổng chi phí mở quán là 350 triệu')
    assert y['facts']['bill']==350000000 and y['facts']['cash']==160000000
    assert y['events'][:-1]==x['events']


def test_review_can_be_edited_by_chat(sandbox):
    r,s=pair(sandbox,iv.THIN)
    perform(s,'start',checked=True)
    for msg in ['Mình muốn vay 200 triệu để mở quán cafe','chuyển hẳn','cả hai','300 triệu','20/12','100 triệu','tiền bán hàng tại quán mới','không có khoản vay']:
        v=answer(s,msg)
    assert v['status']=='ready' and v['reviewState']=='verify' and v['attention']
    v=answer(s,'Tôi nhầm, tiền sẵn có là 130 triệu')
    assert v['ownPreview']['gap']==170000000 and v['canContinue'] and v['status']!='submitted'
    assert not store.get(iv.THIN)['intake'].get('reports')
    assert act(r,'interview',action='answer',text='Sửa lại 90 triệu').status_code==403


def test_old_limit_does_not_lock_or_complete_a_case():
    p=linked()
    x=iv.new(p)
    for _ in range(40):x=tell(x,'Xin chào')
    x.update(status='ready',pauseReason='limit',asked='',prompt='')
    v=iv.view(iv.THIN,dict(store.default_record(iv.THIN),intake=x),False)
    assert v['canContinue'] and v['reviewState']=='partial' and v['missing']
    assert len(tell(x,'Tôi cần trả lương 120 triệu')['events'])==41


def test_unverified_claims_survive_review():
    x=iv.new(linked())
    x.update(status='ready',facts=dict(purpose='Vận hành',need=30000000,bill=40000000,cash=10000000,
        due='2026-12-05',incoming=30000000,payday='2026-12-12',source=bc.ORAL,debt=0))
    path=iv.interview_path(x,linked())
    assert not path['pending'] and any('chứng từ' in v for v in path['flags'])
    assert any('7 ngày' in v for v in path['flags'])
