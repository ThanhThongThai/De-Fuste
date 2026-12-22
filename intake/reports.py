"""RM-only interview records. All figures come from normalized, consented inputs."""
import json
import secrets
from chat import rm_brief
from intake import shop_sales

from fastapi import HTTPException

from intake import business_context as bc
from intake import interview as iv
from database import store
from finance.engine import money

RULES = '7.1.0-D2'
FINAL = ('submitted', 'reviewed')
SOURCE = {
    'activity': 'Ngành trong hồ sơ · working_capital_cases.ma_nganh',
    'due': 'Ngày chi trọng yếu · working_capital_cases.ngay_chi_trong_yeu',
    'cash': 'Tiền khả dụng đầu kỳ · working_capital_cases.tien_kha_dung_vnd',
    'bill': 'Tổng con_lai_vnd dương trong accounts_payable có hạn thanh toán trùng ngày chi trọng yếu',
}
ROUTES = {'new': 'Khách mới', 'partial': 'Hồ sơ cần bổ sung', 'known': 'Đã có hồ sơ'}


def fingerprint(data):
    return store.digest(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')))


def evidence(f, events):
    rows = {}
    for n, event in enumerate(events, 1):
        for edit in event['edits']:
            k = edit['key']
            rows[k] = dict(turn=n, approx=event['approx'])
    return {k: dict(label=iv.LABELS[k], display=iv.shown(k, v),
                    **rows.get(k, dict(turn=None, approx=False))) for k, v in f.items()}


def calculations(f, metrics, fields):
    sales = ['qty', 'price', 'days']
    base = ['revenue'] if 'revenue' in f else sales
    if all(k in f for k in shop_sales.CHANNELS):
        base = base+list(shop_sales.CHANNELS)
    costs = [k for k in iv.COST if k in f]
    if 'stock' in metrics:
        costs.extend(['daily', 'days'])
    keys = dict(gap=['bill', 'cash'], lag=['due', 'payday'], sales=sales,
                variance=sales+['revenue'], balance=base+costs, stock=['daily', 'days'])
    keys['operatingCosts']=[k for k in costs if k not in ('home','debt')]
    keys['operatingBalance']=base+keys['operatingCosts']
    rows = {}
    for k in ('gap', 'lag', 'sales', 'stock', 'operatingCosts', 'operatingBalance', 'balance', 'variance'):
        if k not in metrics:
            continue
        x = metrics[k]
        value = x['value']
        why = x['why']
        if k=='balance' and x.get('missing'):
            why+=' Còn thiếu '+', '.join(x['missing'])+'.'
        if k in ('balance','operatingBalance') and 'revenue' not in f:
            why+=' Doanh thu ước theo lượng bán.'
        if k == 'gap':
            why = f"Max(0, {money(f['bill'])} − {money(f['cash'])}). Chưa tính đệm và các khoản khác."
        if k == 'variance':
            why = f"|{money(metrics['sales']['value'])} − {money(f['revenue'])}|. " + why
        display = money(value)
        if k == 'lag':
            display = 'Cùng ngày' if value == 0 else f"Thu {'sau' if value > 0 else 'trước'} {abs(value)} ngày"
        rows[k] = dict(title=x['title'], display=display, why=why, inputs=list(dict.fromkeys(keys[k])))
    if 'gap' in metrics and 'need' in f and f['need'] != metrics['gap']['value']:
        gap = metrics['gap']['value']
        rows['difference'] = dict(title='Chênh giữa nhu cầu vay và phần thiếu',
            display=money(abs(f['need']-gap)), why=f"|{money(f['need'])} − {money(gap)}|.",
            inputs=['need', 'bill', 'cash'])
    for row in rows.values():
        row['turns'] = sorted({fields[k]['turn'] for k in row['inputs'] if fields[k]['turn']})
        row['approx'] = any(fields[k]['approx'] for k in row['inputs'])
    return rows


def outline(f, fields, metrics):
    def label(k):
        x = fields[k]
        return ('khoảng ' if x['approx'] else '') + x['display']
    brief = []
    if 'need' in f:
        brief.append('Khách muốn vay ' + label('need') + '.')
    if 'bill' in f:
        timing = (' vào ' + label('due') if 'due' in f else
                  ' ' + label('dueRelative') + ', cần xác nhận ngày cụ thể' if 'dueRelative' in f else ', chưa rõ hạn')
        brief.append('Khoản phải trả ' + label('bill') + timing + '.')
    if 'setupCost' in f and 'operatingBudget' in f:
        brief.append('Thiết lập '+label('setupCost')+', ngân sách vận hành '+label('operatingBudget')+
                     (' cho '+label('operatingMonths') if 'operatingMonths' in f else '')+'.')
    if 'savings' in f and 'reserve' in f:
        brief.append('Tích lũy '+label('savings')+', để riêng '+label('reserve')+'.')
    if 'futurePayment' in f:
        brief.append('Trả góp dự tính nếu vay '+label('futurePayment')+'/tháng, chưa phải nghĩa vụ hiện tại.')
    if 'gap' in metrics:
        gap = metrics['gap']['value']
        approx = any(fields[k]['approx'] for k in ('cash', 'bill'))
        brief.append(('Ước thiếu ' if approx else 'Còn thiếu ') + money(gap) +
                     ' sau khi trừ ' + label('cash') + ' sẵn có.' if gap else
                     'Tiền tự khai đủ cho riêng đợt chi này.')
    else:
        brief.append('Chưa tính được phần thiếu vì còn thiếu ' +
                     ' và '.join(iv.LABELS[k].lower() for k in ('bill','cash') if k not in f) + '.')
    if 'incoming' in f:
        lag = metrics.get('lag', {}).get('value')
        timing = ', sau hạn chi ' + str(lag) + ' ngày' if lag and lag > 0 else ''
        brief.append('Dự kiến thu ' + label('incoming') +
                     (' ngày ' + label('payday') if 'payday' in f else
                      ' ' + label('paydayRelative') + ', chưa chốt ngày' if 'paydayRelative' in f else ', chưa rõ ngày') + timing + '.')
        if 'payday' not in f:brief.append('Chưa trừ khoản dự thu vào phần thiếu.')
        elif f.get('source')==bc.ORAL:
            brief.append('Khoản thu mới được xác nhận bằng lời, chưa trừ vào phần thiếu.')
    elif f.get('collectionMethod') == 'Thu ngay':
        brief.append('Khách khai thu ngay khi bán hàng.')
    extra=shop_sales.detail(f,metrics)
    if extra:brief.append(extra)
    return ' '.join(brief)


def priorities(f, profile, checks, metrics):
    """Prioritize one verifiable question, then supporting evidence for this route."""
    steps = {}
    def add(k, text):
        steps.setdefault(k, text)
    if 'pendingRevenue' in f or 'variance' in metrics:
        add('revenueCheck','Xác nhận kỳ doanh thu và phạm vi tiền mặt, QR hoặc chuyển khoản trước khi tính lại.')
    if bc.unresolved(profile, f):
        add('sectorCheck', 'Làm rõ ngành đang cần vốn trước khi đối chiếu dòng tiền.')
    elif bc.mismatch(profile, f) and not f.get('fundingActivity'):
        add('purpose', 'Tách doanh thu và khoản chi của hoạt động đang cần vốn.')
    startup = bc.coffee(f) and f.get('purpose') == bc.STARTUP
    if startup:
        if 'costType' not in f:
            add('costType','Tách thiết bị, sửa quán và tiền nhập hàng, vận hành.')
        if 'need' not in f:
            add('need','Làm rõ số muốn vay, giữ riêng phần thiếu của đợt chi.')
        if 'repayment' not in f:
            add('repayment','Xác định nguồn trả nợ khi quán chưa có doanh thu ổn định.')
    for row in checks:
        if row['status'] == 'conflict' and row['field'] in ('due','bill','cash'):
            add(row['field'], 'Đối chiếu lại ' + row['label'].lower() + ' với chứng từ cùng kỳ.')
    if bc.is_new(profile) and 'activity' not in f:
        add('activity', 'Xác định hoạt động kinh doanh và cách thu tiền.')
    for k, text in [('purpose','Xác định mục đích của đợt chi.'),
                    ('bill','Kiểm tra tổng tiền phải trả trước khi trừ vốn tự có.'),
                    ('due','Xác nhận hạn thanh toán với bên nhận tiền.'),
                    ('cash','Xác nhận phần tiền có thể dùng ngay cho đợt chi này.')]:
        if k not in f:
            add(k, text)
    if 'equipmentCost' in f:
        add('difference','Đối chiếu dự toán thiết bị riêng với phần thiếu tiền hàng và vốn tự có, tránh cộng trùng.')
    if 'gap' in metrics and 'need' in f and f['need'] != metrics['gap']['value'] and 'differenceReason' not in f:
        add('difference', 'Làm rõ khoản chênh ' + money(abs(f['need']-metrics['gap']['value'])) +
            ' giữa số muốn vay và phần thiếu.')
    if 'cashSales' in f:
        add('revenue','Đối chiếu tiền mặt với sổ bán hàng và giao dịch QR cùng tháng. Doanh số tự khai chưa phải tiền khả dụng.')
    if 'bill' in f and ('stock' in metrics or 'goods' in f):
        add('goods','Kiểm tra khoản sắp trả đã nằm trong tiền hàng tháng chưa để tránh trừ hai lần.')
    instant = f.get('collectionMethod') == 'Thu ngay' and not any(k in f for k in ('incoming','payday'))
    collection_unknown = bc.is_new(profile) and not any(
        k in f for k in ('collectionMethod','incoming','payday','terms','proof'))
    if startup and not any(k in f for k in ('incoming','payday')):
        add('repayment','Đối chiếu nguồn trả trong thời gian quán mới hoạt động.')
    elif f.get('source')==bc.ORAL:
        add('source','Khoản thu mới được hứa bằng lời. Kiểm tra căn cứ thanh toán trước khi tính vào nguồn trả.')
    elif collection_unknown:
        add('collectionMethod', 'Xác định thu tiền ngay hay bán chịu để chọn chứng từ đối chiếu.')
        add('revenue', 'Kiểm tra doanh thu qua sổ bán hàng hoặc bảng kê các khoản đã thu.')
    elif instant:
        add('revenue', 'Đối chiếu doanh thu và chi phí qua sổ bán hàng, sổ chi hoặc bảng kê thu tiền.')
    else:
        if (f.get('fundingActivity') or f.get('activity') or profile['category']) == 'Dịch vụ':
            add('serviceProof', 'Đối chiếu nghiệm thu và điều khoản thanh toán của đúng hợp đồng.')
        if 'incoming' not in f:
            add('incoming', 'Xác định khoản thu dự kiến và số tiền có thể dùng để hoàn trả.')
        elif 'payday' not in f:
            add('payday', 'Xác nhận ngày tiền thực sự về.')
        add('source', 'Đối chiếu bên trả, số tiền và ngày thu với chứng từ của đúng đơn hàng hoặc hợp đồng.')
    if metrics.get('lag', {}).get('value', 0) > 0:
        add('timing', 'Kiểm tra thỏa thuận giãn chi hoặc nguồn dự phòng khi tiền về muộn.')
    if 'variance' in metrics:
        add('revenueCheck', 'Đối chiếu doanh thu theo đơn và tổng thu cùng tháng.')
    if 'debt' not in f:
        add('debt', 'Kiểm tra các khoản nợ đang trả hằng tháng.')
    return [dict(key=k, task=t, question=iv.contextual_question(k,f,profile)) for k,t in steps.items()]


def turns_hash(data, count):
    trace = data.get('trace', {})
    return fingerprint([data['events'][:count], [trace.get(str(n)) for n in range(1,count+1)]])


def build(i, st, version, previous=None):
    data = st['intake']
    f = data['facts']
    events = data['events']
    profile = bc.snapshot(i, st)
    fields = evidence(f, events)
    metrics = iv.derive(f)
    checks = bc.checks(profile, f)
    for x in checks:
        x['source'] = SOURCE.get(x['field'], '') if x['status'] in ('match','near','conflict') else ''
    notes = iv.insights(f, metrics)
    if bc.is_new(profile) and not any(
            k in f for k in ('collectionMethod','incoming','payday','terms','proof')):
        notes[-1] = dict(title='Chưa rõ cách thu tiền',
                         body='Xác định tiền thu thực tế sau chi phí hoặc khoản khách hàng còn nợ và thời điểm thu.')
    elif (not f.get('source') or 'Chưa' in f['source']) and 'incoming' in f and 'payday' in f:
        notes[-1] = dict(title='Khoản thu chưa có căn cứ đối chiếu',
                         body='Đã khai số tiền và ngày thu. Cần xác nhận bên trả và chứng từ trước khi tính vào nguồn trả nợ.')
    if f.get('collectionMethod') == 'Thu ngay' and not any(k in f for k in ('incoming','payday')):
        notes[-1] = dict(title='Thu tiền ngay theo lời khai',
                         body='Cần kiểm tra sổ thu chi và phần còn lại sau chi phí, kể cả chi tiêu gia đình.')
    changes = []
    if previous:
        for k, x in fields.items():
            before = previous['fields'].get(k, {})
            if (before.get('display'), before.get('approx')) != (x['display'], x['approx']):
                changes.append(dict(key=k, old=before.get('display'), approx=before.get('approx')))
    rec = dict(case=i, session=data.get('session'), version=version, rules=RULES,
               submitted=store.now() if version else None, started=data['started'],
               count=len(events), route=profile['route'], kind=ROUTES[profile['route']],
               industry=profile['sector'], link=profile['link'],
               missing=profile['public'].get('missing', []), pending=profile['public'].get('pending', []),
               summary=outline(f, fields, metrics), fields=fields, checks=checks, notes=notes,
               metrics=calculations(f, metrics, fields), steps=priorities(f, profile, checks, metrics),
               changes=changes, previous=previous['hash'] if previous else None,
               sourceHash=fingerprint(profile), turnsHash=turns_hash(data, len(events)))
    rec['rationale']=iv.review.assessment(i,data,profile,metrics,checks)
    rec['statement']=data.get('statement')
    if version:
        rec['hash'] = fingerprint(rec)
    return rec


def verify(i, data):
    """Check the whole chain and its binding to this case, session and turn prefix."""
    prior = None
    records = data.get('reports', [])
    if not isinstance(records,list) or len(records)>len(data.get('events',[])):
        return False
    for n, rec in enumerate(records, 1):
        if not isinstance(rec,dict) or not isinstance(rec.get('count'),int) or not rec.get('hash'):
            return False
        if not {'version','case','session','previous','turnsHash','fields'} <= rec.keys():
            return False
        count = rec['count']
        if (rec['version'] != n or rec['case'] != i or rec['session'] != data.get('session')
                or rec['previous'] != (prior['hash'] if prior else None)
                or not (prior['count'] if prior else 0) < count <= len(data['events'])
                or rec['turnsHash'] != turns_hash(data, count)
                or rec.get('hash') != fingerprint({k:v for k,v in rec.items() if k != 'hash'})):
            return False
        prior = rec
    if data.get('sealed', 0) != len(data.get('reports', [])):
        return False
    if prior and data['status'] in FINAL:
        return prior.get('statement')==data.get('statement') and prior['count'] == len(data['events']) and prior['fields'] == evidence(data['facts'], data['events'])
    return True


def record(i, st, old, action, code, login, calls, mode):
    """Mutate only the pending revision. Caller commits state and event together."""
    data = st.get('intake')
    if action in ('stop', 'reset'):
        return stamp(old)
    if action == 'start':
        data['session'] = secrets.token_hex(6)
        return stamp(data) + (' · Chỉ lời khai' if i == store.NEW_INTAKE else ' · Hồ sơ, sao kê và CIC giả lập')
    if action in ('answer','statement','quick'):
        turn = data['events'][-1]
        if turn.get('agentVersion')=='6':
            from chat.free_chat import SYSTEM
            digest=store.digest(SYSTEM)
        else:
            digest = store.digest(iv.convo.SYSTEM if turn.get('aside') else iv.INSTRUCTIONS) if calls else ''
        data.setdefault('trace', {})[str(len(data['events']))] = dict(
            mode=code, basis=old.get('followReason') or old.get('basis', ''), rules=RULES,
            calls=calls, result=mode, promptHash=digest)
        ref = ' · API ' + ', '.join(str(n) for n in calls) + ' · Prompt ' + digest[:12] if calls else ''
        return f"{stamp(data)} · Lượt {len(data['events'])} · {code}" + (' · Bỏ qua' if turn['skip'] else '') + ref
    if action in ('edit','resume'):
        return stamp(data)
    if not verify(i, old):
        raise HTTPException(409, 'Bản tổng hợp không khớp với phiên. Vui lòng kiểm tra nhật ký.')
    if action=='follow' and data.get('followReason'):
        return stamp(data)+' · Có lý do bổ sung · '+store.digest(data['followReason'])[:12]
    if action == 'submit':
        data.setdefault('session', secrets.token_hex(6))
        versions = data.setdefault('reports', [])
        versions.append(build(i, st, len(versions)+1, versions[-1] if versions else None))
        # A submission without an intervening answer reuses the RM memo for that exact turn.
        draft_key=rm_brief.binding(data)
        if rm_brief.saved(data,draft_key):
            linked=data['rmNotes'].pop(draft_key)
            final_key=versions[-1]['hash']
            linked['digest']=rm_brief.fingerprint([final_key,linked['text'],linked['when'],linked['prompt']])
            data['rmNotes'][final_key]=linked
        data['sealed'] = len(versions)
    if action == 'review':
        data['reviewedBy'] = login
    return stamp(data)


def stamp(data, rec=None):
    if not data or not data.get('session'):
        return 'Phiên cũ'
    tag = 'Phiên ' + data['session']
    if rec is None and data.get('reports'):
        rec = data['reports'][-1]
    if rec and rec.get('hash'):
        tag += f" · V{rec['version']} · {rec['hash'][:12]}"
    return tag


def current(i, st):
    data = st.get('intake')
    if not st['consent'] or not data:
        return []
    if not verify(i, data):
        raise HTTPException(409, 'Bản tổng hợp không khớp với phiên. Vui lòng kiểm tra nhật ký.')
    if data.get('reports'):
        return data['reports']
    # Old completed sessions have no reliable submission snapshot. Never backdate a record.
    return [build(i, st, 0)] if data['status'] in FINAL else []


def preview(i, st):
    try:
        versions = current(i, st)
    except HTTPException:
        return dict(invalid=True)
    if not versions:
        return None
    rec = versions[-1]
    data = st['intake']
    return dict(version=rec['version'], rationale=rec.get('rationale'), submitted=rec['submitted'], summary=rec['summary'],
                priority=rec['steps'][0], changed=rec['sourceHash'] != fingerprint(bc.snapshot(i, st)),
                live=data['status'] in FINAL, changes=len(rec['changes']),
                reviewed=data.get('reviewed'), reviewer=data.get('reviewedBy'))


def read(i, st, version):
    versions = current(i, st)
    rec = next((x for x in versions if x['version'] == version), None)
    if rec is None:
        raise HTTPException(404, 'Không tìm thấy phiên bản trong hồ sơ đang mở.')
    data = st['intake']
    trail = []
    for n, e in enumerate(data['events'][:rec['count']], 1):
        changes = [dict(label=iv.LABELS[x['key']], old=iv.shown(x.get('oldKey',x['key']),x['old']),
                        value=iv.shown(x['key'],x['value'])) for x in e['edits']
                   if x['old'] is not None and x['old'] != x['value']]
        trail.append(dict(turn=n, prompt=e['prompt'], origin=e.get('origin'), when=e['when'],
                          text=e['text'], approx=e['approx'], edits=changes,
                          impact=[dict(title=x['title'],before=money(x['old']) if x.get('old') is not None else None,
                                       after=money(x['value'])) for x in e.get('delta',[]) if x.get('value') is not None],
                          **{k:v for k,v in data.get('trace', {}).get(str(n), {}).items() if k in ('mode','basis','rules')}))
    # No reference balances or dates, even in a downloadable copy.
    visible = {k:v for k,v in rec.items() if k not in ('sourceHash','turnsHash')}
    note=rm_brief.saved(data,rm_brief.binding(data,rec))
    if note and (rec.get('version') or data['status'] in FINAL):visible['commentary']=note
    return dict(**visible, trail=trail, changed=rec['sourceHash'] != fingerprint(bc.snapshot(i, st)),
                live=rec is versions[-1] and data['status'] in FINAL,
                reviewed=data.get('reviewed') if rec is versions[-1] else None,
                reviewer=data.get('reviewedBy') if rec is versions[-1] else None)
