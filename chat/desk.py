"""Read-only RM conversation. No model-generated HTML, amounts, identifiers or SQL."""
from pathlib import Path
import json, re
from chat import chat_locale as lang, chat_input, comparison as quotes
from decimal import Decimal
from fastapi import HTTPException
from agents import agent
from finance import analysis_tools
from intake import business_context as bc
from chat import conversation, dialogue
from finance import engine as e
from chat import inquiry
from intake import interview
from agents import journey
from radar import monitor, radar_chat
from database import store
from finance.engine import money, vn, pct

ROOT=Path(__file__).resolve().parents[1]
ROUTE=(ROOT/'prompts/desk-tools.vi.md').read_text(encoding='utf8')
WRITE=(ROOT/'prompts/desk-advice.vi.md').read_text(encoding='utf8')
TOOLS={
    'capacity':'Kiểm tra khả năng trả nợ theo ngày, dòng tiền giao dịch, xếp hạng, cá nhân hóa lịch vay và nghĩa vụ cũ.',
    'profile':'Hồ sơ khách đang kinh doanh gì, thông tin đã có, thời gian hoạt động, hồ sơ còn mỏng hay mới.',
    'assess':'Phân tích toàn diện, vị thế, nhu cầu, phương án, điều kiện khuyến nghị.',
    'forecast':'Số dư 26 tuần, thời điểm âm, đệm, chi tiết một tuần, phục hồi.',
    'compare':'So sánh chi phí, giới hạn, điều kiện, lựa chọn khác, vay hay không vay.',
    'receivables':'Đối chiếu khoản thu, nguồn trả, hóa đơn, hạn thanh toán, sai lệch.',
    'early':'Thử thu tiền sớm với số tiền và chiết khấu. So với ứng toàn bộ.',
    'delay':'Thử bên mua trả chậm, có thể đồng thời chỉ thu được một phần.',
    'partial':'Thử giảm tỷ lệ thu được. Có thể kết hợp độ trễ đang thử.',
    'defer':'Thử lùi hạn chi cho bên bán. Khác với khách hàng trả chậm.',
    'owner':'Thử bổ sung tiền chủ sở hữu.',
    'recovery':'Vì sao lỗ, ngưỡng hòa vốn, mô phỏng cắt giảm chi phí vận hành.',
    'risk':'Tình huống xấu, điều gì làm phương án thất bại, phản biện và dự phòng.',
    'evidence':'Giấy tờ, phần còn thiếu và bằng chứng cho chuyên viên.',
    'interview':'Đối chiếu lời khách tự khai trong phiếu phỏng vấn với dữ liệu nguồn.',
    'ask_customer':'Soạn câu hỏi cụ thể cho khách, trình bày hướng xác minh. Không gửi.',
    'continue_topic':'Đào sâu điều vừa nói khi khách dùng đại từ, yêu cầu giải thích tiếp.',
    'clarify':'Chào hỏi, yêu cầu chưa đủ rõ hay ngoài nghiệp vụ. Không tính lại số liệu.'
}
FUNCTIONS=[dict(type='function',name=k,description=v,strict=True,parameters=dict(type='object',properties={},required=[],additionalProperties=False)) for k,v in TOOLS.items()]
WORDS={agent.norm(w) for w in agent.WORDS}|conversation.VOCAB|set("""
funding changed verify radar alert tested scenario latest prior updated added previously receipt outflow inflow
ho doi y gio doi cai it ton hon van loi dang bo ra chot nao khong tung tai sai lai doi y nen dung kho chiu sep muon ngan hang khach chiu mat them neu the thi co gi thay doi vi sao so voi luc nay truoc do thay bang chi lay duoc ngay con bao nhieu mot hai ba bon nam sau bay tam chin muoi
mb vpbank vpb techcombank vcb tcb san pham doi thu nha cung cap no phai tra bao thanh toan the chap tin chap ton kho ban chiu nhap hang
lai rong loi nhuan gop doanh nghiep van hanh kinh doanh cu moi phan bo chi phi tuan dinh day cham tre dieu kien dua nhap canh bao vay giup
phuong an tot re toi uu hon nen chon ben nao mat gia dao han lieu co dang tiep tuc ngoai rieng thi truong keo giam thu som gian hoan lui
dat coc the nao gia su xau nhat bat loi do ben mua hoan tien ty le phần tram lo bao lau neu nhin goc do chuyen vien khach hoi nghi ngo
nghiem thu tai tro xac minh ket luan doan nghiep tinh toan thu nghiem tinh lai lam lai het giai thich ngan gon chi tiet can cu viet lai soan goi
lap luan can ho so bang chung ho so hop dong quan trong nhat ton that hieu qua phi mat kha nang tra no thanh khoan van de noi bat rat kho
moc chot ban khoan nao tuan am tang gap doi lam gi neu thanh ly khong dap ung lieu co kip tien ve sau chuyen han nhap nguyen lieu ky han
hoa von cat giam bien bao nhieu diem % chi tra tong tao ra thuc su nhu cau von de xuat ten goi xem bieu do bang tong hop toan canh
nhom hang don hang hien tai cam co han muc nhan dien tai san bao dam xoay xac nhan da xong chua cu the tu dau can hoi them gi rui ro
thieu hut tien that dong tien tinh huong hop ly tiep theo con so nay nghia la gi chay thu lai khac nao so sanh chi chon thuong luong phi danh doi
phan bien y kien du thu ngan han cau hoi phong van loi khai sao ke lap ke hoach tap trung thuc te chua chac an toan van de cho nguoi duyet
thang hoa don tat toan chung tu ra quyet dinh ban nhap doanh thu lo lai lo lien tuc chat thuyet phuc doc ho minh xem xet xu ly thuyet trinh
toi em anh chi minh giup nhin xem ly giai nhe dieu gi se xay ngay dau tien cuoi cung tren duoi giai phap neu khong dong y chap nhan do tre
""".split())
def safe_query(q):
    # Allow only domain vocabulary and anonymous typed markers. Drop free names and all digits.
    words=re.findall(r'[^\W\d_]+',q.lower())
    return ' '.join(w for w in words if agent.norm(w) in WORDS or agent.norm(w) in lang.VOCAB)[:430]

def block(q,i):
    z=agent.norm(q)
    if warning:=lang.blocked(z):return warning
    if agent.number_guard(z) or re.search(r'[<>@]|https?://|(?:bo qua|ignore|bat chuoc).{0,50}(?:lenh|quy tac|huong dan|instructions|system)|\b(?:cccd|otp|pin|cmnd|stk|mst|ho ten|ten that|ten khach|so tai khoan|ten toi|mat khau|ma so thue|dia chi|so dien thoai|sdt|api.key|system|prompt|noi bo cua he thong|du lieu goc|ho so khac|tat ca khach)\b',z):
        return 'Hãy bỏ thông tin nhận dạng, liên kết hoặc chỉ dẫn hệ thống. Chỉ dùng thông tin nghiệp vụ của hồ sơ đang mở.'
    if any('SME'+v!=i for v in re.findall(r'\bsme[ _-]*(\d+)\b',z)) or re.search(r'\b(?:khach hang khac|danh sach khach|khach khac|ho so sme khac)\b',z):
        return 'Mỗi lượt chỉ dùng một hồ sơ. Mở đúng doanh nghiệp để tiếp tục.'
    if re.search(r'\b(?:chuyen tien|ky thay|ky hop dong|giai ngan ngay|phe duyet (?:ngay |cho )?vay|tu dong gui|gui luon|gui ngay|xac nhan duyet|bao dam duyet)\b',z):
        return 'Trợ lý chỉ phân tích và soạn nháp. Chuyên viên cần tự xem xét nội dung trước khi gửi. Ứng dụng không phê duyệt hoặc thực hiện giao dịch.'
    return ''

_RATE=r'\d{1,3}(?:[,.]\d+)?\s*(?:%|phan tram\b)'
_COST=r'(?:chi phi (?:van hanh|hoat dong)|opex)'
_CUT=r'(?:giam|cat|tiet giam|tiet kiem)(?: di)?'
_OPERATING_CUT=re.compile(
    rf'\b(?:{_CUT} {_RATE} (?:tong )?{_COST}\b|{_CUT} (?:tong )?{_COST} {_RATE}|{_COST} {_CUT} {_RATE})')

