# CHANGELOG — Rebrand "Dấu ấn 1954 – Đánh và đấm" → "Đường lên đỉnh 12/2"

Nhật ký làm việc tự động qua đêm cho trò chơi lớp 12/2. Mọi quyết định tự chủ đều được ghi ở đây.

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

*(bổ sung dần trong lúc làm — xem phần "Báo cáo cuối" ở cuối file)*
