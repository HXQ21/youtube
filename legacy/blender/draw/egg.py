# The cast redrawn in the RicksClips3000 STYLE (2026-11-28, the user: "thiết kế 1 bộ các nhân vật dựa trên risk clip",
# "Bộ mới thay bộ cũ", chef and baker first for approval). Original characters, only the style is taken from the study
# (research/ricksclips/sheets/B_characters_scale.jpg):
#   egg-shaped ivory head with a soft cool shadow on the side away from the light; no ears, no nose, no blush; small
#   dark eyes, short thick brows, a small mouth; a small bean torso with shaded clothes; long thin dark stick legs (about
#   45 % of the height) and stick arms, small round hands, small dark shoes; near-black outline of medium weight.
# Same design space and API as brand.py (600 x 1000 units, y DOWN, soles at y = 975; outfit, BUILD, FACES, draw_front
# with layers "full" / "torso" / "head", draw_side), so the flat card, the hybrid rig (rig25) and the cast sheet use it.
import math
from pen import rad, ell_pts, mix_hex
from brand import rrect, qcurve, _Mute

INK = "#1e1a1a"
IVORY = "#f3eee6"
SHADE = "#9aa1b4"          # cool grey of the shadow side of a white head
OL = 6
LIGHT = rad(-135)          # light from the upper left (y down): the shadow sits low right

# head centre / radii, neck, torso bottom, torso top / bottom half widths, leg stroke, apron drop
BUILD = {
    # head about 30 % of the height (RicksClips), small bean torso, legs about 42 %
    "egg_adult": dict(rx=112, ry=124, hc=232, neck=352, tb=590, tw0=50, tw1=78, leg=9, apron=30),
    "egg_stout": dict(rx=116, ry=126, hc=234, neck=356, tb=596, tw0=56, tw1=98, leg=10, apron=34),
}

FACES = {   # eyes, brows, mouth (brows always drawn: they carry the expression in this style)
    "neutral": ("dot", "flat", "flat"),
    "listen": ("dot", "flat", "flat"),
    "smile": ("dot", "flat", "smile"),
    "smile_closed": ("happy", "flat", "smile"),
    "relief": ("happy", "flat", "smile"),
    "relief_open": ("happy", "high", "grin"),
    "grin": ("happy", "high", "grin"),
    "laugh": ("squeeze", "high", "laugh"),
    "shock": ("wide", "high", "O"),
    "whistle": ("dot", "flat", "O"),
    "nervous": ("dot", "worried", "wave"),
    "pained": ("squeeze", "worried", "frown"),
    "dazed": ("half", "flat", "wave"),
    "stern": ("half", "angry", "frown"),
    "lick": ("happy", "high", "grin"),
    "sly": ("half", "sly", "smirk"),
}


def outfit(who, v):
    """chef (even v): master cook, double-breasted white jacket, apron, red neckerchief, toque, moustache;
    baker / chef (odd v): journeyman baker, tan work shirt, apron, blue neckerchief, soft cap"""
    if who in ("chef", "baker") and v % 2 == 0:
        return dict(build="egg_stout", skin=IVORY, hat="toque", moustache="#2a1d18",
                    jacket="#f4f1ec", buttons2=True, apron="#fbf9f4", neck="#c8312b", legs="#26211f", shoes="#2a2220")
    return dict(build="egg_adult", skin=IVORY, hat="softcap",
                jacket="#d9c4a0", buttons=True, apron="#f3ede0", neck="#2f5fa8", legs="#26211f", shoes="#3a2a22")


def egg_pts(cx, cy, rx, ry, n=48):
    """an egg: a little wider above the middle, narrower toward the chin"""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = math.sin(a)                       # y down: s < 0 is the top half
        k = 1.0 - 0.07 * s
        pts.append((cx + rx * math.cos(a) * k, cy + ry * s))
    return pts


