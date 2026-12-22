"""Non-declaring interview turns. Never assign a fact from a customer's question."""
from pathlib import Path
from datetime import date,timedelta
import re
from agents import agent
from intake import business_context as bc, interview_ai as ai
from database import store
from finance.engine import ALIASES,money,vn

SYSTEM=(Path(__file__).resolve().parents[1]/'prompts/customer-answer.vi.md').read_text(encoding='utf8')
SCHEMA=dict(type='object',additionalProperties=False,properties={'reply':{'type':'string'}},required=['reply'])
INTENTS={
    'hello':'Chào hỏi','thanks':'Cảm ơn','who':'Hỏi về trợ lý','help':'Hỏi cách bắt đầu',
    'identity':'Hỏi tên hồ sơ','industry':'Hỏi về hoạt động kinh doanh','more':'Hỏi cụ thể về công việc',
    'source':'Hỏi nguồn thông tin','age':'Hỏi thời gian hoạt động','staff':'Hỏi quy mô nhân sự',
    'docs':'Hỏi về giấy tờ','file':'Hỏi cách dùng sao kê','profile':'Hỏi thông tin đã biết',
    'why':'Hỏi lý do cần thông tin','explain':'Muốn giải thích dễ hiểu hơn','recall':'Muốn xem lại lời khai',
    'gap':'Hỏi phần còn thiếu','schedule':'Hỏi về lịch thu chi','risk':'Hỏi về một giả định',
    'repeat':'Hỏi lại nội dung đang trao đổi','correction':'Muốn sửa lời khai','question':'Hỏi thêm trong khi trao đổi',
    'b2b':'Hỏi nghĩa của dịch vụ cho doanh nghiệp','privacy':'Hỏi về quyền xem dữ liệu',
    'amount':'Hỏi số tiền đã khai','mismatch':'Phản hồi thông tin chưa đúng','approval':'Hỏi phạm vi tư vấn',
    'ack':'Xác nhận đã hiểu','proof':'Hỏi về căn cứ khoản thu','deposit':'Hỏi về tiền đặt cọc',
    'clarifyAmount':'Hỏi lại một số tiền','purposeRecall':'Hỏi mục đích đã kể','noLoan':'Chưa muốn vay','worry':'Chia sẻ điều đang lo',
    'missing':'Hỏi thông tin còn thiếu','confused':'Muốn làm rõ ý vừa nói','manual':'Xin tiếp tục trao đổi'
}
WAY={
    'purpose':'Biết bạn cần tiền cho việc gì, mình mới biết nên tính khoản nào trước. Chẳng hạn, tiền lương đến hạn có thể cần ngay, còn tiền mua thêm thiết bị có thể đợi.',
    'need':'Số muốn vay là dự tính của bạn. Mình sẽ so với số còn thiếu sau khi trừ tiền bạn có thể dùng. Bạn chưa cần chốt số vay ngay.',
    'cash':'Mình chỉ cần biết phần bạn có thể dùng cho đợt chi này. Tiền phải giữ lại để trả lương hoặc cho việc khác thì không tính vào đó.',
    'bill':'Đây là tổng tiền phải trả trong đợt này, trước khi trừ phần bạn có sẵn. Nhờ vậy mình mới tính được bạn còn thiếu bao nhiêu.',
    'due':'Đây là ngày bạn phải có tiền để chi. Mình cần so với ngày tiền về để xem có khoảng nào phải xoay tạm.',
    'incoming':'Mình muốn biết khoản nào khách hàng của bạn còn phải trả, để xem phần nào có thể dùng bù cho đợt chi này.',
    'payday':'Có khoản phải thu chưa chắc đã có tiền để chi ngay. Ngày bên mua thực sự trả tiền giúp mình kiểm tra khoản đó có về kịp không.',
    'serviceProof':'Nghiệm thu là lúc bên thuê xác nhận công việc đã hoàn thành. Nếu họ tính hạn trả từ lúc đó, ngày làm xong và ngày bắt đầu chờ thanh toán có thể khác nhau.',
    'proof':'Mình muốn phân biệt lịch trả đã được bên mua xác nhận với ngày bạn đang ước tính. Nếu mới hẹn miệng, bạn cứ nói đúng như vậy.',
    'source':'Mình cần biết ngày nhận tiền đã được bên trả xác nhận hay chỉ là dự tính. Lời hẹn miệng vẫn ghi được, nhưng cần ghi rõ mức độ chắc chắn.',
    'extensionProof':'Mình muốn biết bên bán đã thực sự cho lùi hạn chưa. Nếu họ vẫn yêu cầu trả vào ngày cũ thì khoản thu sau đó có thể không kịp bù.',
    'timing':'Mình đang so thời điểm bạn phải trả với lúc nhận được tiền. Nếu hai mốc không khớp, mình cần biết bên bán có thể chờ hay bạn còn nguồn khác.',
    'debt':'Mình chỉ cần tổng số tiền bạn đang trả nợ mỗi tháng để ước tính phần còn lại. Không cần tên người cho vay hay thông tin cá nhân.',
    'home':'Khoản bạn rút cho gia đình làm giảm phần còn lại để xoay vốn. Nếu chưa muốn nói, bạn có thể bỏ qua.',
    'revenue':'Doanh thu là tiền bán hàng hoặc làm dịch vụ trước khi trừ chi phí. Nếu bạn không ghi theo tháng, có thể bắt đầu từ một ngày điển hình.',
    'sectorCheck':'Mình muốn tách công việc cũ và hoạt động mới để tránh lấy tiền thu của bên này làm nguồn trả cho bên kia khi bạn chưa xác nhận.',
    'activity':'Biết bạn bán gì hoặc làm dịch vụ gì giúp mình hỏi đúng cách bạn thu tiền, thay vì mặc định bạn phải chờ khách trả sau.',
    'costType':'Chi phí sửa quán, mua thiết bị thường phát sinh lúc đầu. Tiền nguyên liệu và vận hành lại cần đều đặn. Tách ra sẽ dễ thấy khoản nào đang cần gấp.',
    'depositState':'Tiền khách đã đặt cọc có thể giảm phần bạn phải ứng trước. Nếu tiền cọc đã nằm trong khoản có sẵn thì mình không cộng lại.',
    'difference':'Mình đang so số bạn muốn vay với phần còn thiếu của riêng đợt chi. Khoản chênh có thể để dự phòng hoặc dùng cho một khoản khác.',
    'collectionMethod':'Mình cần phân biệt tiền nhận ngay khi bán với tiền phải đợi người mua hoặc nền tảng thanh toán.',
    'cashScope':'Số dư của một tài khoản và tổng tiền bạn dùng được có thể khác nhau. Chẳng hạn bạn còn tiền mặt hoặc phải giữ lại một khoản để trả lương.',
    'repayment':'Nếu công việc mới chưa có thu nhập ngay, mình cần biết bạn dự định dùng nguồn nào trong thời gian đầu.',
    'overhead':'Đây là các chi phí để duy trì hoạt động, như tiền thuê chỗ, lương hoặc điện nước. Bạn có thể nói từng khoản bạn nhớ.',
    'goods':'Đây là tiền mua hàng, nguyên liệu hay nhiên liệu phục vụ kinh doanh trong một tháng bình thường.',
}
VOCAB=set(agent.norm("""tại sao vì gì để làm cần hỏi biết vậy thế nói lại cho rõ hơn giải thích nghĩa là như nào giúp mình tôi bạn chị anh em chưa hiểu cách tính khoản này đó kia có được không nếu thiếu giấy tờ chứng từ tiền mặt vào ra thu chi phải trả vốn kinh doanh làm dịch vụ hợp đồng khách hàng người mua bán bên đơn đặt cọc ứng trước sau khi giao nhận xong việc nghiệm thu công trình nguyên liệu chi phí chỉ hẹn miệng chậm trễ muộn hạn thanh toán dự kiến lương mở quán nhập hàng vận hành doanh thu lợi nhuận sổ sách ghi chép phải làm sao bây giờ khó nhớ rõ có thể ước chừng được thay đổi rủi ro ảnh hưởng lo lắng băn khoăn mất bao lâu quá không đúng rồi mà sẽ tình huống khác chưa đủ bằng lời nhắn xác nhận tin nhắn hoá hóa đơn vệ sinh văn phòng nhà máy nhân viên chỗ thuê công nhân mặt bằng số dư chênh lệch chẳng hạn ví dụ nhé ạ thôi nguồn chia sẻ riêng tư tự khai gia đình trả nợ dùng ngay đã khai rồi bán chịu""").split())

