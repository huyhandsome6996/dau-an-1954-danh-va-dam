const {spawn}=require('child_process'),fs=require('fs'),path=require('path');
let pw;try{pw=require('playwright')}catch{pw=require(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES+'/playwright')}
const root=path.resolve(__dirname,'..');
(async()=>{const srv=spawn('python3',['-m','http.server','8765','--bind','127.0.0.1'],{cwd:root,stdio:'ignore'});let browser;
try{
 await new Promise(r=>setTimeout(r,700));browser=await pw.chromium.launch({headless:true,executablePath:process.env.BROWSER_BIN||undefined,args:['--no-sandbox','--disable-gpu']});
 const p=await browser.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1});
 await p.goto('http://127.0.0.1:8765/slides/transition.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:path.join(root,'slides/01_Chuyen_sang_tro_choi_1920x1080.png')});
 for(const [view,file] of [['','02_Man_hinh_cau_hoi.png'],['lobby','03_Sanh_6_nhom.png'],['results','04_Xep_hang.png']]){
  await p.goto('http://127.0.0.1:8765/preview/index.html?view='+view);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:path.join(root,'preview',file)});
 }
 await p.setViewportSize({width:390,height:844});await p.goto('http://127.0.0.1:8765/preview/index.html?view=phone');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:path.join(root,'preview/05_Dien_thoai.png')});
 const bank=JSON.parse(fs.readFileSync(path.join(root,'questions/bank.json')));const failures=[];let checks=0;
 for(const size of [{width:1920,height:1080},{width:1366,height:768}]){
  await p.setViewportSize(size);await p.goto('http://127.0.0.1:8765/preview/index.html');await p.evaluate(()=>document.fonts.ready);
  for(const q of bank){for(const phase of ['QUESTION_OPEN','REVEAL']){
   const d=await p.evaluate(({q,phase})=>{state.question=q;state.phase=phase;state.verdict='correct';state.answer=q.correct;render();return{w:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight}}, {q,phase});checks++;
   if(d.w>size.width||d.h>size.height)failures.push({q:q.id,phase,size,...d});
  }}
 }
 for(const size of [{width:390,height:844},{width:360,height:800}]){
  await p.setViewportSize(size);await p.goto('http://127.0.0.1:8765/preview/index.html?view=phone');
  for(const q of bank){const d=await p.evaluate(q=>{state.question=q;state.phase='QUESTION_OPEN';state.winner=3;render();return{w:document.documentElement.scrollWidth}},q);checks++;if(d.w>size.width)failures.push({q:q.id,size,...d});}
 }
 fs.writeFileSync(path.join(root,'docs/layout-check.json'),JSON.stringify({checks,failures},null,2));
 console.log(JSON.stringify({checks,failures}));
 if(failures.length)process.exitCode=1;
}finally{if(browser)await browser.close();srv.kill()}})().catch(e=>{console.error(e);process.exitCode=1});
