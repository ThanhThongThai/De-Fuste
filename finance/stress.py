"""Stress one weekly inflow, operating costs and funding terms on the same 26-week ledger."""
from itertools import combinations
from finance import engine
from finance import advisor

HORIZON = 26
MAX_DELAY = 13
MAX_COST = 30
TERMS = ('due', 'refused', 'owner', 'late')
PARAMETERS = dict(type='object', additionalProperties=False, properties={
    'week': dict(type='integer', minimum=0, maximum=HORIZON),
    'delay': dict(type='integer', minimum=0, maximum=MAX_DELAY),
    'collect': dict(type='integer', minimum=0, maximum=100),
    'expense': dict(type='integer', minimum=0, maximum=MAX_COST),
    'failure': dict(type='string', enum=['none', *TERMS, 'all']),
}, required=['week','delay','collect','expense','failure'])
FUNCTIONS = [dict(type='function',name='stress_cashflow',strict=True,parameters=PARAMETERS,
                  description='Tính lại dòng tiền 26 tuần với một biến động thu, tăng chi và điều kiện vốn thay đổi.')]
RULES = """Chọn một tuần trong window.weeks. Chỉ tác động lên tổng thu còn lại của tuần đó.
delay là số tuần chậm (0–13), collect là % thực thu (0–100), expense là % tăng chi gốc
mỗi tuần (0–30). failure thuộc window.failures, none giữ điều kiện vốn, due mất giãn chi,
refused mất thu sớm, owner thiếu vốn chủ, late vốn vay về chậm một tuần, all mất tất cả.
Nếu collect=0 thì delay=0. Nếu chỉ có tuần 0, đặt delay=0, collect=100. Phải có cú sốc.
sensitive là tuần mà chậm thu một tuần gây số dư thấp nhất, peak là tuần còn phải thu nhiều nhất.
Đây là giả định để kiểm tra, không phải xác suất. Chỉ chọn tham số, không tự tính tiền."""
FOLLOW = """Bạn kiểm tra phương án vốn cho chuyên viên. Công cụ đã chạy phép thử first.
Đọc observation và thresholds. breached là đã hụt đệm. firstDelay và firstExpense là mức đầu tiên
gây hụt đệm khi thay đổi riêng từng yếu tố. minCollect là tỷ lệ thu tối thiểu để giữ đệm.
Nếu đã hụt, thử tách nguyên nhân hoặc tìm giới hạn nhẹ hơn. Nếu còn đủ, kết hợp một rủi ro khác
có căn cứ. Ưu tiên kiểm tra mốc làm thay đổi kết luận. Gọi stress_cashflow đúng một lần với
tham số KHÁC first, không kết luận tín dụng. """ + RULES


def scenario(week, delay=0, collect=100, expense=0, failure='none'):
    return dict(week=week, delay=delay, collect=collect, expense=expense, failure=failure)


def check(params, window):
    if type(params) is not dict or set(params) != set(PARAMETERS['required']):
        raise ValueError('Thiếu hoặc thừa tham số.')
    for key in ('week','delay','collect','expense'):
        v = params[key]
        if type(v) is not int or not 0 <= v <= PARAMETERS['properties'][key]['maximum']:
            raise ValueError('Tham số ngoài giới hạn.')
    if params['week'] not in window['weeks'] or params['failure'] not in window['failures']:
        raise ValueError('Giả định không áp dụng được.')
    if (params['collect']==0 and params['delay']) or (not params['week'] and
            (params['delay'] or params['collect']!=100)) or params == scenario(params['week']):
        raise ValueError('Phép thử không có tác động hoặc mâu thuẫn.')
    return params


def validate_call(call, payload):
    params = check(call, payload['window'])
    if same_test(params, payload['first']):
        raise ValueError('Phép thử trùng.')
    return dict(params=params)


def same_test(a,b):
    # No receipt within the horizon has the same effect as zero collection.
    def signature(p):
        d,c,w = p['delay'],p['collect'],p['week']
        if w+d>HORIZON or not c:d=c=0
        return (w if d or c<100 else 0, d,c,p['expense'],p['failure'])
    return signature(a)==signature(b)


def rounded_percent(amount, percent):
    return (amount*percent+50)//100


def summary(cash, buffer):
    low = min(cash)
    return dict(minimum=low, week=cash.index(low)+1, deficit=max(0,-low),
                gap=max(0,buffer-low), negative=sum(v<0 for v in cash),
                first=next((n for n,v in enumerate(cash,1) if v<0),None),
                breach=next((n for n,v in enumerate(cash,1) if v<buffer),None))


