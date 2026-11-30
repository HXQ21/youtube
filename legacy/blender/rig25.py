# Hybrid 2.5D character (2026-11-28, the user's choice after the RicksClips plan): a 3D body that turns and touches the
# set, carrying the channel's 2D drawing.
#   trunk   a tapered elliptic cylinder; the drawn torso (brand.draw_front layer "torso") is projected onto its front from
#           straight ahead, so when the body turns, buttons and apron crowd toward the edge like on a real cylinder; the
#           back is the plain jacket colour. Lit by the scene (it takes cast shadows and cel bands like the set).
#   skeleton  a real Blender armature for the whole body (spine, upper and fore arms, thighs and shins) with IK on the
#           arms (hand targets HAND-<id>-0/1, world positions: reach any point of the set) and on the legs (ankles pinned
#           to the floor under the body: no foot sliding while standing). Limbs are 3D sticks in the drawing's ink colour,
#           round hands, small shoes, bone-parented.
#   head    stays a 2D card (layer "head") that turns to the camera: the drawn face, expressions, blink and nod
#           (people.react) are untouched. It is shown by the Cast code in blender/shot.py.
# Drawing units -> metres: SU (people.py), soles at y = 975 in the 600 x 1000 design box, centre x = 300.
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
import brand
from people import SU, style_of
from kit import card_png, mat, CARD_X, CARD_Z0, CARD_Z1

ARM_R = 6.5 * SU          # stick radii (the drawn arm stroke is 9 units wide, a little thicker reads better in 3D)
HAND_R = 13 * SU
DEPTH = 0.62              # trunk depth / width


def zz(y):
    return (975 - y) * SU


def _tube(name, a, b, r, seg=10):
    """mesh of a round stick from a to b (world rest coordinates)"""
    a, b = Vector(a), Vector(b)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=(b - a).length)
    m = Matrix.Translation((a + b) / 2) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _ball(name, c, r, sx=1.0, sy=1.0, sz=1.0):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=r)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((sx, sy, sz, 1.0)), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _trunk(name, z0, z1, w0, w1, seg=40, rows=10):
    """tapered elliptic cylinder (bottom half-width w0, top w1, depth DEPTH x width), UVs projected from the front onto
    the card frame (x across, z up), so the torso drawing lands where it is drawn. Faces looking backward get material 1."""
    me = bpy.data.meshes.new(name)
    verts, faces, uvs = [], [], []
    for j in range(rows + 1):
        t = j / rows
        z = z0 + (z1 - z0) * t
        w = w0 + (w1 - w0) * t
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((w * math.sin(a), -w * DEPTH * math.cos(a), z))     # a = 0: front (-Y)
    for j in range(rows):
        for i in range(seg):
            i2 = (i + 1) % seg
            faces.append((j * seg + i, j * seg + i2, (j + 1) * seg + i2, (j + 1) * seg + i))
    top, bot = len(verts), len(verts) + 1
    verts += [(0, 0, z1), (0, 0, z0)]
    for i in range(seg):
        i2 = (i + 1) % seg
        faces.append((rows * seg + i, rows * seg + i2, top))
        faces.append((i2, i, bot))
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            x, _y, z = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((x + CARD_X) / (2 * CARD_X), (z - CARD_Z0) / (CARD_Z1 - CARD_Z0))
        poly.material_index = 1 if poly.normal.y > 0.05 else 0
        poly.use_smooth = True
    return me


