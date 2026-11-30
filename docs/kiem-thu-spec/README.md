# Bằng chứng kiểm thử: đặc tả nâng cấp Blender + Remotion (T01–T12)

Thư mục này gom video, ảnh và số đo của lần triển khai ngày 2026-11-29 trên nhánh `spec-t01-t12`, để người khác (hoặc một AI khác) kiểm thử lại mà không cần dựng lại.

- Đặc tả gốc là tệp của người dùng, **không nằm trong repo**: `spec-thay-doi-quy-trinh-blender-cho-ai.md`.
- Nhật ký chi tiết từng phase: `FEEDBACK_LOG.md`, mục #37 đến #40.
- Mọi video ở đây đều là **cảnh thử**, dọc 1080×1920, 30 fps. Không có video nào là một tập của kênh.

## Cách kiểm thử lại phần mã (không cần Blender)

```bash
npm install
node --test tests/food.test.mjs tests/staging.test.mjs                  # 40 test
python tests/draw_test.py                                               # biểu cảm T08, lỗi L2, L3
python tests/draw_golden.py check tests/fixtures/brand_golden.json      # 2.200 hình brand cũ phải 0 khác biệt
npm run typecheck && npm run lint
node scripts/food.mjs doctor                                            # chạy được cả khi chưa npm install (T01)
```

Các test cần Blender 5.3 (`D:\app\blender.exe`) nằm ở `tests/blender/*.py`. Lệnh chạy ghi ở dòng đầu mỗi tệp.

## videos/

| Tệp | Dài | Kiểm gì |
|---|---|---|
| `banh-xeo-ab-B.mp4` | 11,5 s | **Cảnh vàng, quy trình mới (T11).** Gồm 4 shot: q01 đầu bếp 3D cầm muôi + chảo; q02 cận chảo **đứng yên**, tiếng xèo ở khung chạm, thoại lùi 0,48 s; q03 nhìn từ trên, thả tôm; q04 mặt chuyển focused → grin trong 10 khung, đậy vung. Giọng Bella thật. |
| `banh-xeo-ab-A.mp4` | 11,1 s | **Đối chứng A/B (T12).** Chỉ khác q02: máy trôi kiểu cũ (8 % đẩy + 3 % ngang), tiếng `steam` tổng hợp, không có khoảng thở. q01, q03, q04 dài y như bản B. |
| `p0-dissolve-test.mp4` | 9,0 s | Phase 0: chuyển cảnh `dissolve` ở 5,5 s (T03), viền mực theo khoảng cách (T04). Không có giọng. |
| `p1-static-test.mp4` | 9,0 s | Phase 1: shot x2 `static: true` (T07), bóng lưỡi liềm trên thẻ nhân vật (T05). Không có giọng. |

Xem A/B trên điện thoại (độ sáng 70 %, âm lượng 50 %):
- **Tắt tiếng:** q02 của B (khoảng 2,3–5,4 s) có đọc lỗ bọt và viền ren rõ hơn A không.
- **Bật tiếng:** khoảnh khắc khoảng 2,3 s ở B có "giòn, nóng" hơn A không.

**Lưu ý:** mọi tiếng SFX vẫn là **âm tổng hợp**, vì chưa tải file CC0 vào `public/assets/sfx/`. Khác biệt tiếng giữa A và B hiện chỉ là `sizzle_hit` + `sizzle_loop` tổng hợp so với `steam` tổng hợp, cộng với khoảng thở.

## phase0/ (T01–T04)

| Tệp | Nội dung | Số đo |
|---|---|---|
| `hull_wide.png`, `hull_macro.png`, `hull_check.json` | Viền mực vỏ ngược trên quả cầu 10 cm, cách máy 3,5 m (fov 40°) và 0,4 m (fov 35°) | Viền 3,62 px và 3,68 px trên khung cao 1920. Spec yêu cầu 3,5–5,0 px. |
| `dissolve_strip.jpg` | Các khung 156–174 qua chỗ dissolve | Hình mới hiện dần lên trên hình cũ, không chớp nền giấy. |
| `sync_check.json` | Lệch khung giữa video ghép và file Blender | Lệch tốt nhất 0 khung ở 6/6 điểm đo; lệch ±6 khung cho sai khác lớn hơn rõ. |
| `phase0_preview.jpg` | 3 khung Blender final và 2 ảnh đo viền | |

## phase1/ (T05–T07)

