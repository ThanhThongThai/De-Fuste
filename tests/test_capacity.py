"""Synthetic on-demand assessments, isolated records, no external calls."""
from test_review import sandbox,act
from test_exchange import pair
from test_desk import ask
from test_agent6 import packet,chat
from test_intake_routes import newcomer
import pytest,hashlib,json,time,hmac
from intake import intake_path as path
from finance import capacity as cp
from database import store
from finance import engine
from agents import agent
import settings
from intake import business_context as bc

CASE='SME1333'
def sample(**kw):
    return cp.build(CASE,store.default_record(CASE),cp.Terms(**kw))

def test_exact_day():
    d=sample()
    p=d['plans'][0]
    assert d['critical']==437196000 and d['beforeWeek']==42156000 and p['amount']==362000000
    assert p['dayGap']==33040000 and p['total']==365844142
    assert p['receipts']==94255000 and p['confirmed']==0
    assert p['cash'][-1]==d['baseCash'][-1]-p['cost']
    assert any('phạm vi' in x for x in d['warnings'])
    assert d['history']['allCount']==d['history']['count']+d['history']['partial']['count']
    assert d['history']['count']==sum(x['count'] for x in d['history']['rows'])
    assert 'đối soát chuyến' in d['evidence']['title'].lower()

@pytest.mark.parametrize('n',range(1,7))
def test_periods(n):
    d=sample(periods=n,amount=361999999,deferral=74072000,later='2026-12-29')
    p=d['plans'][0]
    assert p['dayGap']==0 and len(p['payments'])==n
    assert sum(x['principal'] for x in p['payments'])==p['amount']
    assert p['total']==sum(x['total'] for x in p['payments'])
    assert all(x['fee']==0 for x in p['payments'][1:])
    assert all(x['allDue']==p['total'] for x in p['payments'])
    assert p['cash'][-1]==d['baseCash'][-1]-p['cost']
    assert len(p['cash'])==26 and p['stress']['minimum']<=p['minimum']
    assert cp.as_chat(d)['facts']['instalment'+str(n)]['value'].startswith('24/12/2026')

def test_debt_and_owner():
    x=dict(day='2026-12-05',principal=20000000,interest=1100000)
    d=sample()
    a=sample(old=[x],household=22000000)
    b=sample(old=[dict(x,included=False)])
    p,q,z=[v['plans'][0] for v in (d,a,b)]
    assert a['available']<=d['available'] and p['cash']==q['cash']
    assert p['dayGap']+21100000==q['dayGap']==z['dayGap']
    assert z['cash'][-1]+21100000==p['cash'][-1]
    assert q['payments'][0]['allDue']==q['total']+21100000
    assert sample(before=1000000)['plans'][0]['cash']==p['cash']
    assert sample(owner=5000000)['plans'][0]['cash'][-1]==p['cash'][-1]+5000000

@pytest.mark.parametrize('arg',[dict(periods=7),dict(shock=101),dict(product='bad'),dict(amount=0),dict(owner=True),
    dict(before=10**12),dict(deferral=1000000),dict(deferral=420000000,later='2026-12-28'),dict(later='2026-12-12'),
    dict(draw='2026-12-06'),dict(repay='2027-12-03'),dict(repay='2026-12-07',periods=4),
    dict(old=[dict(day='2026-12-08',principal=10**12,interest=1)]),
    dict(old=[dict(day='2026-12-07',principal=1,interest=2)]*2)])
def test_invalid(arg):
    with pytest.raises(ValueError):sample(**arg)

def test_access_and_revocation(sandbox):
    r,s=pair(sandbox,CASE)
    assert act(s,'capacity').status_code==403
    d=act(r,'capacity').json()
    assert d['rating']['status']=='unavailable'
    saved=act(r,'capacity',terms=dict(periods=3),save=True)
    assert saved.is_success,saved.text[:120]
    assert saved.json()['rev']>d['rev']
    assert act(r,'capacity').json()['plans'][0]['periods']==3
    assert r.post('/api/capacity',json=dict(id=CASE,rev=d['rev'])).status_code==409
    assert act(s,'consent',give=False).is_success
    assert act(r,'capacity').status_code==403
    assert not store.get(CASE).get('capacityMemo')

def test_rating_only_signed(sandbox,monkeypatch):
    key='q'*32
    monkeypatch.setenv('DF_BANK_RATING_SECRET',key)
    folder=settings.PRIVATE/'bank-ratings'
    folder.mkdir()
    p=folder/(CASE+'.json')
    now=int(time.time())
    raw=dict(case=CASE,revision=9,grade='BB+',model='synthetic',issued=now-5,expires=now+90)
    data=json.dumps(raw,sort_keys=True,separators=(',',':')).encode()
    raw['signature']=hmac.new(key.encode(),data,hashlib.sha256).hexdigest()
    p.write_text(json.dumps(raw))
    assert cp.rating(CASE,9)['status']=='signed'
    assert cp.rating(CASE,10)['status']=='stale'
    raw['grade']='AAA'
    p.write_text(json.dumps(raw))
    assert cp.rating(CASE,9)['status']=='invalid'

def test_ondemand_chat(sandbox):
    r,s=pair(sandbox,CASE)
    assert r.get('/api/current').json()['pendingAnalysis']
    d=act(r,'capacity').json()
    assert r.get('/api/current').json()['pendingAnalysis']
    t,_=ask(r,'Kiểm tra khả năng trả nợ, lịch 3 kỳ',deep=True)
    assert t['tool']=='capacity' and t['blocks']==['capacity']
    assert t['extra']['capacity']['plans'][0]['periods']==3
    assert 'instalment3' in t['facts']

