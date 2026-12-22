"""Isolated production routes, with only the external model boundary simulated."""
import pytest
from test_review import sandbox,act
from test_exchange import pair
from test_agent6 import chat,packet
from test_live_conversation import provider,production
from database import store
from intake import deadlines
from agents import agent

def fixture(sandbox):
    r,s=map(production,pair(sandbox,'SME1339'))
    assert act(s,'v6/interview',action='start',checked=True,live=True).is_success
    return r,s

def send(s,q):
    res=chat(s,q)
    assert res.is_success,res.text[:180]
    return res.json()['intake']

def check_gap(r,expected):
    iv=r.get('/api/current').json()['intake']
    assert iv['metrics']['gap']['value']==expected
    assert 'need' not in iv['facts']
    data=act(r,'capacity',intakeOnly=True).json()['intake']
    assert data['need']==expected and data['requested'] is None
    return data

@pytest.mark.parametrize('phrase,display',[
    ('trong 2 tuần','trong 2 tuần'),('trong hai tuần','trong 2 tuần'),
    ('trong tuần này','trong tuần này'),('tuần sau','tuần sau'),
    ('sau 14 ngày','sau 14 ngày'),('3 ngày nữa','3 ngày nữa'),
    ('ngày mai','ngày mai'),('in 2 weeks','2 tuần nữa'),('this week','tuần này')])
def test_relative_vs_calendar(phrase,display):
    p=deadlines.extract(agent.norm('Hạn thanh toán là '+phrase),dict(asked='unclear',facts={}))
    assert p.updates['dueRelative']['display']==display