def bean(cx, y0, y1, w0, w1, n=48):
    """small bean torso: an egg standing on its wide end (narrow shoulders w0, round full belly w1, round bottom)"""
    cy, ry = (y0 + y1) / 2, (y1 - y0) / 2
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = math.sin(a)                       # y down: s > 0 is the lower half
        w = w1 if s > 0 else w1 + (w0 - w1) * (-s) ** 1.6
        pts.append((cx + w * math.cos(a), cy + ry * s))
    return pts


def _shade(p, pts, base, amount=0.3, R=None, light=LIGHT):
    """shaded fill (round soft shadow away from the light) + outline"""
    n = len(pts)
    if R is None:
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        R = max(max(xs) - min(xs), max(ys) - min(ys)) / 2
    p.shadedFill(pts, base, mix_hex(base, SHADE if base.lower() in (IVORY, "#f4f1ec", "#fbf9f4", "#ffffff") else "#3a3d4a", amount), light, R, shift=0.62, r0=0.95, r1=1.45)
    p.poly(pts, None, getattr(p, "ol", OL))


# ---------------------------------------------------------------- face
def eyes(p, cx, ey, dx, kind, look=0.0):
    for side in (-1, 1):
        x = cx + side * dx + look * 5
        if kind == "dot":
            p.ell(x, ey, 7, 10, INK, 0)
        elif kind == "blink":
            p.stroke([(x - 9, ey + 1), (x + 9, ey + 1)], 5, INK)
        elif kind == "happy":
            p.arc(x, ey + 5, 10, 8, 200, 340, 5, INK)
        elif kind == "squeeze":
            p.stroke([(x - side * 8, ey - 7), (x + side * 7, ey), (x - side * 8, ey + 7)], 5, INK)
        elif kind == "wide":
            p.ell(x, ey, 15, 17, "#ffffff", 5)
            p.ell(x + look * 3, ey + 2, 5, 6, INK, 0)
        elif kind == "half":
            p.ell(x, ey + 3, 7, 6, INK, 0)
            p.stroke([(x - 10, ey - 2), (x + 10, ey - 2)], 5, INK)


def brows(p, cx, by, dx, kind):
    for side in (-1, 1):
        x = cx + side * dx
        if kind == "flat":
            p.stroke([(x - 11, by), (x + 11, by)], 7, INK)
        elif kind == "high":
            p.arc(x, by - 2, 12, 7, 200, 340, 7, INK)
        elif kind == "angry":
            p.stroke([(x - side * 13, by - 6), (x + side * 11, by + 6)], 8, INK)
        elif kind == "worried":
            p.stroke([(x - side * 12, by + 5), (x + side * 11, by - 6)], 7, INK)
        elif kind == "sly":
            p.stroke([(x - 11, by + (4 if side < 0 else -4)), (x + 11, by + (4 if side < 0 else -4))], 7, INK)


def mouth(p, kind, mx, my):
    if kind == "smile":
        p.arc(mx, my - 6, 13, 9, 25, 155, 5, INK)
    elif kind == "flat":
        p.stroke([(mx - 8, my), (mx + 8, my)], 5, INK)
    elif kind == "frown":
        p.arc(mx, my + 8, 11, 7, 200, 340, 5, INK)
    elif kind == "smirk":
        p.stroke(qcurve((mx - 9, my + 1), (mx + 3, my + 3), (mx + 11, my - 5), 6), 5, INK)
    elif kind in ("grin", "laugh"):
        w, h = (14, 11) if kind == "grin" else (17, 16)
        pts = [(mx - w, my - 3)] + [(mx - w * math.cos(rad(a)), my - 3 + h * math.sin(rad(a))) for a in range(15, 166, 15)] + [(mx + w, my - 3)]
        p.poly(pts, "#4a1c1c", 5)
        p.clip(pts, lambda: p.ell(mx, my + h * 0.85, w * 0.55, h * 0.4, "#d8616c", 0))
    elif kind == "O":
        p.ell(mx, my + 2, 8, 11, "#4a1c1c", 5)
    elif kind == "wave":
        p.stroke([(mx - 12 + 24 * i / 8, my + 3 * math.sin(i * math.pi / 2)) for i in range(9)], 5, INK)