def _trunk_mat(name, png, back_hex):
    """front: the drawing over the jacket colour (where the projected drawing is transparent); back material separate"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = mat(name, back_hex, 0.75)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images.load(png, check_existing=True)
    tx.extension = "CLIP"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs["A"].default_value = tuple(b.inputs["Base Color"].default_value)
    nt.links.new(tx.outputs["Alpha"], mx.inputs["Factor"])
    nt.links.new(tx.outputs["Color"], mx.inputs["B"])
    nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


class BodyRig:
    """the 3D body of one character; the head card is the Cast's (shot.py)"""

    def __init__(self, cid, who, v, coll):
        S = style_of(who)                       # the drawing style of this kind (egg.py or brand.py)
        o = S.outfit(who, v)
        B = S.BUILD[o.get("build", "adult")]
        self.cid, self.coll, self.parts = cid, coll, []
        neck, tb, tw0, tw1 = B["neck"], B["tb"], B["tw0"], B["tw1"]
        hip_z, neck_z, sh_z = zz(tb - 8), zz(neck), zz(neck + 28)
        self.sh = [Vector((-(tw0 - 8) * SU, 0.0, sh_z)), Vector(((tw0 - 8) * SU, 0.0, sh_z))]   # 0 = drawing left (-x)
        rx = (tw1 * 1.12 + 16) * SU
        self.rest = [Vector((-rx, -0.03, zz(tb - 40))), Vector((rx, -0.03, zz(tb - 40)))]
        lx = (tw1 * 0.42 + 2) * SU
        self.hip = [Vector((-lx, 0.0, hip_z)), Vector((lx, 0.0, hip_z))]
        self.ankle = [Vector((-lx, 0.0, 0.045)), Vector((lx, 0.0, 0.045))]
        bottom = zz(975 - 70) if o.get("dress") else zz(tb + B.get("apron", 0)) if o.get("apron") else zz(tb)
        self.trunk_top_depth = tw0 * SU * DEPTH
        # --- armature (built at the origin, facing -Y, in rest pose)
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
            if parent:
                e.parent = eb[parent]
                e.use_connect = connect
            return e
        bone("root", (0, 0, 0), (0, 0, 0.1))
        bone("spine", (0, 0, hip_z), (0, 0, neck_z), "root")
        for i, s in ((0, "L"), (1, "R")):
            elbow = (self.sh[i] + self.rest[i]) / 2 + Vector((0, 0.06, 0))     # elbows bend backward
            bone(f"upper.{s}", self.sh[i], elbow, "spine")
            bone(f"fore.{s}", elbow, self.rest[i], f"upper.{s}", True)
            knee = (self.hip[i] + self.ankle[i]) / 2 + Vector((0, -0.05, 0))   # knees bend forward
            bone(f"thigh.{s}", self.hip[i], knee, "root")
            bone(f"shin.{s}", knee, self.ankle[i], f"thigh.{s}", True)
        bpy.ops.object.mode_set(mode="OBJECT")
        # IK targets (world): hands reach anything, ankles stay on the floor
        self.targets = {}
        for i, s in ((0, "L"), (1, "R")):
            for kind, bn in (("HAND", "fore"), ("FOOT", "shin")):
                e = bpy.data.objects.new(f"{kind}-{cid}-{i}", None)
                e.empty_display_size = 0.05
                e.rotation_mode = "XYZ"
                coll.objects.link(e)
                c = self.arm.pose.bones[f"{bn}.{s}"].constraints.new("IK")
                c.target, c.chain_count = e, 2
                self.targets[(kind, i)] = e
        # --- meshes, bone-parented
        ink, skin = o.get("legs", S.INK), o["skin"]
        m_ink = mat(f"rig_ink_{who}{v}", S.INK, 0.6)
        m_leg = mat(f"rig_leg_{who}{v}", o.get("trousers") or ink, 0.7)
        m_skin = mat(f"rig_skin_{who}{v}", skin, 0.6)
        m_shoe = mat(f"rig_shoe_{who}{v}", o.get("shoes", "#2a1c18"), 0.5)
        png = card_png(who, v, 1, layer="torso")
        m_front = _trunk_mat(f"rig_trunk_{who}{v}", png, o.get("apron") or o.get("dress") or o.get("jacket", "#f4efe4"))
        m_back = mat(f"rig_back_{who}{v}", o.get("dress") or o.get("jacket", "#f4efe4"), 0.75)
        view.update()
        self._add(_trunk(f"R3-{cid}-trunk", bottom, neck_z + 0.01, tw1 * SU * 1.04, tw0 * SU), "spine", [m_front, m_back])
        leg_r = (19 * SU) if o.get("trousers") else (B["leg"] / 2 + 1) * SU
        for i, s in ((0, "L"), (1, "R")):
            elbow = (self.sh[i] + self.rest[i]) / 2 + Vector((0, 0.06, 0))
            knee = (self.hip[i] + self.ankle[i]) / 2 + Vector((0, -0.05, 0))
            self._add(_tube(f"R3-{cid}-upper{s}", self.sh[i], elbow, ARM_R), f"upper.{s}", [m_ink])
            self._add(_tube(f"R3-{cid}-fore{s}", elbow, self.rest[i], ARM_R), f"fore.{s}", [m_ink])
            self._add(_ball(f"R3-{cid}-hand{s}", self.rest[i], HAND_R), f"fore.{s}", [m_skin])
            self._add(_tube(f"R3-{cid}-thigh{s}", self.hip[i], knee, leg_r), f"thigh.{s}", [m_leg])
            self._add(_tube(f"R3-{cid}-shin{s}", knee, self.ankle[i], leg_r), f"shin.{s}", [m_leg])
            self._add(_ball(f"R3-{cid}-shoe{s}", self.ankle[i] + Vector((0, -0.035, -0.02)), 0.05, 0.75, 1.3, 0.55), f"shin.{s}", [m_shoe])
        self._vis = None

    def _add(self, me, bone, mats):
        for m in mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(me.name, me)
        self.coll.objects.link(ob)
        ob.parent, ob.parent_type, ob.parent_bone = self.arm, "BONE", bone
        bpy.context.view_layer.update()
        ob.matrix_world = Matrix.Identity(4)      # keep the rest-pose world placement under the bone
        ob["ink3d"] = 1                           # blender/look.py inks and cel-shades it like the set
        self.parts.append(ob)
        return ob

    def hand_targets(self):
        return {i: self.targets[("HAND", i)] for i in (0, 1)}

    def yaw_for(self, q, at, cam_pos):
        """body yaw (radians, 0 = facing -Y): q["yaw"] in degrees, or q["face_to"] = a point, else toward the camera"""
        if q.get("yaw") is not None:
            return math.radians(float(q["yaw"]))
        tgt = Vector(q["face_to"]) if q.get("face_to") is not None else Vector(cam_pos)
        d = tgt - at
        return math.atan2(d.x, -d.y)

    def hands_world(self, q, at, yaw):
        """world hand targets: q["reach"][i] (a point of the set), else o["hands"][i] (drawing metres) on the body's
        front plane, else the hand hanging at rest"""
        R = Matrix.Rotation(yaw, 4, "Z")
        reach = q.get("reach") or [None, None]
        drawn = (q.get("o") or {}).get("hands") or [None, None]
        out = []
        for i in (0, 1):
            if i < len(reach) and reach[i] is not None:
                out.append(Vector(reach[i]))
            elif i < len(drawn) and drawn[i] is not None:
                out.append(at + R @ Vector((drawn[i][0], -0.18, drawn[i][1])))
            else:
                out.append(at + R @ self.rest[i])
        return out

    def pose(self, fr, at, yaw, hands, hand_rot=None, visible=True):
        if at is not None:
            self.arm.location = at
            self.arm.rotation_euler = (0.0, 0.0, yaw)
            self.arm.keyframe_insert("location", frame=fr)
            self.arm.keyframe_insert("rotation_euler", frame=fr)
            R = Matrix.Rotation(yaw, 4, "Z")
            for i in (0, 1):
                h = self.targets[("HAND", i)]
                h.location = hands[i]
                if hand_rot and hand_rot[i] is not None:
                    h.rotation_euler = tuple(math.radians(a) for a in hand_rot[i])
                h.keyframe_insert("location", frame=fr)
                h.keyframe_insert("rotation_euler", frame=fr)
                f = self.targets[("FOOT", i)]
                f.location = at + R @ self.ankle[i]
                f.keyframe_insert("location", frame=fr)
        if visible != self._vis or fr % 30 == 0:
            for ob in self.parts:
                ob.hide_render = ob.hide_viewport = not visible
                ob.keyframe_insert("hide_render", frame=fr)
                ob.keyframe_insert("hide_viewport", frame=fr)
            self._vis = visible
