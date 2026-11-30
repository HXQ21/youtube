# The final look in Blender (2026-11-26: the user dropped Seedance; Blender renders the picture, Remotion assembles).
# The channel look (skill cartoon-3d-short: "toon-shaded 3D sets with black ink lines"), applied to a set at render time
# by blender/shot.py for --quality final (or --look ink|toon on any quality):
#   ink   Freestyle lines on the set geometry only (the character cards already carry their own ink). Settings from the
#         three.js parity work (old blender/render.py, git 037249c^, FEEDBACK_LOG #15): ~4.2 px at 1920 high, near-black,
#         silhouettes + borders + creases at 130 deg, thinner with distance, faded on props right at the lens.
#   toon  ink + cel shading: every Principled material keeps its colour / texture, but the light on it is quantised into
#         lit / mid / shade bands (Shader to RGB -> constant colour ramp), so surfaces read as painted, not photographed.
#         The food keeps a hard specular band on top (oil, glaze, crisp edges), which plain diffuse bands would lose.
#   ricks (2026-11-28, the user chose "Đổi theo RicksClips"; on trial until the user scores it, huong-dan 00 mục 3)
#         the RicksClips3000 look measured in research/ricksclips: 2D characters in a REAL-looking lit 3D world. No cel bands
#         and no ink on the set (ink stays on the characters: the cards' drawn ink + Freestyle on the hybrid rig's 3D
#         body), every set material gets surface detail (procedural tone variation + bump: nothing is one flat colour),
#         AgX with a medium-high contrast look, glow around bright sources, and a vignette (RicksClips day 0.79).
#   food  (with ink, toon and ricks, 2026-11-28) a key light and a rim light that only the food receives (Light Linking): the
#         dish gets its shine, its rim and its contact shadow while the set lights and the character cards stay as they
#         are. Food = objects named FOOD-* or with custom prop food=1, plus each shot's `focus` object.
import math
import bpy

INK_PX = 4.2           # line width in px at 1920 px frame height
INK_RGB = (0.012, 0.012, 0.012)
# never inked: invisible framing boxes, fire, glow and steam, glass, and the character cards (not in "Set" anyway)
SKIP = ("SUBJ-", "fire", "flame", "glow", "steam", "smoke", "light", "window_glass", "haze")


def log(*a):
    print("[look]", *a, flush=True)


def _emissive_or_clear(ob):
    """materials that are light sources or see-through do not get lines or bands"""
    for slot in ob.material_slots:
        m = slot.material
        # the black ink shell hull() adds is an Emission material: it does not make the object a light source
        # (before 2026-11-28 it pulled every hulled prop, the food included, out of toon())
        if not m or not m.use_nodes or m.name == "look_ink_hull":
            continue
        for n in m.node_tree.nodes:
            if n.type in ("EMISSION", "BSDF_TRANSPARENT", "BSDF_GLASS"):
                return True
            if n.type == "BSDF_PRINCIPLED":
                tw = n.inputs.get("Transmission Weight")
                if n.inputs["Alpha"].default_value < 0.6 or (tw is not None and tw.default_value > 0.5):
                    return True
                es = n.inputs.get("Emission Strength")
                if es is not None and es.default_value > 0.5 and not n.inputs["Emission Color"].is_linked \
                        and max(n.inputs["Emission Color"].default_value[:3]) > 0.05:
                    return True
    return False


def ink_targets(sc):
    s = bpy.data.collections.get("Set")
    objs = list(s.all_objects) if s else [ob for ob in sc.objects]
    objs += [ob for ob in sc.objects if ob.get("ink3d") and ob not in objs]     # 3D bodies flagged for ink
    out = []
    for ob in objs:
        if ob.type not in ("MESH", "CURVE") or ob.hide_render:
            continue
        # (2026-11-29 spec v2 V01, A3) a part of the 3D cook (rig_chef.py) carries its own ink: an "ink_hull" shell keyed to
        # the camera, or it IS ink (the black stick limbs). Freestyle on top of it drew a second, broken line.
        if ob.get("rig_part") or ob.get("no_freestyle") or has_ink_hull(ob):
            continue
        low = ob.name.lower()
        if ob.name.startswith("SUBJ-") or any(k.lower() in low for k in SKIP[1:]):
            continue
        if ob.type == "MESH" and _emissive_or_clear(ob):
            continue
        out.append(ob)
    return out


