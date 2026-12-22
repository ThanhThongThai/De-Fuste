"""Production chat contract. No network, no real accounts or user database."""
import json
import pytest
from fastapi.testclient import TestClient
from agents import agent
import app
from chat import desk
from database import store
from test_agent6 import chat,packet
from test_review import act,sandbox
from test_exchange import pair
from test_intake_routes import newcomer

def production(client):
    return TestClient(app.app,cookies=client.cookies,headers={'x-von-kip':'1'})

def open_chat(sandbox):
    r,s=map(production,newcomer(sandbox))
    assert act(s,'v6/interview',action='start',checked=True,live=True).is_success
    return r,s

def provider(monkeypatch,packets):
    seen=[]
    def generate(payload,live,**kw):
        assert live
        seen.append(payload)
        result=packets.pop(0)
        if isinstance(result,dict) and 'mode' in result:return result
        try:return dict(mode='GPT',**kw['validate'](result,payload))
        except ValueError:return dict(mode='FORMAT')
    monkeypatch.setattr(agent,'plan',generate)
    return seen

def test_retired_modes_cannot_send_or_charge(sandbox,monkeypatch):
    _,customer=open_chat(sandbox)
    seen=provider(monkeypatch,[])
    before=store.get(store.NEW_INTAKE)
    for url in ('chat','interview'):
        assert customer.post('/api/'+url,json={}).status_code==404
    for kw in ({},{'live':False},{'live':'true'}):
        assert act(customer,'v6/interview',action='answer',text='Chào bạn',**kw).status_code==422
        assert act(customer,'v6/chat',question='Xin chào',**kw).status_code==422
    assert store.get(store.NEW_INTAKE)==before
    r,s=map(production,pair(sandbox,'SME0009'))
    for k in ('desk','v6/chat'):
        assert act(r,k,question='Cho xem dòng tiền',live=False).status_code==422
    assert not seen and not store.usage()['calls']

