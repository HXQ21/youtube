# T09 check (2026-11-29 spec): the cook's right hand stays on the ladle handle while the SET animates the ladle (lift,
# tilt to pour, stir), and the chest turns 25 degrees toward the pan without flattening. 144 frames (f0-f143):
#   pass = distance between the IK_Hand.R target (GRIP-ladle) and the real hand (forearm tail after IK) <= 0.005 m on
#   every frame. Stills at f0 / f60 / f120 (+ the head card on the Head bone) under Khronos PBR Neutral, 1080x1920.
#   blender -b --factory-startup --python tests/blender/rig_chef_check.py -- <out dir>
import json, math, os, sys
import bpy
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender", "draw"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import kit
from kit import card_png, card_mat, CARD_X, CARD_Z0, CARD_Z1
from people import SIZE, build_of
import rig_chef

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(HERE, "_rig_chef")
os.makedirs(out, exist_ok=True)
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
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.5, 0.45, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
sun = bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN"))
sun.data.energy, sun.data.color = 3.0, (1.0, 0.92, 0.8)
sun.rotation_euler = (math.radians(50), 0, math.radians(-40))
sc.collection.objects.link(sun)

# set: floor, counter, pan
bpy.ops.mesh.primitive_plane_add(size=10)
bpy.context.active_object.data.materials.append(kit.mat("floor", "#8a6a4a", 0.8))
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.25, -0.55, 0.45))
cnt = bpy.context.active_object
cnt.scale = (1.0, 0.45, 0.9)
cnt.data.materials.append(kit.mat("counter", "#3f7f78", 0.7))
pan_c = Vector((0.3, -0.55, 0.92))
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

# animate the ladle (the set's job): lift from the bowl, carry over the pan, tilt to pour, stir in a circle
def key(fr, loc, rot):
    ladle.location, ladle.rotation_euler = loc, tuple(math.radians(a) for a in rot)
    ladle.keyframe_insert("location", frame=fr)
    ladle.keyframe_insert("rotation_euler", frame=fr)
key(0, (0.05, -0.30, 0.98), (0, 0, -150))
key(18, (0.05, -0.30, 0.98), (0, 0, -150))
key(36, (0.08, -0.32, 1.10), (12, 0, -150))       # anticipation: lift
key(53, (0.12, -0.36, 1.06), (0, -35, -150))      # tilt toward the pan
for k, fr in enumerate(range(60, 144, 12)):        # pour and stir: small circles over the pan
    a = k * 0.9
    key(fr, (0.12 + 0.05 * math.cos(a), -0.36 + 0.04 * math.sin(a), 1.04), (0, -45, -150 + 10 * math.sin(a)))

rig = rig_chef.ChefRig("cook", "chef", 0, coll)
rig_chef.attach_hand_to_prop(rig, 1, grip, 1.0)

# head card on the Head bone (what shot.py does for a RIG_CAST character)
crown, head = SIZE.get(build_of("chef", 0), SIZE["adult"])
path = card_png("chef", 0, 1, expr="focused", blink=False, layer="head")
me = bpy.data.meshes.new("headcard")
me.from_pydata([(-CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z1), (-CARD_X, 0, CARD_Z1)], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(name="UVMap")
for li, c in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    uv.data[li.index].uv = c
me.materials.append(card_mat(path, head, crown - head))
hc = bpy.data.objects.new("CAST-cook-head", me)
coll.objects.link(hc)
rig.arm.data.pose_position = "REST"
bpy.context.view_layer.update()
hc.parent, hc.parent_type, hc.parent_bone = rig.arm, "BONE", "Head"
bpy.context.view_layer.update()
hc.matrix_world = Matrix.Translation((0, -(rig.trunk_top_depth + 0.02), 0))
rig.arm.data.pose_position = "POSE"

# pose: the body stands behind the counter; the chest turns 0 -> 25 degrees toward the pan over the first 40 frames
at = Vector((0.0, 0.0, 0.0))
for fr in range(0, 144):
    chest = 25.0 * min(1.0, fr / 40.0)
    rig.pose(fr, at, 0.0, chest_deg=chest, head_deg=-chest * 0.4, hands=(None, None))

cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit, cam.data.angle_y = "VERTICAL", math.radians(46)
cam.location = (0.9, -2.3, 1.35)
cam.rotation_euler = (Vector((0.1, -0.2, 1.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()

rows, dmax = [], 0.0
for fr in range(0, 144):
    sc.frame_set(fr)
    gp = grip.matrix_world.translation.copy()
    hp = rig.hand_point(1)
    d = (gp - hp).length
    dmax = max(dmax, d)
    rows.append(round(d, 5))
stills = []
for fr in (0, 60, 120):
    sc.frame_set(fr)
    sc.render.filepath = os.path.join(out, f"rig_f{fr:03d}.png")
    bpy.ops.render.render(write_still=True)
    stills.append(sc.render.filepath)
sc.frame_set(40)
chest_twist = math.degrees(rig.arm.pose.bones["Chest"].rotation_euler.y)
rep = {"frames": len(rows), "max_hand_to_grip_m": round(dmax, 5), "frames_over_5mm": sum(1 for d in rows if d > 0.005),
       "chest_deg_at_f40": round(chest_twist, 1), "pass": dmax <= 0.005, "stills": stills, "per_frame_m": rows}
json.dump(rep, open(os.path.join(out, "rig_chef_check.json"), "w"), indent=1)
print("[rig_chef_check]", json.dumps({k: v for k, v in rep.items() if k != "per_frame_m"}))
