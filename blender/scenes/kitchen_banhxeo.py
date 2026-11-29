# Golden test set of the 2026-11-29 spec (T11): a Southern Vietnamese country kitchen, the cook pours bánh xèo batter.
#   blender -b --python blender/scenes/kitchen_banhxeo.py      -> blender/sets/kitchen_banhxeo.blend
# Behaviour per frame (batter, ladle, shrimp, lid, steam, the cook's rig poses): blender/sets/kitchen_banhxeo.py.
# Light: one key with a clear motive (late-afternoon sun slanting in through the LEFT window, custom prop key_light=1),
# the clay stove's orange fire under the black iron pan, a weak cool fill: pools of light and dark. Accent colours
# against the black pan and the warm dark walls: turmeric-yellow batter, red shrimp and chili dipping sauce, fresh green
# herbs. Tags: SUBJ-pan (pan + batter), ACT-pour (pan centre), GRIP-ladle (on the copper ladle's handle), GRIP-pan (pan
# handle), GRIP-lid (lid knob). Cameras: hero_stove, pan_macro, pan_top, chef_react (spec T11 table).
# Built from primitives (no downloaded assets), like the other test sets.
import math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "draw"))
sys.path.insert(0, HERE)
import bpy
import bmesh
from mathutils import Vector, Matrix
import camkit
from kit import box, cyl, blob, mat, light, aim, subject_box

OUT = os.path.join(HERE, "sets", "kitchen_banhxeo.blend")
ASPECT = 1080 / 1920
PAN = Vector((0.0, 0.08, 0.0))      # pan centre (x, y)
PAN_Z = 0.72                        # top of the stove = bottom of the pan
PAN_R = 0.2


def link(col, name, me, m=None):
    if m is not None:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def ring_mesh(name, r0, r1, seg=64):
    """flat annulus (the lace edge, the white rim) in the XY plane"""
    me = bpy.data.meshes.new(name)
    v = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), 0.0) for r in (r0, r1) for i in range(seg)]
    f = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
    me.from_pydata(v, [], f)
    return me


def holes_mesh(name, n=150, rmax=0.165, seed=7):
    """hundreds of tiny bubble holes on the batter: one mesh of small discs (rendered as one object)"""
    import random
    rnd = random.Random(seed)
    me = bpy.data.meshes.new(name)
    verts, faces = [], []
    for _ in range(n):
        r = rmax * math.sqrt(rnd.random())
        a = rnd.random() * 2 * math.pi
        cx, cy, s = r * math.cos(a), r * math.sin(a), rnd.uniform(0.003, 0.0065)
        k = len(verts)
        verts += [(cx + s * math.cos(2 * math.pi * j / 8), cy + s * math.sin(2 * math.pi * j / 8), 0.0) for j in range(8)]
        faces.append(tuple(range(k, k + 8)))
    me.from_pydata(verts, [], faces)
    return me


def pan_wall(col, m):
    me = bpy.data.meshes.new("pan-wall")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=48, radius1=PAN_R, radius2=PAN_R + 0.03, depth=0.05)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = link(col, "pan-wall", me, m)
    ob.location = (PAN.x, PAN.y, PAN_Z + 0.025)
    ob.modifiers.new("wall", "SOLIDIFY").thickness = 0.008
    return ob


