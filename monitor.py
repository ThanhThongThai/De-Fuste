"""Screen the read-only casebook. Queue opt-in reviews only after a committed change."""
import json
from pathlib import Path
import logging
import engine as e
import store,journey,interview,radar_ai
from fastapi import HTTPException

_last=None
failed=False
SYSTEM={'login':'auto'}
# Keep the original financial fingerprint stable when adding non-financial metadata.
FINANCIAL_SOURCES=('CASES','WEEKS','DOCS','AR','AP','ORDERS','MONTH')
def signature():
    def stamp(path):
        if not path.exists():return None
        stat=path.stat()
        return stat.st_mtime_ns,stat.st_size,stat.st_ino
    return (stamp(e.DATA),stamp(Path(str(e.DATA)+'-wal')))

def screen(i,st):
    """Consent and intake gates apply to the background monitor as well as the UI."""
    if i not in e.CASES or not st.get('consent') or interview.locked(i,st):
        return None
    return e.screen_cash(i,st.get('changes',()))

def signal(i,st):
    """Small RM projection. Old alerts without a trustworthy comparison have no delta."""
    now=screen(i,st)
    if not now:return None
    alert=st.get('alert') or {}
    event=alert.get('radar') or {}
    before=event.get('previousNeed') if event.get('need')==now['need'] else None
    result=dict(**now,kind=event.get('kind','source' if alert else 'baseline'),
                week=event.get('week'),amount=event.get('amount'),entryKind=event.get('entryKind'),
                when=alert.get('when'),previousNeed=before,
                delta=now['need']-before if before is not None else None)
    if before is not None and event.get('ticket'):
        result['autoReview']=radar_ai.view(st)
    if before is not None and event.get('sourceChange'):
        result['sourceChange']=event['sourceChange']
    return result

def weekly_change(i,previous):
    """Describe one comparable forecast edit, never infer a transaction or payer."""
    if any(previous['CASES'][i][field]!=e.CASES[i][field] for field in
           ('tien_kha_dung_vnd','chi_phi_van_hanh_thang_vnd')):
        return None
    found=None
    for old,new in zip(previous['WEEKS'][i],e.WEEKS[i],strict=True):
        if any(old[k]!=new[k] for k in ('tuan','ngay_bat_dau','ngay_ket_thuc')):return None
        for kind,field in (('income','thu_ky_vong_vnd'),('expense','chi_ky_vong_vnd')):
            delta=int(new[field])-int(old[field])
            if not delta:continue
            if found:return None
            found=dict(kind=kind,week=int(new['tuan']),delta=delta)
    return found

def invalidate_result(i,st,reason,previous,kind='source',entry=None,*,prior_screen=None,source_change=None):
    """Only screen the new cash path. Never rerun advice, approval or delivery."""
    board=(st.get('run') or {}).get('board') or {}
    st['limits']=None if st.get('thread') else board.get('limits',st.get('limits'))
    st.update(thread=[],request=None,run=None,financials=None,draft=None,sent=None,
              alert=dict(reason=reason,when=store.now(),seen=False))
    current=screen(i,st)
    if current:
        event=dict(kind=kind,previousNeed=previous,need=current['need'])
        if entry:
            event.update(week=entry['week'],amount=entry['amount']*e.M,entryKind=entry['kind'])
        if source_change:event['sourceChange']=source_change
        st['alert']['radar']=event
        radar_ai.prepare(i,st,prior_screen,current)
    journey.discard(case=i)

def adjust(u,i,st,kind,week,amount):
    changes=list(st.get('changes',[]))
    old=changes.copy()
    if kind=='undo':
        if not changes:raise HTTPException(409,'Chưa có điều chỉnh để hoàn tác.')
        x=changes.pop()
        prefix='Hoàn tác · '
    else:
        if not week or not amount:raise ValueError('Cần chọn tuần và số tiền.')
        if len(changes)>=100:raise ValueError('Đã đạt giới hạn 100 điều chỉnh. Hãy hoàn tác trước.')
        x=dict(kind=kind,week=week,amount=amount)
        changes.append(x)
        prefix=''
    desc=prefix+('Thêm thu' if x['kind']=='income' else 'Thêm chi')+f" tuần {x['week']} · "+e.money(x['amount']*e.M)
    previous=screen(i,st)
    if not previous:raise HTTPException(409,'Chưa thể rà soát dòng tiền của hồ sơ này.')
    try:
        e.ADJUSTMENTS[i]=st['changes']=changes
        e.invalidate()
        invalidate_result(i,st,desc,previous['need'],kind,x,prior_screen=previous)
        with store.connect() as db:
            store.write_state(db,u,i,st,'Cập nhật dữ liệu · chờ phân tích',desc)
    except Exception:
        e.ADJUSTMENTS[i]=old
        e.forget_screen(i)
        e.invalidate()
        raise
    radar_ai.schedule(i,st)

