"""Readiness is an evidence checklist. It is never a lending decision."""
import re
from agents import agent
from intake import business_context as bc, interview as iv

PROOFS={
 'retail':('Đối soát đơn hàng','Ghép tiền sàn hoặc COD với khoản thực nhận, trừ đơn hoàn và phí.','Phiếu giao hàng, sổ bán hàng theo ngày'),
 'distribution':('Hóa đơn và xác nhận công nợ','Đối chiếu số hàng đã giao, chiết khấu, hàng trả lại và ngày đại lý thanh toán.','Phiếu giao hàng, sao kê khoản đã thu từ đại lý'),
 'shop':('Báo cáo bán hàng và QR','Kiểm tra doanh số theo ngày, tách tiền mặt với tiền chuyển khoản.','Hóa đơn nhập hàng, nhật ký bán hàng'),
 'transport':('Phiếu đối soát chuyến','Ghép từng chuyến với biên bản giao nhận và ngày bên thuê trả.','Hợp đồng vận tải, chứng từ nhiên liệu'),
 'farm':('Hợp đồng bao tiêu','Kiểm tra sản lượng, giá thu mua và ngày thanh toán sau thu hoạch.','Lịch sử thanh toán vụ trước, phiếu nhập kho'),
 'service':('Biên bản nghiệm thu','Đối chiếu giá trị được nghiệm thu, bên trả và ngày nhận thực tế.','Hợp đồng dịch vụ, giao dịch của các kỳ trước'),
 'factory':('Đơn hàng và lịch giao','Tách tiền ứng trước, giá vốn, phần còn phải thu và ngày nghiệm thu.','Phiếu giao nhận, sao kê tiền hàng'),
 'general':('Chứng từ bán hàng','Đối chiếu khoản tiền vào với doanh thu cùng kỳ, loại chuyển nội bộ.','Đơn hàng, sổ bán hàng hoặc sao kê đã che định danh')
}
def segment(f,p):
    words=agent.norm(' '.join(str(f.get(k,'')) for k in ('specialty','activity','fundingActivity','purpose')))
    for z in [words,agent.norm((p or {}).get('sector',''))]:
        for typ,rx in [('transport','van tai|logistics|chuyen xe|cho hang'),('shop','an uong|am thuc|ca phe|cafe|quan an|quan nuoc|tap hoa'),
                       ('farm','nong san|mua vu|nong nghiep'),('distribution','phan phoi|dai ly|ban buon'),
                       ('retail','tren san|san thuong mai|thuong mai dien tu|ban le|online'),
                       ('factory','co khi|xuong|che bien|det may|san xuat|xay dung|bao bi|noi that'),('service','dich vu|nghiem thu')]:
            if re.search(rx,z):return typ
    return 'general'

