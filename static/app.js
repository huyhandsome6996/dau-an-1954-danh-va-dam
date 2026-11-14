'use strict';
/* ĐƯỜNG LÊN ĐỈNH 12/2 — frontend 3 client: /screen (máy chiếu), /host (MC), /play (điện thoại).
   Render thuần template-string; state duy nhất đến từ server qua SSE + fetch. */
const app=document.querySelector('#app'),path=location.pathname;
const isPreview=path.startsWith('/preview');
let who={role:'viewer',team:null},state=null,invites=[],joinLinks=[],connected=false,pending=false,offset=0,ROUTE_OVERRIDE=null;
const prevScores={};
/* ---------- tiện ích ---------- */
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const cur=()=>ROUTE_OVERRIDE||path;
function toast(s){const el=document.querySelector('#toast');if(!el)return;el.textContent=s;el.classList.add('show');clearTimeout(el._t);el._t=setTimeout(()=>el.classList.remove('show'),3500)}
async function api(url,body){const r=await fetch(url,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:AbortSignal.timeout(6000)});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||j.detail||'Kết nối chưa thành công.');return j}
/* ---------- bộ icon kiểu Lucide (stroke 2, đầu nét tròn) ---------- */
const ICONS={
  flag:'<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" x2="4" y1="22" y2="15"/>',
  flask:'<path d="M10 2v7.5a2 2 0 0 1-.26.99L4.32 19.9A2 2 0 0 0 6 23h12a2 2 0 0 0 1.68-3.1L14.26 10.5a2 2 0 0 1-.26-1V2"/><path d="M8.5 2h7"/><path d="M7 16h10"/>',
  cpu:'<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M15 2v2M15 20v2M2 15h2M2 9h2M20 15h2M20 9h2M9 2v2M9 20v2"/>',
  book:'<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
  scale:'<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
  bell:'<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
  timer:'<line x1="10" x2="14" y1="2" y2="2"/><line x1="12" x2="15" y1="14" y2="11"/><circle cx="12" cy="14" r="8"/>',
  trophy:'<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
  users:'<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  wifi:'<path d="M5 13a10 10 0 0 1 14 0"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M2 8.82a15 15 0 0 1 20 0"/><line x1="12" x2="12.01" y1="20" y2="20"/>',
  check:'<path d="M20 6 9 17l-5-5"/>',
  x:'<path d="M18 6 6 18M6 6l12 12"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  minus:'<path d="M5 12h14"/>',
  undo:'<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  rotate:'<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  download:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
  upload:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
  play:'<polygon points="6 3 20 12 6 21 6 3"/>',
  pause:'<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  zap:'<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
  mountain:'<path d="m8 3 4 8 5-5 5 15H2L8 3z"/>',
  sparkles:'<path d="m12 3-1.9 5.8a2 2 0 0 1-1.29 1.29L3 12l5.8 1.9a2 2 0 0 1 1.29 1.29L12 21l1.9-5.8a2 2 0 0 1 1.29-1.29L21 12l-5.8-1.9a2 2 0 0 1-1.29-1.29Z"/>',
  qr:'<rect width="5" height="5" x="3" y="3" rx="1"/><rect width="5" height="5" x="16" y="3" rx="1"/><rect width="5" height="5" x="3" y="16" rx="1"/><path d="M21 16h-3v3h3zM14 14h3v3h-3zM14 20h3M20 14v3M21 21h-4"/>',
  crown:'<path d="M11.56 3.27a.5.5 0 0 1 .88 0l2.95 5.6a1 1 0 0 0 1.52.3l4.27-3.67a.5.5 0 0 1 .8.52l-2.83 10.25a1 1 0 0 1-.96.73H5.81a1 1 0 0 1-.96-.73L2.02 6.02a.5.5 0 0 1 .8-.52l4.27 3.67a1 1 0 0 0 1.52-.3z"/>',
  chevron:'<path d="m9 18 6-6-6-6"/>',
  eye:'<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
  sliders:'<line x1="4" x2="4" y1="21" y2="14"/><line x1="4" x2="4" y1="10" y2="3"/><line x1="12" x2="12" y1="21" y2="12"/><line x1="12" x2="12" y1="8" y2="3"/><line x1="20" x2="20" y1="21" y2="16"/><line x1="20" x2="20" y1="12" y2="3"/><line x1="2" x2="6" y1="14" y2="14"/><line x1="10" x2="14" y1="8" y2="8"/><line x1="18" x2="22" y1="16" y2="16"/>',
  lock:'<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  expand:'<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" x2="14" y1="3" y2="10"/><line x1="3" x2="10" y1="21" y2="14"/>',
  feather:'<path d="M12.67 19a2 2 0 0 0 1.42-.59l4.32-4.32A9.66 9.66 0 0 0 21.5 7.24a2 2 0 0 0-.57-1.42L18.18 2.65a2 2 0 0 0-1.42-.57 9.66 9.66 0 0 0-6.85 3.09L5.6 9.5a2 2 0 0 0-.59 1.42V15a2 2 0 0 0 2 2z"/><path d="M17 7 3 21"/><path d="M6 12h7"/>',
  coins:'<circle cx="8" cy="8" r="6"/><path d="M18.09 10.37A6 6 0 1 1 10.34 18"/><path d="M7 6h1v4"/><path d="m16.71 13.88.7.71-2.82 2.82"/>'
};
function ico(n,cls){return `<svg class="ico ${cls||''}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]||''}</svg>`}
/* Tiêu đề hiện dần theo từng chữ */
function words(text,cls){const parts=String(text).split(' ');return parts.map((w,i)=>`<span class="reveal-word" style="animation-delay:${i*70}ms">${esc(w)}</span>`).join(' ')}
const TOPIC_ICON={'vietnam':'flag','hoahoc':'flask','tinhoc':'cpu','nguvan':'feather','kinhphap':'scale'};
function topicIcon(t){return TOPIC_ICON[t?.id||t]||'sparkles'}
function topicObj(id){return (state?.topics||[]).find(t=>t.id===id)||null}
/* Màu chữ dễ đọc trên nền màu đội/chủ đề (luminance sRGB tuyến tính) */
function inkFor(hex){const m=/^#([0-9a-fA-F]{6})$/.exec(String(hex||'').trim());if(!m)return '#14213D';const v=parseInt(m[1],16);const f=c=>{c/=255;return c<=.03928?c/12.92:Math.pow((c+.055)/1.055,2.4)};const L=.2126*f((v>>16)&255)+.7152*f((v>>8)&255)+.0722*f(v&255);return L>=.2?'#14213D':'#FFFFFF'}
/* Nhãn thương hiệu cho header các màn chơi (máy chiếu) */
const brandPill=()=>`<span class="brand-pill"><span class="lg">${ico('mountain')}</span>ĐƯỜNG LÊN ĐỈNH <b>12/2</b></span>`
/* Stage 1920×1080 scale vừa khung .proj (chỉ /screen) */
function fitStage(){const pr=document.querySelector('.proj');if(!pr)return;const st=pr.querySelector('.stage');if(!st)return;const r=pr.getBoundingClientRect();const s=Math.min(r.width/1920,r.height/1080);st.style.setProperty('--s',s)}
addEventListener('resize',fitStage);
/* Chữ tự co vừa thẻ (câu hỏi dài / lựa chọn dài) — không cắt chữ */
function fitQText(){document.querySelectorAll('.q-text').forEach(el=>{el.classList.remove('q-fit1','q-fit2');let n=0;while(el.scrollHeight>el.clientHeight+2&&n<2){n++;el.classList.add(n===1?'q-fit1':'q-fit2')}});document.querySelectorAll('.opt').forEach(el=>{el.classList.remove('o-fit1','o-fit2');let n=0;while(el.scrollHeight>el.clientHeight+2&&n<2){n++;el.classList.add(n===1?'o-fit1':'o-fit2')}})}

/* ---------- phép lệnh MC (xếp hàng để không gửi chồng) ---------- */
let actQ=Promise.resolve();
function act(url,body,onDone){const job=async()=>{pending=true;if(cur()==='/play')scheduleRender();try{const r=await api(url,{...body,round:state?.round??undefined});if(r&&r.phase)applyState(r);else await resync();if(onDone)onDone(true)}catch(e){toast(e.message);if(onDone)onDone(false)}finally{pending=false;scheduleRender()}};actQ=actQ.then(job,job);return actQ}
async function resync(){try{applyState(await api('/api/state'))}catch(e){}}
/* Chống lag: response của chính nút vừa bấm mang theo state mới → hiển thị ngay
   (1 lượt mạng thay vì 3). Snapshot SSE trùng version thì bỏ qua; nhiều cập nhật
   trong cùng một khung hình chỉ vẽ 1 lần qua requestAnimationFrame. */
let renderedVersion=-1;
function applyState(next){if(!next||!next.phase)return;offset=next.server_now-Date.now();if(next.version===renderedVersion)return;renderedVersion=next.version;state=next;scheduleRender()}
let rafQ=false;
function scheduleRender(){if(rafQ)return;rafQ=true;requestAnimationFrame(()=>{rafQ=false;render()})}

/* ============================================================
   MÁY CHIẾU /screen
   ============================================================ */
function scoreStrip(){if(!state.teams.length)return '';const winId=['QUESTION','REVEAL','BOARD','LEVEL'].includes(state.phase)?state.winner:null;return `<div class="score-strip" role="status" aria-label="Bảng điểm">${state.teams.map((t,i)=>`<div class="strip-card ${i===0&&t.score>0?'lead':''} ${winId===t.id?'win':winId!=null?'dim':''}" style="--tc:${t.color};--tink:${inkFor(t.color)}" data-strip="${t.id}"><span class="tag">${t.id}</span><span class="nm">${esc(t.name)}</span>${i===0&&t.score>0?`<span class="crown">${ico('crown')}</span>`:''}<strong class="pt">${t.score}</strong></div>`).join('')}<button class="expand" data-expand="1" aria-label="Xem bảng điểm đầy đủ">${ico('expand')}</button></div>`}
function bigboard(){return `<div class="bigboard" data-close-bb="1"><div class="panel"><h3 style="margin-bottom:10px">${ico('trophy')} Bảng xếp hạng</h3><div class="rank-list">${state.teams.map(t=>rankRow(t)).join('')}</div><p class="muted" style="font-size:13px;margin:8px 0 0">Chạm vào bất kỳ đâu để đóng.</p></div></div>`}
function rankRow(t){const max=Math.max(1,...state.teams.map(x=>x.score));return `<div class="rank-row" style="--tc:${t.color}"><span class="pos">#${t.rank}</span><span class="nm">${esc(t.name)}</span><div class="bar-wrap"><div class="bar" style="width:${Math.round(t.score/max*100)}%"></div></div><span class="pt">${t.score}</span></div>`}
function qHead(){const q=state.question,lv=(state.levels||[]).find(l=>l.level===q?.level),tp=topicObj(q?.topic);const rem=pctRemaining();const w=state.teams.find(t=>t.id===state.winner)||{};
 return `<div class="q-head"><div class="left">${brandPill()}<span class="topic-badge">${ico(topicIcon(tp))} ${esc(tp?.name||'')}</span><span class="level-badge"><span class="n">${q?.level||''}</span> ${esc(lv?.name||'')} · <b>${lv?.points??''}đ</b></span></div><div class="right">${timerHtml(rem)}<span class="chip owner-chip" style="--tc:${w.color||'#FFD23F'};--tink:${inkFor(w.color||'#FFD23F')}">${ico('bell')} ${esc(w.name||'Đội')} ${state.phase==='QUESTION'?'ĐANG TRẢ LỜI':'ĐÃ TRẢ LỜI'}</span></div></div>`}
function timerHtml(rem){if(rem==null)return '';const total=((state.levels||[]).find(l=>l.level===state.level)?.timer||15)*1000;const pct=Math.max(0,Math.min(1,rem/total));return `<div class="timer ${rem<=5000&&!state.paused?'urgent':''} ${state.paused?'paused':''}" style="--pct:${pct}" data-timer-rem="${rem}"><b data-timer-num>${Math.ceil(rem/1000)}</b></div>`}
function pctRemaining(){if(!state.deadline&&!state.frozen_ms)return null;if(state.paused||state.frozen_ms)return state.frozen_ms??state.remaining_ms??0;return Math.max(0,state.deadline-(Date.now()+offset))}
function optionsGrid(q,mark){if(!q.options)return `<p class="short-hint">${ico('users')} ĐỘI TRẢ LỜI MIỆNG — MC CHẤM ĐÚNG / SAI</p>`;const showKey=state.phase==='REVEAL';return `<div class="opts">${Object.entries(q.options).map(([k,v])=>{let cls='';if(showKey){if(q.answer===k)cls='good';else cls='dim'}return `<div class="opt ${cls}"><span class="letter">${k}</span><span>${esc(v)}</span>${cls==='good'?`<span class="ck">${ico('check')}</span>`:''}</div>`}).join('')}</div>`}
function qCardHtml(q,tp){return `<div class="qcard rise"><span class="qno">${state.round||''}</span>${tp?.id==='kinhphap'?`<span class="doc-tab">CÂU ${state.round||''} · ${esc((tp?.name||'').toUpperCase())}</span>`:''}<p class="q-text">${esc(q.question)}${tp?.id==='tinhoc'?'<span class="cursor"></span>':''}</p></div>`}
function questionView(){const q=state.question;const tp=topicObj(q.topic);return `<div class="qa-scr">${qHead()}<div class="qa-main">${qCardHtml(q,tp)}${optionsGrid(q)}</div></div>`}
function winnerBanner(sub){const w=state.teams.find(t=>t.id===state.winner)||{};return `<div class="flood" style="--win-color:${w.color}"></div><div class="winner-strip" role="status" aria-live="polite" style="--tc:${w.color||'#FFD23F'};--tink:${inkFor(w.color)}"><span class="ws-ico">${ico('trophy')}</span><span class="ws-name">${esc(w.name||'…')}</span><span class="ws-tag">${ico('bell')} GIÀNH QUYỀN TRẢ LỜI!</span>${sub?`<span class="ws-sub">${sub}</span>`:''}</div>`}
function waitView(){return `<div class="center-scr"><p class="eyebrow" style="justify-content:center">LƯỢT ${(state.round||0)+1}</p><h1 class="disp">${words('Sẵn sàng…')}</h1><p class="big-sub">MC sắp mở chuông — đội bấm nhanh nhất sẽ giành quyền chọn chủ đề!</p><span class="big-bell">${ico('bell')}</span></div>`}
function buzzOpenView(){return `<div class="center-scr"><p class="eyebrow" style="justify-content:center">LƯỢT ${(state.round||0)+1}</p><h1 class="disp">${words('CHUÔNG ĐÃ MỞ!')}</h1><span class="go">BẤM NGAY TRÊN ĐIỆN THOẠI!</span><span class="big-bell buzzing">${ico('bell')}</span><p class="big-sub">Đội bấm nhanh nhất giành quyền chọn chủ đề</p></div>`}
function revealView(){const q=state.question;const v=state.verdict;const tp=topicObj(q.topic);const w=state.teams.find(t=>t.id===state.winner)||{};
 const head=v==='correct'?`${words('CHÍNH XÁC!')} +${state.awarded??''}đ`:v==='wrong'?`${words('CHƯA ĐÚNG')}`:`${words('HẾT GIỜ')}`;
 const ansText=q.options?q.options[q.answer]:q.answer;
 const badge=v==='correct'?`+${state.awarded??lvPoints(q.level)}`:(q.options?esc(String(q.answer)):'');
 return `<div class="qa-scr">${qHead()}<div class="qa-main"><p class="eyebrow" style="justify-content:center">${head}</p>${qCardHtml(q,tp)}${q.options?optionsGrid(q):`<div class="reveal-key"><span class="k">✎</span><span>${esc(ansText)}</span></div>`}${q.explanation?`<div class="expl">${badge?`<span class="plus">${badge}</span>`:''}<span>${esc(q.explanation)}${w.name?` <b>→ ${esc(w.name)}</b>`:''}</span></div>`:''}</div></div>`}
function stairsView(){const tp=topicObj(state.topic);const rem=state.remaining?.[state.topic]||{};const SC=['#FFD23F','#FF8A3D','#FF5D8F','#C4B5FD'];return `<div class="topic-board lv-scr"><div class="lv-head"><span class="topic-badge" style="background:${tp?.color||'#FFD23F'};color:${tp?.ink||'#14213D'}">${ico(topicIcon(tp))} ${esc(tp?.name||'')}</span><span class="chip">CHỌN MỨC ĐỘ</span></div><h1 class="disp lv-title">Leo lên <em>đỉnh 12/2</em></h1><div class="lvwrap"><svg class="mount" viewBox="0 0 1000 400" preserveAspectRatio="none" aria-hidden="true"><path d="M0 400 L180 120 L300 250 L520 40 L720 230 L860 130 L1000 400Z" fill="#0E7490"/></svg><div class="stairs">${(state.levels||[]).map((l,j)=>{const n=rem[l.level]??0;return `<div class="stair" style="--sc:${SC[j]||'#A3E635'}"><span class="n">${l.level}</span><h3>${esc(l.name)}</h3><span class="pts">+${l.points} điểm</span><span class="sec">${ico('timer')} ${l.timer}s</span><span class="remain">${n?`${n} câu còn lại`:'Hết câu'}</span>${j===3?`<span class="flag">${ico('flag')}</span>`:''}</div>`}).join('')}</div></div></div>`}
function topicBoard(){return `<div class="topic-board"><div class="lobby-head"><h1 class="disp">Chọn <em>chủ đề</em> nào?</h1><p>Đội vừa giành quyền được chọn chủ đề. <b>Chủ đề đã chơi vẫn chọn lại được</b> khi còn câu hỏi!</p></div><div class="topic-grid">${(state.topics||[]).map(t=>`<div class="topic-tile ${t.played?'played':''} ${t.remaining_total?'':'exhausted'}" style="--tt:${t.color};--tt-ink:${t.ink||'#fff'}"><span class="big-ic">${ico(topicIcon(t))}</span><span class="t-ico">${ico(topicIcon(t))}</span><h3>${esc(t.name)}</h3><small>${t.remaining_total} câu còn lại</small><span class="remain">${!t.remaining_total?'HẾT CÂU':t.played?'CHỌN LẠI ĐƯỢC':'CHƯA CHƠI'}</span></div>`).join('')}</div></div>`}
function lobby(){const host=location.host;return `<div class="lobby"><div class="ttl"><div class="ttl-main"><h1 class="disp">ĐƯỜNG LÊN ĐỈNH <em class="chip122">12/2</em></h1><p class="tag2">Lớp 12/2 – Bứt tốc về đích</p></div><div class="tip">${ico('wifi')}<span>Quét mã QR của đội mình bằng điện thoại</span></div></div><div class="team-grid">${(state.teams||[]).map(t=>{const inv=joinLinks.find(i=>i.id===t.id);return `<article class="team-card" style="--tc:${t.color};--tink:${inkFor(t.color)}"><div class="t-head"><span>${esc(t.name)}</span></div><div class="qr">${inv?`<img src="/api/qr/${t.id}.svg" alt="QR vào đội ${esc(t.name)}">`:`<span class="muted" style="font-size:11px;padding:8px">Đang nạp mã QR…</span>`}</div><span class="url">${esc(host)}/play</span><span class="joined ${t.connected?'':'off'}"><i class="dot"></i>${t.connected?'Đã có người cầm chuông':'Đang chờ…'}</span></article>`}).join('')}</div></div>`}
function podiumView(){const ord=[1,0,2,3];return `<div class="pod-scr"><h1 class="disp">Bảng <em>xếp hạng</em></h1><p class="pod-sub">Bục vinh danh chung cuộc — chúc lớp 12/2 bứt tốc về đích!</p><div class="pod">${ord.map(idx=>{const t=state.teams[idx];if(!t)return '';const r=idx;return `<div class="pc"><span class="cr">${r===0?ico('crown'):''}</span><div class="who"><b>${esc(t.name)}</b></div><div class="blk" style="background:${t.color};--blk-ink:${inkFor(t.color)}"><span class="sc">${t.score}</span><span class="rk">HẠNG ${r+1}</span></div></div>`}).join('')}</div></div>`}
function screenView(){let body='';switch(state.phase){
 case 'LOBBY':body=lobby();break;
 case 'WAIT':body=waitView();break;
 case 'BUZZ':body=buzzOpenView();break;
 case 'BOARD':case 'PICKED':body=`<div class="pick-view">${winnerBanner('MC đang bấm giúp đội này chọn chủ đề…')}${topicBoard()}</div>`;break;
 case 'LEVEL':body=`<div class="pick-view">${winnerBanner('MC đang bấm giúp đội này chọn mức độ…')}${stairsView()}</div>`;break;
 case 'QUESTION':body=questionView();break;
 case 'REVEAL':body=revealView();break;
 case 'PODIUM':body=podiumView();break;
 default:body=`<div class="center-scr"><h1 class="disp">Đang chuẩn bị…</h1></div>`}
 const big=window.__bb?'<div class="bigboard" data-close-bb="1"><div class="panel"><h3 style="margin-bottom:10px">'+ico('trophy')+' Bảng xếp hạng</h3><div class="rank-list">'+state.teams.map(t=>rankRow(t)).join('')+'</div><p class="muted" style="font-size:13px;margin:8px 0 0">Chạm để đóng.</p></div></div>':'';
 return `<div class="proj"><div class="stage" data-topic="${({vietnam:'vn',hoahoc:'hoa',tinhoc:'tin',nguvan:'van',kinhphap:'kt'})[state.question?.topic||state.topic]||'neutral'}"><div class="scr">${body}</div>${scoreStrip()}</div></div>${big}`}

/* ============================================================
   ĐIỆN THOẠI /play — CHỈ 1 NÚT CHUÔNG
   ============================================================ */
function phoneState(){const mine=state.winner===who.team;
 // Presentation only: never fabricate a winner or alter button eligibility.
 if((state.locked||[]).some(id=>Number(id)===Number(who.team)))return{cls:'locked',main:'TẠM KHÓA',sub:'CHỜ LƯỢT SAU',msg:'Đội bạn tạm bị khóa ở lượt này.'};
 if(state.phase==='BUZZ')return{cls:'armed',main:'BẤM!',sub:'NHANH TAY',msg:'Bấm thật nhanh để giành quyền!'};
 if(mine&&(state.phase==='BOARD'||state.phase==='LEVEL'))return{cls:'winner',main:'THẮNG RỒI!',sub:'CHỜ MC CHỌN',msg:'Đội bạn giành quyền trả lời!'};
 if(mine&&state.phase==='QUESTION')return{cls:'winner',main:'TRẢ LỜI!',sub:'ĐỒNG HỒ CHẠY',msg:'Đội bạn đang có quyền trả lời!'};
 if(mine&&state.phase==='REVEAL')return{cls:'winner',main:'XONG RỒI!',sub:'ĐỢI LƯỢT MỚI',msg:'Đội bạn vừa hoàn thành lượt trả lời.'};
 if(state.winner&&['BOARD','LEVEL','QUESTION','REVEAL'].includes(state.phase))return{cls:'late',main:'CHỜ LƯỢT',sub:'ĐỘI KHÁC THẮNG',msg:'Đội khác nhanh hơn — sẵn sàng lượt kế tiếp!'};
 return{cls:'waiting',main:'CHỜ MC',sub:'CHƯA MỞ CHUÔNG',msg:'Chờ MC mở chuông để bắt đầu.'}
}
function phoneView(){if(who.role!=='team')return loginBox(false);const me=state.teams.find(t=>t.id===who.team)||{name:'Đội?',color:'#FFD23F',score:0};const st=phoneState();
 return `<div class="phone-root ${st.cls}" style="--tc:${me.color};--tink:${inkFor(me.color)}">
  <div class="phone-head"><span class="tn"><span class="sw"></span>${esc(me.name)}</span><span class="conn ${connected?'':'off'}"><span class="dot"></span>${connected?'ĐÃ KẾT NỐI':'ĐANG KẾT NỐI…'}</span></div>
  <div class="buzzer-zone"><button class="buzzer ${st.cls} ${pending?'pressed':''}" ${st.cls==='armed'&&connected&&!pending?'data-buzz="1"':''} aria-label="Nút bấm chuông của ${esc(me.name)}">
   <svg class="bell-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS.bell}</svg>
   <span class="main">${st.main}</span><span class="sub">${st.sub}</span></button>
  <p class="buzzer-msg">${st.msg}</p></div>
  <div class="phone-foot">ĐƯỜNG LÊN ĐỈNH 12/2 · ${me.score} ĐIỂM</div></div>`}
function loginBox(host){return `<div class="login-box card"><p class="eyebrow">${host?'Trạm điều khiển':'Điện thoại của đội'}</p><h2>${host?'MC ơi, đăng nhập nhé!':'Vào vị trí đội chơi'}</h2><p class="muted">${host?'Nhập mã MC đã cấu hình trên máy chủ.':'Ưu tiên: quét QR của đội. Mất QR thì MC cung cấp tài khoản dự phòng.'}</p><form id="login"><input type="hidden" name="role" value="${host?'host':'team'}">${host?'':'<label for="username">Tài khoản đội</label><input id="username" name="username" placeholder="doi1" autocomplete="username" required>'}<label for="password">${host?'Mã MC':'Mật khẩu'}</label><input id="password" name="password" type="password" autocomplete="current-password" required><button class="btn" type="submit">${host?'Mở bảng điều khiển':'Vào đội của mình'} ${ico('chevron')}</button></form></div>`}

/* ============================================================
   MC /host
   ============================================================ */
function revealCtl(){const q=state.question;if(state.phase!=='REVEAL'||!q)return '';const v=state.verdict;
 const key=`<div class="key-view"><span class="k-ans">${ico('eye')} ĐÁP ÁN: ${q.options?`${q.answer} — ${esc(q.options[q.answer])}`:esc(q.answer)}</span><span class="k-ex">${esc(q.explanation||'')}</span></div>`;
 return `<div class="panel"><h3><span class="sn">3</span>Đã chốt ${v==='correct'?`· +${state.awarded??''}đ`:''}</h3>${key}<div class="ctl-row"><button class="btn big good" data-host="next">${ico('play')} CHỐT — SANG LƯỢT MỚI</button><button class="btn purple" data-host="finish">${ico('trophy')} Kết thúc — bục vinh danh</button></div><p class="muted" style="font-size:12.5px;margin:0">Sang lượt mới xong, bấm MỞ CHUÔNG để các đội giành quyền tiếp.</p></div>`}
function lvPoints(level){return (state.levels||[]).find(l=>l.level===level)?.points??0}
function questionCtl(){const q=state.question;if(state.phase!=='QUESTION'||!q)return '';
 const key=`<div class="key-view"><span class="k-ans">${ico('eye')} ĐÁP ÁN (chỉ MC thấy): ${q.options?`${q.answer} — ${esc(q.options[q.answer])}`:esc(q.answer)}</span><span class="k-ex">${esc(q.explanation||'')}</span></div>`;
 const w=state.teams.find(t=>t.id===state.winner)||{};
 return `<div class="panel"><h3><span class="sn">4</span>Câu đang chiếu <span class="tag">CÂU ${state.round} · ${esc(w.name||'')} TRẢ LỜI</span></h3><p style="font-weight:700;font-size:16px;margin:0">${esc(q.question)}</p>${key}<div class="judge-row"><button class="btn good" data-judge="correct">${ico('check')} ĐÚNG +${lvPoints(q.level)}đ</button><button class="btn no" data-judge="wrong">${ico('x')} SAI ${state.settings?.deduct_on_wrong?`−${state.settings.deduct_points}đ`:''}</button></div><div class="ctl-row"><button class="btn ghost" data-host="${state.paused?'resume':'pause'}">${state.paused?ico('play')+' Tiếp tục giờ':ico('pause')+' Tạm dừng giờ'}</button><button class="btn ghost" data-host="reset_timer">${ico('timer')} Đặt lại đồng hồ</button><button class="btn ghost" data-host="skip">${ico('rotate')} Bỏ câu này</button><button class="btn ghost" data-host="reveal">${ico('eye')} Hiện đáp án</button>${state.wrong_shown&&state.settings?.rearm_after_wrong!==false?`<button class="btn ghost" data-host="rearm">${ico('bell')} Mở lại chuông (lượt bấm mới)</button>`:''}</div><p class="muted" style="font-size:12.5px;margin:0">Nghe ${esc(w.name||'đội')} trả lời miệng rồi bấm Đúng/Sai. Sai: mở lại chuông (đội khác giành quyền, chọn chủ đề mới) hoặc hiện đáp án.</p></div>`}
function levelCtl(){if(state.phase!=='LEVEL')return '';const rem=state.remaining?.[state.topic]||{};const w=state.teams.find(t=>t.id===state.winner)||{};return `<div class="panel"><h3><span class="sn">3</span>Chọn mức độ <span class="tag">${esc(topicObj(state.topic)?.name||'')} · ${esc(w.name||'')} CHỌN</span></h3><div class="ctl-row">${(state.levels||[]).map(l=>`<button class="btn ghost" data-level="${l.level}" ${(rem[l.level]??0)?'':'disabled'}>${esc(l.name)} · +${l.points}đ · ${l.timer}s ${(rem[l.level]??0)?`(${rem[l.level]})`:'(hết)'}</button>`).join('')}</div><p class="muted" style="font-size:12.5px;margin:0">Chọn mức xong câu hỏi chiếu ngay và đồng hồ chạy — đội phải trả lời trong thời gian đó.</p></div>`}
function boardCtl(){if(state.phase!=='BOARD')return '';const w=state.teams.find(t=>t.id===state.winner)||{};return `<div class="panel"><h3><span class="sn">2</span>Chọn chủ đề <span class="tag">${esc(w.name||'')} CHỌN</span></h3><div class="ctl-row">${(state.topics||[]).map(t=>`<button class="btn ghost" data-topic="${t.id}" ${t.remaining_total?'':'disabled'}>${ico(topicIcon(t))} ${esc(t.name)} · còn ${t.remaining_total}${t.played?' · chọn lại được':''}</button>`).join('')}</div><p class="muted" style="font-size:12.5px;margin:0">Bạn bấm giúp đội này. Chủ đề ĐÃ CHƠI vẫn chọn lại được bình thường — chỉ hết chọn khi hết câu (còn 0).</p></div>`}
function scoreCtl(){return `<div class="panel"><h3><span class="sn">5</span>Điểm số <span class="tag">SỬA TAY</span></h3><div class="score-admin">${state.teams.map(t=>`<div class="sa-card" style="--tc:${t.color}"><div class="sa-head"><span class="sw"></span><b>${esc(t.name)}</b><strong>${t.score}</strong></div><div class="adj"><button class="minus" data-adj="${t.id}" data-d="-10">−10</button><button class="minus" data-adj="${t.id}" data-d="-5">−5</button><button class="plus" data-adj="${t.id}" data-d="5">+5</button><button class="plus" data-adj="${t.id}" data-d="10">+10</button></div><div class="setrow"><input data-fk="score-${t.id}" inputmode="numeric" placeholder="Tổng mới" value="${scoreDraft[t.id]??''}" aria-label="Tổng điểm ${esc(t.name)}"><button class="btn ghost" data-set="${t.id}">Lưu</button></div></div>`).join('')}</div><div class="ctl-row"><button class="btn ghost" data-host="undo" ${state.last_score?'':'disabled'}>${ico('undo')} Hoàn tác: ${state.last_score?esc(state.last_score.label||'thao tác gần nhất'):''}</button></div></div>`}
const scoreDraft={},scoreBase={};
function teamsCtl(){return `<div class="panel"><h3><span class="sn">7</span>Các đội <span class="tag">SỬA TÊN / MÀU</span></h3>${state.teams.map(t=>{const inv=invites.find(i=>i.id===t.id);return `<div class="sa-card" style="--tc:${t.color}"><div class="sa-head"><span class="sw"></span><b>Đội ${t.id}</b><span class="chip">${t.connected?'đã vào':'chưa vào'}</span></div><div class="setrow"><input data-fk="name-${t.id}" value="${esc(t.name)}" maxlength="24" aria-label="Tên đội ${t.id}" placeholder="Tên đội"><input type="color" value="${t.color}" data-color="${t.id}" aria-label="Màu đội ${t.id}" style="width:44px;height:38px;border:2px solid var(--ink);border-radius:10px;background:#fff;padding:2px"><button class="btn ghost" data-rename="${t.id}">Lưu</button></div><div class="ctl-row"><button class="btn ghost" data-release="${t.id}">${ico('rotate')} Thu hồi & cấp lại QR</button></div><small class="muted mono">${inv?`doi${t.id} · mật khẩu: ${esc(inv.password)}`:''}</small></div>`}).join('')}</div>`}
function settingsCtl(){const s=state.settings||{};return `<div class="panel"><h3><span class="sn">6</span>Cài đặt luật <span class="tag">LƯU NGAY</span></h3>
 <label class="setting-row"><b>Trừ điểm khi trả lời sai</b><span class="switch ${s.deduct_on_wrong?'on':''}"><input type="checkbox" data-setting="deduct_on_wrong" ${s.deduct_on_wrong?'checked':''}></span></label>
 <label class="setting-row"><b>Số điểm trừ khi sai</b><input class="num-in" data-numsetting="deduct_points" value="${s.deduct_points??10}"></label>
 <label class="setting-row"><b>Nút "mở lại chuông" sau khi sai</b><span class="switch ${s.rearm_after_wrong!==false?'on':''}"><input type="checkbox" data-setting="rearm_after_wrong" ${s.rearm_after_wrong!==false?'checked':''}></span></label>
 <label class="setting-row"><b>Khóa 1 giây với đội bấm sớm</b><span class="switch ${s.early_press_lock_ms>0?'on':''}"><input type="checkbox" data-setting="early_press_lock_ms" ${s.early_press_lock_ms>0?'checked':''}></span></label>
 <p class="muted" style="font-size:12px;margin:0">Cài đặt lưu trên máy chủ, giữ nguyên khi tải lại trang.</p></div>`}
function adminCtl(){const p=state.phase;
 if(p==='LOBBY')return `<div class="panel"><h3><span class="sn">1</span>Chuông & lượt chơi<em class="tag">BƯỚC ĐẦU</em></h3><p class="muted" style="margin:0;font-size:13px">Chờ các đội quét QR xong thì mở trận. Mỗi lượt: MC mở chuông → đội bấm nhanh nhất giành quyền chọn chủ đề (bạn bấm giúp) → chọn mức → câu hiện ra, đồng hồ chạy.</p><div class="ctl-row"><button class="btn big good" data-host="start">${ico('play')} MỞ TRẬN</button></div></div>`;
 if(p==='WAIT')return `<div class="panel"><h3><span class="sn">1</span>Chuông & lượt chơi<em class="tag">CHỜ LỆNH</em></h3><p class="muted" style="margin:0;font-size:13px">Lượt ${(state.round||0)+1}. Bấm MỞ CHUÔNG để các đội giành nhau bấm trên điện thoại — đội bấm nhanh nhất được chọn chủ đề.</p><div class="ctl-row"><button class="btn big good" data-host="arm">${ico('bell')} MỞ CHUÔNG</button></div></div>`;
 if(p==='BUZZ')return `<div class="panel"><h3><span class="sn">1</span>Chuông & lượt chơi<em class="tag">GIÀNH QUYỀN</em></h3><p class="muted" style="margin:0;font-size:13px">Các đội đang giành nhau bấm. Server ghi nhận đội bấm đầu tiên — ngay khi có đội thắng, bảng chọn chủ đề mở ra ở đây.</p><div class="ctl-row"><button class="btn big no" data-host="disarm">${ico('lock')} ĐÓNG CHUÔNG</button></div></div>`;
 return boardCtl()+levelCtl()+questionCtl()+revealCtl()}
function adminView(){if(who.role!=='host')return loginBox(true);
 const mini=window.PV_MODE?'<div class="stage-mini" style="display:grid;place-items:center;background:#F2F4FA"><span class="muted mono" style="font-size:11px">PREVIEW — mở /preview để xem máy chiếu</span></div>':`<div class="stage-mini"><span class="cap">MÁY CHIẾU ĐANG CHIẾU</span><iframe src="/screen" title="Xem trước máy chiếu"></iframe></div>`;
 const conn=state.teams.filter(t=>t.connected).length;const leader=state.teams[0];
 const phaseLabel={LOBBY:'Sảnh chờ — chờ mở trận',WAIT:'Chờ mở chuông',BUZZ:'Chuông đang mở',BOARD:'Đội thắng chọn chủ đề',LEVEL:'Đang chọn mức độ',QUESTION:'Câu hỏi đang chiếu',REVEAL:'Đã hiện đáp án',PODIUM:'Bục vinh danh'}[state.phase]||state.phase;
 return `<div class="admin-wrap"><div class="admin-head"><h1>${ico('sliders')} Bảng điều khiển MC</h1><div class="admin-status"><span class="dot"></span>Máy chiếu: <b>${esc(phaseLabel)}</b> · <b>${conn}/4</b> đội đã kết nối${leader?` · Dẫn đầu: <b>${esc(leader.name)} ${leader.score}đ</b>`:''}</div></div>
 <div class="admin-grid"><div style="display:flex;flex-direction:column;gap:18px">${adminCtl()}${scoreCtl()}${settingsCtl()}<div class="panel"><h3>${ico('sliders')} Khác<em class="tag">DỰ PHÒNG & NGUY HIỂM</em></h3><div class="ctl-row"><button class="btn ghost" data-host="undo" ${state.last_score?'':'disabled'}>${ico('undo')} Hoàn tác</button><button class="btn ghost" data-export="1">${ico('download')} Xuất state</button><label class="btn ghost" style="cursor:pointer">${ico('upload')} Nhập state<input type="file" accept=".json" data-import="1" style="display:none"></label><button class="btn ghost" data-host="finish">${ico('trophy')} Chiếu bục vinh danh</button><button class="btn danger" data-host="reset">${ico('rotate')} Đặt lại toàn bộ game</button></div><p class="muted" style="font-size:12.5px;margin:0">Đặt lại trận: điểm về 0, về sảnh QR — dùng khi muốn chơi lại từ đầu.</p></div></div><div style="display:flex;flex-direction:column;gap:18px">${teamsCtl()}</div></div>
 <div class="panel"><h3>${ico('eye')} Xem trước máy chiếu</h3>${mini}</div></div>`}

/* ---------- landing ---------- */
function landingView(){return `<div class="proj landing"><main style="justify-content:center;display:grid;align-content:center;gap:22px;max-width:1100px;margin:0 auto;width:100%">
 <p class="eyebrow" style="justify-content:center">Trò chơi lớp học · Lớp 12/2</p>
 <h1 style="font-size:clamp(38px,7vw,88px);text-align:center">${words('ĐƯỜNG LÊN ĐỈNH 12/2')}</h1>
 <p style="text-align:center;font-size:clamp(15px,1.8vw,22px);font-weight:600;max-width:60ch;margin:0 auto">Bốn đội · Năm chủ đề · Bốn mức độ. Quét QR cầm chuông, bấm nhanh giành quyền, trả lời đúng lấy điểm — bứt tốc về đích!</p>
 <div style="display:flex;gap:14px;justify-content:center;flex-wrap:wrap"><span class="chip">4 ĐỘI</span><span class="chip">5 CHỦ ĐỀ</span><span class="chip">MỨC 10→40 ĐIỂM</span></div>
 <div style="display:flex;gap:14px;justify-content:center;flex-wrap:wrap"><a class="btn big" href="/screen">${ico('eye')} Màn hình lớp</a><a class="btn purple" href="/host">${ico('sliders')} Bảng MC</a><a class="btn ghost" href="/play">${ico('users')} Đội chơi</a></div>
 <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;max-width:900px;margin:0 auto;width:100%">
  <div class="card" style="transform:rotate(-1deg)"><h3 style="font-size:17px">${ico('qr')} Quét QR</h3><p style="margin:6px 0 0;font-size:14px">Máy chiếu hiện 4 mã QR — mỗi đội quét mã của đội mình.</p></div>
  <div class="card" style="transform:rotate(.8deg);background:var(--yellow)"><h3 style="font-size:17px">${ico('bell')} Bấm chuông</h3><p style="margin:6px 0 0;font-size:14px">MC mở chuông — đội bấm nhanh nhất giành quyền chọn chủ đề, chọn mức, trả lời lấy điểm.</p></div>
  <div class="card" style="transform:rotate(-.6deg)"><h3 style="font-size:17px">${ico('trophy')} Ghi điểm</h3><p style="margin:6px 0 0;font-size:14px">Khởi động 10đ → Vượt chướng ngại 20đ → Tăng tốc 30đ → Về đích 40đ.</p></div>
 </div></main></div>`}

/* ============================================================
   Render chính
   ============================================================ */
/* Cache only presentation nodes; SSE, API, score and buzzer logic are untouched. */
let lastProjectorKey=null,lastProjectorStrip='';
function render(){if(!state)return;
 const themed=state.phase==='QUESTION'||state.phase==='REVEAL';
 const t=window.PV_TOPIC??(themed?(state.question?.topic||state.topic||''):'');
 document.body.dataset.topic=t||'';
 document.body.dataset.phase=state.phase||'';
 document.body.classList.toggle('pv-nohead',cur()==='/play'||(window.PV_MODE&&cur()==='phone'));
 document.body.classList.toggle('route-screen',cur()==='/screen'||cur()==='screen');
 renderDeco(themed?t:'');
 const r=cur();
 // If question/topic/phase are unchanged, preserve their DOM and entrance
 // animations. Score changes update the bottom strip; timer is updated in place.
 if(r==='/screen'&&!window.PV_MODE&&app.querySelector('.proj')){
  const stable=JSON.stringify([
   state.phase,state.topic,state.winner,state.question?.id,state.verdict,state.awarded,
   state.topics?.map(t=>[t.id,t.played,t.remaining_total]),
   state.remaining,
   state.teams?.map(t=>[t.id,t.name,t.color,t.connected])
  ]);
  if(stable===lastProjectorKey&&!window.__bb&&!app.querySelector('.bigboard')){
   const newStrip=scoreStrip();
   if(newStrip!==lastProjectorStrip){
    const old=app.querySelector('.score-strip');
    if(old){const holder=document.createElement('template');holder.innerHTML=newStrip;old.replaceWith(holder.content.firstElementChild)}
    lastProjectorStrip=newStrip;
   }
   updateTimers();flashScores();
   return;
  }
  lastProjectorKey=stable;
 }else if(r==='/screen'){
  lastProjectorKey=null;
 }else{
  lastProjectorKey=null;
 }
 let html;
 if(r==='/host')html=adminView();
 else if(r==='/play'||(window.PV_MODE&&r==='phone'))html=phoneView();
 else if(r==='/screen'||window.PV_MODE&&r==='screen')html=screenView();
 else html=landingView();
 // Preserve the MC's embedded projector iframe during SSE updates.
 const existingHost=r==='/host'&&who.role==='host'?app.querySelector('.admin-wrap'):null;
 if(existingHost){
  const tpl=document.createElement('template');tpl.innerHTML=html;
  const fresh=tpl.content.querySelector('.admin-wrap');
  for(const selector of ['.admin-head','.admin-grid']){
   const oldNode=existingHost.querySelector(':scope > '+selector),newNode=fresh?.querySelector(':scope > '+selector);
   if(oldNode&&newNode&&oldNode.innerHTML!==newNode.innerHTML)oldNode.innerHTML=newNode.innerHTML;
  }
 }else app.innerHTML=html;
 if(r==='/screen')lastProjectorStrip=scoreStrip();
 fitStage();fitQText();updateTimers();flashScores();
}
let drawnDecoTopic=null;
function renderDeco(topic){
 if(topic===drawnDecoTopic&&document.querySelector('.deco'))return;
 drawnDecoTopic=topic;
 document.querySelectorAll('.deco').forEach(el=>el.remove());
 const d=document.createElement('div');d.className='deco';
 const art={'vietnam':`<svg class="motif" style="left:-40px;bottom:-30px;width:min(34vw,420px)" viewBox="0 0 200 160"><g fill="none" stroke="#FFD23F" stroke-width="3" opacity=".5"><path d="M30 130c0-40 30-70 70-70s70 30 70 70"/><path d="M50 130c0-28 22-50 50-50s50 22 50 50"/></g><g fill="#FFD23F" opacity=".55"><circle cx="100" cy="60" r="8"/><circle cx="70" cy="80" r="6"/><circle cx="130" cy="80" r="6"/><circle cx="100" cy="95" r="5"/></g></svg><svg class="motif" style="right:4vw;top:8vh;width:60px" viewBox="0 0 24 24" fill="#FFD23F" opacity=".8"><path d="M12 2l2.9 6.3 6.9.8-5.1 4.7 1.4 6.8L12 17.2 5.9 20.6l1.4-6.8L2.2 9.1l6.9-.8z"/></svg>`,
 'hoahoc':`<svg class="motif" style="right:-60px;top:-40px;width:min(30vw,360px)" viewBox="0 0 200 200"><g fill="none" stroke="#A3E635" stroke-width="3" opacity=".5"><path d="M100 20l55 32v64l-55 32-55-32V52z"/><circle cx="100" cy="84" r="18"/><circle cx="55" cy="52" r="10" stroke="#22D3EE"/><circle cx="150" cy="150" r="12" stroke="#7C3AED"/></g></svg>`,
 'tinhoc':`<svg class="motif" style="left:2vw;bottom:6vh;width:min(26vw,300px)" viewBox="0 0 220 120"><g fill="none" stroke="#4ADE80" stroke-width="2.5" opacity=".55"><path d="M10 100h50l20-20h40"/><circle cx="130" cy="80" r="4" fill="#4ADE80"/><path d="M130 80h40l15-15h20"/><path d="M10 40h35l18 18"/><circle cx="70" cy="60" r="4" fill="#22D3EE"/><path d="M70 60h55"/></g><text x="150" y="30" fill="#4ADE80" opacity=".7" font-family="monospace" font-size="16">&lt;/&gt;</text></svg>`,
 'nguvan':`<svg class="motif" style="right:3vw;bottom:8vh;width:min(24vw,280px)" viewBox="0 0 200 120"><path d="M20 90c40-60 120-70 160-30" fill="none" stroke="#E34234" stroke-width="6" stroke-linecap="round" opacity=".6"/><path d="M150 20c20 10 26 34 18 56-22-2-38-18-40-40 6-8 14-14 22-16z" fill="none" stroke="#14213D" stroke-width="3" opacity=".4"/></svg>`,
 'kinhphap':`<svg class="motif" style="left:3vw;top:10vh;width:min(22vw,260px)" viewBox="0 0 200 160"><g fill="none" stroke="#FFD23F" stroke-width="3" opacity=".5"><path d="M100 20v100M60 140h80M30 50h140M100 20l-55 30 18 42c8 8 30 8 38 0L100 50zM100 20l55 30-18 42c-8 8-30 8-38 0l1-42z"/><circle cx="100" cy="14" r="6"/></g></svg>`};
 d.innerHTML=art[topic]||'';
 document.body.appendChild(d);
}
function updateTimers(){document.querySelectorAll('[data-timer-rem]').forEach(el=>{const rem=pctRemaining();if(rem==null)return;el.style.setProperty('--pct',Math.max(0,Math.min(1,rem/(((state.levels||[]).find(l=>l.level===state.level)?.timer||15)*1000))));el.querySelector('[data-timer-num]').textContent=Math.ceil(rem/1000);el.classList.toggle('urgent',rem<=5000&&!state.paused)})}
function flashScores(){state.teams.forEach(t=>{if(prevScores[t.id]!==undefined&&prevScores[t.id]!==t.score){const el=document.querySelector(`[data-strip="${t.id}"]`);if(el){el.classList.remove('strip-flash');void el.offsetWidth;el.classList.add('strip-flash')}}prevScores[t.id]=t.score})}

/* ---------- sự kiện ---------- */
app.addEventListener('submit',async e=>{if(e.target.id!=='login')return;e.preventDefault();try{await api('/api/login',Object.fromEntries(new FormData(e.target)));who=await api('/api/me');await resync();render()}catch(err){toast(err.message)}});
app.addEventListener('pointerdown',e=>{const b=e.target.closest('[data-buzz]');if(!b||pending||state?.phase!=='BUZZ')return;e.preventDefault();if(navigator.vibrate)try{navigator.vibrate(60)}catch(_){}act('/api/team/action',{action:'buzz'})});
app.addEventListener('keydown',e=>{if(!pending&&state?.phase==='BUZZ'&&(e.code==='Space'||e.code==='Enter')&&e.target.matches?.('[data-buzz]')){e.preventDefault();if(navigator.vibrate)try{navigator.vibrate(60)}catch(_){}act('/api/team/action',{action:'buzz'})}});
app.addEventListener('click',async e=>{
 if(e.target.closest('[data-close-bb]')){window.__bb=false;render();return}
 if(e.target.closest('[data-expand]')){window.__bb=true;render();return}
 const b=e.target.closest('button,label');if(!b)return;
 if(b.dataset.topic){act('/api/host/action',{action:'select_topic',topic:b.dataset.topic});return}
 if(b.dataset.level){act('/api/host/action',{action:'select_level',level:Number(b.dataset.level)});return}
 if(b.dataset.judge){act('/api/host/action',{action:'judge',verdict:b.dataset.judge},
   ()=>{if(b.dataset.judge==='correct'&&state?.question)flyPoints()});return}
 if(b.dataset.host){
   const a=b.dataset.host;
   if(a==='reset'){act('/api/host/action',{action:'reset',confirm:'RESET'},ok=>{if(ok)toast('Đã đặt lại trận — điểm về 0, sẵn sàng trận mới.')});return}
   act('/api/host/action',{action:a});return}
 if(b.dataset.adj){act('/api/host/action',{action:'adjust_score',team:Number(b.dataset.adj),delta:Number(b.dataset.d),request_id:rid()});return}
 if(b.dataset.set){const id=b.dataset.set,raw=String(scoreDraft[id]??'').trim(),n=Number(raw);if(raw===''||!Number.isInteger(n)||n<-999||n>9999){toast('Tổng điểm là số nguyên từ -999 đến 9999.');return}act('/api/host/action',{action:'set_score',team:Number(id),total:n,expected:scoreBase[id]??state.teams.find(x=>String(x.id)===String(id)).score},ok=>{if(ok){delete scoreDraft[id];delete scoreBase[id]}});return}
 if(b.dataset.rename){const id=b.dataset.rename;const input=document.querySelector(`[data-fk="name-${id}"]`);const color=document.querySelector(`[data-color="${id}"]`);const name=(input?.value||'').trim();if(!name){toast('Tên đội không được để trống.');return}act('/api/host/action',{action:'rename_team',team:Number(id),name,color:color?.value});return}
 if(b.dataset.release){if(confirm('Thu hồi mọi thiết bị của đội này và cấp lại mã QR?'))act('/api/host/action',{action:'release',team:Number(b.dataset.release)});return}
 if(b.dataset.export){const r=await fetch('/api/host/export');if(!r.ok){toast('Không xuất được state.');return}const blob=await r.blob();const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='dinh-12-2-state.json';a.click();URL.revokeObjectURL(a.href);toast('Đã tải state xuống máy.');return}
 if(b.dataset.setting!==undefined){act('/api/host/action',{action:'set_settings',settings:{[b.dataset.setting]:b.checked}});return}
});
app.addEventListener('input',e=>{const fk=e.target.dataset?.fk;if(!fk)return;if(fk.startsWith('score-'))scoreDraft[fk.slice(6)]=e.target.value;if(fk.startsWith('name-'))return});
app.addEventListener('focusin',e=>{const fk=e.target.dataset?.fk;if(fk&&fk.startsWith('score-')){const id=fk.slice(6);if(!(id in scoreBase)&&state){scoreBase[id]=state.teams.find(x=>String(x.id)===String(id)).score}}});
app.addEventListener('change',async e=>{const ns=e.target.closest?.('[data-numsetting]');if(ns){const n=Math.max(0,Math.min(999,Math.round(Number(ns.value)||0)));if(String(n)!==String(ns.value))ns.value=n;act('/api/host/action',{action:'set_settings',settings:{deduct_points:n}});return}
 const f=e.target.closest('[data-import]');if(!f||!f.files?.length)return;const text=await f.files[0].text();try{const payload=JSON.parse(text);await api('/api/host/import',payload);toast('Đã nhập state từ file.');await resync();render()}catch(err){toast('File state không hợp lệ: '+err.message)}});
function rid(){return (crypto.randomUUID?crypto.randomUUID():'r'+Date.now()+Math.random().toString(36).slice(2))}
function flyPoints(){const q=state.question;const strip=document.querySelector(`[data-strip="${state.winner}"]`);const rect=strip?.getBoundingClientRect();if(!rect)return;const el=document.createElement('div');el.className='fly-points';el.textContent='+'+(state.awarded??lvPoints(q.level));el.style.left=rect.left+rect.width/2+'px';el.style.top=rect.top+'px';document.body.appendChild(el);setTimeout(()=>el.remove(),1300)}

/* ---------- kết nối trực tiếp (SSE) ---------- */
let es=null,esTimer=null;
function connect(){if(window.PV_MODE)return;es=new EventSource('/api/events');
 es.onopen=async()=>{connected=true;setConn(true);clearTimeout(esTimer);await resync();render()};
 // SSE gởi đúng vai trò của máy này (host nhận cả đáp án) → áp dụng ngay, không fetch lại.
 es.onmessage=e=>{try{applyState(JSON.parse(e.data))}catch(_){}};
 // Rợt mạng: EventSource tự nối lại; poll nhẹ 2s/lần để UI không đứng im chờ reconnect.
 es.onerror=()=>{if(connected){connected=false;setConn(false);render()}clearTimeout(esTimer);esTimer=setTimeout(async()=>{if(connected)return;await resync();render()},2000)}}
function setConn(on){const el=document.querySelector('#connection');if(!el)return;el.classList.toggle('on',on);el.classList.toggle('off',!on);el.innerHTML=`<span class="dot"></span>${on?'ĐÃ KẾT NỐI':'ĐANG KẾT NỐI…'}`}
/* Đồng hồ đếm từng giây trên màn chiếu (engine vẫn là trọng tài hết giờ) */
setInterval(()=>{if(state&&state.phase==='QUESTION'&&!document.hidden)updateTimers()},1000);

/* ---------- toàn màn hình: nút #fullscreen + phím K ---------- */
function toggleFullscreen(){try{if(document.fullscreenElement){const p=document.exitFullscreen();if(p&&p.catch)p.catch(()=>toast('Không thoát được chế độ toàn màn hình.'))}else{const p=document.documentElement.requestFullscreen();if(p&&p.catch)p.catch(()=>toast('Trình duyệt từ chối toàn màn hình — dùng F11 nhé.'))}}catch(e){toast('Trình duyệt không hỗ trợ toàn màn hình — dùng F11 nhé.')}}
const fsBtn=document.querySelector('#fullscreen');if(fsBtn){fsBtn.onclick=toggleFullscreen;fsBtn.title='Bật/tắt toàn màn hình (phím tắt: K)'}
document.addEventListener('fullscreenchange',()=>{const b=document.querySelector('#fullscreen');if(b)b.textContent=document.fullscreenElement?'↗ Thoát toàn màn hình':'↗ Toàn màn hình'});
// Phím K bật/tắt fullscreen: bỏ qua khi đang gõ form, IME, giữ phím bổ trợ hoặc key repeat.
document.addEventListener('keydown',event=>{if(event.repeat||event.isComposing||event.ctrlKey||event.altKey||event.metaKey||event.shiftKey)return;if(event.key!=='k'&&event.key!=='K')return;const a=document.activeElement;if(a&&((a.matches&&a.matches('input,textarea,select'))||a.isContentEditable))return;toggleFullscreen()});

/* ---------- khởi động ---------- */
async function init(){
 try{
  try{joinLinks=await api('/api/join')}catch(_){joinLinks=[]}
  const params=new URLSearchParams(location.search);
  if(path==='/play'){
   let team=params.get('team'),code=params.get('code');
   if(!team||!code){try{const saved=JSON.parse(localStorage.getItem('dinh-12-2-claim')||'null');if(saved){team=saved.team;code=saved.code}}catch(_){}}
   if(team&&code){try{await api('/api/claim',{team:Number(team),code});localStorage.setItem('dinh-12-2-claim',JSON.stringify({team,code}))}catch(e){toast(e.message);localStorage.removeItem('dinh-12-2-claim')}history.replaceState(null,'','/play')}
  }
  who=await api('/api/me');state=await api('/api/state');offset=state.server_now-Date.now();renderedVersion=state.version;
  if(who.role==='host')try{invites=await api('/api/host/invitations')}catch(_){}
  render();connect();
 }catch(e){toast(e.message);state=state||{phase:'LOBBY',teams:[],topics:[],levels:[],remaining:{},settings:{}};render();setTimeout(init,2500)}
}
if(!window.PV_MODE)init();
else{connected=true;}
