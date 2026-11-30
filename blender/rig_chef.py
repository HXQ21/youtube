# The 3D cook (2026-11-29 spec v2 V02; first version spec T09): the production "roundrick" character of
# brand/character/roundrick-reference.jpg as a light stylised 3D body that holds real 3D tools. Self-contained (no rig25):
#   head   a smooth round 3D ball (blender/draw/roundrick.py measurements: r 0.275 m, scale 1.05 / 0.97 / 0.97), clean
#          white #faf9f6, 2-step toon with a cool #ccd6e6 shade that takes real shadows (the hat brim on the forehead),
#          NO ears / nose / blush. The face is a 2D DECAL: a thin shell 2 mm in front of the ball, on the Head bone, with the
#          drawn eyes / brows / mouth / moustache of roundrick.py (layer "face"), so the 10-frame expression change of T08
#          plays on it unchanged. Head accessories on the Head bone: toque (puff on its own Hat_Puff bone), hair curl,
#          non_la, tophat, flatcap.
#   body   ONE smooth pill (round at the shoulders and at the hips, 40 segments, 25 rings), the clothes painted INSIDE its
#          silhouette (shirt, apron bib + straps, neckerchief: a texture made here), skinned to Hips / Chest with a soft
#          blend along the rings (Armature modifier), so it bends at the waist: chest yaw +-35, pitch -10..+28 (lean over
#          the pan), roll +-12, breathing +-2 %. The apron skirt is its own sheet in front of the pill on the Apron_Hem
#          bone; the neckerchief knot sits on the chest with two loose 3D tails (Neck_Tail.R / .L).
#   limbs  thin even ink sticks (#2b2524, r 14.5 mm), small ink mitten hands, legs ending in a short L foot pinned flat
#          to the floor (no slide). Arm IK with a pole target behind and outside each shoulder, so an elbow always folds
#          outward / back and never into the belly; leg IK with the pole in front (knees bend forward).
#   cloth  bake_cloth_followthrough(): the tails, the hat puff and the apron hem follow the body 2-3 frames late (a damped
#          spring on each bone tip), clamped to safe angles (no passing through the body), plus a 1.5 deg breathing sway.
#          No cloth simulation.
#   ink    an inverted-hull "ink_hull" on head, body, hat, hair, knot and tails, keyed per frame to the camera distance by
#          blender/look.py (key_hull_thickness / rig_hulls, ~4.5 px); every part is flagged rig_part so Freestyle stays off.
# Bones and sides (Blender anatomy): the body faces -Y, so index 0 (world -X) is the character's RIGHT side = ".R"
# (UpperArm.R, Forearm.R, IK_Hand.R ...), index 1 (+X) its LEFT side = ".L". blender/sets/*: hand 0 = right hand.
# Learnt from: RicksClips "The Prisoner Who Tunneled Into a Bank" 0:00 (both hands on the tool through the swing), "Why
# the Second Draw Always Wins" 0:04.5 (the crescent shade on the round head), Bookshelf 3:16-4:25 (hidden 3D skeleton
# with IK, real 3D tools, hands exactly on the tool).
import math
import os
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "draw"))
import roundrick as RR        # noqa: E402

INK = RR.INK
# 2-step toon threshold, RELATIVE to the set's key light (2026-11-29 gold render: an absolute 0.42 let the cool fill
# from the right light the whole face too, so the lit side did not follow the window): a surface is "lit" where it gets
# at least TOON_KEY_SHARE of what the key light alone gives a surface facing it. set_key_level() is called by
# blender/shot.py with the key light of the set; KEY_LEVEL_DEFAULT reproduces the old 0.42 threshold.
TOON_KEY_SHARE = 0.72          # the fill of a set may give ~half the key: only the key side reads lit
KEY_LEVEL_DEFAULT = 0.84
HULL_PX = 5.5                 # outline width in px at 1920 high (look.key_hull_thickness): ~ the head card's drawn outline (spec v2.1)
BODY_HULL_GAIN = 1.4          # the body pill's outline x this in px (its minimum far away)
BODY_HULL_M = 0.87 * RR.OL * RR.SU   # ... and never thinner than 87 % of the head card's drawn outline in metres: the card's
                              # line grows in a close-up while a px-constant shell did not (0:08-0:09 read ~40 %, review 3)
NECK_LIT, NECK_DARK = "#d4403a", "#842222"   # the neckerchief: bright red lit -> wine red
HULL_M = 0.004                # the static outline width before look.py keys it per frame
CHEST_MAX = 35.0              # chest yaw from the hips (deg)
PITCH_MIN, PITCH_MAX = -10.0, 28.0
ROLL_MAX = 12.0
ARM_STRETCH = 0.35            # how far IK may stretch an arm bone (share of its length)
DECAL_OUT = 0.002             # the face decal floats this far in front of the head ball
SIDES = ((0, "R"), (1, "L"))  # index 0 = world -X = the character's right
# secondary cloth bones: safe swing ranges (deg) toward the character's front ("fwd") and toward its +X side ("side")
CLOTH = {"Neck_Tail.R": dict(fwd=(-4.0, 35.0), side=(-25.0, 25.0)), "Neck_Tail.L": dict(fwd=(-4.0, 35.0), side=(-25.0, 25.0)),
         "Hat_Puff": dict(fwd=(-10.0, 10.0), side=(-10.0, 10.0)), "Apron_Hem": dict(fwd=(-6.0, 22.0), side=(-8.0, 8.0))}
# the 2D head (spec v2.1 V02b, "cach B" = Bookshelf 2:38-3:09): a flat card that turns about Z to the camera (Z-billboard)
# on a pivot at the head centre, the drawing following the view angle (roundrick view_yaw). CARD_OUT: the card stands
# this far toward the camera from the pivot. The old 3D head ball stays as an invisible HeadShadowProxy on the Head bone
# that only casts the round chin shadow on the chest: its normals point INWARD and its material culls back faces for
# shadows, so only the half of the ball away from the light casts. The card inside the ball is never shaded by it (its
# light comes through the near half), while the chest under the chin is (its light crosses the far half).
CARD_OUT = 0.10
# cloth shader (2026-11-30 review, RicksClips): a SOFT CYLINDER inside the 2D outline: light / key level through a B-spline
# ramp CLOTH_RAMP (x colour: dark edge -> body -> lit side), a soft sheen along the lit edge only (Layer Weight Facing
# mapped SHEEN_FACING, x the lit share, screen-mixed SHEEN_GAIN of SHEEN_COLOUR), and the body's depth (darker just under
# the neck and at the bottom). No specular: nothing reads as plastic.
# (light / key level, x the cloth colour); the 0.42 stop deepens the half-shade a little: the chin shadow on the neck
# and the neckerchief reads darker (2026-11-30 review), the lit side is unchanged
# review 3 (2026-11-30): the set's warm fill lit the shaded side nearly as much as the key, so the pill read flat; the
# ramp now needs more light for full colour (0.85) and goes down to 0.48x, and the lit-edge sheen is stronger
CLOTH_RAMP = ((0.2, 0.48), (0.55, 0.72), (0.85, 1.0), (1.15, 1.1))
CLOTH_RAMP_SPAN = 1.2         # ramp positions are light / key level / this
SHEEN_FACING = (0.45, 0.85)
SHEEN_GAIN, SHEEN_COLOUR = 0.5, "#fffdf5"
CHIN_ARC = 0.30               # the painted chin shadow under the head, darkest (multiply 1 - this)
CHIN_DEPTH = 0.075            # m below the top of the pill at the front, thinner toward the sides
DEPTH_TOP, DEPTH_BOTTOM, DEPTH_MIN = 0.14, 0.12, 0.80      # shares of the body's height, darkest x
SOFT_BAND = 0.07              # (the old 2-tone band, kept for reference)
EDGE_FACING = (0.62, 0.82)
EDGE_GAIN, EDGE_COLOUR = 0.22, "#fff2d6"
INNER_PX = 4                  # inner lines painted in the cloth texture (texels at 2048 wide): ~45 % of the outline
INNER_INK = RR.INNER_INK      # their colour (2026-11-30 review: #292220, a touch softer than the #1e1918 outline)
STITCH = "#fff4d6"            # (review 3) brighter dashed stitching
SPRING = {1: (0.55, 0.4), 2: (0.36, 0.5), 3: (0.24, 0.6)}     # lag frames -> (stiffness, damping keep) of the tip spring
BREATH_DEG, BREATH_FRAMES = 1.5, 96