def clean(z):
    z=re.sub(r'\b(?:ko|k|kh|khongg|hok|hong|hem)\b','khong',z)
    z=re.sub(r'\b(?:mk|mik|minh)\b','minh',z)
    z=re.sub(r'\b(?:kd|kinh doah|kinh doan|kinh doanh)\b','kinh doanh',z)
    z=re.sub(r'\b(?:cty|ct)\b','cong ty',z)
    z=re.sub(r'\b(?:j|gi+)\b','gi',z)
    z=re.sub(r'\b(?:dc|dk)\b','duoc',z)
    z=re.sub(r'\b(?:bn)\b','bao nhieu',z)
    z=re.sub(r'\b(?:e)\b','em',z)
    return ' '.join(re.findall('[a-z0-9]+',z))

def trade(f):
    if f.get('specialty') not in (None,'Chưa rõ'):return f['specialty'].lower()
    return (f.get('activity') or '').lower()

def business(p,f,case,intent,address='bạn'):
    current=trade(f)
    linked=not bc.is_new(p)
    alias=ALIASES.get(case) if linked else ''
    info=p.get('public',{})
    if intent=='source':
        if not linked:return 'Mình chỉ biết những gì '+address+' kể từ đầu cuộc trò chuyện này. Phiên này chưa liên kết với hồ sơ doanh nghiệp.'
        if current:return 'Phần về '+current+' là do '+address+' vừa chia sẻ. Còn ngành đăng ký mình đọc từ hồ sơ đang mở, sau khi '+address+' đồng ý đối chiếu.'
        return 'Mình đọc mục ngành nghề trong hồ sơ '+address+' đã đồng ý cho đối chiếu. Mục này chỉ ghi nhóm ngành, chưa mô tả công việc cụ thể.'
    if intent=='identity':
        if not alias:return 'Phiên này chưa liên kết với doanh nghiệp nào. Mình chỉ biết những gì '+address+' đã chia sẻ trong cuộc trò chuyện.'
        return 'Bạn đang mở hồ sơ '+alias+'. Đây là tên minh họa của '+info['kind'].lower()+' trong bộ dữ liệu mẫu.'
    if intent=='docs':
        if not linked:return 'Mình chưa có danh sách hồ sơ của bạn để biết thiếu giấy tờ nào. Bạn vẫn có thể kể nhu cầu trước, kể cả khi chưa có đủ chứng từ.'
        missing=info.get('missing',[])
        pending=info.get('pending',[])
        line=('Hồ sơ hiện còn thiếu '+' và '.join(x.lower() for x in missing)+'.' if missing else 'Hồ sơ hiện không liệt kê giấy tờ nào còn thiếu.')
        if pending:line+=' '+', '.join(pending)+' đang chờ kiểm tra.'
        return line
    if intent in ('age','staff'):
        if intent=='age' and f.get('tradingAge'):return 'Bạn nói mình đã kinh doanh được '+f['tradingAge']+'.'
        if not linked:return 'Bạn chưa chia sẻ thông tin này và mình chưa có hồ sơ liên kết để đối chiếu.'
        return ('Theo hồ sơ, bên '+address+' đã hoạt động được '+str(info['months'])+' tháng.' if intent=='age'
            else 'Hồ sơ ghi nhận bên '+address+' có '+str(info['staff'])+' người.')
    if not linked:
        if current:return 'Mình nhớ '+address+' có nhắc đến '+current+'. Mình chỉ biết phần '+address+' đã kể trong cuộc trò chuyện này.'
        return 'Mình chưa biết '+address+' đang kinh doanh gì. Đây là lần đầu mình trao đổi và mình chỉ biết những gì '+address+' chia sẻ ở đây.'
    sector=info['industry'].lower()
    if bc.coffee(f) and f.get('purpose')==bc.STARTUP:
        if f.get('relationship')==bc.CHANGED:return 'Bạn nói đang chuyển sang mở quán cà phê. Hồ sơ vẫn ghi '+sector+', nên mình sẽ tách hai hoạt động khi trao đổi.'
        return 'Hồ sơ ghi bên '+address+' làm '+sector+'. Còn việc '+address+' đang tính là mở quán cà phê. Mình chưa coi quán là nguồn thu hiện có.'
    if bc.mismatch(p,f):
        how={bc.ADDED:'làm thêm mảng ',bc.CHANGED:'đã chuyển sang '}.get(f.get('relationship'),'có nhắc tới ')
        return 'Theo lời '+address+' vừa kể, '+address+' '+how+current+'. Trong hồ sơ, ngành đăng ký vẫn là '+sector+'.'
    if current and f.get('specialty') not in (None,'Chưa rõ'):
        return 'Bạn nói bên mình làm '+current+'. Hồ sơ chỉ ghi nhóm ngành chung là '+sector+'.'
    if not p.get('category') and sector=='chưa rõ':return 'Hồ sơ chưa ghi rõ ngành nghề của bạn. Mình chưa có đủ thông tin để nói cụ thể.'
    if intent=='more':return 'Mục ngành nghề chỉ ghi nhóm ngành chung. Mình chưa thấy mô tả công việc cụ thể của '+address+'.'
    line='Theo hồ sơ, bên '+address+' làm '+sector+'.'
    if intent=='profile':return line+' Hồ sơ ghi nhận thời gian hoạt động là '+str(info['months'])+' tháng.'
    if p.get('category')=='Dịch vụ':return 'Theo hồ sơ, bên '+address+' làm '+sector+'. Mình chưa biết cụ thể bên '+address+' cung cấp dịch vụ gì.'
    return line

