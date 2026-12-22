"""Bindings from the current utterance only. No case identifiers or model-supplied arithmetic."""
from dataclasses import dataclass, field
import re
from finance.engine import money
from chat import chat_locale as lang

LABELS = {
    'transferSales': 'Doanh thu qua QR hoặc chuyển khoản',
    'cashSales': 'Doanh thu tiền mặt',
    'pendingRevenue': 'Số thu chờ xác nhận kỳ',
    'equipmentCost': 'Đầu tư thiết bị riêng',
    'equipmentType': 'Thiết bị dự tính mua',
}
CHANNELS = ('transferSales', 'cashSales')
OPERATING = ('goods', 'rent', 'wages', 'other')
SALES = ('qty', 'price', 'days')
TRANSFER = r'(?:qr|quet ma|chuyen khoan)'
PHYSICAL = r'tien mat'
MONTH = re.compile(r'\b(?:moi thang|hang thang|mot thang|ca thang|cung thang|thang nay|theo thang|doanh (?:thu|so) thang|thang ban|trong thang)\b|/\s*thang\b')
OTHER_PERIOD = re.compile(r'\b(?:thang truoc|thang sau|thang khac|tuan nay|hom nay|hom qua|ca nam|nam ngoai|moi tuan|moi ngay|mot ngay|hang ngay|quy nay)\b|/\s*ngay\b')
UNCERTAIN = re.compile(r'\b(?:hoac|hay la|chua ro|chua biet|khong ro|khong biet|chua chac|khong chac|co phai|vi du|gia su|neu|uoc gi)\b')
OVERLAP = re.compile(r'\b(?:gom|bao gom|da tinh|trong do|ca hai|ke ca|tinh ca|tinh chung|gop chung|trung|da bao|da co ca|da cong|da nam trong)\b')
TOTAL = re.compile(r'\b(?:tong(?: cong| doanh thu| thu| so)?|cong lai|tat ca|doanh thu thang)(?: ca thang| thang nay| thang| la| duoc| khoang| bang)*\s*$')
AVAILABLE = re.compile(r'\b(?:co san|san co|kha dung|dung duoc|hien co|dang giu|de tra|de chi|trong quy|con trong ket)\b')
EQUIPMENT = re.compile(r'\b(?:mua|sam)(?: them| mot| cai| chiec| san)* (tu(?: lanh| dong| mat)?|may(?: moc| pha ca phe)?|thiet bi|lo nuong|ban ghe)\b')
EQUIPMENT_NAMES = {'tu':'Tủ','tu lanh':'Tủ lạnh','tu dong':'Tủ đông','tu mat':'Tủ mát',
    'may':'Máy','may moc':'Máy móc','may pha ca phe':'Máy pha cà phê','thiet bi':'Thiết bị','lo nuong':'Lò nướng','ban ghe':'Bàn ghế'}
BALANCE_QUERY = re.compile(r'\b(?:con (?:lai |du |thua |duoc |loi |lai )*(?:bao nhieu|may |duoc may)|du bao nhieu|loi bao nhieu|lai bao nhieu|tinh (?:giup |ho )?(?:so |phan |khoan )?tien con lai|sau (?:khi )?tru .{0,70}con)\b')
PAYROLL = re.compile(r'\b(?:tra luong|luong (?:nhan vien|cong nhan|tho)|tien luong nhan vien)\b')
PAYROLL_DUE = re.compile(r'\b(?:can tien|can vay|vay de|phai|den han|sap|ung tien|gap|thieu tien|xoay tien)\b.{0,20}\btra luong\b')
MONTHLY_COSTS = (
    ('goods',r'(?:tien |chi phi )?(?:nguyen lieu|hang nhap)|gia von'),
    ('rent',r'(?:tien |thue |tien thue )?mat bang|tien thue nha'),
    ('wages',r'(?:tra |tien )?luong (?:nhan vien|cong nhan|tho)|tra luong'),
    ('other',r'chi (?:phi )?khac'),
    ('home',r'chi (?:cho |phi )?gia dinh|chi (?:phi )?sinh hoat'),
    ('debt',r'tra (?:khoan )?no (?:hien tai|cu)'),
)


