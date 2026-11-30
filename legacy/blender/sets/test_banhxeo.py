# Behaviour of the test set test_banhxeo (built by blender/scenes/test_banhxeo.py), read by blender/shot.py.
# Shows the 2026-11-28 staging fields: ctx["contact"] drives the batter's reaction, "grip" ties the ladle to the cook's
# hand with Child Of on the contact frame, people.react() staggers the cook's change of expression. Works with the flat
# card ("hands" in drawing metres) and with the hybrid 3D rig ("reach" in world metres): pass --rig 3d to film.mjs guide.
# Hands: index 0 = drawing left = the cook's RIGHT hand (ladle); index 1 = the cook's LEFT hand (pan handle).
import math
import bpy
from mathutils import Vector, Quaternion, Euler
from people import react

CAST = [("cook", "chef", 0)]
REST = [(-0.37, 0.58), (0.37, 0.58)]           # hands hanging (drawing metres: x right, y up from the feet)
SWIRL_TILT, SWIRL_SEC = 7.0, 1.2               # x3: the pan tilts 7 degrees and the tilt goes round once in 1.2 s
GRIP_PAN = Vector((0.40, 0.08, 0.972))         # where the left hand holds the pan handle (pan at rest)


def _card_hand(world, at, cam_pos):
    """drawing position on the card at `at` (turned toward the camera) where the drawn hand LOOKS like it touches a
    world point: the point where the camera ray to that world point crosses the card plane (the card is flat, so the
    touch can only be true on screen, not in depth)"""
    cam, at, world = Vector(cam_pos), Vector(at), Vector(world)
    d = cam - at
    yaw = math.atan2(d.x, -d.y)
    n = Quaternion((0.0, 0.0, 1.0), yaw) @ Vector((0.0, -1.0, 0.0))       # card front normal
    ray = world - cam
    den = ray.dot(n)
    p = world if abs(den) < 1e-6 else cam + ray * ((at - cam).dot(n) / den)
    loc = Quaternion((0.0, 0.0, 1.0), -yaw) @ (p - at)
    return (loc.x, loc.z)


def _lerp(a, b, k):
    return a + (b - a) * k