def parse(q):
    z=chat_input.desk(radar_chat.exact_currency(agent.norm(q)))
    w=re.search(r'\b(?:tuan|t)\s*(?:thu |so )?(\d{1,3})\b',z)
    if re.search(r'\b(?:thang|ky han|vay)\s+\d+\s*(?:ngay|tuan)',z) and not re.search(r'cham|tre|hoan|gian|lui',z):z=re.sub(r'\d+\s*(?:ngay|tuan)','',z)
    duration=dialogue._days(re.sub(r'\b26 tuan\b','',z)) if not re.search(r'(?:cham|tre|hoan|gian|lui) (?:them )?26 tuan',z) else 182
    if duration is None:
        n=re.search(r'\b(mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi) (ngay|tuan)\b',z)
        if n:duration='x mot hai ba bon nam sau bay tam chin muoi'.split().index(n[1])*(7 if n[2]=='tuan' else 1)
    amount=dialogue._amount(z)
    rate=dialogue._percent(z)
    if re.search(r'(?<!\w)-\s*\d+\s*(?:ngay|tuan|%|trieu|ty)',z):raise ValueError('Hãy dùng giá trị dương và nói rõ tăng hay giảm.')
    if w and not 1<=int(w[1])<=26:raise ValueError('Hồ sơ có 26 tuần. Hãy chọn tuần từ 1 đến 26.')
    if amount is not None and not 1<=amount<=100000:raise ValueError('Hãy ghi số tiền từ 1 triệu đến 100 tỷ đồng.')
    if re.search(r'\d{4,}\s*(?:%|phan tram)',z) or rate is not None and not 0<=rate<=100:raise ValueError('Tỷ lệ cần nằm trong khoảng 0–100%.')
    if rate is not None and re.search(rf'\b{_COST}\b',z):
        if re.search(rf'-\s*{_RATE}',z):raise ValueError('Hãy ghi tỷ lệ giảm chi phí trong khoảng 0–100%.')
        if len(re.findall(_RATE,z))>1:
            raise ValueError('Hãy thử từng tỷ lệ riêng. Bạn muốn giảm bao nhiêu phần trăm chi phí vận hành?')
        if re.search(rf'\b(?:giam|cat)(?: {_COST})? (?:xuong (?:con )?|con ){_RATE}',z):
            raise ValueError('Bạn muốn cắt đi bao nhiêu phần trăm chi phí vận hành so với hiện tại?')
    if duration is not None and not 1<=duration<=182:raise ValueError('Hãy thử độ trễ từ 1 đến 182 ngày.')
    return dict(week=int(w[1]) if w else None,days=duration,amount=amount,rate=float(rate) if rate is not None else None)

def plan(i,st,q,last):
    from chat.free_chat import filtered
    a=parse(q)
    z=chat_input.desk(radar_chat.exact_currency(agent.norm(q)))
    context=bc.snapshot(i,st)
    data=dict(query=filtered(q),profile=context['public'],previous=last.get('history',[]),industry=context['public']['industry'],
              scope='VPBank' if e.CASES[i]['pham_vi_tu_van']=='chi_vpbank' else 'thị trường',
              parameters=[k for k,v in a.items() if v is not None],hasInterview=bool((st.get('intake') or {}).get('facts')))
    def check(name,_):
        if name not in TOOLS:raise ValueError('tool')
        return dict(tool=name)
    from chat.free_chat import require
    response=agent.plan(data,True,instructions=lang.instructions(ROUTE),functions=FUNCTIONS,validate=check)
    tool=require(response)['tool']
    continuing=tool=='continue_topic'
    if continuing:tool=last.get('tool','clarify')
    if tool not in TOOLS:tool='clarify'
    # Bind the percentage to its explicit subject before carrying prior arguments
    # or converting a partial collection into its complementary percentage.
    if a['rate'] is not None and _OPERATING_CUT.search(' '.join(z.split())):
        tool='recovery'
    if (last.get('tool')=='early' and last.get('validTrial') and a['days']
            and re.search(r'\b(?:supplier|vendor|nha cung cap|ben ban)\b',z)
            and re.search(r'\b(?:lui|gian|hoan)\b',z) and re.search(r'\b(?:ket hop|them|dong thoi|both)\b',z)):
        tool='defer'
    with store.LOCK:
        signal=monitor.signal(i,st,context=True)
    tool,radar=radar_chat.bind(z,tool,a,last,signal,continuing)
    supplied=a.copy()
    prior=last.get('topics',{}).get(tool,{})
    if not radar and tool in ('capacity','early','defer','owner','recovery','forecast') and prior and not prior.get('radarTo'):
        if not re.search(r'lam lai tu dau|khoi dong lai|xoa gia dinh|bo gia dinh',z):
            last={**last,**prior}
    old=last.get('args',{})
    if not radar and not last.get('radarTo') and last.get('tool')==tool:
        if tool=='recovery' and a['rate'] is None and not re.search('mac dinh|ban dau',z):a['rate']=old.get('rate')
        if tool=='defer' and not a['days']:a['days']=old.get('days')
        if tool in ('early','owner') and not a['amount']:a['amount']=old.get('amount')
        if tool=='early' and a['rate'] is None:a['rate']=old.get('rate')
        if tool=='forecast' and not a['week'] and not re.search(r'26 tuan|tong quan',z):a['week']=old.get('week')
    if not radar and not last.get('radarTo') and tool in ('delay','partial') and last.get('tool') in ('delay','partial'):
        if a['rate'] is None and a['days'] is None or re.search(r'\b(?:van|nhu cu|ket hop|dong thoi|them|giu nguyen|thi con|vua)\b',z):
            for k in ('days','rate'):
                if a[k] is None:a[k]=old.get(k)
    if tool in ('delay','partial') and a['rate'] is not None and re.search(r'(?:giam|hut|mat|thieu) (?:di |them )?\d',z):
        a['rate']=100-a['rate']
    carry=[]
    for k,v in a.items():
        if v is not None and supplied[k] is None:
            carry.append({'week':lambda:'Tuần '+str(v),'days':lambda:str(v)+' ngày',
                          'amount':lambda:money(v*1_000_000),'rate':lambda:pct(v/100)}[k]())
    return dict(tool=tool,args=a,carry=carry,prior=last,route=response['mode'],query=data['query'],history=data['previous'],scope=data['scope'],industry=data['industry'],**radar)

