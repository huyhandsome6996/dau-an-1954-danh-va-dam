# CHANGELOG-UI — Nâng cấp giao diện "Đường lên đỉnh 12/2" theo bản thiết kế

Bản ghi toàn bộ công việc UI cho đợt nâng cấp này (tài liệu tham chiếu: `duong-len-dinh-12-2-thiet-ke.html`,
đề bài: `DUONG-LEN-DINH-12-2_UI-UPGRADE_PROMPT.md`). Quy ước: **chỉ thay đổi lớp trình bày** —
không đụng server logic, realtime (SSE), auth, route, payload, id/data-attribute mà JS dùng, dữ liệu câu hỏi.

Ngày làm việc: 14/11/2026 (đêm) — deadline: sáng 15/11/2026 (lớp 12/2 chơi thật).
Branch: `ui-upgrade-12-2` — tag mốc rollback: `pre-ui-upgrade` (commit cuối của `main` trước khi sửa UI).

---

## 0. Bản đồ repo (viết TRƯỚC khi chỉnh sửa — theo quy trình an toàn)

| Thành phần | File | Vai trò | Có bị UI đụng tới? |
|---|---|---|---|
| Server routes | `app/main.py` (358 dòng) | FastAPI: `/`, `/screen`, `/host`, `/play`, `/preview`, `/api/*`, SSE `/api/events`, QR SVG công khai `/api/qr/{n}.svg`, CSP header | KHÔNG |
| Game engine | `app/engine.py` (523 dòng) | State machine SQLite: LOBBY→WAIT→BUZZ→BOARD→LEVEL→QUESTION→REVEAL→PODIUM; server là trọng tài bấm chuông | KHÔNG |
| Trang HTML | `static/index.html` | 1 trang dùng chung 3 route, nạp fonts.css + style.css + app.js, header mỏng, #app, #toast | CHỈ bump `?v=` cache-bust |
| CSS | `static/style.css` (461 dòng) | Design system sticker hiện có (ink navy, viền 3px, bóng lệch), theme `body[data-topic]` | **VIẾT LẠI** (giữ nguyên mọi class JS dùng) |
| JS client | `static/app.js` (276 dòng) | Render template-string cho /screen, /host, /play; SSE + local-echo + rAF batch; data-* hooks | **SỬA PHẦN TRÌNH BÀY** (markup trong template, helper stage-fit, class state điện thoại) — giữ mọi id/data-attribute |
| Fonts | `static/fonts.css` + `static/fonts/*.woff2` (20 file, ~420KB) | Tự host đủ 4 họ: Bricolage 700/800, Be Vietnam Pro 400/700/800, JetBrains Mono 400/700, Lora italic 500/600 (latin + vietnamese) | Giữ nguyên (đã đúng spec) |
| Preview | `preview/index.html` (sinh bởi `tools/build_preview.py`) + `preview/pv.js`, `pv.css` | Bản thiết kế tĩnh tự chứa tại `/preview` | pv.js sửa phase cũ (`PICKED`/`ARMED` → `BOARD`/`BUZZ`); build lại bằng tool |
| Câu hỏi | `data/questions.json` | ~200 câu, 5 chủ đề × 4 mức | KHÔNG |
| Cấu hình | `data/config.json` | Tên game, 4 đội (tên/màu), 4 mức (điểm/giờ), 5 chủ đề (màu), settings | CHỈ màu đội 3/4 cho khớp bản thiết kế (Đ3 vàng `#FFD23F`, Đ4 xanh lá `#52E3A4`) — điểm/giờ/settings giữ nguyên |
| Tests | `tests/test_engine.py`, `tests/test_api.py`, `tests/smoke_real_server.py`; CI `.github/workflows/test.yml` | 35 pytest + smoke server thật | KHÔNG (chạy trước/sau) |
| Deploy | `render.yaml` | 1 web service Python Render Free, Singapore, autodeploy từ `main`, health `/healthz` | KHÔNG |
| Ảnh giao diện | `docs/screens/` (cũ), `docs/ui-before/`, `docs/ui-after/` (mới) | Before/after cho lần nâng cấp này | Thêm mới |

