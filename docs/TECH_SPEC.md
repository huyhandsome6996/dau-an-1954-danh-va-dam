# Đặc tả kỹ thuật

## Kiến trúc và phạm vi

Một phòng cho một lớp: 6 team clients + 1 host + 1 projector. FastAPI, JavaScript thuần, CSS tự viết, SQLite WAL. SSE phát snapshot, POST gửi lệnh. Không cần Redis, tài khoản email, chat, bảng quản trị đa lớp hay dịch vụ AI lúc chạy.

```mermaid
flowchart TD
  A[6 điện thoại] -->|POST lệnh có session| S[FastAPI một worker]
  H[MC] -->|POST điều hành| S
  S -->|transaction| D[(SQLite · filesystem tạm)]
  D --> S
  S -->|SSE snapshot| A
  S -->|SSE snapshot| P[Màn hình chiếu]
  S -->|SSE snapshot| H
```

## State machine

| Phase | Lệnh / sự kiện | Phase tiếp |
|---|---|---|
| LOBBY | Host start, chọn 8 câu, bốc 6 vé | READY |
| READY | Host next | BUZZ_OPEN, 8 giây |
| BUZZ_OPEN | First valid buzz | PICK_LEVEL, 6 giây |
| BUZZ_OPEN | Hết 8 giây | NO_BUZZ |
| NO_BUZZ | Host next / assign | BUZZ_OPEN / PICK_LEVEL |
| PICK_LEVEL | Winner chọn mức còn câu | QUESTION_OPEN, 15 giây |
| PICK_LEVEL | Hết giờ | Chọn mức thấp nhất còn câu, QUESTION_OPEN |
| QUESTION_OPEN | Winner nộp trong hạn | REVEAL, chấm một lần |
| QUESTION_OPEN | Hết giờ | REVEAL, 0 điểm |
| REVEAL | Host next, còn câu | BUZZ_OPEN của vòng kế |
| REVEAL | Host next, không còn câu | FINISHED |
| Bất kỳ | Host reset với confirm | LOBBY, xóa điểm trận, giữ tài khoản |

Thời gian tính bằng epoch ms tại server để lưu/recover sau restart. Trình duyệt hiển thị deadline dựa trên server_now; chênh lệch do mạng có thể làm đồng hồ hiển thị lệch nhẹ, server là quyết định cuối. Không tin Date.now() của client để chấm điểm. Không tạm dừng trận khi một client rớt mạng.

## DSA dùng có mục đích

| Cấu trúc / thuật toán | Dùng ở đâu | Độ phức tạp / quy mô |
|---|---|---|
| Dictionary qid → question | Tra câu và chấm đáp án | Trung bình O(1), 24 phần tử |
| Xáo đều rồi chọn không hoàn lại | Bốc 2 câu/mức, bốc vé | O(Q), không lặp |
| FIFO list theo mức | Lấy câu kế tiếp | O(k), k≤2 nên đơn giản và đủ nhanh |
| Khóa + BEGIN IMMEDIATE | Chọn winner, chấm điểm | Serialize các lệnh nhỏ; SQLite ghi nguyên tử |
| Sort theo tuple toàn phần | Xếp hạng sáu nhóm | O(T log T), T=6 |
| Queue SSE maxsize=1 | Giữ snapshot mới nhất khi chậm | O(1) enqueue/drop, bounded memory |
| Unique team/ticket, PK session | Ràng buộc và tra cứu | Chỉ mục SQLite phù hợp |

Không cần cố “dùng DSA nhiều” bằng cây cân bằng, heap hoặc tối ưu vòng lặp 6 nhóm. Điểm khó là giao dịch và kiểm tra phase/deadline đúng, không phải số lượng thuật toán.

## Buzzer nguyên tử

Trong cùng một transaction:
1. Khóa ghi; đọc state từ SQLite.
2. Kiểm tra round từ command trùng round đang mở, phase=BUZZ_OPEN và now < deadline.
3. Winner của phase này chưa được chọn; ghi audit event tuần tự.
4. Đặt winner, chuyển PICK_LEVEL, gán deadline chọn mức; version++.
5. Commit, rồi mới broadcast.

