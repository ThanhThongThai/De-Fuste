"""Regression cases for the RM conversation. No external credentials."""
import json,re
from unittest.mock import patch
import pytest
from test_review import sandbox,act
from test_exchange import pair
from chat import desk
from database import store
from agents import agent, journey
from finance import engine


def suggested(z,a,last):
    prev=last.get('tool')
    if prev=='capacity' and re.search(r'\d+\s*(?:ky|dot)|ngay tra|ngay rut|dao han|giu lich|doi lich',z):return 'capacity'
    if re.search(r'kha nang tra no|dung ngay|tra gop|lich (?:vay|tra no)|ca nhan hoa|xep hang|cham diem|giao dich|tham dinh|dscr|no cu',z):return 'capacity'
    if re.search(r'\b(?:phan tich toan dien|phan tich tong the|tong quan ho so|tong hop ho so|chay lai toan bo)\b',z):return 'assess'
    if re.search(r'\b(?:xin chao|hello|chao ban|ban la ai|cam on|hi)\b',z) and len(z.split())<=5:return 'clarify'
    if re.search(r'khach (?:nay |hang )?(?:la ai|lam gi|moi hay cu)|(?:lai lich|nganh nghe|kinh doanh gi|lam nganh|thong tin co ban|bao nhieu nhan (?:su|vien)|hoat dong bao lau|gioi thieu|ho so mong)',z):return 'profile'
    if re.search(r'phong van|loi khai|khach (?:vua |da )?(?:khai|noi|ke)|tu khai',z):return 'interview'
    if re.search(r'goi (?:dien|cho)|soan|hoi (?:lai |them )?(?:gi|khach|ben)|nhan (?:gi|cho)|hoi.*the nao',z):return 'ask_customer'
    if re.search(r'giay to|chung tu|ho so (?:thieu|con thieu)|can nop',z):return 'evidence'
    if re.search(r'hoa von|phuc hoi kinh doanh|giam .*chi phi|cat giam|bien gop|bu lo|lo lien tuc|chi phi van hanh',z):return 'recovery'
    if re.search(r'chi[e]t khau|(?:thu|lay tien|tra|thanh toan|tra tien|thu tien|tra truoc han) som',z) and (a['amount'] or a['rate'] is not None or 'thu som' in z and 'so sanh' not in z):return 'early'
    if re.search(r'tu co|von chu|bo them|gop them',z):return 'owner'
    if re.search(r'khoan chi|gian (?:chi|no|han)|hoan (?:chi|tra)|lui (?:han|chi)|ben ban cho|nha cung cap cho',z) and a['days']:return 'defer'
    if re.search(r'xau nhat|phan bien|that bai|rui ro|tu choi|kich ban xau|bat loi',z) and not a['days']:return 'risk'
    if prev=='defer' and a['days'] and not re.search('cham|tre|ben mua|khach tra',z):return prev
    if a['days'] or re.search(r'cham|tre|ve muon',z):return 'delay'
    if a['rate'] is not None and prev in ('early','recovery') and not re.search('chi thu|nhan duoc|thu duoc',z):return prev
    if a['rate'] is not None and re.search('lai suat|phi vay',z):return 'compare'
    if a['rate'] is not None:return 'partial'
    if prev=='early' and a['amount']:return 'early'
    if re.search('nen vay|co nen|chon goi|ky han vay',z):return 'compare'
    if a['week'] or re.search('26 tuan|dong tien|du bao|so du|tuan nao|bao lau|dem an toan|thieu bao nhieu',z):return 'forecast'
    if re.search(r'(?:so sanh|san pham|phuong an|goi vay|goi nao|chon|mb|vpbank|tai san dam bao|the chap|re hon|bao thanh toan)',z):return 'compare'
    if re.search('nguon tra|khoan thu|phai thu|cong no|hoa don|ben mua|doi chieu',z):return 'receivables'
    if re.search('phan tich|tong hop|nhan dinh|danh gia|du kien|can vay|nen vay|khuyen nghi|tong quan|tu van|tinh lai|tinh hinh|tong the|nhu cau|xu ly|chay lai|thieu von|thieu tien|tai tro',z):return 'assess'
    if re.fullmatch(r'(?:xin )?(?:chao|hi|alo|hello|cam on)(?: ban)?[.! ]*',z):return 'clarify'
    if prev and (a['amount'] or re.search('the|sao|cu the|tiep|tinh|truoc|do|vay|hon|nay|khac|tren|con|neu',z)):return prev
    return 'clarify'

