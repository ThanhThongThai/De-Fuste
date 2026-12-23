"""Exercise the public chat and review APIs with an isolated ledger and model boundary."""
import json
from pathlib import Path
import pytest
from chat import chat_locale as lang, comparison, desk, free_chat, rm_brief
from database import store
from finance import engine
from intake import interview, business_context
from types import SimpleNamespace
from test_agent6 import packet
from test_bilingual_chat import english, assert_english_evidence
from test_live_conversation import open_chat, provider
from test_review import sandbox, act
from test_rm_recovery import open_rm, send as ask, provider as rm_provider
from test_sme_timing_budget import send


def test_customer_correction_visible_to_rm_through_review(sandbox,monkeypatch):
    rm,customer=map(english,open_chat(sandbox))
    original=store.get('SME1339')
    # Replay the failed interpretation, including the two stale questions.
    calls=provider(monkeypatch,[
        packet('Is this money due to the supplier or money you will receive?',
               intent='clarification',specialty='ban do an',accept=['activity']),
        packet('How much is due to the supplier?',['payday','cash'],intent='question',focus='bill'),
        packet('How much do you owe the supplier by then?',intent='correction',focus='other')])
    first=send(customer,'I sell noodles and keep no books. A supplier wants VND 60 million next week.')
    assert '60,000,000 VND' in first['prompt'] and 'next week' in first['prompt']
    assert 'date' in first['prompt'] and 'cash' in first['prompt']
    assert 'due' not in first['facts'] and 'ownPreview' not in first
    rm_view=lambda:rm.get('/api/current').json()['intake']
    assert rm_view()['facts']['bill']['display']=='60,000,000 VND'
    for view in [first,rm_view()]:
        assert view['facts']['specialty']['display']=='food sales'
        assert 'Line of business food sales' in view['events'][0]['text']
    for q,cash in [('The payment is due on 10/12/2026. I have VND 25 million available before then. How much am I short?',25),
                   ('Correction: only VND 20 million is available before the deadline. Please update my file.',20)]:
        turn=send(customer,q)
        gap=(60-cash)*1_000_000
        assert turn['ownPreview']==dict(bill=60_000_000,cash=cash*1_000_000,gap=gap)
        assert lang.amount(gap) in turn['prompt'] and 'How much' not in turn['prompt']
        view=rm_view()
        assert view['metrics']['gap']['value']==gap and 'need' not in view['facts']
        assert 'dueRelative' not in view['facts'] and view['facts']['due']['display']=='10/12/2026'
        assert view['facts']['cash']['display']==lang.amount(cash*1_000_000)
    assert calls[0]['budget']['bindings']=={'V0':'bill'}
    assert all(s not in json.dumps(calls) for s in ('60000000','60,000,000','10/12/2026','25000000','20000000'))
    assert act(customer,'v6/interview',action='submit',checked=True).is_success
    assert act(rm,'v6/interview',action='review',checked=True).is_success
    assert rm_view()['metrics']['gap']['value']==40_000_000 and rm_view()['locked']
    assert act(rm,'draft').status_code==409
    assert store.get('SME1339')==original


@pytest.mark.parametrize('phrase,expected',[
    ('My vendor asks for 83 million VND next week.',83_000_000),
    ('I owe my supplier VND 72 million in 2 weeks.',72_000_000),
    ('Tôi phải trả nhà cung cấp 51 triệu tuần sau.',51_000_000),
    ('A supplier wants to pay me VND 60 million next week.',None),
    ('A supplier owes me VND 60 million.',None),
    ('A supplier wants an extension.',None),
    ('A supplier wants VND 60 million or VND 80 million.',None),
    ('What if a supplier wants VND 60 million next week?',None),
    ('I want to borrow VND 60 million to pay my supplier.',None)])
def test_bind_only_unambiguous_outgoing_amounts(phrase,expected):
    profile=business_context.snapshot(store.NEW_INTAKE,dict(consent=True))
    job=SimpleNamespace(iv=interview.new(profile),profile=profile,b=SimpleNamespace(text=phrase,id=store.NEW_INTAKE))
    free_chat.prepare(job)
    assert ('bill' in job.payload['budget']['confirmed'])==(expected is not None)
    if expected:assert job.budget.values['bill']==expected
    assert '60000000' not in json.dumps(job.payload)


