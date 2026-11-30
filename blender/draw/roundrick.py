# The channel's production cast since 2026-11-29 (spec v2 V02, the user approved the reference sheet
# brand/character/roundrick-reference.jpg): RicksClips-style round heads.
#   head   a clean round white ball (#faf9f6), ~1/3 of the height, a little wider than tall; NO ears, NO nose, NO blush.
#          The face is only ink: thick brows, half-lidded eyes, a small mouth (a smirk at rest), a big dark moustache
#          for the master chef.
#   body   a smooth pill (round at the shoulders and at the hips), ~1/3 of the height, narrower than the head, with the
#          clothes INSIDE its silhouette in contrasting colours: chef = cream shirt + moss apron with pocket and straps +
#          dark red neckerchief; worker / baker = blue shirt + brick-red apron with pocket; Vietnamese cook = light brown
#          shirt + charcoal waist apron.
#   limbs  thin even ink sticks (no white gloves, no boots): small ink mitten hands, legs ~1/3 of the height ending in a
#          short L-shaped foot.
# The 3D cook (blender/rig_chef.py) is built from the SAME measurements (metres(), below) and wears the face of this
# module as a decal (layer "face"); this module draws the flat cards for everyone else (far crowd, inserts).
# Design space as brand.py / toon.py: 600 x 1000 units, y DOWN, soles at y = 975, people.SU metres per unit, so the
# heights in people.SIZE (adult crown 1.68 m, head centre 1.44 m; kid 1.29 / 1.07) still hold.
# Expressions: the same names as brand.FACES (+ smug, deadpan, annoyed) and the same 10-frame change of spec T08 (brows
# first, the eye change hidden in a blink, then the mouth with a head bounce), drawn in this style.
import math
from pen import Pen, rad, ell_pts, mix_hex, INK as PEN_INK
from brand import rrect, qcurve, change_of, smoothstep, _resample, _Rec

INK = "#1e1918"            # deep solid ink (2026-11-30 review, RicksClips: was #2b2524, read greyish)
INNER_INK = "#292220"      # inner lines (neckerchief, straps, apron edges, pocket): thinner and a touch softer
HEAD = "#faf9f6"
SHADE = "#ccd6e6"          # the cool shade on the white head (3D toon shade, card crescent)
MOUTH = "#5e2424"
TONGUE = "#d86a6a"
OL = 7
SU = 0.00216
SOLE = 975

# measurements in metres (feet at z = 0, facing -Y); the 3D rig uses exactly these
# Proportions measured on the reference sheet (left character, 587 px from soles to crown): head 32 % of the height and
# 35 % wide (wider than tall), body 34 % high and 24 % wide, egg-like (fullest below the middle, narrower shoulders:
# body_taper), legs 35 %. The head centre stays at 1.44 m (camkit.HEAD); the crown comes out at ~1.71 m (people.size_of).
BUILD = {
    # adult (2026-11-30 review, RicksClips): a pill with full shoulders and two near-parallel sides from the hips up (no
    # bottle neck: body_taper 0), domed only over its top 18 % (body_rc_top 0.11 of 0.62), ~63 % of the head's width
    # (2 x 0.183 / 2 x 0.289); the arms start high at the shoulders (sh_z at 81 % of the body)
    "adult": dict(head_z=1.44, head_r=0.275, head_sx=1.05, head_sz=0.97, body_z0=0.57, body_z1=1.19, body_a=0.183, body_b=0.155,
                  body_rc=0.15, body_rc_top=0.11, body_taper=0.0, hip_z=0.62, leg_x=0.066, sh_z=1.07, arm_r=0.0145, leg_r=0.014,
                  hand_r=0.03, foot=0.085),
    "stout": dict(head_z=1.44, head_r=0.275, head_sx=1.05, head_sz=0.97, body_z0=0.56, body_z1=1.19, body_a=0.235, body_b=0.19,
                  body_rc=0.21, body_taper=0.18, hip_z=0.62, leg_x=0.076, sh_z=1.06, arm_r=0.0145, leg_r=0.0145, hand_r=0.031, foot=0.088),
    "slim": dict(head_z=1.44, head_r=0.27, head_sx=1.04, head_sz=0.97, body_z0=0.58, body_z1=1.19, body_a=0.175, body_b=0.145,
                 body_rc=0.17, body_taper=0.12, hip_z=0.63, leg_x=0.06, sh_z=1.06, arm_r=0.0135, leg_r=0.0135, hand_r=0.028, foot=0.082),
    "kid": dict(head_z=1.07, head_r=0.235, head_sx=1.05, head_sz=0.97, body_z0=0.42, body_z1=0.85, body_a=0.15, body_b=0.125,
                body_rc=0.14, body_taper=0.14, hip_z=0.46, leg_x=0.05, sh_z=0.76, arm_r=0.012, leg_r=0.012, hand_r=0.024, foot=0.068),
}
WAIST = 0.43     # the apron's waist line, share of the body height above its bottom
BIB = 0.78       # top of the bib


def metres(o):
    """this outfit's measurements in metres (BUILD + the clothes)"""
    m = dict(BUILD[o.get("build", "adult")])
    h = m["body_z1"] - m["body_z0"]
    m["waist_z"] = m["body_z0"] + WAIST * h
    m["bib_z"] = m["body_z0"] + BIB * h
    m["crown"] = m["head_z"] + m["head_r"] * m["head_sz"]
    return m


def head_box(o):
    """(x, z, size) in metres of the square the 2D head card is baked in (layer "head", spec v2.1 V02b): the head with
    room for the toque puff above it and the chin shadow below"""
    m = metres(o)
    return 0.0, m["head_z"] + 0.14, 1.12


# the 2D head turns with the camera (spec v2.1 V02b): view_yaw = where the camera is, seen from the head (deg, 0 = in
# front, + = toward the character's right, +-180 = behind). Front within VIEW_FRONT; 3/4 up to VIEW_PROFILE (features
# slide and the near eye narrows); profile up to VIEW_BACK (one eye, one brow, half a mouth at the edge); past it the
# back of the head (no face)
VIEW_FRONT, VIEW_PROFILE, VIEW_BACK = 12.0, 75.0, 112.0
VIEW_STEP = 5.0        # people.pose_key quantises view_yaw to this many degrees (one cached card per step)


def wrap_deg(a):
    return (float(a) + 180.0) % 360.0 - 180.0


def face_box(o):
    """(x, z, size) in metres of the square the face decal is baked in: centred on the head, 2.5 head radii wide"""
    m = metres(o)
    return 0.0, m["head_z"], 2.5 * m["head_r"]


