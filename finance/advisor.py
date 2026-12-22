"""Finite search on 26 weekly closing balances. Amounts are integer VND."""
from collections import Counter
from datetime import timedelta
from decimal import Decimal as D
from itertools import product
from finance import engine as e

DEFAULTS=dict(owner=0,early=2000,discount=100,defer=30)
LABELS=dict(delay='Thu chậm hai tuần',short='Chỉ thu được 70%',extend='Thử giãn chi',
            refused='Bên mua từ chối trả sớm',due='Nhà cung cấp giữ hạn cũ',
            owner='Vốn chủ chưa về',late='Vốn vay về muộn một tuần',
            recovery='Đưa các tháng lỗ về hòa vốn',drain='Tăng chi 10%')
@e.synchronized
def search(i,limits=None,*,facts=None):
    f=facts or e.analysis(i)
    lim={**DEFAULTS,**(limits or {})}
    inv=f['invoice']
    loans=[p for p in f['products'] if p['ok'] and not f['loss'] and f['back'] and f['need']
           and p['fastEnough'] and 0<p['days']<=p['daysMax'] and p['cap']>0]
    weeks=lambda d:e.week_of(i,d) if d else None
    due=weeks(f['date'])
    end=weeks(str(e.DAY(f['date'])+timedelta(days=lim['defer']))) if due else None
    movable=bool(due and end and due<end and 0<f['critical']<=f['expense'][due-1])
    # Bring an invoice forward only if we can reconcile it with the actual forecast week.
    factor=next((p for p in loans if p['src']=='khoan_phai_thu'),None)
    start=weeks(factor['draw']) if factor else None
    early_cap=0
    if inv and start and start<f['back'] and inv['v']<=f['flow'][f['back']-1]:
        early_cap=min(lim['early']*e.M,inv['v'])
    ceiling=lim['owner']*e.M
    owners=sorted({0,ceiling//2,ceiling,min(ceiling,f['need'])})
    faces=sorted({early_cap*n//4 for n in range(5)})
    denied=Counter()
    options=[]
    for owner,shift,face in product(owners,[False,True] if movable else [False],faces):
        cut=e.rounded(D(face)*lim['discount']/10000)
        altered=[v+owner+(f['critical'] if shift and due<=n<end else 0)
                 +(face-cut if face and n>=start else 0)-(face if face and n>=f['back'] else 0)
                 for n,v in enumerate(f['cash'],1)]
        for p in [None,*loans]:
            debt=cost=0
            after=altered
            cap=0
            if p:
                a,b=weeks(p['draw']),weeks(p['repay'])
                if not a or not b or a>=b:
                    denied['Kỳ nhận hoặc trả nằm ngoài cửa sổ thiếu vốn']+=1
                    continue
                debt=max(0,(f['buffer']-min(altered[a-1:b-1])+e.M-1)//e.M*e.M)
                if not debt:
                    denied['Không cần vay thêm trong kỳ này']+=1
                    continue
                cap=p['cap']
                if face and p['src'] in ('khoan_phai_thu','chuoi_cung_ung'):
                    pct=D(e.PRODUCTS[p['code']]['ty_le_ung_truoc'])
                    cap=min(cap,int((inv['v']-face)*pct))
                if debt>cap:
                    denied['Vượt trần vốn còn sử dụng được']+=1
                    continue
                cost=e.rounded(debt*(D(str(p['rate']))*p['days']/365+D(str(p['fee']))))
                source=f['source']
                if source and source['v'] and source['v']-face<debt+cost:
                    denied['Nguồn trả xác định không đủ cả gốc và phí']+=1
                    continue
                after=[v+(debt if n>=a else 0)-(debt+cost if n>=b else 0)
                       for n,v in enumerate(altered,1)]
            if min(after)<f['buffer']:
                denied['Có tuần xuống dưới đệm an toàn']+=1
                continue
            options.append(dict(owner=owner,shift=f['critical'] if shift else 0,days=lim['defer'] if shift else 0,
                face=face,earlyDate=factor['draw'] if face else None,cut=cut,debt=debt,cap=cap,cost=cost,total=cut+cost,
                code=p['code'] if p else None,draw=p['draw'] if p else None,repay=p['repay'] if p else None,
                unchecked=bool(p and not (f['source'] and f['source']['v'])),minimum=min(after),cash=after))
    options.sort(key=lambda x:(x['total'],x['owner'],x['debt'],x['shift'],x['face']))
    return dict(limits=lim,options=options,denied=dict(denied),tested=len(options)+sum(denied.values()),
                eligible=len(loans),earlyCap=early_cap,movable=movable,due=due,end=end)

def public(x):
    return {k:v for k,v in x.items() if k!='cash'} if x else None

def probes(f,board):
    top=next(iter(board['options']),{})
    kinds=[]
    if top.get('face'):kinds.append('refused')
    if top.get('shift'):kinds.append('due')
    if top.get('owner'):kinds.append('owner')
    if top.get('debt'):kinds.append('late')
    if f['back']:kinds.extend(['delay','short'])
    if f['loss']:kinds.append('recovery')
    kinds.append('drain')
    return kinds

def impact(f,board,x,kind,initial=None):
    balances=(initial or x.get('cash') or f['cash']).copy()
    old=f['back']
    detail=''
    if kind in ('delay','short'):
        amount=(f['invoice']['v'] if f['invoice'] else f['flow'][old-1])-x.get('face',0)
        detail=('Phần hóa đơn còn lại' if f['invoice'] else 'Tổng thu tuần '+str(old))+' · '+e.money(amount)
        hit=amount if kind=='delay' else amount-e.rounded(D(amount)*70/100)
        for j in range(old-1,min(26,old+1) if kind=='delay' else 26):balances[j]-=hit
    elif kind=='due':
        for j in range(board['due']-1,board['end']-1):balances[j]-=x['shift']
    elif kind=='refused':
        if x.get('face'):
            for j in range(e.week_of(f['id'],x['earlyDate'])-1,26):
                balances[j]-=x['face']-x['cut'] if j<old-1 else -x['cut']
    elif kind=='late':
        if x.get('debt'):balances[e.week_of(f['id'],x['draw'])-1]-=x['debt']
    elif kind=='owner':
        balances=[v-x.get('owner',0) for v in balances]
    elif kind=='drain':
        extra=0
        for j,out in enumerate(f['expense']):
            extra+=e.rounded(D(out)/10)
            balances[j]-=extra
        detail='Chi phát sinh bằng 10% chi gốc mỗi tuần'
    elif kind=='recovery':
        gap=max(0,f['opexRatio']-f['grossMargin'])
        detail=f"Chênh lệch chi phí vận hành và biên gộp {e.pct(gap)} doanh thu. Thử đưa các tháng EBITDA âm về mức hòa vốn, phân bổ đều phần cải thiện theo tuần."
        benefit=sum(max(0,-r['v']) for r in e.MONTH[f['id']])
        balances=[v+benefit*(j+1)//52 for j,v in enumerate(balances)]
    if initial is not None:return balances
    low=min(balances)
    return dict(kind=kind,title=LABELS[kind],detail=detail,cash=balances,minimum=low,gap=max(0,f['buffer']-low),
                week=balances.index(low)+1,negative=sum(v<0 for v in balances))

def usable(x,kinds):
    # When a counterparty refuses, the backup must not require its agreement.
    return not (('due' in kinds and x['shift']) or ('refused' in kinds and x['face']) or
                ('owner' in kinds and x['owner']))

def combined(f,board,order,choices):
    # Apply only independent shocks. Never deduct a collection twice.
    if not choices:return None
    pair=[]
    for k in order:
        if k=='recovery':continue
        if k in ('refused','delay','short') and any(v in ('refused','delay','short') for v in pair):continue
        pair.append(k)
        if len(pair)==2:break
    if len(pair)!=2:return None
    def balances(x):
        cash=x['cash']
        for k in pair:cash=impact(f,board,x,k,cash)
        return cash
    values=balances(choices[0])
    gap=max(0,f['buffer']-min(values))
    backup=None
    if gap:
        backup=next((public(x) for x in choices[1:] if usable(x,pair) and min(balances(x))>=f['buffer']),None)
    return dict(kinds=pair,title=' + '.join(LABELS[k] for k in pair),week=values.index(min(values))+1,
                gap=gap,minimum=min(values),fallback=backup)

@e.synchronized
def finish(i,board,sequence,*,facts=None):
    f=facts if facts is not None else e.analysis(i)
    choices=board['options']
    top=choices[0] if choices else {}
    allowed=probes(f,board)
    ordered=list(dict.fromkeys([k for k in sequence if k in allowed]+allowed))
    risks=[impact(f,board,top,k) for k in ordered]
    worst=max(risks,key=lambda r:r['gap'])
    # Search again under each shock, including alternatives that do not rely on that term.
    for risk in risks:
        kind=risk['kind']
        if not risk['gap'] or not choices:continue
        alt=next((x for x in choices[1:] if usable(x,[kind]) and not impact(f,board,x,kind)['gap']),None)
        risk['fallback']=public(alt)
    base=next((x for x in choices if not (x['shift'] or x['face'] or x['owner'])),None)
    ranked=[]
    for x in choices:
        if len(ranked)==3:break
        if not any((bool(x['face']),bool(x['shift']),bool(x['owner']),x['code'])==
                   (bool(y['face']),bool(y['shift']),bool(y['owner']),y['code']) for y in ranked):
            ranked.append(public(x))
    summary={k:v for k,v in board.items() if k not in ('options','due','end')}
    return dict(**summary,valid=len(choices),best=public(top),baseline=public(base),ranked=ranked,
                risks=risks,joint=combined(f,board,ordered,choices),worst=worst['kind'],curve=top.get('cash'),order=ordered)

def draft_text(board):
    x=board['best']
    if not x:raise ValueError('Chưa có tổ hợp giữ được đệm trong cả kỳ.')
    parts=[]
    if x['owner']:parts.append('bổ sung vốn chủ '+e.money(x['owner'])+' đầu kỳ và giữ trong 26 tuần')
    if x['shift']:parts.append(f"lùi khoản chi {e.money(x['shift'])} thêm {x['days']} ngày nếu nhà cung cấp đồng ý miễn phí")
    if x['face']:parts.append(f"thu sớm {e.money(x['face'])} ngày {e.vn(x['earlyDate'])} nếu bên mua chấp nhận chiết khấu {e.money(x['cut'])}")
    if x['debt']:parts.append(f"so sánh khoản {x['code']} {e.money(x['debt'])} từ {e.vn(x['draw'])} đến {e.vn(x['repay'])}, lãi phí {e.money(x['cost'])}")
    if not parts:return ''
    risk=max(board['risks'],key=lambda r:r['gap'])
    return ('Kịch bản cần xác minh trước khi áp dụng · '+', '.join(parts)+'. Chi phí trực tiếp dự tính '+e.money(x['total'])+
            ', chưa tính chi phí cơ hội vốn chủ. Giả định trả gốc và phí cuối kỳ vay. '+
            (risk['title']+f" có thể làm hụt {e.money(risk['gap'])} so với đệm ở tuần {risk['week']}. " if risk['gap'] else '')+
            'Cần xác minh lịch thu, chi và điều kiện thực tế với các bên.')
