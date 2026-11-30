# The food-story cast on top of toon.py (port of src/scenes/people.ts): outfits per role, the baker's cap and apron,
# a held roll, and Person - one Grease Pencil character in a Blender scene whose drawing follows its pose each frame.
# Unnamed, representative people only: bakers, customers, workers. Never a portrait of a real historical person.
# FRONT drawing for anyone who stands, works or talks; SIDE drawing only for someone crossing the frame (the stride is
# tied to the ground speed, so feet do not slide; walking left is the same drawing mirrored).
import math
from pen import Pen, INK
from toon import SKINS, body_front, body_side
import brand
import roundrick

# (the 2026-11-28 egg.py cast, rejected in FEEDBACK #36, moved to legacy/ in spec v2 V08)


def style_of(who):
    """the drawing module of this kind of person: roundrick (production since 2026-11-29, spec v2 V02), else brand"""
    return roundrick if STYLE == "roundrick" else brand


# 2026-11-29 (spec v2 V02) the user approved the round-head cast of brand/character/roundrick-reference.jpg as the production
# style: "roundrick". "brand" = the cast after the brand/character sheets (2026-11-24), kept with its golden snapshot
# (tests/fixtures/brand_golden.json); "toon" = the old bean-head cast. "roundrick" and "brand" share one code path below.
STYLE = "roundrick"
DRAWN = ("brand", "roundrick")      # styles whose module has outfit / draw_front / draw_side (style_of)


