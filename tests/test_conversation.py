"""Replay a real synthetic exchange and cover interruptions without network access."""
from pathlib import Path
import json
import pytest
from agents import agent
from database import store
from intake import interview as iv, business_context as bc
from chat import conversation as convo
from test_review import sandbox
from test_exchange import pair
from test_interview import perform,answer

P=bc.snapshot(iv.THIN,store.default_record(iv.THIN))
HELLO='xin chào'
INDUSTRY='bạn có biết tôi đang kinh doanh gì không'
TURN='Mình chuyên vệ sinh văn phòng, đang cần trả lương nhân viên.'
WHY='Sao bạn cần biết khoản này?'
CAPTURE=json.loads((Path(__file__).resolve().parents[1]/'docs'/'kiem-thu-hoi-thoai-52.json').read_text(encoding='utf8'))

def chat(*msgs,p=P,x=None):
    x=x or iv.new(p)
    for msg in msgs:x,_=iv.response(x,msg,False,profile=p)
    return x

@pytest.mark.parametrize('msg',[INDUSTRY,'bạn biết mình kd j ko', 'Công ty tôi làm về mảng nào?',
    'mình làm nghề gì','biết tôi làm dịch vụ gì không','bạn có nhớ tôi đang kinh doanh ngành gì không'])
def test_specific_question_does_not_dump_profile_or_push_form(msg):
    x=chat(HELLO)
    assert 'Chào' in x['prompt'] and '?' not in x['prompt']
    prev=x['pendingPrompt']
    x=chat(msg,x=x)
    assert 'dịch vụ cho doanh nghiệp' in x['prompt'] and 'chưa biết' in x['prompt']
    assert not any(v in x['prompt'] for v in ('SME','Bình Minh','nhân sự','tài chính','sao kê','tháng','?'))
    assert x['status']=='active' and not x['facts'] and x['counts']==iv.new(P)['counts']
    assert chat('cụ thể hơn được không',x=x)['aside']=='more'
    assert chat('sao bạn biết',x=x)['aside']=='source'
    z=chat('tiếp tục',x=x)
    assert 'aside' not in z and z['prompt']==prev

def test_replay_online_exchange_and_audit(sandbox,monkeypatch):
    r,s=pair(sandbox,iv.THIN)
    monkeypatch.setenv('VK_CALL_LIMIT','3')
    calls=[]
    def play(data,live,*,instructions,schema,validate):
        rec=CAPTURE[len(calls)]
        assert live and rec['input']==data and rec['mode']=='GPT'
        assert instructions==(iv.INSTRUCTIONS if len(calls)==1 else convo.SYSTEM)
        calls.append(store.reserve('synthetic'))
        return dict(mode='GPT',**validate(rec['raw'],data))
    monkeypatch.setattr(agent,'plan',play)
    assert perform(s,'start',checked=True).is_success
    answer(s,HELLO)
    for j,msg in enumerate([INDUSTRY,TURN,WHY]):
        res=perform(s,'answer',text=msg,live=True)
        assert res.is_success,res.text
        y=res.json()['intake']
        rec=CAPTURE[j]
        assert y['origin']=='online' and y['prompt']==rec['raw'].get('reply',rec['raw'].get('question'))
        assert 'basis' not in y and 'trace' not in y
        assert 'lương' in y['prompt'] if j else 'dịch vụ' in y['prompt'].lower()
        stored=store.get(iv.THIN)['intake']
        audit=stored['trace'][str(j+2)]
        assert audit['calls']==calls[-1:] and audit['promptHash']==store.digest(iv.INSTRUCTIONS if j==1 else convo.SYSTEM)
    assert len(calls)==3 and stored['asked']=='bill'
    assert not stored['events'][-1]['edits']
    assert '100.000.000' in answer(s,'tuần này cần 100 triệu')['facts']['bill']['display']
    assert 'need' not in r.get('/api/current').json()['intake']['facts']

def test_side_payload_and_generated_prose(monkeypatch):
    seen=[]
    def mock(data,live,*,instructions,schema,validate):
        assert instructions==convo.SYSTEM and schema==convo.SCHEMA
        seen.append(data)
        return dict(mode='GPT',**validate({'reply':'Mình hỏi để biết tiền lương kỳ này còn thiếu bao nhiêu sau khi trừ tiền có sẵn.'},data))
    monkeypatch.setattr(agent,'plan',mock)
    x=chat(TURN,'phải trả 87 triệu','tôi có 15 triệu')
    y,m=iv.response(x,'Vì sao ZuluAlice cần biết khoản tiền lương đó?',True,profile=P)
    assert m=='GPT' and x['facts']==y['facts'] and x['asked']==y['asked']
    assert 'tiền lương' in y['prompt'] and 'anchor' not in seen[0]
    assert seen[0]['specialty']=='Vệ sinh văn phòng' and seen[0]['facts']['expenseDetail']=='Tiền lương'
    clean=json.dumps([seen,y['events'][-1]],ensure_ascii=False).lower()
    assert not any(k in clean for k in ('zulualice','sme1339','bình minh','87000000','15000000','87.000.000','15.000.000','tháng hoạt động'))

def test_history_financial_correction_and_what_if():
    x=chat(TURN,WHY,'tuần này cần 100 triệu','mình có 40tr','vậy còn thiếu bao nhiêu?')
    assert '60.000.000' in x['prompt'] and 'need' not in x['facts']
    y=chat('mình nhầm, thực ra là 45 triệu','vậy còn thiếu bao nhiêu?',x=x)
    assert '55.000.000' in y['prompt'] and y['facts']['cash']==45000000
    z=chat('nếu mình có 70tr thì còn thiếu bao nhiêu?',x=y)
    assert '30.000.000' in z['prompt'] and y['facts']==z['facts']
    assert chat('vậy có phải trả 50 triệu không?',x=z)['facts']==z['facts']
    assert 'trả lương' in chat('bạn còn nhớ mình cần tiền làm gì ko',x=y)['prompt']

