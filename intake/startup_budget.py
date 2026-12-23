"""Ground startup budgets and personal finances in the customer's own amount markers."""
from dataclasses import dataclass,field
import re

LABELS=dict(setupCost='Chi phí thiết lập ban đầu',operatingBudget='Ngân sách vận hành ban đầu',
    operatingMonths='Số tháng vận hành dự toán',savings='Tổng tiền tiết kiệm',reserve='Tiền để riêng',
    salary='Lương cá nhân mỗi tháng',futurePayment='Mức trả góp dự tính nếu vay mỗi tháng',
    revenueStatus='Tình trạng doanh thu hoạt động mới')
WORDS=dict(mot=1,hai=2,ba=3,bon=4,nam=5,sau=6,bay=7,tam=8,chin=9,muoi=10)
WORD_MONEY=re.compile(r'\b('+'|'.join(WORDS)+r')(?=\s+trieu\b)')
def normalize_money(z):
    # Pad inside the recognized expression so offsets still address the original text.
    def replace(m):
        if re.search(r'\b(?:muoi|tram|linh|le|khong phay|phay)\s*$',z[:m.start()]):return m[0]
        return str(WORDS[m[0]]).ljust(len(m[0]))
    return WORD_MONEY.sub(replace,z)

NO_DEBT=re.compile(r'\b(?:(?:hien (?:tai )?)?(?:khong|chua) (?:he )?(?:co )?(?:bat ky )?(?:khoan )?(?:no|vay no|vay nao)|da het no|no hien tai (?:la )?khong co)\b')
FUTURE=re.compile(r'\b(?:neu (?:toi |minh |em |duoc )*vay|khoan vay (?:moi|tuong lai)|du (?:tinh|kien) (?:tra|danh)|co the (?:danh|tra gop)|kha nang tra (?:gop|no)|tra gop du (?:tinh|kien)|tra du kien|khong phai (?:khoan )?(?:tra )?no hien tai)\b')
PAY=re.compile(r'\b(?:tra gop|tra no|tra hang thang|tra du kien|tra khoan vay|muc tra|danh de tra)\b')
CONDITIONAL=re.compile(r'\bneu (?:toi |minh |em |duoc )*vay\b')
OPS=re.compile(r'\b(?:van hanh|duy tri|hoat dong ban dau|hoat dong trong|chi phi hoat dong|chay quan)\b')
MONTHS=re.compile(r'\b(\d{1,2}|mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi)\s+thang\b')
TOTAL=re.compile(r'\b(?:tong (?:chi|du toan|kinh phi|ngan sach|von can|cong|so tien can chi)|tong la|ca hai khoan la|tong hai khoan)\b')
SETUP=re.compile(r'\b(?:setup|set up|thiet lap|dau tu ban dau|chi phi ban dau|chi phi mo quan|mo quan|sua (?:chua |sang )?quan|chuan bi mo quan)\b')
REQUEST=re.compile(r'\b(?:muon|can|xin|de nghi|du dinh) vay(?: them)?(?: khoang)?\s*$')
GROSS=re.compile(r'\b(?:tiet kiem|tich luy|de danh|tong so tien co|tong tien toi co)\b')
RESERVE=re.compile(r'\b(?:giu lai|giu rieng|danh rieng|phai giu|du phong|de rieng|giu ra|de lai|khong (?:duoc |the )?dung|khong dung den)\b')
USABLE=re.compile(r'\b(?:su dung duoc|dung duoc|co the (?:su )?dung|thuc su dung|thuc dung|von kha dung|kha dung|von tu co co the dung|chi dung|con lai|von dung|gop duoc|con co the dung|co the bo vao|dung cho quan|su dung cho quan|chi con|co san|san co)\b')
SALARY=re.compile(r'\b(?:luong (?:cua |hien |thang |toi|minh|em|ca nhan)|(?:thu nhap tu |nhan |muc )luong|tien luong cua toi|luong)\b')
HOME=re.compile(r'\b(?:sinh hoat|chi tieu ca nhan|chi phi gia dinh)\b')
MONTHLY=re.compile(r'(?:/ *thang|\b(?:moi|mot|hang) thang\b)')
GAP_QUERY=re.compile(r'\b(?:thieu|hut bao nhieu|chenh lech|tinh giup|tinh lai|can bu|con phai bu|bao nhieu nua)\b')
OVERLAP=re.compile(r'\b(?:da gom|bao gom|da tinh ca|trong do|tinh ca|tinh chung|tron goi|gom ca)\b')
AMBIGUOUS=re.compile(r'\b(?:hoac|hay la|chua chot|chua ro|khong ro|khong chac|co le|khong biet)\b')
SUPPLIER_BILL=re.compile(r'\b(?:phai tra (?:tien (?:cho )?)?(?:nha cung cap|ncc)|tra tien hang)(?: la| khoang)?$')

