# Bằng chứng V02b (bổ sung v2.1) + Phase B (V04+, V05)

Ngày 2026-11-29, nhánh `spec-t01-t12`. Đặc tả là tệp của người dùng, không nằm trong repo: `kiem-toan-va-spec-nang-cap-v2.md` và `bo-sung-v2.1-dau-360-va-bay-may-da-goc.md`.

| Tệp | Kiểm gì |
|---|---|
| `roundrick_turnaround_360.jpg` | **V02b.** Xoay quanh đầu bếp ở 0°, 35°, 70°, 105°, 155°: đầu 2D tròn ở cả 5 góc, ngũ quan trượt theo góc nhìn, ở 155° chỉ còn gáy và mũ. Số đo trong `../turnaround_360.json`. |
| `qa_zoom_rig.jpg` | **V02b, mốc zoom 1 (300 %).** 4 ô: đầu 2D + cổ + bóng cằm; thân áo + chỉ khâu; tay cầm muôi + khuỷu; bàn chân chữ L chạm sàn. |
| `qa_zoom_scene.jpg` | **V04, mốc zoom 2 (300 %).** 4 ô: mép muôi và dòng bột; mặt ở khung đáp sau cú lướt; phụ đề sát biên phải nhất; khung giữa cú lướt (motion blur). |
| `glide_q03_q04_strip.jpg` | **V04.** Cú bay vòng cung q03 → q04 không cắt: máy bay vòng nâng lên rồi lướt 0,8 s đáp vào cận mặt. |
| `banh-xeo-v2B-B.mp4` | Phim cảnh vàng bản B sau Phase B, 1080×1920, 11,5 s. |
| `camera_audit_v2B_B.json` | 0 lỗi, 0 `CAM_JUMP`, 0 `EDGE`; 1 cảnh báo PITCH, 1 cảnh báo DISTORT. |
| `pace_v2B_B.md`, `film_check_v2B_B.txt`, `qa_sheet_v2B_B.jpg`, `caption_margins_v2B.json` | pace; `film.mjs check` (có chấm `holds`); bảng QA (nhãn dùng font Unicode); lề phụ đề. |

**Còn chưa đạt, chuyển sang Phase C:**
- pace: chuyển động 13,8, dưới ngưỡng 16.
- `check` D1: chưa có hành động vật lý trong 2 giây đầu.
- `check` D3 q03: món đổi 5,3 sau khi tôm chạm (ngưỡng 6).
- `check` D5 q02: điểm bóng chiếm 39 % diện tích món.
- `check` C5: chưa đủ bóng tiếp xúc quanh bếp.
- Dòng bột tách khỏi mép muôi (lỗi B1).
- SFX vẫn là âm tổng hợp.
