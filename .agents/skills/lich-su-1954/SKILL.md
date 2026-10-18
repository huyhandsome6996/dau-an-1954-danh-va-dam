---
name: lich-su-1954
description: Hoàn thiện hoặc kiểm tra trò chơi Dấu ấn 1954 về Điện Biên Phủ và Giơnevơ. Dùng khi sửa câu hỏi lịch sử, luật tranh quyền, xếp hạng, giao diện hoặc triển khai dự án này từ gói bàn giao.
---

# Dấu ấn 1954

Đọc `AGENTS.md`, `00_GUI_CHO_CODING_AGENT.md`, `docs/LUAT_VA_LOI_DAN_MC.md` tại gốc dự án trước khi thay đổi luật.

- Đối chiếu `questions/bank.json` với `docs/NGUON_VA_DOI_CHIEU.md` khi sửa câu hỏi; giữ số trang và mục lời dẫn. Đánh dấu rõ câu vận dụng, không biến suy luận thành trích dẫn giáo trình.
- Giữ 5 nhóm (1, 2, 3, 5, 6 — không có Nhóm 4), 24 câu tác giả, 8 câu/trận (2/mức), nhãn Lục Địa, điểm 1–4. Tranh quyền không có đồng hồ; đồng hồ 15s chỉ chạy khi MC bấm “Bắt đầu” sau khi câu chiếu. Điện thoại chỉ có nút tranh quyền; MC chọn mức và chốt đáp án thay nhóm.
- Phân biệt đồng điểm với đồng hạng. Xếp bằng tuple có vé ưu tiên công khai duy nhất; không hứa điểm nguyên không bao giờ bằng.
- Kiểm tra giao dịch SQLite, phase, round, session và deadline trước mọi lệnh. Lưu trước khi phát snapshot. Chặn nộp lặp và không lộ answer key trước REVEAL.
- Dùng `docs/TECH_SPEC.md` khi sửa realtime/DSA; giữ một worker; SQLite trên filesystem tạm của Render Free (`DATA_DIR=/tmp/dau-an-1954`) — chấp nhận mất dữ liệu khi restart/redeploy/ngủ, không thêm disk/database ngoài. Không tối ưu bằng cấu trúc phức tạp không cần cho 6 nhóm.
- Dùng `docs/DESIGN.md` và ảnh preview khi sửa UI. Giữ be giấy, đỏ trầm, nét vẽ tay; kiểm tra câu dài và màn điện thoại.
- Chạy `python -m pytest -q`; bổ sung kiểm tra có ý nghĩa cho lỗi đã sửa. Kiểm tra API thật và sáu browser contexts trước khi bàn giao.
- Theo `docs/DEPLOY_RENDER.md` để tạo repo mới và deploy Blueprint bằng quyền sẵn có. Không hỏi lại PAT, không in token, không tự nhận đã có quyền Render chỉ vì có PAT GitHub.
- Hoàn tất `docs/ACCEPTANCE.md`; báo riêng local verification, push, deploy và thử mạng lớp.