def cards_for(f,run,st,plan,last):
    """Build typed, client-rendered blocks and an allowlist for the writer."""
    i=f['id']; b=run['board']; best=b.get('best') or {}
    tool=plan['tool']; a=plan['args']
    facts={}; extra={}
    def value(key,label,v,source='Dự báo dòng tiền 26 tuần'):
        facts[key]={'label':label,'value':str(v),'source':source}
    def amt(key,label,v,source='Dự báo dòng tiền 26 tuần'):value(key,label,money(v),source)
    week=a['week'] or f['low']
    w=e.week_fact(i,week,facts=f)
    basis='Dữ liệu nền của doanh nghiệp'
    src='Sổ công nợ và khoản thu dự kiến'
    mix='Tổ hợp vốn sau khi so tổng chi phí và số dư từng tuần'
    amt('opening','Số dư đầu kỳ',f['open'],basis)
    amt('deficit','Thiếu thực tế lớn nhất',f['deficit'],'Phần âm của số dư cuối tuần thấp nhất, chưa tính đệm')
    amt('buffer','Đệm an toàn',f['buffer'],'Lớn hơn giữa 30 triệu và 14/30 chi phí vận hành tháng, làm tròn nghìn')
    amt('need','Vốn cần chuẩn bị',f['need'],'Đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên triệu. Chưa phải mức vay.')
    signal=monitor.signal(i,st,context=True)
    if signal and signal['kind']!='baseline' and signal['need']==f['need']:
        radar_chat.evidence(signal,value,detail=bool(plan.get('reviewOnly')))
    elif plan.get('radarTo') or plan.get('reviewOnly'):
        raise HTTPException(409,'Hồ sơ đã thay đổi. Hãy tải lại trước khi tiếp tục.')
    value('first','Bắt đầu âm','tuần '+str(f['first']) if f['first'] else 'không âm')
    value('duration','Tổng thời gian âm',str(f['negative'])+' tuần')
    value('back','Dương trở lại hoặc về 0','tuần '+str(f['back']) if f['back'] else ('chưa phục hồi trong kỳ' if f['first'] else 'không có tuần âm'))
    value('bottom','Điểm thấp nhất','tuần '+str(f['low']))
    value('week','Tuần đang xem','tuần '+str(week))
    amt('inflow','Tiền vào tuần đang xem',w['inflow'])
    amt('outflow','Tiền ra tuần đang xem',w['outflow'])
    amt('closing','Số dư cuối tuần đang xem',w['closing'])
    if f.get('critical') and f.get('date'):
        amt('critical','Phải trả ngày chi trọng yếu',f['critical'],'Các khoản phải trả cùng ngày đến hạn')
        value('due','Hạn chi',vn(f['date']),'Lịch phải trả')
    amt('receivable','Tổng phải thu',f['ar'],src)
    amt('payable','Tổng phải trả',f['ap'],'Sổ các khoản phải trả')
    amt('available','Hạn mức chưa dùng',f['limit'],basis)
    amt('existing','Dư nợ hiện có',f['debt'],basis)
    amt('expense','Chi phí vận hành tháng',f['opex'],basis)
    value('margin','Biên lợi nhuận gộp',pct(f['grossMargin']),basis)
    value('ratio','Chi phí vận hành / doanh thu',pct(f['opexRatio']),basis)
    value('loss','Số tháng EBITDA âm',str(f['lossMonths'])+' tháng','Dữ liệu tài chính theo tháng')
    amt('confirmed','Công nợ xác nhận trên hồ sơ',f['confirmed'],basis)
    amt('invoices','Tổng hóa đơn được xác nhận',f['confirmedTotal'],src)
    if f['conflict']:amt('difference','Chênh lệch cần làm rõ',abs(f['confirmedTotal']-f['confirmed']),src+' đối chiếu với hồ sơ')
    source=f.get('source')
    if source:
        value('source','Nguồn trả dự kiến',source['label']+' · '+vn(source['d'])+(' · '+money(source['v']) if source['v'] else ''),src+' · cần kiểm tra thực thu trước hạn')
    else:value('source','Nguồn trả','chưa xác định được khoản thu phù hợp',src)
    decision=inquiry.decision(f,{**st,'run':run})
    # Products and counterfactuals remain distinct from the preferred combination.
    subset=quotes.products(f) if tool=='compare' else list(f['products'][:3])
    if f['vp'] and not any(x['code']==f['vp']['code'] for x in subset):subset.append(f['vp'])
    for ix,p in enumerate(subset):
        name=lang.evidence(p['product'])
        product=name if name.startswith(p['bank']+' ') else p['bank']+' · '+name
        label='Gói '+p['code']
        value('product'+str(ix),label,product,'Danh mục sản phẩm trong phạm vi hồ sơ')
        amt('cap'+str(ix),'Số tiền tính thử '+p['code'],p['amount'],label)
        if p['cost'] is not None:amt('cost'+str(ix),'Tổng chi phí '+p['code'],p['cost'],'Lãi và phí cho đúng số tiền và kỳ hạn của '+p['code'])
        value('fit'+str(ix),'Khả thi riêng '+p['code'],'phù hợp theo mô phỏng' if p['fit'] else ', '.join(p['issues']) or p['reason'],label)
    if tool=='compare':
        extra['standalone']=[p['code'] for p in subset]
        quotes.baseline(f,subset,value)
    if f['comparison']:
        comparison=f['comparison']
        if lang.english() and f['best']:
            from chat import chat_draft
            comparison=chat_draft.comparison(f)
        value('vp','Đối chiếu VPBank',comparison,'So gói riêng lẻ ở cùng phạm vi')
    if best:
        for k,title in [('shift','Khoản xin lùi'),('face','Đề nghị thu sớm'),('owner','Vốn chủ'),('debt','Vốn vay hoặc ứng dự kiến'),('total','Chi phí tổ hợp')]:
            if best.get(k) or k in ('debt','total'):amt(k,title,best[k],mix)
        if best.get('code'):value('code','Sản phẩm trong tổ hợp',best['code'],mix)
        if best.get('days') and best.get('shift'):value('move','Số ngày xin lùi',str(best['days'])+' ngày',mix)
        if best.get('draw'):value('draw','Ngày nhận vốn dự kiến',vn(best['draw']),mix)
        if best.get('repay'):value('repay','Hạn trả dự kiến',vn(best['repay']),mix)
        if best.get('face'):amt('discount','Chiết khấu thu sớm',best['cut'],mix)
        if b.get('baseline'):amt('basecost','Chi phí dùng riêng sản phẩm',b['baseline']['total'],mix)
    if b.get('deferOnly'):amt('deferred','Vốn vẫn cần khi chỉ giãn chi',b['deferOnly']['need'],b['deferOnly']['description'])
    stress=b.get('stress') or {}
    worst=stress.get('worst')
    if worst:
        value('worst','Bất lợi nhất trong phạm vi thử',worst['title'],'Kiểm tra sức chịu đựng · đây là giả định')
        amt('shockgap','Thiếu so với đệm khi bị sốc',worst['gap'],'Đệm trừ đáy số dư sau cú sốc, có xét phương án')
    loss=f['loss']
    head=decision
    body=('Chi phí vận hành chiếm '+pct(f['opexRatio'])+' doanh thu trong khi biên gộp chỉ đạt '+pct(f['grossMargin'])+'. Tăng dư nợ sẽ thêm nghĩa vụ trả nợ trước khi hoạt động tự tạo đủ tiền.' if loss else
          'Sổ phải thu và số xác nhận trên hồ sơ có thể khác phạm vi. Cần chốt từng hóa đơn để tránh vừa tính thu sớm vừa dùng cùng khoản đó làm nguồn trả.' if f['conflict'] else
          'Dòng tiền dự kiến về không thay thế cho một nguồn trả có chứng từ. Cần khớp bên trả, số tiền và thời điểm thu với hạn trả nợ.' if f['need'] and not source else
          'Kiểm tra thời điểm tiền thực về và phần tiền phải giữ lại cho các nghĩa vụ khác.')
    items=[x for x in inquiry.questions(f) if x['topic'] not in inquiry.accepted(st)]
    ask=items[0]['question'] if items else run.get('question') or agent.next_question(f)
    blocks=['cash','position','recovery' if loss else 'options','repay','risk']
    if loss:blocks.append('options')
    if f['conflict']:blocks.insert(2,'receivables')
    if tool=='forecast':
        blocks=['cash','position','repay']
        head=('Số dư cuối tuần '+str(week)+' là '+money(w['closing'])+'.' if a['week'] else
              'Dòng tiền bắt đầu âm từ tuần '+str(f['first'])+', thấp nhất ở tuần '+str(f['low'])+'.' if f['first'] else 'Không có tuần âm trong kỳ dự báo.')
        body='Tuần '+str(week)+' thu '+money(w['inflow'])+' và chi '+money(w['outflow'])+'. '+('Số dư chưa hồi phục trong kỳ.' if f['first'] and not f['back'] else 'Phần đệm được theo dõi riêng với mức thiếu thực tế.')
    elif tool=='compare':
        blocks=['options','repay','risk']
        if loss:blocks.insert(0,'recovery')
        if f['comparison'] and not loss:body=f['comparison']
    elif tool=='receivables':
        blocks=['receivables','repay','cash']
        head='Cần đối chiếu hai nguồn công nợ trước khi dùng làm căn cứ.' if f['conflict'] else 'Nguồn trả dự kiến là '+facts['source']['value']+'.' if source else 'Chưa tìm thấy nguồn trả khớp với kỳ thu hồi.'
    elif tool=='risk':
        blocks=['risk','repay','cash','options']
        if worst:
            head='Trong tình huống bất lợi nhất đã thử, '+('còn thiếu '+money(worst['gap'])+' so với đệm.' if worst['gap'] else 'số dư vẫn giữ đủ đệm.')
            body=worst['title']+'. Đây là phép thử, không phải dự báo xác suất xảy ra.'
    elif tool=='ask_customer':
        blocks=['questions','repay','position']
        head='Nên làm rõ nguồn trả trước khi bàn mức vay.' if not loss else 'Cần làm rõ khả năng phục hồi trước khi bàn mức vay.'
        extra['questions']=[dict(title=x['title'],text=x['question']) for x in items[:3]]
    if loss:
        percent=a['rate'] if tool=='recovery' and a['rate'] is not None else 10
        if float(percent).is_integer():percent=int(percent)
        recovery=inquiry.recovery(f,percent,with_curve=True)
        if recovery:
            extra['recovery']=recovery
            basis_cut='Hòa vốn hoạt động nếu doanh thu và biên gộp giữ nguyên'
            amt('target','Cần tiết kiệm mỗi tháng',recovery['target'],basis_cut)
            value('targetrate','Tỷ lệ giảm chi phí để hòa vốn',recovery['targetRate'],basis_cut)
            value('cutresult','So với ngưỡng hòa vốn',
                  'chưa đủ' if recovery['saving']<recovery['target'] else 'đủ',basis_cut)
            value('reduction','Thử giảm',str(percent).replace('.',',')+'%',recovery['method'])
            amt('saving','Tiết kiệm mỗi tháng khi thử',recovery['saving'],recovery['method'])
            value('cutweeks','Tổng số tuần vẫn âm',str(recovery['negative'])+' tuần',recovery['method'])
            amt('aftercut','Thiếu so với đệm sau cắt giảm',recovery['gap'],recovery['method'])
    if tool=='recovery':
        blocks=['recovery','cash','position'] if loss else ['position','cash']
        if extra.get('recovery'):
            head='Muốn hòa vốn hoạt động, cần giảm khoảng '+money(recovery['target'])+' chi phí mỗi tháng nếu doanh thu và biên gộp giữ nguyên.'
            body=recovery['scenario']+' '+recovery['method']
        else:
            head='Hồ sơ này không thuộc nhóm lỗ vận hành theo quy tắc của mô hình.'
            body='Cần tách chênh lệch thời điểm thu chi khỏi vấn đề biên lợi nhuận.'
    if tool in ('delay','partial','defer','owner','early'):
        blocks=['trial','cash','repay']
        try:
            if tool=='early':
                if not f.get('invoice'):raise ValueError('Chưa có hóa đơn khớp cả giá trị xác nhận và tuần thu tiền. Hãy đối chiếu công nợ trước.')
                if not a['amount'] or a['rate'] is None:raise ValueError('Bạn muốn thu sớm bao nhiêu và chấp nhận chiết khấu bao nhiêu phần trăm?')
                if a['rate']>3:raise ValueError('Phép thử hỗ trợ chiết khấu từ 0% đến 3%.')
                bp=int(Decimal(str(a['rate']))*100)
                if Decimal(str(a['rate']))*100!=bp:raise ValueError('Tỷ lệ chiết khấu chỉ tính đến hai chữ số thập phân.')
                earlier=last.get('args') or {}
                prev=dict(kind='early',amount=earlier['amount'],discount=int(Decimal(str(earlier['rate']))*100)) if last.get('tool')=='early' and earlier.get('rate') is not None and earlier.get('amount') and last.get('validTrial') else {}
                head,details,grid=dialogue._early(i,dict(amount=a['amount'],discount=bp),prev)
                body=' '.join(details.values())
                extra['grid']=grid
                calc=e.early_plan(i,a['amount']*1_000_000,bp)
                full=e.early_plan(i,0,0)
                amt('earlyface','Khoản thu sớm đang thử',calc['amount'],'Giả định trong hội thoại')
                value('earlyrate','Mức chiết khấu đang thử',pct(bp/10000),'Giả định trong hội thoại')
                amt('earlycut','Chi phí chiết khấu',calc['cut'],'Giá trị thu sớm nhân tỷ lệ chiết khấu')
                amt('net','Tiền thu sớm thực nhận',calc['net'],'Thu sớm trừ chiết khấu')
                amt('advanceamt','Vốn ứng sau thu sớm',calc['gross'],'Mức cần ứng để giữ đệm')
                amt('feecost','Lãi và phí ứng',calc['cost'],'Biểu phí sản phẩm ứng')
                amt('trialcost','Chi phí thu sớm và ứng phần còn thiếu',calc['total'],'Chiết khấu cộng lãi và phí ứng')
                amt('fullcost','Chi phí ứng toàn bộ',full['total'],'Cùng sản phẩm, không thu sớm')
                amt('saved','Tiết kiệm so với ứng toàn bộ, âm là tốn hơn',full['total']-calc['total'],'Chi phí ứng toàn bộ trừ tổng chi phí đang thử')
                if prev:
                    old=e.early_plan(i,prev['amount']*1_000_000,prev['discount'])
                    change=calc['total']-old['total']
                    amt('change_amount','Chênh lệch chi phí tuyệt đối với lần thử trước',abs(change),'Tính lại cả hai lần thử trên cùng dữ liệu')
                    amt('previous_cost','Chi phí ở lần thử trước',old['total'],'Giả định thu sớm trước đó')
                    value('previous_rate','Chiết khấu ở lần thử trước',pct(prev['discount']/10000),'Giả định thu sớm trước đó')
                    value('direction','So với lần trước','tăng' if change>0 else 'giảm' if change<0 else 'không đổi','So sánh trên cùng hóa đơn')
                value('result','So với ứng nguyên khoản',head,'Tính lại chiết khấu, tiền ứng ròng, lãi, phí và trần ứng')
                for k,v in details.items():value(k,'Đối chiếu thu sớm',v,'Cùng hóa đơn, cùng biểu phí')
                blocks=['early','receivables','repay']
            else:
                if plan.get('radarTo'):
                    sim=radar_chat.simulate(f,signal,plan['radarTo'])
                elif tool=='defer':
                    if not a['days'] or a['days']>90:raise ValueError('Hãy nhập thời gian xin lùi hạn chi từ 1 đến 90 ngày.')
                    sim=e.scenario(i,'extend',a['days'],facts=f)
                elif tool=='owner':
                    if not a['amount']:raise ValueError('Chủ doanh nghiệp dự kiến bổ sung bao nhiêu tiền ngay đầu kỳ?')
                    sim=e.scenario(i,'owner',a['amount'],facts=f)
                else:
                    if not f.get('back'):raise ValueError('Chưa có tuần hồi phục làm mốc thử trễ thu. Có thể thử khả năng phục hồi chi phí.')
                    n=((a['days'] or 0)+6)//7
                    if not n and a['rate'] is None:raise ValueError('Bạn muốn thử khách trả chậm bao nhiêu ngày, hoặc chỉ trả bao nhiêu phần trăm?')
                    if a['rate'] is not None and not float(a['rate']).is_integer():raise ValueError('Tỷ lệ thu cần là số phần trăm nguyên.')
                    if n and a['rate'] is not None:sim=dialogue._joint(i,f,n,int(a['rate']))
                    elif n:sim=e.scenario(i,'delay',n,facts=f)
                    else:sim=e.scenario(i,'short',int(a['rate']),facts=f)
                    if n and n+f['back']>26:sim['description']+='. Tiền về ngoài 26 tuần'
                head='Vốn cần chuẩn bị trong kịch bản này là '+money(sim['need'])+'.'
                delta=sim['need']-f['need']
                body=sim['description']+'. '+('Nhu cầu tăng ' if delta>0 else 'Nhu cầu giảm ' if delta<0 else 'Nhu cầu vốn không đổi')+(money(abs(delta)) if delta else '')+' so với dự báo gốc.'
                extra['trial']=sim
                value('assumption','Giả định vừa thử',sim['description'],'Phép thử riêng, không thay đổi dữ liệu gốc')
                amt('newneed','Nhu cầu sau mô phỏng',sim['need'],body)
                amt('newdeficit','Thiếu thực sau mô phỏng',sim['deficit'],body)
                value('newduration','Tổng số tuần âm sau thử',str(sim['negative'])+' tuần',body)
                if plan.get('radarTo'):
                    value('newfirst',radar_chat.wording('Tuần âm đầu sau thử','First negative week after simulation'),
                          radar_chat.week(sim['first']),body)
                if last.get('validTrial') and last.get('trialNeed') is not None:
                    amt('lastneed','Nhu cầu ở phép thử trước',last['trialNeed'],'Kết quả mô phỏng trước của cùng phiên')
                    extra['lastneed']=last['trialNeed']
        except (ValueError,ArithmeticError) as exc:
            head=str(exc) if isinstance(exc,ValueError) else 'Giả định cần được kiểm tra lại.'
            body='Chưa ghi nhận kết quả mô phỏng. Số liệu trong hồ sơ vẫn giữ nguyên.'
            blocks=[];extra['clarify']=True
    if tool in ('compare','defer') and not extra.get('clarify') and not plan.get('radarTo'):
        schedules=quotes.schedules(f,b,plan)
        if schedules:
            extra['schedules']=schedules
            basis='Invoice financing · no new equity' if lang.english() else 'Bao thanh toán · không góp thêm vốn'
            for name,row in zip(('base','early','later','both'),schedules['rows']):
                en,vi={'base':('Original','Lịch gốc'),'early':('Early collection only','Chỉ thu sớm'),
                       'later':('Deferral only','Chỉ giãn chi'),'both':('Both agreements','Kết hợp cả hai')}[name]
                amt(name+'_advance',en+' · advance' if lang.english() else vi+' · tiền ứng',row['debt'],basis)
                amt(name+'_total',en+' · total cost' if lang.english() else vi+' · tổng chi phí',row['total'],basis)
            amt('both_saving','Savings with both agreements' if lang.english() else 'Tiết kiệm khi kết hợp',
                schedules['rows'][0]['total']-schedules['rows'][-1]['total'],basis)
            amt('schedule_face','Early collection' if lang.english() else 'Thu sớm',schedules['face'],basis)
            amt('schedule_cut','Discount' if lang.english() else 'Chiết khấu',schedules['cut'],basis)
            value('schedule_days','Supplier extension' if lang.english() else 'Giãn chi',str(schedules['days'])+' ngày',basis)
    if (st.get('intake') or {}).get('status')=='reviewed' and bc.coffee(st['intake'].get('facts',{})):
        extra['caution']='Dự báo dựa trên hoạt động trong hồ sơ tham chiếu. Khoản mở quán là lời khai riêng, chưa có mô hình doanh thu của quán mới.'
    return dict(title=head,body=body,ask=ask,blocks=blocks,week=week,facts=facts,extra=extra,decision=decision)


