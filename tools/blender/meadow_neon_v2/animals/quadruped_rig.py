"""Quadruped Voxel Armature, Region-Isolated Smooth Skinning & Animations (Meadow Neon V2).

Bridges the approved Tier 1 voxel animal canvases (Wolf, Boar, Deer at VOX_SIZE=0.0125u)
cleanly onto a 16-bone Blender Armature with zero joint tearing, exact IdleRealm
8-direction yaw ordering (`w, nw, n, ne, e, se, s, sw`), grounded foot contact,
and species-tailored animations (`stance`, `run`, `swing`, `die`).

Canonical Animal Frame (matches build_wolf/boar/deer):
    - -Y: front (head / snout / nose)
    - +Y: back (rump / tail)
    - +X: anatomical left
    - -X: anatomical right
    - +Z: up (Z = 0 ground plane)

Euler Rotation Sign Reference (XYZ local bone axes aligned with canonical axes):
    - +rx: hanging leg swings BACK (+Y); forward head/chest pitches DOWN (-Z); rear tail lifts UP (+Z)
    - -rx: hanging leg swings FORWARD (-Y); forward head/chest pitches UP (+Z); rear tail drops DOWN (-Z)
    - +ry: body rolls onto anatomical LEFT (+X) side
    - +rz: head/body turns toward anatomical LEFT (+X)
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
from meadow_neon_v2.animals.voxel_sculpt import VOX_SIZE

# Exact IdleRealm 8-direction row names matching render_characters.ROW_ANGLES
DIR_NAMES = ("w", "nw", "n", "ne", "e", "se", "s", "sw")

# Topological parent-before-child quadruped bone list: (name, parent, tail_offset_world)
QUAD_BONE_HIERARCHY = (
    ("root",      None,       (0.0,  0.0,  0.08)),
    ("pelvis",    "root",     (0.0,  0.08, 0.0)),
    ("chest",     "pelvis",   (0.0, -0.08, 0.0)),
    ("neck",      "chest",    (0.0, -0.06, 0.05)),
    ("head",      "neck",     (0.0, -0.08, 0.0)),
    ("fl_upper",  "chest",    (0.0,  0.0, -0.08)),
    ("fl_lower",  "fl_upper", (0.0,  0.0, -0.08)),
    ("fr_upper",  "chest",    (0.0,  0.0, -0.08)),
    ("fr_lower",  "fr_upper", (0.0,  0.0, -0.08)),
    ("bl_upper",  "pelvis",   (0.0,  0.0, -0.08)),
    ("bl_lower",  "bl_upper", (0.0,  0.0, -0.08)),
    ("br_upper",  "pelvis",   (0.0,  0.0, -0.08)),
    ("br_lower",  "br_upper", (0.0,  0.0, -0.08)),
    ("tail_base", "pelvis",   (0.0,  0.08, 0.0)),
    ("tail_tip",  "tail_base",(0.0,  0.08, 0.0)),
)

QUAD_BONE_NAMES = tuple(b[0] for b in QUAD_BONE_HIERARCHY)


# -----------------------------------------------------------------------------
# Per-Species Joint Coordinates (in Voxel Coordinates, Z=0 floor) & Skinning Bounds
# -----------------------------------------------------------------------------

SPECIES_RIG_SPEC = {
    "wolf": {
        "joints_v": {
            "root":      (  0.0,   0.0,  0.0),
            "pelvis":    (  0.0,  17.0, 49.0),
            "chest":     (  0.0, -14.0, 51.0),
            "neck":      (  0.0, -25.0, 56.0),
            "head":      (  0.0, -36.0, 57.5),
            "fl_upper":  (  9.8, -14.5, 48.0),
            "fl_lower":  ( 10.2, -20.5, 22.0),
            "fr_upper":  ( -9.8, -12.5, 48.0),
            "fr_lower":  (-10.2, -15.0, 22.0),
            "bl_upper":  (  9.8,  22.5, 47.0),
            "bl_lower":  ( 10.0,  31.0, 20.5),
            "br_upper":  ( -9.8,  23.5, 47.0),
            "br_lower":  (-10.0,  36.0, 20.5),
            "tail_base": (  0.0,  33.0, 49.5),
            "tail_tip":  (  0.0,  47.5, 36.0),
        },
        "head_parts": (5,),
        "tail_parts": (6,),
        "y_mid_leg": 4.0,
        "z_front_sh_lo": 36.0, "z_front_sh_hi": 50.0,
        "z_front_kn_lo": 16.0, "z_front_kn_hi": 28.0,
        "z_hind_hp_lo":  36.0, "z_hind_hp_hi":  50.0,
        "z_hind_hk_lo":  15.0, "z_hind_hk_hi":  27.0,
        "y_pelvis_chest": (-8.0, 12.0),
        "y_chest_neck":   (-29.0, -18.0),
        "y_neck_head":    (-34.5, -28.0),
        "y_tail_root":    (29.0, 36.0),
        "y_tail_mid":     (42.0, 50.0),
        "die_rest_roll":  84.0,
    },
    "boar": {
        "joints_v": {
            "root":      (  0.0,   0.0,  0.0),
            "pelvis":    (  0.0,  18.0, 35.0),
            "chest":     (  0.0, -10.0, 38.0),
            "neck":      (  0.0, -23.0, 36.0),
            "head":      (  0.0, -32.0, 33.0),
            "fl_upper":  ( 11.4, -13.5, 31.0),
            "fl_lower":  ( 11.4, -16.5, 14.0),
            "fr_upper":  (-11.4, -11.5, 31.0),
            "fr_lower":  (-11.4, -11.5, 14.0),
            "bl_upper":  ( 11.2,  22.0, 31.5),
            "bl_lower":  ( 10.8,  28.5, 13.5),
            "br_upper":  (-11.2,  23.0, 31.5),
            "br_lower":  (-10.8,  33.5, 13.5),
            "tail_base": (  0.0,  38.5, 36.5),
            "tail_tip":  (  0.0,  46.5, 33.0),
        },
        "head_parts": (5, 6),  # head + huge ivory tusks rigidly bound together!
        "tail_parts": (7,),
        "y_mid_leg": 4.0,
        "z_front_sh_lo": 22.0, "z_front_sh_hi": 33.0,
        "z_front_kn_lo": 10.0, "z_front_kn_hi": 19.0,
        "z_hind_hp_lo":  22.0, "z_hind_hp_hi":  33.0,
        "z_hind_hk_lo":   9.5, "z_hind_hk_hi":  18.5,
        "y_pelvis_chest": (-6.0, 14.0),
        "y_chest_neck":   (-28.0, -16.0),
        "y_neck_head":    (-29.0, -23.0),
        "y_tail_root":    (35.0, 41.0),
        "y_tail_mid":     (43.0, 48.0),
        "die_rest_roll":  84.0,
    },
    "deer": {
        "joints_v": {
            "root":      (  0.0,   0.0,  0.0),
            "pelvis":    (  0.0,  21.0, 62.0),
            "chest":     (  0.0, -13.0, 61.0),
            "neck":      (  0.0, -24.0, 69.0),
            "head":      (  0.0, -35.5, 99.0),
            "fl_upper":  (  8.2, -15.0, 56.0),
            "fl_lower":  (  7.4, -17.0, 29.0),
            "fr_upper":  ( -8.2, -13.0, 56.0),
            "fr_lower":  ( -7.4, -12.0, 29.0),
            "bl_upper":  (  8.6,  26.5, 58.0),
            "bl_lower":  (  7.6,  31.5, 30.0),
            "br_upper":  ( -8.6,  27.5, 58.0),
            "br_lower":  ( -7.6,  36.5, 30.0),
            "tail_base": (  0.0,  41.5, 65.0),
            "tail_tip":  (  0.0,  47.0, 60.5),
        },
        "head_parts": (5, 6),  # head + 10-point antlers rigidly bound together!
        "tail_parts": (7,),
        "y_mid_leg": 5.0,
        "z_front_sh_lo": 43.0, "z_front_sh_hi": 58.0,
        "z_front_kn_lo": 23.0, "z_front_kn_hi": 35.0,
        "z_hind_hp_lo":  44.0, "z_hind_hp_hi":  59.0,
        "z_hind_hk_lo":  24.0, "z_hind_hk_hi":  36.0,
        "y_pelvis_chest": (-7.0, 14.0),
        "y_chest_neck":   (-28.0, -16.0),
        "y_neck_head":    (-37.0, -30.0),  # Deer uses Z blend too for tall upright neck!
        "z_neck_head":    (91.0, 97.0),
        "y_tail_root":    (38.0, 43.0),
        "y_tail_mid":     (44.0, 48.0),
        "die_rest_roll":  85.0,
    },
}


# -----------------------------------------------------------------------------
# Smooth Weight Computation (Region-Isolated, Strictly Normalized -> Zero Tears!)
# -----------------------------------------------------------------------------

def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return (t * t * (np.float32(3.0) - np.float32(2.0) * t)).astype(np.float32)


def compute_quadruped_weights(
    species: str,
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized region-isolated bone weights for every visible quad."""
    spec = SPECIES_RIG_SPEC[species]
    n = len(xv)
    weights = {b: np.zeros(n, dtype=np.float32) for b in QUAD_BONE_NAMES if b != "root"}

    head_parts = set(spec["head_parts"])
    tail_parts = set(spec["tail_parts"])

    is_head = np.isin(parts, list(head_parts))
    is_tail = (~is_head) & np.isin(parts, list(tail_parts))
    is_leg = (~is_head) & (~is_tail) & ((parts == np.uint8(2)) | (parts == np.uint8(3)))
    is_core = (~is_head) & (~is_tail) & (~is_leg)

    # 1. Head + Antlers / Tusks (rigid on `head`, gentle neck blend only at skull rear/base)
    if np.any(is_head):
        if species == "deer":
            # Deer neck goes UP to head -> blend along Z only on head part 5 (antlers part 6 = 100% head)
            z0, z1 = spec["z_neck_head"]
            t_h = np.where(parts[is_head] == np.uint8(6), np.float32(1.0), _smoothstep(z0, z1, zv[is_head]))
        elif species == "boar":
            # Tusks (part 6) = 100% head; skull rear blends smoothly into neck
            y0, y1 = spec["y_neck_head"]
            t_h = np.where(parts[is_head] == np.uint8(6), np.float32(1.0), np.float32(1.0) - _smoothstep(y0, y1, yv[is_head]))
        else:
            y0, y1 = spec["y_neck_head"]
            t_h = np.float32(1.0) - _smoothstep(y0, y1, yv[is_head])
        weights["head"][is_head] = t_h
        weights["neck"][is_head] = np.float32(1.0) - t_h

    # 2. Tail (pelvis -> tail_base -> tail_tip)
    if np.any(is_tail):
        ty = yv[is_tail]
        tr0, tr1 = spec["y_tail_root"]
        tm0, tm1 = spec["y_tail_mid"]
        t_tb = _smoothstep(tr0, tr1, ty)
        t_tt = _smoothstep(tm0, tm1, ty)
        weights["pelvis"][is_tail] = np.float32(1.0) - t_tb
        weights["tail_base"][is_tail] = t_tb * (np.float32(1.0) - t_tt)
        weights["tail_tip"][is_tail] = t_tb * t_tt

    # 3. Four Legs (strictly isolated FL / FR / BL / BR by Y mid-plane & X sign!)
    if np.any(is_leg):
        y_mid = np.float32(spec["y_mid_leg"])
        front = is_leg & (yv < y_mid)
        hind = is_leg & (yv >= y_mid)

        for mask, parent_b, up_b, lo_b, sh_lo, sh_hi, kn_lo, kn_hi in (
            (front & (xv >= 0.0), "chest",  "fl_upper", "fl_lower", spec["z_front_sh_lo"], spec["z_front_sh_hi"], spec["z_front_kn_lo"], spec["z_front_kn_hi"]),
            (front & (xv <  0.0), "chest",  "fr_upper", "fr_lower", spec["z_front_sh_lo"], spec["z_front_sh_hi"], spec["z_front_kn_lo"], spec["z_front_kn_hi"]),
            (hind  & (xv >= 0.0), "pelvis", "bl_upper", "bl_lower", spec["z_hind_hp_lo"],  spec["z_hind_hp_hi"],  spec["z_hind_hk_lo"],  spec["z_hind_hk_hi"]),
            (hind  & (xv <  0.0), "pelvis", "br_upper", "br_lower", spec["z_hind_hp_lo"],  spec["z_hind_hp_hi"],  spec["z_hind_hk_lo"],  spec["z_hind_hk_hi"]),
        ):
            if not np.any(mask):
                continue
            lz = zv[mask]
            # Smooth transition from torso (chest/pelvis) into upper leg at shoulder/hip socket
            t_leg = np.float32(1.0) - _smoothstep(sh_lo, sh_hi, lz)
            # Smooth transition from upper leg into lower leg at elbow/knee/hock
            t_low = np.float32(1.0) - _smoothstep(kn_lo, kn_hi, lz)
            weights[parent_b][mask] = np.float32(1.0) - t_leg
            weights[up_b][mask] = t_leg * (np.float32(1.0) - t_low)
            weights[lo_b][mask] = t_leg * t_low

    # 4. Core Torso + Hackles / Bristle Crest / Deer Ruff (pelvis -> chest -> neck -> head)
    if np.any(is_core):
        cy = yv[is_core]
        cz = zv[is_core]
        yp0, yp1 = spec["y_pelvis_chest"]
        yn0, yn1 = spec["y_chest_neck"]
        # t_ch = 1 toward front (-Y), 0 toward rear (+Y)
        t_ch = np.float32(1.0) - _smoothstep(yp0, yp1, cy)
        if species == "deer":
            # Deer neck rises steeply upward from Z=68..96!
            t_nk_y = np.float32(1.0) - _smoothstep(yn0, yn1, cy)
            t_nk_z = _smoothstep(65.0, 82.0, cz)
            t_nk = np.clip(t_nk_y * (np.float32(0.35) + np.float32(0.65) * t_nk_z), 0.0, 1.0)
            z0, z1 = spec["z_neck_head"]
            t_hd = _smoothstep(z0, z1, cz) * t_nk
        else:
            t_nk = np.float32(1.0) - _smoothstep(yn0, yn1, cy)
            yh0, yh1 = spec["y_neck_head"]
            t_hd = (np.float32(1.0) - _smoothstep(yh0, yh1, cy)) * t_nk

        weights["pelvis"][is_core] = np.float32(1.0) - t_ch
        weights["chest"][is_core] = t_ch * (np.float32(1.0) - t_nk)
        weights["neck"][is_core] = t_ch * t_nk * (np.float32(1.0) - t_hd)
        weights["head"][is_core] = t_ch * t_hd

    # Safety normalization so every vertex sums strictly to 1.0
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