def _draw_version():
    """hash of the drawing code: part of every card's cache name (kit.card_png), so a card baked by older drawing code
    is never reused (2026-11-29: the Phase 0/1 test renders silently reused brand cards baked before egg.py existed)"""
    import hashlib, os
    h = hashlib.sha1()
    here = os.path.dirname(os.path.abspath(__file__))
    for f in ("brand.py", "roundrick.py", "people.py", "pen.py", "toon.py", "gpwrite.py"):
        p = os.path.join(here, f)
        if os.path.exists(p):
            h.update(open(p, "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:10]


DRAW_VERSION = _draw_version()

SU = 0.00216                     # metres per design unit
STRIDE = 0.72
STEP_M = 2 * 370 * SU * STRIDE   # ground covered by one full walk cycle of the side drawing
SIZE = {"adult": (1.68, 1.44), "stout": (1.68, 1.44), "slim": (1.68, 1.44), "kid": (1.29, 1.07),   # crown, head centre above the feet (m)
        "egg_adult": (1.83, 1.605), "egg_stout": (1.83, 1.601)}


def size_of(who, v):
    """(crown, head centre) above the feet in metres for this character in the current style (roundrick measures its own:
    a bigger round head, crown ~1.71 m); falls back to SIZE per build"""
    if STYLE == "roundrick":
        m = roundrick.metres(roundrick.outfit(who, v))
        return m["crown"], m["head_z"]
    return SIZE.get(build_of(who, v), SIZE["adult"])


COATS = ["#3f6fb5", "#8c3b4a", "#5d7a3a", "#b5653f", "#2f5f6a", "#7b5ac9"]


def outfit_for(who, v):
    skin = SKINS[v % 4]
    if who == "baker":   # a coloured neckerchief on every working outfit (FEEDBACK_LOG #14)
        o = dict(jacket="#f3efe4", pants="#6a5a4a", boots="#4a3426", skin=skin, build="stout" if v % 2 else "adult", neck=["#c8402f", "#3f6fb5", "#d9a441"][v % 3])
        if v % 3 == 1:
            o["moustache"] = "#4a3426"
        return o
    if who == "chef":    # classic baker from the channel's character sheet: toque, double-breasted jacket, apron, red neckerchief
        return dict(jacket="#fbf8f0", pants="#4a4650", boots="#3a2a20", skin=skin, build="stout", moustache="#4a2f20", hat="toque", neck="#d23a32",
                    apron="#fffdf6", flour=True, buttons2=True, bigMoustache=True)
    if who == "apprentice":
        return dict(jacket="#e9e2d0", pants="#5a5046", boots="#4a3426", skin=skin, build="kid", neck="#3f8a5a")
    if who == "towns":   # early-modern townsfolk: caps and bonnets, no top hats
        if v % 2:
            return dict(jacket=COATS[v % 6], pants="#3b3f52", boots="#4a3426", skin=skin, hat="bonnet", dress=["#a8763a", "#8a5a6a", "#56708a"][v % 3])
        return dict(jacket=COATS[(v + 2) % 6], pants="#4a4238", boots="#3a2a20", skin=skin, hat="cap", cap="#6a4a32")
    if who == "paris":   # 1830s-1840s Paris street: top hats and bonnets
        if v % 2:
            return dict(jacket=COATS[(v + 1) % 6], pants="#3b3f52", boots="#4a3426", skin=skin, hat="bonnet", dress=["#d9a441", "#c25a7a", "#5a8fc2"][v % 3])
        return dict(jacket=["#2f3a52", "#4a2f3a", "#33453a"][v % 3], pants="#c9c2b0", boots="#2a2a2a", skin=skin, hat="tophat")
    if who == "officer":  # a generic 1830s army officer (representative figure, not a portrait)
        return dict(jacket="#5b4f46", pants="#d8d2c2", boots="#2a2a2a", skin=skin, hat="shako", buttons="#e8c45a", belt=None, build="adult")
    if who == "worker":
        return dict(jacket="#eef3f6", pants="#9fb0bd", boots="#f4f1ea", skin=skin, hat="cap", cap="#eef3f6")
    return dict(jacket=["#e2453c", "#2f8f9d", "#f0b429", "#6c5ce7"][v % 4], pants="#3b4a6a", boots="#f4f1ea", skin=skin, hat="hair",
                hair=["#5a3b2a", "#2a201a", "#b58a4a", "#7a3a2a"][v % 4])


def build_of(who, v):
    o = style_of(who).outfit(who, v) if STYLE in DRAWN else outfit_for(who, v)
    return o.get("build") or "adult"


def can_walk_side(who, v):
    return not outfit_for(who, v).get("dress")


def baker_extras(p, stout):
    """soft cloth cap + apron for bakers (drawn over the standard body)"""
    p.rot = None
    w = 78 if stout else 66
    p.poly([(300 - w, 462), (300 + w, 462), (300 + w + 6, 668), (300 - w - 6, 668)], "#fbf8f0", 7)
    p.stroke([(300 - w, 462), (300 - 40, 428)], 7)
    p.stroke([(300 + w, 462), (300 + 40, 428)], 7)
    p.ell(300, 206, 96, 46, "#fbf8f0", 8)
    p.ell(300, 176, 80, 52, "#fbf8f0", 8, 180, 360)


def draw_person(p, who, v, **o):
    of = outfit_for(who, v)
    o.setdefault("mode", "stand")
    body_front(p, of, seed=v * 3 + 1, **o)
    if who == "baker" and not o.get("tilt"):
        baker_extras(p, of.get("build") == "stout")


def to_canvas(h):
    return (300 + h[0] / SU, 975 - h[1] / SU)


def held_roll(p, x, y, croissant, ink=INK, hand=None):
    """a bread roll (or croissant) held at the hand (x, y). ink = outline colour of the drawing style; hand = (skin
    colour, radius, outline width): the hand is drawn again OVER the roll so the fingers close on it. Without `hand`
    (the old toon cast) the hand is the toon cast's dark knob, as before."""
    pts = [(x + 30 * math.cos(math.pi * (1.15 + 0.7 * i / 14)), y + 26 + 30 * math.sin(math.pi * (1.15 + 0.7 * i / 14))) for i in range(15)]
    p.stroke(pts, 24 if croissant else 19, ink)
    p.stroke(pts, 17 if croissant else 12, "#d98f3c" if croissant else "#e6b56a")
    if croissant:
        for k in (4, 7, 10):
            p.stroke([(pts[k][0] - 4, pts[k][1] - 7), (pts[k][0] + 4, pts[k][1] + 7)], 2.5, "#8a4f22")
    if hand:
        skin, r, ol = hand
        p.ell(x, y, r, r, skin, ol)
    else:
        p.dot(x, y, 12)


def face_of(expr, who=None):
    """(eyes, brows, mouth) of an expression name (in the drawing style of `who`), or a tuple given part by part (a
    mixed emotion, e.g. ("wide", "high", "smile") = surprised and delighted)"""
    if isinstance(expr, (tuple, list)):
        return tuple(expr)
    F = style_of(who).FACES if who else brand.FACES
    return F.get(expr, F["neutral"])


# staggered change of expression (2026-11-28, the user chose the timing of the sample scene in the RicksClips plan:
# brows 7.7 s -> blink into smiling eyes 7.9 s -> mouth and nod 8.0 s), frames after the change starts:
# brows first, then a blink that hides the change of eye shape, then the mouth with a small nod that overshoots
REACT_BLINK = (4, 6)       # eyes closed on frames [4, 6); the new eye shape opens on frame 6 (0.2 s after the brows)
REACT_MOUTH = 9            # the mouth changes 9 frames (0.3 s) after the brows, together with the nod
REACT_BOB = (9, 13, 0.015) # nod on frames [9, 13): down, then a 3-4 frame overshoot back up; metres, small so feet stay planted


def react(t, t0, src, dst, fps=30, who=None):
    """pose options for a character changing from expression `src` to `dst` at t0 (seconds in the shot); t = now.
    Returns {"face": (eyes, brows, mouth), "bob": metres}: put "face" into the pose options "o" and "bob" next to "at".
    Brows lead, the new eyes appear inside a blink, then the mouth with a nod that overshoots (REACT_* above)."""
    k = int(round((t - t0) * fps))
    (e0, b0, m0), (e1, b1, m1) = face_of(src, who), face_of(dst, who)
    if k < 0:
        return {"face": (e0, b0, m0), "bob": 0.0}
    eyes = "blink" if REACT_BLINK[0] <= k < REACT_BLINK[1] else (e1 if k >= REACT_BLINK[1] else e0)
    mouth = m1 if k >= REACT_MOUTH else m0
    a, b, h = REACT_BOB
    bob = 0.0
    if a <= k < b:
        u = (k - a) / (b - a)
        bob = -h * math.sin(u * 2 * math.pi) * (1.0 - 0.6 * u)    # a nod: down, then a smaller overshoot up, then rest
    return {"face": (eyes, b1, mouth), "bob": round(bob, 4)}


def expr_key(expr, who=None):
    """an expression argument as it goes into the card key and to the drawing: a name stays a name; a change
    {"from", "to", "u"} gets u in tenths (10 steps, so ~10 frames of a change reuse the cached cards); a blend
    (a, b, t) gets t in tenths. Styles without changes (toon) get the nearer of the two names."""
    if isinstance(expr, dict):
        u = round(float(expr["u"]) * 10) / 10
        if style_of(who) not in (brand, roundrick):
            return expr["to"] if u >= 0.5 else expr["from"]
        return expr["from"] if u <= 0 else expr["to"] if u >= 1 else {"from": expr["from"], "to": expr["to"], "u": u}
    if isinstance(expr, (tuple, list)) and len(expr) == 3 and isinstance(expr[2], (int, float)):
        t = round(float(expr[2]) * 10) / 10
        if style_of(who) not in (brand, roundrick):
            return expr[1] if t >= 0.5 else expr[0]
        return expr[0] if t <= 0 else expr[1] if t >= 1 else (expr[0], expr[1], t)
    return expr


def pose_key(who, v, f, o):
    """the drawing for this pose: (key, primitives function). Same key = same picture (drawn once, reused).
    o["face"] = (eyes, brows, mouth) overrides the expression part by part (see react); o["blink"] forces the blink."""
    blink = bool(o["blink"]) if "blink" in o else (f + v * 37) % 113 < 4
    face = tuple(o["face"]) if o.get("face") else None
    if o.get("side"):
        sd = o["side"]
        phase = round(((sd["dist"] / STEP_M) % 1 + 1) % 1 * 24) / 24
        key = f"{STYLE}|side|{who}|{v}|{phase}|{sd['dir']}|{int(blink)}"

        def draw():
            p = Pen(mirror=sd["dir"] < 0)
            if STYLE in DRAWN:
                style_of(who).draw_side(p, style_of(who).outfit(who, v), phase=phase, expr=o.get("expr", "neutral"), blink=blink, stride=STRIDE)
                return p.prims
            body_side(p, outfit_for(who, v), mode="march", phase=phase, stride=STRIDE, stomp=0.75, expr=o.get("expr", "neutral"), blink=blink, seed=v * 3 + 1)
            return p.prims
        return key, draw
    wave = round(o["wave"] * 6) / 6 if o.get("wave") is not None else None
    walking = o.get("walk") is not None
    phase = round((o["walk"] % 1) * 12) / 12 if walking else 0
    hands = [tuple(round(c) for c in to_canvas(h)) if h else None for h in o["hands"]] if o.get("hands") else None
    layer = o.get("layer", "full")      # "torso" / "head": the parts of the hybrid 3D rig; "face": the decal of the 3D head (rig_chef.py)
    expr = expr_key(o.get("expr", "neutral"), who)
    if STYLE in DRAWN:
        # only what brand.draw_front really draws goes into the key (spec T08 / L3: wave, walk phase and walking used to
        # be in it, so up to 12 identical 1800 px cards were baked for one drawing)
        key = f"{STYLE}|{style_of(who).__name__}|front|{who}|{v}|{expr}|{int(blink)}|{o.get('look', 0)}|{hands}|{o.get('hold')}" + (f"|{face}" if face else "") + (f"|{layer}" if layer != "full" else "")
        # (spec v2.1 V02b) the 2D head card of the 3D cook turns with the camera: view_yaw in VIEW_STEP (5 deg) steps and the
        # hat bounce in 3-unit steps make one cached card each; both 0 = the Phase A key, unchanged
        turn = {}
        if hasattr(style_of(who), "VIEW_STEP"):
            vs = style_of(who).VIEW_STEP
            vy = round(style_of(who).wrap_deg(o.get("view_yaw", 0.0)) / vs) * vs
            hb = round(float(o.get("hat_bounce", 0.0)) / 3.0) * 3.0
            if vy:
                turn["view_yaw"], key = float(vy), key + f"|vy{int(vy)}"
            if hb:
                turn["hat_bounce"], key = hb, key + f"|hb{int(hb)}"
    else:
        key = f"{STYLE}|front|{who}|{v}|{expr}|{int(blink)}|{wave}|{o.get('look', 0)}|{phase}|{walking}|{hands}|{o.get('hold')}" + (f"|{face}" if face else "") + (f"|{layer}" if layer != "full" else "")

    def draw():
        p = Pen()
        if STYLE in DRAWN:
            mod = style_of(who)
            ofit = mod.outfit(who, v)
            hs = mod.draw_front(p, ofit, expr=expr, blink=blink, hands=hands, look=o.get("look", 0), face=face, layer=layer, **turn)
            if o.get("hold") and hands and hands[1] and layer == "full":
                # the brand ink, and the brand hand drawn over the roll (spec T08 / L2: a black toon knob used to cover it)
                held_roll(p, hs[1][0], hs[1][1], o["hold"] == "croissant", ink=mod.INK, hand=(ofit.get("hand", ofit["skin"]), 13, 5))
            return p.prims
        draw_person(p, who, v, expr=o.get("expr", "neutral"), blink=blink, mode="stroll" if walking else "stand", phase=phase, wave=wave, look=o.get("look", 0), hands=hands)
        if o.get("hold") and hands and hands[1]:
            held_roll(p, hands[1][0], hands[1][1], o["hold"] == "croissant")
        return p.prims
    return key, draw
