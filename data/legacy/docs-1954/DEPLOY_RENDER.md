# Triển khai GitHub + Render Free

## Quyết định hiện hành (18/10/2026)

Chủ dự án chốt: buổi thuyết trình ngày 19/10/2026 dùng **Render Free**, không nâng gói, không thêm phương thức thanh toán, không tạo tài nguyên trả phí. Quyết định này thay các yêu cầu dùng persistent disk/gói trả phí trước đó; các tài liệu cũ còn nhắc disk bền vững đã được cập nhật.

- SQLite giữ nguyên, nằm trên filesystem tạm của web service: `DATA_DIR=/tmp/dau-an-1954`.
- **Đã chấp nhận:** mất phiên đăng nhập, điểm và tiến độ khi service restart, redeploy hoặc ngủ. Trong một tiến trình đang chạy, mở lại/refresh trang vẫn đọc đúng dữ liệu SQLite hiện có.
- Không chuyển sang PostgreSQL, Supabase, Turso hay dịch vụ ngoài; không tạo cron/bot/dịch vụ ping để né ngủ Free; không nâng workspace để thêm hạn mức.
- Giữ nguyên giao diện, đồ họa, kho câu hỏi, 5 nhóm (không có Nhóm 4), QR và luật tranh quyền mới (điện thoại chỉ buzz; MC chọn mức, bắt đầu 15 giây và chốt đáp án).

## Cấu hình Free hiện tại trong render.yaml

- Web service Python, Singapore, `plan: free`, một instance, `--workers 1` (SQLite và broker realtime trong cùng tiến trình).
- `DATA_DIR=/tmp/dau-an-1954`. Khi DB chưa tồn tại, app tự tạo thư mục, schema, năm nhóm và phòng chờ sạch — không cần lệnh seed sau mỗi lần service ngủ.
- `APP_SECRET` dùng `generateValue: true`: Render cấp một lần và giữ ổn định cho service; mật khẩu nhóm và mã mời QR dựa trên secret này, không phụ thuộc file trong thư mục tạm. Không xoay secret giữa trận.
- `HOST_PIN` để `sync: false`: nhập một lần khi áp Blueprint; không nằm trong git, không in vào log.
- `autoDeployTrigger: 'off'`: push mới không tự restart giữa giờ chơi; mỗi đợt deploy thủ công.
- `healthCheckPath: /healthz`.

## Hệ quả của Free cần hiểu đúng

- Service Free ngủ sau thời gian không có truy cập; lần truy cập kế tiếp phải chờ khởi động (thường dưới một phút, có thể lâu hơn). Không cam kết "không bao giờ gián đoạn".
- Filesystem tạm mất khi ngủ/restart/redeploy: MC đăng nhập lại, đại diện quét lại QR, điểm trận trước đó không còn. Session cũ không được hứa giữ lại.
- Vì vậy: làm nóng service trước giờ chơi, chụp xếp hạng ngay khi hiện, không deploy/reset trong trận.

## Các bước áp dụng (cần một lần đăng nhập Render của chủ dự án)

1. Đăng nhập render.com → **New → Blueprint** → chọn repo `dau-an-1954-danh-va-dam` (branch `main`), cho Render đọc repo private → Apply.
2. Khi Blueprint hỏi, nhập `HOST_PIN` (sync:false). Nếu chưa có sẵn mã, dùng mã ngẫu nhiên đã bàn giao riêng cho người tổ chức.
3. Đợi deploy xong; mở `https://<tên-service>.onrender.com/healthz`, rồi `/host`, `/screen`, `/play` qua HTTPS. Xác minh QR encode đúng domain Render thật, không phải localhost/IP demo.
4. Chơi thử 8 câu với năm phiên đại diện; thử reconnect; sau khi thử xong, đặt lại trận sạch cho buổi chính thức và đọc lại vé ưu tiên.
5. Nếu trong Dashboard tồn tại service/disk trả phí của chính game này, hạ service về Free và gỡ disk trước khi áp Blueprint. Việc bỏ trường disk trong git không tự xóa disk đang tính phí — phải kiểm tra trong Dashboard. Hiện chưa có service nào của game được tạo trên Render.

## Trạng thái kiểm tra (phân biệt rõ)

- **Đã kiểm tra local:** pytest 12/12; boot với `DATA_DIR` trống hoàn toàn (tự tạo schema, 5 nhóm); host đăng nhập; năm QR SVG theo base URL; E2E buzz/pick/answer/REVEAL; refresh trong tiến trình đang chạy giữ đúng điểm; validate Blueprint bằng JSON Schema chính thức của Render (Draft 2020-12).
- **Chưa kiểm tra trên Render:** deploy thật, `/healthz` qua HTTPS, QR domain Render, độ trễ thực tế và năm điện thoại trên mạng lớp. Các bước này cần phiên Render của chủ dự án; PAT GitHub không tự cấp quyền Render.

## Dự phòng khi Wi-Fi yếu

Chạy cùng mã trên laptop với `PUBLIC_BASE_URL=http://IP_LAPTOP:8000`; 5 điện thoại cùng hotspot/LAN. Cho phép cổng 8000 trên mạng riêng. Cách này bỏ phụ thuộc internet Render trong giờ chơi, nhưng cần chuẩn bị trước và thử đủ năm máy. Database laptop là trận riêng, không tự đồng bộ với Render; chọn một nơi làm máy chủ cho toàn bộ trận.

## Nguồn kỹ thuật đối chiếu ngày 18/10/2026

- https://render.com/docs/free — Free web service, filesystem tạm, giới hạn instance hours.
- https://render.com/docs/blueprint-spec — cấu trúc Blueprint, plan, env.
- https://render.com/schema/render.yaml.json — JSON Schema chính thức.
- https://fastapi.tiangolo.com/advanced/events/ — lifespan.
- https://www.sqlite.org/lang_transaction.html — transaction và BEGIN IMMEDIATE.
- https://www.sqlite.org/wal.html — WAL.

Cấu hình dịch vụ có thể thay đổi; cần đối chiếu lại với Render hiện hành tại thời điểm triển khai.
