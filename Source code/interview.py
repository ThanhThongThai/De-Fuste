"""Collect self-reports separately from the consent-scoped reference profile."""
import re, copy
from datetime import date
from decimal import Decimal
from fastapi import HTTPException
import agent,store,interview_ai as ai_turn
import business_context as bc
from engine import money,vn

THIN='SME1339'
MAX=40  # Storage ceiling for one sandbox interview, independent of completeness.
LABELS=dict(need='Muốn vay',due='Ngày cần tiền',bill='Phải thanh toán',cash='Tiền sẵn có',
    incoming='Khoản thu dự kiến',payday='Ngày dự kiến thu',revenue='Doanh thu tháng',
    qty='Số đơn mỗi ngày',price='Đơn giá',days='Ngày làm mỗi tháng',daily='Tiền hàng mỗi ngày',
    goods='Tiền hàng mỗi tháng',rent='Mặt bằng',wages='Nhân viên',other='Chi khác mỗi tháng',
    home='Gia đình mỗi tháng',debt='Trả nợ mỗi tháng',purpose='Mục đích',activity='Hoạt động',source='Căn cứ khoản thu')
DATES={'due','payday'}
COUNT={'qty','days'}
COST=('goods','rent','wages','other','home','debt')
FIELDS=[k for k in LABELS if k not in ('purpose','activity','source')]
OPENING='Anh/chị đang cần xoay vốn cho việc gì? Mình có thể bắt đầu từ khoản phải chi nếu chưa rõ cần vay bao nhiêu.'
ASK=dict(costType='Chi phí mở quán chủ yếu để sửa quán, mua thiết bị hay để nhập hàng và vận hành ạ?',
 repayment='Anh/chị dự tính lấy tiền từ nguồn nào để trả nợ khi quán mới mở?',
 collectionMethod='Bên mình thường thu tiền ngay hay để khách trả sau ạ?',
 sectorCheck='Hoạt động anh/chị vừa chia sẻ là công việc làm thêm hay mình đã chuyển ngành?',
 serviceProof='Bên thuê dịch vụ đã xác nhận nghiệm thu để hẹn ngày thanh toán chưa ạ?',
 need='Anh/chị dự tính cần vay khoảng bao nhiêu tiền?',
 purpose='Khoản tiền này dùng để trả tiền hàng, chi phí hoạt động hay đầu tư thiết bị?',
 due='Anh/chị cần có tiền vào ngày nào? Có thể ghi ngày/tháng.',
 cash='Hiện anh/chị có sẵn bao nhiêu tiền có thể dùng ngay cho khoản này?',
 bill='Số tiền thực sự phải trả cho đợt này là bao nhiêu, trước khi trừ tiền sẵn có?',
 incoming='Anh/chị dự kiến thu được khoản nào để hoàn trả, bao nhiêu và vào ngày nào?',
 payday='Khoản tiền đó dự kiến về ngày nào? Anh/chị có thể ghi ngày/tháng.',
 source='Khoản thu này có hóa đơn, hợp đồng hoặc phiếu đối soát ghi ngày thanh toán không?',
 activity='Anh/chị đang kinh doanh gì? Một ngày thường bán được bao nhiêu đơn và giá mỗi đơn khoảng bao nhiêu?',
 revenue='Một tháng thường bán được bao nhiêu tiền, trước khi trừ chi phí?',
 days='Mỗi tháng mình thường hoạt động bao nhiêu ngày?',
 price='Trung bình một đơn hoặc một chuyến thu được bao nhiêu?',
 goods='Tiền nguyên liệu, hàng nhập hoặc nhiên liệu mỗi tháng khoảng bao nhiêu?',
 overhead='Mỗi tháng anh/chị chi bao nhiêu cho mặt bằng, nhân viên và các khoản vận hành khác?',
 debt='Mỗi tháng anh/chị đang trả bao nhiêu tiền nợ? Nếu không có, có thể nói “không vay”.',
 home='Mỗi tháng anh/chị rút khoảng bao nhiêu tiền cho gia đình?',
 revenueCheck='Tổng theo số đơn khác doanh thu tháng vừa nêu. Anh/chị có muốn sửa số đơn, giá bán hoặc doanh thu không?',
 difference='Phần chênh giữa số muốn vay và số còn thiếu cho đợt chi này là do khoản nào khác ạ?',
 timing='Tiền dự kiến về sau hạn chi. Bên bán đã đồng ý cho trả chậm hay mình có tiền dự phòng khác không?',
 unclear='Anh/chị có thể nói lại kèm đơn vị và thời điểm không? Ví dụ “trả nợ 5 triệu mỗi tháng”.')
CUE={'need':r'muon vay|can vay|xin vay|vay them|can khoang|muon muon|can tien|vay|can',
 'bill':r'tien hang phai tra|phai tra|can thanh toan|phai thanh toan|tien nhap dot|thanh toan|tra nha cung cap|tra tien hang|don hang tri gia',
 'cash':r'co san|san co|hien co|dang co|tien mat|von tu co|con san|tu co|co the gop|co the bo ra|tu bo|trong tay|con du',
 'incoming':r'(?:ben (?:nha may|thue|mua)|nha may|khach|doi tac|ho) (?:hen |se |du kien |hua )?(?:tra|thanh toan|chuyen)|khach(?: hang| quen| se| cua toi| cua em| con)?(?: se)? (?:tra|chuyen|thanh toan|gui|no)|du kien thu|thu ve|se thu|thu duoc|khoan thu|tien ve|ben mua tra|phai thu|duoc tra',
 'debt':r'no vay|tra no|tra gop|goc va lai|tra ngan hang|khoan vay cu|lai vay|vay cu|tra lai',
 'revenue':r'doanh thu|doanh so|moi thang ban|thang thu|ban duoc|thang kiem',
 'price':r'moi (?:suat|phan|don|chuyen|hop|khach|cai|bat|to|ly|dia)|mot (?:suat|don|chuyen|phan|bat|to|ly|dia)|don gia|gia ban|gia',
 'goods':r'nguyen lieu|thuc pham|tien hang|tien nhap|nhap hang|tien xang|nhien lieu|gia von|xang dau|vat tu',
 'rent':r'mat bang|thue nha|tien thue|thue quan','wages':r'nhan vien|tien cong|luong|nhan cong',
 'other':r'dien nuoc|chi khac|khac|chi phi khac|chi phi van hanh|van hanh','home':r'gia dinh|sinh hoat|ve nha|ca nhan|chi tieu nha'}
