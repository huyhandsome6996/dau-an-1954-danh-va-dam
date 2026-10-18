import asyncio
import hashlib
import hmac
import io
import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlencode

import qrcode
import qrcode.image.svg
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError, ConfigDict
from typing import Literal
from .engine import Engine, RuleError, ROOT, TEAM_IDS

DATA=Path(os.getenv('DATA_DIR',ROOT/'data'));DATA.mkdir(parents=True,exist_ok=True)
SECRET=os.getenv('APP_SECRET')
if not SECRET:
    secret_path=DATA/'.secret'
    if not secret_path.exists():secret_path.write_text(secrets.token_hex(32))
    SECRET=secret_path.read_text().strip()
HOST_PIN=os.getenv('HOST_PIN','')
if not HOST_PIN:raise RuntimeError('Set HOST_PIN before starting. See README.md.')
engine=Engine(DATA/'quiz.sqlite3')
subscribers=set()
login_failures={}

class Payload(BaseModel):
    model_config=ConfigDict(extra='forbid')
class LoginPayload(Payload):
    role:Literal['host','team']='team'
    username:str=Field(default='',max_length=32)
    password:str=Field(min_length=1,max_length=256)
class ClaimPayload(Payload):
    team:int=Field(ge=1,le=6,strict=True)
    code:str=Field(min_length=1,max_length=128)
class HostPayload(Payload):
    action:Literal['start','next','assign','reset','release','pick','answer','begin','pause','resume','add_score','set_score']
    team:int|None=Field(default=None,ge=1,le=6,strict=True)
    confirm:str|None=None
    round:int|None=Field(default=None,ge=0,strict=True)
    level:int|None=Field(default=None,ge=1,le=4,strict=True)
    choice:Literal['A','B','C','D']|None=None
    delta:int|None=Field(default=None,ge=1,le=4,strict=True)
    total:int|None=Field(default=None,ge=0,le=9999,strict=True)
    expected:int|None=Field(default=None,ge=0,le=9999,strict=True)
    request_id:str|None=Field(default=None,max_length=64)
class TeamPayload(Payload):
    # Điện thoại chỉ tranh quyền; MC thay nhóm chọn mức và chốt đáp án.
    action:Literal['buzz']
    round:int=Field(ge=1,strict=True)

async def body_as(request,model):
    try:return model.model_validate(await request.json()).model_dump()
    except (ValidationError,ValueError,TypeError):raise HTTPException(422,'Dữ liệu gửi lên chưa đúng định dạng.')

def digest(value):return hmac.new(SECRET.encode(),value.encode(),hashlib.sha256).hexdigest()
def team_password(n):return digest(f'password:{n}')[:10].upper()
def invite_code(n,version):return digest(f'invite:{n}:{version}')[:40]

async def broadcast():
    s=engine.snapshot()
    for queue in tuple(subscribers):
        if queue.full():queue.get_nowait()
        queue.put_nowait(s)

async def timer():
    previous=-1
    while True:
        engine.tick();version=engine.snapshot()['version']
        if previous!=version:await broadcast();previous=version
        await asyncio.sleep(.1)

@asynccontextmanager
async def lifespan(app):
    task=asyncio.create_task(timer())
    yield
    task.cancel()
    try:await task
    except asyncio.CancelledError:pass

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')