def profile_intent(z,previous=''):
    if re.search(r'\b(?:sao (?:ban |lai |ma )*(?:biet|co thong tin)|lay (?:thong tin|du lieu).*dau|biet .{0,28}tu dau|doc (?:o|tu) dau|can cu vao dau|dua vao dau|thong tin (?:nay |do )?(?:o|tu) dau)\b',z):return 'source'
    if re.search(r'\b(?:b2b|bi tu bi)\b.*(?:la gi|nghia|hieu|sao)',z):return 'b2b'
    if re.search(r'\b(?:co |may |bao nhieu )(?:may |bao nhieu )?(?:nhan su|nhan vien|nguoi)\b',z) and re.search(r'\b(?:bao nhieu|may)\b',z):return 'staff'
    if re.search(r'\b(?:hoat dong|kinh doanh|thanh lap|mo cua) (?:duoc |da )?(?:bao lau|may (?:thang|nam)|tu khi nao|bao nhieu (?:thang|nam))\b',z):return 'age'
    if re.search(r'(?:thieu|con can|can bo sung|con phai nop).*(?:giay to|chung tu|ho so).*(?:gi|nao|khong)|(?:giay to|ho so|chung tu).*(?:thieu gi|thieu nhung gi|thieu cai nao)',z):return 'docs'
    if re.search(r'\b(?:kinh doanh (?:cai |mat hang |nganh |nganh nghe |linh vuc )?(?:gi|nao)|nganh (?:gi|nghe|nao|trong ho so|da dang ky)|(?:lam|kinh doanh|chuyen) (?:ve )?(?:mang|linh vuc|nganh|nghe|dich vu) (?:gi|nao)|(?:lam|ban|buon ban|chuyen|cung cap) (?:cong viec |nghe |dich vu |mat hang |viec )?gi|cong viec (?:cua )?(?:toi|minh|em|chi|anh) (?:la )?gi)\b',z):
        if re.search(r'can lam gi|phai lam gi|de lam gi|giup (?:duoc )?gi|ban lam gi|co the lam gi',z):return ''
        return 'more' if 'cu the' in z else 'industry'
    if re.search(r'\b(?:toi|minh|em|chi|anh) la ai\b|(?:ten|ma) (?:cong ty|doanh nghiep|ho kinh doanh|ho so)|(?:doanh nghiep|cong ty|ho kinh doanh|ho so) (?:cua )?(?:toi |minh |em )?(?:la |ten )?(?:gi|nao)\b',z):return 'identity'
    if previous in ('industry','profile','more','identity') and re.search(r'\b(?:cu the|chi tiet|ro hon|sau hon|chinh xac|dich vu gi|con gi nua)\b',z):return 'more'
    if bc.about_profile(z) or re.search(r'(?:ban|em) (?:con |da )?(?:biet|nho|co thong tin) (?:nhung )?gi (?:ve|cua)',z):return 'profile'
    return ''

def topic(iv):
    if iv.get('follow'):return iv['asked']
    if not iv['facts'] and iv['asked']=='need' and iv.get('pendingOrigin',iv.get('origin')) in ('opening','chat','profile'):return 'purpose'
    return iv['asked']

def recap(f):
    lines=[]
    if trade(f):lines.append('Bạn có nhắc đến '+trade(f)+'.')
    if f.get('expenseDetail'):lines.append('Đợt này bạn cần chi '+f['expenseDetail'].lower()+'.')
    elif f.get('purpose') not in (None,'Chưa rõ'):lines.append('Khoản vốn lần này dành cho '+f['purpose'].lower()+'.')
    if 'bill' in f:lines.append('Bạn cần trả '+money(f['bill'])+(' vào '+vn(f['due']) if f.get('due') else '')+'.')
    elif 'due' in f:lines.append('Bạn cần tiền vào '+vn(f['due'])+'.')
    if 'cash' in f:lines.append('Bạn có thể dùng '+money(f['cash'])+'.')
    if 'need' in f:lines.append('Số bạn muốn vay là '+money(f['need'])+'.')
    if 'incoming' in f:lines.append('Bạn dự kiến thu '+money(f['incoming'])+(' vào '+vn(f['payday']) if f.get('payday') else '')+'.')
    return ' '.join(lines) or 'Mình chưa có đủ thông tin về đợt chi này. Bạn có thể kể từ việc đang cần tiền nhất.'

