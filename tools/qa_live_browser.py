#!/usr/bin/env python3
"""End-to-end Chromium QA against a REAL local Uvicorn game instance.

This is not the static preview: real sessions, SSE, cookie persistence, four
concurrent phone buzzes and live projector/admin DOM are exercised. Uses a
temporary SQLite database and never touches Render's running game.
"""
import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PORT = 8239
BASE = f'http://127.0.0.1:{PORT}'
TRACK = """
window.__qa = {long:[], shifts:[]};
if (PerformanceObserver.supportedEntryTypes.includes('longtask')) {
 new PerformanceObserver(list => {
  for (const entry of list.getEntries()) window.__qa.long.push(entry.duration);
 }).observe({entryTypes:['longtask']});
}
if (PerformanceObserver.supportedEntryTypes.includes('layout-shift')) {
 new PerformanceObserver(list => {
  for (const entry of list.getEntries()) if(!entry.hadRecentInput)window.__qa.shifts.push(entry.value);
 }).observe({entryTypes:['layout-shift']});
}
"""

def get(path):
    with urllib.request.urlopen(BASE+path,timeout=6) as response:
        return json.loads(response.read().decode())

def post_with_cookie(path,payload,cookie):
    data=json.dumps(payload).encode('utf-8')
    req=urllib.request.Request(BASE+path,data=data,headers={
        'Content-Type':'application/json',
        'Cookie':'quiz_session='+cookie,
    })
    with urllib.request.urlopen(req,timeout=8) as response:
        return json.loads(response.read().decode())

def state_host(page):
    return page.evaluate("""async () => {
      let r=await fetch('/api/state');if(!r.ok)throw Error('state '+r.status);
      return await r.json();
    }""")

def action(page,name,**kwargs):
    return page.evaluate("""async (args) => {
      const r=await fetch('/api/host/action',{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(args)
      });
      const j=await r.json();
      if(!r.ok)throw Error(j.error||JSON.stringify(j));
      return j;
    }""",dict(action=name,**kwargs))

def tracked(context,errors,label):
    page=context.new_page()
    page.on('pageerror',lambda error: errors.append(f'{label} JS: {error}'))
    page.on('console',lambda msg: errors.append(f'{label} console: {msg.text}') if msg.type == 'error' else None)
    return page

def wait_health(proc):
    for _ in range(100):
        if proc.poll() is not None: raise RuntimeError('Local Uvicorn exited early')
        try:
            if get('/healthz').get('ok'): return
        except Exception:
            time.sleep(.15)
    raise TimeoutError('Local Uvicorn /healthz unavailable')

