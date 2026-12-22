"""One live, bounded, RM-only computation per browser session.

Intermediates never come from the client. A step nonce is consumed before planning
so retrying the same request cannot make a second model call.
"""
from time import monotonic, perf_counter
from secrets import token_hex
from fastapi import HTTPException
from agents import agent
from finance import advisor, engine
from chat import inquiry
from database import store
from finance import analysis_tools
from radar import radar_inbox

_pending = {}
# Per-authenticated-session access to the snapshot actually requested in this opening.
_shown = {}

def reveal(u,i,st):
    run=st.get('run') or {}
    if not st.get('financials') or not run.get('key'):
        raise HTTPException(409,'Không có bản phân tích còn hiệu lực. Hãy bắt đầu lượt mới.')
    if len(_shown)>=256:_shown.pop(next(iter(_shown)))
    _shown[u['token']]=(i,run['key'])

def visible(u,i,st):
    return bool(st.get('financials') and st.get('run') and
                _shown.get(u['token'])==(i,st['run'].get('key')))

def limits_for(st):
    return ((st.get('run') or {}).get('board') or {}).get('limits') or st.get('limits')

def audit_info(run):
    t=run.get('diagnostic') or {}
    s=run['board'].get('stress')
    trace=''
    if s:
        def brief(row):
            p=row['params']
            return '/'.join(map(str,(row.get('mode','max'),p['week'],p['delay'],p['collect'],p['expense'],p['failure'])))
        trace=' · '+' '.join(brief(t) for t in [*s['trials'],s['worst']])
    return ' · '.join((run['mode'],agent.VERSION,t.get('mode',''),t.get('name',''),
                        ','.join(run['board']['order'])))+trace
TTL = 900
MAX_SESSIONS = 32

def discard(token=None, case=None):
    with store.LOCK:
        for key,(i,_) in list(_shown.items()):
            if key==token or i==case:_shown.pop(key,None)
        for key,j in list(_pending.items()):
            if key==token or j['id']==case or monotonic()-j['updated']>TTL:
                _pending.pop(key,None)

def record(i,st,run,reason,*,actor=None):
    """Keep metric snapshots only. Revisions are immutable within this review log."""
    f=run.pop('_facts')
    run['key']=token_hex(16)
    radar_inbox.on_analysis(actor,st)
    st.update(financials=f,limits=run['board']['limits'],alert=None)
    b=run['board']
    x=b['best'] or {}
    rows=st.get('reviews',[])
    snap=dict(rev=st['rev']+1,when=run['when'],mode=run['mode'],reason=reason,
              need=f['need'],low=f['minimum'],negative=f['negative'],
              valid=b['valid'],tested=b['tested'],debt=x.get('debt'),cost=x.get('total'),
              minimum=x.get('minimum'),code=x.get('code'),face=x.get('face'),owner=x.get('owner'),
              shift=x.get('shift'),limits=b['limits'],risk=max([r['gap'] for r in b['risks']]+[(b.get('joint') or {}).get('gap',0),b.get('stress',{}).get('worst',{}).get('gap',0)]))
    st.update(run=run,draft=None,reviews=(rows+[snap])[-8:])

def plan_view(j):
    r=j['plan']
    allowed=advisor.probes(j['facts'],j['board'])
    selected=list(dict.fromkeys(k for k in r.get('sequence',[]) if k in allowed))
    return dict(mode=r['mode'],model=r.get('model'),focus=r.get('focus'),lead=r.get('lead'),
                critique=r.get('critique'),selected=selected,trials=r.get('experiments',[]),
                tests=[dict(kind=k,title=advisor.LABELS[k]) for k in dict.fromkeys(selected+allowed)])

def check(b,u):
    from radar import monitor
    monitor.require_current()
    return store.ensure(u,b.id,b.rev)