def gap_answer(f):
    if 'bill' not in f and 'cash' not in f:return 'Mình chưa tính được. Cần biết tổng khoản phải trả và số tiền bạn có thể dùng cho khoản đó. Bạn chưa cần ước lượng số muốn vay.'
    if 'bill' not in f:return 'Bạn có '+money(f['cash'])+' có thể dùng. Mình còn thiếu tổng số tiền phải thanh toán trong đợt này.'
    if 'cash' not in f:return 'Mình mới biết bạn phải trả '+money(f['bill'])+'. Cần trừ phần tiền bạn có thể dùng ngay để biết còn thiếu bao nhiêu.'
    gap=max(0,f['bill']-f['cash'])
    if not gap:return 'Theo số bạn vừa cho biết, tiền sẵn có đủ trả riêng khoản '+money(f['bill'])+' này. Mình chưa tính các nghĩa vụ khác.'
    return 'Riêng đợt này bạn còn thiếu '+money(gap)+'. Mình lấy '+money(f['bill'])+' phải trả trừ '+money(f['cash'])+' sẵn có. Con số này chưa tính khoản tiền sắp về hay dự phòng.'

def timing(f,z):
    if not all(k in f for k in ('payday','due')):return 'Mình cần biết cả ngày phải chi và ngày dự kiến thu mới so được hai mốc. Mình chưa thay đổi ngày nào trong phiếu.'
    delay=re.search(r'\b(?:cham|tre|muon|lui)(?: hon| them)? (\d{1,3}) ngay\b',z)
    n=int(delay[1]) if delay else 0
    if n and re.search(r'(?:ben ban|nha cung cap|han tra|han chi|khoan chi|gian no)',z):
        return 'Mình chưa đổi hạn trong phiếu. Bạn đang muốn giả sử bên bán cho trả muộn hơn, hay bên mua chuyển tiền cho bạn chậm hơn?'
    due=date.fromisoformat(f['due'])
    if f.get('delayDays') and f.get('timing')=='Khách khai được lùi hạn':due+=timedelta(days=f['delayDays'])
    pay=date.fromisoformat(f['payday'])+timedelta(days=n)
    days=(pay-due).days
    line=('Nếu tiền về chậm thêm '+str(n)+' ngày, bạn sẽ nhận vào ' if n else 'Tiền dự kiến về ')+vn(pay.isoformat())+', '
    line+=('sau hạn chi ' if days>0 else 'trước hạn chi ')+vn(due.isoformat())+' đúng '+str(abs(days))+' ngày.' if days else 'đúng ngày phải chi. Cần kiểm tra giờ tiền về.'
    if days>0 and 'cash' in f and 'bill' in f and f['bill']>f['cash']:line+=' Nếu không có nguồn khác, lúc đó bạn còn thiếu '+money(f['bill']-f['cash'])+'.'
    if f.get('delayDays'):line+=' Mình đang giả sử bên bán đồng ý lùi hạn như bạn nói.'
    return line

def last_field(iv):
    for e in reversed(iv['events']):
        if e.get('aside'):continue
        keys=[x['key'] for x in e['edits'] if x['key'] in ai.REFS]
        return keys[0] if len(keys)==1 else None

def amount_key(z):
    return next((k for k,pat in [('cash','co san|san co|tien mat|tu co|dang co|trong tay'),('need','muon vay|xin vay|dinh vay|noi vay'),('incoming','khoan thu|se thu|khach tra|thu ve|tien ve'),('bill','phai tra|can tra|phai chi|thanh toan|tien hang|tien luong') ] if re.search(pat,z)),None)

def fact_answer(f,key):
    if key not in f:return 'Mình chưa thấy bạn chốt con số này trong cuộc trò chuyện. Mục này vẫn đang để trống.'
    return {'cash':'Bạn nói có thể dùng ','need':'Bạn muốn vay ','incoming':'Bạn dự kiến thu ','bill':'Bạn nói đợt này phải trả '}[key]+money(f[key])+'.'

