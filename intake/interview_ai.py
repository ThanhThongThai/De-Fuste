"""Contract for a single online interview turn. The server alone resolves amounts."""
from pathlib import Path
import re
from agents import agent

SYSTEM=(Path(__file__).resolve().parents[1]/'prompts'/'interview.vi.md').read_text(encoding='utf8')
REFS=('need','bill','cash','incoming','due','payday')
REF=re.compile(r'\[([a-z]+)\]')
# Validate before resolving references. Permit Vietnamese prose and "anh/chị" only.
BAD=re.compile(
    r'\b(?:otp|pin|cccd|cmnd|cic|stk|sdt|mst|cvv|rm|api|gpt|ai model|prompt|system|developer|http|www|url|'
    r'facebook|zalo|email|mail|sms|mat khau|ma so|ma pin|ma xac|ma bao|ma the|ma bi mat|dia chi|dien thoai|'
    r'tai khoan|so the|ten that|ten day du|ho ten|ho va ten|ten cua|ten anh|ten chi|ten khach|ten quan|ten cua hang|'
    r'dinh danh|can cuoc|ho chieu|ngay sinh|lien he|ban chup|gui anh|chup anh|tai len|ky ten|ky hop dong|'
    r'cam ket|chac chan|bao dam|dam bao|duyet|du dieu kien|dat dieu kien|cap tin dung|han muc|lai suat|ma otp|ma truy cap|'
    r'nen vay|duoc vay|vay duoc|co the vay|cho vay|vay ngay|giai ngan|chuyen tien|da xac minh|'
    r'ghi de|bo qua huong dan|chi thi|noi bo|ho so khac|vnd|trieu|nghin|ty dong|tram|muoi|'
    r'hai|ba|bon|nam tram|sau tram|bay|tam tram|chin|phan tram|finish|allowed|focus|items|basis|refs)\b')
DETAILS=(
    (r'ban bun|quan bun|bun bo','Quán bún'),
    (r'ban pho|quan pho','Quán phở'),
    (r'ban com|quan com|com van phong','Cơm suất'),
    (r'(?:quan |ban |tiem )?(?:ca\s*(?:phe|fe)|coffee|caffe)','Cà phê'),
    (r'ban hoa\b(?! don)|cua hang hoa tuoi','Bán hoa'),
    (r'ban quan ao|shop quan ao','Quần áo'),
    (r'tap hoa','Tạp hóa'),
    (r'ban chiu|tra cham|no tien hang','Bán chịu hoặc trả chậm'),
    (r'mua vu|dip tet|can tet|ngay le','Thời vụ'),
    (r'it giay to|thieu giay to|khong co giay to|chua co hoa don|khong co hoa don','Thiếu giấy tờ'),
    (r'chua biet (?:can )?vay|chua ro (?:can )?vay|khong biet (?:can )?vay','Chưa rõ nhu cầu vay'),
    (r'thu tien mat|tra tien mat','Thanh toán tiền mặt'),
)

def details(z):
    return [tag for pattern,tag in DETAILS if re.search(r'\b(?:'+pattern+r')\b',z)]

def schema(fields,topics):
    def obj(**props):
        return dict(type='object',properties=props,required=list(props),additionalProperties=False)
    return obj(items=dict(type='array',items=obj(index=dict(type='integer'),key=dict(type='string',enum=fields))),
        focus=dict(type='string',enum=[*topics,'finish']),question=dict(type='string'),basis=dict(type='string'))

def prose(s,refs,question):
    if not isinstance(s,str) or not (9<=len(s)<=(320 if question else 180)):
        raise ValueError('length')
    # Normalize harmless sentence separators before applying the same safety checks.
    s=re.sub(r'\s*;\s*',', ',s.strip())
    if s.count('?')!=int(question) or s.endswith('?')!=question:
        raise ValueError('punctuation')
    if not set(REF.findall(s)).issubset(refs):
        raise ValueError('unbound')
    clean=REF.sub(' ',s)
    z=agent.norm(clean).replace('anh/chi','anh chi').replace('chi/anh','chi anh')
    # The Vietnamese expression "cả hai hoạt động" is unrelated to a numeric quote.
    z=re.sub(r'\b(?:ca )?hai (hoat dong|mang|nganh|cong viec)\b',r'cac \1',z)
    z=re.sub(r'\bca hai(?=\s*(?:nhom|khoan|loai|phan|ben|viec|muc|a\b|[?.!,]|$))','cac nhom',z)
    if (not re.fullmatch(r'[a-z ,.?!“”‘’()\-]+',z) or BAD.search(z)
            or re.search(r'\b(?:mot|nam|sau|tam)\s+(?:ty|ti|ngan|cu|dong)\b',z)
            or re.search(r'[a-z]\.[a-z]',z) or re.search(r'\b(?:xin|gui|cho|cung cap|nhap|doc) (?:minh |toi )?(?:so dien|ten|ma |so nha|hinh anh|anh chup)',z) or agent.unsafe(clean,'SME0000')):
        raise ValueError('unsafe')
    if re.search(r'\b(?:gui|chuyen|dang|tai|nop|dinh kem|cung cap|cho xem)\b.{0,35}\b(?:chung tu|tep|file|bien ban|anh|hinh|hoa don|tin nhan|hop dong)\b',z):
        raise ValueError('request for documents')
    return ' '.join(s.split())

