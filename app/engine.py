"""Single-room, server-authoritative quiz. Durable SQLite transactions serialize commands.

Cập nhật 18/10/2026 theo yêu cầu chủ dự án:
- 5 nhóm: Nhóm 1, 2, 3, 5, 6 (không có Nhóm 4).
- Tranh quyền không giới hạn thời gian; yêu cầu hợp lệ đầu tiên tại server thắng.
- Điện thoại chỉ buzz. MC chọn mức, bấm bắt đầu đồng hồ 15 giây sau khi câu đã
  chiếu, và chốt đáp án thay nhóm đang giữ quyền.
"""
import hashlib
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
    def __init__(self, path, clock=None, rng=None):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock or (lambda: int(time.time() * 1000))
        self.rng = rng or random.Random(random.SystemRandom().getrandbits(64))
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
            CREATE TABLE IF NOT EXISTS decks(level INTEGER PRIMARY KEY, remaining TEXT NOT NULL,
              cycle INTEGER NOT NULL DEFAULT 0, last_used TEXT NOT NULL DEFAULT '[]', sig TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS commands(request_id TEXT PRIMARY KEY, at_ms INTEGER, detail TEXT);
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
                    paused=False, remaining_ms=None, run_ms=0,
                    answer=None, verdict=None, selected_seed=None, attempted=[])

    def get(self, c):
        return json.loads(c.execute('SELECT data FROM state WHERE id=1').fetchone()[0])

    def save(self, c, s):
        s['version'] += 1
        c.execute('INSERT OR REPLACE INTO state(id,data) VALUES(1,?)', (json.dumps(s),))

    def audit(self, c, s, team, kind, detail=''):
        c.execute('INSERT INTO attempts(round,team,kind,at_ms,detail) VALUES(?,?,?,?,?)',
                  (s['round'], team, kind, self.clock(), str(detail)))

    def _bank_sig(self):
        # Dấu nhận diện ngân hàng: đổi nội dung/id câu → bộ bài được lập lại ở lần Start kế.
        payload = sorted((q['id'], q['level'], q['correct']) for q in self.bank.values())
        return hashlib.sha256(json.dumps(payload).encode()).hexdigest()

    def _draw(self, c, level, ids, need, sig):
        # Bộ bài chống lặp theo mức: xáo 16 ID, mỗi trận rút `need` ID, giữ phần còn lại
        # trong SQLite tách khỏi state trận (Reset không xáo lại bộ bài).
        row = c.execute('SELECT remaining,cycle,last_used,sig FROM decks WHERE level=?', (level,)).fetchone()
        if row and row['sig'] == sig:
            remaining = json.loads(row['remaining'])
            cycle = row['cycle']
            last = json.loads(row['last_used'])
        else:
            # Bỏ bộ cũ khi ngân hàng đổi (thêm/bớt/sửa câu): lập lại sạch, rõ ràng.
            remaining = []; cycle = 0; last = []
        if len(remaining) < need:
            # Chu kỳ mới: xáo lại cả kho của mức; đẩy các ID của trận liền trước xuống cuối
            # để chu kỳ mới ưu tiên câu chưa vừa chơi (kho hữu hạn nên không hứa tuyệt đối).
            full = list(ids)
            self.rng.shuffle(full)
            for i in last:
                if i in full:
                    full.remove(i); full.append(i)
            remaining = full; cycle += 1
        drawn = remaining[:need]
        remaining = remaining[need:]
        c.execute('INSERT OR REPLACE INTO decks(level,remaining,cycle,last_used,sig) VALUES(?,?,?,?,?)',
                  (level, json.dumps(remaining), cycle, json.dumps(drawn), sig))
        return drawn

    def start(self):
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'LOBBY': raise RuleError('Trận đã bắt đầu.')
            tickets = list(range(1, len(TEAM_IDS) + 1)); self.rng.shuffle(tickets)
            for n, t in zip(TEAM_IDS, tickets):
                c.execute('UPDATE teams SET ticket=? WHERE id=?', (-t, n))
            c.execute('UPDATE teams SET ticket=-ticket')
            sig = self._bank_sig()
            pools = {}
            for level in LEVELS:
                ids = [q['id'] for q in self.bank.values() if q['level'] == level]
                pools[str(level)] = self._draw(c, level, ids, 2, sig)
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
                     deadline=None, opened_at=None, begun_at=None, attempted=[],
                     paused=False, remaining_ms=None, run_ms=0)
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
                 deadline=None, begun_at=None, answer=None, verdict=None,
                 paused=False, remaining_ms=None, run_ms=0)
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
            if s['phase'] != 'QUESTION_OPEN' or s['deadline'] is not None or s.get('paused'):
                raise RuleError('Đồng hồ đã bắt đầu, đang tạm dừng hoặc câu chưa mở.')
            s['deadline'] = self.clock() + 15000
            s['begun_at'] = self.clock()
            s['run_ms'] = 0; s['paused'] = False; s['remaining_ms'] = None
            self.audit(c, s, s['winner'], 'BEGIN_TIMER'); self.save(c, s)

    def pause(self, expected_round=None):
        # MC tạm dừng: đóng băng phần thời gian còn lại. Hết giờ thật thì timeout luôn,
        # không cho "hồi sinh" câu bằng pause sau hạn.
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Yêu cầu thuộc vòng cũ.')
            if s['phase'] != 'QUESTION_OPEN' or not s['deadline']:
                raise RuleError('Đồng hồ chưa chạy nên không thể tạm dừng.')
            now = self.clock(); remaining = s['deadline'] - now
            self.audit(c, s, s['winner'], 'PAUSE')
            if remaining <= 0:
                self._reveal(c, s, None); self.save(c, s); return
            s['run_ms'] = (s.get('run_ms') or 0) + (now - (s['begun_at'] or now))
            s['paused'] = True; s['remaining_ms'] = remaining
            s['deadline'] = None; s['begun_at'] = None
            self.save(c, s)

    def resume(self, expected_round=None):
        # Chạy tiếp đúng phần thời gian còn lại đã lưu; không cấp lại 15 giây.
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Yêu cầu thuộc vòng cũ.')
            if s['phase'] != 'QUESTION_OPEN' or not s.get('paused'):
                raise RuleError('Không có đồng hồ nào đang tạm dừng.')
            now = self.clock()
            s['paused'] = False; s['deadline'] = now + (s['remaining_ms'] or 0)
            s['begun_at'] = now; s['remaining_ms'] = None
            self.audit(c, s, s['winner'], 'RESUME'); self.save(c, s)

    def _reveal(self, c, s, choice):
        q = self.bank[s['question']]
        # Tie-break chỉ tính thời gian đồng hồ THẬT SỰ chạy: các khoảng pause bị loại.
        if s.get('paused'):
            elapsed = max(0, s.get('run_ms') or 0)
        elif s.get('begun_at'):
            elapsed = max(0, (s.get('run_ms') or 0) + self.clock() - s['begun_at'])
        else:
            elapsed = max(0, self.clock() - (s['opened_at'] or self.clock()))
        correct = choice == q['correct']
        if correct:
            c.execute('UPDATE teams SET score=score+?,correct=correct+1,correct_ms=correct_ms+? WHERE id=?',
                      (q['level'], elapsed, s['winner']))
        s.update(phase='REVEAL', answer=choice, verdict='correct' if correct else ('timeout' if choice is None else 'wrong'),
                 deadline=None, elapsed_ms=min(elapsed, 15000),
                 paused=False, remaining_ms=None)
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
            # Bộ bài chống lặp KHÔNG bị xáo lại khi reset trận.
            self.audit(c, old, None, 'HOST_RESET'); self.save(c, s)

    def add_score(self, team, delta, request_id):
        # Cộng nhanh +1…+4 một lần bấm; cùng request_id chỉ cộng đúng một lần (idempotent).
        if team not in TEAM_IDS: raise RuleError('Nhóm không hợp lệ.')
        if isinstance(delta, bool) or not isinstance(delta, int) or not 1 <= delta <= 4:
            raise RuleError('Cộng nhanh chỉ nhận +1, +2, +3 hoặc +4.')
        with self.tx() as c:
            if c.execute('SELECT 1 FROM commands WHERE request_id=?', (request_id,)).fetchone():
                return  # retry của lệnh cũ: không cộng lần hai
            c.execute('INSERT INTO commands(request_id,at_ms,detail) VALUES(?,?,?)',
                      (request_id, self.clock(), f'add:{team}:delta{delta}'))
            before = c.execute('SELECT score FROM teams WHERE id=?', (team,)).fetchone()[0]
            c.execute('UPDATE teams SET score=score+? WHERE id=?', (delta, team))
            after = c.execute('SELECT score FROM teams WHERE id=?', (team,)).fetchone()[0]
            s = self.get(c)
            self.audit(c, s, team, 'SCORE_ADD',
                       json.dumps({'delta': delta, 'before': before, 'after': after, 'request_id': request_id}))
            self.save(c, s)

    def set_score(self, team, total, expected=None):
        # Đặt lại TỔNG điểm bằng tay. `expected` là điểm MC thấy lúc mở ô nhập —
        # nếu một câu vừa tự cộng điểm trong lúc MC gõ thì báo rõ thay vì ghi đè lặng lẽ.
        if team not in TEAM_IDS: raise RuleError('Nhóm không hợp lệ.')
        if isinstance(total, bool) or not isinstance(total, int) or not 0 <= total <= 9999:
            raise RuleError('Tổng điểm là số nguyên từ 0 đến 9999.')
        with self.tx() as c:
            before = c.execute('SELECT score FROM teams WHERE id=?', (team,)).fetchone()[0]
            if expected is not None and expected != before:
                name = c.execute('SELECT name FROM teams WHERE id=?', (team,)).fetchone()[0]
                raise RuleError(f'Điểm {name} vừa thay đổi thành {before} (không còn là {expected}). '
                                f'Xem lại số mới rồi bấm Lưu.')
            c.execute('UPDATE teams SET score=? WHERE id=?', (total, team))
            s = self.get(c)
            self.audit(c, s, team, 'SCORE_SET', json.dumps({'before': before, 'after': total, 'expected': expected}))
            self.save(c, s)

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
