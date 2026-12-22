"""Two RMs can independently read the same change and ask about it after review."""
import json
import pytest
from test_review import act, sandbox
from test_proactive_radar import CASE, BASE, login, change, current, portfolio
from test_radar_ai import live
from database import store
from radar import radar_ai, radar_probes
from finance import engine


def updates(client):
    result=client.get('/api/updates?group=demo&notify=true')
    assert result.is_success
    return result.json()


def test_read_is_account_local_and_financially_inert(login):
    a,b,second,owner=map(login,('rm','rm-vpb','rm','sme1091'))
    change(a)
    rev=current(a)['rev']
    for rm in (a,b,second):
        assert updates(rm)['unread']==[CASE]
        assert rm.get('/api/updates?group=demo').json()==updates(rm)['versions']
    assert owner.get('/api/updates?notify=true').status_code==403
    assert act(owner,'ack').status_code==403
    with store.connect() as db:
        db.execute('UPDATE sessions SET context=? WHERE login=?',('{"desk":{"topic":"forecast"}}','rm-vpb'))
    assert act(a,'ack').json()['rev']==rev
    assert updates(a)['unread']==updates(second)['unread']==[]
    assert current(second)['alert']['seen']
    assert act(second,'ack').status_code==409
    assert updates(b)['unread']==[CASE] and not current(b)['alert']['seen']
    assert current(b)['rev']==rev and portfolio(b)[CASE]['waiting']
    with store.connect() as db:
        assert json.loads(db.execute('SELECT context FROM sessions WHERE login=?',('rm-vpb',)).fetchone()[0])['desk']
    assert act(b,'ack').is_success
    change(b,amount=50)
    assert a.post('/api/ack',json=dict(id=CASE,rev=rev)).status_code==409
    assert updates(a)['unread']==updates(b)['unread']==[CASE]
    assert 'seenBy' not in json.dumps(current(a))


def test_context_survives_analysis_until_next_event_or_consent_change(live):
    a,b,owner,calls=live
    signal=change(a)
    analyzed=act(a,'review',live=False).json()
    assert analyzed['signal']['kind']=='baseline' and not analyzed['alert']
    assert analyzed['radarContext']==signal
    assert updates(b)['unread']==[CASE] and updates(a)['unread']==[]
    assert portfolio(b)[CASE]['signal']==signal
    radar_ai.run_next()
    saved=current(a)['radarContext']
    assert saved['autoReview']['trial']['need']==BASE and saved['previousFirst']==3
    assert current(b)['signal']==saved and not current(b)['alert']['seen']
    assert act(b,'ack').json()['radarContext']==saved
    assert 'radarContext' not in current(owner)
    assert act(a,'review',live=False).json()['radarContext']==saved
    assert len(calls)==2
    assert act(owner,'consent',give=False).is_success
    assert CASE not in updates(b)['versions']
    assert 'radarContext' not in store.get(CASE)
    with store.connect() as db:
        assert db.execute('SELECT output FROM radar_checks').fetchone()[0]==''
    assert act(owner,'consent',give=True).is_success
    assert 'radarContext' not in current(a)


def test_new_event_replaces_old_context(login):
    a=login('rm')
    change(a)
    assert act(a,'review',live=False).json()['radarContext']['week']==4
    signal=change(a,week=6,amount=150)
    assert 'radarContext' not in current(a)
    assert signal['week']==6 and signal['previousNeed']==4_335_000_000
    assert act(a,'review',live=False).json()['radarContext']==signal


@pytest.mark.parametrize('kind',['expense','source'])
def test_exact_week_shift_is_a_single_reversible_cash_movement(kind):
    f=engine.compute_forecast(CASE)
    original=f['cash'].copy()
    f['expense'][3]+=300_000_000
    event=dict(kind='expense',week=4,amount=300_000_000)
    if kind=='source':
        event=dict(kind='source',sourceChange=dict(kind='expense',week=4,delta=300_000_000))
    trial=radar_probes.calculate(f,event,'shift_entry',to_week=6,full=True)
    assert trial['need']==BASE and trial['first']==3 and trial['negative']==8
    assert trial['cash']==[v-(300_000_000 if w>=6 else 0) for w,v in enumerate(original,1)]
    assert f['cash']==original
    if kind=='expense':
        auto=radar_probes.calculate(f,event,'shift_entry')
        assert all(trial[k]==v for k,v in auto.items())
    for target in (0,4,3,27,6.5,False):
        with pytest.raises(ValueError):
            radar_probes.calculate(f,event,'shift_entry',to_week=target)
    for invalid in (dict(kind='undo',week=4,amount=300_000_000),
                    dict(kind='source',sourceChange=dict(kind='income',week=4,delta=-1)),
                    dict(kind='source'),dict(kind='expense',week=26,amount=500)):
        assert radar_probes.shiftable(invalid) is None
        with pytest.raises(ValueError):radar_probes.calculate(f,invalid,'shift_entry',to_week=6)
