"""Radar → RM chat across revision boundaries. Replace only the model provider."""
from contextlib import closing
import json
import shutil
import sqlite3

import pytest
from fastapi import HTTPException

from test_review import sandbox
from test_bilingual_chat import assert_english_evidence
from test_proactive_radar import BASE, CASE, change, current
from test_radar_ai import live
from test_rm_recovery import open_rm, provider, send
from finance import engine
from radar import monitor
from agents import agent
from chat import chat_input
from chat import desk
from radar import radar_ai
from radar import radar_chat
from database import store


def reply(lead):
    return dict(lead=lead,reasoning=[],ask='')


SHIFT_VI='Nếu dời đúng khoản chi mới 300 triệu đồng ở tuần 4 sang tuần 6 mà không mất phí, nhu cầu vốn còn bao nhiêu?'
SHIFT_EN='If only the new 300 million VND outflow moves from week 4 to week 6 at no cost, how much funding is needed?'


@pytest.mark.parametrize('language,question,planner',[
    ('vi',SHIFT_VI,'defer'),
    ('en',SHIFT_EN,'forecast'),
    ('vi','Nếu lùi khoản chi mới 300 triệu ở tuần 4 thêm 2 tuần thì cần bao nhiêu vốn?','delay'),
    ('en','Defer only the new 300 million VND expense in week 4 by 14 days.','defer'),
])
def test_followup_uses_the_actual_event_not_the_critical_payment(live,monkeypatch,language,question,planner):
    rm,other,customer,_=live
    rm.headers['Accept-Language']=language
    en=language=='en'
    old=current(rm)
    change(rm)
    assert rm.post('/api/desk',json=dict(id=CASE,rev=old['rev'],question=question,deep=True,live=True)).status_code==409
    radar_ai.run_next()
    reviewed=current(rm)['signal']['autoReview']
    assert reviewed['status']=='ready' and reviewed['trial']['tool']=='shift_entry'
    explain=('Explain the scenario tested in the Radar alert. How do funding need and the first negative week change?'
             if en else 'Giải thích giả định mà AI vừa thử trong cảnh báo Radar. Nhu cầu vốn và tuần âm đầu thay đổi thế nào?')
    seen=provider(monkeypatch,
                  'forecast','reserve',reply('Funding changed from [radar_previous] to [need].' if en else
                                             'Nhu cầu thay đổi từ [radar_previous] lên [need].'),
                  'continue_topic','reserve',reply('[radar_trial]. [radar_trial_need].'),
                  planner,'reserve',reply('[assumption]. [newneed].'),
                  'continue_topic','reserve',reply('[assumption]. [newneed].'))
    first=send(rm,'What changed?' if en else 'Điều gì thay đổi?')[-1]
    assert first['kind']=='result',first
    assert first['case']['run'] and not first['case']['alert']
    second=send(rm,explain)[-1]
    assert second['kind']=='result',second
    assert second['turn']['facts']['radar_previous_first']['value']==('week 3' if en else 'tuần 3')
    assert second['turn']['facts']['radar_question']['value']==reviewed['questions'][language]
    assert second['turn']['facts']['radar_trial_need']['value']==first['turn']['facts']['radar_previous']['value']
    assert second['turn']['facts']['radar_delta']['value']==first['turn']['facts']['radar_delta']['value']
    assert 'critical' not in seen[5][0]['facts']
    detail=seen[5][0]['facts']
    assert 'radar_path' in detail and 'radar_drain' in detail
    assert detail['radar_question_3']['value']==reviewed['checks'][2][language]
    assert len([k for k in detail if k.startswith('radar_option_')])==3
    assert 'radar_option_1' not in seen[2][0]['facts']
    if en:assert_english_evidence(second['turn'])
    after=store.get(CASE)
    for ask in (question,('Which payment did you just move, from which week and to which week?' if en else
                          'Bạn vừa lùi khoản nào, bao nhiêu tiền, từ tuần nào đến tuần nào? So với lúc chưa thêm khoản chi 300 triệu, con số cần chuẩn bị thay đổi thế nào?')):
        out=send(rm,ask)[-1]
        assert out['kind']=='result',out
        turn=out['turn']
        sim=turn['extra']['trial']
        for k,v in reviewed['trial'].items():
            assert sim[k]==v
        assert sim['need']==BASE and sim['deficit']==3_157_704_000
        assert turn['args']==dict(week=4,days=14,amount=300,rate=None)
        assert turn['facts']['newfirst']['value']==('week 3' if en else 'tuần 3')
        assert turn['facts']['newneed']['value'] in turn['lead']
        assert not {'critical','move','radar_trial','check1'}.intersection(seen[-1][0]['facts'])
        if en:assert_english_evidence(turn)
    assert CASE not in json.dumps(seen) and 'ticket' not in json.dumps(seen)
    assert store.get(CASE)==after and not after['sent']
    assert 'radarContext' not in current(customer) and 'signal' not in current(customer)


