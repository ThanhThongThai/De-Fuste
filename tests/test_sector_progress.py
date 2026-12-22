"""No live calls. Exercise sector transitions after cafe project messages."""
from pathlib import Path
import json
import pytest
from test_review import sandbox
from test_exchange import pair
from test_interview import answer,perform
from agents import agent
from database import store
from intake import interview as iv, interview_ai as ia, business_context as bc

P=bc.snapshot(iv.THIN,store.default_record(iv.THIN))
REQUEST='mình muốn vay để mở quán cafe bạn có dịch vụ vay nào tốt không'
AMOUNT='mình cần vay 200 triệu'
PROOF=json.loads((Path(__file__).resolve().parents[1]/'docs'/'kiem-thu-chuyen-nganh-521.json').read_text(encoding='utf8'))

def step(x,text,live=False):
    return iv.response(x,text,live,profile=P)[0]

def started():
    x=step(step(iv.new(P),AMOUNT),REQUEST)
    assert x['asked']=='sectorCheck'
    return x

@pytest.mark.parametrize('reply',['mở hẳn hoạt động','Mở hẳn luôn ạ', 'chuyển hẳn', 'làm hẳn bên mới',
    'Tôi chuyển hẳn sang công việc mới.', 'nghỉ hẳn nghề cũ', 'không làm dịch vụ nữa', 'không làm song song'])
def test_switch_progress(reply):
    x=step(started(),reply)
    assert x['asked']=='costType' and x['facts']['relationship']==bc.CHANGED
    assert x['events'][-1]['edits'] and x['facts']['need']==200000000
    y=step(x,'cả hai')
    assert y['facts']['relationship']==bc.CHANGED and y['asked']=='bill'
    assert y['facts']['costType']=='Cả đầu tư và vận hành'
    for t in ['300 triệu','20/12','100 triệu','tiền bán hàng tại quán mới','không có khoản vay']:
        y=step(y,t)
        assert 'sectorCheck'!=y['asked'] and 'nghiệm thu' not in y['prompt']
    assert y['status']=='ready' and not iv.missing(y['facts'],P)
    assert y['facts']['bill']==300000000

@pytest.mark.parametrize('reply',['vẫn giữ công việc cũ','Tôi vẫn làm song song cả hai công việc.','không bỏ việc cũ','vẫn làm cả hai'])
def test_parallel_only(reply):
    x=step(started(),reply)
    assert x['facts']['relationship']==bc.ADDED and x['asked']=='costType'
    assert 'costType' not in x['facts']

@pytest.mark.parametrize('reply',['đúng rồi','mình chưa chốt','không chuyển hẳn','vẫn đang phân vân','chưa mở thêm','đúng tôi muốn kinh doanh quán cafe'])
def test_ambiguous_does_not_block_or_invent(reply):
    x=step(started(),reply)
    assert not x['facts'].get('relationship')
    assert 'sectorCheck' in iv.missing(x['facts'],P) and x['asked']=='costType'
    view=iv.view(iv.THIN,dict(store.default_record(iv.THIN),intake=x),False)
    if reply=='mình chưa chốt':
        assert 'sectorCheck' in x['skipped'] and 'reconcile' not in view
    else:assert view['reconcile']
    y=step(x,'cả hai')
    assert y['asked']=='bill' and 'relationship' not in y['facts']
    assert step(y,'chuyển hẳn')['facts']['relationship']==bc.CHANGED

def test_product_request_with_question_mark():
    x=step(step(iv.new(P),AMOUNT),REQUEST+'?')
    assert x['facts']['purpose']==bc.STARTUP and x['asked']=='sectorCheck'

def test_old_session_recovers_without_rewriting_old_events():
    x=started()
    x['counts']['sectorCheck']=2
    before=json.dumps(x)
    state=dict(store.default_record(iv.THIN),intake=x)
    assert iv.view(iv.THIN,state,False)['reconcile'] and json.dumps(x)==before
    for reply in ['mở hẳn hoạt động','Tôi chuyển hẳn sang công việc mới.']:
        y=step(x,reply)
        assert y['asked']=='costType' and y['facts']['relationship']==bc.CHANGED
        assert y['events'][:-1]==x['events'] and json.dumps(x)==before
        assert 'reconcile' not in iv.view(iv.THIN,dict(state,intake=y),False)
    assert step(x,'mua máy pha và nhập nguyên liệu')['asked']=='bill'

