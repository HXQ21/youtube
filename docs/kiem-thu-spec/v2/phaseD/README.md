# Bằng chứng Phase D (V09 nghiệm thu A/B v2, V10 bảng đối chiếu v1 ↔ v2)

Ngày 2026-11-30, nhánh `spec-t01-t12`. Đặc tả là tệp của người dùng, không nằm trong repo: `kiem-toan-va-spec-nang-cap-v2.md` (Phase D).

## V09: test và 2 video

| Lệnh | Kết quả |
|---|---|
| `node scripts/food.mjs doctor` | exit 0 |
| `node --test tests/food.test.mjs tests/staging.test.mjs` | 43/43 |
| `python tests/draw_test.py` | 9/9 |
| `python tests/draw_golden.py check tests/fixtures/brand_golden.json` | 2200 hình, 0 khác |
| `npm run typecheck && npm run lint` | 0 lỗi; lint có 1 cảnh báo cũ ở `src/Root.tsx`, tệp này không sửa trong v2 |
| `tests/blender/hull_check.py` | ĐẠT (`hull_check.json`) |
| `tests/blender/card_light_check.py` | ĐẠT (`card_light_check.json`) |
| `tests/blender/expr_strip.py` | `expr_focused_to_grin.png`: 10 bước focused → grin của roundrick |
| `tests/blender/rig_chef_check.py` | ĐẠT. Đầu nhún 14,89 mm (bob > 0); 0 khung vải hoặc tay xuyên thân; tay bám 0,02 mm; vải trễ 2–3 khung (`rig_chef_check.json`) |

| 4 cổng đo | `banh-xeo-v2-B.mp4` (bản đầy đủ v2) | `banh-xeo-v2-A.mp4` (baseline) |
|---|---|---|
| `food.mjs qa` | ĐẠT, exit 0: −14,0 LUFS / −2,8 dBTP | ĐẠT, exit 0: −14,0 LUFS / −3,0 dBTP |
| `food.mjs pace` | **ĐẠT, exit 0**: chuyển động 22,4, lời 3,00 từ/s | **CHƯA, exit 1**: chuyển động 14,8 < 16, lời 3,10 từ/s > 3,0 |
| `camera_audit.json` | 0 lỗi, 0 `CAM_JUMP`; cảnh báo PITCH 1, DISTORT 1 | 0 lỗi, 0 `CAM_JUMP`; cảnh báo PITCH 1 |
| `film.mjs check` | 19 đạt, 0 không đạt, 1 chưa đo; holds 0 khung quá 5 mm | 18 đạt, 0 không đạt, 1 chưa đo |

**Bản A** là baseline cũ theo đặc tả: q02 máy trôi (không `static`), không có `glide`, q03 → q04 là cắt, tiếng `steam` tổng hợp, giọng TTS gốc không có khoảng thở. Hình đã dùng nhân vật và bối cảnh v2. Bản A chưa đạt pace vì chính các lựa chọn baseline này, nên tôi không chỉnh nó cho đạt; chỉnh thì bản A sẽ không còn là baseline để so. **Bản B qua đủ 4 cổng.**

| Tệp | Nội dung |
|---|---|
| `banh-xeo-v2-B.mp4`, `banh-xeo-v2-A.mp4` | 1080×1920. B dài 11,47 s, A dài 11,13 s. |
| `ab_v2_sheet.jpg` | A (trên) và B (dưới) ở cùng 6 khoảnh khắc. |
| `camera_audit_v2_*.json`, `pace_v2_*.md`, `film_check_v2_*.txt`, `qa_v2_*.md`, `mix_report_v2_*.json` | Số liệu 4 cổng đo và bản mix của từng bản. |

## V10: bảng ảnh (ở `docs/kiem-thu-spec/v2/`)

| Tệp | So gì |
|---|---|
| `compare_v1_vs_v2_chef.jpg` | Khung 300 (q04): toàn khung, đầu + mũ, vai + áo. v1: nhân vật brand, tóc/má viền bạc, tai, áo phẳng. v2: đầu 2D sạch mực, vai bo tròn, áo cel, chỉ khâu, khăn cổ. |
| `compare_v1_vs_v2_pan.jpg` | q02 khung 85 (rót) và 132 (loang), kèm vùng muôi phóng to. v1: dòng bột rời mép muôi, hơi nước như trứng xám, vành chảo khoảng 88 % bề ngang. v2: bột ra từ mép muôi, hơi mềm, vành chảo khoảng 70 %. |
| `glide_q03_q04_strip.jpg` | 10 khung (214 → 268, cách 6): máy bay lên ở q03 rồi lướt 0,8 s sang q04, không cắt. |
| `qa_sheet_v2_B.jpg` | Bảng QA bản B: phụ đề nằm trong lề an toàn, không che món, chữ không vỡ. |

## Còn mở (người dùng quyết khi duyệt trên điện thoại)

- **Màu bột.** Bột lên màu cam đào thay vì vàng nghệ của v1.
- **Mũ chạm mép trên.** Mũ chạm mép trên ở khung 232 (q03 đang bay lên).
- **Mặt nhân vật ngả tím nhạt.** Ở q04, mặt hơi ngả tím vì đèn fill xanh mát chiếu phía phải.
- **Chất lượng SFX.** SFX cắt từ bản nghe thử 128 kbps.
