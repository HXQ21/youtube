# Behaviour of the golden test set kitchen_banhxeo (spec T11, built by blender/scenes/kitchen_banhxeo.py), read by
# blender/shot.py. The cook is a RIG_CAST character (blender/rig_chef.py): the hands hold the real tools through GRIP-
# empties and the set animates the tools. Timing is in frames inside each shot (ctx["lf"]), following the spec table:
#   q01 hero_stove  hands on GRIP-pan and GRIP-ladle; the full ladle rests, lifts (anticipation), tilts to the pan rim and
#                   a lip of batter starts to spill on the last frames (cut on action, one frame before it lands)
#   q02 pan_macro   (static) contact on the first frame: oil spits, a thin steam column, the batter disc spreads while
#                   the ladle circles clockwise (lf 0-41), then hundreds of tiny holes and a white lace rim (lf 42-)
#   q03 pan_top     (no face) the left hand shakes the pan round (lf 0-26), the edge turns golden lace; the right hand
#                   brings three shrimp and scallions over the pan and lets go on the contact frame (lf 30)
#   q04 chef_react  focused face (lf 0-12), the 10-frame change to a grin (lf 13-23: brows, blink, mouth + bounce, T08),
#                   then the right hand takes the wooden lid and lowers it onto the pan (contact lf 45)
# Hand index 0 = the cook's RIGHT hand (drawing left, world -X: ladle, shrimp, lid); 1 = the LEFT hand (pan handle).
import math
import bpy
from mathutils import Vector, Euler

CAST = [("cook", "chef", 0)]
RIG_CAST = ["cook"]
PAN_C = Vector((0.0, 0.08, 0.74))
BATTER_Z = 0.74
BOWL = Vector((-0.46, 0.24, 0.8))
PLATE = Vector((-0.5, -0.12, 0.7))
LID_HOME = Vector((-0.75, 0.3, 0.69))
FPS = 30


