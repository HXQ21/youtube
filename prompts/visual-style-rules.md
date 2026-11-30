# Quy tắc mỹ thuật và chống lỗi lặp lại (chuẩn roundrick, RicksClips v2.1)

Đọc tệp này trước khi dựng cảnh, thêm mũ/áo hoặc duyệt hình của bất kỳ tập nào. Các quy tắc đã được kiểm trên ảnh render thật (bằng chứng ở `docs/kiem-thu-spec/v2/review-1130/`, sổ lỗi `FEEDBACK_LOG.md` #41–#48). Lõi engine (`shot.py`, `kit.py`, `look.py`, `rig_chef.py`, `camkit.py`, `Assembly.tsx`, `mix.py`) không sửa khi làm tập bình thường, chỉ sửa khi có lỗi thật.

1. **Nhân vật `roundrick` đồng bộ 3D-trên-2D.**
   - Đầu là thẻ 2D Z-billboard xoay 360°. Bóng cầu mềm (`kit.card_mat(sphere=…)`, mép khuất `#b9c3d4`), không có đường cắt thẳng.
   - Thân là viên thuốc vai đầy, hai sườn song song, viền `BODY_HULL_M` bằng khoảng 87 % viền đầu ở mọi cỡ cảnh.
   - Tay chân là que mực phẳng `#1e1918`, không bóng nhựa.
2. **Mũ/tóc mới không trắng bệch.**
   - Luôn có một mảng hoặc đai màu tương phản, bóng chuyển sắc mềm theo từng múi.
   - Vành ôm cong khoảng 15–20 % đỉnh đầu: không khe hở, không mấu nhọn ở thái dương. Có bóng cong mềm dưới vành.
   - Chuyển sắc vẽ bằng lớp lồng nhau, mỗi mảng tô có viền mảnh cùng màu (`roundrick._fillc`). Nếu không, Grease Pencil lộ sọc trắng ở mép mảng.
3. **Trang phục mới nằm gọn trong silhouette viên thuốc.**
   - Nền không dùng trắng tinh `#ffffff`.
   - Nét nội bộ mảnh, bằng 40–50 % viền ngoài.
   - Có chỉ khâu sáng, nút có điểm sáng, nếp vải mảnh, và bóng cằm hình cung trên cổ áo.
4. **Tay rảnh không thả trôi.** Trong `blender/sets/<cảnh>.py:pose()`, tay nào chưa `hold` dụng cụ thì phải có `"reach": [điểm nghỉ bên hông/bàn | None, …]` (chỉ số 0 là tay phải). Như vậy tay không xuyên ngực.
5. **Chống chớp nền và ám màu.**
   - Mọi vật bán trong suốt (vệt nắng, haze, hơi nước, khói) dùng `surface_render_method = "DITHERED"`, không dùng `BLENDED`. Lý do: Eevee sắp thứ tự các mặt BLENDED theo khoảng cách, nên thứ tự đảo qua lại giữa các khung và gây chớp (FEEDBACK #48).
   - Đèn fill chiếu mặt dùng trắng ấm trung tính `#fff6ea`. Đèn xanh lạnh làm mặt trắng ám tím.
   - Độ sáng khung (`guide_check`) giữ trong khoảng 0,42–0,56.
   - Màu món ăn đặt theo **màu hiển thị đích**, rồi đo lại trên ảnh render: albedo = đích × hệ số sáng, ví dụ `BATTER_GAIN`, `LACE_GAIN` trong bếp bánh xèo.
6. **Ưu tiên bay máy liền mạch.**
   - Trong cùng một phòng, nối 2–4 góc bằng `glide`/`orbit` thay vì cắt vụn.
   - Shot macro đặt `noFit: true`.
   - Đỉnh mũ cách mép trên ≥ 6–8 % ở khung đáp.
   - Đường bay không đi xuyên tường và không sát đầu (đầu to bị cắt).
7. **Chống trùng lặp bối cảnh.**
   - Mỗi món mới mặc định dựng 1–2 bối cảnh mang không khí, thời kỳ, vùng miền riêng. Ví dụ: bánh xèo là bếp đất quê nắng xiên; phở là gánh phố cổ sương sáng; croissant là lò bánh Paris thế kỷ 19.
   - Chỉ dùng lại khung cảnh cũ khi thật hợp câu chuyện, và khi dùng lại phải đổi đủ 3 thứ:
     - bảng màu tường hoặc ánh sáng ngày–đêm;
     - bộ prop đặc trưng cùng `FOOD-<món>`;
     - góc máy hoặc đường bay `orbit` khác hẳn.
8. **Soi zoom 1:1 ở đúng 2 mốc, không phóng mờ thumbnail.**
   - Mốc 1: khi thêm nhân vật, mũ hoặc áo mới (`tests/blender/turnaround_360.py`, bảng 5 góc và `qa_zoom_rig.jpg`).
   - Mốc 2: trước khi chốt bản `final` (`qa_zoom_scene.jpg`, 3–4 khung đắt nhất).
   - Mỗi mốc tinh chỉnh tối đa 1–2 vòng.
9. **Vệ sinh Git.**
   - Không commit `.mp4` test trung gian, `__pycache__/` hay `*.pyc`.
   - Thành phẩm nằm ở `out/<slug>/` (đã ignore).
   - Trong `docs/` chỉ lưu báo cáo `.md`/`.json` và ảnh `.jpg` nhẹ khi cần giữ lịch sử.
