// Staging fields of the 2026-11-28 pipeline plan (RicksClips study): focus, hold camera, contact frame, contact sounds.
// Fixture tests/fixtures/banhxeo-9s: a 9 s scene (batter poured into a hot pan, contact at 2.4 s = frame 72) with a
// hand-made word timing, so no ElevenLabs call and no credits.   node --test tests/
import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "food-staging-"));
const epDir = path.join(tmp, "episodes");
const FIX = path.resolve("tests/fixtures/banhxeo-9s");
fs.cpSync(FIX, path.join(epDir, "banhxeo-9s"), { recursive: true });
process.env.FOOD_EPISODES_DIR = epDir;
process.env.FOOD_OUT_DIR = path.join(tmp, "out");
const cfg = await import("../scripts/lib/config.mjs");
const tlm = await import("../scripts/lib/timeline.mjs");
const sbFile = path.join(epDir, "banhxeo-9s", "short", "storyboard.json");
const sb0 = fs.readFileSync(sbFile, "utf8");
const withStoryboard = (fn) => { const j = JSON.parse(sb0); fn(j); fs.writeFileSync(sbFile, JSON.stringify(j)); };
const build = () => { const ep = cfg.loadEpisode("banhxeo-9s", "short"); return { ep, tl: tlm.buildTimeline(ep, cfg.readJson(ep.p.transcript)) }; };

test("9 s scene: cuts at 2.2 / 5.5 / 7.5 s, contact of the pour at 2.4 s = frame 72, hold camera after a 6-frame settle", () => {
  fs.writeFileSync(sbFile, sb0);
  const { ep, tl } = build();
  assert.deepEqual(ep.errors, []);
  assert.deepEqual(tlm.checkTimeline(tl), []);
  assert.equal(tl.totalFrames, 270);
  assert.deepEqual(tl.shots.map((s) => [s.id, s.a, s.b]), [["x1", 0, 66], ["x2", 66, 165], ["x3", 165, 225], ["x4", 225, 270]]);
  const x2 = tl.shots[1];
  assert.equal(x2.contact.frame, 72); assert.equal(x2.contact.sec, 2.4); assert.equal(x2.contact.local, 6);
  assert.deepEqual(x2.hold, { settleFrames: 6, holdFrames: 60 });
  assert.equal(x2.focus, "FOOD-batter"); assert.equal(x2.cameraBehavior, "hold");
  assert.deepEqual(tlm.checkStaging(tl), []);
});

test("contact sounds: trigger_frame = contact_frame (0 frames off), sec = frame / fps", () => {
  fs.writeFileSync(sbFile, sb0);
  const { tl } = build();
  const sfx = tl.events.filter((e) => e.trigger === "contact");
  assert.deepEqual(sfx.map((e) => [e.name, e.frame]), [["pour", 15], ["sizzle", 72], ["sizzle", 170]]);
  for (const e of sfx) {
    assert.equal(e.frame, tl.shots.find((s) => s.id === e.shot).contact.frame);
    assert.equal(e.sec, +(e.frame / tl.fps).toFixed(3));
  }
});

test("staging warnings: no opening action, a hold too short to stand still, a contact while the camera still settles, a silent contact", () => {
  withStoryboard((j) => {
    delete j.shots[0].contact;                                             // opening shot without a physical action
    j.shots[1].holdFrames = 96; j.shots[1].settleFrames = 9;                // 99-frame shot: only 90 still frames
    j.shots[2].contact.sfx = [];                                           // contact with no sound
  });
  const w = tlm.checkStaging(build().tl).join("\n");
  assert.match(w, /x1: 2 giây đầu chưa có hành động vật lý/);
  assert.match(w, /x2: máy "hold" chỉ đứng yên 3\.00s, cần 3\.20s/);
  assert.match(w, /x2: điểm chạm ở 0\.20s sau đầu shot, máy còn đang đẩy vào \(0\.30s\)/);
  assert.match(w, /x3: điểm chạm chưa có tiếng/);
  fs.writeFileSync(sbFile, sb0);
});

test("schema: hold fields need cameraBehavior hold, hold and static exclude each other, a contact needs exactly one anchor, contact outside its shot is an error", () => {
  withStoryboard((j) => { j.shots[0].holdFrames = 30; });
  assert.match(build().ep.errors.join("\n"), /x1: holdFrames\/settleFrames chỉ dùng với cameraBehavior: "hold"/);
  withStoryboard((j) => { j.shots[1].static = true; });
  assert.match(build().ep.errors.join("\n"), /x2: chọn một trong hai: static: true/);
  withStoryboard((j) => { j.shots[1].contact.at = { segment: "t02", word: "hiss" }; });
  assert.throws(() => cfg.loadEpisode("banhxeo-9s", "short"), /contact cần đúng một trong hai/);
  withStoryboard((j) => { j.shots[1].holdFrames = 12; });
  assert.throws(() => cfg.loadEpisode("banhxeo-9s", "short"), /holdFrames/);
  withStoryboard((j) => { j.shots[0].contact.afterSec = 3.0; });
  assert.throws(() => build(), /x1: điểm chạm ở frame 90 .* nằm ngoài shot \[0, 66\)/);
  fs.writeFileSync(sbFile, sb0);
});

