"""Small, consent-scoped profile for interview and chat. No raw rows are sent to the model."""
import re
from datetime import date
from finance import engine
from database import store

# Fixed labels only. Unrecognized data from an updated file cannot become instructions.
SECTORS={
    'dich_vu_b2b':('Dịch vụ B2B','Dịch vụ cho doanh nghiệp','Dịch vụ'),
    'logistics':('Logistics và vận tải','Logistics và vận tải','Vận tải'),
    'phan_phoi_fmcg':('Phân phối hàng tiêu dùng','Phân phối hàng tiêu dùng','Phân phối'),
    'co_khi':('Cơ khí chế tạo','Cơ khí chế tạo','Cơ khí'),
    'f_and_b':('Ẩm thực và đồ uống','Ẩm thực và đồ uống','Ăn uống'),
    'ban_le_tmdt':('Bán lẻ trực tuyến','Bán lẻ trực tuyến','Bán lẻ'),
    **{code:(name,name,'') for code,name in {
        'thuc_pham':'Chế biến thực phẩm','duoc_phan_phoi':'Phân phối dược phẩm',
        'bao_bi':'Bao bì và nhựa','nong_san':'Nông sản và chế biến','xay_dung':'Xây dựng và MEP',
        'go_noi_that':'Gỗ và nội thất','det_may':'Dệt may gia công'}.items()}}
DOCS={'sao_ke':'Sao kê tài khoản','bctc':'Báo cáo tài chính','dk_hkd':'Đăng ký hộ kinh doanh',
      'to_khai_thue':'Tờ khai thuế','dk_kd':'Đăng ký doanh nghiệp','uy_quyen_cic':'Ủy quyền tra cứu tín dụng'}
COFFEE=r'(?:ca\s*(?:phe|fe)|caffe|coffee)'
SHOP=r'(?:(?:quan|tiem|ban|kinh doanh|mo)\s+)?'+COFFEE
ORAL='Chỉ xác nhận bằng lời, chưa có chứng từ'
STARTUP='Mở quán cà phê'
DETAILS=[
    (r'giat (?:la|ui|say)|tiem giat','Giặt ủi','Dịch vụ'),
    (r'(?:cham soc|cat tia long|spa) (?:thu cung|cho meo)','Chăm sóc thú cưng','Dịch vụ'),
    (r'thiet ke noi that','Thiết kế nội thất','Dịch vụ'),
    (r'cat toc|lam toc|salon toc','Làm tóc','Dịch vụ'),
    (r'sua (?:chua )?xe may','Sửa xe máy','Dịch vụ'),
    (r'ban (?:quan ao|do thoi trang)|shop quan ao','Bán quần áo','Bán lẻ'),
    (r'ban hoa tuoi|cua hang hoa tuoi','Bán hoa tươi','Bán lẻ'),
    (r'ban banh mi|tiem banh mi','Bánh mì','Ăn uống'),
    (r'(?:ve sinh|don dep|lau don|don) (?:cho )?(?:cac )?(?:toa nha|van phong|cong ty)','Vệ sinh văn phòng','Dịch vụ'),
    (r'(?:lam |dich vu )?(?:ke toan|so sach ke toan)(?: thue| doanh nghiep| tron goi)?','Dịch vụ kế toán','Dịch vụ'),
    (r'(?:lam |dich vu )?(?:thiet ke web(?:site)?|lap trinh|phan mem|cong nghe thong tin)','Dịch vụ công nghệ thông tin','Dịch vụ'),
    (r'(?:lam |dich vu )?(?:quang cao|marketing|truyen thong)','Dịch vụ quảng cáo','Dịch vụ'),
    (r'(?:ban |cua hang |tiem )?tap hoa','Tạp hóa','Bán lẻ'),
    (SHOP,'Quán cà phê','Ăn uống'),
    (r've sinh cong nghiep|ve sinh (?:cho )?(?:nha may|xi nghiep)|don dep nha may','Vệ sinh công nghiệp','Dịch vụ'),
    (r'bao tri (?:thiet bi|may moc|nha may)','Bảo trì thiết bị','Dịch vụ'),
    (r'ban bun(?: bo)?|quan bun(?: bo)?','Bán bún','Ăn uống'),
    (r'ban pho|quan pho','Bán phở','Ăn uống'),
    (r'ban com|quan com|com van phong','Cơm suất','Ăn uống'),
    (r'cho hang|van chuyen hang','Vận chuyển hàng','Vận tải'),
    (r'co khi|gia cong kim loai','Gia công cơ khí','Cơ khí'),
    (r'phan phoi hang tieu dung','Phân phối hàng tiêu dùng','Phân phối')]
