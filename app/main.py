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
from urllib.parse import urlencode, urlsplit

import qrcode
import qrcode.image.svg
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError, ConfigDict
from typing import Literal
from .engine import Engine, RuleError, ROOT, TEAM_IDS

DATA = Path(os.getenv('DATA_DIR', ROOT / 'data')); DATA.mkdir(parents=True, exist_ok=True)
SECRET = os.getenv('APP_SECRET')
if not SECRET:
    secret_path = DATA / '.secret'
    if not secret_path.exists(): secret_path.write_text(secrets.token_hex(32))
    SECRET = secret_path.read_text().strip()
HOST_PIN = os.getenv('HOST_PIN', '')
if not HOST_PIN: raise RuntimeError('Set HOST_PIN before starting. See README.md.')
engine = Engine(DATA / 'quiz.sqlite3')
subscribers = set()  # (queue, role): mỗi máy nhận snapshot đúng vai trò của mình
login_failures = {}
buzz_times = {}  # token -> [ms...] chống bấm liên tục

class Payload(BaseModel):
    model_config = ConfigDict(extra='forbid')
class LoginPayload(Payload):
    role: Literal['host', 'team'] = 'team'
    username: str = Field(default='', max_length=32)
    password: str = Field(min_length=1, max_length=256)
class ClaimPayload(Payload):
    team: int = Field(ge=1, le=4, strict=True)
    code: str = Field(min_length=1, max_length=128)
class HostPayload(Payload):
    action: Literal['start', 'select_topic', 'select_level', 'arm', 'disarm', 'judge',
                    'reveal', 'rearm', 'next', 'finish', 'skip',
                    'pause', 'resume', 'reset_timer', 'adjust_score', 'set_score', 'undo',
                    'rename_team', 'release', 'set_settings', 'reset']
    team: int | None = Field(default=None, ge=1, le=4, strict=True)
    confirm: str | None = None
    round: int | None = Field(default=None, ge=0, strict=True)
    level: int | None = Field(default=None, ge=1, le=4, strict=True)
    topic: str | None = Field(default=None, max_length=32)
    verdict: Literal['correct', 'wrong'] | None = None
    delta: int | None = Field(default=None, ge=-999, le=999, strict=True)
    total: int | None = Field(default=None, ge=-999, le=9999, strict=True)
    expected: int | None = Field(default=None, ge=-999, le=9999, strict=True)
    name: str | None = Field(default=None, max_length=24)
    color: str | None = Field(default=None, max_length=9)
    settings: dict | None = None
    request_id: str | None = Field(default=None, max_length=64)
class TeamPayload(Payload):
    # Điện thoại chỉ bấm chuông; chọn câu/chấm điểm là quyền của MC.
    action: Literal['buzz']
    round: int = Field(ge=0, strict=True)

async def body_as(request, model):
    try: return model.model_validate(await request.json()).model_dump()
    except (ValidationError, ValueError, TypeError): raise HTTPException(422, 'Dữ liệu gửi lên chưa đúng định dạng.')

def digest(value): return hmac.new(SECRET.encode(), value.encode(), hashlib.sha256).hexdigest()
def team_password(n): return digest(f'password:{n}')[:10].upper()
def invite_code(n, version): return digest(f'invite:{n}:{version}')[:40]

async def broadcast():
    # Chỉ gởi tín hiệu — mỗi máy tự dựng snapshot theo vai trò ngay lúc gởi
    # (host nhận cả đáp án, màn chiếu/điện thoại nhận bản công khai). Queue 1 chỗ:
    # nếu kịp nhận nhiều sự kiện thì gộp lại, luôn gởi bản mới nhất.
    for queue, _role in tuple(subscribers):
        if queue.full(): queue.get_nowait()
        queue.put_nowait(True)

async def timer():
    previous = -1
    while True:
        engine.tick(); version = engine.snapshot()['version']
        if previous != version: await broadcast(); previous = version
        await asyncio.sleep(.1)

@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(timer())
    yield
    task.cancel()
    try: await task
    except asyncio.CancelledError: pass

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount('/static', StaticFiles(directory=ROOT / 'static'), name='static')

