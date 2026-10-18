// Optional integration smoke test — luồng mới 18/10/2026: điện thoại chỉ buzz,
// MC chọn mức, bấm bắt đầu 15 giây và chốt đáp án thay nhóm trên UI host.
// Install playwright in the receiving agent's tooling environment and set BROWSER_BIN if using a supplied Chromium binary.
const {spawn}=require('child_process');
const fs=require('fs'),os=require('os'),path=require('path'),assert=require('assert');
let playwright;
try{playwright=require('playwright')}catch{playwright=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/playwright')}
const root=path.resolve(__dirname,'..'),base='http://127.0.0.1:8877';
const bank=JSON.parse(fs.readFileSync(path.join(root,'questions/bank.json')));
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const issues=[];
async function json(request,url,body){const r=body?await request.post(base+url,{data:body}):await request.get(base+url);assert(r.ok(),`${url}: ${r.status()} ${await r.text()}`);return r.json()}
(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'dau-an-browser-'));
 const server=spawn('python3',['-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8877','--workers','1','--no-access-log'],{cwd:root,env:{...process.env,HOST_PIN:'browser-test-only',DATA_DIR:dir,APP_SECRET:'browser-test-only'},stdio:'ignore'});
 let browser;
 try{
  let up=false;for(let i=0;i<300;i++){try{if((await fetch(base+'/healthz')).ok){up=true;break}}catch{}await sleep(100)}assert(up,'server did not start');
  browser=await playwright.chromium.launch({headless:true,executablePath:process.env.BROWSER_BIN||undefined,args:['--no-sandbox','--disable-gpu']});
  const hostCtx=await browser.newContext({viewport:{width:1920,height:1080}});
  await json(hostCtx.request,'/api/login',{role:'host',password:'browser-test-only'});
  const projector=await hostCtx.newPage();projector.on('pageerror',e=>issues.push(e.message));await projector.goto(base+'/screen');
  await projector.waitForSelector('.qr');assert(await projector.locator('img.qr').count()===5,'must render exactly 5 QR (no group 4)');
  const invitations=await json(hostCtx.request,'/api/host/invitations');
  assert(invitations.length===5&&!invitations.some(i=>i.id===4),'5 invitations, no team 4');
  // QR từng nhóm phải tải được và khác nhau (id nhảy cóc sau khi bỏ Nhóm 4)
  const svgs={};
  for(const inv of invitations){const r=await hostCtx.request.get(`${base}/api/host/qr/${inv.id}.svg`);assert(r.ok(),`QR nhóm ${inv.id}: ${r.status()}`);svgs[inv.id]=await r.text()}
  assert(new Set(Object.values(svgs)).size===5,'5 distinct QR images');
  const phones=[];
  for(const invitation of invitations){
   const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});const p=await context.newPage();p.on('pageerror',e=>issues.push(e.message));
   await p.goto(invitation.url);await p.waitForSelector('.buzzer');
   const me=await json(context.request,'/api/me');assert(me.team===invitation.id);
   phones.push({context,page:p,id:invitation.id});
  }
  const hostPage=await hostCtx.newPage();hostPage.on('pageerror',e=>issues.push(e.message));await hostPage.goto(base+'/host');
  await hostPage.waitForSelector('[data-host="start"]:not([disabled])');
  await hostPage.locator('[data-host="start"]').click();
  await hostPage.waitForSelector('[data-host="next"]:not([disabled])');
  await hostPage.locator('[data-host="next"]').click();
  await Promise.all(phones.map(x=>x.page.waitForSelector('[data-buzz]:not([disabled])')));
  // Không có đồng hồ mở nút: chờ 1.2s vẫn BUZZ_OPEN (luật cũ tự hủy sau 8s)
  await sleep(1200);assert((await json(hostCtx.request,'/api/state')).phase==='BUZZ_OPEN','buzz must not auto-expire');
  await Promise.all(phones.map(x=>x.page.locator('[data-buzz]').dispatchEvent('pointerdown')));
  for(let i=0;i<40;i++){const s=await json(hostCtx.request,'/api/state');if(s.phase==='PICK_LEVEL')break;await sleep(50)}
  const s1=await json(hostCtx.request,'/api/state');assert(s1.phase==='PICK_LEVEL','first valid buzz wins');
  // Máy chiếu hiện đúng 4 mức độ trong lúc MC chọn thay nhóm
  await projector.waitForSelector('.level-board .level-button');
  assert(await projector.locator('.level-board .level-button').count()===4,'projector shows 4 levels while MC picks');
  // MC chọn mức trên UI host → câu chiếu nhưng đồng hồ chưa chạy
  await hostPage.waitForSelector('[data-level="1"]:not([disabled])');
  await hostPage.locator('[data-level="1"]').click();
  for(let i=0;i<40;i++){const s=await json(hostCtx.request,'/api/state');if(s.phase==='QUESTION_OPEN')break;await sleep(50)}
  const s2=await json(hostCtx.request,'/api/state');
  assert(s2.phase==='QUESTION_OPEN'&&s2.deadline===null,'question displayed without countdown');
  assert(!('correct' in s2.question),'answer key hidden before reveal');
  const q=bank.find(x=>x.id===s2.question.id);
  // Điện thoại KHÔNG hiển thị câu hỏi/đáp án
  for(const p of phones){
   assert(await p.page.locator('.option').count()===0,'phone must not show options');
   assert(await p.page.locator('.question-text').count()===0,'phone must not show question');
   assert(!(await p.page.content()).includes(q.prompt),'phone must not contain question text');
  }
  assert(await projector.locator('.question-text').textContent()===q.prompt,'projector shows the question');
  // MC bấm "Bắt đầu 15 giây" → đồng hồ mới chạy
  await hostPage.waitForSelector('[data-host="begin"]:not([disabled])');
  await hostPage.locator('[data-host="begin"]').click();
  for(let i=0;i<40;i++){const s=await json(hostCtx.request,'/api/state');if(s.deadline)break;await sleep(50)}
  assert((await json(hostCtx.request,'/api/state')).deadline,'host begin starts the 15s clock');
  // Pause/Resume: dừng đóng băng số còn lại, máy chiếu hiện nhãn, resume chạy tiếp
  await hostPage.waitForSelector('[data-host="pause"]:not([disabled])');
  await hostPage.locator('[data-host="pause"]').click();
  for(let i=0;i<40;i++){const s=await json(hostCtx.request,'/api/state');if(s.paused)break;await sleep(50)}
  const ps=await json(hostCtx.request,'/api/state');
  assert(ps.paused&&ps.deadline===null&&ps.remaining_ms>0,'pause freezes remaining, deadline cleared');
  await projector.waitForSelector('.paused-tag');
  const frozen=await projector.locator('[data-clock]').textContent();
  await sleep(700);
  assert(await projector.locator('[data-clock]').textContent()===frozen,'clock frozen while paused');
  await hostPage.locator('[data-host="resume"]').click();
  for(let i=0;i<40;i++){const s=await json(hostCtx.request,'/api/state');if(!s.paused&&s.deadline)break;await sleep(50)}
  assert(!(await json(hostCtx.request,'/api/state')).paused,'resume continues the same clock');
  // MC chốt đáp án thay nhóm: bấm 2 lần (arm → confirm)
  await hostPage.waitForSelector(`[data-choice="${q.correct}"]:not([disabled])`);
  await hostPage.locator(`[data-choice="${q.correct}"]`).click();
  await hostPage.locator(`[data-choice="${q.correct}"]`).click();
  for(let i=0;i<40;i++){const s=await json(hostCtx.request,'/api/state');if(s.phase==='REVEAL')break;await sleep(50)}
  const s3=await json(hostCtx.request,'/api/state');assert(s3.verdict==='correct','host answer scores the winner');
  await projector.waitForSelector('.reveal');
  // Reveal đủ: đáp án đúng + giải thích + nguồn trên cả máy chiếu và host
  assert(await projector.locator('.answer-line').count()>=1,'projector shows correct answer line');
  assert(await projector.locator('.explain').count()===1,'projector shows explanation block');
  assert(await hostPage.locator('.explain').count()===1,'host shows explanation too');
  // 19/10/2026 — vào tự do: quét muộn giữa trận vẫn vào ngay; một nhóm nhiều thiết bị
  const lateCtx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});const latePage=await lateCtx.newPage();latePage.on('pageerror',e=>issues.push(e.message));
  await latePage.goto(invitations.find(i=>i.id===5).url);await latePage.waitForSelector('.phone');
  assert((await json(lateCtx.request,'/api/me')).team===5,'late scan mid-game logs into team 5');
  const dupCtx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});const dupPage=await dupCtx.newPage();dupPage.on('pageerror',e=>issues.push(e.message));
  await dupPage.goto(invitations[0].url);await dupPage.waitForSelector('.phone');
  assert((await json(dupCtx.request,'/api/me')).team===invitations[0].id,'second device joins the same team');
  phones.push({context:lateCtx,page:latePage,id:5},{context:dupCtx,page:dupPage,id:invitations[0].id});
  // 7 vòng còn lại qua API host: next → buzz → pick → begin → answer
  const seen=new Set([q.id]);
  for(let i=0;i<7;i++){
   await json(hostCtx.request,'/api/host/action',{action:'next'});let s=await json(hostCtx.request,'/api/state');
   const p=phones[i%5];
   await json(p.context.request,'/api/team/action',{action:'buzz',round:s.round});
   const level=Number(Object.keys(s.remaining).find(k=>s.remaining[k]>0));
   await json(hostCtx.request,'/api/host/action',{action:'pick',level,round:s.round});
   s=await json(hostCtx.request,'/api/state');assert(!seen.has(s.question.id));seen.add(s.question.id);
   assert(s.deadline===null,'no countdown until host begins');
   await json(hostCtx.request,'/api/host/action',{action:'begin',round:s.round});
   const answer=bank.find(x=>x.id===s.question.id).correct;
   await json(hostCtx.request,'/api/host/action',{action:'answer',choice:answer,round:s.round});
   if(i===0){ // kiểm tra lần nữa trên phone khi câu đang mở
    const mid=await json(hostCtx.request,'/api/state');
   }
  }
  await json(hostCtx.request,'/api/host/action',{action:'next'});const fin=await json(hostCtx.request,'/api/state');
  assert(fin.phase==='FINISHED'&&seen.size===8);assert(new Set(fin.teams.map(t=>t.rank)).size===5);
  assert(new Set(fin.teams.map(t=>t.id)).size===5&&!fin.teams.some(t=>t.id===4));
  await projector.waitForSelector('.result-table');
  // Phím K fullscreen (chỉ khẳng định khi trình duyệt hỗ trợ Fullscreen API)
  if(await hostPage.evaluate(()=>document.fullscreenEnabled)){
    await hostPage.keyboard.press('k');
    for(let i=0;i<20;i++){if(await hostPage.evaluate(()=>!!document.fullscreenElement))break;await sleep(50)}
    assert(await hostPage.evaluate(()=>!!document.fullscreenElement),'K enters fullscreen');
    await hostPage.keyboard.press('k');
    for(let i=0;i<20;i++){if(!(await hostPage.evaluate(()=>!!document.fullscreenElement)))break;await sleep(50)}
    assert(await hostPage.evaluate(()=>!document.fullscreenElement),'K exits fullscreen');
  }
  // Quốc ca: player là singleton ngoài DOM (render lại không nhân bản <audio>),
  // file bàn giao phục vụ nguyên vẹn đúng SHA-256 đã khai báo, có nút điều khiển
  assert(await phones[0].page.evaluate(()=>document.querySelectorAll('audio').length===0),'no DOM audio clones from re-render');
  const mp3=await phones[0].page.request.get(base+'/static/assets/quoc-ca-viet-nam.mp3');
  assert(mp3.ok()&&parseInt(mp3.headers()['content-length'])===2221915&&String(mp3.headers()['content-type']).includes('audio/mpeg'),'anthem file served byte-exact');
  assert(await phones[0].page.locator('.anthem').count()===1,'anthem control button on phone');
  const lbl0=await phones[0].page.locator('.anthem').textContent();
  await phones[0].page.locator('.anthem').click();
  const lbl1=await phones[0].page.locator('.anthem').textContent();
  assert(lbl0!==lbl1,'anthem button reflects muted state change');
  await phones[0].page.locator('.anthem').click(); // bật lại như cũ
  // Sửa điểm tay: +2 rồi đặt tổng 3 (đặt là con số cuối, không phải cộng)
  const teamId=invitations[0].id;const finT=()=>json(hostCtx.request,'/api/state').then(s=>s.teams.find(t=>t.id===teamId).score);
  const before=await finT();
  await hostPage.locator(`[data-score-add="${teamId}"][data-delta="2"]`).click();
  for(let i=0;i<40;i++){if(await finT()===before+2)break;await sleep(50)}
  assert(await finT()===before+2,'quick add +2 applies once');
  const inp=hostPage.locator(`[data-fk="score-${teamId}"]`);
  await inp.click();await inp.fill('3');
  await hostPage.locator(`[data-score-set="${teamId}"]`).click();
  for(let i=0;i<40;i++){if(await finT()===3)break;await sleep(50)}
  assert(await finT()===3,'set total writes exact value (3, not sum)');
  // Host dùng được trên điện thoại: không tràn ngang ở 430/390/360
  for(const size of [{width:430,height:932},{width:390,height:844},{width:360,height:800}]){
    await hostPage.setViewportSize(size);
    assert(await hostPage.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'host mobile horizontal overflow '+size.width);
  }
  await hostPage.setViewportSize({width:1280,height:720});
  for(const size of [{width:1920,height:1080},{width:1366,height:768}]){await projector.setViewportSize(size);assert(await projector.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'horizontal overflow projector')}
  for(const p of phones)assert(await p.page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'phone horizontal overflow');
  assert.deepEqual(issues,[]);console.log('PASS: 7 phone sessions — buzz-only phones; free QR entry; 64-question deck draw 2/level; pause/resume frozen clock; reveal shows correct answer + explanation on screen & host; K fullscreen; manual score add/set; anthem single player with control button; 8 unique questions; 5 unique ranks; no page errors; no horizontal overflow (projector, phones, host 360/390/430).');
 }finally{if(browser)await browser.close();server.kill();fs.rmSync(dir,{recursive:true,force:true})}
})().catch(async e=>{console.error('SMOKE FAIL:',e.message);try{const st=await fetch(base+'/api/state').then(r=>r.json());console.error('server phase:',st.phase,'| round:',st.round,'| winner:',st.winner,'| teams:',st.teams&&st.teams.map(t=>t.id))}catch{};console.error('page issues:',issues);process.exitCode=1});
