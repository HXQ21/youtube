// The film after three.js: Blender renders each stretch (2026-11-26: the user dropped Seedance, "loại bỏ seedance sử
// dụng blender cho các khâu kết hợp remotion"; --quality final adds the channel look, blender/look.py), Remotion assembles.
//   node scripts/film.mjs segments --episode <slug> [--format short]          cut the timeline into render segments (one location each, <= 60 s, a new one at each dissolve)
//   node scripts/film.mjs guide    --episode <slug> [--segment s01] [--quality draft|preview|final] [--look ink|toon|none] [--frames a-b]
//                                   Blender render of each segment from blender/sets/<scene>.blend -> out/<slug>/<format>/guide/sNN.mp4
//                                   final = the picture of the film (ink lines on the set; --look toon adds cel bands)
//                                   [--rig card|chef] forces every character to the flat card or the 3D cook (blender/rig_chef.py)
//   node scripts/film.mjs check    --episode <slug> [--segment s01]         measure the 2026-11-28 plan's requirements on the render
//                                   (scripts/qa/req_check.py: camera hold, grip distance, reaction, food light, contact sound)
// Retired 2026-11-26 (kept, not in the flow): ai / approve, Seedance 2.0 Mini on Dreamina.
//   node scripts/film.mjs ai       --episode <slug> [--segment s01]         quote every segment on Dreamina (no credits spent)
//   node scripts/film.mjs ai       --episode <slug> --segment s01 --run --credit-ceiling N    generate after the user approved N credits
//        [--style auto|<image>]  a style target image (auto: a frame of the old three.js final at the segment's middle; only segments with no characters and no legend)
//   node scripts/film.mjs approve  --episode <slug> --segment s01[,s02]      mark Seedance clips the user watched and accepted
//   node scripts/film.mjs assemble --episode <slug> [--quality preview|final]  clips + 2D layer -> silent mp4 (then food.mjs mix, mux, qa)
// Credits: only `ai --run` spends them, never above --credit-ceiling, and only after a quote the user approved.
// Every guide/sNN.mp4 and ai/sNN.mp4 has a sidecar .json with the segment key (shots, camera, params and timed events of
// that stretch). A clip whose key differs from the current timeline is stale and never used. Final takes only guides
// rendered at --quality final; preview takes any matching guide.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import crypto from "node:crypto";
import { spawn, spawnSync } from "node:child_process";
import { ROOT, PRESETS, ConfigError, loadEpisode, outDir, readJson, writeJson } from "./lib/config.mjs";
import { resolveSlug } from "./lib/pipeline.mjs";
import { planSegments, picturesFor, aiPrompt, segmentKey, chooseClip, pickCastSheets, PROMPT_VERSION } from "./lib/film.mjs";
import { dm } from "./lib/dreamina.mjs";
import { findBlender } from "./lib/blender-exe.mjs";

const args = {}; const av = process.argv.slice(2), cmd = av[0] && !av[0].startsWith("--") ? av.shift() : "help";
for (let i = 0; i < av.length; i++) if (av[i].startsWith("--")) args[av[i].slice(2)] = av[i + 1] && !av[i + 1].startsWith("--") ? av[++i] : true;
const rel = (p) => path.relative(ROOT, p).split(path.sep).join("/");
const SETS = path.join(ROOT, "blender", "sets");
// character references for Seedance: the cast sheets of the people actually on screen in the segment (shot.py writes
// guide/sNN/cast.json), drawn by the same code as the guides (blender/castsheet.py -> out/_cast_brand/<who>-v<v>.png).
// No fixed sheet: the old brand turnaround shows the narrator, who is not in the films, and Seedance would add her.
// one clean full-body image per character (castsheet.py --single 1): the official Seedance guide warns that multi-pose
// sheets read as several people (twins, ID drift); at most 3 people + the guide video + a style image = 4-5 assets
const CAST_SHEETS = path.join(ROOT, "out", "_cast_brand", "single"), MAX_CAST_REFS = 3;
const castRefs = (cast) => {
  const sheets = fs.existsSync(CAST_SHEETS) ? fs.readdirSync(CAST_SHEETS) : [], r = pickCastSheets(cast, sheets, MAX_CAST_REFS);
  return { refs: r.files.map((f) => path.join(CAST_SHEETS, f)), missing: r.missing };
};