def test_readme_new_customer_monthly_figures_and_late_receipt(sandbox,monkeypatch):
    section=(Path(__file__).resolve().parents[1]/'README.md').read_text(encoding='utf8').split(
        '#### TC-18 · ',1)[1].split('**Submit and review**',1)[0]
    messages=[s[2:] for s in section.splitlines() if s.startswith('> ')]
    assert len(messages)==7
    rm,customer=map(english,open_chat(sandbox))
    provider(monkeypatch,[
        packet('The supplier is owed [bill]. What is the exact date and how much cash is available?',
               accept=['activity','purpose'],focus='due'),
        packet('Your provisional gap is [gap].',['due','cash']),
        packet('The corrected gap is [gap].',intent='correction'),
        packet('Monthly sales are estimated at [sales].',['days','qty','price']),
        packet('Please reconcile [sales] with [revenue].',['revenue','revenue']),
        packet('The remaining monthly balance is [balance].',['goods','rent','wages','other','home']),
        packet('The expected [incoming] arrives on [payday], after [due]. The gap remains [gap].',
               ['incoming','payday'])])
    for n,question in enumerate(messages,1):
        turn=send(customer,question)
        if n>=3:assert turn['ownPreview']==dict(bill=60_000_000,cash=20_000_000,gap=40_000_000)
        if n==5:assert '14,000,000 VND' in turn['prompt']
    def verify(view):
        fields=view['facts']
        assert 'need' not in fields and fields['debt']['display']=='0 VND'
        assert fields['due']['display']=='10/12/2026' and fields['payday']['display']=='17/12/2026'
        assert fields['incoming']['display']=='15,000,000 VND'
        assert fields['revenue']['display']=='90,000,000 VND'
        expected=dict(sales=104_000_000,variance=14_000_000,operatingCosts=70_000_000,
                      operatingBalance=20_000_000,balance=10_000_000,gap=40_000_000,lag=7)
        assert {k:view['metrics'][k]['value'] for k in expected}==expected
        assert view['locked']
    verify(rm.get('/api/current').json()['intake'])
    assert act(customer,'v6/interview',action='submit',checked=True).is_success
    assert act(rm,'v6/interview',action='review',checked=True).is_success
    verify(rm.get('/api/current').json()['intake'])
    assert act(rm,'draft').status_code==409


def test_uncertain_supplier_amount_requires_clarification(sandbox,monkeypatch):
    rm,customer=map(english,open_chat(sandbox))
    provider(monkeypatch,[packet('I need to check this.', ['bill','cash'],intent='clarification')])
    turn=send(customer,'A supplier wants VND 60 million or VND 80 million.')
    assert 'supplier' in turn['prompt'] and '?' in turn['prompt']
    assert not {'bill','cash','need'} & turn['facts'].keys()
    assert 'gap' not in rm.get('/api/current').json()['intake']['metrics']


@lang.request_language('en')
def test_payment_gap_cannot_become_a_loan_request_in_rm_commentary():
    profile=business_context.snapshot(store.NEW_INTAKE,dict(consent=True))
    facts=dict(bill=60_000_000,cash=20_000_000,due='2026-12-10')
    brief=dict(next=dict(key='need'))
    request=rm_brief.abstract(facts,profile,brief,{})
    assert not request['co_de_nghi_vay'] and not request['co_khoan_thu']
    assert 'vay' not in request['muc_can_xac_minh'] and not any(c.isdigit() for c in str(request))
    note=dict(heading='Verify the supplier payment',
              reading='The payment gap reflects the reported bill and available cash. No loan request was recorded.',
              alternative='If more funds become available before the deadline, verify their timing and source.',
              action='Check the bill and the cash available by the deadline.')
    assert rm_brief.validate(note.copy(),request)==note
    for sentence in ('The customer wants to borrow to pay for supplies.',
                     'The loan request and the supplier payment gap are distinct.',
                     'Khách muốn vay để thanh toán tiền hàng.'):
        with lang.request_language('vi' if 'Khách' in sentence else 'en'), pytest.raises(ValueError,match='undeclared loan request'):
            rm_brief.validate(dict(note,heading=sentence),request)
    actual=rm_brief.abstract(dict(facts,need=10_000_000),profile,brief,{})
    assert actual['co_de_nghi_vay']
    assert rm_brief.validate(dict(note,heading='The customer wants to borrow.'),actual)
    assert rm_brief.validate(dict(note,heading='A cash gap is not a loan request.'),request)


