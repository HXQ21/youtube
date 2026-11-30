# Mẫu khởi động một món mới

Chép khối Brief dưới đây, điền rồi dán vào `/mon-lam` (hoặc gửi kèm khi bắt đầu tập). Quy tắc hình: [`visual-style-rules.md`](visual-style-rules.md). Quy tắc dựng nhịp: [`storyboard-rules.md`](storyboard-rules.md).

## Brief 10 dòng

```
1. Tên món + slug:           (ví dụ: Phở bò, slug pho)
2. Format:                   Short 59 s (45–90)  |  Long 10 phút (8–12)  |  cả hai
3. Góc kể chuyện chính:      (một câu: điều bất ngờ / nguồn gốc người xem sẽ nhớ)
4. Bối cảnh:                 dựng mới: <không khí, thời kỳ, vùng miền>  |  dùng lại: <cảnh cũ> + đổi màu/ánh sáng + prop + góc máy
5. Nhân vật:                 dùng lại: <chef / worker / cook_vn …>  |  thêm mới: <ai>
6. Mũ / áo:                  có sẵn: <toque / non_la …>  |  cần vẽ thêm: <mũ, áo, màu chủ đạo>
7. Khoảnh khắc SFX đắt giá:  1–2 lần (ví dụ: tiếng xèo khi bột chạm chảo; tiếng chan nước dùng), chừa 0,3 s lặng trước đó
8. SFX CC0 cần bổ sung:      (tiếng chưa có trong public/assets/sfx/CATALOG.json)
9. Món ăn trên hình:         FOOD-<món>: màu hiển thị đích (hex), kết cấu, lúc đổi trạng thái
10. Lưu ý riêng:             (điều cần tránh, nguồn bắt buộc, giọng điệu)
```

## Checklist 6 bước sản xuất

Các lệnh chạy trong `repo-tool/my-video`, với `--episode <slug> --format short` (hoặc `long`).

- [ ] **1. Chọn món, nghiên cứu, khóa kịch bản.**
  - Lệnh: `/mon-goi-y` → `/mon-lam <món>`; hoặc `node scripts/food.mjs new`, rồi `scriptcheck`.
  - Đầu ra: `sources.json`, `script.json`, bản tiếng Việt để duyệt.
  - Mục tiêu 59 s (45–90), khoảng 150–170 từ, nhịp 2,8–3,0 từ/s, có 1–2 khoảng thở 0,3 s.
- [ ] **2. Storyboard và kiểm kê tái sử dụng.**
  - Lệnh: `/mon-dong-y` (đọc `storyboard-rules.md` và `visual-style-rules.md`).
  - Đầu ra: `storyboard.json`, ưu tiên chuỗi `glide`/`orbit` 2–4 góc trong một phòng.
  - Kiểm kê 3 dòng:
    - (a) cảnh nào dùng lại, cảnh nào dựng mới;
    - (b) mũ/áo nào có sẵn, cái nào cần vẽ thêm;
    - (c) SFX CC0 nào cần bổ sung.
- [ ] **3. Giọng đọc và timeline.**
  - Lệnh: `food.mjs validate` → `tts --dry-run` → `tts` → `timeline`.
  - Đầu ra: `voice/voice.wav`, `timeline.json`. Từ đây không sửa mốc thời gian bằng tay; độ dài theo giọng đọc, không kéo giãn hay cắt.
- [ ] **4. Asset mới và soi zoom mốc 1.** Chỉ làm khi có cảnh, mũ, áo hoặc SFX mới.
  - Mũ/áo mới: `blender -b --factory-startup --python tests/blender/turnaround_360.py -- <thư mục>`, rồi `python tests/blender/make_boards.py turnaround <thư mục>`. Soi bảng 5 góc và `qa_zoom_rig.jpg`.
  - Cảnh mới phải có:
    - đèn fill `#fff6ea`;
    - vật bán trong suốt dùng `DITHERED`;
    - tay rảnh có `reach` nghỉ.
- [ ] **5. Duyệt bản nháp (BẮT BUỘC trước final).**
  - Lệnh: `node scripts/film.mjs segments` → `film.mjs guide --quality draft` → `film.mjs assemble --quality preview` → `food.mjs mix` → `food.mjs mux`.
  - Xem trên máy hoặc điện thoại. Sửa dứt điểm góc máy, thoại và tốc độ `orbit` ở bước này: mỗi đoạn có khóa riêng, nên sửa đoạn nào chỉ render lại đoạn đó.
- [ ] **6. Final, 4 cổng đo và soi zoom mốc 2.**
  - Lệnh: `film.mjs guide --quality final` → `film.mjs assemble --quality final` → `food.mjs mix` → `food.mjs mux --quality final` → `food.mjs qa` + `food.mjs pace` + `film.mjs check`.
  - Cổng đo:
    - −14 LUFS;
    - pace exit 0 (chuyển động ≥ 16);
    - `camera_audit` 0 lỗi;
    - `film.mjs check` 0 không đạt.
  - Soi `qa_zoom_scene.jpg` 1:1, 3–4 khung đắt nhất. Đạt hết thì lấy MP4 trong `out/<slug>/`.
