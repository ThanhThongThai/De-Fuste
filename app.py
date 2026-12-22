import json, time, csv, io
from chat import chat_locale as lang
from collections import defaultdict,deque
from typing import Literal
from urllib.parse import urlsplit
from fastapi import FastAPI,Depends,HTTPException,Request,Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel,Field,ConfigDict
from intake import reports, statements
from chat import rm_brief, desk
from finance import capacity
from intake import intake_path
from fastapi.responses import StreamingResponse
from agents import agent
from database import store
from radar import monitor
from finance import engine
import asyncio
from chat import inquiry
from agents import journey
from intake import interview, business_context, readiness
from radar import radar_ai, radar_inbox, radar_batch
from contextlib import asynccontextmanager
from finance.engine import ROOT, CASES, ALIASES, scenario, early_plan, M

store.init()
monitor.reload_snapshot(start=True)
@asynccontextmanager
async def lifecycle(app):
    async def watch():
        while True:
            await asyncio.sleep(5)
            await asyncio.to_thread(monitor.reload_snapshot)
    job=asyncio.create_task(watch())
    reviews=asyncio.create_task(radar_ai.worker())
    try:yield
    finally:
        job.cancel()
        reviews.cancel()
        await asyncio.gather(job,reviews,return_exceptions=True)
app=FastAPI(title='De Fuste',version='7.1.0',lifespan=lifecycle,docs_url=None,redoc_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
attempts=defaultdict(deque)
@app.middleware('http')
async def headers(req:Request,call_next):
    if req.method!='GET':
        origin=req.headers.get('origin')
        if req.headers.get('x-von-kip')!='1' or (origin and urlsplit(origin).netloc!=req.headers.get('host')):
            return JSONResponse({'detail':'Nguồn yêu cầu không hợp lệ.'},status_code=403)
    # Context variables propagate to sync handlers, LangGraph and streaming workers.
    # The selected language never becomes shared state on a customer profile.
    with lang.request_language(req.headers.get('accept-language','')):
        res=await call_next(req)
    res.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
        'Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; object-src 'none'; form-action 'self'"})
    return res
@app.exception_handler(RequestValidationError)
async def invalid(req,exc):
    if req.url.path=='/api/capacity' and any(
            tuple(error['loc'])==('body','terms','periods') for error in exc.errors()):
        return JSONResponse({'field':'terms.periods',
                             'detail':lang.error('Số kỳ chia đều gốc phải là số nguyên từ 1 đến 6.')},status_code=422)
    return JSONResponse({'detail':lang.error('Dữ liệu không đúng định dạng.')},status_code=422)
@app.exception_handler(ValueError)
async def domain_error(req,exc):
    return JSONResponse({'detail':lang.error(str(exc)) if type(exc) is ValueError else 'Không thể xử lý dữ liệu.'},status_code=422)

@app.exception_handler(HTTPException)
async def http_error(req,exc):
    return JSONResponse({'detail':lang.error(exc.detail)},status_code=exc.status_code,headers=exc.headers)

class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class Login(Input):
    login:str=Field(min_length=1,max_length=30)
    secret:str=Field(min_length=1,max_length=128)
class Select(Input):
    id:str=Field(pattern='^SME[0-9]{4}$')
class Version(Select):
    rev:int=Field(ge=1)
class Review(Version):
    live:bool=False
class Limits(Input):
    early:int=Field(default=2000,ge=0,le=100000)
    discount:int=Field(default=100,ge=0,le=300)
    owner:int=Field(default=0,ge=0,le=100000)
    defer:int=Field(default=30,ge=0,le=90)
class AnalysisRequest(Review):
    limits:Limits|None=None
class StepRequest(AnalysisRequest):
    step:int=Field(ge=1,le=5,strict=True)
    ticket:str|None=Field(default=None,pattern='^[a-f0-9]{32}$')
    live:bool=Field(default=False,strict=True)
class Adjustment(Version):
    kind:Literal['income','expense','undo']
    week:int|None=Field(default=None,ge=1,le=26)
    amount:int|None=Field(default=None,ge=1,le=100000)
class Chat(Review):
    live:bool=Field(default=False,strict=True)
    question:str=Field(min_length=1,max_length=450)
class Desk(Chat):
    deep:bool=False
    reset:bool=False
class PortalChat(Chat):
    profileOnly:bool=Field(default=False,strict=True)
class CapacityRequest(Version):
    terms:capacity.Terms|None=None
    save:bool=Field(default=False,strict=True)
    intakeOnly:bool=Field(default=False,strict=True)

class Quick(Input):
    purpose:Literal['Tiền hàng','Vận hành','Đầu tư']
    bill:int=Field(strict=True,gt=0,le=100_000_000_000)
    cash:int=Field(strict=True,ge=0,le=100_000_000_000)
    due:str=Field(pattern=r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}$')
    need:int|None=Field(default=None,strict=True,gt=0,le=100_000_000_000)
    debt:int|None=Field(default=None,strict=True,ge=0,le=100_000_000_000)
    incoming:int|None=Field(default=None,strict=True,gt=0,le=100_000_000_000)
    payday:str|None=Field(default=None,pattern=r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}$')
    source:Literal['Hóa đơn','Hợp đồng','Phiếu đối soát','Chỉ xác nhận bằng lời, chưa có chứng từ']|None=None
class Interview(Review):
    quick:Quick|None=None
    reason:str=Field(default='',max_length=240)
    receipt:str=Field(default='',max_length=6000)
    action:Literal['start','answer','stop','submit','follow','review','edit','reset','resume','quick','statement']
    text:str=Field(default='',max_length=450)
    topic:str=Field(default='',max_length=32)
    checked:bool=Field(default=False,strict=True)
    live:bool=Field(default=False,strict=True)
class InterviewReport(Version):
    version:int=Field(ge=0,strict=True)
    printing:bool=Field(default=False,strict=True)
class Consent(Version):
    give:bool
class Document(Version):
    code:str=Field(max_length=50)
    action:Literal['request','submit','verify']
class Exchange(Version):
    action:Literal['ask','reply','attach','accept','return','cancel']
    topic:Literal['source','early','defer','owner','cut']
    reply:inquiry.Reply|None=None
    sample:bool=Field(default=False,strict=True)
    checked:bool=Field(default=False,strict=True)
class Sim(Version):
    kind:Literal['extend','short','delay','owner']
    value:int=Field(ge=0,le=100000)
class Early(Input):
    amount:int=Field(ge=0,le=100000)
    discount:int=Field(ge=0,le=300)
    upfront:bool=False
class Draft(Version):
    mix:bool=False
    early:Early|None=None
class Decision(Version):
    action:Literal['approve','reject','send']
    checked:bool=False

def actor(request:Request):
    u=store.session(request.cookies.get('vk',''))
    if request.url.path not in ('/api/logout','/api/consent'):monitor.require_current()
    if request.url.path in {'/api/analysis/step','/api/chat','/api/exchange','/api/scenario','/api/early','/api/forward','/api/draft','/api/decision','/api/adjust','/api/review','/api/ack'}:
        st=store.get(u['active'])
        if u['active']==store.NEW_INTAKE:
            raise HTTPException(409,'Phiếu mới chưa liên kết với hồ sơ tài chính. Chỉ hỗ trợ phỏng vấn và rà soát.')
        if st['consent'] and interview.locked(u['active'],st):
            raise HTTPException(409,'Chuyên viên cần rà soát phiếu trước khi mở dữ liệu tham chiếu.')
    return u
def rm(u=Depends(actor)):
    if u['role']!='rm':raise HTTPException(403,'Chức năng chỉ dành cho RM.')
    return u
def intake_directory(u):
    """Separate directory slot. Never join an unlinked declaration to portfolio totals."""
    if u['role']!='rm' or u['scope']!='all':
        return {}
    st=store.get(store.NEW_INTAKE)
    phase=(st.get('intake') or {}).get('status','idle') if st['consent'] else 'idle'
    return {'newCustomer':{'id':store.NEW_INTAKE,'phase':phase}}

def metadata(u):
    usage=store.usage()
    if u['role']!='rm':
        usage={'configured':usage['configured'],'available':usage['configured'] and (usage['limit'] is None or usage['calls']<usage['limit'])}
    extra={'batchEnabled':True} if u['role']=='rm' and radar_batch.enabled() else {}
    return intake_directory(u)|extra|{k:u[k] for k in ('login','role','active')}|{'usage':usage,'chatScope':store.digest('chat-window:'+u['token'])[:24]}
def state(u,i,st):
    common=dict(id=i,rev=st['rev'],consent=st['consent'],grantedBy=st['grantedBy'],grantedAt=st['grantedAt'])
    if i==store.NEW_INTAKE or (st['consent'] and i in ALIASES):
        common['intake']=interview.view(i,st,u['role']=='rm')
        if st['consent'] and (st.get('intake') or {}).get('events'):
            iv=st['intake']
            client=common['intake']
            client['readiness']=intake_path.view(iv,business_context.snapshot(i,st),u['role']=='rm')
            if u['role']=='sme' and iv.get('status')=='ready' and iv.get('pauseReason') in ('requested','support','verify','complete'):
                ready=client['readiness']
                client.update(missing=ready['missing'],attention=ready['flags'],reviewState='partial' if ready['missing'] else 'verify' if ready['flags'] else 'check')
        if u['role']=='rm' and st['consent']:
            report=reports.preview(i,st)
            intake=common['intake']
            if report:intake['report']=report
            iv=st.get('intake') or {}
            if iv.get('facts') and not (report or {}).get('invalid'):
                final=bool(report and report.get('live'))
                record=iv['reports'][-1] if final and iv.get('reports') else None
                note=rm_brief.saved(iv,rm_brief.binding(iv,record))
                if note:intake['commentary']=note
                intake['canNarrate']=not note and not iv.get('follow') and len(iv['facts'])>=2 and not (final and report.get('changed'))
    if i==store.NEW_INTAKE:
        return dict(**common,name='Khách mới',unlinked=True)
    if not st['consent']:return common
    if u['role']=='rm':
        common['profileCheck']=readiness.inspect(i,st)
    if interview.locked(i,st):
        p=engine.profile(i)
        return {**common,'name':p['name'],'industry':p['industry'],'house':p['house'],'scope':p['scope'],
            'docs':store.documents(i,st),'intake':common.get('intake') or {'locked':True,'status':'idle'}}
    rm_view=u['role']=='rm'
    base={**engine.profile(i),**common,'docs':store.documents(i,st),'request':st['request']}
    f=st.get('financials')
    if not rm_view:
        if not f:
            return dict(**base,pendingAnalysis=True,sent=st['sent'],exchange=inquiry.input_view(i,st,False))
        # SME can see their own completed cash forecast, never the RM analysis or product list.
        own={k:f[k] for k in ('flow','expense','cash','first','low','minimum','back','negative','buffer','deficit','need')}
        return {**base,**own,'sent':st['sent'],'exchange':inquiry.view(f,st,False)}
    alert=radar_inbox.alert_view(u,st)
    base.update(signal=monitor.signal(i,st,context=bool(alert)),radarAI=radar_ai.enabled(),
                changes=st.get('changes',[]),hasHistory=bool(st.get('reviews')),
                hasDraft=bool(st.get('draft')),canRestore=bool(f and (st.get('run') or {}).get('key')))
    if st.get('radarContext') and not alert:
        last=monitor.signal(i,st,context=True)
        if last and last['kind']!='baseline':base['radarContext']=last
    if not journey.visible(u,i,st):
        return dict(**base,pendingAnalysis=True,exchange=inquiry.input_view(i,st,True),
                    alert=alert,run=None,draft=None,reviews=[])
    # RM display only. Keep this context out of model requests.
    raw=engine.CASES[i]
    brief=dict(months=int(raw['so_thang_hoat_dong']),staff=int(raw['so_nhan_su']))
    return {**f,**base,'business':brief,'sent':st['sent'],'exchange':inquiry.view(f,st,True),
            'decision':inquiry.decision(f,st),'draft':st['draft'],'reviews':st.get('reviews',[]),
            'run':st['run'],'alert':alert}

@app.get('/')
def index():
    return FileResponse(ROOT/'static/index.html')
@app.get('/api/status')
def status():
    return {'app':'de-fuste','ready':not monitor.failed,'version':agent.VERSION,'appVersion':app.version}
@app.post('/api/login')
def login(body:Login,req:Request,res:Response):
    name=body.login.lower()
    q=attempts[req.client.host if req.client else 'local']
    t=time.monotonic()
    while q and q[0]+60<t:q.popleft()
    if len(q)>=18:raise HTTPException(429,'Thử lại sau một phút.')
    q.append(t)
    raw=store.signin(name,body.secret)
    q.clear()
    res.set_cookie('vk',raw,httponly=True,samesite='strict',max_age=28800)
    return metadata(store.session(raw))
@app.post('/api/logout')
def logout(res:Response,u=Depends(actor)):
    with store.LOCK,store.connect() as db:db.execute('DELETE FROM sessions WHERE token=?',(u['token'],))
    journey.discard(token=u['token'])
    res.delete_cookie('vk')
    return {'ok':True}
@app.get('/api/me')
def me(u=Depends(actor)):return metadata(u)

Group=Literal['all','demo']
DEMO_CASES=('SME0009','SME1091','SME0007','SME1339')

def visible_states(u,group):
    ids=DEMO_CASES if group=='demo' else [*DEMO_CASES,*(i for i in CASES if i not in DEMO_CASES)]
    query='SELECT id,body FROM states'
    args=()
    if group=='demo':
        args=DEMO_CASES
        query+=' WHERE id IN ('+','.join('?' for _ in args)+')'
    with store.connect() as db:
        rows=dict(db.execute(query,args))
    for i in ids:
        if i not in rows or (u['scope']!='all' and u['scope']!=CASES[i]['pham_vi_tu_van']):continue
        s=json.loads(rows[i])
        if s['consent']:yield i,s

def portfolio(u,group='all'):
    result=[]
    for i,s in visible_states(u,group):
        phase=(s.get('intake') or {}).get('status','idle')
        if interview.locked(i,s):
            p=engine.profile(i)
            result.append(dict(id=i,name=p['name'],industry=p['industry'],cat='intake',house=p['house'],scope=p['scope'],portal=i in ALIASES,
                need=None,first=None,negative=None,cash=[],rev=s['rev'],alert=False,responded=False,phase=phase,
                waiting=phase in ('active','submitted','ready')))
            continue
        f=s.get('financials') if s.get('run') else None
        if not f:
            f=dict(**engine.profile(i),cat='pending',need=None,first=None,negative=None,cash=[])
        unread=radar_inbox.unread(u,s)
        result.append({k:f[k] for k in ('id','name','industry','cat','need','first','negative','cash','house','scope')}|
           {'rev':s['rev'],'phase':phase,'signal':monitor.signal(i,s,context=unread),'alert':unread,
            'responded':(inquiry.pending(s) or {}).get('status')=='answered',
            'waiting':bool(phase in ('active','submitted','ready') or (inquiry.pending(s) or {}).get('status')=='answered' or unread or s['request'] or s['draft'] and s['draft']['status'] in ('pending','approved') or 'received' in s['docs'].values())})
    return result
@app.get('/api/portfolio')
def portfolio_view(u=Depends(rm),group:Group='all'):
    with store.LOCK:return portfolio(u,group)
@app.get('/api/updates')
def updates(u=Depends(rm),group:Group='all',notify:bool=False):
    versions,unread={},[]
    with store.LOCK:
        for i,s in visible_states(u,group):
            versions[i]=s['rev']
            if notify and radar_inbox.unread(u,s) and not interview.locked(i,s):unread.append(i)
        return dict(versions=versions,unread=unread,**intake_directory(u)) if notify else versions

@app.get('/api/export.csv')
def export(u=Depends(rm),group:Group='all'):
    f=io.StringIO()
    w=csv.writer(f)
    w.writerow(['Mã SME','Nhóm','Tuần âm','Số tuần âm','Nhu cầu VND'])
    with store.LOCK:
        for x in portfolio(u,group):w.writerow([x[k] for k in ['id','cat','first','negative','need']])
        store.log(u,u['active'],'Xuất danh mục đã che',group)
    name='De-Fuste-demo.csv' if group=='demo' else 'De-Fuste.csv'
    return Response(f.getvalue().encode('utf-8-sig'),media_type='text/csv',headers={'Content-Disposition':'attachment; filename='+name})
@app.post('/api/open')
def select(body:Select,u=Depends(actor)):
    with store.LOCK:
        store.select(u,body.id)
        journey.discard(token=u['token'])
        s=store.ensure(u,body.id,allow_revoked=True)
        store.log(u,body.id,'Mở hồ sơ')
        return state(u,body.id,s)
@app.get('/api/current')
def current(u=Depends(actor)):
    with store.LOCK:return state(u,u['active'],store.ensure(u,u['active'],allow_revoked=True))
@app.get('/api/history')
def history(u=Depends(rm)):
    store.ensure(u,u['active'],allow_revoked=True)
    return store.events(u['active'])
@app.post('/api/consent')
def consent(b:Consent,u=Depends(actor)):
    if u['role']!='sme':raise HTTPException(403,'Chỉ chủ hồ sơ thay đổi sự đồng ý.')
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev,True)
        if b.id==store.NEW_INTAKE and b.give:raise ValueError('Vui lòng bắt đầu phỏng vấn và xác nhận đồng ý tại màn hình tiếp nhận.')
        if b.give==s['consent']:raise HTTPException(409,'Quyền không thay đổi.')
        engine.ADJUSTMENTS.pop(b.id,None)
        engine.forget_screen(b.id)
        engine.invalidate()
        journey.discard(case=b.id)
        previous=reports.stamp(s.get('intake')) if s.get('intake') else ''
        if not b.give:radar_ai.discard(s)
        s.pop('radarContext',None)
        s.update(intake=None,financials=None,limits=None,thread=[],reviews=[],changes=[],alert=None,consent=b.give,grantedBy='[ĐẠI_DIỆN_01]',grantedAt=store.now(),draft=None,run=None,sent=None,request=None)
        scope='Chỉ lời khai' if b.id==store.NEW_INTAKE else 'Dữ liệu SME, sao kê và CIC giả lập · tư vấn vốn lưu động'
        store.save(u,b.id,s,'Đồng ý' if b.give else 'Rút đồng ý',' · '.join(filter(None,[previous,scope])))
        return state(u,b.id,s)
