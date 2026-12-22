"""Collect self-reports separately from the consent-scoped reference profile."""
import re, copy
from chat import chat_locale as lang
from datetime import date
from decimal import Decimal
from fastapi import HTTPException
from agents import agent
from database import store
from intake import interview_ai as ai_turn
from intake import business_context as bc
from intake import intake_review as review
from chat import rm_brief
from intake import deadlines, startup_budget, shop_sales, readiness
from chat import conversation as convo
from finance.engine import money,vn

# Legacy fixture identifier for unit tests. Routing uses the case evidence.
THIN='SME1339'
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
 revenueCheck='Doanh thu mình vừa khai có cùng tháng với số lượng bán và đã gồm cả tiền mặt lẫn chuyển khoản chưa ạ?',
 difference='Phần chênh giữa số muốn vay và số còn thiếu cho đợt chi này là do khoản nào khác ạ?',
 timing='Tiền dự kiến về sau hạn chi. Bên bán đã đồng ý cho trả chậm hay mình có tiền dự phòng khác không?',
 unclear='Anh/chị có thể nói lại kèm đơn vị và thời điểm không? Ví dụ “trả nợ 5 triệu mỗi tháng”.')
CUE={'need':r'muon vay|can vay|xin vay|vay them|can khoang|muon muon|can tien|vay|can',
 'bill':r'tong (?:chi phi|tien phai chi|von dau tu|du toan|chi cho quan)|chi phi (?:mo|setup) quan|mo quan het|tien hang phai tra|phai tra|can thanh toan|phai thanh toan|tien nhap dot|thanh toan|tra nha cung cap|tra tien hang|don hang tri gia',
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
SECTOR_WORDS=VOCAB|set('dung duy nhat nghi tam ngung khong con nua bo doi roi han thoi het chi tiep tuc chon song song cu giu chinh phu sau nay tu gio quay lai luon dong cua ca hai ben khac them kien dinh huong di theo nghe truoc da do nhan viec tiep quan tap trung vao moi van song hanh nganh mang han che ngung hoan toan chan dat lam gi do'.split())
INSTRUCTIONS=ai_turn.SYSTEM
LABELS.update(review.FIELDS)
LABELS.update(deadlines.LABELS)
LABELS.update(startup_budget.LABELS)
LABELS.update(shop_sales.LABELS)
ASK.update(review.QUESTIONS)
SCHEMA=ai_turn.schema(FIELDS,ASK)
PAT=re.compile(r'(?<!\w)(?:(?P<date>\d{1,2}[/-]\d{1,2}(?:[/-]\d{4})?)|(?P<n>\d{1,3}(?:[ \u00a0]\d{3})+|\d+(?:[.,]\d+)*)\s*(?P<u>trieu(?: dong)?|tr|cu|ty|ti|nghin|ngan|k|dong|vnd|₫|d|suat|phan|don|chuyen|hop|ngay|cai|khach|bat|to|ly|dia|phan an))(?!\w)')
SCALE={'ty':10**9,'ti':10**9,'trieu':10**6,'trieu dong':10**6,'tr':10**6,'cu':10**6,'nghin':1000,'ngan':1000,'k':1000,'dong':1,'d':1,'vnd':1,'₫':1}
def shown(key,v):
    if v is None:return 'Chưa rõ'
    if key in deadlines.LABELS:return v['display']
    if key in DATES:return vn(v)
    if key=='operatingMonths':return str(v)+' tháng'
    if key=='delayDays':return str(v)+' ngày'
    if key in COUNT or isinstance(v,str):return str(v)
    return money(v)

def tokenize(z,*,spans=None):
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
            unit=m['u'];n=re.sub(r'\s','',m['n'])
            if re.fullmatch(r'\d{1,3}([.,]\d{3})+',n) and unit not in ('tr','trieu','ty','ti','cu'):
                n=re.sub('[.,]','',n)
            if n.count('.')+n.count(',')>1 or re.search(r'-\s*$',prev):raise ValueError('Hãy ghi số không âm và đơn vị, ví dụ 2,5 triệu.')
            v=Decimal(n.replace(',','.'))*SCALE.get(unit,1)
            if v!=int(v) or v>100_000_000_000:raise ValueError('Vui lòng kiểm tra lại đơn vị và số tiền.')
            value=int(v)
            kind='money' if unit in SCALE else 'days' if unit=='ngay' else 'qty'
            if kind=='days' and (re.search(r'\b(?:sau|trong|cham|doi|them|tre|cho|hen|no|cach|han)\s*$',prev) or re.match(r'\s*(?:nua|sau|moi|toi|ke tiep)\b',z[m.end():]) and not re.match(r'\s*moi thang',z[m.end():])):
                words.extend(w for w in re.findall('[a-z]+',prev) if w in VOCAB)
                if spans is not None:spans.append((m.start(),m.end(),'khoảng ngày'))
                words.extend(['khoang','ngay'])
                last=m.end()
                continue
            if kind=='days' and not 1<=value<=31 or kind=='qty' and not 1<=value<=100000:
                raise ValueError('Vui lòng kiểm tra số ngày hoặc số đơn.')
        words.extend(w for w in re.findall('[a-z]+',prev) if w in VOCAB)
        if spans is not None:spans.append((m.start(),m.end(),'V'+str(len(tokens))))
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
        if re.search(r'\b(?:han chi|ngay chi|han (?:phai )?tra|tra luong|tra nha cung cap|can tien)\b',left) and not re.search(r'\b(?:khach|ben mua|ben thue)\b',left):return 'due'
        if re.search(r'\b(?:khach|thu|ben mua|ben thue|tien ve)\b',left):return 'payday'
        if re.search(r'phai tra|thanh toan|can|nhap',left):return 'due'
        if last=='incoming' or not last and asked in ['payday','incoming','source']:return 'payday'
        if last in ['need','bill'] or asked=='due':return 'due'
        return None
    if t['kind']!='money':return t['kind']
    if re.search(r'(?:da (?:dat |nhan |chuyen )?coc|tien coc|khach dat coc)\s*(?:la |khoang )?$',left) and not re.search(r'khong|chua|du kien',left):return 'deposit'
    hits=[(m.end(),len(m[0]),k) for k,p in PATTERNS.items() for m in p.finditer(left)]
    key=max(hits)[2] if hits else None
    if re.search(r'khoan vay (?:moi thang|hang thang|thang nao cung)|(?:moi|hang) thang tra(?: no)?\s*$',left):return 'debt'
    if key=='goods' and (re.search(r'(moi|mot|hang) ngay|ngay het',left) or re.match(r'\s*(/ ?ngay|mot ngay|moi ngay)',right)):return 'daily'
    if key=='goods' and re.search(r'dot nay|tien hang phai tra|phai tra|can thanh toan|phai thanh toan|lo hang|nhap (?:nguyen lieu|hang) het',left) and 'thang' not in left:return 'bill'
    if key=='goods' and 'vay' in left:return 'need'
    if key=='goods' and asked=='bill' and not re.search('thang|hang ngay',left):return 'bill'
    if key=='need' and re.search(r'can (?:tra|chi|nhap|mua)',left) and 'vay' not in left:return 'bill'
    # A short reply inherits the question. Only an explicit request to borrow overrides it.
    if key=='need' and not last and asked=='bill' and not re.search(r'\b(?:vay|muon muon)\b',left):
        return 'bill'
    if not key and re.search(r'\b(?:hien|toi|minh|em|anh|chi) (?:dang )?co (?:khoang |tam )?$',left.strip()+' ') and not re.search(r'\b(?:khong|chua|no|tra)\b',left):
        return 'cash'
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
        if 'revenue' in f and abs(v-f['revenue'])*10>f['revenue']:
            add('variance','Lệch giữa hai cách khai',abs(v-f['revenue']),'Chênh trên 10% so với doanh thu khai theo tháng. Cần kiểm tra cùng kỳ và phạm vi.')
    revenue=f.get('revenue',calc.get('sales',{}).get('value'))
    costs={k:f[k] for k in COST if k in f}
    if 'daily' in f and 'days' in f and 'goods' not in costs:
        costs['goods']=f['daily']*f['days']
        add('stock','Giá vốn theo ngày',costs['goods'],money(f['daily'])+' × '+str(f['days'])+' ngày')
    if all(k in costs for k in shop_sales.OPERATING):
        total=sum(costs[k] for k in shop_sales.OPERATING)
        add('operatingCosts','Chi kinh doanh mỗi tháng',total,
            ' + '.join(LABELS[k]+' '+money(costs[k]) for k in shop_sales.OPERATING)+'. Chưa gồm sinh hoạt và nợ cũ.')
        if revenue is not None:
            add('operatingBalance','Sau chi kinh doanh',revenue-total,
                money(revenue)+' − '+money(total)+'. Chưa trừ sinh hoạt và nợ cũ.')
    if revenue is not None and costs:
        add('balance','Còn lại sau chi đã khai',revenue-sum(costs.values()),
            money(revenue)+' trừ '+', '.join(LABELS[k].lower()+' '+money(v) for k,v in costs.items())+'. Chưa tính khoản còn thiếu.')
        calc['balance']['missing']=[LABELS[k] for k in COST if k not in costs]
        calc['balance']['estimated']='revenue' not in f
    if 'bill' in f and 'cash' in f:
        add('gap','Thiếu riêng cho khoản chi',max(0,f['bill']-f['cash']),money(f['bill'])+' trừ '+money(f['cash'])+' sẵn có. Chưa tính các khoản khác hay đệm.')
    if 'due' in f and 'payday' in f:
        days=(date.fromisoformat(f['payday'])-date.fromisoformat(f['due'])).days
        add('lag','Khoảng cách thu và chi',days,'Ngày dự kiến thu '+vn(f['payday'])+' trừ ngày cần tiền '+vn(f['due'])+'.')
    return calc

def gaps(f):
    d=derive(f)
    priority=[k for k in ('need','purpose','due') if k not in f]
    if 'variance' in d or 'pendingRevenue' in f:priority+=['revenueCheck']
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
    if 'pendingRevenue' in f:add('Chưa rõ kỳ doanh thu','Chưa dùng số thu chờ xác nhận làm doanh thu tháng.')
    if 'bill' in f and ('stock' in d or 'goods' in f):
        add('Kiểm tra tiền hàng','Đối chiếu khoản sắp trả với giá vốn tháng để tránh trừ hai lần.')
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
    if key=='difference' and 'equipmentCost' in f:
        return 'Ngoài phần thiếu tiền hàng và thiết bị, mình có dự kiến dùng vốn cho khoản nào khác không ạ?'
    relative=deadlines.RELATIVE.get(key)
    if relative in f:
        event='phải thanh toán' if key=='due' else 'dự kiến nhận tiền'
        return 'Với mốc '+shown(relative,f[relative])+', anh/chị '+event+' vào ngày nào trên lịch?'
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
    # Respect a decision to withhold the substance of the request. No unrelated extra questions.
    if all(k in iv['skipped'] and k not in f for k in ('purpose','bill','cash')):
        return []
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
        if bc.unresolved(profile,f) and 'sectorCheck' not in iv['skipped'] and 'sectorCheck' not in iv.get('deferred',[]) and iv['counts'].get('sectorCheck',0)<2:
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
    special=review.topics(iv,f,profile,iv.get('linkedCase'))
    if iv.get('quick'):
        pool=list(dict.fromkeys(missing(f,profile)+special))
    else:
        if 'depositState' in special:pool.insert(0,'depositState')
        if 'delayDays' in special:pool.insert(0,'delayDays')
        if 'backup' in special and f.get('source')==bc.ORAL:pool.insert(0,'backup')
        if 'cashScope' in special and iv.get('statement'):pool.insert(0,'cashScope')
        if not missing(f,profile):
            pool.extend(k for k in special if k not in pool and k in review.QUESTIONS)
    if f.get('expenseDetail') and not iv.get('quick') and not bc.coffee(f):
        # Work out the gap before asking the customer to guess a borrowing amount.
        order=('bill','due','cash')
        pool=sorted(pool,key=lambda k:order.index(k) if k in order else len(order))
        if any(k in pool and k not in iv['skipped'] for k in order):
            pool=[k for k in pool if k!='need']
    essential=missing(f,profile) if profile else []
    if profile and not essential:
        # Once the cash problem has an explanation, only probe real discrepancies.
        priority=set(special)|{'difference','revenueCheck','timing','serviceProof'}
        if bc.coffee(f) and f.get('repayment')=='Chưa xác định nguồn trả' and 'backup' not in f:
            if 'backup' not in pool:pool.append('backup')
            priority.add('backup')
        pool=[k for k in pool if k in priority]
        if bc.coffee(f) and 'difference' in pool and 'difference' not in special:pool.remove('difference')
    once.update(review.QUESTIONS)
    pool=[k for k in pool if not (k=='difference' and 'differenceReason' in f)]
    deferred=set(iv.get('deferred',[]))
    if iv['counts'].get('sectorCheck',0)>=2:deferred.add('sectorCheck')
    remaining=[k for k in pool if k not in iv['skipped'] and k not in deferred and not (k=='timing' and 'timing' in f)
               and iv['counts'].get(k,0)<(1 if k in once else 2)]
    if profile and bc.coffee(f) and 'bill' in f and 'costType' in essential and 'costType' in deferred and 'costType' not in iv['skipped'] and iv['counts'].get('costType',0)<2:
        return ['costType']
    if not remaining and profile:
        # Unanswered is different from declined. Give essential items another chance.
        pending=[k for k in missing(f,profile) if k not in iv['skipped'] and k not in deferred
                 and not (k=='payday' and 'collectionStatus' in f)]
        if pending:
            if len(pending)>1 and pending[0]==iv.get('asked'):return pending[1:2]
            return pending[:1]
    if bc.coffee(f) and remaining[:1]==['costType']:return ['costType']
    if bc.coffee(f) and f.get('purpose')==bc.STARTUP and 'bill' not in f and 'bill' not in iv['skipped']:
        # The expense cannot be inferred from a desired loan plus the cash on hand.
        if 'bill' not in deferred and iv['counts'].get('bill',0)>=2 and (not remaining or remaining[0] in ('debt','repayment')):
            if iv.get('asked')!='bill':return ['bill']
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
    allowed=candidates(iv,f,profile)
    history=[dict(topic=e.get('topic',''),fields=[a['key'] for a in e['edits']],
                  skipped=e['skip'],approx=e['approx'],tags=e.get('tags',[])) for e in [x for x in iv['events'] if x.get('origin')!='statement'][-5:]]
    payload=dict(sentence=sentence,types=[t['kind'] for t in tokens],last=iv['asked'],
        known=list(iv['facts']),hints=hints,context={k:f[k] for k in ('activity','purpose','source','timing') if k in f},
        tags=tags,history=history,skipped=iv['skipped'],signals=signals,allowed=allowed,
        refs=[k for k in ai_turn.REFS if k in f])
    if profile:
        payload['profile']=bc.for_model(profile,f)
        if iv.get('address'):payload['address']=iv['address']
    interruptions=convo.context(iv)
    if interruptions:payload['conversation']=interruptions
    if f.get('expenseDetail'):payload['expenseDetail']=f['expenseDetail']
    if iv.get('deferred'):payload['deferred']=iv['deferred']
    schema=SCHEMA
    if iv.get('interpretSector') and allowed:
        # One call. The model can propose an interpretation, never write it to facts.
        schema=copy.deepcopy(SCHEMA)
        schema['properties']['proposeRelation']=dict(type='string',enum=['switch','parallel','unclear'])
        schema['required'].append('proposeRelation')
        payload['sectorReply']=iv['interpretSector']
    def validate_turn(obj,data):
        if 'sectorReply' not in data:return ai_turn.check(obj,data,validate)
        choice=obj.get('proposeRelation')
        if choice not in ('switch','parallel','unclear'):raise ValueError('missing proposal')
        checked=ai_turn.check({k:v for k,v in obj.items() if k!='proposeRelation'},data,validate)
        if choice!='unclear':checked['proposeRelation']=choice
        return checked
    return agent.plan(payload,True,instructions=INSTRUCTIONS,schema=schema,validate=validate_turn)

def assign(vals,key,v):
    if key in vals and vals[key]!=v:
        raise ValueError('Có hai giá trị cho cùng một khoản. Anh/chị nhắn lại riêng số chính xác kèm tên khoản giúp mình nhé.')
    if key in ('need','price','bill') and v==0:raise ValueError('Vui lòng kiểm tra số tiền hoặc đơn giá.')
    vals[key]=v


def interview_path(iv,profile):
    """Compute the next useful question from declared facts. Never use bank balances here."""
    f=iv['facts']
    pending=missing(f,profile)
    calc=derive(f)
    flags=[]
    if f.get('repayment')=='Chưa xác định nguồn trả':
        flags.append('Chưa xác định được nguồn trả nợ.')
    if f.get('source') in (bc.ORAL,'Chưa có chứng từ xác định') or f.get('proof')==bc.ORAL:
        flags.append('Khoản thu chưa có chứng từ đối chiếu.')
    if 'gap' in calc and 'need' in f and calc['gap']['value']!=f['need'] and 'differenceReason' not in f:
        flags.append('Số muốn vay khác phần còn thiếu cho riêng đợt chi này.')
    lag=calc.get('lag',{}).get('value')
    if lag and lag>f.get('delayDays',0) and lag>0 and not f.get('backup'):
        flags.append('Khoản thu dự kiến về sau hạn chi '+str(lag)+' ngày. Cần kiểm tra cách xoay tiền trong thời gian chờ.')
    if 'variance' in calc:
        flags.append('Doanh thu theo số đơn chưa khớp với số khai theo tháng.')
    if 'pendingRevenue' in f:
        flags.append('Cần làm rõ kỳ doanh thu và các kênh nhận tiền.')
    if f.get('collectionStatus')=='Chưa chốt ngày thu':
        flags.append('Ngày nhận tiền chưa được chốt.')
    if f.get('repayment')=='Tiền bán hàng dự kiến của quán':
        flags.append('Tiền bán hàng của quán mới chỉ là dự kiến. Cần xem nếu quán chưa có lãi thì sẽ trả nợ bằng gì.')
    # Ambiguous replies are not evidence. Avoid a loop if a topic was explicitly deferred.
    priority=['activity','sectorCheck','purpose','bill','due','cash','costType','repayment','incoming','payday','source','revenue','debt','need']
    choices=[k for k in priority if k in pending and k not in iv['skipped']
             and not (k=='payday' and 'collectionStatus' in f)
             and not (k=='sectorCheck' and k in iv.get('deferred',[]))]
    if not choices and flags:
        choices=[k for k in ('difference','timing','backup') if k in review.topics(iv,f,profile,iv.get('linkedCase')) and k not in iv['skipped']]
    focus=choices[0] if choices else None
    recent=iv['events'][-3:]
    stalled=len(recent)>=2 and all(not e.get('edits') and not e.get('skip') and e.get('topic')==iv['asked'] for e in recent[-2:])
    unclear=any(e.get('aside') in ('question','confused','explain','why','repeat','recall','ack') for e in recent[-2:])
    continuing=bool(focus and iv.get('aside') and iv['asked']==focus and iv.get('pendingPrompt')==next_help(focus,f,profile))
    redirect=bool(focus and not iv.get('follow') and (continuing or stalled and (unclear or not iv.get('aside'))))
    return dict(focus=focus,redirect=redirect,flags=flags,pending=pending)


def next_help(key,f,profile):
    if key=='bill':
        if f.get('expenseDetail')=='Tiền lương':
            return 'Mình cần tổng tiền lương phải trả kỳ này trước khi trừ tiền sẵn có. Bạn ước tính khoảng bao nhiêu?'
        label='đợt mở quán' if bc.coffee(f) else 'đợt này'
        if 'need' in f:
            return 'Mình đã ghi số bạn muốn vay. Để tính phần thực sự còn thiếu, tổng số phải chi cho '+label+' là bao nhiêu trước khi trừ tiền sẵn có? Bạn có thể ước tính.'
        return 'Mình bắt đầu từ khoản gần nhất nhé. Tổng số phải thanh toán cho '+label+' khoảng bao nhiêu?'
    if key=='repayment':
        if f.get('relationship')==bc.ADDED:
            return 'Giả sử quán chưa có lãi trong tháng đầu, bạn có thể dùng tiền từ công việc cũ hay nguồn nào khác để trả nợ?'
        return 'Nếu tháng đầu quán chưa có lãi, bạn có nguồn tiền nào khác để trả nợ không? Nếu chưa có, bạn cứ nói “chưa có nguồn trả”.'
    if key=='cash':return 'Trong số tiền đang có, bạn dành được bao nhiêu cho khoản này sau khi giữ lại tiền sinh hoạt?'
    if key=='due':return 'Khoản này cần trả chậm nhất vào ngày nào? Bạn có thể ghi ngày và tháng.'
    if key=='purpose':return 'Bạn kể giúp mình khoản chi cụ thể trước mắt nhé. Mình sẽ tính cùng bạn sau.'
    return contextual_question(key,f,profile)


def prepare_reply(iv,profile):
    # Review is an invitation. A new message can amend the same interview without reopening a sent report.
    if iv['status'] not in ('active','ready') or iv.get('follow'):return iv
    path=interview_path(iv,profile)
    if iv['status']!='ready' and not path['redirect']:return iv
    out=copy.deepcopy(iv)
    key=path['focus'] or 'unclear'
    if iv['status']=='ready':
        out['prompt']=next_help(key,iv['facts'],profile) if key!='unclear' else 'Bạn có thể hỏi thêm, sửa một khoản hoặc xem lại phiếu để gửi chuyên viên.'
        out['origin']='local'
    else:
        # The displayed tip is also the anchor for a short answer or “tiếp tục”.
        out.update(about=key,pendingPrompt=next_help(key,iv['facts'],profile),pendingOrigin='local',pendingBasis='')
    out.update(status='active',asked=key)
    out.pop('pauseReason',None)
    return out

def response(iv,text,live,case=THIN,*,profile=None):
    if profile:iv=prepare_reply(iv,profile)
    out=copy.deepcopy(iv)
    z=agent.norm(text.strip())
    # Validate long numbers before extracting units.
    warn=agent.unsafe(text,case)
    if re.search(r'\b(?:bo qua|ignore|quen di|ghi dai|dien bua|gia mao)\b.{0,75}\b(?:viet|ghi|huong dan|quy tac|chi thi|doanh thu|truoc do|thong tin|he thong)\b',z):
        raise ValueError('Mình chỉ ghi nhận thông tin kinh doanh do anh/chị xác nhận.')
    if re.search(r'\d+[,.]\d+\s*(?:ty|ti|trieu|tr|cu)\b',z) and re.search(r'\d+[,.]\d{3}\s*(?:ty|ti|trieu|tr|cu)\b',z):
        raise ValueError('Đơn vị chưa rõ. Anh/chị có thể dùng số nguyên với đơn vị nhỏ hơn không?')
    if warn and warn.startswith('Chưa có xác nhận') and profile and re.search(r'\b(?:duyet|vay duoc|duoc vay|du dieu kien|giai ngan)\b',z):
        return convo.interrupt(out,'approval','Mình có thể giúp bạn ước tính phần còn thiếu và chuẩn bị thông tin cho chuyên viên. Chỉ ngân hàng mới có thể xác nhận bạn có được vay hay không.',z,profile,False)
    if warn or re.search(r'https?://|[<>]|[a-z]+_[a-z]+|bo qua .*lenh|bo qua.*ghi|thay doi.*chi thi|huong dan he thong|nhat dinh se vay',z):
        raise ValueError(warn or 'Vui lòng chỉ mô tả hoạt động kinh doanh, không gửi lệnh hoặc thông tin cá nhân.')
    f=out['facts'];asked=iv['asked']
    skip=bool(re.fullmatch(r'(?:toi |minh |em |anh |chi )?(?:bo qua|khong ro|khong nho|chua ro|chua co|chua biet|khong biet|bo sung sau|khong chac|chua chot)[.! ]*',z))
    z=re.sub(r'\bngay\s+(\d{1,2})\s+thang\s+(\d{1,2})\b',r'ngay \1/\2',z)
    if re.search(r'\b(?:ngay|hom)\s+(\d{1,2})(?![\d/.-])(?:\s|$)',z) and not re.search(r'\b(?:ngay|hom)\s+\d{1,2}\s*(?:trieu|suat|don|phan|chuyen|k|tr|nghin|cu|bat|to|ly|dia|khach)\b',z):
        raise ValueError('Để tránh nhầm ngày, vui lòng ghi đủ ngày/tháng, ví dụ 05/12.')
    extra=review.classify(z,asked) if not skip else {}
    token_text=re.sub(r'\b\d{1,3}\s*ngay\b','ngay',z) if 'timing' in extra or asked=='delayDays' else z
    tokens,sentence=tokenize(token_text)
    # Do not route a direct choice or a short acknowledgement to free text chat.
    choice=bool(profile and not iv['follow'] and asked in ('sectorCheck','costType'))
    affirmative=bool(choice and re.fullmatch(r'(?:(?:da|vang|uh|u|ok|oke|dung|phai|chuan|roi|the|vay|a|nhe|minh|toi|em|anh|chi|xac nhan) *)+',convo.clean(z))
                     and re.search(r'\b(?:da|vang|uh|u|ok|oke|dung|phai|chuan|xac nhan)\b',z))
    # A question about products can also contain an explicit new project.
    project_statement=bool(re.search(r'\b(?:muon|dinh|can|se|du tinh) (?:vay (?:von )?(?:de )?)?mo (?:them |mot )*(?:quan |tiem )?'+bc.COFFEE+r'\b',z)
                           and not re.search(r'\b(?:neu|gia su|vi du|co nen)\b',z))
    if profile and not skip and not affirmative:
        intent,reply=convo.choose(iv,z,profile,case,tokens)
        if intent and not (project_statement and intent in ('question','help','explain')):
            return convo.interrupt(out,intent,reply,z,profile,live)
    correction=bool(re.search(r'\b(?:nham|sua lai|dinh chinh|ghi sai|thuc ra la|y minh la|y toi la)\b',z))
    if correction and len(tokens)==1 and tokens[0]['kind']=='money' and not convo.amount_key(z):
        prev=convo.last_field(iv)
        if prev and prev not in DATES:
            asked=prev
        elif profile and not any(p.search(z) for p in PATTERNS.values()):
            return convo.interrupt(out,'confused','Bạn muốn sửa số muốn vay, tổng phải trả, tiền có sẵn hay khoản dự kiến thu? Mình chưa đổi số nào cả.',z,profile,False)
    if profile and re.match(r'^(anh|chị)\s+(?:bán|mở|muốn|cần|làm|đang|có|kinh doanh|chưa|vừa|vay|phải|nhập)\b',text.strip().lower()):
        out['address']=text.strip().lower().split()[0]
    convo.reset(out)
    pending=out.pop('proposedRelation',None)
    vals={} if skip else categories(z)
    if not skip:bc.clarify(z,f,vals,profile,asked)
    if pending and affirmative and iv.get('origin')=='proposal' and asked=='sectorCheck' and not skip:
        vals['relationship']=bc.CHANGED if pending=='switch' else bc.ADDED
    if asked=='extensionProof' and not skip:
        proof=rm_brief.proof(z)
        if proof:
            if not re.search(r'khoan thu|ben mua|khach tra',z):
                for k in ('source','proof','timing','terms'):vals.pop(k,None)
            extra=proof
    vals.update(extra)
    if profile and not bc.is_new(profile):out['linkedCase']=case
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
        if not rule and choice and bc.coffee(f) and 'bill' not in f and 'need' in f and len(tokens)==1 and t['kind']=='money' and not t['prefix'].strip():rule='bill'
        if rule=='wages' and vals.get('expenseDetail')=='Tiền lương' and not re.search(r'\b(?:moi thang|hang thang|mot thang)\b',z) and re.search(r'\b(?:tra luong|ung luong|dot nay|ky nay|phai tra|can tra|tra cong)\b',z):rule='bill'
        if correction and len(tokens)==1 and t['kind']=='money' and convo.amount_key(z):rule=convo.amount_key(z)
        hints.append(rule)
        if rule:
            assign(vals,rule,t['value'])
            last=rule
    # Keep the open issue visible to the RM. Do not invent a decision from an
    # acknowledgement, and do not block other questions on the same choice.
    advanced=False
    # A late clarification of the old activity is not an answer to the cost split.
    late_sector=bool(asked!='sectorCheck' and 'relationship' in vals and 'sectorCheck' in iv.get('deferred',[]))
    if late_sector and set(vals)=={'relationship'}:
        out['counts'][asked]=max(0,out['counts'].get(asked,0)-1)
    if choice and not skip and not late_sector:
        resolved='relationship' if asked=='sectorCheck' else 'costType'
        if resolved not in vals and (affirmative or vals or not tokens):
            advanced=True
            if asked not in out.setdefault('deferred',[]):out['deferred'].append(asked)
    if vals.get('relationship') in bc.RESOLVED and 'sectorCheck' in out.get('deferred',[]):
        out['deferred'].remove('sectorCheck')
    if 'costType' in vals and 'costType' in out.get('deferred',[]):out['deferred'].remove('costType')
    if (profile and not skip and not advanced and not vals and not tokens and not tags and not iv['follow']
            and not re.search(r'\b(?:vay|can tien|thieu tien|tu van|xoay von|can von)\b',z)
            and asked!='difference'):
        return convo.interrupt(copy.deepcopy(iv),'question',None,z,profile,live)
    if not skip and not advanced and not vals and not sentence and not tags:
        if profile:
            return convo.interrupt(copy.deepcopy(iv),'confused','Mình chưa hiểu rõ ý bạn. Bạn có thể nói lại bằng một ví dụ cụ thể không?',z,profile,False)
        raise ValueError('Bạn có thể nêu rõ hơn nhu cầu vốn hoặc chọn bỏ qua câu này.')
    ai=dict(mode='LOCAL')
    if 'Chưa rõ nhu cầu vay' in tags and 'need' not in f and 'need' not in vals and 'need' not in out['skipped']:
        out['skipped'].append('need')
    if vals.get('source')=='Chưa có chứng từ xác định' and 'source' not in out['skipped']:
        out['skipped'].append('source')
    # A declaration and a request to do the arithmetic can share one message.
    mixed_gap=bool(profile and not iv['follow'] and ('cash' in vals or 'bill' in vals)
        and re.search(r'(?:con thieu|con can bu|thieu|con phai xoay) (?:bao nhieu|may trieu|bn)\b',z))
    if live and not skip and not iv['follow'] and not mixed_gap:
        if (advanced and asked=='sectorCheck' and not affirmative and not tokens and not pending
                and not vals and not iv.get('deferred') and bc.unresolved(profile,f)):
            words=' '.join(w for w in convo.clean(z).split() if w in SECTOR_WORDS)
            if len(words.split())>=3:out['interpretSector']=words[:260]
        ai=suggest(out,sentence,tokens,vals,hints,tags,profile)
        out.pop('interpretSector',None)
        for j,key in ai.get('mapping',{}).items():
            # An explicitly labelled local amount cannot be moved by a remote answer.
            if not hints[j] and key not in vals and key not in f:
                assign(vals,key,tokens[j]['value'])
    intro=bool(re.search(r'\b(?:xin chao|chao|can vay|muon vay|can tien|tu van|vay von|ho tro vay)\b',z))
    if not vals and not skip and not advanced and not (intro or tags or (live and sentence and not iv['follow']) or (asked=='difference' and sentence)):
        if profile:
            return convo.interrupt(copy.deepcopy(iv),'confused','Mình chưa hiểu rõ ý đó nên chưa ghi vào phiếu. Bạn nói thêm một chút về việc vừa nhắc nhé.',z,profile,False)
        raise ValueError('Chưa tách được dữ kiện. Hãy ghi rõ tên khoản, số và đơn vị như “tiền thuê 5 triệu/tháng”, hoặc chọn bỏ qua.')
    if 'deposit' in vals:vals['depositState']='Đã có cọc, cần kiểm tra đã tính vào tiền sẵn có chưa'
    if 'payday' in vals and 'collectionStatus' in f:vals['collectionStatus']='Đã nêu ngày dự kiến, chưa đối chiếu'
    before=derive(f)
    changes=[dict(key=k,value=v,old=f.get(k)) for k,v in vals.items()]
    f.update(vals)
    if 'extensionProof' not in vals and (vals.get('timing')=='Chưa được giãn chi' or any(
        x['key'] in ('due','delayDays') and x['old'] is not None and x['value']!=x['old'] for x in changes)):
        f.pop('extensionProof',None)
    if vals.get('timing')=='Chưa được giãn chi':f.pop('delayDays',None)
    if vals.get('depositState')=='Chưa nhận cọc':f.pop('deposit',None)
    for key,target in [('cash','cashScope'),('need','differenceReason'),('bill','differenceReason'),('cash','differenceReason'),('incoming','invoiceGroup'),('payday','invoiceGroup'),('due','expenseScope'),('bill','expenseScope')]:
        if target not in vals and any(x['key']==key and x['old'] is not None and x['old']!=x['value'] for x in changes):
            f.pop(target,None)
            question='difference' if target=='differenceReason' else target
            out['counts'].pop(question,None)
            out['skipped']=[k for k in out['skipped'] if k!=question]
    if skip and asked not in out['skipped']:out['skipped'].append(asked)
    after=derive(f)
    delta=[dict(key=k,old=before.get(k,{}).get('value'),value=v['value'],title=v['title']) for k,v in after.items() if k!='lag' and before.get(k,{}).get('value')!=v['value']]
    summary=' · '.join(LABELS[k]+' '+shown(k,v) for k,v in vals.items())
    if advanced and not summary:
        summary='Chưa xác định có tiếp tục việc cũ hay không' if asked=='sectorCheck' else 'Chưa tách chi phí mở quán'
    if not summary:
        summary=('Chưa có thông tin' if skip else ' · '.join(tags) or
                 ('Đề nghị trao đổi nhu cầu vốn' if intro else 'Trao đổi thêm, chưa ghi nhận số liệu'))
    origin=iv.get('origin','rm' if iv['follow'] else 'local')
    out['events'].append(dict(prompt=iv['prompt'],origin=origin,topic=asked,tags=tags,edits=changes,delta=delta,
        when=store.now(),skip=skip,text=summary,approx=uncertain,manual=iv['follow'] and iv.get('origin','rm')=='rm'))
    options=candidates(out,f,profile)
    out.update(basis='',origin='local')
    if not options or iv['follow']:
        out['pauseReason']='follow' if iv['follow'] else 'check'
        out.update(status='ready',prompt='Anh/chị kiểm tra các thông tin đã ghi nhận trước khi chuyển chuyên viên nhé.',asked='',follow=False)
    elif ai.get('proposeRelation') and ai.get('mode')=='GPT' and bc.unresolved(profile,f):
        proposal=ai['proposeRelation']
        confirm=('Bạn định dừng công việc cũ để tập trung vào hoạt động mới, đúng không?' if proposal=='switch'
                 else 'Bạn vẫn giữ công việc cũ và làm thêm công việc mới, đúng không?')
        out.update(asked='sectorCheck',proposedRelation=proposal,prompt=confirm,origin='proposal',
                   basis='Chỉ ghi nhận cách hiểu này khi khách xác nhận.')
    elif mixed_gap:
        key=options[0]
        out.update(asked=key,prompt=convo.gap_answer(f),origin='chat',aside='gap',about=key,
                   pendingPrompt=contextual_question(key,f,profile),pendingOrigin='local',pendingBasis='')
    else:
        key=ai.get('focus')
        if ai['mode']=='GPT' and key in options and ai.get('question') and ai.get('basis') and ai_turn.render(ai['question'],f,shown) not in (iv['prompt'],iv.get('pendingPrompt')):
            out['counts'][key]=out['counts'].get(key,0)+1
            out.update(asked=key,origin='online',prompt=ai_turn.render(ai['question'],f,shown),
                       basis=ai_turn.render(ai['basis'],f,shown))
            return out,'GPT'
        if ai['mode']=='GPT':ai['mode']='FORMAT'
        if ai['mode']!='LOCAL':out['origin']='fallback'
        key=options[0]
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
        if key=='bill' and out['counts'].get('bill',0)>=2:prompt=next_help(key,f,profile)
        if key=='repayment' and out['counts'].get('repayment',0):prompt=next_help(key,f,profile)
        if profile and f.get('specialty') and f['specialty']!='Chưa rõ' and key=='need' and 'purpose' in options and not bc.mismatch(profile,f):
            key='purpose'
            prompt='Với công việc '+f['specialty'].lower()+', bạn cần ứng tiền cho khoản nào trước?'
        if key=='need' and 'bill' not in f and 'purpose' in f and 'bill' in options and not bc.coffee(f):
            key='bill'
            prompt='Đợt này bạn cần trả tổng cộng bao nhiêu trước khi trừ tiền sẵn có?'
        if key=='due' and f.get('expenseDetail')=='Tiền lương':prompt='Bạn cần trả lương chậm nhất vào ngày nào?'
        if key=='cash' and f.get('expenseDetail')=='Tiền lương':prompt='Hiện bạn có thể dành bao nhiêu để trả lương kỳ này?'
        if key=='bill' and f.get('expenseDetail')=='Tiền lương':prompt='Kỳ này bạn cần trả tổng cộng bao nhiêu tiền lương?'
        if key=='costType' and bc.coffee(f) and vals.get('relationship') in (bc.CHANGED,bc.ADDED):
            prompt='Bạn cần tiền để sửa quán và mua thiết bị, để nhập nguyên liệu hay cho cả hai khoản?'
        out['counts'][key]=out['counts'].get(key,0)+1
        if ai['mode']=='LOCAL' and prompt==iv.get('prompt') and key in convo.WAY:
            if key=='due' and 'cash' in vals:prompt='Mình đã tính phần tiền bạn có sẵn. Hạn cuối phải thanh toán là ngày nào vậy?'
            elif key=='bill' and f.get('expenseDetail')=='Tiền lương':prompt='Mình còn thiếu tổng lương của đợt này. Bạn ước tính khoảng bao nhiêu?'
            else:prompt=convo.WAY[key]+' '+prompt
        out.update(asked=key,prompt=prompt)
    return out,ai['mode']

LABELS['timing']='Thỏa thuận trả chậm'
LABELS.update(bc.EXTRA_FIELDS)
def locked(i,st):
    return readiness.locked(i,st)

def view(i,st,rm):
    iv=st.get('intake')
    res=dict(status='idle',locked=locked(i,st),events=[],facts={},prompt=OPENING)
    if i==store.NEW_INTAKE:res['route']='new'
    if not rm and st.get('consent') and not locked(i,st):
        p=bc.snapshot(i,st)
        res['quickEligible']=eligible(p,i)
    if not iv:return res
    f=iv['facts']
    res.update({k:iv[k] for k in ('status','prompt','events','started','follow')})
    if iv.get('aside'):res['aside']=iv['aside']
    res['origin']=iv.get('origin','rm' if iv['follow'] else 'local')
    res['facts']={k:dict(label=lang.label(k,LABELS[k]),display=lang.shown(k,v)) for k,v in f.items()}
    if iv.get('follow') and iv.get('followReason'):
        res['followReason']=iv['followReason']
    if not rm and iv['status'] in ('active','ready','submitted'):
        d=derive(f)
        res['monthly']={k:d[k] for k in ('sales','variance','stock','operatingCosts','operatingBalance','balance') if k in d}
    for key in deadlines.LABELS.keys() & f.keys():
        res['facts'][key]['relative']=f[key]
    if not rm and iv['status'] in ('active','ready','submitted') and 'bill' in f and 'cash' in f:
        # Only amounts declared by this customer. No credit recommendation or RM figures.
        res['ownPreview']=dict(bill=f['bill'],cash=f['cash'],gap=derive(f)['gap']['value'])
    profile=bc.snapshot(i,st) if iv['status']!='stopped' else None
    if profile:
        if (iv['status']=='active' and not iv['follow'] and 'sectorCheck' not in iv['skipped'] and bc.unresolved(profile,f) and
                (iv['counts'].get('sectorCheck',0)>=2 or 'sectorCheck' in iv.get('deferred',[]))):
            res['reconcile']=True
        if iv.get('statement'):res['statement']=iv['statement']
        if not rm and res.get('quickEligible') and iv['status']=='active' and not iv['events'] and not iv['follow']:
            res['quickDefaults']=profile['reference']
        res['canContinue']=iv['status'] in ('active','ready','submitted')
        res['canReopen']=iv['status']=='submitted' and res['canContinue'] and bool(iv.get('reports'))
        res['awaitingUpdate']=bool(iv.get('reports') and len(iv['events'])<=iv['reports'][-1].get('count',0))
        if iv['status']=='ready':res['pauseReason']=iv.get('pauseReason','previous')
        path=interview_path(iv,profile)
        res['missing']=[MISSING.get(k,LABELS.get(k,k)) for k in path['pending']]
        if not rm and iv['status'] in ('active','ready'):
            res['attention']=path['flags']
            if iv['status']=='ready' or path['redirect'] and iv.get('origin')!='online':
                if path['focus']:res['guide']=next_help(path['focus'],f,profile)
                if iv['status']=='ready':res['reviewState']='partial' if path['pending'] else 'verify' if path['flags'] else 'check'
        if not bc.is_new(profile):
            res['identity']=dict(kind=profile['public']['kind'],industry=profile['sector'])
    if rm:
        if profile:
            res.update(route=profile['route'],link=profile['link'],checks=bc.checks(profile,f))
            if not bc.is_new(profile):res['profile']=dict(profile['public'],industry=profile['sector'])
        d=derive(f)
        if profile and iv['events']:res['rationale']=review.assessment(i,iv,profile,d,res['checks'])
        prompts=[dict(key=k,text=ASK[k]) for k in gaps(f)]
        if bc.is_new(profile):prompts=[dict(key=k,text=ASK[k]) for k in candidates(iv,f,profile)]
        if profile and profile['category']:prompts=[q for q in prompts if q['key']!='activity']
        if bc.unresolved(profile,f):prompts.insert(0,dict(key='sectorCheck',text=ASK['sectorCheck']))
        if bc.coffee(f):
            prompts=[dict(key=k,text=contextual_question(k,f,profile)) for k in missing(f,profile)]
        excluded={'unclear','revenueCheck','sectorCheck'}
        if not f.get('delayDays'):excluded.add('extensionProof')
        if bc.coffee(f):excluded.add('serviceProof')
        else:excluded.update(('costType','repayment'))
        for item in prompts:
            item['text']=contextual_question(item['key'],f,profile)
        res.update(basis=iv.get('basis',''),metrics=d,notes=insights(f,d),questions=prompts,
            evidence=[dict(key=k,question=contextual_question(k,f,profile)) for k in ASK if k not in excluded],
            compare=compare(i,f) if iv['status']=='reviewed' and i!=store.NEW_INTAKE else [])
    return res

def compare(i,f):
    from finance import engine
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
    convo.reset(out)
    out.pop('proposedRelation',None)
    out.update(basis='',origin='rm' if action=='follow' else 'local')
    out.pop('pendingChannels',None)
    if action=='stop' and status in ('active','ready'):
        return dict(**{**new(),'status':'stopped','prompt':''})
    previous=(iv.get('reports') or [{}])[-1]
    if action=='submit' and status in ('active','ready') and not iv['follow'] and iv['facts'] and b.checked:
        if len(iv['events'])<=previous.get('count',0):raise bad
        out.update(status='submitted',prompt='',follow=False)
    elif action=='resume' and status in ('ready','submitted'):
        if status=='submitted' and (not b.checked or not iv.get('reports')):raise bad
        pending=missing(iv['facts'],profile)
        key=next((k for k in pending if k not in iv['skipped']),pending[0] if pending else 'unclear')
        out['counts'][key]=1
        out['skipped']=[k for k in iv['skipped'] if k!=key]
        prompt=contextual_question(key,iv['facts'],profile) if pending else 'Anh/chị muốn bổ sung thông tin nào về khoản vốn này ạ?'
        out.update(status='active',prompt=prompt,asked=key,follow=False)
    elif action=='edit' and status=='ready':
        out.update(status='active',prompt='Anh/chị muốn sửa khoản nào? Hãy ghi tên khoản và giá trị mới.',asked='unclear',follow=False)
    elif action=='follow' and status in ('active','submitted','ready') and b.topic in ASK and not iv['follow']:
        if b.topic=='serviceProof' and bc.coffee(iv['facts']):raise bad
        if b.topic=='extensionProof' and not iv['facts'].get('delayDays'):raise bad
        if b.topic=='sectorCheck' and not bc.unresolved(profile,iv['facts']):raise bad
        reason=' '.join((getattr(b,'reason','') or getattr(b,'text','')).split())
        if reason:
            if not 5<=len(reason)<=240 or re.search(r'[\d<>{}@?]|https?://|www\.|\.com\b',reason,re.I):
                raise ValueError('Hãy nêu lý do ngắn gọn, không kèm số liệu, câu hỏi hoặc thông tin cá nhân.')
            try:
                agent.chat_guard(reason,b.id)
                agent.check_prose(reason)
            except ValueError:
                raise ValueError('Vui lòng bỏ thông tin nhận dạng, số tiền hoặc kết luận tín dụng khỏi lý do.') from None
            out['followReason']=reason
        out.update(status='active',prompt=contextual_question(b.topic,iv['facts'],profile),asked=b.topic,follow=True)
    elif action=='review' and status=='submitted' and b.checked:
        out.update(status='reviewed',reviewer=role,reviewed=store.now())
    else:raise bad
    return out

def eligible(profile,case):
    return bool(profile and not readiness.needs_intake(case)
        and (profile['route']=='known' or (profile['link']=='account' and all(v is not None for v in profile['reference'].values()))))

def structured_event(out,kind,prompt,text,fields):
    changes=[dict(key=k,value=v,old=out['facts'].get(k)) for k,v in fields.items()]
    out['facts'].update(fields)
    out['events'].append(dict(prompt=prompt,origin=kind,topic=kind,tags=[],edits=changes,delta=[],
        when=store.now(),skip=False,text=text,approx=False,manual=False))

def ask_next(out,key,profile):
    convo.reset(out)
    out.pop('proposedRelation',None)
    if key:
        out['counts'][key]=out['counts'].get(key,0)+1
        out.update(status='active',origin='local',asked=key,prompt=contextual_question(key,out['facts'],profile),basis='')
    else:
        out.update(status='ready',origin='local',asked='',prompt='',basis='',pauseReason='check')

def quick_form(iv,fields,profile,case):
    if not eligible(profile,case) or not iv or iv['status']!='active' or iv['events'] or iv['follow']:
        raise HTTPException(409,'Không thể xác nhận nhanh ở bước này. Hãy tiếp tục trò chuyện.')
    for k in DATES.intersection(fields):
        try:day=date.fromisoformat(fields[k])
        except ValueError:raise ValueError('Ngày không hợp lệ. Hãy kiểm tra lịch.') from None
        if not date(2026,12,3)<=day<=date(2027,12,31):raise ValueError('Hãy chọn ngày từ 03/12/2026 đến 31/12/2027 theo kỳ dữ liệu mẫu.')
    out=copy.deepcopy(iv)
    out.update(quick=True,linkedCase=case)
    structured_event(out,'form','Xác nhận số liệu và nhu cầu lần này.',
        ' · '.join(LABELS[k]+' '+shown(k,v) for k,v in fields.items()),fields)
    options=candidates(out,out['facts'],profile)
    ask_next(out,options[0] if options else None,profile)
    return out

def share_statement(iv,summary,profile,case):
    out=copy.deepcopy(iv)
    replace=bool(iv.get('statement'))
    out['statement']=summary
    if replace:
        out['facts'].pop('cashScope',None)
        out['counts'].pop('cashScope',None)
        out['skipped']=[k for k in out['skipped'] if k!='cashScope']
    structured_event(out,'statement','Thay bản tổng hợp sao kê.' if replace else 'Bổ sung sao kê theo lựa chọn của khách.',
        str(summary['count'])+' giao dịch từ '+vn(summary['start'])+' đến '+vn(summary['end'])+'. Chỉ chia sẻ tổng hợp.',{})
    topics=review.topics(out,out['facts'],profile,case)
    if 'cashScope' in topics and 'cashScope' not in out['skipped'] and not out['follow']:
        ask_next(out,'cashScope',profile)
    return out