@dataclass
class Plan:
    bindings:dict=field(default_factory=dict)
    values:dict=field(default_factory=dict)
    origins:dict=field(default_factory=dict)
    clarify:str=''
    gap_query:bool=False
    prospective:bool=False
    supplier:bool=False

def classify(left,right):
    """Only bind a uniquely labelled amount. Never infer by the order of numbers."""
    local=left+' '+right
    # The purpose of an explicit loan request is not a second expense.
    if REQUEST.search(left) or re.search(r'\bneu (?:toi |minh |em |duoc )*vay(?: them| khoang)?$',left) or re.match(r'^(?:la )?(?:so tien )?(?:toi |minh )?muon vay\b',right):
        return None
    if FUTURE.search(local) and (PAY.search(local) or
            CONDITIONAL.search(local) and re.search(r'\b(?:tra|danh|gop)\b',local)):
        return 'futurePayment'
    if TOTAL.search(left) or re.search(r'^\s*(?:la )?tong (?:chi|cong)',right):return 'bill'
    hits=[]
    for key,pattern in [('setupCost',SETUP),('operatingBudget',OPS),('savings',GROSS),
                        ('reserve',RESERVE),('cash',USABLE),('salary',SALARY),('home',HOME)]:
        for m in pattern.finditer(left):hits.append((m.start(),key))
    k=max(hits)[1] if hits else None
    if GROSS.search(right) and not re.search(r'\b(?:con lai|dung duoc|kha dung)\b',left):return 'savings'
    if k=='salary' and re.search(r'nhan vien|tra luong|luong tho',local):return None
    if USABLE.search(right) and not re.search(r'\b(?:nhung|con|va)\b',right):return 'cash'
    if RESERVE.search(right) and not re.search(r'\b(?:nhung|con|va|tru|sau khi)\b',right):return 'reserve'
    if not k:
        for key,pattern in [('setupCost',SETUP),('operatingBudget',OPS),('savings',GROSS),
                            ('salary',SALARY),('home',HOME)]:
            if pattern.search(right):return key
    return k

