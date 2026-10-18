// Optional integration smoke test. Install playwright in the receiving agent's
// tooling environment and set BROWSER_BIN if using a supplied Chromium binary.
const {spawn}=require('child_process');
const fs=require('fs'),os=require('os'),path=require('path'),assert=require('assert');
let playwright;
try{playwright=require('playwright')}catch{playwright=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/playwright')}
const root=path.resolve(__dirname,'..'),base='http://127.0.0.1:8877';
const bank=JSON.parse(fs.readFileSync(path.join(root,'questions/bank.json')));
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function json(request,url,body){const r=body?await request.post(base+url,{data:body}):await request.get(base+url);assert(r.ok(),`${url}: ${r.status()} ${await r.text()}`);return r.json()}
(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'dau-an-browser-'));
 const server=spawn('python3',['-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8877','--workers','1','--no-access-log'],{cwd:root,env:{...process.env,HOST_PIN:'browser-test-only',DATA_DIR:dir,APP_SECRET:'browser-test-only'},stdio:'ignore'});
 let browser;const issues=[];
 try{
  let up=false;for(let i=0;i<80;i++){try{if((await fetch(base+'/healthz')).ok){up=true;break}}catch{}await sleep(100)}assert(up,'server did not start');
  browser=await playwright.chromium.launch({headless:true,executablePath:process.env.BROWSER_BIN||undefined,args:['--no-sandbox','--disable-gpu']});
  const host=await browser.newContext({viewport:{width:1920,height:1080}});
  await json(host.request,'/api/login',{role:'host',password:'browser-test-only'});
  const projector=await host.newPage();projector.on('pageerror',e=>issues.push(e.message));await projector.goto(base+'/screen');
  await projector.waitForSelector('.qr');assert(await projector.locator('img.qr').count()===6);
  const invitations=await json(host.request,'/api/host/invitations');
  const phones=[];
  for(const invitation of invitations){
   const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});const p=await context.newPage();p.on('pageerror',e=>issues.push(e.message));
   await p.goto(invitation.url);await p.waitForSelector('.buzzer');
   const me=await json(context.request,'/api/me');assert(me.team===invitation.id);
   phones.push({context,page:p,id:invitation.id});
  }
  await json(host.request,'/api/host/action',{action:'start'});await json(host.request,'/api/host/action',{action:'next'});
  await Promise.all(phones.map(x=>x.page.waitForSelector('[data-buzz]')));
  await Promise.all(phones.map(x=>x.page.locator('[data-buzz]').dispatchEvent('pointerdown')));
  for(let i=0;i<30;i++){const s=await json(host.request,'/api/state');if(s.phase==='PICK_LEVEL')break;await sleep(50)}
  let s=await json(host.request,'/api/state');assert(s.phase==='PICK_LEVEL');const winner=phones.find(x=>x.id===s.winner);
  await winner.page.waitForSelector('[data-level="1"]');await winner.page.locator('[data-level="1"]').click();
  await winner.page.waitForSelector('[data-choice]');s=await json(host.request,'/api/state');assert(!('correct' in s.question));
  const q=bank.find(x=>x.id===s.question.id);await winner.page.locator(`[data-choice="${q.correct}"]`).click();
  await projector.waitForSelector('.reveal');s=await json(host.request,'/api/state');assert(s.verdict==='correct');
  // Finish the remaining 7 rounds through authenticated APIs; verify durable pool.
  const seen=new Set([q.id]);
  for(let i=0;i<7;i++){
   await json(host.request,'/api/host/action',{action:'next'});s=await json(host.request,'/api/state');
   const p=phones[i%6];await json(p.context.request,'/api/team/action',{action:'buzz',round:s.round});
   const level=Number(Object.keys(s.remaining).find(k=>s.remaining[k]>0));
   await json(p.context.request,'/api/team/action',{action:'pick',level,round:s.round});
   s=await json(host.request,'/api/state');assert(!seen.has(s.question.id));seen.add(s.question.id);
   const answer=bank.find(x=>x.id===s.question.id).correct;
   await json(p.context.request,'/api/team/action',{action:'answer',choice:answer,round:s.round});
  }
  await json(host.request,'/api/host/action',{action:'next'});s=await json(host.request,'/api/state');assert(s.phase==='FINISHED'&&seen.size===8);assert(new Set(s.teams.map(t=>t.rank)).size===6);
  await projector.waitForSelector('.result-table');
  for(const size of [{width:1920,height:1080},{width:1366,height:768}]){await projector.setViewportSize(size);assert(await projector.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'horizontal overflow projector')}
  for(const p of phones)assert(await p.page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'phone horizontal overflow');
  assert.deepEqual(issues,[]);console.log('PASS: 6 browser sessions claimed via invitations; 6 real buzzer UI taps; question UI answered; 8 unique questions; 6 unique ranks; no page errors; no horizontal overflow.');
 }finally{if(browser)await browser.close();server.kill();fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
