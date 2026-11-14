import random
from concurrent.futures import ThreadPoolExecutor
import pytest
from app.engine import Engine, RuleError, ROOT, TEAM_IDS

BANK = ROOT / 'data/questions.json'
CONFIG = ROOT / 'data/config.json'


def make_engine(tmp_path, now_ms=1_000_000):
    now = [now_ms]
    e = Engine(tmp_path / 'game.sqlite3', clock=lambda: now[0],
               rng=random.Random(42), config=CONFIG, bank=BANK)
    return e, now


def buzz_to_board(e, team=1):
    """Từ WAIT: mở chuông và cho `team` giành quyền → pha BOARD."""
    e.arm()
    e.buzz(team)


def ask(e, team=1, topic='hoahoc', level=1):
    """Từ WAIT: đủ 1 lượt chơi đến khi câu chiếu (QUESTION)."""
    buzz_to_board(e, team)
    e.select_topic(topic)
    e.select_level(level)


@pytest.fixture
def game(tmp_path):
    e, now = make_engine(tmp_path)
    e.start()  # LOBBY → WAIT (chờ MC mở chuông)
    return e, now


# ---------- bấm chuông & giành quyền ----------
def test_only_one_of_four_simultaneous_buzzes_wins(game):
    e, now = game
    e.arm()

    def attempt(n):
        try:
            e.buzz(n)
            return n
        except RuleError:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(attempt, TEAM_IDS))
    s = e.snapshot()
    # Đúng 1 đội giành quyền (server commit đầu tiên) → được chọn chủ đề.
    assert s['winner'] in results
    assert s['phase'] == 'BOARD'
    assert s['buzz_queue'] == [s['winner']]
    with e.tx() as c:
        assert c.execute("SELECT COUNT(*) FROM attempts WHERE kind='BUZZ_WIN'").fetchone()[0] == 1


def test_early_press_while_not_buzzing_is_ignored(game):
    e, now = game
    ask(e, team=1)
    s1 = e.snapshot()
    assert s1['phase'] == 'QUESTION' and s1['winner'] == 1
    e.buzz(2)  # bấm khi chuông chưa mở → bỏ qua, không phạt
    assert e.snapshot()['winner'] == 1
    e.reveal(); e.next()  # chốt lượt → WAIT
    e.arm()
    e.buzz(2)  # lượt mới: bấm không bị khóa khi cài đặt tắt (mặc định)
    assert e.snapshot()['winner'] == 2


def test_early_press_lock_setting(game):
    e, now = game
    e.set_settings({'early_press_lock_ms': 1000})
    ask(e, team=1)
    e.buzz(1)  # bấm sớm khi chuông đóng → ghi nhận early
    e.reveal(); e.next()
    e.arm()
    with pytest.raises(RuleError):
        e.buzz(1)  # bị khóa 1 giây
    now[0] += 1100
    e.buzz(1)  # hết khóa → bấm được
    assert e.snapshot()['winner'] == 1


def test_winner_gets_to_choose_topic_then_level(game):
    e, now = game
    e.arm(); e.buzz(3)
    s = e.snapshot()
    assert s['phase'] == 'BOARD' and s['winner'] == 3
    e.select_topic('nguvan')
    assert e.snapshot()['phase'] == 'LEVEL'
    e.select_level(2)
    s = e.snapshot()
    assert s['phase'] == 'QUESTION' and s['topic'] == 'nguvan' and s['level'] == 2
    assert s['round'] == 1 and s['question']['id']
    # Đồng hồ mức chạy NGAY khi câu chiếu (mức 2 = 20s)
    assert s['deadline'] == now[0] + 20_000


def test_cannot_choose_topic_without_buzz_win(game):
    e, now = game  # đang WAIT, chưa ai giành quyền
    with pytest.raises(RuleError):
        e.select_topic('hoahoc')
    e.arm()
    with pytest.raises(RuleError):
        e.select_topic('hoahoc')  # đang BUZZ, chưa có đội thắng quyền