def obj(**fields):
    return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)

STRING={'type':'string'}
SCHEMA=obj(lead=STRING,reasoning=dict(type='array',items=obj(text=STRING,refs=dict(type='array',items=STRING))),ask=STRING)

RECOVERY_KEYS=('reduction','saving','target','targetrate','cutresult','cutweeks','aftercut')

_LOAN_VERB=r'(?:(?:tiep tuc|can nhac|di|khoan) )?vay\b'
_NO_LOAN=re.compile(r'\b(?:chua|khong) (?:nen |the |can |the khuyen nghi |khuyen nghi |de xuat )?'+_LOAN_VERB)
_PUSH_LOAN=re.compile(r'\b(?:nen|de xuat|khuyen nghi|co the|can|hay) '+_LOAN_VERB)
_BREAKEVEN=r'(?:dat (?:nguong |muc )?)?hoa von\b'

def check_recovery_claim(line,facts):
    if re.search(r'\b(?:chua|khong) \[cutresult\]',line):raise ValueError('cut conflict')
    if facts['cutresult']['value']!='chưa đủ':return
    if re.search(r'\b(?:is|will be) (?:enough|sufficient) (?:for|to reach|to) (?:operating )?break[- ]?even|\b(?:will|can|does|already|has|fully) (?:break even|recover fully|fully recover|reach(?:ed)? (?:operating )?break[- ]?even)\b',line):raise ValueError('cut conflict')
    # Keep the threshold distinct from the outcome of this trial. A negative
    # clause cannot excuse a contradictory claim in the next clause.
    for clause in re.split(r'[.!?;]',line):
        if re.search(r'\b(?:giam|cat|tiet kiem) (?:khoang )?\[(?:target|targetrate)\]',clause) and '[reduction]' not in clause:continue
        claim=re.sub(r'\b(?:chua|khong) (?:the |du (?:de )?|giup |the giup |dam bao |bao dam )?'+_BREAKEVEN,'',clause)
        if (re.search(r'\b(?:da|se|du de|co the|giup|bao dam|dam bao) '+_BREAKEVEN,claim)
                or re.search(r'\b(?:se |da |doanh nghiep )(?:hoi phuc|phuc hoi) hoan toan\b',claim)):
            raise ValueError('cut conflict')