EXTRA_FIELDS={'expenseDetail':'Khoản cần chi','costType':'Cơ cấu chi mở quán','repayment':'Nguồn trả nợ dự kiến','tradingAge':'Thời gian kinh doanh tự khai','collectionMethod':'Cách thu tiền','fundingActivity':'Hoạt động cần vốn','collectionStatus':'Tình trạng ngày thu','specialty':'Công việc cụ thể','relationship':'Quan hệ với ngành đã đăng ký',
              'terms':'Kỳ thu tiền tự khai','proof':'Căn cứ nghiệm thu','payee':'Bên nhận tiền'}
ADDED='Hoạt động bổ sung'
CHANGED='Đã chuyển hoạt động'
CORRECTED='Đính chính về ngành đã đăng ký'
RESOLVED={ADDED,CHANGED,CORRECTED}

@engine.synchronized
def snapshot(i,st):
    if not st.get('consent'):return None
    if i==store.NEW_INTAKE:
        return dict(route='new',link='unlinked',public={},category='',sector='',reference={})
    c=engine.CASES[i]
    name,spoken,category=SECTORS.get(c['ma_nganh'],('Chưa rõ','Chưa rõ',''))
    missing=[];pending=[]
    for doc in store.documents(i,st):
        label=DOCS.get(doc['code'])
        if label and doc['state'] in ('thieu','requested'):missing.append(label)
        if label and doc['state']=='received':pending.append(label)
    due=c['ngay_chi_trong_yeu']
    total=sum(x['v'] for x in engine.AP[i] if x['d']==due) if due else 0
    soon=bool(due and 0<=(date.fromisoformat(due)-date.fromisoformat(c['ngay_danh_gia'])).days<7)
    public=dict(kind='Hộ kinh doanh' if c['loai_hinh']=='Hộ kinh doanh' else 'Doanh nghiệp',
        industry=spoken,months=int(c['so_thang_hoat_dong']),staff=int(c['so_nhan_su']),
        electronicInvoices=c.get('co_hoa_don_dien_tu')=='1',missing=missing,pending=pending,
        paymentWithinWeek=soon,hasConfirmedReceivable=int(c['cong_no_xac_nhan_vnd'])>0)
    # Reference amounts and dates are for local matching only.
    route='partial' if missing or pending or not SECTORS.get(c['ma_nganh']) else 'known'
    link='account' if engine.LINKS.get(i) else 'unknown'
    return dict(route=route,link=link,public=public,category=category,sector=name,reference={
        'bill':total or None,'due':due or None,'cash':int(c['tien_kha_dung_vnd'])})

def is_new(p):
    return bool(p and p.get('route')=='new')

def opening(p):
    if is_new(p):return 'Mình bắt đầu từ công việc của anh/chị nhé. Hiện mình đang bán hàng hay làm dịch vụ gì ạ?'
    if not p or not p['category']:return ''
    industry=p['public']['industry'].lower()
    if p['route']=='known':
        return f'Với hoạt động {industry}, gần đây có khoản thu hoặc khoản chi nào thay đổi khiến mình cần xoay vốn không ạ?'
    if p['category']=='Dịch vụ':
        return 'Hồ sơ ghi nhận mình làm dịch vụ cho doanh nghiệp. Đợt này anh/chị cần ứng trước chi phí cho việc gì ạ?'
    return f'Với hoạt động {industry}, đợt này mình cần thanh toán khoản gì trước ạ?'

