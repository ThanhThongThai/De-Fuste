"""Track changes to the read-only casebook. This module never enables paid calls."""
import json
from pathlib import Path
import logging
import engine as e
import store,journey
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

def invalidate_result(i,st,reason):
    """Changing inputs invalidates the snapshot. No tool call or new review here."""
    board=(st.get('run') or {}).get('board') or {}
    st['limits']=None if st.get('thread') else board.get('limits',st.get('limits'))
    st.update(thread=[],request=None,run=None,financials=None,draft=None,sent=None,
              alert=dict(reason=reason,when=store.now(),seen=False))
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
    try:
        e.ADJUSTMENTS[i]=st['changes']=changes
        e.invalidate()
        invalidate_result(i,st,desc)
        with store.connect() as db:
            store.write_state(db,u,i,st,'Cập nhật dữ liệu · chờ phân tích',desc)
    except Exception:
        e.ADJUSTMENTS[i]=old
        e.invalidate()
        raise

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
                    e.install(data)
                    products=store.digest(store.dump(e.PRODUCTS))
                    updates=[]
                    for i in e.CASES:
                        st=states[i]
                        if not st['consent']:continue
                        inputs=[products]+[data[k].get(i,[]) for k in FINANCIAL_SOURCES]
                        digest=store.digest(store.dump(inputs))
                        prior=known.get(i)
                        if prior and prior['stamp']==digest:continue
                        # 4.4.0 appended the VPBank account-presence flag. Migrate either
                        # old value only if the underlying financial inputs are identical.
                        migrated=prior and any(prior['stamp']==store.digest(store.dump(inputs+[link]))
                                               for link in ([],True))
                        if prior and not migrated:
                            invalidate_result(i,st,'Dữ liệu nguồn SQLite đã thay đổi')
                            store.write_state(db,SYSTEM,i,st,'Dữ liệu thay đổi','SQLite · chờ phân tích')
                        updates.append((i,digest,'{}'))
                    db.executemany('INSERT OR REPLACE INTO fingerprints VALUES (?,?,?)',updates)
            except Exception:
                e.ADJUSTMENTS.clear()
                e.ADJUSTMENTS.update(adjustments)
                e.install(prev)
                raise
            _last=sig
            failed=False
            return True
        except Exception as exc:
            if not failed:logging.warning('Source refresh suspended (%s)',type(exc).__name__)
            failed=True
            return False

def require_current():
    if not reload_snapshot():
        raise HTTPException(503,'Nguồn dữ liệu đang thay đổi hoặc không hợp lệ. Tạm dừng xử lý đến khi đọc lại thành công.')
