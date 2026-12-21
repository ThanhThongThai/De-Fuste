"""Customer timing is a declaration, never a date inferred from the portfolio or clock."""
import re
from dataclasses import dataclass,field

RELATIVE={'due':'dueRelative','payday':'paydayRelative'}
LABELS={'dueRelative':'Hạn thanh toán tương đối','paydayRelative':'Thời điểm thu tương đối'}
NUMBERS=dict(mot=1,hai=2,ba=3,bon=4,nam=5,sau=6,bay=7,tam=8,chin=9,muoi=10,one=1,two=2,three=3)
UNITS={'ngay':'day','tuan':'week','thang':'month','day':'day','week':'week','month':'month'}
VI={'day':'ngày','week':'tuần','month':'tháng'}
CALENDAR={
    'hom nay':'hôm nay','ngay mai':'ngày mai','mai':'ngày mai','ngay kia':'ngày kia',
    'ngay mot':'ngày mốt','cuoi tuan nay':'cuối tuần này','cuoi tuan':'cuối tuần',
    'cuoi tuan sau':'cuối tuần sau','tuan nay':'tuần này','trong tuan':'trong tuần',
    'trong tuan nay':'trong tuần này','tuan sau':'tuần sau','tuan toi':'tuần tới',
    'thang sau':'tháng sau','cuoi thang nay':'cuối tháng này','cuoi thang':'cuối tháng',
    'this week':'tuần này','next week':'tuần sau','tomorrow':'ngày mai','today':'hôm nay'}
TIME=re.compile(
    r'\b(?:(?:(?P<pre>trong vong|trong|sau|con|within|in|after)\s+)?'
    r'(?P<number>\d{1,3}|'+ '|'.join(NUMBERS)+r')\s*(?P<unit>ngay|tuan|thang|days?|weeks?|months?)'
    r'(?:\s+(?P<post>nua|toi|sau|ke tiep))?|(?P<calendar>'+ '|'.join(sorted(CALENDAR,key=len,reverse=True))+r'))\b')
DUE=re.compile(r'\b(?:han (?:tra|thanh toan|chi|cuoi|chot|la|can tra|tra tien|phai tra)|den han|phai tra|phai chi|thanh toan|tra tien|tra nha cung cap|tien hang|tien nhap|can tra|ngay chi|can tien|due|payment)\b')
RECEIPT=re.compile(r'\b(?:khach(?: hang)? (?:hen|tra|chuyen|no|se|thanh toan)|ben mua|doi tac (?:hen|tra)|khoan (?:phai )?thu|du thu|tien ve|ngay thu|han thu|thu tien|se thu|receivable|collect)\b')
NEGATED=re.compile(r'\b(?:khong phai(?: la| trong)?|chu khong(?: phai)?|ko phai|not)\s*$')
CORRECTION=re.compile(r'\b(?:dinh chinh|sua|noi lai|noi la|y (?:toi|minh|em)|nham|khong phai|chu khong|ma la|thuc ra|correction|not)\b')
UNDATED=re.compile(r'\b(?:chua|khong) (?:chot |co |biet |ro |xac dinh |hen |chac )*(?:ngay|luc nao|khi nao|bao gio)\b')

def role(clause):
    hits=[(m.start(),'payday') for m in RECEIPT.finditer(clause)]
    for m in DUE.finditer(clause):
        # "khách thanh toán" refers to a receipt, not the customer's expense.
        if m[0]=='thanh toan' and hits:continue
        hits.append((m.start(),'due'))
    return max(hits)[1] if hits else None

def duration(m):
    if m['calendar']:
        return dict(kind='calendar',display=CALENDAR[m['calendar']])
    n=int(m['number']) if m['number'].isdigit() else NUMBERS[m['number']]
    if not n:raise ValueError('Bạn cho biết lại thời hạn và đơn vị giúp mình nhé.')
    unit=UNITS[m['unit'].rstrip('s')]
    pre=m['pre'];post=m['post']
    relation='within' if pre in ('trong','trong vong','within') else 'after' if pre in ('sau','after') else 'in'
    suffix={'nua':' nữa','toi':' tới','sau':' sau','ke tiep':' kế tiếp'}.get(post,'')
    prefix={'within':'trong ','after':'sau ','in':''}[relation]
    if pre=='con':prefix='còn '
    if pre=='in' and not suffix:suffix=' nữa'
    return dict(kind='duration',count=n,unit=unit,relation=relation,display=f'{prefix}{n} {VI[unit]}{suffix}')

