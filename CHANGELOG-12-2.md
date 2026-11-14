# CHANGELOG — Rebrand "Dấu ấn 1954 – Đánh và đấm" → "Đường lên đỉnh 12/2"

Nhật ký làm việc tự động qua đêm cho trò chơi lớp 12/2. Mọi quyết định tự chủ đều được ghi ở đây.

---

## 14/11/2026 (buổi 2) — Banner đội thắng to rõ · chủ đề chơi rồi vẫn chọn lại · chống lag bấm nút

Phản hồi trực tiếp khi chạy thử lớp:

1. **Máy chiếu hiện rõ đội vừa giành quyền**: khi có đội bấm chuông thắng, màn `/screen` hiện ngay băng rôn lớn màu của đội (tên đội chữ khổng lồ + nhãn "GIÀNH QUYỀN TRẢ LỜI" + dòng "MC đang bấm giúp…") nằm chung với bảng chọn chủ đề/bậc chọn mức — không còn dải chữ nhỏ dễ bỏ sót.
2. **Chủ đề đã chơi vẫn chọn lại được**: engine vốn không cấm (chỉ hết chọn khi hết câu), nhưng CSS cũ làm mờ tile "ĐÃ CHƠI" trông như bị khóa → đã bỏ làm mờ, giữ dải chữ nhỏ; nhãn đổi thành "Đã chơi · vẫn chọn lại được"; bảng MC ghi rõ luật. Thêm test `test_played_topic_can_be_reselected` chốt hành vi này.
3. **Chống lag (bấm nút êm hơn hẳn)**:
   - `/api/host/action` & `/api/team/action` trả kèm snapshot mới (local echo) — UI cập nhật sau **1** lượt mạng thay vì 3 (POST → SSE → GET `/api/state`).
   - SSE gởi đúng vai trò từng máy (host nhận cả đáp án) → bỏ bước fetch lại sau 250ms của bảng MC.
   - Client bỏ qua snapshot trùng `version` và gộp vẽ theo `requestAnimationFrame` — không vẽ lại DOM thừa.
   - Rớt mạng có polling dự phòng 2s/lần đến khi SSE nối lại.
   - Lưu ý vật lý: máy chủ Render đang ở region xa (mặc định); tạo lại service ở **Singapore** sẽ giảm ~200ms mỗi lần bấm.

Máy chiếu giờ chỉ hiển thị (không bấm được chọn chủ đề/mức trên màn lớn — chọn trên điện thoại MC). `?v=20261114-5`.

---

## 14/11/2026 — Đổi luồng chơi theo yêu cầu chủ dự án: giành quyền TRƯỚC, chọn chủ đề SAU

Chủ dự án yêu cầu đảo trình tự mỗi lượt. Luồng mới (engine + 3 client + tests):

1. MC bấm **MỞ CHUÔNG** trên `/host` (pha WAIT → BUZZ).
2. Các đội giành nhau bấm trên điện thoại (màn điện thoại giữ nguyên 1 nút chuông).
3. Đội bấm nhanh nhất (server `BEGIN IMMEDIATE` commit đầu tiên) giành quyền — pha **BOARD**: MC bấm **chọn chủ đề giúp** đội đó.
4. Tiếp theo **chọn mức** (pha LEVEL) → câu chiếu ngay (pha QUESTION), **đồng hồ mức chạy liền** cho đội trả lời.

- Engine: pha mới `LOBBY → WAIT → BUZZ → BOARD → LEVEL → QUESTION → REVEAL → PODIUM`; bỏ ARMED/PICKED và hành vi "hàng chờ phản ứng"/"đóng băng đồng hồ"/"khóa đội sai với câu". Bỏ action `board`, `clear_press`. `rearm` = mở lại chuông sau khi sai (lượt bấm mới, đội mới giành quyền chọn chủ đề/mức mới). `skip` trả câu về bộ, đội giữ quyền chọn. `next` chỉ từ REVEAL → WAIT. `tick` hết giờ ở QUESTION → REVEAL (timeout).
- Giao diện: màn chiếu thêm màn "Sẵn sàng…" (WAIT) và "CHUÔNG ĐÃ MỞ!" (BUZZ); BOARD/LEVEL hiện băng rôn đội giành quyền; host panel tách panel MỞ CHUÔNG / ĐÓNG CHUÔNG, gộp chấm Đúng/Sai vào panel câu đang chiếu; điện thoại đổi thông điệp theo pha nhưng vẫn 1 nút.
- Bảo mật giữ nguyên: đáp án chỉ REVEAL/host thấy; SSE công khai không lộ đáp án (BOARD không kèm câu hỏi).
- Tests viết lại theo luồng mới: 33 pytest pass + smoke server thật pass + validator câu hỏi pass.
- Kèm theo: sửa nút "Đặt lại trận" (trước đây luôn bị chặn "Thiếu xác nhận" do frontend gửi thiếu `confirm:'RESET'`) → bấm 1 lần reset tất; cache-busting `?v=` cho JS/CSS; khôi phục phím `K`/nút toàn màn hình.

