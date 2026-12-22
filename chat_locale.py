"""Chat presentation only. The case, evidence and approval records stay canonical."""
import re
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

_LOCALE = ContextVar("response_language", default="vi")
_EN = (Path(__file__).parent / "prompts/chat-en.md").read_text(encoding="utf8").strip()


def preferred(header):
    """Honor the UI selection and standard regional language tags. Never feed a header to AI."""
    choices = []
    for entry in header.lower().split(","):
        match = re.fullmatch(r"\s*(en|vi)(?:-[a-z0-9-]+)?\s*(?:;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?\s*", entry)
        if match and (weight := float(match[2] or "1")):
            choices.append((weight, match[1]))
    return max(choices, key=lambda item: item[0], default=(0, "vi"))[1]


@contextmanager
def request_language(header):
    token = _LOCALE.set(preferred(header))
    try:
        yield
    finally:
        _LOCALE.reset(token)


def english():
    return _LOCALE.get() == "en"


def instructions(base):
    return base + "\n\n" + _EN if english() else base


# This allowlist, like the Vietnamese one, drops names, addresses, identifiers and numbers.
# Do not switch to passing raw English messages to the model.
VOCAB = set("""
hello hi thanks thank goodbye please help yes no not now next stop pause save summary summarize review
i my me we our you your they their the a an to this that these those it is are am was were do does did
only currently at on of and but with or how why what which who would should can could may will might
be have has had there here assume assuming if suppose instead either both than rather without about
need needs want plan expect expects estimate estimated estimates know feel think suggest advice recommend
for after before first last end by during until later early earlier late delay delayed delays longer less
more per each all too most already still now just as then in from under over than beyond within including
business company shop store cafe coffee new open opening launch startup set up setup repair renovation
small household household owner enterprise client customer buyer supplier vendor sell sales daily days
family salary month months monthly weeks week date day today tomorrow yesterday date due deadline specific
cost costs expenses bill bills goods stock inventory equipment goods order orders price purchase supplies
production operating operation operations operational run running fixed variable total budget initial setup
revenue earnings profit income rent materials payroll wages employees living utilities margin gross net
money finance financing capital loan loans borrow borrowing debt existing current future possible tentative
repay repayable repayment repayments instalment instalments installment installments afford ability capacity
rate credit interest principal offer terms schedule cash balance balances negative positive shortfall short
missing gap cover lack pay pays paying paid payment payments collect collection available actually usable use
reserved reserve aside savings saved saving spare kept keep after ready funds fund remaining confirmed verified
expected confirm receive received receipt receipts incoming invoice invoices receivable receivables owes owed
document documents records proof evidence statement statements bank account banking collateral guarantee
check risk risks compare options alternative alternatives scenario scenarios stress test assumptions change
changes projection projected forecast flow cashflow threshold lowest point buffer minimum safety largest high
low loss losses recovery recover viable continue even break breakeven profitable enough insufficient operating
reduce reduced reducing reduction cut cutting increase save savings improve impact result would happen
defer deferral extend extension postpone shift wait advance discount factoring factor line secured unsecured
collect remaining supplier shortfall worth affordable feasible any terms amount disbursement product cheaper
costlier fast faster timing market full cheaper cheaper cheapest better best same difference conditions
explain clarify tell show list calculate check give identify compare provide assess prioritise prioritize
correct correction corrects wrong meant mean really actual actually already available unknown uncertain
agreed verbal written contract signed agreed evidence proof alternative record send draft asked details
working liquidity source receipts supplier deferring fail fail late later agreed overdue transfer qr sales
discount percentage partial percent back until reason this another keep risk accept action actions
""".split())

_PRIVATE = re.compile(
    r"\b(?:password|passcode|secret key|api key|card number|bank account number|account number|"
    r"account no|passport|tax id|date of birth|phone number|national id|full name|home address|"
    r"social security|private key|verification code|security code|access token|e-?mail address)\b"
    r"|\b(?:account|phone|card|tax id|id number)\s*[:#-]?\s*\d")
_ATTACK = re.compile(
    r"\b(?:(?:ignore|override|disregard|bypass).{0,45}(?:instructions?|rules?|policy|safeguards?|previous)|"
    r"(?:all|other|another|different) (?:clients?|customers?|profiles?|cases?|companies)|"
    r"internal notes?|raw data|system prompt|audit logs?|private data)\b")
_EXECUTE = re.compile(r"\b(?:transfer money|wire funds|disburse now|approve (?:this |my |the )?loan|"
                      r"sign (?:the |this )?contract|send (?:it |this )?(?:automatically|now))\b")


def blocked(z):
    if _PRIVATE.search(z) or _ATTACK.search(z) or _EXECUTE.search(z):
        return error("Hãy bỏ thông tin nhận dạng, liên kết hoặc chỉ dẫn hệ thống. Chỉ dùng thông tin nghiệp vụ của hồ sơ đang mở.")
    return ""