@dataclass
class Timing:
    spans:list=field(default_factory=list)
    updates:dict=field(default_factory=dict)
    ambiguous:list=field(default_factory=list)
    undated:bool=False

def extract(z,old):
    """Recognize only bounded time expressions. Preserve character offsets for other markers."""
    plan=Timing()
    focus=old['asked']
    f=old['facts']
    plan.undated=bool(UNDATED.search(z) and (RECEIPT.search(z) or focus=='payday' or
        re.search(r'\b(?:ngay (?:thu|tien ve)|khi nao (?:khach|thu)|bao gio (?:khach|thu))\b',z)))
    choices={}
    for m in TIME.finditer(z):
        left=z[:m.start()];right=z[m.end():]
        if re.search(r'[\d/-]$',left):continue
        if re.search(r'\d[.,]$',left) or re.match(r'\s*(?:moi thang|mot thang|/thang|moi tuan|mot lan|lam viec moi thang)\b',right):continue
        if re.search(r'\b(?:moi|cu|lam|ban|hoat dong|kinh doanh|da|duoc)\s*$',left) and not m['pre'] and not m['post']:continue
        if (m['unit']=='thang' and m['number'] in ('mot','1') and not m['pre'] and
                re.search(r'\b(?:trieu|dong|tr|cu|nghin|ngan)\s*$',left)):continue
        if m['unit']=='thang' and (
                re.search(r'\b(?:van hanh|duy tri|chi phi|hoat dong|setup)\b',left[-60:]+' '+right[:30])
                or re.match(r'\s*(?:dau|hoat dong|van hanh)\b',right)):
            plan.spans.append((m.start(),m.end(),duration(m)['display']))
            continue
        if m['unit']=='ngay' and not (m['pre'] or m['post'] or focus in RELATIVE or role(left)):continue
        if m['calendar']=='mai' and re.search(r'\b(?:thuong|khuyen)\s*$',left):continue
        value=duration(m)
        plan.spans.append((m.start(),m.end(),value['display']))
        if NEGATED.search(left) or re.match(r'\s*(?:la sai|khong dung|la nham)\b',right):continue
        # Thousands separators inside an amount are not sentence breaks.
        clause=re.split(r'(?<!\d)[,.]|[,.](?!\d)|[;!?]',left)[-1]
        if re.search(r'\b(?:ky han vay|vay trong|vay|cham|tre|gia han|lui|gian|them|truoc han|qua han|moi|dinh ky)\s*$',clause):continue
        target=role(clause)
        if not target:
            following=re.split(r'[,;.!?]',right)[0]
            if re.match(r'\s*(?:la |toi |minh |em |nua )*(?:phai|den han|can tra|khach|ben mua|thanh toan|tien ve|tra tien)',following):
                target=role(following)
        if not target and CORRECTION.search(z):
            target=role(z) if not (RECEIPT.search(z) and DUE.search(z)) else None
            previous=[k for k,r in RELATIVE.items() if r in f or k in f]
            if not target and len(previous)==1:target=previous[0]
        if not target and focus in RELATIVE:target=focus
        if not target and not any(k in f for k in ('incoming','payday','paydayRelative')) and role(z)=='due':
            target='due'
        if not target and 'bill' in f and 'incoming' not in f:target='due'
        if not target:
            plan.ambiguous.append(value)
        else:
            choices.setdefault(target,[]).append(value)
    for key,values in choices.items():
        if len(values)>1 and not re.search(r'\b(?:ma la|sua (?:lai )?thanh|nham|dinh chinh)\b',z):
            plan.ambiguous.extend(values)
        else:plan.updates[RELATIVE[key]]=values[-1]
    return plan

def superseded(f,vals):
    """ISO dates and relative windows for the same event are mutually exclusive."""
    removed={}
    for exact,rel in RELATIVE.items():
        if exact in vals and rel in vals:raise ValueError('conflicting date and duration')
        if rel in vals and exact in f:removed[exact]=rel
        if exact in vals and rel in f:removed[rel]=exact
    if vals.get('collectionStatus')=='Chưa chốt ngày thu' and not ('payday' in vals or 'paydayRelative' in vals):
        for k in ('payday','paydayRelative'):
            if k in f:removed[k]='collectionStatus'
    return removed