def test_deadline_corrections_and_rm_snapshot(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    packets=[
        packet('Bạn cần thanh toán [dueRelative]. Thiếu tạm tính [gap].',['bill','cash','incoming'],intent='statement'),
        packet('Cần thanh toán trong tuần.',intent='correction'),
        packet('Mình đã sửa hạn trả thành [dueRelative].',intent='correction'),
        packet('Khoản thiếu trước khi thu tiền là [gap].',intent='summary'),
        packet('Mình ghi lại ngày thanh toán [due].',['due'],intent='correction'),
        packet('Hạn mới là [dueRelative].',intent='correction')]
    seen=provider(monkeypatch,packets)
    a=send(s,'Phải trả tiền hàng 200 triệu trong tuần này. Trước hạn có sẵn 50 triệu, khách nợ 120 triệu chưa chốt ngày thu.')
    assert 'trong tuần này' in a['prompt']
    b=send(s,'Tôi nói trong 2 tuần, chứ không phải trong tuần này.')
    assert 'trong 2 tuần' in seen[1]['query'] and 'paymentWithinWeek' not in seen[1]['profile']
    assert 'trong 2 tuần' in b['prompt'] and 'trong tuần' not in b['prompt'] and '?' in b['prompt']
    assert 'due' not in b['facts'] and b['events'][-1]['edits'][0]['old']['kind']=='calendar'
    assert len(b['events'])==2
    d=check_gap(r,150_000_000)
    assert d['dueRelative']['count']==2 and d['dueRelative']['unit']=='week'
    assert d['due'] is d['payday'] is None and d['incoming']==120_000_000
    rm=r.get('/api/current').json()['intake']
    assert rm['facts']['dueRelative']['display']=='trong 2 tuần' and 'lag' not in rm['metrics']
    assert 'trong 2 tuần' in rm['rationale']['brief']['example']
    send(s,'Tóm tắt giúp tôi')
    assert seen[-1]['declared']['dueRelative']=='trong 2 tuần'
    c=send(s,'Đính chính ngày trả tiền hàng là 02/01/2027.')
    assert '02/01/2027' in c['prompt'] and 'dueRelative' not in c['facts']
    assert '02/01/2027' not in str(seen)
    assert check_gap(r,150_000_000)['due']=='2027-01-02'
    send(s,'Sửa lại hạn thanh toán thành sau 14 ngày.')
    assert check_gap(r,150_000_000)['due'] is None
    assert act(s,'v6/interview',action='submit',checked=True).is_success
    report=act(r,'interview/report',version=1).json()
    assert 'sau 14 ngày' in str(report) and '02/01/2027' in str(report)
    assert not packets

def test_relative_before_same_turn_amounts(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[packet('Tạm thiếu [gap].',['bill','cash','incoming'],intent='statement')])
    x=send(s,'Trong 2 tuần nữa tôi phải trả 200 triệu tiền hàng, trước hạn có 50 triệu. Khoản thu 120 triệu chưa rõ ngày về.')
    assert list(seen[0]['markers'].values())==['money']*3
    assert '2 tuần' in x['prompt'] and '150.000.000' in x['prompt']
    assert 'payday' not in x['facts'] and 'days' not in x['facts']
    assert check_gap(r,150_000_000)['dueRelative']['count']==2

def test_relative_receipt_and_ambiguous_date(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[packet('Mốc này áp dụng cho khoản thu hay khoản chi?',intent='clarification'),
        packet('Dự kiến nhận [incoming] [paydayRelative].',['incoming'],intent='statement'),
        packet('Bạn cần trả [dueRelative].',intent='statement')])
    a=send(s,'2 tuần nữa')
    assert not a['facts'] and '?' in a['prompt']
    b=send(s,'Bên mua trả 120 triệu sau 2 tuần')
    assert 'paydayRelative' in b['facts'] and 'dueRelative' not in b['facts']
    c=send(s,'Hạn thanh toán tiền hàng là ngày mai')
    assert 'ngày mai' in c['prompt'] and 'due' not in c['facts']
    assert 'lag' not in r.get('/api/current').json()['intake']['metrics']

SETUP='Tôi muốn mở quán cà phê, chưa có doanh thu. Dự tính chi phí setup 180 triệu đồng cộng thêm 45 triệu cho 3 tháng vận hành đầu tiên. Tiết kiệm 100 triệu nhưng tôi giữ lại 30 triệu dự phòng nên chỉ dùng được 70 triệu.'
CONTROL='Tổng chi dự toán để mở quán và duy trì ba tháng đầu là 225 triệu đồng. Tôi chỉ có 70 triệu đồng thực sự dùng được. Vậy còn thiếu bao nhiêu?'
DEBT='Tôi xin đính chính: hiện tôi không có khoản nợ nào. Ba triệu đồng mỗi tháng chỉ là mức tôi dự tính có thể dành để trả góp nếu vay, không phải khoản trả nợ hiện tại. Bạn ghi nhận giúp tôi nhé.'

def facts():
    return store.get('SME1339')['intake']['facts']

def test_shop_realistic_conversation_and_report(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[
        packet('Bạn cho mình biết tổng chi là bao nhiêu?',fields=['bill','goods','cash','other','need'],focus='bill',intent='statement'),
        packet('Mình không thấy số cụ thể. Bạn nhắc lại tổng chi được không?',focus='bill',intent='question'),
        packet('Lương [salary], sinh hoạt [home], trả nợ hiện tại [debt]. Dự tính trả góp [futurePayment].',
            fields=['wages','home','debt'],intent='statement')])
    x=send(s,SETUP)
    assert '155.000.000' in x['prompt'] and '225.000.000' in x['prompt'] and '?' not in x['prompt']
    assert 'gap' in seen[0]['canCalculate'] and 'bill' not in seen[0]['missing']
    assert 'tạm tính' in x['prompt'] and 'due' not in x['facts']
    assert 'days' not in x['facts'] and 'dueRelative' not in x['facts']
    assert facts()['revenueStatus']=='Chưa có doanh thu' and 'revenue' not in facts()
    assert facts()['operatingMonths']==3 and facts()['bill']==225_000_000
    assert facts()['savings']==100_000_000 and facts()['reserve']==30_000_000 and facts()['cash']==70_000_000
    y=send(s,'Vậy tôi còn thiếu bao nhiêu?')
    assert '155.000.000' in y['prompt'] and 'không thấy' not in y['prompt']
    z=send(s,'Lương của tôi 15 triệu/tháng, chi phí sinh hoạt 10 triệu/tháng. Tôi không có nợ hiện tại. 3 triệu/tháng là số tôi dự tính có thể trả góp nếu vay.')
    assert facts()['debt']==0 and facts()['futurePayment']==3_000_000
    assert facts()['salary']==15_000_000 and facts()['home']==10_000_000
    assert not {'wages','other','goods','need','revenue'} & set(facts())
    assert not seen[-1]['hypothetical'] and not any(v in str(seen) for v in ('180000000','45.000.000','70000000','SME1339'))
    d=check_gap(r,155_000_000)
    assert d['budget']['futurePayment']==3_000_000 and d['declaredDebt']==0
    assert d['usable']==70_000_000 and d['livingCosts']==10_000_000
    assert act(s,'v6/interview',action='submit',checked=True).is_success
    report=act(r,'interview/report',version=1).json()
    assert '155.000.000' in report['summary'] and '3.000.000' in report['summary']
    assert report['fields']['cash']['display']=='70.000.000 đ'
    assert report['fields']['debt']['display']=='0 đ'
    assert report['fields']['futurePayment']['display']=='3.000.000 đ'

def test_concise_total_then_word_amount_correction(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[packet('Khoản thiếu cho dự toán là [gap].',['bill','cash'],intent='question'),
        packet('Nợ hiện tại [debt], mức trả góp dự tính [futurePayment].',['debt'],accept=['debt'],intent='correction')])
    x=send(s,CONTROL)
    assert '155.000.000' in x['prompt'] and 'need' not in facts()
    y=send(s,DEBT)
    assert len(seen)==2 and not seen[1]['hypothetical']
    assert seen[1]['markers']=={'V0':'money'} and 'ba triệu' not in seen[1]['query']
    assert '3.000.000' in y['prompt'] and facts()['debt']==0 and facts()['futurePayment']==3_000_000
    check_gap(r,155_000_000)

def test_correct_wrong_cash_and_debt_in_one_turn(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[packet('Sẵn có [cash], trả nợ [debt].',['cash','debt']),
        packet('Mức thiếu theo dự toán là [gap].',fields=['debt','bill','cash','other'],accept=['debt'],intent='correction')])
    send(s,'Có sẵn 100 triệu, trả nợ cũ 3 triệu mỗi tháng.')
    assert facts()['cash']==100_000_000 and facts()['debt']==3_000_000
    x=send(s,'Đính chính: tôi không có nợ hiện tại, 3 triệu là mức trả dự kiến nếu vay, tổng chi 225 triệu, dùng được 70 triệu, dự phòng 30 triệu.')
    assert facts()['debt']==0 and facts()['futurePayment']==3_000_000
    assert facts()['cash']==70_000_000 and facts()['reserve']==30_000_000
    assert {v['key']:v['old'] for v in x['events'][-1]['edits']}['cash']==100_000_000
    check_gap(r,155_000_000)

@pytest.mark.parametrize('message,missing',[
    ('Dự kiến 180 triệu cho setup, có 100 triệu tiết kiệm.',{'bill','cash'}),
    ('Setup 180 triệu bao gồm vận hành 45 triệu. Dùng được 70 triệu.',{'bill'}),
    ('Chi phí setup 180 triệu, chưa rõ chi phí vận hành, vốn khả dụng 70 triệu.',{'bill'}),
    ('Ngân sách setup 180 triệu, vận hành 45 triệu mỗi tháng, vốn khả dụng 70 triệu.',{'bill'}),
    ('Dự toán setup 180 triệu trong đó đã gồm 45 triệu vận hành. Vốn khả dụng 70 triệu.',{'bill'}),
    ('Tổng chi 225 triệu. Tiền tiết kiệm 100 triệu, dự phòng chưa rõ bao nhiêu.',{'cash'}),
    ('Tiết kiệm 100 triệu, giữ lại 120 triệu dự phòng.',{'cash'}),
    ('Dự kiến trả góp 3 triệu mỗi tháng nếu vay.',{'debt','cash','bill'}),
    ('Nếu chỉ có 70 triệu dùng được thì sao?',{'cash','bill'})])
def test_missing_uncertain_and_conditional(sandbox,monkeypatch,message,missing):
    r,s=fixture(sandbox)
    provider(monkeypatch,[packet('Bạn làm rõ giúp mình phạm vi của khoản này được không?',intent='clarification')])
    x=send(s,message)
    assert not missing.intersection(x['facts']) and 'ownPreview' not in x
    assert 'gap' not in r.get('/api/current').json()['intake']['metrics']
    assert '?' in x['prompt'] and 'need' not in x['facts']

def test_reserve_and_cost_corrections_recompute_only_derived_values(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    provider(monkeypatch,[packet('Đã ghi ngân sách.',intent='statement'),
        packet('Sau khi để riêng, mức thiếu là [gap].',intent='statement'),
        packet('Mức thiếu mới [gap].',intent='correction'),
        packet('Điều chỉnh dự toán, còn thiếu [gap].',intent='correction'),
        packet('Tính đúng phần có thể dùng, thiếu [gap].',intent='correction')])
    send(s,'Thiết lập 180 triệu và vận hành ba tháng đầu 45 triệu.')
    assert facts()['bill']==225_000_000 and 'cash' not in facts()
    send(s,'Tôi có 100 triệu tiết kiệm, giữ lại 30 triệu dự phòng.')
    check_gap(r,155_000_000)
    send(s,'Sửa tiền dự phòng thành 20 triệu.')
    check_gap(r,145_000_000)
    send(s,'Sửa chi phí setup thành 190 triệu.')
    check_gap(r,155_000_000)
    send(s,'Chỉ có 70 triệu dùng được sau khi đã trừ 30 triệu dự phòng.')
    assert facts()['cash']==70_000_000
    check_gap(r,165_000_000)

def test_explicit_request_and_derived_gap_stay_independent(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    provider(monkeypatch,[packet('Thiếu tạm tính [gap].',['bill','cash'],intent='statement'),
        packet('Số bạn muốn vay là [need].',['need'],intent='statement')])
    send(s,CONTROL)
    send(s,'Tôi muốn vay 100 triệu để mở quán.')
    d=act(r,'capacity',intakeOnly=True).json()['intake']
    assert d['requested']==100_000_000 and d['need']==155_000_000
    assert facts()['bill']==225_000_000 and 'setupCost' not in facts()

def test_prospective_is_not_an_existing_payment_or_a_blanket_trial(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[
        packet('Nghĩa vụ hiện tại [debt], dự tính trả [futurePayment].',['debt'],intent='trial'),
        packet('Đây là tình huống giả định.',intent='trial')])
    x=send(s,'Tôi chưa có nợ. Nếu vay, mỗi tháng tôi nghĩ mình chỉ có thể trả khoảng 3 triệu.')
    assert x['facts']['debt']['display']=='0 đ' and facts()['futurePayment']==3_000_000
    assert not seen[0]['hypothetical']
    send(s,'Giả sử tôi có thể dành 5 triệu trả góp nếu vay thì sao?')
    assert seen[-1]['hypothetical'] and facts()['futurePayment']==3_000_000

def test_amounts_without_debt_statement_do_not_imply_zero_debt(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    provider(monkeypatch,[packet('Bạn dự tính [futurePayment] mỗi tháng nếu vay.',fields=['debt'],intent='statement')])
    send(s,'3 triệu mỗi tháng là mức tôi dự tính trả góp nếu vay.')
    assert facts()['futurePayment']==3_000_000 and 'debt' not in facts()
    assert act(r,'capacity',intakeOnly=True).json()['intake']['declaredDebt'] is None

@pytest.mark.parametrize('msg',[
    'Tổng chi 225 triệu, tiết kiệm 100 triệu, giữ lại 30 triệu, dùng được 90 triệu.',
    'Tổng chi 250 triệu, trong đó setup 180 triệu và vận hành 45 triệu. Dùng được 70 triệu.',
    'Tổng chi 225 triệu, tiết kiệm 100 triệu, có thể dùng 60 triệu hoặc 70 triệu.',
])
def test_ambiguous_or_inconsistent_inputs(sandbox,monkeypatch,msg):
    r,s=fixture(sandbox)
    provider(monkeypatch,[packet('Mình cần kiểm tra lại các khoản.',intent='statement')])
    x=send(s,msg)
    assert '?' in x['prompt'] and 'ownPreview' not in x
    assert 'gap' not in r.get('/api/current').json()['intake']['metrics']

@pytest.mark.parametrize('bad',[
    'Bạn cần vay [gap].','Khoản vay đã được duyệt là [gap].',
    'Bạn đang trả nợ [futurePayment].','Tiền sẵn có là [savings].',
    'Mức thiếu là 155 triệu đồng.','Mức thiếu là [unsupported].'])
def test_budget_grounding_cannot_be_bypassed(sandbox,monkeypatch,bad):
    r,s=fixture(sandbox)
    first=packet('Dự toán thiếu [gap].',intent='statement')
    correction=packet('Nợ hiện tại [debt], mức dự tính [futurePayment].',intent='correction')
    invalid=packet(bad,intent='question')
    seen=provider(monkeypatch,[first,correction,invalid,invalid])
    send(s,SETUP)
    send(s,DEBT)
    before=store.get('SME1339')
    assert chat(s,'Tóm tắt tình hình cho tôi').status_code==503
    assert len(seen)==4 and store.get('SME1339')==before

def test_negative_order_and_undated_receipt_correction(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[
        packet('Dự thu [incoming] vào [payday].',['incoming','payday'],intent='statement'),
        packet('Bạn phải trả [dueRelative]. Khoản thu chưa chốt ngày.',fields=['bill','cash'],intent='correction'),
        packet('Mức thiếu tạm tính [gap].',intent='summary')])
    send(s,'Bên mua hẹn trả 120 triệu vào 02/01/2027.')
    x=send(s,'Hạn trả tiền hàng 200.000.000 đồng không phải trong tuần này mà là trong hai tuần. Có sẵn 50 triệu trước hạn, khoản thu chưa có ngày.')
    assert 'payday' not in x['facts'] and 'due' not in x['facts']
    assert check_gap(r,150_000_000)['dueRelative']['count']==2
    send(s,'Tóm tắt lại')
    assert 'trong 2 tuần' in seen[-1]['previous'] and 'trong 2 tuần' in seen[-1]['history'][-1]['assistant']
    assert '02/01/2027' not in str(seen) and '200.000.000' not in str(seen)

def test_borrowing_question_does_not_create_a_prospective_payment(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    seen=provider(monkeypatch,[packet('Cần biết kỳ hạn và lãi suất để tính thử.',intent='question'),
        packet('Cần đối chiếu điều kiện của phương án này.',intent='question')])
    send(s,'Tôi hỏi nếu vay 200 triệu thì có thể trả góp bao nhiêu mỗi tháng?')
    send(s,'Tôi hỏi nếu vay 100 triệu thì có thể trả góp 3 triệu mỗi tháng được không?')
    assert all(p['hypothetical'] and not p['budget']['confirmed'] for p in seen)
    assert not facts()

def test_reserve_then_usable_and_no_repeat_request_for_totals(sandbox,monkeypatch):
    r,s=fixture(sandbox)
    provider(monkeypatch,[packet('Mức thiếu tạm tính là [gap].',intent='statement'),
        packet('Bạn cho biết tổng chi hết bao nhiêu?',intent='question',focus='bill')])
    send(s,'Tổng chi 225 triệu. Tôi có tiết kiệm 100 triệu, sau khi để riêng 30 triệu dự phòng thì số thực sự dùng được là 70 triệu.')
    x=send(s,'Tôi đã nói ở trên rồi mà.')
    assert '155.000.000' in x['prompt'] and '?' not in x['prompt']
    assert facts()['savings']==100_000_000 and facts()['reserve']==30_000_000
    check_gap(r,155_000_000)
