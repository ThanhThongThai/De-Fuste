"""Opt-in smoke checks against the real Responses API. Never prints a key or a prompt."""
import argparse
from fastapi.testclient import TestClient
import app,store,settings

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--calls',type=int,choices=range(1,7),required=True)
    p.add_argument('--offset',type=int,default=0,choices=range(6))
    args=p.parse_args()
    if not settings.key():
        print('NO_KEY')
        return 2
    accounts=(settings.PRIVATE/'tai-khoan-demo.txt').read_text(encoding='utf-8-sig').splitlines()[1:]
    secrets=dict(s.split() for s in accounts)
    tasks=[('rm','SME1091','review',''),('rm','SME0009','chat','Nguồn trả nợ cần xác minh gì?'),
           ('rm','SME0007','review',''),('rm','SME1333','review',''),
           ('rm','SME1091','chat','Nếu chỉ thu được 70% thì sao?'),('sme1091','SME1091','chat','Vì sao tuần 4 thiếu tiền?')]
    c=TestClient(app.app,headers={'x-von-kip':'1'})
    for name,i,endpoint,q in tasks[args.offset:args.offset+args.calls]:
        if store.usage()['calls']>=min(settings.budget(),6):
            print('LIMIT')
            return 2
        assert c.post('/api/login',json={'login':name,'secret':secrets[name]}).is_success
        try:
            f=c.post('/api/open',json={'id':i}).json()
            if not f.get('consent') or (endpoint=='review' and f.get('draft')):
                print('Skipped existing workflow',i)
                continue
            args2={'id':i,'rev':f['rev'],'live':True}
            if q:args2['question']=q
            r=c.post('/api/'+endpoint,json=args2)
            if not r.is_success:
                print('App error',r.status_code)
                return 1
            result=r.json()['run'] if endpoint=='review' else r.json()
            print(i,endpoint,result['mode'],result.get('model'),result.get('tool'),store.usage(),flush=True)
            if result['mode']!='GPT':return 1
            if i=='SME0007':assert 'Chưa nên vay' in result['decision']
            if i=='SME1091' and q:assert ('801.949.000' if name=='rm' else '3.157.704.000') in result['text']
        finally:
            c.post('/api/logout')
    return 0

if __name__=='__main__':raise SystemExit(main())

