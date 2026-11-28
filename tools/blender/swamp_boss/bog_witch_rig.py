"""Swamp Dungeon Boss — THE BOG WITCH v2 Full Procedural Blender Armature & 5 Boss Animations.

Bridges the approved Tier 1 v2 Bog Witch (`build_bog_witch.py`, VOX_SIZE=0.013u, ~5.00u tall)
cleanly onto a 21-bone procedural Blender armature (all 19 core bones + 2 lower-leg knee bones)
with part-isolated smooth voxel skinning (zero limb/skirt/skull/staff tearing), dynamic Cycles
emission keyframing for her stark B&W arcane magic, and all 5 boss animation clips:
  - `stance` (4 frames): eerie floating/breathing idle sway, pulsing B&W magic (1.30 -> 1.65)
  - `run`    (8 frames): haunting forward-leaning stalking stride, streaming cloak & tatters
  - `swing`  (4 frames): dramatic boss hex & AoE spell cast (crouch -> arms/staff high scream -> blazing peak 2.0 -> settle)
  - `block`  (2 frames): warding hex stance (dreamcatcher staff diagonally across torso + left barrier flare)
  - `die`    (6 frames): dramatic crumple collapse into the swamp mire (`emission` -> 0.15, grounded debris at Z=0)

Canonical Bog Witch Coordinate Frame (1 unit = 1 voxel, VOX_SIZE = 0.013u):
  - -Y: front (facing SE camera head-on via `row_yaws + pi`)
  - +Y: back (trailing tattered cloak)
  - +X: anatomical left (raised casting hand & stepping leg)
  - -X: anatomical right (crooked dreamcatcher staff & right-shoulder skull)
  - +Z: up (Z = 0 ground plane)

Euler Rotation Sign Reference (canonical XYZ right-hand rule):
  - +rx: upward parts (+Z) pitch FORWARD (-Y); hanging parts (-Z) swing BACKWARD (+Y)
  - -rx: upward parts (+Z) pitch BACKWARD (+Y); hanging parts (-Z) swing FORWARD (-Y)
  - +ry: +X (left arm) drops DOWN (-Z); -X (right arm) lifts UP (+Z); +Z torso tilts LEFT (+X)
  - -ry: +X (left arm) lifts UP (+Z); -X (right arm) drops DOWN (-Z); +Z torso tilts RIGHT (-X)
  - +rz: front (-Y) turns LEFT (+X); +X (left arm) sweeps BACK (+Y); -X (right arm) sweeps FORWARD (-Y)
  - -rz: front (-Y) turns RIGHT (-X); +X (left arm) sweeps FORWARD (-Y); -X (right arm) sweeps BACK (+Y)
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

from hero_v6.sdf_core import MAT_SKIN, VoxelCanvas
from hero_v6.render_engine import _FACE_DEFS, _MAT_SPECS, _make_voxel_material
from meadow_neon_v2.animals.quadruped_rig import (
    DIR_NAMES,
    _smoothstep,
    _assign_quad_weights_fast,
)
from swamp_boss.build_bog_witch import (
    VOX_SIZE,
    PART_GROUND_DEBRIS,
    PART_LEG_L,
    PART_LEG_R,
    PART_PELVIS_SKIRT,
    PART_TORSO,
    PART_SKULL_TROPHIES,
    PART_CLOAK_BACK,
    PART_HEAD_HAIR,
    PART_EYES,
    PART_CROWN,
    PART_ARM_R_UPPER,
    PART_ARM_R_LOWER,
    PART_ARM_L_UPPER,
    PART_ARM_L_LOWER,
    PART_TATTERS_R,
    PART_TATTERS_L,
    PART_STAFF,
    PART_MAGIC_STAFF,
    PART_MAGIC_HAND,
    PART_MAGIC_GROUND,
)

# Exact 24-column IdleRealm enemy/boss animation clip layout
ANIM_SPECS: list[tuple[str, int]] = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
]

# Exact anatomical joint pivots in voxel coordinates (matching build_bog_witch.py 1-for-1!)
WITCH_JOINTS_V: dict[str, tuple[float, float, float]] = {
    "root":          (   0.0,   0.0,   0.0),
    "ground_debris": (   0.0,   0.0,   0.0),
    "pelvis":        (   0.0,   2.0, 162.0),
    "leg_l":         (  19.0,   2.0, 162.0),  # l_hip
    "leg_l_lower":   (  36.0, -24.0,  90.0),  # l_knee
    "leg_r":         ( -17.0,   4.0, 162.0),  # r_hip
    "leg_r_lower":   ( -24.0,  -4.0,  88.0),  # r_knee
    "spine":         (   0.0,   0.5, 178.0),  # narrow waist pivot
    "chest":         (   0.0,  -3.5, 218.0),  # gaunt ribcage center
    "cloak_back":    (   0.0,  14.0, 250.0),  # upper-back trailing cloak seam
    "head":          (   0.0, -10.5, 266.0),  # mid-neck pivot
    "crown":         (   0.0, -11.5, 316.0),  # thorny 3-skull crown circlet center
    "arm_r_upper":   ( -32.0,  -8.0, 249.0),  # r_sh
    "arm_r_lower":   ( -66.0, -13.0, 218.0),  # r_el
    "staff":         (-104.0, -26.0, 226.0),  # exact right-hand grip on staff!
    "magic_staff":   (-121.0, -28.0, 344.0),  # exact center of dreamcatcher hoop!
    "tatters_r":     ( -72.0, -16.0, 218.0),  # right elbow/forearm hanging sleeve tatters
    "arm_l_upper":   (  32.0,  -8.0, 249.0),  # l_sh
    "arm_l_lower":   (  65.0, -14.0, 219.0),  # l_el
    "magic_hand":    ( 112.0, -31.0, 268.0),  # exact center of left palm B&W hex flame!
    "tatters_l":     (  78.0, -16.5, 230.0),  # left forearm dripping sleeve curtains & bone-beads
}

# Topological parent-before-child bone hierarchy: (name, parent, visual_tail_offset_world)
WITCH_BONE_HIERARCHY: tuple[tuple[str, str | None, tuple[float, float, float]], ...] = (
    ("root",          None,          ( 0.0,   0.0,  0.24)),
    ("ground_debris", "root",        ( 0.0,  -0.24, 0.0)),
    ("pelvis",        "root",        ( 0.0,   0.0,  0.24)),
    ("leg_l",         "pelvis",      ( 0.0,   0.0, -0.30)),
    ("leg_l_lower",   "leg_l",       ( 0.0,   0.0, -0.30)),
    ("leg_r",         "pelvis",      ( 0.0,   0.0, -0.30)),
    ("leg_r_lower",   "leg_r",       ( 0.0,   0.0, -0.30)),
    ("spine",         "pelvis",      ( 0.0,   0.0,  0.26)),
    ("chest",         "spine",       ( 0.0,   0.0,  0.30)),
    ("cloak_back",    "chest",       ( 0.0,   0.26, -0.20)),
    ("head",          "chest",       ( 0.0,   0.0,  0.28)),
    ("crown",         "head",        ( 0.0,   0.0,  0.28)),
    ("arm_r_upper",   "chest",       (-0.26,  0.0, -0.14)),
    ("arm_r_lower",   "arm_r_upper", (-0.26, -0.06, 0.04)),
    ("staff",         "arm_r_lower", ( 0.0,   0.0,  0.36)),
    ("magic_staff",   "staff",       ( 0.0,   0.0,  0.22)),
    ("tatters_r",     "arm_r_lower", ( 0.0,   0.0, -0.26)),
    ("arm_l_upper",   "chest",       ( 0.26,  0.0, -0.14)),
    ("arm_l_lower",   "arm_l_upper", ( 0.26, -0.06, 0.16)),
    ("magic_hand",    "arm_l_lower", ( 0.0,   0.0,  0.26)),
    ("tatters_l",     "arm_l_lower", ( 0.0,   0.0, -0.28)),
)

WITCH_BONE_NAMES: tuple[str, ...] = tuple(b[0] for b in WITCH_BONE_HIERARCHY)


# -----------------------------------------------------------------------------
# Exact Part-Isolated Smooth Skinning Weights (Zero Tearing, Rigid Props/Skulls)
# -----------------------------------------------------------------------------

def compute_bog_witch_weights(
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized, part-isolated bone weights for every visible quad."""
    n = len(xv)
    weights = {b: np.zeros(n, dtype=np.float32) for b in WITCH_BONE_NAMES if b != "root"}

    # 1. Ground mire, roots, reeds, 4 base skulls & ground curse wisps -> 100% ground_debris (Z=0!)
    m_ground = (parts == np.uint8(PART_GROUND_DEBRIS)) | (parts == np.uint8(PART_MAGIC_GROUND))
    if np.any(m_ground):
        weights["ground_debris"][m_ground] = np.float32(1.0)

    # 2. Exposed gaunt legs (smooth hip-to-pelvis & knee bends)
    m_leg_l = parts == np.uint8(PART_LEG_L)
    if np.any(m_leg_l):
        lz = zv[m_leg_l]
        t_hip = np.float32(1.0) - _smoothstep(150.0, 166.0, lz)
        t_kn = np.float32(1.0) - _smoothstep(82.0, 98.0, lz)
        weights["pelvis"][m_leg_l] = np.float32(1.0) - t_hip
        weights["leg_l"][m_leg_l] = t_hip * (np.float32(1.0) - t_kn)
        weights["leg_l_lower"][m_leg_l] = t_hip * t_kn

    m_leg_r = parts == np.uint8(PART_LEG_R)
    if np.any(m_leg_r):
        rz = zv[m_leg_r]
        t_hip = np.float32(1.0) - _smoothstep(150.0, 166.0, rz)
        t_kn = np.float32(1.0) - _smoothstep(80.0, 96.0, rz)
        weights["pelvis"][m_leg_r] = np.float32(1.0) - t_hip
        weights["leg_r"][m_leg_r] = t_hip * (np.float32(1.0) - t_kn)
        weights["leg_r_lower"][m_leg_r] = t_hip * t_kn

    # 3. Parted tattered skirt strips & waist bone-bead charms -> 100% pelvis (zero strip distortion!)
    m_skirt = parts == np.uint8(PART_PELVIS_SKIRT)
    if np.any(m_skirt):
        weights["pelvis"][m_skirt] = np.float32(1.0)

    # 4. Skull trophies: split cleanly between 3-skull waist belt (Z<215 -> pelvis) and right shoulder skull (Z>=215 -> chest)
    m_skulls = parts == np.uint8(PART_SKULL_TROPHIES)
    if np.any(m_skulls):
        m_belt = m_skulls & (zv < np.float32(215.0))
        m_sh_sk = m_skulls & (zv >= np.float32(215.0))
        weights["pelvis"][m_belt] = np.float32(1.0)
        weights["chest"][m_sh_sk] = np.float32(1.0)

    # 5. Torso (pelvis -> narrow waist spine -> gaunt ribcage chest)
    m_torso = parts == np.uint8(PART_TORSO)
    if np.any(m_torso):
        tz = zv[m_torso]
        t_sp = _smoothstep(166.0, 184.0, tz)
        t_ch = _smoothstep(206.0, 226.0, tz)
        weights["pelvis"][m_torso] = np.float32(1.0) - t_sp
        weights["spine"][m_torso] = t_sp * (np.float32(1.0) - t_ch)
        weights["chest"][m_torso] = t_sp * t_ch

    # 6. Trailing tattered back cloak & upper shoulder moss mantle
    m_cloak = parts == np.uint8(PART_CLOAK_BACK)
    if np.any(m_cloak):
        cy = yv[m_cloak]
        cz = zv[m_cloak]
        # Top mantle collar (Z >= 246) stays welded to chest; trailing cloak below Z=220 flows with cloak_back.
        # Front upper moss drapes (y <= 2.0) get dampened sway (max 30%) so they never clip through front ribcage.
        t_flow = np.float32(1.0) - _smoothstep(218.0, 248.0, cz)
        front_damp = np.where(cy <= np.float32(2.0), np.float32(0.30), np.float32(1.0))
        w_cl = t_flow * front_damp
        weights["chest"][m_cloak] = np.float32(1.0) - w_cl
        weights["cloak_back"][m_cloak] = w_cl

    # 7. Head, face, eyes, wet stringy hair & thorny 3-skull crown
    m_eyes = parts == np.uint8(PART_EYES)
    if np.any(m_eyes):
        weights["head"][m_eyes] = np.float32(1.0)

    m_crown = parts == np.uint8(PART_CROWN)
    if np.any(m_crown):
        weights["crown"][m_crown] = np.float32(1.0)

    m_head = parts == np.uint8(PART_HEAD_HAIR)
    if np.any(m_head):
        # Smooth neck bend ONLY inside the neck cylinder (|x|<11, -17<y<-1, z<270);
        # face, skull & long hanging wet hair locks stay 100% head so strands never stretch apart!
        is_neck = m_head & (zv < np.float32(270.0)) & (np.abs(xv) < np.float32(11.0)) & (yv > np.float32(-17.0)) & (yv < np.float32(-1.0))
        is_head_rigid = m_head & (~is_neck)
        if np.any(is_head_rigid):
            weights["head"][is_head_rigid] = np.float32(1.0)
        if np.any(is_neck):
            t_hd = _smoothstep(252.0, 268.0, zv[is_neck])
            weights["chest"][is_neck] = np.float32(1.0) - t_hd
            weights["head"][is_neck] = t_hd

    # 8. Right Arm (-X): chest -> arm_r_upper -> arm_r_lower
    m_ru = parts == np.uint8(PART_ARM_R_UPPER)
    if np.any(m_ru):
        nx = -xv[m_ru]  # distance outward along -X (shoulder=32, elbow=66)
        t_sh = _smoothstep(28.0, 39.0, nx)
        t_el = _smoothstep(60.0, 69.0, nx)
        weights["chest"][m_ru] = np.float32(1.0) - t_sh
        weights["arm_r_upper"][m_ru] = t_sh * (np.float32(1.0) - t_el)
        weights["arm_r_lower"][m_ru] = t_sh * t_el

    m_rl = parts == np.uint8(PART_ARM_R_LOWER)
    if np.any(m_rl):
        nx = -xv[m_rl]
        t_el = _smoothstep(61.0, 70.0, nx)
        weights["arm_r_upper"][m_rl] = np.float32(1.0) - t_el
        weights["arm_r_lower"][m_rl] = t_el

    # 9. Crooked Dreamcatcher Staff & Staff B&W Magic (100% rigid, locked to right hand & hoop!)
    m_staff = parts == np.uint8(PART_STAFF)
    if np.any(m_staff):
        weights["staff"][m_staff] = np.float32(1.0)

    m_mstaff = parts == np.uint8(PART_MAGIC_STAFF)
    if np.any(m_mstaff):
        weights["magic_staff"][m_mstaff] = np.float32(1.0)

    # 10. Right Sleeve Tatters & Right Shoulder-Skull Moss Drips
    m_tr = parts == np.uint8(PART_TATTERS_R)
    if np.any(m_tr):
        # Shoulder skull moss drips live at X > -51.5 -> lock to chest!
        m_tr_sh = m_tr & (xv > np.float32(-51.5))
        # Upper-arm innermost strip/moss at -63.5 < X <= -51.5 -> lock to arm_r_upper (zero elbow stretch!)
        m_tr_up = m_tr & (xv <= np.float32(-51.5)) & (xv > np.float32(-63.5))
        # Elbow/forearm hanging strips at X <= -63.5 -> weld top to arm_r_lower, drape lower onto tatters_r!
        m_tr_lo = m_tr & (xv <= np.float32(-63.5))
        if np.any(m_tr_sh):
            weights["chest"][m_tr_sh] = np.float32(1.0)
        if np.any(m_tr_up):
            weights["arm_r_upper"][m_tr_up] = np.float32(1.0)
        if np.any(m_tr_lo):
            t_hang = np.float32(1.0) - _smoothstep(196.0, 218.0, zv[m_tr_lo])
            weights["arm_r_lower"][m_tr_lo] = np.float32(1.0) - t_hang
            weights["tatters_r"][m_tr_lo] = t_hang

    # 11. Left Arm (+X): chest -> arm_l_upper -> arm_l_lower
    m_lu = parts == np.uint8(PART_ARM_L_UPPER)
    if np.any(m_lu):
        px = xv[m_lu]  # shoulder=32, elbow=65, draped sleeve extends to 79
        t_sh = _smoothstep(28.0, 39.0, px)
        t_el = _smoothstep(59.0, 71.0, px)
        weights["chest"][m_lu] = np.float32(1.0) - t_sh
        weights["arm_l_upper"][m_lu] = t_sh * (np.float32(1.0) - t_el)
        weights["arm_l_lower"][m_lu] = t_sh * t_el

    m_ll = parts == np.uint8(PART_ARM_L_LOWER)
    if np.any(m_ll):
        px = xv[m_ll]
        t_el = _smoothstep(60.0, 69.0, px)
        weights["arm_l_upper"][m_ll] = np.float32(1.0) - t_el
        weights["arm_l_lower"][m_ll] = t_el

    # 12. Left Palm B&W Hex-Fire Magic (100% rigid on magic_hand, hovers cleanly above left palm!)
    m_mhand = parts == np.uint8(PART_MAGIC_HAND)
    if np.any(m_mhand):
        weights["magic_hand"][m_mhand] = np.float32(1.0)

    # 13. Left Sleeve Tatters, Wet Moss Drips & Bone-Bead Chains
    m_tl = parts == np.uint8(PART_TATTERS_L)
    if np.any(m_tl):
        # Innermost strip (X=55..58) & moss (X=62) -> lock to arm_l_upper (zero elbow stretch!)
        m_tl_up = m_tl & (xv < np.float32(63.5))
        # Forearm tatters, moss drips & both bone-bead chains (X >= 63.5) -> top glued to forearm line, lower flows on tatters_l!
        m_tl_lo = m_tl & (xv >= np.float32(63.5))
        if np.any(m_tl_up):
            weights["arm_l_upper"][m_tl_up] = np.float32(1.0)
        if np.any(m_tl_lo):
            # Forearm centerline rises from Z=219 at X=65 to Z=250 at X=102
            arm_z = np.float32(219.0) + np.clip(xv[m_tl_lo] - np.float32(65.0), np.float32(0.0), np.float32(38.0)) * np.float32(0.84)
            drop = arm_z - zv[m_tl_lo]
            t_hang = _smoothstep(4.0, 26.0, drop)
            weights["arm_l_lower"][m_tl_lo] = np.float32(1.0) - t_hang
            weights["tatters_l"][m_tl_lo] = t_hang

    # Strictly normalize every quad's weights to sum to 1.0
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
# Build Skinned Blender Armature & Culled-Quad Voxel Meshes
# -----------------------------------------------------------------------------