PATTERNS={k:re.compile(r'\b(?:'+p+r')\b') for k,p in CUE.items()}
# The model can point only to locally parsed, typed tokens. No verbatim message, identifiers or amounts.
VOCAB=set('''toi anh chi em nha minh quan com ban hang nhap tra phai tien can muon vay no du dinh kien khach thu ve hien con co san cho von tu bao nhieu thang ngay moi mot tung tuan nam don suat phan gia chuyen gia dinh thuc pham nguyen lieu chi phi khac van hanh doanh so dien nuoc nhan vien luong mat bang thue hop dong hoa soat ngan hang gop lai cu chua khong khoang tam se duoc tra cham sau truoc han lai goc trung binh dung sua thanh toan cung cap ben mua dot nay ban cho thiet bi sua chua du phong con lai moi co the duong cong viec dich vu gia cong dau tu kien dang tu bo tim nha cung cap noi nham thieu thuong phai dat them don hang thang gui chuyen mat quy cach thuc bu ngay cuoi vao dau ra kinh doanh bao gom tren ngay xe xang gia von gian chuyen tien da chot chinh xac bo sung ngay neu thu nhap kho tro von ve den sau khi dot chi tieu von gia tri nha cung cap tra no tien vay hien tai nha cuoi thang du kien duoc thanh toan lich tra ban le'''.split())
VOCAB.update(agent.norm('''xin chào giúp tư vấn muốn hỏi thế nào sao cần làm gì giấy tờ xác nhận biết nhớ chưa rõ không chắc lắm quên sửa lại giảm tăng khoảng một chút gấp tuần nữa tới mai muộn sớm trễ hạn khất chịu đồng ý hẹn lấy cuối tuần đầu tháng quán bún bò phở bánh mì cà phê rau thịt cá tạp hóa ăn uống hoa tươi quần áo tết mùa vụ shop bán online sổ sách ghi chép nhập đồ ăn lô nguyên vật liệu hàng hóa gom trả trước tiền cọc một lần theo đối tác thu nợ công nợ hóa đơn biên nhận hợp đồng phiếu đối soát chưa chốt ngày thiếu chứng từ số lượng giá vốn doanh thu chỉ có không giữ còn lại cách tính khoản nào mỗi ngày mở cửa nghỉ dự phòng khách quen vận tải xe tải vệ sinh dịch vụ chạy xe công trình chuyển sau khoảng hàng nhập một đợt nhà cung cấp gối đầu vốn xoay vòng''').split())
VOCAB.update(agent.norm('''kinh doanh thêm chuyển hẳn ngành sang làm song song nghề phụ nhầm vẫn duy trì mảng bổ sung cũ chính vệ sinh công nghiệp nhà máy thầu phụ nghiệm thu biên bản thiết bị bảo trì chế tạo cơ khí công ty hợp đồng cung ứng dịch vụ dọn dẹp đối soát hàng hóa vận chuyển xác nhận kỳ hạn sau mới được nhận giấy tờ''').split())
VOCAB.update('cafe caphe coffee caffe mom mieng loi hua may pha trang tri'.split())
INSTRUCTIONS=ai_turn.SYSTEM
SCHEMA=ai_turn.schema(FIELDS,ASK)
PAT=re.compile(r'(?<!\w)(?:(?P<date>\d{1,2}[/-]\d{1,2}(?:[/-]\d{4})?)|(?P<n>\d+(?:[.,]\d+)*)\s*(?P<u>trieu(?: dong)?|tr|cu|ty|ti|nghin|ngan|k|dong|d|suat|phan|don|chuyen|hop|ngay|cai|khach|bat|to|ly|dia|phan an))(?!\w)')
SCALE={'ty':10**9,'ti':10**9,'trieu':10**6,'trieu dong':10**6,'tr':10**6,'cu':10**6,'nghin':1000,'ngan':1000,'k':1000,'dong':1,'d':1}
def shown(key,v):
    if v is None:return 'Chưa rõ'
    if key in DATES:return vn(v)
    if key in COUNT or isinstance(v,str):return str(v)
    return money(v)

def tokenize(z):
    tokens=[];words=[];last=0
    for m in PAT.finditer(z):
        if len(tokens)>=14:raise ValueError('Mỗi lượt chỉ nên trao đổi một vài khoản. Vui lòng chia nhỏ câu trả lời.')
        prev=z[last:m.start()]
        if m['date']:
            parts=list(map(int,re.split('[-/]',m['date'])))
            if len(parts)==2:parts.append(2027 if parts[1]<12 else 2026)
            try:d=date(parts[2],parts[1],parts[0])
            except ValueError:raise ValueError('Ngày chưa hợp lệ. Hãy nhập ngày/tháng/năm.') from None
            if not date(2026,12,3)<=d<=date(2027,12,31):raise ValueError('Ngày dự kiến ngoài khoảng của hồ sơ mẫu. Vui lòng ghi rõ năm.')
            value=d.isoformat();kind='date'
        else:
            unit=m['u'];n=m['n']
            if re.fullmatch(r'\d{1,3}([.,]\d{3})+',n) and unit not in ('tr','trieu','ty','ti','cu'):
                n=re.sub('[.,]','',n)
            if n.count('.')+n.count(',')>1 or re.search(r'-\s*$',prev):raise ValueError('Hãy ghi số không âm và đơn vị, ví dụ 2,5 triệu.')
            v=Decimal(n.replace(',','.'))*SCALE.get(unit,1)
            if v!=int(v) or v>100_000_000_000:raise ValueError('Vui lòng kiểm tra lại đơn vị và số tiền.')
            value=int(v)
            kind='money' if unit in SCALE else 'days' if unit=='ngay' else 'qty'
            if kind=='days' and (re.search(r'\b(?:sau|trong|cham|doi|them|tre|cho|hen|no|cach|han)\s*$',prev) or re.match(r'\s*(?:nua|sau|moi|toi|ke tiep)\b',z[m.end():]) and not re.match(r'\s*moi thang',z[m.end():])):
                words.extend(w for w in re.findall('[a-z]+',prev) if w in VOCAB)
                words.extend(['khoang','ngay'])
                last=m.end()
                continue
            if kind=='days' and not 1<=value<=31 or kind=='qty' and not 1<=value<=100000:
                raise ValueError('Vui lòng kiểm tra số ngày hoặc số đơn.')
        words.extend(w for w in re.findall('[a-z]+',prev) if w in VOCAB)
        words.append('V'+str(len(tokens)))
        tokens.append(dict(kind=kind,value=value,prefix=prev,suffix=z[m.end():m.end()+22],unit=m['u']))
        last=m.end()
    words.extend(w for w in re.findall('[a-z]+',z[last:]) if w in VOCAB)
    return tokens,' '.join(words)

