"""Undead Wolf Boss — 15-Bone Quadruped Blender Armature, Skinning & Boss Animations.

Follows `meadow_neon_v2/animals/quadruped_rig.py` conventions 1-for-1:
  - Exact 15-bone quadruped hierarchy (`root`, `pelvis`, `chest`, `neck`, `head`,
    `fl_upper/lower`, `fr_upper/lower`, `bl_upper/lower`, `br_upper/lower`,
    `tail_base`, `tail_tip`).
  - Exact IdleRealm 8-direction ordering `("w", "nw", "n", "ne", "e", "se", "s", "sw")`
    with SE = +90 deg (+pi/2) via `render_characters.row_yaws(cam) + pi`.
  - Exact part-isolated smooth voxel skinning (zero ribcage/limb/skull tearing!).
  - Exact `Z=0` ground-snap/clamp + per-frame Cycles Emission pulsing on violet eyes/maw.
  - Boss animations: `stance` (4), `run` (8), `swing` (4), `block` (2), `die` (6).
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(os.path.dirname(_THIS_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import MAT_SKIN, VoxelCanvas
from hero_v6.render_engine import _FACE_DEFS, _MAT_SPECS, _make_voxel_material
from meadow_neon_v2.animals.quadruped_rig import (
    DIR_NAMES,
    QUAD_BONE_HIERARCHY,
    QUAD_BONE_NAMES,
    _smoothstep,
    _assign_quad_weights_fast,
)
from meadow_undead.wolf.build_undead_wolf import (
    BOSS_VOX_SIZE,
    PART_CAVITY,
    PART_FANG,
    PART_PAW_CLAW,
    PART_SKULL_FUR,
    PART_GLOW,
    PART_TAIL,
    PART_NOSE,
    PART_LEG_FL,
    PART_LEG_FR,
    PART_LEG_BL,
    PART_LEG_BR,
    PART_HEAD_BONE,
    PART_TAIL_BONE,
)
from meadow_undead.wolf.swing_fx import build_swing_fx_meshes, set_swing_fx_visible

# Exact anatomical joint coordinates in voxel units (BOSS_VOX_SIZE = 0.024u, Z=0 floor)
BOSS_JOINTS_V = {
    "root":      (  0.0,   0.0,  0.0),
    "pelvis":    (  0.0,  26.0, 72.0),
    "chest":     (  0.0, -16.0, 74.0),
    "neck":      (  0.0, -38.0, 80.0),
    "head":      (  0.0, -54.0, 82.0),
    "fl_upper":  ( 18.2, -27.5, 67.5),  # Front-left shoulder socket
    "fl_lower":  ( 19.2, -16.0, 45.5),  # Front-left bony elbow
    "fr_upper":  (-18.2, -24.5, 67.5),  # Front-right shoulder socket
    "fr_lower":  (-19.2, -13.0, 45.5),  # Front-right bony elbow
    "bl_upper":  ( 17.8,  33.5, 67.5),  # Hind-left hip socket
    "bl_lower":  ( 17.0,  50.0, 28.5),  # Hind-left sharp hock joint
    "br_upper":  (-17.8,  35.5, 67.5),  # Hind-right hip socket
    "br_lower":  (-17.0,  58.0, 28.5),  # Hind-right sharp hock joint
    "tail_base": (  0.0,  40.0, 76.5),
    "tail_tip":  (  0.0,  66.0, 58.0),
}

# Scaled tail offsets (3x scale of normal wolf) so Blender bones visualize cleanly
BOSS_BONE_HIERARCHY = (
    ("root",      None,       (0.0,  0.0,  0.22)),
    ("pelvis",    "root",     (0.0,  0.22, 0.0)),
    ("chest",     "pelvis",   (0.0, -0.22, 0.0)),
    ("neck",      "chest",    (0.0, -0.18, 0.14)),
    ("head",      "neck",     (0.0, -0.22, 0.0)),
    ("fl_upper",  "chest",    (0.0,  0.0, -0.22)),
    ("fl_lower",  "fl_upper", (0.0,  0.0, -0.22)),
    ("fr_upper",  "chest",    (0.0,  0.0, -0.22)),
    ("fr_lower",  "fr_upper", (0.0,  0.0, -0.22)),
    ("bl_upper",  "pelvis",   (0.0,  0.0, -0.22)),
    ("bl_lower",  "bl_upper", (0.0,  0.0, -0.22)),
    ("br_upper",  "pelvis",   (0.0,  0.0, -0.22)),
    ("br_lower",  "br_upper", (0.0,  0.0, -0.22)),
    ("tail_base", "pelvis",   (0.0,  0.22, 0.0)),
    ("tail_tip",  "tail_base",(0.0,  0.22, 0.0)),
)


# -----------------------------------------------------------------------------
# Exact Part-Isolated Smooth Skinning Weights (Zero Ribcage/Limb/Skull Tears!)
# -----------------------------------------------------------------------------

def compute_undead_wolf_weights(
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized, region-isolated bone weights for every visible quad."""
    n = len(xv)
    weights = {b: np.zeros(n, dtype=np.float32) for b in QUAD_BONE_NAMES if b != "root"}

    # 1. Rigid head sub-parts (fangs, glowing eyes/maw, nose, orbital cavity) -> 100% head!
    is_head_rigid = (
        (parts == np.uint8(PART_FANG))
        | (parts == np.uint8(PART_GLOW))
        | (parts == np.uint8(PART_NOSE))
        | ((parts == np.uint8(PART_CAVITY)) & (yv < np.float32(-55.0)))
    )
    # Soft-blended skull & cheek ruffs/ears (100% head forward of Y=-54, gentle neck blend at rear)
    is_head_soft = (~is_head_rigid) & (
        (parts == np.uint8(PART_HEAD_BONE)) | (parts == np.uint8(PART_SKULL_FUR))
    )
    # Tail bone & tail fur tufts
    is_tail = (~is_head_rigid) & (~is_head_soft) & (
        (parts == np.uint8(PART_TAIL)) | (parts == np.uint8(PART_TAIL_BONE))
    )
    # Four skeletal legs + cuffs + paws + claws (strictly isolated from ribcage!)
    is_fl = (parts == np.uint8(PART_LEG_FL)) | ((parts == np.uint8(PART_PAW_CLAW)) & (yv < 0.0) & (xv >= 0.0))
    is_fr = (parts == np.uint8(PART_LEG_FR)) | ((parts == np.uint8(PART_PAW_CLAW)) & (yv < 0.0) & (xv <  0.0))
    is_bl = (parts == np.uint8(PART_LEG_BL)) | ((parts == np.uint8(PART_PAW_CLAW)) & (yv >= 0.0) & (xv >= 0.0))
    is_br = (parts == np.uint8(PART_LEG_BR)) | ((parts == np.uint8(PART_PAW_CLAW)) & (yv >= 0.0) & (xv <  0.0))
    is_any_leg = is_fl | is_fr | is_bl | is_br

    is_core = (~is_head_rigid) & (~is_head_soft) & (~is_tail) & (~is_any_leg)

    # Assign rigid head parts (eyes, maw, fangs, nose, orbital lining)
    if np.any(is_head_rigid):
        weights["head"][is_head_rigid] = np.float32(1.0)

    # Assign skull bone & skull fur/cheek ruffs/ears
    if np.any(is_head_soft):
        t_h = np.float32(1.0) - _smoothstep(-54.0, -44.0, yv[is_head_soft])
        weights["head"][is_head_soft] = t_h
        weights["neck"][is_head_soft] = np.float32(1.0) - t_h

    # Assign tail (pelvis -> tail_base -> tail_tip)
    if np.any(is_tail):
        ty = yv[is_tail]
        t_tb = _smoothstep(38.0, 45.0, ty)
        t_tt = _smoothstep(58.0, 69.0, ty)
        weights["pelvis"][is_tail] = np.float32(1.0) - t_tb
        weights["tail_base"][is_tail] = t_tb * (np.float32(1.0) - t_tt)
        weights["tail_tip"][is_tail] = t_tb * t_tt

    # Assign each skeletal leg independently (shoulder/hip smooth blend -> upper -> elbow/hock -> lower)
    leg_configs = (
        (is_fl, "chest",  "fl_upper", "fl_lower", 57.0, 71.0, 40.0, 50.0),
        (is_fr, "chest",  "fr_upper", "fr_lower", 57.0, 71.0, 40.0, 50.0),
        (is_bl, "pelvis", "bl_upper", "bl_lower", 58.0, 71.0, 23.0, 34.0),
        (is_br, "pelvis", "br_upper", "br_lower", 58.0, 71.0, 23.0, 34.0),
    )
    for mask, parent_b, up_b, lo_b, sh_lo, sh_hi, jn_lo, jn_hi in leg_configs:
        if not np.any(mask):
            continue
        lz = zv[mask]
        t_leg = np.float32(1.0) - _smoothstep(sh_lo, sh_hi, lz)
        t_low = np.float32(1.0) - _smoothstep(jn_lo, jn_hi, lz)
        weights[parent_b][mask] = np.float32(1.0) - t_leg
        weights[up_b][mask] = t_leg * (np.float32(1.0) - t_low)
        weights[lo_b][mask] = t_leg * t_low

    # Assign core torso (spine, curved ribcage, sternum, scapulae, pelvis, dark mantle & hackles)
    if np.any(is_core):
        cy = yv[is_core]
        # pelvis -> chest around mid-lumbar (Y = -2..+20) so entire ribcage moves cleanly with chest!
        t_ch = np.float32(1.0) - _smoothstep(-2.0, 20.0, cy)
        # chest -> neck across front shoulder/ruff (Y = -44..-28)
        t_nk = np.float32(1.0) - _smoothstep(-44.0, -28.0, cy)
        # subtle neck -> head blend at front edge of ruff (Y = -54..-46)
        t_hd = (np.float32(1.0) - _smoothstep(-54.0, -46.0, cy)) * t_nk

        weights["pelvis"][is_core] = np.float32(1.0) - t_ch
        weights["chest"][is_core] = t_ch * (np.float32(1.0) - t_nk)
        weights["neck"][is_core] = t_ch * t_nk * (np.float32(1.0) - t_hd)
        weights["head"][is_core] = t_ch * t_hd

    # Strictly normalize all weights to sum to 1.0
    total = np.zeros(n, dtype=np.float32)
    for w in weights.values():
        total += w
    inv_t = np.where(total > np.float32(1e-5), np.float32(1.0) / np.maximum(total, np.float32(1e-5)), np.float32(0.0))
    for b in weights:
        weights[b] *= inv_t
    zero_m = total <= np.float32(1e-5)
    if np.any(zero_m):
        weights["chest"][zero_m] = np.float32(1.0)

    return weights