def build_skinned_bog_witch(canvas: VoxelCanvas):
    """Create 21-bone procedural Blender Armature + culled-quad smooth-skinned meshes for Bog Witch v2."""
    import bpy
    import mathutils

    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    parts = canvas.part
    gx0, gy0, _gz0 = canvas.origin

    height_v, k_min, _k_max = canvas.height_voxels()
    vs = float(VOX_SIZE)
    vs32 = np.float32(vs)

    # 1. Create Blender Armature
    arm_data = bpy.data.armatures.new("BogWitch_Armature")
    arm_obj = bpy.data.objects.new("BogWitch_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for bname, parent_name, tail_off in WITCH_BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = WITCH_JOINTS_V[bname]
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
    for bname in WITCH_BONE_NAMES:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # 2. Build culled-quad meshes grouped by material ID & assign smooth quad vertex weights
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

        mesh = bpy.data.meshes.new(f"BogWitch_{mspec['name']}_Mesh")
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

        obj = bpy.data.objects.new(f"BogWitch_{mspec['name']}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        q_weights = compute_bog_witch_weights(all_xv, all_yv, all_zv, all_parts)
        _assign_quad_weights_fast(obj, q_weights, quant_steps=50)
        mesh_objs.append(obj)

    info = {
        "species": "bog_witch",
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "joints_v": WITCH_JOINTS_V,
        "total_quads": total_quads,
        "height_v": height_v,
        "world_h": height_v * vs,
        "emissive_mat": emissive_mat,
    }
    return arm_obj, mesh_objs, info


# -----------------------------------------------------------------------------
# Pose Application + Dynamic B&W Magic Emission Keying
# -----------------------------------------------------------------------------

def find_emission_input(em_mat):
    if em_mat is None or not em_mat.use_nodes:
        return None
    for node in em_mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
            return node.inputs["Emission Strength"]
    return None


def apply_witch_pose(
    arm_obj,
    info: dict,
    pose: dict,
    yaw: float = 0.0,
) -> None:
    """Apply canonical XYZ Euler bone deltas, bone scales/offsets, and Cycles emission strength.

    Note: `arm_obj.location` stays locked at Z=0 so `ground_debris` (mire puddles, roots,
    reeds, 4 base skulls) NEVER floats during stance, run, swing, block, or die!
    """
    import bpy
    import mathutils

    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    pose_bones = arm_obj.pose.bones

    rloc = mathutils.Vector(pose.get("root_loc", (0.0, 0.0, 0.0)))
    rot_z = mathutils.Matrix.Rotation(yaw, 3, "Z")
    arm_obj.location = rot_z @ rloc
    arm_obj.rotation_euler = (0.0, 0.0, yaw)

    for bname in WITCH_BONE_NAMES:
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
        em_input.default_value = float(pose.get("emission", 1.42))

    bpy.context.view_layer.update()


def keyframe_witch_state(arm_obj, frame_num: int, em_input) -> None:
    """Insert keyframes on armature transform, all 21 pose bones, and B&W magic emission."""
    arm_obj.keyframe_insert("location", frame=frame_num)
    arm_obj.keyframe_insert("rotation_euler", frame=frame_num)
    pose_bones = arm_obj.pose.bones
    for bname in WITCH_BONE_NAMES:
        pb = pose_bones[bname]
        pb.keyframe_insert("location", frame=frame_num)
        pb.keyframe_insert("rotation_quaternion", frame=frame_num)
        pb.keyframe_insert("scale", frame=frame_num)
    if em_input is not None:
        em_input.keyframe_insert("default_value", frame=frame_num)


# -----------------------------------------------------------------------------
# 5 Boss Animation Clips: stance(4), run(8), swing(4), block(2), die(6)
# -----------------------------------------------------------------------------

def get_witch_pose(anim: str, i: int) -> dict:
    """Return canonical pose dictionary for Bog Witch Boss animation `anim` at frame `i`."""

    if anim == "stance":
        # 4-frame eerie breathing/floating idle sway; B&W magic pulses 1.30 -> 1.65 -> 1.30
        if i == 0:
            # Frame 0: crisp canonical standing hero pose (subtle eerie breath ready, matching approved Tier 1!)
            return {
                "pelvis_loc":  (0.0, 0.0, 0.0),
                "spine":       (0.0, 0.0, 0.0),
                "chest":       (0.0, 0.0, 0.0),
                "head":        (0.0, 0.0, 0.0),
                "cloak_back":  (2.0, 0.0, 0.0),
                "magic_staff": (0.0, 0.0, 0.0),
                "magic_hand":  (0.0, 0.0, 0.0),
                "emission":    1.30,
            }

        ph = (i / 4.0) * math.tau
        s = math.sin(ph)
        c = math.cos(ph)
        em = [1.30, 1.48, 1.65, 1.46][i]
        return {
            "pelvis_loc":        (0.0, 0.0, 0.042 * s),
            "pelvis":            (1.5 * s, 0.0, 1.5 * c),
            "leg_l":             (-2.5 * s, 0.0, 0.0),
            "leg_l_lower":       ( 4.0 * s, 0.0, 0.0),
            "leg_r":             (-2.0 * s, 0.0, 0.0),
            "leg_r_lower":       ( 3.5 * s, 0.0, 0.0),
            "spine":             ( 2.8 * s,  1.6 * c,  2.0 * c),
            "chest":             (-4.2 * s, -2.0 * c, -2.5 * c),
            "head":              ( 3.5 * s - 1.5, 4.5 * c, 5.5 * s),
            "crown":             ( 1.2 * c, -1.2 * s, 0.0),
            "cloak_back":        ( 4.5 + 5.5 * s, 0.0, 3.5 * c),
            "arm_r_upper":       ( 2.5 * s,  4.0 * s, 3.0 * c),
            "arm_r_lower":       (-2.0 * s, -2.5 * s, 2.0 * s),
            "staff":             ( 2.5 * c, -2.5 * s, 2.5 * s),
            "magic_staff":       ( 0.0, 0.0, 28.0 * i),
            "magic_staff_scale": 1.0 + 0.07 * max(0.0, -c),
            "arm_l_upper":       (-3.5 * c, -5.0 * s, -4.0 * c),
            "arm_l_lower":       ( 3.0 * s, -3.5 * c, -2.5 * s),
            "magic_hand":        ( 5.0 * s, 3.5 * c, 14.0 * s),
            "magic_hand_scale":  1.0 + 0.09 * max(0.0, -c),
            "tatters_r":         ( 5.5 * c, -4.0 * s, 2.0 * s),
            "tatters_l":         ( 6.5 * s,  5.0 * c, -3.0 * c),
            "emission":          em,
        }

    if anim == "run":
        # 8-frame haunting stalking stride/glide: leaning slightly forward, bold leg stride through
        # parted skirt, tattered cloak & sleeve strips streaming smoothly backward, staff & left flame poised!
        ph = (i / 8.0) * math.tau
        s = math.sin(ph)
        c = math.cos(ph)
        s2 = math.sin(2.0 * ph)

        lift_z = 0.060 * abs(s) + 0.025
        return {
            "pelvis_loc":        (0.0, -0.05 * c, lift_z),
            "pelvis":            ( 3.5,  2.0 * s, -6.5 * s),
            # Left leg rest pose is already stepped forward -> bias +8 deg for symmetric stalking stride
            "leg_l":             ( 8.0 + 24.0 * s, 0.0, 0.0),
            "leg_l_lower":       (10.0 + 22.0 * max(0.0, c), 0.0, 0.0),
            "leg_r":             (-6.0 - 24.0 * s, 0.0, 0.0),
            "leg_r_lower":       (10.0 + 22.0 * max(0.0, -c), 0.0, 0.0),
            "spine":             ( 4.5 + 1.5 * c, -1.5 * s, 5.5 * s),
            "chest":             ( 3.0 - 1.5 * c, -2.0 * s, 5.0 * s),
            "head":              (-8.0 + 2.0 * c,  3.0 * s, -4.5 * s),
            "crown":             ( 1.2 * s, -1.2 * c, 0.0),
            # Cloak streams gracefully backward (+11 torso + 4..10 cloak = ~15..21 deg total, never stiff!)
            "cloak_back":        ( 5.0 + 5.0 * c, 0.0, -5.5 * s),
            # Right arm stays cleanly outside torso, sweeping crooked staff gently in stalking cadence
            "arm_r_upper":       (-4.0,  5.5 + 3.0 * c,  6.0 * s - 5.0),
            "arm_r_lower":       (-2.0,  2.0 * s,        3.0 * s),
            "staff":             (-5.0 + 5.5 * s, -4.0,  3.0 * c),
            "magic_staff":       ( 0.0, 0.0, 22.0 * i),
            "magic_staff_scale": 1.0 + 0.05 * max(0.0, s2),
            # Left casting arm stays relaxed & graceful (NOT stiffly raised backward!)
            "arm_l_upper":       ( 4.0,  5.0 + 3.5 * s, -8.0 * s - 5.0),
            "arm_l_lower":       ( 3.0, -2.5 * c,       -4.0 * s),
            "magic_hand":        ( 6.0 + 4.0 * s, 4.0 * c, 10.0 * s),
            "magic_hand_scale":  1.0 + 0.07 * max(0.0, s2),
            "tatters_r":         ( 8.0 + 5.0 * c, -4.0 * s, 0.0),
            "tatters_l":         (10.0 + 6.0 * s, -4.0 * c, 0.0),
            "emission":          1.38 + 0.16 * max(0.0, s2),
        }

    if anim == "swing":
        # 4-frame dramatic boss HEX & AOE SPELL CAST!
        frames = [
            {  # Frame 0: Wind-up — crouching slightly & coiling both arms inward while keeping staff & flame clear
                "pelvis_loc":        (0.0,  0.05, -0.11),
                "pelvis":            (  6.0,  0.0,  -4.0),
                "leg_l":             (-10.0,  0.0,   0.0),
                "leg_l_lower":       ( 16.0,  0.0,   0.0),
                "leg_r":             ( -8.0,  0.0,   0.0),
                "leg_r_lower":       ( 14.0,  0.0,   0.0),
                "spine":             (  7.0,  0.0,  -4.0),
                "chest":             (  5.0,  0.0,  -3.0),
                "head":              (-12.0,  4.0,   8.0),
                # Counter-rotate cloak against +18 deg forward crouch so cloak drapes downward naturally
                "cloak_back":        ( -9.0,  0.0,   3.0),
                "arm_r_upper":       (  4.0, -6.0,  10.0),
                "arm_r_lower":       (  2.0,  4.0,   8.0),
                "staff":             ( -6.0,  8.0,  -4.0),
                "magic_staff":       (  0.0,  0.0, -25.0),
                "magic_staff_scale": 1.08,
                "arm_l_upper":       (  6.0,  9.0, -14.0),
                "arm_l_lower":       (  4.0, -6.0, -10.0),
                "magic_hand":        ( -6.0,  0.0, -16.0),
                "magic_hand_scale":  1.10,
                "tatters_r":         ( -6.0,  6.0,   0.0),
                "tatters_l":         ( -6.0, -8.0,   0.0),
                "emission":          1.48,
            },
            {  # Frame 1: Apex invocation — throwing BOTH dreamcatcher staff & left hex hand HIGH & WIDE, head back screaming!
                "pelvis_loc":        (0.0,  0.06, -0.05),
                "pelvis":            ( -5.0,  0.0,   0.0),
                "leg_l":             (  4.0,  0.0,   0.0),
                "leg_l_lower":       (  4.0,  0.0,   0.0),
                "leg_r":             (  2.0,  0.0,   0.0),
                "leg_r_lower":       (  4.0,  0.0,   0.0),
                "spine":             ( -9.0,  0.0,   0.0),
                "chest":             (-11.0,  0.0,   0.0),
                "head":              (-24.0,  0.0,   0.0),
                "crown":             ( -3.0,  0.0,   0.0),
                "cloak_back":        ( 11.0,  0.0,   0.0),
                # +ry raises right arm high; staff tilts inward slightly so dreamcatcher stays inside 640x640!
                "arm_r_upper":       ( -5.0, 22.0, -10.0),
                "arm_r_lower":       (  0.0, 10.0,  -6.0),
                "staff":             ( -6.0,-18.0,   8.0),
                "magic_staff":       (  0.0,  0.0,  38.0),
                "magic_staff_scale": 1.18,
                # -ry throws left casting arm high & wide!
                "arm_l_upper":       ( -7.0,-24.0,   4.0),
                "arm_l_lower":       ( -5.0,-12.0,   4.0),
                "magic_hand":        (  6.0, 18.0,  22.0),
                "magic_hand_scale":  1.22,
                # Counter-rotate dripping sleeve tatters so wet cloth curtains hang downward naturally
                "tatters_r":         ( 10.0,-24.0,   0.0),
                "tatters_l":         ( 10.0, 28.0,   0.0),
                "emission":          1.82,
            },
            {  # Frame 2: PEAK RELEASE — thrusting forward with blazing B&W magic flare (emission=2.0)!
                "pelvis_loc":        (0.0, -0.09, -0.06),
                "pelvis":            (  5.0,  0.0,   5.0),
                "leg_l":             ( -8.0,  0.0,   0.0),
                "leg_l_lower":       ( 12.0,  0.0,   0.0),
                "leg_r":             ( 12.0,  0.0,   0.0),
                "leg_r_lower":       (  6.0,  0.0,   0.0),
                "spine":             (  7.0,  0.0,   6.0),
                "chest":             (  8.0,  0.0,   6.0),
                "head":              (-16.0, -3.0,  -8.0),
                # Counter-rotate cloak (-6 deg against +20 torso) -> ~14 deg dynamic billowing sweep, NEVER horizontal!
                "cloak_back":        ( -6.0,  0.0,  -5.0),
                # Thrust dreamcatcher staff menacingly forward & high (clearly readable, NEVER crossing legs!)
                "arm_r_upper":       ( -4.0, 14.0,  16.0),
                "arm_r_lower":       ( -2.0,  4.0,   8.0),
                "staff":             ( 10.0,-10.0,   6.0),
                "magic_staff":       ( 10.0,  0.0,  78.0),
                "magic_staff_scale": 1.32,
                # Thrust left casting hand wide forward unleashing blazing B&W hex!
                "arm_l_upper":       ( -4.0,-14.0, -18.0),
                "arm_l_lower":       ( -2.0, -8.0, -10.0),
                "magic_hand":        ( 12.0, -6.0, -25.0),
                "magic_hand_scale":  1.34,
                "tatters_r":         ( 10.0,-14.0,  -6.0),
                "tatters_l":         ( 12.0, 16.0,   8.0),
                "emission":          2.00,
            },
            {  # Frame 3: Sinister follow-through settle
                "pelvis_loc":        (0.0, -0.03, -0.02),
                "pelvis":            (  2.0,  0.0,   2.0),
                "leg_l":             ( -2.0,  0.0,   0.0),
                "leg_l_lower":       (  4.0,  0.0,   0.0),
                "leg_r":             (  3.0,  0.0,   0.0),
                "leg_r_lower":       (  2.0,  0.0,   0.0),
                "spine":             (  3.0,  0.0,   2.0),
                "chest":             (  3.0,  0.0,   2.0),
                "head":              ( -5.0,  3.0,  -3.0),
                "cloak_back":        (  1.0,  0.0,  -2.0),
                "arm_r_upper":       (  0.0,  5.0,   6.0),
                "arm_r_lower":       (  0.0,  2.0,   4.0),
                "staff":             (  2.0, -4.0,   2.0),
                "magic_staff":       (  0.0,  0.0, 110.0),
                "magic_staff_scale": 1.08,
                "arm_l_upper":       (  2.0, -5.0,  -8.0),
                "arm_l_lower":       (  2.0, -2.0,  -4.0),
                "magic_hand":        (  4.0,  0.0,  -8.0),
                "magic_hand_scale":  1.08,
                "tatters_r":         (  6.0, -4.0,   0.0),
                "tatters_l":         (  8.0,  4.0,   0.0),
                "emission":          1.55,
            },
        ]
        return frames[i]

    if anim == "block":
        # 2-frame warding hex stance: dreamcatcher staff pulled diagonally across torso,
        # left hand flares an obsidian-and-white barrier ward!
        k = 0.65 if i == 0 else 1.0
        return {
            "pelvis_loc":        (0.0,  0.06 * k, -0.08 * k),
            "pelvis":            (  4.0 * k,  0.0,     -6.0 * k),
            "leg_l":             ( -8.0 * k,  0.0,      0.0),
            "leg_l_lower":       ( 12.0 * k,  0.0,      0.0),
            "leg_r":             (  6.0 * k,  0.0,      0.0),
            "leg_r_lower":       (  8.0 * k,  0.0,      0.0),
            "spine":             (  4.0 * k, -3.0 * k, -6.0 * k),
            "chest":             (  3.0 * k, -2.0 * k, -8.0 * k),
            "head":              ( -9.0 * k,  4.0 * k, 12.0 * k),
            "cloak_back":        ( -4.0 * k,  0.0,      4.0 * k),
            "arm_r_upper":       (  4.0 * k,  4.0 * k, 22.0 * k),
            "arm_r_lower":       (  4.0 * k,  6.0 * k, 16.0 * k),
            "staff":             ( -4.0 * k, 28.0 * k,  4.0 * k),
            "magic_staff":       (  0.0,      0.0,     22.0 * k),
            "magic_staff_scale": 1.0 + 0.14 * k,
            "arm_l_upper":       (  2.0 * k, -8.0 * k,-18.0 * k),
            "arm_l_lower":       (  4.0 * k, -6.0 * k,-10.0 * k),
            "magic_hand":        (  8.0 * k, -4.0 * k,-16.0 * k),
            "magic_hand_scale":  1.0 + 0.22 * k,
            "tatters_r":         (  6.0 * k, -6.0 * k,  0.0),
            "tatters_l":         (  8.0 * k,  8.0 * k,  0.0),
            "emission":          1.62 if i == 0 else 1.88,
        }

    if anim == "die":
        # 6-frame dramatic collapse into the swamp mire:
        # F0: mortal stagger backward; F1: knees buckle; F2-F3: crumpling downward & staff tipping outward;
        # F4-F5: lifeless heap in the mud/skulls base with cloak draped flat DOWN over her back (NEVER sticking up!),
        # staff resting cleanly beside her, and B&W magic dimmed to 0.15!
        frames = [
            {  # F0: Stagger & torso buckles backward from mortal hit
                "pelvis_loc":        ( 0.00,  0.10, -0.08),
                "pelvis":            (-10.0,  4.0,  -6.0),
                "leg_l":             (  6.0,  0.0,   0.0),
                "leg_l_lower":       ( 10.0,  0.0,   0.0),
                "leg_r":             (  4.0,  0.0,   0.0),
                "leg_r_lower":       ( 12.0,  0.0,   0.0),
                "spine":             (-12.0,  5.0,  -6.0),
                "chest":             (-14.0,  4.0,  -5.0),
                "head":              (-18.0,  8.0,   8.0),
                "cloak_back":        ( 12.0,  0.0,  -6.0),
                "arm_r_upper":       ( -6.0,  8.0, -10.0),
                "arm_r_lower":       ( -4.0,  4.0,  -6.0),
                "staff":             ( -8.0,-12.0,   6.0),
                "magic_staff":       (  0.0,  0.0,  20.0),
                "magic_staff_scale": 1.00,
                "arm_l_upper":       ( -8.0,-12.0,  12.0),
                "arm_l_lower":       ( -6.0, -6.0,   8.0),
                "magic_hand":        (  6.0, 10.0,  12.0),
                "magic_hand_scale":  0.96,
                "tatters_r":         ( 12.0, -8.0,   0.0),
                "tatters_l":         ( 14.0, 12.0,   0.0),
                "emission":          1.45,
            },
            {  # F1: Knees buckle sharply, torso pitches forward, staff leans outward right
                "pelvis_loc":        ( 0.02,  0.14, -0.44),
                "pelvis":            (  4.0,  6.0,  -8.0),
                "leg_l":             (-26.0,  0.0,   0.0),
                "leg_l_lower":       ( 52.0,  0.0,   0.0),
                "leg_r":             (-24.0,  0.0,   0.0),
                "leg_r_lower":       ( 48.0,  0.0,   0.0),
                "spine":             (  6.0,  6.0,  -6.0),
                "chest":             (  6.0,  4.0,  -4.0),
                "head":              (-10.0, 12.0,  10.0),
                # Counter-rotate cloak slightly (-12 deg) so it drapes naturally toward ground
                "cloak_back":        (-12.0,  0.0,  -6.0),
                "arm_r_upper":       (  4.0,-10.0,  -4.0),
                "arm_r_lower":       (  4.0, -6.0,  -2.0),
                "staff":             ( -8.0,-20.0,   6.0),
                "magic_staff":       (  0.0,  0.0,  45.0),
                "magic_staff_scale": 0.88,
                "arm_l_upper":       (  6.0, 10.0,   6.0),
                "arm_l_lower":       (  6.0,  8.0,   4.0),
                "magic_hand":        (  6.0, -8.0, -15.0),
                "magic_hand_scale":  0.84,
                "tatters_r":         (  4.0, 10.0,   0.0),
                "tatters_l":         (  6.0,-10.0,   0.0),
                "emission":          1.08,
            },
            {  # F2: Dropping into the bog mire, cloak draping down over back, staff tipping cleanly outward!
                "pelvis_loc":        ( 0.04,  0.20, -0.90),
                "pelvis":            ( 14.0,  8.0, -10.0),
                "leg_l":             (-46.0,  0.0,   0.0),
                "leg_l_lower":       ( 88.0,  0.0,   0.0),
                "leg_r":             (-44.0,  0.0,   0.0),
                "leg_r_lower":       ( 86.0,  0.0,   0.0),
                "spine":             ( 12.0,  6.0,  -6.0),
                "chest":             ( 12.0,  4.0,  -4.0),
                "head":              ( -6.0, 14.0,   8.0),
                # Counter-rotate -32 deg against +38 deg torso -> cloak drapes cleanly DOWN onto mud!
                "cloak_back":        (-32.0,  0.0,  -6.0),
                "arm_r_upper":       (  6.0,-18.0,   4.0),
                "arm_r_lower":       (  4.0, -8.0,   4.0),
                # Keep dreamcatcher hoop UP-LEFT as staff tilts cleanly downward to the right!
                "staff":             (-16.0,-28.0,   8.0),
                "magic_staff":       (  0.0,  0.0,  70.0),
                "magic_staff_scale": 0.74,
                "arm_l_upper":       (  8.0, 20.0,  -4.0),
                "arm_l_lower":       (  6.0, 12.0,  -4.0),
                "magic_hand":        (  6.0,-14.0, -28.0),
                "magic_hand_scale":  0.70,
                "tatters_r":         ( -6.0, 16.0,   0.0),
                "tatters_l":         ( -6.0,-16.0,   0.0),
                "emission":          0.74,
            },
            {  # F3: Crumpling heavily onto knees & mire, skirt & cloak sweeping cleanly along Z>=0 mud
                "pelvis_loc":        ( 0.06,  0.20, -0.96),
                "pelvis":            ( 32.0, 10.0, -12.0),
                "leg_l":             (-64.0,  0.0,   0.0),
                "leg_l_lower":       (112.0,  0.0,   0.0),
                "leg_r":             (-62.0,  0.0,   0.0),
                "leg_r_lower":       (110.0,  0.0,   0.0),
                "spine":             ( 16.0,  5.0,  -5.0),
                "chest":             ( 14.0,  4.0,  -4.0),
                "head":              ( -8.0, 16.0,   8.0),
                # Net cloak pitch = +62 - 36 = +26 deg -> drapes smoothly onto mud without plunging under Z=0!
                "cloak_back":        (-36.0,  0.0,  -5.0),
                "arm_r_upper":       (  8.0,-22.0,   6.0),
                "arm_r_lower":       (  4.0,-10.0,   6.0),
                "staff":             (-24.0,-38.0,  10.0),
                "magic_staff":       (  0.0,  0.0,  92.0),
                "magic_staff_scale": 0.58,
                "arm_l_upper":       (  8.0, 24.0,  -6.0),
                "arm_l_lower":       (  6.0, 14.0,  -6.0),
                "magic_hand":        (  4.0,-18.0, -36.0),
                "magic_hand_scale":  0.54,
                "tatters_r":         (-10.0, 20.0,   0.0),
                "tatters_l":         (-10.0,-20.0,   0.0),
                "emission":          0.46,
            },
            {  # F4: Slumping low into mud & scattered skulls, cloak & skirt resting ON mud (Z>=0!), magic sputtering
                "pelvis_loc":        ( 0.08,  0.22, -1.14),
                "pelvis":            ( 42.0, 12.0, -14.0),
                "leg_l":             (-76.0,  0.0,   0.0),
                "leg_l_lower":       (124.0,  0.0,   0.0),
                "leg_r":             (-74.0,  0.0,   0.0),
                "leg_r_lower":       (122.0,  0.0,   0.0),
                "spine":             ( 16.0,  4.0,  -4.0),
                "chest":             ( 14.0,  3.0,  -3.0),
                "head":              (-10.0, 18.0,  10.0),
                # Net cloak pitch = +72 - 42 = +30 deg -> drapes softly back onto bog mire above Z=0!
                "cloak_back":        (-42.0,  0.0,  -4.0),
                "arm_r_upper":       (  8.0,-25.0,   8.0),
                "arm_r_lower":       (  4.0,-10.0,   6.0),
                "staff":             (-30.0,-46.0,  12.0),
                "magic_staff":       (  0.0,  0.0, 110.0),
                "magic_staff_scale": 0.42,
                "arm_l_upper":       (  8.0, 28.0,  -8.0),
                "arm_l_lower":       (  4.0, 14.0,  -6.0),
                "magic_hand":        (  4.0,-22.0, -42.0),
                "magic_hand_scale":  0.38,
                "tatters_r":         (-14.0, 22.0,   0.0),
                "tatters_l":         (-14.0,-22.0,   0.0),
                "emission":          0.26,
            },
            {  # F5: Final lifeless collapse into swamp mire (Z>=0, huge bottom margin!), emission=0.15!
                "pelvis_loc":        ( 0.08,  0.24, -1.20),
                "pelvis":            ( 46.0, 12.0, -14.0),
                "leg_l":             (-80.0,  0.0,   0.0),
                "leg_l_lower":       (128.0,  0.0,   0.0),
                "leg_r":             (-78.0,  0.0,   0.0),
                "leg_r_lower":       (126.0,  0.0,   0.0),
                "spine":             ( 16.0,  4.0,  -4.0),
                "chest":             ( 14.0,  3.0,  -3.0),
                "head":              (-12.0, 20.0,  10.0),
                # Net cloak pitch = +76 - 44 = +32 deg -> lies cleanly over fallen body onto mire (ZERO underground poke!)
                "cloak_back":        (-44.0,  0.0,  -4.0),
                "arm_r_upper":       (  8.0,-26.0,   8.0),
                "arm_r_lower":       (  4.0,-10.0,   6.0),
                "staff":             (-34.0,-50.0,  12.0),
                "magic_staff":       (  0.0,  0.0, 125.0),
                "magic_staff_scale": 0.30,
                "arm_l_upper":       (  8.0, 30.0,  -8.0),
                "arm_l_lower":       (  4.0, 14.0,  -6.0),
                "magic_hand":        (  4.0,-24.0, -45.0),
                "magic_hand_scale":  0.26,
                "tatters_r":         (-16.0, 24.0,   0.0),
                "tatters_l":         (-16.0,-24.0,   0.0),
                "emission":          0.15,
            },
        ]
        return frames[i]

    raise ValueError(f"Unknown Bog Witch Boss animation: {anim!r}")