def _lin(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


SHADE_MUL = tuple(s / h for s, h in zip(_lin(RR.SHADE), _lin(RR.HEAD)))     # the white head's shade ratio, for every colour


# ---------------------------------------------------------------- materials
def _toon(name, hexc=None, img=None):
    """2-step toon: the colour (or texture) lit, or x SHADE_MUL in shade (light after real shadows below TOON_AT)"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(d.outputs[0], s2r.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2r.outputs["Color"], bw.inputs[0])
    lvl = nt.nodes.new("ShaderNodeMath")                 # light / key level: 1 = what the key alone gives
    lvl.name, lvl.operation = "rr_key_level", "DIVIDE"
    lvl.inputs[1].default_value = KEY_LEVEL_DEFAULT
    nt.links.new(bw.outputs[0], lvl.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, SHADE_MUL + (1.0,)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = TOON_KEY_SHARE, (1.0, 1.0, 1.0, 1.0)
    nt.links.new(lvl.outputs[0], ramp.inputs["Fac"])
    m["rr_toon"] = 1
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    if img is not None:
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image, tx.interpolation = img, "Cubic"
        nt.links.new(tx.outputs["Color"], mx.inputs["A"])
    else:
        mx.inputs["A"].default_value = _lin(hexc) + (1.0,)
    nt.links.new(ramp.outputs["Color"], mx.inputs["B"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mx.outputs["Result"], em.inputs["Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = False
    return m


def key_level(light_ob, at=(0.0, 0.0, 1.4)):
    """what the key light alone gives a white diffuse surface facing it at `at` (the value the toon divides by)"""
    if light_ob is None:
        return KEY_LEVEL_DEFAULT
    d = light_ob.data
    if d.type == "SUN":
        e = d.energy
    else:                                                     # point / spot / area: inverse square from the light
        dist = max(0.3, (light_ob.matrix_world.translation - Vector(at)).length)
        e = d.energy / (4.0 * math.pi * dist * dist)
    return max(0.05, e / math.pi * (0.2126 * d.color[0] + 0.7152 * d.color[1] + 0.0722 * d.color[2]))   # luminance, as RGB to BW


def set_key_level(level):
    """every roundrick toon material compares its light with this key level (blender/shot.py, once per segment)"""
    n = 0
    for m in bpy.data.materials:
        if m.get("rr_toon") and m.node_tree and m.node_tree.nodes.get("rr_key_level"):
            m.node_tree.nodes["rr_key_level"].inputs[1].default_value = level
            n += 1
    return n


def _cloth(name, hexc=None, img=None, depth=False, sheen=True):
    """cloth on the pill (2026-11-30 review), all from the set's real lights:
      1 a soft cylinder: light / key level through a B-SPLINE ramp CLOTH_RAMP (0.56x the colour on the dark edge, 1.0x in
        the body, 1.08x on the lit side); no specular, so nothing reads as plastic
      2 a soft sheen along the LIT edge only: Layer Weight Facing mapped SHEEN_FACING (smooth) x the lit share, screen-
        mixed SHEEN_GAIN of SHEEN_COLOUR
      3 real cast shadows (the HeadShadowProxy's chin shadow, the set) through Shader to RGB
      depth: x DEPTH_MIN..1 over the top DEPTH_TOP and bottom DEPTH_BOTTOM of the object's height (the body pill: round
      and heavy under the neckerchief and at the hips)"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    def node(t, **kw):
        n = nt.nodes.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n
    d = node("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = node("ShaderNodeShaderToRGB")
    nt.links.new(d.outputs[0], s2r.inputs[0])
    bw = node("ShaderNodeRGBToBW")
    nt.links.new(s2r.outputs["Color"], bw.inputs[0])
    lvl = node("ShaderNodeMath", name="rr_key_level", operation="DIVIDE")
    lvl.inputs[1].default_value = KEY_LEVEL_DEFAULT
    nt.links.new(bw.outputs[0], lvl.inputs[0])
    # the key level is 1 where the key alone lights the cloth face-on; the ramp runs in fractions of it (ramp x / 1.1)
    lv = node("ShaderNodeMath", operation="DIVIDE")
    lv.inputs[1].default_value = CLOTH_RAMP_SPAN
    nt.links.new(lvl.outputs[0], lv.inputs[0])
    ramp = node("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "B_SPLINE"
    els = ramp.color_ramp.elements
    while len(els) < len(CLOTH_RAMP):
        els.new(0.5)
    for el, (at, k) in zip(els, CLOTH_RAMP):
        el.position, el.color = at / CLOTH_RAMP_SPAN, (k, k, k, 1.0)
    nt.links.new(lv.outputs[0], ramp.inputs["Fac"])
    mx = node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    mx.inputs["Factor"].default_value = 1.0
    if img is not None:
        tx = node("ShaderNodeTexImage", image=img, interpolation="Cubic")
        nt.links.new(tx.outputs["Color"], mx.inputs["A"])
    else:
        mx.inputs["A"].default_value = _lin(hexc) + (1.0,)
    nt.links.new(ramp.outputs["Color"], mx.inputs["B"])
    # tier 2: the lit share (0 in shade -> 1 well lit) x the grazing edge, a soft sheen on the lit edge only
    lit = node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
    lit.inputs[1].default_value, lit.inputs[2].default_value = TOON_KEY_SHARE, TOON_KEY_SHARE + 0.3
    nt.links.new(lvl.outputs[0], lit.inputs[0])
    lw = node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    edge = node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
    edge.inputs[1].default_value, edge.inputs[2].default_value = SHEEN_FACING
    nt.links.new(lw.outputs["Facing"], edge.inputs[0])
    hi = node("ShaderNodeMath", operation="MULTIPLY")
    nt.links.new(lit.outputs[0], hi.inputs[0])
    nt.links.new(edge.outputs[0], hi.inputs[1])
    hg = node("ShaderNodeMath", operation="MULTIPLY")
    hg.inputs[1].default_value = SHEEN_GAIN if sheen else 0.0       # (the small neckerchief knot: no round shine blob)
    nt.links.new(hi.outputs[0], hg.inputs[0])
    add = node("ShaderNodeMix", data_type="RGBA", blend_type="SCREEN")
    nt.links.new(hg.outputs[0], add.inputs["Factor"])
    nt.links.new(mx.outputs["Result"], add.inputs["A"])
    add.inputs["B"].default_value = _lin(SHEEN_COLOUR) + (1.0,)
    res = add.outputs["Result"]
    if depth:                  # tier 4: darker just under the neck and at the bottom (rest-shape height, 0..1)
        tc = node("ShaderNodeTexCoord")
        sz = node("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sz.inputs[0])
        top = node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        top.inputs[1].default_value, top.inputs[2].default_value = 1.0, 1.0 - DEPTH_TOP
        top.inputs[3].default_value, top.inputs[4].default_value = DEPTH_MIN, 1.0
        nt.links.new(sz.outputs["Z"], top.inputs[0])
        bot = node("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP")
        bot.inputs[1].default_value, bot.inputs[2].default_value = 0.0, DEPTH_BOTTOM
        bot.inputs[3].default_value, bot.inputs[4].default_value = DEPTH_MIN, 1.0
        nt.links.new(sz.outputs["Z"], bot.inputs[0])
        dk = node("ShaderNodeMath", operation="MULTIPLY")
        nt.links.new(top.outputs[0], dk.inputs[0])
        nt.links.new(bot.outputs[0], dk.inputs[1])
        dm = node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        dm.inputs["Factor"].default_value = 1.0
        nt.links.new(res, dm.inputs["A"])
        nt.links.new(dk.outputs[0], dm.inputs["B"])
        res = dm.outputs["Result"]
    em = node("ShaderNodeEmission")
    nt.links.new(res, em.inputs["Color"])
    out = node("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    m["rr_toon"] = 1
    m.use_backface_culling = False
    return m


def _flat(name, hexc):
    """unlit colour (the ink sticks: a drawn line, not a surface)"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _lin(hexc) + (1.0,)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def _hull_mat():
    m = bpy.data.materials.get("rr_ink_hull")
    if m is None:
        m = _flat("rr_ink_hull", INK)
        m.use_backface_culling = True
        # the shell wraps the whole head / body: without this its light-facing (culled) side still cast a shadow on
        # the surface inside it, and the head rendered all in shade (2026-11-29 test render)
        if hasattr(m, "use_backface_culling_shadow"):
            m.use_backface_culling_shadow = True
    return m


def _decal_mat(path):
    name = "rr_face_" + os.path.basename(path)
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(path, check_existing=True)
    tx.interpolation, tx.extension = "Cubic", "CLIP"
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tx.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "DITHERED"), ("use_transparent_shadow", True), ("use_backface_culling", True)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


# ---------------------------------------------------------------- meshes
def _mesh(name, verts, faces, smooth=True, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    if uvs is not None:
        uv = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                uv.data[li].uv = uvs(poly, me.loops[li].vertex_index)
    me.update()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    return me


def _ellipsoid(name, c, r, seg=40, rings=20, wobble=None):
    """ellipsoid centre c, radii r; wobble(theta, phi) -> radius factor (pleats)"""
    c = Vector(c)
    verts, faces = [c + Vector((0, 0, -r[2]))], []
    for j in range(1, rings):
        ph = -math.pi / 2 + math.pi * j / rings
        for k in range(seg):
            th = 2 * math.pi * k / seg
            w = wobble(th, ph) if wobble else 1.0
            verts.append(c + Vector((r[0] * w * math.cos(ph) * math.sin(th), -r[1] * w * math.cos(ph) * math.cos(th), r[2] * math.sin(ph))))
    verts.append(c + Vector((0, 0, r[2])))
    top = len(verts) - 1
    idx = lambda j, k: 1 + (j - 1) * seg + k % seg
    for k in range(seg):
        faces.append((0, idx(1, k + 1), idx(1, k)))
        faces.append((top, idx(rings - 1, k), idx(rings - 1, k + 1)))
    for j in range(1, rings - 1):
        for k in range(seg):
            faces.append((idx(j, k), idx(j, k + 1), idx(j + 1, k + 1), idx(j + 1, k)))
    return _mesh(name, verts, faces)


def _tube(name, a, b, r, seg=20):
    """a round stick from a to b with ball ends (20 sides: 10 showed as facets at a 300 % zoom, spec v2.1 QA)"""
    a, b = Vector(a), Vector(b)
    ax = (b - a)
    L = ax.length
    q = Vector((0, 0, 1)).rotation_difference(ax.normalized())
    verts, faces = [], []
    rings = []
    caps = (1, 22.5, 45, 67.5, 90)
    for j, (z, rr) in enumerate([(-r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for t in caps] +
                                [(L + r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for t in reversed(caps)]):
        ring = []
        for k in range(seg):
            th = 2 * math.pi * k / seg
            verts.append(a + q @ Vector((rr * math.cos(th), rr * math.sin(th), z)))
            ring.append(len(verts) - 1)
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(seg):
            faces.append((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    return _mesh(name, verts, faces)


def _pill(name, m, grow=0.0, th_range=None, z_range=None, seg=40, rings=24):
    """the body pill (or an offset sheet of it: th_range / z_range). theta 0 = the front (-Y), + toward +X.
    Returns (mesh, list of (theta, z) per vertex)."""
    z0, z1, a, b = m["body_z0"], m["body_z1"], m["body_a"], m["body_b"]
    full = th_range is None
    zs = [z0 + (z1 - z0) * (0.5 - 0.5 * math.cos(math.pi * i / rings)) for i in range(rings + 1)]
    if z_range:
        zs = [z for z in zs if z_range[0] <= z <= z_range[1]]
        zs = [z_range[0]] + [z for z in zs if z_range[0] < z < z_range[1]] + [z_range[1]]
    ths = [-math.pi + 2 * math.pi * k / seg for k in range(seg)] if full else \
        [th_range[0] + (th_range[1] - th_range[0]) * k / (seg - 1) for k in range(seg)]
    verts, tz = [], []

    def pt(th, z):
        s = RR.body_profile(m, z)
        return Vector(((a * s + grow) * math.sin(th), -(b * s + grow) * math.cos(th), z))
    faces = []
    if full:
        verts.append(Vector((0, 0, z0 - grow)))
        tz.append((0.0, z0))
        for z in zs[1:-1]:
            for th in ths:
                verts.append(pt(th, z))
                tz.append((th, z))
        verts.append(Vector((0, 0, z1 + grow)))
        tz.append((0.0, z1))
        n, top = len(zs) - 2, len(verts) - 1
        idx = lambda j, k: 1 + j * seg + k % seg
        for k in range(seg):
            faces.append((0, idx(0, k + 1), idx(0, k)))
            faces.append((top, idx(n - 1, k), idx(n - 1, k + 1)))
        for j in range(n - 1):
            for k in range(seg):
                faces.append((idx(j, k), idx(j, k + 1), idx(j + 1, k + 1), idx(j + 1, k)))
    else:
        for z in zs:
            for th in ths:
                verts.append(pt(th, z))
                tz.append((th, z))
        for j in range(len(zs) - 1):
            for k in range(seg - 1):
                faces.append((j * seg + k, j * seg + k + 1, (j + 1) * seg + k + 1, (j + 1) * seg + k))
    return verts, faces, tz


# ---------------------------------------------------------------- the clothes texture (painted in theta / z space)
def _erode(mask, r):
    out = mask.copy()
    for _ in range(r):
        n = out.copy()
        n[1:, :] &= out[:-1, :]
        n[:-1, :] &= out[1:, :]
        n &= np.roll(out, 1, axis=1) & np.roll(out, -1, axis=1)
        out = n
    return out


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _rgb(hexc):
    return np.array([int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)], dtype=np.float32)


def _paint(name, W, H, th, z, layers, ink_px=INNER_PX, ss=2, stitch=(), after=(), shade=None):
    """layers: [(mask(th, z) -> bool array, hex colour, ink border True/False)] painted in order on a supersampled grid;
    every bordered region also gets a dashed light stitch line just inside its ink (`stitch` = indices of those layers);
    `after`: [(mask, hex)] painted on top (buttons, highlights). Returns a Blender image W x H"""
    col = np.zeros((H * ss, W * ss, 3), dtype=np.float32)
    ink = np.zeros((H * ss, W * ss), dtype=bool)
    st = np.zeros((H * ss, W * ss), dtype=bool)
    # dashes along any direction: on where (arc length + height) in mm falls in the first 8 of every 14 mm
    dash = ((th * 200.0 + z * 1000.0) % 14.0) < 8.0
    for li, (mask_fn, hexc, border) in enumerate(layers):
        mk = mask_fn(th, z)
        col[mk] = hexc(th[mk], z[mk]) if callable(hexc) else _rgb(hexc)
        if border:
            inner = _erode(mk, ink_px * ss)
            ink |= mk & ~inner
            if li in stitch:
                st |= _erode(mk, (ink_px + 3) * ss) & ~_erode(mk, (ink_px + 6) * ss) & dash
    col[st] = _rgb(STITCH)
    col[ink] = _rgb(INNER_INK)
    for mask_fn, hexc in after:
        col[mask_fn(th, z)] = _rgb(hexc)
    if shade is not None:
        col *= shade(th, z)[..., None]
    small = col.reshape(H, ss, W, ss, 3).mean(axis=(1, 3))
    img = bpy.data.images.get(name) or bpy.data.images.new(name, W, H, alpha=True)
    if tuple(img.size) != (W, H):
        img.scale(W, H)
    rgba = np.concatenate([small, np.ones((H, W, 1), dtype=np.float32)], axis=-1)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    return img


def _grid(W, H, ss, th0, th1, z0, z1):
    u = (np.arange(W * ss) + 0.5) / (W * ss)
    v = (np.arange(H * ss) + 0.5) / (H * ss)
    return np.meshgrid(th0 + (th1 - th0) * u, z0 + (z1 - z0) * v)


def body_texture(o, m, tag):
    """shirt + apron bib + straps + neckerchief on the pill, theta -pi..pi (u 0..1, front at 0.5), z body_z0..z1"""
    W, H, ss = 2048, 1024, 2
    th, z = _grid(W, H, ss, -math.pi, math.pi, m["body_z0"], m["body_z1"])
    wz, bz, z1 = m["waist_z"], m["bib_z"], m["body_z1"]
    shirt = o.get("shirt", "#f4efe2")
    fold = "#%02x%02x%02x" % tuple(int(int(shirt[i:i + 2], 16) * 0.62 + int(INK[i:i + 2], 16) * 0.38) for i in (1, 3, 5))
    layers = [(lambda th, z: np.ones_like(th, dtype=bool), o.get("shirt", "#f4efe2"), False)]
    ap = o.get("apron")
    if ap and o.get("apron_kind") == "waist":
        layers.append((lambda th, z: (z <= wz) & (np.abs(th) <= 1.5), ap, True))
    elif ap:
        def bib(th, z):
            half = 0.62 + (1.25 - 0.62) * _smooth((wz + 0.03 - z) / 0.07)
            return (z <= bz) & (np.abs(th) <= half)

        def straps(th, z):
            out = np.zeros_like(th, dtype=bool)
            for s in (-1, 1):
                t0, t1 = np.array([s * 0.56, bz]), np.array([s * 0.36, z1 - 0.025])
                k = np.clip(((th - t0[0]) * 0.17 * (t1[0] - t0[0]) * 0.17 + (z - t0[1]) * (t1[1] - t0[1])) /
                            (((t1[0] - t0[0]) * 0.17) ** 2 + (t1[1] - t0[1]) ** 2), 0, 1)
                d = np.hypot((th - (t0[0] + k * (t1[0] - t0[0]))) * 0.17, z - (t0[1] + k * (t1[1] - t0[1])))
                out |= d < 0.012
            return out
        layers += [(bib, ap, True), (straps, ap, True)]
    if o.get("neck"):
        zt = z1 - 0.012
        lit, dark = _rgb(NECK_LIT), _rgb(NECK_DARK)

        def neck_col(th, z):        # bright red on the lit (left) side and the top, wine red toward the right and the tip
            k = np.clip(0.5 + th / 1.24 * 0.8 + (zt - z) / 0.12 * 0.35, 0.0, 1.0)[..., None]
            return lit * (1 - k) + dark * k
        layers.append((lambda th, z: (z >= zt - 0.12) & (z <= zt) & (np.abs(th) <= 0.62 * (z - (zt - 0.12)) / 0.12), neck_col, True))
    if o.get("buttons"):
        layers.append((lambda th, z: np.hypot(th * 0.17, (z - bz) % 0.07 - 0.035) < 0.007, o["buttons"], True))
    after = []
    # 1-2 faint folds across the sides at the waist (spec v2.1 1.1.4), thin, in a darker shirt colour
    for k, dz in enumerate((0.035, -0.02)):
        after.append((lambda th, z, dz=dz: (np.abs(th) > 1.3) & (np.abs(th) < 2.0) &
                      (np.abs(z - (wz + dz + 0.008 * np.sin((np.abs(th) - 1.3) * 6.0))) < 0.0011), fold))
    if ap and o.get("apron_kind") != "waist":
        # small round buttons where the straps meet the bib, with a light point
        for sx in (-1, 1):
            c = (sx * 0.55, bz - 0.022)
            # (review 3) bigger, brighter cream-gold buttons with a clear light point
            after.append((lambda th, z, c=c: np.hypot((th - c[0]) * 0.2, z - c[1]) < 0.0098, INK))
            after.append((lambda th, z, c=c: np.hypot((th - c[0]) * 0.2, z - c[1]) < 0.0078, "#f2d27a"))
            after.append((lambda th, z, c=c: np.hypot((th - c[0] + 0.01) * 0.2, z - c[1] - 0.0025) < 0.0026, "#fffbea"))
    stitch = [i for i, (_m, _c, b) in enumerate(layers) if b and _c == ap]

    def chin(th, z):                # (review 3) a soft arc of the head's shadow over the collar and the top of the scarf
        depth = CHIN_DEPTH * np.clip(1.0 - 0.45 * (th / 1.3) ** 2, 0.0, 1.0)
        d = np.clip((z1 - z) / np.maximum(depth, 1e-4), 0.0, 1.0)
        side = _smooth((1.45 - np.abs(th)) / 0.35)
        return 1.0 - CHIN_ARC * (1.0 - _smooth(d)) * side
    return _paint(f"rr_body_{tag}", W, H, th, z, layers, stitch=stitch, after=after, shade=chin)


HEM_TH = 1.2       # the apron skirt sheet spans theta -1.2..1.2 (about 69 deg each side of the front)


def hem_texture(o, m, tag, z_lo, z_hi):
    """the apron skirt: apron colour, ink on both sides and the hem, the front pocket with its hem line"""
    W, H, ss = 1024, 512, 2
    th, z = _grid(W, H, ss, -HEM_TH, HEM_TH, z_lo, z_hi)
    ap = o["apron"]
    h = m["body_z1"] - m["body_z0"]
    pz0, pz1 = m["body_z0"] + 0.2 * h, m["body_z0"] + 0.4 * h
    pw = math.asin(min(0.95, 0.48 * m["body_a"] / m["body_a"] * 0.92))
    edge = 0.012          # the skirt's side edges are inner lines (~2.4 mm), not the silhouette

    def sheet(th, z):
        return np.ones_like(th, dtype=bool)

    def border(th, z):         # ink on the sides and the bottom (the top runs on into the bib)
        return (np.abs(th) > HEM_TH - edge) | (z < z_lo + 0.0028) | ((z > z_hi - 0.0028) if o.get("apron_kind") == "waist" else False)

    def pocket(th, z):
        r = 0.03
        x = np.abs(th) * m["body_a"]
        X, Z = np.maximum(x - (pw * m["body_a"] - r), 0), np.maximum(np.maximum(pz0 + r - z, z - (pz1 - r)), 0)
        return (np.hypot(X, Z) < r) & (z >= pz0) & (z <= pz1) | ((x < pw * m["body_a"] - r) & (z >= pz0) & (z <= pz1))

    def pocket_line(th, z):
        return (np.abs(th) * m["body_a"] < pw * m["body_a"] - 0.01) & (np.abs(z - (pz1 - 0.022)) < 0.0028)
    dark = "#%02x%02x%02x" % tuple(int(int(ap[i:i + 2], 16) * 0.55 + int(INK[i:i + 2], 16) * 0.45) for i in (1, 3, 5))
    def hem_stitch(th, z):     # dashed stitching just inside the sides and the hem
        dash = ((th * 200.0 + z * 1000.0) % 14.0) < 8.0
        sides = (np.abs(th) > HEM_TH - edge - 0.032) & (np.abs(th) < HEM_TH - edge - 0.018)
        hem = (z > z_lo + 0.006) & (z < z_lo + 0.009)
        return (sides | hem) & dash
    layers = [(sheet, ap, False), (pocket, ap, True), (pocket_line, dark, False), (hem_stitch, STITCH, False)]
    img = _paint(f"rr_hem_{tag}", W, H, th, z, layers, stitch=[1])
    px = np.array(img.pixels[:], dtype=np.float32).reshape(H, W, 4)
    thg, zg = _grid(W, H, 1, -HEM_TH, HEM_TH, z_lo, z_hi)
    bm = border(thg, zg)
    px[bm, :3] = np.array([int(INNER_INK[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


# ---------------------------------------------------------------- the rig
class ChefRig:
    """the 3D body of one cook (roundrick). Built at the origin facing -Y in rest pose; placed and posed per frame by
    pose(); cloth follow-through baked by bake_cloth_followthrough() once every frame is posed."""

    def __init__(self, cid, who, v, coll):
        o = RR.outfit(who, v)
        m = RR.metres(o)
        self.cid, self.who, self.v, self.coll, self.o, self.m = cid, who, v, coll, o, m
        self.parts, self.decals, self.head_cards = [], [], []
        self.decal = False                              # (spec v2 V02 decal on a 3D ball, replaced by v2.1 V02b)
        self.billboard = True                           # shot.ChefCast: a 2D head card on a Z-billboard pivot
        tag = f"{who}{v}"
        hz, hr = m["head_z"], m["head_r"]
        self.head_c, self.head_r3 = Vector((0, 0, hz)), Vector((hr * m["head_sx"], hr * 0.97, hr * m["head_sz"]))
        self.head_z, self.crown = hz, m["crown"]
        z0, z1, a, b = m["body_z0"], m["body_z1"], m["body_a"], m["body_b"]
        self.chest_z, self.neck_z = m["waist_z"], z1 - 0.02
        prof = lambda z: RR.body_profile(m, z)
        sh_s = prof(m["sh_z"])
        self.sh = [Vector((-(a * sh_s - 0.006), 0.0, m["sh_z"])), Vector((a * sh_s - 0.006, 0.0, m["sh_z"]))]
        self.rest = [Vector((-(a + 0.07), -0.02, z0 + 0.15)), Vector((a + 0.07, -0.02, z0 + 0.15))]
        self.elbow = [(self.sh[i] + self.rest[i]) / 2 + Vector(((-1, 1)[i] * 0.025, 0.05, 0.0)) for i in (0, 1)]
        self.hip = [Vector((-m["leg_x"], 0.0, m["hip_z"] + 0.04)), Vector((m["leg_x"], 0.0, m["hip_z"] + 0.04))]
        self.ankle = [Vector((-m["leg_x"] - 0.003, 0.0, 0.03)), Vector((m["leg_x"] + 0.003, 0.0, 0.03))]
        self.knee = [(self.hip[i] + self.ankle[i]) / 2 + Vector((0, -0.02, 0)) for i in (0, 1)]
        self.trunk_top_depth = b
        # ---- armature, rest pose
        ad = bpy.data.armatures.new(f"RIG-{cid}")
        self.arm = bpy.data.objects.new(f"RIG-{cid}", ad)
        coll.objects.link(self.arm)
        view = bpy.context.view_layer
        view.objects.active = self.arm
        self.arm.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = ad.edit_bones

        def bone(name, h, t, parent=None, connect=False):
            e = eb.new(name)
            e.head, e.tail = Vector(h), Vector(t)
            e.roll = 0.0
            if parent:
                e.parent = eb[parent]
                e.use_connect = connect
            return e
        bone("Root", (0, 0, 0), (0, 0, 0.1))
        bone("Hips", (0, 0, m["hip_z"] - 0.08), (0, 0, self.chest_z), "Root")
        bone("Chest", (0, 0, self.chest_z), (0, 0, self.neck_z), "Hips", True)
        # NOT connected (spec v2 V02, A2): a connected bone ignores its location, so the head bob / nod used to move 0 mm
        bone("Head", (0, 0, self.neck_z), (0, 0, self.neck_z + 0.3), "Chest", False)
        bone("Hat_Puff", (0, 0, hz + 0.3), (0, 0, hz + 0.5), "Head")
        kz = z1 - 0.045
        ky = -(b * prof(kz) + 0.012)
        self.knot = Vector((0.0, ky, kz))
        for i, s in SIDES:
            sx = (-1, 1)[i]
            bone(f"Neck_Tail.{s}", (sx * 0.014, ky - 0.004, kz - 0.006), (sx * 0.06, ky - 0.016, kz - 0.12), "Chest")
        hem_y = -(b + 0.008)
        bone("Apron_Hem", (0, hem_y, m["waist_z"] - 0.02), (0, hem_y - 0.01, z0 + 0.08), "Hips")
        for i, s in SIDES:
            bone(f"UpperArm.{s}", self.sh[i], self.elbow[i], "Chest")
            bone(f"Forearm.{s}", self.elbow[i], self.rest[i], f"UpperArm.{s}", True)
            bone(f"Thigh.{s}", self.hip[i], self.knee[i], "Hips")
            bone(f"Shin.{s}", self.knee[i], self.ankle[i], f"Thigh.{s}", True)
        bpy.ops.object.mode_set(mode="OBJECT")
        for bn in ("Head", "UpperArm.R", "UpperArm.L", "Neck_Tail.R", "Neck_Tail.L"):
            ad.bones[bn].inherit_scale = "NONE"          # breathing scales the chest, not the head or the arms
        ad.pose_position = "REST"
        view.update()
        # ---- materials
        m_ink = _flat("rr_ink", INK)                       # sticks, hands, feet: flat ink, no 3D shading at all
        m_body = _cloth(f"rr_body_{tag}", img=body_texture(o, m, tag), depth=True)
        # ---- the head (spec v2.1 V02b): a Z-billboard pivot at the head centre on the Head bone (so the bob / nod / roll
        # of the bone still move it), carrying the 2D head cards (shot.ChefCast, make_head_card) and the HeadShadowProxy
        hr3 = self.head_r3
        self.pivot = self._add_empty(f"HEAD-pivot-{cid}", "Head", self.head_c)
        lt = self.pivot.constraints.new("LOCKED_TRACK")
        lt.name, lt.track_axis, lt.lock_axis = "billboard", "TRACK_NEGATIVE_Y", "LOCK_Z"
        self.pivot["billboard_360"] = True
        pme = _ellipsoid(f"HeadShadowProxy-{cid}", self.head_c, hr3, 40, 20)
        pme.flip_normals()
        pm = bpy.data.materials.get("rr_shadow_proxy") or _flat("rr_shadow_proxy", INK)
        pm.use_backface_culling = True
        if hasattr(pm, "use_backface_culling_shadow"):
            pm.use_backface_culling_shadow = True
        proxy = self._add(pme, "Head", [pm])
        for attr, val in (("visible_camera", False), ("visible_diffuse", False), ("visible_glossy", False),
                          ("visible_transmission", False), ("visible_volume_scatter", False), ("visible_shadow", True)):
            try:
                setattr(proxy, attr, val)
            except Exception:
                pass
        proxy["rig_part"] = 1
        proxy["no_look_hull"] = 1
        self.head_ob = self.proxy = proxy
        # ---- body pill, skinned Hips <-> Chest
        verts, faces, tz = _pill(f"R3-{cid}-body", m)
        uvf = lambda poly, vi, tz=tz: self._uv_wrap(poly, vi, tz, z0, z1)
        body = self._skinned(_mesh(f"R3-{cid}-body", verts, faces, uvs=uvf), [m_body], tz, hull=True)
        self.body_ob = body
        # ---- apron skirt sheet on Apron_Hem
        if o.get("apron"):
            zlo = z0 + 0.3 * m["body_rc"]
            zhi = m["waist_z"] + (0.0 if o.get("apron_kind") == "waist" else 0.02)
            hv, hf, htz = _pill("hem", m, grow=0.007, th_range=(-HEM_TH, HEM_TH), z_range=(zlo, zhi), seg=26, rings=30)
            img = hem_texture(o, m, tag, zlo, zhi)
            uvh = lambda poly, vi, htz=htz: ((htz[vi][0] + HEM_TH) / (2 * HEM_TH), (htz[vi][1] - zlo) / (zhi - zlo))
            me = _mesh(f"R3-{cid}-apron", hv, hf, uvs=uvh)
            self.hem_ob = self._skinned(me, [_cloth(f"rr_hem_{tag}", img=img)], htz, hem=(zlo, zhi))
        # ---- neckerchief knot + tails
        if o.get("neck"):
            m_neck = _cloth(f"rr_neck_{tag}", NECK_LIT, sheen=False)      # knot + tails: the ramp shades them to wine red
            self._add(_ellipsoid(f"R3-{cid}-knot", self.knot, (0.03, 0.022, 0.026), 20, 10), "Chest", [m_neck], hull=True)
            for i, s in SIDES:
                bb = ad.bones[f"Neck_Tail.{s}"]
                self._add(self._tail_mesh(f"R3-{cid}-tail{s}", bb.head_local, bb.tail_local), f"Neck_Tail.{s}", [m_neck], hull=True)
        # ---- limbs: ink sticks, mitten hands, L feet
        ar, lr = m["arm_r"], m["leg_r"]
        for i, s in SIDES:
            self._add(_tube(f"R3-{cid}-upper{s}", self.sh[i], self.elbow[i], ar), f"UpperArm.{s}", [m_ink])
            self._add(_tube(f"R3-{cid}-fore{s}", self.elbow[i], self.rest[i], ar), f"Forearm.{s}", [m_ink])
            # round joints: without them a sharp bend opened a small notch at the elbow (300 % zoom, spec v2.1 QA)
            self._add(_ellipsoid(f"R3-{cid}-elbow{s}", self.elbow[i], (ar * 1.02,) * 3, 20, 10), f"Forearm.{s}", [m_ink])
            self._add(_tube(f"R3-{cid}-thigh{s}", self.hip[i], self.knee[i], lr), f"Thigh.{s}", [m_ink])
            self._add(_tube(f"R3-{cid}-shin{s}", self.knee[i], self.ankle[i], lr), f"Shin.{s}", [m_ink])
            self._add(_ellipsoid(f"R3-{cid}-knee{s}", self.knee[i], (lr * 1.02,) * 3, 20, 10), f"Shin.{s}", [m_ink])
        # ---- IK with pole targets (children of the armature object: they turn with the body)
        self.targets, self.poles = {}, {}
        for i, s in SIDES:
            sx = (-1, 1)[i]
            for kind, bn, start, pole in (("IK_Hand", "Forearm", self.rest[i], Vector((sx * 0.62, 0.55, m["sh_z"] - 0.1))),
                                          ("IK_Foot", "Shin", self.ankle[i], Vector((sx * 0.08, -0.8, m["hip_z"] * 0.55)))):
                e = bpy.data.objects.new(f"{kind}.{s}-{cid}", None)
                e.empty_display_size = 0.04
                e.location = start
                coll.objects.link(e)
                pe = bpy.data.objects.new(f"POLE_{bn}.{s}-{cid}", None)
                pe.empty_display_size = 0.03
                coll.objects.link(pe)
                pe.parent = self.arm
                pe.location = pole
                c = self.arm.pose.bones[f"{bn}.{s}"].constraints.new("IK")
                c.target, c.chain_count = e, 2
                c.pole_target = pe
                if kind == "IK_Hand":
                    c.use_stretch = True
                    for bb in (f"UpperArm.{s}", f"Forearm.{s}"):
                        self.arm.pose.bones[bb].ik_stretch = ARM_STRETCH
                self.targets[(kind, i)] = e
                self.poles[(kind, i)] = (c, bn, s)
        ad.pose_position = "POSE"
        view.update()
        for (kind, i), (c, bn, s) in self.poles.items():
            self._calibrate_pole(c, bn, s, self.elbow[i] if kind == "IK_Hand" else self.knee[i])
        # hands on the IK targets (always exactly where the target is), turned along the forearm; feet on the foot targets
        for i, s in SIDES:
            h = self.targets[("IK_Hand", i)]
            hr = m["hand_r"]
            ob = self._obj(_ellipsoid(f"R3-{cid}-hand{s}", (0, 0, 0), (hr * 0.9, hr * 1.15, hr * 0.8), 28, 14), [m_ink])
            ob.parent = h
            dt = ob.constraints.new("DAMPED_TRACK")
            dt.target, dt.subtarget, dt.track_axis = self.arm, f"Forearm.{s}", "TRACK_Y"
            ob.location = (0, 0, 0)
            f = self.targets[("IK_Foot", i)]
            sx = (-1, 1)[i]
            tip = Vector((sx * math.sin(math.radians(40)) * m["foot"], -math.cos(math.radians(40)) * m["foot"], 0.0))
            fo = self._obj(_tube(f"R3-{cid}-foot{s}", (0, 0, -0.012), tip + Vector((0, 0, -0.012)), lr + 0.002), [m_ink])
            fo.parent = f
        self._vis = None

    # ---- building helpers
    def _obj(self, me, mats, hull=False):
        for mt in mats:
            me.materials.append(mt)
        ob = bpy.data.objects.new(me.name, me)
        self.coll.objects.link(ob)
        ob["rig_part"] = 1
        if hull:
            me.materials.append(_hull_mat())
            mo = ob.modifiers.new("ink_hull", "SOLIDIFY")
            mo.thickness, mo.offset, mo.use_flip_normals, mo.use_rim = HULL_M, 1.0, True, False
            mo.material_offset = len(me.materials) - 1
            ob["hull_px"] = HULL_PX
        self.parts.append(ob)
        return ob

    def _add_empty(self, name, bone, at):
        """an empty on a bone at the rest-space point `at` (same parenting rule as _add)"""
        e = bpy.data.objects.new(name, None)
        e.empty_display_size = 0.05
        self.coll.objects.link(e)
        e.parent, e.parent_type, e.parent_bone = self.arm, "BONE", bone
        b = self.arm.data.bones[bone]
        e.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0.0, b.length, 0.0))).inverted()
        e.matrix_basis = Matrix.Translation(Vector(at))
        return e

    def set_camera(self, cam):
        """the head pivot turns about Z toward this camera every frame (Z-billboard)"""
        self.pivot.constraints["billboard"].target = cam

    def make_head_card(self, name, path):
        """one 2D head card (roundrick layer "head", baked in RR.head_box): a flat square on the billboard pivot, CARD_OUT
        toward the camera, lit by kit.card_mat (crescent, night floor; V01), casting no shadow (the proxy does)"""
        from kit import card_mat
        bx, bz, size = RR.head_box(self.o)
        x0, x1 = bx - size / 2, bx + size / 2
        z0, z1 = bz - size / 2 - self.head_z, bz + size / 2 - self.head_z
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x0, -CARD_OUT, z0), (x1, -CARD_OUT, z0), (x1, -CARD_OUT, z1), (x0, -CARD_OUT, z1)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name="UVMap")
        for li, c in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li.index].uv = c
        g = RR.toque_geom(self.o)
        sphere = dict(rx=self.head_r3.x, rz=self.head_r3.z, brim=g["brim"] if g else None, hat=g["hat"] if g else None)
        me.materials.append(card_mat(path, self.head_z, self.head_r3.z, frame=(bx, bz, size), sphere=sphere))
        ob = bpy.data.objects.new(name, me)
        self.coll.objects.link(ob)
        ob.parent = self.pivot
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix.Identity(4)
        ob.visible_shadow = False
        ob["card"], ob["billboard_360"], ob["rig_part"] = path, True, 1
        self.head_cards.append(ob)
        return ob

    def _add(self, me, bone, mats, hull=False):
        """rigid on one bone. The mesh is modelled in the armature's rest space; the parent inverse is the bone's REST
        tail matrix, so the part sits where it was modelled whatever the armature is doing when it is added (a face
        decal is added in the middle of a posed, moving shot: setting matrix_world then put the face on the wall,
        2026-11-29 test render; FEEDBACK #35 was the same mistake with the rest pose)"""
        ob = self._obj(me, mats, hull)
        ob.parent, ob.parent_type, ob.parent_bone = self.arm, "BONE", bone
        b = self.arm.data.bones[bone]
        ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0.0, b.length, 0.0))).inverted()
        ob.matrix_basis = Matrix.Identity(4)
        return ob

    def _skinned(self, me, mats, tz, hull=False, hem=None):
        """deformed by the armature: Hips -> Chest blended over 0.24 m around the waist (and Apron_Hem on the skirt)"""
        ob = self._obj(me, mats)
        ob.parent = self.arm
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = Matrix.Identity(4)
        g = {n: ob.vertex_groups.new(name=n) for n in ("Hips", "Chest", "Apron_Hem")}
        for vi, (th, z) in enumerate(tz):
            wc = float(_smooth(np.array((z - (self.chest_z - 0.12)) / 0.24)))
            wh = 0.0
            if hem:
                wh = float(_smooth(np.array((hem[1] - 0.03 - z) / 0.14)))
                wc *= 1.0 - wh
            g["Chest"].add([vi], wc, "REPLACE")
            g["Hips"].add([vi], max(0.0, 1.0 - wc - wh), "REPLACE")
            if wh > 0:
                g["Apron_Hem"].add([vi], wh, "REPLACE")
        mo = ob.modifiers.new("arm", "ARMATURE")
        mo.object = self.arm
        if hull:
            me.materials.append(_hull_mat())
            h = ob.modifiers.new("ink_hull", "SOLIDIFY")
            h.thickness, h.offset, h.use_flip_normals, h.use_rim = HULL_M, 1.0, True, False
            h.material_offset = len(me.materials) - 1
            ob["hull_px"] = HULL_PX * BODY_HULL_GAIN
            ob["hull_m"] = BODY_HULL_M
        return ob

    @staticmethod
    def _uv_wrap(poly, vi, tz, z0, z1):
        th, z = tz[vi]
        u = (th + math.pi) / (2 * math.pi)
        ths = [tz[v][0] for v in poly.vertices]
        if max(ths) - min(ths) > math.pi and th < 0:      # the face across the back seam
            u += 1.0
        return (u, (z - z0) / (z1 - z0))

    def _tail_mesh(self, name, h, t):
        """a loose neckerchief tail: a thin tapered cloth strip from h to t"""
        h, t = Vector(h), Vector(t)
        ax = (t - h)
        side = ax.cross(Vector((0, -1, 0))).normalized()
        n = Vector((0, -1, 0))
        verts, faces = [], []
        for j in range(5):
            k = j / 4
            c = h + ax * k
            w = 0.022 * (1 - 0.35 * k)
            for sgn in (-1, 1):
                for d in (-0.003, 0.003):
                    verts.append(c + side * sgn * w + n * d)
        for j in range(4):
            a, b = 4 * j, 4 * (j + 1)
            faces += [(a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3), (a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2)]
        faces += [(0, 1, 3, 2), (16, 18, 19, 17)]
        return _mesh(name, verts, faces, smooth=False)

    def _accessories(self, o, m, tag):
        hz, hr = m["head_z"], m["head_r"]
        h = o.get("hat")
        white = _toon("rr_white", "#ffffff")
        if h == "toque":
            # band on the crown (overhanging the forehead a little: its shadow falls on the face) + a pleated puff
            me = bpy.data.meshes.new(f"R3-{self.cid}-toque")
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.24, radius2=0.236, depth=0.1)
            bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, hz + 0.225))
            bmesh.ops.scale(bm, verts=bm.verts, vec=(1.0, 0.97, 1.0), space=Matrix.Translation((0, 0, -(hz + 0.225))))
            bm.to_mesh(me)
            bm.free()
            for poly in me.polygons:
                poly.use_smooth = abs(poly.normal.z) < 0.5
            self._add(me, "Head", [white], hull=True)
            puff = _ellipsoid(f"R3-{self.cid}-puff", (0, 0, hz + 0.39), (0.26, 0.245, 0.15), 48, 18,
                              wobble=lambda th, ph: 1.0 + 0.06 * math.cos(7 * th) * math.cos(ph))
            po = self._add(puff, "Hat_Puff", [white], hull=True)
            po.visible_shadow = False      # only the band shades the forehead; the wide puff would put the whole head in shade
        elif h == "curl":
            col = _toon(f"rr_hair_{tag}", o.get("haircol", "#4f3424"))
            crown = hz + hr * m["head_sz"]
            pts = [Vector((0.0, 0.02, crown - 0.03)), Vector((0.0, 0.01, crown + 0.03))]
            for k in range(1, 15):
                t = k / 14
                ang = math.radians(200 - 330 * t)
                r = 0.055 * (1 - 0.6 * t)
                pts.append(Vector((0.04 + r * math.cos(ang), 0.0, crown + 0.07 - r * math.sin(ang))))
            for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
                self._add(_tube(f"R3-{self.cid}-curl{i}", p0, p1, 0.016, 10), "Head", [col], hull=i == 0)
        elif h == "non_la":
            me = bpy.data.meshes.new(f"R3-{self.cid}-nonla")
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.44, radius2=0.0, depth=0.22)
            bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, hz + 0.27))
            bm.to_mesh(me)
            bm.free()
            self._add(me, "Head", [_toon(f"rr_hat_{tag}", o.get("hatcol", "#d8bf86"))], hull=True)
        elif h in ("tophat", "flatcap"):
            me = bpy.data.meshes.new(f"R3-{self.cid}-{h}")
            bm = bmesh.new()
            if h == "tophat":
                bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=0.2, radius2=0.21, depth=0.3)
                bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, hz + 0.36))
                bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=0.33, radius2=0.33, depth=0.02)
            else:
                bmesh.ops.create_cone(bm, cap_ends=True, segments=36, radius1=0.3, radius2=0.26, depth=0.08)
                bmesh.ops.translate(bm, verts=bm.verts, vec=(0, -0.03, hz + 0.23))
            bm.to_mesh(me)
            bm.free()
            self._add(me, "Head", [_toon(f"rr_hat_{tag}", o.get("hatcol", "#2a2430"))], hull=True)

    def _calibrate_pole(self, c, bn, s, want):
        """the IK pole angle that keeps the rest pose's elbow / knee where it was built"""
        view = bpy.context.view_layer
        pb = self.arm.pose.bones[f"{bn}.{s}"]

        def err(deg):
            c.pole_angle = math.radians(deg)
            view.update()
            return ((self.arm.matrix_world @ pb.head) - want).length
        best = min(range(-180, 180, 15), key=err)
        best = min((best + d for d in range(-14, 15)), key=err)
        c.pole_angle = math.radians(best)
        view.update()

    # ---- the face decal (shot.ChefCast makes one per drawn expression and keys which one shows)
    def make_decal(self, name, path):
        """a thin shell over the front of the head ball (DECAL_OUT in front), UV = the front view of the face square
        (roundrick.face_box), textured with the face drawing; on the Head bone"""
        fx, fz, size = RR.face_box(self.o)
        c, r = self.head_c, self.head_r3
        k = (r.x + DECAL_OUT) / r.x
        verts, faces, seg, rings = [], [], 40, 24
        grid = {}
        for j in range(rings + 1):
            ph = -math.pi / 2 + math.pi * j / rings
            for i in range(seg + 1):
                th = -math.pi / 2 + math.pi * i / seg            # the front half only
                p = Vector((r.x * k * math.cos(ph) * math.sin(th), -r.y * k * math.cos(ph) * math.cos(th), r.z * k * math.sin(ph)))
                grid[(j, i)] = len(verts)
                verts.append(c + p)
        for j in range(rings):
            for i in range(seg):
                faces.append((grid[(j, i)], grid[(j, i + 1)], grid[(j + 1, i + 1)], grid[(j + 1, i)]))     # facing out
        uvf = lambda poly, vi: ((verts[vi].x - fx) / size + 0.5, (verts[vi].z - fz) / size + 0.5)
        me = _mesh(name, verts, faces, uvs=uvf)
        for poly in me.polygons:
            poly.use_smooth = True
        ob = self._add(me, "Head", [_decal_mat(path)])
        self.parts.remove(ob)                 # shown / hidden per frame by shot.ChefCast (one decal per drawn face)
        try:
            ob.visible_shadow = False
        except Exception:
            pass
        self.decals.append(ob)
        return ob

    # ---- helpers for blender/shot.py
    def top(self):
        """the highest point of the figure (the 2D hat included), metres above the feet"""
        # toque 0.23 (was 0.34): the 2026-11-30 toque is lower and ~15 % shorter (top = crown + ~0.22 m)
        return self.crown + {"toque": 0.23, "curl": 0.1, "non_la": 0.26, "tophat": 0.27, "flatcap": 0.06}.get(self.o.get("hat"), 0.0)

    def hand_targets(self):
        return {i: self.targets[("IK_Hand", i)] for i in (0, 1)}

    def hand_point(self, i):
        """world centre of hand i: the tail of its forearm bone after IK"""
        pb = self.arm.pose.bones[f"Forearm.{'RL'[i]}"]
        return self.arm.matrix_world @ pb.tail

    def head_socket(self):
        return self.arm, "Head"

    def pose(self, fr, at, yaw, chest_deg=0.0, head_deg=0.0, nod=0.0, hands=(None, None), visible=True,
             chest_pitch=0.0, chest_roll=0.0, head_pitch=0.0, breath=0.0):
        """place the body at `at` turned `yaw` (radians, 0 = facing -Y); the chest turned chest_deg from the hips
        (+-CHEST_MAX), leaning forward chest_pitch (PITCH_MIN..PITCH_MAX deg) and rolled chest_roll (+-ROLL_MAX); breath
        -1..1 = +-2 % chest height; the head turned head_deg and tilted head_pitch, lifted `nod` metres (a real
        translation: the Head bone is not connected); hands = world points for the IK targets (None = hanging at rest,
        or held by attach_hand_to_prop)"""
        if at is not None:
            self.arm.location = at
            self.arm.rotation_euler = (0.0, 0.0, yaw)
            self.arm.keyframe_insert("location", frame=fr)
            self.arm.keyframe_insert("rotation_euler", frame=fr)
            ch = self.arm.pose.bones["Chest"]
            ch.rotation_mode = "XYZ"
            ch.rotation_euler = (math.radians(max(PITCH_MIN, min(PITCH_MAX, chest_pitch))),
                                 math.radians(max(-CHEST_MAX, min(CHEST_MAX, chest_deg))),
                                 math.radians(max(-ROLL_MAX, min(ROLL_MAX, chest_roll))))
            ch.scale = (1.0, 1.0 + 0.02 * max(-1.0, min(1.0, breath)), 1.0)
            ch.keyframe_insert("rotation_euler", frame=fr)
            ch.keyframe_insert("scale", frame=fr)
            hd = self.arm.pose.bones["Head"]
            hd.rotation_mode = "XYZ"
            hd.rotation_euler = (math.radians(head_pitch), math.radians(head_deg), 0.0)
            hd.location = (0.0, nod, 0.0)
            hd.keyframe_insert("rotation_euler", frame=fr)
            hd.keyframe_insert("location", frame=fr)
            R = Matrix.Rotation(yaw, 4, "Z")
            for i in (0, 1):
                h = self.targets[("IK_Hand", i)]
                h.location = hands[i] if hands[i] is not None else Vector(at) + R @ self.rest[i]
                h.keyframe_insert("location", frame=fr)
                f = self.targets[("IK_Foot", i)]
                f.location = Vector(at) + R @ self.ankle[i]
                f.rotation_euler = (0.0, 0.0, yaw)
                f.keyframe_insert("location", frame=fr)
                f.keyframe_insert("rotation_euler", frame=fr)
        if visible != self._vis or fr % 30 == 0:
            for ob in self.parts:
                ob.hide_render = ob.hide_viewport = not visible
                ob.keyframe_insert("hide_render", frame=fr)
                ob.keyframe_insert("hide_viewport", frame=fr)
            self._vis = visible


