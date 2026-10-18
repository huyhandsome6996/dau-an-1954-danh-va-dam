import json
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import pytest
from app.engine import Engine,RuleError,ROOT,TEAM_IDS

@pytest.fixture
def game(tmp_path):
    now=[1_000_000]
    e=Engine(tmp_path/'game.sqlite3',clock=lambda:now[0])
    e.start();e.open_buzz()
    return e,now

def select(e,level=1,team=None):
    e.buzz(team or TEAM_IDS[0]);e.pick(level)

def test_only_one_of_five_simultaneous_buzzes_wins(game):
    e,now=game
    def attempt(n):
        try:e.buzz(n);return n
        except RuleError:return None
    with ThreadPoolExecutor(max_workers=len(TEAM_IDS)) as pool:results=list(pool.map(attempt,TEAM_IDS))
    winners=[x for x in results if x]
    assert len(winners)==1
    assert e.snapshot()['winner']==winners[0]
    with e.tx() as c:assert c.execute("SELECT COUNT(*) FROM attempts WHERE kind='BUZZ_WIN'").fetchone()[0]==1

def test_buzz_and_pick_have_no_time_limit(game):
    e,now=game;now[0]+=600_000
    assert e.snapshot()['phase']=='BUZZ_OPEN'  # không có đồng hồ mở nút
    e.buzz(TEAM_IDS[1]);now[0]+=600_000
    assert e.snapshot()['phase']=='PICK_LEVEL'  # không có đồng hồ chọn mức
    e.pick(4)
    s=e.snapshot();assert s['phase']=='QUESTION_OPEN' and s['deadline'] is None

def test_timer_starts_only_when_host_begins_and_deadline_strict(game):
    e,now=game;select(e,3)
    assert e.snapshot()['deadline'] is None  # câu đã chiếu nhưng đồng hồ chưa chạy
    now[0]+=60_000;e.tick()
    assert e.snapshot()['phase']=='QUESTION_OPEN'  # không tự hết giờ trước khi MC bấm
    e.begin()
    dl=e.snapshot()['deadline'];assert dl==now[0]+15000
    with pytest.raises(RuleError):e.begin()
    now[0]=dl
    with pytest.raises(RuleError):e.answer('A')  # chạm đúng hạn bị từ chối
    e.tick();assert e.snapshot()['verdict']=='timeout'
    assert sum(t['score'] for t in e.snapshot()['teams'])==0

def test_correct_points_and_no_duplicate_answer(game):
    e,now=game;select(e,4)
    s=e.snapshot();q=e.bank[s['question']['id']]
    now[0]+=1200;e.answer(q['correct'])
    assert next(t for t in e.snapshot()['teams'] if t['id']==TEAM_IDS[0])['score']==4
    with pytest.raises(RuleError):e.answer(q['correct'])

def test_elapsed_measured_from_timer_begin_when_started(game):
    e,now=game;select(e,2)
    now[0]+=9000  # MC đọc câu 9 giây trước khi bấm bắt đầu
    e.begin();now[0]+=2000
    q=e.snapshot()['question'];e.answer(e.bank[q['id']]['correct'])
    t=next(t for t in e.snapshot()['teams'] if t['id']==TEAM_IDS[0])
    assert t['correct_ms']==2000  # chỉ tính từ lúc đồng hồ chạy

def test_no_answer_key_leak_and_wrong_answer_zero(game):
    e,now=game;select(e)
    q=e.snapshot()['question'];assert 'correct' not in q and 'explanation' not in q
    correct=e.bank[q['id']]['correct'];wrong=next(x for x in 'ABCD' if x!=correct)
    e.answer(wrong);assert e.snapshot()['verdict']=='wrong'
    assert sum(t['score'] for t in e.snapshot()['teams'])==0
    assert e.snapshot()['question']['correct']==correct

def test_all_zero_points_still_five_unique_ranks(game):
    e,_=game;s=e.snapshot()
    assert len({t['rank'] for t in s['teams']})==5
    assert sorted(t['ticket'] for t in s['teams'])==[1,2,3,4,5]
    assert {t['id'] for t in s['teams']}==set(TEAM_IDS)  # không có Nhóm 4

def test_ranking_tuple(game):
    e,_=game
    with e.tx() as c:
        c.execute('UPDATE teams SET score=4,correct=1,correct_ms=2000')
        c.execute('UPDATE teams SET correct=2 WHERE id=2')
        c.execute('UPDATE teams SET correct_ms=1000 WHERE id=3')
        c.execute('UPDATE teams SET score=5 WHERE id=5')
    s=e.snapshot();assert [t['id'] for t in s['teams']][:3]==[5,2,3]

def test_restart_preserves_winner_and_score(game):
    e,now=game;select(e,2);q=e.snapshot()['question'];now[0]+=500;e.answer(e.bank[q['id']]['correct'])
    other=Engine(e.path,clock=lambda:now[0])
    assert other.snapshot()['winner']==TEAM_IDS[0] and other.snapshot()['phase']=='REVEAL'
    assert other.snapshot()['teams'][0]['score']==2

def test_pool_exhaustion_eight_rounds(game):
    e,now=game;used=[]
    for i in range(8):
        level=next(int(k) for k,v in e.snapshot()['remaining'].items() if v)
        select(e,level);q=e.snapshot()['question'];used.append(q['id'])
        e.answer(e.bank[q['id']]['correct']);e.open_buzz()
    s=e.snapshot();assert s['phase']=='FINISHED' and s['remaining_total']==0
    assert len(set(used))==8 and Counter(e.bank[q]['level'] for q in used)=={1:2,2:2,3:2,4:2}

def test_host_can_assign_while_buzz_open(game):
    e,_=game
    e.assign(TEAM_IDS[3])
    s=e.snapshot();assert s['phase']=='PICK_LEVEL' and s['winner']==TEAM_IDS[3]

def test_stale_commands_and_reset_version(game):
    e,now=game;select(e);q=e.snapshot()['question'];e.answer(e.bank[q['id']]['correct']);e.open_buzz()
    with pytest.raises(RuleError):e.buzz(TEAM_IDS[0],expected_round=1)
    before=e.snapshot()['version'];e.reset();assert e.snapshot()['version']>before
    assert e.snapshot()['phase']=='LOBBY'

def test_bank_integrity():
    bank=json.loads((ROOT/'questions/bank.json').read_text())
    assert len(bank)==len({q['id'] for q in bank})==24
    assert Counter(q['level'] for q in bank)=={1:6,2:6,3:6,4:6}
    assert Counter(q['correct'] for q in bank)==dict.fromkeys('ABCD',6)
    for q in bank:
        assert list(q['options'])==list('ABCD') and q['correct'] in q['options']
        assert q['source']['pdf_pages']==[n+1 for n in q['source']['printed_pages']]
