# Cảnh test 9 giây: rót bột bánh xèo vào chảo nóng

Dữ liệu thử cho các trường dàn dựng mới (2026-11-28): `focus`, `cameraBehavior: "hold"`, `contact` (điểm chạm, phản ứng, tiếng), `grip` (Child Of), `people.react()`, đèn món ăn. **Không phải một tập**: lời đọc không nêu dữ kiện lịch sử, mốc thời gian từng từ viết tay (`short/voice/transcript.json`), không gọi ElevenLabs.

| Shot | Thời gian | Máy | Điểm chạm | Kiểm gì |
|---|---|---|---|---|
| x1 | 0,0–2,2 s | `pan` (cận trung ngang chảo, trôi nhẹ) | 0,5 s (frame 15): muôi múc bột, tiếng `pour` | Tay vươn tới cán muôi, muôi đi theo tay từ frame chạm (`grip`) |
| x2 | 2,2–5,5 s | `top` (cao 45°, không nhân vật), `hold`: đẩy vào 6 frame rồi đứng yên | **2,4 s (frame 72)**: bột chạm dầu, tiếng `sizzle` | Máy đứng yên; bột lan tròn, viền sủi trắng, hơi bốc; tiếng XÈO lệch 0 frame |
| x3 | 5,5–7,5 s | `low` (ngang miệng chảo) | 5,67 s (frame 170): lắc chảo, mép vàng giòn | Mép giòn hiện sau chạm |
| x4 | 7,5–9,0 s | `face` (cận mặt đầu bếp) | không | Lông mày nhướng → chớp mắt đổi sang mắt cười → miệng cười + gật nhẹ |

Bối cảnh: `blender/scenes/test_banhxeo.py` dựng `blender/sets/test_banhxeo.blend`; hành vi từng frame ở `blender/sets/test_banhxeo.py`.

## Chạy thử (PowerShell, trong `repo-tool\my-video`)

Chép dữ liệu ra thư mục tạm để không ghi đè fixture:

```powershell
$T = "$env:TEMP\food-bx"; Remove-Item $T -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory "$T\episodes" | Out-Null; Copy-Item tests\fixtures\banhxeo-9s "$T\episodes\" -Recurse; $env:FOOD_EPISODES_DIR = "$T\episodes"
```

```powershell
& D:\app\blender.exe -b --python blender/scenes/test_banhxeo.py
```

```powershell
node scripts/food.mjs timeline --episode banhxeo-9s --format short
```

```powershell
node scripts/film.mjs guide --episode banhxeo-9s --format short --quality final --look toon
```

```powershell
node scripts/food.mjs mix --episode banhxeo-9s --format short
```

Video ra ở `D:\AI repo\Youtube\video-output\banhxeo-9s\short\guide\s01.mp4`. Lệnh `mix` không có giọng thật nên chỉ ra bản nháp (nhạc + SFX).

Test tự động (không cần Blender): `node --test tests/staging.test.mjs`.

## Thử A/B (tài liệu mục 5) và nhân vật lai

- **Bản A:** fixture như trên (x2 `hold`, tiếng xèo ở frame chạm 72).
- **Bản B:** `variants/storyboard-B.json`. x2 dùng `cameraBehavior: "orbit"` (quay 24° quanh chảo), tiếng xèo neo theo đầu câu thoại; các shot còn lại giữ nguyên.
- **Nhân vật lai 3D:** render bản A với `--rig 3d` để so với thẻ phẳng (`--rig card`).

Mỗi bản render xong, chạy `node scripts/film.mjs check --episode <slug> --format short` để in bảng đo từng yêu cầu. Chấm trên điện thoại, màn hình dọc 9:16.