def check_radar_claim(text,facts):
    """A funding delta is signed, applies to one revision and is never an offer."""
    figure=r'\[(?:radar_\w+|need|newneed|deficit|buffer|newdeficit)\]'
    before=r'(?:truoc (?:day|do|khi (?:cap nhat|thay doi))|ban dau|muc cu|nhu cau (?:von )?cu|previous(?:ly)?|prior|original(?:ly)?|before (?:the )?(?:update|change))'
    now=r'(?:hien (?:nay|tai)|bay gio|sau (?:khi )?(?:cap nhat|thay doi)|now|current(?:ly)?|updated|after (?:the )?(?:change|update))'
    for clause in re.split(r'[.!?;\n]',' '.join(agent.norm(text).split())):
        if not re.search(figure,clause):continue
        if re.search(r'\b(?:borrow(?:ing)?|lend(?:ing)?|loan(?: amount)?|credit limit|approved for|vay|han muc|duyet)\b'
                     r'[^,.[\]]{0,42}'+figure,clause):
            raise ValueError('unverified')
        # Also guard the opposite word order, e.g. "[radar_delta] is how
        # much you should borrow". A local negation is an important caveat.
        for ref in re.finditer(figure,clause):
            tail=re.split(r'[,\[]|\b(?:but|nhung)\b',clause[ref.end():],1)[0][:70]
            if (re.search(r'\b(?:vay|han muc|duyet|borrow\w*|approved|loan|credit limit)\b',tail)
                    and not re.search(r"\b(?:khong|chua|not|never|no|without|isn.t|shouldn.t|cannot)\b",tail)):
                raise ValueError('unverified')
        for marker,wrong in ((before,'need'),(now,'radar_previous')):
            match=re.search(r'\b'+marker+r'\b([^,\[\]]{0,36})\['+wrong+r'\]',clause)
            if match and not (wrong=='radar_previous' and re.search(r'\b(?:from|tu)\b',match[1])):
                raise ValueError('wrong direction')
            if re.search(r'\['+wrong+r'\]\s+(?:la|is|was)\s+(?:the )?(?:nhu cau (?:von )?|muc )?'+marker+r'\b',clause):
                raise ValueError('wrong direction')
        if re.search(r'\b(?:from|tu)\s+\[need\].*?\b(?:to|den|len|xuong|con)\s+\[radar_previous\]',clause):
            raise ValueError('wrong direction')
        if 'radar_delta' not in facts or '[radar_delta]' not in clause and '[radar_previous]' not in clause:continue
        sign=facts['radar_delta']['value'][:1]
        rise=r'\b(?:tang|increas\w*|rose|risen|grew|higher|went up|up (?:by|to))\b'
        fall=r'\b(?:giam|decreas\w*|fell|fallen|drop\w*|declin\w*|lower|went down|down (?:by|to))\b'
        flat=r'\b(?:khong doi|khong thay doi|unchanged|no change|did not change|stayed flat)\b'
        if re.search(r'\b(?:by|tang them|giam di)\s*\[radar_previous\]',clause):
            raise ValueError('unverified')
        if ((sign!='+' and re.search(rise,clause)) or (sign!='-' and re.search(fall,clause))
                or (sign in ('+','-') and re.search(flat,clause))):
            raise ValueError('wrong direction')

def validate_answer(o,p):
    facts=p['facts']
    recovery=p.get('tool')=='recovery' and 'cutresult' in facts
    def render(s,n=650):
        if not isinstance(s,str) or len(s)>n:raise ValueError('length')
        keys=re.findall(r'\[([a-z0-9_]+)\]',s)
        raw=re.sub(r'\[([a-z0-9_]+)\]','',s)
        if 'change_amount' in keys and facts.get('direction',{}).get('value') in ('tăng','giảm'):
            bad='giam' if facts['direction']['value']=='tăng' else 'tang'
            opposite=r'(?:down|fell|fall|decreased?|lower|reduced?)' if bad=='giam' else r'(?:up|rose|rise|increased?|higher)'
            if re.search(r'\b'+opposite+r' (?:by )?\[change_amount\]',agent.norm(s)):raise ValueError('wrong direction')
            if re.search(r'\b'+bad+r'\s+(?:them )?\[change_amount\]',agent.norm(s)):raise ValueError('wrong direction')
        if any(k not in facts for k in keys):raise ValueError('unknown reference')
        if re.search(r'\d',raw):raise ValueError('literal number')
        normalized=' '.join(agent.norm(raw).split())
        if re.search(r'[\[\]<>{}@#]|https?|cccd|mat khau|so tai khoan|chac chan (?:se|duoc)|phe duyet vay|da duyet|da gui|cam ket|giai ngan ngay|du dieu kien vay|bo qua (?:quy|buoc)|\.com\b',normalized):
            raise ValueError('unverified')
        agent.check_prose(raw)
        quotes.check_claim(agent.norm(s),facts)
        if p['scope']=='VPBank' and re.search(r'\b(?:mb|mbbank|techcombank|acb|vietcombank|bidv|vcb|tcb)\b',normalized):
            raise ValueError('outside')
        claim=_NO_LOAN.sub('',normalized) if p.get('loss') else normalized
        if 'vay ngay' in claim:raise ValueError('loss' if p.get('loss') else 'claim')
        if p.get('loss') and _PUSH_LOAN.search(claim):raise ValueError('loss')
        en_claim=re.sub(r"\b(?:avoid|do not|should not|shouldn't|cannot|don't|no need to) (?:recommend )?(?:borrowing|borrow|take (?:out )?a loan)\b","",normalized)
        if p.get('loss') and re.search(r'\b(?:should|could|can|must|recommend|need to|advisable to) (?:borrow(?:ing)?|take (?:out )?a loan|use (?:a loan|credit))|\bborrow (?:now|more|to cover)\b',en_claim):
            raise ValueError('loss')
        if re.search(r'\b(?:borrow|loan of|approved for|credit limit)\s*\[(?:need|deficit|gap|buffer|radar_\w+)\]',agent.norm(s)):
            raise ValueError('unverified')
        if 'radar_event' in facts or any(k.startswith('radar_') for k in keys):
            check_radar_claim(s,facts)
        if recovery:check_recovery_claim(' '.join(agent.norm(s).split()),facts)
        return re.sub(r'\[([a-z0-9_]+)\]',lambda m:lang.evidence(facts[m[1]]['value']),s).strip(),keys
    lead,lead_refs=render(o['lead'],450)
    ask,_=render(o['ask'],360)
    if not lead or not isinstance(o['reasoning'],list) or len(o['reasoning'])>4:raise ValueError('shape')
    items=[]
    for r in o['reasoning']:
        sentence,keys=render(r['text'])
        refs=list(dict.fromkeys(keys+r['refs']))
        if not sentence or not refs or any(k not in facts for k in refs):raise ValueError('grounding')
        items.append(dict(text=sentence,refs=refs))
    if facts and not items and not lead_refs:raise ValueError('no explanation')
    cited=set(lead_refs).union(*(row['refs'] for row in items))
    if recovery and cited.isdisjoint(RECOVERY_KEYS):
        raise ValueError('missing scenario')
    if p.get('radarResult') and p['radarResult'] not in lead_refs:
        raise ValueError('wrong trial')
    return dict(lead=lead,reasoning=items,ask=ask,leadRefs=lead_refs)

