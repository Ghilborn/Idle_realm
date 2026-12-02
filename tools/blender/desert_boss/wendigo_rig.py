"""Desert Dungeon Boss — THE CRIMSON WENDIGO v3 29-Bone Quadrupedal Armature & 32-Frame Animations.

Bridges `build_crimson_wendigo.py` (`VOX_SIZE = 1/168 u`, quadrupedal all-fours rest stance,
sculpted non-cylindrical bony/sinewy arms, shorter crouched hind legs & elongated low-sloping torso)
onto a clean 29-bone Blender armature with part-isolated smooth voxel skinning and the 32-frame layout:
  - `stance`     ( 4 frames, cols  0.. 3): low coiled quadrupedal all-fours crouch, all 4 limbs on Z=0
  - `run`        (10 frames, cols  4..13): fluid fast all-fours predator crawl / loping stalk-prowl
  - `wide_slash` ( 6 frames, cols 14..19): 3-limb grounded brace (left hand planted!) + HUGE one-arm right swipe
  - `lunge_bite` ( 6 frames, cols 20..25): flatten on all fours -> low quadrupedal forward lunge + one-arm left rake & open jaws
  - `die`        ( 6 frames, cols 26..31): natural collapse from all fours onto its side

Canonical Coordinate Frame (1 unit = 1 voxel, VOX_SIZE = 1/168 u):
  - -Y: front facing viewer (SE camera looks front-right 3/4 via `row_yaws[5] + pi`)
  - +Y: back (trailing sinuous barbed tail & back woven sash)
  - +X: anatomical left (all-fours front arm, braced during wide_slash, raking arm during lunge_bite)
  - -X: anatomical right (all-fours front arm, huge 180-deg swipe arm during wide_slash)
  - +Z: up (Z = 0 ground plane)
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.render_engine import _make_voxel_material
from meadow_neon_v2.animals.quadruped_rig import (
    DIR_NAMES,
    _smoothstep,
    _assign_quad_weights_fast,
)
from desert_boss.build_crimson_wendigo import (
    VOX_SIZE,
    WENDIGO_JOINTS_V,
    WendigoSurfaceAssembly,
    PART_PELVIS,
    PART_LOINCLOTH,
    PART_SPINE1,
    PART_SPINE2,
    PART_NECK,
    PART_HEAD_SKULL,
    PART_JAW,
    PART_ANTLERS,
    PART_SPIRIT_RIBBONS,
    PART_UPPER_ARM_L,
    PART_FOREARM_L,
    PART_HAND_L,
    PART_CLAWS_L,
    PART_UPPER_ARM_R,
    PART_FOREARM_R,
    PART_HAND_R,
    PART_CLAWS_R,
    PART_THIGH_L,
    PART_SHIN_L,
    PART_FOOT_L,
    PART_THIGH_R,
    PART_SHIN_R,
    PART_FOOT_R,
    PART_TAIL1,
    PART_TAIL2,
    PART_TAIL3,
    PART_TAIL4,
)

# Exact 32-frame Crimson Wendigo dancer boss animation clip layout
ANIM_SPECS: list[tuple[str, int]] = [
    ("stance", 4),
    ("run", 10),
    ("wide_slash", 6),
    ("lunge_bite", 6),
    ("die", 6),
]

# Topological parent-before-child 29-bone quadrupedal hierarchy: (name, parent, visual_tail_offset_world)
WENDIGO_BONE_HIERARCHY: tuple[tuple[str, str | None, tuple[float, float, float]], ...] = (
    ("root",           None,          ( 0.0,   0.0,  0.22)),
    ("pelvis",         "root",        ( 0.0,  -0.18,  0.16)),
    ("loincloth",      "pelvis",      ( 0.0,  -0.06, -0.32)),
    ("spine1",         "pelvis",      ( 0.0,  -0.30,  0.24)),
    ("spine2",         "spine1",      ( 0.0,  -0.28,  0.18)),
    ("spirit_ribbons", "spine2",      ( 0.0,   0.26,  0.14)),
    ("neck",           "spine2",      ( 0.0,  -0.26,  0.08)),
    ("head",           "neck",        ( 0.0,  -0.26,  0.02)),
    ("jaw",            "head",        ( 0.0,  -0.22, -0.10)),
    ("antlers",        "head",        ( 0.0,   0.04,  0.42)),
    # Right Arm (-X, bent back-out elbow, planted solidly on Z=0)
    ("shoulder_r",     "spine2",      (-0.14, -0.04,  0.00)),
    ("upper_arm_r",    "shoulder_r",  (-0.16,  0.16, -0.44)),
    ("forearm_r",      "upper_arm_r", ( 0.10, -0.42, -0.46)),
    ("hand_r",         "forearm_r",   ( 0.02, -0.14, -0.10)),
    ("claws_r",        "hand_r",      ( 0.00, -0.26, -0.06)),
    # Left Arm (+X, bent back-out elbow, planted solidly on Z=0)
    ("shoulder_l",     "spine2",      ( 0.14, -0.04,  0.00)),
    ("upper_arm_l",    "shoulder_l",  ( 0.16,  0.10, -0.42)),
    ("forearm_l",      "upper_arm_l", (-0.06, -0.44, -0.48)),
    ("hand_l",         "forearm_l",   ( 0.00, -0.14, -0.10)),
    ("claws_l",        "hand_l",      ( 0.02, -0.26, -0.06)),
    # Right Digitigrade Leg (-X, short compact crouched haunch!)
    ("thigh_r",        "pelvis",      (-0.18, -0.26,  0.06)),
    ("shin_r",         "thigh_r",     (-0.06,  0.22, -0.30)),
    ("foot_r",         "shin_r",      (-0.04, -0.24, -0.12)),
    # Left Digitigrade Leg (+X, short compact crouched haunch!)
    ("thigh_l",        "pelvis",      ( 0.16, -0.28,  0.06)),
    ("shin_l",         "thigh_l",     ( 0.04,  0.20, -0.30)),
    ("foot_l",         "shin_l",      ( 0.04, -0.24, -0.12)),
    # Sinuous Barbed Tail (+Y)
    ("tail1",          "pelvis",      (-0.18,  0.22, -0.14)),
    ("tail2",          "tail1",       (-0.24,  0.18, -0.12)),
    ("tail3",          "tail2",       (-0.24, -0.12,  0.06)),
    ("tail4",          "tail3",       (-0.14, -0.22,  0.14)),
)

WENDIGO_BONE_NAMES: tuple[str, ...] = tuple(b[0] for b in WENDIGO_BONE_HIERARCHY)


# -----------------------------------------------------------------------------
# Part-Isolated Smooth Skinning Weights @ 1/168 u (Zero Tearing!)
# -----------------------------------------------------------------------------

def compute_wendigo_weights(
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized, part-isolated bone weights for every visible quad."""
    n = len(xv)
    weights = {b: np.zeros(n, dtype=np.float32) for b in WENDIGO_BONE_NAMES if b != "root"}

    def _dist_to(jname: str, m: np.ndarray) -> np.ndarray:
        jx, jy, jz = WENDIGO_JOINTS_V[jname]
        return np.sqrt((xv[m] - np.float32(jx)) ** 2 + (yv[m] - np.float32(jy)) ** 2 + (zv[m] - np.float32(jz)) ** 2)

    # 1. Pelvis -> 100% pelvis
    m = parts == np.uint8(PART_PELVIS)
    if np.any(m):
        weights["pelvis"][m] = np.float32(1.0)

    # 2. Navajo woven loincloth & ragged fur skirt -> smoothly welded to pelvis at top (Z>108), flowing below!
    m = parts == np.uint8(PART_LOINCLOTH)
    if np.any(m):
        t_flow = np.float32(1.0) - _smoothstep(104.0, 132.0, zv[m])
        weights["pelvis"][m] = np.float32(1.0) - t_flow
        weights["loincloth"][m] = t_flow

    # 3. Spine1 (elongated low-sloping quadrupedal waist: pelvis (0,132,128) -> spine1 (0,56,184) -> spine2 (0,-24,256))
    p_pel = WENDIGO_JOINTS_V["pelvis"]
    p_sp2 = WENDIGO_JOINTS_V["spine2"]
    sp_dy = float(p_sp2[1] - p_pel[1])
    sp_dz = float(p_sp2[2] - p_pel[2])
    sp_inv_l2 = np.float32(1.0 / max(sp_dy * sp_dy + sp_dz * sp_dz, 1.0))

    m = parts == np.uint8(PART_SPINE1)
    if np.any(m):
        s_sp = ((yv[m] - np.float32(p_pel[1])) * np.float32(sp_dy) + (zv[m] - np.float32(p_pel[2])) * np.float32(sp_dz)) * sp_inv_l2
        t1 = _smoothstep(0.08, 0.36, s_sp)
        t2 = _smoothstep(0.62, 0.90, s_sp)
        weights["pelvis"][m] = np.float32(1.0) - t1
        weights["spine1"][m] = t1 * (np.float32(1.0) - t2)
        weights["spine2"][m] = t1 * t2

    # 4. Spine2 (upper hunched chest, spiky mane, shoulder mantle & chest charms -> 100% spine2 except waist blend)
    m = parts == np.uint8(PART_SPINE2)
    if np.any(m):
        s_sp = ((yv[m] - np.float32(p_pel[1])) * np.float32(sp_dy) + (zv[m] - np.float32(p_pel[2])) * np.float32(sp_dz)) * sp_inv_l2
        is_talisman = (yv[m] < np.float32(-60.0)) & (zv[m] < np.float32(256.0))
        t_up = np.where(is_talisman, np.float32(1.0), _smoothstep(0.68, 0.92, s_sp))
        weights["spine1"][m] = np.float32(1.0) - t_up
        weights["spine2"][m] = t_up

    # 5. Neck (spine2 y=-24 -> neck y=-86 -> head y=-140)
    m = parts == np.uint8(PART_NECK)
    if np.any(m):
        ny = -yv[m]
        t_nk = _smoothstep(32.0, 76.0, ny)
        t_hd = _smoothstep(104.0, 136.0, ny)
        weights["spine2"][m] = np.float32(1.0) - t_nk
        weights["neck"][m] = t_nk * (np.float32(1.0) - t_hd)
        weights["head"][m] = t_nk * t_hd

    # 6. Skull, Jaw, Antlers, Spirit Ribbons -> 100% rigid on their dedicated bones!
    for pid, bname in (
        (PART_HEAD_SKULL, "head"),
        (PART_JAW, "jaw"),
        (PART_ANTLERS, "antlers"),
        (PART_SPIRIT_RIBBONS, "spirit_ribbons"),
    ):
        m = parts == np.uint8(pid)
        if np.any(m):
            weights[bname][m] = np.float32(1.0)

    # 7. Sculpted Anatomical Arms (shoulder -> upper_arm -> sharp bony elbow/forearm -> hand -> rigid claws!)
    for p_up, p_fo, p_ha, p_cl, s_tag in (
        (PART_UPPER_ARM_R, PART_FOREARM_R, PART_HAND_R, PART_CLAWS_R, "r"),
        (PART_UPPER_ARM_L, PART_FOREARM_L, PART_HAND_L, PART_CLAWS_L, "l"),
    ):
        m_up = parts == np.uint8(p_up)
        if np.any(m_up):
            d_sh = _dist_to(f"upper_arm_{s_tag}", m_up)
            d_el = _dist_to(f"forearm_{s_tag}", m_up)
            t_sh = _smoothstep(12.0, 34.0, d_sh)
            t_el = np.float32(1.0) - _smoothstep(6.0, 20.0, d_el)
            weights[f"shoulder_{s_tag}"][m_up] = np.float32(1.0) - t_sh
            weights[f"upper_arm_{s_tag}"][m_up] = t_sh * (np.float32(1.0) - t_el)
            weights[f"forearm_{s_tag}"][m_up] = t_sh * t_el

        m_fo = parts == np.uint8(p_fo)
        if np.any(m_fo):
            el_j = WENDIGO_JOINTS_V[f"forearm_{s_tag}"]
            wr_j = WENDIGO_JOINTS_V[f"hand_{s_tag}"]
            fx_d, fy_d, fz_d = wr_j[0] - el_j[0], wr_j[1] - el_j[1], wr_j[2] - el_j[2]
            fl_inv = np.float32(1.0 / max(math.sqrt(fx_d * fx_d + fy_d * fy_d + fz_d * fz_d), 1e-4))
            proj_fo = (
                (xv[m_fo] - np.float32(el_j[0])) * np.float32(fx_d)
                + (yv[m_fo] - np.float32(el_j[1])) * np.float32(fy_d)
                + (zv[m_fo] - np.float32(el_j[2])) * np.float32(fz_d)
            ) * fl_inv
            # Keep the sharp protruding olecranon elbow spur & elbow tufts crisp (~85% forearm) while smoothing crease!
            is_spur = proj_fo < np.float32(-3.0)
            t_el = np.where(is_spur, np.float32(0.85), np.float32(0.45) + np.float32(0.55) * _smoothstep(-3.0, 18.0, proj_fo))
            weights[f"upper_arm_{s_tag}"][m_fo] = np.float32(1.0) - t_el
            weights[f"forearm_{s_tag}"][m_fo] = t_el

        m_ha = parts == np.uint8(p_ha)
        if np.any(m_ha):
            d_wr = _dist_to(f"hand_{s_tag}", m_ha)
            t_ha = _smoothstep(4.0, 18.0, d_wr)
            weights[f"forearm_{s_tag}"][m_ha] = np.float32(1.0) - t_ha
            weights[f"hand_{s_tag}"][m_ha] = t_ha

        m_cl = parts == np.uint8(p_cl)
        if np.any(m_cl):
            weights[f"claws_{s_tag}"][m_cl] = np.float32(1.0)

    # 8. Shorter Digitigrade Legs (pelvis -> thigh -> shin -> foot)
    for p_th, p_sh, p_ft, s_tag in (
        (PART_THIGH_R, PART_SHIN_R, PART_FOOT_R, "r"),
        (PART_THIGH_L, PART_SHIN_L, PART_FOOT_L, "l"),
    ):
        m_th = parts == np.uint8(p_th)
        if np.any(m_th):
            d_hip = _dist_to(f"thigh_{s_tag}", m_th)
            t_hip = _smoothstep(8.0, 32.0, d_hip)
            weights["pelvis"][m_th] = np.float32(1.0) - t_hip
            weights[f"thigh_{s_tag}"][m_th] = t_hip

        m_sh = parts == np.uint8(p_sh)
        if np.any(m_sh):
            d_kn = _dist_to(f"shin_{s_tag}", m_sh)
            t_kn = _smoothstep(10.0, 30.0, d_kn)
            weights[f"thigh_{s_tag}"][m_sh] = np.float32(1.0) - t_kn
            weights[f"shin_{s_tag}"][m_sh] = t_kn

        m_ft = parts == np.uint8(p_ft)
        if np.any(m_ft):
            d_an = _dist_to(f"foot_{s_tag}", m_ft)
            is_upper_an = zv[m_ft] > np.float32(54.0)
            t_ft = np.where(is_upper_an, _smoothstep(4.0, 18.0, d_an), np.float32(1.0))
            weights[f"shin_{s_tag}"][m_ft] = np.float32(1.0) - t_ft
            weights[f"foot_{s_tag}"][m_ft] = t_ft

    # 9. Sinuous Barbed Tail (tail1 -> tail2 -> tail3 -> tail4)
    for pid, parent_b, cur_b, jname in (
        (PART_TAIL1, "pelvis", "tail1", "tail1"),
        (PART_TAIL2, "tail1",  "tail2", "tail2"),
        (PART_TAIL3, "tail2",  "tail3", "tail3"),
        (PART_TAIL4, "tail3",  "tail4", "tail4"),
    ):
        m = parts == np.uint8(pid)
        if np.any(m):
            d_j = _dist_to(jname, m)
            t_seg = _smoothstep(6.0, 24.0, d_j)
            weights[parent_b][m] = np.float32(1.0) - t_seg
            weights[cur_b][m] = t_seg

    # Strictly normalize every quad's weights to sum to 1.0
    total = np.zeros(n, dtype=np.float32)
    for w in weights.values():
        total += w
    inv_t = np.where(total > np.float32(1e-5), np.float32(1.0) / np.maximum(total, np.float32(1e-5)), np.float32(0.0))
    for b in weights:
        weights[b] *= inv_t
    zero_m = total <= np.float32(1e-5)
    if np.any(zero_m):
        weights["spine2"][zero_m] = np.float32(1.0)

    return weights