# ---------- chấm điểm ----------
def test_judge_correct_adds_level_points(game):
    e, now = game  # mức 1 = 10 điểm theo config
    ask(e, team=4)
    e.judge('correct')
    s = e.snapshot()
    teams = {t['id']: t for t in s['teams']}
    assert teams[4]['score'] == 10 and teams[4]['correct'] == 1
    assert s['phase'] == 'REVEAL' and s['awarded'] == 10


def test_judge_wrong_stays_for_rearm_or_reveal(game):
    e, now = game
    ask(e, team=1)
    e.judge('wrong')
    s = e.snapshot()
    teams = {t['id']: t for t in s['teams']}
    assert teams[1]['score'] == 0  # mặc định không trừ điểm
    assert s['phase'] == 'QUESTION' and s['wrong_shown'] is True
    e.reveal()
    assert e.snapshot()['phase'] == 'REVEAL'


def test_rearm_after_wrong_starts_new_buzz_round(game):
    e, now = game
    ask(e, team=1, level=2)
    e.judge('wrong')
    e.rearm()
    s = e.snapshot()
    assert s['phase'] == 'BUZZ' and s['winner'] is None
    # Đội khác bấm thắng quyền → chọn chủ đề/mức MỚI (câu mới)
    e.buzz(3); e.select_topic('tinhoc'); e.select_level(1)
    s = e.snapshot()
    assert s['winner'] == 3 and s['topic'] == 'tinhoc' and s['round'] == 2
    e.judge('correct')
    assert e.snapshot()['phase'] == 'REVEAL'
    assert e.snapshot()['verdict'] == 'correct'


def test_deduct_on_wrong_setting(game):
    e, now = game
    e.adjust_score(2, 50, 'seed-2')
    e.set_settings({'deduct_on_wrong': True, 'deduct_points': 10})
    ask(e, team=2, level=2)
    e.judge('wrong')
    teams = {t['id']: t for t in e.snapshot()['teams']}
    assert teams[2]['score'] == 40


def test_deduction_floors_at_zero(game):
    e, now = game
    e.set_settings({'deduct_on_wrong': True, 'deduct_points': 10})
    ask(e, team=1)
    e.judge('wrong')
    teams = {t['id']: t for t in e.snapshot()['teams']}
    assert teams[1]['score'] == 0  # không âm


def test_undo_reverts_judge_correct(game):
    e, now = game
    ask(e, team=3)
    e.judge('correct')
    assert {t['id']: t['score'] for t in e.snapshot()['teams']}[3] == 10
    e.undo()
    teams = {t['id']: t for t in e.snapshot()['teams']}
    assert teams[3]['score'] == 0 and teams[3]['correct'] == 0
    with pytest.raises(RuleError):
        e.undo()  # không còn thao tác


def test_adjust_score_idempotent_and_undo(game):
    e, now = game
    e.adjust_score(1, 5, 'req-1')
    e.adjust_score(1, 5, 'req-1')  # gửi lại cùng request_id → không cộng thêm
    assert {t['id']: t['score'] for t in e.snapshot()['teams']}[1] == 5
    e.undo()
    assert {t['id']: t['score'] for t in e.snapshot()['teams']}[1] == 0


def test_set_score_guard_against_stale_write(game):
    e, now = game
    with pytest.raises(RuleError):
        e.set_score(1, 99, expected=123)  # điểm thật là 0, MC gõ theo số cũ
    e.set_score(1, 99, expected=0)
    assert {t['id']: t['score'] for t in e.snapshot()['teams']}[1] == 99