def reload_snapshot(start=False):
    global _last,failed
    with store.LOCK:
        try:
            sig=signature()
            if not start and _last==sig and not failed:return True
            data=e.load_snapshot()
            if signature()!=sig:raise ValueError('Source changed while reading')
            if set(data['CASES'])!=set(e.CASES) or set(data['PRODUCTS'])!=set(e.PRODUCTS):
                raise ValueError('Unexpected IDs')
            for i,row in data['CASES'].items():
                if any(row[k]!=e.CASES[i][k] for k in ('pham_vi_tu_van','ngay_danh_gia','case_id')):
                    raise ValueError('Scope or reporting period changed')
                if [int(r['tuan']) for r in data['WEEKS'][i]]!=list(range(1,27)):
                    raise ValueError('Bad forecast length')
                if any(int(r[k])<0 for r in data['WEEKS'][i] for k in ('thu_ky_vong_vnd','chi_ky_vong_vnd')):
                    raise ValueError('Invalid forecast')
            prev={k:getattr(e,k).copy() for k in e.TABLES}
            adjustments=e.ADJUSTMENTS.copy()
            try:
                with store.connect() as db:
                    states={r['id']:json.loads(r['body']) for r in db.execute('SELECT * FROM states')}
                    known={r['id']:r for r in db.execute('SELECT * FROM fingerprints')}
                    e.ADJUSTMENTS.clear()
                    e.ADJUSTMENTS.update({i:s['changes'] for i,s in states.items() if s.get('consent') and s.get('changes')})
                    # Keep the previous local screen, never a client-supplied estimate.
                    # At startup the file may have changed while the service was down.
                    before={}
                    if not start:
                        for i in e.CASES:
                            if i in known and (prior_screen:=screen(i,states[i])):
                                before[i]=prior_screen
                    e.install(data)
                    products=store.digest(store.dump(e.PRODUCTS))
                    updates=[]
                    changed=[]
                    for i in e.CASES:
                        st=states[i]
                        if not st['consent']:continue
                        screen(i,st)
                        inputs=[products]+[data[k].get(i,[]) for k in FINANCIAL_SOURCES]
                        digest=store.digest(store.dump(inputs))
                        prior=known.get(i)
                        if prior and prior['stamp']==digest:continue
                        # 4.4.0 appended the VPBank account-presence flag. Migrate either
                        # old value only if the underlying financial inputs are identical.
                        migrated=prior and any(prior['stamp']==store.digest(store.dump(inputs+[link]))
                                               for link in ([],True))
                        if prior and not migrated:
                            prior_data=(st.get('alert') or {}).get('radar') or st.get('financials') or {}
                            old=before.get(i)
                            invalidate_result(i,st,'Dữ liệu nguồn SQLite đã thay đổi',
                                              (old or prior_data).get('need'),prior_screen=old,
                                              source_change=weekly_change(i,prev) if old else None)
                            store.write_state(db,SYSTEM,i,st,'Dữ liệu thay đổi','SQLite · chờ phân tích')
                            changed.append(i)
                        updates.append((i,digest,'{}'))
                    db.executemany('INSERT OR REPLACE INTO fingerprints VALUES (?,?,?)',updates)
            except Exception:
                e.ADJUSTMENTS.clear()
                e.ADJUSTMENTS.update(adjustments)
                e.install(prev)
                raise
            _last=sig
            failed=False
            for i in changed:radar_ai.schedule(i,states[i])
            return True
        except Exception as exc:
            if not failed:logging.warning('Source refresh suspended (%s)',type(exc).__name__)
            failed=True
            return False

def require_current():
    if not reload_snapshot():
        raise HTTPException(503,'Nguồn dữ liệu đang thay đổi hoặc không hợp lệ. Tạm dừng xử lý đến khi đọc lại thành công.')