def main():
    errors=[]
    with tempfile.TemporaryDirectory() as data_dir:
        env=os.environ.copy()
        env.update(HOST_PIN='qa-host-pin',APP_SECRET='qa-static-secret',DATA_DIR=data_dir,
                   PUBLIC_BASE_URL=BASE)
        proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1',
                               '--port',str(PORT),'--workers','1','--no-access-log'],
                              cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            wait_health(proc)
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,args=['--no-sandbox'])
                try:
                    screen_ctx=browser.new_context(viewport={'width':1280,'height':720})
                    screen_ctx.add_init_script(TRACK)
                    screen=tracked(screen_ctx,errors,'projector')
                    screen.goto(BASE+'/screen',wait_until='domcontentloaded')
                    screen.wait_for_selector('.proj')

                    host_ctx=browser.new_context(viewport={'width':1366,'height':768})
                    host_ctx.add_init_script(TRACK)
                    host=tracked(host_ctx,errors,'host')
                    host.goto(BASE+'/host')
                    host.locator('#login input[name=password]').fill('qa-host-pin')
                    host.locator('#login button[type=submit]').click()
                    host.wait_for_selector('.admin-wrap')

                    joins=get('/api/join')
                    assert len(joins)==4,joins
                    phones=[]
                    for item in joins:
                        ctx=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
                        ctx.add_init_script(TRACK)
                        page=tracked(ctx,errors,f'phone{item["id"]}')
                        page.goto(item['url'],wait_until='domcontentloaded')
                        page.wait_for_selector('.phone-root',timeout=10000)
                        page.wait_for_function('() => !!document.querySelector(".phone-head .tn")')
                        cookie=next(c['value'] for c in ctx.cookies() if c['name']=='quiz_session')
                        phones.append((ctx,page,cookie,item['id']))

                    s=action(host,'start')
                    assert s['phase']=='WAIT'
                    s=action(host,'arm')
                    assert s['phase']=='BUZZ'
                    for _,page,_,_ in phones:
                        page.wait_for_selector('.buzzer.armed',timeout=6000)
                    # Send real concurrent HTTP requests using each phone's
                    # browser session. Server decides the winner, never JS.
                    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                        responses=list(ex.map(lambda item:post_with_cookie('/api/team/action',
                            {'action':'buzz','round':0},item[2]),phones))
                    s=state_host(host)
                    assert s['phase']=='BOARD' and s['winner'] in [1,2,3,4],s
                    assert s['buzz_queue']==[s['winner']],s
                    winner=s['winner']
                    winning_name=next(t['name'] for t in s['teams'] if t['id']==winner)
                    screen.wait_for_function('(name)=>document.querySelector(".ws-name")?.textContent.includes(name)',
                                             arg=winning_name,timeout=7000)
                    assert winning_name in screen.locator('.winner-strip').inner_text()
                    assert 'Chọn' in screen.locator('.topic-board').inner_text()

                    s=action(host,'select_topic',topic='hoahoc')
                    assert s['phase']=='LEVEL'
                    s=action(host,'select_level',level=2)
                    assert s['phase']=='QUESTION'
                    screen.wait_for_selector('.q-text',timeout=6000)
                    assert winning_name in screen.locator('.owner-chip').inner_text()
                    assert 'answer' not in get('/api/state').get('question',{}), 'Answer leak'

                    s=action(host,'judge',verdict='wrong',round=1)
                    assert s['phase']=='QUESTION' and s['wrong_shown'],s
                    s=action(host,'rearm',round=1)
                    assert s['phase']=='BUZZ'
                    challenger=next(item for item in phones if item[3]!=winner)
                    s=post_with_cookie('/api/team/action',{'action':'buzz','round':1},challenger[2])
                    assert s['phase']=='BOARD' and s['winner']==challenger[3]
                    # Exact same subject can be selected by a new winner.
                    s=action(host,'select_topic',topic='hoahoc')
                    assert s['phase']=='LEVEL'
                    s=action(host,'select_level',level=1)
                    assert s['phase']=='QUESTION'
                    s=action(host,'judge',verdict='correct',round=2)
                    assert s['phase']=='REVEAL' and s['awarded']==10,s
                    screen.wait_for_selector('.expl',timeout=7000)
                    screen.wait_for_function('(n)=>[...document.querySelectorAll(".strip-card")].some(e=>e.getAttribute("data-strip")==String(n)&&e.textContent.includes("10"))',arg=challenger[3])

                    # Reload phone and verify its session remains bound to team.
                    ctx,page,cookie,team_id=challenger
                    page.reload(wait_until='domcontentloaded')
                    page.wait_for_selector('.phone-root',timeout=7000)
                    assert 'Đội' in page.locator('.phone-head').inner_text()
                    s=action(host,'next')
                    assert s['phase']=='WAIT'
                    s=action(host,'finish')
                    assert s['phase']=='PODIUM'
                    screen.wait_for_selector('.pod-scr',timeout=7000)

                    report={}
                    for name,page in [('projector',screen),('host',host),('phone',challenger[1])]:
                        report[name]=page.evaluate("""() => {
                            const resources=performance.getEntriesByType('resource');
                            const nonFonts=resources.filter(r=>!r.name.match(/\\.(woff2|woff|ttf)(\\?|$)/i));
                            const bytes=nonFonts.reduce((n,r)=>n+(r.transferSize||r.decodedBodySize||0),0);
                            return {
                              long_tasks_over_100ms:window.__qa.long.filter(n=>n>100).length,
                              max_long_task_ms:Math.max(0,...window.__qa.long),
                              layout_shift_score:window.__qa.shifts.reduce((n,v)=>n+v,0),
                              nonfont_resource_bytes:bytes,
                              resources:resources.length
                            };
                        }""")
                    report.update(winner=winner,challenger=challenger[3],console_errors=errors,
                                  four_phone_sessions=True,topic_replayed=True,final_phase=s['phase'])
                    (ROOT / 'docs/ui-after/live-qa-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
                    print(json.dumps(report,ensure_ascii=False,indent=2))
                    assert not errors,errors
                    assert report['projector']['long_tasks_over_100ms']==0,'projector long tasks'
                    assert report['phone']['long_tasks_over_100ms']==0,'phone long tasks'
                finally:
                    browser.close()
        finally:
            proc.terminate()
            try:proc.wait(timeout=8)
            except subprocess.TimeoutExpired:proc.kill()

if __name__=='__main__':
    main()