def oral(z):
    return bool(re.search(r'\b(?:(?:bang|qua) (?:loi(?: noi)?|mom|mieng)|(?:xac nhan|hua|noi|hen|thoa thuan) (?:mom|mieng|bang loi)|chi (?:noi|hua) (?:voi nhau|thoi))\b',z)
                and not re.search(r'\bkhong (?:phai |chi )?(?:bang|qua) (?:loi|mom|mieng)',z))

def coffee(f):
    return f.get('specialty')=='Quán cà phê' and f.get('activity')=='Ăn uống' and f.get('fundingActivity')!='Dịch vụ'

def project(z, f, vals, asked):
    if oral(z):
        vals['source']=ORAL
        if asked=='serviceProof' or 'nghiem thu' in z:vals['proof']=ORAL
    if vals.get('specialty')=='Quán cà phê' and re.search(
            r'\b(?:mo|khai truong|khoi nghiep|bat dau kinh doanh) (?:them |mot |cai |moi )*(?:quan |tiem )?'+COFFEE+r'\b', z):
        vals.update(purpose=STARTUP,fundingActivity='Ăn uống')
    if not (coffee(f) or coffee(f|vals)):return
    if f.get('purpose')==STARTUP and asked=='repayment' and re.search(r'\b(?:nguon|thu|tien|luong)\b',z):
        vals.pop('purpose',None)
    if STARTUP in (f.get('purpose'), vals.get('purpose')):
        capital=bool(re.search(r'\b(?:sua (?:quan|sang|chua)|may pha|thiet bi|ban ghe|xay dung|setup|dau tu|trang tri|thi cong)\b',z))
        working=bool(re.search(r'\b(?:nguyen lieu|nhap hang|tien hang|van hanh|luu dong|tra luong|tien luong)\b',z))
        if (asked=='costType' or (asked=='bill' and 'costType' not in f)) and re.search(r'\bca hai\b',z) and not re.search(r'ca hai (?:nghe|nganh|mang|hoat dong|cong viec)',z):
            capital=working=True
        if capital or working:
            vals['costType']='Cả đầu tư và vận hành' if capital and working else 'Thiết bị hoặc sửa quán' if capital else 'Nhập hàng hoặc vận hành'
            vals['purpose']=STARTUP
    if re.search(r'\b(?:khach tra ngay|thu ngay|thu tien ngay|tra tai quan|tra luon)\b',z):
        vals['collectionMethod']='Thu ngay'
    if asked=='repayment' or (f.get('purpose')==STARTUP and re.search(r'\b(?:thu tu dich vu cu|tien tu cong viec cu|thu nhap tu nghe cu)\b',z)) or re.search(r'\b(?:tra no|tra vay|nguon tra|tra ngan hang|tra bang|dung tien|lay tien)\b',z):
        if re.search(r'\b(?:dich vu|nghe cu|cong viec cu|hoat dong cu|mang cu)\b',z):
            vals['repayment']='Thu từ hoạt động hiện có'
        elif re.search(r'\b(?:tu quan|doanh thu (?:cua )?quan|ban ca phe|ban cafe|tien ban|lai cua quan|quan moi|ban hang)\b',z):
            vals['repayment']='Tiền bán hàng dự kiến của quán'
        elif re.search(r'\b(?:tien luong|tu luong|luong cua)\b',z):
            vals['repayment']='Thu nhập từ lương'
        elif re.search(r'\b(?:tiet kiem|tien de danh|tich luy)\b',z):
            vals['repayment']='Tiền tích lũy'
        elif re.search(r'\b(?:chua co|chua biet|chua ro|chua tinh)\b',z):
            vals['repayment']='Chưa xác định nguồn trả'
        if 'repayment' in vals:
            vals.pop('activity',None)
            vals.pop('specialty',None)
            if f.get('purpose')==STARTUP:
                vals.pop('purpose',None)
    if f.get('relationship') in RESOLVED or asked=='sectorCheck' or (f.get('purpose')==STARTUP and 'dich vu cu' in z):
        if vals.get('activity')=='Dịch vụ' and not re.search(r'(?:noi nham|nham nganh|chuyen sang dich vu|bo quan)',z):
            vals.pop('activity',None)
            vals.pop('specialty',None)

