# T08 picture check (2026-11-29 spec): the chef's change from "focused" to "grin" over 10 frames (u = 0, 1/9 ... 1),
# baked through the real card path (kit.card_png -> Grease Pencil -> PNG) and laid side by side, heads only, with the
# frame number. Expected order: brows first -> a blink hides the eye change -> new eyes, the mouth opens, the head bounces.
#   blender -b --factory-startup --python tests/blender/expr_strip.py -- <out dir> [from] [to]
import os, sys
import bpy
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender", "draw"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "blender"))
from kit import card_png

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = a[0] if a else os.path.join(HERE, "_expr")
src, dst = (a[1], a[2]) if len(a) >= 3 else ("focused", "grin")
os.makedirs(out, exist_ok=True)
tiles = []
for i in range(10):
    u = i / 9
    path = card_png("chef", 0, 1, expr={"from": src, "to": dst, "u": u}, blink=False)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    rgba = px.reshape(h, w, 4)[::-1]                     # row 0 = top
    top, bot = int(h * 0.06), int(h * 0.47)             # the head and the toque
    x0, x1 = int(w * 0.18), int(w * 0.82)
    crop = rgba[top:bot, x0:x1]
    rgb = crop[:, :, :3] * crop[:, :, 3:] + (1 - crop[:, :, 3:]) * 0.93   # on light grey
    tiles.append((i, round(u, 2), rgb))
th, tw = tiles[0][2].shape[:2]
sheet = np.ones((th + 40, tw * 10, 3), dtype=np.float32) * 0.2
for k, (i, u, rgb) in enumerate(tiles):
    sheet[40:, k * tw:(k + 1) * tw] = rgb
img = bpy.data.images.new("strip", tw * 10, th + 40, alpha=False)
img.pixels.foreach_set(np.concatenate([sheet[::-1], np.ones((th + 40, tw * 10, 1), dtype=np.float32)], axis=2).ravel())
img.filepath_raw = os.path.join(out, f"expr_{src}_to_{dst}.png")
img.file_format = "PNG"
img.save()
print("[expr_strip]", img.filepath_raw, [t[1] for t in tiles])