@app.middleware('http')
async def headers(request, call_next):
    if request.method == 'POST':
        origin = request.headers.get('origin')
        from urllib.parse import urlsplit
        if origin and urlsplit(origin).netloc != request.headers.get('host'):
            return JSONResponse({'error': 'Nguồn gửi không hợp lệ.'}, status_code=403)
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    if request.url.path.startswith('/static/'):
        if request.url.path.endswith(('.woff2', '.svg', '.mp3')):
            # Font/icon có tên file cố định nhưng gần như không bao giờ đổi — cache dài.
            response.headers['Cache-Control'] = 'public, max-age=604800'
        else:
            # JS/CSS đổi theo mỗi lần deploy — chỉ cache 5 phút, trang HTML luôn no-store
            # và dẫn link qua ?v= nên bản mới luôn được tải sau deploy.
            response.headers['Cache-Control'] = 'public, max-age=300'
    elif request.url.path.startswith('/preview'):
        # Trang preview tĩnh, tự chứa (inline CSS/JS) — không bắn CSP chặn inline.
        response.headers['Cache-Control'] = 'no-store'
    else:
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; connect-src 'self'; font-src 'self'; media-src 'self'; frame-ancestors 'self'")
    return response

@app.exception_handler(RuleError)
async def rule_error(request, exc): return JSONResponse({'error': str(exc)}, status_code=409)

def identity(request):
    token = request.cookies.get('quiz_session', '')
    with engine.tx() as c:
        row = c.execute('SELECT role,team FROM sessions WHERE token=? AND expires>?',
                        (digest(token), int(time.time()))).fetchone()
    return dict(row) if row else {'role': 'viewer', 'team': None}

def require(request, role):
    who = identity(request)
    if who['role'] != role: raise HTTPException(401, 'Vui lòng đăng nhập đúng vai trò.')
    return who

def session(c, role, team):
    raw = secrets.token_urlsafe(32)
    c.execute('INSERT INTO sessions VALUES(?,?,?,?)', (digest(raw), role, team, int(time.time()) + 43200))
    return raw

def cookie_response(raw, request):
    r = JSONResponse({'ok': True})
    secure = bool(os.getenv('RENDER')) or request.url.scheme == 'https'
    r.set_cookie('quiz_session', raw, httponly=True, secure=secure, samesite='strict', max_age=43200)
    return r

def check_rate(request):
    # Render đặt proxy trước app: lấy hop đầu của X-Forwarded-For để chặn đúng thiết bị.
    fwd = request.headers.get('x-forwarded-for', '')
    key = fwd.split(',')[0].strip() if fwd else (request.client.host if request.client else 'unknown')
    now = time.monotonic(); times = [t for t in login_failures.get(key, []) if now - t < 60]
    if len(times) >= 30: raise HTTPException(429, 'Thử lại sau một phút.')
    times.append(now); login_failures[key] = times
    if len(login_failures) > 512: login_failures.clear()

def buzz_rate(token):
    # Chuông: tối đa 6 lần / 5 giây cho một thiết bị — chống spam không chống chơi.
    now = time.monotonic()
    times = [t for t in buzz_times.get(token, []) if now - t < 5]
    if len(times) >= 6: raise HTTPException(429, 'Bấm chậm lại một chút nhé!')
    times.append(now); buzz_times[token] = times
    if len(buzz_times) > 1024: buzz_times.clear()

@app.get('/healthz')
@app.get('/health')
def health():
    return {'ok': True, 'app': 'duong-len-dinh-12-2', 'phase': engine.snapshot()['phase']}

@app.get('/')
@app.get('/screen')
@app.get('/host')
@app.get('/play')
def page(): return FileResponse(ROOT / 'static/index.html')

@app.get('/preview')
def preview(): return FileResponse(ROOT / 'preview/index.html')

@app.get('/api/me')
def me(request: Request): return identity(request)

@app.get('/api/state')
def state(request: Request):
    who = identity(request)
    return engine.snapshot(role=who['role'])

@app.get('/api/events')
async def events(request: Request):
    role = identity(request).get('role') or 'viewer'
    async def stream():
        queue = asyncio.Queue(maxsize=1); subscribers.add((queue, role))
        try:
            yield 'data: ' + json.dumps(engine.snapshot(role=role), ensure_ascii=False) + '\n\n'
            while not await request.is_disconnected():
                try:
                    await asyncio.wait_for(queue.get(), timeout=10)
                    yield 'data: ' + json.dumps(engine.snapshot(role=role), ensure_ascii=False) + '\n\n'
                except asyncio.TimeoutError: yield ': heartbeat\n\n'
        finally: subscribers.discard((queue, role))
    return StreamingResponse(stream(), media_type='text/event-stream',
                             headers={'X-Accel-Buffering': 'no', 'Cache-Control': 'no-cache'})

