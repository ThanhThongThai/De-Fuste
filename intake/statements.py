"""Request-bound preview receipts. An unconfirmed preview never enters a case."""
import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from threading import BoundedSemaphore
import time
from fastapi import HTTPException
from intake.statement_reader import LIMIT

_SECRET=secrets.token_bytes(32)
_workers=BoundedSemaphore(2)

def allowed(u,st):
    data=st.get('intake') or {}
    if u['role']!='sme':raise HTTPException(403,'Chỉ chủ hồ sơ được chia sẻ sao kê.')
    if not st.get('consent') or data.get('status') not in ('active','ready') or data.get('follow'):
        raise HTTPException(409,'Hãy mở phỏng vấn và hoàn tất câu hỏi của chuyên viên trước khi chia sẻ sao kê.')

def read(raw,kind):
    if not raw or kind not in ('csv','xlsx','pdf'):raise ValueError('Chỉ nhận CSV, XLSX và PDF có lớp chữ.')
    if len(raw)>LIMIT:raise HTTPException(413,'Tệp vượt giới hạn 2 MB.')
    if not _workers.acquire(False):raise HTTPException(429,'Bộ đọc đang bận, vui lòng thử lại sau.')
    try:
        env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','TEMP','TMP','SYSTEMDRIVE','LANG')}
        try:
            proc=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).with_name('statement_reader.py')),kind],
                input=raw,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=12,
                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
            data=json.loads(proc.stdout)
        except (OSError,ValueError,subprocess.SubprocessError):
            raise ValueError('Bộ đọc không hoàn tất. Thử kỳ ngắn hơn hoặc CSV.') from None
        if 'error' in data:raise ValueError(data['error'])
        return data['summary']
    finally:_workers.release()

def mac(u,i,st,content):
    context=[u['token'],i,st['rev'],st['intake'].get('session'),content]
    return hmac.new(_SECRET,json.dumps(context).encode(),hashlib.sha256).hexdigest()

def receipt(u,i,st,summary):
    payload=base64.urlsafe_b64encode(json.dumps([time.time()+300,summary]).encode()).decode()
    return mac(u,i,st,payload)+'.'+payload

def unlock(u,i,st,token):
    allowed(u,st)
    sig,_,payload=token.partition('.')
    if not token.isascii() or not hmac.compare_digest(sig,mac(u,i,st,payload)):
        raise HTTPException(409,'Bản xem trước không thuộc phiên hiện tại. Hãy chọn lại tệp.')
    expiry,summary=json.loads(base64.urlsafe_b64decode(payload))
    if expiry<time.time():raise HTTPException(409,'Bản xem trước đã hết hạn. Vui lòng chọn lại.')
    return summary
