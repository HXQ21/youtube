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
STREAM_PTS = 7                      # points of the batter stream (a POLY curve keyed by the set)
EXPOSURE = 0.75                     # spec v2 V06: mean brightness 0.44-0.52 (was 0.45 for a dark room)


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


def shrimp(col, name, m_orange, m_pale, loc, yaw):
    """(spec v2 V06, B3) a curled shrimp lying in the XY plane: a body that tapers from the head to the tail along a 220
    deg arc, orange and pale bands every segment, and a small fanned tail (was: a red half torus, '3 pills')"""
    me = bpy.data.meshes.new(name)
    verts, faces, mats = [], [], []
    seg, ring, R = 16, 10, 0.024
    for j in range(seg + 1):
        t = j / seg
        a = math.radians(-20 + 220 * t)
        r = 0.0115 * (1 - 0.62 * t) + 0.0012
        c = Vector((R * math.cos(a), R * math.sin(a), 0.0))
        tang = Vector((-math.sin(a), math.cos(a), 0.0))
        nrm = Vector((math.cos(a), math.sin(a), 0.0))
        for k in range(ring):
            q = 2 * math.pi * k / ring
            verts.append(c + nrm * (r * math.cos(q)) + Vector((0, 0, r * 0.85 * math.sin(q) + r * 0.8)))
    for j in range(seg):
        for k in range(ring):
            faces.append((j * ring + k, j * ring + (k + 1) % ring, (j + 1) * ring + (k + 1) % ring, (j + 1) * ring + k))
            mats.append(0 if j % 2 == 0 else 1)
    # the tail fan: three flat leaves at the thin end
    end = Vector((R * math.cos(math.radians(200)), R * math.sin(math.radians(200)), 0.003))
    for d in (-35, 0, 35):
        a = math.radians(200 + 90 + d)
        tip = end + Vector((0.014 * math.cos(a), 0.014 * math.sin(a), 0.0))
        side = Vector((-math.sin(a), math.cos(a), 0.0)) * 0.004
        k0 = len(verts)
        verts += [end, tip + side, tip - side]
        faces.append((k0, k0 + 1, k0 + 2))
        mats.append(0)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(m_orange)
    me.materials.append(m_pale)
    for poly, mi in zip(me.polygons, mats):
        poly.material_index = mi
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location, ob.rotation_euler = loc, (0.0, 0.0, yaw)
    return ob