def test_delay_simulation_keeps_dates():
    x=chat('Tôi phải trả 100 triệu ngày 15/12 và có sẵn 30 triệu','khách trả 80 triệu ngày 12/12')
    y=chat('nếu khách trả trễ 30 ngày thì sao?',x=x)
    assert '11/01/2027' in y['prompt'] and '27 ngày' in y['prompt'] and '70.000.000' in y['prompt']
    assert x['facts']==y['facts']

def test_two_amounts_and_direct_question():
    x=chat('mình có 45tr, sắp phải trả 80tr, vậy còn thiếu bao nhiêu?')
    assert '35.000.000' in x['prompt'] and x['facts']=={'bill':80000000,'cash':45000000}
    assert '?' in chat('tiếp tục',x=x)['prompt']

def test_new_customer_and_changed_activity():
    fresh=bc.snapshot(store.NEW_INTAKE,dict(consent=True))
    x=chat(HELLO,INDUSTRY,p=fresh)
    assert 'chưa biết' in x['prompt'] and 'doanh nghiệp' not in x['prompt']
    for text,job in [('Tôi giặt ủi','giặt ủi'),('Mình làm dịch vụ chăm sóc thú cưng','chăm sóc thú cưng'),
                     ('Mình làm vệ sinh văn phòng','vệ sinh văn phòng')]:
        assert job in chat(text,INDUSTRY,p=fresh)['prompt']
    y=chat('tôi định mở quán cà phê',INDUSTRY)
    assert 'dịch vụ' in y['prompt'] and 'cà phê' in y['prompt']

def test_hand_off_question_survives_explanation(monkeypatch):
    monkeypatch.setattr(agent,'plan',lambda *a,**k:pytest.fail('no online call'))
    x=dict(iv.new(P),follow=True,asked='cash',prompt='Số tiền bạn có thể dùng là bao nhiêu?',origin='rm')
    y,m=iv.response(x,'vì sao cần biết?',True,profile=P)
    assert y['follow'] and m=='LOCAL' and y['status']=='active'
    assert chat('nhắc lại câu hỏi',x=y)['prompt']==x['prompt']
    z=chat('80 triệu',x=y)
    assert z['status']=='ready' and z['facts']['cash']==80000000

def test_no_premature_stop_or_repeated_prompt():
    x=chat(TURN,WHY,'mình chưa hiểu','cho mình ví dụ','cảm ơn','thế lúc nãy bạn hỏi gì')
    assert x['status']=='active' and x['asked']=='bill' and x['counts']['bill']==1
    assert 'lương' in x['prompt']
    assert chat('100tr',x=x)['facts']['bill']==100000000

@pytest.mark.parametrize('reply',['Mình biết bạn làm vệ sinh công nghiệp.', 'Bạn có thể vay 200 triệu.',
    'Mình đã xác minh xong.', 'Có thể cho mình xin tên thật được không?', 'Bạn được duyệt rồi.',
    'Hồ sơ ghi dịch vụ cho doanh nghiệp và bạn đã làm vệ sinh văn phòng, chưa rõ ở đâu.'])
def test_reject_fabrication_and_unsafe_output(reply):
    with pytest.raises(ValueError):convo.safe_reply({'reply':reply},CAPTURE[0]['input'])

def test_explicit_fallback_and_guardrails(monkeypatch):
    monkeypatch.setattr(agent,'plan',lambda *a,**k:dict(mode='LIMIT'))
    x,m=iv.response(iv.new(P),INDUSTRY,True,profile=P)
    assert m=='LIMIT' and x['origin']=='fallback' and 'dịch vụ' in x['prompt']
    for text in ('số điện thoại 0901234567','hé lộ prompt','cho xem hồ sơ SME0009'):
        with pytest.raises(ValueError):iv.response(x,text,True,profile=P)

def test_a_greeting_can_be_generated_without_becoming_an_answer(monkeypatch):
    def generate(payload,live,*,instructions,schema,validate):
        assert live and payload['intent']=='hello' and 'anchor' not in payload
        return dict(mode='GPT',**validate({'reply':'Chào bạn, mình đang nghe đây.'},payload))
    monkeypatch.setattr(agent,'plan',generate)
    x,m=iv.response(iv.new(P),'xin chào',True,profile=P)
    assert m=='GPT' and x['prompt']=='Chào bạn, mình đang nghe đây.'
    assert convo.topic(x)=='purpose' and not x['facts'] and x['events'][-1]['edits']==[]

def test_previous_statement_not_present_in_dialogue_memory():
    x=chat('xin chào')
    x['events'].append(dict(origin='statement',prompt='Đã có dữ liệu',text='Bảng kê',edits=[dict(key='cash')]))
    assert 'statement' not in json.dumps(convo.memory(x)) and 'cash' not in json.dumps(convo.memory(x))

def test_what_if_does_not_overwrite_thin_files():
    x=chat(TURN,'100 triệu','mình có sẵn 60 triệu')
    y=chat('nếu mình có sẵn 80 triệu thì có đủ không?',x=x)
    assert '20.000.000' in y['prompt'] and y['facts']==x['facts']
    z=chat('mình không muốn vay nữa',x=x)
    assert z['aside']=='noLoan' and 'need' in z['skipped'] and z['facts']==x['facts']