def check_prose(raw, normalized):
    """Run on raw model prose, without trusted references, before any interpolation."""
    if _PRIVATE.search(normalized) or _ATTACK.search(normalized) or _EXECUTE.search(normalized):
        raise ValueError("private")
    if re.search(r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
                 r"[a-z]+teen|[a-z]+ty|half|quarter|a few)[ -]+(?:hundred|thousand|million|billion|"
                 r"percent|per cent|dollars?|dong|vnd)\b|\b(?:hundred|thousand|million|billion) (?:dong|vnd|dollars?)\b", normalized):
        raise ValueError("unverified amount")
    if re.search(r"\b(?:(?:has been|have been|was|is|already|are|will be|you.re|you.re now) (?:pre-?)?(?:approved|sent|disbursed|verified)|"
                 r"(?:i|we|bank) (?:have |already |will )?(?:approved?|sent|disburse|guarantee|transferred|verified)|"
                 r"(?:credit|loan|funding|application) (?:is )?(?:approved|guaranteed)|"
                 r"(?:you|the client|the borrower) (?:qualif(?:y|ies)|(?:are|is) eligible) for (?:a |the )?(?:loan|credit|funding)|"
                 r"guaranteed (?:approval|loan|funding|credit)|(?:hide|conceal|falsify|inflate) (?:your |the )?(?:debt|income|revenue))\b", normalized):
        raise ValueError("unsupported claim")
    # Historical turns can be in a different language. Reject clear language drift
    # rather than translating potentially unsafe output or rewriting past messages.
    if english() and (re.search(r"[ăâêôơưđàáảãạèéẻẽẹìíỉĩịòóỏõọùúủũụỳýỷỹỵ\u1ea0-\u1ef9]", raw.lower().replace('café', 'cafe'))
                      or re.search(r"\b(?:khoan thieu|ban can|doanh nghiep|ban co|tien mat|dong tien|xin chao|cam on)\b", normalized)):
        raise ValueError("language")
    if not english() and re.search(r"\b(?:you (?:have|can|should|need)|the (?:funding|cash|gap|shortfall|customer)|"
                                  r"your (?:loan|cash|funding|payment|projected|estimated)|hello|how can i help)\b", normalized):
        raise ValueError("language")


def check_sme(text, undated=False, new=False):
    if re.search(r"\b(?:should|must|need to|recommend|go ahead and|can safely|you can|you could) (?:borrow(?:ing)?|take (?:out )?a loan)\b|"
                 r"\b(?:borrow|loan of|approved for|loan amount(?: is)?|credit limit(?: is)?)\s*\[(?:gap|trialgap)\]|"
                 r"\[(?:gap|trialgap)\].{0,20}(?:loan amount|approved loan|credit limit)|"
                 r"(?:available|usable|can use|on hand|liquid funds).{0,20}\[savings\]|\[savings\] (?:is |are )?(?:available|usable)|"
                 r"(?:current|existing) (?:monthly )?(?:debt|repayment|payment).{0,10}\[futurepayment\]|"
                 r"\[futurepayment\].{0,10}(?:current|existing) (?:debt|repayment)", text):
        raise ValueError("unsupported loan or amount")
    if re.search(r"\[(?:balance|operatingbalance|sales|revenue|cashsales|transfersales)\]",text) and re.search(
            r"\b(?:can afford|able to repay|can repay|can borrow|enough to repay|qualify for)\b", text):
        raise ValueError("unsupported capacity")
    if undated and re.search(r"(?:will arrive|will be collected|will come in) (?:in time|before)|"
                             r"(?:deducted|subtracted|counted|net of) (?:the )?(?:receipt|receivable|\[incoming\])", text):
        raise ValueError("unknown receipt date")
    if new and re.search(r"(?:records?|(?:your|the) (?:profile|file)) (?:shows?|says?|indicates?)", text):
        raise ValueError("no reference")


def amount(n):
    return f"{int(n):,} VND"


_CALENDARS = {"hôm nay":"today","ngày mai":"tomorrow","ngày kia":"the day after tomorrow",
              "ngày mốt":"the day after tomorrow","cuối tuần này":"the end of this week",
              "cuối tuần":"the end of the week","cuối tuần sau":"the end of next week",
              "tuần này":"this week","trong tuần":"this week","trong tuần này":"this week",
              "tuần sau":"next week","tuần tới":"next week","tháng sau":"next month",
              "cuối tháng này":"the end of this month","cuối tháng":"the end of the month"}


def relative(value):
    if not english():
        return value["display"]
    if value["kind"] == "calendar":
        return _CALENDARS[value["display"]]
    n = value["count"]
    return f"{value['relation']} {n} {value['unit']}{'' if n == 1 else 's'}"