def ink(sc, height, px=INK_PX):
    """Freestyle lines on a collection 'Ink' that holds the set objects worth outlining"""
    col = bpy.data.collections.get("Ink") or bpy.data.collections.new("Ink")
    if col.name not in sc.collection.children:
        sc.collection.children.link(col)
    for ob in list(col.objects):
        col.objects.unlink(ob)
    targets = ink_targets(sc)
    for ob in targets:
        col.objects.link(ob)          # a second collection link: the object still renders once
    r = sc.render
    r.use_freestyle = True
    r.line_thickness_mode = "ABSOLUTE"
    r.line_thickness = px * height / 1920
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(130)
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("ink")
    ls.select_by_collection = True
    ls.collection = col
    ls.select_silhouette = ls.select_border = ls.select_crease = ls.select_contour = ls.select_external_contour = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("ink")
    st = ls.linestyle
    st.color = INK_RGB
    st.thickness = 1.0
    if not st.thickness_modifiers:      # thinner with distance (3.7 px at 3 m -> ~1.7 px at 40 m)
        tm = st.thickness_modifiers.new("far", "DISTANCE_FROM_CAMERA")
        tm.range_min, tm.range_max, tm.value_min, tm.value_max = 3.0, 40.0, 1.0, 0.45
        tm.mapping = "LINEAR"
    if not st.alpha_modifiers:          # no hard line on a prop right at the lens (the depth of field softens it)
        am = st.alpha_modifiers.new("near", "DISTANCE_FROM_CAMERA")
        am.range_min, am.range_max = 0.25, 0.6
        am.mapping = "LINEAR"
        am.blend = "MULTIPLY"
    return len(targets)


def _ink_mat():
    m = bpy.data.materials.get("look_ink_hull")
    if m is None:
        m = bpy.data.materials.new("look_ink_hull")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = INK_RGB + (1,)
        nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
        m.use_backface_culling = True
        if hasattr(m, "use_backface_culling_shadow"):
            m.use_backface_culling_shadow = True
    return m


HULL_MIN_SIZE = 0.02   # m: smaller props get no shell (a ring of ink would swallow them)
HULL_MAX_SIZE = 0.45   # m: bigger set pieces carry Freestyle lines instead
HULL_FAR = 6.0         # m: past this the shell is switched off (a far prop would turn into a blot of ink)


def hull_width(px, height, d, fov):
    """world width (m) that projects to `px` pixels on a frame `height` px high, at distance d under vertical fov"""
    return px / height * 2.0 * d * math.tan(fov / 2.0)


def has_ink_hull(ob):
    """the object already carries an inverted-hull outline (ours "look_hull", or the rig's own "ink_hull"), or asks for none"""
    return bool(ob.get("no_look_hull")) or any(mo.type == "SOLIDIFY" and mo.name in ("look_hull", "ink_hull") for mo in ob.modifiers)


def _key_hulls(sc, picked, height, px):
    """key `thickness` of each (object, solidify modifier, px) on every frame from frame_start to frame_end: px pixels
    at the object's real distance to the render camera and the camera's vertical field of view on that frame, in the
    object's own space (divided by its scale); 0 past HULL_FAR or while the object is scaled to nothing"""
    cam = sc.camera
    if cam is None or not picked:
        return 0
    keep = sc.frame_current
    for fr in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(fr)
        cpos, fov = cam.matrix_world.translation, cam.data.angle_y
        for ob, mo, w in picked:
            mw = ob.matrix_world
            centre = sum((mw @ _vec(c) for c in ob.bound_box), _vec((0.0, 0.0, 0.0))) / 8.0
            d = max(0.2, (centre - cpos).length)
            scale = max(abs(x) for x in mw.to_scale())
            if d > HULL_FAR or scale < 1e-4:
                mo.thickness = 0.0
            else:
                # "hull_m": a world width (m) this outline never goes below: the roundrick body matches the head card's
                # drawn outline, which is part of the drawing and grows in a close-up (2026-11-30 review)
                mo.thickness = max(hull_width(w, height, d, fov), float(ob.get("hull_m", 0.0))) / scale
            mo.keyframe_insert("thickness", frame=fr)
    sc.frame_set(keep)
    return len(picked)