def choose(iv,z,p,case,tokens):
    f=iv['facts'];a=iv.get('address') or 'bạn'
    s=clean(z);last=iv.get('aside','profile' if iv.get('origin')=='profile' else '')
    if re.fullmatch(r'(?:(?:da|em|minh|toi|anh|chi|alo) )?(?:xin chao|chao|hello|hi|helo|alo|hey|ban oi|co ai khong|chao buoi sang)(?: (?:ban|em|anh|chi|a|nhe|oi|de fuste|minh|ad|bot|shop))*',s):
        if f:return 'hello','Mình vẫn ở đây. Bạn cứ nói tiếp, những gì bạn đã chia sẻ vẫn còn trong phiếu.'
        if last=='hello':return 'hello','Mình nghe đây. Bạn cứ nhắn theo cách bạn thấy thoải mái nhé.'
        return 'hello','Chào bạn, mình là De Fuste. Mình có thể giúp bạn tính xem cần xoay bao nhiêu tiền và khi nào cần dùng.'
    if re.fullmatch(r'(?:da |vang |ok |minh |toi |em )?(?:cam on|cam on ban|cam on nhe|cam on ban nhe|thank you|thanks|cam on nhieu)(?: a| nhe| nha)?',s):
        return 'thanks','Không có gì nhé. Khi nào muốn nói tiếp, bạn cứ nhắn ở đây.'
    if re.search(r'\b(?:ban la ai|ban la (?:bot|nguoi|tro ly)|co phai (?:bot|ai|nguoi that)|may la ai)\b',s) and not tokens:
        return 'who','Mình là De Fuste, trợ lý AI hỗ trợ bạn làm rõ nhu cầu vốn và chuẩn bị thông tin cho chuyên viên. Mình không quyết định khoản vay.'
    if not tokens and re.search(r'\b(?:quay lai|hoi tiep di|tiep tuc(?: di| nhe)?$|luc nay (?:ban )?hoi gi|ban vua hoi gi|nhac lai cau hoi|dang hoi (?:den )?dau)\b',s):
        return 'repeat',iv.get('pendingPrompt') or iv['prompt']
    if not tokens and re.fullmatch(r'(?:da |vang )?(?:ok|oki|oke+|da hieu|toi hieu roi|hieu roi|roi minh hieu|dung roi|dung vay|uh|u|vang|duoc roi)(?: a| nhe)?',s) and last in ('industry','identity','more','hello','profile','help','why','explain','b2b','source'):
        return 'ack',('Mình nghe đây. Bạn cứ kể phần bạn đang vướng nhé.' if f else 'Vậy đợt này bên bạn đang cần xoay tiền cho việc gì?')
    if not tokens and re.search(r'(?:ai (?:se |duoc |co the )?(?:xem|doc|thay)|bao mat|co luu|thong tin.*gui (?:cho )?ai|du lieu.*dung (?:vao|de))',s):
        return 'privacy','Chuyên viên phụ trách thấy nội dung đã được tóm tắt sau từng lượt. Khi dùng AI trực tuyến, thông tin được lọc trước khi gửi. Bạn đừng nhập số giấy tờ hay thông tin đăng nhập.'
    if not tokens and 'sao ke' in s and re.search(r'gui|tai len|dinh kem|doc|nop|nhu nao|o dau',s):
        return 'file','Bạn có thể chọn “Đính kèm sao kê” trong khung chat để thử bằng tệp mẫu CSV, Excel hoặc PDF có chữ. Chuyên viên chỉ thấy bản tổng hợp khi bạn xác nhận chia sẻ.' if not iv.get('follow') else 'Bạn có thể đính kèm sao kê mẫu sau khi trả lời câu hỏi của chuyên viên. Bạn sẽ được xem trước bản tổng hợp.'
    if not tokens and re.search(r'can (?:tien|von).*?(?:lam gi|viec gi|chi gi|muc dich gi)|muc dich.*(?:la gi|nho khong)',s):
        purpose=f.get('expenseDetail') or f.get('purpose')
        if purpose=='Tiền lương':return 'purposeRecall','Bạn nói cần xoay tiền để trả lương kỳ này.'
        return 'purposeRecall',('Bạn nói lần này cần tiền cho '+purpose.lower()+'.' if purpose and purpose!='Chưa rõ' else 'Bạn chưa nói rõ mình định dùng tiền vào việc gì. Mình chỉ biết những gì bạn đã kể đến lúc này.')
    if not tokens and re.search(r'\b(?:khong (?:muon |dinh |can )vay|chua muon vay|khong vay nua|khong thich vay)\b',s):
        return 'noLoan','Mình hiểu. Bạn vẫn có thể xem khoản nào sắp đến hạn và tiền có về kịp không, chưa cần quyết định vay.'
    if not tokens and re.search(r'\b(?:lo qua|so qua|so khong|minh lo|toi lo|minh so|toi so|cang thang|boi roi|so se|lo khong|met qua|rat ngai)\b',s) and not re.search('phai tra|can tra|chua co|khong co',s):
        return 'worry','Mình hiểu bạn đang lo. Mình có thể cùng bạn xem khoản nào đến hạn trước và phần nào có thể chờ tiền về.'
    if not tokens and re.search(r'(?:toi|em|minh|ben toi|ban) (?:da |vua |co )*(?:noi|ke|khai|ghi|nho|bao|nhac|chia se).*(?:gi roi|nhung gi|gi vay|gi khong|gi$)|tom tat|nhac lai (?:thong tin|nhung|tat ca)|toi (?:da )?noi roi|vua noi roi|hoi (?:mai|lai hoai)|sao cu hoi|ban quen roi',s):
        if not profile_intent(s,last) and (not amount_key(s) or 'bao nhieu' not in s):return 'recall',recap(f)
    if re.search(r'\b(?:con thieu|thieu bao nhieu|can vay bao nhieu|can bao nhieu|tinh (?:giup|ho)|chenh lech|thieu may|con phai bu|can bu)\b',s) and re.search(r'bao nhieu|may trieu|tinh|con thieu tien khong|con thieu khong|chenh lech (?:nay|do)',s) and not re.search(r'giay to|ho so|chung tu|chua biet|chua ro|khong biet|nhan su|nhan vien',s):
        if not tokens:return 'gap',gap_answer(f)
    if tokens and not re.search(r'\b(?:neu|gia su|vi du|thu tinh)\b',s) and any(t['kind']=='money' for t in tokens) and re.search(r'\b(?:co phai|dung khong|phai khong|dung chu|that khong|co dung|ban bao|ban noi|duoc khong|co du|du khong|co dung la|duoc chu|khong nhi)\b',s):
        field=amount_key(s)
        if field in f:return 'clarifyAmount',fact_answer(f,field)+' Mình vẫn giữ nguyên số này.'
        return 'clarifyAmount','Mình hiểu bạn đang hỏi lại nên chưa ghi số tiền này. Nếu muốn cập nhật, bạn nói rõ đó là số phải trả, tiền có sẵn hay khoản muốn vay nhé.'
    if re.search(r'(?:kip|tre|cham|muon|truoc|sau|lech|cach nhau|khi nao|ngay nao)',s) and re.search(r'\b(?:neu|gia su|lo|thi sao|the nao|may ngay|bao lau|kip khong|kip (?:tra )?khong|cach nhau|co kip|lech nhau)\b',s) and re.search(r'khach|tien|ben mua|thu|chi|tra|han|tre|cham|muon|kip',s):
        return 'schedule',timing(f,s)
    if not tokens and re.search(r'(?:bao nhieu|may trieu|bao nhieu nhi|la may|nho khong)',s) and amount_key(s) and not re.search('chua biet|chua ro|khong biet',s) and not re.search(r'(?:tai sao|vi sao|sao (?:lai )?hoi)',s):
        return 'amount',fact_answer(f,amount_key(s))
    if not tokens and re.search(r'\b(?:nham roi|ban nham|sai roi|khong dung roi|khong phai vay|hieu sai|nham y|khong phai the)\b',s) and len(s.split())<=7:
        return 'mismatch','Có thể mình hiểu nhầm. Bạn đang muốn sửa phần nào? Mình sẽ giữ nguyên phiếu cho đến khi bạn nói rõ.'
    if not tokens and re.search(r'\b(?:muon sua|sua lai duoc|doi lai duoc|sua (?:o dau|the nao)|muon dinh chinh)\b',s):
        return 'correction','Bạn cứ nói tên khoản và số đúng, chẳng hạn “Sửa tiền có sẵn thành 50 triệu”. Mình chỉ sửa khoản bạn nêu.'
    if not tokens and re.search(r'\b(?:ban lam gi|ban la gi|ban co the lam gi|ban (?:co the )?(?:giup|ho tro)|bat dau (?:tu dau|nhu nao)|lam duoc gi|chuc nang|tu van duoc gi|lam gi duoc)\b',s) and not re.search(r'mo quan|nhap hang|phai tra',s):
        return 'help','Mình có thể cùng bạn tính số tiền còn thiếu, xem tiền về có kịp ngày phải trả và chuẩn bị thông tin cho chuyên viên. Bạn chưa cần điền đủ mọi thứ ngay.'
    if not tokens and re.search(r'\b(?:tai sao|vi sao|sao (?:ban |lai |cu |phai |can )*(?:hoi|biet|khai|can|phai|lay)|hoi .*lam gi|de lam gi|ly do|can (?:cai nay|thong tin nay) lam gi)\b',s) and not re.search(r'sao (?:ban |lai |ma )*biet(?: |$)|ban biet .*tu dau',s):
        return 'why',None
    if not tokens:
        intent=profile_intent(s,last)
        if intent=='b2b' or re.search(r'dich vu cho doanh nghiep (?:nghia |tuc )?la (?:gi|sao)',s):
            return 'b2b','Đó là khi bên bạn cung cấp dịch vụ cho một doanh nghiệp khác. Ví dụ, một đơn vị có thể nhận vệ sinh văn phòng cho công ty. Đây chỉ là ví dụ, mình chưa biết công việc cụ thể của bạn.' if not trade(f) else 'Đó là khi bên sử dụng dịch vụ của bạn là một doanh nghiệp, thay vì từng khách lẻ.'
        if intent and not re.search(r'\b(?:toi|chi|anh|em|minh) (?:dinh |muon |can |se |dang )?(?:mo quan|nhap hang|phai tra|chuyen sang|lam them|vay von|ban bun|ban pho)\b',s):
            return intent,business(p,f,case,intent,a)
        if re.search(r'(?:khong hieu|chua hieu|chua ro (?:cai|y|cho|phan)|y (?:ban |em )?la sao|giai thich|noi (?:ro|de hieu)|la sao|nghia la gi|cho (?:minh |toi )?vi du|vi du (?:di|cu the)|nhu the nao|tinh sao|la gi$)',s):
            return 'explain',None
    if tokens and re.search(r'\b(?:neu|gia su|vi du|thu tinh)\b',s):
        amount=[t for t in tokens if t['kind']=='money']
        hypothetical=amount_key(s) or ('cash' if re.search(r'(?:toi|minh|em|anh|chi) co \d',s) else None)
        if len(amount)==len(tokens)==1 and hypothetical in ('cash','bill') and re.search(r'thieu|du khong|thi sao|bao nhieu|duoc khong|con lai',s):
            return 'risk','Mình chỉ thử tính, chưa sửa phiếu. '+gap_answer({**f,hypothetical:amount[0]['value']})
        return 'risk','Mình hiểu đây là một giả định nên chưa ghi vào phiếu. Bạn muốn thử thay đổi tổng phải trả, số sẵn có hay ngày tiền về?'
    if re.search(r'\b(?:neu|gia su|lo nhu|nhu vay thi|the thi|vay thi)\b',s) and ('?' in z or re.search(r'thi sao|thi the nao|duoc khong|co sao khong|co anh huong|lam sao|nhu nao',s)):
        return 'risk',None
    if not tokens and ('?' in z or re.search(r'\b(?:lam sao|the nao|co sao khong|duoc khong|sao vay|phai lam gi|co can|sao the|the con|con .* thi sao|co bat buoc)\b',s)):
        return 'question',None
    return None,None

