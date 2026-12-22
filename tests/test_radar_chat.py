"""The RM must submit a question before any model can see screened facts."""
import json
import pytest

from test_review import sandbox, act
from test_rm_recovery import open_rm, provider, send
from test_bilingual_chat import assert_english_evidence
from chat import desk
from database import store


@pytest.mark.parametrize('language',['en','vi'])
def test_radar_question_uses_verified_values_and_preserves_privacy(sandbox,monkeypatch,language):
    rm=open_rm(sandbox,'SME1091')
    rm.headers['Accept-Language']=language
    en=language=='en'
    lead=('Funding need changed from [radar_previous] to [need] ([radar_delta]).' if en else
          'Nhu cầu vốn thay đổi từ [radar_previous] lên [need] ([radar_delta]).')
    ask=('Can you verify this outflow?' if en else 'Anh chị xác minh khoản chi này được không?')
    seen=provider(monkeypatch,'forecast',dict(lead=lead,reasoning=[],ask=ask))
    change=act(rm,'adjust',kind='expense',amount=300,week=4).json()
    assert change['signal']['delta']==300_000_000 and not seen
    question=('Explain the cash forecast and funding need. What changed, and what should I verify first?'
              if en else 'Giải thích dự báo dòng tiền và nhu cầu vốn. Điều gì đã thay đổi, tôi cần xác minh gì trước?')
    event=send(rm,question,deep=False)[-1]
    assert event['kind']=='result',event
    turn=event['turn']
    assert turn['writer']=='GPT' and len(seen)==2
    assert 'SME1091' not in json.dumps(seen)
    for word in (['changed','funding','verify'] if en else ['thay đổi','xác minh']):
        assert word in seen[0][0]['query']
    facts=turn['facts']
    assert facts['radar_previous']['value']==('4,035,000,000 VND' if en else '4.035.000.000 đ')
    assert facts['radar_delta']['value']==('+300,000,000 VND' if en else '+300.000.000 đ')
    assert ('week 4' if en else 'tuần 4') in facts['radar_event']['value']
    assert ('4,335,000,000 VND' if en else '4.335.000.000 đ') in turn['lead']
    if en:assert_english_evidence(turn)
    assert event['case']['signal']['kind']=='baseline'
    assert store.get('SME1091')['sent'] is None and store.usage()['calls']==0


@pytest.mark.parametrize('lead',[
    'Funding need fell by [radar_delta].','Nhu cầu vốn giảm [radar_delta].',
    'Borrow [radar_previous].','Nên vay [radar_delta].',
    'Change of [unknown_delta].','Funding increased by 300 million.',
    'The loan amount is [radar_delta].','You should borrow an additional [radar_delta].',
    'I recommend borrowing [radar_delta].','Funding needs dropped by [radar_delta].',
    'Funding needs fell from [need] to [radar_previous].','Unchanged at [radar_delta].',
    'Funding needs did not change [radar_delta].','It rose by [radar_previous].',
    'Funding needs went from [radar_previous] down to [need].'
])
def test_cannot_reverse_or_lend_the_radar_change(lead):
    facts={'radar_delta':{'value':'+300.000.000 đ'},'radar_previous':{'value':'4.035.000.000 đ'},
           'need':{'value':'4.335.000.000 đ'}}
    with pytest.raises(ValueError):
        desk.validate_answer(dict(lead=lead,reasoning=[],ask=''),dict(facts=facts,scope='VPBank'))


@pytest.mark.parametrize('delta,correct,wrong',[
    ('-300.000.000 đ','Follow up on the decrease of [radar_delta].','Up by [radar_delta].'),
    ('0 đ','The change is [radar_delta].','Down by [radar_delta].')
])
def test_decreasing_and_unchanged_needs(delta,correct,wrong):
    facts={'radar_delta':{'value':delta}}
    desk.check_radar_claim(correct,facts)
    with pytest.raises(ValueError,match='wrong direction'):
        desk.check_radar_claim(wrong,facts)
