"""English text for new RM drafts only. Reuse the validated plan, decisions and figures.

No model call, translation of stored text or recomputation of the forecast.
The existing approval flow hashes this final text before any review.
"""
import re
from finance.engine import vn, pct
from chat.chat_locale import evidence, amount


def decision(first, f, selected):
    if first.startswith("Có thể cân nhắc phương án không vay"):
        return (f"Borrowing may be unnecessary if the supplier agrees to defer {amount(selected['shift'])} "
                f"by {selected['days']} days at no charge. Confirm the revised terms and actual collection date.")
    if first.startswith("Chưa chốt vay. Nếu chỉ dùng"):
        p=f['best']
        r=p['reserve']
        missing=" The repayment source is unknown." if not f['source'] else ""
        return (f"Hold off on borrowing. Using {p['code']} alone and repaying principal and fees at maturity "
                f"would leave a low of {amount(r['minimum'])} in week {r['week']}, {amount(r['gap'])} below the buffer."
                f"{missing} Confirm collections and explore equity funding or deferring payments.")
    if first.startswith("Chưa chốt vay. Khoản thu tuần"):
        return (f"Hold off on borrowing. The receipt in week {f['back']} lacks sufficient evidence "
                "from invoices, orders or harvest proceeds to use as a repayment source.")
    if first.startswith("Chưa chốt vay.") and "chưa xác nhận công nợ" in first:
        return f"Hold off on borrowing. Confirm the amount and date of {evidence(f['source']['label'])} with the buyer."
    if first.startswith("Có thể cân nhắc "):
        return (f"Consider {f['best']['code']} only after confirming supporting documents and a sufficient "
                "repayment source. Compare the cost of negotiating a payment extension first.")
    headings = {
        "Chưa cần bổ sung vốn":"No additional funding is indicated. Reassess if the cash flow schedule changes.",
        "Chưa nên vay để bù lỗ":"Avoid borrowing to fund losses. Review gross margin, costs and collection plans first.",
        "Chưa thấy số dư":"No balance recovery in the forecast. Hold off on borrowing and check repayment capacity.",
        "Chưa có sản phẩm":"No product meets both the amount and timing needs. Consider supplier deferral or equity.",
        "Đối chiếu phạm vi":"Reconcile outstanding invoices with the buyer. Prioritise early collection if it costs less overall.",
        "Chưa xác minh đủ":"Confirm sufficient funds to repay both principal and costs before considering borrowing.",
        "Chưa chốt vay. Nguồn":"Hold off on borrowing. Evidence of repayment funds is insufficient for this option.",
        "Chưa chốt vay. Khoản thu bổ sung":"Hold off on borrowing. The additional receipt does not match the schedule, forecast or amount due.",
        "Đã đối chiếu":"The additional receipt matches the simulation. Verify original documents, collection timing and product terms before considering this option.",
        "Nguồn thu bổ sung khớp":"The additional receipt matches the simulation. Check originals and collection timing before deciding.",
        "Chưa xác nhận được thu sớm":"Early collection is unconfirmed. Reconcile outstanding balances and compare the remaining options.",
        "Vốn chủ giúp":"Owner funding maintains the buffer in the simulation. "+(
            "Confirm the repayment source before borrowing." if "Cần xác minh" in first else "No loan is needed in this scenario."),
    }
    return next((value for start,value in headings.items() if first.startswith(start)),
                "Recheck the cash flow schedule and repayment evidence before considering financing.")


def source_check(text):
    # Translate only fixed fragments emitted by inquiry.source_check, including all its failure reasons.
    replacements = {
        "HĐ bổ sung (mẫu)":"Additional invoice (sample)", "Đơn hàng bổ sung (mẫu)":"Additional order (sample)",
        " ngày ":" on ", "Gốc và phí ":"Principal and fees of ", " vào ":" due on ",
        "Ngày thu không khớp tuần phục hồi.":"The receipt falls outside the recovery week.",
        "Số tiền lớn hơn tổng thu dự báo tuần đó.":"The amount exceeds forecast inflows for that week.",
        "Chưa có khoản tài trợ cụ thể để đối chiếu.":"No specific financing proposal to check.",
        "Tiền về sau ngày trả giả định.":"The receipt falls after the assumed repayment date.",
        "Còn thiếu ":"A further ", " để trả cả gốc và phí.":" is needed for principal and fees.",
        "Đủ theo số liệu khai báo, cần đối chiếu thời điểm tiền vào trước khi thanh toán.":
            "Reported funds appear sufficient. Check that the receipt arrives before payment is due.",
        "Khoản này đã nằm trong dự báo, không cộng lại.":"Already included in the forecast. Do not count this receipt twice.",
    }
    for vi,en in replacements.items():
        text=text.replace(vi,en)
    return evidence(text)