def validate(obj,payload):
    if obj.get('focus') not in ASK or not isinstance(obj.get('items'),list):raise ValueError('schema')
    mapping={}
    for row in obj['items']:
        ix,k=row['index'],row['key']
        if type(ix)!=int or ix in mapping or not 0<=ix<len(payload['types']) or k not in FIELDS:raise ValueError('mapping')
        typ=payload['types'][ix]
        if typ==('date' if k in DATES else k if k in COUNT else 'money'):mapping[ix]=k
    return dict(mapping=mapping,focus=obj['focus'])

def local_field(t,last,asked):
    left,right=t['prefix'],t['suffix']
    if t['kind']=='date':
        if re.search(r'khach|thu|ben mua|tien ve',left):return 'payday'
        if re.search(r'phai tra|thanh toan|can|nhap',left):return 'due'
        if last=='incoming' or not last and asked in ['payday','incoming','source']:return 'payday'
        if last in ['need','bill'] or asked=='due':return 'due'
        return None
    if t['kind']!='money':return t['kind']
    hits=[(m.end(),len(m[0]),k) for k,p in PATTERNS.items() for m in p.finditer(left)]
    key=max(hits)[2] if hits else None
    if re.search(r'khoan vay (?:moi thang|hang thang|thang nao cung)|(?:moi|hang) thang tra(?: no)?\s*$',left):return 'debt'
    if key=='goods' and (re.search(r'(moi|mot|hang) ngay|ngay het',left) or re.match(r'\s*(/ ?ngay|mot ngay|moi ngay)',right)):return 'daily'
    if key=='goods' and re.search(r'dot nay|tien hang phai tra|phai tra|can thanh toan|phai thanh toan|lo hang|nhap (?:nguyen lieu|hang) het',left) and 'thang' not in left:return 'bill'
    if key=='goods' and 'vay' in left:return 'need'
    if key=='goods' and asked=='bill' and not re.search('thang|hang ngay',left):return 'bill'
    if key=='need' and re.search(r'can (?:tra|chi|nhap|mua)',left) and 'vay' not in left:return 'bill'
    if key:return key
    if (asked=='payday' or last=='payday') and re.search(r'hen tra|nhan|thanh toan|tien ve|thu tien|chuyen|ho tra|khoang',left):return 'incoming'
    if last=='qty' or re.match(r'\s*(/|mot |moi )(suat|phan|don|chuyen)',right):return 'price'
    if not last and asked in FIELDS and asked not in DATES|COUNT:return asked
    return None

def categories(z):
    out={}
    for p,v in [(r'nhap hang|(?:nhap|mua) (?:nguyen lieu|nguyen vat lieu|lo hang|hang hoa)|nhap them|tra tien hang|tra nha cung cap|mua vat tu|thanh toan tien hang','Tiền hàng'),(r'tra luong|von luu dong|van hanh','Vận hành'),(r'sua sang|sua quan|mua xe|mua may|mua thiet bi','Đầu tư')]:
        if re.search(p,z):
            out['purpose']='Nhiều mục đích' if 'purpose' in out else v
    for p,v in [(r'quan com|quan an|ca phe|ban com|tra sua|suat|nha hang|ban do an|an uong|quan bun|(?:ban|quan) (?:bun|pho|banh mi)|bun bo','Ăn uống'),(r'co khi|che tao','Cơ khí'),(r'phan phoi','Phân phối'),(r'van tai|xe tai|cho hang|chay xe|chuyen xe','Vận tải'),(r'tap hoa|ban le|cua hang|ban hoa(?! don)|ban quan ao|shop quan ao','Bán lẻ'),(r'dich vu|ve sinh|gia cong|bao tri|b2b|thi cong','Dịch vụ')]:
        if re.search(p,z):out['activity']=v;break
    if re.search(r'(?:chua|khong) (?:co|giu) (?:hoa don|hop dong|phieu doi soat|giay to|chung tu)|noi mieng|goi dien|khach quen|chua chot ngay',z):out['source']='Chưa có chứng từ xác định'
    elif re.search('hoa don|hop dong|doi soat',z) and not re.search(r'can (?:co )?|bat buoc|phai co|chua biet|\?',z):
        out['source']='Hóa đơn' if 'hoa don' in z else 'Phiếu đối soát' if 'doi soat' in z else 'Hợp đồng'
    for k,p in [('debt',r'khong (?:co )?(?:khoan )?(?:vay|no)|het no'),('rent','khong (?:phai )?thue'),('home','khong rut'),('wages','khong (?:co |thue )?nhan vien'),('other','khong (?:co )?chi (?:phi )?khac')]:
        if re.search(p,z):out[k]=0
    return out