/** version of a set: its .blend, its pose module and shot.py. A guide records it; when the set changes later, clips
 *  made from the old guide are flagged for another look (the cut is the same, the picture may not be) */
const setVersion = (scene) => {
  const h = crypto.createHash("sha1");
  // (spec v2 V05, F1) also the character and shader code: a change to the cook, the cards or the camera kit makes old clips stale
  const B = (...p) => path.join(ROOT, "blender", ...p);
  for (const f of [path.join(SETS, `${scene}.blend`), path.join(SETS, `${scene}.py`), B("shot.py"), B("look.py"), B("kit.py"), B("rig_chef.py"), B("camkit.py"),
    B("draw", "brand.py"), B("draw", "people.py"), B("draw", "roundrick.py")]) if (fs.existsSync(f)) h.update(fs.readFileSync(f));
  return h.digest("hex").slice(0, 12);
};
const probeSec = (f) => { const r = spawnSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], { encoding: "utf8" }); return Number(r.stdout.trim()) || 0; };

const ctx = () => {
  if (!args.episode) throw new ConfigError("Thiếu --episode <slug>");
  const format = String(args.format ?? "short");
  if (!PRESETS[format]) throw new ConfigError(`--format nhận short | long`);
  const slug = resolveSlug(String(args.episode)), ep = loadEpisode(slug, format), dir = outDir(slug, format);
  const tf = path.join(ep.p.fm, "timeline.json");
  if (!fs.existsSync(tf)) throw new ConfigError(`Chưa có ${rel(tf)}: chạy food.mjs timeline trước`);
  const tl = readJson(tf), segFile = path.join(dir, "segments.json");
  return { slug, format, ep, dir, tf, tl, segFile };
};
const loadSegments = (c) => {
  if (!fs.existsSync(c.segFile)) { const s = planSegments(c.tl); writeJson(c.segFile, { timeline: rel(c.tf), segments: s }); return s; }
  return readJson(c.segFile).segments;
};
const sidecar = (c, kind, id) => { const f = path.join(c.dir, kind, `${id}.json`); return fs.existsSync(f) && fs.existsSync(f.replace(/\.json$/, ".mp4")) ? readJson(f) : null; };
const pick = (segs) => (args.segment ? segs.filter((g) => String(args.segment).split(",").includes(g.id)) : segs);

// ------------------------------------------------------------------ segments
const segments = () => {
  const c = ctx(), s = planSegments(c.tl);
  writeJson(c.segFile, { timeline: rel(c.tf), segments: s });
  const total = s.reduce((n, g) => n + g.genSec, 0);
  console.log(`${s.length} đoạn dựng Blender, tổng ${+total.toFixed(2)}s (phim ${c.tl.durationSec}s) -> ${rel(c.segFile)}`);
  for (const g of s) console.log(`  ${g.id}  ${g.scene.padEnd(10)} ${(g.a / c.tl.fps).toFixed(2)}–${(g.b / c.tl.fps).toFixed(2)}s  ${g.sec}s -> tạo ${g.genSec}s  shot ${g.shots.join(",")}${g.pre || g.post ? `  (dư dissolve: ${g.pre} khung trước, ${g.post} khung sau)` : ""}`);
  for (const n of s.flatMap((g) => g.notes ?? [])) console.log(`CHÚ Ý ${n}`);
  const glides = c.tl.shots.filter((x) => x.transition === "glide").map((x) => x.id);
  if (glides.length) console.log(`lướt máy liền mạch (không cắt) vào: ${glides.join(", ")}`);
  const missing = [...new Set(s.map((g) => g.scene))].filter((sc) => !fs.existsSync(path.join(SETS, `${sc}.blend`)));
  if (missing.length) console.log(`Bối cảnh Blender chưa có: ${missing.map((m) => `blender/sets/${m}.blend`).join(", ")}`);
};

// ------------------------------------------------------------------ check: measure the plan's requirements on the render
/** scripts/qa/req_check.py on each rendered segment (frames + track.json from blender/shot.py, the timeline, the mix
 *  report): one row per requirement with its number, threshold and ĐẠT / KHÔNG ĐẠT / CHƯA ĐO (2026-11-28, #34) */