def cost_field(prefix, suffix, monthly):
    if re.search(r'\b(?:neu|du tinh|du kien|muon|can vay|khong|sap|phai tra|du no|tiet kiem)\b',prefix):
        return None
    daily = re.match(r'^(?:(?:moi|mot|hang) |/ *)ngay\b',suffix) or re.search(r'\b(?:moi|hang) ngay\b',prefix)
    for key,label in MONTHLY_COSTS:
        if re.search(r'\b(?:'+label+r')(?: la| het| khoang| moi thang| moi ngay| binh quan)*$',prefix):
            if daily:return 'daily' if key=='goods' else None
            if (monthly and not re.search(r'\b(?:tuan|quy|nam|ngay|dot nay|lo nay)\b',prefix+' '+suffix)
                    and not re.search(r'\b(?:neu vay|du tinh|du kien)\b',suffix)):
                return key
    return None

@dataclass
class Extraction:
    values: dict = field(default_factory=dict)
    bindings: dict = field(default_factory=dict)
    parts: tuple = ()
    clarify: str = ''
    payroll: bool = False
    balance_query: bool = False
    pending: dict = field(default_factory=dict)

    def bind(self, marker, key, value):
        self.bindings[marker] = key
        self.values[key] = value


def _channel(left, right):
    # Both "QR 120 triệu" and "120 triệu qua QR" occur in the same conversation.
    for key, pattern in zip(CHANNELS, (TRANSFER, PHYSICAL)):
        if re.search(r'\b'+pattern+r'(?: vao| la| duoc| khoang| them| thu| con| tam| het| nua)*\s*$', left):
            return key
    for key, pattern in zip(CHANNELS, (TRANSFER, PHYSICAL)):
        if re.match(r'^(?:(?:la|tien|bang|qua|tu|khach|tra|thu|ve|khach tra) )*'+pattern+r'\b', right):
            return key
    return None