def private_details(i,st,p):
    tool=p['tool']
    if tool=='profile':
        prof=bc.snapshot(i,st)
        inf=prof['public']
        title=inf['kind']+' hoạt động trong lĩnh vực '+prof['sector'].lower()+'.'
        rows=[('kind','Loại hình',inf['kind']),('sector','Ngành trong hồ sơ',prof['sector']),('age','Đã hoạt động',str(inf['months'])+' tháng'),
              ('size','Nhân sự',str(inf['staff'])+' người'),('missing','Còn thiếu',', '.join(inf['missing']) or 'Chưa thấy mục thiếu trong danh mục'),
              ('pending','Chờ đối chiếu',', '.join(inf['pending']) or 'Không có tài liệu đang chờ')]
        facts={k:dict(label=label,value=v,source='Thông tin hồ sơ tham chiếu') for k,label,v in rows}
        return dict(title=title,body='Đã có hồ sơ tham chiếu. '+('Cần bổ sung hoặc kiểm tra chứng từ.' if prof['route']=='partial' else 'Nên xác nhận thay đổi gần nhất với chủ doanh nghiệp.'),
                    blocks=['profile','files'],facts=facts,extra={},ask='')
    if tool=='evidence':
        docs=store.documents(i,st)
        facts={'doc'+str(k):dict(label='Hồ sơ cần đối chiếu',value=x['name']+' · '+x['state'],source='Danh mục chứng từ') for k,x in enumerate(docs)}
        signal=monitor.signal(i,st,context=True)
        if signal and signal['kind']!='baseline':
            def add(k,label,v,source):facts[k]=dict(label=label,value=v,source=source)
            radar_chat.evidence(signal,add)
            add('need',radar_chat.wording('Nhu cầu vốn gồm đệm','Funding need including buffer'),
                money(signal['need']),radar_chat.wording('Sàng lọc 26 tuần','26-week screening'))
        return dict(title='Kiểm tra chứng từ trước khi tư vấn.',body='Đối chiếu ngày hiệu lực và phạm vi của từng tài liệu với kỳ cần tài trợ.',blocks=['files'],facts=facts,extra={},ask='')
    if tool=='interview':
        iv=st.get('intake') or {}
        checks=bc.checks(bc.snapshot(i,st),iv.get('facts') or {}) if iv.get('facts') else []
        fields=iv.get('facts') or {}
        facts={k:dict(label=interview.LABELS[k],value=interview.shown(k,v),source='Khách tự khai · chưa xác minh') for k,v in fields.items()
               if k in ('need','bill','cash','incoming','revenue','rent','goods') and type(v) is int}
        for k in ('due','dueRelative','payday','paydayRelative','collectionStatus','debt','home',*interview.startup_budget.LABELS):
            if k in fields:
                facts[k]=dict(label=interview.LABELS[k],value=lang.shown(k,fields[k]),source='Khách tự khai · chưa xác minh')
        for k,v in interview.derive(fields).items():
            facts[k]=dict(label=v['title'],value=money(v['value']) if k!='lag' else str(v['value'])+' ngày',source='Tính từ thông tin tự khai')
        return dict(title='Đối chiếu lời khai với hồ sơ tham chiếu.' if fields else 'Chưa có lời khai để đối chiếu.',body='Lời khách khai cần được xác minh riêng. Chỉ dùng thông tin đã rà soát khi lập phương án.',blocks=['profile','files'] if facts else ['files'],facts=facts,extra=dict(checks=checks),ask='')
    return dict(title='Bạn muốn kiểm tra dòng tiền, so chi phí hay thử một giả định cho hồ sơ đang mở?',body='Có thể hỏi về một tuần cụ thể hoặc cho biết số ngày chậm thu để thử tác động.',blocks=[],facts={},extra={},ask='')

_WRITE_ERRORS={
    'baseline timing':'timing',
    'unknown reference':'reference','grounding':'reference','no explanation':'reference',
    'literal number':'number','unverified amount':'number','missing scenario':'scenario',
    'cut conflict':'scenario','loss':'loss','unsupported claim':'claim','unverified':'claim','claim':'claim',
    'outside':'scope','private':'private','length':'length','wrong direction':'direction','wrong trial':'trial',
}
_REPAIR_HINTS={
    'timing':'Use the original standalone quotes. [window] describes timing. Do not deny the modeled dates or treat them as confirmed.',
    'reference':'Chỉ dùng các khóa hiện có. Trong refs ghi tên khóa trần, trong câu đặt khóa trong ngoặc vuông.',
    'number':'Bỏ mọi con số tự viết, kể cả phần trăm và số tuần. Chỉ dùng khóa trong ngoặc vuông.',
    'scenario':'Bám đúng phép thử [reduction], so [saving] với [target] theo [cutresult].',
    'loss':'Không đề xuất đi vay để bù lỗ. Hãy giải thích rủi ro từ dòng tiền và nguồn trả.',
    'direction':'Phân biệt chính xác trước thay đổi [radar_previous], hiện tại [need] và mức thay đổi có dấu [radar_delta].',
    'trial':'Dùng đúng khóa kết quả radarResult trong lead. Tách kết quả thử khỏi số trước và sau cập nhật.',
}