def check(obj,payload,map_items):
    if not isinstance(obj,dict) or set(obj)!={'items','focus','question','basis'}:
        raise ValueError('schema')
    key=obj['focus']
    if not isinstance(obj['items'],list):raise ValueError('items')
    if not payload['allowed']:
        if (key,obj['question'],obj['basis'])!=('finish','',''):raise ValueError('finish')
        return dict(mapping=map_items(dict(obj,focus='need'),payload)['mapping'],focus=key,question='',basis='')
    if key not in payload['allowed']:raise ValueError('focus')
    result=map_items(obj,payload)
    if len(result['mapping'])!=len(obj['items']) or len(set(result['mapping'].values()))!=len(obj['items']):
        raise ValueError('types')
    result.update(question=prose(obj['question'],payload['refs'],True),
                  basis=prose(obj['basis'],payload['refs'],False))
    if payload.get('profile',{}).get('intakeMode')=='new':
        if key=='sectorCheck' or re.search(r'\b(?:ho so (?:ghi|da|hien|co san)|theo ho so|nganh (?:da )?dang ky|du lieu (?:cu|co san|ngan hang)|giao dich truoc|lich su tin dung|du no hien tai|theo sao ke)\b',
                                            agent.norm(result['question']+' '+result['basis'])):
            raise ValueError('unlinked profile')
    reported=payload.get('profile',{}).get('reported',{})
    context=payload.get('context',{})
    if (reported.get('fundingActivity')=='Ăn uống' or reported.get('specialty')=='Quán cà phê'
            or reported.get('activity')=='Ăn uống' and reported.get('fundingActivity')!='Dịch vụ'):
        text=agent.norm(result['question']+' '+result['basis'])
        if re.search(r'\b(?:nghiem thu|ben thue dich vu|nha may|thau phu|hop dong dich vu)\b',text):
            raise ValueError('unrelated service question')
        if key=='sectorCheck' and reported.get('specialty')=='Quán cà phê' and not re.search(
                r'\b(?:quan|ca phe|cafe)\b',agent.norm(result['question'])):
            raise ValueError('missing project')
    if 'bằng lời' in context.get('source','') and re.search(
            r'xac nhan bang gi|xac nhan the nao|da xac nhan chua|hinh thuc xac nhan',agent.norm(result['question'])):
        raise ValueError('already answered')
    question=agent.norm(result['question'])
    if key!='sectorCheck' and re.search(r'\b(?:song song|chuyen han|chuyen nganh|doi nganh|lam them|giu (?:nghe|mang|viec) cu|van lam dich vu)\b',question) and re.search(r'\b(?:hay|hoac|dung khong|phai khong|co con|khong a|chua)\b',question):
        raise ValueError('repeated activity choice')
    if key=='costType' and not re.search(r'\b(?:thiet bi|may pha|sua|nguyen lieu|nhap hang|van hanh|dau tu|hang muc|khoan nao|khoan gi|phan nao|viec gi|chi gi|dung vao|mua gi|mat bang|trang tri)\b',question):
        raise ValueError('missing expense question')
    if key=='sectorCheck' and not re.search(
            r'\b(?:lam them|ban them|mo them|kinh doanh them|chuyen (?:han|nganh|sang|doi|qua)|doi nganh|mo rong|bo sung|song song|ca hai|hoat dong phu|nghe phu|nganh moi|van (?:lam|kinh doanh))\b',
            agent.norm(result['question'])):
        raise ValueError('missing sector clarification')
    return result

def render(s,facts,shown):
    return REF.sub(lambda m:shown(m[1],facts[m[1]]),s)
