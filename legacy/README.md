# legacy/: mã cũ giữ lại để tham khảo, không chạy trong quy trình

Ngày 2026-11-29, theo đặc tả v2 V08, người dùng chọn chuyển mã sang đây thay vì xoá. Mã ở đây không được import ở đâu cả, và lịch sử git vẫn giữ nguyên.

| Tệp | Là gì | Thay bằng |
|---|---|---|
| `blender/rig25.py` | Nhân vật lai 3D đầu tiên (2026-11-28): thân trụ mang hình áo vẽ, đầu thẻ. Có lỗi tai vuông lòi vai, xem FEEDBACK #35. | `blender/rig_chef.py`, nhân vật roundrick |
| `blender/draw/egg.py` | Kiểu vẽ đầu trứng RicksClips; người dùng từ chối ở FEEDBACK #36. | `blender/draw/roundrick.py` |
| `blender/scenes/test_banhxeo.py`, `blender/sets/test_banhxeo.*` | Bối cảnh thử 9 giây đầu tiên. | `kitchen_banhxeo` (cảnh vàng) |

`tests/fixtures/banhxeo-9s/` vẫn nằm ở chỗ cũ, vì `tests/staging.test.mjs` còn dùng nó (test chỉ dựng timeline và trộn tiếng, không cần Blender).