def test_replay_actual_responses(sandbox,monkeypatch):
    seen=[]
    def replay(payload,live,*,instructions,schema,validate):
        record=PROOF[len(seen)]
        assert live and instructions==iv.INSTRUCTIONS and payload==record['input']
        seen.append(payload)
        return dict(mode='GPT',**validate(record['raw'],payload))
    monkeypatch.setattr(agent,'plan',replay)
    r,s=pair(sandbox,iv.THIN)
    assert perform(s,'start',checked=True).is_success
    answer(s,AMOUNT)
    for i,t in enumerate([REQUEST,'mở hẳn hoạt động','cả hai']):
        res=perform(s,'answer',text=t,live=True).json()['intake']
        assert res['origin']=='online' and res['prompt']==PROOF[i]['raw']['question']
        if i:
            assert res['facts']['relationship']['display']==bc.CHANGED
            assert 'song song' not in res['prompt']
    assert r.get('/api/current').json()['intake']['facts']['relationship']['display']==bc.CHANGED
    assert len(seen)==3

@pytest.mark.parametrize('intent,expected',[('switch',bc.CHANGED),('parallel',bc.ADDED)])
def test_proposal_needs_confirmation(monkeypatch,intent,expected):
    def mock(payload,live,*,instructions,schema,validate):
        assert 'proposeRelation' in schema['required'] and 'sectorReply' in payload
        assert 'zulu' not in json.dumps(payload).lower()
        obj=dict(items=[],focus='costType',question='Bạn cần sửa quán hay mua thiết bị?',basis='Cần tách chi phí mở quán.',proposeRelation=intent)
        return dict(mode='GPT',**validate(obj,payload))
    monkeypatch.setattr(agent,'plan',mock)
    x=step(started(),'từ giờ đây là hướng đi duy nhất Zulu',True)
    assert x['origin']=='proposal' and x['asked']=='sectorCheck' and 'relationship' not in x['facts']
    assert 'Zulu' not in json.dumps(x)
    y=step(x,'đúng rồi')
    assert y['facts']['relationship']==expected and y['asked']=='costType'
    assert 'relationship' not in step(x,'không phải')['facts']

def test_model_cannot_ask_same_sector_under_different_label(monkeypatch):
    def mock(payload,live,*,instructions,schema,validate):
        obj=dict(items=[],focus='costType',question='Bạn mở thêm hay chuyển hẳn sang quán mới?',basis='Để tách chi phí mở quán.')
        with pytest.raises(ValueError):validate(obj,payload)
        return dict(mode='FORMAT')
    monkeypatch.setattr(agent,'plan',mock)
    x=step(started(),'mở hẳn hoạt động',True)
    assert x['origin']=='fallback' and x['asked']=='costType' and x['facts']['relationship']==bc.CHANGED

def test_safe_quantity():
    assert ia.prose('Phân biệt hai hoạt động.',[],False)
    for unsafe in ('Cần trả hai triệu.', 'Cần trả cả hai tỷ đồng.', 'Chỉ cần chuyển hai triệu.'):
        with pytest.raises(ValueError):ia.prose(unsafe,[],False)

@pytest.mark.parametrize('message,expected',[('Tôi chuyển hẳn sang công việc mới.',bc.CHANGED),('Tôi vẫn làm song song cả hai công việc.',bc.ADDED)])
def test_late_sector_confirmation_keeps_current_cost_question(message,expected):
    x=step(started(),'đúng rồi')
    y=step(x,message)
    assert y['facts']['relationship']==expected and y['asked']=='costType'
    assert y['counts']['costType']==1 and 'costType' not in y['facts']
    assert step(y,'cả hai')['asked']=='bill'
