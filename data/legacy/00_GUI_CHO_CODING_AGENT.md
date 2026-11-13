> **CẬP NHẬT 18/10/2026 — LUẬT CHƠI MỚI THEO CHỦ DỰ ÁN (ưu tiên hơn các mục dưới đây):**
> 1. 5 nhóm: Nhóm 1, 2, 3, 5, 6 — **không có Nhóm 4**. Mọi chỗ nói "6 nhóm/sáu nhóm" được hiểu theo 5 nhóm này.
> 2. Tranh quyền **không có đồng hồ 8 giây**: nút mở đến khi có nhóm bấm; yêu cầu hợp lệ đầu tiên tại server thắng. Trạng thái NO_BUZZ bỏ.
> 3. **Điện thoại chỉ hiện nút tranh quyền** — không hiện câu hỏi, không hiện đáp án, không gửi pick/answer.
> 4. **MC kiêm admin chọn mức** trên bảng điều khiển (không có 6 giây chọn mức, không tự chọn thay).
> 5. Câu chiếu lên máy chiếu ngay sau khi chọn mức; **đồng hồ 15 giây chỉ chạy khi MC bấm "Bắt đầu"**.
> 6. **Thí sinh trả lời miệng; MC chốt đáp án A/B/C/D thay nhóm** trên máy tính (bấm lần nữa để xác nhận). Hết giờ sau khi bắt đầu = 0 điểm.
> Các mục C.3–C.11, D và những chỗ tương tự dưới đây giữ nguyên tinh thần: server là trọng tài, chấm một lần, không lộ đáp án, vé ưu tiên bảo đảm thứ hạng.

# PROMPT BÀN GIAO — đọc và thực hiện trọn gói

Bạn là coding agent nhận cả thư mục `Dau_An_1954`. Hãy hoàn thiện, kiểm tra và triển khai sản phẩm trò chơi lớp học **DẤU ẤN 1954 — ĐÁNH VÀ ĐÀM**, không chỉ trình bày kế hoạch. Tôi đã cấp PAT GitHub cho bạn trong môi trường/cuộc trò chuyện của bạn: dùng thông tin đã cấp, không hỏi lại PAT, không nhét token vào repo, URL remote hiển thị hay log. Tạo **repo GitHub mới riêng** cho dự án; deploy backend thật lên **Render bằng Blueprint**, không dùng GitHub Pages. Tôi muốn dùng thật trong lớp, 6 nhóm cùng tranh nút trên điện thoại, máy chiếu hiển thị câu hỏi, MC điều hành.

## A. Đọc theo đúng thứ tự

1. `AGENTS.md`, `.agents/skills/lich-su-1954/SKILL.md`.
2. `README.md`, `docs/LUAT_VA_LOI_DAN_MC.md`.
3. `docs/DESIGN.md`, các ảnh `preview/*.png`, slide chuyển trò chơi trong `slides/`.
4. `docs/TECH_SPEC.md`, `docs/DEPLOY_RENDER.md`, `docs/ACCEPTANCE.md`.
5. `questions/bank.json`, `questions/QUESTION_BANK.md`, `docs/NGUON_VA_DOI_CHIEU.md`.
6. Đọc và chạy `app/`, `static/`, `tests/`, `render.yaml`. Đây là mã mẫu đã có kiểm tra; ưu tiên sửa thiếu sót cụ thể và hoàn thiện thay vì viết lại cả ứng dụng.

## B. Mục tiêu trải nghiệm

- Giao diện tiếng Việt, be giấy, đỏ trầm, vàng nhạt, xanh ô liu; có tranh vẽ tay Việt Nam, lịch sử Đảng, tự hào dân tộc. Vui vừa đủ, giản dị và trang nghiêm. Hình minh họa có tính nghệ thuật, không giả làm ảnh tư liệu.
- Giữ tài nguyên có sẵn, không thay tranh thật bằng emoji, không biến thành dashboard công nghệ neon. Huy hiệu nhóm dùng SVG/PNG có sẵn; số và nhãn phải rõ khi chiếu.
- Màn hình máy chiếu ưu tiên 1920×1080/1366×768; điện thoại từ 360 px; MC dùng laptop. Câu hỏi lớn, đáp án A/B/C/D dễ đọc, không quá nhiều chữ cùng lúc.
- Không ép tự động fullscreen. Có nút fullscreen sau thao tác người dùng, F11 là chức năng trình duyệt, Esc thoát API fullscreen.
- Tạo và kiểm tra ảnh chụp màn hình từ giao diện thật ở 1920×1080, 1366×768, 390×844; kiểm tra tràn chữ với câu dài nhất.

## C. Luật bắt buộc

