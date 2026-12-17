import json, time, hashlib, csv, io
from collections import defaultdict,deque
from typing import Literal
from urllib.parse import urlsplit
from fastapi import FastAPI,Depends,HTTPException,Request,Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel,Field,ConfigDict
import reports
import agent, store, monitor, engine, asyncio, inquiry, journey, interview, business_context
from contextlib import asynccontextmanager
from engine import ROOT, CASES, ALIASES, scenario, early_plan, M

store.init()
monitor.reload_snapshot(start=True)
@asynccontextmanager
async def lifecycle(app):
    async def watch():
        while True:
            await asyncio.sleep(5)
            await asyncio.to_thread(monitor.reload_snapshot)
    job=asyncio.create_task(watch())
    try:yield
    finally:job.cancel()
app=FastAPI(title='De Fuste',version='4.9.0',lifespan=lifecycle,docs_url=None,redoc_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
attempts=defaultdict(deque)
@app.middleware('http')
async def headers(req:Request,call_next):
    if req.method!='GET':
        origin=req.headers.get('origin')
        if req.headers.get('x-von-kip')!='1' or (origin and urlsplit(origin).netloc!=req.headers.get('host')):
            return JSONResponse({'detail':'Nguồn yêu cầu không hợp lệ.'},status_code=403)
    res=await call_next(req)
    res.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
        'Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; object-src 'none'; form-action 'self'"})
    return res
@app.exception_handler(RequestValidationError)
async def invalid(req,exc):
    return JSONResponse({'detail':'Dữ liệu không đúng định dạng.'},status_code=422)
@app.exception_handler(ValueError)
async def domain_error(req,exc):
    return JSONResponse({'detail':str(exc) if type(exc) is ValueError else 'Không thể xử lý dữ liệu.'},status_code=422)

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
    question:str=Field(min_length=1,max_length=450)
class Interview(Review):
    action:Literal['start','answer','stop','submit','follow','review','edit','reset','resume']
    text:str=Field(default='',max_length=450)
    topic:str=Field(default='',max_length=32)
    checked:bool=Field(default=False,strict=True)
    live:bool=Field(default=False,strict=True)
class InterviewReport(Version):
    version:int=Field(ge=0,le=interview.MAX,strict=True)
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
    if request.url.path in {'/api/analysis/step','/api/chat','/api/exchange','/api/scenario','/api/early','/api/forward','/api/draft','/api/decision','/api/adjust','/api/review','/api/documents','/api/ack'}:
        st=store.get(u['active'])
        if u['active']==store.NEW_INTAKE:
            raise HTTPException(409,'Phiếu mới chưa liên kết với hồ sơ tài chính. Chỉ hỗ trợ phỏng vấn và rà soát.')
        if st['consent'] and interview.locked(u['active'],st):
            raise HTTPException(409,'Chuyên viên cần rà soát phiếu trước khi mở dữ liệu tham chiếu.')
    return u
def rm(u=Depends(actor)):
    if u['role']!='rm':raise HTTPException(403,'Chức năng chỉ dành cho RM.')
    return u
def metadata(u):
    usage=store.usage()
    if u['role']!='rm':
        usage={'configured':usage['configured'],'available':usage['configured'] and usage['calls']<usage['limit']}
    return {k:u[k] for k in ('login','role','active')}|{'usage':usage}
def state(u,i,st):
    common=dict(id=i,rev=st['rev'],consent=st['consent'],grantedBy=st['grantedBy'],grantedAt=st['grantedAt'])
    if i==store.NEW_INTAKE or (st['consent'] and i in ALIASES):
        common['intake']=interview.view(i,st,u['role']=='rm')
        if u['role']=='rm' and st['consent']:
            report=reports.preview(i,st)
            if report:common['intake']['report']=report
    if i==store.NEW_INTAKE:
        return dict(**common,name='Khách mới',unlinked=True)
    if not st['consent']:return common
    if interview.locked(i,st):
        return dict(**common,name=ALIASES[i],house=True,scope='chi_vpbank')
    rm_view=u['role']=='rm'
    base={**engine.profile(i),**common,'docs':store.documents(i,st),'request':st['request']}
    f=st.get('financials')
    if not rm_view:
        if not f:
            return dict(**base,pendingAnalysis=True,sent=st['sent'],exchange=inquiry.input_view(i,st,False))
        # SME can see their own completed cash forecast, never the RM analysis or product list.
        own={k:f[k] for k in ('flow','expense','cash','first','low','minimum','back','negative','buffer','deficit','need')}
        return {**base,**own,'sent':st['sent'],'exchange':inquiry.view(f,st,False)}
    base.update(changes=st.get('changes',[]),hasHistory=bool(st.get('reviews')),
                hasDraft=bool(st.get('draft')),canRestore=bool(f and (st.get('run') or {}).get('key')))
    if not journey.visible(u,i,st):
        alert=st.get('alert')
        if alert:alert={k:alert[k] for k in ('seen','when','reason')}
        return dict(**base,pendingAnalysis=True,exchange=inquiry.input_view(i,st,True),
                    alert=alert,run=None,draft=None,reviews=[])
    # RM display only. Keep this context out of model requests.
    raw=engine.CASES[i]
    brief=dict(months=int(raw['so_thang_hoat_dong']),staff=int(raw['so_nhan_su']))
    return {**f,**base,'business':brief,'sent':st['sent'],'exchange':inquiry.view(f,st,True),
            'decision':inquiry.decision(f,st),'draft':st['draft'],'reviews':st.get('reviews',[]),
            'run':st['run'],'alert':None}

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
            result.append(dict(id=i,name=ALIASES[i],industry='Phỏng vấn',cat='intake',house=True,scope='chi_vpbank',
                need=None,first=None,negative=None,cash=[],rev=s['rev'],alert=False,responded=False,phase=phase,
                waiting=phase in ('active','submitted','ready')))
            continue
        f=s.get('financials') if s.get('run') else None
        if not f:
            f=dict(**engine.profile(i),cat='pending',need=None,first=None,negative=None,cash=[])
        result.append({k:f[k] for k in ('id','name','industry','cat','need','first','negative','cash','house','scope')}|
           {'rev':s['rev'],'phase':phase,'alert':bool(s.get('alert') and not s['alert']['seen']),
            'responded':(inquiry.pending(s) or {}).get('status')=='answered',
            'waiting':bool(phase in ('active','submitted','ready') or (inquiry.pending(s) or {}).get('status')=='answered' or s.get('alert') and not s['alert']['seen'] or s['request'] or s['draft'] and s['draft']['status'] in ('pending','approved') or 'received' in s['docs'].values())})
    return result
@app.get('/api/portfolio')
def portfolio_view(u=Depends(rm),group:Group='all'):
    with store.LOCK:return portfolio(u,group)
@app.get('/api/updates')
def updates(u=Depends(rm),group:Group='all'):
    with store.LOCK:return {i:s['rev'] for i,s in visible_states(u,group)}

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
        engine.invalidate()
        journey.discard(case=b.id)
        previous=reports.stamp(s.get('intake')) if s.get('intake') else ''
        s.update(intake=None,financials=None,limits=None,thread=[],reviews=[],changes=[],alert=None,consent=b.give,grantedBy='[ĐẠI_DIỆN_01]',grantedAt=store.now(),draft=None,run=None,sent=None,request=None)
        scope='Chỉ lời khai' if b.id==store.NEW_INTAKE else 'Dữ liệu SME, sao kê và CIC giả lập · tư vấn vốn lưu động'
        store.save(u,b.id,s,'Đồng ý' if b.give else 'Rút đồng ý',' · '.join(filter(None,[previous,scope])))
        return state(u,b.id,s)
@app.post('/api/interview')
def conduct(b:Interview,u=Depends(actor)):
    with store.LOCK:
        onboarding=b.id==store.NEW_INTAKE and b.action=='start' and u['role']=='sme'
        s=store.ensure(u,b.id,b.rev,allow_revoked=onboarding)
        if onboarding and b.checked:s.update(consent=True,grantedBy='[CHỦ_HỒ_SƠ]',grantedAt=store.now())
        if b.id!=store.NEW_INTAKE and b.id not in ALIASES:raise HTTPException(404,'Chưa có tài khoản phỏng vấn cho hồ sơ này.')
        iv=s.get('intake')
        profile=business_context.snapshot(b.id,s) if b.action in ('answer','resume','follow') or b.action=='start' and b.checked else None
        if b.action=='answer':
            if u['role']!='sme':raise HTTPException(403,'Chỉ chủ hồ sơ trả lời.')
            if not iv or iv['status']!='active':raise HTTPException(409,'Chưa mở lượt trả lời.')
            if not b.text:raise ValueError('Vui lòng nhập câu trả lời.')
        else:
            iv=interview.transition(iv,b,u['role'],profile)
    mode='LOCAL'
    calls=[]
    if b.action=='answer':
        with store.trace_calls() as calls:
            iv,mode=interview.response(iv,b.text,b.live,b.id,profile=profile)
    with store.LOCK:
        monitor.require_current()
        s=store.ensure(u,b.id,b.rev,allow_revoked=onboarding)
        if onboarding:s.update(consent=True,grantedBy='[CHỦ_HỒ_SƠ]',grantedAt=store.now())
        if b.id==store.NEW_INTAKE and b.action in ('stop','reset'):
            s.update(consent=False,grantedBy='',grantedAt='')
        if b.action in ('start','reset'):
            if b.id==interview.THIN:s.update(run=None,financials=None,limits=None,thread=[],request=None,alert=None,reviews=[])
        if b.action in ('start','reset','follow','review','submit','stop'):
            s.update(run=None,financials=None,limits=None)
        prior=s.get("intake")
        s.update(intake=iv,draft=None,sent=None)
        journey.discard(case=b.id)
        labels={'start':'Đồng ý chia sẻ phỏng vấn','answer':'Trả lời phỏng vấn','stop':'Dừng và xóa phiên','submit':'Chuyển phiếu','follow':'Hỏi bổ sung','review':'Rà soát phiếu','edit':'Sửa thông tin','reset':'Bắt đầu lại','resume':'Tiếp tục phỏng vấn'}
        code=('Trực tuyến' if mode=='GPT' else 'Tại máy' if mode=='LOCAL' else 'Dự phòng')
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
        d=next((x for x in store.documents(b.id,s) if x['code']==b.code),None)
        if not d:raise HTTPException(404,'Không tìm thấy loại giấy tờ.')
        role,old,new={'request':('rm',('thieu',),'requested'),'submit':('sme',('thieu','requested'),'received'),'verify':('rm',('received',),'checked')}[b.action]
        if role!=u['role'] or d['state'] not in old:raise HTTPException(403,'Không thể chuyển trạng thái.')
        s['docs'][b.code]=new
        s.update(draft=None,sent=None,run=None)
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
        if not s.get('alert') or s['alert']['seen']:raise HTTPException(409,'Không có cảnh báo mới.')
        s['alert']['seen']=True
        store.save(u,b.id,s,'Đã xem biến động dự báo')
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
        journey.record(b.id,s,result,'Tính lại phương án')
        store.save(u,b.id,s,'Phân tích',journey.audit_info(result))
        journey.discard(token=u['token'])
        journey.reveal(u,b.id,s)
        return state(u,b.id,s)
@app.post('/api/chat')
def chat(b:Chat,u=Depends(actor)):
    with store.LOCK:
        s=store.ensure(u,b.id,b.rev)
        if u['role']=='rm' and not journey.visible(u,b.id,s):
            s={**s,'run':None,'financials':None,'draft':None}
    last=json.loads(u['context'])
    result,ctx=agent.answer(b.id,u['role'],s,b.question,last,b.live)
    with store.LOCK,store.connect() as db:
        monitor.require_current()
        store.ensure(u,b.id,b.rev)
        if result.get('transfer'):ctx['transfer']=result['transfer']
        db.execute('UPDATE sessions SET context=? WHERE token=?',(store.dump(ctx),u['token']))
        store.audit(db,u,b.id,'Hỏi trợ lý',result['tool']+' · '+result['mode']+' · '+agent.CHAT_VERSION)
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