def body_profile(m, z):
    """0..1 share of the full half-width of the pill at height z (round caps at both ends)"""
    z0, z1, rc = m["body_z0"], m["body_z1"], m["body_rc"]
    rt = m.get("body_rc_top", rc)                   # the shoulder dome (a smaller one: full shoulders)
    if z <= z0 or z >= z1:
        return 0.0
    # egg-like builds: full width up to 40 % of the height, then narrowing toward the shoulders by body_taper
    taper = 1.0 - m.get("body_taper", 0.0) * max(0.0, (z - (z0 + 0.4 * (z1 - z0))) / (0.6 * (z1 - z0)))
    if z < z0 + rc:
        k = (z0 + rc - z) / rc
    elif z > z1 - rt:
        k = (z - (z1 - rt)) / rt
    else:
        return taper
    return taper * math.sqrt(max(0.0, 1.0 - k * k))


def outfit(who, v):
    if who == "chef" or (who == "baker" and v % 2 == 0):      # the master chef of the reference sheet
        # warm cream shirt (not a dead pure white) + a deeper fresh moss apron: the soft cylinder shade reads on both
        return dict(build="stout" if who == "baker" else "adult", skin=HEAD, hand=INK, hat="toque", moustache=INK,
                    shirt="#efe8da", apron="#546b45", apron_kind="bib", neck="#b83c3c", legs=INK)
    if who in ("baker", "worker"):                             # the left character of the reference sheet
        return dict(build="adult", skin=HEAD, hand=INK, hat="curl", haircol="#4f3424", shirt="#4d789e", apron="#c6483e",
                    apron_kind="bib", legs=INK)
    if who == "cook_vn":
        return dict(build="adult", skin=HEAD, hand=INK, hat="non_la", hatcol="#d8bf86", shirt="#c69663", apron="#3d4147",
                    apron_kind="waist", legs=INK)
    if who == "apprentice":
        return dict(build="kid", skin=HEAD, hand=INK, hat="curl", haircol="#4f3424", shirt="#e9c46a", apron="#c6483e",
                    apron_kind="bib", legs=INK)
    if who in ("paris", "towns"):                              # 1800s townsfolk
        if v % 2:
            return dict(build="slim", skin=HEAD, hand=INK, hat="bonnet", hatcol=["#e8cf8a", "#d9b8c4", "#c8d6e0"][v % 3],
                        shirt=["#d9a441", "#c25a7a", "#5a8fc2"][v % 3], apron=None, legs=INK)
        return dict(build="adult", skin=HEAD, hand=INK, hat="tophat" if who == "paris" else "flatcap", hatcol="#2a2430" if who == "paris" else "#6a4a32",
                    shirt=["#2f3a52", "#4a2f3a", "#33453a"][v % 3], apron=None, neck="#f4efe4", legs=INK)
    if who == "officer":
        return dict(build="adult", skin=HEAD, hand=INK, hat="tophat", hatcol="#2a2a2a", shirt="#5b4f46", apron=None, buttons="#e8c45a", legs=INK)
    return dict(build="adult", skin=HEAD, hand=INK, hat="curl" if v % 2 else None, haircol=["#4f3424", "#2a201a", "#b58a4a", "#7a3a2a"][v % 4],
                shirt=["#e2453c", "#2f8f9d", "#f0b429", "#6c5ce7"][v % 4], apron=None, legs=INK)


# ---------------------------------------------------------------- coordinates
def Y(z):
    return SOLE - z / SU


def U(x):
    return x / SU


def _pill(m, cx=300.0, n=18):
    """outline of the body pill in design units, convex"""
    z0, z1 = m["body_z0"], m["body_z1"]
    zs = [z0 + (z1 - z0) * (0.5 - 0.5 * math.cos(math.pi * i / (2 * n))) for i in range(2 * n + 1)]
    right = [(cx + U(m["body_a"] * body_profile(m, z)), Y(z)) for z in zs]
    left = [(cx - U(m["body_a"] * body_profile(m, z)), Y(z)) for z in reversed(zs)]
    return right + left


# ---------------------------------------------------------------- face
def eyes(p, cx, ey, dx, kind, look=0.0, s=1.0):
    for side in (-1, 1):
        _eye(p, cx + side * dx + look * 6, ey, side, kind, look, s)


def _eye(p, x, ey, side, kind, look=0.0, s=1.0):
    if True:
        if kind in ("lid", "half", "focus"):
            # half-lidded: the round pupil under a thick straight upper lid (smug at rest, tired when "half")
            drop = {"lid": 2, "half": 6, "focus": -1}[kind] * s
            p.clip([(x - 30 * s, ey - 4 * s + drop), (x + 30 * s, ey - 4 * s + drop), (x + 30 * s, ey + 40 * s), (x - 30 * s, ey + 40 * s)],
                   lambda x=x: p.ell(x, ey + 3 * s, 12 * s, 14 * s, INK, 0))
            p.stroke([(x - 16 * s, ey - 3 * s + drop), (x, ey - 5 * s + drop), (x + 16 * s, ey - 3 * s + drop)], 6 * s, INK)
        elif kind == "dot":
            p.ell(x, ey + 1 * s, 11 * s, 14 * s, INK, 0)
        elif kind == "blink":
            p.stroke([(x - 14 * s, ey + 2 * s), (x, ey + 4 * s), (x + 14 * s, ey + 2 * s)], 6 * s, INK)
        elif kind == "happy":
            p.arc(x, ey + 7 * s, 14 * s, 11 * s, 200, 340, 6 * s, INK)
        elif kind == "squeeze":
            p.stroke([(x - side * 11 * s, ey - 8 * s), (x + side * 8 * s, ey), (x - side * 11 * s, ey + 8 * s)], 6 * s, INK)
        elif kind == "wide":
            p.ell(x, ey, 19 * s, 22 * s, "#ffffff", 5 * s)
            p.ell(x + look * 4, ey + 3 * s, 9 * s, 10 * s, INK, 0)
        elif kind == "wink":
            if side < 0:
                p.ell(x, ey + 1 * s, 11 * s, 14 * s, INK, 0)
            else:
                p.arc(x, ey + 7 * s, 14 * s, 11 * s, 200, 340, 6 * s, INK)


def brows(p, cx, by, dx, kind, s=1.0):
    for side in (-1, 1):
        _brow(p, cx + side * dx, by, side, kind, s)


def _brow(p, x, by, side, kind, s=1.0):
    w = 10 * s                 # thick brows, the strongest line of the face
    if True:
        if kind == "flat":
            p.stroke([(x - 17 * s, by + 2 * s), (x, by - 1 * s), (x + 17 * s, by + 2 * s)], w, INK)
        elif kind == "up":
            p.arc(x, by + 4 * s, 17 * s, 8 * s, 200, 340, w, INK)
        elif kind == "high":
            p.arc(x, by - 4 * s, 17 * s, 10 * s, 200, 340, w, INK)
        elif kind == "angry":
            p.stroke([(x - side * 18 * s, by - 6 * s), (x + side * 13 * s, by + 8 * s)], w, INK)
        elif kind == "worried":
            p.stroke([(x - side * 16 * s, by + 6 * s), (x + side * 13 * s, by - 7 * s)], w, INK)
        elif kind == "focus":
            p.stroke([(x - side * 17 * s, by + 5 * s), (x + side * 15 * s, by)], w, INK)
        elif kind == "skeptic":
            if side < 0:
                p.stroke([(x - 17 * s, by + 3 * s), (x + 17 * s, by + 3 * s)], w, INK)
            else:
                p.arc(x, by - 6 * s, 17 * s, 10 * s, 200, 340, w, INK)