def test_online_pause_no_submission(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    assert act(s,'v6/interview',action='start',checked=True,live=True).is_success
    packets=[packet('Bạn cần bù [gap] cho chuyến này.',['bill','due','cash'],specialty='vận chuyển hàng',use='operating'),
             packet('Mình tạm dừng ở đây. Bạn có thể bổ sung giấy tờ sau.')]
    def respond(payload,live,**kw):
        assert 'review' in payload and live
        return dict(mode='GPT',**kw['validate'](packets.pop(0),payload))
    monkeypatch.setattr(agent,'plan',respond)
    a=chat(s,'Tôi chở hàng, cần 95 triệu đổ dầu 20/12, sẵn 30 triệu').json()['intake']
    assert a['status']=='active' and a['readiness']['missing']
    b=chat(s,'Tạm dừng ở đây nhé').json()['intake']
    assert b['status']=='ready' and b['pauseReason']=='requested' and b['canContinue']
    assert 'known' not in b['readiness']
    c=act(r,'capacity').json()
    assert c['locked'] and 'plans' not in c and c['intake']['need']==65000000
    assert c['intake']['readiness']['pending']
    assert act(r,'capacity',terms={'periods':3}).status_code==409

def test_adaptive_stop():
    r=dict(asked='activity',skipped=[],status='active',origin='online',prompt='Mình đã ghi nhận. Bạn có thể bổ sung không?',facts={},events=[{}])
    path.conclude(r,None,'chưa biết')
    assert r['status']=='active'
    r['events'].append({})
    path.conclude(r,None,'không rõ')
    assert r['pauseReason']=='support' and '?' not in r['prompt']
    r['events'].append({})
    r['facts']=dict(activity='Vận tải',purpose='Vận hành',bill=95000000,cash=30000000,due='2026-12-20',
        incoming=120000000,payday='2027-01-15',debt=0,source=bc.ORAL)
    path.conclude(r,None,'nói miệng')
    assert path.inspect(r,None)['pending'][0]['key']=='backup'
    r['facts']['backup']='Vốn chủ'
    r['events'].append({})
    path.conclude(r,None,'dùng vốn chủ nếu chậm')
    assert r['pauseReason']=='verify'
    r['facts'].pop('debt')
    r['events'].append({})
    path.conclude(r,None,'sửa lại')
    assert r['status']=='active' and 'pauseReason' not in r

def test_shock_only_once():
    x=sample(unexpected=22000000,unexpectedWeek=2)
    y=sample()
    p=x['plans'][0]
    assert p['cash']==y['plans'][0]['cash']
    assert p['stress']['minExpense']==min([v-(22000000 if j else 0) for j,v in enumerate(p['cash'])])
    assert p['stress']['minimum']<=y['plans'][0]['stress']['minimum']

def test_different_applicants():
    assert not sample(applicant='living')['plans']
    assert sample(applicant='personal_business')['plans']
    with pytest.raises(ValueError):
        cp.build('SME1091',store.default_record('SME1091'),cp.Terms(applicant='personal_business'))

def test_followup_chat(sandbox):
    r,_=pair(sandbox,CASE)
    a,_=ask(r,'Thử lịch vay 300 triệu chia 3 kỳ')
    b,_=ask(r,'Đổi ngày trả 29/12/2026, giữ lịch 3 kỳ')
    x,y=[m['extra']['capacity']['plans'][0] for m in (a,b)]
    assert x['amount']==y['amount']==300000000
    assert y['repay']=='2026-12-29' and y['periods']==3


def test_conditional_backup_can_be_factual(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    act(s,'v6/interview',action='start',checked=True,live=True)
    seen=[]
    def answer(payload,live,**kw):
        seen.append(payload)
        if len(seen)==1:
            data=packet('Nếu bên kho trả trễ, anh chị có cách nào khác không?',focus='backup')
        elif len(seen)==2:
            return dict(mode='FORMAT')
        else:
            assert len(seen)==3 and 'Viết lại' in kw['instructions']
            assert payload['candidates']['backup']=='Chưa có phương án dự phòng'
            data=packet('Mình đã ghi nhận chưa có nguồn dự phòng.',accept=['backup'])
        return dict(mode='GPT',**kw['validate'](data,payload))
    monkeypatch.setattr(agent,'plan',answer)
    assert chat(s,'Tôi giao hàng').is_success
    res=chat(s,'Nếu họ trả chậm nữa tôi chưa có tiền dự phòng.')
    assert res.is_success,res.text[:120]
    item=res.json()['intake']
    assert len(item['events'])==2 and len(seen)==3
    assert item['facts']['backup']['display']=='Chưa có phương án dự phòng'

@pytest.mark.parametrize('name,kind',[
    ('Nông sản và chế biến','farm'),('Phân phối hàng tiêu dùng','distribution'),('Dịch vụ B2B','service'),
    ('Bán lẻ trên sàn thương mại điện tử','retail'),('Sản xuất bao bì','factory'),('Ẩm thực và đồ uống','shop'),
    ('Logistics và vận tải','transport')])
def test_evidence_by_sector(name,kind):
    assert path.segment({},dict(sector=name))==kind
    assert path.segment({'specialty':'quán cà phê'},dict(sector=name))=='shop'