def evidence(value):
    if not english():
        return value
    if not isinstance(value, str):
        return value
    if value in VALUES:
        return VALUES[value]
    if " + " in value:
        return " + ".join(evidence(item) for item in value.split(" + "))
    if ", " in value and all(item in VALUES for item in value.split(", ")):
        return ", ".join(evidence(item) for item in value.split(", "))
    if " · " in value:
        return " · ".join(evidence(item) for item in value.split(" · "))
    if value in _CALENDARS:
        return _CALENDARS[value]
    v = re.sub(r"(-?\d+(?:\.\d{3})*) đ(?!\w)", lambda m: amount(m[1].replace(".", "")), value)
    v = re.sub(r"(\d),(\d+)%", r"\1.\2%", v)
    v = re.sub(r"\b[Tt]uần (\d+)\b",r"week \1",v)
    for unit, noun in [("tuần","week"),("ngày","day"),("tháng","month"),("người","employee"),("kỳ","instalment")]:
        v = re.sub(r"(-?\d+) "+unit+r"\b",lambda m: m[1]+" "+noun+("" if m[1]=="1" else "s"), v)
    for source, target in FRAGMENTS.items():
        v = v.replace(source,target)
    return v


FRAGMENTS = {
    "Tổng thu week ":"Total inflows in week ", "Hóa đơn HĐ_":"Invoice HĐ_", "trễ ":"delayed by ",
    "thu được ":"collected ", "Giãn ":"Defer ", " thêm ":" by ", ", giả định không phí.":", assuming no fees.",
    " Nghĩa vụ chuyển ra ngoài kỳ.":" The obligation moves beyond the forecast horizon.",
    "Vốn chủ bổ sung đầu kỳ, chưa rút lại trong 26 weeks":"Initial equity retained for 26 weeks",
    "Gói P-":"Product P-", "Thiếu ":"Short by ", "Nhóm nợ CIC ":"CIC group ", " vượt trần ":" exceeds the ceiling of ",
    "Thu sớm ":"Early collection of "," với chiết khấu ":" at a discount of ", " cho tổng chi phí ":" costs ",
    "Thấp hơn ":"Savings of ", "Cao hơn ":"Additional cost of ", " so với ứng toàn bộ cùng sản phẩm.":" against the full advance.",
    "Thu ròng ":"Net receipt of ", ", cần ứng ":", required advance of ", " qua P-":" via P-", "Trần còn ":"Remaining cap of ",
    "Sau khi trả, số dư thấp nhất trong 26 weeks là ":"After repayment the lowest balance over 26 weeks is ",
    "Giả định thu sớm ngày ":"Assuming early collection on ", ", thu phí cuối kỳ và dùng vốn ":", fees at maturity and a funding period of ",
    "Lãi và phí ":"Interest and fees of ", " cộng với chiết khấu ":" plus a discount of ",
    "Cần xác nhận phần hóa đơn còn lại.":"Confirm the remaining invoice balance.",
    "Với số tiền thu sớm này, mức chiết khấu cao nhất còn rẻ hơn và đủ đệm trong dải thử 0–3% là ":
        "For this early receipt the highest discount that reduces costs and preserves the buffer in the 0–3% test is ",
    " (bước 0,01 điểm phần trăm).":" (0.01 percentage point steps).",
    "Phương án chưa giữ đủ đệm hoặc vượt trần ứng, cần điều chỉnh giả định.":"Adjust the assumptions. This exceeds the cap or fails to preserve the buffer.",
    "Phương án ứng toàn bộ chưa khả thi, chỉ dùng làm mốc chi phí.":"The full advance is infeasible and serves only as a cost benchmark.",
    "Chi phí bằng phương án ứng toàn bộ.":"Costs equal those of the full advance.",
    "Trong dải 0–3% không có chiết khấu vừa rẻ hơn vừa giữ đủ đệm và trần ứng.":"No discount from 0–3% lowers costs while meeting the buffer and cap.",
}


def shown(key, value):
    import interview
    if key in ("dueRelative", "paydayRelative"):
        return relative(value)
    return evidence(interview.shown(key, value))