# ---------- đồng hồ & vòng ----------
def test_timer_starts_when_question_is_drawn_and_times_out(game):
    e, now = game
    e.arm()
    assert e.snapshot()['deadline'] is None  # chuông mở chưa có đồng hồ mức
    e.buzz(1); e.select_topic('hoahoc')
    assert e.snapshot()['deadline'] is None  # chưa chọn mức
    e.select_level(1)
    dl = e.snapshot()['deadline']
    assert dl == now[0] + 15_000  # mức 1 = 15 giây, chạy ngay khi câu chiếu
    now[0] += 16_000
    e.tick()
    s = e.snapshot()
    assert s['phase'] == 'REVEAL' and s['verdict'] == 'timeout'
    assert sum(t['score'] for t in s['teams']) == 0


def test_pause_resume_keeps_remaining(game):
    e, now = game
    ask(e, team=1)
    now[0] += 5_000
    e.pause()
    s = e.snapshot()
    assert s['paused'] and s['remaining_ms'] == 10_000
    now[0] += 60_000
    e.tick()
    assert e.snapshot()['phase'] == 'QUESTION'  # đang pause nên không hết giờ
    e.resume()
    assert e.snapshot()['deadline'] == now[0] + 10_000


def test_reset_timer_gives_full_window(game):
    e, now = game
    ask(e, team=1)
    now[0] += 10_000
    e.reset_timer()
    assert e.snapshot()['deadline'] == now[0] + 15_000


def test_skip_returns_question_to_deck_and_keeps_right(game):
    e, now = game
    ask(e, team=1, topic='hoahoc', level=1)
    before = e.snapshot()['remaining']['hoahoc']['1']
    qid = e.snapshot()['question']['id']
    e.skip()
    s = e.snapshot()
    assert s['phase'] == 'BOARD' and s['winner'] == 1  # đội vẫn giữ quyền chọn
    assert s['remaining']['hoahoc']['1'] == before + 1  # câu được trả về bộ
    e.select_topic('hoahoc'); e.select_level(1)
    assert e.snapshot()['question']['id'] == qid  # rút lại đúng câu vừa bỏ


def test_deck_exhaustion_raises(tmp_path):
    e, now = make_engine(tmp_path)
    e.start()
    for i in range(10):
        e.arm(); e.buzz(1); e.select_topic('tinhoc'); e.select_level(4)
        if i < 9:
            e.reveal(); e.next()
    with pytest.raises(RuleError):
        e.select_level(4)  # hết 10 câu mức 4 của Tin học


def test_next_requires_round_end_and_goes_to_wait(game):
    e, now = game
    ask(e, team=1)
    with pytest.raises(RuleError):
        e.next()  # câu chưa chốt (chưa REVEAL)
    e.judge('correct')
    e.next()
    s = e.snapshot()
    assert s['phase'] == 'WAIT' and s['winner'] is None and s['question'] is None


# ---------- bảo mật thông tin ----------
def test_answer_hidden_until_reveal(game):
    e, now = game
    ask(e, team=1)
    q = e.snapshot()['question']
    assert 'answer' not in q and 'explanation' not in q
    qh = e.snapshot(role='host')['question']
    assert 'answer' in qh  # MC thấy từ khi câu mở
    e.judge('correct')
    qp = e.snapshot()['question']
    assert 'answer' in qp  # REVEAL: mọi client đều thấy


def test_stale_round_commands_rejected(game):
    e, now = game
    ask(e, team=1)
    stale = e.snapshot()['round']
    e.judge('wrong'); e.reveal(); e.next()  # sang lượt mới (WAIT)
    e.arm(); e.buzz(2); e.select_topic('vietnam'); e.select_level(1)
    with pytest.raises(RuleError):
        e.judge('correct', expected_round=stale)


# ---------- đội & cài đặt ----------
def test_rename_team_persists_in_snapshot(game):
    e, now = game
    e.rename_team(1, 'Đội Bánh Mì', '#FFD23F')
    t = next(t for t in e.snapshot()['teams'] if t['id'] == 1)
    assert t['name'] == 'Đội Bánh Mì' and t['color'] == '#FFD23F'
    with pytest.raises(RuleError):
        e.rename_team(1, '')
    with pytest.raises(RuleError):
        e.rename_team(1, 'ok', 'not-a-color')