def mouth(p, kind, mx, my, s=1.0):
    if kind == "flat":
        p.stroke([(mx - 13 * s, my), (mx + 13 * s, my)], 5 * s, INK)
    elif kind == "smirk":      # the reference sheet's resting mouth: a line that curls up on one side
        p.stroke(qcurve((mx - 20 * s, my + 2 * s), (mx + 4 * s, my + 8 * s), (mx + 22 * s, my - 6 * s), 10), 5 * s, INK)
    elif kind == "smile":
        p.arc(mx, my - 8 * s, 20 * s, 14 * s, 25, 155, 5 * s, INK)
    elif kind == "frown":
        p.arc(mx, my + 10 * s, 16 * s, 9 * s, 200, 340, 5 * s, INK)
    elif kind in ("grin", "laugh"):
        w, h = (24, 18) if kind == "grin" else (28, 26)
        pts = [(mx - w * s, my - 4 * s)] + [(mx - w * s * math.cos(rad(a)), my - 4 * s + h * s * math.sin(rad(a))) for a in range(15, 166, 15)] + [(mx + w * s, my - 4 * s)]
        p.poly(pts, MOUTH, 5 * s)
        p.clip(pts, lambda: p.ell(mx, my + h * s * 0.9, w * s * 0.6, h * s * 0.45, TONGUE, 0))
        p.clip(pts, lambda: p.poly(rrect(mx - w * s, my - 6 * s, mx + w * s, my + 2 * s, 2), "#ffffff", 0))
    elif kind == "teeth":      # annoyed: gritted teeth
        p.poly(rrect(mx - 20 * s, my - 8 * s, mx + 20 * s, my + 8 * s, 5 * s), "#ffffff", 5 * s)
        p.stroke([(mx - 18 * s, my), (mx + 18 * s, my)], 3 * s, INK)
        for k in (-1, 0, 1):
            p.stroke([(mx + k * 9 * s, my - 7 * s), (mx + k * 9 * s, my + 7 * s)], 3 * s, INK)
    elif kind == "O":
        p.ell(mx, my + 2 * s, 12 * s, 16 * s, MOUTH, 5 * s)
    elif kind == "wave":
        p.stroke([(mx - 18 * s + 36 * s * i / 8, my + 4 * s * math.sin(i * math.pi / 2)) for i in range(9)], 5 * s, INK)


FACES = {   # eyes, brows, mouth
    "neutral": ("lid", "flat", "flat"),
    "smug": ("lid", "flat", "smirk"),
    "deadpan": ("half", "flat", "flat"),
    "annoyed": ("half", "angry", "teeth"),
    "listen": ("dot", "high", "flat"),
    "smile": ("lid", "flat", "smile"),
    "smile_closed": ("happy", "up", "smile"),
    "relief": ("happy", "up", "smile"),
    "relief_open": ("happy", "up", "grin"),
    "grin": ("happy", "up", "grin"),
    "laugh": ("squeeze", "up", "laugh"),
    "shock": ("wide", "high", "O"),
    "whistle": ("dot", "flat", "O"),
    "nervous": ("dot", "worried", "wave"),
    "pained": ("squeeze", "worried", "frown"),
    "dazed": ("half", "flat", "wave"),
    "stern": ("half", "angry", "frown"),
    "lick": ("happy", "up", "grin"),
    "wink": ("wink", "flat", "smirk"),
    "focused": ("focus", "focus", "flat"),
    "skeptic": ("lid", "skeptic", "smirk"),
}


def _brow_lines(kind, cx=300.0, by=0.0, dx=40.0):
    if not kind:
        return []
    r = _Rec()
    brows(r, cx, by, dx, kind)
    return r.lines


def _morph_brows(p, cx, by, dx, kb0, kb1, k, lift=0.0):
    """brows k of the way from kind kb0 to kb1 (the same stroke-matching morph as brand.py, in this style)"""
    A, B = _brow_lines(kb0, cx, by, dx), _brow_lines(kb1, cx, by, dx)
    if not A or not B:
        if (B if k >= 0.5 else A):
            brows(p, cx, by - lift, dx, kb1 if k >= 0.5 else kb0)
        return
    for (la, wa), (lb, wb) in zip(A, B):
        ra, rb = _resample(la), _resample(lb)
        d = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
        if d(ra[0], rb[-1]) + d(ra[-1], rb[0]) < d(ra[0], rb[0]) + d(ra[-1], rb[-1]):
            rb = rb[::-1]
        p.stroke([(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k - lift) for a, b in zip(ra, rb)], wa + (wb - wa) * k, INK)


def moustache(p, mx, my, w):
    """the master chef's big dark moustache (reference sheet): two thick curled wings"""
    for side in (-1, 1):
        pts = qcurve((mx, my - 6), (mx + side * w * 0.5, my - 26), (mx + side * w, my - 2), 8) + \
              qcurve((mx + side * w, my - 2), (mx + side * w * 0.85, my + 18), (mx + side * w * 0.42, my + 12), 6)[1:] + \
              qcurve((mx + side * w * 0.42, my + 12), (mx + side * w * 0.18, my + 8), (mx, my + 8), 5)[1:]
        p.poly(pts, INK, 0)


def bounce_of(expr):
    """the head bounce (design units, up = negative) of a change of expression at this moment (spec T08 phase 3)"""
    ch = change_of(expr)
    if ch and ch[0] == "move" and 0.42 < ch[3] < 1.0:
        return -12 * math.sin(math.pi * (ch[3] - 0.42) / 0.58)
    return 0.0


def _xform(prims, fn):
    """the primitives with every point's x passed through fn(x)"""
    out = []
    for pr in prims:
        out.append((pr[0], [(fn(x), y) for x, y in pr[1]]) + tuple(pr[2:]))
    return out