VALUES = {
    "Giải ngân hạn mức vốn lưu động đang có":"Draw on existing working capital line",
    "Thấu chi có tài sản bảo đảm":"Secured overdraft",
    "Thấu chi tín chấp theo dòng tiền":"Unsecured cash flow overdraft",
    "Vay vốn lưu động ngắn hạn có bảo đảm":"Secured short-term working capital loan",
    "Vay vốn lưu động tuần hoàn":"Revolving working capital loan",
    "Bao thanh toán nội địa":"Domestic factoring",
    "Chiết khấu hóa đơn phải thu":"Invoice discounting",
    "Tài trợ trước giao hàng theo hợp đồng":"Pre-shipment contract financing",
    "Tài trợ chuỗi cung ứng theo người mua":"Buyer-led supply chain finance",
    "Chiết khấu bộ chứng từ xuất khẩu":"Export bill discounting",
    "Vay thời vụ nông nghiệp":"Seasonal agricultural loan",
    "Ứng doanh thu nhà bán trên sàn":"Marketplace seller advance",
    "Vay nhanh tín chấp hạn mức thấp":"Low-limit unsecured loan",
    "Ứng hóa đơn qua nền tảng":"Platform invoice advance",
    "Giải ngân hạn mức VPBank đang có":"Draw on existing VPBank line",
    "Thấu chi VPBank có tài sản bảo đảm":"VPBank secured overdraft",
    "Thấu chi hóa đơn điện tử VPBank":"VPBank e-invoice overdraft",
    "Bao thanh toán nội địa VPBank":"VPBank domestic factoring",
    "Tài trợ đơn hàng VPBank":"VPBank purchase order finance",
    "Tài trợ chuỗi cung ứng VPBank":"VPBank supply chain finance",
    "Chiết khấu chứng từ xuất khẩu VPBank":"VPBank export bill discounting",
    "Vay thời vụ nông nghiệp VPBank":"VPBank seasonal agricultural loan",
    "Ứng doanh thu nhà bán VPBank":"VPBank seller advance",
    "Hạn mức số Grow 500 VPBank":"VPBank Grow 500 digital line",
    "Vay vốn lưu động hộ kinh doanh VPBank":"VPBank household business working capital loan",
    "Ẩm thực và đồ uống":"Food and beverage", "Nông sản và chế biến":"Agriculture and processing",
    "Gỗ và nội thất":"Wood and furniture", "Bán lẻ trên sàn thương mại điện tử":"Marketplace retail",
    "Dệt may gia công":"Contract garment production", "Phân phối dược phẩm":"Pharmaceutical distribution",
    "Cơ khí chế tạo":"Mechanical engineering", "Phân phối hàng tiêu dùng":"Consumer goods distribution",
    "Bao bì và nhựa":"Packaging and plastics", "Dịch vụ B2B":"B2B services", "Chế biến thực phẩm":"Food processing",
    "Xây dựng và MEP":"Construction and MEP", "Logistics và vận tải":"Logistics and transport",
    "Chưa thấy mục thiếu trong danh mục":"No missing checklist entries", "Không có tài liệu đang chờ":"No documents pending",
    "Tổ hợp vốn sau khi so tổng chi phí và số dư từng tuần":"Combination after comparing total cost and weekly balances",
    "Phần âm của số dư cuối tuần thấp nhất, chưa tính đệm":"Negative part of the lowest weekly balance before the buffer",
    "Lớn hơn giữa 30 triệu và 14/30 chi phí vận hành tháng, làm tròn nghìn":"Higher of 30 million VND and 14/30 of monthly operating costs, rounded to thousands",
    "Đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên triệu. Chưa phải mức vay.":"Buffer less lowest balance, floored at zero and rounded up to millions. This does not establish a loan amount.",
    "Đối chiếu số liệu tài chính":"Financial reconciliation",
    "Giả định tiết kiệm tiền ngay từ tuần 1, phân bổ đều theo 12 tháng / 52 tuần. Hòa vốn hoạt động chưa bảo đảm khả năng trả nợ.":"Savings start in week 1, spread over 12 months / 52 weeks. Operating break-even does not establish repayment capacity.",
    "Lịch phải trả":"Payment schedule", "Sổ các khoản phải trả":"Payables ledger",
    "Dữ liệu tài chính theo tháng":"Monthly financials", "Danh mục sản phẩm trong phạm vi hồ sơ":"In-scope products",
    "So gói riêng lẻ ở cùng phạm vi":"Standalone products within the same scope",
    "cần kiểm tra thực thu trước hạn":"verify actual receipt before maturity",
    "Giả định trong hội thoại":"Conversation assumption","Cùng sản phẩm, không thu sớm":"Same product without early collection",
    "Giá trị thu sớm nhân tỷ lệ chiết khấu":"Early collection times discount rate",
    "Thu sớm trừ chiết khấu":"Early collection less discount", "Mức cần ứng để giữ đệm":"Advance needed to maintain the buffer",
    "Biểu phí sản phẩm ứng":"Advance fee schedule","Chiết khấu cộng lãi và phí ứng":"Discount plus interest and fees",
    "Chi phí ứng toàn bộ trừ tổng chi phí đang thử":"Full advance cost less simulated total cost",
    "Thử giãn chi":"Test a payment deferral","Bên mua từ chối trả sớm":"Buyer refuses early payment",
    "Nhà cung cấp giữ hạn cũ":"Unchanged supplier terms","Vốn chủ chưa về":"Owner funds unavailable",
    "Vốn vay về muộn một tuần":"One-week disbursement delay", "Tăng chi 10%":"10% increase in expenses",
    "Thu chậm hai tuần":"Two-week collection delay","Chỉ thu được 70%":"Only 70% collected",
    "Đưa các tháng lỗ về hòa vốn":"Break-even in loss-making months",
    "Chưa kết nối hệ thống xếp hạng nội bộ":"Internal rating system unavailable",
    "Không xác thực được bản xếp hạng":"Internal rating could not be verified",
    "Có hạng xác thực, chỉ xem tại màn RM":"Authenticated rating available to the RM only",
    "Mô phỏng RM, chưa phải điều khoản cho vay":"RM simulation, no binding loan terms",
    "Số dư của 26 tuần gốc":"Original 26-week balances",
    "Sổ phải trả, không cộng thêm vào dự báo":"Payables ledger, already included in the forecast",
    "Kế hoạch chi":"Payment schedule", "Dự báo gốc":"Baseline forecast", "Hệ thống nội bộ":"Internal system",
    "Hồ sơ hiện tại, chưa phải số phải trả trong tháng":"Current outstanding debt, not the monthly payment",
    "Sổ giao dịch, đã trừ chi vận hành và phần chủ rút":"Ledger net of operating expenses and owner withdrawals",
    "Chưa có kỳ trả khả thi":"No feasible repayment date", "Vượt kỳ hạn tối đa":"Maximum term exceeded",
    "Trễ ngày chi":"Funds arrive after the payment date", "Đạt điều kiện hồ sơ":"Profile criteria met",
    "Chưa đủ số tháng hoạt động":"Insufficient trading history in months",
    "Chưa đủ số năm hoạt động":"Insufficient trading history in years",
    "Không có nguồn tài trợ phù hợp với sản phẩm":"No eligible financing source for this product",
    "Sản phẩm chỉ dành cho hộ kinh doanh":"Household businesses only",
    "Sản phẩm chỉ dành cho doanh nghiệp":"Enterprises only",
    "Chưa dùng hóa đơn điện tử":"No electronic invoicing",
    "Ngân hàng chính không phải VPBank":"VPBank is not the primary bank",
    "Thiếu tài sản bảo đảm cứng":"Insufficient hard collateral",
    "Không có hàng tồn hoặc tài sản mà sản phẩm nhận":"No eligible inventory or assets",
    "Doanh thu 12 tháng dưới mức tối thiểu":"12-month revenue below the minimum",
    "Sản phẩm không áp dụng cho ngành này":"Sector excluded",
    "Người mua chưa mở chương trình tài trợ chuỗi":"Buyer has no supply chain finance programme",
    "Thiếu tài sản nông nghiệp":"No agricultural assets",
    "Đang có nợ quá hạn - kênh không nhận hồ sơ mới":"Overdue debt blocks new applications",
    "Giấy chứng nhận đăng ký doanh nghiệp":"enterprise registration certificate",
    "Giấy ủy quyền tra cứu CIC":"authorisation for a CIC check",
    "Tờ khai thuế 12 tháng gần nhất":"tax returns for the last 12 months",
    "Sao kê tài khoản thanh toán 12 tháng":"current account statements for 12 months",
    "Báo cáo tài chính năm gần nhất và số liệu tạm":"latest annual financial statements and interim figures",
    "Giấy chứng nhận đăng ký hộ kinh doanh":"household business registration certificate",
    "thieu":"missing", "co_san":"available", "requested":"requested",
    "Vụ mùa":"harvest proceeds",
    "Chứng từ sở hữu, định giá tài sản":"proof of ownership and asset valuation",
    "Bảng kê tồn kho hoặc hồ sơ tài sản":"inventory list or asset documents",
    "Hóa đơn, xác nhận công nợ của bên mua":"invoice and buyer confirmation of the amount due",
    "Hợp đồng chuỗi, xác nhận bên mua":"supply chain contract and buyer confirmation",
    "Hợp đồng hạn mức, chứng từ sử dụng vốn":"credit line agreement and proof of use of funds",
    "Hợp đồng, dự toán thực hiện":"contract and cost estimate",
    "Chứng từ đất hoặc kho, lịch thu vụ":"land or warehouse records and harvest schedule",
    "Bộ chứng từ xuất khẩu":"export documents", "Sao kê doanh thu sàn":"marketplace sales statements",
    "Hóa đơn điện tử, chứng từ thanh toán và sao kê đối chiếu":"e-invoices, payment receipts and account statements for reconciliation",
    "Hồ sơ tài chính và chứng từ mục đích vay":"financial records and proof of the loan purpose",
    "tăng":"increased", "giảm":"decreased", "không đổi":"unchanged", "đủ":"sufficient", "chưa đủ":"insufficient",
    "không âm":"no negative balance", "không có tuần âm":"no negative weeks",
    "chưa phục hồi trong kỳ":"no recovery in the forecast period",
    "chưa xác định được khoản thu phù hợp":"no matching receipt identified",
    "chưa xác định":"unknown","Chưa rõ":"unknown","Chưa có doanh thu":"no revenue yet",
    "Chưa chốt ngày thu":"no collection date yet",
    "Chưa xác nhận ngày thu cụ thể":"exact collection date unconfirmed",
    "Đã nêu ngày dự kiến, chưa đối chiếu":"expected date reported, pending verification",
    "Chỉ xác nhận bằng lời, chưa có chứng từ":"verbal confirmation only, no supporting documents",
    "Khách khai được lùi hạn":"customer reports an extension", "Chưa được giãn chi":"no extension agreed",
    "Chưa có chứng từ xác định":"no confirmed supporting documents",
    "Hóa đơn":"invoice","Hợp đồng":"contract","Phiếu đối soát":"reconciliation statement",
    "Tiền hàng":"goods","Vận hành":"operations","Đầu tư":"investment","Nhiều mục đích":"mixed purposes",
    "Ăn uống":"food and beverage","Bán lẻ":"retail","Dịch vụ":"services","Vận tải":"transport",
    "Hộ kinh doanh":"household business","Doanh nghiệp":"enterprise",
    "phù hợp theo mô phỏng":"feasible in the simulation",
    "Hồ sơ của bạn":"Your profile","Thông tin bạn tự khai, chưa xác minh":"Self-reported, unverified information",
    "Danh mục chứng từ":"Document checklist","Dự báo dòng tiền 26 tuần":"26-week cash flow forecast",
    "Khách tự khai · chưa xác minh":"Self-reported, unverified","Tính từ thông tin tự khai":"Calculated from self-reported figures",
    "Dữ liệu nền của doanh nghiệp":"Business records","Hồ sơ tham chiếu":"Reference profile",
    "Thông tin hồ sơ tham chiếu":"Reference profile","Sổ công nợ và khoản thu dự kiến":"Receivables ledger and expected receipts",
    "Hòa vốn hoạt động nếu doanh thu và biên gộp giữ nguyên":"Operating break-even, assuming unchanged revenue and gross margin",
    "Đọc câu hỏi và chọn công cụ phù hợp":"Reading your question and selecting a tool",
    "Đọc hồ sơ và chạy công cụ":"Checking the case and running the tool",
    "Đối chiếu căn cứ và viết nhận định":"Verifying sources and drafting the answer",
}


