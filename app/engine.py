"""Single-room, server-authoritative quiz. Durable SQLite transactions serialize commands.

Cập nhật 18/10/2026 theo yêu cầu chủ dự án:
- 5 nhóm: Nhóm 1, 2, 3, 5, 6 (không có Nhóm 4).
- Tranh quyền không giới hạn thời gian; yêu cầu hợp lệ đầu tiên tại server thắng.
- Điện thoại chỉ buzz. MC chọn mức, bấm bắt đầu đồng hồ 15 giây sau khi câu đã
  chiếu, và chốt đáp án thay nhóm đang giữ quyền.
"""
import json
import random
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEAM_IDS = (1, 2, 3, 5, 6)
LEVELS = {1: 'Dễ', 2: 'Bình thường', 3: 'Khó', 4: 'Lục Địa'}
COLORS = {1: '#a52f32', 2: '#486b50', 3: '#355f7a', 5: '#745b86', 6: '#a35438'}

class RuleError(Exception):
    pass

class Engine:
    def __init__(self, path, clock=None):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock or (lambda: int(time.time() * 1000))
        self.lock = threading.RLock()
        with self.tx() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS teams(id INTEGER PRIMARY KEY, name TEXT, color TEXT,
              score INTEGER DEFAULT 0, correct INTEGER DEFAULT 0, correct_ms INTEGER DEFAULT 0,
              ticket INTEGER UNIQUE, qr_version INTEGER DEFAULT 1);
            CREATE TABLE IF NOT EXISTS attempts(seq INTEGER PRIMARY KEY AUTOINCREMENT,
              round INTEGER, team INTEGER, kind TEXT, at_ms INTEGER, detail TEXT);
            CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, role TEXT, team INTEGER, expires INTEGER);
            ''')
            if not c.execute('SELECT 1 FROM state').fetchone():
                for slot, n in enumerate(TEAM_IDS, 1):
                    c.execute('INSERT INTO teams(id,name,color,ticket) VALUES(?,?,?,?)',
                              (n, f'Nhóm {n}', COLORS[n], slot))
                self.save(c, self.blank())
        self.bank = {q['id']: q for q in json.loads((ROOT/'questions/bank.json').read_text())}

    @contextmanager
    def tx(self):
        with self.lock:
            c = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            c.row_factory = sqlite3.Row
            c.execute('PRAGMA journal_mode=WAL')
            c.execute('PRAGMA busy_timeout=5000')
            c.execute('BEGIN IMMEDIATE')
            try:
                yield c
                c.commit()
            except Exception:
                c.rollback()
                raise
            finally:
                c.close()

    def blank(self):
        return dict(phase='LOBBY', version=0, round=0, total=8, pools={}, winner=None,
                    question=None, deadline=None, opened_at=None, begun_at=None,
                    answer=None, verdict=None, selected_seed=None, attempted=[])

    def get(self, c):
        return json.loads(c.execute('SELECT data FROM state WHERE id=1').fetchone()[0])

    def save(self, c, s):
        s['version'] += 1
        c.execute('INSERT OR REPLACE INTO state(id,data) VALUES(1,?)', (json.dumps(s),))

    def audit(self, c, s, team, kind, detail=''):
        c.execute('INSERT INTO attempts(round,team,kind,at_ms,detail) VALUES(?,?,?,?,?)',
                  (s['round'], team, kind, self.clock(), str(detail)))

    def start(self):
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'LOBBY': raise RuleError('Trận đã bắt đầu.')
            rng = random.Random(random.SystemRandom().getrandbits(64))
            tickets = list(range(1, len(TEAM_IDS) + 1)); rng.shuffle(tickets)
            for n, t in zip(TEAM_IDS, tickets):
                c.execute('UPDATE teams SET ticket=? WHERE id=?', (-t, n))
            c.execute('UPDATE teams SET ticket=-ticket')
            pools = {}
            for level in LEVELS:
                ids = [q['id'] for q in self.bank.values() if q['level'] == level]
                rng.shuffle(ids); pools[str(level)] = ids[:2]
            s.update(pools=pools, round=1, phase='READY', total=8)
            self.save(c, s)

    def open_buzz(self):
        # Nút mở không có đồng hồ: giữ mở cho đến khi có nhóm bấm hợp lệ đầu tiên.
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] not in ('READY', 'REVEAL'): raise RuleError('Chưa thể mở nút.')
            if s['phase'] == 'REVEAL':
                if not any(s['pools'].values()):
                    s.update(phase='FINISHED', deadline=None); self.save(c, s); return
                s['round'] += 1
            s.update(phase='BUZZ_OPEN', winner=None, question=None, answer=None, verdict=None,
                     deadline=None, opened_at=None, begun_at=None, attempted=[])
            self.save(c, s)

    def buzz(self, team, expected_round=None):
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Yêu cầu thuộc vòng cũ.')
            if team not in TEAM_IDS: raise RuleError('Nhóm không hợp lệ.')
            if s['phase'] != 'BUZZ_OPEN': raise RuleError('Nút chưa mở hoặc đã có nhóm giành quyền.')
            self.audit(c, s, team, 'BUZZ_WIN')
            s.update(phase='PICK_LEVEL', winner=team, deadline=None, begun_at=None)
            self.save(c, s)

    def assign(self, team):
        # MC phân quyền thủ công khi nút đang mở (ví dụ không nhóm dám bấm).
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'BUZZ_OPEN' or team not in TEAM_IDS:
                raise RuleError('Chỉ phân quyền khi nút đang mở.')
            s.update(phase='PICK_LEVEL', winner=team, deadline=None, begun_at=None)
            self.audit(c, s, team, 'HOST_ASSIGN'); self.save(c, s)

    def _pick(self, c, s, level):
        pool = s['pools'].get(str(level), [])
        if not pool: raise RuleError('Mức này đã hết câu hỏi. Chọn mức còn câu.')
        # Tiny durable FIFO list: N<=2. No heap/tree needed; persisted JSON is atomic.
        qid = pool.pop(0)
        # Câu chiếu ngay nhưng đồng hồ 15 giây CHỈ chạy khi MC bấm bắt đầu (deadline=None).
        s.update(phase='QUESTION_OPEN', question=qid, opened_at=self.clock(),
                 deadline=None, begun_at=None, answer=None, verdict=None)
        self.audit(c, s, s['winner'], 'PICK', level)

    def pick(self, level, expected_round=None):
        # MC chọn mức cho nhóm thắng; không giới hạn thời gian chọn.
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Yêu cầu thuộc vòng cũ.')
            if s['phase'] != 'PICK_LEVEL': raise RuleError('Chưa có nhóm giành quyền để chọn mức.')
            self._pick(c, s, level); self.save(c, s)

    def begin(self, expected_round=None):
        # MC bấm bắt đầu sau khi câu đã hiện trên máy chiếu; từ đây server giữ hạn 15 giây.
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Yêu cầu thuộc vòng cũ.')
            if s['phase'] != 'QUESTION_OPEN' or s['deadline'] is not None:
                raise RuleError('Đồng hồ đã bắt đầu hoặc câu chưa mở.')
            s['deadline'] = self.clock() + 15000
            s['begun_at'] = self.clock()
            self.audit(c, s, s['winner'], 'BEGIN_TIMER'); self.save(c, s)

    def _reveal(self, c, s, choice):
        q = self.bank[s['question']]
        elapsed = max(0, self.clock() - (s['begun_at'] or s['opened_at']))
        correct = choice == q['correct']
        if correct:
            c.execute('UPDATE teams SET score=score+?,correct=correct+1,correct_ms=correct_ms+? WHERE id=?',
                      (q['level'], elapsed, s['winner']))
        s.update(phase='REVEAL', answer=choice, verdict='correct' if correct else ('timeout' if choice is None else 'wrong'),
                 deadline=None, elapsed_ms=min(elapsed, 15000))
        self.audit(c, s, s['winner'], 'ANSWER', choice if choice else 'TIMEOUT')

    def answer(self, choice, expected_round=None):
        # MC chốt đáp án thay nhóm đang giữ quyền. Chốt là mất quyền đổi.
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Yêu cầu thuộc vòng cũ.')
            if s['phase'] != 'QUESTION_OPEN': raise RuleError('Câu chưa mở hoặc đã chốt.')
            if choice not in 'ABCD' or len(choice) != 1: raise RuleError('Chọn A, B, C hoặc D.')
            if s['deadline'] is not None and self.clock() >= s['deadline']: raise RuleError('Đã hết 15 giây.')
            self._reveal(c, s, choice); self.save(c, s)

    def tick(self):
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'QUESTION_OPEN' or not s['deadline'] or self.clock() < s['deadline']:
                return
            self._reveal(c, s, None)
            self.save(c, s)

    def reset(self):
        with self.tx() as c:
            old = self.get(c); s = self.blank(); s['version'] = old['version']
            c.execute('UPDATE teams SET score=0,correct=0,correct_ms=0')
            self.audit(c, old, None, 'HOST_RESET'); self.save(c, s)

    def snapshot(self):
        with self.tx() as c:
            s = self.get(c)
            teams = [dict(r) for r in c.execute('SELECT id,name,color,score,correct,correct_ms,ticket FROM teams')]
        ranked = sorted(teams, key=lambda t: (-t['score'], -t['correct'], t['correct_ms'], t['ticket']))
        for rank, t in enumerate(ranked, 1): t['rank'] = rank
        out = {k: v for k, v in s.items() if k not in ('pools', 'selected_seed', 'attempted')}
        out.update(server_now=self.clock(), teams=ranked, remaining={k: len(v) for k, v in s['pools'].items()},
                   remaining_total=sum(map(len, s['pools'].values())))
        if s['question'] and s['phase'] in ('QUESTION_OPEN', 'REVEAL'):
            q = self.bank[s['question']]
            out['question'] = {k: q[k] for k in ('id', 'level', 'prompt', 'options')}
            if s['phase'] == 'REVEAL': out['question'].update({k: q[k] for k in ('correct', 'explanation', 'source', 'script')})
        else: out['question'] = None
        return out