def sector_reply(z):
    # Unambiguous answers to the *activity* question only. Never guess from "yes".
    s=' '.join(re.findall('[a-z0-9]+',z))
    if re.search(r'\b(?:chua quyet|chua biet|chua chot|dang can nhac|phan van|hay la|chua ro|co nen|neu|gia su)\b',s):
        return ''
    stop=re.search(r'\b(?:khong (?:con )?(?:lam|giu|kinh doanh|duy tri|tiep tuc) (?:ben |mang |nghe |cong viec |nganh |dich vu |hoat dong )?(?:cu|dich vu) nua|(?:nghi|bo|dung|dong|ngung) (?:han |luon )?(?:ben |mang |nghe |cong viec |nganh |dich vu |hoat dong )?(?:cu|dich vu)|khong (?:lam )?song song)\b',s)
    keep=re.search(r'\b(?:van (?:lam|giu|kinh doanh|duy tri|chay|tiep tuc)|khong (?:bo|nghi|dung|dong|ngung) (?:han )?(?:nghe |viec |ben |mang |hoat dong )?cu|song song|ca hai|lam them|mo them|ban them|kinh doanh them|kiem them|giu ca|giu lai (?:nghe |ben |viec )?cu)\b',s)
    exclusive=re.search(r'\b(?:(?:mo|lam|chuyen|doi|ban|kinh doanh|sang) han(?: sang)?|chuyen (?:luon |sang |nganh)|chi (?:con |lam |mo |kinh doanh |tap trung (?:vao )?)?(?:quan|ben moi|nghe moi|cai moi) (?:nua |moi )?thoi)\b',s)
    if re.search(r'\b(?:khong|chua|khong phai|dau co|chua muon|khong muon) (?:mo|lam|chuyen|doi|ban|kinh doanh|sang) (?:han|sang|nganh)\b',s):
        exclusive=None
    if re.search(r'\b(?:khong|chua|khong phai|khong muon) (?:lam |mo |ban |kinh doanh )?(?:song song|ca hai|them)\b',s):
        keep=None
    if re.search(r'\b(?:khong|chua) (?:bo|nghi|dung|dong|ngung)\b',s):stop=None
    if keep and (exclusive or stop):return ''
    if stop or exclusive:return CHANGED
    if keep or re.fullmatch(r'(?:(?:chi|minh|toi|em|anh) )?(?:them|bo sung|phu|lam them thoi)(?: a)?',s):return ADDED
    return ''