def moustache(p, mx, my, w, col):
    for side in (-1, 1):
        pts = qcurve((mx, my - 3), (mx + side * w * 0.5, my - 14), (mx + side * w, my + 1), 8) + \
              qcurve((mx + side * w, my + 1), (mx + side * w * 0.75, my + 13), (mx + side * w * 0.4, my + 8), 6)[1:] + \
              qcurve((mx + side * w * 0.4, my + 8), (mx + side * w * 0.15, my + 4), (mx, my + 5), 5)[1:]
        p.poly(pts, col, 4)


# ---------------------------------------------------------------- hair, hats
def hair(p, o, cx, hc, rx, ry):
    if o.get("hair") == "sides":     # a little hair at the temples under the hat
        col = o.get("haircol", "#3a2a22")
        for side in (-1, 1):
            p.poly([(cx + side * rx * 0.66, hc - ry * 0.62), (cx + side * rx * 1.02, hc - ry * 0.18), (cx + side * rx * 0.96, hc + ry * 0.02),
                    (cx + side * rx * 0.8, hc - ry * 0.22), (cx + side * rx * 0.7, hc - ry * 0.38)], col, 4)


def hat(p, o, cx, hc, rx, ry):
    crown = hc - ry
    if o.get("hat") == "toque":       # tall pleated chef's hat, shaded like the head
        bw, by0, by1 = rx * 0.78, crown - 34, crown + 24
        top = ell_pts(cx, by0 - 10, bw * 1.2, 46, 180, 360, n=28)
        puff = top + [(cx + bw, by0 + 4), (cx - bw, by0 + 4)]
        _shade(p, puff, "#ffffff", 0.32)
        for k in (-0.5, 0.0, 0.5):
            p.stroke([(cx + bw * k, by0 - 22), (cx + bw * k * 0.9, by0 + 2)], 3, "#c9ccd4")
        band = rrect(cx - bw, by0, cx + bw, by1, 6)
        _shade(p, band, "#ffffff", 0.28)
    elif o.get("hat") == "softcap":   # baker's soft cloth cap, slouched to one side
        cap = ell_pts(cx + 8, crown + 18, rx * 1.02, ry * 0.42, 180, 360, n=24) + [(cx + rx * 1.05, crown + 30), (cx - rx * 0.95, crown + 32)]
        _shade(p, cap, "#f4efe6", 0.3)
        p.ell(cx, crown + 36, rx * 0.98, ry * 0.12, "#e6e0d4", OL)


# ---------------------------------------------------------------- body
def _arm(p, sh, hand, side, skin, sleeve=None):
    """thin dark stick arm with a soft elbow, small round hand"""
    mx, my = (sh[0] + hand[0]) / 2, (sh[1] + hand[1]) / 2
    dx, dy = hand[0] - sh[0], hand[1] - sh[1]
    L = math.hypot(dx, dy) or 1
    bend = min(22, 0.16 * L)
    c = (mx + side * abs(dy) / L * bend, my + abs(dx) / L * bend * 0.6)
    pts = qcurve(sh, c, hand, 10)
    p.stroke(pts, 7, INK)
    if sleeve:
        p.ell(sh[0] + (pts[2][0] - sh[0]) * 0.6, sh[1] + (pts[2][1] - sh[1]) * 0.6, 13, 13, sleeve, 5)
    p.ell(hand[0], hand[1], 11, 11, skin, 5)