---

## 0. Kết quả khảo sát repo (viết trước khi thay đổi bất cứ gì)

### Kiến trúc hiện có (branch `main`, commit cuối `2cc8909`)

| Thành phần | Hiện trạng |
|---|---|
| Backend | FastAPI + uvicorn (1 worker), `app/main.py` (routes) + `app/engine.py` (state machine) |
| Dữ liệu | SQLite WAL trong `DATA_DIR` (Render: `/tmp/dau-an-1954`, filesystem tạm), bảng `state/teams/attempts/sessions/decks/commands` |
| Realtime | SSE `/api/events`, queue 1 snapshot/subscriber + heartbeat 10s; broadcast khi `version` tăng; vòng `timer()` 0.1s xử lý hết giờ |
| Auth | Cookie HttpOnly `quiz_session` (12h); host qua `HOST_PIN`; nhóm qua QR claim `/api/claim?team&code` hoặc `nhomN`+mật khẩu suy ra từ `APP_SECRET`; CSRF bằng so sánh Origin/Host; rate-limit login theo IP đầu X-Forwarded-For |
| Frontend | SPA 1 file `static/index.html` + `static/app.js` (~27KB, render bằng template string) + `static/style.css` (~16KB); route client `/` landing, `/screen` máy chiếu, `/host` MC, `/play` điện thoại |
| Luật cũ | 5 nhóm (ids 1,2,3,5,6 — thiếu nhóm 4), buzz → chọn mức → 15s → MC chốt A/B/C/D; điểm 1/2/3/4; bộ bài chống lặp per level; vé ưu tiên tie-break; điện thoại chỉ buzz |
| Câu hỏi | `questions/bank.json` 64 câu Lịch sử Đảng, format `{id, level, points, prompt, options{A-D}, correct, explanation, source, script}`; kèm `bank.csv`, `QUESTION_BANK.md` |
| Tài nguyên cũ | `hero-1954.*`, `quoc-ca-viet-nam.mp3`, `Body/Title.ttf`, `paper.svg`, `star.svg`, badge `team-*.svg/png`, slide `slides/`, `MO_DAU_TIEN.html`, ảnh preview PNG |
| Kiểm thử | pytest: `tests/test_engine.py` (buzzer đồng thời bằng ThreadPoolExecutor, deadline, điểm…), `tests/test_api.py` (TestClient: claim, phân quyền, 422/4xx) |
| CI | GitHub Actions chạy `pytest -q` mỗi push/PR |
| Deploy | `render.yaml`: web service Python free, Singapore, `startCommand` uvicorn, `/healthz`, `APP_SECRET generateValue`, `HOST_PIN sync:false`, `autoDeployTrigger: off` |
| Tài liệu cũ | `AGENTS.md`, `00_GUI_CHO_CODING_AGENT.md`, `docs/*` — đều mô tả trò chơi 1954 |

### Điều gì được TÁI DỤNG (theo yêu cầu "không viết lại từ đầu")

- Toàn bộ stack FastAPI + SQLite + SSE; mô hình session cookie + QR claim; cơ chế "yêu cầu hợp lệ đầu tiên tại server thắng" (đã có transaction `BEGIN IMMEDIATE` + audit).
- Transaction serializer, broadcast theo version, vòng tick 0.1s, snapshot công khai ẩn đáp án tới khi reveal, rate-limit, CSP, cầu trúc 3 client (/screen, /host, /play).
- Khung test pytest + TestClient; pattern bộ bài chống lặp.

### Điều gì được THAY ĐỔI

