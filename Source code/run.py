"""Start the local sandbox, or open its private account/key files on explicit request."""
import argparse
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from urllib.request import urlopen
from pathlib import Path
import settings
from engine import ROOT

def running(url):
    try:
        with urlopen(url+'api/status',timeout=1) as r:
            return b'de-fuste' in r.read(300)
    except OSError:
        return False

def show_login(url):
    for _ in range(30):
        if running(url):
            webbrowser.open(url)
            return
        time.sleep(.4)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8719)
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--accounts',action='store_true')
    parser.add_argument('--settings',action='store_true')
    args=parser.parse_args()
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    import store
    store.init()
    account=settings.PRIVATE/'tai-khoan-demo.txt'
    private=settings.PRIVATE/'.env'
    if not private.exists():
        private.write_text('OPENAI_API_KEY=\nOPENAI_MODEL=gpt-6.2-sol\nVK_CALL_LIMIT=6\n',encoding='utf-8')
    if args.settings or args.accounts:
        subprocess.Popen(['notepad.exe',str(private if args.settings else account)])
        return
    url=f'http://127.0.0.1:{args.port}/'
    print('De Fuste ·',url,flush=True)
    if not args.no_browser:
        subprocess.Popen(['notepad.exe',str(account)])
    if running(url):
        if not args.no_browser:webbrowser.open(url)
        return
    if not args.no_browser:threading.Thread(target=show_login,args=(url,),daemon=True).start()
    import uvicorn
    uvicorn.run('app:app',host='127.0.0.1',port=args.port,access_log=False,log_level='warning')

if __name__=='__main__':
    main()