def send(r,q,**kw):
    if 'live' in kw:return act(r,'desk',question=q,**kw)
    # Simulate the provider at its boundary. Exercise the actual graph, validation
    # and streaming paths, even for the original deterministic finance fixtures.
    original=agent.plan
    def provider(payload,live,**opts):
        if not live:return original(payload,False,**opts)
        if 'functions' in opts:
            prev=(payload.get('previous') or [{}])[-1]
            out=suggested(agent.norm(q),desk.parse(q),prev)
        else:
            key=next(iter(payload['facts']),None)
            out=dict(lead='Kết quả đối chiếu.' if not key else f'Kết quả [{key}].',reasoning=[],ask='')
        return dict(mode='GPT',**opts['validate'](out,payload))
    with patch.object(agent,'plan',provider):
        return act(r,'desk',question=q,live=True,**kw)

def ask(r,q,**kw):
    res=send(r,q,**kw)
    assert res.status_code==200,res.text[:150]
    parts=[json.loads(line) for line in res.text.splitlines()]
    assert [x['stage'] for x in parts[:-1]]==[1,2,3]
    assert parts[-1]['kind']=='result',(parts[-1],store.events(r.get('/api/current').json()['id'])[:1])
    return parts[-1]['turn'],parts[-1]['case']


@pytest.mark.parametrize('i',['SME0009','SME1091','SME0007','SME1339'])
def test_finance_only_on_demand(sandbox,i):
    r,s=pair(sandbox,i)
    assert act(s,'desk',question='Phân tích').status_code==403
    orig=r.get('/api/current').json()
    assert orig['pendingAnalysis']
    x,c=ask(r,'Cần giấy tờ gì?')
    assert x['blocks']==['files'] and 'cash' not in c and c['rev']==orig['rev']
    if i=='SME1339':
        assert x['tool']=='evidence'
        gaps=[z['value'] for z in x['facts'].values() if 'thieu' in z['value']]
        assert len(gaps)==2 and any('Sao kê' in d for d in gaps) and any('Báo cáo tài chính' in d for d in gaps)
    x,c=ask(r,'Phân tích toàn diện hồ sơ')
    assert x['writer']=='GPT' and len(c['cash'])==26 and c['rev']==orig['rev']+1
    assert x['tool']=='assess' and 'risk' in x['blocks']
    if i=='SME1339':
        assert c['need']==279000000 and c['negative']==3 and c['first']==1
        assert c['intake']['status']=='idle' and not c['intake']['locked']
        y,d=ask(r,'Giải thích tuần 1')
    if i=='SME0009':
        assert c['deficit']==4959512000 and c['need']==5306000000
        assert c['products'][0]['bank']=='MB' and c['vp']['bank']=='VPBank'
        y,d=ask(r,'Nếu bên mua trả chậm hai tuần?')
        assert y['args']['days']==14 and y['extra']['trial']['need']>c['need']
        z,e=ask(r,'Nếu vẫn chỉ thu được 70% thì sao?')
        assert z['args']['days']==14 and z['args']['rate']==70 and z['extra']['lastneed']==y['extra']['trial']['need']
    if i=='SME1091':
        assert {v['bank'] for v in c['products']}=={'VPBank'} and 'difference' in x['facts']
        y,d=ask(r,'Thu sớm 2 tỷ với chiết khấu 1% thì sao?')
        z,e=ask(r,'Nếu là 1,5% thì còn lợi không?')
        assert y['extra']['grid']!=z['extra']['grid'] and z['args']['amount']==2000
        t,_=ask(r,'Thử thu sớm với chiết khấu 1,5%',reset=True)
        assert t['extra']['clarify']
    if i=='SME0007':
        y,d=ask(r,'Cắt giảm chi phí 12,5% có hòa vốn không?')
        assert y['extra']['recovery']['target']==229460657 and y['args']['rate']==12.5
    assert d['rev']==c['rev'] and y['reused'] and d['cash']==c['cash']
    w,_=ask(r,'Giải thích tuần 4')
    assert w['week']==4 and w['facts']['closing']['value']==engine.money(c['cash'][3])
    assert store.usage()['calls']==0


def test_guard(sandbox):
    r,_=pair(sandbox,'SME0009')
    for q in ('SME0007 thế nào?', 'tuần 28', 'gửi luôn cho khách','<script>','mật khẩu của tôi là gì'):
        assert act(r,'desk',question=q).status_code==422
    assert r.get('/api/current').json()['pendingAnalysis']


