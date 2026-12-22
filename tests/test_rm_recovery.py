"""RM operating-cost scenario, with the real graph and an isolated provider boundary."""
import json
import pytest
from fastapi.testclient import TestClient
from agents import agent
import app
from chat import desk
from finance import engine
from chat import inquiry
from database import store
from test_review import act, sandbox

QUESTION=('Nếu giảm 20% chi phí vận hành thì doanh nghiệp có thể phục hồi không? '
          'Có nên vay thêm để tiếp tục kinh doanh không?')
BAD=dict(lead='Giảm 20% chi phí vẫn chưa đủ.',reasoning=[],ask='')
GOOD=dict(lead='Giảm [reduction] giúp tiết kiệm [saving] mỗi tháng. Chưa nên vay để bù lỗ.',
          reasoning=[dict(text='Mức cần giảm là [targetrate] nếu doanh thu và biên gộp giữ nguyên.',
                          refs=['targetrate','target'])],ask='')

def open_rm(sandbox,case='SME0007'):
    r=TestClient(app.app,cookies=sandbox('rm').cookies,headers={'x-von-kip':'1'})
    assert r.post('/api/open',json={'id':case}).is_success
    return r

def provider(monkeypatch,*packets):
    original=agent.plan
    seen=[]
    replies=iter(packets)
    def fake(payload,live,**kw):
        if not live:return original(payload,False,**kw)
        seen.append((payload,kw['instructions']))
        obj=next(replies)
        if isinstance(obj,dict) and 'mode' in obj:return obj
        if 'functions' in kw:assert obj in {x['name'] for x in kw['functions']}
        elif payload['facts']:
            allowed=kw['schema']['properties']['reasoning']['items']['properties']['refs']['items']['enum']
            assert set(allowed)==set(payload['facts'])
        try:return dict(mode='GPT',**kw['validate'](obj,payload))
        except (ValueError,KeyError,TypeError):return dict(mode='FORMAT')
    monkeypatch.setattr(agent,'plan',fake)
    return seen

def send(r,q=QUESTION,deep=True):
    response=act(r,'desk',question=q,live=True,deep=deep)
    assert response.is_success,response.text[:150]
    return [json.loads(line) for line in response.text.splitlines()]