def derive(f):
    calc={}
    def add(k,title,v,why):
        calc[k]=dict(title=title,value=v,why=why)
    if all(x in f for x in ['qty','price','days']):
        v=f['qty']*f['price']*f['days']
        add('sales','Doanh thu theo sản lượng',v,f"{f['qty']} đơn × {money(f['price'])} × {f['days']} ngày")
        if 'revenue' in f and abs(v-f['revenue'])>f['revenue']*.1:
            add('variance','Lệch giữa hai cách khai',abs(v-f['revenue']),'Chênh trên 10% so với doanh thu khai theo tháng. Cần kiểm tra cùng kỳ và phạm vi.')
    revenue=f.get('revenue',calc.get('sales',{}).get('value'))
    costs={k:f[k] for k in COST if k in f}
    if 'daily' in f and 'days' in f and 'goods' not in costs:
        costs['goods']=f['daily']*f['days']
        add('stock','Giá vốn theo ngày',costs['goods'],money(f['daily'])+' × '+str(f['days'])+' ngày')
    if revenue is not None and costs:
        add('balance','Còn lại sau chi đã khai',revenue-sum(costs.values()),
            money(revenue)+' trừ '+', '.join(LABELS[k].lower()+' '+money(v) for k,v in costs.items())+'. Chưa tính khoản còn thiếu.')
    if 'bill' in f and 'cash' in f:
        add('gap','Thiếu riêng cho khoản chi',max(0,f['bill']-f['cash']),money(f['bill'])+' trừ '+money(f['cash'])+' sẵn có. Chưa tính các khoản khác hay đệm.')
    if 'due' in f and 'payday' in f:
        days=(date.fromisoformat(f['payday'])-date.fromisoformat(f['due'])).days
        add('lag','Khoảng cách thu và chi',days,'Ngày dự kiến thu '+vn(f['payday'])+' trừ ngày cần tiền '+vn(f['due'])+'.')
    return calc

def gaps(f):
    d=derive(f)
    priority=[k for k in ('need','purpose','due') if k not in f]
    if 'variance' in d:priority+=['revenueCheck']
    priority+=[k for k in ('bill','cash','incoming','payday') if k not in f]
    if not f.get('source') or 'Chưa' in f['source']:priority+=['source']
    if d.get('lag',{}).get('value',0)>0:priority+=['timing']
    if 'gap' in d and 'need' in f and f['need']!=d['gap']['value']:priority+=['difference']
    if 'activity' not in f and 'qty' not in f and 'revenue' not in f:priority+=['activity']
    if 'qty' in f and 'price' not in f:priority+=['price']
    if ('qty' in f or 'daily' in f) and 'days' not in f:priority+=['days']
    if 'revenue' not in f and 'sales' not in d:priority+=['revenue']
    if 'goods' not in f and 'daily' not in f:priority+=['goods']
    if not any(k in f for k in ('rent','wages','other')):priority+=['overhead']
    return priority+[k for k in ('debt','home') if k not in f]

def insights(f,d):
    a=[]
    def add(title,body):a.append(dict(title=title,body=body))
    if f.get('purpose') in ('Nhiều mục đích','Đầu tư'):
        add('Tách mục đích sử dụng','Xác minh phần vốn lưu động riêng với chi sửa chữa, đầu tư dài hạn.')
    if 'variance' in d:add('Đối chiếu lại doanh thu',d['variance']['why'])
    if 'gap' in d and 'need' in f and d['gap']['value']!=f['need']:
        add('Hỏi rõ số tiền chênh','Khoản muốn vay và phần thiếu cho riêng đợt chi lệch '+money(abs(d['gap']['value']-f['need']))+'. Có khoản chi nào khác chưa tính?')
    if 'lag' in d and d['lag']['value']>0:
        add('Tiền về sau hạn chi',f"Khoảng trống {d['lag']['value']} ngày. Đối chiếu lịch trả và xác nhận của bên mua.")
    if 'balance' in d:
        r=d['balance']['value']
        add('Chi vượt thu' if r<0 else 'Chưa kết luận khả năng trả nợ','Sau các khoản đã khai, còn '+money(r)+'/tháng. Kiểm tra chi phí thiếu, thuế và nghĩa vụ nợ khác.')
    if f.get('purpose')==bc.STARTUP:
        add('Tách chi phí mở quán','Xác định riêng tiền sửa quán, thiết bị và vốn vận hành. Kiểm tra nguồn trả độc lập với doanh thu dự kiến của quán mới.')
    if f.get('source')==bc.ORAL:
        add('Mới xác nhận bằng lời','Khoản thu chưa có chứng từ. Cần kiểm tra bên trả và thời hạn trước khi dùng làm nguồn trả.')
    elif not f.get('source') or 'Chưa' in f['source']:add('Nguồn trả chưa rõ','Cần bên trả, số tiền và ngày đến hạn. Chưa dùng khoản thu tự khai để tăng nguồn trả.')
    else:add('Chưa xác minh nguồn thu',f['source']+' do khách nhắc tới. Cần đối chiếu mã chứng từ, số tiền và ngày thu.')
    return a

def new(profile=None):
    first='activity' if bc.is_new(profile) else 'need'
    return dict(status='active',facts={},events=[],asked=first,counts={first:int(first!='need')},skipped=[],prompt=bc.opening(profile) or OPENING,origin='opening',basis='',started=store.now(),follow=False)

def missing(f,profile):
    keys=[]
    if bc.unresolved(profile,f):keys.append('sectorCheck')
    if bc.is_new(profile) and 'activity' not in f:keys.append('activity')
    if not f.get('purpose') or f['purpose']=='Chưa rõ':keys.append('purpose')
    startup=bc.coffee(f) and f.get('purpose')==bc.STARTUP
    if startup and 'costType' not in f:keys.append('costType')
    keys.extend(k for k in ('bill','due','cash','need') if k not in f)
    if startup and 'repayment' not in f:keys.append('repayment')
    if 'incoming' in f or 'payday' in f or 'terms' in f or not startup and f.get('collectionMethod')!='Thu ngay':
        keys.extend(k for k in ('incoming','payday','source') if k not in f)
    elif f.get('collectionMethod')=='Thu ngay' and not ('revenue' in f or 'sales' in derive(f)):
        keys.append('revenue')
    if 'debt' not in f:keys.append('debt')
    return keys

