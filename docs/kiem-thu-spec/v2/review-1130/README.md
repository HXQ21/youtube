# Duyệt 2026-11-30: bóng 3D mềm kiểu RicksClips, 6 điểm trước khi merge `main`

Yêu cầu nằm trong tệp của người dùng `prompt-sua-do-bong-3d-mem-ricksclips.md` (ngoài repo), kèm ảnh đối chiếu RicksClips với bản cũ. Ảnh đối chiếu đó là ảnh chụp video của bên thứ ba, nên không lưu vào repo. Tôi chỉ dùng nó để soi cạnh các bảng zoom dưới đây.

| Tệp | Kiểm gì |
|---|---|
| `banh-xeo-v2-B.mp4` | Bản B xuất lại sau 6 điểm sửa: 1080×1920, 11,47 s. |
| `qa_zoom_rig.jpg` | 4 ô cắt 1:1 (không phóng to) từ ảnh render 1080×1920 của bảng xoay: (1) đầu và mũ; (2) thân 35°; (3) tay cầm muôi và khuỷu; (4) chân chữ L chạm sàn. |
| `qa_zoom_q04_and_pan.jpg` | Ô cắt 1:1 từ video: (1a) khung 231 = giây 7,7; (1b) khung 236; (2) mặt, mũ và thân ở q04 khung 300; (3) chảo và dòng bột ở q02 khung 85. |
| `roundrick_turnaround_360.jpg`, `turnaround_360.json` | Bảng xoay 0/35/70/105/155°: thẻ đầu luôn vuông góc ống kính, chân chạm sàn 2,0 mm, tay bám muôi 0,016 mm. |
| `key_frames_v2_B.jpg` | 6 khung chính: khung 20, 85, 132, 200, 240, 300. |
| `headroom_and_batter.json` | Khoảng cách đỉnh mũ tới mép trên ở từng khung 213–270, và màu bột ở q02. |
| `camera_audit_v2_B.json`, `pace_v2_B.md`, `qa_v2_B.md`, `qa_sheet_v2_B.jpg`, `film_check_v2_B.txt`, `guide_check_v2_B.json` | Số liệu 4 cổng đo. |
| `rig_chef_check.json`, `card_light_check.json`, `hull_check.json` | Kết quả các bài kiểm Blender. |

## 6 điểm đã sửa

1. **Bóng cầu mềm trên đầu (`kit.card_mat(sphere=...)`).**
   - Pháp tuyến cầu giả tính từ vị trí trên thẻ, trong elip đầu và elip riêng của mũ.
   - Chiếu lên đèn `(key_side×0,6, 0,35, 0,65)`, qua ColorRamp kiểu EASE (từ 0,25 đến 0,72).
   - Màu bóng #ced6e4 cho đầu, #dfe6f0 cho mũ.
   - Chỉ áp lên màu nền có độ sáng > 0,35, nên nét mực giữ nguyên.
   - Hệ số 0,6 là vì với đèn chiếu ngang toàn phần, giữa mặt bị rơi vào vùng bóng.
   - Đo được: giữa mặt (244,242,237), mép khuất (218,225,236).
   - Không còn crescent cắt thẳng.
   - Thẻ phẳng kiểu brand giữ nguyên, `card_light_check` vẫn ĐẠT.
2. **Mũ hạ thấp (`roundrick.py`).**
   - Vành dưới mũ là đường viền đầu kéo xuống 15 % chiều cao đầu (`TOQUE_COVER`), ôm khít trán, không còn khe hở.
   - Bóng vành 3 bậc màu #9aa5b8, mức 0,08 / 0,14 / 0,20, vẽ trước mặt nên lông mày nằm trên bóng.
   - Thêm 2 nét nếp ở chỗ các bóng phồng của mũ gặp nhau.
3. **Thân viên thuốc.**
   - Hai sườn song song (`body_taper` 0), chỉ bo vòm ở 18 % trên cùng (`body_rc_top` 0,11).
   - Bề ngang bằng 63 % bề ngang đầu.
   - Vai đặt ở 81 % chiều cao thân (`sh_z` 1,07).
   - Tôi hiểu "60–64 % đường kính đầu" là bề ngang thân, không phải bán kính. Hiểu là bán kính thì thân rộng hơn đầu, trái với ảnh RicksClips.
