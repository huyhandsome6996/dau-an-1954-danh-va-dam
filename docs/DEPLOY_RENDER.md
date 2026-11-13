# Triển khai trên Render

## Cấu hình (`render.yaml`)

- Web service Python, **plan free**, region Singapore, 1 instance, 1 worker (giữ nguyên service name `dau-an-1954` — URL `https://dau-an-1954.onrender.com/` không đổi).
- Build: `pip install -r requirements.txt` · Start: `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --no-access-log`
- Health check: `/healthz` (còn `/health` là bí danh).
- Env: `APP_SECRET` (generateValue), `HOST_PIN` (sync:false — đã cấu hình trên dashboard Render), `DATA_DIR=/tmp/dau-an-1954`, `PYTHON_VERSION=3.12.12`.
- `autoDeployTrigger: commit` — mỗi lần merge vào `main`, Render tự deploy (thay đổi so với bản cũ vốn tắt autodeploy; chủ dự án cần bản mới cho lớp 12/2).

## Giới hạn Free tier và cách sống chung

- **Filesystem tạm**: SQLite (`/tmp/dau-an-1954/quiz.sqlite3`) mất khi service restart/redeploy/ngủ. Trong lúc service đang chạy, refresh trang không mất gì.
- **Sleep**: ~15 phút không có request HTTP thì ngủ. SSE không giữ service thức — vậy nên mở trang ~5–10 phút trước giờ chơi, và trong giờ chơi giữ tab `/host` + `/screen` mở (tab mở không chống được mọi lần restart của nền tảng).
- **Chống mất điểm**: bấm **"Xuất state"** ở `/host` lưu file JSON sau các mốc quan trọng; bị restart thì **"Nhập state"** nạp lại. Không dùng cron/bot ping ngoài (vi phạm tinh thần Free tier, đã ghi ở docs cũ — giữ nguyên quyết định).
- Không thêm database ngoài, không disk trả phí, không nhiều worker (state in-memory + SQLite WAL chỉ đúng với 1 worker).

## Các bước deploy

1. Merge nhánh `duong-len-dinh-12-2` vào `main` và push.
2. Render tự chạy build (~1–2 phút). Đợi dashboard báo "Live".
3. Mở `https://dau-an-1954.onrender.com/health` — phải thấy `{"ok":true,...}`.
4. Mở `/host`, đăng nhập bằng HOST_PIN, chạy thử 1 câu như trong `docs/HUONG_DAN_MC.md`.
5. Quét QR thật bằng 4 điện thoại trước giờ chơi.

> Ghi nhận trung thực: agent không có quyền gọi API Render nên **chưa tự xác minh deploy sau khi merge**; các bước trên là thao tác cho chủ dự án. Nếu deploy lỗi, xem log trong dashboard Render — lỗi hay gặp: thiếu `HOST_PIN` (app từ chối khởi động).
