"""Profile-aware interviews with captured synthetic replies. No network or API credentials."""
import json
from pathlib import Path
import pytest
from test_review import sandbox,act
from test_exchange import pair
from test_interview import perform,answer
from test_interview_ai import mock_model
from intake import interview as iv, business_context as bc, interview_ai as ai
from finance import engine
from database import store
from agents import agent

PROOF=json.loads((Path(__file__).resolve().parents[1]/'docs'/'kiem-thu-api-43.json').read_text(encoding='utf8'))

def request_43(t):
    # The archived requests predate the explicit route. Every other field must match.
    old=t['request']
    return {**old,'profile':dict(old['profile'],intakeMode='partial')}

def profile(i=iv.THIN):
    return bc.snapshot(i,store.default_record(i))

def test_two_sessions_with_separate_roles(sandbox,monkeypatch):
    r,s=pair(sandbox,iv.THIN)
    turns=PROOF['turns']
    actual_plan=agent.plan
    captured=mock_model(monkeypatch,[t['returned'] for t in turns])
    assert 'profile' not in r.get('/api/current').json()['intake']
    for j,t in enumerate(turns):
        if j in (0,2):
            start=perform(s,'start',checked=True).json()['intake']
            assert 'dịch vụ cho doanh nghiệp' in start['prompt'] and 'profile' not in start
        res=perform(s,'answer',text=t['message'],live=True).json()['intake']
        rm=r.get('/api/current').json()['intake']
        assert res['prompt']==t['question'] and res['origin']=='online'
        assert res['events'][-1]['origin']==('opening' if not j%2 else 'online')
        assert rm['basis']==t['basis'] and t['basis'] not in json.dumps(res,ensure_ascii=False)
        assert not {'profile','checks','metrics','basis','compare'}.intersection(res)
        assert captured[j]==request_43(t) and len(captured)==j+1
        assert rm['profile']['industry']=='Dịch vụ B2B' and rm['profile']['months']==10
        assert rm['profile']['staff']==2 and len(rm['profile']['missing'])==2
        assert not rm['compare'] and rm['locked']
        states={x['field']:x['status'] for x in rm['checks']}
        if j==0:
            assert states['activity']=='conflict' and captured[0]['allowed']==['sectorCheck']
        if j==1:
            assert states['activity']=='declared' and captured[1]['last']=='sectorCheck'
            assert captured[1]['address']=='chị'
            assert perform(s,'stop').is_success and 'profile' not in r.get('/api/current').json()['intake']
        if j==2:
            assert states['bill']==states['cash']=='near' and states['activity']=='match'
            assert states['due']=='match' and states['specialty']=='declared'
            assert rm['metrics']['gap']['value']==235_000_000
        if j==3:
            assert 'days' not in rm['facts'] and 'payday' not in rm['facts']
            assert states['terms']==states['proof']=='declared'
    raw=json.dumps(captured,ensure_ascii=False)
    for x in ('An Thái','Bình Minh','SME1339','Bắc Ninh','287000000','286954000','51654000','2026-12-05','05/12','CIC','300000000'):
        assert x not in raw
    assert perform(r,'follow',topic='debt').json()['intake']['basis']==''
    assert perform(s,'answer',text='Không vay',live=True).json()['intake']['events'][-1]['origin']=='rm'
    assert len(captured)==4
    assert perform(s,'submit',checked=True).is_success
    done=perform(r,'review',checked=True).json()
    assert done['intake']['compare'][0]['base']==51654000 and done['pendingAnalysis']
    assert 'need' not in done
    # The interview mock applies only to customer messages.
    with monkeypatch.context() as m:
        m.setattr(agent,'plan',actual_plan)
        assert act(r,'review',live=False).json()['need']==279000000
    assert done['open']==51654000
    assert act(s,'consent',give=False).is_success and 'intake' not in r.get('/api/current').json()
    assert perform(s,'answer',text='Làm thêm',live=True).status_code==403
    assert len(captured)==4

def test_branches_and_short_replies(monkeypatch):
    p=profile()
    turns=PROOF['turns']
    branches=PROOF['branches']
    seen=mock_model(monkeypatch,[t['returned'] for t in turns+branches])
    states=[]
    for j,t in enumerate(turns):
        if j in (0,2):x=iv.new(p)
        x,m=iv.response(x,t['message'],True,profile=p)
        states.append(x)
    for j,t in enumerate(branches):
        x,m=iv.response(states[t['after']-1],t['message'],True,profile=p)
        assert m=='GPT' and x['prompt']==t['question'] and seen[j+4]==request_43(t)
        if j==0:assert x['facts']['fundingActivity']=='Ăn uống'
        if j==1:assert x['facts']['proof']=='Chưa có xác nhận nghiệm thu'
        if j==2:
            assert x['facts']['incoming']==300000000 and x['facts']['payday']=='2026-12-29'
            assert x['asked']=='timing' and iv.derive(x['facts'])['lag']['value']==24
    y,_=iv.response(states[3],'Chưa hẹn ngày nào ạ',False,profile=p)
    assert 'payday' not in iv.candidates(y,y['facts'],p) and 'payday' not in y['facts']
    assert states[3]['facts'].get('collectionStatus') is None