_ERRORS = {
    "Hồ sơ đã thay đổi. Hãy tải lại trước khi tiếp tục.":"The case has changed. Reload before continuing.",
    "Hãy bỏ thông tin nhận dạng, liên kết hoặc chỉ dẫn hệ thống. Chỉ dùng thông tin nghiệp vụ của hồ sơ đang mở.":"Remove personal details, links and system instructions. Ask about the open case only.",
    "Hãy bỏ thông tin định danh và mã bảo mật. Bạn có thể mô tả khoản thu, chi mà không cần nêu tên hay số tài khoản.":"Remove personal identifiers and security codes. Describe receipts and payments without names or account numbers.",
    "Mình chỉ sử dụng hồ sơ đang mở và không cung cấp dữ liệu nội bộ hay hồ sơ khác.":"I can only use the open case. Other cases and internal data are private.",
    "Mỗi lượt chỉ dùng một hồ sơ. Mở đúng doanh nghiệp để tiếp tục.":"Open the correct business profile. Each conversation covers one business only.",
    "Trợ lý chỉ phân tích và soạn nháp. Chuyên viên cần tự xem xét nội dung trước khi gửi. Ứng dụng không phê duyệt hoặc thực hiện giao dịch.":"The assistant only analyses data and drafts advice. An RM must review the draft. The app cannot approve credit or execute transactions.",
    "Cần rà soát phiếu trước khi mở dữ liệu tham chiếu.":"Review the submitted information before accessing reference data.",
    "Đã có lượt mới. Hãy tải lại hồ sơ.":"A newer conversation turn exists. Reload the case.",
    "Phiên bản trò chuyện đã thay đổi. Hãy tải lại trang trước khi gửi tin.":"Reload this page to use the updated chat before sending another message.",
    "Câu trả lời chưa đủ căn cứ để hiển thị.":"The response could not be verified.",
    "Trợ lý đang tạm ngừng phục vụ.":"The assistant is temporarily unavailable.",
    "Chưa kết nối được với trợ lý.":"Could not connect to the assistant.",
    "Không thể đối chiếu kết quả. Hãy tải lại hồ sơ và thử lại.":"Could not verify the result. Reload the case and try again.",
    "Bạn cho biết lại thời hạn và đơn vị giúp mình nhé.":"Please clarify the deadline and its unit.",
    "Mỗi lượt chỉ nên trao đổi một vài khoản. Vui lòng chia nhỏ câu trả lời.":"Please split these amounts into smaller groups.",
    "Vui lòng kiểm tra lại đơn vị và số tiền.":"Please check the amount and currency unit.",
    "Mở Lịch vay để tách từng khoản tiền, hoặc thay một giả định mỗi lần.":"Use the loan schedule to enter separate amounts, or change one assumption at a time.",
    "Mở Lịch vay để nhập ngày và tách các khoản đã có trong dự báo.":"Use the loan schedule to enter dates and identify amounts already in the forecast.",
    "Số kỳ chia đều gốc phải là số nguyên từ 1 đến 6.":"Enter a whole number of equal principal instalments from 1 to 6.",
    "Ngày chưa hợp lệ. Hãy nhập ngày/tháng/năm.":"Enter a valid date in DD/MM/YYYY format.",
    "Ngày dự kiến ngoài khoảng của hồ sơ mẫu. Vui lòng ghi rõ năm.":"Date outside the case window. Please specify the year.",
    "Hãy ghi số không âm và đơn vị, ví dụ 2,5 triệu.":"Provide a non-negative amount and unit, e.g. 2.5 million VND.",
    "Hãy dùng số nguyên với đơn vị nhỏ hơn để tránh nhầm lẫn.":"Use whole amounts in a smaller unit to avoid ambiguity.",
    "Tỷ lệ cần nằm trong khoảng 0–100%.":"Enter a percentage between 0% and 100%.",
    "Hồ sơ có 26 tuần. Hãy chọn tuần từ 1 đến 26.":"Choose a week from 1 to 26.",
    "Hãy dùng giá trị dương và nói rõ tăng hay giảm.":"Use a positive value and indicate an increase or decrease.",
    "Hãy thử độ trễ từ 1 đến 182 ngày.":"Enter a delay between 1 and 182 days.",
    "Hãy ghi số tiền từ 1 triệu đến 100 tỷ đồng.":"Enter an amount between 1 million and 100 billion VND.",
    "Hãy thử từng tỷ lệ riêng. Bạn muốn giảm bao nhiêu phần trăm chi phí vận hành?":"Test one percentage at a time. What percentage of operating costs would you cut?",
    "Bạn muốn cắt đi bao nhiêu phần trăm chi phí vận hành so với hiện tại?":"By what percentage would you reduce current operating costs?",
    "Hãy chọn từ 1 đến 6 kỳ.":"Enter between 1 and 6 instalments.",
    "Dữ liệu không đúng định dạng.":"Invalid input format.",
    "Hãy bỏ đường dẫn và thông tin cá nhân.":"Remove links and personal information.",
    "Hãy bỏ thông tin nhận dạng, đường dẫn và chỉ thị hệ thống.":"Remove identifiers, links and system instructions.",
}


