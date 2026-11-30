# T05 check (2026-11-29 spec): the cel crescent of kit.card_mat follows the key light, and a face stays clean at night.
# One chef card on a floor, the camera in front at head height, three renders at 1080x1920 under Khronos PBR Neutral:
#   day_left   sun from the left of the frame  -> the crescent (darker, cooler) on the RIGHT half of the face
#   day_right  sun from the right              -> crescent on the LEFT half
#   night      dim blue moon from the left, night = 1 -> mean brightness (HSV V) of the face skin 0.78-0.85
# Spec v2 V01 (A1) adds: the dark hair at the two temples keeps its brown (luma left vs right within 0.05: the warm rim
# never silvers it), the ink outline is as dark on the lit side as on the shaded side, the white hat shows 0.90-0.97.
# key_side is computed with the same formula as blender/shot.py key_side(). Writes card_light_check.json + PNGs.
#   blender -b --factory-startup --python tests/blender/card_light_check.py -- <out dir>
import json, math, os, sys
import bpy
import numpy as np
from mathutils import Vector, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender", "draw"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import kit
from kit import card_png, card_mat, CARD_X, CARD_Z0, CARD_Z1
from people import SIZE, build_of
from bpy_extras.object_utils import world_to_camera_view

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(HERE, "_card_light")
os.makedirs(out, exist_ok=True)
WHO, V = "chef", 0
import people
people.STYLE = "brand"      # the brand chef: the v1 card whose dark temple hair the rim silvered (spec v2 A1)
crown, head = SIZE.get(build_of(WHO, V), SIZE["adult"])

sc = bpy.context.scene
path = card_png(WHO, V, 1, expr="neutral", blink=False)     # bakes the drawing (its own temporary scene)
for ob in list(sc.objects):
    bpy.data.objects.remove(ob)
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.film_transparent = False
sc.eevee.taa_render_samples = 16
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"

me = bpy.data.meshes.new("card")
me.from_pydata([(-CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z1), (-CARD_X, 0, CARD_Z1)], [], [(0, 1, 2, 3)])
uv = me.uv_layers.new(name="UVMap")
for li, c in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    uv.data[li.index].uv = c
me.materials.append(card_mat(path, head, max(0.12, crown - head)))
card = bpy.data.objects.new("CAST-chef", me)
sc.collection.objects.link(card)
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
floor = bpy.context.active_object
fm = bpy.data.materials.new("floor")
fm.diffuse_color = (0.35, 0.3, 0.25, 1)
floor.data.materials.append(fm)