@app.post('/api/interview/statement')
async def preview_statement(request:Request,u=Depends(actor)):
    h=request.headers
    i=h.get('x-case-id','')
    rev=h.get('x-case-rev','')
    kind=h.get('x-statement-type','')
    if h.get('x-preview-consent')!='1' or not rev.isascii() or not rev.isdigit() or len(rev)>10:
        raise HTTPException(422,'Hãy xác nhận đọc sao kê cho hồ sơ đang mở.')
    if kind not in ('csv','pdf','xlsx'):raise HTTPException(422,'Chỉ nhận CSV, XLSX và PDF có chữ.')
    with store.LOCK:
        statements.allowed(u,store.ensure(u,i,int(rev)))
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>statements.LIMIT:raise HTTPException(413,'Tệp vượt giới hạn 2 MB.')
        raw.extend(chunk)
    summary=await asyncio.to_thread(statements.read,bytes(raw),kind)
    with store.LOCK:
        monitor.require_current()
        st=store.ensure(u,i,int(rev))
        statements.allowed(u,st)
        store.log(u,i,'Đọc trước sao kê','Chưa chia sẻ với chuyên viên')
        return dict(summary=summary,receipt=statements.receipt(u,i,st,summary))

@app.post('/api/v6/interview')
def interview_v6(b:Interview,u=Depends(actor)):
    return conduct(b,u,legacy=False)