4. **Vải (`rig_chef._cloth`).**
   - Ramp B_SPLINE: 0,56× màu ở mép tối, 1,0× ở thân, 1,08× bên đón đèn.
   - Dải sáng chỉ ở mép đón đèn: Layer Weight Facing từ 0,52 đến 0,88, nhân với lượng sáng, trộn Screen 0,33 màu #fffdf5.
   - Thân tối dần ở 14 % trên và 12 % dưới (xuống 0,80).
   - Áo #efe8da, tạp dề #546b45.
5. **Mực và nét trong.**
   - Mực #1e1918.
   - Nét trong #292220, mảnh khoảng 45 % viền ngoài: khăn cổ, dây đeo, mép tạp dề, túi (texture 3D `INNER_PX` 4).
   - Túi, chỉ khâu sáng, 2 nút có điểm sáng và nếp eo vẫn giữ.
6. **Ba lỗi của bản B.**
   - **Bột:** đích hiển thị #e5b524. Albedo bằng #e5b524 nhân 0,22 (tuyến tính), độ nhám 0,75, specular 0,15. Lý do: dùng chính #e5b524 làm albedo thì dưới nắng bị cháy thành màu kem (254,222,185). Đo trên ảnh: (244,187,73).
   - **Đèn fill:** đổi sang #fff6ea. Mặt q04 trắng, không ám tím.
   - **Vệt nắng:** tắt khi cách ống kính dưới 1,8 m, đầy đủ từ 3,2 m. Lúc trước mép thẳng của nó cắt chéo qua mặt ở q04.
   - **Camera `pan_rise`:** giữ nguyên vị trí, chỉ nâng điểm nhìn 0,17 m và mở ống kính 55°. Hai cách đã thử và bỏ: lùi xa thì camera vào trong tường (q03 là `noFit`); nâng khung thì đường bay đi sát đầu.

## Kết quả

- **Test:** node 43/43; draw 9/9; brand golden 2200/0 khác; typecheck sạch; lint 0 lỗi (cảnh báo cũ ở `src/Root.tsx`).
- **Bài kiểm Blender:** `rig_chef_check` ĐẠT (cúi 20° tiến 107 mm, đầu nhún 14,89 mm, 0 khung xuyên thân); `card_light_check` ĐẠT; `hull_check` ĐẠT; `turnaround_360` ĐẠT.
  - `rig_chef_check` giờ theo dõi cùng một đỉnh (đỉnh vòm lúc đứng thẳng). Với vòm vai phẳng hơn, "đỉnh cao nhất hiện tại" bị trôi ra mép sau và đo thiếu (47,7 mm).
- **4 cổng đo của bản B:**
  - `qa` ĐẠT: −14,0 LUFS / −2,8 dBTP.
  - `pace` exit 0: chuyển động 25,1, lời 3,00 từ/s.
  - `camera_audit`: 0 lỗi, 0 `CAM_JUMP`.
  - `film.mjs check`: 19 đạt, 0 không đạt (D5 điểm bóng q02 đạt lại); holds 0 khung quá 5 mm.
  - `guide_check`: 0,489, không cảnh báo.

## Còn lại

**Khoảng trống trên mũ.** Từ khung 232 (giây 7,73) đến hết q04, khoảng trống ≥ 4,4 %; từ khung 233 trở đi ≥ 9 %. Riêng 3 khung 229–231 (giây 7,63–7,70) mũ vẫn chạm hoặc ra ngoài mép trên.

Đó là lúc cú quét q03 đi từ góc nhìn trên chảo xuống ngang ngực: đầu nằm ngoài khung rồi đi vào qua mép trên, có motion blur. Riêng khung 227–228 thẻ đầu bị ẩn vì camera quá gần.

Muốn đạt ≥ 6 % ở cả những khung này thì phải đổi cách chuyển cảnh (cắt thay vì lướt, hoặc đổi đường bay để đầu đi vào từ cạnh bên). Việc đó cần người dùng quyết.

## Vòng 2 (cùng ngày): nâng cấp mũ đầu bếp, viền thân, ria góc nghiêng

Người dùng duyệt bảng xoay. Đầu, thân và tạp dề đã đẹp. Riêng mũ còn trắng bệch, thiếu khối, và có 2 mấu nhọn chĩa xuống ở đáy.