# -----------------------------------------------------------------------------
# Build Skinned Blender Armature & Culled-Quad Voxel Meshes from Assembly
# -----------------------------------------------------------------------------

def build_skinned_wendigo(assembly: WendigoSurfaceAssembly):
    """Create 29-bone dancer Blender Armature + culled-quad smooth-skinned meshes from per-part assembly."""
    import bpy
    import mathutils

    assembly.finalize()
    height_v, _k_min, _k_max = assembly.height_voxels()
    vs = float(assembly.vox_size)

    # 1. Create Blender Armature
    arm_data = bpy.data.armatures.new("CrimsonWendigo_Armature")
    arm_obj = bpy.data.objects.new("CrimsonWendigo_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for bname, parent_name, tail_off in WENDIGO_BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = WENDIGO_JOINTS_V[bname]
        head = mathutils.Vector((jx * vs, jy * vs, jz * vs))
        eb.head = head
        eb.tail = head + mathutils.Vector(tail_off)
        eb.roll = 0.0
        eb.use_connect = False
        if parent_name is not None:
            eb.parent = edit_bones[parent_name]
        edit_bones[bname] = eb

    bpy.ops.object.mode_set(mode="OBJECT")

    rest_ml = {}
    rest_ml_inv = {}
    for bname in WENDIGO_BONE_NAMES:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # 2. Build culled-quad meshes grouped by material ID directly from assembly buffers!
    mesh_objs = []
    emissive_mat = None
    total_quads = 0

    for _mat_id, mspec, (all_verts, all_cols, all_xv, all_yv, all_zv, all_parts) in assembly.iter_material_meshes():
        n_quads = len(all_xv)
        if n_quads == 0:
            continue
        total_quads += n_quads

        mesh = bpy.data.meshes.new(f"Wendigo_{mspec['name']}_Mesh")
        mesh.vertices.add(len(all_verts))
        mesh.vertices.foreach_set("co", all_verts.ravel())

        n_loops = n_quads * 4
        mesh.loops.add(n_loops)
        mesh.loops.foreach_set("vertex_index", np.arange(n_loops, dtype=np.int32))

        mesh.polygons.add(n_quads)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n_loops, 4, dtype=np.int32))
        mesh.polygons.foreach_set("loop_total", np.full(n_quads, 4, dtype=np.int32))
        mesh.update()

        col_attr = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
        col_attr.data.foreach_set("color", all_cols.ravel())

        mat = _make_voxel_material(mspec)
        if mspec.get("emission_strength", 0.0) > 0.0:
            emissive_mat = mat
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(f"Wendigo_{mspec['name']}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        q_weights = compute_wendigo_weights(all_xv, all_yv, all_zv, all_parts)
        _assign_quad_weights_fast(obj, q_weights, quant_steps=24)
        mesh_objs.append(obj)

    info = {
        "species": "crimson_wendigo",
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "joints_v": WENDIGO_JOINTS_V,
        "total_quads": total_quads,
        "height_v": height_v,
        "world_h": height_v * vs,
        "emissive_mat": emissive_mat,
    }
    return arm_obj, mesh_objs, info


# -----------------------------------------------------------------------------
# Pose Application & Keyframing
# -----------------------------------------------------------------------------

def find_emission_input(em_mat):
    if em_mat is None or not em_mat.use_nodes:
        return None
    for node in em_mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
            return node.inputs["Emission Strength"]
    return None


def apply_wendigo_pose(
    arm_obj,
    info: dict,
    pose: dict,
    yaw: float = 0.0,
) -> None:
    """Apply canonical XYZ Euler bone deltas, bone offsets, and spirit-ribbon emission strength."""
    import bpy
    import mathutils

    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    pose_bones = arm_obj.pose.bones

    rloc = mathutils.Vector(pose.get("root_loc", (0.0, 0.0, 0.0)))
    rot_z = mathutils.Matrix.Rotation(yaw, 3, "Z")
    arm_obj.location = rot_z @ rloc
    arm_obj.rotation_euler = (0.0, 0.0, yaw)

    for bname in WENDIGO_BONE_NAMES:
        pb = pose_bones[bname]
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        R_can = mathutils.Euler(
            (math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])), "XYZ"
        ).to_matrix().to_4x4()

        scl_key = f"{bname}_scale"
        if scl_key in pose:
            sv = float(pose[scl_key])
            S_can = mathutils.Matrix.Diagonal((sv, sv, sv, 1.0))
        else:
            S_can = mathutils.Matrix.Identity(4)

        loc_key = f"{bname}_loc"
        if loc_key in pose:
            px, py, pz = pose[loc_key]
            T_can = mathutils.Matrix.Translation((px, py, pz)) @ R_can @ S_can
        else:
            T_can = R_can @ S_can

        head_p = rest_ml[bname].translation
        T_world = mathutils.Matrix.Translation(head_p) @ T_can @ mathutils.Matrix.Translation(-head_p)
        mb = rest_ml_inv[bname] @ T_world @ rest_ml[bname]
        loc, rot_q, scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q
        pb.scale = scl

    em_input = find_emission_input(info.get("emissive_mat"))
    if em_input is not None:
        em_input.default_value = float(pose.get("emission", 1.32))

    bpy.context.view_layer.update()


