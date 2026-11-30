# Small builder kit for Blender-made scenes (2026-11-24: Blender lays out the composition, Seedance re-renders the look).
# Main colours + simple light only: flat Principled colours, a few procedural cues (brick, planks) so Seedance can read
# what a surface is. Blender is Z-up, metres. Characters are Grease Pencil drawings (blender/draw) turned to the camera.
import bpy, bmesh, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, "draw")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from gpwrite import new_character, write, hex_lin     # noqa: E402
from pen import Pen                                   # noqa: E402
from people import pose_key, SIZE, build_of, size_of, DRAW_VERSION           # noqa: E402

SHARED = os.path.normpath(os.path.join(HERE, "..", "public", "assets", "shared"))


# ---------------------------------------------------------------- scene + collections
def fresh_scene(name):
    sc = bpy.data.scenes.get(name)
    if sc is not None:
        for ob in list(sc.collection.all_objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for c in list(sc.collection.children_recursive):
            bpy.data.collections.remove(c)
    else:
        sc = bpy.data.scenes.new(name)
    return sc


def coll(sc, name):
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c


# ---------------------------------------------------------------- materials
def mat(name, hexc, rough=0.7, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = hex_lin(hexc)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = hex_lin(emit)
        b.inputs["Emission Strength"].default_value = strength
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)     # pure glow: not washed out by the light beside it
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(b.outputs[0], o.inputs[0])
    m.diffuse_color = hex_lin(hexc)
    return m


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def pattern_mat(name, a, b, mortar, scale=4.0, brick_w=0.5, row_h=0.25, rough=0.85, offset=0.5, plane="XZ"):
    """brick / plank cue: Blender's Brick texture between two colours with a mortar (or seam) colour, on Object
    coordinates (Brick is a 2D pattern; plane "XZ" = walls facing Y, "YZ" = walls facing X, "XY" = floors)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = offset
    br.inputs["Color1"].default_value = hex_lin(a)
    br.inputs["Color2"].default_value = hex_lin(b)
    br.inputs["Mortar"].default_value = hex_lin(mortar)
    br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = 0.025
    br.inputs["Brick Width"].default_value = brick_w
    br.inputs["Row Height"].default_value = row_h
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = {"XZ": (math.pi / 2, 0, 0), "YZ": (math.pi / 2, 0, math.pi / 2), "XY": (0, 0, 0)}[plane]
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Roughness"].default_value = rough
    nt.links.new(br.outputs["Color"], bs.inputs["Base Color"])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bs.outputs[0], o.inputs[0])
    m.diffuse_color = hex_lin(a)
    return m


# ---------------------------------------------------------------- meshes
def _ob(col, name, me, m=None, bevel=0.0):
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if m is not None:
        me.materials.append(m)
    if bevel > 0:
        md = ob.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 2, "ANGLE"
    return ob


def box(col, name, x0, x1, y0, y1, z0, z1, m=None, bevel=0.012):
    """axis-aligned box between the given bounds (object origin at its centre, so Object texture coords are local)"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * (x1 - x0), v.co.y * (y1 - y0), v.co.z * (z1 - z0)))
    bm.to_mesh(me)
    bm.free()
    ob = _ob(col, name, me, m, bevel)
    ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return ob


def cyl(col, name, x, y, z0, z1, r, m=None, seg=20, axis="Z", r2=None, bevel=0.0):
    """cylinder (or cone when r2 is given) standing on z0 (axis Z), or lying along X / Y centred on (x, y, z0) with
    length z1 - z0"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    L = z1 - z0
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=L)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = _ob(col, name, me, m, bevel)
    if axis == "Z":
        ob.location = (x, y, z0 + L / 2)
    elif axis == "X":
        ob.location, ob.rotation_euler = (x, y, z0), (0, math.pi / 2, 0)
    else:
        ob.location, ob.rotation_euler = (x, y, z0), (math.pi / 2, 0, 0)
    return ob


def blob(col, name, loc, size, m=None, seg=16):
    """squashed sphere: loaves, dough, sacks, pots"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=0.5)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = _ob(col, name, me, m)
    ob.location, ob.scale = loc, size
    return ob


def pole(col, name, a, b, r, m=None, seg=10):
    """a round rod from point a to point b"""
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = cyl(col, name, 0, 0, 0, d.length, r, m, seg)
    ob.location = (a + b) / 2
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    return ob


def glb(col, path, loc, rot_z=0.0, scale=1.0, name=None):
    """import a CC0 glb (Kenney) into the collection"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(SHARED, path))
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    for r in roots:
        r.location, r.rotation_euler, r.scale = loc, (0, 0, rot_z), (scale, scale, scale)
        if name:
            r.name = name
    return roots


# ---------------------------------------------------------------- lights
def light(col, name, kind, loc, hexc, energy, size=0.2, rot=None, spot=None):
    ld = bpy.data.lights.new(name, kind)
    ld.color = hex_lin(hexc)[:3]
    ld.energy = energy
    if kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    elif kind == "AREA":
        ld.shape, ld.size = "RECTANGLE", size if not isinstance(size, tuple) else size[0]
        if isinstance(size, tuple):
            ld.size_y = size[1]
    elif kind == "SUN":
        ld.angle = size
    if spot:
        ld.spot_size, ld.spot_blend = spot
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    if rot:
        ob.rotation_euler = rot
    col.objects.link(ob)
    return ob


def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("-Z", "Y")


# ---------------------------------------------------------------- characters
def face_angle(loc, toward):
    """Z rotation that turns a drawing (facing -Y) toward a point"""
    dx, dy = toward[0] - loc[0], toward[1] - loc[1]
    return math.atan2(dx, -dy)


def actor_gp(col, name, who, v, loc, toward, frame=1, lights=True, **pose):
    """the character as a live Grease Pencil object. NOTE (Blender 5.3, 2026-11-24): the F12 render draws Grease Pencil
    over every mesh, even one in front of it (the viewport is right), so scenes use actor() cards instead."""
    ob = new_character(name, col, lights=lights)
    _, draw = pose_key(who, v, frame, pose)
    write(ob.data.layers[0].frames.new(frame).drawing, draw())
    ob.location = loc
    ob.rotation_euler = (0, 0, face_angle(loc, toward))
    ob["who"], ob["v"] = who, v
    return ob


# card frame in drawing metres (x across, z up from the soles): the 600 x 1000 design box plus a margin
CARD_X, CARD_Z0, CARD_Z1, CARD_PX = 0.8, -0.08, 2.2, 1800
FACE_PX = 1024
CARD_DIR = os.path.normpath(os.path.join(HERE, "..", "out", "_cache", "cards"))


def card_png(who, v, frame=1, **pose):
    """draw one pose with Grease Pencil and render it once to a transparent PNG (cached by pose key)"""
    import hashlib
    key, draw = pose_key(who, v, frame, pose)
    # layer "face" (the decal of the 3D head, rig_chef.py, spec v2 V02): only the face square (style.face_box), baked at
    # FACE_PX x FACE_PX so a close-up of the head keeps crisp lines (~1600 px per metre instead of the card's ~790)
    crop = None
    if pose.get("layer") in ("face", "head"):
        # (spec v2.1 V02b) the 2D head card of the 3D cook is baked the same way, in the head square (style.head_box)
        from people import style_of
        S = style_of(who)
        box = getattr(S, "face_box" if pose.get("layer") == "face" else "head_box", None)
        if box is not None:
            crop = box(S.outfit(who, v))
            key += f"|crop{crop}|{FACE_PX}"
    # the drawing code's version is part of the name: a card baked by older drawing code is never reused (people.DRAW_VERSION)
    path = os.path.join(CARD_DIR, hashlib.sha1((key + "|" + DRAW_VERSION).encode()).hexdigest()[:16] + ".png")
    if os.path.exists(path):
        return path
    sc = fresh_scene("_card_bake")
    ob = new_character("_card", sc.collection, lights=False)
    write(ob.data.layers[0].frames.new(1).drawing, draw())
    cd = bpy.data.cameras.get("_card_cam") or bpy.data.cameras.new("_card_cam")
    cd.type, cd.sensor_fit = "ORTHO", "VERTICAL"
    cd.ortho_scale = CARD_Z1 - CARD_Z0 if crop is None else crop[2]
    cam = bpy.data.objects.new("_card_cam", cd)
    cam.location = (0, -5, (CARD_Z0 + CARD_Z1) / 2) if crop is None else (crop[0], -5, crop[1])
    cam.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_y = CARD_PX if crop is None else FACE_PX
    r.resolution_x = round(CARD_PX * 2 * CARD_X / (CARD_Z1 - CARD_Z0)) if crop is None else FACE_PX
    r.resolution_percentage = 100
    r.film_transparent = True
    r.filter_size = 0.6
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.eevee.taa_render_samples = 8
    sc.frame_start = sc.frame_end = sc.frame_current = 1
    os.makedirs(CARD_DIR, exist_ok=True)
    r.filepath = path
    win = bpy.context.window
    old = win.scene if win else None
    try:
        bpy.ops.render.render(write_still=True, scene=sc.name)
    finally:
        if win and old:
            win.scene = old
    return path


def card_normals(path, edge_m=0.05, lift=1.6):
    """'pillow' normal map for a flat card (2026-11-28, RicksClips plan: rim light that follows the light): the drawing's
    alpha is blurred and its gradient tilts the normal outward near the silhouette, so a real light on one side brightens
    that edge of the card like a rounded body would. Cached next to the card as <name>_n.png (Non-Color)."""
    import numpy as np
    out = path[:-4] + "_n.png"
    if os.path.exists(out):
        return out
    img = bpy.data.images.load(path, check_existing=True)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    a = px.reshape(h, w, 4)[:, :, 3]
    k = 4                                               # work at 1/4 resolution: the normals are smooth anyway
    hs, ws = h // k, w // k
    small = a[:hs * k, :ws * k].reshape(hs, k, ws, k).mean(axis=(1, 3))
    r = max(2, int(round(edge_m / ((CARD_Z1 - CARD_Z0) / h) / k)))     # edge width in small pixels

    def box(x, axis):
        c = np.cumsum(np.pad(x, [(r + 1, r) if i == axis else (0, 0) for i in range(2)], mode="edge"), axis=axis)
        hi = np.take(c, range(2 * r + 1, c.shape[axis]), axis=axis)
        lo = np.take(c, range(0, c.shape[axis] - 2 * r - 1), axis=axis)
        return (hi - lo) / (2 * r + 1)
    b = small
    for _ in range(2):
        b = box(box(b, 0), 1)
    gy, gx = np.gradient(b)                              # rows grow upward (Blender pixels start at the bottom)
    n = np.stack([-gx * r * lift, -gy * r * lift, np.ones_like(b)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    big = np.repeat(np.repeat(n, k, axis=0), k, axis=1)
    full = np.zeros((h, w, 3), dtype=np.float32)
    full[:, :, 2] = 1.0
    full[:big.shape[0], :big.shape[1]] = big
    rgba = np.concatenate([full * 0.5 + 0.5, np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    nimg = bpy.data.images.new(os.path.basename(out)[:-4], w, h, alpha=False, float_buffer=False)
    nimg.pixels.foreach_set(rgba.ravel())
    nimg.filepath_raw = out
    nimg.file_format = "PNG"
    nimg.save()
    return out


# light on a card (2026-11-28). The set lights are far stronger than a card needs (a plain lit card washes out), so
# the card does not use the light level directly: it uses the RATIO of the light on the 'pillow' normals to the light on
# the flat card. Ratio < CARD_SHADE_AT: the edge turned away from the light (shade band); > CARD_RIM_AT: the edge turned
# toward it (rim highlight); otherwise the drawing as drawn. Independently, the flat light level x CARD_DARK_GAIN, kept
# between CARD_FLOOR and 1, darkens a card in a dark corner or a cast shadow without ever going muddy.
CARD_SHADE_AT, CARD_RIM_AT = 0.88, 1.06
CARD_SHADE, CARD_RIM = 0.82, 1.32
CARD_FLOOR = 0.6
CARD_DARK_GAIN = 2.5
# emission strength. 2.1 was set for AgX (1.0 white shows ~0.8 grey); since spec T04 every render is Khronos PBR Neutral,
# where 2.1 doubled the warm rim into a silver wash on dark hair and ink and lifted a night face to V 0.945 (spec v2 A1).
# 1.22 keeps a white hat at ~0.93-0.95 and skin as drawn (measured in tests/blender/card_light_check.py).
CARD_EXPOSE = 1.22

# cel crescent + inner rim on a flat card (2026-11-29 spec T05; RicksClips "Why the Second Draw Always Wins" 0:04.5-0:09.6:
# a soft crescent of shade on the far side of the round face, a thin warm rim on the side toward the sun; Bookshelf
# 1:18-1:26 light-following shading, 6:11-6:28 a clean face at night). The card reads two object properties that
# blender/shot.py keys every frame on the visible card: "key_side" = where the key light is, seen from the camera
# (-1 = from the left of the frame, +1 = from the right, 0 = from the front or behind) and "night" (0 / 1).
# Head and body are told apart on the card (head centre and radius in metres above the feet: people.SIZE); u_norm is
# the horizontal position across the head (or the body) from -1 to 1. x = u_norm * key_side:
#   x < CRESCENT_AT  -> crescent: x CRESCENT_GAIN, tinted cool (day / night colour), narrow soft terminator
#   x > RIM_AT       -> inner rim near the outline: + RIM_ADD of a warm colour
# At night the head never drops under NIGHT_FACE_FLOOR of its drawn colour (no muddy grey face), and a 3D object in
# front of the card still shades it (the flat light level keeps the cast shadow).
# CRESCENT_SOFT 0.08 -> 0.03 and GAIN 0.84 -> 0.80 (spec v2 V01): a wide soft terminator showed as 8-bit steps (banding)
# across the face on a phone; a narrow one reads as one clean cel edge, a little darker so the light-dark mass reads
CRESCENT_AT, CRESCENT_SOFT, CRESCENT_GAIN = -0.25, 0.03, 0.80
CRESCENT_DAY, CRESCENT_NIGHT = "#dce4f5", "#b8c8e8"
RIM_AT, RIM_SOFT, RIM_ADD, RIM_COLOUR = 0.72, 0.08, 0.11, "#fff0d8"
# the rim is added only where the drawing itself is light (skin, white cloth): its luminance below ~0.10 (ink #3a2420,
# dark hair #4a2c1c) gets none, above ~0.18 all of it (spec v2 V01, A1: the rim used to silver the chef's dark temple)
RIM_MASK_AT, RIM_MASK_SOFT = 0.14, 0.08
NIGHT_FACE_FLOOR = 1.0    # 0.9 under the old 2.1 exposure; with 1.22 it keeps a night face at V ~0.8 (spec v2 V01)
BODY_WIDTH = 1.15     # half width of the body / head radius


def _lin(hexc):
    """#rrggbb (sRGB) -> linear RGB, for node colour sockets"""
    c = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


CARD_WHITE_SAT = 0.15      # share of the light's saturation that tints near-white paint on a card (0.5 elsewhere)


SPHERE_LIGHT_YZ = (0.35, 0.65)     # the fake sphere's light: (key_side x SPHERE_SIDE, up, toward the viewer), normalised
SPHERE_SIDE = 0.6                  # with the full key_side (+-0.87 for a side key) the middle of the face fell in the shade
                                   # ramp (N.L 0.56): x0.6 keeps the middle lit (N.L ~0.72) and the far edge in shade
SPHERE_RAMP = (0.25, 0.72)         # N.L of the fake sphere: shade below the first, full light from the second (EASE)
SPHERE_DARK = "#b9c3d4"            # the white head's soft cool shade (on #faf9f6); ~18 % deeper than the first #ced6e4,
                                   # toward the toque's shaded side #b2bdd0 (2026-11-30 review)
SPHERE_HAT_DARK = "#eef1f6"        # the toque's shaded edge (on #ffffff): mild, the drawing carries the toque's own
                                   # light (roundrick._toque, 2026-11-30 review)
SPHERE_INK_LUMA = 0.35             # the sphere light only touches paint brighter than this: ink and features stay ink


def card_mat(path, head_z=1.44, head_r=0.24, frame=None, sphere=None):
    """lit card material: the drawing with a cel crescent on the side away from the key light and an inner rim on
    the side toward it (CRESCENT_* / RIM_* above, driven by the card's "key_side" and "night" properties); the scene
    light's colour and level tint it and a cast shadow darkens it, never below a floor (higher on the face at night);
    alpha cut-out (the card shades and casts a real shadow in its own shape). head_z / head_r: head centre and radius
    above the feet (m) of this character's build. frame = (x, z, size) in metres of a square card baked with a crop
    (kit.card_png layer "head" / "face"); default the full card frame CARD_X / CARD_Z0..CARD_Z1.
    sphere = {"rx", "rz", "brim": (z, dip, half width), "hat": (cz, rx, rz) | None} (the roundrick head card, 2026-11-30 review): instead of
    the crescent, a FAKE SPHERE: normals from the card position inside the head ellipse (and inside the toque's own
    ellipse above the band's curved bottom), N.L against the key side through an EASE ramp, shade SPHERE_DARK /
    SPHERE_HAT_DARK, only on paint brighter than SPHERE_INK_LUMA: a soft round ball, no straight cut"""
    name = f"cardlit_{os.path.basename(path)}_{head_z:.3f}_{head_r:.3f}" + (f"_{frame}" if frame else "") + ("_sph" if sphere else "")
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    img = bpy.data.images.load(path, check_existing=True)
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image, tx.interpolation, tx.extension = img, "Cubic", "CLIP"
    # (the 2026-11-28 'pillow' normal map, card_normals, is no longer used here: the crescent and rim below replace it)
    def light(normal):
        d = nt.nodes.new("ShaderNodeBsdfDiffuse")
        d.inputs["Color"].default_value = (1, 1, 1, 1)
        if normal is not None:
            nt.links.new(normal, d.inputs["Normal"])
        r = nt.nodes.new("ShaderNodeShaderToRGB")
        nt.links.new(d.outputs[0], r.inputs[0])
        return r.outputs["Color"]

    def math(op, a, b=None, clamp=False):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    def bw(c):
        n = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(c, n.inputs[0])
        return n.outputs[0]
    def attr(name):
        n = nt.nodes.new("ShaderNodeAttribute")
        n.attribute_type, n.attribute_name = "OBJECT", name
        return n.outputs["Fac"]

    def rgb(c):
        n = nt.nodes.new("ShaderNodeRGB")
        n.outputs[0].default_value = tuple(c) + (1.0,)
        return n.outputs[0]

    def mix(fac, a, b, blend="MIX"):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", blend
        if isinstance(fac, (int, float)):
            mx.inputs["Factor"].default_value = fac
        else:
            nt.links.new(fac, mx.inputs["Factor"])
        for sock, v in (("A", a), ("B", b)):
            if isinstance(v, tuple):
                mx.inputs[sock].default_value = v + (1.0,)
            else:
                nt.links.new(v, mx.inputs[sock])
        return mx.outputs["Result"]

    def soft(x, at, width, rising):
        """0..1 ramp of width `width` centred on `at` (rising: 1 above at; else 1 below at)"""
        d = math("SUBTRACT", x, at) if rising else math("SUBTRACT", at, x)
        return math("ADD", math("DIVIDE", d, width), 0.5, clamp=True)
    flat = light(None)
    lf = bw(flat)
    # where on the card: metres across (x) and up from the feet (z), then head / body coordinates
    uv = nt.nodes.new("ShaderNodeTexCoord")
    sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv.outputs["UV"], sx.inputs[0])
    if frame is None:
        xm = math("MULTIPLY", math("SUBTRACT", sx.outputs["X"], 0.5), 2 * CARD_X)
        zm = math("ADD", math("MULTIPLY", sx.outputs["Y"], CARD_Z1 - CARD_Z0), CARD_Z0)
    else:
        xm = math("ADD", math("MULTIPLY", math("SUBTRACT", sx.outputs["X"], 0.5), frame[2]), frame[0])
        zm = math("ADD", math("MULTIPLY", math("SUBTRACT", sx.outputs["Y"], 0.5), frame[2]), frame[1])
    hx = math("DIVIDE", xm, head_r)
    hz = math("DIVIDE", math("SUBTRACT", zm, head_z), head_r)
    rr = math("SQRT", math("ADD", math("MULTIPLY", hx, hx), math("MULTIPLY", hz, hz)))
    in_head = soft(rr, 1.15, 0.1, False)                         # 1 inside the head circle (a little margin for hair)
    bx = math("DIVIDE", xm, head_r * BODY_WIDTH)
    un = math("ADD", bx, math("MULTIPLY", in_head, math("SUBTRACT", hx, bx)))    # mix(body, head, in_head)
    side, night = attr("key_side"), attr("night")
    x = math("MULTIPLY", un, side)
    # body: a straight terminator at x = CRESCENT_AT. Head: a real crescent, the part of the head disc that lies outside
    # the same disc shifted toward the light by (1 + CRESCENT_AT) * key_side, so on the head's equator the terminator
    # sits exactly at x = CRESCENT_AT and it curves along the round face above and below
    sh = math("SUBTRACT", hx, math("MULTIPLY", side, 1.0 + CRESCENT_AT))
    dsh = math("SQRT", math("ADD", math("MULTIPLY", sh, sh), math("MULTIPLY", hz, hz)))
    head_cres = soft(dsh, 1.0, CRESCENT_SOFT, True)
    body_cres = soft(x, CRESCENT_AT, CRESCENT_SOFT, False)
    cres = math("ADD", body_cres, math("MULTIPLY", in_head, math("SUBTRACT", head_cres, body_cres)))
    cres = math("MULTIPLY", cres, soft(math("ABSOLUTE", side), 0.15, 0.1, True))     # no key light to a side: no crescent
    rim = math("MULTIPLY", soft(x, RIM_AT, RIM_SOFT, True),
               math("ADD", math("MULTIPLY", in_head, math("SUBTRACT", soft(rr, 0.72, 0.12, True), 1.0)), 1.0))   # head: only near its outline
    cres_col = mix(night, tuple(CRESCENT_GAIN * c for c in _lin(CRESCENT_DAY)), tuple(CRESCENT_GAIN * c for c in _lin(CRESCENT_NIGHT)))
    shade = mix(cres, (1.0, 1.0, 1.0), cres_col)                   # 1 outside the crescent, the cool gain inside
    if sphere:
        shade = _sphere_shade(nt, math, soft, mix, bw, tx, xm, zm, side, head_z, sphere)
    light_px = soft(bw(tx.outputs["Color"]), RIM_MASK_AT, RIM_MASK_SOFT, True)     # 1 on skin / cloth, 0 on ink / dark hair
    rim = math("MULTIPLY", rim, light_px)                                          # never on ink / dark hair
    rim_add = mix(rim, (0.0, 0.0, 0.0), tuple(RIM_ADD * c for c in _lin(RIM_COLOUR)))
    # light level and cast shadow, with a floor; at night the face keeps NIGHT_FACE_FLOOR
    floor = math("ADD", CARD_FLOOR, math("MULTIPLY", math("MULTIPLY", night, in_head), NIGHT_FACE_FLOOR - CARD_FLOOR))
    dark = math("MAXIMUM", math("MULTIPLY", lf, CARD_DARK_GAIN, clamp=True), floor)
    sep = nt.nodes.new("ShaderNodeSeparateColor")        # the light's hue and saturation, value 1
    sep.mode = "HSV"
    nt.links.new(flat, sep.inputs["Color"])
    tint = nt.nodes.new("ShaderNodeCombineColor")
    tint.mode = "HSV"
    nt.links.new(sep.outputs[0], tint.inputs[0])
    # half the light's saturation (skin stays skin), and only CARD_WHITE_SAT of it on near-white paint (the roundrick head,
    # the toque, the shirt): a cool fill light turned the white head lilac (Phase D review: rgb 200,215,246 in q04)
    white = soft(bw(tx.outputs["Color"]), 0.75, 0.15, True)
    sat_k = math("ADD", 0.5, math("MULTIPLY", white, CARD_WHITE_SAT - 0.5))
    nt.links.new(math("MULTIPLY", sep.outputs[1], sat_k), tint.inputs[1])
    nt.links.new(dark, tint.inputs[2])

    def mul(a, b):
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
        mx.inputs["Factor"].default_value = 1.0
        nt.links.new(a, mx.inputs["A"])
        nt.links.new(b, mx.inputs["B"])
        return mx.outputs["Result"]
    lit = mix(1.0, mul(tx.outputs["Color"], mul(shade, tint.outputs["Color"])), rim_add, "ADD")
    # ink lines and dark hair stay the drawn ink: the scene's light level and hue only, no crescent and no rim (a drawn line
    # is a line, not a surface: spec v2 V01, the outline must read equally dark on both sides of the face)
    col = mix(light_px, mul(tx.outputs["Color"], tint.outputs["Color"]), lit)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = CARD_EXPOSE
    nt.links.new(col, em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mixs = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tx.outputs["Alpha"], mixs.inputs["Fac"])
    nt.links.new(tr.outputs[0], mixs.inputs[1])
    nt.links.new(em.outputs[0], mixs.inputs[2])
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(mixs.outputs[0], o.inputs[0])
    for attr, val in (("surface_render_method", "DITHERED"), ("use_transparent_shadow", True), ("use_backface_culling", False)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


def _sphere_shade(nt, math, soft, mix, bw, tx, xm, zm, side, head_z, sp):
    """the fake-sphere shade colour of card_mat(sphere=...) (1 = lit), see there"""
    def ball(cx, cz, rx, rz):
        nx = math("DIVIDE", math("SUBTRACT", xm, cx), rx)
        ny = math("DIVIDE", math("SUBTRACT", zm, cz), rz)
        r2 = math("MINIMUM", math("ADD", math("MULTIPLY", nx, nx), math("MULTIPLY", ny, ny)), 1.0)
        nz = math("SQRT", math("MAXIMUM", math("SUBTRACT", 1.0, r2), 0.0))
        ly, lz = SPHERE_LIGHT_YZ
        lx = math("MULTIPLY", side, SPHERE_SIDE)
        ln = math("SQRT", math("ADD", math("MULTIPLY", lx, lx), ly * ly + lz * lz))
        d = math("ADD", math("MULTIPLY", nx, lx), math("ADD", math("MULTIPLY", ny, ly), math("MULTIPLY", nz, lz)))
        return math("DIVIDE", d, ln, clamp=True)
    ndl = ball(0.0, head_z, sp["rx"], sp["rz"])
    in_hat = None
    if sp.get("hat"):
        hcz, hrx, hrz = sp["hat"]
        zb, bow, half_w = sp["brim"]              # the band's bottom: zb + bow (x / half_w)^2, lowest in the middle
        xb = math("DIVIDE", xm, half_w)
        z_arc = math("ADD", zb, math("MULTIPLY", math("MULTIPLY", xb, xb), bow))
        in_hat = soft(math("SUBTRACT", zm, z_arc), 0.0, 0.012, True)
        ndl = math("ADD", ndl, math("MULTIPLY", in_hat, math("SUBTRACT", ball(0.0, hcz, hrx, hrz), ndl)))
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    e0, e1 = ramp.color_ramp.elements
    e0.position, e0.color = SPHERE_RAMP[0], (0.0, 0.0, 0.0, 1.0)
    e1.position, e1.color = SPHERE_RAMP[1], (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ndl, ramp.inputs["Fac"])
    lit = bw(ramp.outputs["Color"])
    dk = tuple(c / h for c, h in zip(_lin(SPHERE_DARK), _lin("#faf9f6")))
    if in_hat is not None:
        dh = tuple(c / h for c, h in zip(_lin(SPHERE_HAT_DARK), _lin("#ffffff")))
        dark = mix(in_hat, dk, dh)
    else:
        dark = dk
    sph = mix(lit, dark, (1.0, 1.0, 1.0))
    paint = soft(bw(tx.outputs["Color"]), SPHERE_INK_LUMA, 0.08, True)
    return mix(paint, (1.0, 1.0, 1.0), sph)


def actor(col, name, who, v, loc, toward, frame=1, **pose):
    """one character standing at loc (feet): its Grease Pencil drawing on an upright card turned about Z toward
    `toward` (the camera). pose: expr, hands=[(x, y) | None, (x, y) | None] in metres from the feet in the drawing
    plane, hold, walk, look"""
    path = card_png(who, v, frame, **pose)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z0), (CARD_X, 0, CARD_Z1), (-CARD_X, 0, CARD_Z1)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for li, uv in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        me.uv_layers[0].data[li.index].uv = uv
    me.materials.append(card_mat(path))
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (0, 0, face_angle(loc, toward))
    ob["who"], ob["v"], ob["card"] = who, v, path
    return ob


