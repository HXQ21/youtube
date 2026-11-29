# 2.5D cook rig (2026-11-29 spec T09): the character who handles the food is a light 3D body that holds real 3D tools,
# with the channel's own 2D drawing kept on it (brand.py: the head card with its expressions, the torso drawing).
# Learnt from: RicksClips "The Prisoner Who Tunneled Into a Bank" 0:00-0:01 (both hands on the shovel through the
# swing), "Why Cashiers Keep Winning The Lottery" 0:09.7 / 0:14.9 (hands into the bin, the ticket into the wallet);
# Bookshelf 2:20-3:15 (clothes on an invisible 3D cylinder that turns and takes real shadows) and 3:16-4:25 (real 3D
# tools + a hidden 3D skeleton with IK: feet planted, elbows and knees bend, hands exactly on the tool).
#
#   skeleton  Root, Hips, Chest, Head, UpperArm.L/R, Forearm.L/R, Thigh.L/R, Shin.L/R. IK on both forearms (targets
#             IK_Hand.L/R) and both shins (IK_Foot.L/R, pinned to the floor under the body: no foot slide). The arm IK
#             may stretch the arm a little (rubber-hose sticks), so the hand always ends exactly on its target.
#   body      a tapered elliptic cylinder bone-parented to Chest, wrapped in the brand torso drawing (rig25._trunk), so
#             turning the chest (+-35 deg) crowds the buttons and apron toward the edge like a real body; 2-step toon
#             shading that takes real cast shadows; an inverted-hull ink outline in brand.INK (#3a2420).
#   limbs     thin even tubes in brand.INK (the drawn 9-unit arm stroke in metres), round skin hands, small shoes.
#   head      the head card (brand drawing, layer "head": face, crescent T05, expressions T08) is shown by blender/shot.py
#             on a CAST- empty bone-parented to Head, so it rides the chest and nods with the body.
#   tools     attach_hand_to_prop(rig, side, empty, influence): the IK_Hand follows an Empty on the tool's handle
#             (Copy Location), so when the set animates the ladle the arm bends and the hand stays on the handle.
# Units: brand design space (600 x 1000, y down, soles at y = 975) -> metres with people.SU.
import math
import bpy
from mathutils import Vector, Matrix
from people import SU, style_of
from kit import card_png
import rig25

ARM_R = 4.5 * SU            # the drawn arm stroke is 9 design units wide
LEG_R = 5.5 * SU
HAND_R = 13 * SU
OUTLINE_M = 0.006           # inverted-hull ink width on the trunk (m), ~ the drawn outline at a mid shot
CHEST_MAX = 35.0            # degrees the chest may turn from the hips
ARM_STRETCH = 0.35          # how far IK may stretch an arm bone (share of its length)
SIDES = ((0, "L"), (1, "R"))