const check = () => {
  const c = ctx(), mix = path.join(c.ep.p.audioDir, "mix_report.json");
  let bad = 0;
  for (const g of pick(loadSegments(c))) {
    const gdir = path.join(c.dir, "guide", g.id);
    if (!fs.existsSync(path.join(gdir, "track.json"))) { console.log(`${g.id}: chưa render (chạy guide trước)`); continue; }
    console.log(`${g.id}: đo yêu cầu trên ${rel(gdir)}`);
    const r = spawnSync(process.platform === "win32" ? "python" : "python3", [path.join(ROOT, "scripts", "qa", "req_check.py"), gdir, c.tf, String(g.a - (g.pre ?? 0)), fs.existsSync(mix) ? mix : "-"], { encoding: "utf8" });
    process.stdout.write(r.stdout); if (r.stderr) process.stderr.write(r.stderr);
    if (r.status !== 0) bad++;
  }
  if (bad) process.exitCode = 1;
};

// ------------------------------------------------------------------ guide: Blender layout render
/** run Blender and keep only the lines worth showing: Freestyle prints millions of "degenerated triangle" warnings
 *  (515 MB for s01 at final, 2026-11-26), which overflowed spawnSync's buffer and killed the render */
const runBlender = (exe, argv) => new Promise((resolve) => {
  const p = spawn(exe, argv, { stdio: ["ignore", "pipe", "pipe"] }), keep = [];
  for (const st of [p.stdout, p.stderr]) {
    let rest = "";
    st.setEncoding("utf8");
    st.on("data", (d) => { const ls = (rest + d).split(/\r?\n/); rest = ls.pop(); for (const l of ls) if (/^\[(shot|look)\]|Error|Traceback|  File/.test(l)) keep.push(l); });
  }
  p.on("close", (status) => resolve({ status, lines: keep }));
});