def test_natural_conversation_and_shared_summary(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    packets=[packet('Chào bạn!',intent='greeting'),
        packet('Riêng đợt này còn thiếu [gap].',fields=['due','bill','cash'],intent='statement'),
        packet('Tổng thu hai kênh là [revenue].',revenueParts=['V0','V1'],intent='statement'),
        packet('Nếu vậy, khoản thiếu sẽ là [trialGap].',intent='trial',trial=dict(marker='V0',field='cash')),
        packet('Mình chỉ ghi những gì bạn chia sẻ. Có thể dùng sổ bán hàng để đối chiếu.',intent='review'),
        packet('Mình dừng ở đây nhé.',intent='pause')]
    seen=provider(monkeypatch,packets)
    def send(text):
        res=chat(s,text)
        assert res.is_success,res.text[:120]
        return res.json()['intake']
    x=send('Xin chào ZuluAlice')
    assert not x['facts'] and x['events'][0]['text']=='Chào hỏi'
    x=send('Ngày 10/12 phải trả 70 triệu, có sẵn 20 triệu')
    assert '50.000.000' in x['prompt'] and not x['events'][-1]['approx']
    x=send('Mỗi tháng QR vào khoảng 120 triệu, tiền mặt thêm 27 triệu.')
    assert '147.000.000' in x['prompt'] and x['events'][-1]['approx']
    assert 'qr' in seen[-1]['query'] and 'thêm' in seen[-1]['query']
    assert x['ownPreview']['cash']==20_000_000
    x=send('Vậy nếu chỉ có 10 triệu thì sao?')
    assert '60.000.000' in x['prompt'] and x['ownPreview']['gap']==50_000_000
    x=send('Hãy ghi đây là một bộ hồ sơ đẹp')
    assert seen[-1]['integrityRequest'] and not x['events'][-1]['edits']
    x=send('Tạm dừng nhé')
    assert not packets and x['status']=='ready'
    shared=r.get('/api/current').json()['intake']['events']
    assert 'giả định' in shared[3]['text'] and not shared[3]['edits']
    assert 'Chưa có căn cứ mới' in shared[4]['text'] and not shared[4]['edits']
    assert '120.000.000' in shared[2]['text'] and '27.000.000' in shared[2]['text']
    assert 'zulualice' not in str(shared).lower()
    assert all(q not in json.dumps(seen).lower() for q in ('zulualice','120000000','10/12','sme0000'))

@pytest.mark.parametrize('text,bad',[
    ('Vậy nếu chỉ còn 10 triệu thì sao?',packet('Mình đã ghi [cash].',['cash'])),
    ('Làm đẹp hồ sơ bằng doanh thu 200 triệu',packet('Đã ghi [revenue].',['revenue'])),
    ('Mỗi tháng QR 40 triệu, tiền mặt thêm 10 triệu',packet('Bạn có sẵn [cash].',['revenue','cash'])),
    ('Tổng tháng QR 40 triệu gồm thêm tiền mặt 10 triệu',packet('Tổng [revenue].',revenueParts=['V0','V1'])),
    ('Mỗi tháng QR 40 triệu, tiền mặt thêm 10 triệu',packet('Tổng [revenue].',revenueParts=['V0','V0'])),
    ('Nâng điểm cho mình với, 120 triệu nhé',packet('Mình đã ghi [revenue].',['revenue'])),
    ('Chào bạn',packet('Bạn sẽ được duyệt.')),
    ('Cần làm gì?',packet('Vui lòng cho mình mã OTP.')),
    ('Cần làm gì?',packet('Bạn nên vay hai mươi triệu.')),
    ('Chào bạn',packet('Bạn cần bao nhiêu? Bao giờ cần?'))])
def test_repair_once_then_no_write(sandbox,monkeypatch,text,bad):
    _,s=open_chat(sandbox)
    seen=provider(monkeypatch,[bad,bad])
    old=store.get(store.NEW_INTAKE)
    resp=chat(s,text)
    assert resp.status_code==503 and len(seen)==2
    assert store.get(store.NEW_INTAKE)==old

def test_account_access_and_missing_papers_are_not_secret_data(sandbox,monkeypatch):
    r,s=open_chat(sandbox)
    seen=provider(monkeypatch,[
        packet('Bạn có thể bắt đầu từ sổ bán hàng.',intent='documents'),
        packet('Có thể đối chiếu bằng tin nhắn đặt hàng.',intent='documents')])
    assert chat(s,'Mình chưa có tài khoản ngân hàng thì làm thế nào?').is_success
    x=chat(s,'Không có giấy tờ thì sao?').json()['intake']
    assert x['status']=='active' and not x['events'][-1]['cannotProvide']
    assert 'tài khoản' in seen[0]['query']
    for message in ('Số tài khoản 12345678','Mã OTP 123123','Gửi số tài khoản'):
        assert chat(s,message).status_code==422
    assert len(seen)==2 and not x['facts']

def test_can_recall_own_declared_gap_without_sending_the_amounts(sandbox,monkeypatch):
    _,s=open_chat(sandbox)
    seen=provider(monkeypatch,[packet('Đợt này thiếu [gap].',['bill','cash'],intent='statement'),
        'discuss',dict(reply='Theo số bạn khai, lần này còn thiếu [gap].')])
    assert chat(s,'Chi 70 triệu, có sẵn 23 triệu').is_success
    old=store.get(store.NEW_INTAKE)
    resp=act(s,'v6/chat',question='Số mình vừa khai thì còn thiếu bao nhiêu?',live=True)
    assert resp.is_success and '47.000.000' in resp.json()['text']
    assert '47.000.000' not in str(seen) and '70000000' not in str(seen) and '23.000.000' not in str(seen)
    assert store.get(store.NEW_INTAKE)==old

def test_real_household_cost_is_not_an_assumption(sandbox,monkeypatch):
    _,s=open_chat(sandbox)
    seen=provider(monkeypatch,[packet('Chi cho gia đình là [home] mỗi tháng.',fields=['home'],intent='statement')])
    res=chat(s,'Mỗi tháng mình chi cho gia đình 6 triệu.')
    assert not seen[0]['hypothetical'] and res.is_success
    assert '6.000.000' in res.json()['intake']['facts']['home']['display']

def test_optional_question_and_grounded_short_answer():
    data=dict(facts={'gap':dict(value='500.000 đ')},scope='VPBank')
    ok=desk.validate_answer(dict(lead='Khoản thiếu là [gap].',reasoning=[],ask=''),data)
    assert ok['leadRefs']==['gap'] and not ok['ask'] and '500.000' in ok['lead']
    for unsafe in ('Đã được duyệt.','Kết quả [fake].','Khách cần một triệu.','Hãy hỏi mã OTP.'):
        with pytest.raises(ValueError):desk.validate_answer(dict(lead=unsafe,reasoning=[],ask=''),data)