def _rest_matrix(pb):
    """armature-space matrix of bone pb as its parent moves it, ignoring pb's own pose (its rest place on the parent)"""
    par = pb.parent
    return par.matrix @ (par.bone.matrix_local.inverted() @ pb.bone.matrix_local)


def bake_cloth_followthrough(rig, frame_start, frame_end, lag_frames=2, gain=1.0):
    """secondary motion for the cloth bones (CLOTH): each bone's tip is a damped spring that chases where the body puts
    it, so the neckerchief tails, the hat puff and the apron hem swing 2-3 frames behind the body and settle; the swing
    is clamped to CLOTH's safe ranges (they never pass into the body) and a BREATH_DEG sway rides on top. Keys each
    bone's rotation on every frame from frame_start to frame_end. Returns {bone: [deviation deg per frame]}."""
    sc = bpy.context.scene
    arm = rig.arm
    stiff, keep = SPRING.get(int(lag_frames), SPRING[2])
    bones = [arm.pose.bones[n] for n in CLOTH if n in arm.pose.bones]
    for pb in bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
    rig.cloth_track = {}
    state, dev = {}, {pb.name: [] for pb in bones}
    track = {pb.name: [] for pb in bones}      # (rest direction, actual direction) in world per frame: the lag check
    for fr in range(frame_start, frame_end + 1):
        sc.frame_set(fr)
        mw = arm.matrix_world.copy()
        for pb in bones:
            rest = _rest_matrix(pb)
            L = pb.bone.length
            head = mw @ rest.translation
            target = mw @ (rest @ Vector((0.0, L, 0.0)))
            p, v = state.get(pb.name, (target.copy(), Vector()))
            v = v * keep + (target - p) * stiff
            p = p + v
            p = target + (p - target) * gain
            d = (p - head)
            d = d.normalized() if d.length > 1e-9 else (target - head).normalized()
            rot = (mw.to_3x3() @ rest.to_3x3())
            dl = rot.inverted() @ d                              # in the bone's rest space (Y = along the bone)
            # the character's front (-Y of the armature) and +X side, in the same space
            par = pb.parent
            pr = par.matrix.to_3x3() @ par.bone.matrix_local.to_3x3().inverted()
            fwd = (rest.to_3x3().inverted() @ (pr @ Vector((0.0, -1.0, 0.0)))).normalized()
            sid = (rest.to_3x3().inverted() @ (pr @ Vector((1.0, 0.0, 0.0)))).normalized()
            lim = CLOTH[pb.name]
            af = math.degrees(math.atan2(dl.dot(fwd), max(1e-6, dl.y)))
            as_ = math.degrees(math.atan2(dl.dot(sid), max(1e-6, dl.y)))
            af += BREATH_DEG * math.sin(2 * math.pi * fr / BREATH_FRAMES) * (0.0 if pb.name == "Hat_Puff" else 1.0)
            af = max(lim["fwd"][0], min(lim["fwd"][1], af))
            as_ = max(lim["side"][0], min(lim["side"][1], as_))
            nd = (Vector((0.0, 1.0, 0.0)) + fwd * math.tan(math.radians(af)) + sid * math.tan(math.radians(as_))).normalized()
            q = Vector((0.0, 1.0, 0.0)).rotation_difference(nd)
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=fr)
            state[pb.name] = (head + (rot @ nd) * L, v)
            track[pb.name].append(((target - head).normalized(), (rot @ nd).normalized()))
            dev[pb.name].append(round(math.degrees(math.acos(max(-1.0, min(1.0, nd.y)))), 2))
    rig.cloth_track = track
    return dev


