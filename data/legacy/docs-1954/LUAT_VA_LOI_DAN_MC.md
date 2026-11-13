# Luật và lời dẫn MC

> Cập nhật 18/10/2026 theo yêu cầu chủ dự án: 5 nhóm (không có Nhóm 4); điện thoại chỉ có nút tranh quyền; MC chọn mức, bấm bắt đầu đồng hồ 15 giây và chốt đáp án thay thí sinh; tranh quyền không có đồng hồ.

## Chuyển bài sang trò chơi — 15 giây

“Phần trình bày của nhóm em xin khép lại tại đây. Còn kiến thức đã kịp ‘tập kết’ về đâu, xin mời năm nhóm kiểm chứng qua **Dấu ấn 1954 — Đánh và Đàm**! Bạn nào cầm điện thoại thì quét mã QR của nhóm mình — quét là vào tài khoản nhóm ngay, lúc nào cũng được, nhóm nào vào nhiều điện thoại cũng được.”

## Phổ biến luật — khoảng 30 giây

“Có 8 câu chính thức. Điện thoại của đại diện chỉ có một việc: bấm giành quyền khi mình mở nút. Ai được máy chủ ghi nhận trước là thắng — không có đồng hồ, nhanh tay thì được. Sau đó mình chọn mức độ cho nhóm trên máy tính: Dễ, Bình thường, Khó, Lục Địa tương ứng 1, 2, 3, 4 điểm. Câu hỏi hiện lên máy chiếu; khi cả lớp đọc xong, mình bấm ‘Bắt đầu 15 giây’ — từ lúc đó nhóm có 15 giây bàn bạc và trả lời miệng. Mình sẽ chốt đáp án A, B, C, D thay nhóm trên máy tính; chốt là không đổi. Đúng cộng điểm, sai hoặc hết giờ thì 0, không cướp đáp án. Hết 8 câu, chúng ta trao quà theo thứ hạng.”

“Nếu bằng điểm: xét số câu đúng, rồi tổng thời gian trả lời đúng, cuối cùng là vé ưu tiên bốc công khai ngay bây giờ. Vé khác nhau nên chắc chắn có đủ năm hạng. Nhanh tay có quyền — chắc kiến thức mới có điểm!”

## Bảng luật chốt

| Tình huống | Xử lý |
|---|---|
| 5 nhóm tham gia | Nhóm 1, 2, 3, 5, 6 — không có Nhóm 4; mỗi nhóm một tài khoản, vào được từ bao nhiêu điện thoại cũng được |
| Kho tác giả | 24 câu; mỗi mức 6 câu, có đáp án và giải thích |
| Kho của một trận | Chọn 2 câu/mức = 8 câu; hết 8 câu thì kết thúc |
| Nút tranh quyền | Không giới hạn thời gian; server chấp nhận yêu cầu hợp lệ đầu tiên thắng |
| Bấm sớm hoặc spam | Không tạo quyền, không nhân đôi lượt |
| Chọn mức | MC chọn trên bảng điều khiển; máy chiếu đồng thời hiện bảng 4 mức còn câu; không có đồng hồ chọn mức |
| Câu hiện | Câu chiếu lên máy chiếu ngay sau khi chọn mức; đồng hồ 15 giây CHỈ chạy khi MC bấm “Bắt đầu” |
| Trả lời | Thí sinh trả lời miệng; điện thoại không dùng để trả lời |
| Chốt đáp án | MC bấm A/B/C/D thay nhóm (bấm lần nữa để xác nhận); chốt là không đổi |
| Trả lời đúng | +1/+2/+3/+4 theo mức đã chọn |
| Sai / quá giờ | 0; không trừ điểm, không có cướp câu |
| Không ai bấm | MC chờ hoặc bấm “Phân quyền” cho một nhóm; chưa tiêu hao câu |
| Cần thêm giờ suy nghĩ | MC “Tạm dừng” đồng hồ; “Tiếp tục” chạy đúng phần còn lại, không cấp lại 15 giây |
| Điểm cần chỉnh tay | Mục “Điều chỉnh điểm” trên `/host`: cộng nhanh hoặc đặt tổng; không đổi số câu đúng |
| Mức đã hết | Khóa mức đó; không bốc lặp, không đổi điểm câu |
| Mất mạng | Điện thoại khóa nút, tự nối lại; đồng hồ server vẫn chạy sau khi bắt đầu |
| Đổi điện thoại | MC “Cấp lại”, làm mất hiệu lực thiết bị/QR cũ, không mất điểm |
| Đồng điểm | Điểm ↓ → số đúng ↓ → tổng giờ đúng ↑ → vé ưu tiên ↑ |