def keyframe_wendigo_state(arm_obj, frame_num: int, em_input) -> None:
    """Insert keyframes on armature transform, all 29 pose bones, and spirit-ribbon emission."""
    arm_obj.keyframe_insert("location", frame=frame_num)
    arm_obj.keyframe_insert("rotation_euler", frame=frame_num)
    pose_bones = arm_obj.pose.bones
    for bname in WENDIGO_BONE_NAMES:
        pb = pose_bones[bname]
        pb.keyframe_insert("location", frame=frame_num)
        pb.keyframe_insert("rotation_quaternion", frame=frame_num)
        pb.keyframe_insert("scale", frame=frame_num)
    if em_input is not None:
        em_input.keyframe_insert("default_value", frame=frame_num)


# -----------------------------------------------------------------------------
# 32-Frame Quadrupedal Boss Animations: stance(4), run(10), wide_slash(6), lunge_bite(6), die(6)
# -----------------------------------------------------------------------------

def get_wendigo_pose(anim: str, i: int) -> dict:
    """Return canonical pose dictionary for Crimson Wendigo quadrupedal boss animation `anim` at frame `i`."""

    if anim == "stance":
        # 4-frame low coiled all-fours crouch — ALL FOUR LIMBS planted cleanly on Z = 0!
        if i == 0:
            return {"emission": 1.32}

        ph = (i / 4.0) * math.tau
        s = math.sin(ph)
        c = math.cos(ph)
        return {
            "pelvis_loc":     (0.0, 0.012 * s, -0.024 * s),
            "pelvis":         ( 2.2 * s,  0.0,      1.5 * c),
            "thigh_l":        (-3.2 * s,  0.0,      0.0),
            "shin_l":         ( 4.2 * s,  0.0,      0.0),
            "foot_l":         (-1.0 * s,  0.0,      0.0),
            "thigh_r":        (-3.2 * s,  0.0,      0.0),
            "shin_r":         ( 4.2 * s,  0.0,      0.0),
            "foot_r":         (-1.0 * s,  0.0,      0.0),
            "spine1":         ( 2.5 * s,  1.2 * c, -1.5 * c),
            "spine2":         (-2.8 * s, -1.2 * c,  2.0 * c),
            "neck":           ( 2.0 * s,  0.0,      2.5 * c),
            "head":           (-2.5 * s,  3.0 * c, -3.5 * s),
            "jaw":            ( 5.0 + 6.5 * max(0.0, -c), 0.0, 0.0),
            "antlers":        ( 1.2 * c, -1.2 * s,  0.0),
            # Counter-flex both planted front arms slightly so hands stay solidly rooted on Z=0!
            "upper_arm_r":    ( 3.2 * s,  2.5 * s,  0.0),
            "forearm_r":      (-4.2 * s,  0.0,      0.0),
            "hand_r":         ( 1.0 * s,  0.0,      0.0),
            "upper_arm_l":    ( 3.2 * s, -2.5 * s,  0.0),
            "forearm_l":      (-4.2 * s,  0.0,      0.0),
            "hand_l":         ( 1.0 * s,  0.0,      0.0),
            "loincloth":      ( 3.5 * s,  2.5 * c,  0.0),
            "tail1":          ( 3.5 * s,  0.0,      8.0 * c),
            "tail2":          ( 3.0 * c,  0.0,     10.0 * s),
            "tail3":          (-3.0 * s,  0.0,     12.0 * c),
            "tail4":          ( 3.5 * c,  0.0,     -8.0 * s),
            "spirit_ribbons": ( 5.5 * s,  3.5 * c,  5.5 * c),
            "emission":       1.32 + 0.22 * max(0.0, -c),
        }

    if anim == "run":
        # 10-frame fluid, fast ALL-FOURS PREDATOR CRAWL / LOPING STALK-PROWL (ZERO bipedal jogging!)
        # Rotary quadrupedal feline-dancer gait: alternating front claw reach & pull while crouched hind
        # legs coil & drive forward beneath a low, sinuous counter-twisting spine!
        ph = (i / 10.0) * math.tau
        s = math.sin(ph)
        c = math.cos(ph)
        s2 = math.sin(2.0 * ph)
        c2 = math.cos(2.0 * ph)

        # Phase-staggered left/right arm & leg cycles for silky stalking rotary prowl
        sr = math.sin(ph)
        cr = math.cos(ph)
        sl = math.sin(ph + math.pi)
        cl = math.cos(ph + math.pi)
        # Hind legs slightly phase-shifted (~120 deg) behind front arms for authentic predator crawl
        shr = math.sin(ph + 2.15)
        chr_ = math.cos(ph + 2.15)
        shl = math.sin(ph + 2.15 + math.pi)
        chl = math.cos(ph + 2.15 + math.pi)

        # Lift each front claw slightly during forward reach swing (when s > 0), plant & pull when s < 0!
        lift_r = max(0.0, cr)
        lift_l = max(0.0, cl)
        bound_z = 0.055 * abs(s) - 0.035

        return {
            "pelvis_loc":     (0.0, -0.06 * c2, bound_z),
            "pelvis":         ( 5.0 + 4.5 * s2,   3.5 * s,  -10.0 * s),
            # Short crouched hind legs driving powerfully forward/back in low quadrupedal stride
            "thigh_r":        (-4.0 + 28.0 * shr, 0.0,        0.0),
            "shin_r":         ( 8.0 - 24.0 * chr_, 0.0,       0.0),
            "foot_r":         (12.0 * chr_,        0.0,       0.0),
            "thigh_l":        (-4.0 + 28.0 * shl, 0.0,        0.0),
            "shin_l":         ( 8.0 - 24.0 * chl,  0.0,       0.0),
            "foot_l":         (12.0 * chl,         0.0,       0.0),
            # Elongated gaunt spine stays LOW & HORIZONTAL, flexing & counter-twisting smoothly!
            "spine1":         ( 6.0 + 3.5 * s2,  -3.5 * s,   11.0 * s),
            "spine2":         ( 5.0 - 2.5 * s2,  -4.0 * s,   13.0 * s),
            # Head stabilized low & locked forward tracking prey!
            "neck":           (-9.0 - 2.0 * s2,   2.5 * s,   -8.0 * s),
            "head":           (-9.0 + 2.5 * c2,   3.5 * s,   -9.0 * s),
            "jaw":            (10.0 + 7.5 * abs(s), 0.0,      0.0),
            # Right Front Arm: reaches far forward low over sand -> plants -> pulls torso smoothly through!
            "shoulder_r":     ( 2.0 * sr,         4.0 * lift_r,  6.0 * sr),
            "upper_arm_r":    (-4.0 - 28.0 * sr,  8.0 + 10.0 * lift_r,  6.0 * sr),
            "forearm_r":      (-4.0 - 20.0 * lift_r + 14.0 * max(0.0, -sr), 4.0 * lift_r, 0.0),
            "hand_r":         (10.0 * sr,         0.0,       0.0),
            "claws_r":        (-8.0 * lift_r,     0.0,       0.0),
            # Left Front Arm: alternating reach & pull 180 deg out of phase!
            "shoulder_l":     ( 2.0 * sl,        -4.0 * lift_l, -6.0 * sl),
            "upper_arm_l":    (-4.0 - 28.0 * sl, -8.0 - 10.0 * lift_l, -6.0 * sl),
            "forearm_l":      (-4.0 - 20.0 * lift_l + 14.0 * max(0.0, -sl), -4.0 * lift_l, 0.0),
            "hand_l":         (10.0 * sl,         0.0,       0.0),
            "claws_l":        (-8.0 * lift_l,     0.0,       0.0),
            # Navajo loincloth & barbed tail streaming fluidly with quadrupedal crawl momentum
            "loincloth":      (16.0 + 6.0 * abs(s), -5.0 * s, -6.0 * s),
            "tail1":          (10.0,  0.0,  16.0 * s),
            "tail2":          ( 6.0,  0.0,  18.0 * c),
            "tail3":          ( 3.0,  0.0, -18.0 * s),
            "tail4":          (-3.0,  0.0, -14.0 * c),
            "spirit_ribbons": (14.0 + 5.0 * c, 0.0, -10.0 * s),
            "emission":       1.38 + 0.18 * abs(s),
        }

    if anim == "wide_slash":
        # 6-frame GROUNDED 3-LIMB BRACE (both hind legs + LEFT front hand planted firmly on sand!)
        # + HUGE ONE-ARM RIGHT-CLAW 180-deg cross-body swipe! (NEVER both arms flailing up in air!)
        frames = [
            {  # F0: Coil low on 3 limbs (left hand braced firmly on sand!), RIGHT ARM ONLY coiled back-right!
                "pelvis_loc":     (0.0,  0.04, -0.05),
                "pelvis":         (  4.0,   4.0, -12.0),
                "thigh_l":        ( -8.0,   0.0,   0.0),
                "shin_l":         ( 12.0,   0.0,   0.0),
                "thigh_r":        (-10.0,   0.0,   0.0),
                "shin_r":         ( 14.0,   0.0,   0.0),
                "spine1":         (  4.0,   3.0, -12.0),
                "spine2":         (  4.0,   4.0, -14.0),
                "neck":           ( -4.0,  -3.0,  16.0),
                "head":           ( -6.0,  -4.0,  18.0),
                "jaw":            (  4.0,   0.0,   0.0),
                # LEFT ARM firmly planted & braced on sand (counter-yawing against torso coil!)
                "shoulder_l":     (  2.0,  -4.0,  14.0),
                "upper_arm_l":    (  6.0,  -4.0,  16.0),
                "forearm_l":      ( -8.0,   0.0,   0.0),
                "hand_l":         (  2.0,   0.0,   0.0),
                # RIGHT ARM ONLY lifted & coiled far back-right ready to whip!
                "shoulder_r":     (  2.0,  14.0, -16.0),
                "upper_arm_r":    ( 14.0,  38.0, -30.0),
                "forearm_r":      (-22.0,  14.0, -22.0),
                "hand_r":         ( -8.0,   6.0,   0.0),
                "claws_r":        (-10.0,   0.0,   0.0),
                "loincloth":      (  8.0,  12.0,  14.0),
                "tail1":          (  6.0,   0.0, -16.0),
                "tail2":          (  6.0,   0.0, -18.0),
                "spirit_ribbons": ( -6.0,   8.0,  14.0),
                "emission":       1.46,
            },
            {  # F1: Explosive uncoil on 3 limbs — RIGHT ARM ONLY whips wide-out horizontally!
                "pelvis_loc":     (0.0, -0.02, -0.02),
                "pelvis":         (  4.0,   4.0,   4.0),
                "thigh_l":        ( -6.0,   0.0,   0.0),
                "shin_l":         (  8.0,   0.0,   0.0),
                "thigh_r":        (  6.0,   0.0,   0.0),
                "shin_r":         ( -4.0,   0.0,   0.0),
                "spine1":         (  4.0,   4.0,   8.0),
                "spine2":         (  4.0,   5.0,  12.0),
                "neck":           ( -4.0,  -3.0,  -8.0),
                "head":           ( -6.0,  -4.0, -10.0),
                "jaw":            ( 22.0,   0.0,   0.0),
                # LEFT ARM firmly planted & supporting weight on sand!
                "shoulder_l":     (  2.0,  -5.0, -10.0),
                "upper_arm_l":    (  6.0,  -6.0, -10.0),
                "forearm_l":      ( -8.0,   0.0,   0.0),
                "hand_l":         (  2.0,   0.0,   0.0),
                # RIGHT ARM ONLY firing wide-out horizontal with extended elbow!
                "shoulder_r":     ( -6.0,  18.0,   4.0),
                "upper_arm_r":    (-58.0,  54.0,   6.0),
                "forearm_r":      ( 32.0,  10.0,   6.0),
                "hand_r":         ( 12.0,   6.0,   6.0),
                "claws_r":        ( 10.0,   0.0,   0.0),
                "loincloth":      ( 14.0, -14.0, -14.0),
                "tail1":          (  8.0,   0.0,  16.0),
                "tail2":          (  6.0,   0.0,  20.0),
                "spirit_ribbons": ( 12.0, -10.0, -14.0),
                "emission":       1.64,
            },
            {  # F2: MID-ONE-ARM SWIPE (Tier-1 Showcase Panel 3!) — Left hand braced on sand, HUGE extended right-claw sweep!
                "pelvis_loc":     (0.0, -0.05, -0.01),
                "pelvis":         (  5.0,   4.0,   8.0),
                "thigh_l":        (-10.0,   0.0,   0.0),
                "shin_l":         ( 12.0,   0.0,   0.0),
                "thigh_r":        ( 10.0,   0.0,  -4.0),
                "shin_r":         ( -8.0,   0.0,   0.0),
                "spine1":         (  4.0,   4.0,  12.0),
                "spine2":         (  4.0,   6.0,  16.0),
                "neck":           ( -6.0,  -4.0, -12.0),
                "head":           ( -8.0,  -5.0, -16.0),
                "jaw":            ( 34.0,   0.0,   0.0),
                "antlers":        ( -2.0,   2.0,   4.0),
                # LEFT HAND FIRMLY PLANTED & BRACED ON SAND (3-limb grounded stance!)
                "shoulder_l":     (  2.0,  -6.0, -14.0),
                "upper_arm_l":    (  6.0,  -8.0, -16.0),
                "forearm_l":      ( -8.0,   0.0,   0.0),
                "hand_l":         (  2.0,   0.0,   0.0),
                # RIGHT ARM ONLY fully extended (+44 forearm pitch straightens elbow!) in a massive 180-deg scythe sweep!
                "shoulder_r":     (-10.0,  16.0,  14.0),
                "upper_arm_r":    (-84.0,  28.0,  20.0),
                "forearm_r":      ( 44.0,   8.0,   8.0),
                "hand_r":         ( 14.0,   4.0,   6.0),
                "claws_r":        ( 12.0,   0.0,   0.0),
                "loincloth":      ( 18.0, -24.0, -22.0),
                "tail1":          ( 10.0,   0.0,  22.0),
                "tail2":          (  8.0,   0.0,  26.0),
                "tail3":          (  4.0,   0.0,  22.0),
                "tail4":          (  0.0,   0.0,  18.0),
                "spirit_ribbons": ( 14.0, -12.0, -22.0),
                "emission":       1.70,
            },
            {  # F3: Full cross-body follow-through — right claw finishes raking left while left hand stays planted!
                "pelvis_loc":     (0.0, -0.06, -0.03),
                "pelvis":         (  6.0,   4.0,  14.0),
                "thigh_l":        ( -8.0,   0.0,   0.0),
                "shin_l":         ( 10.0,   0.0,   0.0),
                "thigh_r":        (  6.0,   0.0,   0.0),
                "shin_r":         ( -4.0,   0.0,   0.0),
                "spine1":         (  5.0,   4.0,  18.0),
                "spine2":         (  5.0,   6.0,  24.0),
                "neck":           ( -6.0,  -4.0, -18.0),
                "head":           ( -8.0,  -4.0, -22.0),
                "jaw":            ( 18.0,   0.0,   0.0),
                # LEFT HAND STILL FIRMLY PLANTED ON SAND!
                "shoulder_l":     (  2.0,  -6.0, -20.0),
                "upper_arm_l":    (  8.0,  -8.0, -22.0),
                "forearm_l":      (-10.0,   0.0,   0.0),
                "hand_l":         (  2.0,   0.0,   0.0),
                # RIGHT ARM ONLY completes dramatic extended cross-body scythe follow-through!
                "shoulder_r":     ( -8.0,   8.0,  22.0),
                "upper_arm_r":    (-76.0,   4.0,  46.0),
                "forearm_r":      ( 34.0,  -8.0,  14.0),
                "hand_r":         ( 10.0,   0.0,   8.0),
                "claws_r":        (  8.0,   0.0,   0.0),
                "loincloth":      ( 16.0, -18.0, -20.0),
                "tail1":          (  6.0,   0.0,  18.0),
                "tail2":          (  4.0,   0.0,  22.0),
                "spirit_ribbons": ( 12.0, -10.0, -18.0),
                "emission":       1.66,
            },
            {  # F4: Snapping right arm back down toward desert floor to re-plant on all fours
                "pelvis_loc":     (0.0, -0.02, -0.03),
                "pelvis":         (  4.0,   2.0,   6.0),
                "thigh_l":        ( -4.0,   0.0,   0.0),
                "shin_l":         (  6.0,   0.0,   0.0),
                "thigh_r":        ( -4.0,   0.0,   0.0),
                "shin_r":         (  6.0,   0.0,   0.0),
                "spine1":         (  3.0,   2.0,   8.0),
                "spine2":         (  3.0,   2.0,   8.0),
                "neck":           ( -3.0,   0.0,  -7.0),
                "head":           ( -4.0,   0.0,  -9.0),
                "jaw":            ( 10.0,   0.0,   0.0),
                "shoulder_l":     (  0.0,  -2.0,  -8.0),
                "upper_arm_l":    (  3.0,  -3.0,  -8.0),
                "forearm_l":      ( -4.0,   0.0,   0.0),
                "upper_arm_r":    (-24.0,  14.0,  14.0),
                "forearm_r":      ( 12.0,   4.0,   4.0),
                "loincloth":      (  8.0,  -8.0,  -8.0),
                "tail1":          (  4.0,   0.0,   8.0),
                "spirit_ribbons": (  6.0,  -6.0,  -8.0),
                "emission":       1.48,
            },
            {  # F5: Clean predatory settle back onto ALL FOURS!
                "pelvis_loc":     (0.0,  0.00, -0.01),
                "pelvis":         (  1.5,   0.0,   2.0),
                "spine1":         (  1.5,   0.0,   2.0),
                "spine2":         (  1.5,   0.0,   2.0),
                "head":           ( -2.0,   0.0,  -2.0),
                "jaw":            (  4.0,   0.0,   0.0),
                "upper_arm_r":    ( -3.0,   3.0,   4.0),
                "upper_arm_l":    (  1.0,  -1.0,  -2.0),
                "loincloth":      (  3.0,  -2.0,  -2.0),
                "emission":       1.36,
            },
        ]
        return frames[i]

    if anim == "lunge_bite":
        # 6-frame ALL-FOURS FLATTEN -> LOW QUADRUPEDAL FORWARD LUNGE + ONE-ARM LEFT-CLAW RAKE + OPEN JAWS!
        frames = [
            {  # F0: Flattens tight onto ALL FOURS low to desert sand, spring-loaded, jaw clenched tense
                "pelvis_loc":     (0.0,  0.14, -0.09),
                "pelvis":         (  8.0,   0.0,   0.0),
                "thigh_l":        (-14.0,   0.0,   0.0),
                "shin_l":         ( 18.0,   0.0,   0.0),
                "thigh_r":        (-14.0,   0.0,   0.0),
                "shin_r":         ( 18.0,   0.0,   0.0),
                "spine1":         (  8.0,   0.0,   0.0),
                "spine2":         (  6.0,   0.0,   0.0),
                "neck":           (-10.0,   0.0,   0.0),
                "head":           (-12.0,   0.0,   0.0),
                "jaw":            (-12.0,   0.0,   0.0),
                # Both front hands firmly gripping sand, elbows crouched deep out-back!
                "upper_arm_r":    ( 14.0,  10.0,  -6.0),
                "forearm_r":      (-18.0,   4.0,   0.0),
                "hand_r":         (  4.0,   0.0,   0.0),
                "upper_arm_l":    ( 14.0, -10.0,   6.0),
                "forearm_l":      (-18.0,  -4.0,   0.0),
                "hand_l":         (  4.0,   0.0,   0.0),
                "loincloth":      ( 14.0,   0.0,   0.0),
                "tail1":          ( 14.0,   0.0,   0.0),
                "tail2":          ( 12.0,   0.0,   0.0),
                "spirit_ribbons": ( 12.0,   0.0,   0.0),
                "emission":       1.50,
            },
            {  # F1: Low explosive quadrupedal forward spring — right hand pushes off low, LEFT ARM whips straight forward!
                "pelvis_loc":     (0.0, -0.04,  0.02),
                "pelvis":         (  8.0,  -2.0,  -4.0),
                "thigh_l":        ( 14.0,   0.0,   0.0),
                "shin_l":         (-10.0,   0.0,   0.0),
                "thigh_r":        ( 10.0,   0.0,   0.0),
                "shin_r":         ( -8.0,   0.0,   0.0),
                "spine1":         (  6.0,  -2.0,  -4.0),
                "spine2":         (  6.0,  -2.0,  -6.0),
                "neck":           (-12.0,   2.0,   4.0),
                "head":           (-16.0,   2.0,   6.0),
                "jaw":            ( 24.0,   0.0,   0.0),
                # RIGHT ARM stays low & braced/pushing off near ground!
                "upper_arm_r":    ( 10.0,   6.0,   4.0),
                "forearm_r":      (-10.0,   0.0,   0.0),
                # LEFT ARM ONLY shooting straight forward into lunge rake (+26 forearm pitch extends elbow!)
                "shoulder_l":     ( -8.0, -10.0,  -8.0),
                "upper_arm_l":    (-48.0, -14.0,  -8.0),
                "forearm_l":      ( 26.0,  -4.0,  -4.0),
                "hand_l":         (  8.0,   0.0,   0.0),
                "loincloth":      ( 22.0,   0.0,   0.0),
                "tail1":          ( 18.0,   0.0, -10.0),
                "tail2":          ( 12.0,   0.0, -12.0),
                "spirit_ribbons": ( 18.0,   0.0,   0.0),
                "emission":       1.68,
            },
            {  # F2: MID-ONE-ARM LUNGE / BITE (Tier-1 Showcase Panel 4!) — Low quadrupedal lunge, ONE-ARM left rake + JAWS WIDE OPEN!
                "pelvis_loc":     (0.0, -0.15,  0.05),
                "pelvis":         ( 10.0,  -3.0,  -4.0),
                "thigh_l":        ( 26.0,   0.0,   0.0),
                "shin_l":         (-22.0,   0.0,   0.0),
                "foot_l":         ( 20.0,   0.0,   0.0),
                "thigh_r":        ( 22.0,   0.0,   0.0),
                "shin_r":         (-18.0,   0.0,   0.0),
                "foot_r":         ( 18.0,   0.0,   0.0),
                "spine1":         (  6.0,  -3.0,  -6.0),
                "spine2":         (  6.0,  -4.0,  -8.0),
                "neck":           (-16.0,   2.0,   6.0),
                "head":           (-22.0,   3.0,   8.0),
                "jaw":            ( 46.0,   0.0,   0.0),
                "antlers":        ( -5.0,   0.0,   0.0),
                # RIGHT ARM stays LOW & TUCKED/BRACED near the desert floor (propelling / ready to catch landing!)
                "shoulder_r":     (  4.0,   4.0,   6.0),
                "upper_arm_r":    ( 16.0,   8.0,   6.0),
                "forearm_r":      (-14.0,   0.0,   0.0),
                "hand_r":         (  6.0,   0.0,   0.0),
                # LEFT ARM ONLY spears FULL-LENGTH STRAIGHT FORWARD (+40 forearm straightens elbow!) alongside wide-open jaws!
                "shoulder_l":     (-10.0, -14.0, -12.0),
                "upper_arm_l":    (-78.0, -22.0, -10.0),
                "forearm_l":      ( 40.0,  -6.0,  -4.0),
                "hand_l":         ( 12.0,  -4.0,   0.0),
                "claws_l":        ( 10.0,   0.0,   0.0),
                "loincloth":      ( 28.0,   0.0,   0.0),
                "tail1":          ( 20.0,   0.0, -16.0),
                "tail2":          ( 14.0,   0.0, -14.0),
                "tail3":          ( 10.0,   0.0, -12.0),
                "tail4":          (  6.0,   0.0,  -8.0),
                "spirit_ribbons": ( 22.0,   0.0,   0.0),
                "emission":       1.74,
            },
            {  # F3: CRUNCHING BITE CLAMP + one-arm left downward rend as right hand catches the sand!
                "pelvis_loc":     (0.0, -0.14, -0.04),
                "pelvis":         (  8.0,   0.0,   4.0),
                "thigh_l":        ( -6.0,   0.0,   0.0),
                "shin_l":         ( 10.0,   0.0,   0.0),
                "thigh_r":        ( -8.0,   0.0,   0.0),
                "shin_r":         ( 12.0,   0.0,   0.0),
                "spine1":         (  6.0,   2.0,   6.0),
                "spine2":         (  6.0,   2.0,   8.0),
                "neck":           ( -6.0,   0.0,  -4.0),
                "head":           ( -4.0,   0.0,  -6.0),
                "jaw":            (-22.0,   0.0,   0.0),
                # RIGHT HAND catches the desert sand cleanly!
                "shoulder_r":     (  0.0,   2.0,  -4.0),
                "upper_arm_r":    (  6.0,   4.0,  -4.0),
                "forearm_r":      ( -8.0,   0.0,   0.0),
                # LEFT ARM ONLY tears downward-inward through the strike!
                "shoulder_l":     ( -4.0,  -6.0,   6.0),
                "upper_arm_l":    (-44.0,  -6.0,  12.0),
                "forearm_l":      ( 22.0,   4.0,   8.0),
                "hand_l":         (  6.0,   0.0,   0.0),
                "loincloth":      ( 18.0,   0.0,   0.0),
                "tail1":          ( 14.0,   0.0,  10.0),
                "spirit_ribbons": ( 16.0,   0.0,   0.0),
                "emission":       1.76,
            },
            {  # F4: Landing & re-planting left claw hand cleanly back onto ALL FOURS
                "pelvis_loc":     (0.0, -0.05, -0.03),
                "pelvis":         (  4.0,   0.0,   0.0),
                "thigh_l":        ( -4.0,   0.0,   0.0),
                "shin_l":         (  6.0,   0.0,   0.0),
                "thigh_r":        ( -4.0,   0.0,   0.0),
                "shin_r":         (  6.0,   0.0,   0.0),
                "spine1":         (  3.0,   0.0,   0.0),
                "spine2":         (  3.0,   0.0,   0.0),
                "head":           ( -4.0,   0.0,   0.0),
                "jaw":            (  8.0,   0.0,   0.0),
                "upper_arm_r":    (  3.0,   2.0,   0.0),
                "forearm_r":      ( -4.0,   0.0,   0.0),
                "upper_arm_l":    ( -8.0,  -6.0,   4.0),
                "forearm_l":      ( -6.0,   0.0,   0.0),
                "loincloth":      (  8.0,   0.0,   0.0),
                "emission":       1.46,
            },
            {  # F5: Clean predatory all-fours settle
                "pelvis_loc":     (0.0, -0.01, -0.01),
                "pelvis":         (  1.5,   0.0,   0.0),
                "spine1":         (  1.5,   0.0,   0.0),
                "jaw":            (  2.0,   0.0,   0.0),
                "emission":       1.34,
            },
        ]
        return frames[i]

    if anim == "die":
        # 6-frame natural collapse from ALL FOURS onto its right side!
        frames = [
            {  # F0: Death recoil from all fours — head flung back shrieking, front arms staggering
                "pelvis_loc":     (0.0,  0.06, -0.02),
                "pelvis":         ( -6.0,  -8.0,   6.0),
                "spine1":         ( -8.0,  -6.0,   4.0),
                "spine2":         (-10.0,  -6.0,   4.0),
                "neck":           (-12.0,   0.0,   0.0),
                "head":           (-18.0,   6.0,   0.0),
                "jaw":            ( 36.0,   0.0,   0.0),
                "upper_arm_r":    ( -6.0,  18.0,  -8.0),
                "forearm_r":      (-10.0,   0.0,   0.0),
                "upper_arm_l":    ( -4.0, -16.0,  10.0),
                "forearm_l":      (-10.0,   0.0,   0.0),
                "loincloth":      ( -6.0,   0.0,   0.0),
                "emission":       1.15,
            },
            {  # F1: Elbows & knees buckling sideways toward desert floor
                "pelvis_loc":     (-0.04, 0.08, -0.10),
                "pelvis":         (  4.0, -20.0,  10.0),
                "thigh_l":        (-12.0,   0.0,   0.0),
                "shin_l":         ( 16.0,   0.0,   0.0),
                "thigh_r":        (-14.0,   0.0,   0.0),
                "shin_r":         ( 20.0,   0.0,   0.0),
                "spine1":         (  8.0, -12.0,   8.0),
                "spine2":         ( 10.0, -12.0,   6.0),
                "head":           (  8.0, -12.0,   0.0),
                "jaw":            ( 28.0,   0.0,   0.0),
                "upper_arm_r":    ( -6.0,  22.0,  12.0),
                "forearm_r":      (-14.0,   0.0,   0.0),
                "upper_arm_l":    ( 12.0,  14.0, -10.0),
                "forearm_l":      (-12.0,   0.0,   0.0),
                "emission":       0.88,
            },
            {  # F2: Rolling heavily onto right side from all fours
                "pelvis_loc":     (-0.12, 0.10, -0.20),
                "pelvis":         ( 12.0, -42.0,  14.0),
                "thigh_l":        ( -6.0,   0.0,   0.0),
                "shin_l":         ( 12.0,   0.0,   0.0),
                "thigh_r":        ( -4.0,   0.0,   0.0),
                "shin_r":         ( 10.0,   0.0,   0.0),
                "spine1":         ( 12.0, -16.0,   8.0),
                "spine2":         ( 14.0, -14.0,   6.0),
                "head":           ( 12.0, -12.0,   0.0),
                "jaw":            ( 22.0,   0.0,   0.0),
                "upper_arm_r":    (-16.0,  26.0,  18.0),
                "forearm_r":      (-18.0,   0.0,   0.0),
                "upper_arm_l":    ( 22.0,  28.0, -10.0),
                "forearm_l":      (-14.0,   0.0,   0.0),
                "emission":       0.60,
            },
            {  # F3: Heavy side impact, antlers & skull slamming onto desert sand
                "pelvis_loc":     (-0.20, 0.10, -0.28),
                "pelvis":         ( 20.0, -64.0,  18.0),
                "thigh_l":        (  6.0,   0.0,   0.0),
                "shin_l":         (  6.0,   0.0,   0.0),
                "thigh_r":        ( 10.0,   0.0,   0.0),
                "shin_r":         (  4.0,   0.0,   0.0),
                "spine1":         ( 14.0, -12.0,   6.0),
                "spine2":         ( 16.0, -10.0,   4.0),
                "head":           ( 14.0,  -8.0,   0.0),
                "jaw":            ( 18.0,   0.0,   0.0),
                "upper_arm_r":    (-24.0,  28.0,  20.0),
                "forearm_r":      (-18.0,   0.0,   0.0),
                "upper_arm_l":    ( 30.0,  38.0,  -8.0),
                "forearm_l":      (-14.0,   0.0,   0.0),
                "emission":       0.36,
            },
            {  # F4: Settling limp on side
                "pelvis_loc":     (-0.24, 0.10, -0.32),
                "pelvis":         ( 24.0, -74.0,  20.0),
                "thigh_l":        ( 12.0,   0.0,   0.0),
                "shin_l":         (  4.0,   0.0,   0.0),
                "thigh_r":        ( 16.0,   0.0,   0.0),
                "shin_r":         (  2.0,   0.0,   0.0),
                "spine1":         ( 16.0,  -8.0,   4.0),
                "spine2":         ( 16.0,  -6.0,   2.0),
                "head":           ( 16.0,  -6.0,   0.0),
                "jaw":            ( 14.0,   0.0,   0.0),
                "upper_arm_r":    (-28.0,  30.0,  22.0),
                "upper_arm_l":    ( 34.0,  42.0,  -6.0),
                "emission":       0.20,
            },
            {  # F5: Final lifeless resting state collapsed on side on desert floor
                "pelvis_loc":     (-0.26, 0.10, -0.34),
                "pelvis":         ( 26.0, -78.0,  20.0),
                "thigh_l":        ( 14.0,   0.0,   0.0),
                "shin_l":         (  4.0,   0.0,   0.0),
                "thigh_r":        ( 18.0,   0.0,   0.0),
                "shin_r":         (  2.0,   0.0,   0.0),
                "spine1":         ( 16.0,  -6.0,   4.0),
                "spine2":         ( 18.0,  -6.0,   2.0),
                "head":           ( 18.0,  -4.0,   0.0),
                "jaw":            ( 16.0,   0.0,   0.0),
                "upper_arm_r":    (-30.0,  30.0,  22.0),
                "upper_arm_l":    ( 36.0,  44.0,  -6.0),
                "emission":       0.12,
            },
        ]
        return frames[i]

    return {"emission": 1.32}
