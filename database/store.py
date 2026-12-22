"""Local sandbox. Accounts are initialized only on first run. No raw chat text in logs."""
import hashlib, hmac, json, secrets, time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime,timezone
import settings
from finance.engine import ALIASES,CASES,DOCS,LOCK,sync_adjustments
from fastapi import HTTPException

# Standalone sandbox intake. Never add this ID to CASES or the competition data.
NEW_INTAKE='SME0000'
NEW_LOGIN='khachmoi'
def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')
def dump(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':'))
from database.db_backend import connect
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()
def password(s,salt):
    return hashlib.scrypt(s.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def default_record(i):
    blank=i==NEW_INTAKE
    return dict(consent=not blank,grantedBy='' if blank else '[ĐẠI_DIỆN_01]',grantedAt='' if blank else '2026-12-03 · Sandbox',
                rev=1,docs={},draft=None,sent=None,request=None,run=None)
SCHEMA="""
        CREATE TABLE IF NOT EXISTS users(login TEXT PRIMARY KEY,role TEXT,scope TEXT,salt TEXT,password TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,login TEXT,expires REAL,active TEXT,context TEXT);
        CREATE TABLE IF NOT EXISTS states(id TEXT PRIMARY KEY,body TEXT);
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,ts TEXT,login TEXT,id TEXT,action TEXT,info TEXT);
        CREATE TABLE IF NOT EXISTS fingerprints(id TEXT PRIMARY KEY,stamp TEXT,metrics TEXT);
        CREATE TABLE IF NOT EXISTS calls(seq INTEGER PRIMARY KEY,ts TEXT,model TEXT,state TEXT,tin INTEGER,tout INTEGER);
        """

def init():
    with LOCK,connect() as db:
        db.executescript(SCHEMA)
        if not db.execute("SELECT count(*) FROM users").fetchone()[0]:
            saved=[]
            for login,role,scope in [('rm','rm','all'),('rm-vpb','rm','chi_vpbank')]+[(x.lower(),'sme',x) for x in ALIASES]:
                salt=secrets.token_hex(16)
                code=secrets.token_urlsafe(10)
                saved.append(f'{login}   {code}')
                db.execute("INSERT INTO users VALUES (?,?,?,?,?)",(login,role,scope,salt,password(code,salt)))
            (settings.PRIVATE/'tai-khoan-demo.txt').write_text('Tài khoản và mật khẩu riêng cho máy này\n'+'\n'.join(saved)+'\n',encoding='utf-8-sig')
        # Idempotent on existing installs. Never rotate existing credentials.
        if NEW_INTAKE in CASES:raise ValueError('Mã tiếp nhận thử trùng hồ sơ nguồn.')
        for login,scope in [('sme1339','SME1339'),(NEW_LOGIN,NEW_INTAKE)]:
            if scope not in CASES and scope!=NEW_INTAKE:continue
            if db.execute('SELECT 1 FROM users WHERE login=?',(login,)).fetchone():continue
            salt=secrets.token_hex(16)
            code=secrets.token_urlsafe(10)
            db.execute("INSERT INTO users VALUES (?,?,?,?,?)",(login,'sme',scope,salt,password(code,salt)))
            with (settings.PRIVATE/'tai-khoan-demo.txt').open('a',encoding='utf8') as account:
                account.write(f'{login}   {code}\n')
        db.executemany("INSERT OR IGNORE INTO states VALUES (?,?)",[(i,dump(default_record(i))) for i in (*CASES,NEW_INTAKE)])
        db.execute("DELETE FROM sessions WHERE expires<?",(time.time(),))
def authorize(u,i):
    if i==NEW_INTAKE and ((u['role']=='rm' and u['scope']=='all') or (u['role']=='sme' and u['scope']==i)):return
    if i not in CASES or not (u['scope']=='all' or u['role']=='sme' and u['scope']==i or u['role']=='rm' and u['scope']==CASES[i]['pham_vi_tu_van']):
        raise HTTPException(404,'Không tìm thấy hồ sơ.')
def signin(login,secret):
    with connect() as db:
        u=db.execute('SELECT * FROM users WHERE login=?',(login,)).fetchone()
        if not u or not hmac.compare_digest(password(secret,u['salt']),u['password']):
            raise HTTPException(401,'Sai thông tin đăng nhập.')
        raw=secrets.token_urlsafe(36)
        db.execute("INSERT INTO sessions VALUES (?,?,?,?,?)",(digest(raw),login,time.time()+8*3600,u['scope'] if u['role']=='sme' else 'SME1091','{}'))
        return raw
def session(token):
    with connect() as db:
        row=db.execute("""SELECT token,users.login,role,scope,active,context FROM sessions JOIN users USING(login)
            WHERE token=? AND expires>?""",(digest(token),time.time())).fetchone()
    if not row:raise HTTPException(401,'Phiên đã hết hạn. Vui lòng đăng nhập.')
    return dict(row)
def get(i):
    with connect() as db:
        return json.loads(db.execute("SELECT body FROM states WHERE id=?",(i,)).fetchone()[0])
def select(u,i):
    authorize(u,i)
    with LOCK,connect() as db:
        db.execute("UPDATE sessions SET active=?,context='{}' WHERE token=?",(i,u['token']))
    u['active']=i
    u['context']='{}'
def ensure(u,i,rev=None,allow_revoked=False):
    authorize(u,i)
    with connect() as db:
        row=db.execute('SELECT active FROM sessions WHERE token=? AND expires>?',(u['token'],time.time())).fetchone()
    if not row or row[0]!=i:raise HTTPException(409,'Đã đổi hồ sơ. Vui lòng mở lại.')
    st=get(i)
    if not allow_revoked and not st['consent']:raise HTTPException(403,'CONSENT_REQUIRED')
    if rev is not None and st['rev']!=rev:raise HTTPException(409,'Hồ sơ đã thay đổi. Hãy tải lại trước khi tiếp tục.')
    if i in CASES:
        sync_adjustments(i,st.get('changes',[]) if st['consent'] else [])
    return st
def audit(db,u,i,action,info=''):
    db.execute('INSERT INTO events(ts,login,id,action,info) VALUES (?,?,?,?,?)',(now(),u['login'],i,action,str(info)[:240]))
def save(u,i,st,action,info=''):
    with connect() as db:write_state(db,u,i,st,action,info)
def write_state(db,u,i,st,action,info=''):
    st['rev']+=1
    if st.get('capacityMemo',{}).get('rev')!=st['rev']:st.pop('capacityMemo',None)
    db.execute('UPDATE states SET body=? WHERE id=?',(dump(st),i))
    db.execute("UPDATE sessions SET context='{}' WHERE active=?",(i,))
    audit(db,u,i,action,info)
def log(u,i,action,info=''):
    with connect() as db:audit(db,u,i,action,info)
def events(i):
    with connect() as db:
        return [dict(r) for r in db.execute('SELECT ts,login,action,info FROM events WHERE id=? ORDER BY seq DESC LIMIT 60',(i,))]
def documents(i,st):
    return [dict(code=x['ma_ho_so'],name=x['ten_ho_so'],state=st['docs'].get(x['ma_ho_so'],x['trang_thai'])) for x in DOCS[i]]
def usage():
    with connect() as db:
        r=db.execute('SELECT count(*) calls,coalesce(sum(tin),0) tokensIn,coalesce(sum(tout),0) tokensOut FROM calls').fetchone()
        return {**dict(r),'limit':settings.budget(),'configured':bool(settings.key()),'model':settings.model()}
# Link a paid request to its turn without searching for the most recent global call.
_call_trace=ContextVar('interview_calls',default=None)

@contextmanager
def trace_calls():
    calls=[]
    token=_call_trace.set(calls)
    try:yield calls
    finally:_call_trace.reset(token)

def reserve(model):
    with LOCK,connect() as db:
        db.execute('BEGIN IMMEDIATE')
        cap=settings.budget()
        if cap is not None and db.execute('SELECT count(*) FROM calls').fetchone()[0]>=cap:return None
        seq=db.execute("INSERT INTO calls(ts,model,state,tin,tout) VALUES(?,?,?,0,0) RETURNING seq",(now(),model,'START')).fetchone()[0]
        if _call_trace.get() is not None:_call_trace.get().append(seq)
        return seq
def finish(seq,status,tin=0,tout=0):
    with connect() as db:db.execute('UPDATE calls SET state=?,tin=?,tout=? WHERE seq=?',(status,tin,tout,seq))