- **Mũ (`roundrick._toque`).**
  - Mũ thấp hơn khoảng 16 % (`BAND_TOP` 18, các múi × 0,85).
  - Đáy đai võng xuống ở giữa như một dải vải quấn quanh quả cầu đầu (`BRIM_SIDE` 40, `BRIM_BOW` 12, bề ngang 0,72 lần đầu). Hai đầu đai gặp đúng viền đầu và bo tròn (`CORNER_R` 13), không còn mấu nhọn.
  - Bóng dưới vành 3 bậc màu #9aa5b8, đậm nhất 0,24.
  - Đai đỏ #b83c3c chuyển sắc trụ: #d9574f bên sáng, #7e2323 bên khuất. Có một vệt sáng trắng mảnh ở bên sáng và viền chỉ kem #f1e4c8 ở mép trên và mép dưới.
  - Thân mũ màu kem #f3eee3: trắng ở mép sáng, bóng #b2bdd0 bên khuất, bóng rãnh #c8d1e0 sát các múi và sát đai. Có 3 nếp mảnh, cong.
  - 4 múi phồng, mỗi múi 3 tầng: nền bóng → kem → điểm sáng trắng phía trên bên trái. Múi bên phải tối dần. Nếp múi dày bằng 40 % viền ngoài.
  - Múi và nếp trượt theo `sin(view_yaw)`: múi ×2 so với trước, nếp ×1,4. Ở 155° thấy mặt sau của đai đỏ và các múi.
  - Mức tối của bóng cầu trên vùng mũ (`kit`) hạ xuống #eef1f6, vì hình vẽ đã tự mang ánh sáng của mũ.
  - Kỹ thuật:
    - **Chuyển sắc:** vẽ bằng các lớp lồng nhau từ mép trái.
    - **Mép mảng tô:** mỗi mảng tô có một viền mảnh cùng màu (`_fillc`). Lý do: vật liệu tô của Grease Pencil có màu trắng, nên mép khử răng cưa của mảng tô nằm bên trong hình bị lộ thành sọc sáng.
- **Ria ở góc 75–112°:** hẹp hơn 30 %, đầu ria nằm đúng mép đầu, không chìa ra ngoài.
- **Viền thân:** dày gấp 1,4 lần (`BODY_HULL_GAIN`).
- **Bóng cằm:** ramp vải có thêm điểm dừng (0,42 → 0,7) để vùng nửa tối đậm hơn. Tỷ lệ bóng cằm đo ở góc 0° tăng từ 0,0698 lên 0,0758. Bên sáng không đổi.

**Kết quả:**
- **Test:** node 43/43; draw 9/9; golden 2200/0 khác.
- **Bài kiểm Blender:** `rig_chef_check`, `card_light_check`, `hull_check`, `turnaround_360` đều ĐẠT.
- **Bản B:**
  - `qa` ĐẠT: −14,0 LUFS.
  - `pace` exit 0: chuyển động 25,4.
  - `camera_audit`: 0 lỗi, 0 `CAM_JUMP`.
  - `film.mjs check`: 19 đạt, 0 không đạt.
  - `guide_check`: 0,484.
- **Khoảng trống trên mũ:** nhờ mũ thấp hơn, chỉ còn 2 khung (229–230) mũ chạm mép trên. Khung 231 cách mép 4,2 %. Từ khung 232 trở đi ≥ 10 %.

**Tệp mới:** `toque_zoom_turn000.png` là mũ ở góc 0°, cắt từ ảnh render 1080×1920 và phóng 2 lần.

## Vòng 3 (cùng ngày): thân và mặt nổi khối ngang bằng mũ

Người dùng duyệt video bản B: mũ mới đẹp, cú lướt mượt, mặt hết ám tím. Nhưng ở các khung 0:00, 0:08 và 0:09, thân và mặt còn phẳng và nhạt hơn mũ.

1. **Viền thân.**
   - Viền thân trước đây giữ cố định theo pixel (5,5 px × 1,4). Nét viền của thẻ đầu là một phần bức vẽ nên to lên ở cảnh cận. Vì vậy ở 0:08 viền thân chỉ còn khoảng 40 % viền đầu.
   - `look._key_hulls` nhận thêm `hull_m`: độ dày tối thiểu tính bằng mét.
   - Thân dùng `BODY_HULL_M` = 0,87 × nét viền thẻ đầu (0,87 × 7 × 0,00216 m), nên khớp 87 % viền đầu ở mọi khoảng cách. Cách nhân 1,8–2,0 lần theo pixel chỉ khớp ở một cỡ cảnh.
