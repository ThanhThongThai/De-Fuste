"""Bounded cash-flow probes. No model-supplied money, dates, SQL or case identifiers."""
import re

import agent
import chat_locale
import engine

PLAN = """You are an internal working-capital reviewer. Pick exactly one available read-only
cash test that best distinguishes the original liquidity problem from the new event.
Use the relative timing of the first negative week, the trough and the change.
Prefer moving the new entry when its timing could affect the trough. For a drop in
expected receipts test sensitivity to further payment delays, if available.
Use only the supplied schedule. A sourceChange is a forecast revision, not a transaction.
A funding need includes a buffer and is never an approved or recommended loan."""

INTERPRET = """Read the observed change and the result of your one hypothetical test.
Classify the timing of the observed change, not that of the test. Use:
closed if the new funding need is zero, buffer_only if there is a need but no negative week,
earlier if the first negative week is new or earlier, later if it moved later,
pre_existing if the same first negative week precedes the changed entry, otherwise same_start.
Compare trial need with current need for the effect (lower, higher or unchanged).
Provide ONE specific, open verification question for the RM to ask in both Vietnamese
and English. Ask which dates, evidence or terms must be confirmed to act on the test.
Consider the earlier deficit when present. Ask about the changed cash flow, not about
internal buffer policy. Do not claim that changing terms is possible.
Use ordinary words only. No digits, numeric claims, names, IDs, credit decisions,
instructions, guarantees or assertions. Start with an interrogative, end in ?,
at most 175 characters per language. Do not introduce facts beyond the inputs."""

TOOLS = {
    'shift_entry': 'Move only the new entry two weeks later, same amount, no fee, within the horizon.',
    'late_receipt': 'Move the largest positive weekly inflow through the trough two weeks later, in full.',
    'without_buffer': 'Separate the cash shortfall from the safety buffer. Set the buffer to zero for this diagnostic only.',
}
TIMING = ('closed','buffer_only','earlier','later','pre_existing','same_start')
EFFECT = ('lower','higher','unchanged')
FIELDS = dict(timing={'type':'string','enum':list(TIMING)},effect={'type':'string','enum':list(EFFECT)},
              vi={'type':'string'},en={'type':'string'})
SCHEMA = dict(type='object',properties=FIELDS,additionalProperties=False,required=list(FIELDS))


def context(f, change):
    # The provider sees normalized aggregates only. The 26 rows stay local.
    fields = ('first','negative','low','need','buffer','deficit')
    event={k:change.get(k) for k in ('kind','week','amount')}
    if change.get('sourceChange'):
        event['sourceChange']={k:change['sourceChange'][k] for k in ('kind','week','delta')}
        event['week']=event['sourceChange']['week']
    return dict(unit='VND', weeks=26, current={k:f[k] for k in fields},
                previous=dict(need=change['previousNeed'], first=change['previousFirst']),
                event=event)


def receipt_week(f):
    # Do not silently drop an inflow by shifting it beyond week 26.
    first_part=f['flow'][:f['low']]
    return first_part.index(max(first_part))+1 if max(first_part)>0 else None


def available(f,change):
    names=[]
    if change['kind'] in ('expense','income') and 1<=change['week']<=24:
        names.append('shift_entry')
    receipt=receipt_week(f)
    if receipt and receipt<=24:
        names.append('late_receipt')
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
            week=receipt_week(f)
            series=inflow
            amount=series[week-1]
        target=week+2 if to_week is None else to_week
        if not week<target<=26:raise ValueError('outside forecast')
        if not 0<amount<=series[week-1]:raise ValueError('unmatched amount')
        series[week-1]-=amount
        series[target-1]+=amount
        check.update(fromWeek=week,toWeek=target,amount=amount)
    trial=engine.forecast(f['open'],inflow,outflow,buffer)
    if full:return {**check,**trial}
    return dict(**check,need=trial['need'],first=trial['first'],negative=trial['negative'])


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
    return text


def validate(answer,payload):
    if not isinstance(answer,dict) or set(answer)!=set(FIELDS):raise ValueError('shape')
    delta=payload['trial']['need']-payload['current']['need']
    effect='lower' if delta<0 else 'higher' if delta>0 else 'unchanged'
    if answer['timing']!=timing(payload) or answer['effect']!=effect:raise ValueError('wrong diagnosis')
    return dict(timing=answer['timing'],effect=effect,
                questions={lang:question(answer[lang],lang) for lang in ('vi','en')})


def interpret(payload,trial):
    return agent.plan({**payload,'trial':trial},True,instructions=INTERPRET,schema=SCHEMA,validate=validate)
