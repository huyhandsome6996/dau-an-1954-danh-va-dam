# Báo cáo kiểm tra gói bàn giao

Ngày kiểm tra: 18/10/2026. Đây là kiểm tra local, không phải báo cáo dịch vụ Render đã triển khai.

## Đã thực hiện

- **12 tests Python/API đều pass.** Bao gồm 6 buzz đồng thời chỉ 1 winner, nộp lặp, nộp muộn đúng deadline, khác quyền, timeout, tự chọn mức, không lộ đáp án, restart giữ điểm, kho8 câu không lặp, xếp hạng khi tất cả0, stale round, auth/QR claim/cấp lại và input không hợp lệ.
- **Browser smoke pass.** Một host/projector và 6 browser contexts tách cookie. Sáu context mở invitation URL được encode trong QR, nhận đúng tài khoản, cùng bấm buzzer qua UI. Winner chọn mức và nộp đáp án qua UI. Các vòng còn lại chạy với phiên xác thực đến đủ 8 câu, kết thúc đúng 6 hạng. Không có pageerror, không tràn ngang ở khung thử.
- **144 kiểm tra bố cục đều pass.** 24 câu × 2 trạng thái (mở câu/giải đáp) × 2 khung máy chiếu1920×1080,1366×768 =96; cộng24 câu × 2 khung điện thoại390×844,360×800 =48. Máy chiếu không tràn ngang/dọc; điện thoại không tràn ngang, cho phép cuộn dọc. Kết quả máy đọc ở `layout-check.json`.
- Đã xem ảnh PNG slide chuyển trò chơi, câu hỏi và màn buzzer; chữ tiếng Việt hiển thị có dấu. Font/ảnh chạy cục bộ; hero runtime có WebP khoảng300KB để giảm tải.
- Đã parse YAML và kiểm tra các invariant local: plan0.5c-512mb, một instance, disk/var/data, autoDeployTrigger là chuỗi'off'. Đã đối chiếu tài liệu Render hiện hành. **Đã validate bằng JSON Schema chính thức của Render (Draft 2020-12): PASS.** Kết quả ở `blueprint-validation.json`; chưa gọi API tạo dịch vụ/triển khai.
- Skill dự án đã qua validator frontmatter/name.

## Giới hạn của kiểm tra

- Sáu browser contexts trên một máy không thay thế sáu điện thoại trên mạng lớp. Việc quét camera QR thật và độ trễ Wi-Fi cần thử tại lớp. Browser test mở đúng nội dung URL của QR; API kiểm tra QR SVG được sinh, chưa đo khả năng quét từ máy chiếu ở khoảng cách thực tế.
- Chưa tạo repo GitHub/Blueprint Render trong gói bàn giao này, chưa kiểm chứng persistent disk trên Render. Việc đó dành cho coding agent nhận PAT và quyền triển khai.
- Kết quả pytest có một cảnh báo deprecation từ adapter test Starlette/httpx; không gây test fail. Coding agent có thể cập nhật test transport khi nâng dependencies, cần chạy lại tests.
- Không có cam kết công bằng tuyệt đối theo thời điểm chạm ngoài đời hoặc thời lượng game cứng4–6 phút. Server phân xử theo request hợp lệ đầu tiên được chấp nhận; MC quyết định nhịp chuyển vòng.

## Chạy lại

```bash
pip install -r requirements-dev.txt
python -m pytest -q
npm install
npx playwright install chromium
npm run test:browser
npm run render:previews
```

Nếu môi trường có sẵn Chromium riêng, đặt `BROWSER_BIN` trỏ binary đó. Dependencies Node chỉ phục vụ kiểm tra/xuất PNG; triển khai Python không cần Node. Chỉ chạy smoke test trong môi trường local/thử nghiệm, không trỏ vào trận đang chơi.

## Cập nhật 18/10/2026 — chuyển Render Free (kiểm tra lại)

Chủ dự án chốt dùng Render Free cho buổi chơi 19/10/2026, thay cấu hình trả phí + persistent disk ban đầu. Đã kiểm tra lại local:

