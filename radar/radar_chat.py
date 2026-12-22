"""Bind RM questions to the current screened event, never to model-supplied numbers."""
import re
from decimal import Decimal

from fastapi import HTTPException

from chat import chat_locale as lang
from finance import engine
from radar import radar_probes


def wording(vi,en):
    return en if lang.english() else vi


def clarify(vi,en):
    # Stop before computing or saving a different scenario, even if a model
    # selected one of the pre-existing, more general supplier/receipt tools.
    raise HTTPException(422,wording(vi,en))


def week(n):
    if n is None:return wording('không có tuần âm','no negative weeks')
    return wording('tuần ','week ')+str(n)


def amount(n):
    return lang.amount(n) if lang.english() else engine.money(n)


def describe(trial,kind=None):
    if trial['tool']=='without_buffer':
        return wording('Tạm bỏ đệm để tách phần thiếu thực tế','Exclude the buffer for this diagnostic only')
    money=amount(trial['amount'])
    start,end=week(trial['fromWeek']),week(trial['toWeek'])
    if trial['tool'] in ('early_receipt','late_receipt'):
        return wording(f'Dời tổng thu dự báo {money} từ {start} sang {end}, không phí',
                       f'Move all forecast inflows of {money} from {start} to {end} at no cost')
    name=(wording('khoản chi','outflow') if kind=='expense' else wording('khoản thu','inflow'))
    return wording(f'Dời riêng {name} {money} từ {start} sang {end}, không phí',
                   f'Move only the {money} {name} from {start} to {end} at no cost')


def evidence(signal,value,*,detail=False):
    """Only bounded server data and the independently validated review may enter facts."""
    origin=wording('Radar vốn · biến động gần nhất','Cash radar · latest change')
    def add(key,vi,en,v):
        value('radar_'+key,wording(vi,en),v,origin)
    event=[]
    changed=signal.get('sourceChange')
    bank=signal.get('bankChange') or {}
    if signal.get('kind') in ('batch','batch_undo'):
        n=signal['batchCount']
        label=wording('Hoàn tác đợt','Reverted batch') if signal['kind']=='batch_undo' else wording('Cập nhật theo đợt','Updated together')
        event.append(label+' · '+str(n)+wording(' khoản',' entries'))
        deltas=signal.get('batchChanges',[])
        if deltas:
            for x in sorted(deltas,key=lambda x:-abs(x['delta']))[:3]:
                title=wording('Thu','Inflow') if x['kind']=='income' else wording('Chi','Outflow')
                event.append(title+' '+week(x['week'])+' '+('+' if x['delta']>0 else '')+amount(x['delta']))
            if len(deltas)>3:event.append(wording('chỉ hiện biến động lớn nhất','largest changes shown'))
    if changed:
        name=(wording('Dự báo thu','Forecast inflow') if changed['kind']=='income'
              else wording('Dự báo chi','Forecast outflow'))
        delta=changed['delta']
        event.append(' · '.join([name,week(changed['week']),('+' if delta>0 else '')+amount(delta)]))
    elif signal.get('entryKind') in ('income','expense'):
        name=(wording('Khoản thu','Inflow') if signal['entryKind']=='income'
              else wording('Khoản chi','Outflow'))
        if signal['kind']=='undo':name=wording('Hoàn tác · ','Reversed entry · ')+name
        event.append(' · '.join([name,week(signal['week']),amount(signal['amount'])]))
    if bank.get('transactions'):event.append(wording('Thay đổi giao dịch ngân hàng','Bank transactions changed'))
    if bank.get('accounts'):event.append(wording('Thay đổi dữ liệu tài khoản','Bank account data changed'))
    if signal.get('productChange'):
        event.append(wording('Điều khoản sản phẩm cần đối chiếu lại','Recheck changed product terms'))
    add('event','Thay đổi gần nhất','Last change',
        ' · '.join(event) or wording('Dữ liệu tham chiếu đã thay đổi','Reference data changed'))
    if signal['previousNeed'] is None:return
    add('previous','Nhu cầu vốn trước thay đổi','Previous funding need',engine.money(signal['previousNeed']))
    delta=signal['delta']
    add('delta','Chênh lệch nhu cầu vốn','Change in funding need',('+' if delta>0 else '')+engine.money(delta))
    if 'previousFirst' in signal:
        add('previous_first','Tuần âm đầu trước thay đổi','Prior first negative week',week(signal['previousFirst']))
    review=signal.get('autoReview') or {}
    if review.get('status')!='ready':return
    trial=review['trial']
    entry=radar_probes.shiftable(signal)
    add('trial','Giả định của Radar','Radar scenario',describe(trial,entry[0] if entry else None))
    add('trial_need','Vốn cần theo giả định Radar','Funding need in the Radar scenario',engine.money(trial['need']))
    add('trial_first','Tuần âm đầu theo giả định Radar','First negative week in the Radar scenario',week(trial['first']))
    add('trial_duration','Số tuần âm theo giả định Radar','Negative weeks in the Radar scenario',str(trial['negative'])+' tuần')
    add('question','Câu hỏi gợi ý xác minh','Suggested verification question',review['questions']['en' if lang.english() else 'vi'])

    if not detail or 'outlook' not in review:return
    out=review['outlook']
    paths={
        'clear':('Đủ đệm trong kỳ','Buffer covered throughout'),
        'buffer':('Thiếu đệm, không có tuần âm','Below buffer, no negative balance'),
        'recovered':('Dự báo về mức không âm từ ','Projected non-negative balance from '),
        'persistent':('Còn âm đến hết kỳ dự báo','Still negative through the forecast horizon'),
        'repeated':('Dự báo âm trở lại sau lần phục hồi ở ','Negative again after a recovery in '),
        'late_onset':('Chỉ âm vào cuối kỳ, chưa đủ kỳ để đánh giá phục hồi',
                      'Negative only in the last week, recovery unknown'),
    }
    add('path','Diễn biến dự báo','Forecast pattern',
        wording(*paths[review['path']])+(week(out['back']) if out['back'] else ''))
    add('closing','Số dư dự báo cuối kỳ','Forecast closing balance',amount(out['closing']))
    if out['drainWeek']:
        add('drain','Tuần chi vượt thu nhiều nhất đến đáy','Largest weekly net outflow through the trough',
            week(out['drainWeek'])+' · '+amount(out['drain']))
    for n,t in enumerate(review['alternatives'],1):
        # Bind each assumption and its result in one reference to avoid cross-pairing.
        units=wording(' tuần âm',' negative weeks')
        add(f'option_{n}','Giả định độc lập','Independent scenario',
            describe(t,entry[0] if entry else None)+' → '+amount(t['need'])+' · '+str(t['negative'])+units)
    for n,check in enumerate(review['checks'][1:],2):
        add(f'question_{n}',f'Câu xác minh {n}',f'Verification question {n}',check['en' if lang.english() else 'vi'])