@pytest.mark.parametrize('reply,relation',[
    ('Tôi bán thêm thôi, vẫn làm dịch vụ.',bc.ADDED),
    ('Tôi chuyển hẳn sang bán phở rồi',bc.CHANGED),
    ('Tôi nói nhầm, tôi làm vệ sinh công nghiệp',bc.CORRECTED)])
def test_reconcile_without_modifying_case(reply,relation):
    p=profile()
    x,m=iv.response(iv.new(p),'Tôi bán phở',False,profile=p)
    assert x['asked']=='sectorCheck'
    y,m=iv.response(x,reply,False,profile=p)
    assert y['facts']['relationship']==relation and y['asked']!='sectorCheck'
    assert y['facts']['activity']==('Dịch vụ' if relation==bc.CORRECTED else 'Ăn uống')
    assert engine.CASES[iv.THIN]['ma_nganh']=='dich_vu_b2b'
    assert profile()==p

def test_profile_chat_and_access(sandbox,monkeypatch):
    r,s=pair(sandbox,'SME1333')
    seen=[]
    def capture(payload,*args,**kw):
        seen.append(payload)
        return dict(mode='LOCAL')
    monkeypatch.setattr(agent,'plan',capture)
    for c in (r,s):
        msg=act(c,'chat',question='Hồ sơ của tôi đang kinh doanh ngành gì?',live=True).json()
        assert msg['mode']=='LOCAL' and 'vận tải' in msg['text'] and '21 tháng' in msg['text']
        assert act(c,'chat',question='Tại sao dòng tiền âm tuần đầu?',live=True).is_success
    assert len(seen)==2 and all('vận tải' in x['profile']['industry'] for x in seen)
    assert 'decision' not in seen[1]['facts'] and 'decision' in seen[0]['facts']
    assert perform(s,'start',checked=True).is_success
    intake=perform(s,'answer',text='Bạn biết gì về tôi?',live=True).json()['intake']
    assert intake['origin']=='profile' and 'vận tải' in intake['prompt'] and len(seen)==2
    assert act(s,'consent',give=False).is_success
    assert act(s,'chat',question='Ngành gì?',live=True).status_code==403
    assert bc.snapshot('SME1333',store.get('SME1333')) is None

def test_updated_documents_and_periods():
    s=store.default_record(iv.THIN)
    s['docs'].update(sao_ke='received',bctc='checked')
    p=bc.snapshot(iv.THIN,s)
    assert p['public']['pending']==['Sao kê tài khoản'] and p['public']['missing']==[]
    assert bc.checks(p,{'bill':287000000})[0]['status']=='unknown'
    assert bc.checks(p,{'bill':287000000,'due':'2026-12-06'})[1]['status']=='unknown'
    assert bc.checks(p,{'bill':300000000,'due':'2026-12-05'})[1]['status']=='conflict'
    assert bc.checks(p,{'cash':51654000})[0]['status']=='match'

def test_prose_separator_guard():
    assert ai.prose('Cần xác nhận kỳ thu; khoản này chưa có chứng từ.',[],False)=='Cần xác nhận kỳ thu, khoản này chưa có chứng từ.'
    with pytest.raises(ValueError):ai.prose('Cho mình xin số điện thoại; để xác nhận?',[],True)
    with pytest.raises(ValueError):ai.prose('Chị gửi biên bản nghiệm thu lên đây được không?',[],True)

def test_unrelated_question_cannot_satisfy_sector(monkeypatch):
    mock_model(monkeypatch,[dict(items=[],focus='sectorCheck',question='Mình muốn vay thêm bao nhiêu tiền ạ?',basis='Cần làm rõ thời gian.')])
    p=profile()
    x,m=iv.response(iv.new(p),'Tôi bán phở',True,profile=p)
    assert x['asked']=='sectorCheck' and m=='FORMAT' and x['origin']=='fallback'

def test_skip_industry_does_not_verify():
    p=profile()
    x,_=iv.response(iv.new(p),'Tôi bán bún',False,profile=p)
    x,_=iv.response(x,'Bỏ qua',True,profile=p)
    assert x['asked']!='sectorCheck' and bc.checks(p,x['facts'])[0]['status']=='conflict'