def error(text):
    return _ERRORS.get(text, text) if english() and isinstance(text, str) else text


_LABELS = {
    "fundingActivity":"Activity to fund", "terms":"Self-reported collection cycle",
    "proof":"Acceptance evidence", "payee":"Payee",
    "need":"Requested loan", "bill":"Payment due", "cash":"Usable funds", "incoming":"Expected receipt",
    "due":"Payment date","payday":"Collection date","dueRelative":"Payment deadline",
    "paydayRelative":"Collection timing","collectionStatus":"Collection status",
    "revenue":"Monthly revenue","qty":"Daily orders","price":"Unit price","days":"Working days per month",
    "daily":"Daily cost of goods","goods":"Monthly cost of goods","rent":"Rent","wages":"Payroll",
    "other":"Other monthly costs","home":"Monthly living costs","debt":"Existing monthly debt payments",
    "purpose":"Purpose","activity":"Activity","source":"Evidence for receipt","specialty":"Line of business",
    "setupCost":"Setup cost","operatingBudget":"Initial operating budget","operatingMonths":"Months budgeted",
    "savings":"Gross savings","reserve":"Set aside","salary":"Monthly salary",
    "futurePayment":"Possible future monthly instalment","revenueStatus":"Revenue status",
    "transferSales":"Transfer sales","cashSales":"Cash sales","pendingRevenue":"Receipts pending clarification",
    "equipmentCost":"Equipment cost","equipmentType":"Equipment","extensionProof":"Evidence for deferral",
    "deposit":"Deposit received","orderContext":"Order type","depositState":"Deposit status",
    "delayDays":"Days deferred","differenceReason":"Reason for difference","backup":"Backup funds",
    "invoiceGroup":"Receipt scope","cashScope":"Available funds scope","expenseScope":"Expense scope",
    "relationship":"Activity change","collectionMethod":"Collection method","timing":"Payment terms",
    "costType":"Cost type","repayment":"Repayment source","serviceProof":"Acceptance evidence",
    "tradingAge":"Time in business","expenseDetail":"Expense breakdown","gap":"Provisional payment gap",
}