def conduct(b,u,*,legacy):
    with store.LOCK:
        if b.reason and b.action!='follow':raise HTTPException(422,'Lý do chỉ dùng khi chuyên viên hỏi bổ sung.')
        onboarding=b.id==store.NEW_INTAKE and b.action=='start' and u['role']=='sme'
        s=store.ensure(u,b.id,b.rev,allow_revoked=onboarding)
        if onboarding and b.checked:s.update(consent=True,grantedBy='[CHỦ_HỒ_SƠ]',grantedAt=store.now())
        if b.id!=store.NEW_INTAKE and b.id not in ALIASES:raise HTTPException(404,'Chưa có tài khoản phỏng vấn cho hồ sơ này.')
        iv=s.get('intake')
        profile=business_context.snapshot(b.id,s) if b.action in ('answer','resume','follow','quick','statement') or b.action=='start' and b.checked else None
        if b.action in ('quick','statement'):
            if u['role']!='sme':raise HTTPException(403,'Chỉ chủ hồ sơ được xác nhận.')
            if not b.checked:raise ValueError('Cần xác nhận chia sẻ với chuyên viên.')
            if b.action=='quick':
                if not b.quick:raise ValueError('Thiếu phiếu xác nhận.')
                iv=interview.quick_form(iv,b.quick.model_dump(exclude_none=True),profile,b.id)
            else:
                iv=interview.share_statement(iv,statements.unlock(u,b.id,s,b.receipt),profile,b.id)
        elif b.action=='answer':
            if u['role']!='sme':raise HTTPException(403,'Chỉ chủ hồ sơ trả lời.')
            if not iv or iv['status'] not in ('active','ready'):raise HTTPException(409,'Chưa mở lượt trả lời.')
            if not b.text:raise ValueError('Vui lòng nhập câu trả lời.')
            if not legacy:desk.require_chat(b)
        else:
            iv=interview.transition(iv,b,u['role'],profile)
        # Only the customer's message starts an AI turn. Forms, resume and consent
        # never synthesize an assistant message. A human follow-up stays visible.
        if not legacy and b.action in ('start','resume','edit','quick','statement') and not iv.get('follow'):
            iv.update(origin='notice',prompt='',asked='unclear')
            if b.action=='start':iv['counts']={}
    mode='LOCAL'
    calls=[]
    if not legacy and b.action in ('quick','statement') and iv.get('facts'):
        intake_path.conclude(iv,profile,'')
    if b.action=='answer':
        with store.trace_calls() as calls:
            if legacy:
                iv,mode=interview.response(iv,b.text,b.live,b.id,profile=profile)
            else:
                from agents import workflow
                try:
                    iv,mode=workflow.customer(iv,b,profile)
                except HTTPException:
                    store.log(u,b.id,'Gián đoạn chat khách','API '+','.join(map(str,calls)))
                    raise
    with store.LOCK:
        monitor.require_current()
        s=store.ensure(u,b.id,b.rev,allow_revoked=onboarding)
        if onboarding:s.update(consent=True,grantedBy='[CHỦ_HỒ_SƠ]',grantedAt=store.now())
        if b.id==store.NEW_INTAKE and b.action in ('stop','reset'):
            s.update(consent=False,grantedBy='',grantedAt='')
        if b.action in ('start','reset'):
            if readiness.needs_intake(b.id) and b.id!=store.NEW_INTAKE:
                s['intakeHold']=True
                radar_ai.discard(s)
                s.pop('radarContext',None)
                s.update(run=None,financials=None,limits=None,thread=[],request=None,alert=None,reviews=[])
        if b.action in ('start','reset','follow','review','submit','stop','quick','statement','edit','resume','answer'):
            s.update(run=None,financials=None,limits=None)
        prior=s.get("intake")
        s.update(intake=iv,draft=None,sent=None)
        journey.discard(case=b.id)
        labels={'quick':'Xác nhận nhanh','statement':'Chia sẻ tổng hợp sao kê','start':'Đồng ý chia sẻ phỏng vấn','answer':'Trả lời phỏng vấn','stop':'Dừng và xóa phiên','submit':'Chuyển phiếu','follow':'Hỏi bổ sung','review':'Rà soát phiếu','edit':'Sửa thông tin','reset':'Bắt đầu lại','resume':'Tiếp tục phỏng vấn'}
        code=('AI' if mode=='GPT' else 'Thao tác hồ sơ' if not legacy else 'Tại máy' if mode=='LOCAL' else 'Dự phòng')
        info=reports.record(b.id,s,prior,b.action,code,u['login'],calls,mode)
        with store.connect() as db:
            store.write_state(db,u,b.id,s,labels[b.action],info)
            if b.action=='submit':
                store.audit(db,{'login':'system'},b.id,'Tạo bản tổng hợp',info+' · Quy tắc '+reports.RULES)
        result=state(u,b.id,s)
        if b.action=='answer' and mode not in ('LOCAL','GPT'):
            note={'FORMAT':'Câu trả lời AI chưa đạt kiểm tra.','LIMIT':'Ứng dụng đã hết lượt AI.',
                  'NO_KEY':'Chưa cấu hình AI trực tuyến.'}.get(mode,'AI trực tuyến tạm thời không khả dụng.')
            if 'insufficient_quota' in mode:note='Dịch vụ AI báo hết hạn mức.'
            result['intake'].update(fallback=True,notice=note+' Đã chuyển sang xử lý tại máy.')
        return result

