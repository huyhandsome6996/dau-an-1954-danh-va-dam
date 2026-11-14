import os
import tempfile
os.environ['HOST_PIN'] = 'test-pin-only'
os.environ['DATA_DIR'] = tempfile.mkdtemp(prefix='quiz-api-test-')
os.environ['APP_SECRET'] = 'test-only-secret'
from fastapi.testclient import TestClient
from app.main import app

TEAM = [1, 2, 3, 4]


def login_host(client):
    r = client.post('/api/login', json={'role': 'host', 'password': 'test-pin-only'})
    assert r.status_code == 200


def claim_team(client, team_id, code):
    assert client.post('/api/claim', json={'team': team_id, 'code': code}).status_code == 200


def open_question(client, phone, topic='hoahoc', level=1):
    """Luồng mới: reset → start → mở chuông → đội giành quyền → chọn chủ đề → chọn mức."""
    login_host(client)
    client.post('/api/host/action', json={'action': 'reset', 'confirm': 'RESET'})
    client.post('/api/host/action', json={'action': 'start'})
    client.post('/api/host/action', json={'action': 'arm'})
    r = phone.post('/api/team/action', json={'action': 'buzz', 'round': 0})
    assert r.status_code == 200, 'đội phải giành quyền trước khi chọn chủ đề'
    client.post('/api/host/action', json={'action': 'select_topic', 'topic': topic})
    client.post('/api/host/action', json={'action': 'select_level', 'level': level})


def test_health_and_public_pages():
    with TestClient(app) as c:
        assert c.get('/healthz').json()['ok']
        assert c.get('/health').json()['ok']
        assert c.get('/preview').status_code == 200
        assert 'Đường lên đỉnh 12/2' in c.get('/').text
        for p in ('/screen', '/host', '/play'):
            assert c.get(p).status_code == 200


def test_auth_qr_claim_and_private_assets():
    with TestClient(app) as host, TestClient(app) as player, TestClient(app) as other:
        assert other.get('/api/host/invitations').status_code == 401
        login_host(host)
        assert other.post('/api/login', json=[]).status_code == 422
        assert other.post('/api/claim', json={'team': 99, 'code': 'bad'}).status_code == 422
        inv = host.get('/api/host/invitations').json()
        assert len(inv) == 4
        assert [i['id'] for i in inv] == TEAM
        assert [i['username'] for i in inv] == ['doi1', 'doi2', 'doi3', 'doi4']
        assert len({i['password'] for i in inv}) == 4
        assert other.post('/api/login', json={'role': 'team', 'username': 'doi1', 'password': inv[0]['password']}).status_code == 200
        assert other.get('/api/me').json() == {'role': 'team', 'team': 1}
        args_team, args_code = inv[1]['id'], inv[1]['url'].split('code=')[1]
        assert player.post('/api/claim', json={'team': args_team, 'code': args_code}).status_code == 200
        assert player.get('/api/me').json() == {'role': 'team', 'team': args_team}
        # Máy MC không nhảy sang đội (bảo vệ phiên điều khiển)
        assert host.post('/api/claim', json={'team': args_team, 'code': args_code}).status_code == 409
        # host action validation
        assert host.post('/api/host/action', json={'action': 'select_level'}).status_code == 422
        assert host.post('/api/host/action', json={'action': 'judge', 'verdict': 'maybe'}).status_code == 422
        assert host.post('/api/host/action', json={'action': 'adjust_score', 'team': 1}).status_code == 422
        assert player.post('/api/host/action', json={'action': 'start'}).status_code == 401
        # Luồng mới: chưa mở trận thì không chọn chủ đề được
        assert host.post('/api/host/action', json={'action': 'select_topic', 'topic': 'hoahoc'}).json()['error']


def test_public_qr_no_auth_unique_per_team():
    with TestClient(app) as host:
        login_host(host)
    with TestClient(app) as anon:
        svgs = {n: anon.get(f'/api/qr/{n}.svg') for n in TEAM}
        assert all(r.status_code == 200 and '<svg' in r.text for r in svgs.values())
        assert len({r.text for r in svgs.values()}) == 4, 'mỗi đội phải có QR riêng'
        assert anon.get('/api/qr/9.svg').status_code == 404