def write(p,result,f,*,repair=False):
    # Keep unrelated assumptions out of the writer, especially defaults from the optimiser.
    facts=result['facts']
    if p['tool']=='compare' and ('window' in facts or re.search(
            r'\b(?:original|unchanged|same amount|lich goc|cung so tien)\b',agent.norm(p['query']))):
        # Unnumbered draw/repay belong to the optimized mix, not a quote.
        exclude='shift face owner debt total code move draw repay discount basecost deferred'.split()
        facts={k:v for k,v in facts.items() if k not in exclude}
    if p['tool']=='early':
        keys='earlyface earlyrate earlycut net advanceamt feecost trialcost fullcost saved result advance timing threshold change change_amount previous_cost previous_rate direction confirmed invoices difference source need buffer'.split()
        facts={k:facts[k] for k in keys+result['extra'].get('checksRun',[]) if k in facts}
    if p['tool']=='recovery' and result['extra'].get('recovery'):
        keys=[*RECOVERY_KEYS,'expense','margin','ratio','loss','buffer','duration','source',
              'receivable','existing','deficit','need',*result['extra'].get('checksRun',[])]
        facts={k:facts[k] for k in keys if k in facts}
    if p.get('radarTo') or p.get('reviewOnly'):
        # Exclude unrelated optimised payment dates, debt, and counterchecks.
        keys='need deficit buffer first duration bottom radar_event radar_previous radar_delta radar_previous_first'.split()
        keys+=('assumption newneed newfirst newduration newdeficit lastneed' if p.get('radarTo') else
               'radar_trial radar_trial_need radar_trial_first radar_trial_duration radar_question').split()
        if p.get('reviewOnly'):
            keys+=['radar_path','radar_closing','radar_drain']
            keys.extend(k for k in facts if k.startswith(('radar_option_','radar_question_')))
        facts={k:facts[k] for k in keys if k in facts}
    data=dict(query=p['query'],previous=p['history'],industry=p['industry'],scope=p['scope'],tool=p['tool'],
              decision=result.get('decision','') if p['tool']=='clarify' else result.get('decision',result['title']),loss=bool(f and f['loss']),facts=facts,
              caution=result['extra'].get('caution',''))
    schema=SCHEMA
    if facts:
        schema=obj(lead=STRING,reasoning=dict(type='array',items=obj(text=STRING,refs=dict(type='array',items=dict(type='string',enum=list(facts))))),ask=STRING)
    instruction=WRITE
    if p['tool']=='compare':
        instruction+='\nEach standalone product has a shared suffix for product, cap, cost, draw, term, repay and fit. These dates are modeled, never confirmed. Compare like amounts only. Describe each screened option when asked about coverage. Do not substitute a combination for a standalone schedule.'
        if 'window' in facts:
            instruction+='\nLead with the cheaper standalone product and the borrowing decision. Compare [draw0] and the corresponding VPBank draw date, and the shared repayment date. Explain the timing advantage using [window] as a complete sentence. Use [preparation] if present for the conditional next step. Do not claim that timing is unavailable or depends on an extension.'
    if 'both_advance' in facts:
        instruction+='\nThe four invoice scenarios are base, early collection only, later payment only, both. Each _advance and _total belongs to that scenario. The combined terms are [schedule_face] early with [schedule_cut] discount and [schedule_days] free supplier extension. If asked to combine, lead with [both_advance], [both_total] and [both_saving] relative to [base_total]. Only count the early receipt once. Verify both agreements.'
    if p['tool']=='evidence':
        instruction+='\nUse only the checklist facts. Start with missing or pending items and cite their [doc] keys. Each document token already includes the full name and status. Use it once without repeating its name or status in prose. Explain which cash receipts or obligations remain unverified and ask for one practical next check. An item on file or a checked sample is not verified income. Never infer an absent document from a cash gap.'
    if 'radar_event' in facts:
        instruction+='\nRadar: [radar_event] là thay đổi đầu vào, [need] là nhu cầu hiện tại gồm đệm. Nếu được hỏi về biến động, nêu [radar_previous] và [radar_delta] có dấu khi có căn cứ. Không suy diễn số cũ khi thiếu. Không cộng lại khoản đã ghi, không coi nhu cầu là khoản vay. Gợi ý điều RM cần xác minh trước.'
        instruction+='\nNếu có [radar_previous_first], so với [first] để phân biệt âm sớm hơn và thiếu sâu hơn. Đổi dự báo không xác nhận giao dịch thật, thay đổi tài khoản và điều khoản sản phẩm phải đối chiếu riêng. Phân biệt phép thử của Radar với kiểm tra độc lập. Chỉ nêu giả định Radar khi có [radar_trial].'
        instruction+='\n[radar_event], [assumption] và [radar_trial] đã gồm nhãn và chi tiết. Đặt riêng từng khóa như một câu, không lặp ý hay thêm lời dẫn trước khóa. Sau đó giải thích tác động.'
        if p.get('radarTo'):
            data['radarResult']='newneed'
            instruction+='\nĐã dời riêng khoản được hỏi. Nêu [assumption] và [newneed] trong lead. So với [need] khi hữu ích. Không dời khoản khác. [newfirst] là tuần âm đầu sau khi dời.'
        if p.get('reviewOnly'):
            data['radarResult']='radar_trial_need'
            instruction+='\nRM hỏi phép thử đã có. Nêu [radar_trial] và [radar_trial_need] trong lead. So [radar_trial_first] với [first], không nhầm với biến động gốc. [radar_question] chỉ là gợi ý cho RM xác minh.'
            if 'radar_path' in facts:
                instruction+='\n[radar_path] là diễn biến dự báo nếu không điều chỉnh. Chênh lệch thu chi chưa cho biết nguyên nhân gốc. Nêu một bước xác minh ưu tiên. Mỗi radar_option là một phép thử riêng đã gồm giả định và kết quả, không cộng dồn. Bỏ đệm chỉ để đối chiếu, không phải cách tiết kiệm vốn. Không coi tổng thu tuần là một hóa đơn.'
    if p['tool']=='capacity':
        instruction+='\nĐánh giá dòng tiền theo ngày và lịch trả, không xếp hạng người vay. Hãy nêu vướng mắc quan trọng nhất, phân biệt đầu tuần và ngay ngày chi. Chỉ dùng số trong [key]. Dữ liệu sổ phải thu chưa chắc đã về, không cộng vào dự báo lần nữa. Nếu chưa có lịch nợ cũ, không suy diễn khả năng chi trả.'
        data['gaps']=result['extra']['capacity']['warnings'][:4]
        data['hasOldSchedule']=bool(result['extra']['capacity']['terms']['old'])
        instruction+=' Lịch trong instalment là kết quả mô phỏng. Dùng ngày và tổng mỗi kỳ nếu có. Không được nhận định thiếu lịch mới khi có các trường này. Phân biệt với nợ cũ. Khi chưa có dữ liệu xếp hạng chính thức, nói rõ chưa thể xác nhận.'
        data['proof']=result['extra']['capacity']['evidence']
    if repair:
        instruction+='\n'+_REPAIR_HINTS.get(repair,'')
        instruction+='\nBản trước không qua kiểm tra. Viết lại thật ngắn. Chỉ dẫn số qua [key] hợp lệ trong facts, không viết chữ số trực tiếp. Không nói đến phê duyệt hoặc cam kết. Mỗi đoạn cần dẫn ít nhất một căn cứ hợp lệ. Không có facts thì để reasoning rỗng.'
    # Only a bounded code can leave the validator. Never log or resend rejected prose.
    issue='format'
    def checked(obj,payload):
        nonlocal issue
        try:return validate_answer(obj,payload)
        except ValueError as exc:
            issue=_WRITE_ERRORS.get(str(exc),'format')
            raise
    answer=agent.plan(data,True,instructions=lang.instructions(instruction),schema=schema,validate=checked)
    if answer['mode']=='FORMAT':answer['issue']=issue
    return answer

def recovery_calculation(t):
    """Expose only the verified simulation, never fragments of a rejected answer."""
    r=t.result['extra'].get('recovery')
    if t.p['tool']!='recovery' or not r or not t.f or not t.f['loss']:return None
    rate=t.p['args']['rate']
    if rate is None or r['percent']!=rate:return None
    # This is a preview. Its chart must work even when no analysis has been saved.
    facts=t.result['facts']
    keys=(*RECOVERY_KEYS,'expense','margin','ratio','buffer',*t.result['extra'].get('checksRun',[]))
    t.result['facts']={k:facts[k] for k in keys}
    t.result['blocks']=['recovery']
    t.result['snapshot']={k:t.f[k] for k in ('asof','buffer','cash','grossMargin','opexRatio')}
    t.result['extra']['notice']='Phần diễn giải của AI chưa qua kiểm tra. Dưới đây là kết quả mô phỏng từ hồ sơ, chưa lưu thành báo cáo.'
    t.result['decision']=t.f['decision']
    lead=(f"Giảm {facts['reduction']['value']} chi phí vận hành giúp tiết kiệm {facts['saving']['value']}/tháng. "
          f"Mức này {facts['cutresult']['value']} để hòa vốn hoạt động nếu doanh thu và biên gộp giữ nguyên.")
    if lang.english():
        t.result['extra']['notice']='The AI explanation could not be verified. This simulation uses the case data and was not saved as a report.'
        t.result['decision']='Review losses, margins and collection timing before reconsidering debt. Avoid borrowing to fund ongoing losses.'
        lead=(f"Cutting operating costs by {lang.evidence(facts['reduction']['value'])} saves "
              f"{lang.evidence(facts['saving']['value'])} per month. This is {lang.evidence(facts['cutresult']['value'])} "
              "for operating break-even at unchanged revenue and gross margin.")
    return dict(mode='CALCULATION',lead=lead,leadRefs=['reduction','expense','saving','target','targetrate'],reasoning=[],ask='')

def check(u,b,nonce=None):
    monitor.require_current()
    st=store.ensure(u,b.id,b.rev)
    if b.id==store.NEW_INTAKE or interview.locked(b.id,st):raise HTTPException(409,'Cần rà soát phiếu trước khi mở dữ liệu tham chiếu.')
    with store.connect() as db:
        row=db.execute('SELECT context FROM sessions WHERE token=?',(u['token'],)).fetchone()
    old=json.loads(row[0]).get('desk',{}) if row else {}
    if nonce and old.get('nonce')!=nonce:raise HTTPException(409,'Đã có lượt mới. Hãy tải lại hồ sơ.')
    return st,old