def combined(board):
    x=board['best']
    parts=[]
    if x['owner']:
        parts.append(f"contribute {amount(x['owner'])} of equity at the start and retain it for 26 weeks")
    if x['shift']:
        parts.append(f"defer {amount(x['shift'])} by {x['days']} days if the supplier agrees to waive fees")
    if x['face']:
        parts.append(f"collect {amount(x['face'])} on {vn(x['earlyDate'])} if the buyer accepts a discount of {amount(x['cut'])}")
    if x['debt']:
        parts.append(f"compare {x['code']} for {amount(x['debt'])} from {vn(x['draw'])} to {vn(x['repay'])}, with interest and fees of {amount(x['cost'])}")
    if not parts:
        return ""
    result=("Conditions to verify include "+", ".join(parts)+". "
            f"Estimated direct cost is {amount(x['total'])}, excluding the opportunity cost of equity. "
            "The simulation assumes principal and fees are repaid at maturity.")
    risk=max(board['risks'], key=lambda r:r['gap'])
    if risk['gap']:
        risks={"delay":"a two-week collection delay","short":"collecting only 70%","extend":"a payment extension",
               "refused":"buyer refusal to pay early","due":"unchanged supplier terms","owner":"missing equity",
               "late":"a one-week disbursement delay","recovery":"operating break-even in loss months","drain":"10% higher outflows"}
        result+=f" With {risks[risk['kind']]}, the balance could fall {amount(risk['gap'])} below the buffer in week {risk['week']}."
    return result+" Check actual dates and terms with all parties."


def comparison(f):
    p=f['vp']
    result=f"{p['code']} costs {amount(p['cost'])}. " if p['cost'] is not None else ""
    if p['fit']:
        diff=p['cost']-f['best']['cost']
        result+=f"The cost difference against {f['best']['code']} is {amount(diff)}. "
        result+=("It would need a larger cost reduction than this difference to be cheaper under the same assumptions."
                 if diff>0 else "At equal cost, compare disbursement timing and documentation.")
        reserve=p.get('reserve')
        if reserve and reserve['gap']:
            result+=(f" After principal and fees, the balance falls {amount(reserve['gap'])} below the buffer "
                     f"in week {reserve['week']}. Recheck cash flow before choosing.")
        return result
    issues={"Trễ ngày chi":"funds arrive too late","Chưa có kỳ trả khả thi":"no feasible repayment date",
            "Vượt kỳ hạn tối đa":"maximum term exceeded"}
    reasons={1:"outside the product scope",2:"overdue debt or CIC group restriction",3:"insufficient trading history",
             4:"revenue below the threshold",5:"ineligible sector",6:"bank or e-invoicing requirement",
             7:"buyer programme unavailable",8:"insufficient collateral",9:"incompatible funding source",
             10:"collateral or unsecured financing criteria unmet"}
    details=[]
    for issue in p['issues']:
        if issue.startswith("Thiếu ") and re.search(r"\d",issue):
            details.append(evidence(issue.replace("Thiếu ","short by ")))
        elif issue in issues:
            details.append(issues[issue])
        else:
            number=next((c['number'] for c in p['conditions'] if c['reason']==issue),None)
            details.append(reasons.get(number,"eligibility criteria unmet"))
    result+=p['code']+" · "+(", ".join(details) or "no financing need or suitable repayment source")+"."
    for c in p['conditions']:
        if c.get('detail'):
            result+=f" Condition {c['number']}. Without eligible collateral or inventory, both CIC group 1 and 12-month revenue of at least 20 billion VND are required."
    return result


