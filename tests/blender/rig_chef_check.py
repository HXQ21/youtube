# Check of the 3D cook (spec T09, rebuilt as the roundrick character for spec v2 V02, 2026-11-29). 144 frames (f0-f143)
# of the chef holding the ladle in the RIGHT hand (index 0, IK_Hand.R) while the SET animates the ladle (lift, tilt,
# stir), the left hand hanging; the chest turns 0 -> 25 deg (f0-f40), leans 0 -> 20 deg over the pan (f40-f70) and
# back to 12 (f70-f110); a head bob of 0.015 m on f80-f100; the face decal changes smug -> grin at f100.
#   grip     IK_Hand.R target (GRIP-ladle) to the real hand (forearm tail after IK) <= 0.005 m on every frame
#   head     the Head bone really moves: bob 0.015 -> >= 14 mm (it is not connected to the chest any more)
#   bend     the body pill bends with the chest (its top moves forward > 5 cm at 20 deg lean)
#   cloth    Neck_Tail.R / .L, Apron_Hem follow the body 2-3 frames late (rig_chef.cloth_lag: the lag L that best matches
#            the bone's direction now to where the body put it L frames ago) and stay inside their safe angles
#   inside   0 frames where a neckerchief tail tip, the apron hem tip, an apron-sheet vertex or an arm point is inside
#            the body pill (closest point on the deformed body mesh)
# Stills at 1080x1920 under Khronos PBR Neutral: front f0, 3/4 holding the ladle f60 (leaning), turned 25 deg f40, side
# f75 (the lean and the apron hem), next to brand/character/roundrick-reference.jpg in rig_sheet.png.
#   blender -b --factory-startup --python tests/blender/rig_chef_check.py -- <out dir>
import json, math, os, sys
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "blender", "draw"))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import kit
from kit import card_png
import look
import rig_chef

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(HERE, "_rig_chef")
os.makedirs(out, exist_ok=True)
faces = {e: card_png("chef", 0, 1, expr=e, blink=False, layer="face") for e in ("smug", "grin")}
sc = bpy.context.scene
for ob in list(sc.objects):
    bpy.data.objects.remove(ob)
coll = bpy.data.collections.new("Cast")
sc.collection.children.link(coll)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.eevee.taa_render_samples = 16
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"
sc.frame_start, sc.frame_end = 0, 143
w = bpy.data.worlds.new("w")
sc.world = w
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.55, 0.47, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
sun = bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN"))
sun.data.energy, sun.data.color = 3.2, (1.0, 0.93, 0.82)
sun.rotation_euler = (math.radians(55), 0, math.radians(-60))      # from the left of a front camera, like a window
sc.collection.objects.link(sun)

bpy.ops.mesh.primitive_plane_add(size=10)
bpy.context.active_object.data.materials.append(kit.mat("floor", "#a88a68", 0.8))
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.42, -0.62, 0.42))       # a small table at the cook's right
cnt = bpy.context.active_object
cnt.scale = (0.5, 0.36, 0.84)
cnt.data.materials.append(kit.mat("counter", "#6b4a32", 0.7))
pan_c = Vector((-0.3, -0.62, 0.86))
bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.04, location=pan_c)
bpy.context.active_object.data.materials.append(kit.mat("pan", "#1c1a1a", 0.35, 0.6))

# the ladle: a handle along its local +Y, a bowl at the far end; the grip point near the near end
ladle = bpy.data.objects.new("PROP-ladle", None)
sc.collection.objects.link(ladle)
bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.34, location=(0, 0.17, 0), rotation=(math.radians(90), 0, 0))
handle = bpy.context.active_object
handle.parent = ladle
handle.data.materials.append(kit.mat("brass", "#b8863b", 0.35, 0.8))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0, 0.36, -0.02))
bowl = bpy.context.active_object
bowl.scale = (1, 1, 0.55)
bowl.parent = ladle
bowl.data.materials.append(kit.mat("brass2", "#b8863b", 0.35, 0.8))
grip = bpy.data.objects.new("GRIP-ladle", None)
grip.empty_display_size = 0.02
grip.parent = ladle
grip.location = (0, 0.03, 0)
sc.collection.objects.link(grip)


