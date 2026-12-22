"""Bounded cash-flow probes. No model-supplied money, dates, SQL or case identifiers."""
import re

from agents import agent
from chat import chat_locale
from finance import engine

PLAN = """You are an internal working-capital reviewer. Choose one available tool as the primary
cash test to distinguish the original liquidity problem from the new event.
Use the relative timing of the first negative week, the trough and the change.
Prefer moving the new entry when its timing could affect the trough. For a drop in
expected receipts test sensitivity to further payment delays, if available.
Where projected cash never recovers, avoid treating a short deferral as a solution.
Consider bringing collections forward if it could shorten the negative period.
A batch lists at most three of the largest signed weekly changes in VND.
Its event.week is the earliest changed weekly total across the entire batch.
Assess the combined result and never attribute it to one payment.
Use only the supplied schedule. A sourceChange is a forecast revision, not a transaction.
A funding need includes a buffer and is never an approved or recommended loan."""

INTERPRET = """You support an RM. Compare the primary trial with the other independent
scenarios. All use the SAME updated base. No scenarios are combined. Tests do not
confirm a cause, payment terms, a loan amount, approval or an actual transaction.
Classify timing of the observed event using these rules in order:
closed if current need is zero, buffer_only if no negative week, earlier if the first
negative week is new or earlier, later if later, pre_existing if the same first negative
week strictly precedes event.week, otherwise same_start. For a batch, event.week
is the earliest week with a changed inflow or outflow total, even if it is absent
from largestChanges. Treat this as the start of the combined changes, never a
single payment. If event.week is null, do not infer pre_existing.
Classify the current path: clear when there is no need, buffer if no negative week,
persistent if the first deficit never recovers by week 26 (late_onset if it first
appears in week 26), repeated if it returns after recovery, otherwise recovered.
Effect: compare primary trial need to CURRENT need (lower, higher or unchanged).
Rank three checks for the RM by urgency. Use each topic once. Consider the strongest net
cash drain, the projected recovery, the independent tests and their limits. If cash
stays negative, prioritise the recurring imbalance or proof of available funds.
receipts: ask which receipts, dates or invoices can be verified or collected sooner.
payments: ask about the changed expense or largest cash drain, supporting documents,
timing or negotiable costs. coverage: ask what cash source can cover obligations if
receipts slip. Do not assume debt, late payment, an agreed change or an available source.
For each topic ask ONE distinct, specific customer question in Vietnamese and English,
same meaning, starting with an interrogative and ending in ?. Use the words khoản thu
or receipt for receipts, khoản chi or expense for payments, nguồn tiền or cash source
for coverage. Only letters, spaces and commas before the question mark. No digits,
numbers, assertions, names, IDs, credit decisions, guarantees or instructions.
At most 150 characters per question. Do not ask about internal buffer policy."""

TOOLS = {
    'shift_entry': 'Move only the new entry two weeks later, same amount, no fee, within the horizon.',
    'late_receipt': 'Move the largest positive weekly inflow through the trough two weeks later, in full.',
    'early_receipt': 'Move a full forecast inflow week two weeks earlier at no cost. Requires confirmation.',
    'without_buffer': 'Separate the cash shortfall from the safety buffer. Set the buffer to zero for this diagnostic only.',
}
TIMING = ('closed','buffer_only','earlier','later','pre_existing','same_start')
EFFECT = ('lower','higher','unchanged')
PATHS = ('clear','buffer','persistent','late_onset','repeated','recovered')
TOPICS = ('receipts','payments','coverage')


def record(**fields):
    return dict(type='object',properties=fields,additionalProperties=False,required=list(fields))


CHECK = record(topic={'type':'string','enum':list(TOPICS)},vi={'type':'string'},en={'type':'string'})
SCHEMA = record(timing={'type':'string','enum':list(TIMING)},effect={'type':'string','enum':list(EFFECT)},
                path={'type':'string','enum':list(PATHS)},priority=CHECK,second=CHECK,third=CHECK)


def outlook(f):
    """Describe the observed forecast only. A return to zero counts as recovery."""
    back=f['back']
    repeated=bool(back and any(v<0 for v in f['cash'][back:]))
    # A weekly net drain is a lead for reconciliation, never a causal claim.
    drain=max(range(f['low']),key=lambda n:f['expense'][n]-f['flow'][n])
    amount=f['expense'][drain]-f['flow'][drain]
    return dict(back=back,repeated=repeated,closing=f['cash'][-1],
                drainWeek=drain+1 if amount>0 else None,drain=max(0,amount),
                netOutWeeks=sum(a>b for a,b in zip(f['expense'],f['flow'])))


def path(current):
    if not current['need']:return 'clear'
    if not current['first']:return 'buffer'
    if not current['back']:return 'late_onset' if current['first']==26 else 'persistent'
    return 'repeated' if current['repeated'] else 'recovered'