def cloth_lag(track, max_lag=8):
    """frames by which a cloth bone trails the body: the L that best matches its direction now to where the body put
    it L frames ago (smallest mean angle), over the frames where the body moved"""
    rest = [r for r, _a in track]
    act = [a for _r, a in track]
    moving = [i for i in range(1, len(rest)) if rest[i].angle(rest[i - 1]) > math.radians(0.05)]
    if len(moving) < 5:
        return 0
    def err(L):
        xs = [act[i].angle(rest[i - L]) for i in moving if i - L >= 0]
        return sum(xs) / max(1, len(xs))
    return min(range(0, max_lag + 1), key=err)


def attach_hand_to_prop(rig, side, target_empty, influence=1.0, frame=None):
    """the hand `side` (0 = the character's right hand, 1 = its left) holds the tool: its IK target copies the location
    of `target_empty` (an Empty on the handle, e.g. GRIP-ladle) with this influence; keyed at `frame` when given.
    Returns the constraint."""
    tgt = rig.targets[("IK_Hand", side)]
    name = f"hold-{target_empty.name}"
    c = tgt.constraints.get(name) or tgt.constraints.new("COPY_LOCATION")
    c.name, c.target, c.influence = name, target_empty, influence
    if frame is not None:
        c.keyframe_insert("influence", frame=frame)
    return c