def key_hull_thickness(sc, ob, mo, height, px=INK_PX):
    """(2026-11-29 spec v2 V01) the same camera-following width for an outline someone else built: rig_chef.py's
    "ink_hull" shells (head, body, hat) used a fixed 6 mm, ~20x off between a wide shot and a close-up (L6). `ob` may also
    be a list of (object, modifier, px) to key many in one pass over the frames."""
    if isinstance(ob, (list, tuple)):
        return _key_hulls(sc, list(ob), height, px)
    return _key_hulls(sc, [(ob, mo, px)], height, px)


def rig_hulls(sc, height, px=INK_PX):
    """every "ink_hull" shell in the scene (the 3D cook), keyed to the camera; its width in px comes from the object's
    custom prop hull_px (default px)"""
    picked = []
    for ob in sc.objects:
        for mo in ob.modifiers:
            if mo.type == "SOLIDIFY" and mo.name == "ink_hull":
                picked.append((ob, mo, float(ob.get("hull_px", px))))
    return _key_hulls(sc, picked, height, px)


def hull(sc, height, px=INK_PX):
    """an ink rim for the small hero props Freestyle leaves bare (the food: its tube and band meshes get no Freestyle
    lines in Blender 5.3, tested 2026-11-26): a slightly larger shell with flipped normals, black, front faces culled,
    so only its edge shows around the silhouette.
    The width follows the camera on EVERY render frame (2026-11-29 spec T04, FEEDBACK L6): before, one width was
    computed at whatever frame was current, so the rim was ~20x off between a wide shot and a food macro of the same
    segment. Now `thickness` is keyframed from frame_start to frame_end at the object's real distance to the render
    camera and the camera's vertical field of view on that frame, in the object's own space (divided by its scale), so
    the rim stays ~px pixels at any shot size. Off (0) past HULL_FAR or while the object is scaled to nothing."""
    cam = sc.camera
    if cam is None:
        return 0
    ink = _ink_mat()
    picked = []
    for ob in ink_targets(sc):
        if ob.type not in ("MESH", "CURVE") or ob.name.endswith("_inkmesh"):
            continue
        # size in its own space (a variant hidden by a zero-scaled parent still has its real size)
        bb = ob.bound_box
        dims = max(max(c[i] for c in bb) - min(c[i] for c in bb) for i in range(3)) * max(abs(x) for x in ob.scale)
        if not (HULL_MIN_SIZE < dims < HULL_MAX_SIZE) or has_ink_hull(ob):     # never a second shell (V01, A3)
            continue
        if ob.data.users > 1:
            ob.data = ob.data.copy()
        ob.data.materials.append(ink)
        mo = ob.modifiers.new("look_hull", "SOLIDIFY")
        mo.offset = 1.0
        mo.use_flip_normals = True
        mo.use_rim = False
        mo.material_offset = len(ob.data.materials) - 1
        picked.append((ob, mo, px))
    return _key_hulls(sc, picked, height, px)


def _vec(t):
    from mathutils import Vector
    return Vector(t)