MISSING={'sectorCheck':'Quan hệ với ngành trong hồ sơ','need':'Số tiền muốn vay',
         'source':'Căn cứ khoản thu','purpose':'Mục đích sử dụng vốn','debt':'Nợ phải trả hằng tháng'}

def contextual_question(key,f,profile):
    if key=='sectorCheck' and profile:
        job='mở quán cà phê' if bc.coffee(f) else 'làm '+f['activity'].lower()
        return ('Hồ sơ ghi nhận mình làm '+profile['public']['industry'].lower()+
                '. Mình '+job+' song song hay sẽ chuyển hẳn sang hoạt động này ạ?')
    if key=='purpose' and profile and profile['category'] and not bc.mismatch(profile,f):
        return ('Hồ sơ hiện ghi nhận ngành '+profile['public']['industry'].lower()+
                '. Khoản vốn lần này dành cho công việc đó hay một dự định mới ạ?')
    if bc.coffee(f):
        return {'purpose':'Mình cần vốn cho khoản nào của quán cà phê ạ?',
                'bill':'Tổng chi phí đợt này của quán là bao nhiêu trước khi trừ phần mình có sẵn ạ?',
                'need':'Với khoản chi của quán, mình dự tính vay bao nhiêu ạ? Nếu chưa rõ, mình có thể nói “chưa biết”.',
                'incoming':'Ngoài tiền sẵn có, mình còn dự kiến nhận khoản tiền nào trước khi thanh toán cho quán không ạ?',
                'source':'Khoản dự kiến thu có giấy tờ đối chiếu hay mới được hẹn bằng lời ạ?',
                'payday':'Khoản tiền mình vừa nhắc dự kiến về ngày nào ạ?'}.get(key,ASK[key])
    return ASK[key]

def candidates(iv,f,profile=None):
    once={'source','timing','revenueCheck','difference','serviceProof'}
    pool=gaps(f)
    if profile and f.get('collectionStatus')=='Chưa chốt ngày thu' and 'payday' in pool:pool.remove('payday')
    if bc.is_new(profile):
        # No bank statements or registered activity are assumed. Ask about the trade, then the actual expense.
        if not any(k in f for k in ('collectionMethod','terms','payday','incoming')):
            pool.append('collectionMethod')
        if f.get('activity')=='Dịch vụ' and 'proof' not in f and ('terms' in f or 'incoming' in f):
            pool.append('serviceProof')
        if f.get('collectionMethod')=='Thu ngay' and not any(k in f for k in ('incoming','payday')):
            pool=[k for k in pool if k not in ('payday','incoming')]
            priority=('activity','purpose','bill','due','cash','revenue','price','days','goods','source')
        else:
            priority=('activity','purpose','bill','due','cash','timing','serviceProof','collectionMethod','incoming','payday','source','need')
        pool=sorted(pool,key=lambda k:priority.index(k) if k in priority else len(priority))
    if profile and profile['category']:
        if 'activity' in pool:pool.remove('activity')
        if bc.unresolved(profile,f) and 'sectorCheck' not in iv['skipped'] and iv['counts'].get('sectorCheck',0)<2:
            return ['sectorCheck']
        if (profile['category']=='Dịch vụ' and not bc.mismatch(profile,f)
                and 'proof' not in f and ('terms' in f or 'incoming' in f or f.get('specialty')=='Vệ sinh công nghiệp')):
            pool.insert(0,'serviceProof')
    if f.get('purpose')=='Chưa rõ':pool.insert(0,'purpose')
    if bc.coffee(f):
        # The opening budget is separate from historical service receivables.
        if f.get('purpose')==bc.STARTUP:
            pool=missing(f,profile)
            if f.get('collectionStatus')=='Chưa chốt ngày thu':pool=[k for k in pool if k!='payday']
        pool=[k for k in pool if k not in ('serviceProof','sectorCheck')]
    remaining=[k for k in pool if k not in iv['skipped'] and not (k=='timing' and 'timing' in f)
               and iv['counts'].get(k,0)<(1 if k in once else 2)]
    if not remaining and profile:
        # Unanswered is different from declined. Give essential items another chance.
        pending=[k for k in missing(f,profile) if k not in iv['skipped']
                 and not (k=='payday' and 'collectionStatus' in f)]
        if pending:return pending[:1]
    if bc.coffee(f):return remaining[:2]
    if bc.is_new(profile):
        if remaining[:1]==['activity']:return ['activity']
        return remaining[:3]
    return remaining

def suggest(iv,sentence,tokens,vals,hints,tags,profile=None):
    f=iv['facts']|vals
    d=derive(f)
    signals=[]
    if 'variance' in d:signals.append('Doanh thu khai lệch cách tính theo đơn')
    if d.get('lag',{}).get('value',0)>0:signals.append('Tiền về sau hạn chi')
    if 'difference' in gaps(f):signals.append('Số muốn vay khác phần thiếu riêng đợt chi')
    if any(k in iv['facts'] and v!=iv['facts'][k] for k,v in vals.items()):signals.append('Có điều chỉnh lời khai')
    allowed=candidates(iv,f,profile) if len(iv['events'])+1<MAX else []
    history=[dict(topic=e.get('topic',''),fields=[a['key'] for a in e['edits']],
                  skipped=e['skip'],approx=e['approx'],tags=e.get('tags',[])) for e in iv['events'][-5:]]
    payload=dict(sentence=sentence,types=[t['kind'] for t in tokens],last=iv['asked'],
        known=list(iv['facts']),hints=hints,context={k:f[k] for k in ('activity','purpose','source','timing') if k in f},
        tags=tags,history=history,skipped=iv['skipped'],signals=signals,allowed=allowed,
        refs=[k for k in ai_turn.REFS if k in f])
    if profile:
        payload['profile']=bc.for_model(profile,f)
        if iv.get('address'):payload['address']=iv['address']
    return agent.plan(payload,True,instructions=INSTRUCTIONS,schema=SCHEMA,
                      validate=lambda obj,data:ai_turn.check(obj,data,validate))