def extract(z, spans, tokens, old):
    f = old['facts']
    focus = old.get('asked')
    out = Extraction(balance_query=bool(BALANCE_QUERY.search(z)))
    amounts = sorted((a,b,k,tokens[int(k[1:])]['value']) for a,b,k in spans
                     if re.fullmatch(r'V\d+',k) and tokens[int(k[1:])]['kind']=='money')
    monthly = bool(MONTH.search(z))
    out.payroll = bool(PAYROLL.search(z) and not PAYROLL_DUE.search(z) and
                       (monthly or re.search(r'mat bang|chi khac|sinh hoat|chi gia dinh|chi phi',z)))
    if not amounts:
        pending=old.get('pendingChannels')
        if (pending and focus=='revenueCheck' and monthly and not OTHER_PERIOD.search(z)
                and re.search(r'\b(?:tach rieng|rieng (?:nhau|biet)|hai khoan rieng|cong them|khong trung)\b',z)
                and not re.search(r'\b(?:chua|nham|sai|hay|hoac|khong phai|khong cung|khong tach|neu)\b|\?',z)):
            out.values.update(pending)
            out.values['revenue']=sum(pending.values())
            return out
        if ('pendingRevenue' in f and focus=='revenueCheck' and monthly and
                re.fullmatch(r'(?:vang|da|dung|roi|do|la|cua|ca|thang|mot|nay|doanh|thu|tinh|cho|trong|a|nhe|[\s,.!])+',z)):
            out.values['revenue'] = f['pendingRevenue']
        return out
    has_channels = bool(re.search(r'\b'+TRANSFER+r'\b',z) and re.search(r'\b'+PHYSICAL+r'\b',z))
    has_sales = all(any(t['kind']==kind for t in tokens) for kind in ('qty','days'))
    channels = {}
    totals = []
    for ix,(a,b,marker,amount) in enumerate(amounts):
        left = z[amounts[ix-1][1] if ix else 0:a]
        right = z[b:amounts[ix+1][0] if ix+1<len(amounts) else len(z)]
        prefix = re.split(r'[,;.!?\n]', left)[-1].strip()
        suffix = re.split(r'[,;.!?\n]', right)[0].strip()
        if (re.search(r'\b(?:khong phai|chua tinh|khong mua|khong sam|khong dinh mua|khong can mua)\b',prefix)
                or UNCERTAIN.search(prefix)):
            continue
        expense=cost_field(prefix,suffix,monthly)
        if expense and not has_channels and not re.search(r'\b(?:neu vay|tra gop|khoan vay moi)\b',z):
            if expense in out.values and out.values[expense]!=amount:
                raise ValueError('Có nhiều số cho cùng một khoản chi. Bạn cho biết số nào áp dụng cho kỳ này nhé.')
            out.bind(marker,expense,amount)
            continue
        equipment = EQUIPMENT.search(prefix) or (EQUIPMENT.search(suffix) if re.match(
            r'^(?:dong )?(?:(?:danh |dung |con lai )?de |cho |tien )?(?:mua|sam)\b',suffix) else None)
        if equipment and not re.search(r'\b(?:vay|tiet kiem|co san|san co|giu lai|tong chi)\b',prefix):
            if 'equipmentCost' in out.values:
                out.values.pop('equipmentCost',None)
                out.values.pop('equipmentType',None)
                out.bindings[marker] = 'unresolved'
                out.clarify = 'equipment'
            elif out.clarify!='equipment':
                out.bind(marker,'equipmentCost',amount)
                out.values['equipmentType'] = EQUIPMENT_NAMES[equipment[1]]
            continue
        if has_channels:
            if TOTAL.search(prefix):
                out.bindings[marker]='pendingRevenue'
                totals.append((marker,amount))
                continue
            key = _channel(prefix,suffix)
            if key and not AVAILABLE.search(prefix):
                out.bindings[marker] = key
                channels.setdefault(key,[]).append((marker,amount))
            continue
        if (re.search(r'\b(?:doanh thu|doanh so)(?: cua| co| toi| minh| quan| thang| moi| nay| la| khoang| tam)*$',prefix)
                and (MONTH.search(prefix+' '+suffix) or (has_sales and monthly))
                and not re.search(r'\b(?:ngay|tuan|nam|du kien|chua|neu|khong|qr|tien mat)\b',prefix)
                and not re.search(r'\b(?:qr|chuyen khoan|quet ma|tien mat|moi ngay|moi tuan)\b',suffix)
                and not UNCERTAIN.search(z) and not OTHER_PERIOD.search(prefix)):
            out.bind(marker,'revenue',amount)
            continue
        if (re.search(r'\b(?:tien mat|'+TRANSFER+r')\b',prefix+' '+suffix)
                and re.search(r'\b(?:ban hang|doanh thu|doanh so|thu duoc|tien ban)\b',prefix+' '+suffix)
                and not AVAILABLE.search(prefix+' '+suffix)):
            out.bindings[marker] = 'salesOnly'
        # A trailing, labelled turnover can follow the unit price. A bare amount
        # is only interpretable as a possible turnover at the start of the turn.
        leading = ix==0 and tokens[0]['kind']=='money'
        trailing = ix==1 and re.match(r'^doanh (?:thu|so)\b',prefix)
        if has_sales and len(amounts)==2 and (leading or trailing) and (
                re.fullmatch(r'(?:(?:khoang|chung|tam|uoc tinh|doanh thu|doanh so|thang nay|moi thang|mot thang|thang|la|cua|quan|co|toi|minh|em|ban)\s*)*',prefix)
                and not re.search(r'\b(?:tien hang|tien mat|tien von|chi phi|tien thue|co san|san co|vay|qr|chuyen khoan|quet ma|tuan|nam)\b',suffix)
                and not re.match(r'^(?:/ *|moi |mot )ngay\b',suffix)):
            same = bool(MONTH.search(prefix) or re.match(r'^(?:/ *thang|moi thang|mot thang)',suffix) or focus=='revenue')
            if re.search(r'\bdoanh (?:thu|so)\b',prefix) and monthly and not re.search(r'\b(?:ngay|tuan|nam)\b',prefix):
                same = True
            if same:
                out.bind(marker,'revenue',amount)
            elif not prefix.endswith(('toi co','co')):
                out.bind(marker,'pendingRevenue',amount)
                out.clarify = 'period'
    if has_sales and not has_channels and not UNCERTAIN.search(z):
        # Require a unique daily volume, unit price and count of trading days.
        qty = [j for j,t in enumerate(tokens) if t['kind']=='qty']
        days = [j for j,t in enumerate(tokens) if t['kind']=='days']
        prices = [j for j,t in enumerate(tokens) if t['kind']=='money' and
                  (re.search(r'\b(?:don gia|gia ban|gia)(?: la| khoang)?\s*$',t['prefix'])
                   or re.match(r'\s*(?:/|mot |moi )\s*(?:to|ly|suat|don|phan|cai|dia|bat)\b',t['suffix']))]
        if (len(qty)==len(days)==len(prices)==1 and
                re.search(r'\b(?:ban|ngay|mo cua)\b',z) and not re.search(r'\b(?:nghi|dong cua|tuan truoc|thang truoc)\b',z)
                and re.search(r'\b(?:ban|lam|mo cua|thang)\b',tokens[days[0]]['prefix'][-32:])):
            for k,j in [('qty',qty[0]),('price',prices[0]),('days',days[0])]:
                if 'V'+str(j) not in out.bindings and tokens[j]['value']>0:
                    out.bind('V'+str(j),k,tokens[j]['value'])
    if not has_channels:
        return out

    # Scope a short answer to a question about this month's sales, never to a
    # generic cash question. An unrelated month or a gross total is not additive.
    context = focus in ('revenueCheck','revenue')
    same_month = (monthly or context) and not OTHER_PERIOD.search(z)
    if not channels and AVAILABLE.search(z):
        return out
    if len(channels)!=2 or any(len(rows)!=1 for rows in channels.values()):
        out.clarify = 'channels'
        return out
    pairs = [channels[key][0] for key in CHANNELS]
    total = sum(v for _,v in pairs)
    explicit = len(totals)==1 and totals[0][1]==total
    if (not same_month and not OTHER_PERIOD.search(z) and not UNCERTAIN.search(z)
            and not OVERLAP.search(z) and not totals and len(amounts)==2 and total<=100_000_000_000
            and not re.search(r'\b(?:khong|tru|phi|chua)\b',z)):
        out.pending={key:rows[0][1] for key,rows in channels.items()}
    if (not same_month or UNCERTAIN.search(z) or (OVERLAP.search(z) and not explicit)
            or re.search(r'\b(?:khong|tru|phi|chua tinh|chua cong)\b',z)
            or total>100_000_000_000 or (totals and not explicit)
            or not (explicit or re.search(r'\b(?:them|cong|ngoai ra|rieng|va|nua)\b|\+',z))):
        out.clarify = 'channels'
        return out
    for key,(marker,value) in zip(CHANNELS,pairs):
        out.bind(marker,key,value)
    if explicit:
        out.bind(totals[0][0],'revenue',total)
    else:
        out.values['revenue'] = total
    out.parts = tuple(m for m,_ in pairs)
    return out