def _sm(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def _lerp(a, b, k):
    return a + (b - a) * k


def _vis(ob, on, fr):
    ob.hide_render = ob.hide_viewport = not on
    ob.keyframe_insert("hide_render", frame=fr)
    ob.keyframe_insert("hide_viewport", frame=fr)


def _key(ob, fr, loc=None, rot=None, scale=None):
    if loc is not None:
        ob.location = tuple(loc)
        ob.keyframe_insert("location", frame=fr)
    if rot is not None:
        ob.rotation_euler = tuple(rot)
        ob.keyframe_insert("rotation_euler", frame=fr)
    if scale is not None:
        ob.scale = tuple(scale)
        ob.keyframe_insert("scale", frame=fr)


def _n(ctx):
    return max(1, round(ctx["dur"] * FPS))


# ---------------------------------------------------------------- the ladle: one function for the set and the cook
def ladle_state(sid, lf, n):
    """(location of the ladle's bowl, rotation (radians), tilt 0..1) on this frame"""
    rest_rot = (math.radians(30), 0.0, math.radians(25))
    if sid == "q01":
        a, b = n * 0.33, n * 0.66
        if lf < a:                                          # stirring the batter round the bowl before scooping (V06)
            w = 2 * math.pi * lf / max(1.0, a) * 1.5
            env = math.sin(math.pi * min(1.0, lf / max(1.0, a)))
            loc = BOWL + Vector((0.04 * math.cos(w) * env, 0.04 * math.sin(w) * env, 0.012 * math.sin(2 * w) * env))
            return loc, (rest_rot[0], 0.0, rest_rot[2] + 0.25 * math.sin(w) * env), 0.0
        if lf < b:                                          # anticipation: lift it out, full
            k = _sm((lf - a) / (b - a))
            return _lerp(BOWL, BOWL + Vector((0.05, -0.02, 0.15)), k), rest_rot, 0.0
        k = _sm((lf - b) / (n - b))                         # carry to the pan rim and tilt the wrist
        loc = _lerp(BOWL + Vector((0.05, -0.02, 0.15)), PAN_C + Vector((-0.13, 0.0, 0.17)), k)
        return loc, (rest_rot[0], math.radians(-55) * k, rest_rot[2]), k
    if sid == "q02":
        if lf <= 41:                                        # pouring: clockwise circle over the pan
            a = -2 * math.pi * min(1.0, lf / 41.0) * 0.85 + math.pi
            loc = PAN_C + Vector((0.09 * math.cos(a), 0.09 * math.sin(a), 0.16))
            return loc, (rest_rot[0], math.radians(-60), rest_rot[2] + a - math.pi), 1.0
        k = _sm((lf - 41) / 14.0)                            # empty: lifted up and out of the frame
        loc = _lerp(PAN_C + Vector((-0.09, 0.0, 0.16)), PAN_C + Vector((-0.3, 0.2, 0.6)), k)
        return loc, (rest_rot[0], math.radians(-60) * (1 - k), rest_rot[2]), 0.0
    return BOWL, rest_rot, 0.0


def grip_world(name):
    ob = bpy.data.objects[name]
    return ob.matrix_world.translation.copy()


def shrimp_hand(lf):
    """q03: the right hand brings the shrimp from the plate over the pan, lets go at lf 30, then rises"""
    over = PAN_C + Vector((-0.02, -0.02, 0.13))
    if lf < 24:
        return _lerp(PLATE + Vector((0, 0, 0.05)), over, _sm(lf / 24.0))
    if lf < 30:
        return over
    return _lerp(over, over + Vector((-0.15, 0.15, 0.2)), _sm((lf - 30) / 20.0))


def lid_state(lf):
    """q04: the lid on the table until lf 24, carried above the pan by lf 40, set down on the contact frame lf 45"""
    above, on = PAN_C + Vector((0.0, 0.0, 0.2)), PAN_C + Vector((0.0, 0.0, 0.035))
    if lf < 24:
        return LID_HOME
    if lf < 40:
        k = _sm((lf - 24) / 16.0)
        return _lerp(LID_HOME, above, k) + Vector((0, 0, 0.12 * math.sin(math.pi * k)))
    if lf < 45:
        return _lerp(above, on, _sm((lf - 40) / 5.0))
    return on


# ---------------------------------------------------------------- the cook
def pose(ctx, shot, marks, acts, cam_pos):
    at = tuple(marks["cook"].translation)
    sid, lf = shot["id"], ctx["lf"]
    base = {"at": at, "chest_to": tuple(PAN_C)}
    if sid == "q01":
        n = max(1, round(ctx["dur"] * FPS))
        lean = 6.0 + 10.0 * _sm((lf - n * 0.33) / (n * 0.5))          # leans in as the ladle comes to the pan
        return {"cook": {**base, "o": {"expr": "focused"}, "hold": {0: "GRIP-ladle", 1: "GRIP-pan"}, "chest_pitch": lean, "head_pitch": -lean * 0.35}}
    if sid == "q03":
        # the head is off this top view until the shrimp land; then the camera flies round and up toward the cook's face
        # (spec v2.1 orbit glide q03 -> q04) and the 2D head turns to it (Z-billboard, view_yaw)
        return {"cook": {**base, "show_head": lf >= 30, "o": {"expr": "focused"}, "hold": {1: "GRIP-pan"}, "reach": [tuple(shrimp_hand(lf)), None],
                         "chest_pitch": 14.0 * _sm(lf / 20.0)}}
    if sid == "q04":
        t0 = round(float(ctx["params"].get("react", 0.43)) * FPS)
        expr = "focused" if lf < t0 else "grin" if lf >= t0 + 10 else {"from": "focused", "to": "grin", "u": (lf - t0) / 10.0}
        hold = {1: "GRIP-pan"}
        if lf >= 22:
            hold[0] = "GRIP-lid"
        # after the grin: a small chuckle in the shoulders while the lid goes on and settles
        bob = 0.014 * math.sin((lf - t0 - 10) * 0.9) if lf >= t0 + 10 else 0.0         # a chuckle in the shoulders
        lean = 4.0 + 12.0 * math.sin(math.pi * min(1.0, max(0.0, (lf - 20) / 32.0)))     # bends to set the lid, back up
        sway = 6.0 * math.sin((lf - 52) * 0.22) * min(1.0, (lf - 52) / 10.0) if lf >= 52 else 0.0   # a pleased sway once it is on
        return {"cook": {**base, "o": {"expr": expr}, "hold": hold, "bob": bob, "chest_pitch": lean, "head_pitch": -lean * 0.45, "chest_roll": sway}}
    return {}


# ---------------------------------------------------------------- the set, every frame
def frame(ctx, shot, fr):
    O = bpy.data.objects
    sid, lf, n = shot["id"], ctx["lf"], _n(ctx)
    t = ctx["f"] / FPS
    # the steam's noise drifts (spec v2 V06: soft wisps, not grey eggs)
    sm = bpy.data.materials.get("kb_steam")
    if sm and sm.node_tree.nodes.get("steam_noise"):
        w = sm.node_tree.nodes["steam_noise"].inputs["W"]
        w.default_value = t * 0.9
        w.keyframe_insert("default_value", frame=fr)
    # the stove fire flickers
    fl = O["light-fire"]
    fl.data.energy = 22.0 * (1.0 + 0.12 * math.sin(t * 13.0) + 0.07 * math.sin(t * 31.0 + 1.3))
    fl.data.keyframe_insert("energy", frame=fr)
    # the ladle and the stream of batter from its lip
    lad = O["PROP-ladle"]
    loc, rot, tilt = ladle_state(sid, lf, n)
    _key(lad, fr, loc=loc, rot=rot)
    _vis(O["FOOD-ladle-full"], (sid == "q01") or (sid == "q02" and lf < 36), fr)
    stream, pool = O["FOOD-stream"], O["FOOD-stream-pool"]
    # (spec v2 V06, B1) the pouring lip is the LOWEST point of the bowl's rim with the ladle's real turn (it used to be a
    # fixed world offset, so the stream hung in the air beside a ladle that circled the pan): LADLE-LIP is keyed there in
    # the ladle's own space, and the stream starts exactly at its world position
    R = Euler(rot).to_matrix()
    rim = [Vector((0.024 * math.cos(a), 0.024 * math.sin(a), 0.006)) for a in (2 * math.pi * i / 32 for i in range(32))]
    low = min(rim, key=lambda v: (R @ v).z)
    lip_e = O["LADLE-LIP"]
    lip_e.location = low
    lip_e.keyframe_insert("location", frame=fr)
    lip = Vector(loc) + R @ low
    out = Vector(((R @ low).x, (R @ low).y, 0.0))
    out = out.normalized() if out.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    if sid == "q01" and lf >= n - 6:                       # a lip of batter just starting to spill (never touches)
        top, bot = lip, lip + out * 0.003 + Vector((0, 0, -0.02 * (lf - (n - 6) + 1) / 6))
    elif sid == "q02" and lf <= 41:
        top, bot = lip, Vector((lip.x, lip.y, BATTER_Z + 0.004)) + out * 0.012
    else:
        top = bot = None
    _vis(stream, top is not None, fr)
    _vis(pool, top is not None and sid == "q02", fr)
    if top is not None:
        # a gentle fall: leaves the lip moving outward, then drops (mid point a little out and high)
        mid = top.lerp(bot, 0.4) + out * 0.006 + Vector((0, 0, 0.006))
        sp = stream.data.splines[0]
        n_pt = len(sp.points)
        for k, pt in enumerate(sp.points):
            u = k / (n_pt - 1)                              # on the quadratic curve top -> mid -> bot
            q = (1 - u) ** 2 * top + 2 * (1 - u) * u * mid + u * u * bot
            pt.co = (q.x, q.y, q.z, 1.0)
            pt.keyframe_insert("co", frame=fr)
        if sid == "q02":
            g = 0.6 + 0.4 * min(1.0, lf / 6.0)
            _key(pool, fr, loc=bot + Vector((0, 0, 0.001)), scale=(0.03 * g, 0.03 * g, 0.004))
    # the pan: the left hand jiggles it while the oil heats (q01), shakes it round (q03 lf 0-26) and once more to settle
    # the shrimp (q03 lf 50-), so the hold on the handle is never a dead hand (the hand follows its GRIP-pan)
    sw = O["PANSWIRL"]
    if sid == "q03" and lf <= 26:
        ph, env = 2 * math.pi * lf / 26.0, math.sin(math.pi * lf / 26.0)
        sw.rotation_euler = (math.radians(5) * env * math.cos(ph), math.radians(5) * env * math.sin(ph), 0.0)
    elif sid == "q03" and lf >= 50:
        ph, env = 2 * math.pi * (lf - 50) / 20.0, math.sin(math.pi * min(1.0, (lf - 50) / 31.0))
        sw.rotation_euler = (math.radians(3) * env * math.cos(ph), math.radians(3) * env * math.sin(ph), 0.0)
    elif sid == "q01" and lf < n * 0.6:
        sw.rotation_euler = (0.0, math.radians(1.5) * math.sin(lf * 0.55), 0.0)
    else:
        sw.rotation_euler = (0.0, 0.0, 0.0)
    sw.keyframe_insert("rotation_euler", frame=fr)
    # the batter: nothing before the contact, spreads while poured, then holes, white rim, golden lace
    batter, holes, rim, lace = O["FOOD-batter"], O["FOOD-holes"], O["FOOD-rim"], O["FOOD-lace"]
    if sid == "q01":
        s, h, r, l = 0.0, 0.0, False, 0.0
    elif sid == "q02":
        s = 0.12 + 0.88 * _sm(lf / 41.0) ** 0.7
        h = _sm((lf - 42) / 30.0) if lf >= 42 else 0.0
        r, l = lf >= 50, 0.0
    elif sid == "q03":
        s, h, r = 1.0, 1.0, True
        l = 0.9 + 0.1 * _sm(lf / 26.0)
    else:
        s, h, r, l = 1.0, 1.0, True, 1.0
    _vis(batter, s > 0, fr)
    _key(batter, fr, scale=(max(s, 1e-4), max(s, 1e-4), 1.0))
    _vis(holes, h > 0, fr)
    shine = O["FOOD-shine"]                                # oil glistening on the batter once it has spread
    _vis(shine, s > 0.6, fr)
    # the oil flares round the shrimp as they land (q03 lf 30-36): the glistening dots and the bubble holes swell, then settle
    flare = 0.28 * math.sin(math.pi * min(1.0, (lf - 30) / 6.0)) if sid == "q03" and 30 <= lf <= 36 else 0.0
    _key(shine, fr, scale=(max(s, 1e-4) * (1 + flare), max(s, 1e-4) * (1 + flare), 1.0))
    _key(holes, fr, scale=((0.55 + 0.45 * h) * (1 + 0.6 * flare), (0.55 + 0.45 * h) * (1 + 0.6 * flare), 1.0))
    _vis(rim, r, fr)
    _vis(lace, l > 0, fr)
    _key(lace, fr, scale=(max(l, 1e-4), max(l, 1e-4), 1.0))
    # oil spits on the contact (q02 lf 0-8), and again where the shrimp land in the soft batter (q03 lf 30-37)
    for i in range(10):
        sp = O[f"splash-{i}"]
        on = (sid == "q02" and lf <= 8) or (sid == "q03" and 30 <= lf <= 37)
        _vis(sp, on, fr)
        if on and sid == "q02":
            a = 2 * math.pi * i / 10 + 0.4
            tt = lf / FPS
            v, up = 0.35 + 0.15 * (i % 3), 0.9 + 0.2 * (i % 2)
            _key(sp, fr, loc=(PAN_C.x + 0.012 + v * tt * math.cos(a), PAN_C.y + v * tt * math.sin(a), BATTER_Z + 0.01 + up * tt - 4.9 * tt * tt))
        elif on:
            j = i % 3
            c = PAN_C + Vector((-0.06 + 0.06 * j, 0.03 * math.sin(j * 2.1), BATTER_Z - PAN_C.z + 0.008))
            a = 2 * math.pi * i / 10 + 0.9
            tt = (lf - 30) / FPS
            _key(sp, fr, loc=(c.x + 0.45 * tt * math.cos(a), c.y + 0.45 * tt * math.sin(a), c.z + 0.9 * tt - 4.9 * tt * tt), scale=(0.018, 0.018, 0.018))
    # steam: thin oil smoke while the pan heats (q01), a column from the contact (q02), wisps (q03); in q04 it drifts
    # across the bottom of the frame and puffs out under the lid once it is on
    for i in range(4):
        st = O[f"steam-{i}"]
        on = sid in ("q01", "q03", "q04") or (sid == "q02" and lf >= 2)
        _vis(st, on, fr)
        ph = (t * 0.6 + i / 4) % 1.0
        if sid == "q03" and 30 <= lf <= 46:
            # the shrimp hit the hot batter: a puff of steam bursts up where each one lands (the sizzle_drop moment)
            j = i % 3
            c = PAN_C + Vector((-0.06 + 0.06 * j, 0.03 * math.sin(j * 2.1), BATTER_Z - PAN_C.z + 0.01))
            g = (lf - 30) / 16.0
            k = 0.5 + 1.2 * min(1.0, (lf - 29) / 3.0) - 0.5 * max(0.0, g - 0.4)      # bursts within 3 frames, then thins
            _key(st, fr, loc=c + Vector((0.01 * (i - 1.5), 0.0, 0.03 + 0.12 * g)), scale=(0.08 * k, 0.08 * k, 0.12 * k))
            continue
        if sid == "q04" and lf >= 45:
            a = 2 * math.pi * i / 4 + 0.6
            base = PAN_C + Vector((0.24 * math.cos(a), 0.24 * math.sin(a), 0.06))
            loc = base + Vector((0.06 * math.cos(a) * ph, 0.06 * math.sin(a) * ph, 0.45 * ph))
            k = 0.9 + 1.4 * ph
            _key(st, fr, loc=loc, scale=(0.07 * k, 0.07 * k, 0.14 * k))
            continue
        if sid == "q04":
            base = Vector((-0.15 + 0.1 * i, 0.12, 1.0))
            loc = base + Vector((0.08 * ph, 0.0, 0.25 * ph))
        else:
            base = Vector((PAN_C.x + 0.01 + 0.03 * math.sin(i), PAN_C.y, BATTER_Z + 0.05))
            loc = base + Vector((0.02 * math.sin(ph * 6 + i), 0.0, 0.35 * ph))
        k = 0.5 + 0.9 * ph
        _key(st, fr, loc=loc, scale=(0.05 * k, 0.05 * k, 0.11 * k))
    # shrimp and scallions: on the plate, carried by the right hand in q03, dropped on the contact frame (lf 30)
    for i in range(3):
        sh = O[f"FOOD-shrimp-{i}"]
        spot = PAN_C + Vector((-0.06 + 0.06 * i, 0.03 * math.sin(i * 2.1), 0.0))
        if sid in ("q01", "q02"):
            loc = PLATE + Vector((-0.04 + 0.04 * i, 0.0, -0.01))
        elif sid == "q03" and lf < 28:          # held over the pan, then let go: a quick drop (lf 28-30)
            loc = shrimp_hand(lf) + Vector((-0.02 + 0.02 * i, 0.0, -0.03))
        elif sid == "q03" and lf < 30:
            k = (lf - 27) / 3.0
            loc = _lerp(shrimp_hand(26) + Vector((-0.02 + 0.02 * i, 0.0, -0.03)), spot + Vector((0, 0, BATTER_Z - PAN_C.z + 0.008)), k * k)
        else:
            loc = spot + Vector((0, 0, BATTER_Z - PAN_C.z + 0.004))     # sunk a little into the soft batter
        _key(sh, fr, loc=loc)
    for i in range(6):
        sc_ = O[f"FOOD-scallion-{i}"]
        spot = PAN_C + Vector((-0.08 + 0.035 * i, 0.06 * math.cos(i * 1.3), BATTER_Z - PAN_C.z + 0.008))
        if sid in ("q01", "q02") or (sid == "q03" and lf < 30):
            loc = PLATE + Vector((0.04 + 0.02 * (i % 3), -0.06 + 0.02 * (i // 3), -0.02))
            if sid == "q03" and lf >= 24:
                loc = shrimp_hand(lf) + Vector((0.01 * i, 0.0, -0.035))
        else:
            loc = spot
        _key(sc_, fr, loc=loc)
    # the wooden lid (q04)
    lid = O["PROP-lid"]
    rattle = (math.radians(2.5) * math.sin(lf * 2.3), math.radians(2.0) * math.sin(lf * 3.1 + 0.7), 0.0) if sid == "q04" and lf > 46 else (0.0, 0.0, 0.0)
    _key(lid, fr, loc=lid_state(lf) if sid == "q04" else LID_HOME, rot=rattle)       # the steam rattles the lid
    # the fire's warm bounce on the cook's chin in the reaction close-up
    ch = O["light-cheek"]
    ch.data.energy = 25.0 if sid == "q04" else 0.0
    ch.data.keyframe_insert("energy", frame=fr)