def _toon(name, hexc, png=None):
    """2-step toon material: lit / shade bands of the colour (or of the torso drawing over the colour); takes shadows"""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = rig25._trunk_mat(name, png, hexc) if png else rig25.mat(name, hexc, 0.7)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    base = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].is_linked else None
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(d.outputs[0], s2r.inputs[0])
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(s2r.outputs["Color"], bw.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (0.72, 0.74, 0.82, 1)   # shade, a little cool
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.18, (1.0, 1.0, 1.0, 1)
    nt.links.new(bw.outputs[0], ramp.inputs["Fac"])
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    mx.inputs["Factor"].default_value = 1.0
    if base is not None:
        nt.links.new(base, mx.inputs["A"])
    else:
        mx.inputs["A"].default_value = tuple(b.inputs["Base Color"].default_value)
    nt.links.new(ramp.outputs["Color"], mx.inputs["B"])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(mx.outputs["Result"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def _ink_mat(hexc):
    m = bpy.data.materials.get("rig_chef_ink_hull")
    if m is None:
        m = rig25.mat("rig_chef_ink_hull", hexc, 1.0)
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        em = nt.nodes.new("ShaderNodeEmission")
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        em.inputs["Color"].default_value = tuple(b.inputs["Base Color"].default_value)
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        m.use_backface_culling = True
    return m


class ChefRig:
    """the 3D body of one cook. Built at the origin facing -Y in rest pose; placed and posed per frame by pose()."""

    def __init__(self, cid, who, v, coll):
        S = style_of(who)
        o = S.outfit(who, v)
        B = S.BUILD[o.get("build", "adult")]
        self.cid, self.coll, self.parts, self.S = cid, coll, [], S
        zz = rig25.zz
        neck, tb, tw0, tw1 = B["neck"], B["tb"], B["tw0"], B["tw1"]
        hip_z, neck_z, sh_z = zz(tb - 8), zz(neck), zz(neck + 28)
        self.head_z = zz(B["hc"])
        self.sh = [Vector((-(tw0 - 8) * SU, 0.0, sh_z)), Vector(((tw0 - 8) * SU, 0.0, sh_z))]
        rx = (tw1 * 1.12 + 16) * SU
        self.rest = [Vector((-rx, -0.03, zz(tb - 40))), Vector((rx, -0.03, zz(tb - 40)))]
        lx = (tw1 * 0.42 + 2) * SU
        self.hip = [Vector((-lx, 0.0, hip_z)), Vector((lx, 0.0, hip_z))]
        self.ankle = [Vector((-lx, 0.0, 0.045)), Vector((lx, 0.0, 0.045))]
        bottom = zz(tb + B.get("apron", 0)) if o.get("apron") else zz(tb)
        self.trunk_top_depth = tw0 * SU * rig25.DEPTH
        chest_z = hip_z + 0.35 * (neck_z - hip_z)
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
            if parent:
                e.parent = eb[parent]
                e.use_connect = connect
            return e
        bone("Root", (0, 0, 0), (0, 0, 0.1))
        bone("Hips", (0, 0, hip_z - 0.1), (0, 0, chest_z), "Root")
        bone("Chest", (0, 0, chest_z), (0, 0, neck_z), "Hips", True)
        bone("Head", (0, 0, neck_z), (0, 0, neck_z + 0.25), "Chest", True)
        self.elbow, self.knee = [], []
        for i, s in SIDES:
            elbow = (self.sh[i] + self.rest[i]) / 2 + Vector((0, 0.06, 0))     # elbows bend backward
            knee = (self.hip[i] + self.ankle[i]) / 2 + Vector((0, -0.05, 0))   # knees bend forward
            self.elbow.append(elbow)
            self.knee.append(knee)
            bone(f"UpperArm.{s}", self.sh[i], elbow, "Chest")
            bone(f"Forearm.{s}", elbow, self.rest[i], f"UpperArm.{s}", True)
            bone(f"Thigh.{s}", self.hip[i], knee, "Hips")
            bone(f"Shin.{s}", knee, self.ankle[i], f"Thigh.{s}", True)
        bpy.ops.object.mode_set(mode="OBJECT")
        # ---- meshes, bone-parented while the armature shows its REST pose (no IK yet): no offset (FEEDBACK #35)
        ad.pose_position = "REST"
        view.update()
        ink, skin = S.INK, o["skin"]
        m_ink = _toon(f"rigc_ink_{who}{v}", ink)
        m_skin = _toon(f"rigc_skin_{who}{v}", skin)
        m_leg = _toon(f"rigc_leg_{who}{v}", o.get("trousers") or o.get("legs", ink))
        m_shoe = _toon(f"rigc_shoe_{who}{v}", o.get("shoes", "#2a1c18"))
        png = card_png(who, v, 1, layer="torso")
        m_front = _toon(f"rigc_trunk_{who}{v}", o.get("apron") or o.get("jacket", "#f4efe4"), png)
        m_back = _toon(f"rigc_back_{who}{v}", o.get("jacket", "#f4efe4"))
        trunk = self._add(rig25._trunk(f"R3-{cid}-trunk", bottom, neck_z + 0.01, tw1 * SU * 1.04, tw0 * SU), "Chest", [m_front, m_back])
        trunk.data.materials.append(_ink_mat(ink))
        hull = trunk.modifiers.new("ink_hull", "SOLIDIFY")
        hull.thickness, hull.offset, hull.use_flip_normals, hull.use_rim = OUTLINE_M, 1.0, True, False
        hull.material_offset = len(trunk.data.materials) - 1
        for i, s in SIDES:
            self._add(rig25._tube(f"R3-{cid}-upper{s}", self.sh[i], self.elbow[i], ARM_R), f"UpperArm.{s}", [m_ink])
            self._add(rig25._tube(f"R3-{cid}-fore{s}", self.elbow[i], self.rest[i], ARM_R), f"Forearm.{s}", [m_ink])
            hand = self._add(rig25._ball(f"R3-{cid}-hand{s}", self.rest[i], HAND_R, 1.0, 0.8, 1.0), f"Forearm.{s}", [m_skin])
            hand.data.materials.append(_ink_mat(ink))
            hh = hand.modifiers.new("ink_hull", "SOLIDIFY")
            hh.thickness, hh.offset, hh.use_flip_normals, hh.use_rim = OUTLINE_M * 0.6, 1.0, True, False
            hh.material_offset = 1
            self._add(rig25._tube(f"R3-{cid}-thigh{s}", self.hip[i], self.knee[i], LEG_R), f"Thigh.{s}", [m_leg])
            self._add(rig25._tube(f"R3-{cid}-shin{s}", self.knee[i], self.ankle[i], LEG_R), f"Shin.{s}", [m_leg])
            self._add(rig25._ball(f"R3-{cid}-shoe{s}", self.ankle[i] + Vector((0, -0.035, -0.02)), 0.05, 0.75, 1.3, 0.55), f"Shin.{s}", [m_shoe])
        # ---- IK: hands reach their targets (with a little stretch), feet pinned under the body
        self.targets = {}
        for i, s in SIDES:
            for kind, bn, start in (("IK_Hand", "Forearm", self.rest[i]), ("IK_Foot", "Shin", self.ankle[i])):
                e = bpy.data.objects.new(f"{kind}.{s}-{cid}", None)
                e.empty_display_size = 0.04
                e.location = start
                coll.objects.link(e)
                c = self.arm.pose.bones[f"{bn}.{s}"].constraints.new("IK")
                c.target, c.chain_count = e, 2
                if kind == "IK_Hand":
                    c.use_stretch = True
                    for b in (f"UpperArm.{s}", f"Forearm.{s}"):
                        self.arm.pose.bones[b].ik_stretch = ARM_STRETCH
                self.targets[(kind, i)] = e
        ad.pose_position = "POSE"
        view.update()
        self._vis = None

    def _add(self, me, bone, mats):
        for m in mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(me.name, me)
        self.coll.objects.link(ob)
        ob.parent, ob.parent_type, ob.parent_bone = self.arm, "BONE", bone
        bpy.context.view_layer.update()
        ob.matrix_world = Matrix.Identity(4)      # rest-pose world placement, kept under the bone
        ob["ink3d"] = 1
        self.parts.append(ob)
        return ob

    # ---- helpers for blender/shot.py
    def hand_targets(self):
        return {i: self.targets[("IK_Hand", i)] for i in (0, 1)}

    def hand_point(self, i):
        """world centre of hand i: the tail of its forearm bone after IK"""
        pb = self.arm.pose.bones[f"Forearm.{'LR'[i]}"]
        return self.arm.matrix_world @ pb.tail

    def head_socket(self):
        """(armature, bone name) the head card's CAST- empty is parented to"""
        return self.arm, "Head"

    def pose(self, fr, at, yaw, chest_deg=0.0, head_deg=0.0, nod=0.0, hands=(None, None), visible=True):
        """place the body at `at` turned `yaw` (radians, 0 = facing -Y), the chest turned chest_deg from the hips
        (clamped to +-CHEST_MAX), the head turned head_deg from the chest and lifted `nod` metres; hands = world points
        for the IK targets (None = hanging at rest, or held by attach_hand_to_prop)"""
        if at is not None:
            self.arm.location = at
            self.arm.rotation_euler = (0.0, 0.0, yaw)
            self.arm.keyframe_insert("location", frame=fr)
            self.arm.keyframe_insert("rotation_euler", frame=fr)
            ch = self.arm.pose.bones["Chest"]
            ch.rotation_mode = "XYZ"
            ch.rotation_euler = (0.0, math.radians(max(-CHEST_MAX, min(CHEST_MAX, chest_deg))), 0.0)   # about the bone's own up axis
            ch.keyframe_insert("rotation_euler", frame=fr)
            hd = self.arm.pose.bones["Head"]
            hd.rotation_mode = "XYZ"
            hd.rotation_euler = (0.0, math.radians(head_deg), 0.0)
            hd.location = (0.0, nod, 0.0)
            hd.keyframe_insert("rotation_euler", frame=fr)
            hd.keyframe_insert("location", frame=fr)
            R = Matrix.Rotation(yaw, 4, "Z")
            for i in (0, 1):
                h = self.targets[("IK_Hand", i)]
                h.location = hands[i] if hands[i] is not None else at + R @ self.rest[i]
                h.keyframe_insert("location", frame=fr)
                f = self.targets[("IK_Foot", i)]
                f.location = at + R @ self.ankle[i]
                f.keyframe_insert("location", frame=fr)
        if visible != self._vis or fr % 30 == 0:
            for ob in self.parts:
                ob.hide_render = ob.hide_viewport = not visible
                ob.keyframe_insert("hide_render", frame=fr)
                ob.keyframe_insert("hide_viewport", frame=fr)
            self._vis = visible


def attach_hand_to_prop(rig, side, target_empty, influence=1.0, frame=None):
    """the hand `side` (0 = left of the drawing, 1 = right) holds the tool: its IK target copies the location of
    `target_empty` (an Empty on the handle, e.g. GRIP-ladle) with this influence; keyed at `frame` when given (0 -> 1
    on the frame the hand takes the tool). Returns the constraint."""
    tgt = rig.targets[("IK_Hand", side)]
    name = f"hold-{target_empty.name}"
    c = tgt.constraints.get(name) or tgt.constraints.new("COPY_LOCATION")
    c.name, c.target, c.influence = name, target_empty, influence
    if frame is not None:
        c.keyframe_insert("influence", frame=frame)
    return c