def draw_front(p, o, expr="neutral", blink=False, hands=None, look=0.0, hold=None, face=None, layer="full"):
    """face = (eyes, brows, mouth) overrides FACES[expr] part by part (people.react staggers the parts).
    layer: "full" | "torso" (body, apron, neckerchief: the 3D trunk of the hybrid rig) | "head" (head, face, hat)"""
    p.ol = OL
    pb = p if layer in ("full", "torso") else _Mute(p)
    pl = p if layer == "full" else _Mute(p)
    ph = p if layer in ("full", "head") else _Mute(p)
    B = BUILD[o.get("build", "egg_adult")]
    cx, hc, rx, ry, neck, tb = 300, B["hc"], B["rx"], B["ry"], B["neck"], B["tb"]
    skin, sole = o["skin"], 975
    lx = B["tw1"] * 0.38
    # long stick legs, small shoes
    for side in (-1, 1):
        x = cx + side * lx
        pl.stroke([(x, tb - 12), (x + side * 2, sole - 10)], B["leg"], o.get("legs", INK))
        pl.poly(rrect(x - 15 + side * 5, sole - 16, x + 15 + side * 9, sole + 2, 8), o.get("shoes", "#2a2220"), 5)
    # bean torso, shaded
    body = bean(cx, neck - 4, tb, B["tw0"], B["tw1"])
    _shade(pb, body, o["jacket"], 0.34)
    if o.get("buttons2"):
        for row in range(3):
            for side in (-1, 1):
                pb.ell(cx + side * 17, neck + 52 + row * 30, 4, 4, "#8a8f9a", 0)
    elif o.get("buttons"):
        for row in range(3):
            pb.ell(cx, neck + 50 + row * 32, 4, 4, "#6a5440", 0)
    if o.get("apron"):
        y0 = neck + 0.48 * (tb - neck)
        w = B["tw1"] * 0.78
        ap = rrect(cx - w * 1.4, y0, cx + w * 1.4, tb + 40, 4)

        def apron():     # the apron follows the round belly: cut by the torso outline
            _shade(pb, ap, o["apron"], 0.4)
            pb.stroke([(cx - w * 1.4, y0 + 2), (cx + w * 1.4, y0 + 2)], 4, mix_hex(o["apron"], INK, 0.45))
        pb.clip(body, apron)
        pb.poly(body, None, OL)
    if o.get("neck"):
        nc = o["neck"]
        pb.poly([(cx - 34, neck - 4), (cx + 34, neck - 4), (cx, neck + 26)], nc, 5)
        pb.poly([(cx - 3, neck + 8), (cx - 20, neck + 36), (cx - 6, neck + 38)], nc, 4)
        pb.poly([(cx + 3, neck + 8), (cx + 20, neck + 36), (cx + 6, neck + 38)], nc, 4)
        pb.ell(cx, neck + 8, 9, 8, nc, 4)
    shoulders = [(cx - B["tw0"] + 4, neck + 22), (cx + B["tw0"] - 4, neck + 22)]
    rest = [(cx - B["tw1"] - 34, tb - 18), (cx + B["tw1"] + 34, tb - 18)]
    hs = [(hands[i] if hands and hands[i] else rest[i]) for i in (0, 1)]
    # head: ivory egg with a soft cool shadow, small features
    head = egg_pts(cx, hc, rx, ry)
    _shade(ph, head, skin, 0.9, R=max(rx, ry))
    hair(ph, o, cx, hc, rx, ry)
    kind_e, kind_b, kind_m = face or FACES.get(expr, FACES["neutral"])
    if blink and kind_e in ("dot", "wide", "half"):
        kind_e = "blink"
    ey, dx = hc - ry * 0.02, rx * 0.34
    eyes(ph, cx, ey, dx, kind_e, look)
    if kind_b:
        brows(ph, cx, ey - 30, dx, kind_b)
    my = hc + ry * 0.48
    if o.get("moustache"):
        moustache(ph, cx + look * 3, hc + ry * 0.3, 56, o["moustache"])
        mouth(ph, kind_m, cx, my + 6)
    else:
        mouth(ph, kind_m, cx, my)
    if expr == "nervous":
        ph.poly([(cx + rx * 0.76, hc - ry * 0.5), (cx + rx * 0.68, hc - ry * 0.26), (cx + rx * 0.84, hc - ry * 0.26)], "#8ac6ea", 3)
    hat(ph, o, cx, hc, rx, ry)
    for i, side in ((0, -1), (1, 1)):
        _arm(pl, shoulders[i], hs[i], side, skin, o.get("jacket") if o.get("sleeve") else None)
    return hs


