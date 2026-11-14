# Đường lên đỉnh 12/2

Trò chơi lớp học cho **Lớp 12/2 – Bứt tốc về đích**: 4 đội quét QR cầm chuông trên điện thoại, MC mở chuông — đội được máy chủ ghi nhận **đầu tiên** giành quyền **chọn chủ đề rồi chọn mức độ** (MC bấm giúp), câu chiếu kèm đồng hồ, trả lời miệng, MC chấm Đúng/Sai, điểm ghi trực tiếp lên máy chiếu.

> Tên cũ của dự án là "Dấu ấn 1954 — Đánh và Đàm" (trò chơi ôn tập Lịch sử Đảng); toàn bộ nội dung cũ đã được lưu ở `data/legacy/` và thay bằng nội dung mới cho lớp 12/2.

## Cách chơi trong 30 giây

1. Máy chiếu mở `/screen` — sảnh chờ hiện **4 mã QR**, mỗi đội quét mã đội mình (vào muộn quét lại vẫn kịp; một đội dùng bao nhiêu điện thoại cũng được).
2. Điện thoại chỉ hiện **một nút chuông khổng lồ**. Không có gì khác.
3. MC mở `/host`, nhập mã MC: mỗi lượt bấm **"MỞ CHUÔNG"** → các đội giành nhau bấm trên điện thoại.
4. Đội bấm nhanh nhất giành quyền **chọn chủ đề** (MC bấm giúp) → **chọn mức** → câu chiếu, đồng hồ chạy ngay; đội trả lời **miệng**; MC bấm **ĐÚNG / SAI** (sai có thể trừ điểm theo cài đặt, hoặc mở lại chuông — đội khác giành quyền và được chọn chủ đề mới).
5. **Hiện đáp án** + giải thích → CHỐT lượt, mở chuông lượt tiếp. Kết thúc bấm "Bục vinh danh".

| Mức | Tên | Điểm | Đồng hồ |
|---|---|---|---|
| 1 | Khởi động | 10 | 15s |
| 2 | Vượt chướng ngại | 20 | 20s |
| 3 | Tăng tốc | 30 | 30s |
| 4 | Về đích | 40 | 40s |

Điểm và đồng hồ đổi trong **một file duy nhất**: `data/config.json`.

## 5 chủ đề (kho ≥ 200 câu, dữ liệu trong `data/questions.json`)

- Đất nước Việt Nam · Hóa học · Tin học · Ngữ văn · Kinh tế & Pháp luật (CTGDPT 2018, lớp 10–12)
- Mỗi chủ đề × 4 mức × 10 câu. Bộ bài xáo trên máy chủ: **không lặp câu trong một lần chơi**, hết kho tự xáo lại.
- Máy chiếu tự đổi **theme màu/họa tiết theo chủ đề** (Việt Nam đỏ–vàng trống đồng, Hóa học teal–lục giác, Tin học terminal, Ngữ văn giấy dó, Kinh tế & PL xanh–vàng).

## Các đường dẫn

| Đường dẫn | Dành cho |
|---|---|
| `/` | Trang chủ |
| `/screen` | Máy chiếu (sảnh QR, bảng chủ đề, bậc thang mức, câu hỏi, chuông, đáp án, bục vinh danh) |
| `/host` | Bảng điều khiển MC (cần mã MC) |
| `/play` | Điện thoại đội chơi (quét QR là vào thẳng) |
| `/preview` | Bản thiết kế tĩnh mọi trạng thái — mở để xem trước giao diện |
| `/health`, `/healthz` | Kiểm tra sống |

## Chạy tại máy

Python 3.12+:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export HOST_PIN='ma-mc-ban-tu-chon'
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log
```

- MC: `http://localhost:8000/host` → nhập HOST_PIN.
- Máy chiếu: mở `/screen`, kéo cửa sổ sang máy chiếu, bấm "Toàn màn hình" (hoặc phím `K`).
- Điện thoại quét QR trên màn hình. Khi chơi LAN: đặt `PUBLIC_BASE_URL=http://IP-LAPTOP:8000` trước khi chạy và mở cổng 8000 trên tường lửa.
- Không cần CDN/Internet sau khi cài dependencies — font tự host trong `static/fonts/`.

## Deploy (Render)

`render.yaml` cấu hình 1 web service Python (Free, Singapore), SQLite trên filesystem tạm (`DATA_DIR=/tmp/dau-an-1954`), health check `/healthz`. Chi tiết + cách "đánh thức" service trước giờ chơi: `docs/DEPLOY_RENDER.md` và `docs/HUONG_DAN_MC.md`.

**Quan trọng (Render Free):** service ngủ sau ~15 phút không dùng. **Mở trang trước giờ chơi 5–10 phút** để khởi động; điểm lưu SQLite trong phiên — nếu service restart giữa trận, dùng **Xuất state** (file JSON) ở `/host` để khôi phục bằng **Nhập state**.

## Thêm câu hỏi / chủ đề

1. Sửa `data/questions.json` (mỗi câu: `id` dạng `XX-Lm-NN`, `topic`, `level` 1–4, `type` `mcq|truefalse|short`, `question`, `options` A–D hoặc Đúng/Sai, `answer`, `explanation`).
2. Chủ đề mới: thêm 1 dòng vào `data/config.json` → `topics` (kèm `id`, `name`, `color`, `ink`) và theme CSS tương ứng trong `static/style.css` nếu muốn màu riêng.
3. Kiểm tra: `python3 scripts/validate-questions.py` (schema, trùng lặp, đủ ≥8 câu/cell, từ cấm…).
4. Sau khi đổi ngân hàng câu hỏi, khởi động lại service là bộ bài tự lập lại.

## Kiểm thử

```bash
pip install -r requirements-dev.txt
python -m pytest -q                     # 32 test engine + API
python3 tests/smoke_real_server.py      # vòng đời trên server uvicorn thật
python3 scripts/validate-questions.py   # chất lượng ngân hàng câu hỏi
python3 tools/build_preview.py          # dựng lại preview/index.html
```

Ảnh chụp mọi trạng thái giao diện (1280×720, 390×844): `docs/screens/`.

## Bảo mật & riêng tư

- Chỉ máy chủ chấm điểm và giữ khóa đáp án; đáp án chỉ trả về cho phiên MC, còn máy chiếu/điện thoại nhận khi MC "Hiện đáp án".
- Endpoint chuông chỉ nhận phiên đội (cookie HttpOnly, SameSite) và giới hạn 6 lần bấm/5 giây mỗi thiết bị; bấm khi chuông chưa mở bị bỏ qua, không trừ điểm.
- Mật khẩu nhóm không nằm trong mã QR; không token/PAT nào được commit vào repo.
