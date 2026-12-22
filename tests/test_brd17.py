"""BRD 1.7, Appendix D. Real SME/RM endpoints, no external service or personal records."""
import pytest

from intake import interview as iv
from database import store
from test_agent6 import packet, chat
from test_review import sandbox, act as request
from test_live_conversation import provider, open_chat

OPEN = ('Cô bán bún, chưa có sổ. Cô muốn vay 100 triệu. Ngày 10/12 phải trả 70 triệu tiền nguyên liệu, '
        'còn 30 triệu để mua tủ. Cô có sẵn 20 triệu trả bên giao hàng.')
DAILY = 'Mỗi ngày cô bán chừng 150 tô, giá 35.000 đồng, tháng bán 28 ngày.'
CHANNELS = '120 triệu qua QR và 27 triệu tiền mặt.'
COSTS = ('Tiền nguyên liệu 3 triệu mỗi ngày. Mỗi tháng cô thuê mặt bằng 12 triệu, trả lương nhân viên '
         '16 triệu, chi khác 6 triệu, chi gia đình 10 triệu, trả nợ cũ 5 triệu. Cô còn lại bao nhiêu?')
M = 1_000_000


def act(client,endpoint='v6/interview',**body):
    return request(client,endpoint,**body)


def send(s, text):
    result=chat(s,text)
    assert result.status_code==200,result.text[:140]
    return result.json()['intake']


def current(c):
    return c.get('/api/current').json()['intake']


def submit(s,r,version=1):
    assert act(s,action='submit',checked=True).is_success
    return act(r,'interview/report',version=version).json()


