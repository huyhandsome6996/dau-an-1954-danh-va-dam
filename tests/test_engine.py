import json
import random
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
    assert len(bank)==len({q['id'] for q in bank})==64  # 24 cũ + 40 mới Q25–Q64
    assert Counter(q['level'] for q in bank)=={1:16,2:16,3:16,4:16}
    for q in bank:
        assert list(q['options'])==list('ABCD') and q['correct'] in q['options']
        assert len(set(q['options'].values()))==4
        assert q['explanation'].strip(),'mỗi câu phải có giải thích riêng'
        assert q['source']['printed_pages']
        assert q['source']['pdf_pages']==[n+1 for n in q['source']['printed_pages']]

def test_pause_freezes_and_resume_continues_remaining(game):
    e,now=game;select(e,3);e.begin();now[0]+=6000
    e.pause();s=e.snapshot()
    assert s['paused'] and s['remaining_ms']==9000 and s['deadline'] is None
    now[0]+=30000;e.tick()
    assert e.snapshot()['phase']=='QUESTION_OPEN'  # pause không tự hết giờ
    e.resume();s=e.snapshot()
    assert s['deadline']==now[0]+9000 and not s['paused']  # chạy tiếp đúng 9 giây còn lại
    now[0]+=9000;e.tick();assert e.snapshot()['verdict']=='timeout'

def test_correct_ms_excludes_paused_time(game):
    e,now=game;select(e,4);e.begin();now[0]+=2000
    e.pause();now[0]+=5000  # 5 giây tạm dừng không được tính vào tie-break
    q=e.snapshot()['question'];e.answer(e.bank[q['id']]['correct'])
    t=next(t for t in e.snapshot()['teams'] if t['id']==TEAM_IDS[0])
    assert t['correct_ms']==2000

def test_answer_still_allowed_while_paused(game):
    e,now=game;select(e,2);e.begin();now[0]+=3000;e.pause();now[0]+=4000
    q=e.snapshot()['question'];e.answer(e.bank[q['id']]['correct'])
    s=e.snapshot();assert s['verdict']=='correct' and not s['paused']

def test_pause_after_deadline_times_out_no_revival(game):
    e,now=game;select(e,1);e.begin();now[0]+=16000
    e.pause()  # đã quá hạn thật: chốt timeout luôn, không hồi sinh
    s=e.snapshot();assert s['phase']=='REVEAL' and s['verdict']=='timeout'

def test_pause_resume_guards(game):
    e,now=game;select(e,2)
    with pytest.raises(RuleError):e.pause()  # chưa Begin: chưa có đồng hồ để pause
    e.begin()
    with pytest.raises(RuleError):e.resume()  # chưa pause thì không resume
    now[0]+=6000  # chạy 6 giây mới pause → còn 9 giây
    e.pause()
    with pytest.raises(RuleError):e.pause()  # pause hai lần không cộng thêm giờ
    with pytest.raises(RuleError):e.begin()  # begin khi đang pause bị chặn
    e.resume()
    with pytest.raises(RuleError):e.resume()  # resume hai lần bị chặn
    assert e.snapshot()['deadline']==now[0]+9000

def test_manual_score_add_set_and_audit(game):
    e,now=game
    e.add_score(TEAM_IDS[0],2,'req-1')
    assert next(t for t in e.snapshot()['teams'] if t['id']==TEAM_IDS[0])['score']==2
    e.add_score(TEAM_IDS[0],2,'req-1')  # retry cùng request_id: không cộng lần hai
    assert next(t for t in e.snapshot()['teams'] if t['id']==TEAM_IDS[0])['score']==2
    e.set_score(TEAM_IDS[0],0)  # nhập 0 hợp lệ
    assert next(t for t in e.snapshot()['teams'] if t['id']==TEAM_IDS[0])['score']==0
    with pytest.raises(RuleError):e.set_score(TEAM_IDS[0],5,expected=3)  # lệch điểm: báo chứ không ghi đè
    with pytest.raises(RuleError):e.add_score(TEAM_IDS[0],5,'req-2')  # delta ngoài 1..4
    with pytest.raises(RuleError):e.add_score(TEAM_IDS[0],True,'req-3')  # boolean bị từ chối
    with pytest.raises(RuleError):e.set_score(TEAM_IDS[1],10000)  # vượt 9999
    with e.tx() as c:
        kinds={r[0] for r in c.execute("SELECT kind FROM attempts WHERE kind LIKE 'SCORE_%'")}
    assert {'SCORE_ADD','SCORE_SET'}<=kinds
    t=next(t for t in e.snapshot()['teams'] if t['id']==TEAM_IDS[0])
    assert t['correct']==0 and t['correct_ms']==0  # sửa điểm không đụng số liệu xếp hạng khác

def test_deck_cycle_eight_matches_no_repeat_then_reshuffles(tmp_path):
    e=Engine(tmp_path/'deck.sqlite3',clock=lambda:0,rng=random.Random(42))
    per_level={1:set(),2:set(),3:set(),4:set()}
    prev_last={}
    for m in range(9):
        if m:e.reset()  # Reset không xáo lại bộ bài
        e.start()
        with e.tx() as c:st=json.loads(c.execute('SELECT data FROM state WHERE id=1').fetchone()[0])
        for lv in (1,2,3,4):
            ids=st['pools'][str(lv)]
            assert len(ids)==2 and len(set(ids))==2,'mỗi trận rút đúng 2 câu/mức, không lặp trong trận'
            if m<8:
                assert not set(ids)&per_level[lv],f'8 trận đầu không được lặp câu (mức {lv}, trận {m+1})'
            else:
                assert set(ids).isdisjoint(prev_last[lv]),'chu kỳ mới ưu tiên tránh ID trận liền trước'
            per_level[lv]|=set(ids)
        if m==7:prev_last={lv:set(st['pools'][str(lv)]) for lv in per_level}
    for lv in (1,2,3,4):
        assert len(per_level[lv])==16,'8 trận đầu đi đủ 16 câu mỗi mức'

def test_reset_preserves_deck_order(tmp_path):
    e=Engine(tmp_path/'r.sqlite3',clock=lambda:0,rng=random.Random(1));e.start()
    with e.tx() as c:
        before={r['level']:json.loads(r['remaining']) for r in c.execute('SELECT level,remaining FROM decks')}
    e.reset();e.start()  # trận bỏ dở coi như đã dùng, trận mới rút tiếp
    with e.tx() as c:
        after={r['level']:json.loads(r['remaining']) for r in c.execute('SELECT level,remaining FROM decks')}
    for lv in before:
        assert after[lv]==before[lv][2:]  # rút tiếp theo thứ tự, không xáo lại

def test_bank_change_rebuilds_deck_on_next_start(tmp_path):
    e=Engine(tmp_path/'b.sqlite3',clock=lambda:0,rng=random.Random(3));e.start();e.reset()
    e.bank['QXX']={'id':'QXX','level':1,'prompt':'?','options':{'A':'a','B':'b','C':'c','D':'d'},
                   'correct':'A','explanation':'x','script':'s','points':1,
                   'source':{'pdf_pages':[80],'printed_pages':[79],'kind':'kiến thức'}}
    e.start()  # ngân hàng đổi → bộ bài được lập lại theo dấu nhận diện mới
    with e.tx() as c:
        row=c.execute('SELECT remaining,cycle FROM decks WHERE level=1').fetchone()
        assert len(json.loads(row['remaining']))==15  # 17 ID mức 1 (16+QXX) - 2 đã rút