def obsolete(old, values):
    """A replacement total without a breakdown cannot inherit stale channels."""
    if 'revenue' not in values:
        return set()
    removed = {'pendingRevenue'} & old.keys()
    if values['revenue']!=old.get('revenue') and not all(k in values for k in CHANNELS):
        removed.update(old.keys() & set(CHANNELS))
    return removed


def detail(f, calc):
    rows = []
    if all(k in f for k in CHANNELS):
        rows.append('Doanh thu tháng tự khai gồm '+money(f['transferSales'])+' qua QR hoặc chuyển khoản và '+money(f['cashSales'])+' tiền mặt.')
    if 'equipmentCost' in f:
        rows.append(f.get('equipmentType','Thiết bị')+' dự kiến '+money(f['equipmentCost'])+', tách khỏi tiền hàng phải trả.')
    if 'operatingCosts' in calc:
        rows.append('Chi kinh doanh '+money(calc['operatingCosts']['value'])+'/tháng.')
    if 'operatingBalance' in calc:
        rows.append('Sau chi kinh doanh còn '+money(calc['operatingBalance']['value'])+'.')
    if 'balance' in calc:
        rows.append('Sau các khoản đã khai còn '+money(calc['balance']['value'])+'/tháng. Chưa xác định mức trả nợ mới.')
    if 'pendingRevenue' in f:
        rows.append('Cần xác nhận kỳ của khoản thu '+money(f['pendingRevenue'])+'.')
    return ' '.join(rows)


