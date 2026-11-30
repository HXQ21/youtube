## QUY TẮC ĐẠO DIỄN STORYBOARD 2.5D CHO LỊCH SỬ ẨM THỰC (BLENDER + REMOTION)

1. MỞ ĐẦU TRONG 2 GIÂY ĐẦU (0:00–0:02):
   - Khung hình đầu tiên BẮT BUỘC mở giữa một hành động vật lý trên món ăn hoặc một chi tiết gây tò mò (rót bột, bẻ vỏ giòn, cắt mặt cắt, thả nguyên liệu vào chảo nóng), KHÔNG mở bằng cảnh rộng tĩnh không có hành động.
   - Bố cục mỗi shot chính phải nêu đủ 3 lớp chiều sâu: Tiền cảnh (vật cản/mờ nhẹ ở mép khung) → Trung cảnh (món ăn + tay/nhân vật) → Hậu cảnh (có ít nhất 1 nguồn sáng có hướng và 2 màu nhấn tương phản với món ăn).

2. CHỈ CẮT GÓC KHI CÓ LÝ DO KỂ CHUYỆN (CẤM ĐỔI GÓC CHO ĐỦ SỐ LƯỢNG):
   - Mỗi lần cắt sang shot mới phải thuộc 1 trong 4 mục đích:
     (a) Cắt trên hành động (cut on action: lấy đà ở góc rộng → va chạm/biến đổi ở góc cận),
     (b) Lộ thông tin mới không đọc được ở góc cũ (cận mặt cắt món, cận bảng hiệu, cận nguyên liệu),
     (c) Phản ứng cảm xúc của nhân vật ngay sau hành động/cú lật,
     (d) Chuyển không gian/thời kỳ/so sánh trực quan.
   - Với mọi shot có nhân vật 2D/2.5D: máy quay giữ đường chân trời phẳng (roll = 0), góc lệch mặt nhân vật trong vùng an toàn (không quay ngang quá 40° nếu chưa có thân 3D xoay), không ép đổi góc đối diện 180° làm nhân vật trông như tấm bìa quay.

3. ĐỘNG HỌC CAMERA THEO MỤC ĐÍCH (KHÔNG ÉP TRÔI MÙ QUÁNG):
   - Shot đặc tả thao tác nhỏ hoặc biến đổi vật lý của món ăn (pace: "process" hoặc cận macro): đặt `"static": true` hoặc chỉ đẩy nhẹ thẳng trục (`push <= 0.03, side = 0`) để mắt người xem trên điện thoại đọc trọn bề mặt món ăn.
   - Shot kể chuyện/nhân vật (pace: "story"): dùng đẩy máy mượt theo hướng nhìn của câu chuyện, tránh lắc ngang không mục đích.

4. QUY TẮC TIẾP XÚC TAY–DỤNG CỤ & BIẾN ĐỔI MÓN ĂN:
   - Mọi shot nấu ăn có tay phải ghi rõ 3 mốc: (1) Lấy đà (anticipation), (2) Khung tiếp xúc tay–dụng cụ–món ăn (contact), (3) Phản ứng vật lý trên món ăn (bột nổi bọt, vỏ nứt vụn, bơ tan, hơi bốc, màu chuyển vàng).
   - Dụng cụ (muôi, chảo, dao, xẻng) luôn đi liền chuyển động tay qua ràng buộc 3D, không để dụng cụ đứng yên khi tay cử động.