def mottle(m, hex2, scale=3.0, amount=0.55):
    """old lime plaster: the base colour mottled with a second tone by a soft noise"""
    from kit import hex_lin
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    base = tuple(b.inputs["Base Color"].default_value)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, 5.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.35, base
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.35 + 0.3 / max(0.1, amount), hex_lin(hex2)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def steam_mat():
    """(spec v2 V06, B2) soft steam: no hard egg outline. Alpha = drifting noise (4D, W keyed per frame by the set) x a
    facing falloff squared (the rim of the blob fades to nothing) x a fade toward the top, at most STEAM_ALPHA"""
    m = bpy.data.materials.new("kb_steam")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.name = "steam_noise"
    nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 4.5, 4.0, 0.55
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.38, (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.72, (1, 1, 1, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Facing"], inv.inputs[1])
    sq = nt.nodes.new("ShaderNodeMath")
    sq.operation = "POWER"
    sq.inputs[1].default_value = 2.0
    nt.links.new(inv.outputs[0], sq.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    top = nt.nodes.new("ShaderNodeMapRange")
    top.inputs[1].default_value, top.inputs[2].default_value, top.inputs[3].default_value, top.inputs[4].default_value = 0.35, 1.0, 1.0, 0.0
    nt.links.new(sep.outputs["Z"], top.inputs[0])
    a1 = nt.nodes.new("ShaderNodeMath")
    a1.operation = "MULTIPLY"
    nt.links.new(ramp.outputs["Color"], a1.inputs[0])
    nt.links.new(sq.outputs[0], a1.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = "MULTIPLY"
    nt.links.new(a1.outputs[0], a2.inputs[0])
    nt.links.new(top.outputs[0], a2.inputs[1])
    a3 = nt.nodes.new("ShaderNodeMath")
    a3.operation = "MULTIPLY"
    a3.inputs[1].default_value = STEAM_ALPHA
    nt.links.new(a2.outputs[0], a3.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.98, 0.95, 1), 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a3.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


STEAM_ALPHA = 0.32
BATTER_HEX = "#e5b524"        # warm fresh turmeric yellow (the user's colour, 2026-11-30): the colour ON SCREEN
# the afternoon sun + fill give the pan ~4x the light of a plain white surface: an albedo of #e5b524 itself rendered
# a clipped cream (254,222,185) in q02. The batter's albedo is the target colour x BATTER_GAIN (linear), so it reads
# as #e5b524 after the light (measured in the render, tests: docs/kiem-thu-spec/v2/review-1130)
BATTER_GAIN = 0.22
BATTER_SPEC = 0.15           # Principled specular level of the batter (0.5 default)
LACE_HEX = "#d68b28"          # the crisp outer lace, on screen
LACE_GAIN = 0.09              # its own light gain: at the batter's 0.22 the lace (lit more in the q03 top view) read (251,160,69)


def _gain_hex(hexc, k):
    lin = [((int(hexc[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5)]
    srgb = [1.055 * (c * k) ** (1 / 2.4) - 0.055 if c * k > 0.0031308 else 12.92 * c * k for c in lin]
    return "#" + "".join("%02x" % max(0, min(255, round(c * 255))) for c in srgb)
FILL_HEX = "#fff6ea"          # warm neutral fill light
PAN_RISE_FOV = 55.0           # (was 45) the rise passes ~1 m from the head: wider so the toque is not cut on the way in
PAN_RISE_AIM = 0.17           # metres the pan_rise camera's aim is raised (headroom for the toque, 2026-11-30)
SHAFT_NEAR_M = (1.8, 3.2)       # the sun shaft is gone nearer than 1.8 m to the lens, full from 3.2 m (was 1.2-2.6: its
                                # straight edge still crossed the q04 face half-faded, 2026-11-30 review: no straight cut)


def sun_shaft(col, d, wy, wz, length=2.6):
    """(spec v2 V06, B3; RicksClips "Prisoner" 0:00) a soft wedge of sunlight from the window along the light's path d:
    warm emission at 6-9 % opacity, fading toward its far end and its bottom; named haze (no ink, no shadow, seen through)"""
    me = bpy.data.meshes.new("haze-sunshaft")
    x = -1.6
    near = [Vector((x, wy[0], wz[0])), Vector((x, wy[1], wz[0])), Vector((x, wy[1], wz[1])), Vector((x, wy[0], wz[1]))]
    far = [v + d * length for v in near]
    me.from_pydata([tuple(v) for v in near + far], [], [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
    m = bpy.data.materials.new("kb_sunshaft")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    fade = nt.nodes.new("ShaderNodeMapRange")          # along +X (away from the window): 1 -> 0.25
    fade.inputs[1].default_value, fade.inputs[2].default_value, fade.inputs[3].default_value, fade.inputs[4].default_value = 0.0, 1.0, 1.0, 0.25
    nt.links.new(sep.outputs["X"], fade.inputs[0])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.4
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs["Fresnel"], inv.inputs[1])
    a = nt.nodes.new("ShaderNodeMath")
    a.operation = "MULTIPLY"
    nt.links.new(fade.outputs[0], a.inputs[0])
    nt.links.new(inv.outputs[0], a.inputs[1])
    # fades out where the wedge's surface is near the lens: in a close-up the wedge passes between the camera and the
    # cook, and its 9 % x 2.5 glow lifted the ink of the face to ~50 % grey (QA zoom 2, frame 270: moustache rgb 128,109,88
    # instead of #2b2524). Wide shots, where the shaft lies on the far wall, keep it.
    cd = nt.nodes.new("ShaderNodeCameraData")
    near = nt.nodes.new("ShaderNodeMapRange")
    near.inputs[1].default_value, near.inputs[2].default_value = SHAFT_NEAR_M
    near.inputs[3].default_value, near.inputs[4].default_value = 0.0, 1.0
    nt.links.new(cd.outputs["View Distance"], near.inputs[0])
    an = nt.nodes.new("ShaderNodeMath")
    an.operation = "MULTIPLY"
    nt.links.new(a.outputs[0], an.inputs[0])
    nt.links.new(near.outputs[0], an.inputs[1])
    a2 = nt.nodes.new("ShaderNodeMath")
    a2.operation = "MULTIPLY"
    a2.inputs[1].default_value = 0.09
    nt.links.new(an.outputs[0], a2.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    # strength 2.5: at 1.0 a 9 % layer only added ~0.04 over the cream wall and the shaft could not be seen
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.82, 0.58, 1), 2.5
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a2.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    # DITHERED, not BLENDED (2026-11-30 review: the background flickered): a blended closed box is sorted against the
    # other blended surfaces (steam) by distance, and as the camera moved that order flipped from frame to frame, so
    # the whole wedge of light jumped between two levels; dithered transparency needs no sorting and settles over the
    # render samples
    m.surface_render_method = "DITHERED"
    m.use_backface_culling = False
    me.materials.append(m)
    ob = bpy.data.objects.new(me.name, me)
    col.objects.link(ob)
    ob.visible_shadow = False
    ob["no_look_hull"] = 1
    return ob


def leaf_mesh(name, length, width, curl, seg=8):
    """one leaf of lettuce / mustard greens: a strip along +X that widens and curls up (z = curl x^2)"""
    me = bpy.data.meshes.new(name)
    v, f = [], []
    for j in range(seg + 1):
        t = j / seg
        x = length * t
        w = width * math.sin(math.pi * min(1.0, t * 1.08)) ** 0.7 + 0.002
        z = curl * x * x + 0.012 * math.sin(math.pi * t)
        v += [(x, -w, z + 0.004 * math.sin(7 * t)), (x, 0.0, z - 0.004), (x, w, z + 0.004 * math.cos(7 * t))]
    for j in range(seg):
        a, b = 3 * j, 3 * (j + 1)
        f += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
    me.from_pydata(v, [], f)
    for poly in me.polygons:
        poly.use_smooth = True
    return me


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
    sc.view_settings.exposure = EXPOSURE        # spec v2 V06: a warm lit room, mean 0.44-0.52 (guide_check)
    sc.world = w
    col = bpy.data.collections.new("Set")
    sc.collection.children.link(col)

    # spec v2 V06 (B3): old cream lime plaster (mottled) against dark wooden beams and the black iron pan, an earth floor
    earth = mat("kb_earth", "#7a5c40", 0.9)
    wallm = mottle(mat("kb_wall", "#b99b78", 0.9), "#a88a68", 2.2)
    wall_left = mottle(mat("kb_wall_left", "#a88a68", 0.9), "#b99b78", 2.6)
    beam = mat("kb_beam", "#462f20", 0.8)
    clay = mat("kb_clay", "#a2603a", 0.85)
    wood = mat("kb_wood", "#7a4e2e", 0.75)
    iron = mat("kb_iron", "#141315", 0.3, 0.7)      # black cast iron, glossy with oil
    oil = mat("kb_oil", "#24190e", 0.06)
    # turmeric yellow, deep and rough: with the window sun really in (V06) a lighter batter went pale peach and the whole
    # disc read as one specular blob (check D5: 39 % of the food area). #966008 still rendered salmon (255,187,128) in
    # q02: the red channel clipped and PBR Neutral washed it out. 2026-11-30 review: the user's turmeric #e5b524
    batter = mat("kb_batter", _gain_hex(BATTER_HEX, BATTER_GAIN), 0.75)
    # a matte batter: its own wide sheen (the big fill + the sun) added a flat white over the whole disc and washed the
    # turmeric out (median (246,198,118) whatever the albedo); the glistening is the FOOD-shine oil dots' job (check D5)
    bsdf = next((n for n in batter.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None and "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = BATTER_SPEC
    # the bubble holes a deeper golden than the batter (with the batter's light gain: #9a6a12 itself read as pink dots)
    hole = mat("kb_hole", _gain_hex("#b07a10", BATTER_GAIN), 0.5)
    # golden-brown crisp lace: the user's #d68b28 ON SCREEN (review 3; #b8701f read orange-pink at 0:05-0:07), with the
    # batter's light gain and a matte finish
    lace = mat("kb_lace", _gain_hex(LACE_HEX, LACE_GAIN), 0.75)
    lb = next((n for n in lace.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if lb is not None and "Specular IOR Level" in lb.inputs:
        lb.inputs["Specular IOR Level"].default_value = BATTER_SPEC
    rim = mat("kb_rim", "#e6d3a2", 0.6)              # the edge setting opaque cream-white
    copper = mat("kb_copper", "#b4693a", 0.3, 0.85)
    red = mat("kb_shrimp", "#ec6a2c", 0.4)
    pale = mat("kb_shrimp_pale", "#f6c7a0", 0.45)
    sauce = mat("kb_sauce", "#c8321a", 0.15)
    green = mat("kb_green", "#3f9a46", 0.6)
    green_lt = mat("kb_green_lt", "#7cc25a", 0.6)
    ember = mat("kb_ember", "#ff5a1e", 0.5, emit="#ff6a28", strength=6.0)
    scallion = mat("kb_scallion", "#69c45a", 0.5)
    basket = mat("kb_basket", "#9a7046", 0.8)
    bowl_m = mat("kb_bowl", "#8c4f2e", 0.7)          # glazed clay bowl
    white = mat("kb_white", "#f2efe6", 0.4)
    fire = mat("kb_fire", "#ff8a3c", 0.5, emit="#ff8a3c", strength=3.0)
    window_glass = mat("kb_window_glass", "#ffd9a0", 0.5, emit="#ffd9a0", strength=6.0)
    steam = steam_mat()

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
        box(col, "wall-left", -1.65, -1.55, y0, y1, z0, z1, wall_left, 0)
    glass = box(col, "window_glass", -1.66, -1.65, WY0, WY1, WZ0, WZ1, window_glass, 0)
    # the glow of the window must not block the sun it stands for (2026-11-29, spec v2 V01/V06: an opaque shadow-casting
    # glass kept the key light out of the whole room, so the cook was lit only by the fill from the right, the wrong side,
    # and the frame averaged 0.31-0.34)
    (glass or bpy.data.objects["window_glass"]).visible_shadow = False
    for k in range(5):                                   # wooden bars in the window (their shadows stripe the light)
        y = WY0 + (WY1 - WY0) * (k + 1) / 6
        box(col, f"window-bar-{k}", -1.62, -1.56, y - 0.02, y + 0.02, WZ0, WZ1, beam, 0)
    # the clay stove, its fire mouth, the black pan on top
    cyl(col, "stove", PAN.x, PAN.y, 0, PAN_Z, 0.27, clay, 32, r2=0.23)
    box(col, "stove-mouth", -0.1, 0.1, PAN.y - 0.28, PAN.y - 0.2, 0.18, 0.36, beam, 0)
    box(col, "fire-mouth-glow", -0.08, 0.08, PAN.y - 0.285, PAN.y - 0.25, 0.2, 0.32, fire, 0)
    cyl(col, "fire-under-pan", PAN.x, PAN.y, PAN_Z - 0.012, PAN_Z - 0.004, 0.17, fire, 24)
    # (spec v2 V06, B3) a Southern clay stove, not a barrel: a raised lip round the mouth, three trivet lugs the pan sits
    # on, an ash hole at the foot, firewood poking out of the fire mouth with glowing embers inside
    clay_dk = mat("kb_clay_dark", "#7d4527", 0.85)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.225, minor_radius=0.022, major_segments=40, minor_segments=10, location=(PAN.x, PAN.y, PAN_Z - 0.008))
    lip = bpy.context.active_object
    lip.name = "stove-lip"
    lip.data.materials.append(clay_dk)
    for c in lip.users_collection:
        c.objects.unlink(lip)
    col.objects.link(lip)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        x, y = PAN.x + 0.205 * math.cos(a), PAN.y + 0.205 * math.sin(a)
        box(col, f"stove-trivet-{k}", x - 0.025, x + 0.025, y - 0.025, y + 0.025, PAN_Z - 0.01, PAN_Z + 0.012, clay_dk)
    box(col, "stove-ash-hole", -0.07, 0.07, PAN.y - 0.265, PAN.y - 0.22, 0.03, 0.1, beam, 0)
    for k, (dx, ang) in enumerate(((-0.045, -8), (0.0, 3), (0.05, 10))):
        lg = cyl(col, f"firewood-{k}", PAN.x + dx, PAN.y - 0.33, 0.0, 0.34, 0.018, wood, 10, axis="Y")
        lg.location = (PAN.x + dx, PAN.y - 0.31, 0.23 + 0.01 * k)
        lg.rotation_euler = (math.radians(90 - 6), 0.0, math.radians(ang))     # lying along Y, poking out of the mouth
    for k in range(5):
        e = blob(col, f"ember-{k}", (PAN.x - 0.05 + 0.025 * k, PAN.y - 0.2, 0.205 + 0.01 * (k % 2)), (0.03, 0.03, 0.018), ember, 8)
        e.visible_shadow = False
    # a soft dark contact patch on the earth round the foot of the stove (C5: the stove sits on the floor)
    cs = bpy.data.materials.new("kb_contact_shadow")
    cs.use_nodes = True
    nt = cs.node_tree
    nt.nodes.clear()
    tcc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    nt.links.new(tcc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
    am = nt.nodes.new("ShaderNodeMath")
    am.operation, am.inputs[1].default_value = "MULTIPLY", 0.75
    nt.links.new(grad.outputs["Fac"], am.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    dk = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dk.inputs["Color"].default_value = (0.02, 0.012, 0.008, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(am.outputs[0], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(dk.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    cs.surface_render_method = "BLENDED"
    cme = bpy.data.meshes.new("stove-contact-shadow")
    R = 0.48
    cme.from_pydata([(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)], [], [(0, 1, 2, 3)])
    cme.materials.append(cs)
    cso = bpy.data.objects.new("stove-contact-shadow", cme)
    col.objects.link(cso)
    cso.location = (PAN.x, PAN.y, 0.002)
    cso.visible_shadow = False
    cso["no_look_hull"], cso["no_freestyle"] = 1, 1
    # and where the heavy pan sits on the stove: a soft dark ring on the stove's lip right round the pan wall (C5)
    rme = bpy.data.meshes.new("pan-contact-shadow")
    seg, r0, r1 = 64, PAN_R + 0.025, 0.247
    rme.from_pydata([(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), 0.0) for r in (r0, r1) for i in range(seg)], [],
                    [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)])
    uvl = rme.uv_layers.new(name="UVMap")
    for poly in rme.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = (0.0 if rme.loops[li].vertex_index < seg else 1.0, 0.5)
    rs = bpy.data.materials.new("kb_pan_contact")
    rs.use_nodes = True
    nt = rs.node_tree
    nt.nodes.clear()
    tcr = nt.nodes.new("ShaderNodeTexCoord")
    sepr = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tcr.outputs["UV"], sepr.inputs[0])
    fall = nt.nodes.new("ShaderNodeMapRange")
    fall.inputs[3].default_value, fall.inputs[4].default_value = 0.7, 0.0
    nt.links.new(sepr.outputs["X"], fall.inputs[0])
    trr = nt.nodes.new("ShaderNodeBsdfTransparent")
    dkr = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dkr.inputs["Color"].default_value = (0.015, 0.008, 0.005, 1)
    mxr = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fall.outputs[0], mxr.inputs["Fac"])
    nt.links.new(trr.outputs[0], mxr.inputs[1])
    nt.links.new(dkr.outputs[0], mxr.inputs[2])
    nt.links.new(mxr.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    rs.surface_render_method = "BLENDED"
    rme.materials.append(rs)
    pco = bpy.data.objects.new("pan-contact-shadow", rme)
    col.objects.link(pco)
    pco.location = (PAN.x, PAN.y, PAN_Z + 0.0145)
    pco.visible_shadow = False
    pco["no_look_hull"], pco["no_freestyle"] = 1, 1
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
    # glistening dots of hot oil on the frying batter (food shine: RicksClips food close-ups; check D5 0.2-30 % of the dish)
    shine = mat("kb_oil_shine", "#fff4dc", 0.08, emit="#fff4dc", strength=3.0)
    for name, me, m, z in (("FOOD-holes", holes_mesh("FOOD-holes"), hole, 0.0205), ("FOOD-shine", holes_mesh("FOOD-shine", n=110, rmax=0.15, seed=19), shine, 0.0207), ("FOOD-rim", ring_mesh("FOOD-rim", PAN_R - 0.045, PAN_R - 0.02), rim, 0.021),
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
    # the stream of batter (spec v2 V06, B1): a thin curve from the LADLE-LIP (an empty on the ladle, moved to the lowest
    # point of the bowl's rim every frame by the set) down to the pan, 10 mm thick at the lip and 6 mm at the pan, with a
    # small round pool where it lands; the set keys its three points every frame
    cu = bpy.data.curves.new("FOOD-stream", "CURVE")
    # POLY, not Bezier: the set keys every point's position each frame; Bezier handles are not keyed with them and
    # folded the stream into a Z mid-pour (2026-11-29 render)
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", 0.005, 4
    sp_ = cu.splines.new("POLY")
    sp_.points.add(STREAM_PTS - 1)
    for k, pt in enumerate(sp_.points):
        pt.co = (0.0, 0.0, -0.02 * k, 1.0)
        pt.radius = 1.0 - 0.4 * k / (STREAM_PTS - 1)          # 10 mm at the lip, 6 mm at the pan
    cu.materials.append(batter)
    st = bpy.data.objects.new("FOOD-stream", cu)
    col.objects.link(st)
    st["food"], st["no_look_hull"], st["no_freestyle"] = 1, 1, 1
    pool = blob(col, "FOOD-stream-pool", (0, 0, 0), (0.03, 0.03, 0.004), batter, 16)
    pool["food"], pool["no_look_hull"] = 1, 1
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
    lip_e = bpy.data.objects.new("LADLE-LIP", None)      # the pouring lip: keyed to the bowl rim's lowest point (set)
    lip_e.empty_display_size = 0.01
    lip_e.location = (-0.048, 0.0, 0.012)
    col.objects.link(lip_e)
    for ob in (lb, lh, full, grip_l, lip_e):
        ob.parent = ladle
        ob.matrix_parent_inverse = Matrix.Identity(4)
    lh.location = (0, 0.18, 0.02)
    # a stool near the lens with the basket of fresh herbs: the soft green foreground at the lower left of hero_stove
    box(col, "stool", -0.95, -0.61, -0.98, -0.66, 0, 0.5, wood)
    # (spec v2 V06, B3) a round woven bamboo basket with a rolled rim, heaped with leaves of lettuce and mustard greens in
    # two greens at several heights (was: 12 green balls in a 4 x 3 grid)
    bc = Vector((-0.78, -0.82, 0.5))
    cyl(col, "basket", bc.x, bc.y, 0.5, 0.6, 0.15, basket, 32, r2=0.19)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.19, minor_radius=0.012, major_segments=40, minor_segments=8, location=(bc.x, bc.y, 0.6))
    rimb = bpy.context.active_object
    rimb.name = "basket-rim"
    rimb.data.materials.append(basket)
    for c in rimb.users_collection:
        c.objects.unlink(rimb)
    col.objects.link(rimb)
    for k in range(18):                               # the weave: darker slats round the side
        a = 2 * math.pi * k / 18
        sl = box(col, f"basket-slat-{k}", -0.006, 0.006, -0.002, 0.002, 0.0, 0.1, beam)
        sl.location = (bc.x + 0.172 * math.cos(a), bc.y + 0.172 * math.sin(a), 0.5)
        sl.rotation_euler = (0.0, 0.0, a + math.pi / 2)
    import random
    rnd = random.Random(5)
    for i in range(26):
        a = rnd.random() * 2 * math.pi
        r = 0.11 * math.sqrt(rnd.random())
        lf = link(col, f"herb-{i}", leaf_mesh(f"herb-{i}", rnd.uniform(0.11, 0.17), rnd.uniform(0.03, 0.045), rnd.uniform(1.5, 3.5)), green if i % 3 else green_lt)
        lf.location = (bc.x + r * math.cos(a), bc.y + r * math.sin(a), 0.58 + rnd.uniform(0.0, 0.05))
        lf.rotation_euler = (0.0, -math.radians(rnd.uniform(35, 70)), a + math.radians(rnd.uniform(-25, 25)))
    cyl(col, "plate", -0.5, -0.12, 0.66, 0.675, 0.11, white, 28)
    for i in range(3):
        sh = shrimp(col, f"FOOD-shrimp-{i}", red, pale, (-0.54 + 0.04 * i, -0.12, 0.676), math.radians(40 * i))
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
    # 3.5 (was 6.0 while the window glass blocked it: never seen; with the sun really in, 6 burnt the batter pink, 2026-11-29)
    key.data.energy, key.data.color, key.data.angle = 3.5, (1.0, 0.82, 0.6), math.radians(3)
    to_light = Vector((-1.0, -0.12, 0.45)).normalized()
    key.rotation_mode = "QUATERNION"
    key.rotation_quaternion = to_light.to_track_quat("Z", "Y")
    key["key_light"] = 1
    col.objects.link(key)
    sun_shaft(col, -to_light, (WY0 + 0.15, WY1 - 0.15), (WZ0 + 0.05, WZ1 - 0.1))
    light(col, "light-fire", "POINT", (PAN.x, PAN.y, PAN_Z - 0.05), "#ff7a2a", 22, 0.15)
    light(col, "light-fire-mouth", "POINT", (0.0, PAN.y - 0.45, 0.28), "#ff7a2a", 8, 0.1)
    # a cool fill from the right-front: warm (window, fire) against cool (shade) (spec v2 V06)
    # (2026-11-30 review) a warm neutral fill: the cool #9cb6e2 turned the white head lilac in q04
    f = light(col, "light-fill", "AREA", (1.6, -1.6, 1.7), FILL_HEX, 120, 1.6)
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
    # margin 1.58 (was 0.95): with noFit (spec v2 V04) nothing dollies it back any more, so the CAM itself frames the
    # pan rim at ~70 % of the frame width (measured: 0.95 put the rim at 119 %, fit_shots used to back it off to ~55 %)
    pos, look = camkit.frame((PAN.x, PAN.y, PAN_Z + 0.02), 0.42, 0.42, camkit.dir_of(160.0, 42.0), ASPECT, 35.0, 1.58)
    camkit.make_cam(bpy, cams, "pan_macro", pos, look, 35.0, chars=False, push=0.0, side=0.0)
    # pan_top: from above at 65 deg, 42 deg lens; the cook's hands and arms (3D rig) work in the frame, the head is off
    # from the cook's right side (yaw -100), high: the cook's arms reach in over the pan, the body stays at the frame
    # edge (the head card is off in this shot)
    pos, look = camkit.frame((PAN.x, PAN.y + 0.02, PAN_Z + 0.03), 0.52, 0.52, camkit.dir_of(-100.0, 68.0), ASPECT, 42.0, 1.0)
    camkit.make_cam(bpy, cams, "pan_top", pos, look, 42.0, chars=True, push=0.04, side=0.0)
    # pan_rise (spec v2.1, the q03 -> q04 orbit glide): halfway round the cook between pan_top and chef_react, risen to
    # the chest: q03 flies here round the cook after the shrimp land, q04 glides on from here to chef_react
    # (2026-11-30 review) the toque touched the top edge at the end of the rise: the camera stays where it was (moving the
    # box raised the path past the head; a farther box put the lens inside the wall, q03 is noFit) and only its aim
    # rises PAN_RISE_AIM, tilting the view up a little so the toque keeps >= 6 % of headroom
    pos, look, fov = camkit.char_cam((0.0, 0.32, 1.12), 0.95, 1.05, ASPECT, yaw=-40.0, pitch=16.0, fov=45.0)
    look = Vector(look) + Vector((0.0, 0.0, PAN_RISE_AIM))
    fov = PAN_RISE_FOV        # a wider lens from the same place: the head that passes close on the rise fits the frame
    camkit.make_cam(bpy, cams, "pan_rise", pos, look, fov, chars=True, push=0.0, side=0.0)
    # chef_react: face and chest, 3/4, 45 deg, the kitchen behind soft at f/4
    pos, look, fov = camkit.char_cam((0.0, 0.5, 1.4), 0.8, 0.85, ASPECT, yaw=-14.0, pitch=3.0, fov=45.0)
    camkit.make_cam(bpy, cams, "chef_react", pos, look, fov, chars=True, push=0.03, side=0.0, fstop=4.0)
    sc.camera = bpy.data.objects["CAM-hero_stove"]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print("[set] kitchen_banhxeo ->", OUT, flush=True)


main()