def draw_face(p, o, cx, hc, rx, ry, expr="neutral", blink=False, look=0.0, face=None, view_yaw=0.0, apply_bounce=True):
    """eyes, brows, mouth (+ moustache) only: the face of a head card (or of the old 3D head's decal).
    view_yaw (deg, see VIEW_*): front = as drawn; 3/4 = the features slide 0.42 rx sin(view_yaw) across the face (toward
    screen-right when the camera is at the character's right) and the half toward the near edge narrows by
    max(0.55, cos); profile = one eye, one brow and half a mouth near the edge; back = nothing.
    apply_bounce: the change-of-expression bounce moves the features here (the decal); a head card moves the whole head
    itself (draw_front). Returns the head bounce (design units) of a change of expression (spec T08 phase 3)."""
    vy = wrap_deg(view_yaw)
    if abs(vy) > VIEW_FRONT:
        tp = Pen()
        tp.ol = p.ol
        if abs(vy) > VIEW_BACK:
            return bounce_of(expr)
        if abs(vy) > VIEW_PROFILE:
            b = _profile_face(tp, o, cx, hc, rx, ry, expr, blink, face, 1 if vy > 0 else -1, apply_bounce)
            p.prims.extend(tp.prims)
            return b
        b = draw_face(tp, o, cx, hc, rx, ry, expr, blink, look, face, 0.0, apply_bounce)
        sgn = 1.0 if vy > 0 else -1.0
        c = cx + 0.42 * rx * math.sin(math.radians(vy))
        k = max(0.55, math.cos(math.radians(vy)))
        p.prims.extend(_xform(tp.prims, lambda x: c + (x - cx) * (k if (x - cx) * sgn > 0 else 1.0)))
        return b
    ch = change_of(expr)
    if ch and ch[3] <= 0.0:
        expr, ch = ch[1], None
    elif ch and ch[3] >= 1.0:
        expr, ch = ch[2], None
    if ch:
        expr = ch[2] if ch[3] >= 0.5 else ch[1]
    bounce = 0.0
    if ch and ch[0] == "move" and ch[3] > 0.42:
        bounce = -12 * math.sin(math.pi * (ch[3] - 0.42) / 0.58)
        if apply_bounce:
            hc = hc + bounce
    kind_e, kind_b, kind_m = face or FACES.get(expr, FACES["neutral"])
    ms, kb = 1.0, None
    if ch and not face:
        (e0, b0, m0), (e1, b1, m1), u = FACES.get(ch[1], FACES["neutral"]), FACES.get(ch[2], FACES["neutral"]), ch[3]
        if ch[0] == "mix":
            kb = (b0, b1, u)
            kind_e, kind_m = (e0, m0) if u < 0.5 else (e1, m1)
        else:
            kb = (b0, b1, smoothstep(u / 0.45))
            kind_e = "blink" if e0 != e1 and 0.32 <= u < 0.52 else (e0 if u < 0.42 else e1)
            kind_m = m0 if u < 0.42 else m1
            if u >= 0.42 and m0 != m1:
                ms = 0.8 + 0.2 * smoothstep((u - 0.42) / 0.58)
    if blink and kind_e in ("dot", "wide", "lid", "half", "focus"):
        kind_e = "blink"
    s = 1.22 * rx / 134.0          # the reference face: features spread over ~60 % of the head's width
    ey, dx = hc - 0.04 * ry, 0.37 * rx
    eyes(p, cx, ey, dx, kind_e, look, s)
    by = ey - 0.3 * ry
    if kb:
        b0, b1, k = kb
        lift = 6.0 * math.sin(math.pi * k) if (b0 == b1 and ch[0] == "move") else 0.0
        _morph_brows(p, cx, by, dx, b0, b1, k, lift)
    elif kind_b:
        brows(p, cx, by, dx, kind_b, s)
    my = hc + 0.46 * ry
    if o.get("moustache"):
        mouth(p, kind_m, cx + look * 4, my + 12 * s, ms * s)
        moustache(p, cx + look * 4, hc + 0.3 * ry, 66 * s)
    else:
        mouth(p, kind_m, cx + look * 4, my, ms * s)
    if expr == "nervous":
        p.poly([(cx + rx * 0.78, hc - ry * 0.55), (cx + rx * 0.7, hc - ry * 0.3), (cx + rx * 0.86, hc - ry * 0.3)], "#8ac6ea", 3)
    return bounce


def _profile_face(p, o, cx, hc, rx, ry, expr, blink, face, sgn, apply_bounce=True):
    """the side view of the face: one eye and one brow near the edge the face turns to (sgn: +1 screen-right), the
    mouth a short stroke under it, one wing of the moustache"""
    b = bounce_of(expr)
    if apply_bounce:
        hc = hc + b
    ch = change_of(expr)
    name = expr if ch is None else (ch[2] if ch[3] >= 0.5 else ch[1])
    kind_e, kind_b, kind_m = face or FACES.get(name, FACES["neutral"])
    if blink and kind_e in ("dot", "wide", "lid", "half", "focus"):
        kind_e = "blink"
    s = 1.22 * rx / 134.0
    ex, ey = cx + sgn * 0.6 * rx, hc - 0.04 * ry
    _eye(p, ex, ey, sgn, kind_e if kind_e != "wink" else "dot", 0.0, s)
    if kind_b:
        _brow(p, ex - sgn * 2, ey - 0.3 * ry, sgn, kind_b, s)
    mx, my = cx + sgn * 0.66 * rx, hc + 0.46 * ry
    if o.get("moustache"):
        tp = Pen()
        w = 0.7 * 62 * s                 # (2026-11-30 review) 30 % narrower, the tip at the head's edge, not past it
        moustache(tp, cx + sgn * (1.0 * rx - w), hc + 0.3 * ry, w)
        p.prims.append(tp.prims[1 if sgn > 0 else 0])      # moustache() draws the left wing, then the right
        my += 12 * s
    if kind_m in ("grin", "laugh", "O", "teeth"):
        p.ell(mx + sgn * 6, my, 10 * s, 12 * s, MOUTH, 4 * s)
    else:
        p.stroke(qcurve((mx - sgn * 12 * s, my), (mx, my + (6 if kind_m in ("smile", "smirk") else 0) * s), (mx + sgn * 10 * s, my - (4 if kind_m in ("smile", "smirk") else 0) * s), 8), 5 * s, INK)
    return b


# ---------------------------------------------------------------- hats and hair
# the toque (2026-11-30 reviews, RicksClips): a cream pleated cylinder on a dark-red hatband that hugs the forehead,
# 3-4 plump puffs on top, all with their own soft 3D-on-2D shading (lit from the left: white highlight -> cream ->
# cool shade), thin curved folds; ~15 % lower than the first toque
TOQUE_BW = 0.72        # half width of the band, x the head's rx: its ends meet the head's outline (no gap)
BRIM_SIDE = 40.0       # the band's bottom at its ends, below the crown (just past the head outline there: crown + ~38)
BRIM_BOW = 12.0        # ... and bowed down this much more at the middle: a band round a ball, seen from the front
TOQUE_COVER = (BRIM_SIDE + BRIM_BOW) / 2 / 123.5     # share of the head's height covered at the middle (~21 %)
BAND_TOP = 18.0        # the cylinder's top, above the crown (design units)
HATBAND_H = 20.0       # height of the red hatband
CORNER_R = 13.0        # rounded bottom corners of the band (no points at the temples)
PUFF_K = 0.85          # puff size (x the first toque's)
TOQUE_CREAM, TOQUE_LIT, TOQUE_GROOVE, TOQUE_SHADE = "#f3eee3", "#ffffff", "#c8d1e0", "#b2bdd0"
HATBAND, HATBAND_LIT, HATBAND_DARK, PIPING = "#b83c3c", "#d9574f", "#7e2323", "#f1e4c8"
TOQUE_FOLD = "#9aa5b8"
BRIM_SHADE = "#9aa5b8"


