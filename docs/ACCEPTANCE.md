# Checklist nghiệm thu

Đánh dấu PASS chỉ khi đã làm thật. Gói ban đầu có kiểm tra local; các bước Render và năm điện thoại thật còn dành cho coding agent/người tổ chức.

## Luật và dữ liệu

- [ ] Có 5 nhóm (1, 2, 3, 5, 6 — không có Nhóm 4), 5 QR, 5 vé ưu tiên khác nhau và công khai trước vòng đầu.
- [ ] 24 câu = 6/mức, 4 đáp án, một đáp án đúng, giải thích + trang nguồn + mục lời dẫn.
- [ ] Trận chỉ chọn 8 câu = 2/mức, không lặp, hết kho thì hiện kết quả.
- [ ] 1/2/3/4 điểm; sai và timeout=0; không steal.
- [ ] Thứ hạng 1…5 duy nhất kể cả 5 nhóm đều 0 điểm hoặc bằng mọi tiêu chí trước vé.

## Concurrency và thời gian

- [ ] Năm buzz gần đồng thời chỉ một winner và một event thắng; mở nút không có đồng hồ.
- [ ] Buzz trước mở nút, buzz lặp, yêu cầu round cũ đều không được tính.
- [ ] Điện thoại không hiển thị câu hỏi/đáp án và không gửi được pick/answer; MC chọn mức và chốt đáp án thay winner.
- [ ] Không có đồng hồ chọn mức; đồng hồ câu 15s chỉ chạy sau khi MC bấm “Bắt đầu”; request đúng lúc deadline bị từ chối, dù tick chưa chạy.
- [ ] Chấm một lần, replay request không nhân điểm.
- [ ] Không ai bấm: mở lại/phân quyền mà chưa tiêu hao câu.
- [ ] Refresh/restart vẫn giữ phase, winner, câu còn lại, điểm, vé; câu quá hạn được xử lý.

## Auth và câu hỏi

- [ ] Quét QR thật vào đúng nhóm/domain, mọi pha trận (giữa vòng chơi vẫn vào được); nhiều thiết bị cùng nhóm vào OK; thiết bị đổi nhóm thì nhả nhóm cũ; máy MC quét QR bị chặn 409; sau khi MC "cấp lại", mã QR cũ hết hiệu lực.
- [ ] Cấp lại thu hồi phiên cũ và QR cũ; điểm không mất.
- [ ] Non-host không xem password/QR API riêng và không điều hành trận.
- [ ] Answer key không nằm ở static hoặc payload trước REVEAL.
- [ ] Input sai kiểu/phạm vi trả 4xx, không stacktrace500.
- [ ] Không commit PAT, HOST_PIN, APP_SECRET, DB, cookie hoặc QR invitation token.

## Giao diện

- [ ] 1920×1080, 1366×768, 390×844, 360×800; chữ dài nhất không tràn.
- [ ] Buzzer đủ lớn, không double tap, không cần zoom điện thoại.
- [ ] Mất SSE báo nối lại và khóa hành động; nối lại thấy state thật.
- [ ] Fullscreen sau click, Esc/F11 hoạt động theo trình duyệt; không giả hứa tự bật.
- [ ] Không phụ thuộc CDN/font ngoài; ảnh nhẹ đủ dùng, text là HTML thật.
- [ ] Preview minh họa không bị lẫn vào phòng chơi production.

## Render và vận hành

- [ ] Repo GitHub mới riêng, URL bàn giao đúng.
- [ ] Blueprint được validate bằng công cụ Render/schema hiện hành.
- [ ] Một instance, một worker; SQLite trong `DATA_DIR` tạm của Render Free; không còn disk hay tài nguyên trả phí nào của game.
- [ ] HEALTH và SSE chạy HTTPS, QR dùng domain Render thật.
- [ ] Chơi thử 8 câu trên bản triển khai; hiểu rằng restart/redeploy/ngủ sẽ làm mất dữ liệu tạm (Render Free — đã chấp nhận), refresh trong tiến trình đang chạy không mất điểm.
- [ ] Thử đủ năm điện thoại trên mạng lớp hoặc chuẩn bị LAN fallback.
- [ ] Bàn giao mã MC riêng tư, hướng dẫn chạy, link host/screen/play và báo cáo trạng thái rõ.