def _cel(m, bands):
    """put the light on a Principled material through a constant ramp; colour and textures stay"""
    nt = m.node_tree
    if nt.nodes.get("look_cel"):
        return False
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) \
        or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf is None or out is None or not out.inputs["Surface"].is_linked or out.inputs["Surface"].links[0].from_node != bsdf:
        return False
    base = bsdf.inputs["Base Color"]
    # light only: a white diffuse with the same normal, quantised
    dif = nt.nodes.new("ShaderNodeBsdfDiffuse")
    dif.name = "look_cel"
    dif.inputs["Color"].default_value = (1, 1, 1, 1)
    if bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, dif.inputs["Normal"])
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(dif.outputs[0], s2r.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (bands[0],) * 3 + (1,)
    els[1].position, els[1].color = 0.18, (bands[1],) * 3 + (1,)
    e = els.new(0.55)
    e.color = (bands[2],) * 3 + (1,)
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    # the light's colour (firelight orange, moonlight blue) survives: hue and saturation of the light, value 1
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.mode = "HSV"
    nt.links.new(s2r.outputs["Color"], sep.inputs["Color"])
    tint = nt.nodes.new("ShaderNodeCombineColor")
    tint.mode = "HSV"
    nt.links.new(sep.outputs[0], tint.inputs[0])
    nt.links.new(sep.outputs[1], tint.inputs[1])
    tint.inputs[2].default_value = 1.0

    def mix(a, b):
        m = nt.nodes.new("ShaderNodeMix")
        m.data_type, m.blend_type = "RGBA", "MULTIPLY"
        m.inputs["Factor"].default_value = 1.0
        for sock, v in ((m.inputs["A"], a), (m.inputs["B"], b)):
            if v.is_output:                       # a node output: wire it
                nt.links.new(v, sock)
            elif v.is_linked:                     # an input (Base Color) fed by a texture: wire its source
                nt.links.new(v.links[0].from_socket, sock)
            else:                                 # an input with a plain colour: copy it
                sock.default_value = v.default_value
        return m.outputs["Result"]
    lit = mix(ramp.outputs["Color"], tint.outputs["Color"])
    col = mix(base, lit)
    emi = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(col, emi.inputs["Color"])
    nt.links.new(emi.outputs[0], out.inputs["Surface"])
    return True


def _spec(m, cut=0.8, gain=0.7, rough=0.18):
    """a hard specular band on a cel-shaded food material: Glossy -> Shader to RGB -> constant ramp, added on top"""
    nt = m.node_tree
    emi = next((n for n in nt.nodes if n.type == "EMISSION" and n.inputs["Color"].is_linked), None)
    if emi is None or nt.nodes.get("look_spec"):
        return False
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    gl = nt.nodes.new("ShaderNodeBsdfAnisotropic") if not hasattr(bpy.types, "ShaderNodeBsdfGlossy") else nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.name = "look_spec"
    gl.inputs["Roughness"].default_value = rough
    if bsdf is not None and bsdf.inputs["Normal"].is_linked:
        nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, gl.inputs["Normal"])
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(gl.outputs[0], s2r.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0, 0, 0, 1)
    els[1].position, els[1].color = cut, (gain, gain, gain * 0.94, 1)
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2r.outputs["Color"], bw.inputs[0])
    nt.links.new(bw.outputs[0], ramp.inputs["Fac"])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type, add.blend_type = "RGBA", "ADD"
    add.inputs["Factor"].default_value = 1.0
    nt.links.new(emi.inputs["Color"].links[0].from_socket, add.inputs["A"])
    nt.links.new(ramp.outputs["Color"], add.inputs["B"])
    nt.links.new(add.outputs["Result"], emi.inputs["Color"])
    return True


def food_objects(sc, names=()):
    """the dish: FOOD-* objects, objects with custom prop food=1, and the named shot focus objects (meshes only)"""
    out = [ob for ob in sc.objects if ob.type in ("MESH", "CURVE") and (ob.name.startswith("FOOD-") or ob.get("food"))]
    for n in names:
        ob = bpy.data.objects.get(n or "")
        if ob is not None and ob.type in ("MESH", "CURVE") and not ob.name.startswith("SUBJ-") and ob not in out:
            out.append(ob)
    return out


def toon(sc, bands=(0.42, 0.72, 1.0), food=()):
    """cel shading on the inked set objects' materials (the cards keep their own drawn shading); food materials also
    get a specular band"""
    mats = {slot.material for ob in ink_targets(sc) for slot in ob.material_slots if slot.material and slot.material.use_nodes}
    n = sum(_cel(m, bands) for m in mats)
    fm = {slot.material for ob in food for slot in ob.material_slots if slot.material and slot.material.use_nodes}
    return n, sum(_spec(m) for m in fm if m.node_tree.nodes.get("look_cel"))


