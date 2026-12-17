import csv
from pathlib import Path
import pytest
from engine import *
from rules import evaluate,in_scope

def sample(file):
    with (Path(__file__).parent/file).open(encoding="utf-8-sig") as fp:return list(csv.DictReader(fp))
cash=sample('practice_t1_cashflow.csv')
eligible=sample('practice_t1_eligibility.csv')
@pytest.mark.parametrize("r",cash)
def test_cash(r):
    f=summary(r['case_id'])
    assert (f['minimum'],f['low'],f['first'])==(int(r['so_du_thap_nhat_vnd']),int(r['tuan_so_du_thap_nhat']),int(r['tuan_am_dau_tien'] or 0) or None)
@pytest.mark.parametrize('r',eligible)
def test_eligibility_and_reason(r):
    c=CASES[r['case_id']]
    p=PRODUCTS[r['ma_san_pham']]
    assert in_scope(c,p)
    assert evaluate(c,p,False)==(int(r['phu_hop']),r['ly_do'])

def test_every_case():
    assert len(CASES)==1350 and len(PRODUCTS)==25
    expected={(r['case_id'],r['ma_san_pham']) for r in eligible}
    assert expected=={(r['case_id'],p['ma_san_pham']) for r in cash for p in PRODUCTS.values() if in_scope(CASES[r['case_id']],p)}
    for i,c in CASES.items():
        a=analysis(i)
        assert len(a['cash'])==26
        assert len(a['products'])==sum(in_scope(c,p) for p in PRODUCTS.values())
        for p in a['products']:
            assert in_scope(c,PRODUCTS[p['code']])
            if not p['ok']:assert not p['amount'] and p['conditions']
        if a['best']:
            p=a['best']
            assert p['ok'] and p['amount']==a['need'] and 0<p['days']<=p['daysMax'] and p['cost']>=0 and not a['loss']
        if not a['need'] or a['loss']:assert not a['best']
        assert a['vp']
def test_examples():
    a=analysis('SME0009')
    assert a['best']['code']=='P-MB-WC' and not a['source'] and a['comparison']
    assert a['vp']['cost']==275650334
    b=analysis('SME1091')
    assert b['conflict'] and b['count']==10 and b['best']['code']=='P-VPB-FACT'
    assert b['need']==4035*M and b['first']==3 and b['negative']==8
    assert early_plan('SME1091',2000*M,100)['total']==70643082
    assert scenario('SME1091','short',70)['cash'][-1]==801949000
    assert scenario('SME1091','delay',2)['negative']==10
    assert analysis('SME0007')['loss']
    assert analysis('SME1333')['best']['code']=='P-VPB-OD-HDDT'
    assert not analysis('SME0024')['need']
    assert scenario('SME0009','extend',30)['need']==4806*M
    with pytest.raises(ValueError):forecast(0,[],[],30*M)

def test_fee_can_breach_buffer_despite_timing_and_amount():
    f=analysis('SME1333')
    p=f['best']
    assert p['fit'] and p['cost']==3844142
    assert p['reserve']==dict(minimum=29659858,week=24,gap=340142)
    assert '340.142' in f['decision'] and 'Chưa chốt' in f['decision']
    assert analysis('SME1091')['best']['reserve']['gap']==0