def render(first, f, st, choice, source, selected, mix, early, missing, defer):
    from chat import inquiry
    p = f["best"]
    items=[decision(first,f,selected)]
    if source:
        items.append(source_check(source['text']))
    board=(st.get('run') or {}).get('board')
    if board and not board['best'] and f['need']:
        items.append("None of the tested combinations retained the buffer for 26 weeks. Check additional funding sources before deciding.")
    items.append({
        "monitor":"Review at the next forecast or on receiving a new order.",
        "recover":"Prioritise operating recovery and collections. Avoid financing ongoing costs with debt.",
        "verify":"First confirm the amount, actual collection date and supporting documents.",
        "collect":"First ask the buyer about earlier payment and a possible discount.",
        "defer":"First confirm any extension and fees with the supplier.",
    }[choice])
    if f['first']:
        items.append(f"The forecast first turns negative in week {f['first']}, with {f['negative']} negative weeks overall. "
                     f"Peak shortfall is {amount(f['deficit'])} and the cash buffer is {amount(f['buffer'])}. "
                     f"The rounded funding need is {amount(f['need'])}.")
    if f['loss']:
        rec=inquiry.explain(f,st)['recovery']
        if rec:
            basis="RM-confirmed" if inquiry.accepted(st).get('cut',{}).get('percent') is not None else "default, unconfirmed"
            items.append(f"Gross margin is {evidence(pct(f['grossMargin']))} and operating costs are {evidence(pct(f['opexRatio']))} of revenue. "
                         f"At unchanged revenue and margin, break-even requires savings of about {amount(rec['target'])} per month "
                         f"({evidence(rec['targetRate'])} of operating costs).")
            trial=f"The {basis} cut of {rec['percent']}% saves {amount(rec['saving'])} per month. "
            trial+=(f"The forecast still shows {rec['negative']} negative weeks and a gap to the buffer of {amount(rec['gap'])}."
                    if rec['gap'] else "The balance remains above or at the buffer.")
            items.append(trial+" Savings begin in week 1, spread evenly over 52 weeks for 12 months. Operating break-even does not establish repayment capacity.")
        items.append(f"EBITDA was negative in {f['lossMonths']} months last year. Review cost of goods, expenses and collection dates before updating the forecast.")
    elif p:
        items.append(f"For comparison, {p['code']} could cover {amount(p['amount'])} from {vn(p['draw'])} for {p['days']} days. "
                     f"Illustrative interest and fees total {amount(p['cost'])} at {evidence(pct(p['rate']))} per year plus a {evidence(pct(p['fee']))} fee.")
        s=f['source']
        if s:
            line=f"Expected repayment source {evidence(s['label'])} on {vn(s['d'])}"+(f", worth {amount(s['v'])}." if s['v'] else ".")
            if s.get('ok')==0:
                line+=" The invoice is unconfirmed."
            items.append(line+" Confirm that the actual receipt covers principal and costs. If delayed, recheck the due date.")
        elif not source:
            items.append("Repayment is assumed at the start of the recovery week. Confirm the specific receipt and repayment date with documents.")
        if f['comparison']:
            items.append(comparison(f))
        items.append("Additional documents to prepare include "+evidence(p['proof'])+".")
    if mix:
        items.append(combined(board))
        x=board['best']
        if x['debt'] and (not p or x['code']!=p['code']):
            product=next(prod for prod in f['products'] if prod['code']==x['code'])
            items.append("The combination also requires "+evidence(product['proof'])+".")
        if board.get('baseline') and x['total']<board['baseline']['total']:
            items.append(f"If these conditions hold, direct costs could fall by {amount(board['baseline']['total']-x['total'])} compared with borrowing alone.")
    if early:
        items.append(f"If the buyer agrees to pay {amount(early['amount'])} early at a {evidence(pct(early['discount']/10000))} discount on {vn(early['draw'])}, "
                     f"the {early['code']} advance is {amount(early['gross'])}. The total cost of {amount(early['total'])} includes "
                     f"a discount of {amount(early['cut'])} and interest and fees of {amount(early['cost'])}. Check eligibility of remaining invoices first.")
    if defer:
        items.append("Explore supplier deferral to reduce borrowing. Confirm dates and fees before changing the schedule.")
    if missing and f['need'] and not f['loss']:
        items.append("Outstanding documents include "+", ".join(map(evidence,missing))+".")
    items.append("This simulation uses sample data. Any credit requires separate assessment and approval.")
    return "\n\n".join(item for item in items if item)
