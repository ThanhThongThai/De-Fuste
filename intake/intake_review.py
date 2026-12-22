"""Evidence for the RM. No loan decision, external call or 26-week forecast here."""
from datetime import date
import re
from finance import engine
from chat import rm_brief
from finance.engine import money, vn
from intake import business_context as bc

FIELDS = dict(extensionProof='Căn cứ lùi hạn',deposit='Tiền cọc đã nhận',orderContext='Tính chất đơn hàng',depositState='Tiền đặt cọc',
    delayDays='Số ngày được lùi theo lời khai',differenceReason='Lý do chênh lệch',
    backup='Nguồn dự phòng',invoiceGroup='Phạm vi khoản thu',cashScope='Phạm vi tiền có thể dùng',
    expenseScope='Phạm vi khoản phải trả')
QUESTIONS = dict(extensionProof=rm_brief.EXTENSION,
    depositState='Với đơn hàng lớn này, khách đã đặt cọc hay mình phải ứng toàn bộ tiền trước ạ?',
    delayDays='Bên bán cho mình lùi tối đa bao nhiêu ngày so với hạn ban đầu ạ?',
    backup='Nếu khoản dự kiến thu về muộn, mình có thể dùng tiền dự phòng, lùi khoản chi hay chưa có phương án khác ạ?',
    invoiceGroup='Khoản dự kiến thu là của một hóa đơn, gộp nhiều khoản hay là đơn mới chưa có trong sổ ạ?',
    cashScope='Số tiền mình dùng được gồm tiền ở tài khoản khác, tiền mặt hay đã trừ phần phải giữ lại ạ?',
    expenseScope='Khoản phải trả này là nghĩa vụ mới, một phần hay toàn bộ các khoản đến hạn trong hồ sơ ạ?')

def classify(z,asked):
    out={}
    if re.search(r'\b(?:don (?:hang )?(?:rat |dac biet )?(?:lon|to|dot xuat|bat thuong)|gap (?:doi|ba|[2-9] lan) (?:ngay |binh )?thuong|don hang dau tien)\b',z):
        out['orderContext']='Đơn hàng khác thường theo lời khai'
    if re.search(r'(?:chua|khong) (?:co |dat |duoc |nhan |tra )*(?:coc|ung truoc)|ung (?:het|toan bo)',z):out['depositState']='Chưa nhận cọc'
    elif re.search(r'da (?:dat |nhan |chuyen )?coc|da ung truoc',z):out['depositState']='Đã có cọc, cần kiểm tra đã tính vào tiền sẵn có chưa'
    if asked in ('timing','delayDays','backup') or re.search(r'(?:nha cung cap|ben ban).*(?:lui|khat|gian|cham)',z):
        if re.search(r'(?:chua|khong) (?:dong y|cho|duoc|chap nhan)|tu choi',z):
            out['timing']='Chưa được giãn chi'
        elif not re.search(r'chua chot|co the|dang (?:xin|hoi)|du kien|neu |muon |se xin',z) and (
                asked=='delayDays' or re.search(r'dong y|duoc lui|cho khat|cho (?:tra )?cham|duoc gian|cho lui',z)):
            out['timing']='Khách khai được lùi hạn'
            match=re.search(r'\b(\d{1,3})\s*ngay\b',z)
            if match and 0<int(match[1])<=365:out['delayDays']=int(match[1])
    groups={
        'difference':('differenceReason',[(r'du phong|de phong|phat sinh','Dự phòng phát sinh'),(r'van chuyen|giao hang','Phí vận chuyển'),(r'luong|nhan vien','Tiền lương'),(r'hang|nguyen lieu','Bổ sung tiền hàng'),(r'thue|mat bang','Chi phí thuê')]),
        'invoiceGroup':('invoiceGroup',[(r'(?:don|khoan) moi|chua (?:ghi|co)','Khoản mới'),(r'nhieu|gop','Gộp nhiều khoản'),(r'mot|1 hoa','Một hóa đơn')]),
        'backup':('backup',[(r'chua co|khong co|khong con|khong the','Chưa có phương án dự phòng'),(r'von tu co|tien nha|tien rieng|tiet kiem|du phong','Có nguồn tiền khác cần xác minh'),(r'lui|gian|khat','Dự kiến thương lượng lại hạn chi')]),
        'cashScope':('cashScope',[(r'giu lai|da tru|phong toa','Đã trừ khoản cần giữ lại'),(r'tien mat','Gồm tiền mặt'),(r'khac|nhieu tai khoan','Gồm tài khoản khác'),(r'cung tai khoan|mot tai khoan','Cùng một tài khoản')]),
        'expenseScope':('expenseScope',[(r'khoan moi|don moi|phat sinh','Khoản mới phát sinh'),(r'mot phan|tra truoc','Một phần nghĩa vụ'),(r'toan bo|tat ca','Toàn bộ nghĩa vụ')])}
    if asked in groups:
        key,patterns=groups[asked]
        for pattern,value in patterns:
            if re.search(pattern,z):
                out[key]=value
                break
    return out