def subject(s,default):
    patterns=(
        ('depositState','tien coc|dat coc'),('serviceProof','nghiem thu|ban giao'),('extensionProof','han moi|xac nhan lui'),
        ('debt','tra no|du no|no vay|no cu|vay cu'),('home','gia dinh|sinh hoat'),('cash','tien san co|co san|tien tu co|tien mat|tien trong tay|so du'),
        ('source','chung tu|giay to|hoa don|hop dong|hen mieng|bang loi|xac nhan'),
        ('revenue','doanh thu|doanh so|loi nhuan'),('payday','ngay thu|ngay nhan|ngay tien ve'),
        ('incoming','khoan thu|phai thu'),('purpose','muc dich|de lam gi voi tien'),('need','so muon vay|muon vay'),('bill','phai tra|tong chi|tien hang|tien phai chi'),
        ('due','ngay chi|ngay can tien|han chi|ngay phai tra'),('timing','cham|tre|cho|thoi diem|lui han'))
    return next((k for k,v in patterns if re.search(r'\b(?:'+v+r')\b',s)),default)

def explanation(s,key):
    if 'giay to' in s or 'hoa don' in s or 'chung tu' in s:
        if re.search(r'(?:chua|khong|it|thieu|mat|chi co)',s):
            return 'Bạn vẫn có thể kể tình hình trước. Nếu chỉ có sổ bán hàng hay tin nhắn hẹn trả, hãy nói rõ mình có gì. Chuyên viên sẽ xem cần đối chiếu thêm gì.'
    if 'loi nhuan' in s:return 'Doanh thu là tổng tiền bán hàng hoặc làm dịch vụ. Lợi nhuận là phần còn lại sau khi trừ chi phí. Cả hai có thể khác số tiền bạn thực sự đang có trong tay.'
    if 'lo' in s.split() or 'chua nho' in s:return 'Nếu chưa chắc, bạn có thể nói đây là ước tính hoặc để lại phần đó. Mình sẽ không tự coi khoản chưa rõ là bằng không.'
    return WAY.get(key,'Bạn có thể kể việc sắp phải chi trước, chưa cần dùng thuật ngữ tài chính. Nếu có chi tiết chưa chắc, mình sẽ để riêng phần đó để bạn kiểm tra lại.')