@app.post('/api/interview/brief')
def write_brief(b:Review,u=Depends(rm)):
    if not b.live:raise HTTPException(422,'Hãy chọn viết nhận định trực tuyến.')
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        iv=s.get('intake')
        if not iv or iv.get('follow') or len(iv['facts'])<2:
            raise HTTPException(409,'Cần thêm lời khai hoặc chờ khách hoàn thành câu hỏi.')
        versions=reports.current(b.id,s)
        final=iv['status'] in reports.FINAL
        record=versions[-1] if final and versions else None
        profile=business_context.snapshot(b.id,s)
        if record and record['sourceHash']!=reports.fingerprint(profile):
            raise HTTPException(409,'Hồ sơ tham chiếu đã thay đổi. Hãy đối chiếu lại.')
        key=rm_brief.binding(iv,record)
        if rm_brief.saved(iv,key):return state(u,b.id,s)
        if key in rm_brief.RUNNING:raise HTTPException(409,'Đang viết nhận định cho lượt này.')
        f=iv['facts']
        d=interview.derive(f)
        assessment=interview.review.assessment(b.id,iv,profile,d,business_context.checks(profile,f))
        payload=rm_brief.abstract(f,profile,assessment['brief'],d)
        rm_brief.RUNNING.add(key)
    try:
        with store.trace_calls() as calls:
            answer=agent.plan(payload,True,instructions=lang.instructions(rm_brief.SYSTEM),schema=rm_brief.SCHEMA,validate=rm_brief.validate)
        with store.LOCK:
            monitor.require_current()
            s=store.ensure(u,b.id,b.rev)
            iv=s['intake']
            if reports.fingerprint(profile)!=reports.fingerprint(business_context.snapshot(b.id,s)):
                raise HTTPException(409,'Dữ liệu đã thay đổi trong lúc viết. Vui lòng xem lại.')
            mode=answer['mode']
            info=reports.stamp(iv)+' · API '+','.join(map(str,calls))+' · '+mode+' · Mẫu '+store.digest(lang.instructions(rm_brief.SYSTEM))[:12]
            if mode=='GPT':
                annotation=rm_brief.save(iv,key,answer)
                with store.connect() as db:
                    store.write_state(db,u,b.id,s,'Viết nhận định AI',info+' · Bản '+annotation['digest'][:12])
                return state(u,b.id,s)
            store.log(u,b.id,'Chưa có nhận định trực tuyến',info)
            result=state(u,b.id,s)
            result['intake']['briefNotice']={'NO_KEY':'Chưa cấu hình API.','FORMAT':'Nội dung AI chưa qua kiểm tra.',
                'LIMIT':'Ứng dụng đã hết lượt AI.'}.get(mode,'Dịch vụ AI chưa phản hồi hợp lệ.')+' Đang giữ bản tại máy.'
            return result
    finally:
        with store.LOCK:rm_brief.RUNNING.discard(key)

