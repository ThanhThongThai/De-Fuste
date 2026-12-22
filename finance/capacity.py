"""RM-only evidence, historical coverage and dated, non-binding cash simulations."""
from calendar import monthrange
from collections import defaultdict
from contextlib import closing
from datetime import date,timedelta
from decimal import Decimal as D
import hashlib,hmac,json,re,sqlite3,statistics,time
from pydantic import BaseModel,ConfigDict,Field
from typing import Literal
from fastapi import HTTPException
from intake import business_context as bc
from finance import engine as e
from intake import intake_path, interview
import settings
from database import store

class Data(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)

class Due(Data):
    day:str=Field(pattern=r'^\d{4}-\d\d-\d\d$')
    principal:int=Field(ge=0,le=10**12)
    interest:int=Field(ge=0,le=10**12)
    included:bool=True

class Terms(Data):
    amount:int|None=Field(default=None,gt=0,le=10**12)
    product:str=Field(default='',max_length=64)
    repay:str=Field(default='',pattern=r'^$|^\d{4}-\d\d-\d\d$')
    draw:str=Field(default='',pattern=r'^$|^\d{4}-\d\d-\d\d$')
    periods:int=Field(default=1,ge=1,le=6)
    deferral:int=Field(default=0,ge=0,le=10**12)
    later:str=Field(default='',pattern=r'^$|^\d{4}-\d\d-\d\d$')
    owner:int=Field(default=0,ge=0,le=10**12)
    before:int=Field(default=0,ge=0,le=10**12)
    old:list[Due]=Field(default_factory=list,max_length=24)
    household:int|None=Field(default=None,ge=0,le=10**11)
    unexpected:int=Field(default=0,ge=0,le=10**12)
    unexpectedWeek:int=Field(default=1,ge=1,le=26)
    delay:int=Field(default=14,ge=1,le=90)
    shock:int=Field(default=20,ge=1,le=100)
    applicant:Literal['record','personal_business','living']='record'
    purpose:Literal['working','investment','mixed']='working'

def day(s):
    try:return date.fromisoformat(s)
    except ValueError:raise ValueError('Kiểm tra lại ngày theo lịch.') from None

def shiftmonth(d,months):
    y,m=divmod(d.year*12+d.month-1+months,12)
    return date(y,m+1,min(d.day,monthrange(y,m+1)[1]))

def history(i,asof):
    """Fetch only allowed columns of the current synthetic case. Never send raw counterparties to GPT."""
    end=day(asof).replace(day=1)
    start=shiftmonth(end,-12)
    months={shiftmonth(start,m).isoformat()[:7]:dict(sales=0,operations=0,interest=0,owner=0,unclassified=0,count=0) for m in range(12)}
    partial=dict(count=0,sales=0,debit=0)
    parties=defaultdict(int)
    count=ignored=0
    with closing(sqlite3.connect(e.DATA.as_uri()+'?mode=ro',uri=True,timeout=5)) as db:
        for d,way,value,kind,party in db.execute("""SELECT ngay,huong,so_tien_vnd,loai,doi_tac FROM bank_transactions
                WHERE sme_id=? AND trang_thai='thanh_cong' AND ngay>=? AND ngay<=?""",(i,str(start),asof)):
            if d>=str(end):
                partial['count']+=1
                if kind=='thu_khach_hang' and way=='ghi_co':partial['sales']+=int(value)
                if way=='ghi_no':partial['debit']+=int(value)
                continue
            m=months[d[:7]]
            v=int(value)
            if v<0:raise ValueError('Dữ liệu giao dịch có giá trị âm chưa phân loại.')
            m['count']+=1;count+=1
            if way=='ghi_co' and kind=='thu_khach_hang':
                m['sales']+=v
                if party:parties[party]+=v
            elif way=='ghi_no' and kind=='chi_lai_vay':m['interest']+=v
            elif way=='ghi_no' and kind=='rut_von_chu':m['owner']+=v
            elif way=='ghi_no' and kind in ('chi_nha_cung_cap','chi_luong','chi_van_hanh_khac','chi_mat_bang','chi_dien_nuoc','phi_ngan_hang'):
                m['operations']+=v
            else:m['unclassified']+=v;ignored+=1
    rows=[dict(month=k,**m,available=m['sales']-m['operations']-m['owner']) for k,m in months.items()]
    seen=[m for m in rows if m['count']]
    def mid(key):return int(statistics.median(x[key] for x in seen)) if seen else None
    sales=sum(x['sales'] for x in seen)
    def trend():
        if not all(m['count'] for m in rows[-6:]):return None
        a=sum(m['sales'] for m in rows[-6:-3]);b=sum(m['sales'] for m in rows[-3:])
        return round((b-a)*100/a,1) if a else None
    return dict(rows=rows,partial=partial,allCount=count+partial["count"],start=str(start),end=str(end-timedelta(days=1)),count=count,ignored=ignored,months=len(seen),
        medianSales=mid('sales'),medianCash=mid('available'),medianInterest=mid('interest'),
        negative=sum(m['available']<0 for m in seen),trend=trend(),concentration=round(max(parties.values())*100/sales,1) if parties and sales else None)