AMBIGUOUS=[
    'Nếu dời khoản chi mới 250 triệu từ tuần 4 sang tuần 6?',
    'Nếu dời khoản chi mới 300,4 triệu từ tuần 4 sang tuần 6?',
    'Nếu dời khoản chi mới 300 triệu từ tuần 5 sang tuần 6?',
    'Nếu dời khoản chi mới 300 triệu từ tuần 4 sang tuần 6 hoặc tuần 8?',
    'Nếu dời khoản chi mới 300 triệu từ tuần 4 sang tuần 6 với phí 1%?',
    'Nếu dời khoản chi mới 300 triệu từ tuần 4 sang tuần 3?',
    'Nếu dời khoản chi mới 300 triệu từ tuần 4 sang tuần 27?',
    'Nếu dời khoản chi mới 300 triệu từ tuần 4 thêm 10 ngày?',
    'Nếu dời khoản chi mới 300 triệu từ tuần 4?',
    'Nếu lùi 2 tuần?',
    'If I move the new 300 million VND inflow from week 4 to week 6?',
    'If I move the new 300 million VND outflow from week 4 to week 6 by 21 days?',
    'Giải thích giả định AI vừa thử trong cảnh báo Radar.',
]
def test_no_fallback_to_a_different_simulation(sandbox,monkeypatch):
    rm=open_rm(sandbox,CASE)
    change(rm)
    before=store.get(CASE)
    seen=provider(monkeypatch,*['defer']*len(AMBIGUOUS))
    for index,bad in enumerate(AMBIGUOUS,1):
        out=send(rm,bad)[-1]
        assert out['kind']=='error' and out['status']==422 and len(seen)==index,bad
        assert store.get(CASE)==before


@pytest.mark.parametrize('query',['Nếu lùi khoản mới thêm 2 tuần?', 'Lùi khoản đó 14 ngày',
                                  'Defer the new payment by 14 days'])
def test_short_references_only_bind_a_known_increment(query):
    z=chat_input.desk(agent.norm(query))
    for signal in (None,{'kind':'baseline'},{'kind':'source'},{'kind':'undo'},
                   dict(kind='source',sourceChange=dict(kind='expense',week=4,delta=-300_000_000))):
        with pytest.raises(HTTPException) as caught:
            radar_chat.bind(z,'defer',desk.parse(query),{},signal,False)
        assert caught.value.status_code==422
    active=dict(kind='expense',week=4,amount=300_000_000)
    assert radar_chat.bind(z,'defer',desk.parse(query),{},active,False)==('defer',{'radarTo':6})


def test_source_detail_is_retained_and_never_inferred_from_need(sandbox,monkeypatch,tmp_path):
    data=tmp_path/'forecast.sqlite'
    shutil.copyfile(engine.DATA,data)
    monkeypatch.setattr(engine,'DATA',data)
    assert monitor.reload_snapshot(start=True)
    rm=open_rm(sandbox,CASE)
    rm.headers['Accept-Language']='en'
    seen=provider(monkeypatch,'forecast',reply('[radar_event]. [radar_delta].'),
                  'forecast',reply('[assumption]. [newneed].'))
    def update(week,delta):
        with closing(sqlite3.connect(data)) as db,db:
            db.execute('UPDATE weekly_cashflow_forecast SET thu_ky_vong_vnd=thu_ky_vong_vnd+? '
                       'WHERE sme_id=? AND cast(tuan AS int)=?',(delta,CASE,week))
        assert monitor.reload_snapshot()
    update(3,-250_000_000)
    out=send(rm,'Which forecast receipt changed and in which week?',deep=False)[-1]
    assert out['kind']=='result',out
    assert 'week 3' in out['turn']['lead'] and '-250,000,000 VND' in out['turn']['lead']
    assert '+250,000,000 VND' in out['turn']['lead']
    assert_english_evidence(out['turn'])
    update(4,300_123_000)
    out=send(rm,'If only the increase in forecast inflow of 300,123,000 VND moves from week 4 to week 6 at no cost, how much funding is needed?',deep=False)[-1]
    assert out['kind']=='result',out
    assert out['turn']['extra']['trial']['amount']==300_123_000
    assert '300,123,000 VND' in out['turn']['lead']
    assert 'week 4' in out['turn']['facts']['radar_event']['value']
    assert 'week 3' not in seen[-1][0]['facts']['radar_event']['value']
    assert_english_evidence(out['turn'])