| Tệp | Nội dung | Số đo |
|---|---|---|
| `card_sheet.jpg`, `card_light_check.json` | Thẻ đầu bếp với đèn trái / đèn phải / ban đêm | Bóng lưỡi liềm đổi phía theo đèn (độ chói 0,87 so với 0,97; 0,91 so với 0,95). Mặt ban đêm V = 0,945 (ngưỡng ≥ 0,72). |
| `before_after_faces.jpg`, `x1_face_before_after.png` | Mặt trong cảnh thử, trước và sau Phase 1 | Đèn key của cảnh thử gần chính diện (`key_side` −0,29), nên bóng rất mảnh. |

Số đo ghi trong `FEEDBACK_LOG.md` #38: audit máy quay đủ 8 mã, 0 lỗi; máy ở shot `static` dịch 0,0 mm; `pace.py` cũ đánh rớt oan (đứng yên 11,8 %), bản mới đạt; bộ lọc 1800 Hz cắt năng lượng trên 4 kHz từ 0,75 xuống 0,10.

## phase2/ (T08–T09)

| Tệp | Nội dung | Số đo |
|---|---|---|
| `expr_strip_2rows.jpg` | 10 khung chuyển focused → grin | f1–f3 lông mày đổi trước; f4 chớp mắt; f5–f9 mắt cười, miệng mở dần, đầu nhún ở f6. |
| `rig_sheet.jpg`, `rig_chef_check.json` | Rig đầu bếp (`blender/rig_chef.py`), tay phải bám muôi do bối cảnh tự di chuyển | Tay cách tay cầm tối đa 0,03 mm, 0/144 khung quá 5 mm; ngực xoay 25°. |
| `shot_rig_f30.jpg` | Rig chạy qua `shot.py` với `RIG_CAST` | Audit 8 mã, 0 lỗi. |

## phase3/ (T10–T12)

| Tệp | Nội dung |
|---|---|
| `gold_B_sheet.jpg` | 10 khung tiêu biểu của bản B theo thứ tự các mốc spec |
| `ab_q02.jpg` | q02 của A (trên) và B (dưới), ở +5, +40, +80 khung |
| `qa-B/`, `qa-A/` | `report.md` + `sheet_01.jpg` (QA), `pace.md`, `mix_report.json` (nguồn từng SFX, LUFS), `camera_audit.json` |

| Chỉ số | Bản B | Bản A |
|---|---|---|
| QA | ĐẠT, −14,1 LUFS | ĐẠT, −14,0 LUFS |
| Tay bám muôi / chảo / vung (khung quá 5 mm) | 0/68, 0/249, 0/76 | — |
| Máy ở q02 dịch tối đa | 0 mm | 130 mm |
| Tiếng ở khung chạm q02 | `sizzle_hit` + `sizzle_loop` (khung 68) | `steam` (khung 69) |
| Thoại "Sizzle." sau khung chạm | 0,48 s | 0,11 s |
| pace: món / đứng yên / tốc độ lời | 100 % / 0 % / 3,00 từ/s (đạt) | 100 % / 0 % / 3,10 từ/s (lời chưa đạt) |
| pace: chuyển động trung vị (ngưỡng ≥ 16) | 8,8 (**ngoại lệ có chủ đích**) | 12,2 |

## Điểm còn mở (người kiểm thử nên biết)

1. **Chuyển động trung vị của B là 8,8, dưới ngưỡng 16.** Người dùng đã chọn "Giữ máy theo spec": shot thao tác món giữ máy đẩy 3 %. Đây không tính là lỗi.
2. **Phim dài 11,5 s, không phải 9,0 s:** 4 câu thoại của spec đọc tự nhiên mất 10,6 s. Mốc trong shot vẫn đúng spec: tôm chạm +30 khung, đậy vung +45 khung, đổi biểu cảm +13 đến +23 khung.
3. **Chảo ở q02 chiếm khoảng 55 % bề ngang khung** (spec 70 %): `fit_shots` lùi máy 1,32 lần để giữ trọn đĩa bột trong khung an toàn.
4. **SFX vẫn tổng hợp.** Danh sách tên cần tải nằm trong `public/assets/sfx/CATALOG.json`.
5. **Màu và độ sáng:** độ sáng trung bình 0,34, sát ngưỡng cảnh báo 0,35; màu ấm, hơi đỏ. Hơi nước vẽ còn thô.
6. **Nhân vật:** người dùng chọn giữ kiểu `brand.py`. Kiểu `egg.py` đang tắt (`people.EGG_WHO = set()`).
