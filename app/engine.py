"""Đường lên đỉnh 12/2 — engine game lớp học, server-authoritative.

Durable SQLite transactions serialize mọi lệnh: yêu cầu hợp lệ đầu tiên mà
server COMMIT được là đội giành quyền (fairness theo thứ tự nhận).

Luồng mỗi lượt (theo chủ dự án): LOBBY → WAIT (chờ MC ra lệnh) → MC MỞ CHUÔNG
→ BUZZ (các đội giành nhau bấm trên điện thoại) → đội thắng quyền → BOARD
(đội thắng được CHỌN CHỦ ĐỀ — MC bấm giúp) → LEVEL (chọn mức) → QUESTION
(câu chiếu, đồng hồ chạy ngay cho đội trả lời) → REVEAL → WAIT → … → PODIUM.
MC chấm Đúng/Sai; sai có thể trừ điểm (cài đặt), mở lại chuông (lượt bấm mới,
đội mới giành quyền chọn) hoặc hiện đáp án.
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
TEAM_IDS = (1, 2, 3, 4)
PHASES = ('LOBBY', 'WAIT', 'BUZZ', 'BOARD', 'LEVEL', 'QUESTION', 'REVEAL', 'PODIUM')


class RuleError(Exception):
    pass


def default_config():
    return json.loads((ROOT / 'data/config.json').read_text())


class Engine:
    @staticmethod
    def _load_json(x, fallback_path):
        if x is None: return json.loads(fallback_path.read_text())
        if isinstance(x, (str, Path)): return json.loads(Path(x).read_text())
        return x

    def __init__(self, path, clock=None, rng=None, config=None, bank=None):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock or (lambda: int(time.time() * 1000))
        self.rng = rng or random.Random(random.SystemRandom().getrandbits(64))
        self.config = self._load_json(config, ROOT / 'data/config.json')
        raw_bank = self._load_json(bank, ROOT / 'data/questions.json')
        self.bank = {q['id']: q for q in raw_bank}
        self.levels = {l['level']: l for l in self.config['levels']}
        self.topics = {t['id']: t for t in self.config['topics']}
        self.lock = threading.RLock()
        setup = sqlite3.connect(self.path)
        try:
            setup.execute('PRAGMA journal_mode=WAL')
        finally:
            setup.close()
        with self.tx() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS teams(id INTEGER PRIMARY KEY, name TEXT, color TEXT,
              score INTEGER DEFAULT 0, correct INTEGER DEFAULT 0, qr_version INTEGER DEFAULT 1);
            CREATE TABLE IF NOT EXISTS attempts(seq INTEGER PRIMARY KEY AUTOINCREMENT,
              round INTEGER, team INTEGER, kind TEXT, at_ms INTEGER, detail TEXT);
            CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, role TEXT, team INTEGER, expires INTEGER);
            CREATE TABLE IF NOT EXISTS commands(request_id TEXT PRIMARY KEY, at_ms INTEGER, detail TEXT);
            ''')
            # Cấu hình teams theo config.json: thêm slot mới, không ghi đè tên MC đã sửa.
            for t in self.config['teams']:
                c.execute('INSERT OR IGNORE INTO teams(id,name,color) VALUES(?,?,?)', (t['id'], t['name'], t['color']))
            if not c.execute('SELECT 1 FROM state').fetchone():
                self.save(c, self.blank())
            else:
                # Sync settings mặc định cho các khóa mới.
                s = self.get(c)
                merged = dict(self.config.get('settings', {}))
                merged.update(s.get('settings') or {})
                s['settings'] = merged
                self.save(c, s)

    @contextmanager
    def tx(self):
        with self.lock:
            c = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            c.row_factory = sqlite3.Row
            c.execute('BEGIN IMMEDIATE')
            try:
                yield c
                c.commit()
            except Exception:
                c.rollback()
                raise
            finally:
                c.close()

    @contextmanager
    def read(self):
        """Read snapshot/session data without reserving a write lock."""
        with self.lock:
            c = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            c.row_factory = sqlite3.Row
            try:
                yield c
            finally:
                c.close()

    # ---------- state cơ bản ----------
    def blank(self):
        return dict(phase='LOBBY', version=0, round=0, topic=None, level=None,
                    question=None, deadline=None, paused=False, remaining_ms=None, frozen_ms=None,
                    opened_at=None, winner=None, buzz_queue=[], locked=[], early={},
                    press_locks={}, verdict=None, awarded=None, wrong_shown=False,
                    deck={}, played_topics=[], last_score=None,
                    settings=dict(self.config.get('settings', {})))

    def get(self, c):
        return json.loads(c.execute('SELECT data FROM state WHERE id=1').fetchone()[0])

    def save(self, c, s):
        s['version'] += 1
        c.execute('INSERT OR REPLACE INTO state(id,data) VALUES(1,?)', (json.dumps(s),))

    def audit(self, c, s, team, kind, detail=''):
        c.execute('INSERT INTO attempts(round,team,kind,at_ms,detail) VALUES(?,?,?,?,?)',
                  (s['round'], team, kind, self.clock(), str(detail)))

    def _shuffle_deck(self):
        deck = {}
        for tp in self.topics:
            deck[tp] = {}
            for lv in self.levels:
                ids = sorted(q['id'] for q in self.bank.values() if q['topic'] == tp and q['level'] == lv)
                self.rng.shuffle(ids)
                deck[tp][str(lv)] = ids
        return deck

    def _remaining(self, s):
        rem = {}
        for tp, lvls in (s.get('deck') or {}).items():
            rem[tp] = {int(k): len(v) for k, v in lvls.items()}
            rem[tp]['total'] = sum(rem[tp].values())
        return rem

    def _level_points(self, level):
        return int(self.levels.get(level, {}).get('points', 0))

    def _team_name(self, c, team):
        row = c.execute('SELECT name FROM teams WHERE id=?', (team,)).fetchone()
        return row[0] if row else f'Đội {team}'

    def _add(self, c, team, delta):
        c.execute('UPDATE teams SET score=MAX(0, score+?) WHERE id=?', (delta, team))

    # ---------- lệnh MC ----------
    def start(self):
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'LOBBY': raise RuleError('Trận đã bắt đầu rồi.')
            s.update(phase='WAIT', deck=self._shuffle_deck(), round=0)
            s['played_topics'] = []
            self.audit(c, s, None, 'START'); self.save(c, s)

    def select_topic(self, topic):
        # Đội thắng quyền bấm chuông được chọn chủ đề (MC bấm giúp trên /host).
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'BOARD': raise RuleError('Chỉ chọn chủ đề sau khi có đội giành quyền.')
            if not s.get('winner'): raise RuleError('Chưa có đội nào giành quyền chọn.')
            if topic not in self.topics: raise RuleError('Chủ đề không tồn tại.')
            rem = self._remaining(s)
            if rem.get(topic, {}).get('total', 0) == 0: raise RuleError('Chủ đề này đã hết câu hỏi.')
            s.update(topic=topic, phase='LEVEL')
            self.audit(c, s, None, 'TOPIC', topic); self.save(c, s)

    def select_level(self, level):
        # Chọn mức xong → câu chiếu ngay, đồng hồ mức chạy ngay cho đội trả lời
        # (chuông đã xong TRƯỚC khi ra câu — luồng mới).
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'LEVEL': raise RuleError('Chưa ở bước chọn mức độ.')
            if level not in self.levels: raise RuleError('Mức độ không tồn tại.')
            pool = s['deck'].get(s['topic'], {}).get(str(level), [])
            if not pool: raise RuleError('Mức này đã hết câu hỏi trong chủ đề này.')
            qid = pool.pop(0)
            if s['topic'] not in s['played_topics']: s['played_topics'].append(s['topic'])
            now = self.clock()
            s.update(phase='QUESTION', level=level, question=qid, round=s['round'] + 1,
                     verdict=None, awarded=None, wrong_shown=False,
                     deadline=now + int(self.levels[level]['timer']) * 1000,
                     paused=False, remaining_ms=None, frozen_ms=None,
                     opened_at=now, early={}, press_locks={})
            self.audit(c, s, None, 'DRAW', f'{qid} L{level}'); self.save(c, s)

    def arm(self, expected_round=None):
        # MC ra hiệu lệnh: MỞ CHUÔNG — các đội giành nhau bấm trên điện thoại.
        # Đồng hồ mức KHÔNG chạy ở pha này (câu chưa rút); chỉ mở từ WAIT.
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'WAIT': raise RuleError('Chỉ mở chuông khi đang chờ mở lượt.')
            now = self.clock()
            locks = {}
            window = int(s['settings'].get('early_press_lock_ms') or 0)
            if window > 0:
                for team, ms in (s.get('early') or {}).items():
                    if now - ms < 3000: locks[str(team)] = now + window
            s.update(phase='BUZZ', deadline=None, paused=False, frozen_ms=None,
                     remaining_ms=None, winner=None, buzz_queue=[], press_locks=locks)
            self.audit(c, s, None, 'ARM'); self.save(c, s)

    def disarm(self):
        # Đóng chuông khi chưa ai bấm (bấm nhầm/không đội nào giành được).
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'BUZZ': raise RuleError('Chuông không đang mở.')
            s.update(phase='WAIT', winner=None, buzz_queue=[])
            self.audit(c, s, None, 'DISARM'); self.save(c, s)

    def buzz(self, team, expected_round=None):
        # Nghiệp vụ bấm chuông từ điện thoại.
        # - BUZZ: đội đầu tiên COMMIT thành công GIÀNH QUYỀN → chọn chủ đề.
        # - Các pha khác: bấm sớm/lạc → ghi nhận nhưng bỏ qua (không trừ điểm).
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Yêu cầu thuộc lượt cũ.')
            if team not in TEAM_IDS: raise RuleError('Đội không hợp lệ.')
            if str(team) in (s.get('press_locks') or {}) and self.clock() < s['press_locks'][str(team)]:
                raise RuleError('Bấm quá sớm — chờ một nhịp rồi thử lại.')
            if s['phase'] == 'BUZZ':
                s.update(phase='BOARD', winner=team, buzz_queue=[team],
                         topic=None, level=None, question=None, deadline=None,
                         paused=False, remaining_ms=None, frozen_ms=None, wrong_shown=False)
                self.audit(c, s, team, 'BUZZ_WIN'); self.save(c, s)
                return
            s.setdefault('early', {})[str(team)] = self.clock()
            self.audit(c, s, team, 'EARLY_IGNORED'); self.save(c, s)

    def judge(self, verdict, expected_round=None):
        # Chấm Đúng/Sai khi câu đang chiếu (đội thắng quyền đang trả lời).
        # Đúng → cộng điểm mức, sang REVEAL.
        # Sai → KHÔNG tự hiện đáp án: giữ QUESTION, MC chọn "mở lại chuông"
        # (lượt bấm mới, đội mới giành quyền chọn) hoặc "hiện đáp án".
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'QUESTION': raise RuleError('Chưa có câu hỏi nào đang chiếu để chấm.')
            if not s.get('winner'): raise RuleError('Chưa có đội nào giành quyền trả lời.')
            if verdict == 'correct':
                pts = self._level_points(s['level'])
                self._add(c, s['winner'], pts)
                c.execute('UPDATE teams SET correct=correct+1 WHERE id=?', (s['winner'],))
                s.update(verdict='correct', awarded=pts, phase='REVEAL', wrong_shown=False,
                         deadline=None, paused=False, remaining_ms=None, frozen_ms=None)
                s['last_score'] = {'kind': 'judge', 'team': s['winner'], 'delta': pts,
                                   'label': f'+{pts} {self._team_name(c, s["winner"])} (đúng)'}
                self.audit(c, s, s['winner'], 'JUDGE_CORRECT', pts)
            elif verdict == 'wrong':
                ded = int(s['settings'].get('deduct_points') or 0) if s['settings'].get('deduct_on_wrong') else 0
                if ded > 0:
                    self._add(c, s['winner'], -ded)
                    s['last_score'] = {'kind': 'judge', 'team': s['winner'], 'delta': -ded,
                                       'label': f'−{ded} {self._team_name(c, s["winner"])} (sai)'}
                s['verdict'] = 'wrong'
                s['wrong_shown'] = True
                self.audit(c, s, s['winner'], 'JUDGE_WRONG', ded)
            else:
                raise RuleError('Chỉ chấm Đúng hoặc Sai.')
            self.save(c, s)

    def reveal(self, expected_round=None):
        # MC chủ động hiện đáp án (kể cả khi chưa chấm).
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'QUESTION': raise RuleError('Chỉ hiện đáp án khi câu hỏi đang chiếu.')
            s.update(phase='REVEAL', deadline=None, paused=False, frozen_ms=None, remaining_ms=None)
            self.audit(c, s, None, 'REVEAL'); self.save(c, s)

    def rearm(self, expected_round=None):
        # Mở lại chuông sau khi đội trả lời sai: lượt bấm MỚI, đội thắng quyền
        # mới sẽ chọn chủ đề/mức khác (câu cũ vẫn nằm trong bộ đã rút).
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'QUESTION': raise RuleError('Chỉ mở lại chuông khi câu đang chiếu.')
            s.update(phase='BUZZ', winner=None, buzz_queue=[], wrong_shown=False, verdict=None,
                     awarded=None, topic=None, level=None, question=None,
                     deadline=None, frozen_ms=None, paused=False, remaining_ms=None)
            self.audit(c, s, None, 'REARM'); self.save(c, s)

    def pause(self, expected_round=None):
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'QUESTION' or not s['deadline']: raise RuleError('Đồng hồ chưa chạy.')
            now = self.clock(); remaining = s['deadline'] - now
            if remaining <= 0: remaining = 0
            s.update(paused=True, remaining_ms=remaining, deadline=None, frozen_ms=remaining)
            self.audit(c, s, None, 'PAUSE'); self.save(c, s)

    def resume(self, expected_round=None):
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'QUESTION' or not s['paused']: raise RuleError('Không có đồng hồ đang tạm dừng.')
            now = self.clock()
            s.update(paused=False, deadline=now + (s.get('remaining_ms') or 0), remaining_ms=None)
            self.audit(c, s, None, 'RESUME'); self.save(c, s)

    def reset_timer(self, expected_round=None):
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'QUESTION': raise RuleError('Chỉ đặt lại đồng hồ khi câu đang chiếu.')
            s.update(deadline=self.clock() + int(self.levels[s['level']]['timer']) * 1000,
                     paused=False, remaining_ms=None, frozen_ms=None)
            self.audit(c, s, None, 'RESET_TIMER'); self.save(c, s)

    def skip(self, expected_round=None):
        # Bỏ câu đang chiếu: trả câu về đầu bộ, đội vẫn giữ quyền chọn
        # (quay lại bảng chủ đề để chọn chủ đề/mức khác).
        with self.tx() as c:
            s = self.get(c)
            if expected_round is not None and expected_round != s['round']: raise RuleError('Lệnh thuộc lượt cũ.')
            if s['phase'] != 'QUESTION': raise RuleError('Chỉ bỏ được câu khi câu đang chiếu.')
            if s['question']:
                s['deck'].setdefault(s['topic'], {}).setdefault(str(s['level']), []).insert(0, s['question'])
            s.update(phase='BOARD', question=None, level=None, round=max(0, s['round'] - 1),
                     verdict=None, awarded=None, wrong_shown=False,
                     deadline=None, paused=False, remaining_ms=None, frozen_ms=None)
            self.audit(c, s, None, 'SKIP'); self.save(c, s)

    def next(self):
        # Chốt lượt: về trạng thái chờ MC mở chuông cho lượt mới.
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'REVEAL': raise RuleError('Chỉ chốt lượt sau khi hiện đáp án.')
            s.update(phase='WAIT', question=None, level=None, topic=None, winner=None, buzz_queue=[],
                     locked=[], verdict=None, awarded=None, deadline=None, paused=False,
                     remaining_ms=None, frozen_ms=None, wrong_shown=False)
            self.audit(c, s, None, 'NEXT'); self.save(c, s)

    def finish(self):
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] == 'LOBBY': raise RuleError('Trận chưa bắt đầu.')
            s.update(phase='PODIUM', question=None, winner=None, deadline=None, paused=False, frozen_ms=None)
            self.audit(c, s, None, 'FINISH'); self.save(c, s)

    # ---------- điểm ----------
    def adjust_score(self, team, delta, request_id):
        if team not in TEAM_IDS: raise RuleError('Đội không hợp lệ.')
        if not isinstance(delta, int) or isinstance(delta, bool) or not -999 <= delta <= 999 or delta == 0:
            raise RuleError('Điểm điều chỉnh phải khác 0, trong khoảng ±999.')
        with self.tx() as c:
            if c.execute('SELECT 1 FROM commands WHERE request_id=?', (request_id,)).fetchone():
                return
            c.execute('INSERT INTO commands(request_id,at_ms,detail) VALUES(?,?,?)',
                      (request_id, self.clock(), f'adj:{team}:{delta}'))
            before = c.execute('SELECT score FROM teams WHERE id=?', (team,)).fetchone()[0]
            self._add(c, team, delta)
            after = c.execute('SELECT score FROM teams WHERE id=?', (team,)).fetchone()[0]
            s = self.get(c)
            s['last_score'] = {'kind': 'adjust', 'team': team, 'delta': delta,
                               'label': f'{delta:+d} {self._team_name(c, team)}'}
            self.audit(c, s, team, 'SCORE_ADJ', json.dumps({'before': before, 'after': after}))
            self.save(c, s)

    def set_score(self, team, total, expected=None):
        if team not in TEAM_IDS: raise RuleError('Đội không hợp lệ.')
        if not isinstance(total, int) or isinstance(total, bool) or not -999 <= total <= 9999:
            raise RuleError('Tổng điểm là số nguyên từ -999 đến 9999.')
        with self.tx() as c:
            before = c.execute('SELECT score FROM teams WHERE id=?', (team,)).fetchone()[0]
            if expected is not None and expected != before:
                raise RuleError(f'Điểm {self._team_name(c, team)} vừa đổi thành {before} (không còn là {expected}). Tải lại rồi lưu nhé.')
            c.execute('UPDATE teams SET score=? WHERE id=?', (total, team))
            s = self.get(c)
            s['last_score'] = {'kind': 'set', 'team': team, 'delta': total - before,
                               'label': f'đặt {self._team_name(c, team)} = {total}'}
            self.audit(c, s, team, 'SCORE_SET', json.dumps({'before': before, 'after': total}))
            self.save(c, s)

    def undo(self):
        with self.tx() as c:
            s = self.get(c)
            ls = s.get('last_score')
            if not ls: raise RuleError('Không có thao tác điểm nào để hoàn tác.')
            if ls['kind'] == 'set':
                # Hoàn tác "đặt tổng": trả về giá trị trước bằng cách cộng lại delta.
                self._add(c, ls['team'], -ls['delta'])
            else:
                self._add(c, ls['team'], -ls['delta'])
                if ls['kind'] == 'judge' and ls['delta'] > 0:
                    c.execute('UPDATE teams SET correct=MAX(0, correct-1) WHERE id=?', (ls['team'],))
            s['last_score'] = None
            self.audit(c, s, ls['team'], 'UNDO', json.dumps(ls)); self.save(c, s)

    # ---------- đội & cài đặt ----------
    def rename_team(self, team, name, color=None):
        if team not in TEAM_IDS: raise RuleError('Đội không hợp lệ.')
        name = (name or '').strip()
        if not 1 <= len(name) <= 24: raise RuleError('Tên đội 1–24 ký tự.')
        with self.tx() as c:
            if color:
                import re as _re
                if not _re.fullmatch(r'#[0-9a-fA-F]{6}', color): raise RuleError('Màu không hợp lệ.')
                c.execute('UPDATE teams SET name=?, color=? WHERE id=?', (name, color, team))
            else:
                c.execute('UPDATE teams SET name=? WHERE id=?', (name, team))
            s = self.get(c)
            self.audit(c, s, team, 'RENAME', name); self.save(c, s)

    def set_settings(self, patch):
        if not isinstance(patch, dict): raise RuleError('Cài đặt không hợp lệ.')
        allowed = {'deduct_on_wrong', 'deduct_points', 'rearm_after_wrong', 'early_press_lock_ms'}
        with self.tx() as c:
            s = self.get(c)
            for k, v in patch.items():
                if k not in allowed: raise RuleError(f'Cài đặt lạ: {k}')
                if k in ('deduct_on_wrong', 'rearm_after_wrong'):
                    s['settings'][k] = bool(v)
                elif k == 'deduct_points':
                    if not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 100:
                        raise RuleError('Điểm trừ phải là số 1–100.')
                    s['settings'][k] = v
                elif k == 'early_press_lock_ms':
                    if not isinstance(v, int) or isinstance(v, bool) or v not in (0, 1000):
                        raise RuleError('Khóa bấm sớm chỉ nhận 0 (tắt) hoặc 1000 ms.')
                    s['settings'][k] = v
            self.audit(c, s, None, 'SETTINGS', json.dumps(patch)); self.save(c, s)

    def reset(self):
        with self.tx() as c:
            old = self.get(c)
            s = self.blank()
            s['version'] = old['version']
            s['settings'] = old.get('settings') or s['settings']  # cài đặt giữ nguyên khi reset
            c.execute('UPDATE teams SET score=0, correct=0')
            self.audit(c, old, None, 'HOST_RESET'); self.save(c, s)

    # ---------- xuất/nhập ----------
    def export(self):
        with self.read() as c:
            s = self.get(c)
            teams = [dict(r) for r in c.execute('SELECT id,name,color,score,correct FROM teams')]
        return {'app': 'duong-len-dinh-12-2', 'exported_at': self.clock(), 'state': s, 'teams': teams}

    def import_state(self, payload):
        if not isinstance(payload, dict) or 'state' not in payload:
            raise RuleError('File state không đúng cấu trúc.')
        st = payload['state']
        if not isinstance(st, dict) or st.get('phase') not in PHASES:
            raise RuleError('File state thiếu phase hợp lệ.')
        with self.tx() as c:
            old = self.get(c)
            st.setdefault('version', old['version'])
            merged = dict(self.config.get('settings', {}))
            merged.update(st.get('settings') or {})
            st['settings'] = merged
            if 'deck' not in st or not st['deck']:
                st['deck'] = self._shuffle_deck()
            c.execute('UPDATE state SET data=? WHERE id=1', (json.dumps(st),))
            for t in (payload.get('teams') or []):
                try:
                    tid = int(t['id'])
                    if tid in TEAM_IDS:
                        c.execute('UPDATE teams SET score=?, correct=?, name=?, color=? WHERE id=?',
                                  (int(t.get('score', 0)), int(t.get('correct', 0)), str(t.get('name'))[:24] or f'Đội {tid}', str(t.get('color'))[:9], tid))
                except (KeyError, TypeError, ValueError):
                    continue
            self.audit(c, st, None, 'IMPORT'); self.save(c, st)

    # ---------- tick & snapshot ----------
    def tick(self):
        # Ordinary deadline checks are reads, not write transactions.
        with self.read() as c:
            s = self.get(c)
        if s['phase'] != 'QUESTION' or not s['deadline'] or self.clock() < s['deadline']:
            return False
        with self.tx() as c:
            s = self.get(c)
            if s['phase'] != 'QUESTION' or not s['deadline'] or self.clock() < s['deadline']:
                return False
            s.update(phase='REVEAL', verdict='timeout', deadline=None, paused=False, frozen_ms=None)
            self.audit(c, s, None, 'TIMEOUT'); self.save(c, s)
        return True

    def snapshot(self, role=None):
        with self.read() as c:
            s = self.get(c)
            teams = [dict(r) for r in c.execute(
                'SELECT id,name,color,score,correct,qr_version FROM teams ORDER BY id')]
            active = {r[0] for r in c.execute(
                'SELECT team FROM sessions WHERE role="team" AND expires>?', (int(time.time()),))}
        ranked = sorted(teams, key=lambda t: (-t['score'], t['id']))
        prev = None
        for i, t in enumerate(ranked, 1):
            t['rank'] = i if t['score'] != prev else ranked[i - 2]['rank'] if i > 1 else i
            prev = t['score']
            t['connected'] = t['id'] in active
            t.pop('qr_version', None)
        rem = self._remaining(s)
        topics = []
        for tp in self.config['topics']:
            r = rem.get(tp['id'], {})
            topics.append(dict(tp, played=tp['id'] in (s.get('played_topics') or []),
                               remaining_total=r.get('total', 0)))
        levels = [dict(l) for l in self.config['levels']]
        q = None
        if s['question'] and s['phase'] in ('QUESTION', 'REVEAL'):
            b = self.bank[s['question']]
            keys = ['id', 'topic', 'level', 'type', 'question']
            if b.get('options'): keys.append('options')
            q = {k: b[k] for k in keys}
            if s['phase'] == 'REVEAL' or role == 'host':
                q['answer'] = b['answer']
                q['explanation'] = b.get('explanation', '')
        out = {k: v for k, v in s.items() if k not in ('deck', 'early')}
        out.update(server_now=self.clock(), teams=ranked, topics=topics, levels=levels,
                   remaining={tp: {str(k): v for k, v in rem.get(tp, {}).items()} for tp in rem},
                   question=q, total_questions=len(self.bank))
        return out
