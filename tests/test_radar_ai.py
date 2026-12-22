"""Network-free tests of the same committed events and worker used by the RM app."""
import json
import queue
import shutil
import sqlite3
from contextlib import closing

import pytest

from test_review import act, sandbox
from test_live_conversation import production
from test_proactive_radar import CASE, BASE, change, current, portfolio
from agents import agent
from finance import engine
from radar import monitor
from radar import radar_ai as jobs
from radar import radar_probes as probes
from database import store


def answer():
    return dict(timing='pre_existing',effect='lower',path='recovered',
                priority=dict(topic='payments',
                              vi='Cần kiểm tra ngày thanh toán nào trước khi đề nghị giãn chi?',
                              en='Which payment dates should be verified before requesting a deferral?'),
                second=dict(topic='receipts',
                            vi='Khoản thu nào có thể về sớm?',
                            en='Which receipts could arrive sooner?'),
                third=dict(topic='coverage',
                           vi='Nguồn tiền nào có thể bù phần thiếu nếu thu muộn?',
                           en='Which cash source could cover a late receipt?'))


@pytest.fixture
def live(sandbox,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','isolated-test-only')
    monkeypatch.setenv('VK_CALL_LIMIT','10')
    monkeypatch.setenv('VK_RADAR_AI_LIMIT','4')
    monkeypatch.setattr(jobs,'_jobs',queue.Queue())
    calls=[]

    original=agent.plan
    def provider(payload,live,*,instructions=None,validate=None,functions=None,schema=None):
        if not live:return original(payload,False)
        calls.append(payload)
        if functions:
            assert 'shift_entry' in {x['name'] for x in functions}
            result=validate('shift_entry',payload)
        else:
            assert schema==probes.SCHEMA
            result=validate(answer(),payload)
        return dict(**result,mode='GPT')

    monkeypatch.setattr(agent,'plan',provider)
    return [production(sandbox(n)) for n in ('rm','rm-vpb','sme1091')]+[calls]


def test_event_is_autonomous_but_not_a_review_or_client_advice(live):
    rm,observer,owner,calls=live
    assert current(rm)['radarAI']
    assert 'autoReview' not in portfolio(observer)[CASE]['signal']
    assert not calls and jobs._jobs.empty()
    assert change(rm)['autoReview']==dict(status='pending')
    st=store.get(CASE)
    jobs.schedule(CASE,st)
    assert jobs._jobs.qsize()==1
    jobs.run_next()
    jobs.run_next()
    assert len(calls)==2
    assert set(calls[0])=={'unit','weeks','current','previous','event'}
    assert CASE not in json.dumps(calls) and 'name' not in json.dumps(calls)
    ai=current(observer)['signal']['autoReview']
    assert ai==portfolio(rm)[CASE]['signal']['autoReview']
    assert (ai['status'],ai['timing'],ai['effect'])==('ready','pre_existing','lower')
    assert ai['trial']==dict(tool='shift_entry',fromWeek=4,toWeek=6,amount=300_000_000,
                             need=BASE,first=3,negative=8)
    assert ai['questions']['en']==answer()['priority']['en']
    assert ai['path']=='recovered' and ai['outlook']['back']==11
    assert [x['topic'] for x in ai['checks']]==['payments','receipts','coverage']
    assert ai['alternatives']==calls[1]['alternatives']
    assert {x['tool'] for x in ai['alternatives']}=={'early_receipt','late_receipt','without_buffer'}
    assert store.get(CASE)==st
    assert not {'radarAI','signal','autoReview','alert'}.intersection(current(owner))
    assert act(rm,'draft').status_code==409
    assert act(rm,'decision',action='send').status_code==409
    assert act(observer,'ack').is_success
    assert current(rm)['signal']['autoReview']==ai
    assert not portfolio(observer)[CASE]['alert']
    assert act(rm,'review',live=False).json()['need']==4_335_000_000
    assert 'autoReview' not in current(observer)['signal']
    assert len(calls)==2


@pytest.mark.parametrize('limit',['0','1','-1','101','unlimited','bad'])
def test_no_opt_in_no_work(live,limit,monkeypatch):
    rm,_,_,calls=live
    monkeypatch.setenv('VK_RADAR_AI_LIMIT',limit)
    assert not current(rm)['radarAI']
    assert 'autoReview' not in change(rm)
    assert not calls and jobs._jobs.empty()


def test_threshold_undo_and_no_automatic_replay(live):
    rm,_,_,calls=live
    assert 'autoReview' not in change(rm,amount=99)
    assert 'autoReview' not in change(rm,'undo')
    assert 'autoReview' not in change(rm,week=26)
    assert 'autoReview' not in change(rm,'undo')
    assert jobs._jobs.empty()
    assert change(rm,amount=100)['autoReview']['status']=='pending'
    assert 'autoReview' not in change(rm,'undo')
    jobs.run_next()
    assert not calls
    assert monitor.reload_snapshot(start=True)
    assert current(rm)['signal']['need']==BASE
    assert jobs._jobs.empty()


@pytest.mark.parametrize('global_budget',[False,True])
def test_background_slots_and_global_budget_are_both_enforced(live,monkeypatch,global_budget):
    rm,_,_,calls=live
    if global_budget:
        monkeypatch.setenv('VK_CALL_LIMIT','2')
        assert store.reserve('test') is not None
    else:
        monkeypatch.setenv('VK_RADAR_AI_LIMIT','2')
        change(rm)
        jobs.run_next()
        change(rm,'undo')
    assert change(rm)['autoReview']==dict(status='budget')
    assert jobs._jobs.empty()
    assert len(calls)==(0 if global_budget else 2)


@pytest.mark.parametrize('replace_after',[1,2])
def test_newer_entry_wins_even_during_a_provider_call(live,monkeypatch,replace_after):
    rm,_,_,calls=live
    change(rm)
    send=agent.plan
    def interleave(*args,**kwargs):
        result=send(*args,**kwargs)
        if len(calls)==replace_after:
            assert change(rm,'undo')['need']==BASE
        return result
    monkeypatch.setattr(agent,'plan',interleave)
    jobs.run_next()
    assert len(calls)==replace_after
    assert 'autoReview' not in current(rm)['signal']


def test_withdrawal_cancels_and_purges(live):
    rm,_,owner,calls=live
    change(rm)
    jobs.run_next()
    assert current(rm)['signal']['autoReview']['status']=='ready'
    assert act(owner,'consent',give=False).is_success
    assert CASE not in portfolio(rm)
    with store.connect() as db:
        assert db.execute('SELECT output FROM radar_checks').fetchone()[0]==''
    assert act(owner,'consent',give=True).is_success
    change(rm)
    assert act(owner,'consent',give=False).is_success
    jobs.run_next()
    assert len(calls)==2


@pytest.mark.parametrize('failure',['LIMIT','HTTP_429','FORMAT','exception'])
def test_provider_failure_leaves_local_alert_and_other_workflows_intact(live,monkeypatch,failure):
    rm,_,_,calls=live
    def fail(*args,**kwargs):
        if failure=='exception':raise TimeoutError()
        return dict(mode=failure)
    monkeypatch.setattr(probes,'choose',fail)
    change(rm)
    jobs.run_next()
    s=current(rm)['signal']
    expected=dict(status='unavailable')
    if failure=='FORMAT':expected['reason']='tool'
    assert s['autoReview']==expected
    assert s['need']==4_335_000_000
    assert change(rm,'undo')['need']==BASE
    assert act(rm,'review',live=False).json()['need']==BASE


def test_source_replacement_triggers_only_a_material_live_change(live,monkeypatch,tmp_path):
    rm,_,_,calls=live
    copy=tmp_path/'copy.sqlite'
    shutil.copyfile(engine.DATA,copy)
    monkeypatch.setattr(engine,'DATA',copy)
    assert monitor.reload_snapshot(start=True)
    assert jobs._jobs.empty()
    with closing(sqlite3.connect(copy)) as db:
        with db:
            db.execute("UPDATE weekly_cashflow_forecast SET chi_ky_vong_vnd=chi_ky_vong_vnd+300000000 "
                       "WHERE sme_id='SME1091' AND cast(tuan AS int)=4")
    assert monitor.reload_snapshot()
    assert current(rm)['signal']['autoReview']['status']=='pending'
    assert jobs._jobs.qsize()==1
    def source(payload,live,*,instructions,validate,functions=None,schema=None):
        calls.append(payload)
        if functions:
            assert 'shift_entry' not in {t['name'] for t in functions}
            result=validate('without_buffer',payload)
        else:
            result=validate(answer(),payload)
        return dict(mode='GPT',**result)
    monkeypatch.setattr(agent,'plan',source)
    jobs.run_next()
    review=current(rm)['signal']['autoReview']
    assert review['trial']['need']==3_458_000_000
    detail=dict(kind='expense',week=4,delta=300_000_000)
    assert calls[0]['event']==dict(kind='source',week=4,amount=None,sourceChange=detail)
    assert current(rm)['signal']['sourceChange']==detail
    assert monitor.reload_snapshot(start=True) and jobs._jobs.empty()


def test_incomparable_source_does_not_invent_one_event():
    weeks=[row.copy() for row in engine.WEEKS[CASE]]
    previous={'CASES':engine.CASES,'WEEKS':{CASE:weeks}}
    assert monitor.weekly_change(CASE,previous) is None
    weeks[2]['thu_ky_vong_vnd']=int(weeks[2]['thu_ky_vong_vnd'])+250_000_000
    assert monitor.weekly_change(CASE,previous)==dict(kind='income',week=3,delta=-250_000_000)
    weeks[1]['chi_ky_vong_vnd']=int(weeks[1]['chi_ky_vong_vnd'])+1
    assert monitor.weekly_change(CASE,previous) is None
    weeks[1]['ngay_bat_dau']='other'
    assert monitor.weekly_change(CASE,previous) is None


@pytest.mark.parametrize('field,value',[
    ('timing','closed'),('effect','higher'),('en','Which payment of 999,000 should be deferred?'),
    ('vi','Khoản vay nào đã được phê duyệt?'),('vi','Xác nhận khoản thu nào vào ngày mai?'),
    ('en','Which receipt confirms the loan?'),('en','Which date <script> is required?'),
    ('en','Which account gets the payment?'),('en','Which date in week four is correct?')])
def test_wrong_diagnoses_or_unsafe_questions_are_suppressed(field,value):
    payload={'previous':{'first':3},'event':{'week':4},'current':{'need':400,'first':3,'back':11,'repeated':False},'trial':{'need':300}}
    result=answer()
    probes.validate(result,payload)
    if field in ('vi','en'):result['priority'][field]=value
    else:result[field]=value
    with pytest.raises(ValueError):probes.validate(result,payload)


def test_tool_cannot_create_funds_or_move_money_out_of_horizon():
    f=engine.compute_forecast(CASE)
    entry=dict(kind='income',week=25,amount=200)
    assert 'shift_entry' not in probes.available(f,entry)
    with pytest.raises(ValueError):probes.calculate(f,entry,'shift_entry')
    with pytest.raises(ValueError):probes.calculate(f,entry,'approve')
    with pytest.raises(ValueError):probes.calculate(f,dict(entry,week=4,amount=10**13),'shift_entry')
    check=probes.calculate(f,entry,'late_receipt')
    assert check['toWeek']==check['fromWeek']+2
    assert check['need']>=f['need']
    assert f==engine.compute_forecast(CASE)


@pytest.mark.parametrize('balances,expected',[
    ([20]*26,'clear'),([2]*26,'buffer'),([-1]*26,'persistent'),([20]*25+[-1],'late_onset'),
    ([-2,0]+[20]*24,'recovered'),([-2,0,-4]+[20]*23,'repeated'),([-2,0]+[-1]*24,'repeated')])
def test_outlook_is_bounded_by_the_horizon_and_recognises_relapse(balances,expected):
    diffs=[v-prev for v,prev in zip(balances,[0]+balances)]
    flow=[max(v,0) for v in diffs]
    expense=[max(-v,0) for v in diffs]
    f=dict(**engine.forecast(0,flow,expense,10),flow=flow,expense=expense,buffer=10,open=0)
    out=probes.outlook(f)
    assert probes.path({**f,**out})==expected
    assert out['closing']==balances[-1]
    if expected in ('clear','buffer'):assert out['drainWeek'] is None
    if expected=='late_onset':
        assert 'early_receipt' not in probes.available(f,{'kind':'source'})
    if expected=='persistent':
        assert probes.compare(f,{'kind':'source'},'without_buffer')==[
            dict(tool='without_buffer',need=engine.M,first=1,negative=26)]


@pytest.mark.parametrize('case,week,millions,need,negative,back',[
    ('SME1091',4,300,4_335_000_000,8,11),('SME0007',7,500,3_849_000_000,23,None)])
def test_independent_paths_conserve_cash_and_do_not_alter_the_case(case,week,millions,need,negative,back):
    event=dict(kind='expense',week=week,amount=millions*engine.M)
    f=engine._projection(case,[dict(event,amount=millions)])
    f['open']=engine.profile(case)['open']
    before=store.dump(f)
    tests=probes.compare(f,event,'shift_entry')
    assert len(set(t['tool'] for t in tests))==len(tests)==4
    assert tests[0]['need']==(BASE if back else need)
    assert f['need']==need and f['negative']==negative
    assert probes.outlook(f)['back']==back
    faster=next(t for t in tests if t['tool']=='early_receipt')
    assert faster['fromWeek']-faster['toWeek']==2
    assert faster['need']==need and faster['negative']==(6 if back else 23)
    assert tests[-1]['need']==(3_458_000_000 if back else 3_577_000_000)
    for t in tests:
        r=probes.calculate(f,event,t['tool'],full=True)
        assert r['cash'][-1]==f['cash'][-1]
        if t['tool']=='early_receipt':
            assert r['cash'][t['toWeek']-1]==f['cash'][t['toWeek']-1]+t['amount']
            assert r['cash'][t['fromWeek']-1]==f['cash'][t['fromWeek']-1]
    with pytest.raises(ValueError):probes.calculate(f,event,'early_receipt',to_week=1)
    assert store.dump(f)==before


@pytest.mark.parametrize('error',['path','duplicate','missing','unsafe','invented','topic','reused'])
def test_no_partial_ai_review_when_an_extra_check_fails(live,monkeypatch,error):
    rm,_,_,calls=live
    result=answer()
    if error=='path':result['path']='persistent'
    if error=='duplicate':result['third']['topic']='payments'
    if error=='missing':del result['second']
    if error=='unsafe':result['second']['vi']='Khoản thu nào bảo đảm được duyệt vay?'
    if error=='invented':result['second']['en']='Which receipt is due in two months?'
    if error=='topic':result['third']['en']='Which invoices need checking?'
    if error=='reused':result['third']['vi']=result['priority']['vi']
    monkeypatch.setattr('test_radar_ai.answer',lambda:result)
    change(rm)
    jobs.run_next()
    signal=current(rm)['signal']
    reason='path' if error=='path' else 'format' if error=='missing' else 'questions'
    assert len(calls)==2 and signal['autoReview']==dict(status='unavailable',reason=reason)
    assert signal['need']==4_335_000_000
    assert not store.get(CASE).get('draft')


@pytest.mark.parametrize('reason',['timing','path','effect','questions','format'])
def test_format_keeps_only_safe_category_when_planner_masks_validation(live,monkeypatch,reason):
    rm,_,_,calls=live
    original=agent.plan
    def provider(payload,enable,**kwargs):
        if kwargs.get('functions'):return original(payload,enable,**kwargs)
        calls.append(payload)
        broken=answer()
        if reason=='format':del broken['timing']
        elif reason=='questions':broken['third']['en']='Which account has private-sentinel?'
        else:broken[reason]='private-sentinel'
        try:
            kwargs['validate'](broken,payload)
        except ValueError:
            return dict(mode='FORMAT')
        pytest.fail('An invalid review reached the RM')
    monkeypatch.setattr(agent,'plan',provider)
    change(rm)
    jobs.run_next()
    for _ in range(2):
        signal=current(rm)['signal']
        assert signal['autoReview']==dict(status='unavailable',reason=reason)
        assert signal['need']==4_335_000_000
    assert len(calls)==2 and jobs._jobs.empty()
    with store.connect() as db:
        assert db.execute('SELECT output FROM radar_checks').fetchone()[0]==''
        line=db.execute("SELECT info FROM events WHERE action='Radar AI' ORDER BY seq DESC").fetchone()[0]
        assert f'unavailable {reason}' in line and 'private-sentinel' not in line
