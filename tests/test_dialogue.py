"""Regression checks for dynamic data, multi-turn binding and chat output safety."""
import json
import pytest
from agents import agent
from chat import dialogue
from database import store
import settings
from finance.engine import M, early_plan
from types import SimpleNamespace


def turn(q,last=None,i='SME1091',role='rm',live=False):
    return agent.answer(i,role,store.default_record(i),q,last or {},live)

def test_followup_recalculates_and_reverses_choice():
    x,prev=turn('Thu sớm 2 tỷ với chiết khấu 1% có lợi không?')
    y,new=turn('Nếu họ đòi 2,5% thì sao?',prev)
    assert prev['amount']==new['amount']==2000 and new['discount']==250
    assert '28.794.795' in x['text'] and '2,4%' in x['text']
    assert '1.944.520' in y['text'] and '30.739.315' in y['text']
    assert y['grid']['rows'][1][-1]==x['grid']['rows'][-1][-1]
    assert y['simulation']['discount']==250
    z,next_ctx=turn('Nếu chỉ thu sớm 1,5 tỷ?',new)
    assert next_ctx['discount']==250 and next_ctx['amount']==1500
    assert len(z['grid']['rows'])==3
    assert 'terms' in next_ctx and 'question' not in next_ctx
    bad,clean=turn('Chiết khấu 20%?',next_ctx)
    assert bad['tool']=='clarify' and clean['discount']==250

def test_discount_limit_vs_full_grid():
    for units in [700,1500,2000,2900]:
        base=early_plan('SME1091',0,0)['total']
        values=[early_plan('SME1091',units*M,bp) for bp in range(301)]
        best=max((v['discount'] for v in values if v['ok'] and v['bufferOK'] and v['total']<base),default=-1)
        assert dialogue._threshold('SME1091',units,base)==best

def test_combined_collection_only_counts_invoice_once():
    ans,_=turn('Nếu vừa trễ 2 tuần vừa chỉ thu 70%?')
    assert len(ans['grid']['rows'])==4
    assert ans['grid']['rows'][-1][1:]==['10','4.035.000.000 đ','801.949.000 đ']
    assert len(turn('Nếu trễ 2 tuần hoặc chỉ thu 70%?')[0]['grid']['rows'])==3
    out,_=turn('Nếu vừa trễ 25 tuần vừa chỉ thu 70%?')
    assert 'ngoài kỳ' in out['text']
    for q in ['Thu trễ 40 tuần','Chỉ thu 120%','Nếu trễ 0 ngày?','Tính tuần 27?']:
        assert turn(q)[0]['tool']=='clarify'
    assert turn('Nếu thêm 500 triệu vốn chủ?',i='SME0009')[0]['grid']['rows'][-1][2]=='4.806.000.000 đ'

def test_case_role_and_recovery():
    assert 'Chưa nên vay' in turn('So sánh các phương án',i='SME0007')[0]['text']
    assert 'Chưa cần' in turn('Có nên vay?',i='SME0024')[0]['text']
    assert 'tuần 21' in turn('Phân tích sâu',i='SME0009')[0]['text']
    assert '403.000.000' in turn('Nếu trễ 2 tuần?',i='SME1333')[0]['text']
    e,_=turn('Thu sớm 2 tỷ nếu chiết khấu 1%?',role='sme')
    assert e['transfer']['kind']=='early' and e['simulation'] is None and e['grid'] is None
    assert 'P-VPB' not in json.dumps(e)

def test_dynamic_refs_remove_false_claims():
    payload=dict(role='rm',facts={'cash':'x'},allowed_probes=['none'])
    x=dialogue.schema_for(payload)
    assert x['properties']['insights']['items']['properties']['ref']['enum']==['cash']
    invalid=dict(insights=[dict(ref='cash',point='Chắc chắn được duyệt 10 tỷ!')],question='',probe='delay')
    with pytest.raises(ValueError):dialogue.validate(invalid,payload)
    good={'ref':'cash','point':'Cần kiểm tra thời điểm tiền thực sự về.'}
    invalid['insights'].append(good)
    invalid['insights'].append(dict(ref='injection',point='Đây là một thông tin ngoài dữ liệu.'))
    val=dialogue.validate(invalid,payload)
    assert val['insights']==[good] and val['probe']=='none'
    payload['role']='sme'
    assert not any(x['point'] for x in dialogue.validate(invalid,payload)['insights'])

def test_single_call_probe_and_minimal_context(monkeypatch,tmp_path):
    import openai
    monkeypatch.setattr(settings,'PRIVATE',tmp_path)
    monkeypatch.setattr(settings,'DB',tmp_path/'isolated.db')
    monkeypatch.setenv('OPENAI_API_KEY','offline-unit')
    monkeypatch.setenv('VK_CALL_LIMIT','2')
    store.init()
    captured=[]
    class Client:
        def __init__(self,**kw):
            assert kw['max_retries']==0
            self.responses=self
        def __enter__(self):return self
        def __exit__(self,*args):return False
        def create(self,**kw):
            assert kw['store'] is False and kw['max_output_tokens']==960
            captured.append(json.loads(kw['input']))
            out=dict(insights=[dict(ref='forecast',point='Cần kiểm tra lịch thu tiền vì ngày chi đến sớm.')],
                     probe='delay',question='Bên mua có xác nhận lịch thu không?')
            return SimpleNamespace(output_text=json.dumps(out),usage=SimpleNamespace(input_tokens=10,output_tokens=10))
    monkeypatch.setattr(openai,'OpenAI',Client)
    r,ctx=turn('Nguyễn Quỳnh Lan hỏi phân tích sâu hồ sơ',live=True)
    assert r['mode']=='GPT' and '10' in r['experiment'] and r['analysis']
    c,_=turn('Tôi cần vay bao nhiêu?',role='sme',live=True)
    assert not c['analysis'] and not c['experiment'] and 'chưa gửi' in c['text']
    assert 'receivables' not in captured[-1]['facts'] and 'decision' not in captured[-1]['facts']
    assert turn('Phân tích sâu',live=True)[0]['mode']=='LIMIT'
    assert len(captured)==2
    content=json.dumps([captured,ctx],ensure_ascii=False).lower()
    assert not any(v in content for v in ['quỳnh','nguyễn','sme1091','lan hỏi'])