- `render.yaml` mới: `plan: free`, bỏ toàn bộ disk, `DATA_DIR=/tmp/dau-an-1954`, giữ 1 instance, `--workers 1`, `autoDeployTrigger: 'off'`. **Validate bằng JSON Schema chính thức của Render (Draft 2020-12): PASS** — kết quả ở `blueprint-validation.json`; chưa gọi API tạo dịch vụ.
- Boot với `DATA_DIR` trống hoàn toàn: app tự tạo thư mục, schema, sáu nhóm và phòng chờ; `/healthz` OK; host đăng nhập được; không cần seed thủ công.
- E2E lại trên server thật: buzz đồng thời 1 winner, chọn mức, trả lời trong hạn, REVEAL mới lộ đáp án, 6 hạng duy nhất; refresh trình duyệt trong cùng tiến trình không reset điểm.
- Giới hạn đã chấp nhận: SQLite trên filesystem tạm — mất phiên, điểm, tiến độ khi service restart/redeploy/ngủ; MC đăng nhập lại và đại diện quét lại QR sau lần ngủ. Trong một tiến trình đang chạy, dữ liệu luôn đọc đúng qua SQLite.
- Chưa kiểm tra trên Render thật (deploy, `/healthz` HTTPS, QR domain Render, sáu điện thoại mạng lớp): cần một lần đăng nhập Render của chủ dự án.

## Cập nhật 18/10/2026 (buổi 2) — luồng chơi mới theo chủ dự án

Chủ dự án đổi luật cho buổi thuyết trình: 5 nhóm (không có Nhóm 4), điện thoại chỉ có nút tranh quyền, MC chọn mức + bấm bắt đầu 15 giây + chốt đáp án thay thí sinh, tranh quyền không có đồng hồ. Đã kiểm tra lại local:

- pytest **14/14 pass**, gồm test mới: buzz/pick không có giới hạn thời gian; đồng hồ chỉ chạy khi host `begin`; chạm đúng deadline bị từ chối; `correct_ms` tính từ lúc bấm bắt đầu; host phân quyền khi nút mở; 5 hạng duy nhất; chặn pick/answer từ điện thoại ở lớp schema (422); chặn tài khoản nhom4 và claim nhóm 4.
- Browser smoke (Playwright, 5 context + host + projector) **pass**: điện thoại chỉ có buzzer, KHÔNG có `.option`/`.question-text`/chữ câu hỏi trong DOM điện thoại; máy chiếu hiện đúng câu; host bấm "Bắt đầu 15 giây" thì deadline mới xuất hiện; chốt đáp án 2 bước trên UI host; 8 câu không lặp; 5 hạng riêng; không pageerror; không tràn ngang 1920×1080/1366×768/390×844.
- API thật (curl): start → next (BUZZ_OPEN, deadline null) → buzz 1 winner → pick (QUESTION_OPEN, deadline null) → begin (deadline=+15s) → answer → REVEAL đầy đủ explanation/nguồn; refresh giữ điểm; phiên mất sau restart hiện form đăng nhập lại.

## Cập nhật 19/10/2026 — hai lỗi nghiêm trọng phát hiện khi chạy lại smoke + màn chiếu hiện 4 mức

Chạy lại toàn bộ kiểm thử trước giờ G, phát hiện và sửa 2 lỗi không lộ ra ở pytest:

