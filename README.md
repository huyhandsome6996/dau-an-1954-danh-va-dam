# Dấu ấn 1954 — Đánh và Đàm

Gói bàn giao cho trò chơi ôn tập Chủ đề 4: từ Điện Biên Phủ đến Hội nghị Giơnevơ, nghệ thuật kết hợp đấu tranh quân sự và ngoại giao của Đảng.

## Bạn cần mở gì trước?

1. Dùng ngay `slides/01_Chuyen_sang_tro_choi_1920x1080.png` để kết thúc bài và chuyển trò chơi.
2. Gửi **toàn bộ thư mục này** cùng nội dung `00_GUI_CHO_CODING_AGENT.md` cho coding agent.
3. Xem thiết kế trong `preview/*.png`. Hình xem trước có ghi rõ trạng thái minh họa; mã QR thật chỉ sinh trong ứng dụng đang chạy.
4. MC đọc `docs/LUAT_VA_LOI_DAN_MC.md`. Kho 64 câu (24 gốc + 40 mới Q25–Q64), đáp án, giải thích và trang nguồn: `questions/QUESTION_BANK.md`.

## Đã có trong gói

- Bản chạy mẫu FastAPI + SQLite + SSE, giao diện HTML/CSS/JS riêng cho màn hình chiếu, MC và điện thoại.
- Năm tài khoản có sẵn `nhom1`, `nhom2`, `nhom3`, `nhom5`, `nhom6` (không có Nhóm 4 theo yêu cầu chủ dự án); mật khẩu riêng sinh ổn định theo secret ứng dụng. MC xem ở `/host`. Không có mật khẩu thật hay PAT được đóng gói.
- Năm QR thật theo địa chỉ đang chạy.
- MC điều hành trọn bộ: tạm dừng/tiếp tục đồng hồ 15 giây (điểm tie-break chỉ tính thời gian thật), cộng nhanh +1…+4, đặt lại tổng điểm bằng tay (có chống ghi đè khi điểm vừa đổi), chốt đáp án 2 bước.
- Đúng/sai/hết giờ đều hiện **đáp án đúng + giải thích riêng của câu + trang nguồn** trên cả `/screen` và `/host`, giữ đến khi MC chuyển vòng.
- Phím `K` bật/tắt toàn màn hình trên mọi trang (kèm nút bấm); `/host` dùng tốt trên điện thoại 360–430px.
- Quốc ca MP3 gốc phát lặp trên điện thoại đã vào nhóm (`/play`), có nút Tắt/Bật tiếng; trình duyệt có thể chặn tự phát có tiếng — khi đó hiện nút “Chạm để bật nhạc”. Quét QR là vào thẳng tài khoản nhóm — quét lúc nào cũng được, một nhóm vào bao nhiêu điện thoại cũng được (giữa trận quét vẫn kịp). MC có thể thu hồi/cấp lại (đá mọi thiết bị của nhóm + đổi mã QR).
- Kho tác giả **64 câu, 16 câu/mức** (24 gốc + 40 mới Q25–Q64, kèm giải thích từng câu). Trận vẫn 8 câu, 2 câu/mức rút từ **bộ bài xáo theo mức** trên server: 8 trận liên tiếp không lặp câu, hết chu kỳ tự xáo lại (ưu tiên tránh câu vừa chơi). Refresh, mở tab, quét muộn không đổi câu trận đang chơi; Reset không xáo lại bộ bài.
- Slide PNG 1920×1080; tranh nền PNG; huy hiệu SVG/PNG trong suốt; nhạc `static/assets/quoc-ca-viet-nam.mp3` (bản gốc 2.221.915 byte của chủ dự án); bộ màu, phông có giấy phép, ảnh giao diện; prompt bổ sung đồ họa.
- `render.yaml`, CI, bài kiểm tra, rules và skill riêng của dự án.

## Chạy tại máy để tập