def draw_side(p, o, phase=0.0, expr="neutral", blink=False, stride=0.72):
    """walking, facing screen-right (mirror the pen for walking left); footfalls at phase 0 and 0.5"""
    p.ol = OL
    B = BUILD[o.get("build", "egg_adult")]
    cx, hc, rx, ry, neck, tb = 300, B["hc"], B["rx"], B["ry"], B["neck"], B["tb"]
    skin, sole, two = o["skin"], 975, math.pi * 2
    bob = 7 * math.cos(2 * two * phase)
    hc, neck, tb = hc + bob, neck + bob, tb + bob
    step = 150 * stride / 0.72
    for ph in (0.5, 0.0):            # far leg first; long legs bend at the knee
        s = math.sin(two * (phase + ph))
        fx = cx + step * 0.5 * math.cos(two * (phase + ph))
        lift = max(0.0, s) * 46
        fy = sole - 4 - lift
        hip = (cx + (6 if ph == 0.0 else -6), tb - 12)
        knee = ((hip[0] + fx) / 2 + 0.55 * lift + 4, (hip[1] + fy - 10) / 2 - 0.25 * lift)
        col = mix_hex(o.get("legs", INK), "#000000", 0.35) if ph == 0.5 else o.get("legs", INK)
        p.stroke([hip, knee, (fx, fy - 10)], B["leg"], col)
        p.poly(rrect(fx - 12, fy - 16, fx + 24, fy + 2, 8), o.get("shoes", "#2a2220"), 5)
    sw = math.sin(two * phase) * 36
    _arm(p, (cx - 4, neck + 24), (cx - sw, tb - 20), -1, skin)
    body = bean(cx, neck - 4, tb, B["tw0"] * 0.8, B["tw1"] * 0.82)
    _shade(p, body, o["jacket"], 0.34)
    if o.get("apron"):
        p.clip(body, lambda: _shade(p, rrect(cx - B["tw1"] * 0.05, neck + 0.5 * (tb - neck), cx + B["tw1"] * 1.2, tb + 40, 4), o["apron"], 0.3))
        p.poly(body, None, OL)
    if o.get("neck"):
        p.poly([(cx + 6, neck - 4), (cx + 40, neck - 2), (cx + 30, neck + 24)], o["neck"], 5)
    head = egg_pts(cx, hc, rx * 0.96, ry)
    _shade(p, head, skin, 0.9, R=max(rx, ry))
    kind_e, kind_b, kind_m = FACES.get(expr, FACES["neutral"])
    ex = cx + rx * 0.56
    if blink:
        p.stroke([(ex - 7, hc), (ex + 7, hc)], 5, INK)
    else:
        p.ell(ex, hc, 6, 9, INK, 0)
    p.stroke([(ex - 10, hc - 30), (ex + 10, hc - 30)], 7, INK)
    if o.get("moustache"):
        p.poly(qcurve((cx + rx * 0.86, hc + ry * 0.28), (cx + rx * 0.55, hc + ry * 0.22), (cx + rx * 0.42, hc + ry * 0.4), 6) +
               qcurve((cx + rx * 0.42, hc + ry * 0.4), (cx + rx * 0.65, hc + ry * 0.46), (cx + rx * 0.9, hc + ry * 0.38), 6)[1:], o["moustache"], 4)
    else:
        p.arc(cx + rx * 0.7, hc + ry * 0.4, 9, 7, 20, 150, 5, INK)
    hat(p, o, cx, hc, rx, ry)
    _arm(p, (cx + 4, neck + 24), (cx + sw, tb - 20), 1, skin)
