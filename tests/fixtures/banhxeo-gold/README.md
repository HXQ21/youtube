# Cảnh vàng bánh xèo: đầu bếp rót bột (spec T11/T12, 2026-11-29)

Đây là cảnh kiểm chứng đầu-cuối của đặc tả `spec-thay-doi-quy-trinh-blender-cho-ai.md`, **không phải một tập**. Lời đọc không gắn dữ kiện lịch sử.

- Giọng đọc: ElevenLabs, giọng Bella, tốc độ 1,12. Tạo một lần, 185 ký tự, ngày 2026-11-29.
- File `voice.wav` không nằm trong git. Nó ở `D:\AI repo\Youtube\video-output\_gold\` (bản có khoảng thở và bản TTS gốc).
- `short/voice/transcript.json` là mốc từng từ của bản B. Bản này có thêm 0,33 s lặng trước "Sizzle." để có khoảng thở sau tiếng xèo.

| Shot | Khung (bản B) | Máy | Điểm chạm | Kiểm gì |
|---|---|---|---|---|
| q01 | 0–66 | `hero_stove` 3/4, fov 52, thấp −5°, đẩy 3 % | không | Hai tay bám `GRIP-pan` và `GRIP-ladle`; muôi đứng yên, nhấc lên lấy đà, nghiêng tới mép chảo. Bột chớm tràn ở những khung cuối, cắt trước lúc bột chạm chảo. |
| q02 | 67–159 | `pan_macro` 35 mm, **static** | khung đầu (67) | Dầu bắn, cột hơi, bột loang; lỗ bọt và viền trắng xuất hiện sau. `sizzle_hit` + `sizzle_loop` ở khung chạm; thoại "Sizzle." lùi 0,46 s. |
| q03 | 160–240 | `pan_top` từ trên, cạnh phải đầu bếp | khung 190 (+30) | Lắc chảo, ren vàng; tay phải thả tôm + hành; `sizzle_drop` đúng khung tôm chạm. |
| q04 | 241–337 | `chef_react` f/4 | khung 286 (+45) | Mặt `focused`, chuyển 10 khung sang `grin` (lông mày → chớp mắt → miệng + nhún đầu); tay đậy vung; `lid_clack`; tiếng xèo lọc 1800 Hz. |

Phim dài 11,27 s thay vì 9,0 s như spec: 4 câu thoại của spec đọc tự nhiên mất 10,6 s. Các mốc bên trong shot vẫn giữ đúng spec: tôm chạm +30 khung, đậy vung +45 khung, đổi biểu cảm +13 đến +23 khung.

**Bản A** (`variants/storyboard-A.json` + `variants/transcript-A.json`) chỉ khác ở q02:
- không `static`: máy trôi cũ 8 % + 3 %;
- tiếng `steam` tổng hợp thay cho `sizzle_hit` + `sizzle_loop`;
- dùng giọng TTS gốc, không khoảng thở; q02 neo đúng chữ "Sizzle.".

q01, q03, q04 dài y như bản B.

Bối cảnh: `blender/scenes/kitchen_banhxeo.py` (dựng `blender/sets/kitchen_banhxeo.blend`); hành vi: `blender/sets/kitchen_banhxeo.py` (`RIG_CAST`).