# -----------------------------------------------------------------------------
# Build Skinned Blender Armature & Voxel Meshes for 3x Undead Wolf Boss
# -----------------------------------------------------------------------------

def build_skinned_undead_wolf(canvas: VoxelCanvas):
    """Create 15-bone Quadruped Armature + culled-quad smooth-skinned meshes for Undead Wolf Boss."""
    import bpy
    import mathutils

    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    parts = canvas.part
    gx0, gy0, _gz0 = canvas.origin

    height_v, k_min, _k_max = canvas.height_voxels()
    vs = float(BOSS_VOX_SIZE)
    vs32 = np.float32(vs)

    # 1. Create Blender Armature
    arm_data = bpy.data.armatures.new("UndeadWolf_Armature")
    arm_obj = bpy.data.objects.new("UndeadWolf_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for bname, parent_name, tail_off in BOSS_BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = BOSS_JOINTS_V[bname]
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
    for bname in QUAD_BONE_NAMES:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # 2. Build culled-quad meshes grouped by material ID & assign smooth voxel weights
    eff_mats = np.where(occ & (mats == 0), np.uint8(MAT_SKIN), mats)
    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    mesh_objs = []
    emissive_mat = None
    total_quads = 0

    for mat_id, mspec in _MAT_SPECS.items():
        mat_mask = occ & (eff_mats == mat_id)
        if not np.any(mat_mask):
            continue

        verts_list, cols_list = [], []
        xv_list, yv_list, zv_list, part_list = [], [], [], []
        n_quads = 0

        for (dx, dy, dz), corners in _FACE_DEFS:
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if not np.any(vis):
                continue

            ii, jj, kk = np.where(vis)
            m = len(ii)

            vx = ii.astype(np.float32) + np.float32(gx0)
            vy = jj.astype(np.float32) + np.float32(gy0)
            vz = kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)

            xv_list.append(vx)
            yv_list.append(vy)
            zv_list.append(vz)
            part_list.append(parts[ii, jj, kk])

            centers = np.stack([vx * vs32, vy * vs32, vz * vs32], axis=1)
            c_arr = np.array(corners, dtype=np.float32) * vs32
            verts_list.append((centers[:, None, :] + c_arr[None, :, :]).reshape(-1, 3))

            col_rgb = rgb[ii, jj, kk]
            rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            cols_list.append(np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4))
            n_quads += m

        if n_quads == 0:
            continue

        all_verts = np.ascontiguousarray(np.concatenate(verts_list, axis=0), dtype=np.float32)
        all_cols = np.ascontiguousarray(np.concatenate(cols_list, axis=0), dtype=np.float32)
        all_xv = np.concatenate(xv_list, axis=0)
        all_yv = np.concatenate(yv_list, axis=0)
        all_zv = np.concatenate(zv_list, axis=0)
        all_parts = np.concatenate(part_list, axis=0)
        total_quads += n_quads

        mesh = bpy.data.meshes.new(f"UndeadWolf_{mspec['name']}_Mesh")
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

        obj = bpy.data.objects.new(f"UndeadWolf_{mspec['name']}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        q_weights = compute_undead_wolf_weights(all_xv, all_yv, all_zv, all_parts)
        _assign_quad_weights_fast(obj, q_weights, quant_steps=50)
        mesh_objs.append(obj)

    # 3. Build 4 frame-specific 3D voxel white claw-swipe FX meshes parented to arm_obj
    swing_fx = build_swing_fx_meshes(arm_obj)

    info = {
        "species": "undead_wolf",
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "joints_v": BOSS_JOINTS_V,
        "total_quads": total_quads,
        "height_v": height_v,
        "emissive_mat": emissive_mat,
        "swing_fx": swing_fx,
    }
    return arm_obj, mesh_objs, info


# -----------------------------------------------------------------------------
# Pose Application + Per-Frame Violet Emission Pulsing + Exact Z=0 Grounding
# -----------------------------------------------------------------------------

def apply_boss_pose(
    arm_obj,
    mesh_objs,
    info: dict,
    pose: dict,
    yaw: float = 0.0,
    ground_mode: str = "clamp_zero",
) -> None:
    """Apply canonical Euler XYZ bone deltas, pulse violet emission, and snap/clamp Z=0."""
    import bpy
    import mathutils

    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    pose_bones = arm_obj.pose.bones

    rloc = mathutils.Vector(pose.get("root_loc", (0.0, 0.0, 0.0)))
    rot_z = mathutils.Matrix.Rotation(yaw, 3, "Z")
    arm_obj.location = rot_z @ rloc
    arm_obj.rotation_euler = (0.0, 0.0, yaw)

    for bname in QUAD_BONE_NAMES:
        pb = pose_bones[bname]
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        R_can = mathutils.Euler((math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])), "XYZ").to_matrix().to_4x4()
        if bname == "pelvis" and "pelvis_loc" in pose:
            px, py, pz = pose["pelvis_loc"]
            T_can = mathutils.Matrix.Translation((px, py, pz)) @ R_can
        else:
            T_can = R_can

        head_p = rest_ml[bname].translation
        T_world = mathutils.Matrix.Translation(head_p) @ T_can @ mathutils.Matrix.Translation(-head_p)
        mb = rest_ml_inv[bname] @ T_world @ rest_ml[bname]
        loc, rot_q, _scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q

    # Toggle 3D white claw-swipe FX meshes (shown ONLY on swing frames 0..3)
    set_swing_fx_visible(info.get("swing_fx"), pose.get("fx_frame", None))

    # Update Cycles Emission Strength for pulsing/dying violet eyes & inner maw
    em_mat = info.get("emissive_mat")
    if em_mat is not None and em_mat.use_nodes:
        em_val = float(pose.get("emission", 3.0))
        for node in em_mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                node.inputs["Emission Strength"].default_value = em_val

    bpy.context.view_layer.update()

    if ground_mode in ("clamp_zero", "snap_zero") and mesh_objs:
        deps = bpy.context.evaluated_depsgraph_get()
        min_z = 1e9
        for obj in mesh_objs:
            ev = obj.evaluated_get(deps)
            me = ev.to_mesh()
            if len(me.vertices) > 0:
                co = np.empty(len(me.vertices) * 3, dtype=np.float32)
                me.vertices.foreach_get("co", co)
                pts = co.reshape(-1, 3)
                mw = np.array(ev.matrix_world, dtype=np.float32)
                wz = pts[:, 0] * mw[2, 0] + pts[:, 1] * mw[2, 1] + pts[:, 2] * mw[2, 2] + mw[2, 3]
                mz = float(wz.min())
                if mz < min_z:
                    min_z = mz
            ev.to_mesh_clear()

        if min_z < 1e8:
            if ground_mode == "snap_zero":
                arm_obj.location.z -= min_z
                bpy.context.view_layer.update()
            elif ground_mode == "clamp_zero" and min_z < 0.0:
                arm_obj.location.z -= min_z
                bpy.context.view_layer.update()


