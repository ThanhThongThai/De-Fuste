"""Only mutate private copies of the reference dataset. No external model calls."""
from contextlib import closing
import json
import shutil
import sqlite3

import pytest

from test_review import act, sandbox
from test_live_conversation import production
from finance import engine
from radar import monitor
from database import store

CASE='SME1091'
BASE=4_035_000_000


@pytest.fixture
def source(sandbox,monkeypatch,tmp_path):
    path=tmp_path/'isolated.sqlite'
    shutil.copyfile(engine.DATA,path)
    monkeypatch.setattr(engine,'DATA',path)
    assert monitor.reload_snapshot(start=True)
    with closing(sqlite3.connect(path)) as db:
        yield db,production(sandbox('rm'))


def test_bank_evidence_is_scoped_and_never_added_to_cash_twice(source,sandbox):
    db,rm=source
    other=store.get('SME0009')
    with db:
        db.execute("""INSERT INTO bank_transactions
            SELECT 'private-test-id',sme_id,account_id,ngay,'ghi_no','300000000',loai,
                   'private-counterparty','private-memo',trang_thai,kenh
            FROM bank_transactions WHERE sme_id=? LIMIT 1""",(CASE,))
    assert monitor.reload_snapshot()
    row=rm.get('/api/current').json()
    s=row['signal']
    assert row['alert'] and s['bankChange']==dict(accounts=False,transactions=True)
    assert (s['need'],s['previousNeed'],s['delta'],s['previousFirst'])==(BASE,BASE,0,3)
    assert not s.get('autoReview') and not s.get('sourceChange')
    assert 'bankChange' not in production(sandbox('sme1091')).get('/api/current').text
    with store.connect() as private:
        metrics=private.execute('SELECT metrics FROM fingerprints WHERE id=?',(CASE,)).fetchone()[0]
    assert 'private-' not in metrics+store.dump(row)+store.dump(store.get(CASE))
    assert len(json.loads(metrics)['bank']['transactions'])==64
    with db:
        db.execute('UPDATE bank_accounts SET so_du_kha_dung_vnd=so_du_kha_dung_vnd-300000000 WHERE sme_id=?',(CASE,))
    assert monitor.reload_snapshot()
    s=rm.get('/api/current').json()['signal']
    assert s['bankChange']==dict(accounts=True,transactions=False)
    assert s['delta']==0 and s['need']==BASE
    with db:
        db.execute("UPDATE bank_transactions SET so_tien_vnd='250000000' WHERE txn_id='private-test-id'")
        db.execute("UPDATE weekly_cashflow_forecast SET chi_ky_vong_vnd=chi_ky_vong_vnd+250000000 WHERE sme_id=? AND tuan='4'",(CASE,))
    assert monitor.reload_snapshot()
    current=rm.get('/api/current').json()
    s=current['signal']
    assert s['bankChange']==dict(accounts=False,transactions=True)
    assert s['sourceChange']==dict(kind='expense',week=4,delta=250_000_000)
    assert s['delta']==250_000_000 and s['need']==BASE+250_000_000
    assert monitor.reload_snapshot(start=True)
    assert store.get(CASE)['rev']==current['rev'] and store.get('SME0009')==other
    assert store.usage()['calls']==0


def test_catalog_comments_preserve_approved_advice_and_terms_respect_scope(source):
    db,rm=source
    assert act(rm,'review',live=False).is_success
    assert act(rm,'draft').is_success
    assert act(rm,'decision',action='approve',checked=True).is_success
    before=store.get(CASE)
    with db:
        db.execute("UPDATE financing_products SET ghi_chu_nguon='reworded' WHERE ma_san_pham='P-VPB-FACT'")
    assert monitor.reload_snapshot()
    assert store.get(CASE)==before
    assert not any(r['alert'] for r in rm.get('/api/portfolio?group=all').json())
    with db:
        db.execute("UPDATE financing_products SET phi_khoan_vay_pct='0.00998' WHERE ma_san_pham='P-MB-WC'")
    assert monitor.reload_snapshot()
    assert store.get(CASE)==before  # VPBank-only scope
    assert not any(r['alert'] for r in rm.get('/api/portfolio?group=all').json())
    with db:
        db.execute("UPDATE financing_products SET phi_khoan_vay_pct='0.00997' WHERE ma_san_pham='P-VPB-FACT'")
    assert monitor.reload_snapshot()
    row=rm.get('/api/current').json()
    assert not row['draft'] and not row['run'] and row['alert']
    assert row['signal']['productChange'] and row['signal']['delta']==0
    assert store.get(CASE)['reviews']==before['reviews']
    assert [r['id'] for r in rm.get('/api/portfolio?group=all').json() if r['alert']]==[CASE]


