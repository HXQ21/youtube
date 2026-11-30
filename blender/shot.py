# Render one segment of an episode in Blender: open the location's set file, move the camera along the storyboard path,
# stand the Grease Pencil cast on their marks with their poses, render the frames. Since 2026-11-26 (Seedance dropped)
# --quality final is the picture of the video itself (blender/look.py adds ink, cel bands and the food lights).
#   blender -b blender/sets/<scene>.blend --python blender/shot.py -- --timeline tl.json --segment '<json>' --out <dir>
#           [--quality draft|preview|final] [--frames a-b]   (a-b = timeline frames, for a quick look at a few frames)
# Set contract (blender/sets/<scene>.blend): geometry + lights in collection "Set"; cameras "CAM-<name>" (custom props
# kind, chars); character stand points "MARK-<role>" (empties, +Y = facing); action anchors "ACT-<name>".
# Characters and actions: blender/sets/<scene>.py (optional) with
#   CAST = [("baker", "baker", 0), ...]                       id, who, variant[, "card" | "chef"]
#       --rig card|chef forces one kind for every character (side-by-side comparisons). "show_head": False hides the
#       head (a flat card is all head: hidden). (The 2026-11-28 hybrid rig "3d", blender/rig25.py, moved to legacy/ in
#       spec v2 V08; the 3D cook is RIG_CAST / rig_chef.py.)
#   def pose(ctx, shot, marks, acts, cam_pos) -> {id: {"at": (x, y, z), "o": {...pose options...}, "bob": dz,
#                                                       "grip": {"hand": 0|1, "prop": "<object name>"}} | None}
#       o["hands"] = [(x, y) | None, (x, y) | None] in drawing metres; o["face"] = (eyes, brows, mouth) from people.react()
#       "grip": the 3D prop follows that hand with a Child Of constraint, Influence 0 -> 1 on the shot's contact frame
#       (or the first frame the grip is asked for when the shot has no contact), so the hand really holds the tool
#   def frame(ctx, shot, fr)   optional, called every frame (also without characters): key set variants at render frame fr
#   RIG_CAST = ["cook"]   (2026-11-29 spec T09) ids drawn with blender/rig_chef.py: 3D body + IK hands, head card on the
#       Head bone. Pose extras: "yaw" / "face_to" (body), "chest" (degrees the chest turns from the hips, +-35) or
#       "chest_to" (a point), "reach": [world point | None] x2 (IK hand targets), "hold": {hand index: "GRIP-<tool>"}
#       = that hand follows the Empty on the tool's handle (rig_chef.attach_hand_to_prop); track.json measures it.
# ctx carries the staging fields of the timeline: ctx["contact"] = {"t": contact time in the shot (s), "after": seconds
# since the contact (negative before it), "frame": render frame, "reaction": text} or None; ctx["focus"]; ctx["hold"].
# A single storyboard camera name X moves from CAM-X to CAM-XEnd when the set has both.
import json, math, os, sys, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "draw"))
import bpy
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, HERE)
from people import pose_key, SIZE, build_of, size_of
# Blender 5.3's F12/background Eevee draws live Grease Pencil over every mesh, so each pose is baked once to a cached
# transparent PNG (kit.card_png) and shown on an upright lit card plane that occludes and casts shadows.
from kit import card_png, card_mat, CARD_X, CARD_Z0, CARD_Z1
import camkit   # camera intelligence ported from three.js: level horizon, fit subjects, audit (#27)


def log(*a):
    print("[shot]", *a, flush=True)


def opts():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {}
    for i in range(len(a) - 1):
        if a[i].startswith("--"):
            o[a[i][2:]] = a[i + 1]
    return o


EASE = {"linear": lambda u: u, "smooth": lambda u: u * u * (3 - 2 * u), "out": lambda u: 1 - (1 - u) ** 3,
        # ease in and out with no jolt at either end (zero speed and zero acceleration): the "hold" settle uses it
        "smoother": lambda u: u * u * u * (u * (6 * u - 15) + 10),
        # (spec v2 V04) a camera glide: quintic in-out, a soft start, a clear rush in the middle, a soft landing
        "glide": lambda u: 16 * u ** 5 if u < 0.5 else 1 - (-2 * u + 2) ** 5 / 2,
        # a whip for very short glides (<= 0.35 s): exponential in-out
        "whip": lambda u: 0.0 if u <= 0 else 1.0 if u >= 1 else (2 ** (20 * u - 10) / 2 if u < 0.5 else (2 - 2 ** (-20 * u + 10)) / 2)}
GLIDE_SEC, GLIDE_MIN, GLIDE_MAX, WHIP_SEC = 0.45, 0.25, 0.80, 0.35
GLIDE_SHUTTER = 0.25          # motion blur shutter on glide frames only; 0 everywhere else (sharp ink)
HOLD_PUSH = 0.4      # a "hold" shot with one camera settles in by this share of the usual push, then stands still


def cam_spec(c, cams):
    """storyboard camera -> (from, to, ease). A single name X moves to CAM-XEnd when the set has one (e.g. orbit ->
    orbitEnd), so a storyboard written for three.js (one moving camera per name) still moves in Blender"""
    if isinstance(c, str):
        return (c, c + "End" if c + "End" in cams else c, "smooth")
    return (c["from"], c["to"], c.get("ease", "smooth"))


def cam_path(c, cams):
    """the extra path options of a storyboard camera object (spec v2 V04): via = a CAM-<name> the path bends through
    (quadratic Bezier, to go round a table or a stove), glide = [u0, u1] the share of the shot the move happens in (hold
    before u0, settle after u1)"""
    if isinstance(c, dict):
        return {"via": cams.get(c["via"]) if c.get("via") else None, "glide": c.get("glide")}
    return {"via": None, "glide": None}


def orbit_centre(orb):
    """the centre of an orbit path: [x, y, z], or an object name (MARK-cook, CAST-cook, FOOD-batter, ...)"""
    t = orb.get("target")
    if isinstance(t, (list, tuple)):
        return Vector(t)
    ob = bpy.data.objects.get(t) or bpy.data.objects.get("MARK-" + str(t)) or bpy.data.objects.get(str(t).upper())
    if ob is None:
        raise SystemExit(f"orbit target {t} is not in the set")
    if ob.type == "MESH":
        return sum((ob.matrix_world @ Vector(c) for c in ob.bound_box), Vector()) / 8
    return ob.matrix_world.translation.copy()


def path_point(p0, p1, k, via=None, orbit=None):
    """the camera position k (0..1) of the way from p0 to p1: straight; through `via` (quadratic Bezier); or around an
    orbit centre on a cylinder: radius, angle and height each interpolated, the angle the short way ("auto"), clockwise
    ("cw", seen from above), counter-clockwise ("ccw") or by arcDeg (spec v2.1 2.2.2, Kieu 3)"""
    if orbit is not None:
        c = orbit_centre(orbit)
        a, b = p0 - c, p1 - c
        r0, r1 = math.hypot(a.x, a.y), math.hypot(b.x, b.y)
        t0, t1 = math.atan2(a.y, a.x), math.atan2(b.y, b.x)
        d = math.atan2(math.sin(t1 - t0), math.cos(t1 - t0))
        if orbit.get("arcDeg") is not None:
            d = math.radians(float(orbit["arcDeg"]))
        elif orbit.get("dir") == "ccw" and d < 0:
            d += 2 * math.pi
        elif orbit.get("dir") == "cw" and d > 0:
            d -= 2 * math.pi
        r, t = r0 + (r1 - r0) * k, t0 + d * k
        return Vector((c.x + r * math.cos(t), c.y + r * math.sin(t), p0.z + (p1.z - p0.z) * k))
    if via is not None:
        return (1 - k) ** 2 * p0 + 2 * (1 - k) * k * via + k * k * p1
    return p0.lerp(p1, k)


def path_rot(q0, q1, aim0, aim1, pos, k, bend):
    """the camera turn along a path: slerp between the two ends; on a bent path (via / orbit) it also looks at the point
    between the two ends' aims, most in the middle of the move, so the subject stays in frame round the curve"""
    q = q0.slerp(q1, k)
    if not bend:
        return q
    look = (aim0.lerp(aim1, k) - pos)
    if look.length < 1e-6:
        return q
    return q.slerp(look.to_track_quat("-Z", "Y"), math.sin(math.pi * k))


ON_TWOS = 1          # characters change pose every frame (2 read as stutter next to a moving camera, #23)
DRIFT_PUSH, DRIFT_SIDE = 0.08, 0.03
# camera motion by purpose (2026-11-29 spec T07; Rick "Cashiers" 0:01-0:03.5 and "Second Draw" 0:50.4 hold the frame
# still on a small action): a "static" shot never moves; a "process" shot (hands on food) pushes in only a little and
# never drifts sideways, so the eye stays on the pan; a story / hook shot drifts sideways only when the CAM asks for it
# (custom prop side) or no character stands close to the lens
PROCESS_PUSH = 0.03
NEAR_CHAR_M = 3.0