const guide = async () => {
  const c = ctx(), exe = findBlender(args.blender);
  if (!exe) throw new ConfigError("Chưa tìm thấy Blender (--blender <đường dẫn> hoặc BLENDER_EXE)");
  const q = String(args.quality ?? "draft");
  for (const g of pick(loadSegments(c))) {
    const set = path.join(SETS, `${g.scene}.blend`);
    if (!fs.existsSync(set)) throw new ConfigError(`Chưa có bối cảnh ${rel(set)} cho đoạn ${g.id} (dựng qua Blender MCP theo quy ước CAM-/MARK-)`);
    const fdir = path.join(c.dir, "guide", g.id), out = path.join(c.dir, "guide", `${g.id}.mp4`);
    fs.rmSync(fdir, { recursive: true, force: true }); fs.mkdirSync(fdir, { recursive: true });
    const extra = [...(args.frames ? ["--frames", String(args.frames)] : []), ...(args.look ? ["--look", String(args.look)] : []), ...(args.rig ? ["--rig", String(args.rig)] : [])];
    // segments planned before 2026-11-29 may still carry the 4 s Seedance padding; a render stops where the segment stops
    const gseg = { ...g, genSec: g.sec };
    const t0 = Date.now();
    const r = await runBlender(exe, ["-b", set, "--python-exit-code", "1", "--python", path.join(ROOT, "blender", "shot.py"), "--",
      "--timeline", c.tf, "--segment", JSON.stringify(gseg), "--out", fdir, "--quality", q, ...extra]);
    for (const l of r.lines) console.log("  " + l);
    if (r.status !== 0) throw new Error(`Blender lỗi ở đoạn ${g.id} (mã ${r.status})`);
    if (!args.frames) {
      const ff = spawnSync("ffmpeg", ["-y", "-hide_banner", "-loglevel", "error", "-framerate", String(c.tl.fps), "-i", path.join(fdir, "f%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out]);
      if (ff.status !== 0) throw new Error(`ffmpeg lỗi khi ghép ${g.id}`);
      // frozen check (#23): any stretch of 0.5 s or more with no visible change inside the story part of the segment
      // the story part of the file starts after the dissolve pre-handle (g.pre frames, held on the first shot's first frame)
      const preSec = (g.pre ?? 0) / c.tl.fps;
      const fz = spawnSync("ffmpeg", ["-hide_banner", "-ss", preSec.toFixed(4), "-i", out, "-t", String(g.sec), "-vf", "freezedetect=n=0.002:d=0.5", "-map", "0:v", "-f", "null", "-"], { encoding: "utf8" });
      // stillness on purpose is not a fault (2026-11-29 spec T07): a "static": true shot for its whole length, a "hold"
      // shot after its settle (cameraBehavior hold)
      const holds = c.tl.shots.filter((s) => g.shots.includes(s.id) && (s.static || s.hold))
        .map((s) => [(s.a + (s.static ? 0 : s.hold.settleFrames) - g.a) / c.tl.fps, (s.b - g.a) / c.tl.fps]);
      const starts = [...`${fz.stderr}`.matchAll(/freeze_start: ([\d.]+)/g)].map((m) => Number(m[1])), ends = [...`${fz.stderr}`.matchAll(/freeze_end: ([\d.]+)/g)].map((m) => Number(m[1]));
      const spans = starts.map((s0, i) => [s0, ends[i] ?? g.sec]);
      const inHold = (x0, x1) => holds.reduce((n, [h0, h1]) => n + Math.max(0, Math.min(x1, h1) - Math.max(x0, h0)), 0);
      const frozen = spans.reduce((n, [x0, x1]) => n + (x1 - x0) - inHold(x0, x1), 0), held = spans.reduce((n, [x0, x1]) => n + inHold(x0, x1), 0);
      if (frozen > 0.01) console.log(`  CHÚ Ý ${g.id}: ${frozen.toFixed(1)}s / ${g.sec}s đứng yên ngoài các shot static / hold (mục tiêu ≤ 3 %): thêm chuyển động máy (CAM-<tên>End, push/side) hoặc động tác`);
      if (held > 0) console.log(`  ${g.id}: ${held.toFixed(1)}s đứng yên có chủ đích (static / hold)`);
      // exposure (#24): Seedance copies a washed-out or crushed guide
      const shotsOf = c.tl.shots.filter((s) => g.shots.includes(s.id)), light = shotsOf.filter((s) => s.light === "night").length * 2 > shotsOf.length ? "night" : shotsOf.some((s) => s.light === "golden") ? "golden" : "day";
      const ex = spawnSync(process.platform === "win32" ? "python" : "python3", [path.join(ROOT, "scripts", "qa", "guide_check.py"), out, String(g.sec), light], { encoding: "utf8" });
      let exposure = null;
      try { exposure = JSON.parse(ex.stdout.trim().split(/\r?\n/).pop()); } catch { console.log(`  (không đo được độ sáng ${g.id})`); }
      if (exposure?.warn?.length) console.log(`  CHÚ Ý ${g.id} (${light}): ${exposure.warn.join("; ")}`);
      const fc = path.join(fdir, "frame_check.json"), framingIssues = fs.existsSync(fc) ? readJson(fc) : [];
      if (framingIssues.length) console.log(`  CHÚ Ý ${g.id}: khung hình ${[...new Set(framingIssues.map((i) => `${i.what} (${i.name})`))].join("; ")}`);
      // camera audit (blender/shot.py + camkit.py, the Blender camcheck): errors block a paid clip like a frozen guide
      // camera_audit.json = { checks: {code: {errors, warnings}}, issues: [...] } (an older render wrote the bare list)
      const ca = path.join(fdir, "camera_audit.json"), caj = fs.existsSync(ca) ? readJson(ca) : [], camIssues = Array.isArray(caj) ? caj : caj.issues ?? [];
      if (camIssues.length) console.log(`  CHÚ Ý ${g.id}: máy quay ${camIssues.filter((x) => x.level === "error").length} lỗi, ${camIssues.filter((x) => x.level !== "error").length} cảnh báo (${[...new Set(camIssues.map((x) => `${x.code} ${x.who}`))].join("; ")})`);
      const castFile = path.join(fdir, "cast.json"), cast = fs.existsSync(castFile) ? readJson(castFile) : [];
      writeJson(path.join(c.dir, "guide", `${g.id}.json`), { key: segmentKey(c.tl, g), pre: g.pre ?? 0, post: g.post ?? 0, set: setVersion(g.scene), cast, exposure, framing: framingIssues.length, camErrors: camIssues.filter((x) => x.level === "error").length, camWarnings: camIssues.filter((x) => x.level !== "error").length, frozenSec: +frozen.toFixed(2), quality: q, look: String(args.look ?? (q === "final" ? "ink" : "none")), a: g.a, b: g.b, genSec: g.genSec, shots: g.shots, at: new Date().toISOString() });
    }
    console.log(`${g.id}: ${args.frames ? `khung ${args.frames}` : rel(out)} (${((Date.now() - t0) / 1000).toFixed(0)}s)`);
  }
};

// ------------------------------------------------------------------ ai: Seedance 2.0 Mini per segment (quote first)
const ai = () => {
  const c = ctx(), segs = pick(loadSegments(c)), model = String(args.model ?? "seedance_2.0_mini");
  const stFile = path.join(c.dir, "dreamina.json"), st = fs.existsSync(stFile) ? readJson(stFile) : { refs: {}, nodes: {} };
  if (!st.projectId) { const d = dm(["canvas", "create", `Crumb Trail - ${c.slug} ${c.format}`]); st.projectId = d.project.projectId; st.webUrl = d.project.webUrl; writeJson(stFile, st); }
  const up = (file) => { const sig = `${file}|${fs.statSync(file).mtimeMs}`; if (!st.refs[sig]) { st.refs[sig] = dm(["resource", "upload", "--project-id", st.projectId, "--file", file]).resourceId; writeJson(stFile, st); } return st.refs[sig]; };
  const byId = Object.fromEntries(c.tl.shots.map((s) => [s.id, s]));
  const refsExtra = String(args.refs ?? "").split(",").filter(Boolean).map((f) => path.resolve(ROOT, f)).filter((f) => fs.existsSync(f));
  let total = 0;
  for (const g of segs) {
    const gv = path.join(c.dir, "guide", `${g.id}.mp4`);
    if (!fs.existsSync(gv)) throw new ConfigError(`Chưa có bản mốc ${rel(gv)}: chạy film.mjs guide --segment ${g.id}`);
    const key = segmentKey(c.tl, g), gm = sidecar(c, "guide", g.id), done = sidecar(c, "ai", g.id);
    if (gm?.key !== key) throw new ConfigError(`Bản mốc ${g.id} làm cho bản cắt cũ (timeline đã đổi trong đoạn này): chạy lại film.mjs guide --segment ${g.id}`);
    if (!gm.set) console.log(`  chú ý: bản mốc ${g.id} dựng trước khi có phiên bản bối cảnh; không kiểm được bối cảnh có đổi sau đó không`);
    else if (gm.set !== setVersion(g.scene) && !args.force) throw new ConfigError(`Bối cảnh ${g.scene} đã đổi sau khi dựng bản mốc ${g.id}: chạy lại film.mjs guide --segment ${g.id} trước khi tốn credit`);
    if (gm.quality === "draft" && args.run && !args["allow-draft-guide"]) console.log(`  chú ý: bản mốc ${g.id} là bản nháp (nửa kích thước); nên dựng --quality preview trước khi tạo`);
    if (done?.key === key && done.approved && !args.force) { console.log(`${g.id}: đã có clip được duyệt cho đúng đoạn này, bỏ qua`); continue; }
    const cr = castRefs(gm.cast);
    if (cr.missing.length) throw new ConfigError(`Đoạn ${g.id} có nhân vật chưa có bảng mẫu: ${cr.missing.join(", ")}. Dựng bằng: blender -b --python blender/castsheet.py -- --who <tên> --v <số> --single 1 --out out/_cast_brand/single/<tên>-v<số>.png`);
    // style target (#25): one picture of the look we want, so Seedance repaints instead of copying the plain guide
    let style = null;
    if (args.style === "auto") {
      const old = path.join(c.dir, `${c.slug}-${c.format}-${c.tl.width}x${c.tl.height}-final.mp4`), legend = c.tl.shots.some((s) => g.shots.includes(s.id) && s.legend);
      // old three.js frames show the OLD bean-head cast: use them only where no character is on screen
      if (fs.existsSync(old) && !legend && !(gm.cast ?? []).length) {
        style = path.join(c.dir, "style", `${g.id}.png`); fs.mkdirSync(path.dirname(style), { recursive: true });
        const r = spawnSync("ffmpeg", ["-v", "error", "-y", "-ss", ((g.a + g.b) / 2 / c.tl.fps).toFixed(2), "-i", old, "-frames:v", "1", style]);
        if (r.status !== 0 || !fs.existsSync(style)) style = null;
      }
    } else if (args.style && args.style !== true) style = path.resolve(ROOT, String(args.style));
    if (style && !fs.existsSync(style)) throw new ConfigError(`Không thấy ảnh mẫu phong cách ${style}`);
    const ratio = c.tl.width > c.tl.height ? "16:9" : c.tl.width === c.tl.height ? "1:1" : "9:16";
    // every reference is named inline where it is used ({{res:<id>}} = the asset mention), most important first
    const tag = (f) => `{{res:${up(f)}}}`;
    const refs = { video: tag(gv), chars: cr.refs.map((f) => ({ file: f, tag: tag(f) })), style: style ? tag(style) : null };
    const prompt = aiPrompt(g, byId, c.tl.fps, refs);
    const gen = ["--project-id", st.projectId, "--model", model, "--mode", "m2v", "--ratio", ratio, "--resolution", "720p", "--duration", String(g.genSec),
      "--ref", `res:${up(gv)}`, ...[...cr.refs, ...refsExtra, ...(style ? [style] : [])].flatMap((f) => ["--ref", `res:${up(f)}`]), "--prompt", prompt];
    st.nodes ??= {};
    const nodeKey = `${g.id}|${model}`;
    const node = st.nodes[nodeKey] ? dm(["node", "edit", "video", "--node-id", st.nodes[nodeKey], ...gen]).node.nodeId : dm(["node", "create", "video", "--title", `${c.slug} ${g.id}`, "--x", "0", "--y", "0", ...gen]).node.nodeId;
    st.nodes[nodeKey] = node; writeJson(stFile, st);
    const q = dm(["node", "quote", "--project-id", st.projectId, "--node-id", node]);
    total += q.totalMaxCredits;
    console.log(`${g.id} (${g.genSec}s, ${g.scene}): ${q.totalMaxCredits} credit; mẫu nhân vật: ${cr.refs.map((f) => path.basename(f)).join(", ") || "không (đoạn không có người)"}; mẫu phong cách: ${style ? rel(style) : "không"}`);
    if (!args.run) continue;
    const ceiling = Number(args["credit-ceiling"]);
    if (!Number.isFinite(ceiling)) throw new ConfigError("--run cần --credit-ceiling <số credit đã duyệt>");
    if (total > ceiling) throw new ConfigError(`Tổng báo giá ${total} vượt mức duyệt ${ceiling}. Dừng trước ${g.id}.`);
    // a previous --run that was interrupted may still be generating on this node: wait for it instead of paying twice
    const before = dm(["node", "show", "--project-id", st.projectId, "--node-id", node]).nodes[0].node;
    if (["running", "queued", "pending", "processing", "submitted"].includes(before.status)) console.log(`  ${g.id}: node đang chạy từ lần trước (${before.status}), chờ kết quả thay vì gửi lại`);
    else {
    const conf = q.confirmationRequired ? dm(["node", "confirm", "--project-id", st.projectId, "--node-id", node, "--credit-ceiling", String(ceiling)]) : {};
    dm(["node", "run", "--project-id", st.projectId, "--node-id", node, "--submit-id", crypto.randomUUID(), ...(conf.creditConfirmationToken ? ["--credit-token", conf.creditConfirmationToken] : [])]);
    }
    const t0 = Date.now(); let n;
    for (;;) {
      n = dm(["node", "show", "--project-id", st.projectId, "--node-id", node]).nodes[0].node;
      if (["success", "failed", "fail", "error"].includes(n.status)) break;
      if (Date.now() - t0 > 30 * 60e3) throw new ConfigError(`Quá 30 phút: node ${node} trên ${st.webUrl}`);
      spawnSync(process.execPath, ["-e", "setTimeout(()=>{},10000)"]);
    }
    const r = (n.resources ?? []).find((x) => x.status === "success");
    if (!r) throw new ConfigError(`Dreamina báo lỗi (${n.status}) ở ${g.id}`);
    const out = path.join(c.dir, "ai", `${g.id}.mp4`), part = `${out}.part`;
    fs.mkdirSync(path.dirname(out), { recursive: true }); fs.rmSync(part, { force: true });
    // keep the previous paid clip for comparison: ai/old/sNN-<time>.mp4 (+ .json)
    if (fs.existsSync(out)) {
      const stamp = new Date().toISOString().replace(/[:.]/g, "-"), dst = path.join(c.dir, "ai", "old", `${g.id}-${stamp}`);
      fs.mkdirSync(path.dirname(dst), { recursive: true }); fs.renameSync(out, `${dst}.mp4`);
      if (fs.existsSync(out.replace(/\.mp4$/, ".json"))) fs.renameSync(out.replace(/\.mp4$/, ".json"), `${dst}.json`);
    }
    dm(["resource", "download", r.resourceId, "--project-id", st.projectId, "-o", part]); fs.renameSync(part, out);
    writeJson(out.replace(/\.mp4$/, ".json"), { key, guide: gm, prompt, promptVersion: PROMPT_VERSION, style: style ? rel(style) : null, model, nodeId: node, credits: q.totalMaxCredits, approved: false, at: new Date().toISOString() });
    console.log(`  -> ${rel(out)} (chưa duyệt: xem rồi chạy film.mjs approve --segment ${g.id})`);
  }
  console.log(`Tổng báo giá ${segs.length} đoạn: ${total} credit.${args.run ? "" : ` Chưa tạo. Khi đã duyệt (cùng đoạn, mẫu, model, format như lúc báo giá): node scripts/film.mjs ai --episode ${c.slug} --format ${c.format}${args.segment ? ` --segment ${args.segment}` : ""} --model ${model}${args.refs ? ` --refs "${args.refs}"` : ""}${args.style ? ` --style ${args.style}` : ""} --run --credit-ceiling ${total}`}`);
};

// ------------------------------------------------------------------ approve: the user watched these clips and accepts them
const approve = () => {
  const c = ctx(), segs = loadSegments(c);
  if (!args.segment) throw new ConfigError("approve cần --segment s01[,s02] (các clip người dùng đã xem và đồng ý)");
  for (const g of pick(segs)) {
    const m = sidecar(c, "ai", g.id), key = segmentKey(c.tl, g);
    if (!m) { console.log(`${g.id}: chưa có clip Seedance`); continue; }
    if (m.key !== key) { console.log(`${g.id}: clip làm cho bản cắt cũ, không duyệt được (tạo lại sau khi báo giá)`); continue; }
    writeJson(path.join(c.dir, "ai", `${g.id}.json`), { ...m, approved: true, approvedAt: new Date().toISOString() });
    console.log(`${g.id}: đã duyệt`);
  }
};

// ------------------------------------------------------------------ assemble: clips + 2D layer -> silent mp4
const assemble = async () => {
  const c = ctx(), segs = loadSegments(c), q = String(args.quality ?? "preview"), final = q === "final";
  const fresh = planSegments(c.tl);
  if (JSON.stringify(fresh.map((g) => [g.a, g.b, g.shots, g.pre ?? 0, g.post ?? 0])) !== JSON.stringify(segs.map((g) => [g.a, g.b, g.shots, g.pre ?? 0, g.post ?? 0]))) throw new ConfigError(`segments.json cũ hơn timeline: chạy film.mjs segments rồi guide lại các đoạn đổi`);
  const stale = [];
  const pics = picturesFor(segs, (g) => {
    const key = segmentKey(c.tl, g), m = { ai: sidecar(c, "ai", g.id), guide: sidecar(c, "guide", g.id) };
    if ((m.ai && m.ai.key !== key) || (m.guide && m.guide.key !== key)) stale.push(g.id);
    const pick1 = chooseClip(g, key, m, final);
    if (pick1) {
      const sec = probeSec(path.join(c.dir, pick1.src));
      const need = ((g.pre ?? 0) + (g.b - g.a) + (g.post ?? 0)) / c.tl.fps;   // story + dissolve handles
      if (sec + 1 / c.tl.fps < need) throw new ConfigError(`${pick1.src} chỉ dài ${sec.toFixed(2)}s, đoạn ${g.id} cần ${need.toFixed(2)}s (gồm phần dư dissolve)`);
      const madeWith = pick1.kind === "ai" ? m.ai.guide?.set : m.guide?.set;
      if (madeWith && madeWith !== setVersion(g.scene)) console.log(`Chú ý: bối cảnh ${g.scene} đã đổi sau khi làm ${pick1.src}; xem lại đoạn ${g.id}`);
    }
    return pick1;
  });
  if (stale.length) console.log(`Bỏ qua clip cũ (làm cho bản cắt trước): ${[...new Set(stale)].join(", ")}`);
  const missing = segs.filter((_, i) => !pics[i]).map((g) => g.id);
  if (missing.length && final) throw new ConfigError(`Bản final chỉ dùng hình Blender dựng ở --quality final cho đúng đoạn. Còn thiếu: ${missing.join(", ")} (film.mjs guide --segment <đoạn> --quality final).`);
  if (missing.length && !args["allow-gaps"]) throw new ConfigError(`Chưa có hình cho đoạn ${missing.join(", ")} (cần ai/ hoặc guide/ khớp timeline). Thêm --allow-gaps để dựng bản nháp có chỗ trống.`);
  const pub = path.join(ROOT, "public", "_film", c.slug, c.format);
  fs.rmSync(pub, { recursive: true, force: true }); fs.mkdirSync(pub, { recursive: true });
  const pictures = pics.filter(Boolean).map((p) => { const dst = path.join(pub, p.src.replace("/", "_")); fs.copyFileSync(path.join(c.dir, p.src), dst); return { ...p, src: `_film/${c.slug}/${c.format}/${path.basename(dst)}` }; });
  const tmp = process.env.REMOTION_TMP || path.join(ROOT, ".cache", "remotion-tmp"); fs.mkdirSync(tmp, { recursive: true }); process.env.TEMP = process.env.TMP = tmp;
  const { bundle } = await import("@remotion/bundler"), { renderMedia, selectComposition } = await import("@remotion/renderer");
  const serveUrl = await bundle({ entryPoint: path.join(ROOT, "src", "index.ts"), publicDir: path.join(ROOT, "public"), outDir: path.join(ROOT, ".cache", "bundle") });
  const chrome = ["C:/Program Files/Google/Chrome/Application/chrome.exe", "/usr/bin/google-chrome"].find((x) => fs.existsSync(x));
  const inputProps = { timeline: c.tl, pictures, mode: q === "final" ? "final" : "preview" };
  const composition = await selectComposition({ serveUrl, id: "FoodAssembly", inputProps, browserExecutable: chrome });
  const out = path.join(c.dir, `${c.slug}-${c.format}-${c.tl.width}x${c.tl.height}-${q}.silent.mp4`);
  await renderMedia({ composition, serveUrl, codec: "h264", outputLocation: out, inputProps, crf: 18, muted: true, browserExecutable: chrome,
    concurrency: Math.min(6, Math.max(2, Math.floor(os.cpus().length / 3))) });
  // what this video is made of, read by food.mjs mux/qa: the source, the timeline it matches, the clip per segment
  writeJson(out.replace(/\.mp4$/, ".json"), { source: "film", quality: q, fingerprint: c.tl.fingerprint, at: new Date().toISOString(),
    segments: pics.map((p, i) => ({ id: segs[i].id, kind: p?.kind ?? null, approved: !!p?.approved, key: segmentKey(c.tl, segs[i]) })) });
  console.log(`${rel(out)}: ${pictures.filter((p) => p.kind === "blender").length} đoạn Blender final, ${pictures.filter((p) => p.kind === "guide").length} đoạn bản mốc. Tiếp: food.mjs mix, mux, qa.`);
};

try {
  if (cmd === "check") check();
  else if (cmd === "segments") segments();
  else if (cmd === "guide") await guide();
  else if (cmd === "ai") ai();
  else if (cmd === "approve") approve();
  else if (cmd === "assemble") await assemble();
  else console.log(fs.readFileSync(new URL(import.meta.url), "utf8").split("\n").filter((l) => l.startsWith("//")).join("\n"));
} catch (e) { console.error(e instanceof ConfigError ? e.message : e?.stack ?? e); process.exit(1); }