def key(fr, loc, rot):
    ladle.location, ladle.rotation_euler = loc, tuple(math.radians(a) for a in rot)
    ladle.keyframe_insert("location", frame=fr)
    ladle.keyframe_insert("rotation_euler", frame=fr)
key(0, (-0.3, -0.34, 0.96), (0, 0, -150))
key(18, (-0.3, -0.34, 0.96), (0, 0, -150))
key(36, (-0.26, -0.38, 1.08), (12, 0, -150))      # anticipation: lift
key(53, (-0.2, -0.46, 1.04), (0, -35, -150))      # tilt toward the pan
for k, fr in enumerate(range(60, 144, 12)):        # pour and stir: small circles over the pan
    a = k * 0.9
    key(fr, (-0.2 + 0.05 * math.cos(a), -0.48 + 0.04 * math.sin(a), 1.0), (0, -45, -150 + 10 * math.sin(a)))

rig = rig_chef.ChefRig("cook", "chef", 0, coll)
rig_chef.attach_hand_to_prop(rig, 0, grip, 1.0)
rig_chef.set_key_level(rig_chef.key_level(sun))           # as blender/shot.py does with the set's key light


def sm(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


poses = {}
at = Vector((0.0, 0.0, 0.0))
for fr in range(0, 144):
    yaw_c = 25.0 * sm(fr / 40.0)
    pitch = 20.0 * sm((fr - 40) / 30.0) - 8.0 * sm((fr - 70) / 40.0)
    bob = 0.015 * math.sin(math.pi * (fr - 80) / 20.0) if 80 <= fr <= 100 else 0.0
    poses[fr] = (yaw_c, pitch, bob)
    rig.pose(fr, at, math.radians(10 * sm((fr - 100) / 12.0) - 10 * sm((fr - 118) / 12.0)), chest_deg=yaw_c, head_deg=-yaw_c * 0.4, nod=bob, chest_pitch=pitch, head_pitch=-pitch * 0.4,
             breath=math.sin(2 * math.pi * fr / 96.0))
# the face decals are made in the middle of the posed, moving shot (as shot.ChefCast does): they must still sit on the head
sc.frame_set(110)
dec = {e: rig.make_decal(f"face-{e}", p) for e, p in faces.items()}
for fr in range(0, 144):
    for e, ob in dec.items():
        ob.hide_render = ob.hide_viewport = (e == "grin") != (fr >= 100)
        ob.keyframe_insert("hide_render", frame=fr)
        ob.keyframe_insert("hide_viewport", frame=fr)
dev = rig_chef.bake_cloth_followthrough(rig, 0, 143)

cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit, cam.data.angle_y = "VERTICAL", math.radians(40)
CAMS = {"front": (Vector((0.0, -3.4, 1.15)), Vector((0.0, 0.0, 1.0))),
        "q34": (Vector((-1.7, -2.6, 1.45)), Vector((-0.08, -0.15, 1.0))),
        "side": (Vector((-3.3, -0.6, 1.2)), Vector((0.0, -0.15, 1.0)))}


def aim(name):
    p, t = CAMS[name]
    cam.location = p
    cam.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()


aim("front")
look.rig_hulls(sc, 1920)                           # the outline width follows the camera (V01 key_hull_thickness)

# ---- measurements
dg = bpy.context.evaluated_depsgraph_get
for ob in rig.parts:                                # measure the real surfaces, not the flipped ink shells
    for mo in ob.modifiers:
        if mo.name == "ink_hull":
            mo.show_viewport = False
arm = rig.arm
rows, dmax, inside, nod_mm, bend, decal_off = [], 0.0, [], {}, {}, []
body, hem = rig.body_ob, getattr(rig, "hem_ob", None)
chest_dir, sw = [], {k: [] for k in dev}
top_rest = None
for fr in range(0, 144):
    sc.frame_set(fr)
    d = (grip.matrix_world.translation - rig.hand_point(0)).length
    dmax = max(dmax, d)
    rows.append(round(d, 5))
    ch, hd = arm.pose.bones["Chest"], arm.pose.bones["Head"]
    if fr % 10 == 0:          # the decal rides the head ball exactly: their relative matrix stays identity (mm)
        shown = dec["grin" if fr >= 100 else "smug"]      # (a hidden object is not evaluated: its matrix is stale)
        rel = rig.head_ob.matrix_world.inverted() @ shown.matrix_world
        rot_err = max(abs(rel[i][j] - (1.0 if i == j else 0.0)) for i in range(3) for j in range(3))
        decal_off.append(round(max(rel.translation.length, rot_err) * 1000, 2))
    nod_mm[fr] = round(((arm.matrix_world @ hd.head) - (arm.matrix_world @ ch.tail)).length * 1000, 2)
    chest_dir.append((arm.matrix_world.to_3x3() @ ch.matrix.to_3x3() @ Vector((0, 1, 0))).normalized())
    de = body.evaluated_get(dg())
    me = de.to_mesh()
    # the SAME vertex every frame (the pill's top pole at rest): the highest vertex of the moment wandered to the back
    # of the flatter shoulder dome of the 2026-11-30 body and read less than the real lean
    if fr == 0:
        top_i = max(me.vertices, key=lambda v: v.co.z).index
    top = me.vertices[top_i].co.copy()
    if fr == 0:
        top_rest = top.copy()
    bend[fr] = round((top_rest.y - top.y) * 1000, 1)        # forward (-Y) movement of the top of the pill, mm
    de.to_mesh_clear()
    pts = []
    for n in ("Neck_Tail.R", "Neck_Tail.L", "Apron_Hem"):
        pts.append((n, arm.matrix_world @ arm.pose.bones[n].tail))
    for s in ("R", "L"):
        for bn in (f"UpperArm.{s}", f"Forearm.{s}"):
            pb = arm.pose.bones[bn]
            for k in range(3 if bn.startswith("Upper") else 1, 10):     # (the arm grows out of the body's side)
                pts.append((bn, arm.matrix_world @ (pb.head + (pb.tail - pb.head) * (k / 10))))
    if hem is not None and fr % 6 == 0:
        he = hem.evaluated_get(dg())
        hm = he.to_mesh()
        for v in list(hm.vertices)[::5]:
            pts.append(("apron_sheet", hem.matrix_world @ v.co))
        he.to_mesh_clear()
    beval = body.evaluated_get(dg())
    inv = body.matrix_world.inverted()
    for name, p in pts:
        ok, loc, nrm, _i = beval.closest_point_on_mesh(inv @ p)
        if ok and (inv @ p - loc).dot(nrm) < -0.001:
            inside.append((fr, name))
lags = {bn: rig_chef.cloth_lag(tr) for bn, tr in rig.cloth_track.items()}
stills = {}
for name, fr, view in (("front", 0, "front"), ("q34_ladle", 60, "q34"), ("turn25", 40, "q34"), ("side_lean", 75, "side")):
    aim(view)
    look.rig_hulls(sc, 1920)
    sc.frame_set(fr)
    sc.render.filepath = os.path.join(out, f"rig_{name}.png")
    bpy.ops.render.render(write_still=True)
    stills[name] = sc.render.filepath
rep = {"frames": len(rows), "max_hand_to_grip_m": round(dmax, 5), "frames_over_5mm": sum(1 for d in rows if d > 0.005),
       "head_nod_mm_at_bob_0.015": max(nod_mm.values()), "body_top_forward_mm_at_lean_20": bend.get(70),
       "cloth_lag_frames": lags, "cloth_max_deg": {k: max(v) for k, v in dev.items()},
       "decal_offset_mm_max": max(decal_off), "inside_body": len(inside), "inside_examples": inside[:8], "stills": stills}
rep["pass"] = (dmax <= 0.005 and rep["head_nod_mm_at_bob_0.015"] >= 14.0 and (bend.get(70) or 0) > 50 and
               all(2 <= L <= 3 for bn, L in lags.items() if bn != "Hat_Puff") and not inside and max(decal_off) <= 10.0)
json.dump({**rep, "per_frame_grip_m": rows, "nod_mm": nod_mm}, open(os.path.join(out, "rig_chef_check.json"), "w"), indent=1)
print("[rig_chef_check]", json.dumps(rep))