5. PHỐI HỢP BIỂU CẢM & ÂM THANH ĐÚNG KHUNG:
   - Khi nhân vật đổi cảm xúc trên màn hình (cận/trung cảnh), ghi rõ cặp chuyển `from_expr -> to_expr` (chuyển mượt 8–10 khung: lông mày đi trước → đổi mắt giấu trong nhịp chớp mắt → miệng theo sau + nhún đầu nhẹ), không cắt giật biểu cảm.
   - Mọi hành động va chạm nhiệt/lực (rót bột, cắt vỏ, đậy vung, đập bột) BẮT BUỘC gắn 1 sự kiện SFX thu thật (không dùng synth ồn) neo chính xác đúng khung tiếp xúc (`sai số <= 1 khung`), và chừa khoảng thở thoại `0.25–0.4s` ở 1–2 khoảnh khắc "ăn tiền" nhất của tập để khán giả nghe trọn tiếng món ăn.

6. ĐỊNH DẠNG GHI CHÚ BẮT BUỘC CHO MỖI SHOT (trường `note` 6 mục):
   `mục_đích_cắt: ...; người: ... (hoặc không); món: ... (trạng thái đầu -> cuối); máy: ... (static/push); sáng: ... (hướng đèn chính + vùng tối); tiếng: ... (SFX + khung tiếp xúc)`

## Chuyển cảnh và bay máy (đặc tả v2 V04 + bổ sung v2.1, 2026-11-29)

Chọn cách nối hai shot:

| Cách nối | Khi nào dùng | Ví dụ |
|---|---|---|
| `cut` | Đổi sang bối cảnh khác, hoặc cần lực va chạm khớp với tiếng nổ / câu chốt. | `q01 → q02`: bột chạm chảo "XÈOOO!" |
| `glide` (`glideSec` 0,4–0,8 s) | Hai chủ thể ở **cùng một không gian 3D**: máy bay tiếp từ chỗ shot trước dừng, không cắt. | `q03` mặt chảo → `q04` mặt đầu bếp |
| `dissolve` | Chuyển thời gian, hồi tưởng, chuyển chương êm. | |

- **Ưu tiên chuỗi bay liền mạch:** trong cùng một phòng, xâu 2–4 góc máy bằng `glide` thay vì cắt vụn từng shot 2–3 s. Ví dụ: toàn cảnh bếp → `orbit` vòng cung hạ thấp vào mặt chảo → `orbit` + nâng máy từ chảo lên cận mặt đầu bếp, hoặc vòng ra sau vai (OTS) nhìn xuống chảo. Cả chuỗi `glide` cùng bối cảnh là **một đoạn Blender** (`film.mjs segments` in "lướt máy liền mạch").
- **`glide` sang bối cảnh khác** không bay được: tự thành `cut` và có cảnh báo.
- **`orbit: {"target": "MARK-cook", "dir": "auto"}`**: máy bay vòng cung quanh chủ thể theo toạ độ trụ (bán kính, góc, độ cao cùng đổi → vừa vòng vừa tiến/lùi, vừa nâng/hạ). Dùng được trên đường máy của shot (`camera.from → camera.to`) và trên cú `glide` vào shot đó.
- **`camera.via`:** tên một CAM để đường bay uốn qua (Bézier), tránh xuyên bàn hoặc bếp.
- **`camera.glide: [u0, u1]`:** giữ máy → lướt → đáp ngay trong một shot.
- **Giới hạn kiểm toán:**
  - Trên khung lướt, máy được quay tới 15°/khung, và tốc độ quay đổi tối đa 8°/khung² (`CAM_JUMP`).
  - Đường cong `glide` có tốc độ đỉnh gấp khoảng 5 lần trung bình: một cú quay 90–110° cần khoảng 40 khung. Nên chia làm hai: cuối shot trước bay một nửa (`camera.glide`), cú `glide` vào shot sau bay nốt.
  - Thẻ 2D phẳng (không phải đầu Z-billboard) vẫn không được lệch quá ±40° so với máy.
- **`noFit: true`:** cho cận macro đã đóng khung chặt có chủ đích (chảo khoảng 70 % khung). `shot.py` không bao giờ lùi máy shot này.
- **Motion blur:** chỉ bật trên khung đang lướt (shutter 0,25); khung đứng và khung đáp là 0 để nét mực sắc.