@app.post('/api/login')
async def login(request: Request):
    check_rate(request); body = await body_as(request, LoginPayload)
    if body.get('role') == 'host':
        if not hmac.compare_digest(str(body.get('password', '')), HOST_PIN): raise HTTPException(401, 'Mã MC chưa đúng.')
        with engine.tx() as c: raw = session(c, 'host', None)
    else:
        name = str(body.get('username', ''))
        if name not in [f'doi{n}' for n in TEAM_IDS]: raise HTTPException(401, 'Tài khoản chưa đúng.')
        n = int(name[-1])
        if not hmac.compare_digest(str(body.get('password', '')), team_password(n)): raise HTTPException(401, 'Mật khẩu chưa đúng.')
        with engine.tx() as c:
            reseat(c, request, n)
            raw = session(c, 'team', n)
    return cookie_response(raw, request)

def reseat(c, request, n):
    # Quét QR lúc nào cũng được; một đội nhận nhiều thiết bị; đổi đội thì nhả đội cũ.
    token = request.cookies.get('quiz_session', '')
    if token: c.execute('DELETE FROM sessions WHERE token=? AND role="team"', (digest(token),))

@app.post('/api/claim')
async def claim(request: Request):
    check_rate(request); b = await body_as(request, ClaimPayload)
    try: n = int(b.get('team', 0))
    except (ValueError, TypeError): raise HTTPException(400, 'Đội không hợp lệ.')
    if n not in TEAM_IDS: raise HTTPException(400, 'Đội không hợp lệ.')
    who = identity(request)
    if who['role'] == 'host': raise RuleError('Máy này đang là bảng điều khiển của MC. Quét QR bằng điện thoại của đội nhé.')
    with engine.tx() as c:
        version = c.execute('SELECT qr_version FROM teams WHERE id=?', (n,)).fetchone()[0]
        if not hmac.compare_digest(str(b.get('code', '')), invite_code(n, version)): raise HTTPException(401, 'Mã QR đã cũ hoặc không hợp lệ.')
        if who['role'] == 'team' and who['team'] == n: return JSONResponse({'ok': True})
        reseat(c, request, n)
        raw = session(c, 'team', n)
    return cookie_response(raw, request)

def invitations(request):
    base = os.getenv('PUBLIC_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL') or str(request.base_url).rstrip('/')
    with engine.tx() as c:
        teams = [dict(r) for r in c.execute('SELECT id,name,qr_version FROM teams ORDER BY id')]
        active = {r[0] for r in c.execute('SELECT team FROM sessions WHERE role="team" AND expires>?', (int(time.time()),))}
    return [dict(id=t['id'], name=t['name'], username=f'doi{t["id"]}', password=team_password(t['id']),
                 connected=t['id'] in active,
                 url=base.rstrip('/') + '/play?' + urlencode({'team': t['id'], 'code': invite_code(t['id'], t['qr_version'])}))
            for t in teams]

@app.get('/api/host/invitations')
def invitation_list(request: Request): require(request, 'host'); return invitations(request)

@app.get('/api/join')
def join_links(request: Request):
    # Máy chiếu lobby cần QR thật mà không đăng nhập host: trả đủ id/name/url,
    # không kèm tài khoản/mật khẩu. URL chính là "vé vào lớp" đang hiển thị công khai trên màn hình.
    return [dict(id=i['id'], name=i['name'], url=i['url']) for i in invitations(request)]

@app.get('/api/host/qr/{team_id}.svg')
def qr_host(team_id: int, request: Request):
    require(request, 'host')
    return _qr_svg(team_id, request)

@app.get('/api/qr/{team_id}.svg')
def qr_public(team_id: int, request: Request):
    # QR lobby trên máy chiếu: mã QR chính là "vé vào lớp" hiển thị công khai,
    # không chứa mật khẩu nhóm; chỉ trỏ tới link /play?team&code như khi quét tay.
    return _qr_svg(team_id, request)

def _qr_svg(team_id, request):
    if team_id not in TEAM_IDS: raise HTTPException(404)
    url = next(i['url'] for i in invitations(request) if i['id'] == team_id)
    qr = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=4)
    buf = io.BytesIO(); qr.save(buf)
    return Response(buf.getvalue(), media_type='image/svg+xml')