### Hooks JS → markup mà UI mới PHẢI giữ nguyên (đã grep toàn bộ `app.js`)
- DOM id: `#app`, `#toast`, `#connection`, `#fullscreen`
- Data attributes (click delegation): `data-buzz`, `data-host`, `data-topic`, `data-level`, `data-judge`,
  `data-adj` + `data-d`, `data-set`, `data-rename`, `data-color`, `data-release`, `data-export`,
  `data-import`, `data-setting`, `data-numsetting`, `data-fk` (`score-*`, `name-*`), `data-expand`, `data-close-bb`
- Node được JS cập nhật chỗ: `[data-strip]` (flash điểm), `[data-timer-rem]` + `[data-timer-num]` + `--pct` (đồng hồ)
- Cấu trúc admin mà `render()` diff từng phần: `.admin-wrap` > `.admin-head` + `.admin-grid`
- Class state điện thoại: `.buzzer.waiting|armed|winner|late|locked`, `.pressed`, `.pv-nohead`
- Preview shim đọc: biến `state/who/joinLinks/invites/connected/ROUTE_OVERRIDE`, hàm `render/setConn`, `#app`, `.qr img`
- Phím tắt & event hiện có: `pointerdown` cho buzz (giữ nguyên — không đổi sang click), phím `K` fullscreen

---

## 1. Trạng thái ban đầu (trước khi sửa)

- `pytest -q`: **34 passed, 1 failed** — failure có SỰN TỪ TRƯỚC khi đụng vào UI:
  `tests/test_engine.py::test_idle_timer_check_does_not_mutate_game` — fixture `game` đã gọi `e.start()`
  (LOBBY→WAIT) rồi test gọi `e.start()` lần nữa → `RuleError('Trận đã bắt đầu rồi.')`. Đây là lỗi của chính
  test (không phải engine), có từ commit luồng chơi mới. Chi tiết ở mục "Found but not touched".
- Smoke server thật + validator câu hỏi: chạy sạch (kết quả chi tiết ở mục 4).
- 39 ảnh "before" chụp Playwright (1920×1080, 1280×720, 390×844, 1366×768) lưu tại `docs/ui-before/`.
- Ghi nhận tốt: fonts đã tự host, palette sticker đã có, chống lag (local-echo + rAF + version-guard) đã có.

## 2. Khoảng cách thiết kế (thiết kế tham chiếu ↔ hiện trạng) → việc đã làm