def hand_world(ob, h):
    """world position of a hand given in drawing metres (x right, y up from the feet)"""
    return ob.matrix_basis @ Vector((h[0], 0.0, h[1]))     # matrix_basis: fresh even before the depsgraph updates


def shadow_disc(col, name, loc, r, m):
    """soft contact shadow under a card (Grease Pencil does not cast a readable floor shadow)"""
    ob = cyl(col, name, loc[0], loc[1], 0.003, 0.006, r, m, seg=24)
    ob.scale = (1.0, 0.55, 1.0)
    ob.visible_shadow = False
    return ob


# ---------------------------------------------------------------- cameras
def camera(col, name, loc, target, fov=55.0, sensor_fit="VERTICAL"):
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit = sensor_fit
    cd.angle = math.radians(fov)
    cd.clip_start, cd.clip_end = 0.05, 200
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    col.objects.link(ob)
    d = Vector(target) - Vector(loc)
    # level camera (no roll): yaw from xy, pitch from z
    yaw = math.atan2(d.x, d.y)
    pitch = math.atan2(d.z, math.hypot(d.x, d.y))
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (math.pi / 2 + pitch, 0, -yaw)
    cd.dof.use_dof = True                       # focus on the aim point; f/5.6 keeps the set readable, only the lens-side
    cd.dof.focus_distance = d.length            # foreground prop goes soft
    cd.dof.aperture_fstop = 5.6
    return ob