def shrimp(col, name, m, loc, rot):
    """a curled shrimp: a thick half torus"""
    bpy.ops.mesh.primitive_torus_add(major_radius=0.022, minor_radius=0.009, major_segments=18, minor_segments=8, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < -0.004], context="VERTS")   # keep the curl
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.materials.append(m)
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col.objects.link(ob)
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = "kitchen_banhxeo"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.11, 0.09, 0.07, 1)
    bg.inputs["Strength"].default_value = 1.4
    sc.view_settings.exposure = 0.45            # the room reads as warm shade, not black (guide_check: mean >= 0.35)
    sc.world = w
    col = bpy.data.collections.new("Set")
    sc.collection.children.link(col)

    earth = mat("kb_earth", "#5e4330", 0.9)
    wallm = mat("kb_wall", "#6b4a32", 0.9)          # warm dark plastered wall
    beam = mat("kb_beam", "#3e2a1c", 0.8)
    clay = mat("kb_clay", "#a2603a", 0.85)
    wood = mat("kb_wood", "#7a4e2e", 0.75)
    iron = mat("kb_iron", "#121112", 0.3, 0.7)      # black cast iron, glossy with oil
    oil = mat("kb_oil", "#24190e", 0.06)
    batter = mat("kb_batter", "#e8b923", 0.45)      # turmeric yellow
    hole = mat("kb_hole", "#9a6a12", 0.5)
    lace = mat("kb_lace", "#b8701f", 0.4)            # golden-brown crisp lace
    rim = mat("kb_rim", "#f3e8c8", 0.5)              # the edge setting opaque white
    copper = mat("kb_copper", "#b4693a", 0.3, 0.85)
    red = mat("kb_shrimp", "#e8532a", 0.45)
    sauce = mat("kb_sauce", "#c8321a", 0.15)
    green = mat("kb_green", "#3fa34d", 0.6)
    scallion = mat("kb_scallion", "#69c45a", 0.5)
    basket = mat("kb_basket", "#9a7046", 0.8)
    bowl_m = mat("kb_bowl", "#8c4f2e", 0.7)          # glazed clay bowl
    white = mat("kb_white", "#f2efe6", 0.4)
    fire = mat("kb_fire", "#ff8a3c", 0.5, emit="#ff8a3c", strength=3.0)
    window_glass = mat("kb_window_glass", "#ffd9a0", 0.5, emit="#ffd9a0", strength=6.0)
    steam = mat("kb_steam", "#ffffff", 0.5, emit="#ffffff", strength=0.6)
    steam.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.22
    steam.surface_render_method = "BLENDED"

    # room: earth floor, back wall with a beam and a shelf of clay pots, left wall with the window
    box(col, "floor", -3, 3, -3, 3, -0.05, 0, earth, 0)
    box(col, "wall-back", -3, 3, 1.5, 1.6, 0, 3, wallm, 0)
    box(col, "beam", -3, 3, 1.4, 1.5, 2.05, 2.15, beam, 0)
    box(col, "shelf", -1.1, 1.1, 1.25, 1.5, 1.55, 1.59, wood)
    for i, (x, r, h) in enumerate(((-0.85, 0.09, 0.2), (-0.55, 0.07, 0.15), (0.6, 0.1, 0.22), (0.9, 0.06, 0.12))):
        cyl(col, f"pot-{i}", x, 1.38, 1.59, 1.59 + h, r, clay, 18, r2=r * 0.7)
    # left wall: a wide window (y -0.7..0.7, z 0.95..2.3) placed on the sun's path, so the slanting light lands on the
    # stove, the pan and the cook's face (a pool of light in a dark room)
    WY0, WY1, WZ0, WZ1 = -0.7, 0.7, 0.95, 2.3
    for y0, y1, z0, z1 in ((-3, WY0, 0, 3), (WY1, 3, 0, 3), (WY0, WY1, 0, WZ0), (WY0, WY1, WZ1, 3)):
        box(col, "wall-left", -1.65, -1.55, y0, y1, z0, z1, wallm, 0)
    box(col, "window_glass", -1.66, -1.65, WY0, WY1, WZ0, WZ1, window_glass, 0)
    for k in range(5):                                   # wooden bars in the window (their shadows stripe the light)
        y = WY0 + (WY1 - WY0) * (k + 1) / 6
        box(col, f"window-bar-{k}", -1.62, -1.56, y - 0.02, y + 0.02, WZ0, WZ1, beam, 0)
    # the clay stove, its fire mouth, the black pan on top
    cyl(col, "stove", PAN.x, PAN.y, 0, PAN_Z, 0.27, clay, 32, r2=0.23)
    box(col, "stove-mouth", -0.1, 0.1, PAN.y - 0.28, PAN.y - 0.2, 0.18, 0.36, beam, 0)
    box(col, "fire-mouth-glow", -0.08, 0.08, PAN.y - 0.285, PAN.y - 0.25, 0.2, 0.32, fire, 0)
    cyl(col, "fire-under-pan", PAN.x, PAN.y, PAN_Z - 0.012, PAN_Z - 0.004, 0.17, fire, 24)
    swirl = bpy.data.objects.new("PANSWIRL", None)       # the pan and everything in it turns with this (q03 shake)
    swirl.location = (PAN.x, PAN.y, PAN_Z)
    col.objects.link(swirl)
    n0 = set(col.objects)
    cyl(col, "pan", PAN.x, PAN.y, PAN_Z, PAN_Z + 0.012, PAN_R, iron, 48)
    pan_wall(col, iron)
    # the handle points to the cook's left hand: out to +X and back toward the cook (+Y), 40 degrees
    hd = Vector((math.cos(math.radians(40)), math.sin(math.radians(40)), 0.0))
    hc = PAN + hd * (PAN_R + 0.19)
    h = cyl(col, "pan-handle", hc.x, hc.y, PAN_Z + 0.04, PAN_Z + 0.04 + 0.34, 0.018, wood, 12, axis="X")
    h.location = (hc.x, hc.y, PAN_Z + 0.04)
    h.rotation_euler = (0, math.pi / 2, math.radians(40))
    cyl(col, "oil", PAN.x, PAN.y, PAN_Z + 0.012, PAN_Z + 0.014, PAN_R - 0.015, oil, 48)
    b = cyl(col, "FOOD-batter", PAN.x, PAN.y, PAN_Z + 0.014, PAN_Z + 0.02, PAN_R - 0.02, batter, 64)
    b["food"] = 1
    for name, me, m, z in (("FOOD-holes", holes_mesh("FOOD-holes"), hole, 0.0205), ("FOOD-rim", ring_mesh("FOOD-rim", PAN_R - 0.045, PAN_R - 0.02), rim, 0.021),
                           ("FOOD-lace", ring_mesh("FOOD-lace", PAN_R - 0.05, PAN_R + 0.012), lace, 0.0215)):
        ob = link(col, name, me, m)
        ob.location = (PAN.x, PAN.y, PAN_Z + z)
        ob["food"] = 1
    grip_pan = bpy.data.objects.new("GRIP-pan", None)
    grip_pan.location = tuple(PAN + hd * (PAN_R + 0.3) + Vector((0, 0, PAN_Z + 0.04)))
    col.objects.link(grip_pan)
    for ob in set(col.objects) - n0:
        ob.parent = swirl
        ob.matrix_parent_inverse = Matrix.Translation(swirl.location).inverted()
    # SUBJ-pan = the batter in the pan (the macro shot fills the frame with the pan on purpose, its rim may be cut)
    subject_box(col, "pan", -0.14, 0.14, PAN.y - 0.14, PAN.y + 0.14, PAN_Z, PAN_Z + 0.04)
    act = bpy.data.objects.new("ACT-pour", None)
    act.location = (PAN.x, PAN.y, PAN_Z + 0.02)
    col.objects.link(act)
    # the stream of batter from the ladle lip (scaled and moved by the set module), splashes of oil, steam
    st = cyl(col, "FOOD-stream", 0, 0, 0, 1.0, 0.009, batter, 12)
    st["food"] = 1
    for i in range(10):
        sp = blob(col, f"splash-{i}", (0, 0, 0), (0.004, 0.004, 0.004), rim, 6)
        sp.visible_shadow = False
    for i in range(4):
        s = blob(col, f"steam-{i}", (PAN.x, PAN.y, PAN_Z + 0.1), (0.06, 0.06, 0.12), steam, 12)
        s.visible_shadow = False
    # left table (the cook's RIGHT hand side): the clay bowl of batter with the copper ladle in it, the shrimp plate,
    # the wooden lid; the basket of herbs in front (lower left of the hero shot)
    box(col, "table-left", -0.95, -0.3, -0.45, 0.5, 0, 0.66, wood)
    cyl(col, "batter-bowl", -0.46, 0.24, 0.66, 0.8, 0.12, bowl_m, 28, r2=0.15)
    cyl(col, "FOOD-bowl-batter", -0.46, 0.24, 0.775, 0.782, 0.135, batter, 28)
    ladle = bpy.data.objects.new("PROP-ladle", None)     # origin = the ladle's bowl; the handle runs along local +Y
    ladle.location = (-0.46, 0.24, 0.8)
    col.objects.link(ladle)
    lb = blob(col, "PROP-ladle-bowl", (0, 0, 0), (0.05, 0.05, 0.028), copper, 14)
    lh = cyl(col, "PROP-ladle-handle", 0, 0, 0, 0.36, 0.006, copper, 10, axis="Y")
    full = blob(col, "FOOD-ladle-full", (0, 0, 0.012), (0.043, 0.043, 0.016), batter, 14)
    full["food"] = 1
    grip_l = bpy.data.objects.new("GRIP-ladle", None)
    grip_l.location = (0, 0.3, 0)
    col.objects.link(grip_l)
    for ob in (lb, lh, full, grip_l):
        ob.parent = ladle
        ob.matrix_parent_inverse = Matrix.Identity(4)
    lh.location = (0, 0.18, 0.02)
    # a stool near the lens with the basket of fresh herbs: the soft green foreground at the lower left of hero_stove
    box(col, "stool", -0.95, -0.61, -0.98, -0.66, 0, 0.5, wood)
    box(col, "basket", -0.93, -0.63, -0.96, -0.68, 0.5, 0.58, basket)
    for i in range(12):
        blob(col, f"herb-{i}", (-0.9 + 0.08 * (i % 4), -0.92 + 0.08 * (i // 4) + 0.01 * math.sin(i * 1.7), 0.62), (0.05, 0.045, 0.035), green, 10)
    cyl(col, "plate", -0.5, -0.12, 0.66, 0.675, 0.11, white, 28)
    for i in range(3):
        sh = shrimp(col, f"FOOD-shrimp-{i}", red, (-0.54 + 0.04 * i, -0.12, 0.69), (math.radians(90), 0, math.radians(30 * i)))
        sh["food"] = 1
    for i in range(6):
        sc_ = cyl(col, f"FOOD-scallion-{i}", -0.46 + 0.02 * (i % 3), -0.18 + 0.02 * (i // 3), 0.675, 0.685, 0.007, scallion, 8)
        sc_["food"] = 1
    # right table: the red chili dipping sauce
    box(col, "table-right", 0.42, 0.95, -0.35, 0.35, 0, 0.66, wood)
    cyl(col, "sauce-bowl", 0.58, -0.2, 0.66, 0.71, 0.06, white, 20, r2=0.07)
    cyl(col, "FOOD-sauce", 0.58, -0.2, 0.7, 0.705, 0.062, sauce, 20)
    lid = bpy.data.objects.new("PROP-lid", None)
    lid.location = (-0.75, 0.3, 0.69)
    col.objects.link(lid)
    ld = cyl(col, "PROP-lid-disc", 0, 0, 0, 0.025, PAN_R + 0.04, wood, 40, r2=PAN_R + 0.01)
    lk = cyl(col, "PROP-lid-knob", 0, 0, 0.025, 0.06, 0.025, beam, 14)
    grip_lid = bpy.data.objects.new("GRIP-lid", None)
    grip_lid.location = (0, 0, 0.065)
    col.objects.link(grip_lid)
    for ob in (ld, lk, grip_lid):
        ob.parent = lid
        ob.matrix_parent_inverse = Matrix.Identity(4)
    # lights: the key (afternoon sun through the left window), the stove fire, a weak cool fill, a warm chin bounce
    key = bpy.data.objects.new("light-key", bpy.data.lights.new("light-key", "SUN"))
    key.data.energy, key.data.color, key.data.angle = 6.0, (1.0, 0.82, 0.6), math.radians(3)
    to_light = Vector((-1.0, -0.12, 0.45)).normalized()
    key.rotation_mode = "QUATERNION"
    key.rotation_quaternion = to_light.to_track_quat("Z", "Y")
    key["key_light"] = 1
    col.objects.link(key)
    light(col, "light-fire", "POINT", (PAN.x, PAN.y, PAN_Z - 0.05), "#ff7a2a", 22, 0.15)
    light(col, "light-fire-mouth", "POINT", (0.0, PAN.y - 0.45, 0.28), "#ff7a2a", 8, 0.1)
    f = light(col, "light-fill", "AREA", (1.6, -1.6, 1.7), "#a8bcdc", 110, 1.4)
    aim(f, (0, 0.3, 1.0))
    ch = light(col, "light-cheek", "POINT", (0.05, 0.25, 1.05), "#ff9a50", 0.0, 0.12)   # q04: fire glow on the cook's chin
    ch["cheek"] = 1
    # the cook stands behind the stove, facing the audience (MARK +Y = facing: turned 180 degrees to face -Y)
    m = bpy.data.objects.new("MARK-cook", None)
    m.location = (0.0, 0.5, 0)
    m.rotation_euler = (0.0, 0.0, math.pi)
    sc.collection.objects.link(m)
    cams = bpy.data.collections.new("Cams")
    sc.collection.children.link(cams)
    # hero_stove: 3/4 mid shot, 52 deg, from a little below (-5 deg), the herb basket at the lower left of the frame
    pos, look, fov = camkit.char_cam((0.0, 0.3, 0.98), 1.1, 1.2, ASPECT, yaw=-26.0, pitch=-5.0, fov=52.0)
    camkit.make_cam(bpy, cams, "hero_stove", pos, look, fov, chars=True, push=0.03, side=0.0, subject=((0.0, 0.3, 0.98), 1.1, 1.2))
    # pan_macro: into the pan at 35 deg, 35 deg lens, locked (the storyboard marks the shot static)
    # seen from the cook's side (yaw 160: the cook is not in this shot), so the ladle comes in from the upper right
    pos, look = camkit.frame((PAN.x, PAN.y, PAN_Z + 0.02), 0.42, 0.42, camkit.dir_of(160.0, 42.0), ASPECT, 35.0, 0.95)
    camkit.make_cam(bpy, cams, "pan_macro", pos, look, 35.0, chars=False, push=0.0, side=0.0)
    # pan_top: from above at 65 deg, 42 deg lens; the cook's hands and arms (3D rig) work in the frame, the head is off
    # from the cook's right side (yaw -100), high: the cook's arms reach in over the pan, the body stays at the frame
    # edge (the head card is off in this shot)
    pos, look = camkit.frame((PAN.x, PAN.y + 0.02, PAN_Z + 0.03), 0.52, 0.52, camkit.dir_of(-100.0, 68.0), ASPECT, 42.0, 1.0)
    camkit.make_cam(bpy, cams, "pan_top", pos, look, 42.0, chars=True, push=0.04, side=0.0)
    # chef_react: face and chest, 3/4, 45 deg, the kitchen behind soft at f/4
    pos, look, fov = camkit.char_cam((0.0, 0.5, 1.4), 0.8, 0.85, ASPECT, yaw=-14.0, pitch=3.0, fov=45.0)
    camkit.make_cam(bpy, cams, "chef_react", pos, look, fov, chars=True, push=0.03, side=0.0, fstop=4.0)
    sc.camera = bpy.data.objects["CAM-hero_stove"]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("[set] kitchen_banhxeo ->", OUT, flush=True)


main()