def drift_of(cam, shot, marks):
    """(push, side) shares of the focus distance for a single-camera shot. A shot's params push / side win (used by the
    A side of the spec's A/B test to bring back the old 8 % + 3 % drift), then the CAM- custom props, then the rules"""
    if shot.get("static"):
        return 0.0, 0.0
    sp = shot.get("params") or {}
    if sp.get("push") is not None or sp.get("side") is not None:
        return float(sp.get("push", DRIFT_PUSH)), float(sp.get("side", DRIFT_SIDE))
    has_push, has_side = cam.get("push") is not None, cam.get("side") is not None
    if shot.get("pace") == "process":
        return (float(cam["push"]) if has_push else PROCESS_PUSH), (float(cam["side"]) if has_side else 0.0)
    push = float(cam["push"]) if has_push else DRIFT_PUSH
    if has_side:
        return push, float(cam["side"])
    pos = cam.matrix_world.translation
    near = bool(cam.get("chars", True)) and any((m.translation - pos).length < NEAR_CHAR_M for m in marks.values())
    return push, (0.0 if near else DRIFT_SIDE)


class Cast:
    """one character: an empty that stands on its mark and turns to the camera, with one card plane per distinct pose
    parented to it; each frame shows exactly one card (hide_render keyed with constant interpolation)"""
    def __init__(self, cid, who, v, coll):
        self.cid, self.who, self.v, self.coll = cid, who, v, coll
        self.root = bpy.data.objects.new(f"CAST-{cid}", None)
        coll.objects.link(self.root)
        self.cards, self.shown = {}, {}       # pose key -> plane; frame -> pose key (None = off screen)
        self.tops = {}                        # pose key -> top of the drawing above the feet (m): hats, raised hands
        self.crown, self.head = size_of(who, v)
        self.root["head"] = self.head         # look.cast_lights aims the face light at the head
        self.hands = {}                       # hand index -> empty HAND-<id>-<i> that follows the drawn hand (grips)
        self.grips = []                       # (render frame, hand index, prop name) when a grip is first asked for
        self.mark = None                      # MARK-<id> matrix of the set (its +Y = the way this character faces)
        self.track = {}                       # frame -> (shot id, sprite, (x, y), yaw): for audit EDGE / SLIDE / SPRITE_SWITCH
        self.lock = {}                        # shot id -> card yaw (radians), fixed for the whole shot (T05, FEEDBACK #7)

    def top(self, fr):
        """highest drawn point of this frame's card (a toque or raised hands reach above the head)"""
        return max(self.crown, self.tops.get(self.shown.get(fr), self.crown))

    def check_points(self, fr):
        """(feet, face, top) heights the framing checks use for this frame"""
        return 0.0, self.head, self.top(fr)

    def card(self, key, f, o):
        if key in self.cards:
            return self.cards[key]
        path = card_png(self.who, self.v, f, **o)
        me = bpy.data.meshes.new(f"{self.cid}-{len(self.cards):03d}")
        me.from_pydata([(-CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z1), (-CARD_X, 0, CARD_Z1)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="UVMap")
        for li, c in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li.index].uv = c
        me.materials.append(card_mat(path, self.head, max(0.12, self.crown - self.head)))
        self.tops[key] = card_top(path)
        ob = bpy.data.objects.new(me.name, me)
        self.coll.objects.link(ob)
        ob.parent = self.root
        ob["card"] = path
        self.cards[key] = ob
        return ob

    def card_yaw(self, q, at, sid, ref_pos):
        """the card's turn about Z. A pose may turn the character on purpose ("yaw" in degrees, or "face_to" a point);
        otherwise the card faces the camera of the shot's middle frame (ref_pos), clamped to +-YAW_MAX around the way its
        MARK faces, and that angle is HELD for the whole shot (2026-11-29 spec T05, FEEDBACK #7): a flat card that turns
        with a moving camera every frame reads as a cardboard cut-out spinning on a pin."""
        if q.get("yaw") is not None:
            return math.radians(float(q["yaw"]))
        if q.get("face_to") is not None:
            d = Vector(q["face_to"]) - at
            return math.atan2(d.x, -d.y)
        if sid in self.lock:
            return self.lock[sid]
        d = Vector(ref_pos) - at
        yaw = math.atan2(d.x, -d.y)
        if self.mark is not None:
            fwd = self.mark.to_quaternion() @ Vector((0.0, 1.0, 0.0))
            base = math.atan2(fwd.x, -fwd.y)
            dy = math.atan2(math.sin(yaw - base), math.cos(yaw - base))
            lim = math.radians(camkit.YAW_MAX)
            yaw = base + max(-lim, min(lim, dy))
        self.lock[sid] = yaw
        return yaw

    def show(self, fr, f, q, cam_pos, sid=None, ref_pos=None, light=(0.0, 0.0)):
        if q is None or q.get("show_head") is False:      # a flat card is all head: "show_head": False hides it
            self.shown[fr] = None
            return
        self.pick_card(fr, f, q, light)
        self.place(fr, q, sid, ref_pos if ref_pos is not None else cam_pos)

    def pick_card(self, fr, f, q, light):
        """the drawing shown on frame fr (cached card), with its light keys (crescent side, night)"""
        prev = self.shown.get(fr - 1)
        if prev is not None and fr % ON_TWOS:   # 2D animation "on twos": the drawing changes every other frame
            key = prev
        else:
            key, _ = pose_key(self.who, self.v, f, q.get("o", {}))
            self.card(key, f, q.get("o", {}))
        self.shown[fr] = key
        # the crescent / rim of kit.card_mat: which side of the frame the key light comes from, and night
        ob = self.cards[key]
        ob["key_side"], ob["night"] = float(light[0]), float(light[1])
        ob.keyframe_insert('["key_side"]', frame=fr)
        ob.keyframe_insert('["night"]', frame=fr)
        return key

    def place(self, fr, q, sid, ref_pos):
        """the flat card stands at its point, turned once per shot (card_yaw); hands and grips follow"""
        at = Vector(q["at"]) + Vector((0.0, 0.0, float(q.get("bob", 0.0))))   # bob: the small head nod of a reaction
        yaw = self.card_yaw(q, at, sid, ref_pos)
        self.track[fr] = (sid, "side" if (q.get("o") or {}).get("side") else "front", (at.x, at.y), yaw)
        self.root.location = at
        self.root.rotation_euler = (0.0, 0.0, yaw)   # the card's front (-Y); held for the whole shot (card_yaw)
        self.root.keyframe_insert("location", frame=fr)
        self.root.keyframe_insert("rotation_euler", frame=fr)
        hands = (q.get("o") or {}).get("hands") or []
        rot = Quaternion((0.0, 0.0, 1.0), yaw)
        for i, h in enumerate(hands):
            if not h:
                continue
            e = self.hands.get(i)
            if e is None:
                e = self.hands[i] = bpy.data.objects.new(f"HAND-{self.cid}-{i}", None)
                e.empty_display_size = 0.05
                self.coll.objects.link(e)
            e.location = at + rot @ Vector((h[0], 0.0, h[1]))     # kit.hand_world on the turning card
            e.keyframe_insert("location", frame=fr)
        g = q.get("grip")
        if g and not any(x[1] == g["hand"] and x[2] == g["prop"] for x in self.grips):
            self.grips.append((fr, int(g["hand"]), g["prop"]))

    def hand_point(self, i):
        """world position of hand i now: the drawn hand on the card (its HAND- empty)"""
        return self.hands[i].matrix_world.translation.copy()

    def finish(self):
        for key, ob in self.cards.items():
            for fr, k in sorted(self.shown.items()):
                ob.hide_render = ob.hide_viewport = k != key
                ob.keyframe_insert("hide_render", frame=fr)
                ob.keyframe_insert("hide_viewport", frame=fr)


HEAD_NEAR_M = 0.9    # a 2D head card nearer than this to the lens is not shown (2026-11-29 gold render, q03 top view)
HEAD_EDGE_M, HEAD_EDGE_DEG = 1.4, 24.0   # nor one nearer than 1.4 m whose centre is over 24 deg off the lens axis


