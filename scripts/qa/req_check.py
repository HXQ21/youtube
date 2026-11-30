"""Measure the requirements of the 2026-11-28 pipeline plan (RicksClips study) on one rendered segment.

  python scripts/qa/req_check.py <guide segment dir> <timeline.json> <segment start frame> [<mix_report.json> | -]

Reads the rendered frames (f####.png, render frame r = timeline frame a + r - 1), track.json written by blender/shot.py,
the timeline and the mix report. Prints one row per measurement: requirement id (research/ricksclips/
YEU-CAU-tai-lieu-2026-11-28.md), value, threshold, ĐẠT / KHÔNG ĐẠT / CHƯA ĐO, and writes requirements_check.json next to
the frames. Thresholds are the plan's (camera still 0.8-1.2 s, sound 0 frames off, ducking -18..-22 dB) or, where the
plan gives none, stated here as a number so a change is a visible decision.
"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from PIL import Image

STILL_MM, STILL_DEG = 0.5, 0.02          # per frame: less than this is a camera standing still
GRIP_M = 0.03                            # the hand within 3 cm of the tool = holding it (3D distance)
GRIP_PX = 24                             # and on screen: the hand drawn within 24 px of the tool (full 1080 x 1920)
HOLD_M = 0.005                           # a 3D cook's hand on its tool (RIG_CAST holds, spec v2 V05): within 5 mm
REACT_MIN, REACT_X = 6.0, 2.0            # change in the food box after the contact (0-255), and x the change before it
SPEC_LUMA, SPEC_OVER = 0.82, 0.20        # a specular pixel: bright, and well above the food's median
SPEC_SHARE = (0.002, 0.30)               # share of the food box that shines: some, not all
HALF_CONTRAST = 0.06                     # highlight minus median at 50 % screen brightness, still visible
SHADOW_RATIO = 0.92                      # ring right outside the vessel vs a ring further out: darker = contact shadow
DUCK = (-22.0, -18.0)


def luma(path):
    return np.asarray(Image.open(path).convert("L"), dtype=np.float32) / 255.0


def crop(img, box, pad=0.0):
    h, w = img.shape
    x0, y0, x1, y1 = box
    x0, x1 = max(0, int((x0 - pad) * w)), min(w, int((x1 + pad) * w))
    y0, y1 = max(0, int((y0 - pad) * h)), min(h, int((y1 + pad) * h))
    return img[y0:y1, x0:x1] if x1 > x0 + 2 and y1 > y0 + 2 else None


def ring(img, box, d0, d1):
    """mean luma of the four bands [d0, d1] (frame fractions) outside the box: left, right, top, bottom"""
    h, w = img.shape
    x0, y0, x1, y1 = box
    out = []
    for xa, ya, xb, yb in ((x0 - d1, y0, x0 - d0, y1), (x1 + d0, y0, x1 + d1, y1), (x0, y0 - d1, x1, y0 - d0), (x0, y1 + d0, x1, y1 + d1)):
        xa, xb, ya, yb = max(0, int(xa * w)), min(w, int(xb * w)), max(0, int(ya * h)), min(h, int(yb * h))
        out.append(float(img[ya:yb, xa:xb].mean()) if xb > xa and yb > ya else None)
    return out


def main():
    gdir, tlf, a = sys.argv[1], sys.argv[2], int(sys.argv[3])
    mixf = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "-" else None
    tl = json.load(open(tlf, encoding="utf-8"))
    track = json.load(open(os.path.join(gdir, "track.json"), encoding="utf-8"))
    frames = {int(k): v for k, v in track["frames"].items()}
    fps = tl["fps"]
    rf = lambda tf: tf - a + 1                                    # timeline frame -> render frame
    have = lambda r: os.path.exists(os.path.join(gdir, f"f{r:04d}.png"))
    img = lambda r: luma(os.path.join(gdir, f"f{r:04d}.png"))
    shots = [s for s in tl["shots"] if any(v["shot"] == s["id"] for v in frames.values())]
    rows = []

    def row(rid, what, value, thr, ok):
        rows.append({"id": rid, "what": what, "value": value, "threshold": thr, "status": "CHƯA ĐO" if ok is None else ("ĐẠT" if ok else "KHÔNG ĐẠT")})

    # D1 / A1: an action with the food in the first 2 s
    first = tl["shots"][0]
    acts = [e["frame"] for e in tl["events"] if e["shot"] == first["id"] and e["type"] == "action"]
    f1 = first["contact"]["frame"] if first.get("contact") else (min(acts) if acts else None)
    row("D1", "2 giây đầu có hành động vật lý với món", f"frame {f1}" if f1 is not None else "không có", "< frame 60", f1 is not None and f1 < 2 * fps)
    # D2 / B9: hold camera stands still long enough, after a settle that moves in
    for s in shots:
        rs = sorted(r for r, v in frames.items() if v["shot"] == s["id"])
        mv = []
        for r0, r1 in zip(rs, rs[1:]):
            c0, c1 = np.array(frames[r0]["cam"]), np.array(frames[r1]["cam"])
            dt = float(np.linalg.norm(c1[:3] - c0[:3])) * 1000
            dq = abs(float(np.dot(c0[3:], c1[3:])))
            da = float(np.degrees(2 * np.arccos(min(1.0, dq))))
            mv.append((dt, da))
        still = [dt < STILL_MM and da < STILL_DEG for dt, da in mv]
        run = best = 0
        for x in still:
            run = run + 1 if x else 0
            best = max(best, run)
        if s.get("hold"):
            need = s["hold"]["holdFrames"]
            settle_move = sum(dt for dt, _ in mv[: s["hold"]["settleFrames"]])
            row("D2", f"shot {s['id']}: máy đứng yên sau khi đẩy vào", f"{best + 1} frame ({(best + 1) / fps:.2f}s), đẩy vào {settle_move:.0f} mm",
                f">= {need} frame ({need / fps:.2f}s)", best + 1 >= need and settle_move > 1)
        elif s.get("orbit"):
            row("E5", f"shot {s['id']}: máy orbit (bản B) chuyển động", f"đứng yên tối đa {best + 1} frame", "máy luôn chuyển động", best + 1 < 6)
    # D3a / B6: the hand holds the tool
    for g in track.get("grips", []):
        d0, dm = g.get("distAtGrip"), g.get("distMaxAfter")
        row("D3", f"{g['cid']} tay {g['hand']} cầm {g['prop']} ({'thân 3D' if g.get('rig') == 'Rig' else 'thẻ phẳng'})",
            f"{d0} m lúc cầm, tối đa {dm} m sau", f"<= {GRIP_M} m", None if d0 is None else (d0 <= GRIP_M and dm <= GRIP_M))
        px = g.get("screenPxMax")
        row("D3", f"{g['cid']} tay {g['hand']} trùng cán {g['prop']} trên khung hình", f"lệch tối đa {px} px" if px is not None else "không đo được",
            f"<= {GRIP_PX} px (khung 1080x1920)", None if px is None else px <= GRIP_PX)
    # D3a for the 3D cook (spec v2 V05, F1): a hand of a RIG_CAST character holds its tool through its IK target
    # (rig_chef.attach_hand_to_prop), measured by blender/shot.py write_track as track["holds"]: every held frame within 5 mm
    for h in track.get("holds", []):
        row("D3", f"{h['cid']} tay {h['hand']} bám {h['grip']} (nhân vật 3D, {h['frames']} khung)",
            f"cách tối đa {h['maxDist'] * 1000:.1f} mm, {h['over5mm']} khung quá 5 mm", "<= 5 mm, 0 khung quá 5 mm",
            h["maxDist"] <= HOLD_M and h["over5mm"] == 0)
    # D3b / A3: the food changes right after the contact
    for s in shots:
        c = s.get("contact")
        if not c:
            continue
        r = rf(c["frame"])
        box = next((frames[x].get("focus") or frames[x].get("cont") for x in (r + 3, r, r - 1) if x in frames and (frames[x].get("focus") or frames[x].get("cont"))), None)
        if box is None or not all(have(x) for x in (r - 5, r - 1, r + 3)):
            row("D3", f"shot {s['id']}: món đổi ngay sau chạm", "không có khung hoặc tiêu điểm", f">= {REACT_MIN}", None)
            continue
        before = float(np.abs(crop(img(r - 1), box, 0.02) - crop(img(r - 5), box, 0.02)).mean() * 255) if frames.get(r - 5, {}).get("shot") == s["id"] else 0.0
        after = float(np.abs(crop(img(r + 3), box, 0.02) - crop(img(r - 1), box, 0.02)).mean() * 255)
        row("D3", f"shot {s['id']}: món đổi ngay sau chạm ({c['reaction'][:40]}…)", f"{after:.1f} sau chạm / {before:.1f} trước",
            f">= {REACT_MIN} và >= {REACT_X}x trước", after >= REACT_MIN and after >= REACT_X * before)
    # D5 / B8 / C5: the food is bright, shines, keeps its shine at 50 % brightness; the vessel casts a contact shadow
    for s in shots:
        fo = s.get("focus") or ""
        if not fo.startswith("FOOD-"):
            continue
        rs = sorted(r for r, v in frames.items() if v["shot"] == s["id"] and v.get("focus"))
        if not rs:
            continue
        r = rs[len(rs) * 2 // 3]
        if not have(r):
            continue
        im, box = img(r), frames[r]["focus"]
        fb = crop(im, box)
        if fb is None:
            continue
        med = float(np.median(fb))
        row("D5", f"shot {s['id']}: món sáng hơn trung bình khung (frame {r})", f"{fb.mean():.3f} / khung {im.mean():.3f}", "món >= khung", fb.mean() >= im.mean())
        share = float(((fb >= SPEC_LUMA) & (fb >= med + SPEC_OVER)).mean())
        row("D5", f"shot {s['id']}: món có điểm bóng (specular)", f"{share * 100:.2f} % diện tích món", f"{SPEC_SHARE[0] * 100:.1f}–{SPEC_SHARE[1] * 100:.0f} %",
            SPEC_SHARE[0] <= share <= SPEC_SHARE[1])
        half = (float(np.percentile(fb, 99)) - med) * 0.5
        row("D5", f"shot {s['id']}: điểm bóng còn thấy ở 50 % độ sáng màn hình", f"chênh {half:.3f}", f">= {HALF_CONTRAST}", half >= HALF_CONTRAST)
        cb = frames[r].get("cont")
        if cb:
            near, far = ring(im, cb, 0.0, 0.025), ring(im, cb, 0.05, 0.075)
            ratios = [n / f for n, f in zip(near, far) if n is not None and f is not None and f > 0.02]
            m = min(ratios) if ratios else None
            row("C5", f"shot {s['id']}: bóng đổ tiếp xúc quanh {frames[r].get('contName')} (gần đúng)", f"tối nhất {m:.2f}" if m else "không đo được",
                f"<= {SHADOW_RATIO}", None if m is None else m <= SHADOW_RATIO)
    # D6 / B11: contact sounds on the contact frame; B12 ducking
    if mixf and os.path.exists(mixf):
        rep = json.load(open(mixf, encoding="utf-8"))
        cframes = {s["id"]: s["contact"]["frame"] for s in tl["shots"] if s.get("contact")}
        for e in rep.get("sfx", []):
            if e.get("trigger") != "contact":
                continue
            want = next((f for f in cframes.values() if f == e["frame"]), None)
            off = abs(e["sec"] * fps - e["frame"]) if want is not None else None
            row("D6", f"tiếng {e['name']} ở frame chạm {e['frame']}", f"lệch {off:.2f} frame" if off is not None else "không khớp điểm chạm", "<= 1 frame (mục tiêu 0)",
                off is not None and off <= 1.0)
        u = rep.get("musicUnderVoiceDb")
        row("B12", "nhạc dưới giọng", f"{u} dB" if u is not None else "chưa có giọng thật", f"{DUCK[0]:.0f}..{DUCK[1]:.0f} dB", None if u is None else DUCK[0] <= u <= DUCK[1])
    else:
        row("D6", "tiếng chạm đúng frame", "chưa có mix_report.json", "<= 1 frame", None)
    json.dump(rows, open(os.path.join(gdir, "requirements_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    w = max(len(x["what"]) for x in rows)
    for x in rows:
        print(f"  {x['id']:<4} {x['status']:<10} {x['what']:<{w}}  {x['value']}  (ngưỡng {x['threshold']})")
    n_bad = sum(x["status"] == "KHÔNG ĐẠT" for x in rows)
    print(f"  => {sum(x['status'] == 'ĐẠT' for x in rows)} đạt, {n_bad} không đạt, {sum(x['status'] == 'CHƯA ĐO' for x in rows)} chưa đo")
    sys.exit(1 if n_bad else 0)


main()
