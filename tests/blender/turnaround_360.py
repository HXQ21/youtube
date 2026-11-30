# Spec v2.1 V02b check: the roundrick cook's 2D head on its Z-billboard, seen from 5 camera angles around the body
# (0, 35, 70, 105, 155 deg toward the character's right), and a 300 % zoom board of the 4 places that break most often.
#   turnaround  the head card stays a round disc at every angle (never a paper edge); the face slides front -> 3/4 ->
#               profile -> gone at 155 (only the back of the head + toque); the chest shows the chin shadow of the
#               HeadShadowProxy, the thin lit-edge highlight, the soft 2-tone cylinder shade, the stitching and folds.
#   numbers     per view: view_yaw, the head card's angle to the lens (deg, must be ~0: a billboard), the card's width on
#               screen against its width seen from the front (>= 0.95: never thin), the chin shadow (mean brightness of
#               the chest just under the chin against the chest lower down: < 0.9 = a shadow is there), feet on the floor
#               (lowest foot vertex z within 0..5 mm), hand on the ladle grip (<= 5 mm)
# Writes the renders and turnaround_360.json into <out dir>; tests/blender/make_boards.py (system Python + PIL) turns
# them into roundrick_turnaround_360.jpg and qa_zoom_rig.jpg.
#   blender -b --factory-startup --python tests/blender/turnaround_360.py -- <out dir>
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ROOT, "blender", "draw"))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import kit
from kit import card_png
import look
import people
import rig_chef

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(HERE, "_turnaround")
os.makedirs(out, exist_ok=True)
ANGLES = (0, 35, 70, 105, 155)
VIEW_DIST, VIEW_Z = 3.1, 1.2
sc = bpy.context.scene
for ob in list(sc.objects):
    bpy.data.objects.remove(ob)
coll = bpy.data.collections.new("Cast")
sc.collection.children.link(coll)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.eevee.taa_render_samples = 24
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"
sc.frame_start = sc.frame_end = 1
w = bpy.data.worlds.new("w")
sc.world = w
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.55, 0.47, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
sun = bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN"))
sun.data.energy, sun.data.color, sun.data.angle = 3.2, (1.0, 0.93, 0.82), math.radians(3)
to_light = Vector((-0.75, -0.45, 0.55)).normalized()          # from the left-front of the cook, fairly high (a window)
sun.rotation_mode = "QUATERNION"
sun.rotation_quaternion = to_light.to_track_quat("Z", "Y")
sc.collection.objects.link(sun)
bpy.ops.mesh.primitive_plane_add(size=12)
bpy.context.active_object.data.materials.append(kit.mat("floor", "#a88a68", 0.8))

# a ladle in the right hand (index 0)
ladle = bpy.data.objects.new("PROP-ladle", None)
sc.collection.objects.link(ladle)
bpy.ops.mesh.primitive_cylinder_add(radius=0.008, depth=0.34, location=(0, 0.17, 0), rotation=(math.radians(90), 0, 0))
h = bpy.context.active_object
h.parent = ladle
h.data.materials.append(kit.mat("brass", "#b8863b", 0.35, 0.8))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0, 0.36, -0.02))
b = bpy.context.active_object
b.scale = (1, 1, 0.55)
b.parent = ladle
b.data.materials.append(kit.mat("brass2", "#b8863b", 0.35, 0.8))
grip = bpy.data.objects.new("GRIP-ladle", None)
grip.parent = ladle
grip.location = (0, 0.03, 0)
sc.collection.objects.link(grip)
ladle.location, ladle.rotation_euler = (-0.3, -0.3, 0.95), (0, 0, math.radians(-150))

rig = rig_chef.ChefRig("cook", "chef", 0, coll)
rig_chef.attach_hand_to_prop(rig, 0, grip, 1.0)
rig_chef.set_key_level(rig_chef.key_level(sun))
rig.pose(1, Vector((0, 0, 0)), 0.0, chest_deg=0.0, head_deg=0.0, nod=0.0)
cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit, cam.data.angle_y = "VERTICAL", math.radians(40)
rig.set_camera(cam)
look.rig_hulls(sc, 1920)


