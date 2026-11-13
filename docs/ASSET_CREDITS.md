# Nguồn tài sản & giấy phép

## Font (tự host trong `static/fonts/`, tải từ Google Fonts, giấy phép SIL Open Font License 1.1)

| Font | Dùng cho |
|---|---|
| Bricolage Grotesque (700, 800) | Tiêu đề "sticker" |
| Be Vietnam Pro (400, 700, 800) | Toàn bộ chữ thân (hỗ trợ tiếng Việt đầy đủ) |
| JetBrains Mono (400, 700) | Nhãn, mã câu, con số đồng hồ |
| Lora (italic 500, 600) | Câu hỏi chủ đề Ngữ văn (nét chữ serif) |

Bản OFL: https://openfontlicense.org . File `@font-face` sinh bởi `scripts/fetch_fonts.py` (subset latin + vietnamese, `font-display: swap`, trang vẫn đẹp nếu font không nạp được).

## Icon & họa tiết

- Toàn bộ icon là **inline SVG** vẽ theo phong cách Lucide (stroke 2, đầu nét tròn) — viết tay trong `static/app.js`, không dùng thư viện chạy client.
- Họa tiết nền theo chủ đề (trống đồng, lục giác benzen, mưa nhị phân, giấy dó, cân xong–đồng xu) là **CSS data-URI SVG** trong `static/style.css` — nhẹ, không tải ảnh.

## Font/ảnh cũ (trò chơi 1954)

Đã chuyển hết sang `data/legacy/assets-1954/` (font Body/Title, tranh hero, nhạc quốc ca, huy hiệu nhóm) và `data/legacy/preview-1954/` — không còn được tham chiếu bởi UI mới, chỉ lưu hồ sơ.

## QR

Mã QR sinh bằng thư viện Python `qrcode` (BSD) dưới dạng SVG tại `/api/qr/{team}.svg` — nội dung là link `/play?team=&code=` của từng đội.
