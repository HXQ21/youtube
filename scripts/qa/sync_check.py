"""Picture sync of an assembled film against its Blender renders (2026-11-29 spec T03).

  python scripts/qa/sync_check.py <assembled.silent.mp4> <segments.json> <guide dir> [--fps 30]

For every segment, a few timeline frames f away from any dissolve overlap are read from the assembled video and
compared (mean absolute difference on a 270 px wide greyscale copy) with the frames start + (f - a) + lag of
guide/sNN.mp4 for lag = -8..+8. The lag with the smallest difference is the real offset: 0 means picture frame ==
timeline frame. Prints one JSON line; exit code 1 when any segment's best lag is not 0.
"""
import json, os, subprocess, sys
import numpy as np

W = 270


def frames(video, idx, fps, h):
    """greyscale frames at the given 0-based frame indices"""
    out = {}
    for i in idx:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{i / fps:.5f}", "-i", video, "-frames:v", "1", "-vf", f"scale={W}:{h}",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        if len(raw) == W * h:
            out[i] = np.frombuffer(raw, dtype=np.uint8).astype(np.float32)
    return out


def main():
    a = sys.argv[1:]
    video, segs, gdir = a[0], json.load(open(a[1], encoding="utf-8"))["segments"], a[2]
    fps = float(a[a.index("--fps") + 1]) if "--fps" in a else 30.0
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", video],
                                      capture_output=True, text=True).stdout)["streams"][0]
    h = int(round(W * probe["height"] / probe["width"] / 2) * 2)
    rows, ok = [], True
    for g in segs:
        pre, post = int(g.get("pre", 0)), int(g.get("post", 0))
        lo, hi = g["a"] + (6 if pre else 0) + 2, g["b"] - (6 if post else 0) - 3       # outside the dissolve overlap
        pick = sorted({lo, (lo + hi) // 2, hi})
        film = frames(video, pick, fps, h)
        guide = os.path.join(gdir, f"{g['id']}.mp4")
        best = []
        for f in pick:
            if f not in film:
                continue
            want = pre + (f - g["a"])
            cand = frames(guide, [want + lag for lag in range(-8, 9) if want + lag >= 0], fps, h)
            err = {k - want: float(np.abs(v - film[f]).mean()) for k, v in cand.items()}
            # a still stretch matches several lags equally (h.264 noise only): then the smallest |lag| among them counts
            m = min(err.values())
            lag = min((k for k, v in err.items() if v <= m + 0.05), key=abs)
            best.append({"frame": f, "bestLag": lag, "diffAtLag0": round(err.get(0, -1), 2), "diffBest": round(err[lag], 2),
                         "diffAtLag6": round(err.get(6, -1), 2), "diffAtLagMinus6": round(err.get(-6, -1), 2)})
        seg_ok = bool(best) and all(b["bestLag"] == 0 for b in best)
        ok &= seg_ok
        rows.append({"segment": g["id"], "pre": pre, "post": post, "ok": seg_ok, "checks": best})
    print(json.dumps({"ok": ok, "segments": rows}))
    sys.exit(0 if ok else 1)


main()
