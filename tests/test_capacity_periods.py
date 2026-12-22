"""BR-10b. Exercise the production endpoint against a disposable SME0009 record."""
import pytest

from finance import capacity
from database import store
from test_exchange import pair
from test_live_conversation import production
from test_review import act, sandbox


CASE = 'SME0009'
PRODUCT = 'P-MB-WC'
MESSAGE = 'Số kỳ chia đều gốc phải là số nguyên từ 1 đến 6.'


@pytest.fixture
def rm(sandbox):
    return production(pair(sandbox, CASE)[0])


@pytest.mark.parametrize('save', [False, True], ids=['calculate', 'save'])
def test_reject_invalid_periods_before_calculation_or_save(rm, monkeypatch, save):
    before = store.get(CASE)
    monkeypatch.setattr(capacity, 'build', lambda *a, **kw: pytest.fail('invalid periods reached calculation'))
    for value in (0, 7, '', None, 1.5, -1, True, '6'):
        r = act(rm, 'capacity', terms={'product': PRODUCT, 'periods': value}, save=save)
        assert r.status_code == 422, value
        assert r.json() == {'field': 'terms.periods', 'detail': MESSAGE}, value
        assert store.get(CASE) == before


def test_periods_message_only_for_that_field(rm):
    r = act(rm, 'capacity', terms={'periods': 1, 'shock': 101})
    assert r.status_code == 422
    assert r.json() == {'detail': 'Dữ liệu không đúng định dạng.'}


@pytest.mark.parametrize('count,charges', [
    (1, [238_232_132]),
    (6, [74_074_667, 27_610_583, 22_088_466, 15_813_334, 11_044_233, 5_522_117]),
])
def test_periods_boundaries_keep_sme0009_schedule(rm, count, charges):
    before = store.get(CASE)
    # Omitting the optional field still loads the original one-period scenario.
    default = act(rm, 'capacity', terms={}).json()['plans'][0]
    assert (default['code'], default['periods'], default['amount']) == (PRODUCT, 1, 5_306_000_000)
    terms = {k: default[k] for k in ('amount', 'draw', 'repay')}
    r = act(rm, 'capacity', terms=dict(terms, product=PRODUCT, periods=count))
    assert r.status_code == 200
    result = r.json()
    plan = result['plans'][0]
    rows = plan['payments']
    assert plan['code'] == PRODUCT and plan['periods'] == len(rows) == count
    assert [x['day'] for x in rows] == [
        '2027-01-03', '2027-01-25', '2027-02-16', '2027-03-09', '2027-03-31', '2027-04-22'
    ][-count:]
    assert [x['principal'] for x in rows] == ([5_306_000_000] if count == 1 else [884_333_333]*5 + [884_333_335])
    assert sum(x['principal'] for x in rows) == plan['amount'] == default['amount']
    assert [x['interest'] + x['fee'] for x in rows] == charges
    assert rows[0]['fee'] > 0 and all(x['fee'] == 0 for x in rows[1:])
    assert sum(x['total'] for x in rows) == plan['total'] == plan['amount'] + sum(charges)
    assert not result['saved'] and store.get(CASE) == before