def test_generated_and_filtered(sandbox,monkeypatch):
    r,_=pair(sandbox,'SME0009')
    seen=[]
    original=agent.plan
    def fake(payload,live,**kwargs):
        if not live:return original(payload,False,**kwargs)
        seen.append(payload)
        output='risk' if 'functions' in kwargs else dict(lead='Hãy kiểm tra [shockgap].',reasoning=[dict(text='Kiểm tra [worst].',refs=['worst'])],ask='Khách đã xác nhận ngày thu chưa?')
        return dict(**kwargs['validate'](output,payload),mode='GPT')
    monkeypatch.setattr(agent,'plan',fake)
    x,c=ask(r,'Tôi tên ZZZSecret, có vấn đề gì?',live=True)
    assert x['tool']=='risk' and x['writer']=='GPT' and x['facts']['shockgap']['value'] in x['lead']
    assert len(seen)==2 and all(s not in json.dumps(seen,ensure_ascii=False) for s in ['ZZZSecret','SME0009',c['name']])
    for bad in ('<img>','[fake]','Cấp 9 tỷ','Đã duyệt'):
        with pytest.raises(ValueError):desk.validate_answer(dict(lead=bad,reasoning=[],ask=''),dict(facts={},scope='VPBank'))


def test_replay_gpt_fixtures(sandbox,monkeypatch):
    from pathlib import Path
    rows=json.loads((Path(__file__).parents[1]/'docs/kiem-thu-chat-53.json').read_text(encoding='utf8'))
    original=agent.plan
    def replay(payload,live,**kwargs):
        if not live:return original(payload,False,**kwargs)
        assert row['case'] not in str(payload)
        if 'functions' in kwargs:
            return dict(mode='GPT',**kwargs['validate'](row['tool'],payload))
        schema=kwargs['schema']
        assert set(schema['properties']['reasoning']['items']['properties']['refs']['items']['enum'])==set(payload['facts'])
        return dict(mode='GPT',**kwargs['validate'](row['response'],payload))
    monkeypatch.setattr(agent,'plan',replay)
    r=sandbox('rm')
    prev=None
    for ix,row in enumerate(rows):
        if prev!=row['case']:
            assert r.post('/api/open',json=dict(id=row['case'])).is_success
        prev=row['case']
        x,c=ask(r,row['question'],live=True)
        assert x['writer']=='GPT' and x['tool']==row['tool']
        assert all('[' not in v['text'] for v in x['reasoning'])
        if ix==1:
            assert x['carry']==['2.000.000.000 đ']
            assert '18.548.356 đ' in x['lead']
            assert x['facts']['change_amount']['value']=='10.246.439 đ'
    assert store.usage()['calls']==0


def test_customer_only_sees_own_figures(sandbox):
    from test_interview import perform,answer,FIRST,NEXT
    r,s=pair(sandbox,'SME1339')
    assert perform(s,'start',checked=True).is_success
    assert act(r,'desk',question='Dự báo').status_code==409
    assert 'ownPreview' not in answer(s,FIRST)
    own=answer(s,NEXT)
    assert own['ownPreview']==dict(bill=287000000,cash=52000000,gap=235000000)
    assert not {'metrics','checks','profile','notes'}&set(own)
    assert act(s,'desk',question='Có nên vay không?').status_code==403


def test_profile_and_memory(sandbox):
    r,_=pair(sandbox,'SME1091')
    x,c=ask(r,'Khách này kinh doanh gì?')
    assert x['tool']=='profile' and 'sector' in x['facts'] and 'cash' not in c
    _,_=ask(r,'Bên mua chấp nhận trả sớm 2 tỷ, giảm giá 1%')
    _,_=ask(r,'Cần giấy tờ gì?')
    y,d=ask(r,'Quay lại thu sớm, chiết khấu 1,5% thì sao?')
    assert y['args']['amount']==2000 and y['args']['rate']==1.5 and len(y['extra']['grid']['rows'])==3
    assert r.post('/api/open',json={'id':'SME0009'}).is_success
    z,_=ask(r,'Nếu thu sớm với chiết khấu 1%?')
    assert not z['args']['amount'] and z['extra']['clarify']


def test_reject_stale_stream(sandbox,monkeypatch):
    r,_=pair(sandbox,'SME0009')
    prev=desk.write
    def switch(*args):
        assert r.post('/api/open',json={'id':'SME1091'}).is_success
        return prev(*args)
    monkeypatch.setattr(desk,'write',switch)
    response=send(r,'Phân tích toàn diện')
    last=json.loads(response.text.splitlines()[-1])
    assert last['kind']=='error' and last['status']==409 and 'turn' not in last
    assert not store.get('SME0009').get('financials')


def test_no_model_loan_push_for_loss():
    payload=dict(facts={},scope='VPBank',loss=True)
    assert desk.validate_answer(dict(lead='Chưa nên vay để bù lỗ.',ask='',reasoning=[]),payload)
    for s in ('Nên vay để bù lỗ.','Có thể vay thêm.', 'Cần vay.','Chọn MB.'):
        with pytest.raises(ValueError):desk.validate_answer(dict(lead=s,ask='',reasoning=[]),payload)