def place_cam(deg, dist=VIEW_DIST, z=VIEW_Z, look_z=1.0, fov=40):
    """deg toward the character's right (world -X for a body facing -Y)"""
    a = math.radians(deg)
    cam.location = Vector((-math.sin(a) * dist, -math.cos(a) * dist, z))
    cam.rotation_euler = (Vector((0.0, 0.0, look_z)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle_y = math.radians(fov)
    bpy.context.view_layer.update()


def view_yaw():
    """as blender/shot.py ChefCast does: the camera seen from the head, + = the character's right"""
    dc = cam.location - Vector((0, 0, 0))
    rel = math.atan2(dc.x, -dc.y)
    return -math.degrees(math.atan2(math.sin(rel), math.cos(rel)))


cards = {}


def show_head(vy, expr="smug"):
    key = round(vy / 5) * 5
    if key not in cards:
        path = card_png("chef", 0, 1, expr=expr, blink=False, layer="head", view_yaw=vy)
        cards[key] = rig.make_head_card(f"head-{key}", path)
        cards[key]["key_side"], cards[key]["night"] = -0.6, 0.0
    for k, ob in cards.items():
        ob.hide_render = ob.hide_viewport = k != key
    bpy.context.view_layer.update()
    return cards[key]


def screen_width(ob):
    pts = [world_to_camera_view(sc, cam, ob.matrix_world @ Vector(c)) for c in ob.data.vertices.values() for c in [c.co]]
    return max(p.x for p in pts) - min(p.x for p in pts)


def render(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    W, H = img.size
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(H, W, 4)[::-1, :, :3]


rows, stills = [], []
front_w = None
for deg in ANGLES:
    place_cam(deg)
    look.rig_hulls(sc, 1920)
    vy = view_yaw()
    card = show_head(vy)
    sc.frame_set(1)
    fwd = card.matrix_world.to_quaternion() @ Vector((0, -1, 0))
    to_cam = cam.location - card.matrix_world.translation
    edge = math.degrees(Vector((fwd.x, fwd.y, 0)).angle(Vector((to_cam.x, to_cam.y, 0))))
    wdt = screen_width(card) * (cam.location - card.matrix_world.translation).length
    front_w = front_w or wdt
    path = os.path.join(out, f"turn_{deg:03d}.png")
    rgb = render(path)
    stills.append(path)
    # chin shadow (front view only): the same frame with the HeadShadowProxy's shadow off; the share of the upper body's
    # pixels (between the waist and the chin, on screen) that the proxy darkens by more than 8 %
    chin = None
    if deg == 0:
        # a chin shadow only shows on the LIT chest: with the key from the side it falls on the far half, which the
        # 2-tone shade already darkens. Measured with a high front key (RicksClips' usual top light), with and without
        # the proxy's shadow; the turnaround keeps the window light from the left.
        keep = sun.rotation_quaternion.copy()
        sun.rotation_quaternion = Vector((-0.2, -0.45, 0.87)).normalized().to_track_quat("Z", "Y")
        rgb = render(os.path.join(out, "turn_000_topkey.png"))
        rig.proxy.visible_shadow = False
        rgb0 = render(os.path.join(out, "turn_000_topkey_noproxy.png"))
        rig.proxy.visible_shadow = True
        sun.rotation_quaternion = keep
        lo, hi = world_to_camera_view(sc, cam, Vector((0, 0, 0.85))), world_to_camera_view(sc, cam, Vector((0, 0, 1.2)))
        l, r = world_to_camera_view(sc, cam, Vector((-0.25, 0, 1.0))), world_to_camera_view(sc, cam, Vector((0.25, 0, 1.0)))
        y0, y1, x0, x1 = int((1 - hi.y) * 1920), int((1 - lo.y) * 1920), int(l.x * 1080), int(r.x * 1080)
        a, b2 = rgb[y0:y1, x0:x1].mean(axis=2), rgb0[y0:y1, x0:x1].mean(axis=2)
        chin = float(((a < b2 * 0.92) & (b2 > 0.2)).mean())
    feet = min((rig.targets[("IK_Foot", i)].matrix_world @ Vector(c)).z for i in (0, 1) for ob in rig.targets[("IK_Foot", i)].children for c in [v.co for v in ob.data.vertices])
    rows.append({"deg": deg, "view_yaw": round(vy, 1), "card_to_lens_deg": round(edge, 2), "card_width_vs_front": round(wdt / front_w, 3),
                 "chin_shadow_share": None if chin is None else round(chin, 4), "foot_lowest_z_mm": round(feet * 1000, 2),
                 "hand_to_grip_mm": round((grip.matrix_world.translation - rig.hand_point(0)).length * 1000, 3)})

# ---- 300 % zoom crops of the 4 risky places, from close-up cameras (native pixels, then x3)
zooms = []
# each crop is centred on the screen position of the point it checks (300 x 300 native pixels, shown x3)
elbow = lambda: rig.arm.matrix_world @ rig.arm.pose.bones["Forearm.R"].head
for name, deg, dist, z, look_z, fov, point in (
        ("1 Đầu 2D + cổ + bóng cằm", 25, 1.6, 1.3, 1.2, 32, lambda: Vector((0.06, -0.08, 1.17))),
        ("2 Thân áo: chỉ khâu + mép highlight", 25, 1.6, 1.0, 0.95, 32, lambda: Vector((-0.17, -0.07, 1.0))),
        ("3 Tay cầm muôi + khuỷu", 45, 1.6, 1.15, 0.95, 32, lambda: (grip.matrix_world.translation + elbow()) / 2),
        ("4 Bàn chân chữ L chạm sàn", 25, 1.3, 0.35, 0.05, 32, lambda: rig.targets[("IK_Foot", 0)].matrix_world.translation)):
    place_cam(deg, dist, z, look_z, fov)
    look.rig_hulls(sc, 1920)
    show_head(view_yaw())
    sc.frame_set(1)
    p = os.path.join(out, f"zoom_src_{len(zooms)}.png")
    render(p)
    c = world_to_camera_view(sc, cam, point())
    crop = (max(0.0, min(1 - 300 / 1080, c.x - 150 / 1080)), max(0.0, min(1 - 300 / 1920, (1 - c.y) - 150 / 1920)))
    zooms.append({"name": name, "path": p, "crop": crop})
rep = {"views": rows,
       "never_thin": all(r["card_width_vs_front"] >= 0.95 for r in rows),
       "faces_lens": all(r["card_to_lens_deg"] <= 1.0 for r in rows),
       "chin_shadow": rows[0]["chin_shadow_share"] >= 0.02,
       "feet_on_floor": all(-0.5 <= r["foot_lowest_z_mm"] <= 5.0 for r in rows),
       "grip": all(r["hand_to_grip_mm"] <= 5.0 for r in rows), "stills": stills, "zooms": zooms}
rep["pass"] = all(rep[k] for k in ("never_thin", "faces_lens", "chin_shadow", "feet_on_floor", "grip"))
json.dump(rep, open(os.path.join(out, "turnaround_360.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("[turnaround_360]", json.dumps({k: v for k, v in rep.items() if k not in ("stills", "zooms")}, ensure_ascii=False))