def clarify(z,f,vals,p,asked):
    """Extract bounded labels only. An explanation remains self-reported."""
    if not p:return
    if is_new(p):
        age=re.search(r'\b(?:kinh doanh|lam nghe|mo (?:quan|cua hang|tiem)|ban hang|hoat dong|thanh lap|mo duoc|da lam|moi mo|duoc|gan day)\b[^,.;?!\d]{0,25}?\b(\d{1,2})\s*(thang|nam)\b',z)
        if age and 0<int(age[1])<=99 and not re.search(r'(?:tra|cho|no|thu|vay) (?:sau |trong )?\d+ (?:thang|nam)',z):
            vals['tradingAge']=str(int(age[1]))+(' tháng' if age[2]=='thang' else ' năm')
        if re.search(r'khach tra ngay|thu ngay|thu tien ngay|tra khi nhan|thu khi giao|tra luon',z):
            vals['collectionMethod']='Thu ngay'
        elif re.search(r'ban chiu|khach tra (?:cham|sau)|doi soat cuoi|thanh toan sau|thu theo ky',z):
            vals['collectionMethod']='Thu sau hoặc theo kỳ'
    matches=[(m.start(),label,category) for pattern,label,category in DETAILS
             for m in re.finditer(r'\b(?:'+pattern+r')\b',z)
             if not re.search(r'(?:khong|khong phai|khong con|khong he)\s*$',z[:m.start()])]
    if re.search(r'\b(?:khong|chua) (?:dinh |muon |can )?(?:mo|ban|lam) (?:quan |tiem )?'+COFFEE+r'\b',z):
        matches=[m for m in matches if m[1]!='Quán cà phê']
        vals.pop('activity',None)
    if not matches and re.search(r'\bkhong (?:he )?(?:ban|lam|mo) ',z):
        vals.pop('activity',None)
    if matches:
        _,vals['specialty'],vals['activity']=max(matches)
    if re.search(r'\b(?:tra (?:tien )?(?:luong|cong)|ung (?:tien )?(?:luong|cong)|luong (?:cho )?(?:tho|nhan vien|cong nhan))\b',z):
        vals.setdefault('purpose','Vận hành')
        vals['expenseDetail']='Tiền lương'
    if re.search(r'\b(?:mua|nhap) (?:them )?(?:hoa chat|dung cu ve sinh)\b',z):
        vals.setdefault('purpose','Tiền hàng')
        vals['expenseDetail']='Vật tư vệ sinh'
    project(z,f,vals,asked)
    if re.search(r'\b(?:nha thau phu|thau phu)\b',z):
        vals['payee']='Thầu phụ'
        if re.search(r'(?:tra|thanh toan) (?:tien )?(?:cho )?(?:nha )?thau phu',z):vals.setdefault('purpose','Chi phí thầu phụ')
    if not oral(z) and re.search(r'\bnghiem thu\b',z):
        if re.search(r'(?:chua|khong) (?:co |ky )?(?:bien ban )?nghiem thu',z):
            vals['proof']='Chưa có biên bản nghiệm thu'
        elif re.search(r'(?:da co|co|da ky|da nhan) (?:bien ban |phieu )?nghiem thu',z):
            vals['proof']='Có biên bản nghiệm thu, chưa đối chiếu'
    term=re.search(r'\b(?:sau|cho|doi|cham|tra sau|cong no|sau khi nghiem thu)\s*(\d{1,3})\s*ngay\b|\b(\d{1,3})\s*ngay\s*(?:sau|moi (?:nhan|thu|duoc tra))',z)
    if term and re.search(r'khach|ben mua|thu tien|nhan tien|nghiem thu|duoc tra|doi tac|thanh toan|tra sau',z):
        days=int(term[1] or term[2])
        if 0<days<=365:vals['terms']=str(days)+' ngày'+(' sau nghiệm thu' if 'nghiem thu' in z else ' chờ thu')
    if asked=='serviceProof' and 'proof' not in vals:
        if re.fullmatch(r'(?:da |vang )?(?:chua|chua co|chua ky|chua xong|chua dau|khong co|khong)(?: a| nhe| dau)?[.! ]*',z):
            vals['proof']='Chưa có xác nhận nghiệm thu'
        elif re.fullmatch(r'(?:da |vang )?(?:co|co roi|da co|ky roi|ky xong|da ky|roi)(?: a| nhe)?[.! ]*',z):
            vals['proof']='Có xác nhận nghiệm thu, chưa đối chiếu'
    if asked=='payday' and re.search(r'\b(?:chua|chua hen|khong biet|khong ro|chua ro|chua chot|chua biet)\b',z) and not re.search(r'\d+[/.-]\d+',z):
        vals['collectionStatus']='Chưa chốt ngày thu'
    if not coffee(f|vals) and f.get('relationship')==ADDED and (asked=='purpose' or re.search('von cho|tien cho|vay cho|danh cho',z)):
        branch=vals.get('activity')
        if re.search('quan bun|ban bun|quan pho|quan an|mang an uong',z):branch='Ăn uống'
        if re.search('mang dich vu|cho dich vu|viec dich vu|ve sinh cong nghiep',z):branch='Dịch vụ'
        if branch in (p['category'],f.get('activity')) and branch:
            vals['fundingActivity']=branch
            if branch!=f.get('activity'):
                vals.pop('activity',None)
                vals.pop('specialty',None)
    old=f.get('activity')
    if vals.get('activity') and vals['activity']!=old and 'specialty' in f and 'specialty' not in vals:
        vals['specialty']='Chưa rõ'
    sector=p['category']
    if not sector:return
    changed=vals.get('activity',old)
    was_different=bool(old and old!=sector)
    if not (was_different or changed and changed!=sector):return
    correction=re.search(r'\b(?:nham nganh|noi nham|ghi nham|go nham|nhan nham|nhap nham|khong (?:he )?ban (?:bun|pho|com))\b',z)
    switch=re.search(r'\b(?:da chuyen|chuyen han|chuyen (?:han |doi )?(?:nganh|sang)|doi nganh|bo nghe cu|nghi han|ngung (?:lam|kinh doanh))\b',z)
    extra=re.search(r'\b(?:lam them|ban them|mo them|kinh doanh them|mo rong|van giu|van tiep tuc|lam ca hai|nghe phu|mang phu|mang moi|hoat dong (?:phu|bo sung)|song song|ca hai|van lam|van duy tri|van kinh doanh|bo sung them|chi la lam them)\b',z)
    if asked=='sectorCheck' and re.fullmatch(r'(?:chi |minh |toi |em )?(?:them|bo sung|phu|lam song song|lam them thoi|ca hai)(?: a)?[.! ]*',z):
        extra=True
    # A later answer about equipment AND supplies cannot change the declared activity.
    direct=sector_reply(z) if asked=='sectorCheck' or was_different and f.get('relationship') not in RESOLVED else ''
    if asked!='sectorCheck' and 'ca hai' in z and not re.search(r'ca hai (?:nghe|nganh|mang|hoat dong|cong viec)',z):
        if direct==ADDED:direct=''
        extra=False
    if correction and (asked=='sectorCheck' or was_different):
        vals.update(activity=sector,relationship=CORRECTED)
        if coffee(f):
            vals.update(fundingActivity=sector,purpose='Chưa rõ',costType='Chưa rõ')
        if not matches or max(matches)[2]!=sector:vals['specialty']='Chưa rõ'
    elif direct:
        vals['relationship']=direct
    elif re.search(r'\b(?:chua quyet|chua biet|chua chot|dang can nhac|phan van|hay la|chua ro|co nen|khong muon chuyen|chua muon chuyen|khong (?:lam )?song song|khong (?:mo|lam|ban) them|(?:khong|chua) (?:muon )?(?:nghi|bo|dong|ngung)|chua (?:mo|lam|ban) them)\b',z):
        pass
    elif switch and not re.search('chua chuyen|khong chuyen|khong doi nganh',z):
        vals['relationship']=CHANGED
    elif extra and not (asked=='costType' and 'ca hai' in z) and not re.search(r'khong (?:phai )?(?:la )?(?:lam |kinh doanh )?them',z):
        vals['relationship']=ADDED
    elif was_different and changed!=old:
        vals['relationship']='Chưa rõ'
    if was_different and changed==sector and (vals.get('relationship') in {ADDED,CHANGED} or asked=='sectorCheck' and not correction and not matches):
        vals.pop('activity',None)
        vals.pop('specialty',None)

