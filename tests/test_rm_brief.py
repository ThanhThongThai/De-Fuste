"""RM-only interpretation on disposable cases without network."""
import json
import pytest
from chat import rm_brief
from agents import agent
from database import store
from test_review import sandbox,act
from test_exchange import pair
from test_interview import perform,answer,FIRST,NEXT
from test_intake_routes import newcomer
from test_reports import report
from test_triage import share,preview

def scenario(sandbox):
    r,s=pair(sandbox,'SME1339')
    perform(s,'start',checked=True)
    answer(s,FIRST)
    answer(s,NEXT)
    answer(s,'Bên bán đồng ý cho lùi 30 ngày.')
    return r,s

def intake(c):return c.get('/api/current').json()['intake']

TEXT=dict(heading='Kiểm tra hạn trả mới trước khi tính mức cần ứng',
    reading='Khoản thu dự kiến về sau hạn trả ban đầu nhưng khách khai được lùi hạn. Nếu đúng, nhu cầu ứng tiền có thể thay đổi.',
    alternative='Nếu bên bán đồng ý, tiền có thể về kịp. Nếu hạn cũ còn hiệu lực, cần xác định phần thiếu trong thời gian chờ.',
    action='Hãy kiểm tra thỏa thuận của bên bán cho chính đợt thanh toán này.')

def test_story_and_verbal_proof(sandbox):
    r,s=scenario(sandbox)
    b=intake(r)['rationale']['brief']
    assert b['next']['key']=='extensionProof' and '04/01/2027' in b['example'] and '6 ngày' in b['example']
    assert '7 ngày' in b['alternative'] and '235.000.000' in b['alternative']
    assert 'rationale' not in intake(s)
    assert perform(s,'submit',checked=True).is_success
    assert perform(r,'follow',topic=b['next']['key']).is_success
    assert 'bằng văn bản' in intake(s)['prompt']
    x=answer(s,'Chỉ xác nhận bằng lời thôi.')
    assert 'extensionProof' in x['facts'] and 'source' not in x['facts']
    assert perform(s,'submit',checked=True).is_success
    assert 'bằng lời' in report(r,2).json()['rationale']['brief']['update']
    assert 'bằng lời' not in report(r,1).json()['rationale']['brief']['update']

def test_refusal_changes_analysis(sandbox):
    r,s=scenario(sandbox)
    perform(r,'follow',topic='extensionProof')
    answer(s,'Bên bán không đồng ý cho lùi.')
    b=intake(r)['rationale']['brief']
    assert '24 ngày' in b['example'] and '6 ngày' not in b['example'] and 'delayDays' not in intake(s)['facts']

def test_live_guard_and_historical_sidecar(sandbox,monkeypatch):
    r,s=scenario(sandbox)
    assert share(s,preview(s).json()).is_success
    assert perform(s,'submit',checked=True).is_success
    first=report(r).json()
    seen=[]
    def mock(data,live,**options):
        seen.append(data)
        assert live and options['instructions']==rm_brief.SYSTEM
        return dict(mode='GPT',**options['validate'](TEXT.copy(),data))
    monkeypatch.setattr(agent,'plan',mock)
    assert act(s,'interview/brief',live=True).status_code==403
    assert act(r,'interview/brief',live=False).status_code==422
    assert not seen
    reply=act(r,'interview/brief',live=True).json()['intake']
    assert reply['commentary']['mode']=='GPT' and reply['commentary']['reading']==TEXT['reading']
    assert 'commentary' not in intake(s)
    assert not any(c.isdigit() for c in str(seen)) and all(word not in str(seen) for word in ('SME','statement','sao kê',FIRST))
    assert act(r,'interview/brief',live=True).is_success and len(seen)==1
    assert report(r).json()['hash']==first['hash']
    assert perform(r,'follow',topic='difference').is_success
    answer(s,'Để dự phòng phát sinh.')
    assert 'commentary' not in intake(r)
    assert perform(s,'submit',checked=True).is_success
    assert 'commentary' not in report(r,2).json()
    assert report(r,1).json()['commentary']==reply['commentary']
    assert not any(TEXT['reading'] in str(x) for x in r.get('/api/history').json())

def test_new_and_failed_generation(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    assert act(r,'interview/brief',live=True).status_code in (403,409)
    perform(s,'start',checked=True)
    answer(s,'Tôi bán tạp hóa, có đơn hàng lớn nên cần vay 70 triệu để nhập hàng.')
    monkeypatch.setattr(agent,'plan',lambda *a,**k:dict(mode='LIMIT'))
    x=act(r,'interview/brief',live=True).json()['intake']
    assert 'briefNotice' in x and x['rationale']['brief']['mode']=='LOCAL'
    assert 'đặt cọc' in x['rationale']['brief']['alternative'] and 'commentary' not in x
    monkeypatch.setattr(agent,'plan',lambda *a,**k:dict(mode='GPT',**TEXT))
    draft=act(r,'interview/brief',live=True).json()['intake']['commentary']
    assert perform(s,'submit',checked=True).is_success
    assert report(r).json()['commentary']['when']==draft['when']
    assert intake(r)['canNarrate'] is False

def test_stale_live_turn_is_discarded(sandbox,monkeypatch):
    r,s=scenario(sandbox)
    def fake(*a,**k):
        answer(s,'Tôi có sẵn 54 triệu.')
        return dict(mode='GPT',**TEXT)
    monkeypatch.setattr(agent,'plan',fake)
    assert act(r,'interview/brief',live=True).status_code==409
    assert 'commentary' not in intake(r) and not rm_brief.RUNNING

@pytest.mark.parametrize('bad',['Khách được phê duyệt ngay.','Số tiền phải trả là 999 triệu đồng.','Tôi đã xác minh toàn bộ giấy tờ.','<script>test</script>'])
def test_review_output_validation(bad):
    with pytest.raises(ValueError):rm_brief.validate(dict(TEXT,reading=TEXT['reading']+bad),{})
