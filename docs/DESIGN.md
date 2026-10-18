# Thiết kế giao diện và tài nguyên

## Chủ đề

“Dấu ấn 1954 — Đánh và Đàm”: giấy ngà, tranh vẽ tay, nắng vàng, ruộng lúa, người đưa tin và hình ảnh hội nghị. Vui từ phản xạ và cách dẫn của MC; không biếm họa lãnh tụ, không dùng âm thanh súng đạn hay ăn mừng khi người khác sai.

| Token | Giá trị | Vai trò |
|---|---|---|
| cream | #F5EEDF | Nền giấy |
| paper | #FFFAF0 | Thẻ câu hỏi/đáp án |
| ink | #302F27 | Chữ chính |
| red | #A42E32 | Tiêu đề, nút giành quyền |
| gold | #BD8E40 | Viền, đồng hồ, hạng đầu |
| olive | #48604B | Kết nối, trả lời đúng |
| line | #D5C5AB | Viền nhẹ |

Phông: DejaVu Serif Bold cho tiêu đề; DejaVu Sans Regular/Bold cho nội dung; đủ dấu tiếng Việt, tải cục bộ. Có thể thay bằng Be Vietnam Pro + Noto Serif nếu được cấp font cục bộ có giấy phép và kiểm tra lại line-height. Không phụ thuộc Google Fonts ở lớp.

## Các màn hình

1. `/`: bìa giới thiệu, tranh Việt Nam bên phải, tên game bên trái, số 06/04/15s và lối vào host/screen/play.
2. `/screen` lobby: 6 thẻ QR nhìn rõ, màu nhóm chỉ làm điểm nhấn, hướng dẫn 3 bước và 4 mức. QR thật cần host đăng nhập cùng trình duyệt. Không chiếu bảng mật khẩu host.
3. `/screen` câu hỏi: nội dung bên trái khoảng 80%, scoreboard bên phải; vòng/mức/điểm ở đầu; timer 15s; ABCD 2×2. Đúng/sai có chữ và màu, không chỉ dựa màu.
4. `/play`: màn điện thoại đơn giản, nút tranh quyền tròn lớn, vai trò nhóm rõ. Khi giữ quyền mới hiện chọn mức/đáp án tương tác. Câu dài phải cuộn được, không che nút bằng thanh nổi.
5. `/host`: bắt đầu, mở vòng, phân quyền khi không ai bấm, cấp lại đại diện; thông tin riêng không đặt trên máy chiếu. Reset cần xác nhận thao tác để tránh bấm nhầm.
6. Kết quả: đủ sáu hàng, hạng đầu có nền vàng nhạt; cột điểm/số đúng/tổng giờ đúng/vé đủ minh bạch.

## Animation và accessibility

- Trạng thái đổi dùng chuyển động nhẹ 150–250 ms nếu bổ sung; không xoay/lật toàn trang, không nhấp nháy đỏ.
- Nút bấm tối thiểu 48 px, buzzer khoảng 250 px trên điện thoại.
- Đếm ngược là chữ thật, không đặt text bên trong tranh.
- Không tự phát nhạc nền. Nếu thêm âm hiệu ngắn, cần nút bật âm sau tương tác người dùng; vẫn chơi được khi tắt âm.
- Hỗ trợ focus/keyboard và prefers-reduced-motion. Không chặn F11/Esc.
- Không làm giả QR, số online, latency, thắng/thua trong production. Preview có nhãn minh họa rõ.

## Asset map

- `slides/01_Chuyen_sang_tro_choi_1920x1080.png`: đưa ngay vào Canva.
- `slides/transition.html`: nguồn bố cục để đổi chữ và xuất lại.
- `static/assets/hero-1954.png`: key art 16:9 không chữ, AI tạo cho dự án này.
- `static/assets/team-1`…`team-6`: huy hiệu SVG gốc + PNG trong suốt, đánh số rõ.
- `static/assets/star.svg`: icon ngôi sao trang trí; không tự nhận là logo chính thức của cơ quan nào.
- `static/assets/paper.svg`: texture giấy nhẹ.
- `static/assets/*.ttf`: font local; giấy phép ở `docs/FONT_LICENSE.txt`.
- `preview/*.png`: ảnh giao diện để coding agent đối chiếu, không phải ảnh chụp người dùng.

## Bố cục slide chuyển trò chơi

Khung 1920×1080, chữ trái, minh họa phải. Có lời cảm ơn, tên game, thông điệp chuyển hoạt động và ba con số 6 nhóm/4 mức/15s; không chép lại toàn bộ kết luận lịch sử. Không đặt QR giả lên slide tĩnh; QR thuộc phòng chơi chạy thật.