def rating(i,rev):
    """Optional bank export. Signed outside the web app, read-only. No LLM rating or implicit default grade."""
    key=settings.setting('DF_BANK_RATING_SECRET')
    absent=dict(status='unavailable',text='Chưa kết nối hệ thống xếp hạng nội bộ')
    if not key or len(key)<32:return absent
    folder=settings.PRIVATE/'bank-ratings'
    path=folder/(i+'.json')
    try:
        if not path.is_file():return dict(status='missing',text='Chưa có hạng từ ngân hàng cho hồ sơ này')
        if path.is_symlink() or path.stat().st_size>4096:raise ValueError()
        raw=json.loads(path.read_text(encoding='utf8'))
        mac=raw.pop('signature')
        packed=json.dumps(raw,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
        if not hmac.compare_digest(mac,hmac.new(key.encode(),packed,hashlib.sha256).hexdigest()):raise ValueError()
        if set(raw)!={'case','revision','grade','model','issued','expires'} or raw['case']!=i:raise ValueError()
        if not all(type(raw[k]) is int for k in ('issued','expires','revision')):raise ValueError()
        if not all(re.fullmatch(r'[A-Za-z0-9_.+-]{1,32}',raw[k]) for k in ('model','grade')):raise ValueError()
        if raw['revision']!=rev or not raw['issued']<=time.time()<raw['expires']:
            return dict(status='stale',text='Hạng đã hết hiệu lực hoặc khác phiên bản hồ sơ')
        return dict(status='signed',text='Hạng '+raw['grade'],model=raw['model'],issued=raw['issued'],expires=raw['expires'])
    except (ValueError,KeyError,TypeError,OSError,AttributeError,RecursionError):
        return dict(status='invalid',text='Không xác thực được bản xếp hạng')

def declared(iv,p):
    v=intake_path.inspect(iv,p)
    f=iv['facts'];d=interview.derive(f);s=iv.get('statement') or {}
    revenue=f.get('revenue',d.get('sales',{}).get('value'))
    gap=d.get('gap',{}).get('value')
    receipt=f.get('incoming')
    net=d.get('balance',{}).get('value')
    amount=f.get('need')
    flags=v['flags'].copy()
    if receipt and f.get('payday') and f.get('due') and f['payday']>f['due']:
        if not any('sau hạn' in a for a in flags):flags.append('Khoản thu đến sau hạn chi.')
    if s and revenue:
        months=[m['credit'] for k,m in s['months'].items() if s['start'][:7]<k<s['end'][:7]]
        if months and abs(statistics.median(months)-revenue)>revenue*.1:
            flags.append('Trung vị tiền vào các tháng trọn kỳ lệch hơn 10% doanh thu tự khai. Đối chiếu tiền mặt, tài khoản khác và nguồn không phải bán hàng.')
    return dict(status=iv.get('status'),readiness=v,requested=amount,need=gap,net=net,revenue=revenue,declaredDebt=f.get('debt'),
        cashSales=f.get('cashSales'),transferSales=f.get('transferSales'),equipmentCost=f.get('equipmentCost'),
        operatingCosts=d.get('operatingCosts',{}).get('value'),operatingBalance=d.get('operatingBalance',{}).get('value'),
        estimatedRevenue='revenue' not in f and 'sales' in d,pendingRevenue=f.get('pendingRevenue'),
        due=f.get('due'),payday=f.get('payday'),incoming=receipt,flags=flags,
        dueRelative=f.get('dueRelative'),paydayRelative=f.get('paydayRelative'),
        budget={k:f[k] for k in interview.startup_budget.LABELS if k in f},
        bill=f.get('bill'),usable=f.get('cash'),livingCosts=f.get('home'),
        statement=dict(count=s['count'],start=s['start'],end=s['end'],net=s['net'],reconciled=s['reconciled']) if s else None,
        evidence=v['evidence'],costsMissing=[interview.LABELS[k] for k in interview.COST if k not in f and not(k=='goods' and 'stock' in d)])

def schedule(amount,draw,repay,periods,rate,fee):
    rows=[];left=amount;prev=draw
    if not periods or (repay-draw).days<periods:raise ValueError('Khoảng thời gian phải đủ cho từng kỳ trả.')
    for k in range(1,periods+1):
        due=draw+timedelta(days=(repay-draw).days*k//periods)
        principal=amount//periods if k<periods else left
        interest=e.rounded(D(left)*D(str(rate))*(due-prev).days/365)
        charge=e.rounded(D(amount)*D(str(fee))) if k==1 else 0
        rows.append(dict(day=str(due),principal=principal,interest=interest,fee=charge,total=principal+interest+charge))
        prev=due;left-=principal
    return rows

def operating(f,t,history):
    home=t.household
    values={x['month']:x['available']-(max(0,home-x['owner']) if home is not None else 0) for x in history['rows'] if x['count']}
    return int(statistics.median(values.values())) if values else None

def old_debt(t,f):
    if sum(x.principal for x in t.old)>f['debt']:raise ValueError('Tổng gốc nợ cũ lớn hơn dư nợ trên hồ sơ. Cần đối chiếu trước.')
    if len({x.day for x in t.old})!=len(t.old):raise ValueError('Gộp các khoản nợ cùng ngày để tránh tính trùng.')
    included=defaultdict(int)
    for x in t.old:
        w=e.week_of(f['id'],str(day(x.day)))
        if not w or x.principal+x.interest<=0:raise ValueError('Mỗi nghĩa vụ cần số tiền dương và ngày thuộc 26 tuần.')
        if x.included:included[w]+=x.principal+x.interest
    if any(f['expense'][w-1]<amount for w,amount in included.items()):raise ValueError('Nợ cũ đã tính vượt tổng chi tuần đó. Cần kiểm tra lại.')

def baseline(f,t):
    i=f['id']
    due=f['date'] or e.WEEKS[i][(f['first'] or f['low'])-1]['ngay_bat_dau']
    idx=e.week_of(i,due)
    if not idx:raise ValueError('Ngày chi chưa thuộc cửa sổ dự báo.')
    if t.deferral:
        if t.deferral>f['critical'] or not t.later or not e.week_of(i,t.later) or day(t.later)<=day(due):
            raise ValueError('Khoản dời không được vượt khoản phải trả. Ngày mới cần sau hạn cũ và trong 26 tuần.')
    if t.before>f['flow'][idx-1]:raise ValueError('Thu trước giờ chi phải là phần đã nằm trong tổng thu tuần đó.')
    old_debt(t,f)
    included=sum(x.principal+x.interest for x in t.old if x.included and e.week_of(i,x.day)==idx)
    if t.deferral+included>f['expense'][idx-1]:
        raise ValueError('Phần dời chi và nợ cũ đã tính trong tuần vượt chi dự báo. Cần đối chiếu lại.')
    if t.later and not t.deferral:raise ValueError('Cần số tiền dời chi khi chọn hạn mới.')
    return due,idx

def simulate(f,t,h,product,amount,draw,repay,periods,due,idx):
    i=f['id'];start=day(draw);end=day(repay)
    if start<day(product['draw']) or start>day(due):raise ValueError('Ngày rút phải kịp chi và đủ thời gian xử lý sản phẩm.')
    if not 1<=(end-start).days<=product['daysMax'] or not e.week_of(i,repay):raise ValueError('Ngày trả phải sau khi rút, trong kỳ hạn sản phẩm và thuộc 26 tuần.')
    if amount>product['cap']:raise ValueError('Số tiền vượt trần của sản phẩm thử.')
    payments=schedule(amount,start,end,periods,product['rate'],product['fee'])
    source=f.get('source')
    cash=f['cash'].copy()
    def move(d,n):
        j=e.week_of(i,d)
        if not j:raise ValueError('Có dòng tiền ngoài 26 tuần.')
        for k in range(j-1,26):cash[k]+=n
    move(draw,amount)
    move(due,t.owner)
    if t.deferral:move(due,t.deferral);move(t.later,-t.deferral)
    for x in t.old:
        if not x.included:move(x.day,-(x.principal+x.interest))
    for x in payments:move(x['day'],-x['total'])
    # Opening of critical week already reflects all earlier disbursements & payments.
    opening=f['open'] if idx==1 else cash[idx-2]
    beforeOld=sum(x.principal+x.interest for x in t.old if e.week_of(i,x.day)==idx and x.day<=due)
    already=sum(x['total'] for x in payments if e.week_of(i,x['day'])==idx and x['day']<=due)
    dayCash=opening+t.before+(amount if e.week_of(i,draw)==idx else 0)+t.owner-beforeOld-already-f['critical']+t.deferral
    dailyGap=max(0,-dayCash) if f['critical'] else None
    available=operating(f,t,h)
    months=defaultdict(int)
    for x in t.old:months[x.day[:7]]+=x.principal+x.interest
    for x in payments:months[x['day'][:7]]+=x['total']
    for x in payments:
        x['allDue']=months[x['day'][:7]]
        x['coverage']=round(available/x['allDue'],2) if available is not None else None
        x['week']=e.week_of(i,x['day'])
        x['weekCash']=cash[x['week']-1]
    ars=[x for x in e.AR[i] if f['asof']<=x['d']<=repay]
    possible=sum(x['v'] for x in ars)
    verified=sum(x['v'] for x in ars if x['ok'])
    cost=sum(x['total'] for x in payments)-amount
    # A timing shock only moves the forecasted amount. AR balances are never added.
    w=e.week_of(i,source['d']) if source and source.get('d') else f['back']
    stress=None
    if w and f['flow'][w-1] or t.unexpected:
        w=w or t.unexpectedWeek
        incoming=min(f['flow'][w-1],(source or {}).get('v') or f['flow'][w-1]) if source or f['back'] else 0
        delayFrom=source['d'] if source and source.get('v') else e.WEEKS[i][w-1]['ngay_bat_dau']
        later=e.week_of(i,str(day(delayFrom)+timedelta(days=t.delay))) or 27
        delayed=[v-(incoming if w<=j<later else 0) for j,v in enumerate(cash,1)]
        cut=e.rounded(D(incoming)*t.shock/100)
        less=[v-(cut if j>=w else 0) for j,v in enumerate(cash,1)]
        combined=[v-(incoming if w<=j<later else cut if j>=later else 0) for j,v in enumerate(cash,1)]
        shockOnly=[v-(t.unexpected if j>=t.unexpectedWeek else 0) for j,v in enumerate(cash,1)]
        combined=[v-(t.unexpected if j>=t.unexpectedWeek else 0) for j,v in enumerate(combined,1)]
        stress=dict(expense=t.unexpected,expenseWeek=t.unexpectedWeek,minExpense=min(shockOnly),week=w,base=incoming,invoice=bool(source and source.get('v')),late=t.delay,cut=t.shock,
             minLate=min(delayed),minLess=min(less),minimum=min(combined),negative=sum(v<0 for v in combined),
             bufferGap=max(0,f['buffer']-min(combined)),first=next((j for j,v in enumerate(combined,1) if v<0),None))
    return dict(code=product['code'],product=product['product'],amount=amount,draw=draw,repay=repay,periods=periods,
        days=(end-start).days,cost=cost,total=amount+cost,rate=product['rate'],fee=product['fee'],payments=payments,
        dayGap=dailyGap,dayCash=dayCash if f['critical'] else None,minimum=min(cash),low=cash.index(min(cash))+1,
        bufferGap=max(0,f['buffer']-min(cash)),cash=cash,stress=stress,receipts=possible,confirmed=verified,
        arCount=len(ars),outside=periods>1 or repay!=product['repay'] or draw!=product['draw'],
        simulated=True)

def build(i,st,t=None,*,facts=None,only_intake=False):
    iv=st.get('intake') or {}
    p=bc.snapshot(i,st)
    if not p:raise HTTPException(403,'Chưa được phép đọc dữ liệu.')
    draft=declared(iv,p) if iv.get('facts') else None
    locked=interview.locked(i,st) or only_intake
    summary=dict(id=i,rev=st['rev'],intake=draft,locked=locked,route=p['route'],signed=False)
    if locked:
        if t is not None:raise HTTPException(409,'Cần liên kết hồ sơ và rà soát trước khi mô phỏng khoản vay.')
        return summary
    c=e.CASES[i];f=facts or e.analysis(i)
    if f['id']!=i:raise ValueError('Không khớp hồ sơ.')
    saved=st.get('capacityMemo')
    auto=t is None and saved and saved['rev']==st['rev']
    if auto:t=Terms.model_validate(saved['terms'])
    if t is None:t=Terms()
    due,idx=baseline(f,t)
    historyData=history(i,f['asof'])
    approved_iv=draft and iv['status']=='reviewed'
    tp=intake_path.segment(iv.get('facts',{}) if approved_iv else {},p)
    title,how,alt=intake_path.PROOFS[tp]
    proof=dict(title=title,how=how,alternative=alt)
    products=[dict(code=x['code'],title=x['product'],draw=x['draw'],cap=x['cap'],days=x['daysMax'],
                  reason=x['reason'] if not x['ok'] else ' · '.join(x['issues']),ok=x['ok'],fit=x['fit']) for x in f['products']]
    options=[x for x in f['products'] if x['ok'] and x['cap']>0 and x['draw']<=due and e.week_of(i,x['draw'])]
    product=next((x for x in options if x['code']==t.product),None) if t.product else f['best']
    if t.product and not product:raise ValueError('Sản phẩm không đúng phạm vi, điều kiện hoặc ngày giải ngân.')
    if t.applicant=='personal_business' and not (f['house'] or c['loai_hinh']=='DNTN'):
        raise ValueError('Không dùng hồ sơ pháp nhân để vay dưới tên chủ. Cần hồ sơ cá nhân riêng.')
    if f['loss'] or not f['need'] or t.applicant=='living':product=None
    if product is None and t.applicant!='living' and (t.amount or t.periods>1 or t.draw or t.repay or t.product or t.deferral or t.owner or t.before):
        raise ValueError('Chưa có cơ sở lập lịch vay. Kiểm tra khả năng phục hồi và nhu cầu trước.')
    flows=[x['v'] for x in e.AP[i] if x['d']==due]
    ar=sorted((x for x in e.AR[i] if f['asof']<=x['d']<=e.WEEKS[i][-1]['ngay_ket_thuc']),key=lambda x:x['d'])
    missing=[x['name'] for x in store.documents(i,st) if x['state'] in ('thieu','requested','received')]
    legal='Cá nhân là chủ hộ • vốn kinh doanh' if f['house'] else 'Cá nhân là chủ doanh nghiệp tư nhân' if c['loai_hinh']=='DNTN' else 'Pháp nhân • '+c['loai_hinh']
    if t.applicant=='living':
        legal='Nhu cầu đời sống • chuyển tiếp nhận cá nhân riêng'
        products=[]
    summary.update(asof=f['asof'],end=e.WEEKS[i][-1]['ngay_ket_thuc'],due=due,week=idx,industry=f['industry'],
          identity=legal,legalType=c['loai_hinh'],linked=p['link']=='account',months=int(c['so_thang_hoat_dong']),
          overdue=bool(int(c['no_qua_han'])),cic=f['cic'],debt=f['debt'],collateral=int(c['gia_tri_tsbd_vnd']),
          open=f['open'],bills=flows,critical=f['critical'],beforeWeek=f['open'] if idx==1 else f['cash'][idx-2],
          weekExpense=f['expense'][idx-1],weekIn=f['flow'][idx-1],need=f['need'],buffer=f['buffer'],deficit=f['deficit'],
          revenue=int(c['doanh_thu_12_thang_vnd']),history=historyData,available=operating(f,t,historyData),
          ars=ar,missing=missing,evidence=proof,products=products,terms=t.model_dump(),saved=bool(auto),
          rating=rating(i,st['rev']),plans=[],baseCash=f['cash'],investment=bool(approved_iv and draft['readiness']['investment'] or t.purpose!='working'))
    if product:
        pd=product['repay']
        dr=t.draw or product['draw']
        repay=t.repay or pd
        if not repay:raise ValueError('Chưa có ngày thu để đối chiếu. Hãy nhập ngày trả dự kiến.')
        amount=t.amount or product['amount']
        def variant(x,n,a,b,k,title):
            v=simulate(f,t,historyData,x,n,a,b,k,due,idx)
            v['label']=title
            return v
        chosen=variant(product,amount,dr,repay,t.periods,'Phương án đang xem')
        summary['plans'].append(chosen)
        # Compare identical assumptions, not the bank's approved loan schedule.
        same=[x for x in options if x['code']!=product['code'] and x['cap']>=amount and x['draw']<=dr and (day(repay)-day(dr)).days<=x['daysMax']]
        if same:
            other=min((variant(x,amount,dr,repay,t.periods,'Sản phẩm khác') for x in same),key=lambda v:v['cost'])
            summary['plans'].append(other)
        if t.periods>1:
            summary['plans'].append(variant(product,amount,dr,repay,1,'Trả cuối kỳ'))
        elif chosen['days']>=28 and tp in ('shop','retail','general'):
            summary['plans'].append(variant(product,amount,dr,repay,min(4,max(2,chosen['days']//30)),'Chia đều gốc'))
        dates={x['d'] for x in ar if x['d']>dr and x['d']!=repay and (day(x['d'])-day(dr)).days<=product['daysMax']}
        if dates:
            # At most eight real receipt dates. A timing alternative cannot certify collectibility.
            trials=[variant(product,amount,dr,d,1,'Theo ngày dự thu') for d in sorted(dates,key=lambda d:abs((day(d)-day(repay)).days))[:8]]
            summary['plans'].append(min(trials,key=lambda x:(x['bufferGap'],(x['stress'] or {}).get('bufferGap',0),max(0,x['total']-x['receipts']),x['cost'])))
        if t.deferral and amount>t.deferral:
            summary['plans'].append(variant(product,amount-t.deferral,dr,repay,t.periods,'Giảm vốn vay theo khoản dời'))
    if t.applicant=='living':
        summary.update(headline='Tách nhu cầu đời sống',warnings=['Không dùng dữ liệu doanh nghiệp để lập khoản vay tiêu dùng. Cần tiếp nhận riêng và xác nhận quyền xử lý dữ liệu.'],questions=['Khoản nào phục vụ hoạt động kinh doanh và khoản nào dành cho gia đình?'])
    else:summary.update(inspect(f,summary,t))
    chosen=summary['plans'][0] if summary['plans'] else None
    summary['axes']=[
        dict(label='Dữ liệu',value='Cần đối chiếu phạm vi' if f['conflict'] or f['critical']>summary['weekExpense'] else 'Còn thiếu chứng từ' if missing else 'Đã có hồ sơ tham chiếu'),
        dict(label='Xếp hạng nội bộ',value=summary['rating']['text']),
        dict(label='Khả năng chi trả',value='Chưa có lịch vay' if not chosen else 'Còn thiếu ngày chi' if chosen['dayGap'] else 'Chưa giữ được đệm' if chosen['bufferGap'] else 'Thiếu lịch nợ cũ' if f['debt'] and not t.old else 'Cần xác minh nguồn trả'),
        dict(label='Điều kiện sản phẩm',value='Tách phần đầu tư' if summary['investment'] else 'Chưa lập được lịch' if not chosen else 'Cần xác nhận lịch riêng' if chosen['outside'] else 'Qua lọc ban đầu, cần xác minh')
    ]
    return summary

def inspect(f,data,t):
    warnings=[];questions=[]
    def add(message,question):
        warnings.append(message)
        if question and question not in questions:questions.append(question)
    p=data['plans'][0] if data['plans'] else None
    need=f['need'];h=data['history']
    if data['investment']:add('Có nhu cầu đầu tư. Lịch vốn lưu động chỉ là minh họa, cần thẩm định riêng phần đầu tư.','Khoản nào mua tài sản dài hạn và khoản nào phải chi để vận hành?')
    if f['loss']:add('Hoạt động có dấu hiệu lỗ. Ưu tiên kiểm tra kế hoạch phục hồi.','Khoản chi nào có thể giảm mà vẫn giữ được doanh thu?')
    if p and p['dayGap']:
        add('Có thể thiếu '+e.money(p['dayGap'])+' ngay ngày '+e.vn(data['due'])+' dù tiền vay về kịp.',
            'Khoản nào phải trả đủ ngày '+e.vn(data['due'])+' và có khoản thu nào chắc chắn về trước giờ chuyển tiền?')
    if f['critical']>data['weekExpense']:
        add('Tổng công nợ đến hạn lớn hơn chi cả tuần. Đối chiếu phạm vi trước khi cộng hoặc dời khoản chi.','Những khoản đến hạn nào đã được đưa vào kế hoạch chi tuần này?')
    if t.deferral:
        add('Đã dời '+e.money(t.deferral)+' đến '+e.vn(t.later)+' trong giả định. Nghĩa vụ vẫn còn.','Bên nhận đã xác nhận lịch mới bằng chứng từ nào?')
    if p and p['bufferGap']:add('Sau trả nợ còn hụt '+e.money(p['bufferGap'])+' so với đệm ở tuần '+str(p['low'])+'.','Có nguồn vốn tự có nào chưa tính vào số dư hiện tại?')
    if f['conflict']:add('Sổ hóa đơn và số công nợ xác nhận khác phạm vi. Không cộng hai nguồn.','Có thể đối chiếu các hóa đơn thuộc cùng một lần xác nhận không?')
    if p:
        if not f['source'] or not f['source'].get('v'):
            add('Chưa gắn được khoản thu có giá trị với lịch trả.','Khoản nào sẽ về trước ngày '+e.vn(p['repay'])+' và có bằng chứng gì?')
        if p['receipts']<p['total']:
            add('Riêng sổ phải thu đến kỳ cuối còn thấp hơn gốc lãi và phí '+e.money(p['total']-p['receipts'])+'. Chưa xét nguồn khác.','Ngoài các hóa đơn trong sổ, còn nguồn tiền nào dành được cho kỳ trả?')
        if any(x['allDue']>data['available'] for x in p['payments'] if data['available'] is not None):
            add('Dòng tiền trung vị lịch sử thấp hơn nghĩa vụ của ít nhất một tháng. Cần xét khoản thu theo mùa và dự trữ.','Tháng đến hạn có gì khác các tháng kinh doanh thường lệ?')
        if p['stress'] and p['stress']['bufferGap']:
            add('Kịch bản bất lợi kết hợp làm thiếu '+e.money(p['stress']['bufferGap'])+' so với đệm.','Nếu bên mua trả muộn, khoản nào có thể được hoãn bằng thỏa thuận?')
        if p['outside']:add('Lịch tùy chỉnh cần ngân hàng xác nhận kỳ trả, phí và cách giải ngân.',None)
    elif need and not f['loss']:
        add('Chưa có gói đơn lẻ đáp ứng đủ số tiền, thời hạn và điều kiện ban đầu.','Có thể tách đợt nhập hàng hoặc thương lượng lịch chi nào?')
    if f['debt'] and not t.old:add('Chưa có lịch gốc và lãi của dư nợ cũ. Các chỉ số chi trả chỉ là ước tính.','Khoản vay đang có phải trả gốc và lãi vào ngày nào, bao nhiêu tiền?')
    if data['legalType'] in ('DNTN','Hộ kinh doanh') and t.household is None:
        add('Chưa rõ phần tiền cần giữ lại cho sinh hoạt của chủ.','Mỗi tháng cần dành bao nhiêu cho sinh hoạt, đã nằm trong khoản rút của chủ chưa?')
    if data['overdue']:add('Hồ sơ có ghi nhận nợ quá hạn. Cần rà soát tình trạng cập nhật.',None)
    if data['intake'] and data['intake']['status']=='reviewed':
        receipt=data['intake']
        if receipt['incoming'] and receipt['payday']:
            found=[x for x in data['ars'] if x['d']==receipt['payday'] and x['v']==receipt['incoming']]
            if found:add('Ngày và giá trị tự khai trùng khoản phải thu trong sổ. Chưa đủ để kết luận cùng hóa đơn.','Có thể đối chiếu số hóa đơn và chứng từ thanh toán của khoản dự thu không?')
            if p and receipt['payday']>p['repay']:add('Khoản tự khai về sau kỳ trả cuối. Không dùng khoản này cho kỳ trả trước đó.','Có nguồn trả nào về trước hạn không?')
        x=data['intake']
        if x['due'] and x['due']!=data['due'] or x['need'] is not None and x['need']!=max(0,data['critical']-data['open']):
            add('Nhu cầu tự khai khác kỳ chi hoặc phạm vi hồ sơ. Chưa nhập hai nguồn làm một.','Khoản đang trao đổi có trùng công nợ đã ghi nhận trong sổ không?')
    if h['months']<12 or h['ignored']:add('Lịch sử giao dịch thiếu kỳ hoặc có dòng chưa phân loại.',None)
    if t.old:add('Lịch nợ cũ do RM giả định, cần đối chiếu với hợp đồng.',None)
    return dict(warnings=warnings,questions=questions[:4],headline='Chưa phát sinh nhu cầu vốn theo dự báo' if not need else
                'Ưu tiên kế hoạch phục hồi' if f['loss'] else 'Cần kiểm tra ngày chi' if p and p['dayGap'] else
                'Kiểm tra lại nguồn và lịch trả' if p else 'Xem lại điều kiện sản phẩm')

def as_chat(data):
    p=data['plans'][0] if data['plans'] else None
    vals={}
    def add(k,label,value,src='Mô phỏng RM, chưa phải điều khoản cho vay'):
        if value is not None:vals[k]=dict(label=label,value=e.money(value) if type(value)==int else value,source=src)
    add('funds','Nhu cầu sau đệm',data['need'],'Số dư của 26 tuần gốc')
    add('expense','Phải trả đúng hạn',data['critical'],'Sổ phải trả, không cộng thêm vào dự báo')
    add('due','Ngày chi',e.vn(data['due']),'Kế hoạch chi')
    add('prior','Tiền đầu tuần chi',data['beforeWeek'],'Dự báo gốc')
    add('oldbalance','Dư nợ cũ',data['debt'],'Hồ sơ hiện tại, chưa phải số phải trả trong tháng')
    add('monthly','Trung vị dòng tiền trước trả nợ',data['available'],'Sổ giao dịch, đã trừ chi vận hành và phần chủ rút')
    add('ranking','Tình trạng xếp hạng',data['rating']['text'] if data['rating']['status']!='signed' else 'Có hạng xác thực, chỉ xem tại màn RM','Hệ thống nội bộ')
    if p:
        for k,label,v in [('principal','Số tiền mô phỏng',p['amount']),('daygap','Còn thiếu trong ngày chi nếu chưa có tiền khác',p['dayGap']),
            ('repayment','Gốc, lãi và phí',p['total']),('paydate','Kỳ trả cuối',e.vn(p['repay'])),('cost','Chi phí ước tính',p['cost']),
            ('gapbuffer','Hụt đệm sau trả nợ',p['bufferGap']),('expected','Phải thu dự kiến đến kỳ cuối',p['receipts']),
            ('confirmed','Phần có cờ xác nhận trong sổ',p['confirmed']),('countpay','Số kỳ trả',str(p['periods'])+' kỳ')]:add(k,label,v)
        for j,payment in enumerate(p['payments'],1):
            add('instalment'+str(j),'Kỳ trả '+str(j),e.vn(payment['day'])+' · '+e.money(payment['total']))
        if data['terms']['old']:add('oldpayment','Tổng nghĩa vụ cũ đã nhập',sum(x['principal']+x['interest'] for x in data['terms']['old']))
        if p['stress'] and p['stress']['expense']:add('unexpected','Chi phát sinh giả định',p['stress']['expense'])
        if p['stress']:add('badgap','Hụt đệm khi thu trễ và thiếu',p['stress']['bufferGap'])
    return dict(title=data['headline'],decision='Mô phỏng nội bộ. Chưa có quyết định cấp tín dụng.',facts=vals,blocks=['capacity'],
        extra=dict(capacity=data,caution=data['warnings'][0] if data['warnings'] else ''),body=' '.join(data['warnings'][1:3]) or 'Đối chiếu nguồn trả trước khi đề xuất.',
        ask=next(iter(data['questions']),''))
