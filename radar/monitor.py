"""Screen the read-only casebook. Queue opt-in reviews only after a committed change."""
import json
from datetime import timedelta
from pathlib import Path
import logging
from finance import engine as e
from database import store
from agents import journey
from intake import interview
from radar import radar_ai
from fastapi import HTTPException

_last=None
failed=False
SYSTEM={'login':'auto'}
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

def signal(i,st,*,context=False):
    """Small RM projection. Old alerts without a trustworthy comparison have no delta."""
    now=screen(i,st)
    if not now:return None
    alert=st.get('alert') or {}
    if context and not alert:
        saved=st.get('radarContext') or {}
        if (saved.get('radar') or {}).get('need')==now['need']:
            alert=saved
    event=alert.get('radar') or {}
    before=event.get('previousNeed') if event.get('need')==now['need'] else None
    result=dict(**now,kind=event.get('kind','source' if alert else 'baseline'),
                week=event.get('week'),amount=event.get('amount'),entryKind=event.get('entryKind'),
                when=alert.get('when'),previousNeed=before,
                delta=now['need']-before if before is not None else None)
    if before is not None and event.get('ticket'):
        result['autoReview']=radar_ai.view(st)
    if event.get('need')==now['need']:
        for field in ('previousFirst','sourceChange','bankChange','productChange','batchCount','editedCount','batchChanges'):
            if field in event:result[field]=event[field]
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

def invalidate_result(i,st,reason,previous,kind='source',entry=None,*,prior_screen=None,
                      source_change=None,bank_change=None,product_change=False,discard=True,estimate=None):
    """Only screen the new cash path. Never rerun advice, approval or delivery."""
    board=(st.get('run') or {}).get('board') or {}
    st['limits']=None if st.get('thread') else board.get('limits',st.get('limits'))
    st.pop('radarContext',None)
    st.update(thread=[],request=None,run=None,financials=None,draft=None,sent=None,
              alert=dict(reason=reason,when=store.now(),seen=False))
    current=screen(i,st) if estimate is None else estimate
    if current:
        event=dict(kind=kind,previousNeed=previous,need=current['need'])
        if prior_screen:event['previousFirst']=prior_screen['first']
        if entry:
            event.update(week=entry['week'],amount=entry['amount']*e.M,entryKind=entry['kind'])
        if source_change:event['sourceChange']=source_change
        if bank_change:event['bankChange']=bank_change
        if product_change:event['productChange']=True
        st['alert']['radar']=event
        radar_ai.prepare(i,st,prior_screen,current)
    if discard:journey.discard(case=i)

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

def validate_source(data):
    """The dated, contiguous 26-week period is part of every comparison."""
    if set(data['CASES'])!=set(e.CASES) or set(data['PRODUCTS'])!=set(e.PRODUCTS):
        raise ValueError('Unexpected IDs')
    for i,row in data['CASES'].items():
        if any(row[k]!=e.CASES[i][k] for k in ('pham_vi_tu_van','ngay_danh_gia','case_id')):
            raise ValueError('Scope or reporting period changed')
        # An unknown date stays unknown. A supplied date must be a real
        # calendar day, not something to silently normalize into another week.
        dated=[row['ngay_chi_trong_yeu'],row['ngay_thu_vu_du_kien']]
        dated.extend(x['d'] for k in ('AP','AR','ORDERS') for x in data[k].get(i,()))
        if any(d and e.DAY(d).isoformat()!=d for d in dated):
            raise ValueError('Invalid cash event date')
        weeks=data['WEEKS'][i]
        if len(weeks)!=26:raise ValueError('Bad forecast length')
        start=e.DAY(row['ngay_danh_gia'])
        for n,week in enumerate(weeks,1):
            end=start+timedelta(days=6)
            if (int(week['tuan'])!=n or week['ngay_bat_dau']!=start.isoformat()
                    or week['ngay_ket_thuc']!=end.isoformat()):
                raise ValueError('Invalid forecast period')
            if any(int(week[k])<0 for k in ('thu_ky_vong_vnd','chi_ky_vong_vnd')):
                raise ValueError('Invalid forecast')
            start=end+timedelta(days=1)

def product_stamp(case):
    """Ignore editorial fields. Keep all quote, eligibility and pricing inputs."""
    metadata={'ghi_chu_nguon','url_tham_chieu','mo_ta'}
    products={code:{k:v for k,v in p.items() if k not in metadata}
              for code,p in e.PRODUCTS.items() if e.in_scope(case,p)}
    return store.digest(store.dump(products))

def fingerprint_changes(prior,inputs,digest,legacy_products,metrics):
    """Upgrade verifiable old baselines without invalidating saved advice."""
    if not prior:return False,None,False
    financial=prior['stamp']!=digest
    if financial:
        # Old versions included all products and sometimes a VPBank presence flag.
        legacy=[legacy_products]+inputs
        financial=not any(prior['stamp']==store.digest(store.dump(legacy+tail))
                          for tail in ([],[True],[[]]))
    saved=json.loads(prior['metrics'] or '{}')
    # A previously unmonitored source has no comparable history. Its first
    # observation establishes a baseline without manufacturing an event.
    bank=None
    if 'bank' in saved:
        flags={k:saved['bank'][k]!=v for k,v in metrics['bank'].items()}
        if any(flags.values()):bank=flags
    product='products' in saved and saved['products']!=metrics['products']
    return financial,bank,product

def reload_snapshot(start=False):
    global _last,failed
    with store.LOCK:
        try:
            sig=signature()
            if not start and _last==sig and not failed:return True
            data=e.load_snapshot(include_bank=True)
            if signature()!=sig:raise ValueError('Source changed while reading')
            validate_source(data)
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
                    legacy_products=store.digest(store.dump(e.PRODUCTS))
                    products={}
                    updates=[]
                    changed=[]
                    for i in e.CASES:
                        st=states[i]
                        if not st['consent']:continue
                        screen(i,st)
                        scope=e.CASES[i]['pham_vi_tu_van']
                        if scope not in products:products[scope]=product_stamp(e.CASES[i])
                        metrics=dict(products=products[scope],bank=data['BANK'][i])
                        encoded=store.dump(metrics)
                        inputs=[data[k].get(i,[]) for k in FINANCIAL_SOURCES]
                        digest=store.digest(store.dump(inputs))
                        prior=known.get(i)
                        if prior and prior['stamp']==digest and prior['metrics']==encoded:continue
                        financial,bank,product=fingerprint_changes(prior,inputs,digest,legacy_products,metrics)
                        if financial or bank or (product and (st.get('run') or st.get('draft') or st.get('sent'))):
                            prior_data=(st.get('alert') or {}).get('radar') or st.get('financials') or {}
                            old=before.get(i)
                            invalidate_result(i,st,'Dữ liệu nguồn SQLite đã thay đổi',
                                              (old or prior_data).get('need'),prior_screen=old,
                                              source_change=weekly_change(i,prev) if old else None,
                                              bank_change=bank,product_change=product)
                            store.write_state(db,SYSTEM,i,st,'Dữ liệu thay đổi','SQLite · chờ phân tích')
                            changed.append(i)
                        elif product:
                            # Fence in-flight quotes but never replace an unread cash
                            # signal with a product-only edit on an unanalysed case.
                            journey.discard(case=i)
                            store.write_state(db,SYSTEM,i,st,'Điều kiện sản phẩm đã thay đổi')
                        updates.append((i,digest,encoded))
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
