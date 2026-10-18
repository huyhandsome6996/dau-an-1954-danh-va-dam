import os
import tempfile
os.environ['HOST_PIN']='test-pin-only'
os.environ['DATA_DIR']=tempfile.mkdtemp(prefix='quiz-api-test-')
os.environ['APP_SECRET']='test-only-secret'
from fastapi.testclient import TestClient
from app.main import app

def test_auth_qr_claim_and_private_assets():
    with TestClient(app) as host,TestClient(app) as player,TestClient(app) as other,TestClient(app) as late:
        assert host.get('/healthz').json()['ok']
        assert other.get('/api/host/invitations').status_code==401
        assert host.post('/api/login',json={'role':'host','password':'test-pin-only'}).status_code==200
        assert host.post('/api/host/action',json={'action':'assign','team':'bad'}).status_code==422
        assert host.post('/api/host/action',json={'action':'release'}).status_code==422
        assert host.post('/api/host/action',json={'action':'pick'}).status_code==422
        assert host.post('/api/host/action',json={'action':'answer'}).status_code==422
        assert other.post('/api/login',json=[]).status_code==422
        assert other.post('/api/claim',json={'team':99,'code':'bad'}).status_code==422
        inv=host.get('/api/host/invitations').json();assert len(inv)==5
        assert [i['id'] for i in inv]==[1,2,3,5,6]
        assert len({i['password'] for i in inv})==5
        assert other.post('/api/login',json={'role':'team','username':'nhom4','password':'x'}).status_code==401
        assert other.post('/api/claim',json={'team':4,'code':'x'}).status_code==400
        # QR từng nhóm phải đúng nhóm của nó: id nhảy cóc (bỏ Nhóm 4) nên
        # tra theo id, không tra theo vị trí trong danh sách (regression 18/10/2026).
        svgs={i['id']:host.get(f'/api/host/qr/{i["id"]}.svg') for i in inv}
        assert all(r.status_code==200 and '<svg' in r.text for r in svgs.values())
        assert len({r.text for r in svgs.values()})==5,'mỗi nhóm phải có QR riêng'
        from urllib.parse import urlparse,parse_qs
        args=parse_qs(urlparse(inv[0]['url']).query)
        body={'team':1,'code':args['code'][0]}
        assert player.post('/api/claim',json=body).status_code==200
        assert player.get('/api/me').json()=={'role':'team','team':1}
        # 19/10/2026 — vào tự do: quét lại nhóm mình thì ok; máy khác cùng vào được
        assert player.post('/api/claim',json=body).status_code==200
        assert other.post('/api/claim',json=body).status_code==200
        assert other.get('/api/me').json()=={'role':'team','team':1}
        # Đổi nhóm thoải mái: thiết bị rời nhóm cũ để sang nhóm mới
        args2=parse_qs(urlparse(inv[1]['url']).query)
        body2={'team':2,'code':args2['code'][0]}
        assert player.post('/api/claim',json=body2).status_code==200
        assert player.get('/api/me').json()=={'role':'team','team':2}
        # Máy MC không nhảy sang nhóm (bảo vệ phiên điều khiển)
        assert host.post('/api/claim',json=body2).status_code==409
        # Quay lại nhóm 1 để tiếp tục các bước buzz dưới đây
        assert player.post('/api/claim',json=body).status_code==200
        assert player.get('/api/me').json()=={'role':'team','team':1}
        assert player.post('/api/host/action',json={'action':'start'}).status_code==401
        assert host.post('/api/host/action',json={'action':'start'}).status_code==200
        assert host.post('/api/host/action',json={'action':'next'}).status_code==200
        # Quét giữa trận vẫn vào được (QR lúc nào cũng quét được)
        args3=parse_qs(urlparse(inv[2]['url']).query)
        assert late.post('/api/claim',json={'team':3,'code':args3['code'][0]}).status_code==200
        assert late.get('/api/me').json()=={'role':'team','team':3}
        # Điện thoại chỉ buzz: pick/answer bị chặn ngay ở schema (422)
        assert player.post('/api/team/action',json={'action':'pick','level':1,'round':1}).status_code==422
        assert player.post('/api/team/action',json={'action':'answer','choice':'A','round':1}).status_code==422
        assert player.post('/api/team/action',json={'action':'buzz','round':1}).status_code==200
        s=host.get('/api/state').json();assert s['winner']==1 and s['phase']=='PICK_LEVEL'
        # MC chọn mức → câu chiếu nhưng đồng hồ chưa chạy
        assert host.post('/api/host/action',json={'action':'pick','level':4,'round':1}).status_code==200
        s=host.get('/api/state').json();assert s['phase']=='QUESTION_OPEN' and s['deadline'] is None
        assert 'correct' not in s['question']
        # MC chốt đáp án thay nhóm (kể cả trước khi bấm giờ vẫn được)
        assert host.post('/api/host/action',json={'action':'answer','choice':'A','round':1}).status_code==200
        assert host.get('/api/state').json()['phase']=='REVEAL'
        # Vòng 2: MC bấm bắt đầu giờ → deadline 15s; bấm lần nữa bị chặn 409
        assert host.post('/api/host/action',json={'action':'next'}).status_code==200
        assert player.post('/api/team/action',json={'action':'buzz','round':2}).status_code==200
        assert host.post('/api/host/action',json={'action':'pick','level':1,'round':2}).status_code==200
        assert host.post('/api/host/action',json={'action':'begin','round':2}).status_code==200
        assert host.get('/api/state').json()['deadline'] is not None
        assert host.post('/api/host/action',json={'action':'begin','round':2}).status_code==409
        assert other.get('/questions/bank.json').status_code==404
        assert other.get('/static/../questions/bank.json').status_code==404
        assert other.post('/api/login',json={},headers={'Origin':'https://elsewhere.example'}).status_code==403
        assert host.post('/api/host/action',json={'action':'release','team':1}).status_code==200
        assert player.post('/api/team/action',json={'action':'buzz','round':2}).status_code==401
        assert other.post('/api/team/action',json={'action':'buzz','round':2}).status_code==401
        # Cấp lại đổi qr_version: mã QR cũ của nhóm 1 hết hiệu lực
        assert other.post('/api/claim',json=body).status_code==401
