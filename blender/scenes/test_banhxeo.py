# Test set for the 9-second staging test (2026-11-28 pipeline plan: contact frame, hold camera, Child Of grip, staggered
# expression, food key + rim lights). NOT an episode set: a plain kitchen corner with a cast-iron pan, a bowl of batter,
# a ladle and the cook, built from primitives so the pipeline can be checked without downloaded assets.
#   blender -b --python blender/scenes/test_banhxeo.py      -> blender/sets/test_banhxeo.blend
# Per-frame behaviour (batter spreading, bubbles, steam, the cook's poses) lives in blender/sets/test_banhxeo.py.
import math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "draw"))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector, Matrix
import camkit
from kit import box, cyl, blob, mat, light, aim

OUT = os.path.join(HERE, "sets", "test_banhxeo.blend")
ASPECT = 1080 / 1920


def pan_wall(col, m):
    """the sloped wall of the pan: an open cone (no caps) thickened with Solidify, so the batter inside stays visible"""
    import bmesh
    me = bpy.data.meshes.new("pan-wall")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=40, radius1=0.19, radius2=0.215, depth=0.04)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    ob = bpy.data.objects.new("pan-wall", me)
    ob.location = (0, 0.08, 0.952 + 0.02)
    col.objects.link(ob)
    so = ob.modifiers.new("wall", "SOLIDIFY")
    so.thickness = 0.008
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "test_banhxeo"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.035, 0.03, 0.028, 1)
    bg.inputs["Strength"].default_value = 0.6
    sc.world = w
    col = bpy.data.collections.new("Set")
    sc.collection.children.link(col)

    floor = mat("bx_floor", "#6b4a35", 0.85)
    wall = mat("bx_wall", "#d9c7a3", 0.9)
    tile = mat("bx_tile", "#3f6d73", 0.6)
    wood = mat("bx_wood", "#8a5a36", 0.7)
    iron = mat("bx_iron", "#1b1b1d", 0.35, 0.6)
    oilm = mat("bx_oil", "#2e2214", 0.08)       # dark hot oil: the pan must not look full before the batter lands
    batter = mat("bx_batter", "#f2b630", 0.5)    # batter is not a mirror: a low roughness reflects the whole key light and reads pale
    crisp = mat("bx_crisp", "#b8701f", 0.4)
    foam = mat("bx_foam", "#fff6dc", 0.3)
    bowlm = mat("bx_bowl", "#eef0f2", 0.25)
    steel = mat("bx_steel", "#a9adb3", 0.25, 0.9)
    flame = mat("bx_flame", "#ff7a1a", 0.5, emit="#ff7a1a", strength=6.0)
    steam = mat("bx_steam", "#ffffff", 0.5, emit="#ffffff", strength=0.6)
    steam.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.22
    steam.surface_render_method = "BLENDED"

    box(col, "floor", -3, 3, -3, 3, -0.05, 0, floor, 0)
    box(col, "wall", -3, 3, 1.6, 1.7, 0, 3, wall, 0)
    box(col, "counter", -1.3, 1.3, -0.35, 0.5, 0, 0.88, wood)
    box(col, "counter-top", -1.35, 1.35, -0.4, 0.55, 0.88, 0.9, tile)
    box(col, "shelf", -1.0, 1.0, 1.35, 1.6, 1.7, 1.74, wood)
    for i, x in enumerate((-0.8, -0.45, 0.6)):
        cyl(col, f"jar-{i}", x, 1.47, 1.74, 1.9 + 0.04 * i, 0.07, bowlm, 16)
    # stove ring, pan, oil
    cyl(col, "burner", 0, 0.08, 0.9, 0.925, 0.2, iron, 24)
    cyl(col, "flame-ring", 0, 0.08, 0.925, 0.932, 0.13, flame, 24)
    n_before = set(col.objects)
    cyl(col, "pan", 0, 0.08, 0.932, 0.952, 0.19, iron, 32)          # the base; the wall is an open ring
    pan_wall(col, iron)
    box(col, "pan-handle", 0.2, 0.52, 0.06, 0.1, 0.962, 0.982, iron)
    cyl(col, "oil", 0, 0.08, 0.952, 0.955, 0.17, oilm, 32)
    # food: the batter disc that spreads, its bubbling rim, the crisp edge, the stream from the ladle, steam
    b = cyl(col, "FOOD-batter", 0, 0.08, 0.955, 0.962, 0.165, batter, 40)
    b["food"] = 1
    for i in range(14):
        a = 2 * math.pi * i / 14
        bb = blob(col, f"FOOD-bubble-{i:02d}", (0.15 * math.cos(a), 0.08 + 0.15 * math.sin(a), 0.964), (0.022, 0.022, 0.012), foam, 10)
        bb["food"] = 1
    e = cyl(col, "FOOD-edge", 0, 0.08, 0.958, 0.966, 0.172, crisp, 40)
    cyl(col, "FOOD-edge-hole", 0, 0.08, 0.957, 0.967, 0.15, batter, 40)
    e["food"] = 1
    st = cyl(col, "FOOD-stream", -0.02, 0.08, 0.962, 1.22, 0.012, batter, 12)
    st["food"] = 1
    swirl = bpy.data.objects.new("PANSWIRL", None)
    swirl.location = (0, 0.08, 0.94)
    col.objects.link(swirl)
    for ob in set(col.objects) - n_before - {swirl}:
        if ob.name != "FOOD-stream":
            ob.parent = swirl
            ob.matrix_parent_inverse = Matrix.Translation(swirl.location).inverted()   # matrix_world is not updated yet
    for i in range(3):
        sp = blob(col, f"steam-{i}", (-0.06 + 0.06 * i, 0.08, 1.05), (0.07, 0.07, 0.12), steam, 12)
        sp.visible_shadow = False
    # bowl of batter and the ladle resting in it (handle up toward the cook's right hand)
    cyl(col, "bowl", -0.42, 0.38, 0.9, 1.02, 0.13, bowlm, 28, r2=0.15)
    cyl(col, "FOOD-bowl-batter", -0.42, 0.38, 1.0, 1.008, 0.14, batter, 28)
    lad = cyl(col, "PROP-ladle", 0, 0, 0, 0.36, 0.011, steel, 10)
    lad.location = (-0.42, 0.38, 0.98)
    lad.rotation_euler = (math.radians(-28), math.radians(-10), 0)
    bowl = blob(col, "PROP-ladle-bowl", (0, 0, 0), (0.1, 0.1, 0.05), steel, 14)
    bowl.parent = lad
    full = blob(col, "FOOD-ladle-full", (0, 0, 0.012), (0.085, 0.085, 0.03), batter, 14)   # batter in the ladle after the dip
    full.parent = bowl
    full["food"] = 1
    # lights: stove glow, a warm key from the window side, a cool fill
    light(col, "light-stove", "POINT", (0, 0.08, 1.05), "#ff9a4a", 25, 0.1)
    k = light(col, "light-key", "AREA", (-1.4, -1.2, 2.4), "#ffe2b8", 260, (1.2, 0.8))
    aim(k, (0, 0.3, 1.0))
    f = light(col, "light-fill", "AREA", (1.6, -1.5, 1.6), "#b9cbe6", 60, 1.0)
    aim(f, (0, 0.3, 1.1))
    ch = light(col, "light-cheek", "POINT", (0.45, 0.25, 1.45), "#ffb070", 0.0, 0.15)   # x4: warm light on the cheek (keyed by the set)
    ch["cheek"] = 1
    # the cook stands behind the counter, facing the audience (-Y)
    m = bpy.data.objects.new("MARK-cook", None)
    m.location = (0.05, 0.6, 0)
    m.rotation_euler = (0.0, 0.0, math.pi)    # set contract: a MARK's local +Y is the way the character faces (here -Y)
    sc.collection.objects.link(m)
    cams = bpy.data.collections.new("Cams")
    sc.collection.children.link(cams)
    # pan: mid close-up level with the counter, the cook's hands, bowl and pan in frame
    pos, look, fov = camkit.hero_cam((-0.05, 0.35, 1.2), 1.0, 0.9, ASPECT, yaw=-22.0, pitch=6.0, fov=50.0)
    camkit.make_cam(bpy, cams, "pan", pos, look, fov, chars=True, push=0.08, side=0.03, subject=((-0.05, 0.35, 1.2), 1.0, 0.9))
    # top: high 45 degree close-up on the pan (no characters in frame: flat cards must not be seen from that high)
    pos, look = camkit.frame((0, 0.08, 0.96), 0.5, 0.5, camkit.dir_of(-12.0, 45.0), ASPECT, 42.0, 1.05)
    camkit.make_cam(bpy, cams, "top", pos, look, 42.0, chars=False, push=0.08)
    # low: just above the pan rim, so the crisp edge shows inside the dark iron
    pos, look = camkit.frame((0, 0.08, 0.975), 0.5, 0.3, camkit.dir_of(18.0, 16.0), ASPECT, 40.0, 1.1)
    camkit.make_cam(bpy, cams, "low", pos, look, 40.0, chars=True, push=0.06, side=0.02)     # the cook's hand on the handle may show
    # face: close-up of the cook, steam drifting across
    pos, look, fov = camkit.char_cam((0.05, 0.6, 1.42), 0.7, 0.62, ASPECT, yaw=-14.0, pitch=4.0, fov=40.0)
    camkit.make_cam(bpy, cams, "face", pos, look, fov, chars=True, push=0.05)
    sc.camera = bpy.data.objects["CAM-pan"]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("[set] test_banhxeo ->", OUT, flush=True)


main()
