# HƯỚNG DẪN MC — "Cách điều khiển trò chơi" (1 trang)

> In trang này ra hoặc mở trên điện thoại của MC. Trò chơi: **Đường lên đỉnh 12/2**.

## 10 phút trước giờ chơi — checklist

1. **Đánh thức service** (nếu chơi trên Render): mở `https://dau-an-1954.onrender.com/` ngay bây giờ. Free tier ngủ ~15 phút không ai mở — lần mở đầu chậm 30–60 giây là bình thường. Mở xong để tab `/host` và `/screen` luôn mở đến hết giờ.
2. Mở `/screen` trên máy chiếu, bấm **Toàn màn hình** (nút góc phải hoặc phím `K`).
3. Mở `/host` trên điện thoại/laptop của MC, nhập **mã MC** (HOST_PIN đã cấu hình).
4. Gọi 4 bạn đại diện quét **4 mã QR** trên màn chiếu. Xem cột "đã vào" sáng đủ 4 đội.
5. Thử nhanh: **Mở chuông** → cho 1 đội bấm giành quyền → chọn chủ đề giúp đội đó → chọn mức → câu chiếu → chấm Đúng → CHỐT lượt. Ổn thì bấm **"Đặt lại trận"** (góc phải trên) để trận thật sạch.
6. (Khuyến nghị) Bấm **"Xuất state"** trước giờ chơi để có file dự phòng trắng.

## Điều khiển từng lượt (luồng mới: giành quyền TRƯỚC, chọn chủ đề SAU)

- Bấm **"MỞ CHUÔNG"** — các đội giành nhau bấm trên điện thoại (màn chiếu hiện "CHUÔNG ĐÃ MỞ!").
- Đội bấm nhanh nhất (server ghi nhận đầu tiên) giành quyền **chọn chủ đề** — màn chiếu hiện to tên đội; bạn bấm giúp ở panel "Chọn chủ đề".
- Tiếp theo **chọn mức độ** (10→40 điểm). Chọn xong câu chiếu ngay và **đồng hồ chạy liền** (15/20/30/40s) — đội phải trả lời trong thời gian đó.
- Nghe đội trả lời **miệng** → bấm **ĐÚNG** (+điểm) hoặc **SAI**:
  - *SAI*: bấm **"Mở lại chuông (lượt bấm mới)"** — đội khác giành quyền và được chọn chủ đề/mức mới, hoặc **"Hiện đáp án"** để kết thúc lượt.
  - *Đúng*: điểm tự bay vào bảng điểm ở dải dưới màn chiếu.
- **Đồng hồ**: hết giờ tự hiện đáp án (không ai có điểm). Tạm dừng / tiếp tục / đặt lại đồng hồ đều có nút.
- **Sửa điểm tay**: panel "Điểm số" — ±5/±10 hoặc nhập tổng mới; nhầm thì bấm **"Hoàn tác"** (hoàn tác 1 thao tác điểm gần nhất).
- **Bỏ câu**: nút "Bỏ câu này" trả câu về bộ bài (hỏi lại được), đội vẫn giữ quyền chọn chủ đề/mức khác.
- Sau mỗi lượt bấm **"CHỐT — SANG LƯỢT MỚI"** rồi tiếp tục bằng **"MỞ CHUÔNG"**.

## Sự cố thường gặp

| Sự cố | Xử lý |
|---|---|
| Điện thoại mất kết nối / refresh | Quét lại QR của đội — vào lại ngay, đội không mất điểm. |
| Một đội vào nhiều điện thoại | Ổn — thiết bị nào bấm trước tính thiết bị đó. |
| Muốn "đá" thiết bị của đội | `/host` → panel "Các đội" → "Thu hồi & cấp lại QR" (QR đội đó đổi mới). |
| Service Render restart giữa trận | Điểm có thể mất → **"Nhập state"** file JSON đã xuất trước đó; nếu chưa từng xuất, chịu thua và chơi trận mới (điểm về 0 là công bằng nhất). |
| Bấm nhầm "Đặt lại trận" | Bấm 1 lần là reset tất luôn (điểm về 0, về sảnh chờ) — cẩn thận, không có hoàn tác cho lệnh này. |
| Mất Wi-Fi lớp | Trò chơi không chơi được khi mất mạng — dùng hotspot điện thoại là phương án dự phòng. |

## Quy tắc chấm nhanh

- Chỉ đội **được server ghi nhận đầu tiên** mới có quyền; tranh cãi "tôi bấm trước" không có giá trị — màn hình MC hiển thị thứ tự do server quyết định.
- Với câu **tự luận ngắn (short)**: so giọng đọc với "ĐÁP ÁN" trong panel MC (chỉ MC thấy). Ưng suất chấp nhận gần đúng nếu đúng bản chất — MC quyết định, trò chơi chỉ ghi Đúng/Sai.
- Giải thích từng câu nằm sẵn trong panel MC — đọc to cho lớp sau khi chốt.

## Cài đặt nhanh (panel "Cài đặt luật")

- **Trừ điểm khi trả lời sai**: bật/tắt + số điểm trừ (mặc định tắt).
- **Nút "mở lại chuông" sau khi sai**: tắt nếu lớp muốn "sai là mất lượt".
- **Khóa 1 giây với đội bấm sớm**: mặc định TẮT — bấm sớm chỉ bị bỏ qua, không phạt.