test("mix: each contact sound starts on the first sample of its frame, the report says so", { timeout: 120000 }, () => {
  fs.writeFileSync(sbFile, sb0);
  const { tl } = build();
  const dir = path.join(tmp, "mix"), tf = path.join(tmp, "timeline.json");
  fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(tf, JSON.stringify(tl));
  const py = process.platform === "win32" ? "python" : "python3";
  // the synthesized sounds (an empty FOOD_SFX_DIR): the test measures timing, independent of the real recordings in
  // public/assets/sfx (spec v2 V07 added CC0 loops whose fire / oil crackle sounds through the gap before the contact)
  const nosfx = path.join(tmp, "nosfx"); fs.mkdirSync(nosfx, { recursive: true });
  const r = spawnSync(py, ["scripts/audio/mix.py", tf, "-", dir, "--force"], { encoding: "utf8", env: { ...process.env, FOOD_SFX_DIR: nosfx } });
  assert.ok([0, 2].includes(r.status), r.stderr || r.stdout);              // 2 = loudness target missed (no voice): fine here
  const rep = JSON.parse(fs.readFileSync(path.join(dir, "mix_report.json"), "utf8"));
  const siz = rep.sfx.find((x) => x.name === "sizzle" && x.frame === 72);
  assert.equal(siz.sec, 2.4); assert.equal(siz.trigger, "contact");
  // the sfx stem: silent just before frame 72, sound right on it (pour has ended by 1.4 s, nothing else plays there)
  const buf = fs.readFileSync(path.join(dir, "sfx.wav")), data = buf.subarray(44), at = Math.round(72 * 48000 / 30);
  const peak = (a, b) => { let m = 0; for (let i = a; i < b; i++) m = Math.max(m, Math.abs(data.readInt16LE(i * 4))); return m; };
  assert.equal(peak(at - 480, at), 0, "silence in the 10 ms before the contact frame");
  assert.ok(peak(at, at + 480) > 200, "the sizzle starts on the contact frame");
});

test("expression change follows the sample scene: brows 0, eyes inside a blink, new eyes at 6, mouth and nod at 9, overshoot within 4 frames", () => {
  const py = process.platform === "win32" ? "python" : "python3";
  const r = spawnSync(py, ["-c", "import json,sys; sys.path.insert(0,'blender/draw'); import people; print(json.dumps([people.react(k/30,0,'listen',('happy','high','grin')) for k in range(16)]))"], { encoding: "utf8" });
  assert.equal(r.status, 0, r.stderr);
  const f = JSON.parse(r.stdout.trim());
  assert.deepEqual(f[0].face, ["dot", "high", "flat"]);              // brows first
  assert.equal(f[3].face[0], "dot"); assert.equal(f[4].face[0], "blink"); assert.equal(f[5].face[0], "blink");
  assert.equal(f[6].face[0], "happy"); assert.equal(f[8].face[2], "flat"); // new eyes at 0.2 s, old mouth still
  assert.equal(f[9].face[2], "grin");                                    // mouth at 0.3 s
  assert.ok(f[10].bob < 0, "the nod goes down first");
  assert.ok(f.slice(11, 13).some((x) => x.bob > 0), "then overshoots up");
  assert.ok(f.slice(13).every((x) => x.bob === 0), "and rests by frame 13");
});

test("orbit camera (B side of the A/B test): needs a focus, orbitDeg only with orbit; the B storyboard loads", () => {
  fs.writeFileSync(sbFile, fs.readFileSync(path.join(FIX, "variants", "storyboard-B.json"), "utf8"));
  const { ep, tl } = build();
  assert.deepEqual(ep.errors, []);
  assert.deepEqual(tl.shots[1].orbit, { deg: 24 }); assert.equal(tl.shots[1].hold, null);
  assert.equal(tl.events.find((e) => e.name === "sizzle" && e.shot === "x2").trigger, "word");
  withStoryboard((j) => { j.shots[0].orbitDeg = 10; });
  assert.match(build().ep.errors.join("\n"), /x1: orbitDeg chỉ dùng với cameraBehavior: "orbit"/);
  withStoryboard((j) => { j.shots[0].cameraBehavior = "orbit"; delete j.shots[0].focus; });
  assert.match(build().ep.errors.join("\n"), /x1: máy "orbit" cần focus/);
  fs.writeFileSync(sbFile, sb0);
});