@app.middleware('http')
async def headers(request,call_next):
    if request.method=='POST':
        origin=request.headers.get('origin')
        # Same-origin browser commands only. Proxy scheme may differ; compare netloc.
        from urllib.parse import urlsplit
        if origin and urlsplit(origin).netloc!=request.headers.get('host'):
            return JSONResponse({'error':'Nguồn gửi không hợp lệ.'},status_code=403)
    response=await call_next(request)
    response.headers.update({'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer',
      'Cache-Control':'no-store' if not request.url.path.startswith('/static/') else 'public, max-age=3600',
      'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; font-src 'self'; media-src 'self'; frame-ancestors 'none'"})
    return response

@app.exception_handler(RuleError)
async def rule_error(request,exc):return JSONResponse({'error':str(exc)},status_code=409)

def identity(request):
    token=request.cookies.get('quiz_session','')
    with engine.tx() as c:
        row=c.execute('SELECT role,team FROM sessions WHERE token=? AND expires>?',
                      (digest(token),int(time.time()))).fetchone()
    return dict(row) if row else {'role':'viewer','team':None}

def require(request,role):
    who=identity(request)
    if who['role']!=role:raise HTTPException(401,'Vui lòng đăng nhập đúng vai trò.')
    return who

def session(c,role,team):
    raw=secrets.token_urlsafe(32)
    c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(digest(raw),role,team,int(time.time())+43200))
    return raw

def cookie_response(raw,request):
    r=JSONResponse({'ok':True})
    secure=bool(os.getenv('RENDER')) or request.url.scheme=='https'
    r.set_cookie('quiz_session',raw,httponly=True,secure=secure,samesite='strict',max_age=43200)
    return r

def check_rate(request):
    # Render đặt proxy trước app: client.host là IP của proxy — cả lớp sẽ chung một
    # bucket. Lấy hop đầu của X-Forwarded-For để chặn đúng từng thiết bị.
    fwd=request.headers.get('x-forwarded-for','')
    key=fwd.split(',')[0].strip() if fwd else (request.client.host if request.client else 'unknown')
    now=time.monotonic();times=[t for t in login_failures.get(key,[]) if now-t<60]
    if len(times)>=30:raise HTTPException(429,'Thử lại sau một phút.')
    times.append(now);login_failures[key]=times
    if len(login_failures)>512:login_failures.clear()

@app.get('/healthz')
def health():return {'ok':True}

@app.get('/')
@app.get('/screen')
@app.get('/host')
@app.get('/play')
def page():return FileResponse(ROOT/'static/index.html')

@app.get('/api/me')
def me(request:Request):return identity(request)

@app.get('/api/state')
def state():return engine.snapshot()

@app.get('/api/events')
async def events(request:Request):
    async def stream():
        queue=asyncio.Queue(maxsize=1);subscribers.add(queue)
        try:
            yield 'data: '+json.dumps(engine.snapshot(),ensure_ascii=False)+'\n\n'
            while not await request.is_disconnected():
                try:
                    snapshot=await asyncio.wait_for(queue.get(),timeout=10)
                    yield 'data: '+json.dumps(snapshot,ensure_ascii=False)+'\n\n'
                except asyncio.TimeoutError:yield ': heartbeat\n\n'
        finally:subscribers.discard(queue)
    return StreamingResponse(stream(),media_type='text/event-stream',headers={'X-Accel-Buffering':'no'})

@app.post('/api/login')
async def login(request:Request):
    check_rate(request);body=await body_as(request,LoginPayload)
    if body.get('role')=='host':
        if not hmac.compare_digest(str(body.get('password','')),HOST_PIN):raise HTTPException(401,'Mã MC chưa đúng.')
        with engine.tx() as c:raw=session(c,'host',None)
    else:
        name=str(body.get('username',''))
        if name not in [f'nhom{n}' for n in TEAM_IDS]:raise HTTPException(401,'Tài khoản chưa đúng.')
        n=int(name[-1])
        if not hmac.compare_digest(str(body.get('password','')),team_password(n)):raise HTTPException(401,'Mật khẩu chưa đúng.')
        with engine.tx() as c:
            reseat(c,request,n)
            raw=session(c,'team',n)
    return cookie_response(raw,request)

def reseat(c,request,n):
    # Vào tự do (19/10/2026): quét QR lúc nào cũng được, một nhóm nhận nhiều thiết bị.
    # Thiết bị đổi nhóm thì nhả phiên nhóm cũ để cột "đã kết nối" phản ánh đúng.
    token=request.cookies.get('quiz_session','')
    if token:c.execute('DELETE FROM sessions WHERE token=? AND role="team"',(digest(token),))

@app.post('/api/claim')
async def claim(request:Request):
    check_rate(request);b=await body_as(request,ClaimPayload)
    try:n=int(b.get('team',0))
    except (ValueError,TypeError):raise HTTPException(400,'Nhóm không hợp lệ.')
    if n not in TEAM_IDS:raise HTTPException(400,'Nhóm không hợp lệ.')
    who=identity(request)
    if who['role']=='host':raise RuleError('Máy này đang là bản điều khiển của MC. Hãy quét QR bằng điện thoại của nhóm nhé.')
    with engine.tx() as c:
        version=c.execute('SELECT qr_version FROM teams WHERE id=?',(n,)).fetchone()[0]
        if not hmac.compare_digest(str(b.get('code','')),invite_code(n,version)):raise HTTPException(401,'Mã QR đã cũ hoặc không hợp lệ.')
        if who['role']=='team' and who['team']==n:return JSONResponse({'ok':True})
        reseat(c,request,n)
        raw=session(c,'team',n)
    return cookie_response(raw,request)

def invitations(request):
    base=os.getenv('PUBLIC_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL') or str(request.base_url).rstrip('/')
    with engine.tx() as c:
        teams=[dict(r) for r in c.execute('SELECT id,name,qr_version FROM teams')]
        active={r[0] for r in c.execute('SELECT team FROM sessions WHERE role="team" AND expires>?',(int(time.time()),))}
    return [dict(id=t['id'],name=t['name'],username=f'nhom{t["id"]}',password=team_password(t['id']),
                 connected=t['id'] in active,
                 url=base.rstrip('/')+'/play?'+urlencode({'team':t['id'],'code':invite_code(t['id'],t['qr_version'])})) for t in teams]

@app.get('/api/host/invitations')
def invitation_list(request:Request):require(request,'host');return invitations(request)

@app.get('/api/host/qr/{team_id}.svg')
def qr(team_id:int,request:Request):
    require(request,'host')
    if team_id not in TEAM_IDS:raise HTTPException(404)
    # Danh sách nhóm nhảy cóc id (bỏ Nhóm 4) — tra theo id, không tra theo vị trí.
    url=next(i['url'] for i in invitations(request) if i['id']==team_id)
    qr=qrcode.make(url,image_factory=qrcode.image.svg.SvgPathImage,box_size=8,border=4)
    buf=io.BytesIO();qr.save(buf)
    return Response(buf.getvalue(),media_type='image/svg+xml')

@app.post('/api/host/action')
async def host_action(request:Request):
    require(request,'host');b=await body_as(request,HostPayload);action=b.get('action')
    if action in ('assign','release','add_score','set_score') and b['team'] is None:raise HTTPException(422,'Thiếu nhóm.')
    if action=='pick' and b['level'] is None:raise HTTPException(422,'Thiếu mức độ.')
    if action=='answer' and b['choice'] is None:raise HTTPException(422,'Thiếu đáp án.')
    if action=='add_score':
        if b['delta'] is None:raise HTTPException(422,'Thiếu điểm cần cộng.')
        if not b['request_id']:raise HTTPException(422,'Thiếu mã lệnh (request_id).')
    if action=='set_score' and b['total'] is None:raise HTTPException(422,'Thiếu tổng điểm.')
    if action=='start':engine.start()
    elif action=='next':engine.open_buzz()
    elif action=='begin':engine.begin(b.get('round'))
    elif action=='pick':engine.pick(b['level'],b.get('round'))
    elif action=='answer':engine.answer(b['choice'],b.get('round'))
    elif action=='pause':engine.pause(b.get('round'))
    elif action=='resume':engine.resume(b.get('round'))
    elif action=='add_score':engine.add_score(int(b['team']),int(b['delta']),b['request_id'])
    elif action=='set_score':engine.set_score(int(b['team']),int(b['total']),b.get('expected'))
    elif action=='assign':engine.assign(int(b.get('team',0)))
    elif action=='reset':
        if b.get('confirm')!='RESET':raise RuleError('Thiếu xác nhận đặt lại trận.')
        engine.reset()
    elif action=='release':
        n=int(b.get('team',0))
        if n not in TEAM_IDS:raise RuleError('Nhóm không hợp lệ.')
        with engine.tx() as c:
            c.execute('DELETE FROM sessions WHERE team=?',(n,))
            c.execute('UPDATE teams SET qr_version=qr_version+1 WHERE id=?',(n,))
    else:raise HTTPException(400,'Lệnh không hợp lệ.')
    await broadcast();return {'ok':True}

@app.post('/api/team/action')
async def team_action(request:Request):
    who=require(request,'team');b=await body_as(request,TeamPayload);action=b.get('action')
    try:round_no=int(b.get('round',-1))
    except (ValueError,TypeError):raise HTTPException(400,'Thiếu vòng hiện tại.')
    if action=='buzz':engine.buzz(who['team'],round_no)
    else:raise HTTPException(400,'Lệnh không hợp lệ.')
    await broadcast();return {'ok':True}
