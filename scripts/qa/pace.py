"""Pace check for one episode (2026-11-24, targets agreed with the user in VISUAL_DENSITY.md):
  - people:  share of shots with hands or faces            reference 60-70 %, NOT a pass/fail check (2026-11-24 review):
             a dough shot needs the hands on the dough, a cross-section needs the crumb; adding a face to reach a quota
             makes the food smaller. Each shot must show its subject clearly instead.
  - food:    share of shots that show the dish              target ~70 %
  - still:   share of 0.5 s steps that are nearly frozen    target <= 3 %   (delta < 3 on a 0-255 scale, as in the study)
  - motion:  median delta between 0.5 s steps               target >= 16; >= 8 when more than half of the time
             outside static / hold shots is "process" shots (spec v2 V05: food handling under the T07 3 % push is calm by
             design; the threshold still catches a dead frame)
  - speech:  words per second of narration                  Short 2.8-3.0, Long 2.4-2.6
People and food come from the storyboard notes: the 6-part note format of prompts/storyboard-rules.md
"mục_đích_cắt: ...; người: ...; món: ...; máy: ...; sáng: ...; tiếng: ..." (the older 5-part form without mục_đích_cắt
too) is read exactly; a shot with pace "process" or params.dish always shows the food; older free-text notes are
classified by keywords for ANY dish (no episode's own words in this shared file, 2026-11-29 spec T07 / L7), and the
report says so ("ước lượng").
Stillness: a shot declared "static": true (or a "hold" camera after its settle) stands still on purpose (a close-up of
food changing, Rick "Cashiers" 0:01-0:03.5): its 0.5 s steps are left out of the still and motion targets and
reported on their own line, so the director still sees how much of the film is held.
    python scripts/qa/pace.py <storyboard.json> <timeline.json> <video or -> <out.md>
Exit code 1 when a measured value misses its target.
"""
import json, re, subprocess, sys
import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PEOPLE_WORDS = re.compile(r"nhân vật|thợ|người|khách|tay |bàn tay|mặt |lính|sĩ quan|bà |ông |cô |chú |baker|hand|face|character|crowd", re.I)
# generic food words for any dish (whole words only: "cá" must not match "các")
FOOD_WORDS = re.compile(r"(?<!\w)(?:món|bánh|bột|bơ|nồi|chảo|tô|bát|đĩa|nước dùng|nước mắm|thịt|tôm|cá|rau|mì|phở|bún|cơm|xèo|chiên|nướng|hấp|luộc|pan|wok|pot|bowl|dish|plate|batter|broth|noodles?|meat|shrimp|sauce|sizzle|fry|cook|food|meal|dough|butter|bread)(?!\w)", re.I)
EMPTY = {"", "-", "—", "không", "none", "no", "ẩn"}


def field(note, key):
    m = re.search(rf"(?:^|;)\s*{key}\s*:\s*([^;]*)", note or "", re.I)
    return m.group(1).strip() if m else None


def present(v):
    """a note field that names something: not empty, not "không" / "none" (also "không có (máy cao)", "none - wide")"""
    if v is None:
        return False
    w = v.strip().lower()
    return bool(w) and w not in EMPTY and not w.startswith(("không", "none", "no ", "- "))


def has_dish(s):
    """a process shot is food handling by definition; params.dish names the dish on screen"""
    return s.get("pace") == "process" or bool((s.get("params") or {}).get("dish"))


def classify(shots):
    rows, exact = [], 0
    for s in shots:
        note = s.get("note") or ""
        p, f = field(note, "người"), field(note, "món")
        if p is not None or f is not None:
            exact += 1
            rows.append((s["id"], present(p), has_dish(s) or present(f)))
        else:
            rows.append((s["id"], bool(PEOPLE_WORDS.search(note)), has_dish(s) or bool(FOOD_WORDS.search(note))))
    return rows, exact


def held_spans(tl):
    """[(start s, end s)] of the stretches that stand still on purpose: whole "static" shots, "hold" shots after the settle"""
    fps, out = tl["fps"], []
    for s in tl["shots"]:
        if s.get("static"):
            out.append((s["a"] / fps, s["b"] / fps))
        elif s.get("hold"):
            out.append(((s["a"] + int(s["hold"].get("settleFrames", 0))) / fps, s["b"] / fps))
    return out


MOTION_TARGET, MOTION_PROCESS_TARGET, PROCESS_SHARE = 16.0, 8.0, 0.5