@app.post('/api/interview/report')
def interview_report(b:InterviewReport,u=Depends(rm)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        result=reports.read(b.id,s,b.version)
        label='Yêu cầu in bản tổng hợp' if b.printing else 'Xem bản tổng hợp'
        store.log(u,b.id,label,reports.stamp(s['intake'],result))
        return result

@app.post('/api/documents')
def documents(b:Document,u=Depends(actor)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        if b.id==store.NEW_INTAKE or (interview.locked(b.id,s) and b.id not in ALIASES):
            raise HTTPException(409,'Hồ sơ này chưa có tài khoản cổng SME trong bản thử nghiệm.')
        d=next((x for x in store.documents(b.id,s) if x['code']==b.code),None)
        if not d:raise HTTPException(404,'Không tìm thấy loại giấy tờ.')
        role,old,new={'request':('rm',('thieu',),'requested'),'submit':('sme',('thieu','requested'),'received'),'verify':('rm',('received',),'checked')}[b.action]
        if role!=u['role'] or d['state'] not in old:raise HTTPException(403,'Không thể chuyển trạng thái.')
        s['docs'][b.code]=new
        s.update(draft=None,sent=None,run=None,financials=None)
        journey.discard(case=b.id)
        store.save(u,b.id,s,'Chứng từ mẫu',b.code+' · '+new)
        return state(u,b.id,s)
@app.post('/api/exchange')
def exchange(b:Exchange,u=Depends(actor)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        inquiry.update(u,b.id,s,b)
        actions=dict(ask='Gửi câu hỏi',reply='Phản hồi',attach='Nộp mẫu',accept='Xác nhận phản hồi',
                     cancel='Đóng yêu cầu',**{'return':'Hỏi lại'})
        store.save(u,b.id,s,'Trao đổi · '+actions[b.action],b.topic)
        journey.discard(case=b.id)
        return state(u,b.id,s)

@app.post('/api/scenario')
def simulate(b:Sim,u=Depends(rm)):
    with store.LOCK:
        store.ensure(u,b.id,b.rev)
        result=scenario(b.id,b.kind,b.value)
        store.log(u,b.id,'Thử kịch bản độc lập',f"{b.kind} {b.value}")
        return result
def early(i,e):
    return early_plan(i,e.amount*M,e.discount,e.upfront)
@app.post('/api/early')
def calculate_early(b:Draft,u=Depends(rm)):
    with store.LOCK:
        store.ensure(u,b.id,b.rev)
        if not b.early:raise HTTPException(422,'Cần thông số thu sớm.')
        return early(b.id,b.early)
@app.get('/api/radar/batch')
def batch_ledger(group:Group='all',u=Depends(rm)):
    radar_batch.require(u)
    with store.LOCK:
        return [dict(id=i,rev=s['rev'],name=engine.profile(i)['name'],entries=s.get('changes',[]))
                for i,s in visible_states(u,group) if not interview.locked(i,s)]


@app.post('/api/radar/batch/preview')
def batch_preview(b:radar_batch.Batch,u=Depends(rm)):
    return radar_batch.preview(u,b.rows)


@app.post('/api/radar/batch/apply')
def batch_apply(b:radar_batch.Confirmation,u=Depends(rm)):
    return radar_batch.publish(u,b.ticket,'apply')


@app.post('/api/radar/batch/undo')
def batch_undo(b:radar_batch.Confirmation,u=Depends(rm)):
    return radar_batch.publish(u,b.ticket,'undo')


@app.post('/api/adjust')
def adjust(b:Adjustment,u=Depends(rm)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        monitor.adjust(u,b.id,s,b.kind,b.week,b.amount)
        return state(u,b.id,s)
@app.post('/api/ack')
def acknowledge(b:Version,u=Depends(rm)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        radar_inbox.acknowledge(u,b.id,s)
        return state(u,b.id,s)
@app.get('/api/analysis/history')
def analysis_history(u=Depends(rm)):
    with store.LOCK:
        i=u['active']
        st=store.ensure(u,i)
        if i==store.NEW_INTAKE or interview.locked(i,st):raise HTTPException(409,'Hồ sơ chưa mở phân tích.')
        return dict(id=i,rev=st['rev'],reviews=st.get('reviews',[]))

@app.post('/api/analysis/restore')
def restore_analysis(b:Version,u=Depends(rm)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        if b.id==store.NEW_INTAKE or interview.locked(b.id,s):raise HTTPException(409,'Hồ sơ chưa mở phân tích.')
        journey.discard(token=u['token'])
        journey.reveal(u,b.id,s)
        store.log(u,b.id,'Xem lại bản phân tích đã lưu',s['run']['when'])
        return state(u,b.id,s)

@app.post('/api/analysis/cancel')
def stop_analysis(b:Version,u=Depends(rm)):
    with store.LOCK:
        store.ensure(u,b.id,b.rev)
        journey.discard(token=u['token'])
    return {'ok':True}

@app.post('/api/analysis/step')
def step_analysis(b:StepRequest,u=Depends(rm)):
    progress,finished=journey.advance(b,u)
    if finished:
        with store.LOCK:
            progress['current']=state(u,b.id,store.ensure(u,b.id,finished['rev']))
    return progress

@app.post('/api/review')
def review(b:AnalysisRequest,u=Depends(rm)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        journey.discard(token=u['token'])
    limits=b.limits.model_dump() if b.limits else journey.limits_for(s)
    def verify():
        monitor.require_current()
        store.ensure(u,b.id,b.rev)
    result=agent.review(b.id,s,b.live,limits,verify)
    with store.LOCK:
        monitor.require_current()
        s=store.ensure(u,b.id,b.rev)
        journey.record(b.id,s,result,'Tính lại phương án',actor=u)
        store.save(u,b.id,s,'Phân tích',journey.audit_info(result))
        journey.discard(token=u['token'])
        journey.reveal(u,b.id,s)
        return state(u,b.id,s)
@app.post('/api/capacity')
def capacity_review(b:CapacityRequest,u=Depends(rm)):
    with store.LOCK:
        monitor.require_current()
        st=store.ensure(u,b.id,b.rev)
        if b.save and (b.intakeOnly or b.terms is None):raise HTTPException(422,'Cần chạy mô phỏng trước khi lưu.')
        result=capacity.build(b.id,st,b.terms,only_intake=b.intakeOnly)
        monitor.require_current()
        store.ensure(u,b.id,b.rev)
        tag=store.digest(store.dump(result))[:16]
        if b.save:
            if not result['plans']:raise HTTPException(409,'Chưa có phương án để lưu.')
            if st.get('draft') and st['draft'].get('status') in ('pending','approved'):
                raise HTTPException(409,'Đang có bản nháp. Hãy xử lý bản nháp trước khi lưu giả định mới.')
            st['capacityMemo']=dict(rev=st['rev']+1,terms=b.terms.model_dump())
            store.save(u,b.id,st,'Lưu mô phỏng nội bộ',tag)
            result.update(saved=True,rev=st['rev'],rating=capacity.rating(b.id,st['rev']))
            result['axes'][1]['value']=result['rating']['text']
        else:store.log(u,b.id,'Kiểm tra khả năng trả nợ',tag)
        return result

@app.post('/api/desk',response_class=StreamingResponse)
def rm_desk(b:Desk,u=Depends(rm)):
    setup=desk.start(u,b)
    return StreamingResponse(desk.stream(u,b,setup,state),media_type='application/x-ndjson',headers={'X-Accel-Buffering':'no','Cache-Control':'no-store'})

@app.post('/api/v6/chat')
def chat_v6(b:PortalChat,u=Depends(actor)):
    if b.profileOnly:
        from chat import profile_assistant
        return profile_assistant.ask(u,b)
    return chat(Chat(**b.model_dump(exclude={'profileOnly'})),u,legacy=False)

def chat(b,u,*,legacy):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        if u['role']=='rm' and not journey.visible(u,b.id,s):
            s={**s,'run':None,'financials':None,'draft':None}
    last=json.loads(u['context'])
    if not legacy:desk.require_chat(b)
    if not legacy and u['role']=='rm':
        request=Desk(**b.model_dump(),deep=True)
        setup=desk.start(u,request)
        event=json.loads(list(desk.stream(u,request,setup,state))[-1])
        if event['kind']=='error':raise HTTPException(event.get('status',503),event['text'])
        t=event['turn']
        return dict(mode='GPT',tool=t['tool'],text='\n\n'.join([t['lead']]+[r['text'] for r in t['reasoning']]),evidence=list(dict.fromkeys(v['source'] for v in t['facts'].values())))
    calls=[]
    if not legacy:
        from chat import free_chat
        def verify():
            monitor.require_current()
            store.ensure(u,b.id,b.rev)
        with store.trace_calls() as calls:
            try:result,ctx=free_chat.consult(b.id,s,b.question,last,verify)
            except HTTPException:
                store.log(u,b.id,'Gián đoạn chat khách','API '+','.join(map(str,calls)))
                raise
    else:result,ctx=agent.answer(b.id,u['role'],s,b.question,last,b.live)
    with store.LOCK,store.connect() as db:
        monitor.require_current()
        store.ensure(u,b.id,b.rev)
        if result.get('transfer'):ctx['transfer']=result['transfer']
        db.execute('UPDATE sessions SET context=? WHERE token=?',(store.dump(ctx),u['token']))
        store.audit(db,u,b.id,'Hỏi trợ lý',result['tool']+' · '+result['mode']+' · '+agent.CHAT_VERSION+(' · API '+','.join(map(str,calls)) if calls else ''))
        return result
@app.post('/api/forward')
def forward(b:Version,u=Depends(actor)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        pending=json.loads(u['context']).get('transfer')
        if u['role']!='sme' or not pending:raise HTTPException(403,'Không có yêu cầu mới từ hội thoại.')
        s.update(request=pending,draft=None,run=None,sent=None)
        store.save(u,b.id,s,'Chuyển giả định',pending['topic'])
        return state(u,b.id,s)
@app.post('/api/draft')
def draft(b:Draft,u=Depends(rm)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        if (s.get('intake') or {}).get('status') in ('submitted','active','ready'):
            raise HTTPException(409,'Cần rà soát phiếu phỏng vấn trước khi lập tư vấn.')
        if inquiry.pending(s):
            raise HTTPException(409,'Còn câu hỏi cần xử lý. Hãy kiểm tra hoặc đóng yêu cầu trước khi lập tư vấn.')
        if not journey.visible(u,b.id,s):raise HTTPException(409,'Hãy chạy phân tích hoặc mở lại bản đã lưu trước khi tạo nháp.')
        terms=inquiry.accepted(s).get('early')
        if terms and b.early and (b.early.amount>terms.get('amount',0) or b.early.discount!=terms.get('discount',0)):
            raise HTTPException(409,'Mô phỏng khác với điều khoản khách xác nhận. Hãy cập nhật thông tin trước.')
        e=early(b.id,b.early) if b.early else None
        text=agent.as_text(b.id,s,e,b.mix)
        run=s.get('run') or {}
        # A generated question is visible only to RM. Approved client text uses verified facts.
        doc=dict(text=text,hash=store.digest(text),status='pending',created=store.now(),early=e,mode=run.get('mode','LOCAL'))
        from agents import approval
        doc['gate']=approval.begin(doc['hash'])
        s.update(draft=doc)
        if (s.get('intake') or {}).get('status')=='reviewed':
            reports.current(b.id,s)
            doc['intakeStamp']=reports.stamp(s['intake'])
        store.save(u,b.id,s,'Tạo bản nháp',doc['hash']+(' · '+doc['intakeStamp'] if doc.get('intakeStamp') else ''))
        return state(u,b.id,s)
@app.post('/api/decision')
def decide(b:Decision,u=Depends(rm)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        if inquiry.pending(s):raise HTTPException(409,'Còn phản hồi cần kiểm tra.')
        if not journey.visible(u,b.id,s):raise HTTPException(409,'Hãy mở lại kết quả trước khi duyệt.')
        d=s['draft']
        if not d or d['hash']!=store.digest(d['text']):raise HTTPException(409,'Không có bản nháp hợp lệ.')
        if d.get('intakeStamp'):
            reports.current(b.id,s)
            if d['intakeStamp']!=reports.stamp(s.get('intake')) or (s.get('intake') or {}).get('status')!='reviewed':
                raise HTTPException(409,'Phiếu đã thay đổi. Cần kiểm tra lại bản nháp.')
        if d['status']=='pending' and d.get('gate') and (b.action=='reject' or b.action=='approve' and b.checked):
            from agents import approval
            approval.decide(d['gate'],d['hash'],b.action)
        if b.action=='approve' and d['status']=='pending' and b.checked:
            d.update(status='approved',reviewer=u['login'],approved=store.now())
            msg='Duyệt nội dung tư vấn'
        elif b.action=='reject' and d['status'] in ('pending','approved'):
            d.update(status='rejected')
            msg='Trả lại bản nháp'
        elif b.action=='send' and d['status']=='approved' and d['reviewer']==u['login']:
            d.update(status='sent')
            s['sent']=dict(text=d['text'],when=store.now(),hash=d['hash'])
            s['request']=None
            msg='Gửi vào cổng SME'
        else:raise HTTPException(409,'Cần kiểm tra và duyệt đúng phiên bản trước khi gửi.')
        store.save(u,b.id,s,msg,d['hash']+(' · '+d['intakeStamp'] if d.get('intakeStamp') else ''))
        return state(u,b.id,s)