def test_inflow_shift_and_regular_supplier_deferral_are_distinct(sandbox,monkeypatch):
    rm=open_rm(sandbox,CASE)
    change(rm,kind='income')
    provider(monkeypatch,'delay',reply('[assumption]. [newneed].'),
             'defer',reply('[assumption]. [newneed].'))
    shift=send(rm,SHIFT_VI.replace('khoản chi','khoản thu'),deep=False)[-1]['turn']
    assert shift['tool']=='delay' and shift['extra']['trial']['need']==BASE
    assert shift['extra']['trial']['amount']==300_000_000
    other=send(rm,'Nhà cung cấp đồng ý giãn khoản chi trọng yếu 30 ngày, cần bao nhiêu?',deep=False)[-1]['turn']
    assert other['tool']=='defer' and '4.797.033.000' in other['lead']


MISLEADING=[
    'Trước đây cần [need]. Hiện nay cần [radar_previous].',
    'The current need is [radar_previous]. The prior need was [need].',
    '[radar_delta] là khoản nên vay thêm.',
    '[radar_delta] is how much you should borrow.',
    '[need] is the approved loan amount.',
]


def test_true_before_after_explanations_and_negations_remain_allowed():
    facts={'radar_delta':{'value':'+300.000.000 đ'}}
    desk.check_radar_claim('Nhu cầu hiện tại tăng từ [radar_previous] lên [need]. Căn cứ [need] để đối chiếu.',facts)
    desk.check_radar_claim('The current need rose from [radar_previous] to [need]. [radar_delta] is not a loan amount.',facts)


def test_repair_wrong_meaning_with_real_references(sandbox,monkeypatch):
    rm=open_rm(sandbox,CASE)
    change(rm)
    safe=reply('Nhu cầu hiện tại là [need]. [radar_delta] không phải khoản nên vay.')
    seen=provider(monkeypatch,*(packet for bad in MISLEADING for packet in ('forecast',reply(bad),safe)))
    for index,bad in enumerate(MISLEADING,1):
        out=send(rm,'Điều gì thay đổi?',deep=False)[-1]
        assert out['kind']=='result' and len(seen)==3*index,bad
        assert 'không phải khoản nên vay' in out['turn']['lead'] and not store.get(CASE)['sent']


def test_other_actions_never_reuse_the_previous_shift(sandbox,monkeypatch):
    rm=open_rm(sandbox,CASE)
    change(rm)
    prompts=[
        ('Điều gì đã thay đổi so với trước? Khoản nào ảnh hưởng đến nhu cầu vốn và tuần âm đầu?','forecast'),
        ('Có thể tránh vay bằng cách thu sớm hoặc giãn chi không? So sánh chi phí và rủi ro.','compare'),
        ('Tôi cần xác minh chứng từ và thời điểm thanh toán nào trước khi tư vấn?','evidence'),
        ('Nếu khoản thu của tuần phục hồi về muộn 2 tuần thì nhu cầu vốn thay đổi thế nào?','delay'),
    ]
    provider(monkeypatch,*(packet for prompt in prompts for packet in (
        'defer',reply('[assumption]. [newneed].'),'continue_topic',reply('[radar_event]. [need].'))))
    for prompt,tool in prompts:
        assert send(rm,SHIFT_VI,deep=False)[-1]['turn']['extra']['trial']['tool']=='shift_entry'
        out=send(rm,prompt,deep=False)[-1]
        assert out['kind']=='result',out
        turn=out['turn']
        assert turn['tool']==tool and 'radar_event' in turn['facts']
        if tool=='delay':
            assert turn['args']['days']==14 and 'HĐ_01' in turn['facts']['assumption']['value']
            assert turn['extra']['trial']==engine.scenario(CASE,'delay',2)
        else:assert 'trial' not in turn['extra']