def motion_target(tl):
    """(target, share of the non-held time in "process" shots): the process target when that share passes PROCESS_SHARE"""
    fps, held = tl["fps"], held_spans(tl)
    proc = tot = 0.0
    for s in tl["shots"]:
        a, b = s["a"] / fps, s["b"] / fps
        free = (b - a) - sum(max(0.0, min(b, hb) - max(a, ha)) for ha, hb in held)
        tot += free
        if s.get("pace") == "process":
            proc += free
    share = proc / tot if tot > 0 else 0.0
    return (MOTION_PROCESS_TARGET if share > PROCESS_SHARE else MOTION_TARGET), share


def motion(video):
    """mean absolute difference between frames 0.5 s apart (gray, 180x320), on a 0-255 scale"""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", video, "-vf", "fps=2,scale=180:320,format=gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 320, 180).astype(np.float32)
    if len(fr) < 2:
        return None
    return np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))


def main():
    sb_path, tl_path, video, out = sys.argv[1:5]
    sb, tl = json.load(open(sb_path, encoding="utf-8")), json.load(open(tl_path, encoding="utf-8"))
    rows, exact = classify(sb["shots"])
    n = len(rows) or 1
    people = sum(r[1] for r in rows) / n
    food = sum(r[2] for r in rows) / n
    words = tl.get("words") or []
    voice = (words[-1]["e"] - words[0]["s"]) if len(words) > 1 else 0
    wps = len(words) / voice if voice > 0 else None
    short = tl.get("format") == "short"
    lo, hi = (2.8, 3.0) if short else (2.4, 2.6)
    d = motion(video) if video != "-" else None
    held = held_spans(tl)
    # step k compares the frames at k * 0.5 s and (k + 1) * 0.5 s: it is held when both ends sit in held stretches
    inside = lambda t: any(a - 1e-6 <= t <= b + 1e-6 for a, b in held)
    keep = np.array([not (inside(k * 0.5) and inside((k + 1) * 0.5)) for k in range(len(d))], dtype=bool) if d is not None else None
    held_sec = 0.5 * int((~keep).sum()) if keep is not None else sum(b - a for a, b in held)
    dm = d[keep] if d is not None and keep.any() else None
    still = float((dm < 3).mean()) if dm is not None else None
    med = float(np.median(dm)) if dm is not None else None
    mt, pshare = motion_target(tl)
    checks = [
        ("Shot có người hoặc tay", f"{people * 100:.0f} %", "60–70 % (tham khảo)", None),
        ("Shot có món ăn", f"{food * 100:.0f} %", "khoảng 70 %", 0.6 <= food),
        ("Bước 0,5 s đứng yên (ngoài shot static/hold)", "-" if still is None else f"{still * 100:.1f} %", "≤ 3 %", None if still is None else still <= 0.03),
        ("Chuyển động (trung vị Δ, ngoài shot static/hold)", "-" if med is None else f"{med:.1f}",
         f"≥ {mt:g}" + (f" (shot process {pshare * 100:.0f} % thời lượng)" if mt == MOTION_PROCESS_TARGET else ""), None if med is None else med >= mt),
        ("Đứng yên có chủ đích (static/hold)", f"{held_sec:.1f} s / {tl.get('durationSec', 0):.1f} s", "đạo diễn tự cân", None),
        ("Tốc độ lời", "-" if wps is None else f"{wps:.2f} từ/s", f"{lo}–{hi} từ/s", None if wps is None else lo - 0.05 <= wps <= hi + 0.05),
    ]
    how = "đọc đúng mục 'người:' / 'món:' của ghi chú" if exact == len(rows) else f"{exact}/{len(rows)} shot có ghi chú theo mục (người: / món:); còn lại ước lượng theo từ khóa"
    md = [f"# Kiểm nhịp: {tl.get('slug')} / {tl.get('format')}", "",
          f"- Storyboard: {len(rows)} shot ({how})", f"- Video: {video if video != '-' else '(chưa có, bỏ qua phần chuyển động)'}", "",
          "| Chỉ số | Đo được | Mục tiêu | Đạt |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {'-' if ok is None else 'đạt' if ok else 'CHƯA'} |" for a, b, c, ok in checks]
    md += ["", "## Shot không có người", ", ".join(r[0] for r in rows if not r[1]) or "(không có)"]
    open(out, "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("\n".join(md[:len(checks) + 7]))
    sys.exit(0 if all(ok is not False for *_, ok in checks) else 1)


if __name__ == "__main__":
    main()
