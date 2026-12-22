from collections import Counter
import os,traceback,tempfile
private=tempfile.TemporaryDirectory()
os.environ.update(VK_PRIVATE=private.name,OPENAI_API_KEY='',VK_CALL_LIMIT='0')
from finance import capacity as cap
from database import store
from finance import engine as e
from intake import readiness
seen=Counter();bad=[];houses=Counter()
for i in e.CASES:
 try:
    st=store.default_record(i)
    # Synthetic offline validation only, never persisted.
    if readiness.needs_intake(i):st['intake']={'status':'reviewed'}
    a=cap.build(i,st)
    assert not a['locked']
    for p in a['plans']:
        assert len(p['cash'])==26 and p['total']==sum(x['total'] for x in p['payments'])
        assert sum(x['principal'] for x in p['payments'])==p['amount']
        assert p['cash'][-1]==a['baseCash'][-1]-p['cost']
        assert p['stress'] is None or p['stress']['minimum']<=p['minimum']
    assert len(a['axes'])==4 and a['rating']['status']=='unavailable'
    assert a['history']['allCount']>=0
    for c in ([seen,houses] if a['legalType']=='Hộ kinh doanh' else [seen]):
        c.update(dict(checked=1,tx=a['history']['allCount'],fit=bool(a['plans']),gap=bool(a['plans'] and a['plans'][0]['dayGap'])))
 except Exception as ex:
    bad.append((i,str(ex)))
    if len(bad)<=3:traceback.print_exc()
print(seen,houses,len(bad),bad[:5])
assert not bad

assert seen['tx']==207902 and seen['checked']==1350
assert houses['tx']==7834 and houses['checked']==50