class Ledger:
    """A request-local copy. All calculations use integer VND. Never write source rows."""
    def __init__(self, f, board, option=None):
        self.buffer = f['buffer']
        self.original = list(f['flow'])
        self.expense = list(f['expense'])
        self.back = f['back']
        self.option = x = option if option is not None else next(iter(board['options']),{})
        self.cash = list(x.get('cash',f['cash']))
        self.due, self.end = board['due'],board['end']
        self.early = engine.week_of(f['id'], x['earlyDate']) if x.get('face') else None
        self.draw = engine.week_of(f['id'], x['draw']) if x.get('debt') else None
        self.terms = [key for key,field in zip(TERMS,('shift','face','owner','debt')) if x.get(field)]
        self.base = summary(self.cash,self.buffer)
        self.extra = {}
        self.window = self._window()

    def amount(self, week, refused=False):
        if not week:return 0
        # Face has already been moved to its early receipt week, net of the discount.
        prepaid = self.option.get('face',0) if week==self.back and not refused else 0
        return max(0, self.original[week-1]-prepaid)

    def _window(self):
        weeks = [w for w in range(1,HORIZON+1) if self.amount(w)>0] or [0]
        failures = ['none',*self.terms] + (['all'] if len(self.terms)>1 else [])
        peak = max(weeks,key=self.amount)
        sensitive = min(weeks,key=lambda w:self.cash[w-1]-self.amount(w))
        return dict(weeks=weeks,failures=failures,peak=peak,sensitive=sensitive,
                    recovery=self.back if self.back in weeks else None,
                    firstBreach=self.base['breach'], firstNegative=self.base['first'])

    def costs(self, pct):
        if pct not in self.extra:
            total = 0
            increases = []
            for v in self.expense:
                total += rounded_percent(v,pct)
                increases.append(total)
            self.extra[pct] = increases
        return self.extra[pct]

    def simulate(self, params, *, curve=False):
        p = params
        week, delay = p['week'],p['delay']
        failed = self.terms if p['failure']=='all' else p['failure'].split('+')
        x = self.option
        amount = self.amount(week,'refused' in failed)
        received = rounded_percent(amount,p['collect'])
        extra = self.costs(p['expense'])
        values=[]
        for n,base in enumerate(self.cash,1):
            v = base-extra[n-1]
            if 'due' in failed and x.get('shift') and self.due<=n<self.end:v-=x['shift']
            if 'owner' in failed:v-=x.get('owner',0)
            if 'late' in failed and n==self.draw:v-=x['debt']
            if 'refused' in failed and self.early and n>=self.early:
                v -= x['face']-x['cut']
                if n>=self.back:v+=x['face']
            # Remove once at the original date. Credit once when actually received.
            if week and n>=week:
                v-=amount
                if n>=week+delay:v+=received
            values.append(v)
        result = summary(values,self.buffer)
        result.update(params=p, amount=amount, received=received if week+delay<=HORIZON else 0,
                      beyond=bool(received and week+delay>HORIZON),
                      extra=extra[-1],addedGap=max(0,result['gap']-self.base['gap']))
        if curve:result['cash']=values
        return result

    def thresholds(self,week):
        out = dict(week=week, baseBreach=self.base['breach'], minCollect=None,
                   firstExpense=None, firstDelay=None, delayLimit=min(MAX_DELAY,HORIZON-week+1))
        if self.base['gap']:return out
        def breaks(**kwargs):
            return bool(self.simulate(scenario(week,**kwargs))['gap'])
        if week:
            out['firstDelay']=next((d for d in range(1,out['delayLimit']+1) if breaks(delay=d)),None)
            # Monotone in collection rate. Find the smallest whole percentage that works.
            lo,hi=0,100
            while lo<hi:
                mid=(lo+hi)//2
                if breaks(collect=mid):lo=mid+1
                else:hi=mid
            out['minCollect']=lo
        out['firstExpense']=next((c for c in range(1,MAX_COST+1) if breaks(expense=c)),None)
        return out

    def local_trial(self, first=None):
        w=self.window['sensitive']
        if first is None:
            return scenario(w,delay=1) if w else scenario(w,expense=1)
        t=self.thresholds(first['params']['week'])
        if first['gap']:
            if t['minCollect']:
                candidate=scenario(t['week'],collect=t['minCollect']-1)
            else:candidate=scenario(w,expense=t['firstExpense'] or 1)
        else:
            candidate=scenario(w,delay=t['firstDelay'] or (MAX_DELAY if w else 0),
                               expense=t['firstExpense'] or MAX_COST)
        if same_test(first['params'],candidate):
            return scenario(w,expense=2 if candidate['expense']==1 else 1)
        return candidate

    def envelope(self, trials):
        # For fixed week & failed terms, 0% receipts and maximum extra costs
        # minimize EVERY weekly close. Enumerate all weeks and term subsets,
        # including refusal (it restores the face and saves the discount).
        weeks = [n for n,v in enumerate(self.original,1) if v>0] or [0]
        best=None
        count=0
        def rank(r):
            return (-r['minimum'], r['negative'], -(r['breach'] or 27))
        for size in range(len(self.terms)+1):
            for terms in combinations(self.terms,size):
                for w in weeks:
                    p=scenario(w,collect=0 if w else 100,expense=MAX_COST,failure='+'.join(terms) or 'none')
                    row=self.simulate(p)
                    count+=1
                    if best is None or rank(row)>rank(best):best=row
        assert all(rank(best)>=rank(t) for t in trials)
        return self.simulate(best['params'],curve=True),count