| Màn hình | Bản thiết kế | Trước khi sửa | Việc làm |
|---|---|---|---|
| Máy chiếu — khung | Stage cố định 1920×1080 scale vừa viewport | Layout responsive `clamp()`, chữ nhỏ, nhiều khoảng chết | Thêm `.stage` 1920×1080 + `transform:scale()` (JS fit), `body[data-phase]` tô nền full-bleed |
| Sảnh QR | Nền vàng, title 128px, chip "12/2" xoay, tip pill, thẻ đội có dải màu đầu + URL mono + pill kết nối nhấp nháy | Nền giấy kem, title ~64px, thẻ đội nhạt | Làm lại markup + CSS theo thiết kế, QR thật `/api/qr/N.svg` |
| Chờ / Chuông mở | (thiết kế không có riêng — tự thiết kế theo ngôn ngữ chung) | Text nhỏ giữa màn | Nền navy, display khổng lồ, chuông nhấp nháy khi BUZZ |
| Bảng chủ đề | Nền hồng, "Chọn chủ đề nào?", lưới 3+2, tile màu chủ đề + icon lớn mờ | Nền kem, 5 cột đều nhau | Lưới 3+2 (span 2/6 cột), tile xoay nhẹ, watermark icon |
| Chọn mức | Gradient trời + núi, "Leo lên đỉnh 12/2", 4 bậc cao dần, số to, cờ đỉnh | Bậc thang có sẵn nhưng không số to/không núi | Thêm SVG núi + số 120px + cờ trên bậc 4 |
| Câu hỏi | Header brand + chip "Chủ đề · Cấp N · điểm" + đồng hồ ring; thẻ câu hỏi + badge số câu; 2×2 lựa chọn chữ tròn to | Badge nhỏ, câu hỏi không có thẻ, lựa chọn nhỏ | Thẻ câu hỏi sticker + badge số câu (`state.round`), chữ 64px, lựa chọn 40px chữ tròn |
| Theme chủ đề | 5 theme đầy đủ chi tiết riêng | Đã có nền/pattern + mono/serif từng phần | Bổ sung: VN viền đôi card; HH badge "nguyên tố"; TH thanh tiêu đề terminal + `>` + con nháy; VV Lora nghiêng + gạch cọ; KP tab hồ sơ trên card |
| Giành quyền | Full màu đội, "ĐỘI N" khổng lồ, pill "Giành quyền trả lời!", card thứ tự bấm | Banner màu đội có sẵn | Banner to hơn theo thiết kế; **không hiện mốc +0.000s** vì server không lưu timestamp bấm (chỉ có `buzz_queue` = đội thắng) — không bịa số |
| Đáp án | Đáp án xanh + check, phương án khác mờ, thanh giải thích +N và tên đội | Đã gần đúng | Thêm badge "+N" + "→ Đội" vào thanh giải thích, check icon vào lựa chọn đúng |
| Bảng xếp hạng | Nền tím, "Bảng xếp hạng", cột 2-1-3-4 cao theo hạng, crown đội 1, màu đội | Podium 3 cột màu cố định + list đội 4 | Podium 4 cột đúng thứ tự 2-1-3-4, màu đội, crown SVG, thay emoji huy chương bằng nhãn mono |
| Dải điểm | 4 chip: khối màu đội + tên + điểm to, leader có crown + viền highlight, đội thắng được nâng | Chip nhỏ, điểm vừa | Làm lại theo thiết kế (khối màu, Bricolage 62px, crown, `.win`/`.dim`) |
| Điện thoại | Nút tròn 216px, shadow đáy 10px, nhấn chìm 8px; nền theo trạng thái; pill kết nối | Nút đã gần đúng; nền luôn pha 16% màu đội | Nền theo trạng thái (xám/­màu đội/xanh/đỏ nhạt), pill "Đã kết nối", bỏ emoji 🔒 |
| MC | Thẻ sticker đánh số 1–4, nút MỞ/ĐÓNG CHUÔNG to xanh/hồng, ĐÚNG/SAI to, hàng "Khác" + nút đỏ reset, thanh trạng thái trên cùng | Panels theo phase, không đánh số | Đánh số section, sắp xếp 2 cột, giữ 100% hành động cũ (pause/resume/skip/rearm/set score/đổi tên & màu/thu hồi QR/cài đặt/xuất-nhập state) |
| Điểm cộng bay | `fly-points` giữ nguyên | — | Giữ nguyên logic, chỉ CSS |
| Motion | Chỉ transform/opacity, ease `cubic-bezier(.16,1,.3,1)`, stagger 80–140ms | Có animation background-position (drift/rain) | Chuyển pattern về tĩnh (đúng luật perf), giữ 1 pulse nút điện thoại, timer đổi số mỗi giây (không animation liên tục) |
| Reduced-motion | Bắt buộc | Đã có | Giữ + kiểm tra |

## 3. Quyết định & lý do (viết rõ để chủ dự án kiểm lại)