1. Có đúng 6 nhóm, tên mặc định Nhóm 1…Nhóm 6, tài khoản `nhom1`…`nhom6`, 6 mật khẩu khác nhau và 6 QR theo domain thật. Không dùng QR minh họa hoặc localhost trong bản Render.
2. QR đăng nhập vào tài khoản được cấp. **Điều chỉnh 19/10/2026 theo chủ dự án: vào tự do** — quét lúc nào cũng được (mọi pha trận), một nhóm nhận nhiều thiết bị, thiết bị đổi nhóm thì tự nhả nhóm cũ; máy MC quét QR bị chặn để giữ phiên điều khiển. MC "cấp lại" vẫn đá mọi thiết bị của nhóm và đổi mã QR. Không bắt đăng ký email.
3. MC lập trận 8 câu: bốc không lặp **2 câu từ mỗi mức** trong kho 24 câu; thứ tự mức do nhóm giữ quyền chọn. 16 câu còn lại thuộc kho tác giả dự phòng, không kéo dài trận hiện tại.
4. MC mở nút; server chấp nhận hợp lệ đầu tiên được quyền. Đo bằng thứ tự xử lý/commit tại server, không tin thời điểm client gửi. Không hứa khử được độ trễ mạng.
5. Nhóm thắng chọn Dễ/Bình thường/Khó/Lục Địa = 1/2/3/4 điểm, chỉ mức còn câu mới chọn được. Có 6 giây chọn, hết giờ tự chọn mức thấp nhất còn câu.
6. Câu trắc nghiệm hiện sau khi chọn; thời hạn server 15 giây bắt đầu lúc mở câu. Chỉ nhóm giữ quyền được nộp một trong A/B/C/D; chọn là chốt, không đổi. Đúng cộng điểm, sai/hết giờ 0; không cướp đáp án, không trừ điểm.
7. Đồng hồ UI chỉ để hiển thị. Yêu cầu đến server tại hoặc sau deadline bị từ chối, kể cả tác vụ timer chưa chạy. Lệnh cũ/nhấn lặp không được tính sang vòng mới.
8. Sau đáp án hiện giải thích và nguồn giáo trình; MC chủ động chuyển vòng. Hết kho 8 câu mới hiện kết quả. Có thể bấm “Xem xếp hạng” sau câu cuối cho MC có thời gian đọc giải thích.
9. Nút không ai bấm sau 8 giây: không tiêu hao câu; MC mở lại hoặc phân quyền cho một nhóm.
10. **Không hứa không có đồng điểm số học.** Bảo đảm 6 thứ hạng duy nhất theo tuple: score DESC, correct_count DESC, total_correct_elapsed_ms ASC, unique_priority_ticket ASC. Sáu vé 1…6 được xáo công khai lúc lập trận, không đổi giữa trận, hiển thị trong phòng chờ và kết quả. Không tự cộng điểm thập phân, không thêm vòng phụ.
11. Không bảo đảm nhóm nào cũng có lượt. Đây là game tranh quyền; không thay luật bằng quay vòng nếu chưa được yêu cầu.
12. Nhịp mục tiêu 4–6 phút cho 8 câu, ngoài thời gian vào phòng/trao quà. Không nhồi 24 câu vào trận mặc định.

## D. Backend, DSA, SQLite

- Giữ FastAPI, SQLite WAL, SSE hoặc thay bằng WebSocket chỉ khi có lý do rõ; không được biến thành frontend giả nhiều người chơi bằng localStorage.
- SQLite nằm trên filesystem tạm của Render Free (`DATA_DIR=/tmp/dau-an-1954`, cập nhật 18/10/2026 theo quyết định chủ dự án): chấp nhận mất phiên, điểm, tiến độ khi service restart/redeploy/ngủ. Chạy một instance, một worker. Không bật autoscale, không nhiều workers trên state/broker nội bộ, không thêm database ngoài hay cron né ngủ.
- Dùng khóa trong process + `BEGIN IMMEDIATE`; đọc trạng thái, kiểm tra phase/round/deadline, chọn winner, ghi audit và lưu trạng thái trong một giao dịch. Chỉ báo thành công sau commit.
- State machine rõ ràng; command cần round hiện tại, kiểm tra quyền từ session server. Không lấy team_id do client tự khai để chấm điểm.
- Lưu điểm, vé, bộ câu đã chọn/thứ tự còn lại, đáp án, deadline và sự kiện để refresh/restart không làm mất trận hoặc mở lại câu đã chấm.
- Chỉ trả `correct`, `explanation`, nguồn sau REVEAL. Không phục vụ `questions/bank.json` trong static; không chuyển answer key vào HTML, bundle frontend, websocket/sse hay request trước giờ.
- Áp dụng DSA đúng quy mô: dict cho ngân hàng câu theo id; Fisher–Yates/random shuffle không lặp; kho FIFO nhỏ theo mức, `pop(0)` chấp nhận vì chỉ 2 phần tử/mức; sort 6 nhóm theo tuple toàn phần O(T log T). Có thể dùng deque cho pool nếu đồng bộ commit/restart chính xác; không ép heap/segment tree không cần thiết.
- Broker SSE dùng queue tối đa 1 snapshot/subscriber, bỏ snapshot cũ khi nghẽn; client nhận snapshot mới nhất khi reconnect. Chặn bấm khi mất kết nối.
- Session HttpOnly, same origin POST, host và team khác quyền, rate-limit login. Không commit data/.secret, sqlite, cookie hay token. Không ghi QR claim token vào access log. Mọi endpoint nhận số/mức/vòng phải validate và trả 4xx rõ ràng thay vì 500.
- Đo đạc latency/độ ổn định thực tế trước khi công bố. Không tuyên bố “công bằng tuyệt đối về thời điểm chạm” trên mạng internet.

