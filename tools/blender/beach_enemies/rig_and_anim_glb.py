"""Rig & Animate any .glb (e.g. Hunyuan3D-2 white_mesh.glb) directly in Blender -> 3D Run, Attack & Death GIF.

Demonstrates real 3D bone-driven animations (leg strides, knee bends, torso twist,
overhead heavy anchor cleave, and knees-first death collapse) at IdleRealm's exact
1:1 in-game SE scale (256x256 on wet coastal sand).

Run via Blender:
    A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/rig_and_anim_glb.py
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

import bpy
import mathutils

import common as C
from beach_enemies.voxelize_glb import _import_and_normalize

GLB_PATH = os.path.join(_REPO_ROOT, "reference_art", "enemies", "beach", "drowned_mariner_v1_white.glb")
OUT_DIR = os.path.join(_REPO_ROOT, "build", "mockups", "beach", "glb_3d_anim")
WORLD_HEIGHT = 1.65
SAMPLES = 16


def _apply_clean_clay_ao_material(obj: bpy.types.Object):
    """Crisp sculpted clay + Cycles AO material so 3D form & animation read unmistakably."""
    mat = bpy.data.materials.new("SculptClayAO")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Specular IOR Level"].default_value = 0.42

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.16

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.14, 0.17, 0.21, 1.0)
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (0.64, 0.69, 0.72, 1.0)

    nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    obj.data.materials.clear()
    obj.data.materials.append(mat)


def _seg_dist(p: mathutils.Vector, a: mathutils.Vector, b: mathutils.Vector) -> float:
    ab = b - a
    ab2 = ab.dot(ab)
    if ab2 < 1e-8:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab2))
    proj = a + ab * t
    return (p - proj).length


def build_humanoid_rig(mesh_obj: bpy.types.Object) -> bpy.types.Object:
    """Create a 12-bone humanoid armature and bind clean anatomical vertex weights (anchor -> r_lower)."""
    arm_data = bpy.data.armatures.new("MarinerRigData")
    arm_obj = bpy.data.objects.new("MarinerRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    bones_spec = [
        # (name, parent, head, tail)
        ("root",    None,      (0.0,   0.0,  0.00), (0.0,   0.0,  0.14)),
        ("pelvis",  "root",    (0.0,   0.0,  0.76), (0.0,   0.0,  0.92)),
        ("spine",   "pelvis",  (0.0,   0.0,  0.92), (0.0,   0.0,  1.26)),
        ("head",    "spine",   (0.0,  -0.02, 1.26), (0.0,  -0.04, 1.60)),
        ("l_upper", "spine",   (0.19,  0.0,  1.20), (0.26,  0.0,  0.94)),
        ("l_lower", "l_upper", (0.26,  0.0,  0.94), (0.28, -0.06, 0.64)),
        ("r_upper", "spine",   (-0.19, 0.0,  1.20), (-0.26, 0.0,  0.94)),
        ("r_lower", "r_upper", (-0.26, 0.0,  0.94), (-0.34,-0.08, 0.44)),
        ("l_thigh", "pelvis",  (0.10,  0.0,  0.76), (0.12,  0.0,  0.40)),
        ("l_shin",  "l_thigh", (0.12,  0.0,  0.40), (0.12, -0.02, 0.04)),
        ("r_thigh", "pelvis",  (-0.10, 0.0,  0.76), (-0.11, 0.0,  0.40)),
        ("r_shin",  "r_thigh", (-0.11, 0.0,  0.40), (-0.11,-0.02, 0.04)),
    ]

    eb = arm_data.edit_bones
    created = {}
    for name, parent, h, t in bones_spec:
        b = eb.new(name)
        b.head = mathutils.Vector(h)
        b.tail = mathutils.Vector(t)
        if parent:
            b.parent = created[parent]
        created[name] = b

    bpy.ops.object.mode_set(mode="OBJECT")

    # Assign clean spatial vertex weights so the anchor ONLY follows r_lower and legs move cleanly!
    mesh_obj.vertex_groups.clear()
    vgs = {name: mesh_obj.vertex_groups.new(name=name) for name, _, _, _ in bones_spec}

    seg_map = {name: (mathutils.Vector(h), mathutils.Vector(t)) for name, _, h, t in bones_spec if name != "root"}

    for v in mesh_obj.data.vertices:
        p = v.co
        # Cleanly isolate the ENTIRE ship's anchor (shank + both flukes extending up to x=-0.13 in front of boot) -> r_lower!
        if (p.x < -0.20 and p.z < 0.80) or (p.x < -0.12 and p.y < -0.10 and p.z < 0.44):
            vgs["r_lower"].add([v.index], 1.0, "REPLACE")
            continue
        # Isolate head/hood above collar -> head
        if p.z > 1.28:
            vgs["head"].add([v.index], 1.0, "REPLACE")
            continue

        # Tighter, more rigid anatomical weights (sigma = 0.048u) so limbs & coat move solidly instead of rubbery slinky!
        candidates = []
        if p.z >= 0.78:
            candidates.extend(["spine", "pelvis"])
            if p.x > 0.16:
                candidates.extend(["l_upper", "l_lower"])
            elif p.x < -0.16:
                candidates.extend(["r_upper", "r_lower"])
        else:
            candidates.append("pelvis")
            if p.x >= 0.0:
                candidates.extend(["l_thigh", "l_shin"])
                if p.x > 0.21 and p.z > 0.46:
                    candidates.append("l_lower")
            else:
                candidates.extend(["r_thigh", "r_shin"])
                if p.x < -0.20 and p.z > 0.46:
                    candidates.append("r_lower")

        scores = []
        for cname in candidates:
            a, b = seg_map[cname]
            d = _seg_dist(p, a, b)
            w = math.exp(-(d * d) / (2.0 * 0.048 * 0.048))
            scores.append((cname, w))

        tot = sum(w for _, w in scores)
        if tot < 1e-8:
            vgs["spine"].add([v.index], 1.0, "REPLACE")
        else:
            for cname, w in scores:
                wn = w / tot
                if wn > 0.05:
                    vgs[cname].add([v.index], wn, "REPLACE")

    # Bind mesh to armature
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj

    # Set pose bones to XYZ Euler
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"

    return arm_obj


def _reset_pose(arm: bpy.types.Object):
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)


def _rot(arm: bpy.types.Object, bone: str, rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0):
    arm.pose.bones[bone].rotation_euler = (math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg))


def pose_mariner(arm: bpy.types.Object, anim: str, frame_idx: int, n_frames: int):
    _reset_pose(arm)
    t = frame_idx / float(max(n_frames, 1))
    ph = t * 2.0 * math.pi

    if anim == "run":
        # Real 3D shambling walk/run cycle: alternating thighs, knee bends, torso twist & arm swing!
        s = math.sin(ph)
        c = math.cos(ph)
        bob = abs(c) * 0.045
        arm.pose.bones["pelvis"].location = (0.0, 0.0, bob)
        _rot(arm, "pelvis", rx_deg=5.0, rz_deg=10.0 * s)
        _rot(arm, "spine",  rx_deg=10.0 + 4.0 * abs(s), rz_deg=-14.0 * s)
        _rot(arm, "head",   rx_deg=-8.0, rz_deg=6.0 * s)

        # Right leg (-X) & Left leg (+X) alternating stride + knee flexion on lift!
        _rot(arm, "r_thigh", rx_deg=28.0 * s)
        _rot(arm, "r_shin",  rx_deg=-38.0 * max(0.0, -c))
        _rot(arm, "l_thigh", rx_deg=-28.0 * s)
        _rot(arm, "l_shin",  rx_deg=-38.0 * max(0.0, c))

        # Arms counter-swing (right arm heavier with anchor!)
        _rot(arm, "r_upper", rx_deg=-16.0 * s, ry_deg=6.0)
        _rot(arm, "r_lower", rx_deg=14.0 + 10.0 * max(0.0, -s))
        _rot(arm, "l_upper", rx_deg=24.0 * s,  ry_deg=-6.0)
        _rot(arm, "l_lower", rx_deg=18.0 + 12.0 * max(0.0, s))

    elif anim == "swing":
        # Grounded heavy horizontal/diagonal anchor heave (no over-twisting fused shoulder/boot!)
        keys = [
            # (pelv_z, sp_rx, sp_rz, ru_rx, ru_ry, rl_rx, lu_rx, ll_rx, rt_rx, lt_rx)
            ( 0.01, -4.0,  -16.0,  34.0,  16.0,  18.0, -14.0,  14.0,  -6.0,   6.0),
            ( 0.02, -8.0,  -26.0,  58.0,  22.0,  26.0, -22.0,  20.0,  -8.0,   8.0),
            ( 0.00,  8.0,    8.0,  10.0,   8.0,  10.0,  14.0,  12.0,   6.0,  -6.0),
            (-0.04, 18.0,   26.0, -34.0,  -8.0,   6.0,  24.0,  10.0,  12.0, -10.0),
            (-0.02, 12.0,   16.0, -20.0,  -4.0,   8.0,  16.0,  10.0,   8.0,  -6.0),
            ( 0.00,  4.0,    4.0,  -6.0,   0.0,   4.0,   4.0,   6.0,   2.0,  -2.0),
        ]
        pz, srx, srz, rurx, rury, rlrx, lurx, llrx, rtrx, ltrx = keys[min(frame_idx, len(keys) - 1)]
        arm.pose.bones["pelvis"].location = (0.0, 0.0, pz)
        _rot(arm, "spine",   rx_deg=srx, rz_deg=srz)
        _rot(arm, "head",    rx_deg=-srx * 0.35, rz_deg=-srz * 0.30)
        _rot(arm, "r_upper", rx_deg=rurx, ry_deg=rury)
        _rot(arm, "r_lower", rx_deg=rlrx)
        _rot(arm, "l_upper", rx_deg=lurx, ry_deg=-8.0)
        _rot(arm, "l_lower", rx_deg=llrx)
        _rot(arm, "r_thigh", rx_deg=rtrx)
        _rot(arm, "l_thigh", rx_deg=ltrx)

    elif anim == "die":
        # Heavy rigid backward-sideways topple onto the ground (zero slinky folding!)
        u = min(1.0, frame_idx / float(max(n_frames - 1, 1)))
        # Gravity-accelerated fall curve
        fall = u * u
        arm.pose.bones["root"].location = (0.0, 0.35 * fall, 0.14 * fall)
        _rot(arm, "root",    rx_deg=-86.0 * fall, ry_deg=14.0 * fall)
        # Subtle natural limb relaxation on impact
        _rot(arm, "spine",   rx_deg=-8.0 * fall)
        _rot(arm, "head",    rx_deg=-12.0 * fall)
        _rot(arm, "r_thigh", rx_deg=12.0 * fall)
        _rot(arm, "r_shin",  rx_deg=-16.0 * fall)
        _rot(arm, "l_thigh", rx_deg=18.0 * fall)
        _rot(arm, "l_shin",  rx_deg=-22.0 * fall)
        _rot(arm, "r_upper", rx_deg=14.0 * fall, ry_deg=24.0 * fall)
        _rot(arm, "l_upper", rx_deg=18.0 * fall, ry_deg=-28.0 * fall)

    bpy.context.view_layer.update()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene = C.reset()
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9

    C.camera(256, 256, base_from_bottom=60, ss=1)
    C.lights()
    C.shadow_catcher()

    mesh_obj = _import_and_normalize(GLB_PATH, WORLD_HEIGHT, 0.0)
    # Decimate smoothly to ~18k faces for ultra-fast rigging & crisp Cycles rendering
    if len(mesh_obj.data.polygons) > 22000:
        dec = mesh_obj.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = 18000.0 / float(len(mesh_obj.data.polygons))
        bpy.ops.object.select_all(action="DESELECT")
        mesh_obj.select_set(True)
        bpy.context.view_layer.objects.active = mesh_obj
        bpy.ops.object.modifier_apply(modifier=dec.name)

    _apply_clean_clay_ao_material(mesh_obj)
    arm = build_humanoid_rig(mesh_obj)
    # Face SE in IdleRealm camera
    arm.rotation_euler = (0.0, 0.0, math.pi / 2.0)

    anims = [("run", 8), ("swing", 6), ("die", 6)]
    for aname, count in anims:
        for i in range(count):
            pose_mariner(arm, aname, i, count)
            out_p = os.path.join(OUT_DIR, f"{aname}_{i:02d}.png")
            C.render(out_p)

    print(f"[rig_and_anim_glb] Rendered 20 3D SE frames -> {OUT_DIR}")


if __name__ == "__main__":
    main()