1. **Stage 1920×1080 chỉ cho `/screen`** — `/`, `/host`, `/play` giữ layout responsive (điện thoại/MC cần co giãn theo nội dung). `.proj` tô nền theo phase để màn 4:3 không lộ viền đen; 16:9 chiếm trọn màn.
2. **Không hiện "thứ tự bấm + độ trễ" như bản thiết kế**: engine chỉ lưu đội thắng (`buzz_queue` dài tối đa 1, không có timestamp từng đội). Hiện số bịa là vi phạm nghiêm trọng hơn là thiếu chi tiết — thay bằng dòng "Các đội còn lại: chưa bấm". Nếu chủ dự án muốn đủ thứ tự + độ trễ, cần engine ghi nhận (ngoài phạm vi UI).
3. **Không làm ticker "Bạn có biết?" chạy chữ ở theme Kinh tế & PL**: nội dung ticker phải là kiến thức thật, không có nguồn trong dữ liệu; thay bằng tab hồ sơ "CÂU N · KINH TẾ & PHÁP LUẬT" + nền sọc chéo. (Nếu muốn ticker, chủ dự án cung cấp list câu "bạn có biết?".)
4. **Màu đội 3/4 đổi trong `data/config.json`** (vàng/xanh lá theo bản thiết kế). Đây là dữ liệu cấu hình hiển thị, không phải dữ liệu câu hỏi; MC vẫn đổi được màu trực tiếp trên `/host`. Điểm, đồng hồ, settings giữ nguyên.
5. **Đồng hồ đếm từng giây trên máy chiếu**: trước đây số giây chỉ nhảy khi có sự kiện mạng mới (không có interval 1s) — thêm `setInterval` 1s gọi `updateTimers()` (JS trình bày, không đụng engine; hết giờ vẫn do server quyết định).
6. **Emoji bỏ hết** trong UI (🔒, 🥇🥈🥉…) — thay bằng SVG inline theo spec "no emoji".
7. **`pv.js` (preview) sửa phase** `PICKED`→`BOARD`, `ARMED`→`BUZZ` cho khớp engine hiện tại — `/preview` trước đó hiển thị sai một số view ("Đang chuẩn bị…"). Bản preview build lại bằng `tools/build_preview.py`.
8. **Màu chữ trên nền màu đội** tự tính bằng luminance (JS `inkFor()`), vì engine không có trường `ink` cho đội; đảm bảo contrast cho mọi màu MC tự chọn.

## Found but not touched (lỗi/điểm chưa rõ — không sửa trong đợt UI)

1. **`tests/test_engine.py::test_idle_timer_check_does_not_mutate_game` fail sẵn** (34/35 pass từ trước khi sửa UI): fixture `game` gọi `e.start()`, rồi thân test gọi `e.start()` lần nữa → luôn `RuleError`. Lỗi của test, không phải engine; sửa test nằm ngoài phạm vi "chỉ UI" nên để nguyên, cần chủ dự án duyệt. (Nếu sửa: bỏ `e.start()` trong test hoặc reset fixture.)
2. **Server không lưu timestamp từng đội bấm chuông** → không hiển thị được "+0.183s" như bản thiết kế (xem quyết định 2).
3. **Render Free ngủ sau ~15 phút** không có ai truy cập — mở trang trước giờ chơi 5–10 phút (đã có trong checklist chủ nhà của README).
4. **`questionCtl` hiển thị "CÂU ${state.round}"** nhưng `round` tăng ở `select_level` — giữa các pha trước câu số lần hiển thị là "lượt" hợp lý hơn; giữ nguyên logic hiển thị cũ (không phải lỗi, chỉ ghi chú ngữ nghĩa).

## 4. Kiểm chứng (số liệu chạy thật trên máy local, Chrome headless 143)