def extract(z,spans,tokens,old,*,exclude=()):
    plan=Plan(gap_query=bool(GAP_QUERY.search(z)),origins=old.get('budgetOrigins',{}).copy())
    f=old['facts']
    amounts=[(a,b,v) for a,b,v in sorted(spans) if re.fullmatch(r'V\d+',v) and tokens[int(v[1:])]['kind']=='money']
    no_debt=NO_DEBT.search(z) and not re.search(r'\b(?:khong|chua) (?:co )?(?:khoan )?no (?:xau|qua han|moi|them)\b',z)
    if no_debt:plan.values['debt']=0
    if re.search(r'\b(?:chua co|chua phat sinh|chua tao ra) doanh thu\b',z):
        plan.values['revenueStatus']='Chưa có doanh thu'
    if OPS.search(z):
        months=next((m for m in MONTHS.finditer(z)
                     if OPS.search(z[max(0,m.start()-45):m.end()+25])),None)
        if months:
            n=months[1]
            count=int(n) if n.isdigit() else WORDS[n]
            if count>0:plan.values['operatingMonths']=count
    startup=bool(SETUP.search(z) or OPS.search(z) or GROSS.search(z) or RESERVE.search(z) or
        FUTURE.search(z) or 'sinh hoat' in z or 'luong' in z or 'setupCost' in f or 'savings' in f or
        TOTAL.search(z) and USABLE.search(z) or 'dung duoc' in z)
    if not startup and not re.search(r'\b(?:nha cung cap|ncc|tra tien hang)\b',z):return plan
    for ix,(a,b,marker) in enumerate(amounts):
        if marker in exclude:continue
        prev=z[amounts[ix-1][1] if ix else 0:a]
        after=z[b:amounts[ix+1][0] if ix+1<len(amounts) else len(z)]
        left=re.split(r'[.,;!?\n]',prev)[-1].strip()
        if ix and not TOTAL.search(left):
            left=re.split(r'\+|\b(?:va|nhung|nen|cong them|cong voi|cong)\b',left)[-1].strip()
        right=re.split(r'[.,;!?+\n]|\b(?:va|nhung|nen|thi|con lai|cong them|cong voi|cong)\b',after)[0].strip()
        if re.search(r'\bneu (?:toi |minh )?vay,\s*[^.;!?]*$',prev):
            left='neu vay '+left
        # A vendor's explicitly stated demand is a bill, not a request to
        # borrow or a sale. Leave uncertain amounts and ranges unassigned.
        supplier=SUPPLIER_BILL.search(left)
        if plan.supplier and plan.clarify=='bill' and re.fullmatch(r'\s*(?:hoac|hay la|to|[-–])\s*',prev):
            plan.bindings[marker]='bill'
            continue
        if supplier and not REQUEST.search(left) and not re.search(
                r"\b(?:khong|chua|not|never|might|maybe|already|da tra|da thanh toan|khoan thu|khach hang|ben mua)\b",left):
            plan.supplier=True
            if AMBIGUOUS.search(left+' '+right) or re.match(r'(?:to\s+\d|[-–]\s*\d|per |moi |/)',right):
                plan.clarify='bill'
            key='bill'
        else:
            if not startup:continue
            key=classify(left,right)
        if re.search(r'\b(?:nen |chi )?con\s*$',left) and RESERVE.search(z) and GROSS.search(z):key='cash'
        if not key:continue
        if key=='futurePayment':
            plan.prospective=True
        if key=='operatingBudget' and MONTHLY.search(left+' '+right):
            plan.clarify='operatingBudget'
        if key in ('setupCost','operatingBudget') and AMBIGUOUS.search(left+' '+right):plan.clarify='bill'
        if key in ('savings','cash','reserve') and AMBIGUOUS.search(left+' '+right):plan.clarify='cash'
        value=tokens[int(marker[1:])]['value']
        plan.bindings[marker]=key
        if key in plan.values and plan.values[key]!=value:plan.clarify=key
        plan.values[key]=value
    v=plan.values
    if v.get('reserve',0)>v.get('savings',100_000_000_000):plan.clarify='cash'
    if {'cash','savings','reserve'}<=v.keys() and v['cash']+v['reserve']>v['savings']:
        plan.clarify='cash'
    if {'bill','setupCost','operatingBudget'}<=v.keys() and v['bill']!=v['setupCost']+v['operatingBudget']:
        plan.clarify='bill'
    if plan.clarify:
        keys=(plan.clarify,)
        if plan.clarify in ('cash','savings','reserve'):
            plan.clarify='cash'
            keys=('cash','savings','reserve')
        elif plan.clarify in ('bill','setupCost','operatingBudget'):
            if plan.clarify!='operatingBudget':plan.clarify='bill'
            keys=('setupCost','operatingBudget','bill')
        for k in keys:v.pop(k,None)
    cost_text=re.split(r'\b(?:tiet kiem|tich luy|du phong|von tu co)\b',z)[0]
    cost_text=re.sub(r'\b(?:chua|khong) (?:bao gom|gom ca|tinh ca)\b','',cost_text)
    if 'setupCost' in v and 'operatingBudget' in v and OVERLAP.search(cost_text):
        # A quoted inclusive total isn't an additional line item.
        if 'bill' not in v:
            plan.clarify='bill'
            v.pop('setupCost')
            v.pop('operatingBudget')
    for target,x,y in [('bill','setupCost','operatingBudget'),('cash','savings','reserve')]:
        if target in v:
            plan.origins.pop(target,None)
            continue
        if not ({x,y}&v.keys()) or plan.clarify:continue
        combined=f|v
        if not {x,y}<=combined.keys():continue
        if target in f and target not in plan.origins and not (
                target=='cash' and f['cash']==combined['savings']):continue
        amount=combined[x]+combined[y] if target=='bill' else combined[x]-combined[y]
        if amount<0 or amount>100_000_000_000:
            plan.clarify=target
            for k in (x,y):v.pop(k,None)
            continue
        v[target]=amount
        plan.origins[target]=[x,y]
    return plan