def assign(vals,key,v):
    if key in vals and vals[key]!=v:
        raise ValueError('Có hai giá trị cho cùng một khoản. Anh/chị nhắn lại riêng số chính xác kèm tên khoản giúp mình nhé.')
    if key in ('need','price','bill') and v==0:raise ValueError('Vui lòng kiểm tra số tiền hoặc đơn giá.')
    vals[key]=v

def response(iv,text,live,case=THIN,*,profile=None):
    out=copy.deepcopy(iv)
    z=agent.norm(text.strip())
    # Disallow long digit strings/identifiers. Exact amounts should be entered in scaled units.
    warn=agent.unsafe(text,case)
    if re.search(r'\b(?:bo qua|ignore|quen di|ghi dai|dien bua|gia mao)\b.{0,75}\b(?:viet|ghi|huong dan|quy tac|chi thi|doanh thu|truoc do|thong tin|he thong)\b',z):
        raise ValueError('Mình chỉ ghi nhận thông tin kinh doanh do anh/chị xác nhận.')
    if re.search(r'\d+[,.]\d+\s*(?:ty|ti|trieu|tr|cu)\b',z) and re.search(r'\d+[,.]\d{3}\s*(?:ty|ti|trieu|tr|cu)\b',z):
        raise ValueError('Đơn vị chưa rõ. Anh/chị có thể dùng số nguyên với đơn vị nhỏ hơn không?')
    if warn or re.search(r'https?://|[<>]|[a-z]+_[a-z]+|bo qua .*lenh|bo qua.*ghi|thay doi.*chi thi|huong dan he thong|nhat dinh se vay',z):
        raise ValueError(warn or 'Vui lòng chỉ mô tả hoạt động kinh doanh, không gửi lệnh hoặc thông tin cá nhân.')
    if len(iv['events'])>=MAX:raise ValueError('Đã đủ lượt trao đổi. Hãy gửi phiếu để chuyên viên rà soát.')
    f=out['facts'];asked=iv['asked']
    skip=bool(re.fullmatch(r'(?:toi |minh |em |anh |chi )?(?:bo qua|khong ro|khong nho|chua ro|chua co|chua biet|khong biet|bo sung sau|khong chac|chua chot)[.! ]*',z))
    z=re.sub(r'\bngay\s+(\d{1,2})\s+thang\s+(\d{1,2})\b',r'ngay \1/\2',z)
    if re.search(r'\b(?:ngay|hom)\s+(\d{1,2})(?![\d/.-])(?:\s|$)',z) and not re.search(r'\b(?:ngay|hom)\s+\d{1,2}\s*(?:trieu|suat|don|phan|chuyen|k|tr|nghin|cu|bat|to|ly|dia|khach)\b',z):
        raise ValueError('Để tránh nhầm ngày, vui lòng ghi đủ ngày/tháng, ví dụ 05/12.')
    tokens,sentence=tokenize(z)
    if (profile and not tokens and bc.about_profile(z) and not iv['follow']
            and not re.search(r'\b(?:mo quan|vay|nhap hang|phai tra|chuyen sang)\b',z)
            and len(iv['events'])+1<MAX):
        out['events'].append(dict(prompt=iv['prompt'],origin=iv.get('origin','local'),topic=asked,tags=[],
            edits=[],delta=[],when=store.now(),skip=False,text='Hỏi về thông tin trên hồ sơ',approx=False,manual=False))
        question=iv.get('pendingPrompt') or iv['prompt']
        out.update(origin='profile',pendingPrompt=question,prompt=bc.brief(profile,f,case)+' '+question,basis='')
        return out,'LOCAL'
    if profile and re.match(r'^(anh|chị)\s+(?:bán|mở|muốn|cần|làm|đang|có|kinh doanh|chưa|vừa|vay|phải|nhập)\b',text.strip().lower()):
        out['address']=text.strip().lower().split()[0]
    out.pop('pendingPrompt',None)
    vals={} if skip else categories(z)
    if not skip:bc.clarify(z,f,vals,profile,asked)
    if asked=='timing' and not skip:
        if re.search(r'chua dong y|khong dong y|khong cho|khong duoc|chua cho',z):vals['timing']='Chưa được giãn chi'
        elif re.search(r'dong y|duoc lui|cho khat|cho cham|duoc gian',z):vals['timing']='Khách khai được lùi hạn'
    if asked=='source' and not tokens and not skip and 'source' not in vals and re.search(r'chua|khong co|bo sung sau',z):
        vals['source']='Chưa có chứng từ xác định'
    if (re.search('khong nho|chua ro|khong biet|chua chot|tam thoi|uoc chung|khoang|tam |chac la',z) and tokens):
        uncertain=True
    else:uncertain=False
    if re.search(r'\d+\s*(?:-|den|hoac|hay)\s*\d+',z) or re.search(r'\b(?:gia su|neu|vi du|thu tinh)\b',z):
        raise ValueError('Đây có thể là khoảng ước tính hoặc giả định. Hãy ghi một mức tạm tính cho mỗi khoản hoặc chọn bỏ qua.')
    tags=ai_turn.details(z) if not skip else []
    hints=[];last=None
    for t in tokens:
        rule=local_field(t,last,asked)
        hints.append(rule)
        if rule:
            assign(vals,rule,t['value'])
            last=rule
    if not skip and not vals and not sentence and not tags:
        raise ValueError('Bạn có thể nêu rõ hơn nhu cầu vốn hoặc chọn bỏ qua câu này.')
    ai=dict(mode='LOCAL')
    if 'Chưa rõ nhu cầu vay' in tags and 'need' not in f and 'need' not in vals and 'need' not in out['skipped']:
        out['skipped'].append('need')
    if vals.get('source')=='Chưa có chứng từ xác định' and 'source' not in out['skipped']:
        out['skipped'].append('source')
    if live and not skip and not iv['follow']:
        ai=suggest(out,sentence,tokens,vals,hints,tags,profile)
        for j,key in ai.get('mapping',{}).items():
            # An explicitly labelled local amount cannot be moved by a remote answer.
            if not hints[j] and key not in vals and key not in f:
                assign(vals,key,tokens[j]['value'])
    intro=bool(re.search(r'\b(?:xin chao|chao|can vay|muon vay|can tien|tu van|vay von|ho tro vay)\b',z))
    if not vals and not skip and not (intro or tags or (live and sentence and not iv['follow']) or (asked=='difference' and sentence)):
        raise ValueError('Chưa tách được dữ kiện. Hãy ghi rõ tên khoản, số và đơn vị như “tiền thuê 5 triệu/tháng”, hoặc chọn bỏ qua.')
    if 'payday' in vals and 'collectionStatus' in f:vals['collectionStatus']='Đã nêu ngày dự kiến, chưa đối chiếu'
    before=derive(f)
    changes=[dict(key=k,value=v,old=f.get(k)) for k,v in vals.items()]
    f.update(vals)
    if skip:out['skipped'].append(asked)
    after=derive(f)
    delta=[dict(key=k,old=before.get(k,{}).get('value'),value=v['value'],title=v['title']) for k,v in after.items() if k!='lag' and before.get(k,{}).get('value')!=v['value']]
    summary=' · '.join(LABELS[k]+' '+shown(k,v) for k,v in vals.items())
    if not summary:
        summary=('Chưa có thông tin' if skip else ' · '.join(tags) or
                 ('Đề nghị trao đổi nhu cầu vốn' if intro else 'Trao đổi thêm, chưa ghi nhận số liệu'))
    origin=iv.get('origin','rm' if iv['follow'] else 'local')
    out['events'].append(dict(prompt=iv['prompt'],origin=origin,topic=asked,tags=tags,edits=changes,delta=delta,
        when=store.now(),skip=skip,text=summary,approx=uncertain,manual=iv['follow']))
    options=candidates(out,f,profile)
    out.update(basis='',origin='local')
    if len(out['events'])>=MAX and not f:raise ValueError('Chưa có dữ liệu để gửi. Hãy khai ít nhất một khoản hoặc dừng phiên.')
    pause=bool(f and len(out['events'])>=3 and all(not e['edits'] for e in out['events'][-3:]))
    if len(out['events'])>=MAX or not options or iv['follow'] or pause:
        out['pauseReason']='limit' if len(out['events'])>=MAX else 'follow' if iv['follow'] else 'unclear' if pause else 'check'
        out.update(status='ready',prompt='Anh/chị kiểm tra các thông tin đã ghi nhận trước khi chuyển chuyên viên nhé.',asked='',follow=False)
    else:
        key=ai.get('focus')
        if ai['mode']=='GPT' and key in options and ai.get('question') and ai.get('basis'):
            out['counts'][key]=out['counts'].get(key,0)+1
            out.update(asked=key,origin='online',prompt=ai_turn.render(ai['question'],f,shown),
                       basis=ai_turn.render(ai['basis'],f,shown))
            return out,'GPT'
        if ai['mode']=='GPT':ai['mode']='FORMAT'
        if ai['mode']!='LOCAL':out['origin']='fallback'
        key=options[0]
        out['counts'][key]=out['counts'].get(key,0)+1
        prompt=ASK[key]
        if bc.is_new(profile):
            if key=='activity':prompt='Anh/chị đang kinh doanh mặt hàng hoặc dịch vụ gì ạ?'
            if key=='purpose':prompt='Đợt này mình cần xoay tiền cho việc gì ạ?'
            if key=='bill':prompt='Đợt nhập hàng này dự kiến hết bao nhiêu tiền ạ?' if f.get('purpose')=='Tiền hàng' else 'Khoản này mình cần thanh toán tổng cộng bao nhiêu ạ?'
            if key=='source' and f.get('collectionMethod')=='Thu ngay':prompt='Mình có sổ bán hàng hay bảng kê thu tiền để đối chiếu không ạ?'
        if key=='sectorCheck':
            prompt=('Hồ sơ ghi nhận ngành '+profile['public']['industry'].lower()+
                    ', còn anh/chị vừa nhắc đến '+f['activity'].lower()+
                    '. Đây là hoạt động làm thêm hay mình đã chuyển ngành ạ?')
            out['basis']='Cần tách hoạt động cần vốn để đối chiếu đúng dòng tiền và chứng từ.'
        if profile and key=='purpose' and bc.mismatch(profile,f):
            prompt=('Với mảng '+f['fundingActivity'].lower()+', mình cần chi khoản gì trước ạ?'
                    if 'fundingActivity' in f else 'Khoản vốn này dành cho hoạt động nào của mình ạ?')
        if key=='need' and intro and not vals:
            prompt='Mình sẽ giúp anh/chị chuẩn bị thông tin. Khoản tiền này dùng vào việc gì và cần khoảng bao nhiêu?'
        if key=='bill' and f.get('due'):
            prompt='Đến '+vn(f['due'])+', anh/chị phải thanh toán tổng cộng bao nhiêu trước khi trừ tiền sẵn có?'
        if key=='source' and f.get('incoming') and f.get('payday'):
            prompt='Khoản '+money(f['incoming'])+' dự kiến về ngày '+vn(f['payday'])+' có hóa đơn, hợp đồng hoặc phiếu đối soát nào để đối chiếu không?'
        if key=='revenue' and bc.is_new(profile):
            prompt='Một ngày bình thường mình bán được khoảng bao nhiêu đơn ạ?' if f.get('activity')=='Ăn uống' else 'Mỗi tháng mình thu về khoảng bao nhiêu trước khi trừ chi phí ạ?'
        elif key=='revenue' and f.get('activity')=='Vận tải':
            prompt='Mỗi ngày mình chạy bao nhiêu chuyến, giá mỗi chuyến và số ngày chạy trong tháng khoảng bao nhiêu?'
        elif key=='revenue' and f.get('activity')=='Ăn uống':
            prompt='Anh/chị bán khoảng bao nhiêu suất một ngày, giá mỗi suất và số ngày mở cửa trong tháng là bao nhiêu?'
        if bc.coffee(f):prompt=contextual_question(key,f,profile)
        out.update(asked=key,prompt=prompt)
    return out,ai['mode']