def grounded_answer(out, f, calc, values, text, rendered, focus):
    """Enforce the material clarification or supply a missing calculation after validation."""
    en = lang.english()
    if out.clarify=='channels':
        if en:
            return 'I have kept the two amounts separate. Are cash and transfer or QR sales for the same month, without overlap?', 'revenueCheck'
        return 'Mình chưa cộng hai khoản thu. Tiền mặt và tiền qua QR hoặc chuyển khoản có cùng tháng và tách riêng nhau không?', 'revenueCheck'
    if out.clarify=='equipment':
        if en:
            return 'How much do you expect to spend on equipment alone?', 'other'
        return 'Bạn cho biết tổng chi riêng cho các thiết bị dự tính mua được không?', 'other'
    if 'pendingRevenue' in values:
        if en:
            estimate = f"Estimated monthly revenue from sales volume is {lang.amount(calc['sales']['value'])}. " if 'sales' in calc else ''
            return estimate+f"Does {lang.amount(f['pendingRevenue'])} cover the same month and include cash and transfers?", 'revenueCheck'
        estimate = 'Theo lượng bán, doanh thu ước tính là '+money(calc['sales']['value'])+'/tháng. ' if 'sales' in calc else ''
        return estimate+'Khoản '+money(f['pendingRevenue'])+' bạn vừa nêu là doanh thu cùng tháng, đã gồm cả tiền mặt và chuyển khoản chưa?', 'revenueCheck'
    if 'variance' in calc and (set(SALES+('revenue',)) & values.keys()):
        if en:
            return (f"Sales volume implies monthly revenue of {lang.amount(calc['sales']['value'])}. "
                    f"That differs from the reported {lang.amount(f['revenue'])} by {lang.amount(calc['variance']['value'])}. "
                    "Do both totals include cash and transfers for the same month?", 'revenueCheck')
        if ('[variance]' not in text or '[sales]' not in text or '[revenue]' not in text or '?' not in text
                or not re.search(r'tiền mặt|chuyển khoản|quét mã|qr',text,re.I)
                or not re.search(r'tháng|cùng kỳ|cùng kì',text,re.I)):
            return ('Tính theo lượng bán được '+money(calc['sales']['value'])+'/tháng, lệch '+
                    money(calc['variance']['value'])+' so với '+money(f['revenue'])+' bạn khai. Hai số có cùng tháng và cùng gồm cả tiền mặt lẫn chuyển khoản không?', 'revenueCheck')
        return rendered,'revenueCheck'
    if out.balance_query and 'balance' not in calc and ('sales' in calc or 'revenue' in f):
        if en:
            return 'I need your expenses to estimate what remains. What do goods or materials cost each month?', 'goods'
        return 'Mình chưa có chi phí để tính phần còn lại. Tiền hàng hoặc nguyên liệu mỗi tháng khoảng bao nhiêu?', 'goods'
    if out.balance_query and 'balance' in calc:
        missing = [label for k,label in [('goods','tiền hàng'),('rent','mặt bằng'),('wages','lương'),
                   ('other','chi khác'),('home','sinh hoạt'),('debt','nợ cũ')]
                   if k not in f and not (k=='goods' and 'stock' in calc)]
        if not missing and '[balance]' in text and '?' not in text and '[operatingCosts]' in text and '[operatingBalance]' in text:
            return rendered,focus
        amount = calc['balance']['value']
        if en:
            source = 'reported monthly revenue' if 'revenue' in f else 'estimated monthly sales'
            result = 'remaining balance' if amount>=0 else 'shortfall'
            answer = f"Based on {source}, the {result} after reported expenses is {lang.amount(abs(amount))}."
            if 'operatingBalance' in calc:
                answer += (f" Operating costs are {lang.amount(calc['operatingCosts']['value'])}, "
                           f"leaving an operating balance of {lang.amount(calc['operatingBalance']['value'])}.")
            if missing:
                costs = {'tiền hàng':'cost of goods','mặt bằng':'rent','lương':'payroll','chi khác':'other expenses',
                         'sinh hoạt':'living costs','nợ cũ':'existing debt payments'}
                answer += ' This excludes '+', '.join(costs[item] for item in missing)+'.'
            if 'variance' in calc or 'pendingRevenue' in f:
                answer += ' Revenue still needs to be checked.'
            return answer+' This estimate alone cannot establish affordable repayments.', 'none'
        answer = ('Theo doanh thu tháng tự khai' if 'revenue' in f else 'Theo ước tính từ lượng bán')
        answer += ', sau các khoản đã khai '+('còn ' if amount>=0 else 'thiếu ')+money(abs(amount))+'.'
        if 'operatingBalance' in calc:
            answer+=' Chi kinh doanh là '+money(calc['operatingCosts']['value'])+', sau phần này còn '+money(calc['operatingBalance']['value'])+'.'
        if missing:
            answer+=' Chưa tính '+', '.join(missing)+'.'
        if 'variance' in calc or 'pendingRevenue' in f:
            answer+=' Doanh thu vẫn cần đối chiếu.'
        return answer+' Chưa thể dùng số này để kết luận mức trả góp.', 'none'
    if 'cashSales' in values and not out.balance_query and ('[revenue]' not in text or '?' in text and focus in ('revenue','revenueCheck','other')):
        if en:
            return (f"Monthly sales are {lang.amount(f['revenue'])}, including {lang.amount(f['transferSales'])} "
                    f"via QR or transfer and {lang.amount(f['cashSales'])} in cash. Usable funds are tracked separately.", 'none')
        return ('Tổng thu tháng là '+money(f['revenue'])+', gồm '+money(f['transferSales'])+
                ' qua QR hoặc chuyển khoản và '+money(f['cashSales'])+' tiền mặt. Mình giữ riêng số tiền có thể dùng để thanh toán.', 'none')
    return rendered,focus