def head_elevation(cam, actor_ob):
    """degrees from the lens to the character's head centre (card rule: <= 12, drama <= 18)"""
    hc = size_of(actor_ob.get("who", "baker"), actor_ob.get("v", 0))[1]
    h = actor_ob.location + Vector((0, 0, hc))
    d = h - cam.location
    return math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))


def render_setup(sc, w=1080, h=1920, samples=32):
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.filter_size = 1.0
    sc.view_settings.view_transform = "Khronos PBR Neutral"
    sc.view_settings.look = "None"
    sc.eevee.taa_render_samples = samples
    try:
        sc.eevee.use_shadows = True
    except Exception:
        pass
    sc.frame_start = sc.frame_end = sc.frame_current = 1


def render_still(sc, cam, path):
    sc.camera = cam
    sc.render.filepath = os.path.abspath(path)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    os.makedirs(os.path.dirname(sc.render.filepath), exist_ok=True)
    win = bpy.context.window
    old = win.scene if win else None
    if win:
        win.scene = sc
    try:
        bpy.ops.render.render(write_still=True, scene=sc.name)
    finally:
        if win and old and old != sc:
            win.scene = old
    return sc.render.filepath


# ---------------------------------------------------------------- set files (episode pipeline contract)
def prism(col, name, profile, y0, y1, m=None, axis="Y", bevel=0.0):
    """a 2D profile [(u, z), ...] extruded between y0 and y1 along Y (u = x), or along X (axis "X": u = y)"""
    me = bpy.data.meshes.new(name)
    n = len(profile)
    if axis == "Y":
        verts = [(u, y0, z) for u, z in profile] + [(u, y1, z) for u, z in profile]
    else:
        verts = [(y0, u, z) for u, z in profile] + [(y1, u, z) for u, z in profile]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    return _ob(col, name, me, m, bevel)


