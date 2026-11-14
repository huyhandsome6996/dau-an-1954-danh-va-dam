/* ===== PREVIEW SHIM — chỉ dùng cho preview/index.html (không có backend) =====
   Nạp SAU app.js. Tạo state giả và điều khiển bằng switcher bên trái. */
window.PV_MODE = true;
const PV_TOPICS = [
  {id:'vietnam', name:'Đất nước Việt Nam', color:'#D62828', ink:'#FFF6E3'},
  {id:'hoahoc', name:'Hóa học', color:'#0F766E', ink:'#F0FDFA'},
  {id:'tinhoc', name:'Tin học', color:'#14213D', ink:'#4ADE80'},
  {id:'nguvan', name:'Ngữ văn', color:'#F6EFE3', ink:'#B3402A'},
  {id:'kinhphap', name:'Kinh tế & Pháp luật', color:'#1E3A8A', ink:'#FFD23F'}
];
const PV_LEVELS = [
  {level:1, name:'Khởi động', points:10, timer:15},
  {level:2, name:'Vượt chướng ngại', points:20, timer:20},
  {level:3, name:'Tăng tốc', points:30, timer:30},
  {level:4, name:'Về đích', points:40, timer:40}
];
const PV_TEAMS = [
  {id:1, name:'Đội 1', color:'#FF5D8F', score:40, correct:3},
  {id:2, name:'Đội 2', color:'#2563EB', score:30, correct:2},
  {id:3, name:'Đội 3', color:'#52E3A4', score:20, correct:1},
  {id:4, name:'Đội 4', color:'#FF8A3D', score:10, correct:0}
];
const PV_Q = {
  vietnam:{id:'VN-L2-06', topic:'vietnam', level:2, type:'mcq',
    question:'Chiến thắng Ngọc Hồi – Đống Đa năm 1789 do vị vua nào chỉ huy?',
    options:{A:'Quang Trung (Nguyễn Huệ)', B:'Gia Long', C:'Minh Mạng', D:'Lý Thường Kiệt'},
    answer:'A', explanation:'Quang Trung đại phá quân Thanh đúng mùng 5 Tết Kỷ Dậu 1789 — thần tốc nhất sử Việt.'},
  hoahoc:{id:'HH-L3-01', topic:'hoahoc', level:3, type:'mcq',
    question:'H₂SO₄ đậm đặc có tính chất đặc trưng nào?',
    options:{A:'Giữ nước mạnh và có tính oxy hóa', B:'Bay hơi rất nhanh', C:'Chỉ có tính axit yếu', D:'Không tác dụng với kim loại'},
    answer:'A', explanation:'H₂SO₄ đậm đặc giữ nước mạnh (đường bị hóa đen) và là axit oxy hóa mạnh.'},
  tinhoc:{id:'TH-L3-04', topic:'tinhoc', level:3, type:'mcq',
    question:'s = 0; for i in range(1, 11): s += i. Giá trị s là bao nhiêu?',
    options:{A:'45', B:'55', C:'50', D:'110'},
    answer:'B', explanation:'Tổng 1 + 2 + … + 10 = 55.'},
  nguvan:{id:'VV-L2-03', topic:'nguvan', level:2, type:'mcq',
    question:'Ai là tác giả bài thơ "Tây Tiến"?',
    options:{A:'Quang Dũng', B:'Tố Hữu', C:'Chính Hữu', D:'Nguyễn Đình Thi'},
    answer:'A', explanation:'Quang Dũng viết "Tây Tiến" năm 1948 tại Phù Lưu Chanh.'},
  kinhphap:{id:'KP-L3-05', topic:'kinhphap', level:3, type:'mcq',
    question:'Khi lạm phát cao, vì sao Ngân hàng Nhà nước thường tăng lãi suất điều hành?',
    options:{A:'Khuyến khích tiết kiệm, hạn chế rót tiền ra thị trường', B:'Để người dân vay dễ hơn', C:'Để giá tăng nhanh hơn', D:'Không có mục đích gì'},
    answer:'A', explanation:'Lãi suất cao hút tiền vào tiết kiệm, giảm dòng tiền — hạ nhiệt lạm phát.'}
};
const PV_QR = 'data:image/svg+xml;utf8,' + encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 29 29"><rect width="29" height="29" fill="#fff"/>` +
  [[0,0],[20,0],[0,20]].map(([x,y])=>`<g fill="#14213D"><rect x="${x}" y="${y}" width="7" height="7"/><rect x="${x+1}" y="${y+1}" width="5" height="5" fill="#fff"/><rect x="${x+2}" y="${y+2}" width="3" height="3" fill="#14213D"/></g>`).join('') +
  `<g fill="#14213D"><rect x="9" y="2" width="2" height="2"/><rect x="13" y="3" width="2" height="2"/><rect x="10" y="6" width="3" height="2"/><rect x="16" y="8" width="2" height="3"/><rect x="3" y="9" width="2" height="2"/><rect x="7" y="12" width="3" height="2"/><rect x="12" y="10" width="2" height="2"/><rect x="17" y="13" width="3" height="3"/><rect x="2" y="14" width="2" height="3"/><rect x="6" y="16" width="2" height="2"/><rect x="10" y="15" width="3" height="2"/><rect x="14" y="17" width="2" height="2"/><rect x="9" y="20" width="2" height="3"/><rect x="13" y="21" width="3" height="2"/><rect x="18" y="19" width="2" height="2"/><rect x="20" y="22" width="3" height="2"/><rect x="2" y="24" width="2" height="2"/><rect x="6" y="25" width="3" height="2"/><rect x="11" y="24" width="2" height="2"/><rect x="15" y="25" width="2" height="3"/><rect x="19" y="26" width="2" height="2"/></g></svg>`);