# -----------------------------------------------------------------------------
# 3x Undead Wolf Boss Animations (Stance 4, Run 8, Swing 4, Block 2, Die 6)
# -----------------------------------------------------------------------------

def get_boss_pose(anim: str, i: int) -> tuple[dict, str]:
    """Return `(pose_dict, ground_mode)` for the 3x Undead Wolf Boss."""

    if anim == "stance":
        # 4-frame heavy predatory breathing, dorsal hackles heaving, violet maw pulsing, tail sway
        ph = (i / 4.0) * math.tau
        s = math.sin(ph)
        c = math.cos(ph)
        em = [2.7, 3.6, 4.3, 3.3][i]
        p = {
            "pelvis":     ( 2.0 * s, 0.0, 0.0),
            "chest":      (-4.2 * s, 0.0, 2.0 * c),
            "neck":       (-3.2 * s, 0.0, 3.2 * c),
            "head":       ( 4.0 * s, 0.0, 4.2 * c),
            "fl_upper":   ( 2.0 * s, 0.0, 0.0),
            "fl_lower":   (-2.0 * s, 0.0, 0.0),
            "fr_upper":   ( 2.0 * s, 0.0, 0.0),
            "fr_lower":   (-2.0 * s, 0.0, 0.0),
            "tail_base":  ( 6.5 * s, 0.0, 7.5 * c),
            "tail_tip":   ( 8.0 * c, 0.0, 10.0 * s),
            "pelvis_loc": (0.0, 0.0, 0.032 * s),
            "emission":   em,
        }
        return p, "snap_zero"

    if anim == "run":
        # 8-frame terrifying heavy direwolf rotary gallop/lope across all 4 skeletal legs
        ph = (i / 8.0) * math.tau
        sf1, cf1 = math.sin(ph), math.cos(ph)
        sf2, cf2 = math.sin(ph - 0.65), math.cos(ph - 0.65)
        sh1, ch1 = math.sin(ph + math.pi), math.cos(ph + math.pi)
        sh2, ch2 = math.sin(ph + math.pi - 0.65), math.cos(ph + math.pi - 0.65)

        stretch = math.cos(ph - 0.3)
        bounce = max(0.0, math.sin(ph * 2.0 - 0.5)) * 0.11
        p = {
            "pelvis":    ( -8.5 * stretch, 0.0,  3.0 * sf1),
            "chest":     ( 12.0 * stretch, 0.0, -4.0 * sf1),
            "neck":      (  6.5 - 5.0 * stretch, 0.0, 0.0),
            "head":      ( -5.5 - 4.0 * stretch, 0.0, 0.0),
            # Front skeletal legs (elbow folds back cleanly on swing-through)
            "fl_upper":  (-30.0 * sf1 + 4.0, 0.0, 0.0),
            "fl_lower":  ( 32.0 * max(0.0, cf1) + 5.0, 0.0, 0.0),
            "fr_upper":  (-30.0 * sf2 + 4.0, 0.0, 0.0),
            "fr_lower":  ( 32.0 * max(0.0, cf2) + 5.0, 0.0, 0.0),
            # Hind skeletal legs (powerful push-off + sharp hock articulation)
            "bl_upper":  ( 28.0 * sh1 + 2.0, 0.0, 0.0),
            "bl_lower":  (-24.0 * max(0.0, -ch1) + 12.0 * max(0.0, ch1), 0.0, 0.0),
            "br_upper":  ( 28.0 * sh2 + 2.0, 0.0, 0.0),
            "br_lower":  (-24.0 * max(0.0, -ch2) + 12.0 * max(0.0, ch2), 0.0, 0.0),
            # Spiked skeletal tail streaming & whipping behind
            "tail_base": ( 20.0 + 9.0 * stretch, 0.0, 6.0 * sf1),
            "tail_tip":  ( 14.0 - 9.0 * stretch, 0.0, 8.0 * cf1),
            "root_loc":  (0.0, -0.05 * stretch, bounce),
            "emission":  3.2 + 0.5 * max(0.0, stretch),
        }
        return p, "clamp_zero" if bounce > 0.04 else "snap_zero"

    if anim == "swing":
        # 4-frame crouched rear-back + massive snapping lunge-bite + 3D white claw-swipe FX!
        frames = [
            {  # 0: Coiled predatory crouch-back, white claw glints + flaring eyes
                "pelvis": (-10.0, 0.0, 0.0), "chest": (12.0, 0.0, -6.0),
                "neck": (8.0, 0.0, -5.0), "head": (-12.0, 0.0, 4.0),
                "fl_upper": (-20.0, 0.0, 0.0), "fl_lower": (28.0, 0.0, 0.0),
                "fr_upper": (-16.0, 0.0, 0.0), "fr_lower": (24.0, 0.0, 0.0),
                "bl_upper": (-18.0, 0.0, 0.0), "bl_lower": (24.0, 0.0, 0.0),
                "br_upper": (-16.0, 0.0, 0.0), "br_lower": (22.0, 0.0, 0.0),
                "tail_base": (-14.0, 0.0, 0.0), "tail_tip": (-10.0, 0.0, 0.0),
                "root_loc": (0.0, 0.14, -0.07),
                "emission": 3.6,
                "fx_frame": 0,
            },
            {  # 1: Explosive forward direwolf lunge + 3 parallel razor-sharp white claw arcs!
                "pelvis": (13.0, 0.0, 0.0), "chest": (-15.0, 0.0, 6.0),
                "neck": (-12.0, 0.0, 5.0), "head": (6.0, 0.0, 0.0),
                "fl_upper": (-36.0, 0.0, 0.0), "fl_lower": (22.0, 0.0, 0.0),
                "fr_upper": (-26.0, 0.0, 0.0), "fr_lower": (26.0, 0.0, 0.0),
                "bl_upper": (26.0, 0.0, 0.0), "bl_lower": (-14.0, 0.0, 0.0),
                "br_upper": (22.0, 0.0, 0.0), "br_lower": (-10.0, 0.0, 0.0),
                "tail_base": (14.0, 0.0, 0.0), "tail_tip": (-16.0, 0.0, 0.0),
                "root_loc": (0.0, -0.09, 0.08),
                "emission": 4.4,
                "fx_frame": 1,
            },
            {  # 2: Peak fierce snapping bite + thinning fractured white claw follow-through!
                "pelvis": (8.0, 0.0, 0.0), "chest": (11.0, 0.0, 10.0),
                "neck": (15.0, 0.0, 8.0), "head": (12.0, 0.0, -6.0),
                "fl_upper": (-22.0, 0.0, 0.0), "fl_lower": (12.0, 0.0, 0.0),
                "fr_upper": (16.0, 0.0, 0.0), "fr_lower": (14.0, 0.0, 0.0),
                "bl_upper": (16.0, 0.0, 0.0), "bl_lower": (-6.0, 0.0, 0.0),
                "br_upper": (12.0, 0.0, 0.0), "br_lower": (-4.0, 0.0, 0.0),
                "tail_base": (18.0, 0.0, -8.0), "tail_tip": (10.0, 0.0, -10.0),
                "root_loc": (0.0, -0.11, -0.04),
                "emission": 4.8,
                "fx_frame": 2,
            },
            {  # 3: Heavy snarling recoil + faint dissipating white claw-tip wisps
                "pelvis": (-4.0, 0.0, 0.0), "chest": (4.0, 0.0, 3.0),
                "neck": (2.0, 0.0, 2.0), "head": (-3.0, 0.0, 0.0),
                "fl_upper": (-8.0, 0.0, 0.0), "fl_lower": (10.0, 0.0, 0.0),
                "fr_upper": (4.0, 0.0, 0.0), "fr_lower": (6.0, 0.0, 0.0),
                "bl_upper": (6.0, 0.0, 0.0), "bl_lower": (0.0, 0.0, 0.0),
                "br_upper": (4.0, 0.0, 0.0), "br_lower": (0.0, 0.0, 0.0),
                "tail_base": (6.0, 0.0, 0.0), "tail_tip": (4.0, 0.0, 0.0),
                "root_loc": (0.0, -0.04, 0.0),
                "emission": 3.4,
                "fx_frame": 3,
            },
        ]
        return frames[i], "clamp_zero" if i == 1 else "snap_zero"

    if anim == "block":
        # 2-frame braced defensive recoil snarl
        k = 0.58 if i == 0 else 1.0
        p = {
            "pelvis":    (-7.0 * k, 0.0, 0.0),
            "chest":     (11.0 * k, 0.0, -5.0 * k),
            "neck":      ( 9.0 * k, 0.0, -4.0 * k),
            "head":      (-10.0 * k, 0.0, 4.0 * k),
            "fl_upper":  (-16.0 * k, 0.0, 0.0),
            "fl_lower":  ( 24.0 * k, 0.0, 0.0),
            "fr_upper":  (-14.0 * k, 0.0, 0.0),
            "fr_lower":  ( 22.0 * k, 0.0, 0.0),
            "bl_upper":  (-14.0 * k, 0.0, 0.0),
            "bl_lower":  ( 20.0 * k, 0.0, 0.0),
            "br_upper":  (-12.0 * k, 0.0, 0.0),
            "br_lower":  ( 18.0 * k, 0.0, 0.0),
            "tail_base": (-12.0 * k, 0.0, 0.0),
            "tail_tip":  ( -8.0 * k, 0.0, 0.0),
            "root_loc":  (0.0, 0.12 * k, -0.05 * k),
            "emission":  3.6 if i == 0 else 4.2,
        }
        return p, "snap_zero"

    if anim == "die":
        # 6-frame dramatic collapse onto anatomical left side cleanly centered at Z=0, glow fading!
        fall = [0.0, 0.24, 0.58, 0.86, 0.97, 1.0][i]
        recoil = [1.0, 0.65, 0.20, 0.0, 0.0, 0.0][i]
        buck = [0.25, 0.85, 0.95, 0.55, 0.25, 0.15][i]
        em = [3.6, 2.8, 1.9, 1.1, 0.55, 0.22][i]

        roll = 84.0 * fall
        roll_rad = math.radians(roll)
        # Compensate for rolling a ~1.65u-tall center of mass onto +X so fallen ribcage & skull
        # stay cleanly centered over world origin (0,0,0) with ZERO clipping in the 512x512 frame!
        shift_x = -1.18 * math.sin(roll_rad)
        shift_y = 0.12 * fall

        p = {
            "root":      (0.0, roll, 0.0),
            "pelvis":    (-8.0 * recoil + 4.0 * fall, 0.0, 6.0 * fall),
            "chest":     (-10.0 * recoil + 6.0 * fall, 0.0, -8.0 * fall),
            "neck":      (-12.0 * recoil + 18.0 * fall, 6.0 * fall, -10.0 * fall),
            "head":      (-16.0 * recoil + 16.0 * fall, 8.0 * fall, -12.0 * fall),
            "fl_upper":  (-26.0 * buck - 18.0 * fall, 0.0, 0.0),
            "fl_lower":  ( 46.0 * buck + 24.0 * fall, 0.0, 0.0),
            "fr_upper":  (-16.0 * buck + 12.0 * fall, -14.0 * fall, 0.0),
            "fr_lower":  ( 34.0 * buck + 16.0 * fall, 0.0, 0.0),
            "bl_upper":  (-22.0 * buck - 12.0 * fall, 0.0, 0.0),
            "bl_lower":  ( 30.0 * buck + 20.0 * fall, 0.0, 0.0),
            "br_upper":  (-12.0 * buck + 16.0 * fall, -14.0 * fall, 0.0),
            "br_lower":  ( 24.0 * buck + 14.0 * fall, 0.0, 0.0),
            "tail_base": (-14.0 * fall, 0.0, 12.0 * fall),
            "tail_tip":  (-10.0 * fall, 0.0, 14.0 * fall),
            "root_loc":  (shift_x, shift_y, 0.0),
            "emission":  em,
        }
        return p, "snap_zero"

    raise ValueError(f"Unknown Undead Wolf Boss animation: {anim!r}")
