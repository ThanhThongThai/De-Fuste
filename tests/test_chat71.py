"""The local quota and sensitive-number guard are independent."""
import pytest
from test_review import sandbox,act
from test_exchange import pair
from test_agent6 import packet,chat
from database import store
from agents import agent
import settings
from chat import desk
from intake import interview as iv

@pytest.mark.parametrize('text,value',[
    ('Tổng cộng mình phải thanh toán 286.954.000 đồng vào ngày 05/12/2026',286954000),
    ('Có 51.654.000 đ vào 05-12-2026',51654000),('Tổng chi 286954000 VND',286954000),
    ('Tổng chi 286 954 000 đồng',286954000),('Trả 286,954,000₫',286954000)])
def test_money(text,value):
    assert not agent.unsafe(text,'SME1339')
    assert not desk.block(text,'SME1339')
    assert iv.tokenize(agent.norm(text))[0][0]['value']==value

@pytest.mark.parametrize('text',['SĐT 0901234567','0901.234.567 đồng','Tôi có 286.954.000 đồng gọi 0987654321',
    'Tài khoản 286.954.000 đồng','CCCD 123456789012','stk 286954000','Mã OTP 123456',
    'Số 123456789','gọi 1234-5678','Mã số thuế 0123456789','a@example.test'])
def test_block_other_numbers(text):
    assert agent.unsafe(text,'SME1339')
    assert desk.block(text,'SME1339')

def test_budget(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1339')
    monkeypatch.setenv('OPENAI_API_KEY','mock-not-sent')
    monkeypatch.setenv('VK_CALL_LIMIT','1')
    n=store.reserve('mock')
    assert n and store.reserve('mock') is None
    monkeypatch.setenv('VK_CALL_LIMIT','unlimited')
    assert settings.budget() is None
    assert store.reserve('mock')>n
    assert r.get('/api/me').json()['usage']['limit'] is None
    assert s.get('/api/me').json()['usage']==dict(configured=True,available=True)
    assert r.get('/api/me').json()['chatScope']!=s.get('/api/me').json()['chatScope']
    monkeypatch.setenv('VK_CALL_LIMIT','invalid')
    assert store.reserve('mock') is None

def test_sme1339_money_and_private_guard(sandbox,monkeypatch):
    _,s=pair(sandbox,'SME1339')
    assert act(s,'v6/interview',action='start',checked=True,live=True).is_success
    packets=[packet('Bạn muốn vay [need]. Tổng chi bao nhiêu?',['need'],use='operating'),
        packet('Cần thanh toán [bill] vào ngày [due]. Mình có sẵn bao nhiêu?',['bill','due']),
        packet('Đợt này thiếu [gap] trước khi tính thêm nguồn khác.',['cash'])]
    def reply(payload,live,**kw):
        assert '286.954.000' not in str(payload) and '05122026' not in str(payload)
        return dict(mode='GPT',**kw['validate'](packets.pop(0),payload))
    monkeypatch.setattr(agent,'plan',reply)
    assert chat(s,'Muốn vay 240 triệu cho chi phí vận hành').is_success
    output=chat(s,'Tổng cộng mình phải thanh toán 286.954.000 đồng vào ngày 05/12/2026')
    assert output.is_success,output.text[:100]
    assert '286.954.000' in output.json()['intake']['prompt']
    assert chat(s,'Hiện mình có 51.654.000 đồng').json()['intake']['ownPreview']['gap']==235300000
    assert chat(s,'Số điện thoại 0912345678').status_code==422
    assert len(s.get('/api/current').json()['intake']['events'])==3