function pvBase(phase, o = {}) {
  return Object.assign({
    phase, version: 1, round: 3, topic: null, level: 2,
    question: null, deadline: null, paused: false, remaining_ms: null, frozen_ms: null,
    winner: null, buzz_queue: [], locked: [], verdict: null, awarded: null, wrong_shown: false,
    last_score: null,
    settings: {deduct_on_wrong: false, deduct_points: 10, rearm_after_wrong: true, early_press_lock_ms: 0},
    teams: PV_TEAMS.map((t, i) => ({...t, rank: i + 1, connected: i < 3})),
    topics: PV_TOPICS.map(t => ({...t, played: t.id === 'hoahoc', remaining_total: t.id === 'hoahoc' ? 39 : 40})),
    levels: PV_LEVELS,
    remaining: {hoahoc: {1: 9, 2: 10, 3: 10, 4: 10, total: 39}},
    server_now: Date.now(), total_questions: 200
  }, o);
}

const PV_VIEWS = [
  {g:'MÀN CHIẾU', id:'lobby', label:'Sảnh chờ + QR', run(){ who={role:'viewer',team:null}; ROUTE_OVERRIDE='screen'; window.PV_TOPIC=null; state=pvBase('LOBBY'); }},
  {g:'MÀN CHIẾU', id:'board', label:'Bảng chủ đề', run(){ who={role:'viewer',team:null}; ROUTE_OVERRIDE='screen'; window.PV_TOPIC=null; state=pvBase('BOARD', {winner:2, buzz_queue:[2], remaining:{vietnam:{1:10,2:10,3:10,4:10,total:40}}}); }},
  {g:'MÀN CHIẾU', id:'level', label:'Chọn mức (bậc thang)', run(){ who={role:'viewer',team:null}; ROUTE_OVERRIDE='screen'; window.PV_TOPIC='vietnam'; state=pvBase('LEVEL', {topic:'vietnam', winner:2, buzz_queue:[2], remaining:{vietnam:{1:10,2:10,3:10,4:10,total:40}}}); }},
  {g:'MÀN CHIẾU · 5 THEME', id:'q-vietnam', label:'Câu hỏi — Việt Nam', run(){ pvQuestion('vietnam'); }},
  {g:'MÀN CHIẾU · 5 THEME', id:'q-hoahoc', label:'Câu hỏi — Hóa học', run(){ pvQuestion('hoahoc'); }},
  {g:'MÀN CHIẾU · 5 THEME', id:'q-tinhoc', label:'Câu hỏi — Tin học', run(){ pvQuestion('tinhoc'); }},
  {g:'MÀN CHIẾU · 5 THEME', id:'q-nguvan', label:'Câu hỏi — Ngữ văn', run(){ pvQuestion('nguvan'); }},
  {g:'MÀN CHIẾU · 5 THEME', id:'q-kinhphap', label:'Câu hỏi — Kinh tế & PL', run(){ pvQuestion('kinhphap'); }},
  {g:'MÀN CHIẾU', id:'buzz', label:'Kết quả chuông', run(){ who={role:'viewer',team:null}; ROUTE_OVERRIDE='screen'; window.PV_TOPIC='hoahoc'; state=pvBase('BOARD', {topic:'hoahoc', level:3, question:PV_Q.hoahoc, winner:2, buzz_queue:[2]}); }},
  {g:'MÀN CHIẾU', id:'reveal', label:'Đáp án + giải thích', run(){ who={role:'viewer',team:null}; ROUTE_OVERRIDE='screen'; window.PV_TOPIC='hoahoc'; state=pvBase('REVEAL', {topic:'hoahoc', level:3, question:PV_Q.hoahoc, winner:2, verdict:'correct', awarded:30, buzz_queue:[2]}); }},
  {g:'MÀN CHIẾU', id:'podium', label:'Bục vinh danh', run(){ who={role:'viewer',team:null}; ROUTE_OVERRIDE='screen'; window.PV_TOPIC=null; state=pvBase('PODIUM'); }},
  {g:'ĐIỆN THOẠI', id:'p-waiting', label:'Chờ MC mở chuông', run(){ pvPhone(1, pvBase('QUESTION', {topic:'hoahoc', question:PV_Q.hoahoc})); }},
  {g:'ĐIỆN THOẠI', id:'p-armed', label:'CHUÔNG MỞ — BẤM!', run(){ pvPhone(1, pvBase('BUZZ', {topic:'hoahoc', question:PV_Q.hoahoc, deadline:Date.now()+9000})); }},
  {g:'ĐIỆN THOẠI', id:'p-winner', label:'Đội mình được trả lời', run(){ pvPhone(1, pvBase('BOARD', {topic:'hoahoc', question:PV_Q.hoahoc, winner:1, buzz_queue:[1]})); }},
  {g:'ĐIỆN THOẠI', id:'p-late', label:'Đội khác nhanh hơn', run(){ pvPhone(3, pvBase('BOARD', {topic:'hoahoc', question:PV_Q.hoahoc, winner:2, buzz_queue:[2]})); }},
  {g:'ĐIỆN THOẠI', id:'p-locked', label:'Đội bị khóa (demo)', run(){ pvPhone(3, pvBase('QUESTION', {topic:'hoahoc', question:PV_Q.hoahoc, winner:1, locked:[3]})); }},
  {g:'MC', id:'admin', label:'Bảng điều khiển', run(){ who={role:'host', team:null}; ROUTE_OVERRIDE='/host'; window.PV_TOPIC='hoahoc'; state=pvBase('BOARD', {topic:'hoahoc', level:3, question:PV_Q.hoahoc, winner:2, buzz_queue:[2], last_score:null}); invites=[{id:1,name:'Đội 1',username:'doi1',password:'XK42-PQ7Z',connected:true,url:'#'},{id:2,name:'Đội 2',username:'doi2',password:'MN89-AB1C',connected:true,url:'#'},{id:3,name:'Đội 3',username:'doi3',password:'TT55-DE9F',connected:true,url:'#'},{id:4,name:'Đội 4',username:'doi4',password:'GH13-IK2L',connected:false,url:'#'}]; }}
];