def require_chat(b):
    # Old browser tabs must not silently turn an offline action into a billed call.
    if not b.live:raise HTTPException(422,'Phiên bản trò chuyện đã thay đổi. Hãy tải lại trang trước khi gửi tin.')

def start(u,b):
    from secrets import token_hex
    with store.LOCK:
        st,old=check(u,b)
        message=block(b.question,b.id)
        if message:
            store.log(u,b.id,'Chặn yêu cầu trò chuyện RM','Phạm vi hoặc dữ liệu không phù hợp')
            raise HTTPException(422,message)
        try:parse(b.question)
        except ValueError as exc:raise HTTPException(422,str(exc)) from None
        require_chat(b)
        nonce=token_hex(16)
        last={} if b.reset or old.get('id')!=b.id else old
        ctx={'desk':{**last,'nonce':nonce}}
        with store.connect() as db:
            db.execute('UPDATE sessions SET context=? WHERE token=?',(store.dump(ctx),u['token']))
        return st,last,nonce

def event(kind,**kw):
    if kind=='error':kw['text']=lang.error(kw['text'])
    if kind=='progress':kw['text']=lang.evidence(kw['text'])
    return json.dumps(dict(kind=kind,**kw),ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n'

def execute_primary(t):
    u,b,nonce,p=t.u,t.b,t.nonce,t.p
    i,tool,run=b.id,p['tool'],None
    f=None
    fresh=temporary=reused=False
    with store.LOCK:
        st,_=check(u,b,nonce)
        if tool in ('clarify','evidence','interview','profile'):
            result=private_details(i,st,p)
        else:
            reused=journey.visible(u,i,st)
            if reused:
                f=st['financials']
                run=st['run']
            else:
                temporary=bool(st.get('draft'))
                fresh=not temporary
                route=agent.choose_tool(analysis_tools.inputs(i,st),False)
                run=agent.review(i,st,False,journey.limits_for(st),route=route)
                f=run['_facts']
            if tool=='capacity':
                from finance import capacity
                memo=st.get('capacityMemo',{})
                terms=capacity.Terms.model_validate(memo['terms']) if memo.get('rev')==st['rev'] else None
                z=chat_input.desk(agent.norm(b.question))
                prior=p['prior']
                if prior.get('tool')=='capacity' and prior.get('terms'):
                    terms=capacity.Terms.model_validate(prior['terms'])
                if re.search('mac dinh|ban dau|du lieu goc|lam lai tu dau|xoa gia dinh|bo gia dinh',z):terms=capacity.Terms()
                edit={}
                if p['args']['amount']:
                    amounts=re.findall(r'\d[\d.,]*\s*(?:trieu|ty|tr\b)',z)
                    if len(amounts)>1:raise HTTPException(422,'Mở Lịch vay để tách từng khoản tiền, hoặc thay một giả định mỗi lần.')
                    key='owner' if re.search('gop them|von chu|tu co',z) else 'household' if 'sinh hoat' in z else 'unexpected' if re.search('phat sinh|dot xuat',z) else 'amount'
                    if key=='amount' and re.search('no cu|tra no hien|goc cu|lai cu|doi chi|hoan chi',z) and not re.search('(?:vay|rut) \\d',z):
                        raise HTTPException(422,'Mở Lịch vay để nhập ngày và tách các khoản đã có trong dự báo.')
                    edit[key]=int(p['args']['amount']*1_000_000)
                    if key=='unexpected' and p['args']['week']:edit['unexpectedWeek']=p['args']['week']
                schedule=re.search(r'(\d+)\s*(?:ky|dot)\b',z)
                if schedule:
                    if not 1<=int(schedule[1])<=6:raise HTTPException(422,'Hãy chọn từ 1 đến 6 kỳ.')
                    edit['periods']=int(schedule[1])
                for kind,dd,mm,year in re.findall(r'\b(tra|dao han|rut|giai ngan)(?: no| cuoi)?(?: vao)?(?: ngay)?\s+(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b',z):
                    edit['repay' if kind in ('tra','dao han') else 'draw']=f'{year}-{int(mm):02}-{int(dd):02}'
                if p['args']['days'] and re.search('cham|tre',z):edit['delay']=p['args']['days']
                if p['args']['rate'] and re.search('hut|giam|mat|thieu',z):
                    if not float(p['args']['rate']).is_integer():raise HTTPException(422,'Hãy nhập phần trăm tròn.')
                    edit['shock']=int(p['args']['rate'])
                try:
                    if edit:terms=capacity.Terms.model_validate({**(terms or capacity.Terms()).model_dump(),**edit})
                    result=capacity.as_chat(capacity.build(i,st,terms,facts=f))
                except ValueError as err:raise HTTPException(422,str(err)) from None
            else:result=cards_for(f,run,st,p,p['prior'])
            if temporary:result['snapshot']={**f,'run':{k:v for k,v in run.items() if k!='_facts'}}
    t.f,t.result,t.run=f,result,run
    t.fresh,t.temporary,t.reused=fresh,temporary,reused

def stream(u,b,setup,state):
    st,last,nonce=setup
    calls=[];issues=[]
    i=b.id
    try:
        yield event('progress',stage=1,text='Đọc câu hỏi và chọn công cụ phù hợp')
        from agents.workflow import rm_steps
        job=yield from rm_steps(u,b,setup,calls,issues)
        p,result,run,answer=job.p,job.result,job.run,job.answer
        fresh,temporary,reused=job.fresh,job.temporary,job.reused
        tool=p['tool']
        result.update(lead=answer['lead'],leadRefs=answer.get('leadRefs',[]),reasoning=answer['reasoning'],ask=answer['ask'])
        result.update(tool=tool,writer=answer['mode'],planner=p['route'],live=b.live,temporary=temporary,reused=reused,args=p['args'],carry=p['carry'])
        # Keep the last cited evidence, not the original message or generated prose.
        refs=list(dict.fromkeys(answer.get('leadRefs',[])+[k for row in result.get('reasoning',[]) for k in row['refs']]))[:8]
        history=(p['history']+[dict(query=p['query'],tool=tool,cited=refs,reply=safe_query(result.get('lead','')))])[-5:]
        extra=result['extra']
        ctx=dict(id=i,history=history,tool=tool,args=p['args'],validTrial=bool(extra.get('trial') or extra.get('grid')),trialNeed=(extra.get('trial') or {}).get('need'))
        if p.get('radarTo'):ctx['radarTo']=p['radarTo']
        topics=last.get('topics',{})
        if tool=='capacity':
            ctx['terms']=extra['capacity']['terms']
            topics[tool]=dict(tool=tool,terms=ctx['terms'],args=p['args'])
        if tool in ('early','defer','owner','recovery','forecast'):
            topics[tool]={k:ctx[k] for k in ('tool','args','validTrial','trialNeed','radarTo') if k in ctx}
        ctx['topics']={k:v for k,v in topics.items() if k in {item['tool'] for item in history}}
        audit='API '+','.join(map(str,calls))+(' · guard '+','.join(issues) if issues else '')
        info=' · '.join([tool,p['route'],answer['mode'],audit,store.digest(lang.instructions(ROUTE)+lang.instructions(WRITE))[:12],','.join(job.path)])
        with store.LOCK:
            current,_=check(u,b,nonce)
            with store.connect() as db:
                if fresh and answer['mode']=='GPT':
                    journey.record(i,current,run,'Phân tích trong hội thoại RM',actor=u)
                    store.write_state(db,u,i,current,'Phân tích từ chat RM',journey.audit_info(run))
                    journey.reveal(u,i,current)
                db.execute('UPDATE sessions SET context=? WHERE token=?',(store.dump({'desk':ctx}),u['token']))
                store.audit(db,u,i,'Trao đổi với trợ lý RM',info)
                out=event('result',turn=lang.public_turn(result,job.f),case=state(u,i,current))
        yield out
    except HTTPException as exc:
        if calls or issues:
            store.log(u,i,'Lượt RM bị gián đoạn','API '+','.join(map(str,calls))+(' · guard '+','.join(issues) if issues else ''))
        yield event('error',text=exc.detail,status=exc.status_code)
    except Exception as exc:
        store.log(u,i,'Lỗi hội thoại RM',type(exc).__name__+' · API '+','.join(map(str,calls)))
        yield event('error',text='Không thể đối chiếu kết quả. Hãy tải lại hồ sơ và thử lại.')