**Giới hạn thực tế:** tranh quyền tính tại server, độ trễ mạng có ảnh hưởng. Không có cách bảo đảm người chạm sớm nhất ngoài đời luôn đến server trước. Nên cùng Wi-Fi ổn định, không mở VPN và thử nút với đủ 5 đại diện trước giờ chơi. Chỉ quét mã của nhóm mình; đây là trò chơi lớp học có MC giám sát.

## Nhịp điều hành

1. Chuẩn bị trước: mở `/host`, rồi `/screen` cùng trình duyệt; bật máy chiếu, tăng zoom nếu cần, thử nút toàn màn hình. Năm đại diện quét QR, MC kiểm tra đủ năm tài khoản đã nhận.
2. Bấm “Bốc vé & lập kho”. Đọc vé ưu tiên; thứ tự nhỏ hơn được ưu tiên cuối cùng nếu các tiêu chí trước vẫn bằng.
3. Bấm “Mở nút”. Nói ngắn: “Vòng một — sẵn sàng!” Nút mở cho đến khi có nhóm bấm.
4. Khi có winner: “Nhóm X có quyền!” — MC bấm một mức còn câu trên bảng điều khiển; câu hiện ngay trên máy chiếu.
5. MC đọc câu cho lớp (chưa có đồng hồ). Đọc xong bấm “▶ Bắt đầu đếm 15 giây”; cả nhóm bàn to, MC nghe và bấm đáp án của nhóm — bấm lần nữa để chốt. Cần thêm thời gian thì bấm “⏸ Tạm dừng” (đóng băng đúng số giây còn lại, có nhãn “ĐÃ TẠM DỪNG” trên máy chiếu), bấm “▶ Tiếp tục” để chạy nốt; đang pause vẫn chốt đáp án được. Điểm tie-break chỉ tính thời gian đồng hồ thật chạy.
6. Reveal: đúng/sai/hết giờ đều hiện “Đáp án đúng: X — nội dung”, khối **Giải thích** và trang nguồn trên máy chiếu lẫn bảng điều khiển; MC đọc phần này cho lớp rồi mới chuyển vòng. Câu sai: “Chưa đúng, mình xem lại điểm này nhé.” Tránh trêu người trả lời.
7. Điểm sai sót muốn chỉnh tay: mục **“Điều chỉnh điểm”** ở `/host` — cộng nhanh +1…+4, hoặc nhập “Tổng điểm” rồi bấm Lưu (nhập 3 là thành 3 điểm, nhập 0 hợp lệ). Sửa được cả sau khi trận kết thúc, không đụng số câu đúng/thời gian.
8. Toàn màn hình: bấm nút trên góc hoặc phím `K` (không ăn khi đang gõ form). Nhạc quốc ca phát lặp trên điện thoại đã vào nhóm; nếu trình duyệt chặn tự phát có tiếng, thí sinh bấm nút “♪ Chạm để bật nhạc”.
7. Sau câu thứ tám: bấm “Xem xếp hạng”. Đọc hạng 3 → 2 → 1 để tạo nhịp; các nhóm còn lại nhận lời cảm ơn/phần quà theo quỹ của lớp. **Chụp màn hình xếp hạng ngay trước khi đóng tab.**

## Lời bình ngắn, vừa vui vừa nghiêm túc

- Giành quyền: “Nút đã nhanh, bây giờ xem kiến thức có theo kịp không nhé!”
- Chọn Lục Địa: “Bốn điểm đang chờ — bản lĩnh đi cùng đáp án!”
- Câu về Giơnevơ: “Bàn đàm phán không tự có đáp án; nhóm mình cũng phải chọn cho chắc.”
- Kết thúc: “Quà có thứ hạng, còn lịch sử là điều cả lớp cùng mang về. Xin cảm ơn năm nhóm!”

## Lịch dự kiến

- Quét QR và luật: 1–2 phút, nên làm một phần trước khi chuyển bài nếu có thể.
- 8 câu: thường khoảng 4–6 phút với lời bình ngắn, tối đa lý thuyết có thể dài hơn nếu MC chờ/đọc lâu.
- Xếp hạng/trao quà: khoảng 1 phút.

Nếu giảng viên tính cả game trong giới hạn 15 phút, cần rút ngắn phần nói hoặc xin bố trí game ngoài phần trình bày; không giả định rằng 15 phút thuyết trình còn dư 6 phút chơi.
