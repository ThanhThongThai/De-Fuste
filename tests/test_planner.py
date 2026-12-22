"""Contract tests replace OpenAI at the SDK boundary. They never use a live key."""
import json
from types import SimpleNamespace
import pytest, openai
import settings
from database import store
from agents import agent

@pytest.fixture
def fake_api(monkeypatch,tmp_path):
    monkeypatch.setenv('OPENAI_API_KEY','unit-test-no-network')
    monkeypatch.setenv('VK_CALL_LIMIT','2')
    monkeypatch.setattr(settings,'PRIVATE',tmp_path)
    monkeypatch.setattr(settings,'DB',tmp_path/'state.db')
    store.init()
    capture={}
    class Fake:
        def __init__(self,**kw):
            assert kw['max_retries']==0 and kw['base_url']=='https://api.openai.com/v1'
            self.responses=self
        def __enter__(self):return self
        def __exit__(self,*a):return False
        def create(self,**kw):
            capture['request']=kw
            if capture.get('fail'):raise TimeoutError()
            if 'tools' in kw and kw['tools'][0]['name']=='stress_cashflow':
                capture['follow']=kw
                params=capture.get('follow_params',dict(week=4,delay=1,collect=73,expense=2,failure='none'))
                return SimpleNamespace(output=[SimpleNamespace(type='function_call',name='stress_cashflow',
                    arguments=json.dumps(params))],usage=SimpleNamespace(input_tokens=90,output_tokens=25))
            if 'tools' in kw:
                capture['tool_request']=kw
                return SimpleNamespace(output=[SimpleNamespace(type='function_call',
                    name=capture.get('route','forecast_payments'),arguments=capture.get('args','{}'))],
                    usage=SimpleNamespace(input_tokens=120,output_tokens=15))
            return SimpleNamespace(output_text=json.dumps(capture['data']),usage=SimpleNamespace(input_tokens=321,output_tokens=50))
    monkeypatch.setattr(openai,'OpenAI',Fake)
    capture['data']=dict(stress=dict(week=4,delay=3,collect=82,expense=0,failure='none'),tool='review',focus='receivable_scope',strategy='collect',test='short',evidence=['receivables','cash'],
                         sequence=['short','refused'],critique='Khoản thu có thể về muộn.',
                         question='Bên mua có xác nhận lịch trả tiền không?',lead='Cần đối chiếu phần được tài trợ.')
    return capture

def test_grounded_agent(fake_api):
    i='SME1091'
    r=agent.review(i,store.get(i),True)
    assert r['mode']=='GPT' and r['trial']['negative']==8
    assert r['board']['order'][:2]==['short','refused'] and len(r['board']['risks'])>=3
    q=fake_api['request']
    assert q['store'] is False and q['max_output_tokens']==640 and i not in q['input']
    assert q['text']['format']['strict']
    first=fake_api['tool_request']
    assert first['tool_choice']=='required' and not first['store'] and not first['parallel_tool_calls']
    assert 'SME1091' not in first['input'] and r['diagnostic']['mode']=='GPT'
    assert json.loads(q['input'])['observation']['tool']=='forecast_payments'
    assert store.usage()['calls']==2 and store.usage()['tokensOut']==65
    assert 'Bước ưu tiên' in agent.as_text(i,{'run':r,'docs':{}})

def test_bad_answer_and_budget(fake_api,monkeypatch):
    monkeypatch.setenv('VK_CALL_LIMIT','4')
    fake_api['data'].update(question='Chắc chắn duyệt vay 1 tỷ?',lead='Ký ngay hợp đồng 50 triệu.',test='external',evidence=['private'])
    r=agent.review('SME0007',store.get('SME0007'),True)
    assert not r['lead'] and 'tỷ' not in r['question'] and not r['evidence'] and 'trial' not in r
    assert r['board']['stress']['trials'][1]['mode']=='GPT'
    fake_api['fail']=True
    assert agent.plan({},True)['mode']=='UNAVAILABLE'
    assert agent.plan({},True)['mode']=='LIMIT'
    assert store.usage()['calls']==4
def test_customer_view(fake_api):
    i='SME1091'
    text,ctx=agent.answer(i,'sme',store.get(i),'Có nên vay?',{},True)
    assert 'chưa gửi' in text['text'] and 'Bên mua' not in text['text']
    assert 'receivables' not in fake_api['request']['input']


@pytest.mark.parametrize("route,args",[("sql","{}"),("forecast_operations",'{"id":"SME0009"}')])
def test_unknown_tool_or_arguments_never_execute(fake_api,route,args):
    fake_api.update(route=route,args=args)
    r=agent.review('SME1091',store.get('SME1091'),True)
    assert r['diagnostic']['mode']=='FORMAT' and r['diagnostic']['name']!='sql'
    assert r['board']['best']['total']==57409342