# Use the conversation itself, including earlier assistant replies, without sending raw
# messages or storing a second copy of the customer's words. The financial state remains local.
VOCAB.update(agent.norm('''xin chào alo hi hello cảm ơn giúp đỡ là ai làm gì nghề ngành thấy cụ thể lĩnh vực doanh nghiệp hoạt động dịch vụ biết nhớ đang từng nói của trước vừa kể chuyên công việc buôn bán nào đâu đọc từ dựa trên ghi hồ sơ dùng liên kết đăng ký thông tin theo nhóm hiện tại đến gì thêm chuyển sang cũ mới thêm xưởng cà phê quán phở bún cơm công nghiệp nhà máy thu dọn bảo trì vận tải hàng tiêu dùng phân phối cơ khí chế tạo ăn uống bán lẻ trực tuyến thực phẩm thiết kế phần mềm quảng cáo tạp hoá tạp hóa kế toán cửa tiệm chăm sóc thú cưng may quần áo vải làm đẹp tóc tiệm hoa sửa xe bánh mỳ mì giặt là sạch vất vả căng thẳng ngại ngùng bất an nản mệt gấp quá khó bối rối rối sợ rắc rối cần vốn thiếu xoay tiền gấp vướng chỗ chờ đầu tháng cuối tuần nay chưa chốt chính xác chỉ khoảng có lẽ thôi cứ đừng nhắc nhầm chưa phải đấy đâu còn câu trước sau vấn đề khác nữa đi muốn bây giờ tiếp tục ban đầu lặp lại hoài nãy rồi doanh nghiệp nhỏ mặt hàng chứ kinh doanh thắc mắc giải thích dễ hiểu đơn giản ví dụ thêm nữa sao thế nhỉ không biết thật mình chưa có sợ không kịp lỡ mất việc gấp nếu thì nên phải xảy ra canh trước hạn được như nào phải làm sao vì chưa kịp trả tiền lương nhân công lương kỳ này bao nhiêu muốn vay đủ thiếu chừng ước tính khoản này đóng góp xoay sở hàng tồn kho gặp chuyện hẹn miệng chưa ký giấy cần thiết hay hiệu quả phân biệt tự do trả lời trò chuyện dịch vụ tư vấn gì đâu không phải có lẽ chưa rõ cho qua nhắc công ty nhà cung cấp dùng ngay kinh phí hiểu rồi đợt''').split())

def filtered(z):
    return ' '.join(w for w in clean(z).split() if w in VOCAB)[:300]

def memory(iv):
    # Previous questions, answers stripped to safe vocabulary and structured edits only.
    recent=[]
    for e in [e for e in iv['events'] if e.get('origin')!='statement'][-5:]:
        line={'topic':e.get('topic'),'reply':e.get('aside') or ('skip' if e.get('skip') else 'facts'),
              'fields':[v['key'] for v in e['edits']]}
        if e.get('about'):line['about']=e['about']
        if e.get('origin') in ('online','chat','opening','local','fallback'):
            line['assistant']=filtered(agent.norm(e['prompt']))
        recent.append(line)
    if iv.get('origin') not in ('profile','rm','statement','form'):
        recent.append({'assistant':filtered(agent.norm(iv['prompt']))})
    return recent

