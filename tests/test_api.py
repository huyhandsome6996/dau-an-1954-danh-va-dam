import os
import tempfile
os.environ['HOST_PIN']='test-pin-only'
os.environ['DATA_DIR']=tempfile.mkdtemp(prefix='quiz-api-test-')
os.environ['APP_SECRET']='test-only-secret'
from fastapi.testclient import TestClient
from app.main import app

def test_auth_qr_claim_and_private_assets():
    with TestClient(app) as host,TestClient(app) as player,TestClient(app) as other:
        assert host.get('/healthz').json()['ok']
        assert other.get('/api/host/invitations').status_code==401
        assert host.post('/api/login',json={'role':'host','password':'test-pin-only'}).status_code==200
        assert host.post('/api/host/action',json={'action':'assign','team':'bad'}).status_code==422
        assert host.post('/api/host/action',json={'action':'release'}).status_code==422
        assert other.post('/api/login',json=[]).status_code==422
        assert other.post('/api/claim',json={'team':99,'code':'bad'}).status_code==422
        inv=host.get('/api/host/invitations').json();assert len(inv)==6
        assert len({i['password'] for i in inv})==6
        qr=host.get('/api/host/qr/1.svg');assert qr.status_code==200 and '<svg' in qr.text
        from urllib.parse import urlparse,parse_qs
        args=parse_qs(urlparse(inv[0]['url']).query)
        body={'team':1,'code':args['code'][0]}
        assert player.post('/api/claim',json=body).status_code==200
        assert player.get('/api/me').json()=={'role':'team','team':1}
        assert other.post('/api/claim',json=body).status_code==409
        assert player.post('/api/host/action',json={'action':'start'}).status_code==401
        assert host.post('/api/host/action',json={'action':'start'}).status_code==200
        assert host.post('/api/host/action',json={'action':'next'}).status_code==200
        assert player.post('/api/team/action',json={'action':'buzz','round':1}).status_code==200
        assert host.get('/api/state').json()['winner']==1
        assert other.get('/questions/bank.json').status_code==404
        assert other.get('/static/../questions/bank.json').status_code==404
        assert other.post('/api/login',json={},headers={'Origin':'https://elsewhere.example'}).status_code==403
        assert host.post('/api/host/action',json={'action':'release','team':1}).status_code==200
        assert player.post('/api/team/action',json={'action':'pick','level':1,'round':1}).status_code==401