2. **Khối 3D trên thân.**
   - Ramp vải mới: (0,2 → 0,48×), (0,55 → 0,72×), (0,85 → 1,0×), (1,15 → 1,1×). Lý do: đèn fill ấm chiếu bên khuất gần bằng đèn key, nên trước đây thân gần như toàn 1,0×.
   - Dải sáng mép đón đèn mạnh hơn: 0,5, vùng Facing 0,45–0,85.
   - Bóng cằm hình cung vẽ vào texture thân: nhân 1 − 0,30, sâu 7,5 cm ở giữa, mỏng dần sang hai bên.
   - Bóng cầu trên mặt đậm hơn khoảng 18 % (#ced6e4 → #b9c3d4).
3. **Khăn và tạp dề.**
   - Khăn chuyển sắc từ #d4403a sang #842222, có nét trong mảnh.
   - Nút và hai đuôi khăn 3D không còn sheen, nên mất mảng tròn sáng trên nút.
   - Nút vàng kem to và sáng hơn, có điểm sáng. Chỉ khâu #fff4d6 sáng và dày hơn.
4. **Vành bánh.**
   - Đích hiển thị #d68b28. Ở q03 (nhìn từ trên), vành nhận sáng mạnh hơn lòng bánh nhiều: hệ số 0,22 cho ra (251,160,69), 0,15 cho (241,155,67), 0,06 cho (179,114,51).
   - Chọn `LACE_GAIN` 0,09: đo ở khung 175 được (210,133,54).

**Kết quả:**
- **Test:** draw 9/9; golden 2200/0 khác.
- **Bài kiểm Blender:** `rig_chef`, `card_light`, `hull` và bảng xoay đều ĐẠT. Tỷ lệ bóng cằm ở góc 0° là 0,072; bóng cung vẽ trong texture không nằm trong số đo này.
- **Bản B:**
  - `qa` ĐẠT: −14,0 LUFS.
  - `pace` exit 0: chuyển động 25,1.
  - `camera_audit`: 0 lỗi, 0 `CAM_JUMP`.
  - `film.mjs check`: 19 đạt, 0 không đạt.
  - `guide_check`: 0,476.
- **Khoảng trống trên mũ:** không đổi, chỉ khung 229–230 chạm mép.

**Ảnh để duyệt:** `frame_0m00s.jpg`, `frame_0m08s.jpg`, `frame_0m05s_lace.jpg`.

## Sửa nền bị chớp (sau vòng 3)

Người dùng thấy nền phía sau chớp nháy nhiều.

**Đo:** tôi đo sai phân bậc hai theo thời gian của độ sáng tường.
- Ở q04, cả bức tường và kệ nhảy giữa hai mức sáng (khoảng 187 ↔ 188 trên thang 255) ở các khung rời rạc.
- Hiệu ảnh giữa hai khung liền nhau cho thấy cả một vùng có mép chéo thẳng sáng lên cùng lúc. Đó là khối vệt nắng `haze-sunshaft`.

**Đối chứng:** tắt xóa phông không hết chớp (chớp còn tăng từ 1,14 lên 2,96), nên không phải do xóa phông.

**Nguyên nhân:** vệt nắng là một hộp kín vẽ ở chế độ BLENDED. Eevee sắp thứ tự nó theo khoảng cách so với các bề mặt trong suốt khác (hơi nước). Khi camera nhích, thứ tự này đảo qua lại giữa các khung.

**Sửa:** chuyển vật liệu vệt nắng sang DITHERED (không cần sắp thứ tự).

**Kết quả** (`flicker_map_before.png` / `flicker_map_after.png`, sai phân bậc hai của dải tường trên cùng, trung bình / lớn nhất):

| Shot | Trước | Sau |
|---|---|---|
| q01 | 0,12 / 1,21 | 0,10 / 0,23 |
| q02 | 0,21 / 1,27 | 0,22 / 1,34 |
| q04 | 1,95 / 9,42 | 0,25 / 1,40 |

- **q02:** nhịp còn lại có chu kỳ khoảng 6 khung, biên độ khoảng 0,3 %. Đó là ánh lửa bếp nhấp nháy theo chủ ý.
- **q03:** số đo cao vì là cú quét máy, không phải chớp.
- **Còn lại:** một lớp hạt nhiễu mịn khác nhau giữa các khung, do 32 mẫu render final. Tăng lên 64 mẫu sẽ mịn hơn nhưng thời gian render gấp đôi.

**Cổng đo của bản B:**
- `qa` ĐẠT.
- `pace` exit 0: chuyển động 24,5.
- `film.mjs check`: 19 đạt, 0 không đạt.
- `guide_check`: 0,469.