def _smooth(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def _swirl_rot(ctx, sid):
    c = ctx["contact"]
    if sid != "x3" or not c or c["after"] < 0 or c["after"] > SWIRL_SEC:
        return (0.0, 0.0, 0.0)
    ph = 2 * math.pi * c["after"] / SWIRL_SEC
    env = math.sin(math.pi * c["after"] / SWIRL_SEC)       # eases in and out of the swirl
    t = math.radians(SWIRL_TILT) * env
    return (t * math.cos(ph), t * math.sin(ph), 0.0)


def _pan_grip(rot):
    sw = bpy.data.objects["PANSWIRL"]
    return sw.location + Euler(rot).to_matrix() @ (GRIP_PAN - sw.location)


def pose(ctx, shot, marks, acts, cam_pos):
    at = marks["cook"].translation.copy()
    sid, c = shot["id"], ctx["contact"]
    rest_w = [at + Vector((REST[i][0], -0.05, REST[i][1])) for i in (0, 1)]
    if sid == "x1":
        lad = bpy.data.objects["PROP-ladle"]
        top = max(k[2] for k in lad.bound_box)                         # kit.cyl puts the origin mid-length: read the real top
        handle = lad.matrix_world @ Vector((0.0, 0.0, top - 0.02))    # just below the top of the ladle's handle
        pan_rim = Vector((-0.17, 0.08, 1.12))                          # above the pan's near rim, toward the ladle side
        if c and c["after"] < 0:      # reach for the handle, arriving on the contact frame
            hand = _lerp(rest_w[0], handle, _smooth(1.0 + c["after"] / max(1e-3, c["t"])))
            tilt = 0.0
        else:                         # lift the full ladle and carry it to the pan rim, tilting the wrist at the end
            k = _smooth((c["after"] if c else 0.0) / 1.3)
            hand = _lerp(handle, pan_rim + (handle - lad.matrix_world.translation) * 0.0, k)
            tilt = 35.0 * _smooth((k - 0.6) / 0.4)
        return {"cook": {"at": tuple(at), "o": {"expr": "listen", "hands": [_card_hand(hand, at, cam_pos), None]},
                         "reach": [tuple(hand), None], "hand_rot": [(0.0, tilt, 0.0), None], "face_to": tuple(pan_rim),
                         "grip": {"hand": 0, "prop": "PROP-ladle"}}}
    if sid == "x3":
        g = _pan_grip(_swirl_rot(ctx, sid))
        return {"cook": {"at": tuple(at), "o": {"expr": "listen", "hands": [None, _card_hand(g, at, cam_pos)]},
                         "reach": [None, tuple(g)], "face_to": (0.0, 0.08, 0.95), "show_head": False}}
    if sid == "x4":
        r = react(ctx["t"], float(ctx["params"].get("react", 0.2)), "listen", ("happy", "high", "grin"), ctx["fps"])
        return {"cook": {"at": tuple(at), "o": {"expr": "listen", "face": r["face"]}, "bob": r["bob"]}}
    return {}


def _vis(ob, on, fr):
    ob.hide_render = ob.hide_viewport = not on
    ob.keyframe_insert("hide_render", frame=fr)
    ob.keyframe_insert("hide_viewport", frame=fr)


def _scale(ob, sx, sz, fr):
    ob.scale = (sx, sx, sz)
    ob.keyframe_insert("scale", frame=fr)


def frame(ctx, shot, fr):
    O = bpy.data.objects
    sid, c = shot["id"], ctx["contact"]
    after = c["after"] if c else -1.0
    batter, edge, hole, stream = O["FOOD-batter"], O["FOOD-edge"], O["FOOD-edge-hole"], O["FOOD-stream"]
    bubbles = [O[f"FOOD-bubble-{i:02d}"] for i in range(14)]
    steams = [O[f"steam-{i}"] for i in range(3)]
    # x1: the ladle dips: the batter in the bowl dimples and ripples, and the ladle comes up full
    bowl_b, full = O.get("FOOD-bowl-batter"), O.get("FOOD-ladle-full")
    if bowl_b is not None and full is not None:
        dip = sid == "x1" and 0.0 <= after < 0.7
        k = max(0.0, 1.0 - after / 0.7) if dip else 0.0
        bowl_b.scale = (1.0, 1.0, 1.0 + 3.0 * k * abs(math.sin(after * 20)))
        bowl_b.keyframe_insert("scale", frame=fr)
        _vis(full, sid == "x1" and after >= 0.0, fr)
    sw = O["PANSWIRL"]
    sw.rotation_euler = _swirl_rot(ctx, sid)
    sw.keyframe_insert("rotation_euler", frame=fr)
    # batter disc: nothing before it is poured (x1, x2 before contact); spreads over 0.8 s after it hits the oil
    if sid == "x1" or (sid == "x2" and after < 0):
        s = 0.0
    elif sid == "x2":
        s = 0.22 + 0.78 * min(1.0, after / 0.8) ** 0.6
    elif sid == "x3":
        s = 1.0 + 0.06 * _smooth(max(0.0, after) / 0.6)                # the swirl thins it a little wider
    else:
        s = 1.06
    _vis(batter, s > 0, fr)
    _scale(batter, max(s, 1e-4), 1.0, fr)
    pouring = sid == "x2" and after < 1.0
    _vis(stream, pouring, fr)
    bub = (sid == "x2" and after >= 0) or (sid == "x3" and after < 0.8)
    for i, ob in enumerate(bubbles):
        _vis(ob, bub, fr)
        a = 2 * math.pi * i / 14 + 0.3 * math.sin(ctx["t"] * 3 + i)
        r = 0.15 * max(0.3, min(1.06, s))
        ob.location = (r * math.cos(a), 0.08 + r * math.sin(a), 0.964 + 0.003 * math.sin(ctx["t"] * 20 + i * 1.7))
        ob.keyframe_insert("location", frame=fr)
        w = 1.0 + 0.35 * math.sin(ctx["t"] * 18 + i * 2.1)
        ob.scale = (0.022 * w, 0.022 * w, 0.012 * w)
        ob.keyframe_insert("scale", frame=fr)
    # wet to crisp: from the swirl on, the gold crisp ring grows inward from the edge (the wet centre shrinks)
    crisp = (sid == "x3" and after >= 0.0) or sid == "x4"
    dry = 1.0 if sid == "x4" else _smooth(max(0.0, after) / 1.6) if sid == "x3" else 0.0
    _vis(edge, crisp, fr)
    _vis(hole, crisp, fr)
    _scale(edge, 1.06 if crisp else 1.0, 1.0, fr)
    _scale(hole, (1.06 - 0.28 * dry) if crisp else 1.0, 1.0, fr)
    for i, ob in enumerate(steams):
        on = (sid == "x2" and after >= 0.15) or sid in ("x3", "x4")
        _vis(ob, on, fr)
        ph = (ctx["f"] / ctx["fps"] * 0.5 + i / 3) % 1.0
        base = (0.05, 0.42, 1.25) if sid == "x4" else (-0.06 + 0.06 * i, 0.08, 1.0)
        ob.location = (base[0] + 0.05 * math.sin(ph * 6 + i), base[1], base[2] + 0.45 * ph)
        ob.keyframe_insert("location", frame=fr)
        k = 0.6 + 0.8 * ph
        ob.scale = (0.07 * k, 0.07 * k, 0.12 * k)
        ob.keyframe_insert("scale", frame=fr)
    cheek = O.get("light-cheek")
    if cheek is not None:          # x4: a warm light on the cook's cheek
        cheek.data.energy = 30.0 if sid == "x4" else 0.0
        cheek.data.keyframe_insert("energy", frame=fr)