class ChefCast(Cast):
    """RIG_CAST character (2026-11-29 spec T09): the 3D body of blender/rig_chef.py and this Cast's head card, whose
    CAST- empty rides the Head bone. The body faces the camera of the shot's middle frame within +-YAW_MAX of its MARK
    (or a pose "yaw" / "face_to"); the chest turns by "chest" / "chest_to"; the head turns the rest of the way to the
    camera (within +-YAW_MAX of the chest), so the face card meets the lens while the body works the stove."""
    def __init__(self, cid, who, v, coll):
        super().__init__(cid, who, v, coll)
        import rig_chef
        self.rc = rig_chef
        self.body = rig_chef.ChefRig(cid, who, v, coll)
        self.hands = self.body.hand_targets()
        self.held = {}                      # (hand, empty name) -> Copy Location constraint
        self.hold_frames = {}               # frame -> [(hand, empty name)]
        arm, view = self.body.arm, bpy.context.view_layer
        arm.data.pose_position = "REST"
        view.update()
        self.root.parent, self.root.parent_type, self.root.parent_bone = arm, "BONE", "Head"
        view.update()
        self.root.matrix_world = Matrix.Translation((0.0, -(self.body.trunk_top_depth + 0.02), 0.0))   # in front of the trunk
        arm.data.pose_position = "POSE"
        if getattr(self.body, "billboard", False):
            self.body.set_camera(bpy.context.scene.camera)      # the 2D head turns about Z to the render camera (V02b)
        self.bobs = {}                      # timeline frame -> head bob (m): the hat puff lags it (hat_bounce)

    def hand_point(self, i):
        return self.body.hand_point(i)

    def card(self, key, f, o):
        """(spec v2.1 V02b) the roundrick cook's head is a 2D card on a Z-billboard pivot: one card per drawn head (layer
        "head": expression, view_yaw step, hat bounce), shown / hidden per frame exactly like the flat cards (finish).
        (spec v2 V02, replaced: a face decal on a 3D head ball.)"""
        if getattr(self.body, "billboard", False):
            if key in self.cards:
                return self.cards[key]
            path = card_png(self.who, self.v, f, **o)
            ob = self.body.make_head_card(f"{self.cid}-head-{len(self.cards):03d}", path)
            self.tops[key] = self.body.top()
            self.cards[key] = ob
            return ob
        if not getattr(self.body, "decal", False):
            return super().card(key, f, o)
        if key in self.cards:
            return self.cards[key]
        path = card_png(self.who, self.v, f, **o)
        ob = self.body.make_decal(f"{self.cid}-face-{len(self.cards):03d}", path)
        self.tops[key] = self.body.crown
        self.cards[key] = ob
        return ob

    def top(self, fr):
        return self.body.top() if (getattr(self.body, "decal", False) or getattr(self.body, "billboard", False)) else super().top(fr)

    def show(self, fr, f, q, cam_pos, sid=None, ref_pos=None, light=(0.0, 0.0)):
        if q is None:
            self.shown[fr] = None
            self.body.pose(fr, None, 0.0, visible=False)
            return
        ref = Vector(ref_pos if ref_pos is not None else cam_pos)
        at = Vector(q["at"])
        body = self.card_yaw(q, at, sid, ref)                  # held per shot like a card, or the pose's own turn
        if q.get("chest_to") is not None:
            d = Vector(q["chest_to"]) - at
            chest = math.degrees(math.atan2(math.sin(math.atan2(d.x, -d.y) - body), math.cos(math.atan2(d.x, -d.y) - body)))
        else:
            chest = float(q.get("chest", 0.0))
        chest = max(-self.rc.CHEST_MAX, min(self.rc.CHEST_MAX, chest))
        d = ref - at
        to_cam = math.atan2(d.x, -d.y) - body - math.radians(chest)
        head = max(-camkit.YAW_MAX, min(camkit.YAW_MAX, math.degrees(math.atan2(math.sin(to_cam), math.cos(to_cam)))))
        if q.get("look_cam") is False:      # the head stays with the chest (orbit shots: the face turns away on its own)
            head = 0.0
        if q.get("head") is not None:
            head = float(q["head"])
        reach = list(q.get("reach") or [None, None]) + [None, None]
        hold = q.get("hold") or {}
        hold = {int(k): v for k, v in (hold.items() if isinstance(hold, dict) else enumerate(hold)) if v}
        # chest_pitch: lean over the stove (deg, -10..28), chest_roll, head_pitch, breath (-1..1): spec v2 V02 / V06
        self.body.pose(fr, at, body, chest, head, float(q.get("bob", 0.0)), [Vector(reach[i]) if reach[i] is not None else None for i in (0, 1)],
                       chest_pitch=float(q.get("chest_pitch", 0.0)), chest_roll=float(q.get("chest_roll", 0.0)),
                       head_pitch=float(q.get("head_pitch", 0.0)), breath=float(q.get("breath", math.sin(2 * math.pi * f / 96.0))))
        self.first_fr = getattr(self, "first_fr", fr)
        for hi, name in hold.items():
            if (hi, name) not in self.held and bpy.data.objects.get(name) is not None:
                con = self.held[(hi, name)] = self.rc.attach_hand_to_prop(self.body, hi, bpy.data.objects[name], 0.0)
                # a hold that starts later in the segment must be OFF on every earlier frame: without these keys its first
                # key (influence 1) would extrapolate back to frame 1 and steal the hand from the earlier tool (2026-11-29)
                for k in sorted({self.first_fr, fr - 1}):
                    if k < fr:
                        con.keyframe_insert("influence", frame=k)
        for (hi, name), con in self.held.items():
            con.influence = 1.0 if hold.get(hi) == name else 0.0
            con.keyframe_insert("influence", frame=fr)
        if hold:
            self.hold_frames[fr] = sorted(hold.items())
        to_head = (at + Vector((0.0, 0.0, self.head))) - Vector(cam_pos)
        near = to_head.length < HEAD_NEAR_M
        cq = getattr(self, "cam_q", None)
        if cq is not None and to_head.length < HEAD_EDGE_M:
            # close AND far off the lens axis: the frame edge cuts a big disc in a corner (2026-11-29 gold render, f226)
            near = near or math.degrees(to_head.angle(cq @ Vector((0.0, 0.0, -1.0)), 0.0)) > HEAD_EDGE_DEG
        if q.get("show_head") is False or (near and getattr(self.body, "billboard", False)):
            # a high shot of the hands at work: the body acts, no face card. (spec v2.1) A 2D head card closer than
            # HEAD_NEAR_M to the lens is hidden too: at arm's length a flat card fills a corner as a cut-out (camkit.MIN_DIST)
            self.shown[fr] = None
        else:
            o = dict(q.get("o") or {})
            o["layer"] = "face" if getattr(self.body, "decal", False) else "head"
            o.pop("hands", None)
            o.pop("hold", None)
            sprite = "front"
            if getattr(self.body, "billboard", False):
                # view_yaw (spec v2.1 V02b): where THIS frame's camera is, seen from the head (deg, 0 = in front, + = toward
                # the character's right = world -X of a body facing -Y); the card is drawn for it (5-degree steps)
                hd = body + math.radians(chest) + math.radians(head)
                dc = Vector(cam_pos) - at
                rel = math.atan2(dc.x, -dc.y) - hd
                o["view_yaw"] = -math.degrees(math.atan2(math.sin(rel), math.cos(rel)))
                # hat_bounce: the toque puff trails the head bob by 2 frames (design units, + = down)
                self.bobs[f] = float(q.get("bob", 0.0))
                o["hat_bounce"] = (self.bobs.get(f - 2, self.bobs[f]) - self.bobs[f]) / 0.00216
                sprite = "billboard360"      # audit(): a billboard never shows its edge (no EDGE)
            self.pick_card(fr, f, {**q, "o": o}, light)
            self.track[fr] = (sid, sprite, (at.x, at.y), body + math.radians(chest) + math.radians(head))
        g = q.get("grip")
        if g and not any(x[1] == g["hand"] and x[2] == g["prop"] for x in self.grips):
            self.grips.append((fr, int(g["hand"]), g["prop"]))

    def finish(self):
        super().finish()
        frames = [fr for fr in self.shown]
        if frames and hasattr(self.rc, "bake_cloth_followthrough"):
            # the neckerchief tails, the hat puff and the apron hem follow the body 2-3 frames late (spec v2 V02)
            dev = self.rc.bake_cloth_followthrough(self.body, min(frames), max(frames))
            log(f"{self.cid}: vải đung đưa trễ nhịp: " + ", ".join(f"{k} tối đa {max(v):.1f}°" for k, v in dev.items() if v))


def key_light(sc):
    """the set's key light: a light with custom prop key_light=1, else the strongest sun, else the strongest light"""
    lights = [ob for ob in sc.objects if ob.type == "LIGHT" and not ob.hide_render]
    tagged = [ob for ob in lights if ob.get("key_light")]
    if tagged:
        return tagged[0]
    suns = [ob for ob in lights if ob.data.type == "SUN"]
    pool = suns or lights
    return max(pool, key=lambda ob: ob.data.energy) if pool else None


