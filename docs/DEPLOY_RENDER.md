# Triển khai GitHub mới + Render Blueprint

## Đã chuẩn bị, chưa deploy

Gói đã qua JSON Schema chính thức của Render ngày 18/10/2026, nhưng không chứa một dịch vụ đã triển khai. Nó chứa `render.yaml` và mã tham chiếu. Coding agent nhận gói chịu trách nhiệm tạo repo mới và chạy triển khai thật bằng quyền đã được cấp cho nó. Không có PAT hay Render token trong gói.

## Cấu hình đúng cho SQLite

- Web service Python, Singapore, `plan: 0.5c-512mb` (định danh hiện hành đã kiểm tra ngày 18/10/2026).
- Một instance, `--workers 1`.
- Persistent disk 1 GB gắn `/var/data`; `DATA_DIR=/var/data`.
- Build `pip install -r requirements.txt`.
- Start `python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --no-access-log`.
- `/healthz`, APP_SECRET sinh tự động, HOST_PIN nhập qua môi trường Render; không đưa vào git.
- `autoDeployTrigger: off` tránh push nhầm gây restart lúc đang thi; các đợt deploy sau chủ động thực hiện khi lớp chưa chơi.

**Có phí:** Render free web không hỗ trợ persistent disk. Để SQLite giữ điểm qua restart/redeploy, cấu hình này dùng web service trả phí + disk. Xem giá thực tế trong Render trước khi tạo tài nguyên; không ghi giá cố định vào tài liệu. Disk có thể làm deploy có gián đoạn, vì thế không redeploy trong trận.

## Các bước cho coding agent

1. Dùng xác thực GitHub đã có, tạo repo mới private; không ghi đè repo có sẵn. Xóa runtime data khỏi staging. Push mã và assets.
2. Validate Blueprint bằng Render CLI/API hoặc JSON Schema hiện hành. Không gọi có kết quả validation nếu chỉ parse YAML thành công.
3. Với quyền Render có sẵn, tạo Blueprint từ repo/branch mới. Nếu phải qua giao diện, “New → Blueprint” rồi chọn repo; cho Render đọc private repo nếu cần. PAT GitHub không đồng nghĩa với phiên Render đã đăng nhập.
4. Đặt HOST_PIN ở secret input. Không nhập PUBLIC_BASE_URL nếu RENDER_EXTERNAL_URL đã đúng domain; nếu dùng custom domain có thể đặt PUBLIC_BASE_URL riêng.
5. Đợi deploy; mở healthz, host và screen qua HTTPS. Xác minh QR decode URL domain thật, không localhost hoặc IP demo.
6. Chơi thử 8 câu với 6 phiên đại diện; thử reconnect; restart ngoài trận để kiểm chứng dữ liệu còn nguyên.
7. Bàn giao link chính xác và hướng dẫn; phân biệt status đã push/đã validate/đã deploy/đã kiểm thử.

Nếu thiếu xác thực Render: hoàn tất repo, build, tests và validation có thể làm; bàn giao link Blueprint/đường dẫn repo và nêu bước xác thực Render còn thiếu. Không yêu cầu lại PAT GitHub đã cấp và không bịa rằng đã deploy.

## Dự phòng khi Wi-Fi yếu

Chạy cùng mã trên laptop với `PUBLIC_BASE_URL=http://IP_LAPTOP:8000`; 6 điện thoại cùng hotspot/LAN. Cho phép cổng 8000 trên mạng riêng. Cách này bỏ phụ thuộc internet Render trong giờ chơi, nhưng cần chuẩn bị trước và thử đủ sáu máy. Database laptop là trận riêng, không tự đồng bộ với Render; chọn một nơi làm máy chủ cho toàn bộ trận.

## Nguồn kỹ thuật kiểm tra ngày 18/10/2026

- https://render.com/docs/blueprint-spec — schema Blueprint, plan, env, disk.
- https://render.com/docs/disks — persistent disk và giới hạn triển khai.
- https://render.com/docs/free — giới hạn free instances.
- https://fastapi.tiangolo.com/advanced/events/ — lifespan.
- https://www.sqlite.org/lang_transaction.html — transaction và BEGIN IMMEDIATE.
- https://www.sqlite.org/wal.html — WAL.

Các cấu hình dịch vụ có thể thay đổi; coding agent cần validate với Render hiện hành tại thời điểm triển khai.