def safe_reply(obj,payload):
    if not isinstance(obj,dict) or set(obj)!={'reply'}:raise ValueError('shape')
    v=obj['reply']
    if not isinstance(v,str) or not 9<=len(v)<=430:raise ValueError('length')
    v=' '.join(v.replace(';',',').replace(':',',').split())
    if any(t in v for t in '[]?') or not v.endswith(('.','!')):raise ValueError('punctuation')
    for line in re.split(r'(?<=[.!])\s+',v):
        ai.prose(line,[],False)
    z=agent.norm(v)
    if re.search(r'\b(?:da (?:duoc )?(?:xac nhan|kiem tra|ghi nhan|cap nhat|thay doi|sua)|minh (?:da )?xem|luon duoc|bat buoc|se duoc|buoc phai|phai nop|ban dang (?:co|no)|ho so cua ban ghi|theo ho so|sao ke cua ban)\b',z):
        raise ValueError('unsupported')
    intent=payload['intent']
    if intent=='noLoan' and re.search(r'nen vay|can vay|vay them|dinh vay',z):raise ValueError('loan pressure')
    if payload.get('pending')=='sectorCheck' and not payload.get('facts',{}).get('relationship') and re.search(r'\b(?:ban|anh|chi|em) (?:da |dinh |se |muon |dang )*(?:chuyen han|chuyen sang|lam them|kinh doanh them|lam song song)\b',z):
        raise ValueError('unconfirmed activity choice')
    if intent=='hello' and not re.search(r'\b(?:chao|nghe|day|vui)\b',z):raise ValueError('greeting')
    if intent in ('industry','more','source','b2b') and re.search(r'nhan su|nhan vien|bao cao|chung tu|sao ke|giay to|hoat dong duoc|vay von|vay tien',z):
        raise ValueError('profile dump')
    if intent in ('industry','more'):
        known=payload.get('specialty')
        if known:
            if agent.norm(known.lower()) not in z:raise ValueError('missed trade')
        elif not payload['new'] and payload.get('industry'):
            if intent=='industry' and agent.norm(payload['industry']) not in z:raise ValueError('wrong sector')
            if not re.search('chua|khong ro|khong co|khong biet|khong thay|khong ghi',z):raise ValueError('unknown specialty')
            if re.search(r've sinh|ke toan|bao tri|quang cao|nha may|quan an|ca phe|quan pho|lap trinh',z):
                raise ValueError('invented specialty')
        elif not re.search(r'chua|khong biet|khong ro',z):raise ValueError('unknown business')
    if payload['new'] and re.search('ho so (?:hien|ghi|da)|theo du lieu|nganh dang ky',z):raise ValueError('unlinked')
    if payload.get('trade') in ('Ăn uống','Quán cà phê','Bán bún','Bán phở') and re.search('nghiem thu|ben thue dich vu|nha may',z):raise ValueError('off topic')
    if intent in ('why','explain') and payload['pending']=='bill' and payload.get('facts',{}).get('expenseDetail')=='Tiền lương' and not re.search(r'luong|tien cong',z):
        raise ValueError('missed expense')
    if payload['pending']=='serviceProof' and payload['intent'] in ('why','explain') and not re.search('nghiem thu|hoan thanh|ban giao|xac nhan|cong viec',z):
        raise ValueError('off topic')
    return {'reply':v}

def context(iv):
    return memory(iv) if len(iv['events'])>=4 or any(e.get('aside') for e in iv['events'][-5:]) else []

def interrupt(out,intent,reply,z,profile,live):
    f=out['facts']
    pending=topic(out)
    last=out.get('about') if out.get('aside') in ('why','question','explain','risk') else None
    key=subject(clean(z),last or pending) if reply is None else pending
    mode='LOCAL'
    origin='profile' if intent in ('identity','profile','industry','source','age','staff','docs','more') else 'chat'
    free=reply is None
    s=clean(z)
    if free:
        reply=explanation(s,key)
        if intent in ('question','risk') and subject(s,None) is None and not re.search(r'giay to|hoa don|chung tu|chua nho|uoc chung',s):
            reply='Mình chưa rõ bạn muốn hỏi về khoản cần chi, tiền sẵn có hay ngày nhận tiền. Bạn nói thêm một chút nhé.'
    # Personal identifiers, file access, exact amounts, evidence, and approvals stay local.
    speak=free or intent in ('hello','thanks','help','industry','more','source','b2b','ack','mismatch','who','worry','noLoan')
    if live and speak and not out.get('follow') and profile:
        specialty=f.get('specialty') if f.get('specialty')!='Chưa rõ' else ''
        payload=dict(intent=intent,utterance=filtered(z),pending=key,previous=memory(out),
            industry=profile.get('public',{}).get('industry',''),specialty=specialty or '',
            trade=specialty or f.get('activity') or profile['category'],
            address=out.get('address','bạn'),new=bc.is_new(profile),
            facts={k:f[k] for k in ('purpose','expenseDetail','source','collectionMethod','relationship','timing','proof','fundingActivity') if k in f},
            known=[k for k in ai.REFS if k in f])
        if payload['utterance']:
            model=agent.plan(payload,True,instructions=SYSTEM,schema=SCHEMA,validate=safe_reply)
            mode=model['mode']
            if mode=='GPT' and model.get('reply') and model['reply']!=out['prompt']:
                reply=model['reply']
                origin='online'
            else:
                if mode=='GPT':mode='FORMAT'
                origin='fallback'
    if reply==out['prompt'] and intent in ('explain','why','question'):
        reply='Nói đơn giản hơn, '+{
            'bill':'đó là số ghi trên hóa đơn cần thanh toán, dù bạn đã có sẵn một phần tiền.',
            'cash':'hãy hình dung nếu phải trả ngay hôm nay, bạn có thể bỏ ra được bao nhiêu mà không ảnh hưởng việc khác.',
            'serviceProof':'bạn đã làm xong việc, nhưng bên thuê có thể chưa đồng ý là việc đã xong. Mình đang phân biệt hai mốc đó.',
            'source':'đây là căn cứ để biết bên mua sẽ trả đúng ngày, chẳng hạn lời hẹn hoặc giấy xác nhận.',
            'purpose':'bạn định dùng tiền vào việc nào trước, chẳng hạn trả lương hay nhập hàng.',
        }.get(key,'bạn có thể kể một tình huống cụ thể hoặc để lại phần này nếu chưa rõ.')
    if intent=='noLoan' and 'need' not in out['skipped']:out['skipped'].append('need')
    if intent=='repeat':origin=out.get('pendingOrigin',out['origin'])
    out['events'].append(dict(prompt=out['prompt'],origin=out.get('origin','local'),topic=out['asked'],tags=[],
        edits=[],delta=[],when=store.now(),skip=False,text=INTENTS[intent],approx=False,
        manual=out.get('origin')=='rm',aside=intent,about=key,answerMode=mode))
    if not out.get('pendingPrompt'):
        out.update(pendingPrompt=out['prompt'],pendingOrigin=out.get('origin','local'),pendingBasis=out.get('basis',''))
    if intent=='repeat':
        out.update(prompt=reply,origin=origin,basis=out.get('pendingBasis',''))
        for k in ('aside','about','pendingPrompt','pendingBasis','pendingOrigin'):out.pop(k,None)
    else:
        out.update(prompt=reply,origin=origin,basis='',aside=intent,about=key)
    return out,mode

def reset(out):
    for k in ('aside','about','pendingPrompt','pendingBasis','pendingOrigin'):out.pop(k,None)