def _bounds(objs):
    from mathutils import Vector
    pts = [ob.matrix_world @ Vector(c) for ob in objs for c in ob.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (lo + hi) / 2, max(0.1, (hi - lo).length)


KEY_W, RIM_W = 14.0, 32.0       # watts at 1 m from the food (scaled by distance squared); 35/70 burnt the batter pale (test 2026-11-28)
KEY_RGB, RIM_RGB = (1.0, 0.93, 0.82), (1.0, 0.86, 0.66)


def food_lights(sc, shots=()):
    """key + rim area lights that only the food receives (Light Linking). Placed per shot from the camera of that
    shot: the key above and to the side of the lens, the rim behind the food facing the lens (shine and rim on the
    edge), keyed with constant interpolation at each shot start. shots = [(first render frame, last, focus name)].
    Returns the number of food objects lit."""
    from mathutils import Vector
    names = [f for _a, _b, f in shots]
    food = food_objects(sc, names)
    cam = sc.camera
    if not food or cam is None:
        return 0
    col = bpy.data.collections.get("FoodLit") or bpy.data.collections.new("FoodLit")
    for ob in list(col.objects):
        col.objects.unlink(ob)
    for ob in food:
        col.objects.link(ob)        # not linked to the scene: only a light-linking receiver set
    lights = {}
    for role, rgb in (("key", KEY_RGB), ("rim", RIM_RGB)):
        ob = bpy.data.objects.get(f"LOOK-food-{role}")
        if ob is None:
            ld = bpy.data.lights.new(f"LOOK-food-{role}", "AREA")
            ob = bpy.data.objects.new(ld.name, ld)
            sc.collection.objects.link(ob)
        ld = ob.data
        ld.color, ld.shape = rgb, "DISK"
        ld.size = 0.35 if role == "key" else 0.18
        if hasattr(ld, "use_shadow"):
            ld.use_shadow = True
        ob.light_linking.receiver_collection = col     # Blender 4.0+: these lights touch the food only
        ob.rotation_mode = "QUATERNION"
        lights[role] = ob
    for a, b, focus in (shots or [(sc.frame_start, sc.frame_end, None)]):
        sc.frame_set((a + b) // 2)
        mine = food_objects(sc, [focus]) if focus else food
        c, size = _bounds(mine or food)
        cp = cam.matrix_world.translation
        to_cam = Vector((cp.x - c.x, cp.y - c.y, 0.0))
        to_cam = to_cam.normalized() if to_cam.length > 1e-4 else Vector((0.0, -1.0, 0.0))
        side = Vector((-to_cam.y, to_cam.x, 0.0))
        d = max(0.6, size * 2.2)
        # key from the side and high, off the mirror angle of a flat dish seen from above (a mirror key burns it pale)
        # rim behind the food at the camera's mirror elevation: a flat dish (batter, sauce, oil) shows a glint from any
        # camera height (test 2026-11-28: a fixed 24 degree rim gave no highlight to a 16 degree low camera)
        horiz = Vector((cp.x - c.x, cp.y - c.y, 0.0)).length
        elev = math.atan2(cp.z - c.z, max(1e-3, horiz))
        place = {"key": c + (to_cam * 0.2 + side * 1.0).normalized() * d + Vector((0, 0, d * 1.3)),
                 "rim": c - to_cam * d * math.cos(elev) + Vector((0, 0, d * math.sin(elev)))}
        for role, ob in lights.items():
            ob.location = place[role]
            ob.rotation_quaternion = (c - place[role]).to_track_quat("-Z", "Y")
            ob.data.energy = (KEY_W if role == "key" else RIM_W) * (place[role] - c).length ** 2
            for key, tgt in (("location", ob), ("rotation_quaternion", ob), ("energy", ob.data)):
                tgt.keyframe_insert(key, frame=a)
                try:
                    fc = next(f for f in _fcurves(tgt) if f.data_path == key)
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
                except StopIteration:
                    pass
    return len(food)


FACE_W, CROWN_W = 9.0, 70.0     # watts at 1 m from a character's head
FACE_RGB, CROWN_RGB = (1.0, 0.9, 0.78), (1.0, 0.95, 0.88)


def cast_lights(sc, shots=()):
    """a soft face light and a rim light that only the characters receive (Light Linking, collection "Cast"): faces
    stay clean and readable while the set keeps its dramatic light, and the rim light grazes the card's pillow edge
    (kit.card_normals) on the far side. Placed per shot from that shot's camera and the visible characters' heads,
    keyed with constant interpolation. Returns the number of shots lit."""
    from mathutils import Vector
    cast = bpy.data.collections.get("Cast")
    cam = sc.camera
    if cast is None or cam is None or not any(o.name.startswith(("CAST-", "RIG-")) for o in cast.objects):
        return 0
    lights = {}
    for role, rgb in (("face", FACE_RGB), ("rim", CROWN_RGB)):
        ob = bpy.data.objects.get(f"LOOK-cast-{role}")
        if ob is None:
            ld = bpy.data.lights.new(f"LOOK-cast-{role}", "AREA")
            ob = bpy.data.objects.new(ld.name, ld)
            sc.collection.objects.link(ob)
        ob.data.color, ob.data.shape = rgb, "DISK"
        ob.data.size = 0.9 if role == "face" else 0.3
        ob.light_linking.receiver_collection = cast
        ob.rotation_mode = "QUATERNION"
        lights[role] = ob
    n = 0
    for a, b, _focus in (shots or [(sc.frame_start, sc.frame_end, None)]):
        sc.frame_set((a + b) // 2)
        heads = [o.matrix_world.translation + Vector((0, 0, float(o.get("head", 1.44)))) for o in cast.objects
                 if o.name.startswith(("CAST-", "RIG-")) and any(not c.hide_render for c in o.children_recursive)]
        if not heads:
            for ob in lights.values():
                ob.data.energy = 0.0
                ob.data.keyframe_insert("energy", frame=a)
            continue
        c = sum(heads, Vector()) / len(heads)
        cp = cam.matrix_world.translation
        to_cam = Vector((cp.x - c.x, cp.y - c.y, 0.0))
        to_cam = to_cam.normalized() if to_cam.length > 1e-4 else Vector((0.0, -1.0, 0.0))
        side = Vector((-to_cam.y, to_cam.x, 0.0))
        place = {"face": c + (to_cam * 0.8 + side * 0.6).normalized() * 1.6 + Vector((0, 0, 0.5)),
                 "rim": c + (-to_cam * 0.5 - side * 0.9).normalized() * 1.4 + Vector((0, 0, 0.6))}
        for role, ob in lights.items():
            ob.location = place[role]
            ob.rotation_quaternion = (c - place[role]).to_track_quat("-Z", "Y")
            ob.data.energy = (FACE_W if role == "face" else CROWN_W) * (place[role] - c).length ** 2
            for key, tgt in (("location", ob), ("rotation_quaternion", ob), ("energy", ob.data)):
                tgt.keyframe_insert(key, frame=a)
        n += 1
    for ob in lights.values():
        for idb in (ob, ob.data):
            for fc in _fcurves(idb):
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
    return n


def _fcurves(idb):
    """fcurves of an ID's action (Blender 4.4+ layered actions keep them in channel bags)"""
    ad = idb.animation_data
    act = ad.action if ad else None
    if act is None:
        return []
    if hasattr(act, "fcurves") and len(getattr(act, "fcurves", [])):
        return list(act.fcurves)
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", []):
                out.extend(bag.fcurves)
    return out


DETAIL_FINE, DETAIL_BROAD = 26.0, 2.2      # noise scales (per metre, object space): grain and broad grime
VIGNETTE = 0.8                              # corner brightness factor of the ricks grade (RicksClips day: 0.79)


def surface_detail(sc):
    """no flat colour: each set material's base colour is multiplied by a fine grain and a broad grime noise, and the
    fine noise also bumps the normal. Image textures keep their image, the variation goes on top."""
    mats = set()
    for ob in ink_targets(sc) + [o for o in sc.objects if o.type == "MESH" and o.name.startswith("FOOD-")]:
        for slot in ob.material_slots:
            m = slot.material
            if m and m.use_nodes and not m.name.startswith(("card", "look_", "rig_")):
                mats.add(m)
    n = 0
    for m in mats:
        nt = m.node_tree
        b = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)
        if b is None or nt.nodes.get("look_detail"):
            continue
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.name = "look_detail"

        def noise(scale, detail):
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = scale
            nz.inputs["Detail"].default_value = detail
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            return nz.outputs["Fac"]

        def ramp(fac, lo, hi):
            r = nt.nodes.new("ShaderNodeValToRGB")
            r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.3, (lo, lo, lo, 1)
            r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.7, (hi, hi, hi, 1)
            nt.links.new(fac, r.inputs["Fac"])
            return r.outputs["Color"]
        fine = noise(DETAIL_FINE, 8.0)
        tone = ramp(fine, 0.86, 1.08)
        grime = ramp(noise(DETAIL_BROAD, 3.0), 0.78, 1.04)
        base = b.inputs["Base Color"]
        src = base.links[0].from_socket if base.is_linked else None
        cur = None
        for f in (tone, grime):
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
            mx.inputs["Factor"].default_value = 1.0
            if cur is None:
                if src is not None:
                    nt.links.new(src, mx.inputs["A"])
                else:
                    mx.inputs["A"].default_value = tuple(base.default_value)
            else:
                nt.links.new(cur, mx.inputs["A"])
            nt.links.new(f, mx.inputs["B"])
            cur = mx.outputs["Result"]
        nt.links.new(cur, base)
        if not b.inputs["Normal"].is_linked:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.18
            bump.inputs["Distance"].default_value = 0.004
            nt.links.new(fine, bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        n += 1
    return n


def ink_cast_only(sc, height, px=INK_PX):
    """Freestyle only on the hybrid rig's 3D body (objects with ink3d): the set stays line-free like RicksClips"""
    rig = [ob for ob in sc.objects if ob.get("ink3d") and ob.type == "MESH"]
    r = sc.render
    if not rig:
        r.use_freestyle = False
        return 0
    col = bpy.data.collections.get("Ink") or bpy.data.collections.new("Ink")
    if col.name not in sc.collection.children:
        sc.collection.children.link(col)
    for ob in list(col.objects):
        col.objects.unlink(ob)
    for ob in rig:
        col.objects.link(ob)
    r.use_freestyle = True
    r.line_thickness_mode = "ABSOLUTE"
    r.line_thickness = px * height / 1920
    vl = sc.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("ink")
    ls.select_by_collection = True
    ls.collection = col
    ls.select_silhouette = ls.select_border = ls.select_contour = ls.select_external_contour = True
    ls.select_crease = False
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("ink")
    ls.linestyle.color = INK_RGB
    return len(rig)


def grade(sc, look="AgX - Medium High Contrast", vignette=VIGNETTE):
    """AgX with more contrast, glow around bright sources (fire, window, glints) and a soft vignette, in the
    compositor. Returns what it set up (the compositor part is skipped with a log line if the API refuses)."""
    vs = sc.view_settings
    vs.view_transform = "AgX"
    try:
        vs.look = look
    except TypeError:
        pass
    done = [f"AgX {vs.look}"]
    try:
        ng = bpy.data.node_groups.get("look_grade") or bpy.data.node_groups.new("look_grade", "CompositorNodeTree")
        ng.nodes.clear()
        if not ng.interface.items_tree:
            ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        rl.scene = sc
        gl = ng.nodes.new("CompositorNodeGlare")
        for k, v in (("glare_type", "FOG_GLOW"), ("quality", "MEDIUM"), ("threshold", 0.92), ("size", 7)):
            try:
                setattr(gl, k, v)
            except Exception:
                pass
        for k, v in (("Threshold", 0.92), ("Strength", 0.6), ("Size", 0.5)):
            if k in gl.inputs:
                gl.inputs[k].default_value = v
        for n in ("Fog Glow",):
            if "Type" in gl.inputs:
                try:
                    gl.inputs["Type"].default_value = n
                except Exception:
                    pass
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        el = ng.nodes.new("CompositorNodeEllipseMask")
        for k, v in (("Size", (0.95, 0.95)), ("Width", 0.95), ("Height", 0.95)):
            if k in el.inputs:
                el.inputs[k].default_value = v if not isinstance(v, tuple) else v
        try:
            el.width, el.height = 0.95, 0.95
        except Exception:
            pass
        bl = ng.nodes.new("CompositorNodeBlur")
        for k, v in (("size_x", 400), ("size_y", 400), ("use_relative", True), ("factor_x", 40.0), ("factor_y", 40.0)):
            try:
                setattr(bl, k, v)
            except Exception:
                pass
        if "Size" in bl.inputs:
            try:
                bl.inputs["Size"].default_value = (0.4, 0.4)
            except Exception:
                bl.inputs["Size"].default_value = 0.4
        ng.links.new(el.outputs[0], bl.inputs[0])
        mr = ng.nodes.new("ShaderNodeMapRange") if False else ng.nodes.new("CompositorNodeMapRange")
        mr.inputs[1].default_value, mr.inputs[2].default_value = 0.0, 1.0
        mr.inputs[3].default_value, mr.inputs[4].default_value = vignette, 1.0
        ng.links.new(bl.outputs[0], mr.inputs[0])
        mul = ng.nodes.new("CompositorNodeMixRGB") if hasattr(bpy.types, "CompositorNodeMixRGB") else ng.nodes.new("ShaderNodeMix")
        if mul.bl_idname == "ShaderNodeMix":
            mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
            mul.inputs["Factor"].default_value = 1.0
            ng.links.new(gl.outputs["Image"], mul.inputs["A"])
            ng.links.new(mr.outputs[0], mul.inputs["B"])
            res = mul.outputs["Result"]
        else:
            mul.blend_type = "MULTIPLY"
            ng.links.new(gl.outputs["Image"], mul.inputs[1])
            ng.links.new(mr.outputs[0], mul.inputs[2])
            res = mul.outputs[0]
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(res, out.inputs[0])
        sc.compositing_node_group = ng
        sc.render.use_compositing = True
        done.append(f"quầng sáng + tối mép {vignette}")
    except Exception as e:      # compositor API differs between Blender versions: keep the render going, say so
        log(f"CHÚ Ý: không dựng được compositor (quầng sáng, tối mép): {e}")
    return ", ".join(done)


def apply(sc, height, mode="ink", shots=(), cast=False):
    """shots = [(first render frame, last, focus object name)] of the segment, for the food lights.
    cast: also add the character-only face + rim lights (cast_lights). OFF by default since 2026-11-29 (spec v2 V01, A3):
    those two lights (9 W face, 70 W rim) lit the 3D cook's body past the toon threshold everywhere, so its cel shade
    vanished and its light disagreed with the crescent on the head; the cook and the cards now take the set's own lights.
    blender/shot.py turns it on only with --cast-lights 1."""
    if mode in ("none", "0", ""):
        return
    nrh = rig_hulls(sc, height)
    if nrh:
        log(f"viền vỏ của nhân vật 3D theo khoảng cách máy: {nrh} phần")
    if mode == "ricks":
        msg = f"kiểu RicksClips: nét mực chỉ trên {ink_cast_only(sc, height)} phần thân 3D, vân bề mặt trên {surface_detail(sc)} chất liệu"
        nf = food_lights(sc, shots)
        msg += f", đèn món cho {nf} vật" if nf else ""
        ncs = cast_lights(sc, shots) if cast else 0
        msg += f", đèn nhân vật ở {ncs} shot" if ncs else ""
        log(msg + ", " + grade(sc))
        return
    n = ink(sc, height)
    msg = f"viền mực Freestyle trên {n} vật, viền vỏ trên {hull(sc, height)} món nhỏ"
    nf = food_lights(sc, shots)
    if nf:
        msg += f", đèn key + rim riêng cho {nf} vật món ăn (Light Linking)"
    ncs = cast_lights(sc, shots) if cast else 0
    if ncs:
        msg += f", đèn mặt + viền riêng cho nhân vật ở {ncs} shot (Light Linking)"
    if mode == "toon":
        nc, ns = toon(sc, food=food_objects(sc, [f for _a, _b, f in shots]))
        msg += f", tô hai tông {nc} chất liệu, dải bóng trên {ns} chất liệu món"
    log(msg)