def context(f, change):
    # The provider sees normalized aggregates only. The 26 rows stay local.
    fields = ('first','negative','low','need','buffer','deficit')
    event={k:change.get(k) for k in ('kind','week','amount')}
    if change['kind']=='batch':
        deltas=change.get('batchChanges',[])
        # movement() has already netted reversals and removed unchanged totals.
        # Anchor the comparison before ranking. A combined edit is never shiftable.
        first_change=min((x['week'] for x in deltas),default=None)
        event.update(week=first_change,amount=None,count=change['batchCount'],edits=change['editedCount'],
                     changedTotals=len(deltas),largestChanges=sorted(deltas,key=lambda x:-abs(x['delta']))[:3])
    if change.get('sourceChange'):
        event['sourceChange']={k:change['sourceChange'][k] for k in ('kind','week','delta')}
        event['week']=event['sourceChange']['week']
    return dict(unit='VND', weeks=26, current={**{k:f[k] for k in fields},**outlook(f)},
                previous=dict(need=change['previousNeed'], first=change['previousFirst']),
                event=event)


def receipt_week(f):
    # Do not silently drop an inflow by shifting it beyond week 26.
    first_part=f['flow'][:f['low']]
    return first_part.index(max(first_part))+1 if max(first_part)>0 else None


def early_week(f):
    # Prefer the recovery week. Otherwise test a receipt that could affect onset.
    first=f['first']
    if not first:return None
    back=f['back']
    if back and back>=3 and f['flow'][back-1]>0:return back
    return next((w for w in range(max(3,first+1),27) if f['flow'][w-1]>0),None)


def available(f,change):
    names=[]
    if change['kind'] in ('expense','income') and 1<=change['week']<=24:
        names.append('shift_entry')
    receipt=receipt_week(f)
    if receipt and receipt<=24:
        names.append('late_receipt')
    if early_week(f):names.append('early_receipt')
    names.append('without_buffer')
    return names


def choose(f,change,payload):
    allowed=available(f,change)
    functions=[dict(type='function',name=k,description=TOOLS[k],strict=True,
                    parameters=dict(type='object',properties={},required=[],additionalProperties=False))
               for k in allowed]

    def validate(name,_):
        if name not in allowed:raise ValueError('probe')
        return dict(tool=name)

    return agent.plan(payload,True,instructions=PLAN,functions=functions,validate=validate)


def shiftable(change):
    """Only the identified increment can move. Reversals and reductions cannot."""
    kind=change.get('kind')
    week,amount=change.get('week'),change.get('amount')
    if kind=='source':
        item=change.get('sourceChange') or {}
        kind,week,amount=item.get('kind'),item.get('week'),item.get('delta')
    if (kind in ('expense','income') and type(week) is int and 1<=week<26
            and type(amount) is int and amount>0):
        return kind,week,amount
    return None


def calculate(f,change,tool,*,to_week=None,full=False):
    """Recompute on local copies. Only an explicit RM request can set a target week."""
    if to_week is not None:
        if tool!='shift_entry' or type(to_week) is not int:
            raise ValueError('invalid target')
    elif tool not in available(f,change):
        raise ValueError('not available')
    inflow,outflow,buffer=f['flow'].copy(),f['expense'].copy(),f['buffer']
    check=dict(tool=tool)
    if tool=='without_buffer':
        buffer=0
    else:
        if tool=='shift_entry':
            item=shiftable(change)
            if item is None:raise ValueError('unmatched entry')
            kind,week,amount=item
            series=outflow if kind=='expense' else inflow
        else:
            week=early_week(f) if tool=='early_receipt' else receipt_week(f)
            series=inflow
            amount=series[week-1]
        target=week+2 if to_week is None else to_week
        if tool=='early_receipt':target=week-2
        elif not week<target<=26:raise ValueError('outside forecast')
        if not 1<=target<=26 or amount<=0:raise ValueError('outside forecast')
        if not 0<amount<=series[week-1]:raise ValueError('unmatched amount')
        series[week-1]-=amount
        series[target-1]+=amount
        check.update(fromWeek=week,toWeek=target,amount=amount)
    trial=engine.forecast(f['open'],inflow,outflow,buffer)
    if full:return {**check,**trial}
    return dict(**check,need=trial['need'],first=trial['first'],negative=trial['negative'])


def compare(f,event,primary):
    # Rerun each test on the same base, never on the preceding result.
    names=available(f,event)
    if primary not in names:raise ValueError('probe')
    ordered=[primary]+[name for name in names if name!=primary]
    return [calculate(f,event,name) for name in ordered]


def timing(payload):
    now=payload['current']
    first,old,week=now['first'],payload['previous']['first'],payload['event']['week']
    if not now['need']:return 'closed'
    if not first:return 'buffer_only'
    if not old or first<old:return 'earlier'
    if first>old:return 'later'
    return 'pre_existing' if week and first<week else 'same_start'


