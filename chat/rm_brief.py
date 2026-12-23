"""RM interpretation. Only qualitative categories leave this module for a requested model call."""
from datetime import date,timedelta
from pathlib import Path
import re
import json
from chat import chat_locale as lang
from agents import agent
from intake import business_context as bc
from finance.engine import money,vn
from database import store

SYSTEM=(Path(__file__).resolve().parents[1]/'prompts/rm-brief.vi.md').read_text(encoding='utf8')
PARTS=('heading','reading','alternative','action')
SCHEMA=dict(type='object',additionalProperties=False,required=list(PARTS),
            properties={k:dict(type='string') for k in PARTS})
RUNNING=set()

def fingerprint(obj):
    return store.digest(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')))

def summarize(f):
    gap=max(0,f['bill']-f['cash']) if 'bill' in f and 'cash' in f else None
    lag=(date.fromisoformat(f['payday'])-date.fromisoformat(f['due'])).days if 'due' in f and 'payday' in f else None
    days=f.get('delayDays',0) if f.get('timing')=='Khách khai được lùi hạn' else 0
    slack=days-lag if lag is not None else None
    return gap,lag,days,slack

def priority(f,profile,question):
    """Prioritize a fact that can reverse the timing conclusion."""
    gap,lag,days,slack=summarize(f)
    if bc.mismatch(profile,f) or not gap or not lag or lag<0 or not days or slack<0 or not f.get('incoming'):
        return question
    if 'extensionProof' not in f:
        return dict(key='extensionProof',text=EXTENSION,why='Thỏa thuận lùi hạn quyết định khoản thu có kịp bù chi hay không.')
    if 'source' not in f:
        return dict(key='source',text='Khoản thu này có hóa đơn, hợp đồng hoặc phiếu đối soát ghi ngày thanh toán không?',
                    why='Cần kiểm tra cả ngày thu lẫn hạn trả mới.')
    return question

EXTENSION='Bên bán đã xác nhận hạn trả mới cho đúng khoản này bằng văn bản hay mới trao đổi miệng ạ?'

def proof(z):
    if re.search(r'chua (?:xac nhan|chot|dong y)|khong dong y|tu choi|khong cho lui',z):
        return {'extensionProof':'Chưa được xác nhận','timing':'Chưa được giãn chi'}
    if re.search(r'mieng|bang loi|goi dien|bang mom|noi chuyen|chua co (?:giay|van ban)|khong co van ban',z):
        return {'extensionProof':'Mới thỏa thuận bằng lời'}
    if re.search(r'van ban|phu luc|tin nhan|email|hop dong|bien ban|giay to',z) and not re.search('khong|chua|se xin|dang cho',z):
        return {'extensionProof':'Khách khai có xác nhận bằng văn bản'}
    return {}

def story(iv,profile,d,q):
    f=iv['facts']
    gap,lag,days,slack=summarize(f)
    inc=f.get('incoming')
    relative=f['need']-gap if gap is not None and 'need' in f else None
    switch=bc.mismatch(profile,f)
    nextq=q['next'] if iv.get('follow') else priority(f,profile,q['next'])
    example=''
    latest=''
    stress=''
    action=nextq['why'] if nextq else 'RM nên đối chiếu chứng từ cùng kỳ trước khi sử dụng kết quả này.'
    if not f:
        return None
    if gap is not None:
        example=('Khoản chi '+money(f['bill'])+' còn thiếu '+money(gap)+' sau khi trừ tiền sẵn có.' if gap
                 else 'Riêng đợt chi '+money(f['bill'])+' đã được bù đủ theo số tiền khách khai sẵn có.')
        if relative:
            example+=' Số muốn vay '+('cao hơn ' if relative>0 else 'thấp hơn ')+money(abs(relative))+'.'
    if switch:
        title='Cần tách dòng tiền của hoạt động mới'
        reading='Khách đang nói về '+f['activity'].lower()+', trong khi hồ sơ hiện có thuộc ngành '+profile['sector'].lower()+'. Hai hoạt động có thể cùng do một người quản lý nhưng thời điểm bỏ vốn và cách thu tiền có thể khác nhau. Lịch sử thu tiền của mảng cũ chưa đủ để giải thích nguồn trả cho nhu cầu mới.'
        alternative='Nếu khách vẫn duy trì mảng cũ, hãy kiểm tra phần tiền còn lại sau các nghĩa vụ của mảng đó. Nếu khách chuyển hẳn sang hoạt động mới, cần lập lại lịch chi và nguồn thu từ hoạt động mới trước khi so sánh phương án vốn.'
    elif f.get('orderContext') and 'depositState' not in f:
        title='Đơn lớn có thể làm thay đổi số tiền phải ứng'
        reading='Giá trị đơn hàng chưa cho biết khách phải tự bỏ ra bao nhiêu trước khi giao hàng. Chi tiết đáng chú ý là quy mô đơn lần này khác thường. Dùng doanh thu bình quân để ước tính nhu cầu có thể bỏ sót áp lực mua hàng ngay đầu đợt.'
        alternative='Nếu bên mua đã đặt cọc, cần xác định tiền cọc đã nằm trong số tiền sẵn có chưa. Nếu khách phải ứng toàn bộ, hãy đối chiếu mốc trả nhà cung cấp với thời điểm bên mua phải thanh toán.'
    elif gap and lag is not None and inc and days and lag>0 and slack>=0:
        left=max(0,gap-inc)
        title='Hạn trả mới có thể thay đổi nhu cầu vay' if not left else 'Lùi hạn giúp giảm phần thiếu nhưng chưa bù đủ'
        reading='Khách đang thiếu tiền theo hạn thanh toán ban đầu vì phải chi trước khi thu. Tuy nhiên, khách cho biết bên bán đã cho lùi hạn. Nếu thỏa thuận này áp dụng cho đúng khoản đang xét, tiền dự kiến sẽ về '+('trước thời điểm phải trả' if slack else 'trong ngày phải trả')+'. Khi đó, mức khách muốn vay chưa phản ánh số tiền thực sự cần ứng cho đợt này.' if relative is not None else 'Việc bên bán cho lùi hạn theo lời khách có thể đưa ngày thu về trước hoặc trùng hạn thanh toán. Cần kiểm tra hiệu lực của thỏa thuận này.'
        deadline=(date.fromisoformat(f['due'])+timedelta(days=days)).isoformat()
        example='Nếu hạn chi chuyển từ '+vn(f['due'])+' sang '+vn(deadline)+', tiền hẹn về '+vn(f['payday'])+(' sẽ sớm hơn '+str(slack)+' ngày.' if slack else ' sẽ về cùng ngày. Cần đối chiếu giờ chuyển tiền.')
        alternative=('Nếu thu đủ và sử dụng được ngay, riêng khoản chi này có thể được trang trải mà chưa cần vay thêm.' if not left else 'Kể cả khi thu đủ và sử dụng được ngay, khách vẫn cần bù '+money(left)+'.')
        stress='Chỉ cần chậm thêm '+str(slack+1)+' ngày, khách lại thiếu '+money(gap)+' vào hạn mới nếu không có nguồn bù.'
        alternative+=' Nhưng nếu bên bán giữ hạn cũ hoặc tiền về chậm thêm '+str(slack+1)+' ngày, khách vẫn thiếu '+money(gap)+' tại thời điểm phải trả, nếu không có nguồn khác.'
        if nextq and nextq['key']=='extensionProof':
            action='Ưu tiên xác nhận hạn mới với bên bán trước khi bàn về mức vay. Một lời hẹn chưa có căn cứ vẫn có thể khiến khách phải xoay tiền theo hạn cũ.'
    elif gap and lag is not None and slack<0:
        title='Tiền có thể về đủ nhưng không kịp hạn' if inc and inc>=gap else 'Khoản thu dự kiến chưa giải quyết được hạn chi'
        reading='Đến lúc phải trả, khách chưa nhận được khoản tiền đang kỳ vọng. Vấn đề cần tách ra là số tiền thiếu trong khoảng chờ và khả năng còn thiếu sau khi đã thu. Gộp hai thời điểm có thể khiến RM ước tính sai cả mức cần ứng lẫn thời gian cần vốn.'
        example+=' Ngay cả với hạn đã lùi,' if days else ''
        example+=(' ngày thu vẫn sau hạn mới ' if days else ' Ngày thu dự kiến sau hạn chi ')+str(-slack)+' ngày.'
        alternative='Nếu có thể thu sớm hoặc điều chỉnh hạn trả, phần vốn phải ứng có thể giảm. Nếu các mốc này không đổi, cần kiểm tra nguồn bù trong khoảng chờ và ngày thực nhận trước khi dùng khoản thu làm căn cứ hoàn trả.'
    elif f.get('collectionMethod')=='Thu ngay' or 'sales' in d or 'revenue' in f:
        title='Cần nhìn vào tiền còn lại sau một vòng bán hàng'
        reading='Doanh thu cho biết quy mô bán hàng nhưng chưa cho thấy bao nhiêu tiền có thể dùng để trả nợ. Với hoạt động bán hàng hằng ngày, chi phí nhập lại hàng và phần rút cho gia đình có thể cùng lấy từ một nguồn tiền.'
        alternative='Nếu phần còn lại sau chi đủ duy trì vòng hàng tiếp theo, đợt thiếu có thể chỉ xảy ra ở một thời điểm. Nếu khách phải liên tục bù tiền cho vận hành, cần làm rõ khoản chi nào lặp lại trước khi tính nguồn trả.'
        if 'variance' in d:example+=' Doanh thu ước theo số đơn lệch '+money(d['variance']['value'])+' so với mức khai theo tháng.'
    elif gap==0:
        title='Cần làm rõ phần tiền thực sự có thể sử dụng'
        reading='Riêng nghĩa vụ vừa khai đã có đủ tiền theo số khách cung cấp. Điều đó chưa cho biết tiền có đang được dành cho lương, hàng nhập hoặc một khoản khác hay không. RM cần tách phần có thể chi ngay khỏi số dư khách muốn giữ lại.'
        alternative='Nếu toàn bộ số tiền có thể dùng ngay, chưa thấy thiếu hụt cho riêng khoản này. Nếu một phần đã có mục đích khác, cần ghi nhận đúng nghĩa vụ và thời hạn đó rồi tính lại.'
    elif gap and lag is not None and inc is not None:
        title='Nguồn thu có thể thay đổi phần vốn cần ứng'
        reading='Phần thiếu trước khi thu tiền chưa phải mức cần vay. Theo ngày khách khai, khoản thu dự kiến có thể về trước hoặc trong ngày thanh toán. Điểm cần kiểm tra là khách thực nhận được bao nhiêu và có thể dùng ngay số tiền đó hay không.'
        left=max(0,gap-inc)
        alternative=('Nếu tiền về đủ và dùng được ngay, khách còn thiếu '+money(left)+'.' if left else 'Nếu tiền về đủ và dùng được ngay, khách có thể tự trang trải đợt này.')+' Nếu tiền về sau thời điểm cần chi, phần thiếu ban đầu vẫn còn nguyên. Hãy kiểm tra căn cứ của ngày thu thay vì mặc định tiền sẽ về đúng hẹn.'
    else:
        title='Cần phân biệt khoản phải chi với số muốn vay' if gap is None else 'Phần thiếu trước mắt chưa đủ để xác định mức vay'
        reading=('Khách muốn dùng vốn cho '+f['purpose'].lower()+'. ' if f.get('purpose') and f['purpose']!='Chưa rõ' else '')+('Mức khách đề nghị chỉ là điểm xuất phát. ' if 'need' in f else '')+'RM cần xác định phần tiền phải thực trả vào ngày đến hạn. Cùng một khoản chi, nhu cầu ứng trước sẽ khác nếu khách đã có tiền hoặc sắp thu được tiền trước hạn.'
        alternative='Nếu tiền về kịp, cần tính lại phần còn thiếu sau khi trừ khoản thu có thể sử dụng. Nếu tiền về muộn, hãy làm rõ khách có thể thương lượng hạn chi hay phải tìm nguồn bù cho thời gian chờ.'
    if f.get('extensionProof'):
        latest=f['extensionProof']+'. '+('Cần đối chiếu nội dung và ngày hiệu lực với chính khoản phải trả.' if 'văn bản' in f['extensionProof'] else 'Vẫn cần kiểm tra lịch chi theo hạn ban đầu.')
    elif f.get('differenceReason') and relative:
        latest='Khách giải thích phần chênh '+money(abs(relative))+' là '+f['differenceReason'].lower()+'. Cần tách riêng khoản này khỏi chi phí đã có căn cứ.'
    elif f.get('depositState') and 'orderContext' in f:
        latest=f['depositState']+'. '+('Tránh cộng tiền cọc hai lần.' if f.get('deposit') else 'Cần kiểm tra phần khách thực sự phải ứng.')
    statement=iv.get('statement') or {}
    close=statement.get('closing')
    if close is not None and 'cash' in f and close!=f['cash']:
        latest+=(' ' if latest else '')+'Số dư cuối sao kê '+('thấp' if close<f['cash'] else 'cao')+' hơn tiền khai sẵn có '+money(abs(close-f['cash']))+'. '+(f['cashScope']+' theo lời khách, cần đối chiếu cùng ngày.' if f.get('cashScope') else 'Có thể khác ngày hoặc khác phạm vi tài khoản.')
    if 'dueRelative' in f:
        example+=' Hạn chi theo lời khách là '+f['dueRelative']['display']+'. Cần xác nhận ngày cụ thể.'
    if 'equipmentCost' in f:
        example+=' '+f.get('equipmentType','Thiết bị')+' dự tính '+money(f['equipmentCost'])+', xét riêng với khoản cần thanh toán.'
    if 'cashSales' in f:
        example+=' Đối chiếu doanh thu tiền mặt '+money(f['cashSales'])+' với phần thu qua ngân hàng cùng tháng.'
    if inc and 'payday' not in f:
        example+=' Khoản dự thu '+money(inc)+' chưa chốt ngày về, chưa dùng để bù chi.'
    return dict(heading=title,reading=reading,example=example.strip(),stress=stress,alternative=alternative,action=action,
                update=latest,next=nextq,mode='LOCAL')

def abstract(f,profile,brief,d):
    gap,lag,days,slack=summarize(f)
    # No amount, identifier, raw answer, document, statement or date enters the request.
    facts=dict(
        lien_ket='chưa có hồ sơ liên kết' if bc.is_new(profile) else 'đã có hồ sơ',
        khac_nganh=bc.mismatch(profile,f),
        phan_thieu='chưa tính được' if gap is None else 'còn thiếu sau khi trừ tiền dùng được' if gap else 'đủ cho đợt chi',
        co_de_nghi_vay=bool(f.get('need')),
        co_khoan_thu=bool(f.get('incoming') or f.get('payday') or f.get('paydayRelative')),
        muc_xin_vay='chưa ghi nhận đề nghị vay' if not f.get('need') else 'chưa so sánh được' if gap is None else 'cao hơn phần thiếu' if f['need']>gap else 'thấp hơn phần thiếu' if f['need']<gap else 'bằng phần thiếu',
        thu_so_voi_han_goc='chưa rõ' if lag is None else 'sau' if lag>0 else 'trước' if lag<0 else 'trùng ngày',
        thu_so_voi_han_moi='chưa xác định' if not days or slack is None else 'sau' if slack<0 else 'trước' if slack>0 else 'trùng ngày',
        neu_thu_du='chưa so sánh được' if gap is None or 'incoming' not in f else 'vẫn thiếu' if gap>f['incoming'] else 'đủ bù phần thiếu của đợt chi',
        doanh_thu_lech='variance' in d)
    for k in ('activity','purpose','source','extensionProof','depositState','orderContext','collectionMethod','timing','differenceReason','backup'):
        if k in f and isinstance(f[k],str) and not re.search(r'[\d@<>]',f[k]):facts[k]=f[k]
    key=(brief.get('next') or {}).get('key')
    from intake import interview
    facts['muc_can_xac_minh']=interview.LABELS.get(key,{'difference':'lý do chênh lệch','sectorCheck':'hoạt động cần vốn','serviceProof':'nghiệm thu dịch vụ'}.get(key,'độ chắc chắn của nguồn tiền'))
    if key=='need' and not facts['co_de_nghi_vay']:
        facts['muc_can_xac_minh']='nguồn tiền có thể dùng trước hạn và chứng từ thanh toán'
    return facts

def validate(obj,request):
    if not isinstance(obj,dict) or set(obj)!=set(PARTS):raise ValueError('shape')
    for k,lo,hi in [('heading',8,110),('reading',65,850),('alternative',60,850),('action',25,460)]:
        v=obj[k]
        if not isinstance(v,str) or not lo<=len(v.strip())<=hi:raise ValueError('length')
        lang.check_prose(v,agent.norm(v))
        if request.get('co_de_nghi_vay') is False and re.search(
                r'\b(?:(?:wants?|plans?|intends?|needs?|would like) to borrow|seeking (?:credit|financing|a loan)|'
                r'(?:the|their|this|s) (?:loan request|requested loan|requested amount|borrowing request)|'
                r'(?:asks?|asked|applied|applying) for (?:a )?loan|requested (?:a )?loan|'
                r'(?:khach(?: hang)?|ho|chu ho|doanh nghiep) (?:dang |da )?(?:muon|xin|can|de nghi) vay|'
                r'so tien (?:khach )?(?:muon|xin|de nghi) vay)\b',re.sub(
                    r'\b(?:not |never )(?:requested (?:a )?loan|asked for (?:a )?loan|seeking (?:a )?loan)\b','',agent.norm(v))):
            raise ValueError('undeclared loan request')
        v=' '.join(v.strip().replace(';',',').replace(':',',').split()).rstrip('?')
        obj[k]=v
        if re.search(r'[\d@<>:/;#*_\[\]{}%$?\\\n]|https?|(?:^|\s)www\.',v,re.I):raise ValueError('format')
        if re.search(r'\b(?:trieu|ty dong|nghin dong|tram dong|phan tram|vnd|usd|vpbank|cccd|otp|so tai khoan|ho ten|ma so|mat khau|prompt|gpt|duyet vay|phe duyet|giai ngan|khach nen vay|de xuat cho vay|nen cho vay|tu choi cap|du dieu kien|chac chan se|da xac thuc|da xac minh|gian lan)\b',agent.norm(v)):
            raise ValueError('unsupported')
    if not re.search(r'\b(neu|truong hop|khi|if|when)\b',agent.norm(obj['alternative'])):raise ValueError('conditional')
    return {k:obj[k].strip() for k in PARTS}

def binding(iv,report=None):
    if report and report.get('version') and report.get('hash'):
        return report['hash']
    return fingerprint([iv.get('session'),iv['facts'],iv['events'],iv.get('statement')])

def saved(iv,key):
    annotation=iv.get('rmNotes',{}).get(key)
    if not annotation:return None
    if annotation.get('digest')!=fingerprint([key,annotation.get('text'),annotation.get('when'),annotation.get('prompt')]):
        return None
    return dict(**annotation['text'],mode='GPT',when=annotation['when'],digest=annotation['digest'])

def save(iv,key,answer):
    text={field:answer[field] for field in PARTS}
    ts=store.now()
    prompt=store.digest(lang.instructions(SYSTEM))
    record=dict(text=text,when=ts,prompt=prompt,digest=fingerprint([key,text,ts,prompt]))
    iv.setdefault('rmNotes',{})[key]=record
    return record
