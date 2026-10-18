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

def test_pause_resume_scores_and_permissions():
    with TestClient(app) as host,TestClient(app) as player:
        assert host.post('/api/login',json={'role':'host','password':'test-pin-only'}).status_code==200
        # Test trước để lại trận dở: dọn về LOBBY cho kịch bản này chạy sạch
        assert host.post('/api/host/action',json={'action':'reset','confirm':'RESET'}).status_code==200
        inv=host.get('/api/host/invitations').json()
        from urllib.parse import urlparse,parse_qs
        args=parse_qs(urlparse(inv[0]['url']).query)
        assert player.post('/api/claim',json={'team':1,'code':args['code'][0]}).status_code==200
        host.post('/api/host/action',json={'action':'start'})
        host.post('/api/host/action',json={'action':'next'})
        player.post('/api/team/action',json={'action':'buzz','round':1})
        host.post('/api/host/action',json={'action':'pick','level':1,'round':1})
        # Điện thoại không có lệnh pause/sửa điểm (schema chặn 422, gọi hộp host bị 401)
        assert player.post('/api/team/action',json={'action':'pause','round':1}).status_code==422
        assert player.post('/api/team/action',json={'action':'add_score','team':2,'delta':1,'request_id':'z','round':1}).status_code==422
        assert player.post('/api/host/action',json={'action':'pause','round':1}).status_code==401
        assert host.post('/api/host/action',json={'action':'begin','round':1}).status_code==200
        assert host.post('/api/host/action',json={'action':'pause','round':1}).status_code==200
        s=host.get('/api/state').json()
        assert s['paused'] and s['deadline'] is None and s['remaining_ms']>0
        # Pause rồi chốt đáp án vẫn được
        assert host.post('/api/host/action',json={'action':'answer','choice':'A','round':1}).status_code==200
        assert host.get('/api/state').json()['phase']=='REVEAL'
        # Cộng điểm: cùng request_id chỉ cộng một lần
        assert host.post('/api/host/action',json={'action':'add_score','team':2,'delta':2,'request_id':'api-req-1'}).status_code==200
        assert host.post('/api/host/action',json={'action':'add_score','team':2,'delta':2,'request_id':'api-req-1'}).status_code==200
        t2=next(t for t in host.get('/api/state').json()['teams'] if t['id']==2)
        assert t2['score']==2
        # Đặt tổng: đúng tổng, cho phép 0; lệch expected thì báo 409 kèm điểm thật
        assert host.post('/api/host/action',json={'action':'set_score','team':2,'total':0,'expected':2}).status_code==200
        assert next(t for t in host.get('/api/state').json()['teams'] if t['id']==2)['score']==0
        r=host.post('/api/host/action',json={'action':'set_score','team':2,'total':9,'expected':5})
        assert r.status_code==409 and '0' in r.json()['error']
        # Validate dữ liệu sai: thiếu request_id, delta 0/5, tổng âm, số lẻ, boolean
        assert host.post('/api/host/action',json={'action':'add_score','team':2,'delta':1}).status_code==422
        assert host.post('/api/host/action',json={'action':'add_score','team':2,'delta':5,'request_id':'x1'}).status_code==422
        assert host.post('/api/host/action',json={'action':'add_score','team':2,'delta':0,'request_id':'x2'}).status_code==422
        assert host.post('/api/host/action',json={'action':'set_score','team':2,'total':-1}).status_code==422
        assert host.post('/api/host/action',json={'action':'set_score','team':2,'total':2.5}).status_code==422
        assert host.post('/api/host/action',json={'action':'set_score','team':2,'total':True}).status_code==422
        # Nhóm 4 không tham gia: schema nhận 1..6 nhưng engine từ chối 409
        assert host.post('/api/host/action',json={'action':'add_score','team':4,'delta':1,'request_id':'x3'}).status_code==409
        # Chơi nốt 8 câu rồi sửa điểm khi FINISHED
        for _ in range(200):
            s=host.get('/api/state').json();ph=s['phase']
            if ph=='READY':host.post('/api/host/action',json={'action':'next'})
            elif ph=='BUZZ_OPEN':player.post('/api/team/action',json={'action':'buzz','round':s['round']})
            elif ph=='PICK_LEVEL':
                lv=next(int(k) for k,v in s['remaining'].items() if v)
                host.post('/api/host/action',json={'action':'pick','level':lv,'round':s['round']})
            elif ph=='QUESTION_OPEN':
                host.post('/api/host/action',json={'action':'answer','choice':e_ans(s),'round':s['round']})
            elif ph=='REVEAL':host.post('/api/host/action',json={'action':'next'})
            else:break
        assert host.get('/api/state').json()['phase']=='FINISHED'
        assert host.post('/api/host/action',json={'action':'set_score','team':5,'total':7}).status_code==200
        assert next(t for t in host.get('/api/state').json()['teams'] if t['id']==5)['score']==7
        s=host.get('/api/state').json();assert len({t['rank'] for t in s['teams']})==5

def e_ans(s):
    # Server chỉ trả đáp án ở REVEAL; ở QUESTION_OPEN tra bank cục bộ theo id câu.
    import json as _j
    from pathlib import Path as _P
    bank={q['id']:q for q in _j.loads((_P(__file__).resolve().parents[1]/'questions/bank.json').read_text())}
    return bank[s['question']['id']]['correct']