_IN=r'\b(?:khoan thu|du bao thu|tien ve|dong tien vao|inflow|receipt|incoming payment|receivable)\b'
_OUT=r'\b(?:khoan chi|du bao chi|tien chi|dong tien ra|chi phi|expense|outflow|outgoing payment)\b'
_EVENT=r'\b(?:moi|vua|nay|do|radar|canh bao|cap nhat|new|recent|added|updated|latest|this|that|alert)\b'
_REFERENCE=(r'\b(?:radar|canh bao|alert|khoan (?:vua|moi|nay|do|tren|da them)|'
            r'(?:new|added|updated|latest|this|that|recent) (?:payment|amount|entry|transaction))\b')
_MOVE=r'\b(?:(?<!thay )(?<!trao )(?<!thoi )doi(?! chieu)|lui|(?<!thoi )gian(?! doan)|hoan|cham|tre|ve muon|chuyen(?! khoan)|mov(?:e[ds]?|ing)|push|postponed|deferred|shift\w*)\b'
_MONEY=re.compile(r'(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(ty|ti|trieu|tr)\b|'
                  r'(?<![\w.,])(\d{1,3}(?:[ ,.\u00a0]\d{3})+|\d+)\s*(?:dong|vnd|d|₫)(?!\w)')
_WEEK=r'\b(?:tuan|t)\s*(?:thu |so )?(\d+)\b'
_TARGET=r'\b(?:sang|den|toi|qua|to|until|into|→|->)\s*(?:(?:tuan|t)\s*(?:thu |so )?)?(\d+)\b'
_DURATION=r'\b(?:\d+|mot|hai|ba|bon|nam|sau|bay|tam|chin|muoi)\s*(?:ngay|tuan)\b'


def exact_currency(z):
    # A source revision can include individual dong. Keep these as an exact
    # local token for matching rather than rounding to chat's million unit.
    if 'forecast' in z and re.search(_MOVE,z) and re.search(_IN+'|'+_OUT,z):
        return re.sub(r'(?<=\d)\s*vnd\b',' dong',z)
    return z


def shift_target(z,days,start,expected,prior):
    """Match the full amount, source week and target before reusing any earlier test."""
    def invalid():
        clarify('Hãy nêu một khoản đúng như cảnh báo, tuần ban đầu và tuần muốn dời tới trong 26 tuần, không phí.',
                'Specify the exact entry in the alert, its starting week and a later week within the 26-week forecast, at no cost.')
    amounts=list(_MONEY.finditer(z))
    if len(amounts)>1:invalid()
    if amounts:
        m=amounts[0]
        given=(int(re.sub(r'\D','',m[3])) if m[3] else
               Decimal(m[1].replace(',','.'))*(10**9 if m[2] in ('ty','ti') else 10**6))
        if given!=expected:invalid()
    z=_MONEY.sub(' ',z)
    z=re.sub(r'\b(?:khong (?:mat |ton |tinh |co )?phi|mien phi|(?:at )?no (?:extra )?(?:cost|fees?)|without (?:a |any )?fees?|free of charge)\b',' ',z)
    if re.search(r'\b(?:phi|fees?|percent|discount|chiet khau|hoac|or|thang|months?)\b|%',z):invalid()
    targets=re.findall(_TARGET,z)
    if len(targets)>1:invalid()
    end=int(targets[0]) if targets else None
    z=re.sub(_TARGET,' ',z)
    starts=re.findall(_WEEK,z)
    if len(starts)>1 or starts and int(starts[0])!=start:invalid()
    z=re.sub(_WEEK,' ',z)
    durations=re.findall(_DURATION,z)
    if len(durations)>1 or re.search(r'\d',re.sub(_DURATION,' ',z)):invalid()
    if durations:
        if not days or days%7 or end is not None and end!=start+days//7:invalid()
        end=start+days//7
    if end is None:end=prior
    if end is None or not start<end<=26:invalid()
    return end


