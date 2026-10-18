import json
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import pytest
from app.engine import Engine,RuleError,ROOT

@pytest.fixture
def game(tmp_path):
    now=[1_000_000]
    e=Engine(tmp_path/'game.sqlite3',clock=lambda:now[0])
    e.start();e.open_buzz()
    return e,now

def select(e,level=1,team=1):
    e.buzz(team);e.pick(team,level)

def test_only_one_of_six_simultaneous_buzzes_wins(game):
    e,now=game
    def attempt(n):
        try:e.buzz(n);return n
        except RuleError:return None
    with ThreadPoolExecutor(max_workers=6) as pool:results=list(pool.map(attempt,range(1,7)))
    winners=[x for x in results if x]
    assert len(winners)==1
    assert e.snapshot()['winner']==winners[0]
    with e.tx() as c:assert c.execute("SELECT COUNT(*) FROM attempts WHERE kind='BUZZ_WIN'").fetchone()[0]==1

def test_correct_points_and_no_duplicate_answer(game):
    e,now=game;select(e,4)
    s=e.snapshot();q=e.bank[s['question']['id']]
    now[0]+=1200;e.answer(1,q['correct'])
    assert next(t for t in e.snapshot()['teams'] if t['id']==1)['score']==4
    with pytest.raises(RuleError):e.answer(1,q['correct'])

def test_exact_deadline_rejected_even_before_tick(game):
    e,now=game;select(e);q=e.snapshot()['question'];now[0]=e.snapshot()['deadline']
    with pytest.raises(RuleError):e.answer(1,e.bank[q['id']]['correct'])
    e.tick();assert e.snapshot()['verdict']=='timeout'
    assert sum(t['score'] for t in e.snapshot()['teams'])==0

def test_no_answer_key_leak_and_wrong_team_rejected(game):
    e,now=game;select(e)
    q=e.snapshot()['question'];assert 'correct' not in q and 'explanation' not in q
    with pytest.raises(RuleError):e.answer(2,'A')
    correct=e.bank[q['id']]['correct'];wrong=next(x for x in 'ABCD' if x!=correct)
    e.answer(1,wrong);assert e.snapshot()['verdict']=='wrong'
    assert sum(t['score'] for t in e.snapshot()['teams'])==0
    assert e.snapshot()['question']['correct']==correct

def test_all_zero_points_still_six_unique_ranks(game):
    e,_=game;s=e.snapshot()
    assert len({t['rank'] for t in s['teams']})==6
    assert [t['ticket'] for t in s['teams']]==list(range(1,7))

def test_ranking_tuple(game):
    e,_=game
    with e.tx() as c:
        c.execute('UPDATE teams SET score=4,correct=1,correct_ms=2000')
        c.execute('UPDATE teams SET correct=2 WHERE id=2')
        c.execute('UPDATE teams SET correct_ms=1000 WHERE id=3')
        c.execute('UPDATE teams SET score=5 WHERE id=4')
    s=e.snapshot();assert [t['id'] for t in s['teams']][:3]==[4,2,3]

def test_restart_preserves_winner_and_score(game):
    e,now=game;select(e,2);q=e.snapshot()['question'];now[0]+=500;e.answer(1,e.bank[q['id']]['correct'])
    other=Engine(e.path,clock=lambda:now[0])
    assert other.snapshot()['winner']==1 and other.snapshot()['phase']=='REVEAL'
    assert other.snapshot()['teams'][0]['score']==2

def test_pool_exhaustion_eight_rounds(game):
    e,now=game;used=[]
    for i in range(8):
        level=next(int(k) for k,v in e.snapshot()['remaining'].items() if v)
        select(e,level);q=e.snapshot()['question'];used.append(q['id'])
        e.answer(1,e.bank[q['id']]['correct']);e.open_buzz()
    s=e.snapshot();assert s['phase']=='FINISHED' and s['remaining_total']==0
    assert len(set(used))==8 and Counter(e.bank[q]['level'] for q in used)=={1:2,2:2,3:2,4:2}

def test_auto_select_and_no_buzz_timeout(game):
    e,now=game;now[0]+=8000;e.tick();assert e.snapshot()['phase']=='NO_BUZZ'
    assert e.snapshot()['remaining_total']==8
    e.assign(3);now[0]+=6000;e.tick()
    assert e.snapshot()['phase']=='QUESTION_OPEN' and e.snapshot()['question']['level']==1

def test_stale_commands_and_reset_version(game):
    e,now=game;select(e);q=e.snapshot()['question'];e.answer(1,e.bank[q['id']]['correct']);e.open_buzz()
    with pytest.raises(RuleError):e.buzz(1,expected_round=1)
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
