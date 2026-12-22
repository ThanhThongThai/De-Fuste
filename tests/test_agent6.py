"""The web application uses the versioned chat API. All recorded clients below are synthetic."""
import json
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from test_review import sandbox,act
from agents import agent, approval, critique
from finance import engine
from chat import free_chat
from database import store
from agents import workflow
from test_exchange import pair
from test_intake_routes import newcomer
from test_desk import ask

def chat(c,text):
    return act(c,'v6/interview',action='answer',live=True,text=text)

def packet(reply,fields=(),trial=None,**kw):
    return dict(reply=reply,entries=[dict(marker='V'+str(i),field=k) for i,k in enumerate(fields)],
        accept=[],focus='none',relationship='none',specialty='',trial=trial or dict(marker='none',field='none'))|kw

def test_open_question_then_trial_correction_report(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    result=act(s,'v6/interview',action='start',live=True,checked=True).json()['intake']
    assert result['prompt']=='' and not result['events']
    packets=[
        packet('Bạn in bao bì và cần bù [gap] trước ngày [due].',['bill','due','cash'],specialty='xưởng in bao bì'),
        packet('Với [trialValue] có sẵn, bạn sẽ cần bù [trialGap].',trial=dict(marker='V0',field='cash')),
        packet('Mình đã sửa tiền sẵn có. Bạn còn thiếu [gap].',['cash']),
        packet('Số tiền cần thanh toán là [bill]. Khoản thiếu hiện là [gap].')]
    seen=[]
    def reply(payload,live,**kw):
        assert live and kw['instructions']==free_chat.SYSTEM
        seen.append(payload)
        return dict(**kw['validate'](packets.pop(0),payload),mode='GPT')
    monkeypatch.setattr(agent,'plan',reply)
    x=chat(s,'Xưởng in bao bì ZuluAlice phải trả 95 triệu vào 20/12, có sẵn 30 triệu').json()['intake']
    assert '65.000.000' in x['prompt'] and x['facts']['specialty']['display']=='Xưởng in bao bì'
    x=chat(s,'Nếu chỉ có 20 triệu thì sao?').json()['intake']
    assert '75.000.000' in x['prompt'] and x['ownPreview']['cash']==30_000_000
    x=chat(s,'Sửa lại còn 45 triệu').json()['intake']
    assert x['ownPreview']['gap']==50_000_000
    y=chat(s,'Tóm tắt giúp mình').json()['intake']
    assert y['origin']=='online' and y['status']=='active' and '50.000.000' in y['prompt']
    assert seen[0]["query"].startswith("xưởng in bao bì")
    assert seen[0]['route']=='new' and seen[3]['history'][-1]['fields']==['cash']
    assert all(x not in json.dumps(seen).lower() for x in ['zulualice','95000000','20/12','sme0000'])
    assert act(s,'v6/interview',action='submit',checked=True).is_success
    assert r.get('/api/current').json()['intake']['report']
    assert not packets

def test_error_never_answers_with_a_script(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1333')
    assert act(s,'v6/interview',action='start',checked=True,live=True).is_success
    before=store.get('SME1333')
    monkeypatch.setattr(agent,'plan',lambda *a,**kw:dict(mode='LIMIT'))
    assert chat(s,'Tôi cần trả 100 triệu').status_code==503
    assert store.get('SME1333')==before
    assert act(s,'v6/chat',question='Tôi kinh doanh gì?',live=True).status_code==503
    error=json.loads(act(r,'desk',question='Dòng tiền ra sao?',live=True).text.splitlines()[-1])
    assert error['kind']=='error' and error['status']==503
    assert chat(r,'Bổ sung 90 triệu').status_code==403
    assert chat(s,'Xem hồ sơ SME0009').status_code==422 or not store.get('SME1333')['intake']['events']

def test_counterchecks_selected_from_evidence_not_demo_ids(sandbox,monkeypatch):
    r=sandbox('rm')
    assert r.post('/api/open',json={'id':'SME0026'}).is_success
    original=agent.plan
    seen=[]
    def fake(payload,live,**kw):
        if not live:return original(payload,False,**kw)
        seen.append(payload)
        obj=['assess','collection',dict(lead='Cần xác minh trước khi chọn cách xử lý.',reasoning=[dict(text='Nếu thu muộn, vốn cần chuẩn bị là [check1].',refs=['check1'])],ask='')][len(seen)-1]
        return dict(mode='GPT',**kw['validate'](obj,payload))
    monkeypatch.setattr(agent,'plan',fake)
    t,c=ask(r,'So sánh các phương án vốn và kiểm tra điều gì có thể làm thay đổi quyết định?',deep=True,live=True)
    assert t['tool']=='assess' and t['writer']=='GPT' and len(seen)==3
    assert 'check1' in t['extra']['checksRun'] and t['facts']['check1']['value'] in t['reasoning'][0]['text']
    assert 'SME0026' not in json.dumps(seen)
    assert len(c['cash'])==26

def test_personal_portal_model_controls_reply(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1333')
    stack=['discuss',dict(reply='Bạn đang làm logistics, mình chưa biết tuyến vận tải cụ thể.')]
    def fake(payload,live,**kw):
        assert 'decision' not in payload and 'vận tải' in payload['profile']['industry']
        return dict(mode='GPT',**kw['validate'](stack.pop(0),payload))
    monkeypatch.setattr(agent,'plan',fake)
    result=act(s,'v6/chat',question='Tôi kinh doanh gì?',live=True).json()
    assert not stack and result['mode']=='GPT' and 'tuyến vận tải' in result['text']

def test_checkpoint_reopens_but_cannot_change_decision(sandbox):
    k=approval.begin('digest')
    with pytest.raises(HTTPException):approval.decide(k,'other','approve')
    approval.decide(k,'digest','reject')
    with pytest.raises(HTTPException):approval.decide(k,'digest','approve')

@pytest.mark.parametrize('case',['SME0009','SME0007','SME1091','SME0026','SME0583'])
def test_independent_cash_check(case):
    f=engine.summary(case)
    critique.check(f)
    with pytest.raises(ValueError):critique.check({**f,'cash':[1]*26})

@pytest.mark.parametrize('packet_',[
    packet('Thông tin là [need].'),packet('Bạn cần vay 500 triệu.'),
    packet('Bạn đã được phê duyệt.'),packet('Ngày trả là [due].',['due']),
    packet('Theo hồ sơ bạn đã kinh doanh từ lâu.')])
def test_no_invented_facts(packet_):
    t=SimpleNamespace(b=SimpleNamespace(text='30 triệu'),profile={'route':'new'},tokens=[dict(kind='money',value=30000000)],
        payload={'query':'V0','markers':{'V0':'money'}},iv={'facts':{},'prompt':''},candidates={})
    with pytest.raises(ValueError):free_chat.validate(t,packet_)

def test_retry_rewrites_once_without_replanning(sandbox,monkeypatch):
    r=sandbox('rm')
    assert r.post('/api/open',json={'id':'SME0583'}).is_success
    seen=[]
    def planner(payload,live,**kw):
        seen.append(kw['instructions'])
        if len(seen)==1:return dict(mode='GPT',tool='profile')
        if len(seen)==2:return dict(mode='FORMAT')
        assert len(seen)==3 and 'Viết lại' in kw['instructions']
        obj=dict(lead='Hồ sơ cho biết ngành [sector].',reasoning=[dict(text='Cần kiểm tra [missing].',refs=['missing'])],ask='')
        return dict(mode='GPT',**kw['validate'](obj,payload))
    monkeypatch.setattr(agent,'plan',planner)
    result,c=ask(r,'Họ đang làm gì?',deep=True,live=True)
    assert len(seen)==3 and 'Dệt may' in result['lead'] and c['pendingAnalysis']

def test_acknowledgement_does_not_restart_known_customer(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1339')
    act(s,'v6/interview',action='start',checked=True,live=True)
    seen=[]
    def reply(req,live,**kw):
        seen.append(req)
        o=packet('Bạn đang tính chuyển hẳn từ dịch vụ sang quán cà phê. Khoản chi nào cần lo trước?',relationship='switch') if len(seen)==1 else packet('Mình hiểu rồi. Bạn đã tính chi phí mặt bằng chưa?',focus='rent')
        return dict(mode='GPT',**kw['validate'](o,req))
    monkeypatch.setattr(agent,'plan',reply)
    assert chat(s,'Định chuyển hẳn sang mở quán cà phê').is_success
    v=chat(s,'Đúng rồi').json()['intake']
    assert 'Đã chuyển' in v['facts']['relationship']['display']
    assert seen[-1]['query']=='đúng rồi' and 'cà phê' in seen[-1]['history'][-1]['customer']
    assert seen[-1]['route']=='partial' and len(seen)==2
    assert not any(secret in json.dumps(seen,ensure_ascii=False) for secret in ('SME1339','Bình Minh','Dịch vụ Bình Minh'))
