import pytest
from finance.engine import *
from finance.rules import in_scope

def test_every_case():
    assert len(CASES)==1350 and len(PRODUCTS)==25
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
    assert (a['first'], a['negative'], a['minimum'], a['buffer'], a['need']) == (
        4, 17, -4_959_512_000, 345_848_000, 5_306_000_000)
    assert (a['best']['cost'], a['vp']['code'], a['vp']['cost']) == (238_232_132, 'P-VPB-REV', 275_650_334)
    b=analysis('SME1091')
    assert b['conflict'] and b['count']==10 and b['best']['code']=='P-VPB-FACT'
    assert b['need']==4035*M and b['first']==3 and b['negative']==8
    assert early_plan('SME1091',2000*M,100)['total']==70643082
    assert scenario('SME1091','short',70)['cash'][-1]==801949000
    assert scenario('SME1091','delay',2)['negative']==10
    loss = analysis('SME0007')
    assert loss['loss'] and not loss['best']
    assert (loss['first'], loss['negative'], loss['minimum'], loss['need']) == (
        4, 23, -3_076_525_000, 3_349_000_000)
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
