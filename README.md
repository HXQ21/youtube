# Bộ công cụ video hoạt hình lịch sử món ăn

Tạo video kể nguồn gốc và quá trình biến đổi của món ăn khắp thế giới, cho khán giả Mỹ: lời dẫn American English (giọng nữ ấm, sinh động qua ElevenLabs), phong cách "nhân vật 2D trong không gian 3D" của skill [claude-animated-shorts](https://github.com/mromidev/claude-animated-shorts), làm ngay trên máy.

**Quy trình chính thức (từ 2026-11-26):** Blender dựng hình cuối (`node scripts/film.mjs guide --quality final`) → Remotion ghép chữ, phụ đề và chuyển cảnh (`node scripts/film.mjs assemble`) → `node scripts/food.mjs mix`, `mux`, `qa` (mục 8c).

**Đường đã ngừng dùng (legacy / retired), không chạy cho hình cuối:**
- three.js trong Remotion: `food.mjs render`, `src/core/Episode.tsx`, `src/scenes/*.ts`.
- Seedance / AI tạo video: `film.mjs ai`, `film.mjs approve`.

Mã của hai đường này còn giữ để tham khảo ý tưởng kỹ thuật, không phải để dựng video.

Mỗi tập có hai bản dùng chung nghiên cứu và asset:

| | Short | Long |
|---|---|---|
| Thời lượng mục tiêu | 59 giây (cho phép 45-90) | 600 giây (480-720, đủ điều kiện đặt quảng cáo giữa video) |
| Khung hình mặc định | 9:16, 1080x1920 | 16:9, 1920x1080 |
| fps | 30 | 30 |

Thời lượng, tỷ lệ, kích thước, phụ đề và nhãn đều đổi được cho từng tập hoặc từng lần chạy. Chưa có tập nào: mọi tập, video và bối cảnh Blender đã xóa ngày 2026-11-26, chỉ giữ phần khung. Dữ liệu mẫu cho test nằm ở `tests/fixtures/croissant`.

Thư mục `src/scenes/` và `src/videos/bridge/` là mã di sản của đường three.js. Chúng chỉ để tham khảo ý tưởng kỹ thuật (ví dụ `cardshade.ts`, `direct.ts`, `grade.ts`), không nằm trong đường dựng video.

Quy tắc đạo diễn storyboard nằm ngay trong repo: [`prompts/storyboard-rules.md`](prompts/storyboard-rules.md). Mọi lệnh lập storyboard đọc tệp này. Quy tắc mỹ thuật và chống lỗi lặp lại: [`prompts/visual-style-rules.md`](prompts/visual-style-rules.md). Mẫu khởi động món mới (brief 10 dòng và checklist 6 bước): [`prompts/new-dish-template.md`](prompts/new-dish-template.md). Bộ hướng dẫn chi tiết của kênh (`skill/cartoon-3d-short/huong-dan/`) và các lệnh `/mon-...` (`.claude/skills/`) không nằm trong repo git này; chúng chỉ có trên máy làm việc.

## 1. Kiểm tra môi trường

```bash
node scripts/food.mjs doctor
```

Lệnh chạy bằng Node thuần, trước cả `npm install`. Nó báo phiên bản Node, các gói Node (`zod`, `remotion`...), Python (numpy, scipy, Pillow), ffmpeg, **Blender**, Chrome, thư mục tạm và việc đã có khóa ElevenLabs hay chưa (không in giá trị khóa). Gói Node nào thiếu thì in `THIẾU (chạy npm install)` và thoát mã 1. Khi đó chạy `npm install` (dùng `package-lock.json` có sẵn).

Phiên bản đã kiểm chứng trên máy này (2026-11-29): Node 24.21, Remotion 4.0.541, zod 4.6.7, Python 3.14.7, numpy 2.5.4, scipy 1.18.1, Pillow 13.0, ffmpeg 9.0.2, Blender 5.3.0.

## 2. Khóa ElevenLabs

Khóa chỉ đọc từ biến môi trường, không ghi vào file dự án, không in ra log:

```powershell
setx ELEVENLABS_API_KEY "khóa-của-bạn"
```

Mở terminal mới sau khi đặt. Cách khác: sao chép `.env.example` thành `.env.local` (đã bị git bỏ qua, không nằm trong `public/`). Biến tùy chọn: `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL_ID`, `ELEVENLABS_OUTPUT_FORMAT`, `FOOD_CHROME`, `REMOTION_TMP`.

## 3. Quy trình cho một tập

Mọi lệnh có dạng `node scripts/food.mjs <lệnh> --episode <slug> --format short|long`.

```bash
# kiểm tra dữ liệu: schema, claim <-> nguồn, shot <-> lời dẫn, asset, thời lượng
node scripts/food.mjs validate --episode croissant --format short

# giọng đọc
node scripts/food.mjs voices                                         # giọng nữ American dùng được + hạn mức còn lại
node scripts/food.mjs tts --episode croissant --format short --dry-run   # số ký tự, số yêu cầu, không tốn credit
node scripts/food.mjs tts --episode croissant --format short --sample    # một mẫu ngắn để nghe
node scripts/food.mjs tts --episode croissant --format short             # tạo giọng + mốc thời gian từng từ

# timeline chuẩn (hình, phụ đề, âm thanh, QA cùng đọc file này)
node scripts/food.mjs timeline --episode croissant --format short

# hình: Blender dựng hình cuối, Remotion ghép (mục 8c)
node scripts/film.mjs segments --episode croissant --format short
node scripts/film.mjs guide    --episode croissant --format short --quality final
node scripts/film.mjs assemble --episode croissant --format short --quality final

# âm thanh, ghép, kiểm tra
node scripts/food.mjs mix  --episode croissant --format short
node scripts/food.mjs mux  --episode croissant --format short --quality final
node scripts/food.mjs qa   --episode croissant --format short --quality final
node scripts/food.mjs pace --episode croissant --format short --quality final
```

Bản Long dùng đúng các lệnh trên với `--format long`. Xem nhanh một vài khung Blender trước khi dựng cả đoạn: `film.mjs guide --segment s01 --frames 120-130`. Bản nháp nhanh: `--quality draft` (nửa kích thước, không viền mực) hoặc `preview`.

Lệnh `food.mjs still`, `render`, `studio` (composition `FoodEpisode`) thuộc đường three.js đã ngừng dùng; chúng còn chạy nhưng không cho ra hình của video.

## 4. Chọn Short/Long, đổi thời lượng và tỷ lệ

Thứ tự áp dụng: preset của format, rồi `episodes/<slug>/<format>/config.json` (mục `render`), rồi tham số dòng lệnh.

```bash
node scripts/food.mjs timeline --episode croissant --format short --aspect 16:9   # Short ngang
node scripts/film.mjs guide    --episode croissant --format short --quality draft   # sau khi timeline đổi tỷ lệ
node scripts/food.mjs validate --episode croissant --format long --duration 900   # mục tiêu 15 phút
node scripts/food.mjs timeline --episode croissant --format long --aspect 9:16 --captions on
```

- Chỉ đổi tỷ lệ: kích thước được suy ra (cạnh ngắn 1080). `--width` hoặc `--height` đơn lẻ suy ra cạnh còn lại.
- Kích thước mâu thuẫn tỷ lệ (ví dụ `--aspect 16:9 --width 1000 --height 1000`) báo lỗi, không tự cắt.
- `--duration` là mục tiêu để viết kịch bản và để kiểm tra; độ dài render thật luôn theo giọng đọc cộng phần đệm, và lệnh `timeline` in độ lệch. Không có gì tự kéo giãn hay cắt cho khớp.
- Kích thước khác mặc định được ghi vào file riêng (`timeline.1920x1080.json`, video `...-1920x1080-preview.mp4`), không đè bản mặc định.
- `--captions on|off`, `--labels on|off`: phụ đề tiếng Anh và nhãn địa điểm/năm.
  - Phụ đề mặc định **bật cho Short** (mỗi lần 1–3 từ, tối đa 16 ký tự, nằm thấp trong vùng an toàn) và **tắt cho Long**.
  - Nhãn mặc định tắt. Nhãn chỉ được gắn vào claim có trạng thái `documented`.

## 5. Cấu trúc

```
episodes/<slug>/
  episode.json            món ăn, tên bản địa, vùng văn hóa, cấu hình giọng, ngân sách ký tự
  research.md             tóm tắt nghiên cứu cho người đọc
  sources.json            nguồn + claim (claim_id, trạng thái documented | disputed | legend | unknown, trích dẫn, vị trí)
  ASSET_PLAN.md, DOWNLOAD_GUIDE.md, asset-manifest.json
  short/ long/            config.json, script.json, storyboard.json, timeline.json, chapters.json, voice/, audio/
scripts/food.mjs          CLI      scripts/lib/   cấu hình, timeline, adapter ElevenLabs, doctor
scripts/film.mjs          Blender -> Remotion: segments, guide (blender/shot.py), assemble (src/edit/Assembly.tsx), check
scripts/audio/mix.py      nhạc nền + SFX + giọng, đọc timeline.json
scripts/qa/qa_stream.py   QA đọc video theo luồng      scripts/qa/pace.py   kiểm nhịp
blender/                  shot.py, kit.py, look.py, camkit.py, draw/ (nhân vật), sets/<cảnh>.blend + .py
src/edit/                 FoodAssembly: ghép hình Blender, chuyển cảnh, phụ đề, nhãn
prompts/storyboard-rules.md   quy tắc đạo diễn storyboard
prompts/visual-style-rules.md quy tắc mỹ thuật roundrick, chống chớp nền, chống trùng lặp bối cảnh
prompts/new-dish-template.md  brief 10 dòng + checklist 6 bước cho món mới
public/assets/            model 3D (xem asset-manifest.json)
--- di sản three.js (không dùng cho hình cuối) ---
scripts/scene-still.mjs, src/core/ (Episode.tsx, stage.ts), src/scenes/, src/videos/bridge/
out/<slug>/<format>/      video, ảnh, báo cáo QA
tests/food.test.mjs       node --test tests/food.test.mjs
```

Một timeline duy nhất: `timeline.json` được dựng từ mốc thời gian thật của giọng đọc và storyboard. Khung là số nguyên, khoảng là nửa mở `[a, b)`. Python đọc chính file này, không có lịch thời gian viết tay thứ hai. Đổi kịch bản hoặc giọng thì chạy lại `tts` (chỉ đoạn đổi mới tốn ký tự) rồi `timeline`; `mix` tự nhận biết đầu vào đổi qua fingerprint.

## 6. Quy tắc lịch sử được máy kiểm tra

- Mỗi câu có dữ kiện gắn `claims`; mỗi claim phải có nguồn trong `sources.json`.
- Claim `documented` mà chỉ có nguồn dạng chỉ dẫn (Wikipedia) hoặc không đọc được: cảnh báo.
- Shot minh họa claim `legend` bắt buộc có `legend: true` (hình ngả sepia, khung giấy), nếu không `validate` báo lỗi.
- Nhãn địa điểm/năm chỉ được dựa trên claim `documented`.
- Lệnh `validate` liệt kê các đoạn không gắn claim để bạn rà: chúng chỉ được là câu dẫn hoặc chuyển ý.

Máy không thay được việc đọc nguồn: `research.md` ghi rõ nguồn nào đã đọc, nguồn nào không truy cập được, và giới hạn của từng kết luận.

## 7. Asset 3D

```bash
node scripts/food.mjs assets --episode croissant --format long
```

Lệnh đối chiếu `asset-manifest.json` với file trong `public/assets/...` và cập nhật trạng thái `missing | downloaded | validated`. Khi thiếu asset bắt buộc: preview vẫn chạy, hiện khối sọc xám và nhãn DRAFT; `render --quality final` dừng với mã asset, thư mục cần đặt và trỏ tới `DOWNLOAD_GUIDE.md`. Sau khi xem ảnh kiểm tra: `assets --mark-validated <id>`.

Ảnh kiểm tra một cảnh three.js (đường di sản) ở cả hai tỷ lệ:

```bash
node scripts/scene-still.mjs --scene siege --legend --aspect 9:16,16:9 --assets episodes/<món>/asset-manifest.json
```

## 8. Thêm một món mới

**Cách dùng hằng ngày: gõ lệnh trong Claude Code** (mở Claude Code ở thư mục `D:\AI repo\Youtube`):

| Lệnh | Việc Claude làm | Bạn làm tiếp |
|---|---|---|
| `/mon-goi-y [số món] [chủ đề]` | Gợi ý món, mỗi món kèm kịch bản ngắn theo nhịp, cảnh 3D cần, độ chắc của nguồn | Chọn món |
| `/mon-lam <số hoặc tên món> [long]` | Tạo tập, nghiên cứu nguồn, viết kịch bản đầy đủ + bản dịch `SCRIPT_VI.md` | Đọc và duyệt |
| `/mon-viet-lai <góp ý>` | Ghi góp ý vào sổ lỗi, viết lại kịch bản | Đọc lại |
| `/mon-dong-y` | Lập storyboard và góc máy, liệt kê asset 3D còn thiếu kèm link tải miễn phí và thư mục đích; trong lúc chờ thì thu giọng và dựng cảnh | Tải asset vào đúng thư mục |
| `/mon-hoan-thanh` | Kiểm asset, mở trang theo dõi (http://localhost:3124) và Studio 3D (http://localhost:3123), tạo video, báo kết quả | Xem trong lúc render, báo lỗi ngay |
| `/mon-trang-thai` | Món đang ở bước nào, lệnh tiếp theo | |

Trang theo dõi (`node scripts/food.mjs monitor`) cho thấy ảnh tĩnh từng shot ngay khi render xong (kèm nhãn nhịp cắt), thanh tiến độ render theo frame, từng đoạn 30 giây đã render để xem ngay, bản preview có tiếng và kết quả QA. Bước của mỗi món lưu trong `episodes/_pipeline.json` (`node scripts/food.mjs pipeline`); `--episode current` là món đang làm.

Làm bằng tay (các lệnh ở trên dùng chính các bước này):

1. `node scripts/food.mjs new --episode <slug> --dish "Tên món"` tạo `episodes/<slug>/` (`episode.json`, `sources.json`, `research.md`, `asset-manifest.json`, `short/` và `long/` với `config.json`). Kịch bản và storyboard viết sau khi nghiên cứu. `scriptcheck` kiểm kịch bản trước khi thu giọng.
2. Nghiên cứu trước, ghi claim và nguồn; viết hai kịch bản riêng (Short không phải bản Long cắt cụt).
3. Trong storyboard, `scene` là tên bối cảnh Blender `blender/sets/<scene>.blend` (+ `<scene>.py` cho nhân vật và động tác), `camera` là tên `CAM-<tên>` trong bối cảnh. Viết storyboard theo [`prompts/storyboard-rules.md`](prompts/storyboard-rules.md).
4. Món cần bối cảnh mới (gian bếp, tô phở, nồi lẩu...): dựng `blender/sets/<cảnh>.blend` theo quy ước ở đầu `blender/shot.py` (mục 8c). `shot.py` không đổi. Không có cấu hình nào tự dựng được mọi món.
5. Lập `ASSET_PLAN.md`, `DOWNLOAD_GUIDE.md`, `asset-manifest.json` cho bối cảnh cần tải.
6. Chạy `validate`, `tts --dry-run`, `tts`, `timeline`, rồi dựng hình bằng Blender: `film.mjs segments`, `film.mjs guide --quality final`, `film.mjs assemble`. Sau đó chạy `mix`, `mux`, `qa`. (`still` và `render` là đường three.js cũ, không cho ra hình của video.)

## 7b. Nhân vật người que

Nhân vật trong video được vẽ bằng code trong Blender: `blender/draw/roundrick.py` (kiểu của kênh từ 2026-11-29, theo ảnh mẫu `brand/character/roundrick-reference.jpg`; `people.STYLE = "roundrick"`), `blender/draw/people.py` (tư thế, cầm vật). `blender/draw/brand.py` là kiểu cũ, chỉ giữ để kiểm hồi quy (`tests/draw_golden.py`). Mỗi tư thế được vẽ một lần thành PNG rồi dựng trên tấm phẳng (mục 8c). Quy tắc thiết kế nhân vật (ngoài repo): `skill/cartoon-3d-short/huong-dan/05-nhan-vat.md`.
- Xem một nhân vật: `blender -b --python blender/castsheet.py -- --who chef --v 0 --out out/_cast_brand/chef-v0.png`. (`scripts/cast-sheet.mjs` vẽ nhân vật three.js cũ.)
- Loại người hiện có: `baker`, `chef` (thợ bánh cổ điển: mũ cao, áo hai hàng cúc, tạp dề dài, khăn cổ đỏ, ria mép to), `apprentice`, `towns`, `paris`, `officer`, `worker`, `modern`.

## 8a. Vân bề mặt và phông nền bằng Dreamina

Tường, mặt tiền, sàn, bầu trời đúng thời kỳ có thể tạo bằng Dreamina CLI (`D:\CLI\dreamina\dreamina-canvas.exe`, hoặc biến môi trường `DREAMINA_CLI`).
1. Trong `asset-manifest.json`, thêm một mục `"kind": "texture"` có phần `generator`: `{ "tool": "dreamina", "model": "seedream_4.7", "resolution": "2K", "ratio": "16:9", "refs": ["<ảnh mẫu phong cách, đường dẫn tính từ my-video>"], "prompts": { "wall": "..." } }`.
2. `node scripts/food.mjs texture --episode <slug> --all`: lưu bản thiết kế lên canvas Dreamina riêng của tập và **chỉ báo giá** (miễn phí). Thêm `--dry-run` để xem câu lệnh mà không gọi Dreamina.
3. Người dùng duyệt số credit, rồi chạy `... --run --credit-ceiling <số>`: tạo ảnh, tải về `public/<targetDir>/<tên>.png`, ghi nút, tài nguyên và credit thật vào `generator.runs`. Muốn làm lại một ảnh: `--id <id> --force`.
4. Trong cảnh: `env.tex("<id>/<tên>", { repeat: [x, y] })` trả ảnh hoặc `null` (khi đó cảnh dùng màu vẽ tay). Cảnh `pastry` nhận sẵn `params.wallTex`.

Canvas và ảnh mẫu đã tải lên được ghi trong `episodes/<slug>/dreamina.json`.

## 8b. Dựng nhịp nhanh: góc máy, cắt cảnh, hiệu ứng nhấn

Tất cả khai báo trong `storyboard.json`, không sửa mã:

- **Góc máy**: tên góc là các camera `CAM-<tên>` của bối cảnh Blender. Di chuyển máy giữa hai góc: `"camera": { "from": "door", "to": "face", "ease": "out" }`; một tên `X` tự đi tới `CAM-XEnd` khi bối cảnh có camera đó.
- **Cắt theo từ**: shot bắt đầu ở một từ của lời dẫn bằng `"at": { "segment": "t04", "word": "Danger," }` (thêm `occurrence` nếu từ lặp lại). Shot ngắn nhất 0,3 giây.
- **Hành động liền mạch qua nhiều lần cắt**: `"params": { "span": [0, 0.45] }` rồi `[0.45, 1]` ở shot kế để động tác (gấp bột, nướng) chạy tiếp thay vì bắt đầu lại.
- **Chuyển cảnh**: `"transition": "cut" | "dip" | "whip" | "dissolve" | "glide"` (whip = quét ngang nhòe 4 khung; glide = máy lướt liền mạch từ khung cuối của shot trước, `glideSec` 0,25–0,8, cùng bối cảnh; xem `prompts/storyboard-rules.md`).
- **Tiêu điểm, máy đứng yên, điểm chạm** (đường B, quy tắc ở `huong-dan/03-goc-quay.md` mục 8):
  - `"focus": "FOOD-batter"`: một tiêu điểm của shot.
  - `"cameraBehavior": "hold"`: đẩy vào trong `settleFrames` (mặc định 9) rồi đứng yên ít nhất `holdFrames` (mặc định 30).
  - `"contact": { "afterSec": 0.2 | "at": {...}, "reaction": "...", "sfx": [{ "sound": "sizzle" }] }`: timeline tính `contact.frame`, tiếng phát đúng frame đó, bối cảnh đọc `ctx["contact"]` để diễn phản ứng.
  - Lệnh `timeline` và `validate` in các dòng "dàn dựng: …" khi shot chưa theo quy tắc.
- **Nhấn nhịp** (sự kiện `"type": "action"`): `kick` rung máy tắt dần, `flash` chớp trắng 5 khung, `crunch` bẻ đôi bánh, `mark` tô sáng dòng tư liệu.
- **Tốc độ đọc riêng cho từng bản**: `"voiceSettings": { "speed": 1.0 }` trong `config.json` của format (không ảnh hưởng cache giọng của bản còn lại).

## 8c. Blender → Remotion (quy trình chính thức)

Blender dựng hình cuối (`--quality final`: nét mực, đèn riêng cho món ăn, view transform `Khronos PBR Neutral`); Remotion chồng chữ, phụ đề, chuyển cảnh và ghép (`scripts/film.mjs`, composition `FoodAssembly` trong `src/edit/Assembly.tsx`).

| Bước | Lệnh | Ra |
|---|---|---|
| Chia đoạn (mỗi đoạn một bối cảnh; shot có `"transition": "dissolve"` luôn mở đoạn mới) | `node scripts/film.mjs segments --episode <slug> --format short` | `segments.json`, danh sách bối cảnh `.blend` còn thiếu |
| Dựng hình Blender | `node scripts/film.mjs guide --episode <slug> --format short --quality final [--segment s01]` | `guide/sNN.mp4` (`blender/shot.py` trên `blender/sets/<cảnh>.blend`) |
| Ghép | `node scripts/film.mjs assemble --episode <slug> --format short --quality final` | `<slug>-<format>-WxH-final.silent.mp4` + `.json` ghi nguồn và timeline; rồi `food.mjs mix`, `mux`, `qa`, `pace` |

`assemble --quality final` chỉ nhận `guide/sNN.mp4` dựng ở `--quality final` cho đúng khóa đoạn. `--quality preview` nhận cả bản nháp khớp khóa. Mỗi `guide/sNN.mp4` có file `.json` ghi khóa của đoạn (shot, máy quay, tham số, sự kiện có mốc thời gian trong đoạn); hình dựng cho bản cắt cũ không bao giờ được dùng, và `mux` dừng khi hình được dựng cho timeline khác.

Chuyển cảnh `dissolve` (12 khung): đoạn đứng trước và đoạn đứng sau ranh giới được dựng thêm 6 khung dư (handle) ở phía ranh giới, nên hai hình chồng lên nhau mà tiếng và hình vẫn khớp đúng khung.

Mỗi đoạn tách khi đổi bối cảnh, thành phố, thời kỳ, giữa giai thoại và tư liệu, hoặc ở shot `dissolve`. Đoạn chỉ là đơn vị dựng và dựng tiếp: dài tối đa 60 giây (quá thì tách ở ranh giới shot), không đệm thêm. Giới hạn 15 giây của Seedance chỉ còn trong chế độ cũ `planSegments(tl, { mode: "ai" })`.

Đường Seedance đã ngừng dùng (`film.mjs ai`, `film.mjs approve`, thư mục `ai/`): mã còn giữ, không chạy, không tốn credit.

Bối cảnh `blender/sets/<cảnh>.blend` theo quy ước `CAM-<tên>`, `MARK-<vai>`, `ACT-<tên>`, `FOOD-<tên>` (vật của món: nhận đèn key + rim riêng qua Light Linking), `PROP-<tên>` (dụng cụ tay cầm); nhân vật và động tác ở `blender/sets/<cảnh>.py`. Tư thế có thể trả `grip: { hand, prop }` để dụng cụ đi theo bàn tay (`Child Of`, bật ở frame chạm) và dùng `people.react()` để đổi biểu cảm lệch nhịp. Nhân vật 3D: khai báo `RIG_CAST` (xem mục đầu bếp 3D bên dưới); `guide --rig card|chef` ép mọi nhân vật về thẻ phẳng hoặc đầu bếp 3D để so sánh. (Bản lai cũ `rig25.py` đã chuyển sang `legacy/`.) Đo các yêu cầu trên bản render: `node scripts/film.mjs check --episode <slug>` (ghi `requirements_check.json`).

**Đầu bếp 3D tay bám dụng cụ** (`blender/rig_chef.py`, nhân vật **roundrick** từ 2026-11-29, đặc tả v2 + v2.1):
- **Khai báo:** `RIG_CAST = ["cook"]` trong `blender/sets/<cảnh>.py`.
- **Thân:** viên thuốc 3D, quần áo vẽ bên trong (`blender/draw/roundrick.py`), uốn eo qua xương Hips↔Chest.
- **Tay chân:** que mực `#2b2524` có IK, kèm pole cho khuỷu và gối; bàn chân chữ L.
- **Vải:** đuôi khăn, mũ, vạt tạp dề đung đưa trễ nhịp (`bake_cloth_followthrough`).
- **Đầu và mũ:** thẻ 2D quay theo máy quanh trục Z (Z-billboard). Hình vẽ đổi theo góc nhìn `view_yaw`: chính diện, 3/4, nghiêng, sau gáy.
- **Bóng cằm:** `HeadShadowProxy`, là quả cầu đầu vô hình chỉ để đổ bóng.
- **Quy ước tay:** nhân vật nhìn về −Y.
  - Tay số **0** = tay **phải** của nhân vật (phía −X, xương `.R`).
  - Tay số **1** = tay **trái** (phía +X, xương `.L`).
- **Các trường tư thế thêm:**
  - `"chest"`: số độ ngực xoay, tối đa ±35°; hoặc `"chest_to"`: một điểm để ngực xoay về đó.
  - `"chest_pitch"` (−10..28°, cúi), `"chest_roll"`, `"head_pitch"`, `"breath"`.
  - `"look_cam": false`: đầu đi theo ngực, không quay về máy.
  - `"reach"`: điểm tay vươn tới.
  - `"hold": {0: "GRIP-ladle", 1: "GRIP-pan"}`: tay phải bám Empty `GRIP-ladle`, tay trái bám `GRIP-pan`. Bối cảnh tự động dụng cụ, tay đi theo.
- **Đo:** `track.json` ghi khoảng cách tay–tay cầm ở từng khung (`holds`). `film.mjs check` chấm ≤ 5 mm.
- **Kiểm thử:** `tests/blender/rig_chef_check.py`, `tests/blender/turnaround_360.py` (rồi chạy `tests/blender/make_boards.py turnaround <thư mục>` để dựng bảng ảnh).

**Bay máy (đặc tả v2 V04 + v2.1):**
- `transition: "glide"` (kèm `glideSec`) nối 2 shot cùng bối cảnh không cắt; cả chuỗi là một đoạn Blender.
- `orbit: {"target", "dir", "arcDeg"}`: đường bay vòng cung quanh chủ thể.
- `camera.via`: đường bay uốn qua một CAM (Bézier).
- `camera.glide: [u0, u1]`: giữ máy → lướt → đáp trong một shot.
- `noFit: true`: không cho máy tự lùi, dùng cho cận macro.
- Quy tắc chọn cách nối: `prompts/storyboard-rules.md`.

**Biểu cảm chuyển 10 khung:** trong tư thế, `"o": {"expr": {"from": "focused", "to": "grin", "u": 0..1}}`. Thứ tự: lông mày đổi trước, chớp mắt che lúc đổi dáng mắt, rồi miệng mở và đầu nhún nhẹ. `("shock", "nervous", 0.4)` là pha trộn hai cảm xúc. `tests/draw_golden.py` bảo đảm mọi biểu cảm cũ vẽ y nguyên.

Ảnh thẻ được lưu đệm theo cả phiên bản mã vẽ (`people.DRAW_VERSION`), nên sửa `roundrick.py` (hay `brand.py`) thì thẻ được vẽ lại, không dùng ảnh cũ. Bối cảnh thử 9 giây cũ (`test_banhxeo`) đã chuyển sang `legacy/`; fixture `tests/fixtures/banhxeo-9s` vẫn dùng cho test dàn dựng. **Cảnh vàng** của đặc tả 2026-11-29: bối cảnh `blender/scenes/kitchen_banhxeo.py` (+ `blender/sets/kitchen_banhxeo.py`), có đầu bếp `RIG_CAST`, 4 góc máy và thử A/B. Xem `tests/fixtures/banhxeo-gold/README.md`. Nhân vật Grease Pencil được vẽ một lần mỗi tư thế thành ảnh PNG (`blender/kit.py`, lưu ở `out/_cache/cards`) và dựng trên tấm phẳng để bối cảnh che được nhân vật. Blender: `D:\app\blender.exe`, hoặc `--blender <đường dẫn>` / biến `BLENDER_EXE`.

## 9. Âm thanh

- Giọng: ElevenLabs `POST /v1/text-to-speech/{voice_id}/with-timestamps`; lưu audio gốc và alignment gốc trong `voice/cache`, chuyển sang WAV 48 kHz bằng ffmpeg, mốc từng từ lấy từ thời gian ký tự thật. Bản Long chia theo ranh giới chương, có `previous_text`/`next_text`, cộng offset theo độ dài audio đã giải mã.
- Ngân sách: `voice.budget` trong `episode.json` (tổng ký tự, số lần tạo lại). Vượt thì lệnh dừng và cần `--allow-over-budget`. Yêu cầu gặp lỗi mạng được ghi `unknown` trong `voice/ledger.json` và không tự gửi lại.
- Có sẵn audio và mốc thời gian: `tts --import voice.wav --words words.json`.
- Nhạc nền là bản tổng hợp đơn giản, không phải nhạc của thời kỳ nào. Dùng file nhạc có quyền rõ ràng: đặt `music.file` và `music.credit` trong `config.json`.
- SFX chỉ phát theo sự kiện khai báo trong storyboard. Mỗi tiếng bắt đầu ở mẫu đầu tiên của frame của nó (`frame / fps`), nên tiếng của điểm chạm lệch hình 0 frame.
- Nguồn của mỗi tiếng, theo thứ tự ưu tiên:
  1. trường `file` của sự kiện;
  2. **tiếng thu thật CC0** trong `public/assets/sfx/`: `<tên>.wav`, hoặc nhiều bản `<tên>_01.wav`, `<tên>_02.wav`... (mỗi sự kiện chọn một bản cố định);
  3. âm tổng hợp trong `mix.py`, chỉ để không dừng quy trình. `mix` in cảnh báo cho từng tên còn dùng âm tổng hợp.
- `public/assets/sfx/CATALOG.json` ghi từng tên: một tiếng (`one`) hay lặp (`loop`), mức mặc định, giấy phép, nguồn, tác giả. Tên có sẵn:
  - một tiếng: `sizzle_hit`, `sizzle_drop`, `pour_batter`, `lid_clack`, `chop`, `plate_set`, `crisp_bite`, `crunch`, `thump`, `roll`, `knife`, `bell`, `page`, `steam`, `whoosh` (và tên cũ `sizzle`, `pour`);
  - lặp: `sizzle_loop`, `oil_heat`, `simmer`, `kitchen_room`, `fire`, `street`, `night`, `conveyor`.
- Tiếng lặp, hoặc file ngắn hơn `durSec`, được nối lặp với đoạn chuyển 0,15 s. File dài hơn `durSec` được cắt, mờ dần 0,12 s.
- `"lowpassHz": 1800, "lowpassAtSec": 6.7` trên một sự kiện: tiếng bị lọc trầm từ giây đó (ví dụ tiếng xèo bí lại khi đậy vung).
- `mix_report.json` ghi nguồn từng sự kiện (`"source": "file: public/assets/sfx/..."` hoặc `"synth"`). Thay file `.wav` thì lần `mix` sau tự trộn lại.
- Nhạc dưới giọng: `music.underVoiceDb` (mặc định -20 dB so với giọng lúc đang đọc); `null` thì dùng mức duck cố định `duckDb` như cũ. `mix_report.json` ghi số đo `musicUnderVoiceDb`.
- Bản mix: stereo 48 kHz, khoảng -14 LUFS, true peak dưới -1 dBTP; các stem nằm trong `audio/`.

## 10. YouTube

`chapters.json` của bản Long có mốc chương (dán được vào phần mô tả) và các điểm nghỉ tự nhiên gợi ý cho quảng cáo giữa video. Đó chỉ là gợi ý biên tập: video dài từ 8 phút mới đặt được mid-roll, kênh vẫn phải đủ điều kiện kiếm tiền, và không có gì bảo đảm doanh thu hay việc quảng cáo sẽ hiện ở từng điểm. Công cụ này không đăng video và không bật quảng cáo.

## 11. Giới hạn

- Các cảnh là hình dựng bằng code cùng model low-poly; chất lượng hình cần người xem duyệt, số đo QA không thay được.
- Phát âm tên riêng do model giọng quyết định; cần nghe kiểm tra. Sửa cách đọc trong `episode.json` mục `voice.pronunciations` hoặc trường `tts` của từng đoạn.
- Trang tài liệu lỗi của ElevenLabs không đọc được lúc viết, nên việc phân loại lỗi dựa chủ yếu vào mã HTTP.
