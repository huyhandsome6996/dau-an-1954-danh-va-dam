# Project rules — Đường lên đỉnh 12/2

Luật làm việc cho coding agent trên repo này (thay thế luật của trò chơi 1954 cũ — bản cũ lưu tại `data/legacy/skill-1954/`).

- Tên chính thức: **"Đường lên đỉnh 12/2"**, tagline **"Lớp 12/2 – Bứt tốc về đích"**. Không đưa lại "Olympia / Đảng / 1954 / Dấu ấn / Đánh và đấm" vào UI, tài liệu công khai hay ngân hàng câu hỏi (validator sẽ chặn).
- **4 đội** (ids 1–4), tên/màu mặc định trong `data/config.json`, MC sửa được tại `/host`. Điện thoại là **thiết bị cầm chuông duy nhất**: chỉ nhận `action=buzz`, không render câu hỏi/đáp án.
- **Server là trọng tài**: đội bấm được SQLite `BEGIN IMMEDIATE` ghi nhận đầu tiên giành quyền (luồng mỗi lượt: MC mở chuông → các đội giành nhau bấm → đội thắng quyền chọn chủ đề, MC bấm giúp → chọn mức → câu chiếu, đồng hồ chạy ngay). Bấm ngoài pha chuông mở bị bỏ qua, không phạt (có cài đặt khóa 1s, mặc định tắt).
- **Khóa đáp án**: `answer`/`explanation` chỉ trả cho phiên `role=host`; máy chiếu + điện thoại nhận qua REVEAL. SSE bắn snapshot công khai — không bao giờ nhét đáp án vào kênh broadcast chung.
- **Điểm theo `data/config.json`** (10/20/30/40, đồng hồ 15/20/30/40s). Sai → không tự hiện đáp án: MC chọn mở lại chuông (lượt bấm mới — đội mới giành quyền chọn chủ đề/mức mới) hoặc hiện đáp án. Trừ điểm khi sai là cài đặt, mặc định tắt, sàn điểm 0.
- Serialize mọi lệnh trong 1 transaction, persist trước khi broadcast; từ chối lệnh thuộc câu cũ (`round` không khớp); `adjust_score` idempotent theo `request_id`; `undo` hoàn tác đúng 1 thao tác điểm gần nhất.
- SQLite 1 worker, 1 instance (Render Free, filesystem tạm). Export/Import state là cơ chế dự phòng chính thức cho restart. Không cron né ngủ, không database ngoài.
- Giao diện: bảng màu sticker (viền 3px #14213D, đổ bóng lệch không blur), font tự host trong `static/fonts/` (Bricolage Grotesque / Be Vietnam Pro / JetBrains Mono / Lora), icon inline SVG kiểu Lucide, theme theo `data-topic` trên `<body>`. Điện thoại chỉ có 1 nút chuông + header nhỏ. Tôn trọng `prefers-reduced-motion`.
- Nội dung câu hỏi phải bám CTGDPT 2018 lớp 10–12, đúng sự thật, tránh số liệu dễ thay đổi; luôn chạy `python3 scripts/validate-questions.py` trước khi commit ngân hàng câu hỏi.
- Preview (`preview/index.html`) được sinh bởi `tools/build_preview.py` từ chính `static/style.css` + `static/app.js` — không sửa `preview/index.html` trực tiếp; sửa nguồn rồi build lại.
- Bảo mật: không commit token/secret/cookie; không đưa mật khẩu nhóm vào `/api/join` hay QR; rate-limit login (30/phút/IP) và buzz (6 lần/5 giây/thiết bị).
- Kiểm thử: `pytest -q` (engine + API) và `python3 tests/smoke_real_server.py` (server thật + SSE + bấm đồng thời) phải pass trước khi merge `main`.
