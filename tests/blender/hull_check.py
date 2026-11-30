# T04 check (2026-11-29 spec): the ink hull of look.py keeps the same width in pixels in a wide shot and a food macro
# of the same render. A 10 cm white ball, a grey world, one camera that is 3.5 m away on frame 1 (fov 40 deg) and
# 0.4 m away on frame 2 (fov 35 deg). look.hull() keys the shell width per frame; both frames are rendered at
# 1080x1920 under Khronos PBR Neutral and the black ring is measured on the ball's centre row and column (pixels darker
# than half the grey background). Pass: 3.5-5.0 px on both frames.
#   blender -b --factory-startup --python tests/blender/hull_check.py -- <out dir>
import json, math, os, sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
import look

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(HERE, "_hull_check")
os.makedirs(out, exist_ok=True)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.eevee.taa_render_samples = 16
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"
w = bpy.data.worlds.new("grey")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.35, 0.35, 1)
sc.world = w

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, segments=64, ring_count=32, location=(0, 0, 0))
ball = bpy.context.active_object
ball.name = "FOOD-ball"
bpy.ops.object.shade_smooth()
m = bpy.data.materials.new("white")
m.use_nodes = True
nt = m.node_tree
nt.nodes.clear()
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Color"].default_value = (1, 1, 1, 1)
nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
ball.data.materials.append(m)

cam = bpy.data.objects.new("RCAM", bpy.data.cameras.new("RCAM"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.rotation_euler = (math.radians(90), 0, 0)          # looks along +Y at the ball
SHOTS = {1: ("wide", 3.5, 40.0), 2: ("macro", 0.4, 35.0)}
for fr, (_n, d, fov) in SHOTS.items():
    cam.location = (0, -d, 0)
    cam.data.angle_y = math.radians(fov)
    cam.keyframe_insert("location", frame=fr)
    cam.data.keyframe_insert("lens", frame=fr)
sc.frame_start, sc.frame_end = 1, 2

look.ink_targets = lambda _sc: [ball]          # the hull only: no Set collection, no Freestyle in this check
n = look.hull(sc, 1920)

rows = []
for fr, (name, d, fov) in SHOTS.items():
    sc.frame_set(fr)
    mo = ball.modifiers["look_hull"]
    sc.render.filepath = os.path.join(out, f"hull_{name}.png")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(sc.render.filepath, check_existing=False)
    W, H = img.size
    px = np.empty(W * H * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    L = px.reshape(H, W, 4)[:, :, :3].mean(axis=2)
    bg = float(np.median(L[:20, :20]))           # grey background
    white = float(L[H // 2, W // 2])             # the ball
    cy, cx = H // 2, W // 2
    def ring(line, mid):
        """ink width (sub-pixel) on both sides of one line, walking from the image edge in to the centre: each pixel
        counts as the share of ink in it, measured against the background before the darkest pixel and against the
        ball after it (anti-aliased edges are half-covered pixels, a plain threshold would round them to 0 or 1)"""
        res = []
        for seq in (line[:mid], line[mid:][::-1]):
            i0 = int(np.argmax(seq < bg * 0.97))                  # first pixel the ring touches
            win = seq[i0:i0 + 16]
            k = int(np.argmin(win))
            cov = [(bg - v) / bg for v in win[:k]] + [(white - v) / white for v in win[k:]]
            res.append(round(float(np.clip(cov, 0.0, 1.0).sum()), 2))
        return res
    widths = ring(L[cy, :], cx) + ring(L[:, cx], cy)
    ball_px = 0.1 / (2 * d * math.tan(math.radians(fov) / 2)) * 1920
    rows.append({"frame": fr, "shot": name, "distance_m": d, "fov_deg": fov, "ball_px": round(ball_px, 1),
                 "thickness_m": round(mo.thickness, 6), "ring_px": widths, "ring_px_mean": round(float(np.mean(widths)), 2),
                 "pass": all(3.5 <= x <= 5.0 for x in widths), "png": sc.render.filepath})

rep = {"hulled": n, "rows": rows, "pass": all(r["pass"] for r in rows), "view_transform": sc.view_settings.view_transform}
json.dump(rep, open(os.path.join(out, "hull_check.json"), "w"), indent=1)
print("[hull_check]", json.dumps(rep))