Yêu cầu Python 3.12+. Từ thư mục gốc:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export HOST_PIN='ma-mc-ban-tu-chon'
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log
```

PowerShell: `.venv\Scripts\Activate.ps1`, rồi `$env:HOST_PIN='ma-mc-ban-tu-chon'` thay cho lệnh `export`.

- MC: `http://localhost:8000/host` → nhập HOST_PIN.
- Màn chiếu: `http://localhost:8000/screen` trong **cùng trình duyệt đã đăng nhập MC** để hiện QR. Mở cửa sổ riêng, kéo sang máy chiếu.
- Điện thoại: quét QR. Khi chơi LAN, đặt `PUBLIC_BASE_URL=http://DIA_CHI_IP_LAPTOP:8000` trước khi chạy; điện thoại và laptop cùng Wi-Fi/hotspot. `localhost` trên điện thoại không trỏ về laptop. Cần mở cổng 8000 qua tường lửa của máy.
- Bấm nút toàn màn hình hoặc dùng F11 trên máy tính. Trình duyệt không cho tự vào fullscreen khi chưa có thao tác người dùng.
- Không cần CDN, Google Fonts hay tài nguyên internet bên ngoài sau khi đã cài dependencies. Chơi LAN vẫn cần kết nối nội bộ; thiết bị hoàn toàn mất mạng không thể tranh quyền.

## Nhịp chơi mặc định (cập nhật 18/10/2026)

MC bốc vé và lập kho → công bố vé ưu tiên → mở nút (**không có đồng hồ**, ai được server ghi nhận trước là thắng) → MC chọn mức còn câu trên bảng điều khiển → câu chiếu lên máy chiếu, MC đọc câu rồi bấm “Bắt đầu 15 giây” → thí sinh trả lời **miệng**, MC chốt A/B/C/D thay nhóm trên máy tính → hiện giải thích → MC chuyển vòng. Đúng cộng 1/2/3/4; sai hoặc hết giờ được 0; không trừ điểm, không cướp đáp án. Điện thoại chỉ hiện nút tranh quyền, không hiện câu hỏi. Ước tính 4–6 phút, chưa tính quét QR và trao quà; không phải cam kết thời lượng cứng.

**Điểm có thể bằng; hạng luôn khác.** Thứ tự: điểm giảm dần → số đúng giảm dần → tổng thời gian trả lời đúng tăng dần → vé ưu tiên 1…5 tăng dần, bốc công khai trước khi chơi. Vé khác nhau bảo đảm thứ tự toàn phần ngay cả khi năm nhóm đều 0 điểm. Luật không bảo đảm nhóm nào cũng giành được lượt vì đây là cơ chế tranh quyền.

## Render và GitHub

`render.yaml` cấu hình một Python web service ở Singapore trên **Render Free**, một instance, một worker; SQLite nằm trong `DATA_DIR=/tmp/dau-an-1954` trên filesystem tạm của service. **Điểm, phiên đăng nhập và tiến độ mất khi service restart, redeploy hoặc ngủ** — chủ dự án đã chấp nhận cho buổi thuyết trình 19/10/2026; trong lúc service đang chạy, mở lại/refresh trang vẫn đọc đúng dữ liệu SQLite hiện có. Không dùng static hosting/GitHub Pages để thay backend, không thêm database ngoài hay cron né ngủ. Chi tiết ở `docs/DEPLOY_RENDER.md`.

## Vận hành buổi chơi trên Render Free

- Trước giờ chơi 5–10 phút: mở trang game để service khởi động, đăng nhập MC tại `/host`, mở `/screen`, thử sáu đại diện quét QR.
- Sau khi thử, bấm "Đặt lại trận" để trận chính thức sạch; đọc lại vé ưu tiên được bốc mới công khai.
- Trong trận: giữ tab MC và màn chiếu mở; không deploy, không reset thủ công. Mở tab không ngăn được mọi lần restart của nền tảng; nếu service khởi động lại giữa trận, đặt lại trận mới.
- Khi hiện xếp hạng cuối, MC chụp/lưu kết quả ngay trước khi đóng trang.
- Không tạo cron, bot hay dịch vụ ping bên ngoài để né cơ chế ngủ Free; không cần thêm hệ thống chống ngủ cho một buổi chơi ngắn.

## Kiểm tra

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Đã kiểm tra luật lõi, cạnh tranh bấm nút, giới hạn giờ, dữ liệu câu hỏi và API. Đây là bản tham chiếu chạy được, chưa có báo cáo kiểm thử trên Render thực tế; coding agent phải kiểm tra lại sau khi deploy và thử sáu điện thoại thật trước giờ trình bày.

## Xem bản thiết kế tĩnh

```bash
python -m http.server 8765 --bind 127.0.0.1
```

Mở `/preview/index.html`, thêm `?view=lobby`, `?view=phone` hoặc `?view=results` để xem các trạng thái. Đây chỉ là bản minh họa. Bản chơi dùng uvicorn như ở trên.
