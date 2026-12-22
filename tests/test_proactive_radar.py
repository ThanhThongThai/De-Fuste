"""Proactive RM screening, isolated from the customer store and live models."""
from contextlib import closing
import shutil
import sqlite3

import pytest

# Set the disposable application environment before importing production modules.
from test_review import act, sandbox
from test_live_conversation import production
from agents import agent
from finance import engine
from radar import monitor
from database import store


CASE = "SME1091"
BASE = 4_035_000_000


@pytest.fixture
def login(sandbox, monkeypatch):
    def no_charges(*args, **kwargs):
        pytest.fail("Screening must never reserve a model call")

    monkeypatch.setattr(store, "reserve", no_charges)
    return lambda name: production(sandbox(name))


def portfolio(client, group="demo"):
    response = client.get("/api/portfolio", params={"group": group})
    assert response.is_success
    return {row["id"]: row for row in response.json()}


def current(client):
    response = client.get("/api/current")
    assert response.is_success
    return response.json()


def change(client, kind="expense", week=4, amount=300):
    params = {} if kind == "undo" else {"week": week, "amount": amount}
    response = act(client, "adjust", kind=kind, **params)
    assert response.is_success
    case = response.json()
    assert case["pendingAnalysis"] and case["alert"]["seen"] is False
    assert not case["run"] and not case["draft"] and "need" not in case
    return case["signal"]


