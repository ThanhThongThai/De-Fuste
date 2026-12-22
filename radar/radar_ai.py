"""Optional RM-only event reviews. Model calls never hold the case lock."""
import asyncio
import json
import logging
import queue
import time

from finance import engine
from intake import interview
from radar import radar_inbox
import settings
from database import store

# Only committed events enter this process's queue. Never sweep old alerts on
# startup. The private ledger deduplicates across sessions and process restarts.
_jobs = queue.Queue()
_TIMEOUT = 180
_SYSTEM = {'login':'auto'}
_ACTION = 'Radar AI'
_REJECTIONS = frozenset(('tool','format','timing','effect','path','questions'))


def limit():
    try:
        value=int(settings.setting('VK_RADAR_AI_LIMIT','0'))
        return value if 2<=value<=100 else 0
    except (ValueError, OSError):
        return 0


def enabled():
    try:
        if not limit():return False
        cap=settings.budget()
        return (cap is None or cap>=2) and bool(settings.key())
    except (ValueError,OSError):
        return False


def trigger(previous,current):
    if bool(previous['need'])!=bool(current['need']):return 'crossing'
    if previous['first']!=current['first']:return 'onset'
    if abs(current['need']-previous['need'])>=100*engine.M:return 'amount'
    return None


def prepare(i,st,previous,current):
    """Only fresh material changes with a known comparison can incur cost."""
    event=st['alert']['radar']
    if (not previous or event['kind'] in ('undo','batch_undo') or not enabled()
            or not st['consent'] or interview.locked(i,st)):
        return
    if not trigger(previous,current):return
    event['previousFirst']=previous['first']
    event['ticket']=store.digest(store.dump([i,st['rev'],event]))


def change(st):
    return (radar_inbox.latest(st) or {}).get('radar') or {}


def schedule(i,st):
    """Fail closed on storage/limit issues, without rolling back the RM's edit."""
    ticket=change(st).get('ticket')
    if not ticket:return
    try:
        with store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('''CREATE TABLE IF NOT EXISTS radar_checks(
                ticket TEXT PRIMARY KEY, created DOUBLE PRECISION, status TEXT, output TEXT)''')
            used=db.execute('SELECT COUNT(*) FROM radar_checks').fetchone()[0]
            cap=settings.budget()
            if (used+1)*2>limit() or (cap is not None and
                    db.execute('SELECT COUNT(*) FROM calls').fetchone()[0]+2>cap):
                return
            now=time.time()
            row=db.execute('''INSERT INTO radar_checks VALUES(?,?,?,?)
                ON CONFLICT(ticket) DO NOTHING RETURNING ticket''',(ticket,now,'pending','')).fetchone()
            if not row:return
            store.audit(db,_SYSTEM,i,_ACTION,'queued')
        _jobs.put_nowait((settings.PRIVATE,i,ticket,now))
    except Exception as exc:
        logging.warning('Radar scheduling skipped (%s)',type(exc).__name__)


def view(st):
    """Just read the side result. Opening or refreshing Radar cannot start AI."""
    ticket=change(st).get('ticket')
    if not ticket:return None
    try:
        with store.connect() as db:
            row=db.execute('SELECT * FROM radar_checks WHERE ticket=?',(ticket,)).fetchone()
        if not row:return dict(status='budget')
        if row['status']=='ready':return dict(status='ready',**json.loads(row['output']))
        if row['status'] in _REJECTIONS:
            return dict(status='unavailable',reason=row['status'])
        if row['status']=='pending' and time.time()-row['created']<_TIMEOUT:
            return dict(status='pending')
        return dict(status='unavailable')
    except Exception:
        return dict(status='unavailable')


def discard(st):
    """Keep the spent slot, remove the visible annotation on withdrawal."""
    ticket=change(st).get('ticket')
    if ticket:
        try:
            with store.connect() as db:
                db.execute("UPDATE radar_checks SET status='withdrawn',output='' WHERE ticket=?",(ticket,))
        except Exception as exc:
            logging.warning('Radar output cleanup unavailable (%s)',type(exc).__name__)


def _snapshot(i,ticket,created):
    from radar import monitor
    if not enabled() or time.time()-created>=_TIMEOUT:return None
    monitor.require_current()
    st=store.get(i)
    event=change(st)
    if event.get('ticket')!=ticket or not st.get('consent') or interview.locked(i,st):return None
    f=engine._projection(i,st.get('changes',()))
    f['open']=engine.profile(i)['open']
    if f['need']!=event['need']:return None
    return f,event


def _review(i,ticket,created):
    from radar import radar_probes as probes
    with store.LOCK:
        snapshot=_snapshot(i,ticket,created)
        if not snapshot:return None
        f,event=snapshot
        payload=probes.context(f,event)
    chosen=probes.choose(f,event,payload)
    if chosen.get('mode')=='FORMAT':raise probes.ReviewRejected('tool')
    if chosen.get('mode')!='GPT':return None
    trials=probes.compare(f,event,chosen['tool'])
    with store.LOCK:
        if not _snapshot(i,ticket,created):return None
    answer=probes.interpret(payload,trials)
    if answer.get('mode')!='GPT':return None
    review=dict(trial=trials[0],alternatives=trials[1:],timing=answer['timing'],effect=answer['effect'],
                outlook=probes.outlook(f),path=answer['path'],checks=answer['checks'],
                previousFirst=event['previousFirst'],questions=answer['questions'])
    if event['kind']=='batch':
        review['batchStartWeek']=payload['event']['week']
    return review


def run_next():
    from radar.radar_probes import ReviewRejected
    try:private,i,ticket,created=_jobs.get_nowait()
    except queue.Empty:return
    if private!=settings.PRIVATE:return
    result=None
    rejection=None
    with store.trace_calls() as calls:
        try:
            result=_review(i,ticket,created)
        except ReviewRejected as exc:
            if exc.args and exc.args[0] in _REJECTIONS:rejection=exc.args[0]
        except Exception as exc:
            logging.warning('Radar check withheld (%s)',type(exc).__name__)
    with store.LOCK:
        if result and not _snapshot(i,ticket,created):result=None
        with store.connect() as db:
            status='ready' if result else 'unavailable'
            db.execute("UPDATE radar_checks SET status=?,output=? WHERE ticket=? AND status='pending'",
                       (rejection or status,store.dump(result) if result else '',ticket))
            detail=result['trial']['tool'] if result else rejection
            label=f'{status} {detail}' if detail else status
            store.audit(db,_SYSTEM,i,_ACTION,f"{label} · API {','.join(map(str,calls))}")


async def worker():
    while True:
        if _jobs.empty():
            await asyncio.sleep(.4)
            continue
        try:await asyncio.to_thread(run_next)
        except Exception as exc:
            logging.warning('Radar worker skipped event (%s)',type(exc).__name__)