def key_side(light_ob, cam_rot, head):
    """-1..1: the key light seen from the camera, -1 = it comes from the left of the frame, +1 = from the right
    (horizontal parts only, so a high sun still says which side it is on); 0 = no light, or straight from the front"""
    if light_ob is None:
        return 0.0
    mw = light_ob.matrix_world
    to_light = (mw.to_quaternion() @ Vector((0.0, 0.0, 1.0))) if light_ob.data.type == "SUN" else (mw.translation - Vector(head))
    right = cam_rot @ Vector((1.0, 0.0, 0.0))
    a, b = Vector((to_light.x, to_light.y, 0.0)), Vector((right.x, right.y, 0.0))
    if a.length < 1e-6 or b.length < 1e-6:
        return 0.0
    return max(-1.0, min(1.0, a.normalized().dot(b.normalized())))


def card_top(path):
    """height above the feet of the highest opaque pixel of a card PNG (card frame CARD_Z0..CARD_Z1)"""
    import numpy as np
    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    rows = np.where(px.reshape(h, w, 4)[:, :, 3].max(axis=1) > 0.5)[0]       # row 0 is the bottom in Blender
    return CARD_Z0 + (rows.max() + 1) / h * (CARD_Z1 - CARD_Z0) if len(rows) else CARD_Z1