def match_count(case,f,profile):
    if not case or bc.is_new(profile) or bc.mismatch(profile,f) or not all(k in f for k in ('incoming','payday')):return None
    return sum(x['v']==f['incoming'] and x['d']==f['payday'] for x in engine.AR.get(case,[]))

def topics(iv,f,profile,case=None):
    if not profile:return []
    checks=bc.checks(profile,f)
    diff=set() if bc.mismatch(profile,f) else {x['field'] for x in checks if x['status']=='conflict'}
    closing=(iv.get('statement') or {}).get('closing')
    needs=[]
    if bc.unresolved(profile,f):needs.append('sectorCheck')
    if 'orderContext' in f and 'depositState' not in f:needs.append('depositState')
    if 'differenceReason' not in f and all(k in f for k in ('bill','cash','need')) and f['need']!=max(0,f['bill']-f['cash']):needs.append('difference')
    if 'cashScope' not in f and ('cash' in diff or closing is not None and 'cash' in f and f['cash']!=closing):needs.append('cashScope')
    if 'expenseScope' not in f and diff.intersection({'bill','due'}):needs.append('expenseScope')
    if f.get('timing')=='Khách khai được lùi hạn' and 'delayDays' not in f:needs.append('delayDays')
    lag=(date.fromisoformat(f['payday'])-date.fromisoformat(f['due'])).days if 'payday' in f and 'due' in f else None
    if lag and lag>0 and 'timing' not in f:needs.append('timing')
    if 'backup' not in f and (f.get('source') in (bc.ORAL,'Chưa có chứng từ xác định') or
        lag and lag>0 and 'timing' in f and lag>f.get('delayDays',0)):needs.append('backup')
    if 'invoiceGroup' not in f and match_count(case,f,profile) not in (None,1):needs.append('invoiceGroup')
    return needs