def test_answer_key_not_leaked_to_viewer_or_phone():
    with TestClient(app) as host, TestClient(app) as phone:
        inv = host.get('/api/join').json()
        claim_team(phone, 1, inv[0]['url'].split('code=')[1])
        open_question(host, phone)
        pub = host.get('/api/state').json()  # host thấy khóa đáp án ngay
        assert 'answer' in pub['question'] and 'explanation' in pub['question']
        viewer = TestClient(app).get('/api/state').json()
        assert 'answer' not in viewer['question'] and 'explanation' not in viewer['question']
        assert pub['phase'] == 'QUESTION' and pub['winner'] == 1
        # REVEAL mới trả đáp án cho mọi client
        host.post('/api/host/action', json={'action': 'judge', 'verdict': 'correct'})
        viewer2 = TestClient(app).get('/api/state').json()
        assert 'answer' in viewer2['question']


def test_buzz_rate_limit_per_device():
    with TestClient(app) as host, TestClient(app) as phone:
        login_host(host)
        host.post('/api/host/action', json={'action': 'reset', 'confirm': 'RESET'})
        host.post('/api/host/action', json={'action': 'start'})
        inv = host.get('/api/join').json()
        claim_team(phone, 1, inv[0]['url'].split('code=')[1])
        host.post('/api/host/action', json={'action': 'arm'})
        codes = [phone.post('/api/team/action', json={'action': 'buzz', 'round': 0}) for _ in range(8)]
        assert codes[-1].status_code == 429
        assert codes[0].status_code == 200


def test_full_game_flow_via_api():
    with TestClient(app) as host, TestClient(app) as phone1, TestClient(app) as phone2:
        inv = host.get('/api/join').json()
        claim_team(phone1, 1, inv[0]['url'].split('code=')[1])
        claim_team(phone2, 2, inv[1]['url'].split('code=')[1])
        open_question(host, phone1, 'vietnam', 2)
        # Đội 1 giành quyền chọn trước đó; chấm sai → mở lại chuông
        host.post('/api/host/action', json={'action': 'judge', 'verdict': 'wrong'})
        s = host.get('/api/state').json()
        assert s['wrong_shown'] and s['phase'] == 'QUESTION'
        host.post('/api/host/action', json={'action': 'rearm'})
        s = host.get('/api/state').json()
        assert s['phase'] == 'BUZZ' and s['winner'] is None
        phone2.post('/api/team/action', json={'action': 'buzz', 'round': s['round']})
        s = host.get('/api/state').json()
        assert s['phase'] == 'BOARD' and s['winner'] == 2
        host.post('/api/host/action', json={'action': 'select_topic', 'topic': 'hoahoc'})
        host.post('/api/host/action', json={'action': 'select_level', 'level': 1})
        s = host.get('/api/state').json()
        assert s['phase'] == 'QUESTION' and s['topic'] == 'hoahoc' and s['winner'] == 2
        host.post('/api/host/action', json={'action': 'judge', 'verdict': 'wrong'})
        host.post('/api/host/action', json={'action': 'reveal'})
        assert host.get('/api/state').json()['phase'] == 'REVEAL'
        host.post('/api/host/action', json={'action': 'next'})
        assert host.get('/api/state').json()['phase'] == 'WAIT'  # chờ MC mở chuông lượt mới
        host.post('/api/host/action', json={'action': 'finish'})
        assert host.get('/api/state').json()['phase'] == 'PODIUM'
        # Xuất / nhập
        data = host.get('/api/host/export').json()
        assert data['app'] == 'duong-len-dinh-12-2'
        assert host.post('/api/host/import', json=data).status_code == 200
        # Reset cần confirm
        r = host.post('/api/host/action', json={'action': 'reset', 'confirm': 'RESET'})
        assert r.status_code == 200
        assert host.get('/api/state').json()['phase'] == 'LOBBY'