def toque_geom(o):
    """metres, for the head card's fake-sphere light (kit.card_mat): brim = (z at the middle of the band's bottom,
    its dip at the sides, the band's half width), hat = (cz, rx, rz) of the toque's own ball; None without a toque"""
    if o.get("hat") != "toque":
        return None
    m = metres(o)
    rx, ry = m["head_r"] * m["head_sx"], m["head_r"] * m["head_sz"]
    zb = m["crown"] - (BRIM_SIDE + BRIM_BOW) * SU          # the lowest point of the band (its middle)
    top = m["crown"] + (BAND_TOP + PUFF_K * (44 + 52 * 0.9)) * SU
    return {"brim": (zb, BRIM_BOW * SU, TOQUE_BW * rx), "hat": ((zb + top) / 2, 0.6 * rx + 40 * SU, (top - zb) / 2)}


def hat_ellipse(o):
    g = toque_geom(o)
    return g["hat"] if g else None


def brim_y(x, crown, ry, bw):
    """y (design units, down) of the band's bottom at x from the head's middle: bowed down at the middle like a band
    wrapped round the ball of the head, its ends higher where they meet the head's outline, rounded over CORNER_R"""
    y = crown + BRIM_SIDE + BRIM_BOW * (1.0 - (x / bw) ** 2)
    d = abs(x) - (bw - CORNER_R)
    if d > 0:
        y = min(y, crown + BRIM_SIDE - CORNER_R + math.sqrt(max(0.0, CORNER_R ** 2 - d * d)))
    return y


def brim_arc(cx, hc, rx, ry, bw, n=24):
    """the toque band's bottom edge, right to left"""
    crown = hc - ry
    return [(cx + x, brim_y(x, crown, ry, bw)) for x in (bw - 2 * bw * i / n for i in range(n + 1))]


def brim_shadow(p, o, cx, hc, rx, ry):
    """a soft curved shadow just under the toque's band on the forehead (up to ~0.24 of BRIM_SHADE, fading down in
    three steps), clipped to the head; drawn before the face so the brows stay on top"""
    if o.get("hat") != "toque":
        return
    arc = brim_arc(cx, hc, rx, ry, rx * TOQUE_BW)
    head = ell_pts(cx, hc, rx, ry, n=48)
    for depth, k in ((17, 0.1), (11, 0.17), (6, 0.24)):
        band = arc + [(x, y + depth) for x, y in reversed(arc)]
        p.clip(head, lambda band=band, k=k: p.poly(band, mix_hex(o.get("skin", HEAD), BRIM_SHADE, k), 0))


