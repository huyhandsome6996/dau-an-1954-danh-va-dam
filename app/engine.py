"""Single-room, server-authoritative quiz. Durable SQLite transactions serialize commands."""
import json
import random
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEVELS = {1: 'Dễ', 2: 'Bình thường', 3: 'Khó', 4: 'Lục Địa'}
COLORS = ['#a52f32', '#486b50', '#355f7a', '#8a6027', '#745b86', '#a35438']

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
                for n in range(1,7):
                    c.execute('INSERT INTO teams(id,name,color,ticket) VALUES(?,?,?,?)',
                              (n,f'Nhóm {n}',COLORS[n-1],n))
                self.save(c,self.blank())
        self.bank = {q['id']:q for q in json.loads((ROOT/'questions/bank.json').read_text())}

    @contextmanager
    def tx(self):
        with self.lock:
            c=sqlite3.connect(self.path,timeout=5,isolation_level=None)
            c.row_factory=sqlite3.Row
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
        return dict(phase='LOBBY',version=0,round=0,total=8,pools={},winner=None,
                    question=None,deadline=None,opened_at=None,answer=None,verdict=None,
                    selected_seed=None,attempted=[])

    def get(self,c):
        return json.loads(c.execute('SELECT data FROM state WHERE id=1').fetchone()[0])

    def save(self,c,s):
        s['version']+=1
        c.execute('INSERT OR REPLACE INTO state(id,data) VALUES(1,?)',(json.dumps(s),))

    def audit(self,c,s,team,kind,detail=''):
        c.execute('INSERT INTO attempts(round,team,kind,at_ms,detail) VALUES(?,?,?,?,?)',
                  (s['round'],team,kind,self.clock(),str(detail)))

    def start(self):
        with self.tx() as c:
            s=self.get(c)
            if s['phase']!='LOBBY': raise RuleError('Trận đã bắt đầu.')
            rng=random.Random(random.SystemRandom().getrandbits(64))
            tickets=list(range(1,7));rng.shuffle(tickets)
            for n,t in enumerate(tickets,1):c.execute('UPDATE teams SET ticket=? WHERE id=?',(-t,n))
            c.execute('UPDATE teams SET ticket=-ticket')
            pools={}
            for level in LEVELS:
                ids=[q['id'] for q in self.bank.values() if q['level']==level]
                rng.shuffle(ids); pools[str(level)]=ids[:2]
            s.update(pools=pools,round=1,phase='READY',total=8)
            self.save(c,s)

    def open_buzz(self):
        with self.tx() as c:
            s=self.get(c)
            if s['phase'] not in ('READY','NO_BUZZ','REVEAL'):raise RuleError('Chưa thể mở nút.')
            if s['phase']=='REVEAL':
                if not any(s['pools'].values()):
                    s.update(phase='FINISHED',deadline=None);self.save(c,s);return
                s['round']+=1
            s.update(phase='BUZZ_OPEN',winner=None,question=None,answer=None,verdict=None,
                     deadline=self.clock()+8000,opened_at=None,attempted=[])
            self.save(c,s)

    def buzz(self,team,expected_round=None):
        with self.tx() as c:
            s=self.get(c);now=self.clock()
            if expected_round is not None and expected_round!=s['round']:raise RuleError('Yêu cầu thuộc vòng cũ.')
            if not 1<=team<=6:raise RuleError('Nhóm không hợp lệ.')
            if s['phase']!='BUZZ_OPEN' or now>=s['deadline']:raise RuleError('Nút hiện chưa mở hoặc đã có nhóm giành quyền.')
            self.audit(c,s,team,'BUZZ_WIN')
            s.update(phase='PICK_LEVEL',winner=team,deadline=now+6000)
            self.save(c,s)

    def assign(self,team):
        with self.tx() as c:
            s=self.get(c)
            if s['phase']!='NO_BUZZ' or not 1<=team<=6:raise RuleError('Chỉ phân quyền khi không có nhóm bấm.')
            s.update(phase='PICK_LEVEL',winner=team,deadline=self.clock()+6000)
            self.audit(c,s,team,'HOST_ASSIGN');self.save(c,s)

    def _pick(self,c,s,level):
        pool=s['pools'].get(str(level),[])
        if not pool:raise RuleError('Mức này đã hết câu hỏi. Chọn mức còn câu.')
        # Tiny durable FIFO list: N<=2. No heap/tree needed; persisted JSON is atomic.
        qid=pool.pop(0)
        s.update(phase='QUESTION_OPEN',question=qid,opened_at=self.clock(),
                 deadline=self.clock()+15000,answer=None,verdict=None)
        self.audit(c,s,s['winner'],'PICK',level)

    def pick(self,team,level,expected_round=None):
        with self.tx() as c:
            s=self.get(c)
            if expected_round is not None and expected_round!=s['round']:raise RuleError('Yêu cầu thuộc vòng cũ.')
            if s['phase']!='PICK_LEVEL' or team!=s['winner'] or self.clock()>=s['deadline']:
                raise RuleError('Không phải lượt chọn của nhóm hoặc hết giờ chọn.')
            self._pick(c,s,level);self.save(c,s)

    def _reveal(self,c,s,choice):
        q=self.bank[s['question']];elapsed=max(0,self.clock()-s['opened_at'])
        correct=choice==q['correct']
        if correct:
            c.execute('UPDATE teams SET score=score+?,correct=correct+1,correct_ms=correct_ms+? WHERE id=?',
                      (q['level'],elapsed,s['winner']))
        s.update(phase='REVEAL',answer=choice,verdict='correct' if correct else ('timeout' if choice is None else 'wrong'),
                 deadline=None,elapsed_ms=min(elapsed,15000))
        self.audit(c,s,s['winner'],'ANSWER',choice if choice else 'TIMEOUT')

    def answer(self,team,choice,expected_round=None):
        with self.tx() as c:
            s=self.get(c)
            if expected_round is not None and expected_round!=s['round']:raise RuleError('Yêu cầu thuộc vòng cũ.')
            if s['phase']!='QUESTION_OPEN' or team!=s['winner']:raise RuleError('Nhóm không có quyền trả lời hoặc đã nộp.')
            if self.clock()>=s['deadline']:raise RuleError('Đã hết 15 giây.')
            if choice not in 'ABCD' or len(choice)!=1:raise RuleError('Chọn A, B, C hoặc D.')
            self._reveal(c,s,choice);self.save(c,s)

    def tick(self):
        with self.tx() as c:
            s=self.get(c)
            if not s['deadline'] or self.clock()<s['deadline']:return
            if s['phase']=='BUZZ_OPEN':s.update(phase='NO_BUZZ',deadline=None)
            elif s['phase']=='PICK_LEVEL':self._pick(c,s,min(int(k) for k,v in s['pools'].items() if v))
            elif s['phase']=='QUESTION_OPEN':self._reveal(c,s,None)
            else:return
            self.save(c,s)

    def reset(self):
        with self.tx() as c:
            old=self.get(c);s=self.blank();s['version']=old['version']
            c.execute('UPDATE teams SET score=0,correct=0,correct_ms=0')
            self.audit(c,old,None,'HOST_RESET');self.save(c,s)

    def snapshot(self):
        with self.tx() as c:
            s=self.get(c)
            teams=[dict(r) for r in c.execute('SELECT id,name,color,score,correct,correct_ms,ticket FROM teams')]
        ranked=sorted(teams,key=lambda t:(-t['score'],-t['correct'],t['correct_ms'],t['ticket']))
        for rank,t in enumerate(ranked,1):t['rank']=rank
        out={k:v for k,v in s.items() if k not in ('pools','selected_seed','attempted')}
        out.update(server_now=self.clock(),teams=ranked,remaining={k:len(v) for k,v in s['pools'].items()},
                   remaining_total=sum(map(len,s['pools'].values())))
        if s['question'] and s['phase'] in ('QUESTION_OPEN','REVEAL'):
            q=self.bank[s['question']]
            out['question']={k:q[k] for k in ('id','level','prompt','options')}
            if s['phase']=='REVEAL':out['question'].update({k:q[k] for k in ('correct','explanation','source','script')})
        else:out['question']=None
        return out
