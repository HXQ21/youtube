# Bằng chứng Phase C (V06 cảnh vàng đẹp, V07 tiếng thật, V08 dọn mã)

Ngày 2026-11-30, nhánh `spec-t01-t12`. Đặc tả là tệp của người dùng, không nằm trong repo: `kiem-toan-va-spec-nang-cap-v2.md` và `bo-sung-v2.1-dau-360-va-bay-may-da-goc.md`.

| Tệp | Kiểm gì |
|---|---|
| `banh-xeo-v2C-B.mp4` | Phim cảnh vàng bản B sau Phase C. 1080×1920, 11,47 s, tiếng thật. |
| `gold_v1_vs_v2C_sheet.jpg` | Cùng 6 khung (12, 85, 132, 200, 270, 320): hàng trên v1 (đặc tả T11, nhân vật brand), hàng dưới v2C (roundrick, nắng xiên, hơi nước mềm, đạo cụ). |
| `q02_pour_v1_vs_v2C.jpg` | **B1.** q02 khung 85 (rót) và khung 132 (bột loang). Ở v2C dòng bột ra từ điểm thấp nhất của mép muôi, rơi vòng nhẹ xuống và có vũng bột lan. |
| `qa_zoom_scene.jpg` | **Mốc zoom 2 (300 %), bản cuối.** 4 ô: mép muôi – dòng bột – mặt chảo; mặt ở khung đáp q04; phụ đề sát biên phải; giữa cú lướt (motion blur). |
| `camera_audit_v2C_B.json` | 0 lỗi máy quay, 2 cảnh báo (PITCH, DISTORT); 4 lần kiểm khung báo đầu chạm mép trên (q03 lúc máy bay lên). |
| `film_check_v2C_B.txt` | `film.mjs check`: 19 đạt, 0 không đạt, 1 chưa đo (q04 không có tiêu điểm món). |
| `pace_v2C_B.md` | Chuyển động 22,4 (≥ 16), đứng yên 0 %, món 100 %, lời 3,00 từ/s. |
| `guide_check_v2C_B.json` | Độ sáng trung bình 0,461 (khoảng đặc tả 0,42–0,56), bão hòa 0,452, không cảnh báo. |
| `mix_report_v2C_B.json` | −14,0 LUFS / −2,8 dBTP, 6 SFX đều là tệp thật, `sfxSynth` rỗng, nhạc dưới giọng −19,0 dB. |
| `qa_sheet_v2C_B.jpg` | Bảng QA của `food.mjs qa`. |

## Vòng chỉnh ở mốc zoom 2 (1 vòng)

Ô 2 của bản trước (khung 270) cho thấy mắt và ria nhạt thành xám nâu: đo được rgb (128,109,88) thay vì mực #2b2524. Nguyên nhân là khối vệt nắng `haze-sunshaft` (emission 9 % × 2.5) nằm giữa ống kính và mặt ở cận cảnh q04. Cách sửa: vệt nắng mờ dần theo khoảng cách tới ống kính (`SHAFT_NEAR_M = (1.2, 2.6)` trong `blender/scenes/kitchen_banhxeo.py`). Sau khi sửa, mực đo được (69,47,33). Vệt nắng trên tường ở cảnh rộng q01 vẫn còn.

## Nguồn SFX (V07): đều CC0, từ Freesound

Cắt từ bản nghe thử HQ (MP3 128 kbps; tệp WAV gốc cần đăng nhập). Chi tiết ở `public/assets/sfx/CATALOG.json`.

| Tệp | Nguồn | Tác giả | Đoạn cắt |
|---|---|---|---|
| `sizzle_hit.wav` | freesound.org/s/117602 "Crepe Making" | mefrancis13 | 12,10 s |
| `sizzle_drop.wav` | freesound.org/s/117602 "Crepe Making" | mefrancis13 | 41,95 s |
| `sizzle_loop.wav` | freesound.org/s/571670 | NachtmahrTV | 32,0 s |
| `lid_clack.wav` | freesound.org/s/698197 "Cooking pot lid" | Aurelon | 14,465 s |
| `fire.wav` | freesound.org/s/770108 | Vrymaa | 4,5 s |
| `oil_heat.wav` | freesound.org/s/534484 | Vital_Sounds | 33,5 s |

## Còn mở (chuyển sang Phase D hoặc chờ người dùng quyết)

- **Màu bột cam hơn bản v1.** Bột được làm tối (#966008) để hết điểm bóng 39 %. Dưới nắng chiều ấm, nó lên màu cam đào thay vì vàng nghệ.
- **Đầu chạm mép trên.** 4 lần kiểm khung báo đầu chạm mép trên ở đoạn q03 máy bay lên (khoảng khung 232–238, trong cú lướt).
- **q04 chưa đo D3.** Không có tiêu điểm món, đúng thiết kế (shot phản ứng mặt).
- **Chất lượng SFX.** Lấy từ bản nghe thử 128 kbps, chưa phải WAV gốc.