def test_original_quotes_not_deferral_and_retry_on_false_absence(sandbox,monkeypatch):
    rm=english(open_rm(sandbox,'SME0009'))
    bad=dict(lead='There is no comparable funding date for [product1].',reasoning=[],ask='')
    good=dict(lead='[product0] costs less. [window]',reasoning=[dict(text='[preparation]',refs=['source'])],ask='')
    calls=rm_provider(monkeypatch,'compare',bad,good)
    result=ask(rm,'For the same amount and original payment schedule, compare the cost and timing of funds from MB and VPBank. Is there enough evidence to recommend a loan?',deep=False)[-1]
    turn=result['turn']
    assert_english_evidence(turn)
    assert len(calls)==3 and 'original' in calls[0][0]['query']
    f=calls[-1][0]['facts']
    assert not {'draw','repay','shift','debt','move'} & f.keys()
    assert [f[k]['value'] for k in ('draw0','draw1','repay0','repay1')]==['13/12/2026','11/12/2026','22/04/2027','22/04/2027']
    assert '11/12/2026 – 12/12/2026' in turn['lead'] and '25/12/2026' in turn['lead']
    assert '5,306,000,000 VND' in turn['reasoning'][0]['text'] and 'week 21' in turn['reasoning'][0]['text']
    assert [turn['facts'][k]['value'] for k in ('cost0','cost1')]==['238,232,132 VND','275,650,334 VND']
    for text in ('Borrow [cap0] now.', '[draw0] applies only to the supplier deferral.',
                 '[product0] could fund on [draw1].', 'You should borrow now.'):
        with pytest.raises(ValueError):desk.validate_answer(dict(bad,lead=text),calls[-1][0])


def test_timing_window_requires_two_like_for_like_feasible_quotes():
    f=engine.analysis('SME0009')
    for override in [dict(fit=False),dict(draw=None),dict(draw=f['best']['draw']),dict(amount=1),dict(repay=None)]:
        keys=[]
        comparison.baseline(dict(f,vp=f['vp']|override),[],lambda k,*args:keys.append(k))
        assert 'window' not in keys


def test_vpbank_four_quotes_and_combined_followup(sandbox,monkeypatch):
    rm=english(open_rm(sandbox,'SME1091'))
    def answer(text):return dict(lead=text,reasoning=[],ask='')
    rm_provider(monkeypatch,'compare',answer('Compare [product3] with [product0].'),
                'early',answer('The cost is [trialcost].'),'early',answer('Together [both_advance] costs [both_total].'))
    def query(text):return ask(rm,text,deep=False)[-1]['turn']
    base=query('Which VPBank product covers the full funding need on the original schedule? How much can the others cover?')
    assert_english_evidence(base)
    assert base['extra']['standalone']==['P-VPB-FACT','P-VPB-OD-HDDT','P-VPB-GROW','P-VPB-LIMIT']
    assert base['facts']['cap3']['value']=='134,259,000 VND'
    early=query('What if we collect VND 2 billion early at a 1% discount?')
    assert early['facts']['trialcost']['value']=='70,643,082 VND'
    combo=query('If the supplier also agrees to defer payment by 30 days, how much factoring is still needed? How does the total cost change?')
    assert combo['tool']=='defer' and '1,518,000,000 VND' in combo['lead']
    assert combo['facts']['both_saving']['value']=='42,028,535 VND'
    assert combo['extra']['schedules']==base['extra']['schedules']
    assert [(x['debt'],x['total']) for x in combo['extra']['schedules']['rows']]==[
        (4035000000,99437877),(2055000000,70643082),(3498000000,86204137),(1518000000,57409342)]


def test_approval_is_separate_from_intake_and_delivery(sandbox):
    rm=english(open_rm(sandbox,'SME1339'))
    customer=english(sandbox('sme1339'))
    from test_journey import execute
    execute(rm)
    draft=act(rm,'draft',mix=True).json()['draft']
    assert draft['status']=='pending' and not customer.get('/api/current').json()['sent']
    assert act(rm,'decision',action='send').status_code==409
    assert act(rm,'decision',action='approve',checked=False).status_code==409
    assert act(rm,'decision',action='approve',checked=True).is_success
    assert not customer.get('/api/current').json()['sent']
    assert act(rm,'decision',action='send').is_success
    sent=customer.get('/api/current').json()['sent']
    assert sent['text']==draft['text'] and sent['hash']==store.digest(draft['text'])