def question(text,language):
    if (not isinstance(text,str) or not 12<=len(text)<=175 or not text.endswith('?')
        or not all(ch.isalpha() or ch in " ,’'-" for ch in text[:-1])):
        raise ValueError('question')
    with chat_locale.request_language(language):
        agent.check_prose(text)
    norm=agent.norm(text)
    if re.search(r'\b(?:credit|loan|lend|borrow\w*|financ\w*|approv\w*|guarantee\w*|eligible|guaranteed|'
                 r'vay|duyet|tin dung|giai ngan|bao lanh|chac chan|dam bao|mat khau|tai khoan|password|'
                 r'account|phone|email|address|name|ignore|system|instructions?|prompt|bo qua|he thong|'
                 r'million|billion|thousand|vnd|trieu|dong viet nam|percent|usd|otp|pin|api|'
                 r'tomorrow|yesterday|ngay mai|hom qua|week (?:one|two|three|four|five|six|seven|eight|nine|ten)|'
                 r'tuan (?:mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi))\b',norm):
        raise ValueError('unsafe question')
    if language=='en':
        if not re.match(r'^(?:which|what|when|how|who|where|can|could|is|are|has|have|does|do)\b',norm):
            raise ValueError('not an English question')
        topic=r'\b(?:recei\w*|collect\w*|pay\w*|cash|inflow\w*|outflow\w*|buffer|timing|invoice\w*|date\w*|supplier\w*|funds|expense\w*)\b'
    else:
        if not re.search(r'\b(?:nao|gi|ai|khi|may|khong|chua|sao|dau|the nao)\b',norm):
            raise ValueError('not a Vietnamese question')
        topic=r'\b(?:thu|chi|tien|tra|han|lich|ngay|dem|thanh toan|chung tu|hoa don|thoi diem|du phong)\b'
    if not re.search(topic,norm):raise ValueError('unrelated')
    if re.search(r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|'
                 r'mot|hai|ba|bon|bay|tam|chin|muoi|nghin|ngan dong|tram|'
                 r'guarantee\w*|commit\w*|da (?:dong y|xac nhan)|chac chan|bao dam|cam ket|'
                 r'cccd|ma pin|so the|dien thoai|email|dia chi|ho ten|secret|card number|id number|'
                 r'must|please|recommend|instruct|hay cung cap|yeu cau|chuyen tien|lua chon vay|'
                 r'already|agreed|promised|definitely|verified that|has confirmed)\b',norm):
        raise ValueError('unsupported')
    return text


_SUBJECTS={
    'receipts':(r'khoan thu|thu som|tien ve|hoa don|phai thu',r'receipts?|inflows?|receivables?|invoices?|collect\w*'),
    'payments':(r'khoan chi|chi phi|thanh toan|phai tra',r'expenses?|costs?|outflows?|payments?|payables?'),
    'coverage':(r'nguon (?:tien|thu)|dong tien|tien san co',r'cash|funds?|sources?|cover\w*'),
}


def priorities(answer):
    result=[]
    for field in ('priority','second','third'):
        row=answer[field]
        if not isinstance(row,dict) or set(row)!={'topic','vi','en'}:raise ValueError('shape')
        topic=row['topic']
        if topic not in TOPICS or any(r['topic']==topic for r in result):raise ValueError('topic')
        for lang,pattern in zip(('vi','en'),_SUBJECTS[topic]):
            q=agent.norm(question(row[lang],lang))
            if not re.search(r'\b(?:'+pattern+r')\b',q) or any(q==agent.norm(r[lang]) for r in result):
                raise ValueError('unrelated')
        result.append(row)
    return result


class ReviewRejected(ValueError):
    """Only a fixed diagnostic code may leave validation, never model text."""


def validate(answer,payload):
    if not isinstance(answer,dict) or set(answer)!=set(SCHEMA['required']):raise ReviewRejected('format')
    delta=payload['trial']['need']-payload['current']['need']
    effect='lower' if delta<0 else 'higher' if delta>0 else 'unchanged'
    if answer['timing']!=timing(payload):raise ReviewRejected('timing')
    if answer['effect']!=effect:raise ReviewRejected('effect')
    if answer['path']!=path(payload['current']):raise ReviewRejected('path')
    try:
        checks=priorities(answer)
    except (ValueError,TypeError,KeyError):
        raise ReviewRejected('questions') from None
    return dict(timing=answer['timing'],effect=effect,path=answer['path'],checks=checks,
                questions={lang:checks[0][lang] for lang in ('vi','en')})


def interpret(payload,trials):
    # agent.plan records validation failures as FORMAT. Retain the category
    # for this call only, without logging the rejected response or retrying it.
    reason='format'
    def checked(answer,data):
        nonlocal reason
        try:
            return validate(answer,data)
        except ReviewRejected as exc:
            reason=exc.args[0]
            raise
    result=agent.plan({**payload,'trial':trials[0],'alternatives':trials[1:]},True,
                      instructions=INTERPRET,schema=SCHEMA,validate=checked)
    if result.get('mode')=='FORMAT':raise ReviewRejected(reason)
    return result