def mismatch(p,f):
    return bool(p and p['category'] and f.get('activity') and f['activity']!=p['category'])

def unresolved(p,f):
    return mismatch(p,f) and f.get('relationship') not in {ADDED,CHANGED}

def checks(p,f):
    """Only qualitative results before review. No raw reference amounts or dates."""
    if not p:return []
    if is_new(p):
        return [dict(field=k,label=label,status='declared',detail=detail)
                for k,label,detail in [('activity','Hoạt động',f.get('specialty') or f.get('activity')),
                    ('tradingAge','Thời gian kinh doanh',f.get('tradingAge')),
                    ('collectionMethod','Cách thu tiền',f.get('collectionMethod')),
                    ('terms','Kỳ thu',f.get('terms')),('proof','Căn cứ nghiệm thu',f.get('proof'))] if detail]
    rows=[]
    def add(field,label,status,detail):
        rows.append(dict(field=field,label=label,status=status,detail=detail))
    if f.get('activity') and p['category']:
        if mismatch(p,f):
            why=f['activity']+' so với '+p['sector']+'. '
            if unresolved(p,f):add('activity','Ngành nghề','conflict',why+'Cần làm rõ hoạt động cần vốn.')
            else:add('activity','Ngành nghề','declared',why+f['relationship']+' theo lời khách. Cần đối chiếu.')
        else:add('activity','Ngành nghề','match','Cùng nhóm với ngành trong hồ sơ. Chưa xác minh hoạt động cụ thể.')
    for k in ('fundingActivity','specialty','terms','proof','payee','collectionStatus'):
        if k in f and f[k]!='Chưa rõ':add(k,EXTRA_FIELDS[k],'declared',f[k])
    ref=p['reference']
    for k,label in [('due','Ngày cần tiền'),('bill','Khoản phải trả'),('cash','Tiền có sẵn')]:
        if k not in f:continue
        if ref[k] is None or (k=='bill' and f.get('due')!=ref['due']):
            add(k,label,'unknown','Cần xác nhận cùng ngày và cùng khoản chi trước khi so sánh.')
            continue
        note={'due':'So với ngày chi trọng yếu.','bill':'So với tổng phải trả ngày chi trọng yếu.','cash':'So với số dư khả dụng đầu kỳ. Cần kiểm tra phần thực sự có thể dùng.'}[k]
        status='match' if ref[k]==f[k] else 'conflict'
        if status=='conflict' and k!='due' and f[k]>0 and f[k]%1_000_000==0 and abs(ref[k]-f[k])<=500_000:
            status='near'
        add(k,label,status,note)
    if 'incoming' in f or 'source' in f or 'payday' in f:
        add('source','Nguồn trả','unknown','Cần kiểm tra chứng từ và ngày thu của đúng khoản này.')
    return rows