def _assign_quad_weights_fast(obj, quad_weights: dict[str, np.ndarray], quant_steps: int = 50) -> None:
    """Batch-assign quantized weights (identical across all 4 corners of each voxel face)."""
    for bone_name, w_arr in quad_weights.items():
        nz = np.where(w_arr > np.float32(1e-4))[0]
        if len(nz) == 0:
            continue
        vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
        q = np.clip(np.rint(w_arr[nz] * quant_steps).astype(np.int32), 1, quant_steps)
        for qv in np.unique(q):
            q_quads = nz[q == qv]
            v_idx = (q_quads[:, None] * 4 + np.arange(4, dtype=np.int64)[None, :]).ravel().tolist()
            vg.add(v_idx, float(qv) / float(quant_steps), "REPLACE")


# -----------------------------------------------------------------------------
# Blender Armature & Skinned Voxel Mesh Construction
# -----------------------------------------------------------------------------

def build_skinned_animal(species: str, canvas: VoxelCanvas):
    """Create Quadruped Armature + culled-quad smooth-skinned Blender meshes for `species`.

    Returns `(arm_obj, mesh_objs, info)`.
    """
    import bpy
    import mathutils

    spec = SPECIES_RIG_SPEC[species]
    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    parts = canvas.part
    gx0, gy0, _gz0 = canvas.origin

    height_v, k_min, _k_max = canvas.height_voxels()
    vs = float(VOX_SIZE)
    vs32 = np.float32(vs)

    # 1. Create Blender Armature at exact rest world coordinates
    arm_data = bpy.data.armatures.new(f"{species}_Armature")
    arm_obj = bpy.data.objects.new(f"{species}_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    joints_v = spec["joints_v"]
    edit_bones = {}
    for bname, parent_name, tail_off in QUAD_BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = joints_v[bname]
        head = mathutils.Vector((jx * vs, jy * vs, jz * vs))
        eb.head = head
        eb.tail = head + mathutils.Vector(tail_off)
        eb.roll = 0.0
        eb.use_connect = False
        if parent_name is not None:
            eb.parent = edit_bones[parent_name]
        edit_bones[bname] = eb

    bpy.ops.object.mode_set(mode="OBJECT")

    # Store rest local matrices so we can apply world-aligned Euler XYZ deltas cleanly!
    rest_ml = {}
    rest_ml_inv = {}
    for bname in QUAD_BONE_NAMES:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # 2. Build culled-quad meshes grouped by material ID & assign smooth voxel bone weights
    eff_mats = np.where(occ & (mats == 0), np.uint8(MAT_SKIN), mats)
    pad = np.pad(occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = occ.shape

    mesh_objs = []
    total_quads = 0

    for mat_id, mspec in _MAT_SPECS.items():
        mat_mask = occ & (eff_mats == mat_id)
        if not np.any(mat_mask):
            continue

        verts_list = []
        cols_list = []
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

        mesh = bpy.data.meshes.new(f"{species}_{mspec['name']}_Mesh")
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
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(f"{species}_{mspec['name']}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        q_weights = compute_quadruped_weights(species, all_xv, all_yv, all_zv, all_parts)
        _assign_quad_weights_fast(obj, q_weights, quant_steps=50)
        mesh_objs.append(obj)

    info = {
        "species": species,
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "joints_v": joints_v,
        "total_quads": total_quads,
        "height_v": height_v,
    }
    return arm_obj, mesh_objs, info


# -----------------------------------------------------------------------------
# Clean World-Axis Pose Application & Exact Z=0 Grounding
# -----------------------------------------------------------------------------

def apply_quadruped_pose(
    arm_obj,
    mesh_objs,
    info: dict,
    pose: dict,
    yaw: float = 0.0,
    ground_mode: str = "clamp_zero",
) -> None:
    """Apply a quadruped pose dict to `arm_obj` with exact world-aligned Euler XYZ bone rotations.

    Parameters
    ----------
    pose : dict
        Maps bone_name -> (rx_deg, ry_deg, rz_deg) plus optional:
        - "root_loc": (dx, dy, dz) in canonical animal frame (-Y forward, +X left, +Z up)
        - "pelvis_loc": (dx, dy, dz) local translation of pelvis (for body drop / crouch / bounce)
    yaw : float
        Z-rotation in radians rotating canonical -Y animal to desired screen direction.
    ground_mode : str
        - "clamp_zero": prevent any vertex from dipping below Z=0 (lifts root if min_z < 0)
        - "snap_zero": snap lowest vertex strictly to Z=0.0 (ideal for stance & fallen die frames)
        - "none": leave root_loc.z untouched (used for airborne bounding run peaks!)
    """
    import bpy
    import mathutils

    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    pose_bones = arm_obj.pose.bones

    # Place armature object at desired yaw and horizontal offset
    rloc = mathutils.Vector(pose.get("root_loc", (0.0, 0.0, 0.0)))
    rot_z = mathutils.Matrix.Rotation(yaw, 3, "Z")
    arm_obj.location = rot_z @ rloc
    arm_obj.rotation_euler = (0.0, 0.0, yaw)

    # Apply each bone's local rotation (converted cleanly from canonical XYZ into bone space)
    for bname in QUAD_BONE_NAMES:
        pb = pose_bones[bname]
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        R_can = mathutils.Euler((math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])), "XYZ").to_matrix().to_4x4()
        if bname == "pelvis" and "pelvis_loc" in pose:
            px, py, pz = pose["pelvis_loc"]
            T_can = mathutils.Matrix.Translation((px, py, pz)) @ R_can
        else:
            T_can = R_can

        # Convert canonical delta around the bone's rest head into Blender pose-bone basis
        # Because bone rest origin is at rest_ml.translation, rotating around bone head in canonical axes is:
        # M_basis = rest_ml_inv @ T_head_world @ rest_ml
        head_p = rest_ml[bname].translation
        T_world = mathutils.Matrix.Translation(head_p) @ T_can @ mathutils.Matrix.Translation(-head_p)
        mb = rest_ml_inv[bname] @ T_world @ rest_ml[bname]
        loc, rot_q, _scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q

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
                # World Z = (M @ p).z ; since arm_obj only rotates around Z and translates, world Z = local Z + arm_obj.location.z
                # Wait: compute exact world Z using obj.matrix_world!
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
# Species-Specific Quadruped Animations (Stance, Run, Swing, Die)
# -----------------------------------------------------------------------------

def _stance_pose(species: str, i: int) -> tuple[dict, str]:
    """4-frame looping idle breathing, gentle alertness & tail/ear twitch."""
    ph = (i / 4.0) * math.tau
    s = math.sin(ph)
    c = math.cos(ph)

    if species == "wolf":
        p = {
            "pelvis":    ( 1.5 * s, 0.0, 0.0),
            "chest":     (-2.5 * s, 0.0, 1.5 * c),
            "neck":      (-2.0 * s, 0.0, 2.5 * c),
            "head":      ( 2.5 * s, 0.0, 3.0 * c),
            "tail_base": ( 5.0 * s, 0.0, 6.0 * c),
            "tail_tip":  ( 6.0 * c, 0.0, 8.0 * s),
            "pelvis_loc": (0.0, 0.0, 0.008 * s),
        }
    elif species == "boar":
        p = {
            "pelvis":    ( 1.5 * s, 0.0, 0.0),
            "chest":     (-2.0 * s, 0.0, 1.0 * c),
            "neck":      ( 2.5 * s, 0.0, 2.0 * c),
            "head":      ( 3.0 * s, 0.0, 2.5 * c),
            "tail_base": ( 8.0 * s, 0.0, 10.0 * c),
            "tail_tip":  (10.0 * c, 0.0, 14.0 * s),
            "pelvis_loc": (0.0, 0.0, 0.007 * s),
        }
    else:  # deer
        p = {
            "pelvis":    ( 1.0 * s, 0.0, 0.0),
            "chest":     (-1.5 * s, 0.0, 1.0 * c),
            "neck":      (-2.0 * s, 0.0, 3.0 * c),
            "head":      ( 2.0 * s, 0.0, 4.5 * c),
            "tail_base": ( 6.0 * s, 0.0, 4.0 * c),
            "tail_tip":  ( 5.0 * c, 0.0, 6.0 * s),
            "pelvis_loc": (0.0, 0.0, 0.006 * s),
        }
    return p, "snap_zero"


def _run_pose(species: str, i: int) -> tuple[dict, str]:
    """8-frame looping authentic quadruped gait per species."""
    ph = (i / 8.0) * math.tau

    if species == "wolf":
        # Low stretched predatory rotary gallop!
        # Front pair leads slightly staggered (fl leads fr by 0.65 rad); hind pair opposite phase
        sf1 = math.sin(ph)
        cf1 = math.cos(ph)
        sf2 = math.sin(ph - 0.65)
        cf2 = math.cos(ph - 0.65)

        sh1 = math.sin(ph + math.pi)
        ch1 = math.cos(ph + math.pi)
        sh2 = math.sin(ph + math.pi - 0.65)
        ch2 = math.cos(ph + math.pi - 0.65)

        # Spine flexes when front+hind gather, extends when stretched!
        stretch = math.cos(ph - 0.3)
        bounce = max(0.0, math.sin(ph * 2.0 - 0.5)) * 0.045
        p = {
            "pelvis":    ( -9.0 * stretch, 0.0, 3.0 * sf1),
            "chest":     ( 13.0 * stretch, 0.0, -4.0 * sf1),
            "neck":      (  6.0 - 5.0 * stretch, 0.0, 0.0),  # low stretched predatory head!
            "head":      ( -5.0 - 4.0 * stretch, 0.0, 0.0),
            # Front legs: -rx swings forward, +rx drives back; lower bends back (+rx) when swinging forward!
            "fl_upper":  (-34.0 * sf1 + 4.0, 0.0, 0.0),
            "fl_lower":  ( 36.0 * max(0.0, cf1) + 6.0, 0.0, 0.0),
            "fr_upper":  (-34.0 * sf2 + 4.0, 0.0, 0.0),
            "fr_lower":  ( 36.0 * max(0.0, cf2) + 6.0, 0.0, 0.0),
            # Hind legs: drive strongly back (+rx) then tuck sharply under (-rx)
            "bl_upper":  ( 32.0 * sh1 + 2.0, 0.0, 0.0),
            "bl_lower":  (-26.0 * max(0.0, -ch1) + 12.0 * max(0.0, ch1), 0.0, 0.0),
            "br_upper":  ( 32.0 * sh2 + 2.0, 0.0, 0.0),
            "br_lower":  (-26.0 * max(0.0, -ch2) + 12.0 * max(0.0, ch2), 0.0, 0.0),
            # Bushy tail streaming horizontally behind & whipping with stride
            "tail_base": ( 22.0 + 10.0 * stretch, 0.0, 6.0 * sf1),
            "tail_tip":  ( 14.0 - 10.0 * stretch, 0.0, 8.0 * cf1),
            "root_loc":  (0.0, -0.02 * stretch, bounce),
        }
        # Ground firmly on strike frames, allow crisp subtle airborne lift at gallop peak
        mode = "clamp_zero" if bounce > 0.015 else "snap_zero"
        return p, mode

    elif species == "boar":
        # Heavy driving aggressive charge trot / compact bounding charge!
        # Diagonal pairs (FL+BR vs FR+BL) with thick short legs & lowered tusk-first head
        s1 = math.sin(ph)
        c1 = math.cos(ph)
        s2 = math.sin(ph + math.pi)
        c2 = math.cos(ph + math.pi)
        bounce = abs(math.sin(ph)) * 0.025
        p = {
            "pelvis":    (  3.5 * c1, 2.5 * s1, 3.0 * s1),
            "chest":     (  5.0 - 4.0 * c1, -2.5 * s1, -3.5 * s1),
            "neck":      (  6.0 + 3.0 * c1, 0.0, 0.0),   # low charging head
            "head":      (  4.0 - 2.0 * c1, 0.0, 0.0),
            "fl_upper":  (-26.0 * s1, 0.0, 0.0),
            "fl_lower":  ( 28.0 * max(0.0, c1) + 4.0, 0.0, 0.0),
            "fr_upper":  (-26.0 * s2, 0.0, 0.0),
            "fr_lower":  ( 28.0 * max(0.0, c2) + 4.0, 0.0, 0.0),
            "bl_upper":  (-26.0 * s2, 0.0, 0.0),
            "bl_lower":  (-22.0 * max(0.0, c2) + 10.0 * max(0.0, -c2), 0.0, 0.0),
            "br_upper":  (-26.0 * s1, 0.0, 0.0),
            "br_lower":  (-22.0 * max(0.0, c1) + 10.0 * max(0.0, -c1), 0.0, 0.0),
            "tail_base": ( 26.0 + 10.0 * s1, 0.0, 8.0 * c1),
            "tail_tip":  ( 14.0, 0.0, 12.0 * s1),
            "root_loc":  (0.0, -0.015 * c1, bounce),
        }
        return p, "clamp_zero" if bounce > 0.012 else "snap_zero"

    else:  # deer — graceful high bounding flight-sprint!
        sf1 = math.sin(ph)
        cf1 = math.cos(ph)
        sf2 = math.sin(ph - 0.45)
        cf2 = math.cos(ph - 0.45)
        sh1 = math.sin(ph + math.pi + 0.25)
        ch1 = math.cos(ph + math.pi + 0.25)
        sh2 = math.sin(ph + math.pi - 0.25)
        ch2 = math.cos(ph + math.pi - 0.25)

        # High graceful bound arc (airborne suspension around frames 2..3!)
        bound = max(0.0, math.sin(ph - 0.35))
        air_z = (bound ** 1.4) * 0.115
        pitch = math.cos(ph - 0.25)  # +1 nose up takeoff, -1 nose down landing
        p = {
            "pelvis":    (-12.0 * pitch, 0.0, 0.0),
            "chest":     (  6.0 * pitch, 0.0, 0.0),
            "neck":      (  8.0 + 6.0 * pitch, 0.0, 0.0),  # graceful proud neck counter-balancing!
            "head":      ( -8.0 - 5.0 * pitch, 0.0, 0.0),  # antlers level & sweeping!
            # Front legs: graceful high tuck under chest on takeoff, reaching forward for landing
            "fl_upper":  (-36.0 * sf1 - 4.0, 0.0, 0.0),
            "fl_lower":  ( 48.0 * max(0.0, cf1) + 8.0, 0.0, 0.0),
            "fr_upper":  (-36.0 * sf2 - 4.0, 0.0, 0.0),
            "fr_lower":  ( 48.0 * max(0.0, cf2) + 8.0, 0.0, 0.0),
            # Hind legs: powerful push-off backward (+rx) then gathered underneath (-rx)
            "bl_upper":  ( 34.0 * sh1 + 2.0, 0.0, 0.0),
            "bl_lower":  (-30.0 * max(0.0, -ch1) + 14.0 * max(0.0, ch1), 0.0, 0.0),
            "br_upper":  ( 34.0 * sh2 + 2.0, 0.0, 0.0),
            "br_lower":  (-30.0 * max(0.0, -ch2) + 14.0 * max(0.0, ch2), 0.0, 0.0),
            # White-flag deer tail raised high during flight!
            "tail_base": ( 38.0 + 12.0 * bound, 0.0, 0.0),
            "tail_tip":  ( 20.0, 0.0, 0.0),
            "root_loc":  (0.0, -0.025 * pitch, air_z),
        }
        return p, "clamp_zero" if air_z > 0.02 else "snap_zero"


def _swing_pose(species: str, i: int) -> tuple[dict, str]:
    """4-frame melee attack: crouching lunge-bite (Wolf) / upward tusk-gore (Boar)."""
    if species == "wolf":
        # 0: coiled crouch back | 1: explosive forward lunge | 2: full bite strike | 3: recoil
        frames = [
            {  # 0: Coiled crouch back
                "pelvis": (-10.0, 0.0, 0.0), "chest": (12.0, 0.0, -6.0),
                "neck": (8.0, 0.0, -4.0), "head": (-10.0, 0.0, 4.0),
                "fl_upper": (-22.0, 0.0, 0.0), "fl_lower": (30.0, 0.0, 0.0),
                "fr_upper": (-18.0, 0.0, 0.0), "fr_lower": (26.0, 0.0, 0.0),
                "bl_upper": (-20.0, 0.0, 0.0), "bl_lower": (26.0, 0.0, 0.0),
                "br_upper": (-18.0, 0.0, 0.0), "br_lower": (24.0, 0.0, 0.0),
                "tail_base": (-14.0, 0.0, 0.0), "tail_tip": (-10.0, 0.0, 0.0),
                "root_loc": (0.0, 0.09, -0.04),
            },
            {  # 1: Explosive lunge forward
                "pelvis": (14.0, 0.0, 0.0), "chest": (-16.0, 0.0, 6.0),
                "neck": (-12.0, 0.0, 4.0), "head": (6.0, 0.0, 0.0),
                "fl_upper": (-44.0, 0.0, 0.0), "fl_lower": (22.0, 0.0, 0.0),
                "fr_upper": (-32.0, 0.0, 0.0), "fr_lower": (28.0, 0.0, 0.0),
                "bl_upper": (28.0, 0.0, 0.0), "bl_lower": (-14.0, 0.0, 0.0),
                "br_upper": (24.0, 0.0, 0.0), "br_lower": (-10.0, 0.0, 0.0),
                "tail_base": (26.0, 0.0, 0.0), "tail_tip": (16.0, 0.0, 0.0),
                "root_loc": (0.0, -0.08, 0.04),
            },
            {  # 2: Peak fierce snapping bite!
                "pelvis": (8.0, 0.0, 0.0), "chest": (10.0, 0.0, 10.0),
                "neck": (14.0, 0.0, 8.0), "head": (12.0, 0.0, -6.0),
                "fl_upper": (-26.0, 0.0, 0.0), "fl_lower": (10.0, 0.0, 0.0),
                "fr_upper": (16.0, 0.0, 0.0), "fr_lower": (14.0, 0.0, 0.0),
                "bl_upper": (18.0, 0.0, 0.0), "bl_lower": (-6.0, 0.0, 0.0),
                "br_upper": (12.0, 0.0, 0.0), "br_lower": (-4.0, 0.0, 0.0),
                "tail_base": (18.0, 0.0, -8.0), "tail_tip": (10.0, 0.0, -10.0),
                "root_loc": (0.0, -0.11, -0.02),
            },
            {  # 3: Recoil back to fighting stance
                "pelvis": (-4.0, 0.0, 0.0), "chest": (4.0, 0.0, 3.0),
                "neck": (2.0, 0.0, 2.0), "head": (-2.0, 0.0, 0.0),
                "fl_upper": (-10.0, 0.0, 0.0), "fl_lower": (12.0, 0.0, 0.0),
                "fr_upper": (4.0, 0.0, 0.0), "fr_lower": (6.0, 0.0, 0.0),
                "bl_upper": (6.0, 0.0, 0.0), "bl_lower": (0.0, 0.0, 0.0),
                "br_upper": (4.0, 0.0, 0.0), "br_lower": (0.0, 0.0, 0.0),
                "tail_base": (6.0, 0.0, 0.0), "tail_tip": (4.0, 0.0, 0.0),
                "root_loc": (0.0, -0.03, 0.0),
            },
        ]
        return frames[i], "clamp_zero" if i == 1 else "snap_zero"

    elif species == "boar":
        # 0: Low braced head-drop | 1: Driving forward thrust | 2: Violent upward tusk-gore slash! | 3: Heavy settle
        frames = [
            {  # 0: Head dropped low near ground, tusks poised!
                "pelvis": (-6.0, 0.0, 0.0), "chest": (12.0, 0.0, -6.0),
                "neck": (20.0, 0.0, -6.0), "head": (18.0, 0.0, -4.0),
                "fl_upper": (-14.0, 0.0, 0.0), "fl_lower": (20.0, 0.0, 0.0),
                "fr_upper": (-10.0, 0.0, 0.0), "fr_lower": (18.0, 0.0, 0.0),
                "bl_upper": (-12.0, 0.0, 0.0), "bl_lower": (16.0, 0.0, 0.0),
                "br_upper": (-10.0, 0.0, 0.0), "br_lower": (14.0, 0.0, 0.0),
                "tail_base": (14.0, 0.0, 0.0), "tail_tip": (12.0, 0.0, 0.0),
                "root_loc": (0.0, 0.06, -0.02),
            },
            {  # 1: Explosive forward charge-thrust with tusks hooking forward
                "pelvis": (6.0, 0.0, 0.0), "chest": (4.0, 0.0, 6.0),
                "neck": (4.0, 0.0, 6.0), "head": (-4.0, 0.0, 8.0),
                "fl_upper": (-26.0, 0.0, 0.0), "fl_lower": (18.0, 0.0, 0.0),
                "fr_upper": (16.0, 0.0, 0.0), "fr_lower": (10.0, 0.0, 0.0),
                "bl_upper": (22.0, 0.0, 0.0), "bl_lower": (-10.0, 0.0, 0.0),
                "br_upper": (16.0, 0.0, 0.0), "br_lower": (-6.0, 0.0, 0.0),
                "tail_base": (28.0, 0.0, 0.0), "tail_tip": (18.0, 0.0, 0.0),
                "root_loc": (0.0, -0.07, 0.01),
            },
            {  # 2: Violent upward tusk-gore slash peak!
                "pelvis": (10.0, 0.0, 0.0), "chest": (-16.0, 0.0, 12.0),
                "neck": (-22.0, 0.0, 10.0), "head": (-26.0, 0.0, 12.0),
                "fl_upper": (-20.0, 0.0, 0.0), "fl_lower": (8.0, 0.0, 0.0),
                "fr_upper": (10.0, 0.0, 0.0), "fr_lower": (6.0, 0.0, 0.0),
                "bl_upper": (14.0, 0.0, 0.0), "bl_lower": (-4.0, 0.0, 0.0),
                "br_upper": (10.0, 0.0, 0.0), "br_lower": (-4.0, 0.0, 0.0),
                "tail_base": (34.0, 0.0, -10.0), "tail_tip": (20.0, 0.0, -12.0),
                "root_loc": (0.0, -0.09, 0.02),
            },
            {  # 3: Heavy recover
                "pelvis": (2.0, 0.0, 0.0), "chest": (-4.0, 0.0, 4.0),
                "neck": (-6.0, 0.0, 3.0), "head": (-6.0, 0.0, 3.0),
                "fl_upper": (-8.0, 0.0, 0.0), "fl_lower": (6.0, 0.0, 0.0),
                "fr_upper": (4.0, 0.0, 0.0), "fr_lower": (4.0, 0.0, 0.0),
                "bl_upper": (4.0, 0.0, 0.0), "bl_lower": (0.0, 0.0, 0.0),
                "br_upper": (4.0, 0.0, 0.0), "br_lower": (0.0, 0.0, 0.0),
                "tail_base": (10.0, 0.0, 0.0), "tail_tip": (6.0, 0.0, 0.0),
                "root_loc": (0.0, -0.03, 0.0),
            },
        ]
        return frames[i], "snap_zero"

    else:  # deer (timid — stub stance if ever called)
        return _stance_pose(species, i)


def _die_pose(species: str, i: int) -> tuple[dict, str]:
    """6-frame dramatic collapse onto anatomical left side cleanly resting at Z = 0.0."""
    # Progress curves: 0=hit recoil, 1=buckle, 2=tipping, 3=impact, 4=settle, 5=limp rest
    fall = [0.0, 0.24, 0.58, 0.86, 0.97, 1.0][i]
    recoil = [1.0, 0.65, 0.2, 0.0, 0.0, 0.0][i]
    buck = [0.25, 0.85, 0.95, 0.55, 0.25, 0.15][i]

    roll_max = SPECIES_RIG_SPEC[species]["die_rest_roll"]
    roll = roll_max * fall

    # On Deer, slightly tilt head gently so antlers rest cleanly on the ground beside the body
    head_pitch = (-18.0 * recoil + 16.0 * fall) if species != "deer" else (-22.0 * recoil + 26.0 * fall)
    neck_pitch = (-12.0 * recoil + 18.0 * fall) if species != "deer" else (-14.0 * recoil + 24.0 * fall)

    p = {
        "root":      (0.0, roll, 0.0),
        "pelvis":    (-8.0 * recoil + 4.0 * fall, 0.0, 6.0 * fall),
        "chest":     (-10.0 * recoil + 6.0 * fall, 0.0, -8.0 * fall),
        "neck":      (neck_pitch, 6.0 * fall, -10.0 * fall),
        "head":      (head_pitch, 8.0 * fall, -12.0 * fall),
        # Legs buckle during fall, then sprawl limp/relaxed on final frames
        "fl_upper":  (-28.0 * buck - 18.0 * fall, 0.0, 0.0),
        "fl_lower":  ( 48.0 * buck + 24.0 * fall, 0.0, 0.0),
        "fr_upper":  (-16.0 * buck + 12.0 * fall, -14.0 * fall, 0.0),
        "fr_lower":  ( 36.0 * buck + 16.0 * fall, 0.0, 0.0),
        "bl_upper":  (-24.0 * buck - 12.0 * fall, 0.0, 0.0),
        "bl_lower":  ( 32.0 * buck + 20.0 * fall, 0.0, 0.0),
        "br_upper":  (-12.0 * buck + 16.0 * fall, -14.0 * fall, 0.0),
        "br_lower":  ( 24.0 * buck + 14.0 * fall, 0.0, 0.0),
        "tail_base": (-14.0 * fall, 0.0, 12.0 * fall),
        "tail_tip":  (-10.0 * fall, 0.0, 14.0 * fall),
        # Shift fallen body cleanly back over the sprite anchor (keep Deer antlers well inside 256px tile!)
        "root_loc":  (-0.22 * fall if species != "deer" else -0.18 * fall,
                      0.05 * fall if species != "deer" else 0.30 * fall,
                      0.0),
    }
    # Strictly snap lowest deformed vertex to Z = 0.0 on EVERY death frame -> ZERO floor clipping!
    return p, "snap_zero"


def _block_pose(species: str, i: int) -> tuple[dict, str]:
    """2-frame defensive brace / flinch pose matching IdleRealm's `block` slot."""
    k = 0.55 if i == 0 else 1.0
    if species == "wolf":
        p = {
            "pelvis":    (-6.0 * k, 0.0, 0.0),
            "chest":     (10.0 * k, 0.0, -4.0 * k),
            "neck":      ( 8.0 * k, 0.0, -3.0 * k),
            "head":      (-8.0 * k, 0.0,  3.0 * k),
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
            "root_loc":  (0.0, 0.04 * k, -0.025 * k),
        }
    elif species == "boar":
        p = {
            "pelvis":    (-5.0 * k, 0.0, 0.0),
            "chest":     (10.0 * k, 0.0, 0.0),
            "neck":      (14.0 * k, 0.0, 0.0),
            "head":      (10.0 * k, 0.0, 0.0),
            "fl_upper":  (-12.0 * k, 0.0, 0.0),
            "fl_lower":  ( 18.0 * k, 0.0, 0.0),
            "fr_upper":  (-10.0 * k, 0.0, 0.0),
            "fr_lower":  ( 16.0 * k, 0.0, 0.0),
            "bl_upper":  (-10.0 * k, 0.0, 0.0),
            "bl_lower":  ( 14.0 * k, 0.0, 0.0),
            "br_upper":  ( -8.0 * k, 0.0, 0.0),
            "br_lower":  ( 12.0 * k, 0.0, 0.0),
            "tail_base": ( 12.0 * k, 0.0, 0.0),
            "root_loc":  (0.0, 0.03 * k, -0.015 * k),
        }
    else:  # deer — startled coiled alert brace ready to bolt
        p = {
            "pelvis":    (-6.0 * k, 0.0, 0.0),
            "chest":     (-4.0 * k, 0.0, 0.0),
            "neck":      (-10.0 * k, 0.0, 5.0 * k),
            "head":      (  6.0 * k, 0.0, 6.0 * k),
            "fl_upper":  (-10.0 * k, 0.0, 0.0),
            "fl_lower":  ( 14.0 * k, 0.0, 0.0),
            "fr_upper":  ( -8.0 * k, 0.0, 0.0),
            "fr_lower":  ( 12.0 * k, 0.0, 0.0),
            "bl_upper":  (-10.0 * k, 0.0, 0.0),
            "bl_lower":  ( 14.0 * k, 0.0, 0.0),
            "br_upper":  ( -8.0 * k, 0.0, 0.0),
            "br_lower":  ( 12.0 * k, 0.0, 0.0),
            "tail_base": ( 26.0 * k, 0.0, 0.0),
            "root_loc":  (0.0, 0.03 * k, -0.015 * k),
        }
    return p, "snap_zero"


def get_animal_pose(species: str, anim: str, frame_idx: int) -> tuple[dict, str]:
    """Return `(pose_dict, ground_mode)` for `(species, anim, frame_idx)`."""
    if anim == "stance":
        return _stance_pose(species, frame_idx)
    if anim == "run":
        return _run_pose(species, frame_idx)
    if anim == "swing":
        return _swing_pose(species, frame_idx)
    if anim == "block":
        return _block_pose(species, frame_idx)
    if anim == "die":
        return _die_pose(species, frame_idx)
    raise ValueError(f"Unknown animation: {anim!r}")