def test_settings_validation(game):
    e, now = game
    e.set_settings({'deduct_on_wrong': True})
    assert e.snapshot()['settings']['deduct_on_wrong'] is True
    with pytest.raises(RuleError):
        e.set_settings({'deduct_points': 0})
    with pytest.raises(RuleError):
        e.set_settings({'early_press_lock_ms': 5000})


# ---------- lưu trữ & khôi phục ----------
def test_state_survives_engine_restart(tmp_path):
    e, now = make_engine(tmp_path)
    e.start(); ask(e, team=2, level=3)
    e.judge('correct')
    phase_before = e.snapshot()['phase']
    e2, _ = make_engine(tmp_path, now_ms=now[0])
    s = e2.snapshot()
    assert s['phase'] == phase_before
    assert {t['id']: t['score'] for t in s['teams']}[2] == 30
    assert s['question']['id'] == e.snapshot()['question']['id']


def test_export_import_roundtrip(tmp_path):
    e, now = make_engine(tmp_path)
    e.start(); ask(e, team=1, topic='vietnam', level=2)
    e.judge('correct')
    data = e.export()
    assert data['app'] == 'duong-len-dinh-12-2'
    # simulate restart + state bị phá: engine mới, nhập lại state
    e2, _ = make_engine(tmp_path, now_ms=now[0] + 10)
    e2.adjust_score(1, 123, 'mess-up')  # phá điểm trước khi nhập
    e2.import_state(data)
    s = e2.snapshot()
    assert s['phase'] == 'REVEAL'
    assert {t['id']: t['score'] for t in s['teams']}[1] == 20
    assert s['question']['id'] == e.snapshot()['question']['id']


def test_reset_keeps_settings_and_clears_scores(game):
    e, now = game
    e.set_settings({'deduct_on_wrong': True})
    ask(e, team=4)
    e.judge('correct')
    e.reset()
    s = e.snapshot()
    assert s['phase'] == 'LOBBY'
    assert sum(t['score'] for t in s['teams']) == 0
    assert s['settings']['deduct_on_wrong'] is True


def test_flow_topic_played_flag_and_remaining(game):
    e, now = game
    ask(e, team=1, topic='kinhphap')
    s = e.snapshot()
    tp = next(t for t in s['topics'] if t['id'] == 'kinhphap')
    assert tp['played'] is True
    assert tp['remaining_total'] == 39  # 40 - 1 câu đã rút


def test_idle_timer_check_does_not_mutate_game(game):
    e, now = game
    v = e.snapshot()['version']
    assert e.tick() is False
    assert e.snapshot()['version'] == v
    # The fixture already called start(); repeat start() is a test error.
    assert e.tick() is False
    assert e.snapshot()['phase'] == 'WAIT'


def test_played_topic_can_be_reselected(game):
    # Chủ đề đã chơi vẫn chọn lại được — bởi chính đội đó hoặc đội khác giành quyền.
    e, now = game
    ask(e, team=1, topic='hoahoc')
    e.judge('correct')
    e.next()                       # hết lượt → WAIT
    ask(e, team=2, topic='hoahoc')  # đội khác giành quyền, chọn lại chủ đề đã chơi
    s = e.snapshot()
    assert s['phase'] == 'QUESTION'
    assert s['winner'] == 2
    e.judge('correct')
    e.next()
    ask(e, team=1, topic='hoahoc')  # chính đội cũ cũng chọn lại được
    s = e.snapshot()
    assert s['phase'] == 'QUESTION' and s['winner'] == 1
    tp = next(t for t in s['topics'] if t['id'] == 'hoahoc')
    assert tp['played'] is True and tp['remaining_total'] == 37