def framing(sc, cam, people, frames, out, focus_of=lambda fr: None):
    """the subject must stay inside the frame (three.js stage.ts frame() did this by construction; hand-placed Blender
    cameras do not, #24). Subjects: objects named SUBJ-* (or custom prop subject=1), else the small object under the
    frame centre at the focus distance; plus each visible character's head. Writes frame_check.json, returns issues."""
    issues, dg = [], None
    def box_out(ob):
        # how much of the projected bounding box lies outside the frame, as a share of its size (0 = all inside)
        pts = [world_to_camera_view(sc, cam, ob.matrix_world @ Vector(c)) for c in ob.bound_box]
        pts = [p for p in pts if p.z > 0]
        if len(pts) < 8:
            return 1.0
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        w, h = max(1e-6, x1 - x0), max(1e-6, y1 - y0)
        return max((max(0, -x0) + max(0, x1 - 1)) / w, (max(0, -y0) + max(0, y1 - 1)) / h)
    tagged = [ob for ob in sc.objects if ob.type == "MESH" and (ob.name.startswith("SUBJ-") or ob.get("subject"))]
    for fr in frames:
        sc.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        subs = [ob for ob in tagged if not ob.hide_render and min(ob.matrix_world.to_scale()) > 1e-3]
        fo = focus_of(fr)
        if fo is not None and fo not in subs:
            subs.append(fo)
        if not subs:
            mw = cam.matrix_world
            hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, mw.translation, (mw.to_quaternion() @ Vector((0, 0, -1))).normalized())
            if hit and ob and ob.type == "MESH" and max(ob.dimensions) < 1.5 and not (ob.parent and ob.parent.name.startswith(("CAST-", "RIG-"))):
                subs = [ob]
        for ob in subs:
            o = box_out(ob)
            if o > 0.15:
                issues.append({"fr": fr, "what": "món/vật chính bị cắt", "name": ob.name, "out": round(o, 2)})
        for c in people.values():
            key = c.shown.get(fr)
            if key is None:
                continue
            base = c.root.matrix_world.translation
            _feet, head_h, top_h = c.check_points(fr)
            face = world_to_camera_view(sc, cam, base + Vector((0, 0, head_h)))    # head centre for this build
            crown = world_to_camera_view(sc, cam, base + Vector((0, 0, top_h)))     # top of the drawing (hat included)
            on = face.z > 0 and 0.0 <= face.x <= 1.0 and 0.0 <= face.y <= 1.0
            if on and crown.y > 1.0:
                issues.append({"fr": fr, "what": "đầu nhân vật bị cắt ở mép trên", "name": c.cid, "out": round(crown.y - 1.0, 2)})
            elif face.z > 0 and 0.0 <= face.y <= 1.0 and (-0.06 < face.x < 0.0 or 1.0 < face.x < 1.06):
                issues.append({"fr": fr, "what": "mặt nhân vật lọt ở mép khung", "name": c.cid, "out": round(min(abs(face.x), abs(face.x - 1)), 2)})
    json.dump(issues, open(os.path.join(out, "frame_check.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return issues


WALL_GAP = 0.15     # fit_shots stops a backing camera this far in front of a wall


def fit_shots(sc, rc, people, frame_shot, focus_of=lambda fr: None, no_fit=(), glide_info=None):
    """three.js frame() guaranteed the subject fits; hand-placed Blender cameras do not. Per shot, dolly the camera
    back along its own view axis by the smallest factor (up to camkit.FIT_MAX) that keeps every SUBJ- object and every
    visible character's head inside the safe frame on sampled frames; the cards are turned to the new camera.
    (spec v2 V04) A shot in `no_fit` (noFit: true, or its CAM's custom prop nofit) is never dollied: a macro framed
    tight on purpose keeps its size. glide_info = {frame: (previous shot id, w)}: the frames of a glide from the previous
    shot take the factor interpolated from that shot's to this shot's by the glide's own curve w, so nothing jumps at
    the joins of a glide chain; they are not sampled for this shot's fit (the camera is still on its way).
    Returns {shot id: factor (1.0 = untouched) or None (could not fit)}."""
    glide_info = glide_info or {}
    view = bpy.context.view_layer
    tagged = [ob for ob in sc.objects if ob.type == "MESH" and (ob.name.startswith("SUBJ-") or ob.get("subject"))]
    by_shot = {}
    for fr, sid in sorted(frame_shot.items()):
        by_shot.setdefault(sid, []).append(fr)
    def state(fr):
        sc.frame_set(fr)
        q = rc.rotation_quaternion.copy()
        return rc.location.copy(), q @ Vector((0.0, 0.0, -1.0)), (rc.data.dof.focus_distance if rc.data.dof.focus_distance > 0.05 else 3.0)
    def back_off(loc, fwd, want):
        """how far the camera may really back off along -fwd: never through a wall or a set piece (2026-11-29 gold
        render: a 1.56x fit pushed the q03 -> q04 orbit through the kitchen wall); stops WALL_GAP in front of it"""
        if want <= 0:
            return 0.0
        o, left = loc.copy(), want + WALL_GAP
        for _ in range(6):                    # see-through things (steam, the sun shaft, glass) do not stop the camera
            hit, hloc, _n, _i, hob, _m = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), o, -fwd, distance=left)
            if not hit:
                return want
            if not any(k in hob.name.lower() for k in ("steam", "haze", "glow", "glass", "smoke")):
                return min(want, max(0.0, (hloc - loc).length - WALL_GAP))
            step = (hloc - o).length + 1e-3
            o, left = o - fwd * step, left - step
            if left <= 0:
                return want
        return want

    def ok_at(fr, f):
        loc, fwd, dist = state(fr)
        rc.location = loc - fwd * back_off(loc, fwd, dist * (f - 1.0))
        view.update()
        subs = [ob for ob in tagged if not ob.hide_render and min(ob.matrix_world.to_scale()) > 1e-3]
        fo = focus_of(fr)
        if fo is not None and fo not in subs:
            subs.append(fo)
        ppl = [(c.root.matrix_world.translation.copy(), c.cid, c.head, c.top(fr)) for c in people.values() if c.shown.get(fr) is not None]
        return camkit.subjects_ok(sc, rc, subs, ppl)
    out = {}
    for sid, frs in by_shot.items():
        if sid in no_fit:
            out[sid] = 1.0
            continue
        own = [fr for fr in frs if fr not in glide_info] or frs
        sample = sorted(set(own[::4] + [own[-1]]))
        steps = [1.0 + 0.08 * i for i in range(int((camkit.FIT_MAX - 1.0) / 0.08) + 1)]
        f = next((x for x in steps if all(ok_at(fr, x) for fr in sample)), None)
        out[sid] = f
    for sid, frs in by_shot.items():
        f = out.get(sid) or 1.0
        glides = [fr for fr in frs if fr in glide_info]
        if f <= 1.0 and not any((out.get(glide_info[fr][0]) or 1.0) > 1.0 for fr in glides):
            continue
        for fr in frs:
            ff = f
            if fr in glide_info:
                prev, w = glide_info[fr]
                ff = (out.get(prev) or 1.0) + (f - (out.get(prev) or 1.0)) * w
            if ff <= 1.0:
                continue
            loc, fwd, dist = state(fr)
            back = back_off(loc, fwd, dist * (ff - 1.0))
            rc.location = loc - fwd * back
            rc.keyframe_insert("location", frame=fr)
            rc.data.dof.focus_distance = dist + back
            rc.data.keyframe_insert("dof.focus_distance", frame=fr)
            view.update()
            # the cards keep their per-shot angle (Cast.card_yaw): the camera only backs off along its own view axis,
            # and audit() EDGE reports it if that ever turns a card's edge to the lens
    return out


def apply_grips(sc, people, frame_shot, contact_fr):
    """the hand really holds the tool: a Child Of constraint ties each gripped prop to its HAND- empty. Influence goes
    0 -> 1 on the contact frame of the shot where the grip starts (or on the first frame the grip is asked for, when the
    shot has no contact or its contact came earlier). The inverse matrix is the hand at that frame, so the prop does not
    jump: it stays where the set put it and from then on moves with the hand. Returns [(cid, hand, prop, frame)]."""
    done = []
    for c in people.values():
        for fr0, hand, prop in c.grips:
            ob, tgt = bpy.data.objects.get(prop), c.hands.get(hand)
            if ob is None or tgt is None:
                why = f'bối cảnh không có vật "{prop}"' if ob is None else "tư thế chưa khai báo vị trí tay (o.hands)"
                log(f"CHÚ Ý cầm nắm: {c.cid} tay {hand}: {why}")
                continue
            cf = contact_fr.get(frame_shot.get(fr0))
            fr = cf if cf is not None and cf >= fr0 else fr0
            sc.frame_set(fr)
            con = ob.constraints.new("CHILD_OF")
            con.name = f"grip-{c.cid}-{hand}"
            con.target = tgt
            con.inverse_matrix = tgt.matrix_world.inverted()
            con.influence = 0.0
            con.keyframe_insert("influence", frame=fr - 1)
            con.influence = 1.0
            con.keyframe_insert("influence", frame=fr)
            c.grip_at = getattr(c, "grip_at", {})
            c.grip_at[(hand, prop)] = fr
            done.append((c.cid, hand, prop, fr))
    return done


def _box2d(sc, cam, ob):
    """projected box of an object in the frame: [x0, y0, x1, y1], fractions, y from the TOP (image rows). From the mesh's
    own vertices when it has at most 20 000 (2026-11-29: the 8 corners of a round pan's 3D box project well outside the
    pan, so the contact-shadow ring of check C5 sampled the stove body instead of the edge of the pan); else the box corners"""
    corners = [world_to_camera_view(sc, cam, ob.matrix_world @ Vector(c)) for c in ob.bound_box]
    if len([q for q in corners if q.z > 0]) < 8:
        return None
    pts = corners
    if ob.type == "MESH" and 0 < len(ob.data.vertices) <= 20000:
        mw = ob.matrix_world
        vs = [world_to_camera_view(sc, cam, mw @ v.co) for v in ob.data.vertices]
        if all(q.z > 0 for q in vs):
            pts = vs
    return [round(min(q.x for q in pts), 4), round(1 - max(q.y for q in pts), 4), round(max(q.x for q in pts), 4), round(1 - min(q.y for q in pts), 4)]


def _container(sc, fo):
    """the vessel the focus sits in or on (pan, bowl, plate): the widest set mesh round it, smaller than 1 m across,
    whose height range holds the food (2026-11-29: "under it" picked the clay stove under the pan for the batter, so the
    contact-shadow check C5 looked round the stove instead of round the pan the batter is in)"""
    c = sum((fo.matrix_world @ Vector(k) for k in fo.bound_box), Vector()) / 8
    zt = max((fo.matrix_world @ Vector(k)).z for k in fo.bound_box)
    best, area = None, 0.0
    for ob in sc.objects:
        if ob.type != "MESH" or ob is fo or ob.name.startswith(("SUBJ-", "FOOD-", "R3-")) or ob.hide_render:
            continue
        pts = [ob.matrix_world @ Vector(k) for k in ob.bound_box]
        x0, x1 = min(q.x for q in pts), max(q.x for q in pts)
        y0, y1 = min(q.y for q in pts), max(q.y for q in pts)
        z0, z1 = min(q.z for q in pts), max(q.z for q in pts)
        a = (x1 - x0) * (y1 - y0)
        # a vessel holds the food: the food's centre lies within its height and its walls rise to the food's top
        if x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z + 0.01 and z1 >= zt - 0.002 and a < 1.0 and a > area:
            best, area = ob, a
    return best


def write_track(sc, cam, people, frame_shot, shots_by_id, out):
    """per render frame: the camera, the shot's focus and the vessel it sits in (projected boxes); per grip: how far the
    hand is from the tool when the grip starts and at most afterwards. scripts/qa/req_check.py measures the
    requirements of the 2026-11-28 plan from this file and the rendered frames."""
    frames, conts = {}, {}
    dg = None
    for fr in sorted(frame_shot):
        sc.frame_set(fr)
        sid = frame_shot[fr]
        sh = shots_by_id[sid]
        mw = cam.matrix_world
        q = mw.to_quaternion()
        row = {"shot": sid, "cam": [round(x, 5) for x in (*mw.translation, q.w, q.x, q.y, q.z)], "focus": None, "cont": None}
        fo = bpy.data.objects.get(sh.get("focus") or "")
        if fo is not None and fo.type == "MESH" and not fo.hide_render and min(fo.matrix_world.to_scale()) > 1e-3:
            row["focus"] = _box2d(sc, cam, fo)
            if sid not in conts:
                conts[sid] = _container(sc, fo)
            if conts[sid] is not None:
                row["cont"] = _box2d(sc, cam, conts[sid])
                row["contName"] = conts[sid].name
        frames[fr] = row
    grips = []
    for c in people.values():
        for fr0, hand, prop in c.grips:
            ob = bpy.data.objects.get(prop)
            if ob is None or hand not in c.hands:
                continue
            start = getattr(c, "grip_at", {}).get((hand, prop), fr0)     # the frame apply_grips switched the grip on
            dists, where, spx = [], None, []
            for fr in range(start, min(start + 31, max(frame_shot) + 1)):
                if frame_shot.get(fr) != frame_shot.get(start):
                    break
                sc.frame_set(fr)
                dg = bpy.context.evaluated_depsgraph_get()
                hp = c.hand_point(hand)
                ev = ob.evaluated_get(dg)
                ok, loc, _n, _i = ev.closest_point_on_mesh(ev.matrix_world.inverted() @ hp)
                if ok:
                    dists.append((ev.matrix_world @ loc - hp).length)
                    tp = ev.matrix_world @ loc
                    a2, b2 = world_to_camera_view(sc, cam, hp), world_to_camera_view(sc, cam, tp)
                    spx.append(math.hypot((a2.x - b2.x) * sc.render.resolution_x, (a2.y - b2.y) * sc.render.resolution_y) * sc.render.resolution_percentage / 100)
                    if len(dists) == 1:
                        where = {"hand": [round(x, 3) for x in hp], "target": [round(x, 3) for x in c.hands[hand].matrix_world.translation],
                                 "toolPoint": [round(x, 3) for x in tp]}
            where = locals().get("where")
            grips.append({"at": where, "cid": c.cid, "hand": hand, "prop": prop, "frame": start, "distAtGrip": round(dists[0], 4) if dists else None,
                          "distMaxAfter": round(max(dists), 4) if dists else None, "screenPxMax": round(max(spx), 1) if spx else None, "frames": len(dists), "rig": type(c).__name__})
    holds = []
    for c in people.values():
        hf = getattr(c, "hold_frames", {})
        per = {}
        for fr in sorted(hf):
            sc.frame_set(fr)
            for hi, name in hf[fr]:
                ob = bpy.data.objects.get(name)
                if ob is not None:
                    per.setdefault((hi, name), []).append((ob.matrix_world.translation - c.hand_point(hi)).length)
        for (hi, name), ds in per.items():
            holds.append({"cid": c.cid, "hand": hi, "grip": name, "frames": len(ds), "maxDist": round(max(ds), 5), "over5mm": sum(1 for d in ds if d > 0.005)})
    json.dump({"frames": frames, "grips": grips, "holds": holds}, open(os.path.join(out, "track.json"), "w", encoding="utf-8"), indent=0)
    for h in holds:
        log(f"tay bám dụng cụ: {h['cid']} tay {h['hand']} trên {h['grip']}: cách tối đa {h['maxDist'] * 1000:.1f} mm, {h['over5mm']}/{h['frames']} khung quá 5 mm")
    return grips


AUDIT_CODES = ("PITCH", "OCCLUDED", "MIN_DIST", "DISTORT", "CAM_JUMP", "EDGE", "SLIDE", "SPRITE_SWITCH")


def audit(sc, rc, people, frame_shot, frame_cam, out, fps=30, glide_frames=()):
    """camcheck for Blender (src/core/direct.ts RULES): elevation over a visible character's head (warn past 12
    degrees, 18 for drama set-ups, error past 20), a big card near the frame edge under a wide lens (DISTORT), a
    camera that jumps between two frames of the same shot (CAM_JUMP), and the three flat-card rules (2026-11-29 spec
    T05): EDGE (card turned more than 12 degrees from the lens), SLIDE (a front drawing moving over 0.15 m/s),
    SPRITE_SWITCH (front <-> side inside one shot). Writes camera_audit.json = {checks: {code: counts}, issues: [...]}."""
    rows, prev, prev_ang = [], None, None
    for fr in sorted(frame_shot):
        sc.frame_set(fr)
        pos, fwd = rc.matrix_world.translation.copy(), (rc.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0)))
        # CAM_JUMP: within one shot, and across the join of a glide (spec v2 V04): on glide frames the camera may turn up
        # to GLIDE_JUMP_DEG per frame and change that turn by up to GLIDE_ACCEL_DEG per frame (a smooth rush, not a jump)
        if prev and (prev[0] == frame_shot[fr] or fr in glide_frames):
            ang = math.degrees(prev[1].angle(fwd, 0.0))
            if fr in glide_frames:
                acc = abs(ang - prev_ang) if prev_ang is not None else 0.0
                if ang > camkit.GLIDE_JUMP_DEG or acc > camkit.GLIDE_ACCEL_DEG:
                    rows.append({"fr": fr, "level": "warn", "code": "CAM_JUMP", "who": frame_shot[fr], "value": round(max(ang, acc), 1)})
            elif ang > camkit.JUMP_DEG:
                rows.append({"fr": fr, "level": "warn", "code": "CAM_JUMP", "who": frame_shot[fr], "value": round(ang, 1)})
            prev_ang = ang
        else:
            prev_ang = None
        prev = (frame_shot[fr], fwd)
        chars, drama = frame_cam.get(fr, (True, False))
        if not chars:
            continue
        limit = camkit.PITCH_DRAMA if drama else camkit.PITCH_WARN
        for c in people.values():
            if c.shown.get(fr) is None:
                continue
            base = c.root.matrix_world.translation
            face = world_to_camera_view(sc, rc, base + Vector((0.0, 0.0, c.head)))
            if face.z <= 0 or not (0.0 <= face.x <= 1.0 and 0.0 <= face.y <= 1.0):
                continue
            p = camkit.pitch_deg(pos, base, c.head)
            if abs(p) > camkit.PITCH_ERR:
                rows.append({"fr": fr, "level": "error", "code": "PITCH", "who": c.cid, "value": round(p, 1)})
            elif abs(p) > limit:
                rows.append({"fr": fr, "level": "warn", "code": "PITCH", "who": c.cid, "value": round(p, 1)})
            # OCCLUDED: something stands between the lens and the face (three.js camcheck OCCLUDED)
            head_w = base + Vector((0.0, 0.0, c.head))
            ray = head_w - pos
            hit, _loc, _n, _i, hob, _m = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), pos, ray.normalized(), distance=max(0.0, ray.length - 0.15))
            see_through = hob is not None and any(k in hob.name.lower() for k in ("steam", "smoke", "haze", "glow"))   # vapour does not hide a face
            if hit and hob is not None and not see_through and not (hob.parent and hob.parent.name.startswith(("CAST-", "RIG-"))):   # people in front of people are fine
                rows.append({"fr": fr, "level": "warn", "code": "OCCLUDED", "who": c.cid, "value": hob.name})
            # MIN_DIST: a flat card closer than 0.6 m to the lens reads as a cardboard cut-out
            if ray.length < camkit.MIN_DIST:
                rows.append({"fr": fr, "level": "warn", "code": "MIN_DIST", "who": c.cid, "value": round(ray.length, 2)})
            feet = world_to_camera_view(sc, rc, base)
            crown = world_to_camera_view(sc, rc, base + Vector((0.0, 0.0, c.top(fr))))
            if crown.y - feet.y > 0.5 and camkit.vfov(rc) > camkit.EDGE_FOV and (face.x < 0.12 or face.x > 0.88):
                rows.append({"fr": fr, "level": "warn", "code": "DISTORT", "who": c.cid, "value": round(face.x, 2)})
            # EDGE (direct.ts RULES.edgeDeg): the card's front (-Y of CAST-) more than EDGE_DEG away from the lens,
            # seen from above: the paper starts to show its edge
            tr = c.track.get(fr)
            if tr is not None and tr[1] != "billboard360":     # a Z-billboard head always faces the lens (spec v2.1)
                yaw = tr[3]
                front = Vector((math.sin(yaw), -math.cos(yaw), 0.0))
                to_cam = Vector((pos.x - base.x, pos.y - base.y, 0.0))
                if to_cam.length > 1e-4:
                    edge = math.degrees(front.angle(to_cam.normalized(), 0.0))
                    if edge > camkit.EDGE_DEG:
                        rows.append({"fr": fr, "level": "error", "code": "EDGE", "who": c.cid, "value": round(edge, 1)})
                # SLIDE: a front drawing that moves over the floor faster than SLIDE_MS (its feet would skate)
            if tr is not None:
                prev_tr = c.track.get(fr - 1)
                if tr[1] in ("front", "billboard360") and prev_tr is not None and prev_tr[0] == tr[0]:
                    speed = math.hypot(tr[2][0] - prev_tr[2][0], tr[2][1] - prev_tr[2][1]) * fps
                    if speed > camkit.SLIDE_MS:
                        rows.append({"fr": fr, "level": "error", "code": "SLIDE", "who": c.cid, "value": round(speed, 2)})
    # SPRITE_SWITCH: one character changes between the front and the side drawing inside one shot
    for c in people.values():
        seen_sprite = {}
        for fr in sorted(c.track):
            sid, sprite = c.track[fr][0], c.track[fr][1]
            if c.shown.get(fr) is None:
                continue
            if sid in seen_sprite and seen_sprite[sid] != sprite:
                rows.append({"fr": fr, "level": "error", "code": "SPRITE_SWITCH", "who": c.cid, "value": f"{seen_sprite[sid]}->{sprite}"})
            seen_sprite.setdefault(sid, sprite)
    # one row per (code, who, shot) keeps the report readable
    seen, uniq = set(), []
    for r in rows:
        k = (r["code"], r["who"], frame_shot.get(r["fr"]))
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    # every check that ran, with its count, so a clean report still shows what was checked (spec T05)
    checks = {code: {"errors": sum(1 for r in uniq if r["code"] == code and r["level"] == "error"),
                     "warnings": sum(1 for r in uniq if r["code"] == code and r["level"] != "error")} for code in AUDIT_CODES}
    json.dump({"checks": checks, "issues": uniq}, open(os.path.join(out, "camera_audit.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return uniq


def force_colour(sc):
    """the colour pipeline of every render, whatever the set file or a look left behind (2026-11-29 spec T04): view
    transform Khronos PBR Neutral, no look, Eevee shadows on. Set right before rendering so nothing later can change it."""
    vs = sc.view_settings
    was = (vs.view_transform, vs.look)
    vs.view_transform = "Khronos PBR Neutral"
    try:
        vs.look = "None"
    except TypeError:
        pass
    try:
        sc.eevee.use_shadows = True          # Blender 4.x; 5.x has no such switch (shadows are always on)
    except Exception:
        pass
    if was != ("Khronos PBR Neutral", "None"):
        log(f"màu: {was[0]} / {was[1]} -> Khronos PBR Neutral / None")


def main():
    o = opts()
    tl = json.load(open(o["timeline"], encoding="utf-8"))
    seg = json.loads(o["segment"])
    out, quality = o["out"], o.get("quality", "draft")
    sc = bpy.context.scene
    scene_id = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
    cams = {ob.name[4:]: ob for ob in sc.objects if ob.type == "CAMERA" and ob.name.startswith("CAM-")}
    marks = {ob.name[5:]: ob.matrix_world.copy() for ob in sc.objects if ob.name.startswith("MARK-")}
    acts = {ob.name[4:]: ob.matrix_world.translation.copy() for ob in sc.objects if ob.name.startswith("ACT-")}
    if not cams:
        raise SystemExit(f"{scene_id}.blend has no CAM-<name> camera")
    mod = None
    mpath = o.get("setmod") or os.path.join(HERE, "sets", f"{scene_id}.py")
    if os.path.exists(mpath):
        spec = importlib.util.spec_from_file_location(f"set_{scene_id}", mpath)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    else:
        log(f"chưa có blender/sets/{scene_id}.py: dựng bố cục không có nhân vật")
    shots = [s for s in tl["shots"] if s["id"] in seg["shots"]]
    fps, a, b = tl["fps"], seg["a"], seg["b"]
    # a segment shorter than the clip Seedance makes (4 s minimum) is rendered to the full clip length: the last shot
    # holds (camera at its end, cyclic actions keep going), so the AI clip's first seconds keep the guide's timing
    b = max(b, a + round(float(seg.get("genSec", 0)) * fps))
    # dissolve handles (scripts/lib/film.mjs planSegments): `pre` extra frames before the segment (the first shot held
    # on its first frame) and `post` after it (the last shot carries on), so FoodAssembly can overlap two pictures for
    # the 12-frame dissolve without shifting either one. Render frame 1 = timeline frame `base`.
    total = int(tl.get("totalFrames", b))
    pre, post = int(seg.get("pre", 0)), int(seg.get("post", 0))
    a = max(0, a - pre)
    if post:
        b = max(b, min(total, seg["b"] + post))
    base = seg["a"] - pre
    if o.get("frames"):
        fa, fb = (int(x) for x in o["frames"].split("-"))
        a, b = max(a, fa), min(b, fb + 1)
    # the render camera follows the storyboard path between the set's CAM- objects
    rc = bpy.data.objects.new("RCAM", bpy.data.cameras.new("RCAM"))
    sc.collection.objects.link(rc)
    sc.camera = rc
    rc.rotation_mode = "QUATERNION"
    rc.data.sensor_fit = "VERTICAL"
    rc.data.dof.use_dof = True
    coll = bpy.data.collections.new("Cast")
    sc.collection.children.link(coll)
    people = {}
    if mod:
        rig_ids = set(getattr(mod, "RIG_CAST", []))
        for entry in getattr(mod, "CAST", []):
            cid, who, v = entry[:3]
            kind = o.get("rig") or ("chef" if cid in rig_ids else (entry[3] if len(entry) > 3 else "card"))
            people[cid] = {"chef": ChefCast}.get(kind, Cast)(cid, who, v, coll)
            people[cid].mark = marks.get(cid)
    frame_shot, frame_cam = {}, {}
    # contact frame of each shot as a render frame of this segment (Child Of grips switch on there)
    contact_fr = {s["id"]: s["contact"]["frame"] - base + 1 for s in shots if s.get("contact")}
    focus_names = {s["id"]: s["focus"] for s in shots if s.get("focus")}
    pending = []          # (render frame, timeline frame, shot id, poses, camera position): cards are placed after the loop
    glide_frames, glide_info, last_state = set(), {}, {}    # spec v2 V04: frames of a camera glide, their blend, each shot's last camera
    for f in range(a, b):
        # past the story: the last shot carries on; before it (dissolve pre-handle): the first shot on its first frame
        s = next((x for x in shots if x["a"] <= f < x["b"]), shots[0] if f < shots[0]["a"] else shots[-1])
        lf, dur = max(0, f - s["a"]), (s["b"] - s["a"]) / fps
        u = min(1.0, lf / max(1, s["b"] - s["a"] - 1))
        span = (s.get("params") or {}).get("span")
        p = span[0] + (span[1] - span[0]) * u if span else u
        fr = f - base + 1
        c_from, c_to, ease = cam_spec(s["camera"], cams)
        cp = cam_path(s["camera"], cams)
        A, B = cams.get(c_from), cams.get(c_to)
        if A is None or B is None:
            raise SystemExit(f"shot {s['id']}: camera {c_from}/{c_to} is not in {scene_id}.blend (have: {', '.join(sorted(cams))})")
        hold = s.get("hold")
        if hold:
            # "hold": ease in over settleFrames with no jolt, then a locked camera for the rest of the shot
            uc = min(1.0, lf / max(1, int(hold["settleFrames"])))
            k = EASE["smoother"](uc)
        elif cp["glide"]:
            # hold -> glide -> settle inside one shot (spec v2 V04 mode A): still before u0, the move between u0 and u1
            u0, u1 = float(cp["glide"][0]), float(cp["glide"][1])
            uw = min(1.0, max(0.0, (u - u0) / max(1e-6, u1 - u0)))
            k = EASE.get(ease if ease in ("glide", "whip") else "glide")(uw)
            if 0.0 < uw < 1.0:
                glide_frames.add(fr)
        else:
            k = EASE.get(ease, EASE["smooth"])(u)
        la, qa_, _ = A.matrix_world.decompose()
        lb, qb, _ = B.matrix_world.decompose()
        orbit_path = s.get("orbitPath")
        via = cp["via"].matrix_world.translation.copy() if cp["via"] is not None else None
        rc.location = path_point(la, lb, k, via, orbit_path if A is not B else None)
        aim = lambda cam, q, l: l + (q @ Vector((0.0, 0.0, -1.0))) * (cam.data.dof.focus_distance if cam.data.dof.focus_distance > 0.05 else 2.0)
        rc.rotation_quaternion = path_rot(qa_, qb, aim(A, qa_, la), aim(B, qb, lb), rc.location, k, (via is not None or orbit_path is not None) and A is not B)
        if people and A.get("chars", True):
            rc.rotation_quaternion = camkit.level(rc.rotation_quaternion)     # flat cards: never a rolled camera
        frame_shot[fr] = s["id"]
        frame_cam[fr] = (bool(A.get("chars", True)), bool(A.get("drama", False) or B.get("drama", False)))
        dpush = 0.0
        if A is B and not s.get("static") and not s.get("orbit"):
            # one camera and no CAM-<name>End: a slow push-in and sideways drift so the shot is never a frozen frame
            # (like three.js stage.ts drift; here 8 % toward the subject, 3 % sideways). The CAM's custom props push/side tune it.
            # A "hold" shot starts a little behind the set camera and settles exactly on it, then stands still.
            d = A.data.dof.focus_distance if A.data.dof.focus_distance > 0.05 else 3.0
            fwd, right = qa_ @ Vector((0.0, 0.0, -1.0)), qa_ @ Vector((1.0, 0.0, 0.0))
            push, side = drift_of(A, s, marks)
            if hold:
                dpush = d * push * HOLD_PUSH * (k - 1.0)
                rc.location = la + fwd * dpush
            else:
                sm = EASE["smooth"](u)
                dpush = d * push * sm
                rc.location = la + fwd * dpush + right * (d * side * (sm - 0.5))
        rc.data.lens = A.data.lens + (B.data.lens - A.data.lens) * k
        rc.data.sensor_height = A.data.sensor_height
        rc.data.dof.focus_distance = A.data.dof.focus_distance + (B.data.dof.focus_distance - A.data.dof.focus_distance) * k
        rc.data.dof.aperture_fstop = A.data.dof.aperture_fstop + (B.data.dof.aperture_fstop - A.data.dof.aperture_fstop) * k
        if dpush:
            rc.data.dof.focus_distance = max(0.05, rc.data.dof.focus_distance - dpush)   # keep the subject sharp
        orb = s.get("orbit")
        if orb and s.get("focus") and bpy.data.objects.get(s["focus"]) is not None:
            # "orbit": circle the focus object around the vertical axis, orbit deg over the shot, looking at it
            fo = bpy.data.objects[s["focus"]]
            piv = sum((fo.matrix_world @ Vector(c) for c in fo.bound_box), Vector()) / 8
            ang = math.radians(float(orb["deg"])) * (EASE["smooth"](u) - 0.5)
            rel = Quaternion((0.0, 0.0, 1.0), ang) @ (la - piv)
            rc.location = piv + rel
            rc.rotation_quaternion = (piv - rc.location).to_track_quat("-Z", "Y")
            rc.data.dof.focus_distance = rel.length
        # a glide from the previous shot (spec v2 V04 mode B, v2.1 chains): the first glideSec of this shot flies from where
        # the previous shot really ended (position, turn, lens, focus, f-stop) to this shot's own camera, which carries on
        # with its own move; straight, via a CAM or round an orbit centre; "whip" for glides of WHIP_SEC or less
        prev_sid = shots[shots.index(s) - 1]["id"] if shots.index(s) > 0 else None
        if s.get("transition") == "glide" and prev_sid in last_state and f >= s["a"]:
            gsec = min(GLIDE_MAX, max(GLIDE_MIN, float(s.get("glideSec") or GLIDE_SEC)))
            n = max(2, round(gsec * fps))
            if lf < n:
                E = last_state[prev_sid]
                w = EASE["whip" if gsec <= WHIP_SEC else "glide"]((lf + 1) / n)
                tgt = (rc.location.copy(), rc.rotation_quaternion.copy(), rc.data.lens, rc.data.dof.focus_distance, rc.data.dof.aperture_fstop)
                pos = path_point(E[0], tgt[0], w, via, orbit_path)
                aim_e = E[0] + (E[1] @ Vector((0.0, 0.0, -1.0))) * E[3]
                aim_t = tgt[0] + (tgt[1] @ Vector((0.0, 0.0, -1.0))) * tgt[3]
                rc.location = pos
                rc.rotation_quaternion = path_rot(E[1], tgt[1], aim_e, aim_t, pos, w, True)
                if people and A.get("chars", True):
                    rc.rotation_quaternion = camkit.level(rc.rotation_quaternion)
                rc.data.lens = E[2] + (tgt[2] - E[2]) * w
                rc.data.dof.focus_distance = E[3] + (tgt[3] - E[3]) * w
                rc.data.dof.aperture_fstop = E[4] + (tgt[4] - E[4]) * w
                glide_frames.add(fr)
                glide_info[fr] = (prev_sid, w)
        last_state[s["id"]] = (rc.location.copy(), rc.rotation_quaternion.copy(), rc.data.lens, rc.data.dof.focus_distance, rc.data.dof.aperture_fstop)
        for key in ("location", "rotation_quaternion"):
            rc.keyframe_insert(key, frame=fr)
        for key in ("lens", "dof.focus_distance", "dof.aperture_fstop"):
            rc.data.keyframe_insert(key, frame=fr)
        if not mod:
            continue
        acts_t = [{"name": e["name"], "t": e["sec"] - s["startSec"]} for e in tl["events"] if e["type"] == "action" and e["shot"] == s["id"]]
        ct = s.get("contact")
        ctx = {"f": f, "fr": fr, "lf": lf, "t": lf / fps, "u": u, "p": p, "dur": dur, "fps": fps, "params": s.get("params") or {}, "actions": acts_t,
               "chars": bool(A.get("chars", True)), "focus": s.get("focus"), "hold": hold,
               "contact": {"t": ct["local"] / fps, "after": (lf - ct["local"]) / fps, "frame": ct["frame"] - base + 1, "reaction": ct["reaction"]} if ct else None}
        if hasattr(mod, "frame"):        # every frame, with or without characters: the set keys its own variants (items, backdrops, place)
            mod.frame(ctx, s, fr)
        if not people:
            continue
        cam_pos = tuple(rc.location)
        poses = mod.pose(ctx, s, marks, acts, cam_pos) if ctx["chars"] and hasattr(mod, "pose") else {}
        pending.append((fr, f, s["id"], poses, cam_pos, rc.rotation_quaternion.copy(), s.get("light") == "night"))
    # every card holds one angle per shot, toward the camera of the shot's middle frame (Cast.card_yaw, T05)
    cams_of = {}
    for _fr, _f, sid, _p, cp, _q, _n in pending:
        cams_of.setdefault(sid, []).append(cp)
    ref_of = {sid: v[len(v) // 2] for sid, v in cams_of.items()}
    key = key_light(sc)
    log(f"đèn key cho bóng lưỡi liềm trên thẻ: {key.name if key else 'không có'}")
    chefs = [c for c in people.values() if isinstance(c, ChefCast)]
    if chefs:
        # the 3D cook's 2-step toon is lit where it gets >= half the key light: its lit side follows the key (spec v2 V01)
        mk = chefs[0].mark.translation if chefs[0].mark is not None else Vector((0.0, 0.0, 0.0))
        lv = chefs[0].rc.key_level(key, mk + Vector((0.0, 0.0, chefs[0].head)))
        log(f"bóng cel 2 bậc của nhân vật 3D theo đèn key: mức key {lv:.2f}, sáng khi >= {chefs[0].rc.TOON_KEY_SHARE:.0%} ({chefs[0].rc.set_key_level(lv)} chất liệu)")
    sides = {}
    for fr_, f_, sid, poses, cp, cq, night in pending:
        for cid, c in people.items():
            q = poses.get(cid)
            head = (Vector(q["at"]) + Vector((0.0, 0.0, c.head))) if q else Vector((0.0, 0.0, 0.0))
            ks = key_side(key, cq, head)
            if q:
                sides.setdefault(sid, []).append(ks)
            c.cam_q = cq                      # this frame's camera turn (ChefCast hides a big head card cut by the frame edge)
            c.show(fr_, f_, q, cp, sid, ref_of[sid], (ks, 1.0 if night else 0.0))
    if sides:
        log("hướng đèn key trên thẻ (key_side, -1 trái .. +1 phải): " + ", ".join(f"{k} {sum(v) / len(v):+.2f}" for k, v in sides.items()))
    for c in people.values():
        c.finish()
    for cid, hand, prop, gf in apply_grips(sc, people, frame_shot, contact_fr):
        log(f"cầm nắm: {cid} tay {hand} giữ {prop} từ khung {gf} (Child Of)")

    def focus_of(fr):
        ob = bpy.data.objects.get(focus_names.get(frame_shot.get(fr), ""))
        # a focus that is hidden or scaled to nothing on this frame (batter before it is poured) is not checked
        return ob if ob is not None and ob.type == "MESH" and not ob.hide_render and min(ob.matrix_world.to_scale()) > 1e-3 else None
    # who is actually on screen in this segment: film.mjs sends their cast sheets (not a fixed sheet) to Seedance
    os.makedirs(out, exist_ok=True)
    seen = [{"id": c.cid, "who": c.who, "v": c.v, "frames": sum(1 for k in c.shown.values() if k is not None)} for c in people.values()]
    json.dump([x for x in seen if x["frames"]], open(os.path.join(out, "cast.json"), "w", encoding="utf-8"), indent=1)
    # Eevee. draft / preview = quick layout; final = the picture itself (2026-11-26: no Seedance), with the channel look
    # from blender/look.py (ink lines on the set, optional cel bands): --look ink|toon|none, default ink for final
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            continue
    samples, pct = {"draft": (8, 50), "preview": (16, 100), "final": (32, 100)}.get(quality, (8, 50))
    sc.eevee.taa_render_samples = samples
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = tl["width"], tl["height"], pct
    if o.get("nofit") != "1":
        no_fit = {x["id"] for x in shots if x.get("noFit") or cam_spec(x["camera"], cams)[0] in cams and cams[cam_spec(x["camera"], cams)[0]].get("nofit")}
        fits = fit_shots(sc, rc, people, frame_shot, focus_of, no_fit, glide_info)
        for sid, f in fits.items():
            if f is None:
                log(f"CHÚ Ý khung hình: shot {sid}: lùi máy tới {camkit.FIT_MAX:.1f} lần vẫn chưa giữ được món hoặc đầu nhân vật trong khung; sửa máy trong bối cảnh")
            elif f > 1.0:
                log(f"shot {sid}: máy lùi {f:.2f} lần để giữ món và đầu nhân vật trong khung")
    aud = audit(sc, rc, people, frame_shot, frame_cam, out, fps, glide_frames)
    if glide_frames:
        # motion blur on the glide frames only (spec v2 V04): shutter GLIDE_SHUTTER there, 0 on every other frame so the
        # ink stays sharp on holds, landings and macros
        sc.render.use_motion_blur = True
        for fr in sorted(frame_shot):
            sc.render.motion_blur_shutter = GLIDE_SHUTTER if fr in glide_frames else 0.0
            sc.keyframe_insert('render.motion_blur_shutter', frame=fr)
        log(f"lướt máy: {len(glide_frames)} khung có motion blur {GLIDE_SHUTTER}, các khung khác 0")
    for g in write_track(sc, rc, people, frame_shot, {s["id"]: s for s in shots}, out):
        log(f"đo cầm nắm: {g['cid']} tay {g['hand']} cách {g['prop']} {g['distAtGrip']} m lúc bắt đầu cầm, tối đa {g['distMaxAfter']} m sau đó ({g['frames']} khung)")
    errs = [x for x in aud if x["level"] == "error"]
    if aud:
        log(f"CHÚ Ý máy quay: {len(errs)} lỗi, {len(aud) - len(errs)} cảnh báo: " + "; ".join(sorted({f'{x["code"]} {x["who"]}' for x in aud})[:6]))
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = a - base + 1, b - base
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(out, "f####")
    story_end = min(seg["b"], b) - base        # the padded tail is not checked
    chk = framing(sc, rc, people, list(range(sc.frame_start, story_end + 1, 6)) or [sc.frame_start], out, focus_of)
    if chk:
        names = sorted({f'{i["what"]} ({i["name"]})' for i in chk})
        log(f"CHÚ Ý khung hình: {len(chk)} lần kiểm có lỗi: {'; '.join(names[:6])}")
    look_mode = o.get("look") or ("ink" if quality == "final" else "none")
    # look.apply keys per-frame values (the ink hull width, T04): start from the first render frame, and come back to it
    sc.frame_set(sc.frame_start)
    if look_mode != "none":
        import look
        look.apply(sc, tl["height"], look_mode, shots=[(s["a"] - base + 1, s["b"] - base, s.get("focus")) for s in shots],
                   cast=o.get("cast-lights") == "1")      # character-only lights: off unless asked (spec v2 V01)
    sc.frame_set(sc.frame_start)
    force_colour(sc)
    log(f"{scene_id}: {seg['id']} khung {a}-{b - 1}, {len(people)} nhân vật, {sum(len(c.cards) for c in people.values())} thẻ tư thế, {quality}")
    bpy.ops.render.render(animation=True)
    log("xong")


main()