def test_portfolio_screens_without_creating_an_analysis(login, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Screening cannot start the advisory workflow")

    for name in ("choose_tool", "plan", "review", "search_options"):
        monkeypatch.setattr(agent, name, forbidden)
    rm = login("rm")
    before = store.get(CASE)
    rows = portfolio(rm, "all")
    assert len(rows) == 1_350
    assert all(r["need"] is None and not r["cash"] for r in rows.values())
    assert all(r.get("signal") for r in rows.values())
    assert rows["SME0007"]["signal"]["cat"] == "loss"
    assert rows["SME0024"]["signal"]["need"] == 0
    row = rows[CASE]
    assert row["cat"] == "pending" and not row["alert"] and not row["waiting"]
    signal = row["signal"]
    assert signal == current(rm)["signal"] == portfolio(rm)[CASE]["signal"]
    assert signal["kind"] == "baseline" and signal["previousNeed"] is signal["delta"] is None
    assert (signal["asof"], signal["cat"], signal["first"], signal["negative"]) == (
        "2026-12-03", "soon", 3, 8)
    assert (signal["deficit"], signal["buffer"], signal["need"]) == (
        3_157_704_000, 877_044_000, BASE)
    assert not {"cash", "products", "board", "draft", "decision"}.intersection(signal)
    assert act(rm, "draft").status_code == 409
    assert act(rm, "analysis/restore").status_code == 409
    assert store.get(CASE) == before


def test_adjustment_reaches_other_rm_before_review_and_invalidates_approval(login):
    rm, observer, owner = map(login, ("rm", "rm-vpb", "sme1091"))
    assert act(rm, "review", live=False).json()["need"] == BASE
    assert act(rm, "draft").is_success
    approved = act(rm, "decision", action="approve", checked=True).json()
    assert approved["draft"]["status"] == "approved"
    signal = change(rm)
    assert signal["kind"] == "expense" and signal["when"]
    assert (signal["week"], signal["amount"]) == (4, 300_000_000)
    assert (signal["previousNeed"], signal["need"], signal["delta"]) == (
        BASE, 4_335_000_000, 300_000_000)
    row = portfolio(observer)[CASE]
    assert row["alert"] and row["waiting"] and row["need"] is None
    assert row["signal"] == current(observer)["signal"] == signal
    assert observer.get("/api/updates?group=demo").json()[CASE] == row["rev"]
    stale = {"id": CASE, "rev": approved["rev"], "action": "send"}
    assert rm.post("/api/decision", json=stale).status_code == 409
    assert act(rm, "decision", action="send").status_code == 409
    assert act(rm, "analysis/restore").status_code == 409
    assert act(observer, "ack").is_success
    seen = portfolio(observer)[CASE]
    assert not seen["alert"] and not seen["waiting"] and seen["signal"] == signal
    # A different RM still has work to read, even if the first RM has acknowledged.
    assert portfolio(rm)[CASE]["alert"] and portfolio(rm)[CASE]["waiting"]
    assert act(rm, "draft").status_code == 409
    customer = current(owner)
    assert customer["pendingAnalysis"] and not customer.get("sent")
    assert not {"alert", "signal", "changes", "need"}.intersection(customer)
    recalculated = act(rm, "review", live=False).json()
    assert recalculated["need"] == signal["need"]
    assert recalculated["signal"]["kind"] == "baseline" and not recalculated["alert"]
    assert not current(owner).get("signal") and not current(owner).get("sent")
    undo = change(rm, "undo")
    assert (undo["kind"], undo["previousNeed"], undo["need"], undo["delta"]) == (
        "undo", 4_335_000_000, BASE, -300_000_000)
    assert act(rm, "review", live=False).json()["need"] == BASE
    assert not store.usage()["calls"]


def test_consecutive_changes_compare_actual_troughs_without_any_saved_run(login):
    rm = login("rm")
    late = change(rm, week=26)
    assert (late["previousNeed"], late["need"], late["delta"]) == (BASE, BASE, 0)
    raised = change(rm)
    lower = change(rm, "income", amount=50)
    assert (lower["previousNeed"], lower["need"], lower["delta"]) == (
        raised["need"], 4_285_000_000, -50_000_000)
    assert change(rm, "undo")["need"] == raised["need"]
    assert not store.get(CASE).get("reviews")


def test_review_refreshes_another_workers_stale_cache_after_adjustment_and_undo(login):
    editor, reviewer = login("rm"), login("rm-vpb")
    for kind, expected in (("expense", 4_335_000_000), ("undo", BASE)):
        previous = store.get(CASE).get("changes", [])
        assert change(editor, kind)["need"] == expected
        # Another server shares the state store, but still holds its older in-memory inputs.
        engine.ADJUSTMENTS[CASE] = previous
        engine.invalidate()
        engine.summary(CASE)
        engine.analysis(CASE)
        row = portfolio(reviewer)[CASE]
        assert row["signal"]["need"] == expected
        response = reviewer.post("/api/review", json={"id": CASE, "rev": row["rev"], "live": False})
        assert response.is_success
        saved = response.json()
        assert saved["need"] == saved["signal"]["need"] == expected
        assert engine.summary(CASE)["need"] == engine.analysis(CASE)["need"] == expected


def test_zero_to_buffer_gap_is_not_a_negative_balance(login):
    rm = login("rm")
    assert rm.post("/api/open", json={"id": "SME0024"}).is_success
    signal = change(rm, week=1, amount=1_500)
    # Minimum remains positive at 50,232,000, below the 149,793,000 buffer.
    assert signal["first"] is None and signal["negative"] == signal["deficit"] == 0
    assert (signal["previousNeed"], signal["need"], signal["delta"]) == (0, 100_000_000, 100_000_000)
    assert change(rm, "undo")["need"] == 0


def test_signal_respects_role_scope_consent_and_intake_gate(login):
    rm, scoped, owner = map(login, ("rm", "rm-vpb", "sme1091"))
    assert owner.get("/api/portfolio").status_code == 403
    assert act(owner, "adjust", kind="expense", week=4, amount=300).status_code == 403
    assert set(portfolio(scoped)) == {CASE, "SME1339"}
    assert scoped.post("/api/open", json={"id": "SME0009"}).status_code == 404
    assert portfolio(scoped)["SME1339"]["signal"]["need"] == 279_000_000
    assert act(login('sme1339'),'v6/interview',action='start',checked=True,live=True).is_success
    assert not portfolio(scoped)["SME1339"].get("signal")
    for key in ("SME1339", store.NEW_INTAKE):
        locked = scoped if key == "SME1339" else rm
        assert locked.post("/api/open", json={"id": key}).is_success
        assert not current(locked).get("signal")
        assert act(locked, "adjust", kind="expense", week=4, amount=300).status_code == 409
    assert rm.post("/api/open", json={"id": CASE}).is_success
    change(rm)
    assert act(owner, "consent", give=False).is_success
    assert CASE not in portfolio(rm) and CASE not in portfolio(scoped)
    assert not current(rm).get("signal")
    assert act(owner, "consent", give=True).is_success
    row = portfolio(rm)[CASE]
    assert not row["alert"] and row["signal"]["need"] == BASE
    assert row["signal"]["previousNeed"] is None and row["signal"]["kind"] == "baseline"


def test_source_change_reuses_adjustments_and_invalid_data_fails_closed(login, monkeypatch, tmp_path):
    path = tmp_path / "radar-copy.sqlite"
    shutil.copyfile(engine.DATA, path)
    monkeypatch.setattr(engine, "DATA", path)
    assert monitor.reload_snapshot(start=True)
    rm = login("rm")
    before = change(rm, amount=100)
    other = portfolio(rm)["SME0009"]
    with closing(sqlite3.connect(path)) as db:
        with db:
            db.execute("UPDATE weekly_cashflow_forecast SET chi_ky_vong_vnd=chi_ky_vong_vnd+300000000 "
                       "WHERE sme_id='SME1091' AND cast(tuan AS int)=4")
        assert monitor.reload_snapshot()
        row = portfolio(rm)[CASE]
        signal = row["signal"]
        assert row["alert"] and row["waiting"] and signal["kind"] == "source"
        assert (signal["previousNeed"], signal["need"], signal["delta"]) == (
            before["need"], 4_435_000_000, 300_000_000)
        assert portfolio(rm)["SME0009"] == other
        assert monitor.reload_snapshot(start=True)
        assert portfolio(rm)[CASE] == row
        with db:
            db.execute("DELETE FROM weekly_cashflow_forecast WHERE sme_id='SME1091' AND cast(tuan AS int)=4")
        assert not monitor.reload_snapshot(start=True)
        assert rm.get("/api/portfolio").status_code == 503
        assert rm.get("/api/current").status_code == 503
        assert store.get(CASE)["rev"] == row["rev"]


def test_startup_change_without_prior_review_does_not_guess_a_delta(login, monkeypatch, tmp_path):
    path = tmp_path / "startup-copy.sqlite"
    shutil.copyfile(engine.DATA, path)
    monkeypatch.setattr(engine, "DATA", path)
    assert monitor.reload_snapshot(start=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("UPDATE weekly_cashflow_forecast SET chi_ky_vong_vnd=chi_ky_vong_vnd+300000000 "
                   "WHERE sme_id='SME1091' AND cast(tuan AS int)=4")
    # The service was stopped. Only the source fingerprint survived, not a prior analysis.
    assert monitor.reload_snapshot(start=True)
    rm = login("rm")
    row = portfolio(rm)[CASE]
    signal = row["signal"]
    assert row["alert"] and signal["kind"] == "source" and signal["need"] == 4_335_000_000
    assert signal["previousNeed"] is signal["delta"] is None
    assert signal["amount"] is signal["week"] is None
