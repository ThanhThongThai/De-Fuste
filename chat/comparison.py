"""Evidence for RM comparisons, derived from the same quotes as the case."""
from datetime import date, timedelta
import re

from chat import chat_locale as lang
from finance import advisor
from finance.engine import money, vn, M


def products(f):
    # A product may pass the initial screen yet cover only part of the need.
    rows = [p for p in f['products'] if p['ok']]
    if not rows:
        rows = f['products'][:3]
    if f['vp'] and f['vp'] not in rows:
        rows.append(f['vp'])
    return rows


def baseline(f, rows, value):
    en = lang.english()
    label = 'Original schedule · simulation' if en else 'Lịch gốc · mô phỏng'
    for ix, p in enumerate(rows):
        if not (p['ok'] and p['amount'] and p['cost'] is not None):
            continue
        source = label + ' · ' + p['code']
        for key, name in [('draw', 'Ngày nhận vốn'), ('repay', 'Ngày trả')]:
            if p[key]:
                value(key+str(ix), name+' '+p['code'], vn(p[key]), source)
        value('term'+str(ix), 'Số ngày sử dụng '+p['code'], str(p['days'])+' ngày', source)

    top, vp = f['best'], f['vp']
    if not (top and vp and top['bank'] != 'VPBank' and vp['fit'] and top['fit']
            and vp['amount'] == top['amount'] == f['need'] and vp['repay'] == top['repay']
            and f['date'] and top['draw'] and vp['draw']):
        return
    if vp['draw'] < top['draw'] <= f['date']:
        # This compares the two existing draw dates. It is not a re-priced
        # forecast for a changed supplier schedule.
        first = vn(vp['draw'])
        last = vn(str(date.fromisoformat(top['draw']) - timedelta(days=1)))
        when = first if first == last else first+' – '+last
        condition = (f"Both could fund by {vn(f['date'])}. For a deadline of {when}, only {vp['code']} "
                     f"would be in time among these two. Neither funding date is confirmed." if en else
                     f"Cả hai có thể kịp hạn {vn(f['date'])}. Nếu hạn là {when}, trong hai gói chỉ "
                     f"{vp['code']} kịp theo mô phỏng. Cả hai ngày nhận vốn đều chưa được xác nhận.")
        value('window', 'Timing advantage' if en else 'Lợi thế thời điểm', condition, label)
    if not f['source'] and not f['loss'] and f['back']:
        amount = lang.amount(f['need']) if en else money(f['need'])
        check = (f"Hold off on borrowing. Verify the payer, amount and receipt date in week {f['back']}, "
                 f"then check repayment including fees and the buffer. If the original schedule holds, "
                 f"prepare {amount} by {vn(f['date'])} including the buffer. Finance only the verified residual gap."
                 if en else
                 f"Chưa chốt vay. Xác minh bên trả, số tiền và ngày thu tuần {f['back']}, rồi kiểm tra khả năng "
                 f"trả gốc, lãi, phí và duy trì đệm. Nếu giữ lịch gốc, cần chuẩn bị {amount} gồm đệm "
                 f"chậm nhất ngày {vn(f['date'])}. Chỉ xem xét tài trợ phần thiếu còn lại đã xác minh.")
        value('preparation', 'Conditional next step' if en else 'Bước tiếp theo có điều kiện', check, label)


def schedules(f, board, plan):
    """Re-use the optimizer's feasible invoice routes, holding product and equity fixed."""
    base = board.get('baseline')
    if not (base and f.get('invoice') and board.get('movable') and board.get('earlyCap')):
        return
    product = next((p for p in f['products'] if p['code'] == base['code']), None)
    if not product or product['src'] != 'khoan_phai_thu':
        return
    limits = board['limits'].copy()
    if plan['tool'] == 'defer':
        prior = plan['prior'].get('topics', {}).get('early', {})
        if not (prior.get('validTrial') and plan['prior'].get('tool') == 'early'
                and re.search(r'\b(?:also|both|combine|combined|ket hop|them|dong thoi)\b', plan['query'])):
            return
        args = prior['args']
        if not (args.get('amount') and args['amount'] <= limits['early'] and
                plan['args']['days'] and plan['args']['days'] <= limits['defer']):
            return
        limits.update(early=args['amount'], discount=round(args['rate']*100), defer=plan['args']['days'])
    search = advisor.search(f['id'], limits, facts=f)
    face = search['earlyCap']
    if not face or (plan['tool']=='defer' and face != limits['early']*M):
        return
    options = {(bool(x['face']), bool(x['shift'])): x for x in search['options']
               if x['code']==base['code'] and not x['owner'] and x['face'] in (0,face)}
    if len(options) != 4:
        return
    rows = [options[k] for k in [(False,False),(True,False),(False,True),(True,True)]]
    return dict(code=base['code'],face=face,cut=rows[1]['cut'],days=rows[-1]['days'],
                rows=[dict(debt=x['debt'],total=x['total']) for x in rows])


def check_claim(line, facts):
    """A known model date and a confirmed bank commitment are different claims."""
    if 'window' not in facts:
        return
    if re.search(r'\b(?:no (?:comparable |modeled |projected |expected )*(?:funding|drawdown|disbursement) date|'
                 r'cannot (?:tell|compare|determine) (?:which|when|the timing)|'
                 r'(?:chua|khong) co (?:ngay|moc|thoi diem) (?:giai ngan|nhan von)|'
                 r'(?:drawdown|funding|disbursement) date (?:is|was) (?:missing|unavailable))\b',line):
        raise ValueError('baseline timing')
    if re.search(r'\[(?:draw|repay|term)\d+\]',line) and re.search(
            r'only (?:appl|for|to)|(?:is|are|has been) confirmed|chi ap dung|da xac nhan|supplier deferral',line):
        raise ValueError('baseline timing')
    for idx, field, ref in re.findall(
            r'\[product(\d+)\]\s+(?:is modeled to fund|could fund|would fund|funds|disburses|giai ngan|du kien giai ngan)'
            r'(?: on| ngay| vao ngay)?\s+\[(draw|repay)(\d+)\]',line):
        if field != 'draw' or idx != ref:
            raise ValueError('baseline timing')
    if 'preparation' in facts and re.search(
            r'\b(?:borrow|loan of|lend|vay|giai ngan)\s+(?:up to |toi da )?\[(?:cap\d+|need|deficit|buffer)\]|'
            r'\b(?:(?:i|we) recommend borrowing|(?:you|company|business) should borrow|'
            r'(?:ban|doanh nghiep) nen vay)\b',line):
        raise ValueError('claim')