def text(col, name, body, loc, rot, size, m, align="CENTER", extrude=0.01):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = body, size, extrude, align, "CENTER"
    for fn in ("C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/georgia.ttf"):
        if os.path.exists(fn):
            cu.font = bpy.data.fonts.load(fn, check_existing=True)
            break
    cu.materials.append(m)
    ob = bpy.data.objects.new(name, cu)
    ob.location, ob.rotation_euler = loc, rot
    col.objects.link(ob)
    return ob


def subject_box(col, name, x0, x1, y0, y1, z0, z1, parent=None):
    """SUBJ-<name>: a fully transparent box around the hero object (food shapes are curves, the framing check in
    blender/shot.py measures meshes named SUBJ-*). It renders as nothing and casts no shadow."""
    m = bpy.data.materials.get("subject_clear")
    if m is None:
        m = bpy.data.materials.new("subject_clear")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(tr.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        for attr, val in (("surface_render_method", "BLENDED"), ("use_transparent_shadow", True)):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    ob = box(col, f"SUBJ-{name}", x0, x1, y0, y1, z0, z1, m, 0)
    ob.visible_shadow = False
    ob.visible_diffuse = ob.visible_glossy = False
    if parent is not None:
        ob.parent = parent
    return ob


def set_cams(sc, cams, col_name="Cams"):
    """CAM-<name> cameras with custom props kind / chars (cams: name -> dict(loc, aim, fov, kind, chars))"""
    C = coll(sc, col_name)
    out = {}
    for k, v in cams.items():
        cam = camera(C, f"CAM-{k}", v["loc"], v["aim"], v.get("fov", 55))
        cam.data.name = f"CAM-{k}"
        cam["kind"], cam["chars"] = v.get("kind", "medium"), bool(v.get("chars", True))
        if v.get("fstop"):
            cam.data.dof.aperture_fstop = v["fstop"]
        for prop in ("push", "side"):                 # blender/shot.py drift of a single-name camera
            if v.get(prop) is not None:
                cam[prop] = float(v[prop])
        out[k] = cam
    return out


def set_marks(sc, marks, acts, col_name="Marks"):
    """MARK-<role> (feet; local +Y = facing direction given as (fx, fy)) and ACT-<name> anchors"""
    M = coll(sc, col_name)
    for role, (loc, f) in marks.items():
        ob = bpy.data.objects.new(f"MARK-{role}", None)
        ob.empty_display_type, ob.empty_display_size = "SINGLE_ARROW", 0.5
        ob.location, ob.rotation_euler = loc, (0, 0, math.atan2(-f[0], f[1]))
        M.objects.link(ob)
    for k, loc in acts.items():
        ob = bpy.data.objects.new(f"ACT-{k}", None)
        ob.empty_display_type, ob.empty_display_size = "SPHERE", 0.08
        ob.location = loc
        M.objects.link(ob)
    return M


def world(name, top, strength=1.0):
    w = bpy.data.worlds.get(name) or bpy.data.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = hex_lin(top) if isinstance(top, str) else top
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs[0], nt.nodes.new("ShaderNodeOutputWorld").inputs[0])
    return w


def save_scene(sc, path):
    """write only this scene (and what it uses) to a .blend"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # also every world: the unused ones (bk_world_night, st_world_golden) are what the set module switches to, and
    # libraries.write only follows what the scene uses (FEEDBACK: the night world was missing from bakery.blend)
    bpy.data.libraries.write(path, {sc, *bpy.data.worlds}, fake_user=True, path_remap="RELATIVE_ALL", compress=True)
    return path