def assessment(case,iv,profile,d,checks):
    from intake import interview
    f=iv['facts']
    statement=iv.get('statement')
    rows=[]
    events=iv['events']
    indices={e['key']:n for n,event in enumerate(events,1) for e in event['edits']}
    def add(title,proof,meaning,keys,attention=False):
        rows.append(dict(title=title,proof=proof,impact=meaning,attention=bool(attention),
            turns=sorted({indices[k] for k in keys if k in indices})))
    scope=f.get('fundingActivity') or f.get('activity') or profile['sector'] or 'Chưa rõ hoạt động'
    purpose=f.get('purpose','Chưa rõ mục đích')
    missing=interview.missing(f,profile)
    if bc.mismatch(profile,f):
        add('Cần tách hoạt động kinh doanh','Hồ sơ ghi '+profile['sector']+'. Khách khai '+f['activity']+'.',
            f.get('relationship','Cần xác định khoản vốn dành cho hoạt động nào.')+' Không ghép nguồn thu cũ vào hoạt động mới.',('activity','relationship'),True)
    if 'orderContext' in f:
        add('Đơn hàng khác thường',(money(f['deposit'])+' · ' if 'deposit' in f else '')+f.get('depositState','Chưa rõ khoản đặt cọc.'),
            'Đối chiếu đơn đặt hàng và phần khách đã ứng. Tránh cộng tiền cọc hai lần.',('orderContext','depositState','deposit'),True)
    if 'setupCost' in f or 'operatingBudget' in f:
        parts=[interview.LABELS[k]+' '+interview.shown(k,f[k]) for k in ('setupCost','operatingBudget','operatingMonths') if k in f]
        add('Dự toán mở cơ sở',' · '.join(parts),'Đối chiếu phạm vi chi phí và thời gian vận hành. Không cộng lại khoản đã nằm trong tổng.',('setupCost','operatingBudget','operatingMonths','bill'))
    if 'savings' in f or 'reserve' in f:
        parts=[interview.LABELS[k]+' '+money(f[k]) for k in ('savings','reserve','cash') if k in f]
        add('Vốn thực dùng',' · '.join(parts),'Chỉ dùng phần có thể chi, không trừ dự phòng lần nữa.',('savings','reserve','cash'))
    if 'futurePayment' in f or 'salary' in f:
        parts=[interview.LABELS[k]+' '+money(f[k]) for k in ('salary','home','debt','futurePayment') if k in f]
        add('Dòng tiền cá nhân',' · '.join(parts),'Mức dự tính trả góp chưa phải nghĩa vụ nợ hiện tại hoặc hạn mức được duyệt.',('salary','home','debt','futurePayment'))
    lead='Chưa tính được phần thiếu của đợt chi.'
    if 'gap' in d:
        gap=d['gap']['value']
        lead='Thiếu '+money(gap)+' cho đợt chi.' if gap else 'Tiền khai sẵn có đủ cho riêng đợt chi này.'
        diff=f.get('need',gap)-gap
        reason='Chưa tính các khoản chi khác và dự phòng. Đây chưa phải hạn mức đề xuất.'
        if diff:
            lead+=' Mức muốn vay '+('cao hơn ' if diff>0 else 'thấp hơn ')+money(abs(diff))+'.'
            reason=f.get('differenceReason','Chưa rõ lý do chênh lệch')+'. Cần kiểm tra khoản chênh trước khi tư vấn.'
        add('Nhu cầu trước khi thu thêm',money(f['bill'])+' phải trả − '+money(f['cash'])+' sẵn có. '+('Còn thiếu '+money(gap)+'.' if gap else 'Tiền sẵn có đủ bù khoản chi.'),reason,('bill','cash','need','differenceReason'),diff)
    if 'lag' in d:
        lag=d['lag']['value']
        days=f.get('delayDays',0) if f.get('timing')=='Khách khai được lùi hạn' else 0
        timing='Thu '+vn(f['payday'])+' · chi '+vn(f['due'])+'. '
        timing+=('Tiền về sau hạn '+str(lag)+' ngày.' if lag>0 else 'Hai khoản cùng ngày.' if not lag else 'Thu trước hạn '+str(-lag)+' ngày.')
        impact='Xác minh thời điểm ghi có trước khi dùng khoản thu này.'
        if days:
            timing+=' Khách khai được lùi '+str(days)+' ngày.'
            impact=('Vẫn thiếu '+str(lag-days)+' ngày.' if lag>days else 'Có thể kịp nếu thỏa thuận có hiệu lực và tiền về trước giờ chi.')+' Cần xác nhận hạn mới với bên bán.'
        elif lag>0:impact='Khoản thu này không kịp hạn ban đầu. Kiểm tra khả năng lùi chi hoặc nguồn bù khác.'
        add('Tiền có về kịp không?',timing,impact,('payday','due','timing','delayDays'),lag>=days)
        if 'gap' in d and 'incoming' in f:
            gap=d['gap']['value']
            timely=max(0,gap-f['incoming']) if lag<=days else gap
            slack=days-lag
            add('Nếu khoản thu trễ hạn','Nếu tiền về như hẹn và dùng được ngay, còn thiếu '+money(timely)+'. Nếu tiền về sau hạn chi, còn thiếu '+money(gap)+'.',
                ('Chậm thêm '+str(slack+1)+' ngày sẽ vượt hạn. ' if slack>=0 else 'Ngày hẹn đã quá hạn chi. ')+f.get('backup','Chưa xác nhận nguồn dự phòng')+'. Chỉ xét đợt này'+(' và giả sử được lùi hạn.' if days else '.'),('bill','cash','incoming','payday','due','delayDays','backup'),timely!=gap)
    matches=match_count(case,f,profile)
    if 'incoming' in f or 'source' in f:
        text=f.get('source','Chưa có căn cứ khoản thu')+'. '
        if matches is not None:
            text+=('Có một khoản' if matches==1 else 'Có nhiều khoản' if matches else 'Không có khoản nào')+' trùng cả ngày và số tiền trong sổ phải thu.'
        text+=' '+f.get('invoiceGroup','')
        add('Căn cứ nguồn trả',text.strip(),'Đối chiếu bên trả, hợp đồng và tình trạng thanh toán. Trùng dữ liệu chưa chứng minh đã thu tiền.',('incoming','source','payday','invoiceGroup'),matches!=1 or f.get('source')==bc.ORAL)
    if 'balance' in d or 'variance' in d:
        key='variance' if 'variance' in d else 'balance'
        add(d[key]['title']+' · '+money(d[key]['value']),d[key]['why'],'Đối chiếu cùng kỳ và kiểm tra chi phí còn thiếu trước khi nhận định.',list(interview.COST)+['qty','price','days','revenue','daily'],key=='variance' or d[key]['value']<0)
    if statement:
        v=statement['closing']
        indices['statement']=max(n for n,e in enumerate(events,1) if e.get('origin')=='statement')
        note='Tiền vào tài khoản có thể gồm chuyển nội bộ. Không coi toàn bộ là doanh thu.'
        if v is not None and 'cash' in f:
            note=('Số dư cuối kỳ lệch '+money(abs(v-f['cash']))+' so với lời khai. ' if v!=f['cash'] else 'Trùng số tiền đã khai. ')+f.get('cashScope','Kiểm tra cùng ngày và phần có thể dùng')+'. '+note
        if 'cash' not in f:note+=' Hỏi khách phần tiền thực sự dùng được cho khoản chi.'
        add('Đối chiếu sao kê',str(statement['count'])+' giao dịch · biến động ròng '+money(statement['net'])+'. '+('Đã kiểm tra biến động giữa các số dư.' if statement['reconciled'] else 'Chưa đủ số dư liên tiếp để kiểm tra.'),note,['statement','cash','cashScope'],v!=f.get('cash') or not statement['reconciled'])
        if statement['months']:
            weakest=min(statement['months'],key=lambda m:statement['months'][m]['credit']-statement['months'][m]['debit'])
            mm=statement['months'][weakest]
            if mm['credit']<mm['debit']:
                add('Tháng có dòng tiền ròng thấp nhất','Tháng '+weakest[5:]+'/'+weakest[:4]+' trong tệp có '+money(mm['credit'])+' vào, '+money(mm['debit'])+' ra. Chi vượt thu '+money(mm['debit']-mm['credit'])+'.',
                    'Kỳ trích xuất có thể thiếu đầu hoặc cuối tháng. Kiểm tra chuyển khoản nội bộ và khoản chi một lần trước khi kết luận.', ['statement'],True)
    flags=topics(iv,f,profile,case)
    if 'variance' in d or 'pendingRevenue' in f:
        flags.insert(0,'revenueCheck')
    options=list(dict.fromkeys(['sectorCheck']*int('sectorCheck' in flags)+[k for k in missing if k in ('activity','purpose','bill','cash','due')]+flags+missing))
    key=next((k for k in options if k not in iv['skipped']),options[0] if options else None)
    if iv.get('follow'):key=iv['asked']
    elif 'revenueCheck' in flags and 'revenueCheck' not in iv['skipped']:key='revenueCheck'
    reasons=dict(cashScope='Tiền trên sổ có thể khác phần dùng được ngay.',difference='Cần biết vì sao số muốn vay khác phần thiếu của đợt chi.',invoiceGroup='Cần xác định đúng nguồn thu để tránh tính trùng.',backup='Khoản thu chưa chắc chắn hoặc đến sau hạn.',timing='Lịch thu và chi chưa khớp.',expenseScope='Ngày hoặc số tiền khác hồ sơ.',depositState='Có tiền cọc sẽ làm thay đổi phần cần ứng.',delayDays='Cần hạn mới để kiểm tra tiền về có kịp.',sectorCheck='Hoạt động cần vốn khác hồ sơ.')
    reasons['revenueCheck']='Cần đối chiếu đúng kỳ và tách các kênh thu trước khi dùng doanh thu tính dòng tiền.'
    question=dict(key=key,text=interview.contextual_question(key,f,profile),why=reasons.get(key,'Cần thêm thông tin để xác định nhu cầu và khả năng hoàn trả.')) if key else None
    result=dict(context=scope+' · '+purpose,lead=lead,rows=rows,next=question,
                missing=[interview.MISSING.get(k,interview.LABELS.get(k,k)) for k in missing],turn=len(events))
    result['brief']=rm_brief.story(iv,profile,d,result)
    return result