def test_appendix_d_and_omitted_period(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    packets=[
        packet('Số tô mỗi ngày là bao nhiêu?', ['need','due','bill','other','cash'],
               focus='qty',intent='statement',accept=['activity'],use='mixed'),
        packet('Cô chi tiền nguyên liệu một ngày bao nhiêu?',focus='daily',intent='statement'),
        packet('Tổng tiền bán là [revenue]. Là một ngày hay một tháng ạ?',focus='other',intent='correction'),
        packet('Hãy lấy doanh thu trừ chi phí.', ['daily','rent','wages','other','home','debt'],
               use='operating',intent='question')]
    seen=provider(monkeypatch,packets)
    first=send(s,OPEN)
    assert first['ownPreview']['gap']==50*M
    a=send(s,'Khoảng 120 triệu. '+DAILY)
    assert '147.000.000' in a['prompt'] and '120.000.000' in a['prompt'] and '?' in a['prompt']
    assert 'pendingRevenue' in a['facts'] and 'revenue' not in a['facts']
    b=send(s,'120 triệu là tiền quét mã. Còn khoảng 27 triệu tiền mặt nữa. Tổng cộng là 147 triệu.')
    assert 'pendingRevenue' not in b['facts'] and '?' not in b['prompt']
    last=send(s,COSTS)
    assert all(str(n)+'.000.000' in last['prompt'] for n in (118,29,14))
    assert last['monthly']['operatingCosts']['value']==118*M
    assert 'expenseDetail' not in last['facts'] and last['facts']['purpose']['display']=='Nhiều mục đích'
    d=act(r,'capacity',intakeOnly=True).json()['intake']
    assert [d[k] for k in ('need','requested','usable','equipmentCost','cashSales','transferSales','revenue',
                            'operatingCosts','operatingBalance','net')]==[n*M for n in (50,100,20,30,27,120,147,118,29,14)]
    q=submit(s,r)
    assert q['fields']['equipmentType']['display']=='Tủ' and q['fields']['equipmentCost']['turn']==1
    assert q['fields']['transferSales']['turn']==q['fields']['cashSales']['turn']==3
    assert q['metrics']['operatingCosts']['turns']==[2,4]
    assert q['metrics']['balance']['turns']==[2,3,4]
    assert q['metrics']['gap']['display']=='50.000.000 đ'
    assert 'trừ hai lần' in str(q['notes']) and 'mức trả nợ mới' in q['summary']
    assert act(r,'analysis/step',step=1,ticket=None,live=False).status_code==409
    assert 'sales' in seen[1]['canCalculate'] and not packets
    assert all(x not in str(seen) for x in ('SME0000','120000000','147.000.000','10/12/2026','27000000'))


def test_short_correction_and_repair_wrong_cash(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    packets=[packet('Thiếu [gap].',['bill','cash']),
        packet('Chi nguyên liệu bao nhiêu?',focus='daily',intent='statement'),
        packet('Tiền sẵn có là [cash].',['revenue','cash'],intent='correction'),
        packet('Tổng thu là [revenue].',revenueParts=['V0','V1'],intent='correction'),
        packet('Đã sửa doanh thu [revenue].',['revenue'],intent='correction')]
    seen=provider(monkeypatch,packets)
    send(s,'Phải trả 70 triệu tiền hàng, có sẵn 20 triệu.')
    b=send(s,'Doanh thu tháng của cô khoảng 120 triệu. '+DAILY)
    assert all(x in b['prompt'] for x in ['147.000.000','27.000.000','120.000.000','?'])
    assert current(r)['rationale']['brief']['next']['key']=='revenueCheck'
    x=send(s,CHANNELS)
    assert len(x['events'])==3 and len(seen)==4
    assert 'variance' not in current(r)['metrics']
    assert x['ownPreview']==dict(bill=70*M,cash=20*M,gap=50*M)
    assert x['facts']['revenue']['display']=='147.000.000 đ'
    y=send(s,'Đính chính doanh thu tháng còn 140 triệu.')
    assert not {'cashSales','transferSales'} & y['facts'].keys()
    q=submit(s,r)
    assert q['fields']['revenue']['display']=='140.000.000 đ'
    assert q['trail'][2]['edits'][0]['old']=='120.000.000 đ'
    assert q['metrics']['gap']['display']=='50.000.000 đ'


def test_untrusted_channel_reassignment_cannot_change_gap(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    bad=packet('Bạn đang có [cash].',['revenue','cash'])
    provider(monkeypatch,[packet('Cần bù [gap].',['bill','cash']),bad,bad])
    send(s,'Phải trả 70 triệu tiền hàng, có sẵn 20 triệu.')
    before=store.get(store.NEW_INTAKE)
    assert chat(s,CHANNELS).status_code==503
    assert store.get(store.NEW_INTAKE)==before and current(r)['metrics']['gap']['value']==50*M


@pytest.mark.parametrize('text',[
    CHANNELS,
    'Tháng này thu qua QR 120 triệu, đã gồm 27 triệu tiền mặt.',
    'Tháng trước QR 120 triệu và tháng này 27 triệu tiền mặt.',
    'Mỗi tháng 120 triệu qua QR và 27 triệu tiền mặt. Tổng cộng là 140 triệu.',
    'Mỗi tháng 120 triệu qua QR hoặc 27 triệu tiền mặt.',
])
def test_unknown_or_overlapping_channels_need_confirmation(sandbox,monkeypatch,text):
    r,s=open_chat(sandbox)
    provider(monkeypatch,[packet('Cần làm rõ thông tin nào?',intent='clarification')])
    answer=send(s,text)
    assert '?' in answer['prompt']
    assert not {'cash','revenue','cashSales','transferSales'} & current(r)['facts'].keys()


@pytest.mark.parametrize('qty,flag',[(110,False),(111,True),(90,False),(89,True)])
def test_exact_ten_percent_and_monthly_cost_precedence(qty,flag):
    calc=iv.derive(dict(qty=qty,days=10,price=100000,revenue=100*M,goods=80*M,daily=3*M,
                        rent=12*M,wages=16*M,other=6*M,home=10*M,debt=0))
    assert ('variance' in calc)==flag
    assert calc['balance']['value']==-24*M and 'stock' not in calc
    assert calc['operatingCosts']['value']==114*M


def test_partial_expenses_never_claim_repayment(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    provider(monkeypatch,[packet('Dùng doanh thu trừ tiền hàng.', ['revenue','goods'],intent='question')])
    ans=send(s,'Doanh thu tháng 100 triệu, tiền hàng mỗi tháng 80 triệu. Còn lại bao nhiêu?')
    assert '20.000.000' in ans['prompt'] and 'Chưa tính' in ans['prompt']
    assert 'operatingBalance' not in current(r)['metrics'] and 'debt' not in ans['facts']


def test_follow_reason_with_revision_and_trace(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    seen=provider(monkeypatch,[packet('Còn thiếu [gap].',['bill','cash']),
                                 packet('Còn thiếu [gap].',['cash'],intent='correction')])
    send(s,'Phải trả 70 triệu tiền hàng, có sẵn 20 triệu.')
    old=submit(s,r)
    reason='Cần tách phần tiền giữ riêng cho nhà cung cấp.'
    for bad in ['Đã duyệt vay','Gửi mã OTP','Gửi 10 triệu','<b>Đồng ý</b>','Liên hệ qua abc@example.org']:
        assert act(r,action='follow',topic='cash',reason=bad).status_code==422
    assert act(s,action='follow',topic='cash',reason=reason).status_code==403
    assert act(r,action='follow',topic='cash',reason=reason).is_success
    assert current(s)['followReason']==reason
    send(s,'Thực ra tôi có sẵn 25 triệu.')
    assert reason.lower() not in str(seen).lower()
    new=submit(s,r,2)
    assert new['trail'][-1]['basis']==reason
    assert new['trail'][-1]['impact'][0]['before']=='50.000.000 đ'
    assert new['trail'][-1]['impact'][0]['after']=='45.000.000 đ'
    assert new['previous']==old['hash']
    assert reason not in str(r.get('/api/history').json())
    assert s.get('/api/history').status_code==403
    assert act(r,'interview/report',version=1).json()['hash']==old['hash']


def test_clarification_of_same_period_is_scoped_to_next_answer(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    seen=provider(monkeypatch,[
        packet('Tôi cần làm rõ kỳ bán.',intent='statement'),
        packet('Đã hiểu hai kênh thu.',intent='clarification'),
        packet('Đã sửa.',intent='correction')])
    send(s,CHANNELS)
    assert 'revenue' not in current(r)['facts']
    x=send(s,'Đúng rồi, cùng tháng, hai khoản riêng nhau.')
    assert '147.000.000' in x['prompt']
    assert 'cash' not in current(r)['facts']
    send(s,'Đính chính doanh thu tháng là 145 triệu.')
    f=current(r)['facts']
    assert f['revenue']['display']=='145.000.000 đ' and 'cashSales' not in f
    assert '120000000' not in str(seen) and '27000000' not in str(seen)


def test_ambiguous_inclusive_total_preserves_known_available(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    provider(monkeypatch,[packet('Thiếu [gap].',['bill','cash']),
        packet('Bạn xác nhận lại giúp mình nhé.',intent='clarification')])
    send(s,'Phải trả 70 triệu tiền hàng, có sẵn 20 triệu.')
    x=send(s,'Tháng này QR thu 120 triệu đã gồm 27 triệu tiền mặt.')
    assert '?' in x['prompt'] and x['ownPreview']['gap']==50*M
    assert 'revenue' not in current(r)['facts']


def test_do_not_lose_same_turn_amounts_when_model_only_supplies_formula(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    seen=provider(monkeypatch,[packet('Số này là của tháng nào?',intent='statement'),
        packet('Lấy tổng thu trừ chi phí.',intent='question')])
    send(s,'Mỗi tháng thu qua QR 120 triệu và 27 triệu tiền mặt. Tổng cộng là 147 triệu.')
    text='Mỗi tháng nguyên liệu 84 triệu, tiền thuê mặt bằng 12 triệu, trả lương nhân viên 16 triệu, chi khác 6 triệu, chi gia đình 10 triệu, trả nợ cũ 5 triệu. Còn lại bao nhiêu?'
    x=send(s,text)
    assert '14.000.000' in x['prompt'] and 'balance' in seen[1]['canCalculate']
    assert current(r)['metrics']['operatingCosts']['value']==118*M
    assert 'expenseDetail' not in current(r)['facts']


def test_sales_scenario_and_loan_claim_blocked(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    bad=packet('Bạn có thể trả góp [balance].',['goods'],intent='statement')
    provider(monkeypatch,[packet('Đây là giả định.',intent='trial'),
        packet('Ghi nhận [revenue].',intent='statement'),bad,bad])
    send(s,'Nếu mỗi tháng thu qua QR 120 triệu và 27 triệu tiền mặt thì sao?')
    assert not current(r)['facts']
    send(s,'Doanh thu tháng là 147 triệu.')
    before=store.get(store.NEW_INTAKE)
    assert chat(s,'Tiền hàng mỗi tháng 84 triệu.').status_code==503
    assert store.get(store.NEW_INTAKE)==before


def test_variance_question_preserves_context_even_if_model_mistags_topic(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    reply=('Số khai [revenue] lệch [variance] so với [sales] theo lượng bán. '
           'Hai số có cùng tháng, gồm cả chuyển khoản và tiền mặt không?')
    provider(monkeypatch,[packet(reply,focus='other',intent='statement'),
                          packet('Tôi đã ghi hai khoản thu.',intent='correction')])
    x=send(s,'Doanh thu tháng khoảng 120 triệu. '+DAILY)
    assert 'Hai số có cùng tháng' in x['prompt']
    send(s,CHANNELS)
    assert current(r)['facts']['revenue']['display']=='147.000.000 đ'
    assert 'variance' not in current(r)['metrics']


def test_payroll_is_not_personal_salary_or_a_change_of_purpose(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    provider(monkeypatch,[packet('Tôi đã ghi thu nhập của bạn.',intent='statement'),
                          packet('Lấy doanh thu trừ các khoản chi.',intent='question',use='operating')])
    send(s,'Lương của tôi là 15 triệu mỗi tháng.')
    x=send(s,'Doanh thu tháng 147 triệu. Mỗi tháng tiền nguyên liệu 84 triệu, mặt bằng 12 triệu, '
             'trả lương 16 triệu, chi khác 6 triệu, chi gia đình 10 triệu, trả nợ cũ 5 triệu. Còn lại bao nhiêu?')
    assert '14.000.000' in x['prompt']
    f=current(r)['facts']
    assert f['wages']['display']=='16.000.000 đ' and f['salary']['display']=='15.000.000 đ'
    assert 'purpose' not in f


def test_unqualified_turnover_after_volume_needs_period(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    provider(monkeypatch,[packet('Đã ghi nhận.',intent='statement')])
    x=send(s,'Tôi bán 150 tô/ngày, 35.000 đồng/tô, bán 28 ngày, doanh thu 120 triệu.')
    assert '147.000.000' in x['prompt'] and '120.000.000' in x['prompt'] and '?' in x['prompt']
    assert 'pendingRevenue' in current(r)['facts'] and 'revenue' not in current(r)['facts']