def observation(ledger, first):
    p=first['params']
    return dict(first=p, window=ledger.window, thresholds=ledger.thresholds(p['week']),
                observation=dict(breached=first['gap']>0, firstBreach=first['breach'],
                                 firstNegative=first['first'], lowWeek=first['week'],
                                 negativeWeeks=first['negative'], beyond=first['beyond']))


def report(f,board,ledger,trials):
    worst,count=ledger.envelope(trials)
    p=worst['params']
    failed=p['failure'].split('+')
    backup=None
    tried=0
    if worst['gap']:
        # Options are already sorted by cost. Reprice the same shock on each eligible curve.
        for x in board['options'][1:]:
            if not advisor.usable(x,failed):continue
            tried+=1
            result=Ledger(f,board,x).simulate(p)
            if result['gap']==0 and not x.get('unchecked'):
                backup=dict(plan=advisor.public(x),minimum=result['minimum'])
                break
    w=ledger.window['sensitive']
    worst['title']=describe(worst,ledger.terms)
    # Rank by lowest close, then duration and earliest breach. Keep chronology for audit.
    priority=min(range(len(trials)),key=lambda k:(trials[k]['minimum'],-trials[k]['negative'],
                                                trials[k]['breach'] or 27))
    thresholds=ledger.thresholds(w)
    return dict(trials=trials,worst=worst,checked=count, baseline=ledger.base,
                guidance=threshold_text(thresholds),priority=priority,
                terms=ledger.terms, threshold=thresholds, buffer=ledger.buffer,
                reference='plan' if board['options'] else 'forecast',
                maxExpense=MAX_COST,maxDelay=MAX_DELAY,backup=backup,alternatives=tried)


def describe(row,terms):
    p=row['params']
    parts=[]
    if p['week'] and (p['delay'] or p['collect']<100):
        if not p['collect']:
            parts.append(f"Không nhận được tiền dự kiến thu ở tuần {p['week']}")
        else:
            receipt=(f"Khoản thu tuần {p['week']} về" if p['collect']==100
                     else f"Chỉ thu được {p['collect']}% số tiền dự kiến của tuần {p['week']}")
            if p['delay']:receipt+=f" trễ {p['delay']} tuần"
            parts.append(receipt)
    if p['expense']:parts.append(f"chi mỗi tuần tăng {p['expense']}%")
    labels=dict(due='nhà cung cấp giữ hạn cũ',refused='bên mua từ chối trả sớm',
                owner='vốn chủ chưa về',late='vốn vay về trễ một tuần')
    failures=terms if p['failure']=='all' else p['failure'].split('+')
    parts.extend(labels[k] for k in failures if k in labels)
    text=', '.join(parts)
    return text[:1].upper()+text[1:]


def threshold_text(t):
    if t['baseBreach']:
        return f"Ngay cả khi thu chi đúng lịch, số dư đã dưới đệm từ tuần {t['baseBreach']}."
    parts=[]
    if t['week']:
        w=t['week']
        if t['firstDelay']:
            parts.append(f"Thu tuần {w} trễ {t['firstDelay']} tuần sẽ hụt đệm.")
        else:
            parts.append(f"Thu tuần {w} trễ đến {t['delayLimit']} tuần vẫn giữ đệm trong kỳ.")
        if t['minCollect']:
            parts.append(f"Nếu đúng hạn, cần thu ít nhất {t['minCollect']}% phần còn lại của tuần này.")
        else:
            parts.append("Mất riêng khoản thu này vẫn giữ được đệm.")
    parts.append(f"Chi mỗi tuần tăng {t['firstExpense']}% sẽ hụt đệm." if t['firstExpense']
                 else f"Chi tăng đến {MAX_COST}% mỗi tuần vẫn giữ đệm.")
    return ' '.join(parts)


def answer(report):
    r=report['worst']
    subject='phương án đang xét' if report['reference']=='plan' else 'dự báo gốc'
    money=engine.money
    rows=[[t['title'],str(t['week']),money(t['deficit']),money(t['gap'])] for t in [*report['trials'],r]]
    trial=report['trials'][report['priority']]
    focus=f"Trong hai lần thử, cần chú ý lần {report['priority']+1}. {trial['title']}. "
    focus+=f"Âm từ tuần {trial['first']}. " if trial['first'] else 'Số dư chưa âm. '
    return dict(mode='LOCAL',tool='challenge',
                text=f"Trong phạm vi đã thử trên {subject}, kịch bản nặng nhất là {r['title'][0].lower()+r['title'][1:]}. "
                     f"Số dư thấp nhất ở tuần {r['week']} là {money(r['minimum'])}. "
                     f"Thiếu thực tế {money(r['deficit'])}, cần {money(r['gap'])} để đủ đệm. "
                     "Đây là giả định cực đoan, chưa có ước tính xác suất.\n\n"
                     +focus+"Thử riêng từng yếu tố. "+threshold_text(report['threshold']),
                evidence=['Kết quả kiểm tra rủi ro của lần phân tích đang mở'],
                grid=dict(columns=['Tình huống','Tuần đáy','Thiếu thực tế','Hụt đệm'],rows=rows),
                followups=['So sánh các tổ hợp vốn','Cần xác minh giấy tờ nào?'])