def _sm(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _fillc(p, pts, col):
    """a fill with a thin rim of its own colour: the Grease Pencil fill material is white, and the anti-aliased edge of a
    fill that lies INSIDE the drawing (not under an ink line) showed as a light hairline; the rim covers it"""
    p.poly(pts, col, 0)
    p.stroke(list(pts) + [pts[0]], 2.2, col)


def _bands(p, cx, bw, y0, y1, colour, n=26):
    """a left -> right colour ramp between y0(x) and y1(x), x = -bw..+bw (colour(t), t 0 left -> 1 right), drawn as
    NESTED layers from the left edge, widest first: every colour edge lies on a filled layer. (Abutting slices, even
    overlapping ones, left a light hairline at every seam in the Grease Pencil card: white stripes in the render)"""
    for k in range(n, 0, -1):
        xr = -bw + 2 * bw * k / n
        xs = [-bw + (xr + bw) * j / 12 for j in range(13)]
        _fillc(p, [(cx + x, y0(x)) for x in xs] + [(cx + x, y1(x)) for x in reversed(xs)], colour((k - 0.5) / n))


def _toque(p, o, cx, hc, rx, ry, shift, bounce):
    crown = hc - ry
    bw = rx * TOQUE_BW
    sv = max(-1.0, min(1.0, shift / (0.105 * rx))) if rx else 0.0       # sin(view_yaw) (draw_front's hat shift)
    by0 = crown - BAND_TOP
    top_r = 8.0

    def ytop(x):
        d = abs(x) - (bw - top_r)
        return by0 + (top_r - math.sqrt(max(0.0, top_r ** 2 - d * d)) if d > 0 else 0.0)

    ybot = lambda x: brim_y(x, crown, ry, bw)
    yhb = lambda x: ybot(x) - HATBAND_H
    # the puffs: back ones first; they turn with the head (2x the old slide) and lag a nod (bounce)
    sx, sy = cx + 2.0 * shift, by0 + bounce
    k = PUFF_K
    puffs = [(sx - bw * 0.68, sy - 19 * k, 46 * k), (sx - bw * 0.2, sy - 37 * k, 52 * k), (sx + bw * 0.3, sy - 34 * k, 50 * k),
             (sx + bw * 0.74, sy - 14 * k, 42 * k)]
    order = (1, 2, 0, 3)
    for i in order:                                            # the silhouette with its outline
        x, y, r = puffs[i]
        p.ell(x, y, r, r * 0.9, TOQUE_GROOVE, OL)
    for i in order:                                            # each puff's own soft ball, lit from the upper left
        x, y, r = puffs[i]
        t = (x - (cx - bw)) / (2 * bw)
        ri, rj = r - OL * 0.55, r * 0.9 - OL * 0.55
        pts = ell_pts(x, y, ri, rj, n=36)
        _fillc(p, pts, mix_hex(TOQUE_GROOVE, TOQUE_SHADE, _sm(t)))
        p.clip(pts, lambda x=x, y=y, ri=ri, rj=rj, t=t: (
            _fillc(p, ell_pts(x - 0.14 * ri, y - 0.12 * rj, 0.86 * ri, 0.86 * rj, n=36), mix_hex(TOQUE_CREAM, TOQUE_SHADE, 0.55 * _sm((t - 0.45) / 0.55))),
            _fillc(p, ell_pts(x - 0.34 * ri, y - 0.34 * rj, 0.42 * ri, 0.36 * rj, n=28), mix_hex(TOQUE_LIT, TOQUE_CREAM, 0.7 * _sm(t)))))
    # thin curved folds where the puffs meet (~40 % of the outline)
    for i, a0, a1 in ((0, -75, -15), (2, 195, 250), (3, 200, 262)):
        x, y, r = puffs[i]
        p.arc(x, y, r - 3, r * 0.9 - 3, a0, a1, OL * 0.4, TOQUE_FOLD)
    # the pleated cylinder: white on the lit left, cream, cool shade toward the right; a groove shadow under the puffs
    hl = 0.16 + 0.12 * sv

    def cyl(t):
        if t < hl:
            return mix_hex(TOQUE_LIT, TOQUE_CREAM, _sm(t / hl))
        return mix_hex(TOQUE_CREAM, TOQUE_SHADE, _sm((t - 0.55) / 0.45))
    _bands(p, cx, bw, ytop, yhb, cyl)
    _bands(p, cx, bw, ytop, lambda x: ytop(x) + 7, lambda t: mix_hex(cyl(t), TOQUE_GROOVE, 0.55))
    _bands(p, cx, bw, lambda x: yhb(x) - 6, yhb, lambda t: mix_hex(cyl(t), TOQUE_GROOVE, 0.45))
    for kk in (-0.5, 0.0, 0.5):                                # soft curved pleats that slide with the turn
        xx = bw * kk + 1.4 * shift
        if abs(xx) > bw - 10:
            continue
        p.stroke(qcurve((cx + xx, ytop(xx) + 8), (cx + xx + 5 + 3 * kk, (ytop(xx) + yhb(xx)) / 2), (cx + xx, yhb(xx) - 7), 8),
                 OL * 0.4, TOQUE_GROOVE)
    # the dark-red hatband round the foot of the band: a soft cylinder (bright red lit, wine red in shade), a thin white
    # highlight along its lit side, cream piping along both edges
    def red(t):
        if t < 0.3:
            return mix_hex(HATBAND_LIT, HATBAND, _sm(t / 0.3))
        return mix_hex(HATBAND, HATBAND_DARK, _sm((t - 0.3) / 0.7))
    _bands(p, cx, bw, yhb, ybot, red)
    hx = -bw + 2 * bw * (0.13 + 0.1 * sv)
    p.stroke([(cx + hx, yhb(hx) + 4), (cx + hx, ybot(hx) - 4)], 2.4, mix_hex("#ffffff", HATBAND_LIT, 0.25))
    xs = [-bw + 6 + (2 * bw - 12) * i / 24 for i in range(25)]
    p.stroke([(cx + x, yhb(x) + 3) for x in xs], 2.0, PIPING)
    p.stroke([(cx + x, ybot(x) - 3) for x in xs], 2.0, PIPING)
    p.stroke([(cx + x, yhb(x)) for x in xs], INNER, INNER_INK)
    # the band's outline last (no fill): rounded at the top and at the temples, no points
    right = [(cx + bw, ytop(bw - 0.01))] + [(cx + bw, ybot(bw - CORNER_R))]
    outline = [(cx + x, ytop(x)) for x in (-bw + 2 * bw * i / 30 for i in range(31))] + \
              [(cx + bw, ybot(bw - 1e-3) - CORNER_R)] + \
              [(cx + x, ybot(x)) for x in (bw - 2 * bw * i / 40 for i in range(41))] + [(cx - bw, ybot(-bw + 1e-3) - CORNER_R)]
    p.poly(outline, None, OL)


def hat(p, o, cx, hc, rx, ry, shift=0.0, bounce=0.0):
    """shift: the hat's top slides this far (design units) with the turn of the head (2.5D depth, spec v2.1);
    bounce: the toque puff / hair curl lags this far behind a nod (hat_bounce, + = down)"""
    h = o.get("hat")
    crown = hc - ry
    if h == "toque":
        _toque(p, o, cx, hc, rx, ry, shift, bounce)
    elif h == "curl":        # the brown curl on top of the head (reference sheet, left)
        col = o.get("haircol", "#4f3424")
        # a swirl that leans right: up from the crown, over to the right and curling back in
        c0 = (cx + 18 + shift, crown - 30 + bounce)
        pts = [(c0[0] + 24 * (1 - 0.6 * t) * math.cos(rad(200 - 330 * t)), c0[1] + 22 * (1 - 0.6 * t) * math.sin(rad(200 - 330 * t)))
               for t in [i / 20 for i in range(21)]]
        p.line([(cx - 2 + shift * 0.4, crown + 8), (cx - 6 + shift * 0.7, crown - 14 + bounce * 0.5)] + pts, col, 15)
    elif h == "non_la":      # Vietnamese conical hat
        col = o.get("hatcol", "#d8bf86")
        p.poly([(cx - rx * 1.45, crown + 30), (cx, crown - 120), (cx + rx * 1.45, crown + 30)], col, OL)
        for k in (0.35, 0.65):
            p.stroke([(cx - rx * 1.45 * k, crown + 30 - 150 * (1 - k)), (cx + rx * 1.45 * k, crown + 30 - 150 * (1 - k))], 3, mix_hex(col, INK, 0.3))
    elif h == "tophat":
        col = o.get("hatcol", "#2a2430")
        p.ell(cx, crown + 16, rx * 1.1, 16, col, OL)
        p.poly(rrect(cx - rx * 0.66, crown - 118, cx + rx * 0.66, crown + 18, 6), col, OL)
        p.poly([(cx - rx * 0.66, crown - 10), (cx + rx * 0.66, crown - 10), (cx + rx * 0.66, crown + 6), (cx - rx * 0.66, crown + 6)], "#8a3a3a", 0)
    elif h == "flatcap":
        col = o.get("hatcol", "#6a4a32")
        p.poly(ell_pts(cx, crown + 26, rx * 1.02, ry * 0.5, 180, 360, n=20) + [(cx + rx * 1.25, crown + 30), (cx - rx * 0.95, crown + 30)], col, OL)
    elif h == "bonnet":
        col = o.get("hatcol", "#e8cf8a")
        rim = ell_pts(cx, hc - 4, rx * 1.16, ry * 1.12, 160, 380, n=30)
        p.stroke(rim, 30, INK)
        p.stroke(rim, 30 - 2 * OL, col)


# ---------------------------------------------------------------- body
INNER = 3.0            # inner lines (apron edges, straps, pocket, folds): ~45 % of the OL outline (spec v2.1 1.1.4)
STITCH = "#efe6cf"     # light dashed stitching along the apron and pocket edges


def _dashes(p, pts, col=STITCH, w=2.2, dash=9.0, gap=7.0):
    """a dashed line along the polyline pts"""
    seg, on, left = [], True, dash
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        t = 0.0
        while t < L:
            step = min(left, L - t)
            q0 = (a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
            q1 = (a[0] + (b[0] - a[0]) * (t + step) / L, a[1] + (b[1] - a[1]) * (t + step) / L)
            if on:
                seg.append(q0) if not seg else None
                seg.append(q1)
            t += step
            left -= step
            if left <= 1e-6:
                if on and len(seg) > 1:
                    p.stroke(seg, w, col)
                seg, on = [], not on
                left = dash if on else gap
    if on and len(seg) > 1:
        p.stroke(seg, w, col)


def _inset(pts, d):
    """a closed polygon pulled d units toward its centroid (for the stitch line just inside an edge)"""
    cxx, cyy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
    out = []
    for x, y in pts:
        L = math.hypot(x - cxx, y - cyy) or 1.0
        out.append((x - (x - cxx) / L * d, y - (y - cyy) / L * d))
    return out


def _apron(p, o, m, cx, body):
    col = o.get("apron")
    if not col:
        return
    a = U(m["body_a"])
    yw, yb, y1 = Y(m["waist_z"]), Y(m["bib_z"]), Y(m["body_z0"]) + 4
    if o.get("apron_kind") == "waist":
        shape = [(cx - a * 1.2, yw), (cx + a * 1.2, yw), (cx + a * 1.2, y1 + 20), (cx - a * 1.2, y1 + 20)]
    else:
        bw = a * 0.62
        shape = [(cx - bw, yb)] + [(cx + bw, yb)] + [(cx + bw, yw - 18), (cx + a * 1.2, yw + 8), (cx + a * 1.2, y1 + 20), (cx - a * 1.2, y1 + 20), (cx - a * 1.2, yw + 8), (cx - bw, yw - 18)]
    p.clip(body, lambda: p.poly(shape, col, INNER))
    ins = _inset(shape, 9)
    p.clip(body, lambda: _dashes(p, ins + ins[:1] if o.get("apron_kind") != "waist" else ins[:2]))
    if o.get("apron_kind") != "waist":       # straps to the neck, with a small button where they meet the bib
        ol, p.ol = p.ol, INNER / 1.8
        for side in (-1, 1):
            p.line([(cx + side * a * 0.6, yb + 4), (cx + side * a * 0.42, Y(m["body_z1"] - 0.03))], col, 10)
        p.ol = ol
        for side in (-1, 1):
            bx, byy = cx + side * a * 0.55, yb + 16
            p.ell(bx, byy, 6.5, 6.5, "#d9b25a", 2)
            p.dot(bx - 2, byy - 2, 2.0, "#fff6d8")
    # the front pocket with its hem line and stitching
    pz0, pz1 = m["body_z0"] + 0.2 * (m["body_z1"] - m["body_z0"]), m["body_z0"] + 0.4 * (m["body_z1"] - m["body_z0"])
    pw = a * 0.48
    pocket = rrect(cx - pw, Y(pz1), cx + pw, Y(pz0), 24)
    p.poly(pocket, col, INNER)
    p.stroke([(cx - pw + 4, Y(pz1) + 14), (cx + pw - 4, Y(pz1) + 14)], INNER, mix_hex(col, INK, 0.45))
    _dashes(p, [q for q in _inset(pocket, 7) if q[1] > Y(pz1) + 20], w=2.0, dash=7, gap=6)


def _neck(p, o, m, cx, sway=0.0):
    nc = o.get("neck")
    if not nc:
        return
    yt = Y(m["body_z1"] - 0.03)
    p.poly([(cx - 64, yt - 8), (cx + 64, yt - 8), (cx, yt + 40)], nc, INNER)
    for side in (-1, 1):                     # the two tails, spread wide (reference), swaying with cloth_sway
        p.poly([(cx + side * 6, yt + 12), (cx + side * 46 + sway * 10, yt + 52), (cx + side * 22 + sway * 10, yt + 62)], nc, INNER)
    p.ell(cx, yt + 10, 15, 12, nc, INNER)


def _arm(p, sh, hand, side, w):
    mx, my = (sh[0] + hand[0]) / 2, (sh[1] + hand[1]) / 2
    dx, dy = hand[0] - sh[0], hand[1] - sh[1]
    L = math.hypot(dx, dy) or 1
    bend = min(22, 0.16 * L)
    c = (mx + side * abs(dy) / L * bend, my + abs(dx) / L * bend * 0.5)
    p.stroke(qcurve(sh, c, hand, 10), w, INK)
    p.ell(hand[0], hand[1], w * 0.95, w * 1.1, INK, 0)


def _recolour(p, start, ink=None):
    """Pen.poly draws its outlines in pen.INK (the old toon purple): this style's ink is INK (inner lines INNER_INK)"""
    for i in range(start, len(p.prims)):
        pr = p.prims[i]
        if pr[2] == PEN_INK:
            p.prims[i] = pr[:2] + (ink or INK,) + pr[3:]


def draw_front(p, o, expr="neutral", blink=False, hands=None, look=0.0, hold=None, face=None, layer="full", torso_yaw=0.0, cloth_sway=0.0,
               view_yaw=0.0, hat_bounce=0.0):
    """layer: "full" = the whole figure; "face" = eyes, brows, mouth, moustache only (the decal of a 3D head,
    transparent elsewhere); "head" = the 2D head card of the 3D cook (spec v2.1 V02b): head disc + hat + face, the whole
    head bouncing on a change of expression; "torso" = the body pill and its clothes, no outer outline.
    torso_yaw (-1..1): the apron, pocket and straps slide toward one side as the body turns (flat cards of the crowd);
    cloth_sway (-1..1): the neckerchief tails swing; view_yaw (deg): the head seen from the side / behind (VIEW_*);
    hat_bounce (design units): the toque puff lags a nod. Defaults draw exactly the Phase A figure. Returns the hands."""
    start = len(p.prims)
    p.ol = OL
    m = metres(o)
    cx = 300.0
    hc, rx, ry = Y(m["head_z"]), U(m["head_r"] * m["head_sx"]), U(m["head_r"] * m["head_sz"])
    full, show_body, show_head = layer == "full", layer in ("full", "torso"), layer in ("full", "head")
    body = _pill(m, cx)
    a = U(m["body_a"])
    sh_y = Y(m["sh_z"])
    shoulders = [(cx - a * body_profile(m, m["sh_z"]) + 3, sh_y), (cx + a * body_profile(m, m["sh_z"]) - 3, sh_y)]
    rest = [(cx - a - U(0.07), Y(m["body_z0"] + 0.15)), (cx + a + U(0.07), Y(m["body_z0"] + 0.15))]
    hs = [(hands[i] if hands and hands[i] else rest[i]) for i in (0, 1)]
    if full:     # legs with L feet (toes out), under the body
        lw, fw = 2 * U(m["leg_r"]), 2 * U(m["leg_r"]) + 2
        for side in (-1, 1):
            hip = (cx + side * U(m["leg_x"]), Y(m["hip_z"] + 0.04))
            ank = (cx + side * U(m["leg_x"] + 0.004), SOLE - 9)
            p.stroke([hip, ank], lw, INK)
            p.stroke([ank, (ank[0] + side * U(m["foot"]), ank[1])], fw, INK)
    if show_body:
        shift = torso_yaw * a * 0.35
        # the outline of the body belongs to the full figure; a torso layer (worn by a 3D body) has none: the 3D ink
        # shell draws it (spec v2.1 1.1.4: one outline only)
        p.poly(body, o.get("shirt", "#f4efe2"), OL if full else 0)
        inner0 = len(p.prims)
        for side in (-1, 1):                 # 1-2 faint folds at the sides of the waist
            yy = Y(m["waist_z"] + 0.03)
            p.clip(body, lambda side=side, yy=yy: p.stroke(qcurve((cx + side * a * 0.98, yy), (cx + side * a * 0.8, yy + 6), (cx + side * a * 0.66, yy - 2), 6),
                                                         INNER * 0.7, mix_hex(o.get("shirt", "#f4efe2"), INK, 0.35)))
        if o.get("apron"):
            _apron(p, o, m, cx + shift, body)
        if o.get("buttons"):
            for row in range(4):
                p.ell(cx + shift, Y(m["bib_z"]) + row * 34, 4.5, 4.5, o["buttons"], 2.5)
        _neck(p, o, m, cx + shift * 0.6, cloth_sway)
        _recolour(p, inner0, INNER_INK)
    vy = wrap_deg(view_yaw)
    hshift = 0.25 * 0.42 * rx * math.sin(math.radians(vy)) if abs(vy) > VIEW_FRONT else 0.0
    if layer == "head":                      # the head card moves as one piece on the bounce of a change of expression
        hc = hc + bounce_of(expr)
    if show_head:
        p.ell(cx, hc, rx, ry, o.get("skin", HEAD), OL)
        brim_shadow(p, o, cx, hc, rx, ry)
    if layer in ("full", "head", "face"):
        draw_face(p, o, cx, hc, rx, ry, expr, blink, look, face, view_yaw=vy, apply_bounce=layer != "head")
    if show_head:
        hat(p, o, cx, hc, rx, ry, hshift, hat_bounce)
    if full:
        for i, side in ((0, -1), (1, 1)):
            _arm(p, shoulders[i], hs[i], side, 2 * U(m["arm_r"]))
    _recolour(p, start)
    return hs


def draw_side(p, o, phase=0.0, expr="neutral", blink=False, stride=0.72, cloth_sway=None):
    """walking, facing screen-right (mirror the pen for walking left); footfalls at phase 0 and 0.5; the neckerchief
    tails and the apron hem swing against the stride (cloth_sway, default from the phase)"""
    start = len(p.prims)
    p.ol = OL
    m = metres(o)
    two = 2 * math.pi
    bob = 6 * math.cos(2 * two * phase)
    cx = 300.0
    hc, rx, ry = Y(m["head_z"]) + bob, U(m["head_r"] * 0.98), U(m["head_r"] * m["head_sz"])
    sway = -math.sin(two * phase) if cloth_sway is None else cloth_sway
    step = 120 * stride / 0.72
    lw = 2 * U(m["leg_r"])
    for ph in (0.5, 0.0):                    # far leg first
        s = math.sin(two * (phase + ph))
        fx = cx + step * 0.5 * math.cos(two * (phase + ph))
        lift = max(0.0, s) * 40
        hip = (cx + (6 if ph == 0.0 else -6), Y(m["hip_z"] + 0.04) + bob)
        fy = SOLE - 9 - lift
        knee = ((hip[0] + fx) / 2 + 0.5 * lift + 4, (hip[1] + fy) / 2 - 0.25 * lift)
        col = mix_hex(INK, "#000000", 0.3) if ph == 0.5 else INK
        p.stroke([hip, knee, (fx, fy)], lw, col)
        p.stroke([(fx, fy), (fx + U(m["foot"]), fy)], lw + 2, col)
    sw = math.sin(two * phase) * 34
    aw = 2 * U(m["arm_r"])
    _arm(p, (cx - 4, Y(m["sh_z"]) + bob), (cx - sw, Y(m["body_z0"] + 0.15) + bob), -1, aw)
    body = [(x, y + bob) for x, y in _pill(dict(m, body_a=m["body_b"] * 1.05), cx)]
    p.poly(body, o.get("shirt", "#f4efe2"), OL)
    if o.get("apron"):
        b = U(m["body_b"] * 1.05)
        yw, yb = Y(m["waist_z"]) + bob, (Y(m["bib_z"]) + bob if o.get("apron_kind") != "waist" else Y(m["waist_z"]) + bob)
        hem = Y(m["body_z0"]) + bob + 16
        shape = [(cx + b * 0.1, yb), (cx + b * 1.3, yb), (cx + b * 1.3, hem + sway * 6), (cx + b * 0.1, hem)]
        p.clip(body + [(cx + b * 1.4, hem + 30)], lambda: p.poly(shape, o["apron"], OL))
    if o.get("neck"):
        yt = Y(m["body_z1"] - 0.035) + bob
        p.poly([(cx + 10, yt - 4), (cx + U(m["body_b"]) + 6, yt), (cx + U(m["body_b"]) - 6, yt + 30)], o["neck"], 5)
        p.poly([(cx + U(m["body_b"]), yt + 6), (cx + U(m["body_b"]) + 22 - sway * 12, yt + 40), (cx + U(m["body_b"]) + 6 - sway * 12, yt + 44)], o["neck"], 4)
    p.ell(cx, hc, rx, ry, o.get("skin", HEAD), OL)
    # profile face toward the front (+x)
    ex, ey = cx + rx * 0.6, hc - 0.04 * ry
    if blink:
        p.stroke([(ex - 9, ey + 2), (ex + 9, ey + 2)], 6, INK)
    else:
        kind_e = FACES.get(expr, FACES["neutral"])[0]
        if kind_e in ("lid", "half", "focus"):
            p.clip([(ex - 30, ey - 2), (ex + 30, ey - 2), (ex + 30, ey + 40), (ex - 30, ey + 40)], lambda: p.ell(ex, ey + 3, 10, 13, INK, 0))
            p.stroke([(ex - 13, ey - 2), (ex + 13, ey - 2)], 6, INK)
        else:
            p.ell(ex, ey + 1, 10, 13, INK, 0)
    p.stroke([(ex - 14, ey - 0.3 * ry), (ex + 12, ey - 0.3 * ry - 2)], 10, INK)
    if o.get("moustache"):
        mx, my = cx + rx * 0.82, hc + 0.3 * ry
        p.poly(qcurve((mx + 8, my - 6), (mx - 30, my - 22), (mx - 52, my + 2), 8) + qcurve((mx - 52, my + 2), (mx - 20, my + 16), (mx + 8, my + 6), 8)[1:], INK, 0)
    else:
        p.stroke(qcurve((cx + rx * 0.55, hc + 0.44 * ry), (cx + rx * 0.72, hc + 0.5 * ry), (cx + rx * 0.86, hc + 0.4 * ry), 8), 5, INK)
    hat(p, o, cx, hc, rx, ry)
    _arm(p, (cx + 4, Y(m["sh_z"]) + bob), (cx + sw, Y(m["body_z0"] + 0.15) + bob), 1, aw)
    _recolour(p, start)