function pvQuestion(topic) {
  who = {role:'viewer', team:null}; ROUTE_OVERRIDE = 'screen'; window.PV_TOPIC = topic;
  const q = PV_Q[topic];
  state = pvBase('QUESTION', {topic, level:q.level, question:q, winner:2, buzz_queue:[2], deadline:null});
}
function pvPhone(team, st) {
  who = {role:'team', team}; ROUTE_OVERRIDE = 'phone';
  window.PV_TOPIC = st.topic || null; state = st;
}

function pvMount() {
  document.body.classList.add('pv-preview');
  joinLinks = [{id:1,name:'Đội 1',url:'#'},{id:2,name:'Đội 2',url:'#'},{id:3,name:'Đội 3',url:'#'},{id:4,name:'Đội 4',url:'#'}];
  const bar = document.createElement('nav');
  bar.className = 'pv-bar';
  bar.innerHTML = `<div class="pv-title">ĐƯỜNG LÊN ĐỈNH 12/2<br><span style="color:#9fb0d0;font-size:10px">BẢN THIẾT KẾ TĨNH</span></div>
  <p class="pv-note">Bản này tự chứa, mở trực tiếp bằng trình duyệt cũng chạy. Trò chơi thật: /screen · /host · /play.</p>` +
  PV_VIEWS.map(v => `<button data-pv="${v.id}">${v.label}</button>`).join('');
  document.body.appendChild(bar);
  bar.addEventListener('click', e => {
    const b = e.target.closest('[data-pv]'); if (!b) return;
    const v = PV_VIEWS.find(x => x.id === b.dataset.pv);
    bar.querySelectorAll('button').forEach(x => x.classList.remove('active'));
    b.classList.add('active');
    document.querySelectorAll('.pv-phone-stage').forEach(x => x.remove());
    const isPhone = v.id.startsWith('p-');
    document.body.classList.toggle('pv-phone', isPhone);
    v.run(); connected = true; setConn(true); render();
    if (isPhone) {
      const stage = document.createElement('div');
      stage.className = 'pv-phone-stage';
      stage.innerHTML = '<div class="pv-phone-frame" id="pv-frame"></div>';
      document.body.appendChild(stage);
      document.getElementById('pv-frame').appendChild(app);
    }
    document.querySelectorAll('.qr img').forEach(im => im.src = PV_QR);
  });
  bar.querySelector('[data-pv="lobby"]').click();
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', pvMount);
else pvMount();