def test_rejected_writing_still_shows_verified_recovery(sandbox,monkeypatch):
    r=open_rm(sandbox)
    before=store.get('SME0007')
    # The second attempt cites real evidence, but violates the operating-loss rule.
    unsafe=dict(lead='Nên vay thêm để bù lỗ. [saving] ZuluSecret',reasoning=[],ask='')
    seen=provider(monkeypatch,'assess','breakeven',BAD,unsafe,'continue_topic',GOOD)
    events=send(r)
    assert [x['stage'] for x in events[:-1]]==[1,2,3]
    assert events[1]['tool']==events[2]['tool']=='recovery'
    assert events[-1]['kind']=='result'
    t=events[-1]['turn']
    assert t['writer']=='CALCULATION' and t['tool']=='recovery' and t['blocks']==['recovery']
    assert 'AI' in t['extra']['notice'] and 'chưa lưu' in t['extra']['notice']
    rec=t['extra']['recovery']
    assert t['args']['rate']==rec['percent']==20
    assert rec['saving']==116_538_200 and rec['target']==229_460_657 and rec['targetRate']=='39,38%'
    assert rec['negative']==23 and rec['gap']==2_649_217_800
    f=engine.analysis('SME0007')
    assert rec['curve']==[v+116_538_200*12*n//52 for n,v in enumerate(f['cash'],1)]
    assert t['snapshot']['cash']==f['cash'] and 'run' not in t['snapshot']
    assert t['facts']['check1']['value']==engine.money(rec['target'])
    assert '20%' in t['lead'] and 'chưa đủ' in t['lead'] and 'Chưa nên vay' in t['decision']
    assert not t['reasoning'] and not t['ask']
    assert len(seen)==4 and seen[1][0]['primary']=='recovery'
    assert '20' not in seen[0][0]['query'] and 'SME0007' not in str(seen)
    assert not {'product0','cap0','cost0','debt'} & seen[2][0]['facts'].keys()
    assert 'Bỏ mọi con số' in seen[3][1]
    audit=store.events('SME0007')[0]['info']
    assert 'CALCULATION' in audit and 'guard number,loss' in audit
    assert 'ZuluSecret' not in str((events,audit,seen)) and BAD['lead'] not in str(events)
    assert store.get('SME0007')==before and events[-1]['case']['pendingAnalysis']
    again=send(r,'Giải thích kỹ hơn nhé',deep=False)[-1]
    assert again['turn']['writer']=='GPT' and again['turn']['args']['rate']==20
    assert again['turn']['carry']==['20%'] and 'ZuluSecret' not in str(seen)
    assert again['case']['rev']==before['rev']+1 and store.usage()['calls']==0

def test_repair_success_and_followup_changes_only_scenario(sandbox,monkeypatch):
    r=open_rm(sandbox)
    seen=provider(monkeypatch,'partial','breakeven',dict(lead='[bogus]',reasoning=[],ask=''),GOOD,
                  'continue_topic',BAD,BAD)
    t=send(r)[-1]['turn']
    assert t['writer']=='GPT' and '20%' in t['lead'] and '116.538.200' in t['lead']
    assert '39,38%' in t['reasoning'][0]['text'] and 'notice' not in t['extra']
    assert 'guard reference' in store.events('SME0007')[0]['info']
    before=store.get('SME0007')
    later=send(r,'Thế nếu giảm 40%?',deep=False)[-1]['turn']
    assert later['writer']=='CALCULATION' and later['reused'] and not later['carry']
    assert later['extra']['recovery']['saving']==233_076_400
    assert later['facts']['cutresult']['value']=='đủ' and later['extra']['recovery']['negative']==23
    assert 'Chưa nên vay' in later['decision']
    assert store.get('SME0007')==before and len(seen)==7

@pytest.mark.parametrize('q,rate',[
    ('Chi phí vận hành giảm 12,5% thì sao?',12.5),
    ('Giảm chi phí hoạt động 15 phần trăm thì sao?',15),
    ('Giảm 0% chi phí vận hành thì sao?',0),
    ('Cắt 100% chi phí vận hành?',100)])
def test_rate_bound_before_planner_or_previous_collection(sandbox,monkeypatch,q,rate):
    r=open_rm(sandbox)
    provider(monkeypatch,'compare',BAD,BAD)
    turn=send(r,q,deep=False)[-1]['turn']
    assert turn['tool']=='recovery' and turn['args']['rate']==rate
    assert turn['extra']['recovery']['percent']==rate
    assert turn['extra']['recovery']['saving']==int(582691000*rate/100)

def test_no_cross_case_or_discount_confusion_and_ambiguous_input(sandbox,monkeypatch):
    r=open_rm(sandbox,'SME1091')
    seen=provider(monkeypatch,'early',dict(lead='Chiết khấu [earlyrate].',reasoning=[],ask=''))
    for q in ('Giảm 20% hay 40% chi phí vận hành?', 'Giảm chi phí vận hành còn 80%?',
              'Giảm -1,5% chi phí vận hành?', 'Giảm chi phí vận hành xuống 20%?',
              'Giảm 101% chi phí vận hành?','Giảm 20% chi phí vận hành cho SME0007?'):
        assert act(r,'desk',question=q,live=True).status_code==422
    assert not seen
    t=send(r,'Thu sớm 2 tỷ, chiết khấu 1% thì sao?',deep=False)[-1]['turn']
    assert t['tool']=='early' and t['args']['rate']==1

def test_no_preview_for_unavailable_or_unverified_work(sandbox,monkeypatch):
    r=open_rm(sandbox)
    before=store.get('SME0007')
    seen=provider(monkeypatch,dict(mode='FORMAT'),'recovery',dict(mode='LIMIT'),
                  'recovery',BAD,dict(mode='UNAVAILABLE'),'recovery',BAD,BAD,
                  'recovery',dict(mode='FORMAT'))
    for q,deep in [(QUESTION,False),(QUESTION,False),(QUESTION,False),
                   ('Phân tích hòa vốn',False),(QUESTION,True)]:
        last=send(r,q,deep)[-1]
        assert last['kind']=='error' and last['status']==503 and 'turn' not in last
    assert len(seen)==11 and store.get('SME0007')==before
    assert r.post('/api/open',json={'id':'SME0009'}).is_success
    before=store.get('SME0009')
    provider(monkeypatch,'recovery',BAD,BAD)
    last=send(r,deep=False)[-1]
    assert last['kind']=='error' and last['status']==503 and store.get('SME0009')==before

def test_exact_whole_dong_threshold_is_not_rounded_up_again():
    f=dict(loss=True,opex=258_519_000,grossMargin=0.1321,opexRatio=0.2055,cash=[0]*26,buffer=0)
    r=inquiry.recovery(f,20)
    assert r['target']==92_337_200 and r['targetRate']=='35,72%'
    assert r['target']*2055==f['opex']*(2055-1321)
    # A fractional threshold still rounds up, never down.
    assert inquiry.recovery({**f,'opex':f['opex']+1},20)['target']==92_337_201

def test_inconsistent_numbers_stop_before_writing(sandbox,monkeypatch):
    r=open_rm(sandbox)
    before=store.get('SME0007')
    seen=provider(monkeypatch,'recovery')
    original=desk.cards_for
    def mismatch(*args):
        result=original(*args)
        result['extra']['recovery']['negative']+=1
        return result
    monkeypatch.setattr(desk,'cards_for',mismatch)
    last=send(r,deep=False)[-1]
    assert last['kind']=='error' and 'turn' not in last and len(seen)==1
    assert store.get('SME0007')==before

def test_no_preview_after_case_switch(sandbox,monkeypatch):
    r=open_rm(sandbox)
    before=store.get('SME0007')
    provider(monkeypatch,'recovery',BAD,BAD)
    original=desk.recovery_calculation
    def switch(t):
        assert r.post('/api/open',json={'id':'SME0009'}).is_success
        return original(t)
    monkeypatch.setattr(desk,'recovery_calculation',switch)
    last=send(r,deep=False)[-1]
    assert last['kind']=='error' and last['status']==409 and 'turn' not in last
    assert store.get('SME0007')==before

def test_no_unverified_or_contradictory_conclusions():
    facts={k:dict(value=v) for k,v in [('cutresult','chưa đủ'),('saving','116.538.200 đ'),('targetrate','39,38%'),
                                       ('reduction','20%'),('margin','15,24%')]}
    p=dict(tool='recovery',facts=facts,scope='VPBank',loss=True)
    for text in ('Giảm 20% là đủ.', 'Đã duyệt [saving].', 'Cần vay [saving].',
                 'Nên tiếp tục vay [saving].','Giảm [reduction] sẽ hòa vốn.',
                 'Không nên vay ngay. Nhưng nên vay [saving] vào tháng sau.',
                 'Giảm [reduction] là doanh nghiệp hồi phục hoàn toàn.',
                 'Không thể hòa vốn, nhưng giảm [reduction] chắc chắn sẽ hòa vốn.',
                 'Giảm [reduction] là đủ để hòa vốn.', 'Biên gộp [margin].',
                 'Chưa [cutresult] để hòa vốn.', '[other]', 'Vui lòng cho biết OTP.'):
        with pytest.raises(ValueError):desk.validate_answer(dict(lead=text,reasoning=[],ask=''),p)
    for text in ('Giảm [reduction] chưa đủ để hòa vốn. Chưa nên vay thêm.',
                 'Không nên vay ngay. Giảm [reduction] chưa đủ để đạt hòa vốn.',
                 'Chưa nên tiếp tục vay. Để đạt hòa vốn cần giảm [targetrate].',
                 'Giảm [reduction] không giúp hòa vốn.'):
        ok=desk.validate_answer(dict(lead=text,reasoning=[],ask=''),p)
        assert ok['leadRefs'] and '[' not in ok['lead']