def bind(z,tool,args,last,signal,continuing):
    """Distinguish a Radar drill-down from the standard critical-payment scenario."""
    active=signal and signal['kind']!='baseline'
    review=bool(re.search(r'\b(?:radar|canh bao|alert|ai)\b',z)
                and re.search(r'\b(?:gia dinh|vua thu|kich ban|scenario|tested|assumption|probe)\b',z))
    incoming,outgoing=bool(re.search(_IN,z)),bool(re.search(_OUT,z))
    event=bool(re.search(_EVENT,z))
    motion=bool(re.search(_MOVE,z))
    prior=last.get('radarTo')
    named=bool(re.search(r'\b(?:tuan phuc hoi|recovery tuan|trong yeu|critical|supplier|nha cung cap|ben ban|ben mua|khach (?:hang )?tra|buyer|customer)\b',z))
    single=bool(_MONEY.search(z) or args['week'])
    direct=(re.search(_REFERENCE,z) or event and (incoming or outgoing)
            or active and single and (incoming or outgoing or tool in ('defer','delay')))
    follow=bool(prior and not named and (continuing or tool==last.get('tool') or motion)
                and (args['days'] or re.search(_TARGET,z) or re.search(r'\b(?:vua|just|khoan (?:nay|do)|that (?:payment|entry))\b',z)))
    if review and not single and not args['days']:
        if not active or (signal.get('autoReview') or {}).get('status')!='ready':
            clarify('Chưa có giả định Radar đã kiểm tra cho thay đổi này. Bạn muốn thử khoản nào và dời đến tuần nào?',
                    'No verified Radar scenario is available for this change. Which entry and destination week should I test?')
        return 'forecast',dict(reviewOnly=True)
    if active and not single and not args['days'] and args['rate'] is None:
        # A new topic never inherits a previous simulated delay. In particular
        # asking about the actual change is not another what-if question.
        if re.search(r'\b(?:so sanh|compare)\b',z) and re.search(r'\b(?:thu som|early collection|gian chi|deferred payments)\b',z):
            return 'compare',{}
        if re.search(r'\b(?:what changed|dieu gi (?:da )?thay doi)\b',z):
            return 'forecast',{}
        if re.search(r'\b(?:xac minh|verify|doi chieu|reconcile)\b',z) and re.search(r'\b(?:chung tu|documents|giao dich|transactions)\b',z):
            return 'evidence',{}
    if active and not single and args['days'] and re.search(r'\b(?:tuan phuc hoi|recovery tuan)\b',z) and incoming:
        return 'delay',{}
    if not (motion and direct or follow):
        if active and motion and not named and args['days'] and tool in ('defer','delay'):
            clarify('Bạn muốn dời khoản mới trong cảnh báo hay khoản trong lịch gốc? Hãy nêu số tiền và tuần phát sinh.',
                    'Do you mean the alert entry or a payment on the original schedule? Specify its amount and week.')
        if active and prior and not named and continuing and not single and args['rate'] is None:
            return 'forecast',{}
        return tool,{}
    entry=radar_probes.shiftable(signal) if active else None
    if (not entry or incoming and outgoing or incoming and entry[0]!='income' or outgoing and entry[0]!='expense'):
        clarify('Chưa khớp một khoản có thể dời trong cảnh báo. Hãy kiểm tra loại thu hoặc chi, số tiền và tuần phát sinh.',
                'No matching entry to move in this alert. Check the type of cash flow, amount and original week.')
    kind,start,money=entry
    end=shift_target(z,args['days'],start,money,prior if follow else None)
    args.update(week=start,amount=money//engine.M if money%engine.M==0 else None,days=(end-start)*7,rate=None)
    return ('defer' if kind=='expense' else 'delay'),dict(radarTo=end)


def simulate(f,signal,end):
    try:
        trial=radar_probes.calculate(f,signal,'shift_entry',to_week=end,full=True)
    except ValueError:
        clarify('Khoản này chưa khớp dự báo. Hãy đối chiếu lại lịch thu chi trước khi thử.',
                'The entry does not match the forecast. Reconcile the schedule before testing.')
    trial['description']=describe(trial,radar_probes.shiftable(signal)[0])
    return trial