def test_impossible_date_fails_closed_then_recovers_without_false_event(source):
    db,rm=source
    old=store.get(CASE)
    start=engine.WEEKS[CASE][3]['ngay_bat_dau']
    sql="UPDATE weekly_cashflow_forecast SET ngay_bat_dau=? WHERE sme_id=? AND tuan='4'"
    with db:db.execute(sql,('2026-99-99',CASE))
    assert not monitor.reload_snapshot()
    assert not rm.get('/api/status').json()['ready']
    assert store.get(CASE)==old and engine.WEEKS[CASE][3]['ngay_bat_dau']==start
    with db:db.execute(sql,(start,CASE))
    assert monitor.reload_snapshot()
    assert rm.get('/api/status').json()['ready']
    assert store.get(CASE)==old


def test_context_requires_matching_current_forecast_and_opt_in():
    st=store.default_record(CASE)
    saved=dict(when='earlier',radar=dict(kind='source',need=BASE,previousNeed=BASE-100_000_000,
                                        previousFirst=3,bankChange=dict(accounts=True,transactions=False)))
    st['radarContext']=saved
    assert monitor.signal(CASE,st)['kind']=='baseline'
    assert monitor.signal(CASE,st,context=True)['bankChange']['accounts']
    saved['radar']['need']+=1
    assert monitor.signal(CASE,st,context=True)['kind']=='baseline'
    monitor.invalidate_result(CASE,st,'test',BASE)
    assert 'radarContext' not in st
    st['consent']=False
    assert monitor.signal(CASE,st,context=True) is None


def test_undated_receipt_stays_unknown_and_bad_source_dates_are_rejected():
    data={k:getattr(engine,k).copy() for k in engine.TABLES}
    data['AR'][CASE]=[dict(d=None,v=200_000_000,ok=False)]
    monitor.validate_source(data)
    assert data['AR'][CASE][0]['d'] is None
    data['AR'][CASE][0]['d']='2026-02-29'
    with pytest.raises(ValueError):monitor.validate_source(data)
    data['AR'][CASE][0]['d']='2026-02-28'
    data['WEEKS'][CASE]=[w.copy() for w in data['WEEKS'][CASE]]
    data['WEEKS'][CASE][3]['ngay_ket_thuc']=data['WEEKS'][CASE][4]['ngay_ket_thuc']
    with pytest.raises(ValueError):monitor.validate_source(data)


def test_bank_evidence_order_duplicate_ids_deleted_rows_and_ownership():
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript("""
            CREATE TABLE bank_accounts(sme_id,account_id,ngay_dau_ky,ngay_sao_ke,loai_tien,
                ty_gia_quy_doi_minh_hoa,so_du_dau_ky_vnd,so_du_so_sach_vnd,
                so_du_kha_dung_vnd,giao_dich_cho_xu_ly_vnd);
            INSERT INTO bank_accounts VALUES ('a','acc1','','2026-12-03','VND','','','750','750','0');
            INSERT INTO bank_accounts VALUES ('b','acc2','','2026-12-03','USD','25400','','2','2','0');
            CREATE TABLE bank_transactions(sme_id,txn_id,account_id,ngay,huong,so_tien_vnd,
                loai,doi_tac,trang_thai);
        """)
        def snapshot():
            return engine.bank_fingerprints(db,['a','b'])
        def insert(txn):
            db.execute("""INSERT INTO bank_transactions VALUES
                ('a',?,'acc1','2026-12-02','ghi_no','250','expense','private','thanh_cong')""",(txn,))
        insert('first')
        one=snapshot()
        insert('second')
        two=snapshot()
        assert two['a']!=one['a'] and two['b']==one['b']
        db.execute("DELETE FROM bank_transactions WHERE txn_id='first'")
        insert('first')
        assert snapshot()==two
        db.execute("DELETE FROM bank_transactions WHERE txn_id='second'")
        assert snapshot()==one
        insert('first')
        with pytest.raises(ValueError):snapshot()
        db.execute("DELETE FROM bank_transactions")
        assert snapshot()['a']['transactions'] is None
        insert('first')
        for sql in ("UPDATE bank_transactions SET account_id='acc2'",
                    "UPDATE bank_transactions SET ngay='2026-02-30'",
                    "UPDATE bank_transactions SET so_tien_vnd='-250'",
                    "UPDATE bank_accounts SET account_id='acc2'",
                    "UPDATE bank_accounts SET loai_tien=''",
                    "UPDATE bank_accounts SET ty_gia_quy_doi_minh_hoa='-100'"):
            db.execute("SAVEPOINT malformed")
            db.execute(sql)
            with pytest.raises(ValueError):snapshot()
            db.execute("ROLLBACK TO malformed")
            db.execute("RELEASE malformed")
            assert snapshot()==one