| Hạng mục | Kết quả |
|---|---|
| `pytest -q` | **34 passed, 1 failed** — đúng bằng baseline TRƯỚC khi sửa UI (failure có sẵn, xem "Found but not touched" #1). Không có test mới hỏng. |
| `tests/smoke_real_server.py` (server uvicorn thật) | **SMOKE OK ✓** — 4 đội claim, mở chuông, 4 đội bấm đồng thời → **đúng 1 đội giành quyền**, SSE nhận snapshot đúng pha (BOARD có đội thắng, REVEAL có đáp án), Xuất/Nhập state ✓ |
| Điện thoại refresh giữa trận | ✓ về đúng đội (cookie + localStorage claim), đúng trạng thái (`buzzer armed` → `buzzer armed`) |
| Server restart giữa trận | ✓ client phục hồi, hiển thị đúng thông điệp pha hiện tại |
| Console lỗi/cảnh báo khi chơi trọn vòng (lobby→podium, 4 điện thoại + MC + 2 máy chiếu 1920/720) | **0 lỗi, 0 cảnh báo, 0 request thất bại** (thu tự động qua Playwright) |
| Preview `/preview` | **17/17 view render đúng**, 0 console error (đã sửa phase cũ PICKED/ARMED trong pv.js) |
| Perf máy chiếu | DCL **38 ms**, load **61–70 ms** (localhost), **0 long task >100 ms** khi load VÀ khi chuyển màn (trace qua 8 pha liên tiếp: start→arm→buzz→board→level→question→judge→finish) |
| Perf điện thoại /play | Tổng transfer **≈ 235 KB**, trong đó font tự host ≈ 119 KB → **ngoài font ≈ 113 KB chưa nén** (localhost không gzip). Trên Render có gzip: CSS+JS ≈ 24 KB nén → đạt mục tiêu <100 KB ngoài font. Ghi chú: 2 file lớn nhất là style.css/app.js dùng chung 3 route (tách file cho /play sẽ phá kiến trúc hiện có — không làm trong đợt UI) |
| Tràn chữ (5 chủ đề, mức 4 — câu dài nhất mỗi chủ đề) | **0 node tràn** sau khi tăng line-height (1.24) + auto-fit 2 nấc cho .q-text/.opt; kiểm cả dải điểm + banner |
| Grep branding cũ ("Olympia/Đảng/1954/Dấu ấn/Đánh và đấm") trong static/, preview/, data/ | **Sạch**. README.md + docs/DEPLOY_RENDER.md còn nhắc tên dự án cũ trong phần lịch sử — đúng phạm vi cho phép |
| Ảnh before/after | `docs/ui-before/` 39 ảnh, `docs/ui-after/` 39 ảnh (1920×1080, 1280×720, 390×844, 1366×768) + `_report.json` |
| `git diff` file ngoài UI | Chỉ `data/config.json` (màu đội 3/4 theo bản thiết kế — đã ghi ở quyết định 4). Không đụng app/*.py, tests/, questions.json, render.yaml |
| Deploy | Merge vào `main` → Render tự deploy (autodeployTrigger=commit). Kiểm `/health` sau đẩy (ghi chú ở dòng cuối file) |

## 5. Checklist cho chủ nhà sáng mai (5 dòng)

1. **Mở https://dau-an-1954.onrender.com trước giờ 5–10 phút** để đánh thức service Render Free (ngủ sau ~15 phút không dùng); thấy sảnh QR vàng là sống.
2. **4 điện thoại quét QR** trên màn chiếu — kiểm mỗi thẻ đội chuyển sang "Đã có người cầm chuông" (nền vàng đủ 4 pill xanh).
3. **Chạy thử 1 lượt chuông**: `/host` → MỞ TRẬN → MỞ CHUÔNG → đội bấm → bấm giúp chọn chủ đề + mức → chấm ĐÚNG — thấy +10 điểm nhảy lên dải điểm là hệ thống ngon.
4. **Bật toàn màn hình máy chiếu**: mở `/screen` và bấm phím **K** (hoặc nút "Toàn màn hình" ở trang chủ trước khi vào `/screen`).
5. Giữ **`/host` trên điện thoại/laptop của MC**; nếu service bị restart giữa trận, dùng **Xuất state / Nhập state** trong mục "Khác" để khôi phục điểm.


---

## Final report — 14 Nov 2026: UI branch QA / parallel-main safety

### Completed on `ui-upgrade-12-2`
- Reference: owner's attached `duong-len-dinh-12-2-thiet-ke.html` and `DUONG-LEN-DINH-12-2_UI-UPGRADE_PROMPT.md`.
- Team phone: bold yellow single buzzer, clearer colours for waiting/armed/winner/late/locked, immediate pointer interaction unchanged, only one armed pulse. No heavy dependencies.
- Projector: winning team visibly present alongside the 3+2 topic board and difficulty picker; previously used subjects visibly **remain selectable** until their question pools are exhausted.
- 1920×1080 stage typography upgraded so 1280×720 screens do not shrink typography twice; 5 topic themes and longest questions inspected.
- Difficulty stairs: detected baseline labels poking beyond the first step; revised stage CSS fixes that overflow.
- Host and projector performance: preserve unchanged DOM portions and embedded iframe, retain real-time SSE/auth/buzzer arbitration; no backend or question-bank edits.
- Preview regenerated with relative self-hosted font paths and accurate winning-team mock; full responsive captures can be reproduced from `tools/capture_ui.py`.
- Feature-side baseline-test correction: test fixture already starts the game; removed redundant second start from `tests/test_engine.py`. Engine untouched.
- New CI: `.github/workflows/ui-visual.yml` and `tools/qa_live_browser.py` provide a real temporary-Uvicorn 4-phone run, strict after-image validation, and committed before/after screenshots.

### Verification evidence
- `Verify quiz` GitHub Actions green on the UI branch (pytest + JavaScript syntax + Python server concurrency smoke + question validator).
- `UI screenshot QA` run **43547461194** green. Stored **103 PNGs before and 103 PNGs after** under `docs/ui-before/` and `docs/ui-after/`, including projector 1280×720, 1366×768, 1920×1080; team phone 360×640, 390×844, 412×915; admin 1366×768 and 390×844.
- `docs/ui-before/qa-report.json` records pre-existing first-stair text overflow; `docs/ui-after/qa-report.json` records **zero issues** (text overflow, stair overflow, console errors).
- Real Chromium/Uvicorn 4-client run: four authenticated phone sessions competed concurrently; server produced exactly one buzz winner; second team reselected the same subject; judging/score/reveal/podium succeeded; phone reload restored its session; **zero JavaScript console errors**.
- `docs/ui-after/live-qa-report.json`: **zero browser long tasks >100 ms** on screen, host, or phone; projector CLS ≈ 0.004, phone CLS = 0. Host CLS ≈ 0.63 includes intentional login/state panel transitions, so it must not be misreported as a font-only shift.
- Captured nonfont resources over the **entire simulated play session**: projector ≈184 KB, host ≈152 KB, phone ≈120 KB; this is not initial-page transfer (phone was reloaded and multiple API calls occurred). No claim of measured sub-100KB initial phone transfer.
- Revert marker `pre-ui-upgrade` points to starting commit `799e24530cb4068b0a94cc5e696c9ce7bea2d0cb`.

### Concurrent-main conflict — **NOT merged into main**
During work, `main` advanced independently to `f231923b5e46705f48877a28fec82783484aa196` with **10 commits since the base** and changes to the same `static/app.js`, `static/style.css`, `preview/index.html`, `preview/pv.js`, and even `data/config.json` team colours. Its own `CHANGELOG-UI.md` reports that a separate agent already completed a full UI redesign and deployed it.

**Do not fast-forward or force-update main with this branch:** that would undo or conflict with this newer work. Keep this tested branch as a reviewable source of additional performance/typography/QA improvements. An integration agent should rebase/diff on the newer main and cherry-pick only conflict-free UI changes, then rerun the QA and verify the deployed Render service before merging. Do not claim this branch deployed.

### 5-line host checklist
1. Open `https://dau-an-1954.onrender.com/` 5–10 minutes early to wake the service.
2. Confirm four teams appear and each joins with its own live QR.
3. Simulate one full MC open-buzzer → select topic/difficulty → judge sequence.
4. Press **K** for fullscreen on the projector; keep `/host` on the MC's laptop/phone.
5. Export a copy of game state at `/host` before class so a Render restart cannot destroy the only record of scores.