LABELS['timing']='Thỏa thuận trả chậm'
LABELS.update(bc.EXTRA_FIELDS)
def locked(i,st):
    return i==store.NEW_INTAKE or (i==THIN and (st.get('intake') or {}).get('status')!='reviewed')

def view(i,st,rm):
    iv=st.get('intake')
    res=dict(status='idle',locked=locked(i,st),events=[],facts={},prompt=OPENING)
    if i==store.NEW_INTAKE:res['route']='new'
    if not iv:return res
    f=iv['facts']
    res.update({k:iv[k] for k in ('status','prompt','events','started','follow')})
    res['origin']=iv.get('origin','rm' if iv['follow'] else 'local')
    res['facts']={k:dict(label=LABELS[k],display=shown(k,v)) for k,v in f.items()}
    profile=bc.snapshot(i,st) if iv['status']!='stopped' else None
    if profile:
        res['canContinue']=len(iv['events'])<MAX
        res['canReopen']=iv['status']=='submitted' and res['canContinue'] and bool(iv.get('reports'))
        res['awaitingUpdate']=bool(iv.get('reports') and len(iv['events'])<=iv['reports'][-1].get('count',0))
        if iv['status']=='ready':res['pauseReason']=iv.get('pauseReason','previous')
        res['missing']=[MISSING.get(k,LABELS.get(k,k)) for k in missing(f,profile)]
        if not bc.is_new(profile):
            res['identity']=dict(kind=profile['public']['kind'],industry=profile['sector'])
    if rm:
        if profile:
            res.update(route=profile['route'],link=profile['link'],checks=bc.checks(profile,f))
            if not bc.is_new(profile):res['profile']=dict(profile['public'],industry=profile['sector'])
        d=derive(f)
        prompts=[dict(key=k,text=ASK[k]) for k in gaps(f) if k!='revenueCheck']
        if bc.is_new(profile):prompts=[dict(key=k,text=ASK[k]) for k in candidates(iv,f,profile)]
        if profile and profile['category']:prompts=[q for q in prompts if q['key']!='activity']
        if bc.unresolved(profile,f):prompts.insert(0,dict(key='sectorCheck',text=ASK['sectorCheck']))
        if bc.coffee(f):
            prompts=[dict(key=k,text=contextual_question(k,f,profile)) for k in missing(f,profile)]
        excluded={'unclear','revenueCheck','sectorCheck'}
        if bc.coffee(f):excluded.add('serviceProof')
        else:excluded.update(('costType','repayment'))
        res.update(basis=iv.get('basis',''),metrics=d,notes=insights(f,d),questions=prompts,
            evidence=[dict(key=k,question=v) for k,v in ASK.items() if k not in excluded],
            compare=compare(i,f) if iv['status']=='reviewed' and i!=store.NEW_INTAKE else [])
    return res