def for_model(p,f):
    info={**p['public'],'intakeMode':p['route'],'comparison':{x['field']:x['status'] for x in checks(p,f)}}
    info['reported']={k:f[k] for k in ('activity','specialty','relationship','payee','proof','fundingActivity','collectionStatus','costType','repayment') if k in f}
    if 'tradingAge' in f:info['reported']['tradingAge']='Đã khai thời gian kinh doanh'
    if 'collectionMethod' in f:info['reported']['collectionMethod']=f['collectionMethod']
    if 'terms' in f:info['reported']['terms']='Đã nêu khoảng chờ, chưa thay thế ngày thu'
    return info

def brief(p,f,case=None):
    if is_new(p):
        known=f.get('specialty') or f.get('activity')
        return ('Mình chỉ biết những gì anh/chị đã chia sẻ trong cuộc trò chuyện này.'+
                (' Anh/chị có nhắc đến '+known.lower()+'.' if known else ''))
    a=p['public']
    alias=engine.ALIASES.get(case)
    line=(f"Hồ sơ {case} dùng tên minh họa {alias}. " if alias else '')+f"{a['kind']} · {p['sector']} · {a['months']} tháng hoạt động · {a['staff']} nhân sự."
    if a['missing']:line+=' Hồ sơ còn thiếu '+', '.join(a['missing'])+'.'
    if coffee(f) and f.get('purpose')==STARTUP:line+=' Mình đang trao đổi về dự định mở quán cà phê.'
    elif f.get('specialty') and f['specialty']!='Chưa rõ':line+=' Hoạt động tự khai là '+f['specialty'].lower()+'.'
    if mismatch(p,f):line+=' Ngành khách khai khác hồ sơ. Cần đối chiếu trước khi sử dụng.'
    return line

def about_profile(z):
    return bool(re.search(r'\b(?:(?:toi|minh|em|chi|anh) la ai|(?:ten|ma) (?:cong ty|doanh nghiep|ho kinh doanh|ho so)|(?:cong ty|ho kinh doanh|ho so) (?:cua )?(?:toi |minh |em )?(?:la |ten )?(?:gi|nao)|doanh nghiep (?:cua )?(?:toi|minh|em) (?:la |ten )?(?:gi|nao)|nganh (?:gi|nghe gi|da dang ky|trong ho so|nao)|lam nghe gi|kinh doanh (?:gi|linh vuc nao)|doanh nghiep (?:gi|nao)|thong tin (?:co ban|doanh nghiep)|quy mo (?:ho|doanh nghiep)|ban biet gi ve (?:toi|ho|doanh nghiep)|hoat dong bao lau|bao nhieu nhan su)\b',z))