## E. Nội dung và nguồn

- Dùng kho câu đã biên soạn theo giáo trình cung cấp. Giữ 4 mức × 6 câu, đúng 1 đáp án/câu, 4 phương án A/B/C/D, có giải thích + trang in + mục lời dẫn.
- Các câu vận dụng ở mức 4 phải giữ kết luận đúng: quân sự tạo thế; ngoại giao chủ động đấu tranh phát huy thế; kiên định quyền dân tộc, linh hoạt sách lược; năm 1954 chưa thống nhất ngay.
- Q15 cố ý ghi “theo cách trình bày của giáo trình”. Không biến cách diễn đạt đó thành khẳng định chung về thủ tục ký Tuyên bố cuối cùng. Xem ghi chú nguồn.
- Không đưa câu ngoài bài về các nhân vật/sự kiện chưa trình bày. Không chế thơ, nhạc, trích dẫn lãnh tụ, logo chính thức hoặc ảnh tư liệu.

## F. Lộ trình thực hiện cụ thể

1. Kiểm tra môi trường/PAT đã có bằng phương thức xác thực chuẩn của công cụ; không in token. Cài dependencies, chạy tests baseline.
2. Đọc code, khắc phục lỗi thật. Rà type/input validation, tính nguyên tử, deadline, stale round, reconnect, không lộ đáp án.
3. Chạy server local, mở 1 host + 6 context điện thoại + màn chiếu. Thử quét QR thật, giành quyền đồng thời, hết giờ, vòng cuối, cấp lại thiết bị. Lưu ảnh giao diện không chứa bí mật vào báo cáo riêng.
4. Thử LAN với PUBLIC_BASE_URL trỏ IP laptop khi có điều kiện. Không tự mở cổng router internet. Tài liệu fallback Wi-Fi/hotspot phải rõ, không tuyên bố có offline độc lập.
5. Tạo repo mới tên dạng `dau-an-1954-danh-va-dam`; nếu trùng, dùng hậu tố, không ghi đè repo khác. Mặc định repo private vì có answer bank; nếu tích hợp Render cần quyền đọc repo, cấu hình quyền đúng. Commit source và assets cần thiết, không commit data/.env/secrets.
6. Kiểm tra `render.yaml` bằng schema/CLI/API hiện hành. Cập nhật 18/10/2026: plan `free`, không disk, `DATA_DIR=/tmp/dau-an-1954`, region Singapore, workers 1, `/healthz`, APP_SECRET generateValue, HOST_PIN sync:false, autoDeployTrigger:off. Mất dữ liệu tạm khi restart/redeploy/ngủ là giới hạn đã được chủ dự án chấp nhận, không phải lỗi cần chữa bằng gói trả phí.
7. Dùng kết nối Render/API/CLI đã được cấp để tạo Blueprint từ repo mới. PAT GitHub chỉ xác thực GitHub, không mặc nhiên xác thực Render. Không hỏi lại cách triển khai đã chỉ định và không đòi lại PAT. Nếu thiếu quyền Render, hoàn tất repo + validation + link triển khai Blueprint từ repo; báo chính xác bước còn cần đăng nhập Render, không bịa đã deploy.
8. Đặt HOST_PIN qua secret input hoặc môi trường đã cấp; không đưa mã MC vào README công khai. Base URL mặc định lấy RENDER_EXTERNAL_URL; xác minh QR encode domain HTTPS thật.
9. Đợi `/healthz` hoạt động, kiểm tra `/host`, `/screen`, `/play` và SSE qua HTTPS; chạy lại trận 8 câu, kiểm tra sqlite còn dữ liệu sau restart (không làm trong trận thật), load 6 clients. Không chỉ dựa build success.
10. Bàn giao link repo, link trang chủ, link host/screen/play, trạng thái deploy, cách nhận mã MC riêng tư, hướng dẫn 1 trang, kết quả tests và các giới hạn còn lại. Tắt/tạm tránh auto redeploy trong giờ chơi.

## G. Definition of done

- Tất cả mục `docs/ACCEPTANCE.md` có bằng chứng hoặc đánh dấu chưa kiểm tra với lý do.
- Sáu thiết bị không thể cùng được chấm winner; nộp sai role, nộp lặp, nộp muộn và lệnh vòng cũ đều bị chặn.
- Chơi hết 8 câu không lặp, điểm chính xác, có 6 hạng riêng, ảnh không vỡ, chữ không tràn ở các khung hình mục tiêu.
- QR scan đúng team đúng domain, không cần gõ tài khoản khi QR còn hiệu lực.
- Repo mới và Blueprint thật nếu môi trường có đủ quyền. Phân biệt rõ “đã chuẩn bị”, “đã push”, “đã deploy”, “đã thử 6 máy”; không gộp các trạng thái thành một tuyên bố.
- Không bỏ dở ở kế hoạch, không hỏi lại các lựa chọn đã ghi rõ trong gói.