Lệnh thứ hai sau commit thấy phase khác nên bị từ chối. Dùng client timestamps hoặc “lấy min mốc giờ do trình duyệt gửi” là sai. Trình tự server phụ thuộc đường truyền; gọi đúng là **first accepted server-side**, không phải physically first tap.

## Persistence

- `state`: toàn bộ phase, round, pools còn lại, qid hiện tại, winner, deadline, verdict, answer, version.
- `teams`: score, correct, correct_ms, ticket UNIQUE, qr_version.
- `attempts`: audit gồm seq tự tăng, round, team, action, server time, detail; giữ cả reset.
- `sessions`: HMAC token, role, team, expiry. Cookie chứa token ngẫu nhiên, không chứa host PIN hay answer key.
- Question bank là dữ liệu tác giả chỉ được đọc ở backend. Không đưa vào static.

State JSON nhỏ được giữ trong một hàng để snapshot và pools cập nhật cùng điểm trong một transaction. Đây là lựa chọn có chủ đích cho phòng nhỏ; không tuyên bố kiến trúc này phục vụ hàng nghìn lớp.

Trên Render Free, toàn bộ SQLite nằm trong `DATA_DIR=/tmp/dau-an-1954` — filesystem tạm của service. Phiên đăng nhập, điểm và tiến độ mất khi service restart, redeploy hoặc ngủ; chủ dự án đã chấp nhận cho buổi chơi 19/10/2026. Trong một tiến trình đang chạy, mọi lệnh đọc/ghi đều qua SQLite nên refresh trang luôn thấy dữ liệu hiện có.

## Phân hạng

`sorted(teams, key=lambda t: (-score, -correct, correct_ms, ticket))`

Vé được bốc một lần trước câu đầu, công khai, UNIQUE 1…6. Thời gian cộng chỉ trên câu trả lời đúng. Nếu không có câu đúng, tổng giờ=0; so sánh này chỉ diễn ra sau điểm và số đúng. Vì vé khác nhau, hai tuples cuối không thể bằng hoàn toàn. Không cộng điểm giả và không đặt ngầm nhóm id nhỏ hơn thắng.

## Endpoint contract

| Method / path | Quyền | Mục đích |
|---|---|---|
| GET /healthz | Public | Health check |
| GET /api/state, /api/events | Public | Snapshot đã lọc / SSE |
| GET /api/me | Cookie | Vai trò hiện tại |
| POST /api/login | Public, rate limit | Host PIN hoặc username/password nhóm |
| POST /api/claim | Invitation token | Nhận thiết bị đại diện qua QR |
| GET /api/host/invitations | Host | 6 tài khoản, URL QR, trạng thái đã nhận |
| GET /api/host/qr/{id}.svg | Host | Mã QR thật, không đặt ở public assets |
| POST /api/host/action | Host | start, next, assign, release, reset |
| POST /api/team/action | Team session | buzz, pick, answer + round |

Team id lấy từ session, không lấy từ payload để quyết định quyền. Answer key chỉ có ở snapshot REVEAL. Không phục vụ docs/OpenAPI mặc định trong bản lớp học. Không nạp dependencies/font từ CDN.

## Kết nối và giới hạn

SSE reconnect nhận snapshot hiện tại thay vì replay toàn bộ lịch sử. Queue bounded bỏ snapshot cũ nếu consumer chậm. Khi disconnect, frontend khóa hành động; chưa nhận response thì phải đồng bộ state trước khi cho tiếp tục. API vẫn kiểm tra phiên đã bị thu hồi. Một tiến trình/worker là yêu cầu triển khai bắt buộc của broker nội bộ.

Mạng yếu ảnh hưởng tranh quyền và thời gian người chơi nhìn thấy câu. Nên dùng cùng Wi-Fi hoặc LAN/hotspot gần máy chủ laptop khi internet không ổn. Không có chế độ sáu máy offline độc lập mà vẫn phân xử thời gian thực.