def inspect(record,p):
    f=record['facts'];d=iv.derive(f)
    typ=segment(f,p)
    startup=bool(f.get('purpose') in ('Đầu tư',bc.STARTUP,'Nhiều mục đích') or f.get('relationship')==bc.CHANGED)
    direct=f.get('collectionMethod')=='Thu ngay' or (typ=='shop' and 'incoming' not in f)
    core=[
        ('activity','Hoạt động kinh doanh',bool(f.get('specialty') or f.get('activity') or (p or {}).get('category') or (p or {}).get('sector'))),
        ('purpose','Khoản cần chi',bool(f.get('purpose') and f['purpose']!='Chưa rõ' or f.get('expenseDetail'))),
        ('bill','Tổng chi đợt này','bill' in f),('due','Ngày thanh toán cụ thể' if 'dueRelative' in f else 'Hạn thanh toán','due' in f),
        ('cash','Tiền có thể dùng','cash' in f),('debt','Nghĩa vụ trả nợ mỗi tháng','debt' in f)]
    if p and bc.unresolved(p,f):core.append(('sectorCheck','Quan hệ với hoạt động cũ',False))
    if direct:
        core.extend([('revenue','Doanh số tháng','revenue' in f or 'sales' in d),
                     ('goods','Giá vốn và chi phí',('goods' in f or 'stock' in d) and any(k in f for k in ('rent','other','wages')))])
    else:
        core.extend([('incoming','Số tiền dự kiến thu','incoming' in f and f['incoming']>0),
            ('payday','Ngày tiền về cụ thể' if 'paydayRelative' in f else 'Ngày tiền về','payday' in f),('source','Căn cứ khoản thu',bool(f.get('source') or f.get('proof')))])
    if not direct and not startup and f.get('source')==bc.ORAL and f.get('due') and f.get('payday') and f['payday']>f['due'] and d.get('gap',{}).get('value',0)>0:
        core.append(('backup','Phương án nếu bên mua trả trễ',bool(f.get('backup') or f.get('repayment') or record.get('counts',{}).get('backup',0)>=2)))
    if startup:
        core.append(('repayment','Nguồn trả trong thời gian đầu',bool(f.get('repayment') and 'Chưa' not in f['repayment'])))
    if 'variance' in d or 'pendingRevenue' in f or record.get('pendingChannels'):
        core.insert(0,('revenueCheck','Phạm vi doanh thu cùng tháng và các kênh nhận tiền',False))
    flags=list(iv.interview_path(record,p)['flags'])
    if f.get('backup')=='Chưa có phương án dự phòng':flags.append('Chưa có nguồn thay thế nếu bên mua trả trễ.')
    if 'specialty' in f and f.get('specialty')=='Chưa rõ' and not f.get('activity'):flags.append('Chưa rõ hoạt động thực tế.')
    if 'incoming' in f and 'payday' not in f:
        flags.append('Chưa xác nhận ngày tiền về. Không trừ khoản dự thu vào phần thiếu.')
    elif 'incoming' in f and d.get('gap',{}).get('value',0)>f['incoming']:
        flags.append('Khoản dự thu nhỏ hơn phần thiếu của riêng đợt chi. Cần xác minh nguồn bổ sung.')
    if not direct and f.get('source') and ('Chưa' in f['source'] or f['source']==bc.ORAL):
        if not any('chứng từ' in a for a in flags):flags.append('Nguồn thu chưa có chứng từ đối chiếu.')
    if 'cash' in f and (record.get('statement') or {}).get('closing') not in (None,f['cash']) and 'cashScope' not in f:
        flags.append('Số cuối sao kê khác tiền khai sẵn có. Cần đối chiếu phạm vi và thời điểm.')
    want=[dict(key=k,label=label) for k,label,ok in core if not ok]
    lead,how,alt=PROOFS[typ]
    return dict(total=len(core),known=len(core)-len(want),pending=want,flags=list(dict.fromkeys(flags)),segment=typ,
        evidence=dict(title=lead,how=how,alternative=alt),investment=startup,direct=direct,
        phase='Tìm hiểu nhu cầu' if any(not a[2] for a in core[:5]) else 'Làm rõ nguồn trả' if want else 'Đối chiếu thông tin')

def instruction(record,p):
    v=inspect(record,p)
    return dict(priority=[x['key'] for x in v['pending']],evidence=v['evidence'],investment=v['investment'],
                concerns=[re.sub(r'\d+','_',s) for s in v['flags']][:4],directSales=v['direct'])

def conclude(record,profile,text):
    if record.get('follow') or not record.get('events'):return
    check=inspect(record,profile)
    z=agent.norm(text)
    explicit=bool(re.search(r'\b(?:dung hoi nua|ngung hoi|thoi khong hoi|ket thuc (?:phong van|trao doi)|chot phieu|khong muon (?:tra loi|noi them)|tam dung|khong hoi nua|dung phong van|dung lai o day)\b',z))
    blocked=bool(re.search(r'\b(?:chua biet|khong (?:biet|ro|nho|co giay to|co them|co chung tu)|chua co|bo qua|bo sung sau|chua chot|chiu thoi)\b',z))
    current=record['events'][-1]
    # Asking about missing papers is a question. It should not count as a
    # second refusal or overwrite the shared summary of a hypothetical turn.
    if current.get('intent') in ('question','summary','trial','review','greeting') or (
            current.get('intent')=='documents' and '?' in text):
        blocked=False
    explicit=explicit or current.get('intent')=='pause'
    if not current.get('edits') and not current.get('skip') and record.get('origin')=='online':
        if explicit:current.update(text='Muốn tạm dừng và xem lại',approx=False)
        elif blocked and current.get('intent')!='documents':current.update(text='Chưa thể bổ sung thông tin',approx=False)
    current['cannotProvide']=blocked
    recent=record['events'][-2:]
    stuck=len(recent)==2 and all(x.get('cannotProvide') or x.get('skip') for x in recent) and not any(x.get('edits') for x in recent)
    complete=not check['pending']
    reason='requested' if explicit else 'support' if stuck else 'verify' if complete and check['flags'] else 'complete' if complete else None
    if reason:
        record.update(status='ready',pauseReason=reason,follow=False)
        # Keep factual portions of a generated response. Do not ask another question after the pause.
        if record.get('origin')=='online' and '?' in record.get('prompt',''):
            record['prompt']=' '.join(s for s in re.split(r'(?<=[.!?])\s+',record['prompt']) if '?' not in s)
    elif record.get('origin')=='online':
        record.pop('pauseReason',None)
        record.update(status='active')

def view(record,p,rm):
    if not record or record.get('status')=='stopped':return None
    v=inspect(record,p)
    if rm:return v
    return dict(phase=v['phase'],evidence=v['evidence'],missing=[x['label'] for x in v['pending']],flags=v['flags'])
