"""Case-bound questions. No free text, client identifiers or model output in the shared thread."""
from datetime import date
from decimal import Decimal as D, ROUND_CEILING
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from fastapi import HTTPException
from finance import engine as e
from database import store
from finance import advisor


class Reply(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    choice: Literal['invoice','order','owner','early','defer','cut','none']
    amount: int | None = Field(default=None, ge=1, le=100000)  # millions VND
    date: str | None = Field(default=None,pattern=r'^\d{4}-\d{2}-\d{2}$')
    discount: int | None = Field(default=None,ge=0,le=300)    # basis points
    days: int | None = Field(default=None,ge=1,le=90)
    percent: int | None = Field(default=None,ge=1,le=100)


def recovery(f, percent=None, *, with_curve=False):
    """Operating break-even model, not a loan or a profitability forecast."""
    if not f['loss'] or not f['opex'] or f['opexRatio'] <= 0:
        return None
    ratio, margin = D(str(f['opexRatio'])), D(str(f['grossMargin']))
    # Multiply before division. Rounding a recurring ratio first can put an
    # exact whole-dong threshold just above the integer before the ceiling.
    shortfall = max(D(0), ratio-margin)
    target = int((f['opex']*shortfall/ratio).to_integral_value(rounding=ROUND_CEILING))
    change = ratio/margin-1 if margin>0 else None
    cost_pct = (shortfall*10000/ratio).to_integral_value(rounding=ROUND_CEILING)/100
    up = (change*10000).to_integral_value(rounding=ROUND_CEILING)/100 if change is not None else None
    reduction = percent if percent is not None else 10
    saving = e.rounded(D(f['opex'])*D(str(reduction))/100)
    trial = [v+saving*12*n//52 for n,v in enumerate(f['cash'],1)]
    target_rate = str(cost_pct).replace('.',',')+'%'
    statement = (f"Biên gộp {e.pct(margin)}, chi phí vận hành {e.pct(ratio)} doanh thu. "
                 f"Để lãi gộp vừa đủ bù chi phí vận hành, cần giảm khoảng {e.money(target)}/tháng "
                 f"({target_rate} chi phí) nếu doanh thu và biên gộp giữ nguyên. ")
    if up is not None:
        statement += f"Hoặc tăng doanh thu khoảng {str(up).replace('.',',')}% nếu giữ nguyên chi phí vận hành và biên gộp. "
    gap=max(0,f['buffer']-min(trial))
    negative=sum(v<0 for v in trial)
    scenario=f"Thử giảm {str(reduction).replace('.',',')}% chi phí, tiết kiệm {e.money(saving)}/tháng. "
    if gap:
        scenario+=(f"Vẫn còn {negative} tuần âm, " if negative else "Không có tuần âm nhưng vẫn ")+f"thiếu {e.money(gap)} so với đệm tại tuần {trial.index(min(trial))+1}."
    else:
        scenario+="Số dư dự kiến giữ đủ đệm trong kỳ."
    result=dict(target=target,targetRate=target_rate,percent=reduction,saving=saving,gap=gap,negative=negative,
                statement=statement,scenario=scenario,method='Giả định tiết kiệm tiền ngay từ tuần 1, phân bổ đều theo 12 tháng / 52 tuần. Hòa vốn hoạt động chưa bảo đảm khả năng trả nợ.')
    if with_curve:result['curve']=trial
    return result


OPTIONS = {
    'invoice': ('Hóa đơn phải thu','Hóa đơn và xác nhận công nợ của bên mua','Đối chiếu số tiền chưa thu và ngày thanh toán.',['amount','date']),
    'order': ('Đơn hàng đã ký','Hợp đồng và lịch thanh toán sau tạm ứng','Chỉ tính phần còn được thu sau tạm ứng.',['amount','date']),
    'early': ('Có thể thu sớm','Xác nhận hóa đơn và điều khoản trả sớm','Kiểm tra phạm vi công nợ, tỷ lệ chiết khấu và phần còn được ứng.',['amount','discount']),
    'defer': ('Được lùi hạn miễn phí','Phụ lục gia hạn hoặc xác nhận của nhà cung cấp','Cần có hạn mới và xác nhận không thu phí.',['days']),
    'owner': ('Có vốn tự có','Xác nhận góp vốn và lịch tiền về','Xác minh tiền có ngay đầu kỳ và được giữ trong 26 tuần.',['amount']),
    'cut': ('Có thể giảm chi phí','Bảng chi phí và kế hoạch tiết giảm','Đối chiếu khoản cắt giảm thực sự chuyển thành tiền tiết kiệm.',['percent']),
    'none': ('Chưa thể xác nhận','','Không dựa vào nguồn này khi tính phương án mới.',[]),
}


def questions(f):
    if not f['need']:return []
    candidates=[]
    def add(key,title,text,choices):
        options=[]
        for tag in [*choices,'none']:
            label,proof,why,fields=OPTIONS[tag]
            options.append(dict(choice=tag,label=label,proof=proof,why=why,fields=fields))
        candidates.append(dict(topic=key,title=title,question=text,choices=options))
    if f['loss']:
        add('cut','Kế hoạch chi phí','Trong 6 tháng tới, doanh nghiệp có thể giảm bao nhiêu phần trăm chi phí vận hành mỗi tháng, bắt đầu ngay từ tuần đầu?',['cut'])
        return candidates
    gap=((f.get('best') or {}).get('reserve') or {}).get('gap')
    def owner():
        add('owner','Vốn tự có','Bạn có thể bổ sung bao nhiêu vốn tự có ngay đầu kỳ và giữ trong suốt 26 tuần?',['owner'])
    if gap:owner()
    if f['back'] and not (f['source'] and f['source']['v']):
        w=e.week_fact(f['id'],f['back'],facts=f)
        add('source','Khoản thu dự kiến',f"Tuần {w['week']} ({e.vn(w['start'])} – {e.vn(w['end'])}) dự kiến thu {e.money(w['inflow'])}. Khoản nào trong đó đã có chứng từ? Cho biết số tiền còn phải thu và ngày dự kiến nhận.",['invoice','order'])
    if f['invoice'] and f['back']:
        x=f['invoice']
        add('early','Xác nhận công nợ',f"Bên mua có đồng ý trả sớm một phần {x['label']} trước ngày {e.vn(x['d'])} không? Nếu có, số tiền và mức chiết khấu là bao nhiêu?",['early'])
    if f['critical'] and e.week_of(f['id'],f['date']):
        add('defer','Hạn thanh toán',f"Nhà cung cấp có cho phép lùi khoản chi {e.money(f['critical'])} ngày {e.vn(f['date'])} mà không thu phí không? Nếu có, được lùi bao nhiêu ngày?",['defer'])
    if not gap:owner()
    return candidates


def pending(st):
    rows=st.get('thread') or []
    return rows[-1] if rows and rows[-1]['status'] in ('asked','answered','returned') else None


def accepted(st):
    latest={row['topic']:row for row in st.get('thread',[]) if row['status']!='cancelled'}
    return {k:row['reply'] for k,row in latest.items() if row['status']=='accepted'}


def constraints(st,limits=None):
    # A reviewed ceiling cannot be raised by a manual slider or stale GPT result.
    out={**advisor.DEFAULTS,**(limits or {})}
    for k,a in accepted(st).items():
        if k=='early':
            out.update(early=a.get('amount',0),discount=a.get('discount',0))
        if k=='owner':out['owner']=a.get('amount',0)
        if k=='defer':out['defer']=a.get('days',0)
    return out


def describe(f,topic,reply):
    a=reply.model_dump(exclude_none=True)
    option=next((x for x in topic['choices'] if x['choice']==a['choice']),None)
    if not option or set(a)!={'choice',*option['fields']}:
        raise ValueError('Chọn câu trả lời và điền đúng các trường được hỏi.')
    kind=a['choice']
    if kind=='none':text='Chưa thể xác nhận thông tin này.'
    elif kind in ('invoice','order'):
        try:date.fromisoformat(a['date'])
        except ValueError:raise ValueError('Ngày thu không hợp lệ.') from None
        if not e.week_of(f['id'],a['date']):raise ValueError('Ngày nhận tiền phải thuộc 26 tuần dự báo.')
        text=f"{option['label']} · còn thu {e.money(a['amount']*e.M)} ngày {e.vn(a['date'])}."
    elif kind=='early':
        if a['amount']*e.M>f['invoice']['v']:raise ValueError('Số tiền vượt giá trị hóa đơn đang đối chiếu.')
        text=f"Có thể thu sớm {e.money(a['amount']*e.M)}, chiết khấu {e.pct(a['discount']/10000)}."
    elif kind=='defer':text=f"Được giãn chi {a['days']} ngày, không tính phí."
    elif kind=='owner':text=f"Có thể góp {e.money(a['amount']*e.M)} đầu kỳ, giữ trong 26 tuần."
    else:text=f"Có thể giảm {a['percent']}% chi phí vận hành mỗi tháng."
    return dict(reply=a,text=text,proof=option['proof'],why=option['why'])


def source_check(f,st,plan=None):
    a=accepted(st).get('source')
    if not a or a['choice']=='none' or (plan and plan.get('debt')==0):return None
    value=a['amount']*e.M
    code='HĐ bổ sung' if a['choice']=='invoice' else 'Đơn hàng bổ sung'
    due=(plan or {}).get('repay')
    debt=(plan or {}).get('debt',(plan or {}).get('amount',0))
    payable=debt+((plan or {}).get('cost') or 0)
    wk=f['back']
    errors=[]
    if not wk or e.week_of(f['id'],a['date'])!=wk:errors.append('Ngày thu không khớp tuần phục hồi.')
    if wk and value>f['flow'][wk-1]:errors.append('Số tiền lớn hơn tổng thu dự báo tuần đó.')
    if not debt or not due:errors.append('Chưa có khoản tài trợ cụ thể để đối chiếu.')
    elif a['date']>due:errors.append('Tiền về sau ngày trả giả định.')
    if value<payable:errors.append('Còn thiếu '+e.money(payable-value)+' để trả cả gốc và phí.')
    text=f"{code} (mẫu) · {e.money(value)} ngày {e.vn(a['date'])}. "
    if due and debt:text+=f"Gốc và phí {e.money(payable)} vào {e.vn(due)}. "
    text+=(' '.join(errors) if errors else 'Đủ theo số liệu khai báo, cần đối chiếu thời điểm tiền vào trước khi thanh toán.')
    return dict(ok=not errors,text=text+' Khoản này đã nằm trong dự báo, không cộng lại.')


def screen_sources(f,st,board):
    # Leave the raw portfolio intact. Only the current search uses this verified ceiling.
    if 'source' not in accepted(st):return
    kept=[]
    for x in board['options']:
        check=source_check(f,st,x) if x['debt'] else None
        if check and not check['ok']:
            why='Chứng từ bổ sung chưa khớp ngày thu, dự báo hoặc số tiền phải trả'
            board['denied'][why]=board['denied'].get(why,0)+1
        else:
            if check:x['unchecked']=False
            kept.append(x)
    board['options']=kept


def decision(f,st):
    a=accepted(st)
    b=(st.get('run') or {}).get('board') or {}
    plan=b.get('best') or f['best']
    check=source_check(f,st,plan)
    if check and check['ok']:
        return 'Nguồn thu bổ sung khớp mô phỏng. Kiểm tra bản gốc và thời điểm tiền về trước khi quyết định.'
    if check and not check['ok']:
        return 'Chưa chốt vay. Khoản thu bổ sung chưa khớp lịch trả, giá trị dự báo hoặc số tiền cần thanh toán.'
    if a.get('early',{}).get('choice')=='none':
        return 'Chưa xác nhận được thu sớm. Đối chiếu công nợ và các phương án còn lại trước khi quyết định.'
    if a.get('owner',{}).get('amount') and b.get('best') and b['best']['owner'] and not f['loss']:
        return 'Vốn chủ giúp phương án mới giữ đủ đệm theo mô phỏng. '+('Cần xác minh nguồn trả trước khi vay.' if b['best']['debt'] else 'Không cần vay trong kịch bản này.')
    return f['decision']


def explain(f,st):
    run=st.get('run') or {}
    b=run.get('board') or {}
    x=b.get('best')
    product=next((p for p in f['products'] if p['code']==x.get('code')),None) if x else f.get('best')
    proof=None
    if product and not f['loss']:
        proof=dict(code=product['code'],name=product['proof'],reason='Đối chiếu điều kiện của sản phẩm trong phương án đang xét. Không thay thế các giấy tờ bắt buộc.')
    reviewed_cut=accepted(st).get('cut',{}).get('percent')
    rec=recovery(f,reviewed_cut)
    if rec:
        rec['basis']='Mức giảm đã được RM xác nhận' if reviewed_cut is not None else 'Giả định mặc định, chưa có mức giảm được RM xác nhận'
    why=[]
    if x and (x.get('debt') or x.get('owner') or x.get('shift') or x.get('face')):
        why.append(f"Trong {b['tested']} tổ hợp, {b['valid']} giữ đủ đệm suốt 26 tuần. So sánh tổng lãi, phí và chiết khấu, sau đó ưu tiên ít vốn chủ và vay ít hơn.")
        if x['face']:why.append(f"Thu sớm thực nhận {e.money(x['face']-x['cut'])}. Đã trừ {e.money(x['face'])} khỏi kỳ đến hạn để tránh tính hai lần.")
        if b.get('baseline') and b['baseline']['total']>x['total']:
            why.append('Giảm '+e.money(b['baseline']['total']-x['total'])+' so với chỉ dùng tín dụng, nếu đáp ứng các giả định.')
        for k in ('due','refused','owner'):
            risk=next((r for r in b['risks'] if r['kind']==k and r['gap']),None)
            if risk:
                alt=risk.get('fallback')
                why.append(f"{risk['title']} → tuần {risk['week']} hụt {e.money(risk['gap'])} so với đệm. "+
                    (f"Phương án thay thế có chi phí {e.money(alt['total'])}." if alt else 'Chưa có phương án thay thế trong các mức đã thử.'))
    checked=source_check(f,st,x or product)
    if checked:why.insert(0,checked['text'])
    alternatives=[]
    if product and not f['loss']:
        for p in f['products']:
            if not p['ok'] or p['cost'] is None or p['code']==product['code']:continue
            gap=max(0,f['need']-p['amount'])
            alternatives.append(dict(code=p['code'],proof=p['proof'],reason=(
                'Chỉ bù một phần nhu cầu ban đầu, còn thiếu '+e.money(gap)+'.' if gap else
                'Đủ mức và kỳ hạn theo dự báo gốc.' if p['fit'] else 'Cần đối chiếu lại thời điểm tài trợ.')))
            if len(alternatives)==2:break
    return dict(recovery=rec,proof=proof,source=checked,reasons=why,alternatives=alternatives)


def input_view(i,st,rm):
    """Only unprocessed inputs and the existing conversation are visible before analysis."""
    pending_row=pending(st)
    f=st.get('financials')
    topics=questions(f) if f and (pending_row or st.get('thread')) else []
    raw=dict(id=i,need=None,invoice=None,loss=False)
    out=dict(topics=topics,thread=st.get('thread',[]),active=pending_row,enabled=i in e.ALIASES,
             priorities=priorities(raw,st))
    if rm:
        limits=((st.get('run') or {}).get('board') or {}).get('limits') or st.get('limits')
        locked=[k for k in accepted(st) if k in ('early','owner','defer')]
        if 'early' in locked:locked.append('discount')
        out.update(limits=constraints(st,limits),locked=locked)
    return out

def view(f,st,rm):
    rows=st.get('thread',[])
    topics=questions(f)
    done=set(accepted(st))
    # Only the RM sees the planner's preferred topic. Shared questions always use approved wording.
    run=st.get('run') or {}
    preference={'receivable_scope':'early','repayment':'source','profit':'cut','recovery':'cut',
                'timing':'defer'}.get(run.get('focus')) if rm else None
    topics.sort(key=lambda t:(t['topic'] in done, bool(preference and t['topic']!=preference)))
    out=dict(topics=topics,thread=rows,active=pending(st),enabled=f['id'] in e.ALIASES)
    out['priorities']=priorities(f,st)
    if rm:
        out['assessment']=explain(f,st)
        out['limits']=constraints(st,((st.get('run') or {}).get('board') or {}).get('limits'))
        out['locked']=[k for k in accepted(st) if k in ('early','owner','defer')]
        if 'early' in out['locked']:out['locked'].append('discount')
    return out


def update(u,i,st,body):
    action=body.action
    rm=u['role']=='rm'
    if rm!=(action in ('ask','accept','return','cancel')):
        raise HTTPException(403,'Không có quyền thực hiện thao tác này.')
    if i not in e.ALIASES:raise HTTPException(409,'Hồ sơ này chưa có tài khoản cổng SME trong bản thử nghiệm.')
    f=st.get('financials')
    if not f:
        raise HTTPException(409,'Hãy chạy phân tích trước khi đối chiếu phương án.')
    topic=next((t for t in questions(f) if t['topic']==body.topic),None)
    if not topic:raise ValueError('Câu hỏi không áp dụng cho hồ sơ.')
    rows=st.setdefault('thread',[])
    row=pending(st)
    if row and row['topic']!=body.topic:raise HTTPException(409,'Hãy xử lý câu hỏi đang mở trước.')
    if body.checked and action!='accept':raise ValueError('Chỉ đánh dấu kiểm tra khi đối chiếu phản hồi.')
    if action!='reply' and (body.reply is not None or body.sample):raise ValueError('Chỉ khách hàng mới gửi được câu trả lời.')
    if not row and action in ('ask','reply'):
        row=dict(topic=body.topic,question=topic['question'],status='asked',when=store.now(),initiator=u['role'])
        rows.append(row)
    elif not row or action=='ask':raise HTTPException(409,'Không có câu hỏi hợp lệ hoặc đã gửi.')
    if action=='reply':
        if row['status'] not in ('asked','returned') or body.reply is None:raise HTTPException(409,'Chưa thể trả lời.')
        data=describe(f,topic,body.reply)
        row.update(**data,sample=bool(data['proof'] and body.sample),status='answered')
    elif action=='attach':
        if row['status']!='answered' or not row.get('proof') or row.get('sample'):raise HTTPException(409,'Không có mẫu cần nộp.')
        row['sample']=True
    elif action in ('accept','return'):
        if row['status']!='answered':raise HTTPException(409,'Chưa có phản hồi.')
        if action=='accept':
            if row['proof'] and (not row['sample'] or not body.checked):
                raise HTTPException(409,'Cần nộp mẫu và xác nhận đã kiểm tra chứng từ.')
            row['status']='accepted'
        else:row['status']='returned'
    elif action=='cancel':
        row['status']='cancelled'
    row['updated']=store.now()
    # Keep the most recent state per topic plus recent conversation history.
    if len(rows)>12:
        newest={r['topic']:r for r in rows if r['status']!='cancelled'}
        st['thread']=[r for r in rows[:-8] if newest.get(r['topic']) is r]+rows[-8:]
    st.update(sent=None,draft=None,run=None)


def priorities(f,st):
    # Only evidence needed to verify facts, never a recommendation to the client.
    picks=[]
    active=pending(st)
    if active and active.get('proof'):
        picks.append(dict(name=active['proof'],why=active['why'],state='received' if active.get('sample') and active['status']=='answered' else 'requested',code='evidence'))
    elif active and active['status']=='asked':
        proof=dict(early='Xác nhận công nợ và điều kiện thu sớm',source='Hóa đơn hoặc đơn hàng kèm lịch thu',
                   owner=OPTIONS['owner'][1],cut=OPTIONS['cut'][1],defer=OPTIONS['defer'][1])[active['topic']]
        picks.append(dict(name=proof,why='Chỉ bổ sung nếu có căn cứ cho câu trả lời. Có thể chọn chưa xác nhận.',state='requested',code='evidence'))
    elif not active and f['need'] and not f['loss'] and f['back'] and not f['source'] and 'source' not in accepted(st):
        picks.append(dict(name='Bằng chứng khoản thu tuần '+str(f['back']),why='Chọn hóa đơn hoặc đơn hàng đã ký để kiểm tra số tiền và ngày thu dự kiến.',code='evidence',state='requested'))
    elif not active and f['invoice'] and f['conflict'] and 'early' not in accepted(st) and not f['loss']:
        picks.append(dict(name='Xác nhận phạm vi công nợ',why='Đối chiếu hóa đơn còn dư với số tiền đã được bên mua xác nhận.',code='evidence',state='requested'))
    why=dict(sao_ke='Đối chiếu thời điểm và giá trị tiền vào, tiền ra.',
             dk_kd='Kiểm tra tư cách pháp lý của doanh nghiệp.',
             dk_hkd='Xác minh đăng ký của hộ kinh doanh.',
             bctc='Đối chiếu doanh thu, chi phí và khả năng phục hồi.',
             to_khai_thue='Đối chiếu doanh thu kê khai với dòng tiền.',
             uy_quyen_cic='Đối chiếu phạm vi ủy quyền trước khi tra cứu.')
    order=['sao_ke','bctc','to_khai_thue'] if f['loss'] else ['dk_hkd','dk_kd','uy_quyen_cic','sao_ke','to_khai_thue','bctc']
    for d in sorted(store.documents(f['id'],st),key=lambda d:order.index(d['code']) if d['code'] in order else 99):
        if d['state'] in ('thieu','requested','received'):
            picks.append(dict(**d,why=why.get(d['code'],'Kiểm tra hồ sơ còn thiếu.')))
    return picks
