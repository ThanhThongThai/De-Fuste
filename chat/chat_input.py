"""Map explicit English units and financial phrases to the existing typed parsers.

Applied locally, never sent as raw text. A language change controls output only.
Both languages keep DD/MM/YYYY, VND and the same case window.
"""
import re

_NUMBER = r'(?:\d{1,3}(?:[ ,.\u00a0]\d{3})+|\d+(?:[.,]\d+)?)'
_MAGNITUDE = r'(?:billions?|bn|millions?|mn|m|thousand|k)'
_PREFIX = re.compile(r'\bvnd\s*('+_NUMBER+r')(?:\s*('+_MAGNITUDE+r')\b)?(?![\w.,]\d|\w)')
_UNITS = re.compile(r'(?<=\d)\s*('+_MAGNITUDE+r')\b(?:\s*(?:vnd|dong)\b)?')
_NUMBERS = dict(one=1,two=2,three=3,four=4,five=5,six=6,seven=7,eight=8,nine=9,ten=10)
_NUMBER_WORD = re.compile(r'\b('+'|'.join(_NUMBERS)+r')(?=\s+(?:millions?|billions?|thousand|weeks?|days?|months?)\b)')
_COMPLEX = re.compile(r'\b(?:[a-z]+ty|thousand|hundred|point|half)(?: and)?[ -]+$')


def currency(z):
    """Accept VND before a complete amount. Never strip identifiers or unqualified digits."""
    def prefix(m):
        return m[1] + " " + (m[2] or "vnd")
    return _PREFIX.sub(prefix, z)


def _units(z):
    def number(m):
        if _COMPLEX.search(z[:m.start()]):
            return m[0]
        return str(_NUMBERS[m[1]])
    z = _NUMBER_WORD.sub(number, z)
    z = currency(z)
    def unit(m):
        return ' ' + {'m':'trieu', 'b':'ty', 't':'nghin', 'k':'nghin'}[m[1][0]]
    z = _UNITS.sub(unit, z)
    if re.search(r'\d+[,.]\d{3}\s*(?:ty|ti|trieu|tr|cu)\b', z):
        raise ValueError('Hãy dùng số nguyên với đơn vị nhỏ hơn để tránh nhầm lẫn.')
    return z


# Keep the sensitive input allowlist downstream of this normalisation. A recognised
# word indicates its role, never a value, customer identifier or invented date.
_SME = [
    (r"(?:i|we) (?:sell|serve) (?:noodles|meals|food|sandwiches|soup|snacks)", "ban do an"),
    (r"no (?:current |existing |outstanding |other |monthly )*(?:debt|debts|loans?|repayments?)|"
     r"(?:do not|don't) have (?:any )?(?:current |existing |outstanding )*(?:debts?|loans?)", "khong co no"),
    (r"no (?:cafe |business )?(?:revenue|sales)(?: yet)?", "chua co doanh thu"),
    (r"no (?:confirmed |agreed |known |fixed |exact |specific |collection |payment )*date(?: yet)?|"
     r"(?:collection |payment )?date (?:is )?(?:still )?(?:unknown|unclear|unconfirmed|not set)|undated", "chua chot ngay"),
    (r"(?:the )?day after tomorrow", "ngay kia"),
    (r"(?:the )?end of (?:this |the )?week|this weekend", "cuoi tuan nay"),
    (r"(?:the )?end of next week|next weekend", "cuoi tuan sau"),
    (r"(?:the )?end of (?:this |the )?month", "cuoi thang nay"),
    (r"next month", "thang sau"),
    (r"(?:receive|expect|collect|expect to receive) (?:a |the )?payment|"
     r"(?:receivable|incoming payment|expected receipt) (?:is |will be )?due|"
     r"(?:buyer|customer|client) (?:will |may |should )?(?:pay|transfer) (?:us|me)", "khoan thu"),
    (r"receivables?|expected receipt|collection date|incoming payment|(?:buyer|customer|client) (?:owes|will pay|promised to pay)", "khoan thu"),
    (r"(?:verbal|oral) (?:agreement|confirmation|promise)|verbally", "xac nhan bang loi"),
    (r"(?:supplier|vendor) (?:has )?(?:just )?(?:agreed to|confirmed|granted|allowed) (?:a |an )?(?=\d+)", "nha cung cap dong y cho lui "),
    (r"(?:supplier|vendor) (?:has )?(?:not agreed|refused|declined)", "nha cung cap khong dong y cho lui"),
    # Keep the direction before privacy filtering. "Wants to pay me" is the
    # opposite of a request for payment, so require the amount immediately.
    (r"(?:supplier|vendor) (?:wants|requests|demands|is asking for|asks for|requires) (?:payment of )?(?=\d)|"
     r"(?:i|we) owe (?:my |our |the |a )?(?:supplier|vendor)(?= \d)", "phai tra nha cung cap "),
    (r"(?:supplier|vendor) (?:wants to pay|owes|will pay) (?:me|us)", "khoan thu"),
    (r"goods payment|pay (?:the |my )?(?:supplier|vendor)|supplier payment|pay for goods", "tra tien hang"),
    (r"payment deadline|deadline|payment is due|due date", "han thanh toan"),
    (r"correction|actually|i meant", "dinh chinh"),
    (r"not (?:in )?(?=(?:the )?(?:this|next|tomorrow|\d+\s+(?:week|day|month)))", "khong phai "),
    (r"total (?:estimated )?(?:costs?|budget|expenses?|spending)|total estimate", "tong chi"),
    (r"set[- ]?up(?: costs?)?|start[- ]?up costs?|initial costs?", "setup"),
    (r"operating (?:expenses?|costs?|budget)|operations?|running costs?|operating", "van hanh"),
    (r"(?:gross |total )?savings|i (?:have )?saved", "tiet kiem"),
    (r"(?:cash |funds? )?available|usable(?: funds?)?|can (?:actually )?use|cash on hand", "dung duoc"),
    (r"reserved?|set aside|keep aside|emergency fund", "de rieng"),
    (r"salary|personal income", "luong ca nhan"),
    (r"(?:living|household|personal) (?:costs?|expenses?)", "sinh hoat"),
    (r"(?:prospective|tentative|future|possible|potential|planned) (?:monthly )?(?:loan )?(?:repayments?|payments?|instalments?|installments?)|"
     r"(?:could|can) (?:afford to )?(?:repay|pay back|pay(?=.{0,50}if i (?:borrow|take)))|repayment capacity", "du tinh tra gop"),
    (r"(?:loan )?(?:instalments?|installments?|repayments?)", "tra gop"),
    (r"do (?:i|we) (?:still )?need to borrow", "can vay khong"),
    (r"(?:want|need|plan|would like) to borrow", "muon vay"),
    (r"if i (?:borrow|take (?:out )?a loan)", "neu toi vay"),
    (r"what if|if|assuming|suppose|hypothetically", "neu"),
    (r"(?:already )?(?:including|includes?|included|covers both)", "bao gom"),
    (r"in addition to|plus", "cong them"),
    (r"and|but", "va"),
    (r"or|uncertain|not sure|unsure", "hoac"),
    (r"gap|shortfall|short|how much (?:more|am i missing)", "thieu"),
    (r"(?:per|a|each|every) month|monthly", "moi thang"),
    (r"(?<=/)month|months?", "thang"),
    (r"orders?", "don"),
    (r"qr sales|bank transfers?", "chuyen khoan"),
    (r"cash sales", "tien mat"),
    (r"revenue|sales", "doanh thu"),
    (r"day[s]? (?:a|each|per) month", "ngay moi thang"),
]