def advance(b,u):
    key=u['token']
    n=b.step
    started=perf_counter()
    with store.LOCK:
        discard()
        st=check(b,u)
        if n==1:
            if b.ticket:raise ValueError('Lượt mới không dùng mã bước cũ.')
            if key not in _pending and len(_pending)>=MAX_SESSIONS:
                raise HTTPException(429,'Đang có nhiều phiên phân tích. Hãy thử lại sau.')
            if key in _pending and _pending[key]['rev']==b.rev and _pending[key].get('ticket') is None:
                raise HTTPException(409,'Agent đang chọn công cụ cho lượt này.')
            discard(token=key)
            limits=b.limits.model_dump() if b.limits else limits_for(st)
            inputs=analysis_tools.inputs(b.id,st)
            j=dict(id=b.id,rev=b.rev,live=b.live,limits=inquiry.constraints(st,limits),times=[],updated=monotonic(),next=0,ticket=None)
            _pending[key]=j
        else:
            j=_pending.get(key)
            if (not j or (j['id'],j['rev'],j['next'],j['live'])!=(b.id,b.rev,n,b.live)
                or not b.ticket or b.ticket!=j['ticket'] or b.limits is not None):
                raise HTTPException(409,'Bước không còn hiệu lực. Hãy bắt đầu lại trên hồ sơ hiện tại.')
            j['ticket']=None
            if n==2:
                f=j['facts']=engine.compute_analysis(b.id,j['facts'])
                data={k:f[k] for k in ('need','conflict','confirmed','confirmedTotal','count','loss','grossMargin','opexRatio','lossMonths','source','comparison')}
                accepted=inquiry.accepted(st).get('source')
                if accepted and accepted['choice']!='none':
                    data['provided']=dict(date=accepted['date'],amount=accepted['amount']*engine.M)
                data.update(products=[{k:p[k] for k in ('code','bank','ok','fit','issues','cost','cap','days')} for p in f['products']])
            elif n==3:
                board=j['board']=agent.search_options(b.id,st,j['limits'],j['facts'])
                options=board['options']
                base=next((x for x in options if not (x['shift'] or x['face'] or x['owner'])),None)
                top=options[0] if options else {}
                product=next((p for p in j['facts']['products'] if p['code']==top.get('code')),None)
                rates={k:product[k] for k in ('days','rate','fee')} if product else None
                data=dict(need=j['facts']['need'],loss=j['facts']['loss'],decision=j['facts']['decision'],
                          recovery=inquiry.recovery(j['facts'],inquiry.accepted(st).get('cut',{}).get('percent')),
                          rates=rates,tested=board['tested'],valid=len(options),denied=board['denied'],limits=board['limits'],
                          eligible=board['eligible'],baseline=advisor.public(base),best=advisor.public(options[0]) if options else None)
            elif n==4:
                payload=agent.prepare_plan(b.id,st,j['facts'],j['board'],j['tool'])
            else:
                run=agent.complete_review(b.id,st,j['facts'],j['board'],j['plan'],j['tool'])
                data=dict(when=run['when'],mode=run['mode'],riskCount=len(run['board']['risks']),boundaryCount=run['board']['stress']['checked'])
    # Do not hold the data lock while awaiting the external service.
    if n==1:
        route=agent.choose_tool(inputs,b.live)
    elif n==4:
        def verify_active():
            check(b,u)
            if _pending.get(key) is not j:raise HTTPException(409,'Lượt phân tích đã được thay thế.')
        plan=agent.risk_loop(payload,b.live,j['facts'],j['board'],verify_active)
    with store.LOCK:
        st=check(b,u)
        if _pending.get(key) is not j:raise HTTPException(409,'Lượt phân tích đã được thay thế.')
        if n==1:
            f,j['tool']=analysis_tools.execute(b.id,route)
            j['facts']=f
            data={k:f[k] for k in ('open','flow','expense','cash','first','low','minimum','back','negative','buffer','deficit','need')}
            data['diagnostic']=j['tool']
        elif n==4:
            j['plan']=plan
            data=plan_view(j)
            data['decision']=j['facts']['decision']
        ms=round((perf_counter()-started)*1000,2)
        j['times'].append(ms)
        if n==5:
            run['stepMs']=j['times']
            record(b.id,st,run,'Phân tích 5 bước',actor=u)
            store.save(u,b.id,st,'Phân tích 5 bước',audit_info(run))
            discard(token=key)
            reveal(u,b.id,st)
            return dict(step=n,ms=ms,ticket=None,data=data),st
        j.update(ticket=token_hex(16),next=n+1,updated=monotonic())
        return dict(step=n,ms=ms,ticket=j['ticket'],data=data),None