- **Lỗi 1 — QR sai nhóm (nghiêm trọng):** `/api/host/qr/{id}.svg` tra URL theo **vị trí** trong danh sách lời mời (`[team_id-1]`). Khi bỏ Nhóm 4, danh sách chỉ còn 5 phần tử với id 1,2,3,5,6 → Nhóm 5 nhận nhầm QR của Nhóm 6, Nhóm 6 bị `IndexError` → **HTTP 500**. Sửa: tra theo `id` trực tiếp. Regression: pytest lấy QR cả 5 nhóm (200 + 5 SVG khác nhau), smoke fetch từng QR và so khác biệt.
- **Lỗi 2 — MC bấm nhanh bị nuốt lệnh (nghiêm trọng khi diễn thật):** `act()` trong `app.js` có-guard `if(pending)return`. Click thứ hai rơi vào cửa sổ refresh của lệnh thứ nhất (nút đã render "enabled" trước khi `pending` về false) → **lệnh bị bỏ im lặng, không POST, không toast**. Tái hiện ổn định: click `start` rồi `next` liên tiếp — server kẹt ở READY, điện thoại không bao giờ bật nút. Sửa: xếp hàng lệnh qua chuỗi promise (`actQ`) thay vì bỏ qua; lệnh trùng/hớt vẫn có phản hồi 409 trên toast thay vì biến mất.
- **Bổ sung theo yêu cầu mới:** khi có nhóm giành quyền, máy chiếu (`/screen`) hiện **bảng 4 mức độ còn câu** song song với màn admin trong lúc MC chọn (trước đây chỉ hiện tên nhóm).
- **Vững bền smoke:** chờ server khởi động 12s→30s (import lạnh chậm); sửa biến `issues` trong catch của smoke để lỗi thật không bị che bởi ReferenceError; cài lại Chromium khớp revision Playwright.
- Kết quả sau sửa: **pytest 14/14 pass**, **browser smoke PASS** (5 điện thoại chỉ buzz, host chọn mức → bắt đầu 15s → chốt đáp án thay nhóm, 8 câu không lặp, 5 hạng riêng, không pageerror, không tràn ngang).

## Cập nhật 19/10/2026 (buổi 3) — QR vào tự do theo chủ dự án

Sau khi deploy thử thật, chủ dự án yêu cầu nới lối vào: quét QR lúc nào cũng được, quét là vào thẳng tài khoản nhóm, một nhóm vào bao nhiêu điện thoại cũng được (lớp học có MC giám sát, không ai rảnh bấm hộ nhóm đối thủ). Đã đổi:

- `POST /api/claim`: bỏ chặn "nhóm đã có người đại diện" và "thiết bị đang giữ nhóm khác" — nhiều thiết bị cùng nhóm OK; thiết bị đổi nhóm thì tự nhả phiên nhóm cũ (bảng "đã kết nối" vẫn đúng); quét giữa trận (BUZZ/PICK/QUESTION/REVEAL) vẫn vào ngay. Quét lại đúng nhóm mình → trả `{ok:true}` không tạo phiên thừa. Máy MC quét QR → 409 kèm lời nhắn bảo vệ phiên điều khiển.
- `POST /api/login` (nhập tay nhomX): bỏ chặn một-thiết-bị, đổi nhóm thì nhả nhóm cũ như claim.
- Rate limit lấy IP thật từ hop đầu `X-Forwarded-For` (trước đây cả lớp chung bucket qua proxy Render) và nâng 20→30/phút cho lúc 30 học sinh quét cùng lúc.
- `/screen`: trong khi chơi hiện dải "Vào muộn vẫn kịp" với mã QR của nhóm chưa ai vào (tự ẩn khi đủ); text lobby/pill "Đã có người vào / Chưa ai vào"; bảng tài khoản MC ghi rõ vào tự do, nút "Đá & cấp lại".
- Kiểm thử: pytest **14/14 pass** (thêm: quét 2 máy cùng nhóm 200, đổi nhóm 1→2→1, quét giữa trận OK, MC quét 409, claim mã cũ sau cấp lại 401); browser smoke **PASS** (thêm: quét muộn giữa trận vào Nhóm 5 ngay, máy thứ 2 vào cùng nhóm 1, không pageerror, không tràn ngang).

## Cập nhật 19/10/2026 (buổi 4) — gói bổ sung MC + 40 câu theo ZIP "Bo_Sung_MC"

Thực hiện theo 01_PROMPT_CHO_CODING_AGENT.md (A–E) và 03_PROMPT_THEM_40_CAU_VA_GIAI_THICH.md:

- **Ngân hàng 64 câu:** `questions/bank.json` = 24 câu cũ (nguyên vẹn, đối chiếu `24_cau_hien_tai.json`) + 40 câu mới Q25–Q64 từ `bank_64_cau.json` (đã soạn sẵn, không tự viết). Kiểm tra: 64 ID duy nhất, đúng 16 câu/mức, 4 phương án khác nhau, đáp án tồn tại, giải thích không rỗng, nguồn/trang in đầy đủ. Không public bank qua static (route 404 như cũ).
- **Bộ bài chống lặp:** bảng SQLite `decks` tách khỏi state trận; Start rút 2 ID/mức; 8 trận liên tiếp đi đủ 16 câu/mức không lặp; hết chu kỳ xáo lại, đẩy ID trận liền trước xuống cuối; Reset không xáo lại; đổi ngân hàng (sig SHA-256) lập lại bộ ở lần Start kế. Double-Start không rút thừa (phase guard + một transaction).
- **Reveal đủ ý:** đúng/sai/hết giờ đều hiện "Đáp án đúng: X — nội dung", phương án nhóm đã chọn (nếu sai), khối Giải thích và trang nguồn trên cả `/screen` + `/host`; không line-clamp, giữ đến khi chuyển vòng; trước REVEAL không rò key.
- **Pause/Resume:** host actions mới; pause lưu remaining_ms (deadline=None), tick không timeout khi pause; pause sau hạn → timeout thật không hồi sinh; resume chạy đúng phần còn lại; pause/resume lặp bị 409; chốt đáp án khi đang pause vẫn được; `correct_ms` loại toàn bộ khoảng pause.
- **Sửa điểm tay:** add_score (+1…+4, request_id idempotent — retry không cộng hai lần), set_score (0–9999, expected_score phát hiện điểm vừa đổi → 409 kèm điểm thật); mọi phase kể cả FINISHED; không đụng correct/correct_ms; audit SCORE_ADD/SCORE_SET kèm before/after/request_id; validate nghiêm (số lẻ, boolean, ngoài biên → 422).
- **Phím K fullscreen:** toggleFullscreen dùng chung cho nút + phím K; bỏ qua khi đang gõ input/textarea/select/contenteditable, IME, key repeat, tổ hợp phím bổ trợ; fullscreenchange cập nhật nhãn nút; bỏ rule ẩn nút fullscreen trên mobile (`:not(#fullscreen)`).
- **Host mobile:** bố cục 1 cột ≤1000px, nút chạm ≥44px, input 16px, bảng tài khoản cuộn ngang cục bộ; draft điểm + focus/vị trí con trỏ giữ qua mọi re-render SSE/polling (data-fk + phục hồi selection).
- **Quốc ca MP3:** copy nguyên byte (SHA-256 khớp `f2c03ae5…3a9a`, 2.221.915 byte); một Audio singleton ngoài #app (render lại không nhân bản), loop, volume 0.35; vào nhóm bằng QR thử phát có tiếng ngay, bị chặn thì hiện "Chạm để bật nhạc"; Tắt/Bật tiếng theo từng thiết bị, sessionStorage giữ lựa chọn trong lượt; QR mới mặc định bật lại; CSP thêm media-src 'self'.
- **Kiểm thử:** pytest **24/24 pass** (thêm 10 test: pause/resume/guards/timeout-no-revival/correct_ms-trừ-pause; deck 8 trận không lặp + reset giữ bộ + đổi bank lập lại; add/set điểm + idempotency + audit; API quyền team bị chặn 401/422); browser smoke **PASS** mở rộng: pause đóng băng số trên máy chiếu, reveal đủ đáp án+giải thích, K bật/tắt fullscreen, sửa điểm +2 rồi đặt tổng 3, MP3 phục vụ nguyên 2.221.915 byte audio/mpeg, host không tràn ngang 430/390/360.
- Giới hạn ghi nhận: autoplay có tiếng phụ thuộc trình duyệt/thiết bị thật (đã thử headless Chromium + nút dự phòng); chưa thử camera QR/loa thật trên Android/iOS vật lý.