@app.post('/api/host/action')
async def host_action(request: Request):
    who = require(request, 'host'); b = await body_as(request, HostPayload); action = b.get('action')
    r = b.get('round')
    if action == 'select_topic' and not b.get('topic'): raise HTTPException(422, 'Thiếu chủ đề.')
    if action == 'select_level' and b.get('level') is None: raise HTTPException(422, 'Thiếu mức độ.')
    if action == 'judge' and not b.get('verdict'): raise HTTPException(422, 'Thiếu phán quyết.')
    if action in ('adjust_score', 'rename_team', 'release', 'set_score') and b.get('team') is None:
        raise HTTPException(422, 'Thiếu đội.')
    if action == 'adjust_score' and (b['delta'] is None or not b.get('request_id')):
        raise HTTPException(422, 'Thiếu điểm hoặc mã lệnh.')
    if action == 'set_score' and b['total'] is None: raise HTTPException(422, 'Thiếu tổng điểm.')
    if action == 'rename_team' and not b.get('name'): raise HTTPException(422, 'Thiếu tên đội.')
    if action == 'set_settings' and not b.get('settings'): raise HTTPException(422, 'Thiếu cài đặt.')
    if action == 'start': engine.start()
    elif action == 'select_topic': engine.select_topic(str(b['topic']))
    elif action == 'select_level': engine.select_level(int(b['level']))
    elif action == 'arm': engine.arm(r)
    elif action == 'disarm': engine.disarm()
    elif action == 'judge': engine.judge(b['verdict'], r)
    elif action == 'reveal': engine.reveal(r)
    elif action == 'rearm': engine.rearm(r)
    elif action == 'next': engine.next()
    elif action == 'finish': engine.finish()
    elif action == 'skip': engine.skip(r)
    elif action == 'pause': engine.pause(r)
    elif action == 'resume': engine.resume(r)
    elif action == 'reset_timer': engine.reset_timer(r)
    elif action == 'adjust_score': engine.adjust_score(int(b['team']), int(b['delta']), b['request_id'])
    elif action == 'set_score': engine.set_score(int(b['team']), int(b['total']), b.get('expected'))
    elif action == 'undo': engine.undo()
    elif action == 'rename_team': engine.rename_team(int(b['team']), b.get('name'), b.get('color'))
    elif action == 'set_settings': engine.set_settings(b['settings'])
    elif action == 'release':
        n = int(b.get('team', 0))
        if n not in TEAM_IDS: raise RuleError('Đội không hợp lệ.')
        with engine.tx() as c:
            c.execute('DELETE FROM sessions WHERE team=?', (n,))
            c.execute('UPDATE teams SET qr_version=qr_version+1 WHERE id=?', (n,))
    elif action == 'reset':
        if b.get('confirm') != 'RESET': raise RuleError('Thiếu xác nhận đặt lại trận.')
        engine.reset()
    else: raise HTTPException(400, 'Lệnh không hợp lệ.')
    # Local echo: trả ngay snapshot mới về chính máy vừa bấm — UI cập nhật sau
    # đúng 1 lượt mạng thay vì chờ SSE rồi GET /api/state thêm 2 lượt.
    await broadcast(); return {**engine.snapshot(role='host'), 'ok': True}

@app.post('/api/team/action')
async def team_action(request: Request):
    who = require(request, 'team'); b = await body_as(request, TeamPayload)
    token = request.cookies.get('quiz_session', '')
    buzz_rate(digest(token))
    try: round_no = int(b.get('round', -1))
    except (ValueError, TypeError): raise HTTPException(400, 'Thiếu câu hiện tại.')
    if b.get('action') == 'buzz': engine.buzz(who['team'], round_no)
    else: raise HTTPException(400, 'Lệnh không hợp lệ.')
    # Local echo cho chuông: điện thoại biết ngay mình giành quyền hay chưa.
    await broadcast(); return {**engine.snapshot(role='team'), 'ok': True}

@app.get('/api/host/export')
def export(request: Request):
    require(request, 'host')
    data = json.dumps(engine.export(), ensure_ascii=False)
    return Response(data, media_type='application/json',
                    headers={'Content-Disposition': 'attachment; filename=dinh-12-2-state.json'})

@app.post('/api/host/import')
async def import_state(request: Request):
    require(request, 'host'); body = await request.json()
    try:
        engine.import_state(body)
    except RuleError:
        raise
    except Exception: raise HTTPException(422, 'File state không hợp lệ.')
    await broadcast(); return {'ok': True}