_RM = [
    (r"operating (?:costs?|expenses?)|operational (?:costs?|expenses?)|opex", "chi phi van hanh"),
    (r"(?:cut|reduce|lower|decrease)(?: the)?", "giam"),
    (r"reduction in|cut in", "giam"),
    (r"by (?=\d)", ""), (r"to (?=\d+\s*(?:percent|%))", "con "),
    (r"percent", "phan tram"),
    (r"days?", "ngay"), (r"weeks?", "tuan"),
    (r"late|delayed|delay", "cham"),
    (r"defer|postpone|extend", "lui"),
    (r"instalments?|installments?|periods?", "ky"),
    (r"repay(?:ment)?(?: on)?|maturity(?: on)?", "tra"),
    (r"draw(?:down)?(?: on)?|disbursement(?: on)?", "rut"),
    (r"existing (?:loan|debt)", "no cu"),
    (r"household expenses|living costs", "sinh hoat"),
    (r"owner(?:'s)? (?:funds|contribution|equity)", "von chu"),
    (r"unexpected", "dot xuat"),
    (r"start over|reset assumptions", "lam lai tu dau"),
    (r"default|original", "mac dinh"), (r"overview", "tong quan"),
    (r"combine|also|still", "ket hop"),
]

def _vocabulary(rows):
    pattern = re.compile(r"\b(?:" + "|".join("("+expr+")" for expr, _ in rows) + r")\b")
    return lambda z: pattern.sub(lambda m: rows[m.lastindex-1][1], z)


_sme = _vocabulary(_SME)
_rm = _vocabulary(_RM)


def intake(z):
    # Only map actual English phrases. In Vietnamese the unaccented word "no"
    # can mean debt, so never replace it in isolation.
    z = _sme(_units(z))
    z = re.sub(r'\bcho lui (\d+)[ -]days?(?: extension)?\b',r'cho lui \1 ngay',z)
    z = re.sub(r'\bdays? moi thang\b', 'ngay moi thang', z)
    z = re.sub(r'\b(\d+) first thang\b', r'\1 thang dau', z)
    return z


def desk(z):
    z = _rm(_units(z))
    def whole_millions(match):
        amount = int(re.sub(r"[ ,.\u00a0]", "", match[1]))
        if amount % 1_000_000:
            raise ValueError("Use whole millions of VND for this simulation.")
        return f"{amount // 1_000_000} trieu"
    z = re.sub(r'(?<![\d.,])(\d{1,3}(?:[ ,.\u00a0]\d{3}){2,}|\d{7,})\s*vnd\b', whole_millions, z)
    z = re.sub(r'\bgiam (\d+(?:[.,]\d+)?\s*(?:%|phan tram)) of (?:the )?chi phi van hanh',r'giam \1 chi phi van hanh', z)
    z = re.sub(r'\b(?:a )?(\d+(?:[.,]\d+)?\s*(?:%|phan tram)) (?:giam(?: in)?|savings? in) chi phi van hanh',
               r'giam \1 chi phi van hanh', z)
    return ' '.join(z.split())