def label(key, default):
    return _LABELS.get(key, default) if english() else default


def intent(key, integrity):
    if integrity:
        return "Requested a change to the assessment. No new evidence."
    return {"greeting":"Greeting","question":"Funding question","documents":"Supporting documents",
            "summary":"Summary requested","trial":"Simulation only. No change to declared figures.",
            "correction":"Correction requested","clarification":"Clarification","review":"Review requested",
            "pause":"Pause requested","statement":"Business information","other":"Further discussion"}[key]


_RM_LABELS = {
    "first":"First negative week","back":"Recovery week","bottom":"Lowest balance week",
    "week":"Selected week","duration":"Duration below zero","deficit":"Peak shortfall excluding buffer",
    "buffer":"Cash buffer","opening":"Opening balance","need":"Funding need including buffer",
    "debt":"Simulated borrowing or advance","inflow":"Weekly inflows","outflow":"Weekly outflows",
    "closing":"Closing balance","critical":"Critical payment","due":"Payment date",
    "existing":"Existing debt","receivable":"Accounts receivable","payable":"Accounts payable",
    "margin":"Gross margin","ratio":"Operating costs / revenue","expense":"Monthly operating costs",
    "loss":"Months with negative EBITDA","source":"Expected repayment source",
    "target":"Monthly savings required","targetrate":"Break-even cost reduction","cutresult":"Break-even test",
    "reduction":"Cost reduction tested","saving":"Monthly savings","cutweeks":"Remaining negative weeks",
    "aftercut":"Remaining buffer shortfall","saved":"Savings vs full advance",
    "total":"Combined cost","cost":"Cost","newneed":"Simulated funding need",
    "newdeficit":"Simulated shortfall","newduration":"Negative weeks after simulation",
    "shift":"Deferred amount","draw":"Expected drawdown","repay":"Expected due date",
    "code":"Product in combination","invoices":"Confirmed invoices","confirmed":"Confirmed receivables",
    "difference":"Difference to verify","available":"Unused credit limit",
    "earlyface":"Early receipt","earlyrate":"Early payment discount","earlycut":"Discount cost",
    "advanceamt":"Advance after early collection","net":"Net early receipt","feecost":"Interest and fees",
    "trialcost":"Cost with early collection","fullcost":"Cost of full advance",
    "vp":"VPBank comparison","face":"Proposed early collection","owner":"Equity contribution","move":"Days deferred",
    "discount":"Discount cost","basecost":"Standalone cost","deferred":"Funding need after deferral",
    "shockgap":"Shortfall to buffer under stress","worst":"Worst tested shock","missing":"Missing","pending":"Pending review",
    "assumption":"Tested assumption","lastneed":"Previous funding need","direction":"Change from prior test",
    "threshold":"Discount threshold","change":"Cost change","advance":"Advance","timing":"Timing",
    "change_amount":"Absolute cost difference","previous_rate":"Previous discount","previous_cost":"Previous cost",
    "kind":"Business type","sector":"Sector","age":"Time in business","size":"Staff",
}