- 5 nhóm → **4 đội** (ids 1–4, tên "Đội 1…4", màu theo bảng màu mới, MC sửa được tên/màu).
- Luật chơi mới: **MC chọn chủ đề → chọn mức → câu chiếu → "Mở chuông" → đội bấm nhanh nhất → MC chấm Đúng/Sai** (sai có thể trừ điểm theo cài đặt + mở lại chuông cho đội còn lại, đội sai bị khóa với câu đó) → hiện đáp án + giải thích → câu tiếp. Bỏ "chọn mức bởi đội thắng", bỏ vé ưu tiên, bỏ nhạc quốc ca trên điện thoại.
- Mức độ mới: Khởi động 10đ/15s · Vượt chướng ngại 20đ/20s · Tăng tốc 30đ/30s · Về đích 40đ/40s — điểm + giờ cấu hình trong **một file `data/config.json`**.
- Ngân hàng câu hỏi mới `data/questions.json` (5 chủ đề × 4 mức × ≥8 câu, trường `{id, topic, level, type, question, options, answer, explanation}`), nội dung 1954 chuyển sang `data/legacy/`.
- Giao diện mới theo hướng "sticker" nhiều màu; theme động theo chủ đề; điện thoại chỉ còn 1 nút chuông khổng lồ với 5 trạng thái.
- Bổ sung: `/health` (bên cạnh `/healthz`), Export/Import state (Render disk tạm), undo chấm điểm, sửa tên/màu đội, cài đặt runtime, QR công khai trên màn chiếu lobby (`/api/qr/{team}.svg` — URL QR vốn là "vé vào lớp" hiển thị công khai, mật khẩu nhóm không bao giờ nằm trong đó).

### Quyết định tự chủ (theo mục 12 của task)

1. **Username đội đổi thành `doi1`…`doi4`** (đăng nhập dự phòng khi mất QR; password vẫn sinh từ `APP_SECRET`, không hard-code).
2. **Đáp án chỉ trả về cho MC** (`role=host`) ngay từ khi câu mở — máy chiếu/điện thoại chỉ nhận khi REVEAL. SSE luôn bắn snapshot công khai; host tự fetch `/api/state` để lấy khóa đáp án → không rò rỉ qua kênh broadcast chung.
3. **Đồng hồ**: mặc định chạy khi MC "Mở chuông"; khi có đội bấm thì đóng băng phần còn lại để lớp bình tĩnh nghe trả lời; hết giờ → tự hiện đáp án (không ai được điểm). MC được pause/resume và đặt lại đồng hồ.
4. **autoDeployTrigger**: giữ `off` trong khi phát triển, chuyển thành `commit` ở merge cuối để Render tự deploy bản mới sau khi merge — kèm cảnh báo trong host guide. (Không thể xác minh deploy thực tế vì không có quyền Render API; ghi rõ ở phần cuối.)
5. Tên service Render `dau-an-1954` **giữ nguyên** theo yêu cầu (URL `https://dau-an-1954.onrender.com/` không đổi).

---

## 1. Chi tiết các bước thực hiện

