"""Per-RM read receipts and the latest comparable event, private to this case."""
from fastapi import HTTPException

from database import store


def latest(st):
    return st.get('alert') or st.get('radarContext')


def unread(u,st):
    event=latest(st)
    # Preserve the historical meaning of alerts already closed on older versions.
    return bool(event and not event.get('seen') and u['login'] not in event.get('seenBy',()))


def mark_read(u,st):
    if unread(u,st):
        latest(st).setdefault('seenBy',[]).append(u['login'])


def on_analysis(u,st):
    """Keep one event across follow-ups. A new input or withdrawal removes it."""
    if st.get('alert'):
        st['radarContext']=st.pop('alert')
    if u:mark_read(u,st)


def alert_view(u,st):
    event=latest(st)
    if not event or (not st.get('alert') and not unread(u,st)):return None
    return dict(when=event['when'],reason=event['reason'],seen=not unread(u,st))


def acknowledge(u,i,st):
    """Under the case lock. Reading is not a financial edit or chat reset."""
    if not unread(u,st):raise HTTPException(409,'Không có cảnh báo mới.')
    previous=store.dump(st)
    mark_read(u,st)
    with store.connect() as db:
        result=db.execute('UPDATE states SET body=? WHERE id=? AND body=?',(store.dump(st),i,previous))
        if result.rowcount!=1:raise HTTPException(409,'Hồ sơ đã thay đổi. Hãy tải lại trước khi tiếp tục.')
        store.audit(db,u,i,'Đã xem biến động dự báo')