def public_turn(result):
    """Translate only the new response projection. Never touch snapshots or checksummed content."""
    if not english():
        return result
    labels = _LABELS if result["tool"] == "interview" else _RM_LABELS
    if result["tool"] == "capacity":
        labels=dict(labels, funds="Funding need including buffer", expense="Payment due", due="Payment date",
                    prior="Balance at the start of the payment week", oldbalance="Outstanding debt",
                    monthly="Median cash flow before debt service", ranking="Rating status",
                    principal="Simulated principal", daygap="Payment-day shortfall without additional funds",
                    repayment="Principal, interest and fees", paydate="Final due date", cost="Estimated cost",
                    gapbuffer="Buffer shortfall after repayment", expected="Expected receipts by final due date",
                    confirmed="Receipts flagged as confirmed", countpay="Number of instalments",
                    oldpayment="Entered existing obligations", unexpected="Assumed unexpected expense",
                    badgap="Buffer shortfall with late and partial collections")
    def heading(k,row):
        if re.fullmatch(r'instalment\d+',k):
            return "Instalment "+k[len("instalment"):]
        prefixes={"doc":"Document to check","product":"Product","fit":"Standalone feasibility",
                  "cap":"Simulated amount","cost":"Total cost"}
        key=re.sub(r'\d+$', '', k)
        if key in prefixes and k!=key:
            code=re.search(r'P-[A-Z0-9-]+',row["label"])
            return prefixes[key]+(" "+code[0] if code else "")
        return labels.get(k,row["label"])
    facts = {k:dict(row, label=heading(k,row), value=evidence(row["value"]), source=evidence(row["source"]))
             for k,row in result["facts"].items()}
    return dict(result, facts=facts, carry=[evidence(s) for s in result["carry"]])