| Bước | Nội dung | Commit |
|---|---|---|
| 1 | Khảo sát repo, ghi mục 0 | `Khảo sát repo…` |
| 2 | Font tự host (Bricolage Grotesque 700/800, Be Vietnam Pro 400/700/800, JetBrains Mono 400/700, Lora italic 500/600 — subset latin+vietnamese, tổng 416KB, `font-display:swap`) | — |
| 3 | Design system mới `static/style.css` (sticker: viền 3px #14213D, bóng lệch không blur, bo 16–36px, xoay nhẹ; 5 theme `data-topic`; animation `cubic-bezier(.16,1,.3,1)`, reveal từng chữ, pop số; tôn trọng `prefers-reduced-motion`) + `static/app.js` mới (3 client, icon Lucide inline, haptic buzz) + favicon + manifest | `Nội dung mới…` |
| 4 | `data/config.json` (4 đội, 4 mức 10/20/30/40 điểm và 15/20/30/40s, 5 chủ đề, cài đặt mặc định) — MỘT file cấu hình duy nhất | (cùng commit trên) |
| 5 | **Ngân hàng 200 câu** `data/questions.json`: 5 chủ đề × 4 mức × 10 câu (122 mcq, 40 truefalse, 38 short); đã tự review 2 lượt + cân bằng phân bố đáp án bằng xáo seed theo id; nội dung 1954 chuyển `data/legacy/` | (cùng commit trên) |
| 6 | `scripts/validate-questions.py` — chạy PASS (bản in ở báo cáo cuối) | — |
| 7 | Engine mới + API mới (flow chủ đề→mức→chuông→chấm; first-press-wins giữ nguyên cơ chế SQLite `BEGIN IMMEDIATE` của bản cũ; `/health`; `/api/join` + `/api/qr/{n}.svg` công khai cho máy chiếu; export/import; rate-limit buzz 6 lần/5s; unlock early-press setting) | `Backend mới…` |
| 8 | 32 test pytest pass (bấm đồng thời 4 đội → đúng 1 winner, khóa đội sai + rearm, trừ điểm/sàn 0, undo, stale round, không lộ đáp án, restart giữ state, export/import roundtrip, deck hết câu…) | (cùng commit) |
| 9 | Preview `preview/index.html` tự chứa build từ chính style.css + app.js bằng `tools/build_preview.py` (17 view switcher: 11 view máy chiếu gồm câu hỏi × 5 theme, 5 view điện thoại, 1 view MC) — mở tại `/preview` | commit này |
| 10 | Chạy thật trên uvicorn local + headless Chrome: mô phỏng trọn ván (4 điện thoại claim → buzz đồng thời → sai/khóa/mở lại/đúng +30) và chụp 20 ảnh mọi state 1280×720 + 390×844 → `docs/screens/`; sửa 3 lỗi nhìn thấy: tile Ngữ văn thiếu biến màu chữ, header đè giao diện điện thoại, text giờ trong bậc thang bị cắt | commit này |
| 11 | `tests/smoke_real_server.py`: vòng đời trên server uvicorn thật (SSE bắt PICKED ẩn đáp án / REVEAL có đáp án, bấm đồng thời 4 điện thoại, export/import) — PASS | commit này |
| 12 | Tài liệu mới: README, `docs/HUONG_DAN_MC.md` (1 trang), `docs/DEPLOY_RENDER.md`, `docs/ASSET_CREDITS.md`, `docs/TECH_SPEC.md`, `AGENTS.md` (luật mới); bỏ playwright devDependency, package.json còn `build:preview`; `render.yaml` chuyển `autoDeployTrigger: commit` (service name + URL giữ nguyên) | commit này |
| 13 | Grep kiểm tra chuỗi cũ trong UI/app/scripts: **sạch** (các match còn lại là service Render `dau-an-1954` bắt buộc giữ, tên cũ nhắc 1 lần trong README, và danh sách FORBIDDEN của validator) | commit này |

### Quyết định tự chủ bổ sung (ngoài mục 0)

6. **Late press = thứ tự phản ứng**: bấm sau đội thắng không báo lỗi mà được ghi vào `buzz_queue` để MC/máy chiếu hiển thị "ai phản hồi tiếp theo" — vẫn chỉ đội đầu tiên được chấm.
7. **Chấm sai KHÔNG tự hiện đáp án** (khác với đúng): giữ màn kết quả chuông để MC có thể mở lại chuông; hiện đáp án là hành động riêng. Lý do: nếu hiện đáp án rồi mới mở lại chuông thì không công bằng.
8. **`skip` trả câu về đầu bộ bài** (hỏi lại được, không tiêu hao) — quyết định dễ hiểu cho MC.
9. **Xóa playwright khỏi devDependencies** (repo chỉ dùng pytest + smoke thật); ảnh chụp làm bằng headless Chrome qua agent-browser, lưu `docs/screens/`.
10. **Đáp án short/tự luận**: máy chiếu hiển thị "ĐỘI TRẢ LỜI MIỆNG — MC CHẤM ĐÚNG/SAI"; đáp án chỉ MC thấy khi câu mở, mọi người thấy khi REVEAL.
11. **Podium đồng điểm**: đội bằng điểm cùng hạng (#1 cho tất cả khi 0 điểm) — hiển thị trung thực, không bịa tie-break ảo.

---

## 2. BÁO CÁO CUỐI (Final report)

### Đã thay đổi gì

- **Thương hiệu**: toàn bộ UI/meta/manifest/favicon/README → "Đường lên đỉnh 12/2" + tagline "Lớp 12/2 – Bứt tốc về đích"; chuỗi cũ khỏi mọi trang công khai; nội dung cũ lưu `data/legacy/`.
- **Luật chơi mới**: 4 đội quét QR cầm chuông; MC chọn chủ đề (5) → mức (4 mức 10/20/30/40 điểm, đồng hồ 15/20/30/40s, cấu hình 1 file `data/config.json`) → câu chiếu → Mở chuông → đội nhanh nhất (server-time) → chấm Đúng/Sai → (sai: trừ điểm tùy chọn + mở lại chuông cho đội còn lại, khóa đội sai) → hiện đáp án + giải thích → câu tiếp; bục vinh danh cuối game.
- **Điện thoại**: chỉ 1 nút chuông khổng lồ với 5 trạng thái (Chờ/BẤM!/Được trả lời/Chậm tay/Bị khóa) + haptic + chống double-tap + tự khôi phục đội qua localStorage.
- **Máy chiếu**: sảnh QR 4 đội, bảng chủ đề (5 theme động: trống đồng/benzen/terminal/giấy dó/cân xong), bậc thang 4 mức lên "Đỉnh 12/2", câu hỏi lớn A/B/C/D, kết quả chuông tràn màu đội, đáp án + giải thích, bảng điểm dải dưới luôn hiện + mở rộng, bục vinh danh.
- **MC**: điều khiển theo đúng thứ tự nghị sự + panel chấm + hàng chờ chuông + sửa điểm/hoàn tác + cài đặt luật runtime + sửa tên/màu đội + thu hồi QR + xem trước máy chiếu + Xuất/Nhập state.
- **Hạ tầng**: `/health` (+`/healthz`), export/import state, rate-limit, auto-deploy Render từ `main`.

### Cách chạy

```bash
pip install -r requirements.txt
export HOST_PIN='ma-mc'
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log
```

### URL (bản deploy)

- Trang chủ: https://dau-an-1954.onrender.com/ · Máy chiếu: `/screen` · MC: `/host` · Điện thoại: quét QR (hoặc `/play`) · Preview: `/preview` · Health: `/health`
- Repo: https://github.com/huyhandsome6996/dau-an-1954-danh-va-dam (nhánh làm việc `duong-len-dinh-12-2` đã merge `main`).

### Số câu hỏi theo chủ đề × mức (validator output thật)

```
Tổng số câu: 200
chủ đề        L1:  L2:  L3:  L4:  
hoahoc        10  10  10  10  
kinhphap      10  10  10  10  
nguvan        10  10  10  10  
tinhoc        10  10  10  10  
vietnam       10  10  10  10  
Thể loại: {'mcq': 122, 'truefalse': 40, 'short': 38}
VALIDATION PASSED ✓
```

Phân bố đáp án mcq: A 28 · B 28 · C 30 · D 36 (đã cân bằng).

### Kiểm thử đã chạy

- `pytest -q` → **32 passed** (engine + API, gồm bấm đồng thời 4 luồng).
- `python3 tests/smoke_real_server.py` → PASS (server uvicorn thật + SSE).
- `python3 scripts/validate-questions.py` → PASS (bảng trên).
- Headless Chrome: 20+ ảnh mọi state ở 1280×720 và 390×844 trong `docs/screens/`; chạy thử trọn ván qua HTTP (winner + hàng chờ + điểm đúng).

### Việc chủ dự án làm 10 phút trước giờ học

1. Mở `https://dau-an-1954.onrender.com/` để đánh thức service (chậm 30–60s lần đầu).
2. Mở `/screen` (máy chiếu, bật toàn màn hình) và `/host` (nhập HOST_PIN).
3. Cho 4 đội quét QR; thử 1 câu; bấm "Đặt lại trận"; (khuyến nghị) bấm "Xuất state" lấy file dự phòng.
4. Chi tiết sự cố: `docs/HUONG_DAN_MC.md`.

### Known issues / cần chủ dự án quyết định

1. **Chưa tự xác minh deploy trên Render** (không có quyền API Render). Merge `main` sẽ tự deploy (`autoDeployTrigger: commit`); nếu lỗi, xem log — nguyên nhân hay gặp nhất là thiếu `HOST_PIN`.
2. Render Free ngủ ~15 phút; SSE không giữ service thức. Giải pháp vận hành (mở sớm + export/import) đã ghi trong host guide; không dùng cron ping ngoài theo tinh thần Free tier.
3. Điểm đồng hạng hiển thị cùng thứ hạng (ví dụ 4 đội 0 điểm = cả 4 #1) — trung thực hơn tie-break ảo; muốn tie-break thật thì chủ dự án chọn quy tắc (số câu đúng → thời gian) và báo lại để bổ sung.
4. Câu **short** chấm bằng nghe miệng đối chiếu đáp án MC; không có kiểm tra máy (đúng tinh thần "MC toàn quyền").
5. Theme Ngữ văn dùng font Lora italic cho câu hỏi — nếu Wi-Fi chặn static font, trang vẫn đẹp nhờ fallback Be Vietnam Pro.
6. Nếu lớp muốn thêm chủ đề: thêm dòng `data/config.json` + câu hỏi mới + theme CSS; hướng dẫn trong README.