cam = bpy.data.objects.new("RCAM", bpy.data.cameras.new("RCAM"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.angle_y = math.radians(30)
cam.location = (0, -2.2, head)
cam.rotation_euler = (math.radians(90), 0, 0)

sun = bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN"))
sc.collection.objects.link(sun)
world = bpy.data.worlds.new("w")
sc.world = world
bg = world.node_tree.nodes["Background"]


def side_of(light_ob):
    """blender/shot.py key_side(): horizontal direction to the light against the camera's right"""
    to_light = light_ob.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    right = cam.matrix_world.to_quaternion() @ Vector((1, 0, 0))
    a, b = Vector((to_light.x, to_light.y, 0)), Vector((right.x, right.y, 0))
    return max(-1.0, min(1.0, a.normalized().dot(b.normalized())))


CASES = {   # name: (sun azimuth: + = from the camera's right, sun colour, energy, world colour, world strength, night)
    "day_left": (-60, (1.0, 0.95, 0.88), 3.0, (0.55, 0.62, 0.75), 0.6, 0),
    "day_right": (60, (1.0, 0.95, 0.88), 3.0, (0.55, 0.62, 0.75), 0.6, 0),
    "night": (-60, (0.55, 0.65, 1.0), 0.25, (0.02, 0.025, 0.05), 0.3, 1),
}
rows = {}
for name, (az, col, energy, wcol, wstr, night) in CASES.items():
    # the sun shines from azimuth az (+ = the camera's right, the camera looks along +Y), 40 degrees up; a sun's +Z
    # axis points back toward the light
    el = math.radians(40)
    to_light = Vector((math.sin(math.radians(az)) * math.cos(el), -math.cos(math.radians(az)) * math.cos(el), math.sin(el)))
    sun.rotation_mode = "QUATERNION"
    sun.rotation_quaternion = to_light.to_track_quat("Z", "Y")
    sun.data.color, sun.data.energy = col, energy
    bg.inputs["Color"].default_value = wcol + (1,)
    bg.inputs["Strength"].default_value = wstr
    bpy.context.view_layer.update()
    card["key_side"], card["night"] = side_of(sun), float(night)
    sc.render.filepath = os.path.join(out, f"card_{name}.png")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(sc.render.filepath, check_existing=False)
    W, H = img.size
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    rgb = px.reshape(H, W, 4)[::-1, :, :3]                         # row 0 = top
    # the head circle on screen
    c = world_to_camera_view(sc, cam, Vector((0, 0, head)))
    e = world_to_camera_view(sc, cam, Vector((crown - head, 0, head)))
    cx, cy, r = c.x * W, (1 - c.y) * H, (e.x - c.x) * W
    yy, xx = np.mgrid[0:H, 0:W]
    inside = (xx - cx) ** 2 + (yy - cy) ** 2 < (0.85 * r) ** 2
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)
    skin = inside & (mx > 0.3) & (sat < 0.6)          # the face paint (white egg or skin), not the ink, eyes or moustache
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)     # the crescent is darker AND cooler: compare luma
    left, right = skin & (xx < cx - 0.45 * r), skin & (xx > cx + 0.45 * r)
    rr = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    # dark brown hair at the temples: upper half of the head, away from the middle (the moustache is below the centre)
    hair = (rr < 1.08 * r) & (yy < cy) & (np.abs(xx - cx) > 0.55 * r) & (luma > 0.04) & (luma < 0.4) & (sat > 0.35) &            (rgb[:, :, 0] > rgb[:, :, 1]) & (rgb[:, :, 1] >= rgb[:, :, 2])
    ink = (rr > 0.9 * r) & (rr < 1.12 * r) & (np.abs(yy - cy) < 0.5 * r) & (luma < 0.2)
    hat = (yy < cy - 1.2 * r) & (sat < 0.12) & (mx > 0.6)
    hl, hr = hair & (xx < cx), hair & (xx > cx)
    il, ir = ink & (xx < cx), ink & (xx > cx)
    rows[name] = {"key_side": round(card["key_side"], 3), "night": night, "skinPx": int(skin.sum()),
                  "hairLumaLeft": round(float(luma[hl].mean()), 3) if hl.any() else None,
                  "hairLumaRight": round(float(luma[hr].mean()), 3) if hr.any() else None,
                  "inkLumaLeft": round(float(luma[il].mean()), 3), "inkLumaRight": round(float(luma[ir].mean()), 3),
                  "hatV": round(float(mx[hat].mean()), 3) if hat.any() else None,
                  "faceV": round(float(mx[skin].mean()), 3), "leftLuma": round(float(luma[left].mean()), 3), "rightLuma": round(float(luma[right].mean()), 3),
                  "png": sc.render.filepath}
dl, dr, nt = rows["day_left"], rows["day_right"], rows["night"]
rep = {"who": WHO, "cases": rows,
       "crescent_right_when_key_left": dl["rightLuma"] < dl["leftLuma"] - 0.03,
       "crescent_left_when_key_right": dr["leftLuma"] < dr["rightLuma"] - 0.03,
       "night_face_clean": 0.78 <= nt["faceV"] <= 0.85,
       "hair_not_silvered": all(r["hairLumaLeft"] is not None and abs(r["hairLumaLeft"] - r["hairLumaRight"]) <= 0.05 for r in (dl, dr)),
       "ink_even": all(abs(r["inkLumaLeft"] - r["inkLumaRight"]) <= 0.03 and max(r["inkLumaLeft"], r["inkLumaRight"]) < 0.12 for r in (dl, dr)),
       "hat_white": all(r["hatV"] is not None and 0.90 <= r["hatV"] <= 0.97 for r in (dl, dr))}
rep["pass"] = all(v for k, v in rep.items() if k not in ("who", "cases"))
json.dump(rep, open(os.path.join(out, "card_light_check.json"), "w"), indent=1)
print("[card_light_check]", json.dumps(rep))
