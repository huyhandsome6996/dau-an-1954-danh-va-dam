#!/usr/bin/env python3
"""Smoke test trên server UVICORN THẬT (khác với pytest dùng TestClient).

Kiểm tra trọn vòng đời luồng mới: health → đăng nhập MC → 4 điện thoại quét QR (claim)
→ MC MỞ CHUÔNG → 4 đội giành nhau bấm gần như đồng thời (đúng 1 đội thắng quyền)
→ MC chọn chủ đề giúp đội thắng → chọn mức → câu chiếu (đồng hồ chạy ngay)
→ chấm đúng +30 → máy chiếu nhận đáp án qua SSE → xuất/nhập state.

Chạy: python3 tests/smoke_real_server.py
(không cần cài gì thêm — chỉ dùng thư viện chuẩn)
"""
import json
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'http://127.0.0.1:8217'


class Client:
    def __init__(self):
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def req(self, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        r = self.opener.open(urllib.request.Request(BASE + path, data=data,
                               headers={'Content-Type': 'application/json'} if body else {}), timeout=10)
        return json.loads(r.read())


def wait_health(proc, timeout=30):
    for _ in range(timeout * 5):
        if proc.poll() is not None:
            sys.exit('server thoát sớm: xem log ở trên')
        try:
            with urllib.request.urlopen(BASE + '/health', timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(.2)
    sys.exit('server không lên được')


def main():
    with tempfile.TemporaryDirectory() as data_dir:
        proc = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.main:app',
                                 '--host', '127.0.0.1', '--port', '8217', '--workers', '1'],
                                cwd=ROOT, env={'PATH': '/usr/bin:/bin:/usr/local/bin',
                                               'HOST_PIN': 'smoke-pin', 'DATA_DIR': data_dir,
                                               'APP_SECRET': 'smoke-secret', 'HOME': '/tmp'},
                                stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        try:
            wait_health(proc)
            host, phones = Client(), [Client() for _ in range(4)]
            assert host.req('/health')['ok']
            host.req('/api/login', {'role': 'host', 'password': 'smoke-pin'})
            joins = host.req('/api/join')
            assert len(joins) == 4 and not any('password' in j for j in joins)
            for c, j in zip(phones, joins):
                code = j['url'].split('code=')[1]
                c.req('/api/claim', {'team': j['id'], 'code': code})
                assert c.req('/api/me') == {'role': 'team', 'team': j['id']}
            # QR công khai từng đội (không cần đăng nhập)
            for n in (1, 2, 3, 4):
                with urllib.request.urlopen(f'{BASE}/api/qr/{n}.svg', timeout=5) as r:
                    assert '<svg' in r.read().decode()

            host.req('/api/host/action', {'action': 'reset', 'confirm': 'RESET'})
            host.req('/api/host/action', {'action': 'start'})
            # Luồng mới: MC mở chuông TRƯỚC, các đội giành quyền, rồi mới chọn chủ đề/mức
            host.req('/api/host/action', {'action': 'arm'})
            s_wait = host.req('/api/state')
            assert s_wait['phase'] == 'BUZZ' and s_wait['question'] is None, 'chuông mở trước khi có câu'

            # SSE: đăng ký trước khi đội bấm, bắt sự kiện BOARD (đội giành quyền) và REVEAL
            events = []
            stop = threading.Event()

            def listen():
                req = urllib.request.Request(BASE + '/api/events')
                with urllib.request.urlopen(req, timeout=30) as r:
                    for line in r:
                        if line.startswith(b'data:'):
                            events.append(json.loads(line[5:]))
                        if stop.is_set():
                            break
            t = threading.Thread(target=listen, daemon=True)
            t.start()
            time.sleep(.5)

            # 4 điện thoại bấm gần như đồng thời — đúng 1 đội giành quyền chọn
            results = {}
            def buzz(i):
                try:
                    phones[i].req('/api/team/action', {'action': 'buzz', 'round': 0})
                    results[i] = True
                except Exception as e:
                    results[i] = str(e)
            threads = [threading.Thread(target=buzz, args=(i,)) for i in range(4)]
            [th.start() for th in threads]
            [th.join() for th in threads]
            s = host.req('/api/state')
            assert s['phase'] == 'BOARD' and s['winner'] is not None, 'đội bấm đầu tiên giành quyền ở bảng chủ đề'
            assert s['buzz_queue'] == [s['winner']]
            print(f"  4 đội bấm đồng thời → Đội {s['winner']} giành quyền chọn chủ đề")

            # MC chọn chủ đề + mức GIÚP đội thắng quyền → câu chiếu, đồng hồ chạy ngay
            host.req('/api/host/action', {'action': 'select_topic', 'topic': 'hoahoc'})
            host.req('/api/host/action', {'action': 'select_level', 'level': 3})
            s = host.req('/api/state')
            assert s['phase'] == 'QUESTION' and 'answer' in s['question'], 'MC thấy khóa đáp án ngay khi câu mở'
            assert s['winner'] is not None, 'đội thắng chuông giữ quyền trả lời'
            assert s['deadline'] is not None, 'đồng hồ chạy ngay khi câu chiếu'
            with urllib.request.urlopen(BASE + '/api/state', timeout=5) as r:
                viewer = json.loads(r.read())
            assert 'answer' not in viewer['question'], 'Viewer KHÔNG được thấy đáp án trước REVEAL'

            host.req('/api/host/action', {'action': 'judge', 'verdict': 'correct'})
            s = host.req('/api/state')
            assert s['phase'] == 'REVEAL' and s['verdict'] == 'correct' and s['awarded'] == 30
            stop.set()
            time.sleep(.5)
            board_ev = [e for e in events if e.get('phase') == 'BOARD']
            revealed = [e for e in events if e.get('phase') == 'REVEAL']
            assert board_ev and revealed, 'SSE phải đẩy BOARD (giành quyền) và REVEAL'
            assert 'answer' in revealed[0]['question'], 'REVEAL phải kèm đáp án qua SSE'
            assert board_ev[0].get('winner') is not None, 'BOARD phải kèm đội giành quyền'
            assert not board_ev[0].get('question'), 'BOARD chưa có câu hỏi lẫn đáp án'
            print(f'  SSE: nhận {len(events)} snapshot, BOARD có đội giành quyền ✓, REVEAL có đáp án ✓')

            # export qua opener có cookie:
            with host.opener.open(BASE + '/api/host/export', timeout=10) as r:
                payload = json.loads(r.read())
            assert payload['app'] == 'duong-len-dinh-12-2'
            host.req('/api/host/import', payload)
            print('  Export/Import state ✓')
            print('SMOKE OK ✓')
        finally:
            proc.terminate()


if __name__ == '__main__':
    main()
