# TECH SPEC — Đường lên đỉnh 12/2

## Stack
FastAPI 0.143 + uvicorn (1 worker) · SQLite WAL (`DATA_DIR`, mặc định `data/` ở local, `/tmp/dau-an-1954` trên Render) · SSE realtime (`/api/events`, queue 1 snapshot/subscriber, heartbeat 10s) · Frontend SPA thuần HTML/CSS/JS (không framework, không CDN).

## State machine (engine, `app/engine.py`)
`LOBBY → BOARD → LEVEL → QUESTION → ARMED → PICKED → REVEAL → (LEVEL | BOARD) → … → PODIUM`
- `QUESTION`: câu đã chiếu, chuông đóng; bấm trong pha này được ghi nhận `EARLY_IGNORED` (bỏ qua).
- `ARM`: mở chuông + đồng hồ mức chạy (`levels[].timer` từ `data/config.json`); cài đặt `early_press_lock_ms>0` sẽ khóa ngắn đội vừa bấm sớm.
- `PICKED`: đội đầu tiên được `BEGIN IMMEDIATE` ghi nhận là `winner`; đồng hồ đóng băng (`frozen_ms`); lượt bấm sau ghi vào `buzz_queue` (thứ tự phản ứng).
- `judge(correct)`: cộng `levels[].points`, `phase=REVEAL`. `judge(wrong)`: giữ `PICKED`, `wrong_shown=true`, đội sai vào `locked`, trừ điểm nếu bật cài đặt (sàn 0); MC chọn `rearm` (mở chuông lại, chạy nốt `frozen_ms`) hoặc `reveal`.
- `tick()` 0.1s: hết giờ khi `ARMED` → `REVEAL` verdict `timeout`.
- `skip`: trả câu về đầu bộ bài. `next`: về `LEVEL` cùng chủ đề. `board`: về bảng chủ đề. `finish`: `PODIUM`.
- Bộ bài: mỗi cell (topic × level) là 1 mảng xáo Fisher–Yates; `pop(0)` khi rút; chống lặp tự nhiên trong chu kỳ.

## Bảo mật
- Cookie session HttpOnly SameSite=strict 12h; `role=host|team`; host qua `HOST_PIN` (hmac compare); team qua QR claim (`invite_code = HMAC(secret, team:version)[:40]`) hoặc `doiN` + mật khẩu suy sinh từ secret.
- Snapshot công khai không chứa `answer`/`explanation` trước REVEAL; `/api/state` trả khóa đáp án cho phiên host; SSE luôn bắn bản công khai.
- Rate-limit: login 30/phút/IP (X-Forwarded-For hop đầu), buzz 6 lần/5 giây/thiết bị.
- POST same-origin (so Origin vs Host); CSP không cho script ngoài; `frame-ancestors 'self'` để admin nhúng iframe `/screen`; `/preview` được miễn CSP vì là trang demo tự chứa.

## Persistence & khôi phục
- Toàn bộ state trận + điểm + settings trong bảng `state` (JSON, version tăng mỗi lần save); audit mọi hành động trong `attempts`; `commands` chống lặp `request_id`.
- Restart engine → state nạp lại từ SQLite (test `test_state_survives_engine_restart`).
- Export/Import JSON qua `/api/host/export` và `/api/host/import` (Render disk tạm).

## Frontend
- 1 file `static/app.js` render template-string theo route (`/`, `/screen`, `/host`, `/play`); state duy nhất từ SSE + fetch; re-render toàn bộ (N≈4 đội nên đủ nhanh).
- Theme động: `body[data-topic]` đổi biến CSS + data-URI SVG pattern; deco SVG inline theo chủ đề.
- Phone: `.phone-root` full màn, 1 nút `.buzzer` 5 trạng thái, haptic `navigator.vibrate`, chặn double-tap zoom (touch-action), no-select; khôi phục đội bằng localStorage (`dinh-12-2-claim`) khi mất cookie.
- Preview: `tools/build_preview.py` ghép `fonts.css + style.css + app.js + pv.css + pv.js` thành `preview/index.html` tự chứa — dùng đúng CSS/JS của app nên preview luôn khớp thực tế.

## Kích thước dữ liệu
200 câu / 5 chủ đề / 4 mức (validator yêu cầu ≥8 mỗi cell). Mỗi câu: id, topic, level, type (mcq/truefalse/short), question, options?, answer, explanation.
