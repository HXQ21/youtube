"""Snapshot of every brand.py drawing that existed before the 2026-11-29 expression work (T08), so a change to the face
system can be checked to leave every old expression stroke-for-stroke identical (the channel's character design).

  python tests/draw_golden.py write <file.json>     record the current drawings
  python tests/draw_golden.py check <file.json>     redraw and compare; exit 1 on any difference

No Blender needed: brand.draw_front writes plain primitives through pen.Pen.
"""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender", "draw"))
from pen import Pen
import brand

OLD_EXPR = ["neutral", "listen", "smile", "smile_closed", "relief", "relief_open", "grin", "laugh", "shock", "whistle",
            "nervous", "pained", "dazed", "stern", "lick"]
WHO = [("chef", 0), ("chef", 1), ("baker", 2), ("towns", 1), ("paris", 0), ("worker", 3), ("apprentice", 2), ("modern", 1)]
HANDS = [None, [(180, 560), None], [(200, 600), (420, 520)]]


def cases():
    for who, v in WHO:
        o = brand.outfit(who, v)
        for expr in OLD_EXPR:
            for blink in (False, True):
                for hands in HANDS:
                    for layer in ("full", "head", "torso"):
                        yield f"{who}|{v}|{expr}|{blink}|{hands}|{layer}", dict(o=o, expr=expr, blink=blink, hands=hands, layer=layer)
        for face in (("happy", "high", "grin"), ("blink", "high", "flat"), ("dot", "worried", "wave")):
            yield f"{who}|{v}|face{face}", dict(o=o, expr="listen", face=face)
        for look in (-1.0, 0.5):
            yield f"{who}|{v}|look{look}", dict(o=o, expr="neutral", look=look)


def digest(kw):
    p = Pen()
    o = kw.pop("o")
    brand.draw_front(p, o, **kw)
    return hashlib.sha1(json.dumps(p.prims, default=str).encode()).hexdigest()


def main():
    mode, path = sys.argv[1], sys.argv[2]
    now = {k: digest(dict(kw)) for k, kw in cases()}
    if mode == "write":
        json.dump(now, open(path, "w"), indent=0)
        print(f"wrote {len(now)} drawings")
        return
    old = json.load(open(path))
    diff = [k for k in old if now.get(k) != old[k]]
    print(f"{len(old)} drawings compared, {len(diff)} differ" + (": " + ", ".join(diff[:10]) if diff else ""))
    sys.exit(1 if diff else 0)


if __name__ == "__main__":
    main()