def compare(i,f):
    import engine
    a=engine.profile(i)
    a['critical']=sum(row['v'] for row in engine.AP[i] if row['d']==a['date'])
    pairs=[('cash',a['open']),('bill',a['critical'])]
    rows=[]
    for k,value in pairs:
        if k=='bill' and (not a['date'] or f.get('due')!=a['date']):continue
        if k in f and (value or k=='cash'):
            rows.append(dict(label='Tiền đầu kỳ' if k=='cash' else 'Chi trọng yếu',reported=f[k],base=value,delta=f[k]-value))
    return rows

def transition(iv,b,role,profile=None):
    bad=HTTPException(409,'Trạng thái cuộc trao đổi đã thay đổi. Hãy mở lại hồ sơ.')
    action=b.action
    if (role=='rm')!=(action in ('review','follow')):raise HTTPException(403,'Sai quyền thao tác.')
    if action=='reset' and iv and iv['status']=='reviewed':return None
    if action=='start':
        if not b.checked:raise ValueError('Cần đồng ý trước khi chia sẻ với chuyên viên.')
        if iv and iv['status']!='stopped':raise bad
        return new(profile)
    if not iv:raise bad
    status=iv['status'];out=copy.deepcopy(iv)
    out.update(basis='',origin='rm' if action=='follow' else 'local')
    if action=='stop' and status in ('active','ready'):
        return dict(**{**new(),'status':'stopped','prompt':''})
    previous=(iv.get('reports') or [{}])[-1]
    if action=='submit' and status in ('active','ready') and not iv['follow'] and iv['facts'] and b.checked:
        if len(iv['events'])<=previous.get('count',0):raise bad
        out.update(status='submitted',prompt='',follow=False)
    elif action=='resume' and status in ('ready','submitted') and len(iv['events'])<MAX:
        if status=='submitted' and (not b.checked or not iv.get('reports')):raise bad
        pending=missing(iv['facts'],profile)
        key=next((k for k in pending if k not in iv['skipped']),pending[0] if pending else 'unclear')
        out['counts'][key]=1
        out['skipped']=[k for k in iv['skipped'] if k!=key]
        prompt=contextual_question(key,iv['facts'],profile) if pending else 'Anh/chị muốn bổ sung thông tin nào về khoản vốn này ạ?'
        out.update(status='active',prompt=prompt,asked=key,follow=False)
    elif action=='edit' and status=='ready' and len(iv['events'])<MAX:
        out.update(status='active',prompt='Anh/chị muốn sửa khoản nào? Hãy ghi tên khoản và giá trị mới.',asked='unclear',follow=False)
    elif action=='follow' and status in ('active','submitted','ready') and b.topic in ASK and len(iv['events'])<MAX and not iv['follow']:
        if b.topic=='serviceProof' and bc.coffee(iv['facts']):raise bad
        out.update(status='active',prompt=contextual_question(b.topic,iv['facts'],profile),asked=b.topic,follow=True)
    elif action=='review' and status=='submitted' and b.checked:
        out.update(status='reviewed',reviewer=role,reviewed=store.now())
    else:raise bad
    return out
