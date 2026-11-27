"""IdleRealm Hero V6 — Skeletal Rig, Smooth-Skinned 300-Voxel Armature & 13-Animation Layer Exporter.

Bridges Hero V6's 300-voxel procedural hero (`body_physique.py`, `head_hair.py`,
`clothing/`) cleanly onto IdleRealm's canonical `render_characters.Rig` &
`hero_anims.ANIMS` pipeline (all 13 `BODY_ANIMS` + `TWO_HAND` IK) and exports
drop-in `assets/rendered/layers/<name>.png` + `<name>.json` sprite atlases.

Coordinate Alignment:
    - Hero V6 canvas: 1 voxel = 1.65 / 300.0 = 0.0055u, facing -Y, anatomical left +X, Z=0 soles.
    - IdleRealm Rig:  facing +Y, anatomical right +X, anatomical left -X, Z=0 soles.
    - Rotating Hero V6 vertices by 180 deg around Z: (wx, wy, wz) = (-cx, -cy, cz)
      aligns Hero V6 100% identically to `render_characters.Rig` while preserving
      outward counter-clockwise quad winding (det = +1).

CLI Usage (Blender 5.3 headless):
    # Fast 13-animation + 8-frame SE run preview contact sheet:
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/hero_v6/rig_and_anim.py -- \
        --preview --out=A:/IdleRealm/build/mockups/hero_v6_anims_preview --samples=12

    # Export IdleRealm layered sprite atlases:
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/hero_v6/rig_and_anim.py -- \
        --export --out=A:/IdleRealm/assets/rendered/layers --work=A:/IdleRealm/build/hero_v6_work \
        --layers=clothes,male_head1 --samples=16
"""

from __future__ import annotations

import math
import os
import shutil
import sys
import time
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import (  # noqa: E402
    MAT_CLOTH,
    MAT_EYE,
    MAT_HAIR,
    MAT_SKIN,
    VoxelCanvas,
    bake_stylized_shading,
)
from hero_v6.body_physique import sculpt_male_body  # noqa: E402
from hero_v6.head_hair import (  # noqa: E402
    PART_BROW,
    PART_EYE,
    PART_HAIR,
    PART_HEAD,
    sculpt_male_head_and_hair,
)
from hero_v6.clothing import (  # noqa: E402
    PART_GLOVES,
    PART_HAT,
    equip_cloth_outfit,
)
from hero_v6.render_engine import (  # noqa: E402
    _FACE_DEFS,
    _MAT_SPECS,
    _make_voxel_material,
)

# -----------------------------------------------------------------------------
# Canonical Constants, Build Proportions & Bone Hierarchy
# -----------------------------------------------------------------------------

TARGET_WORLD_HEIGHT = 1.65
CANONICAL_HEIGHT = 300
VOX_SIZE = TARGET_WORLD_HEIGHT / float(CANONICAL_HEIGHT)  # 0.0055 u/voxel

HEAD_PART_IDS = (PART_HEAD, PART_HAIR, PART_EYE, PART_BROW, PART_HAT)

BODY_ANIMS = [
    "stance", "run", "die", "block", "throw",
    "slash", "stab", "heavy", "chop", "mine",
    "bash", "shoot", "fish",
]

# Exact Hero V6 anatomical joint proportions at vox_size = 0.0055:
#   ankle=0.10 (18.2v), knee=0.45 (81.8v), hip_z=0.78 (141.8v, hip_l/r at 0.76 = 138.2v),
#   chest=0.93 (169.1v), neck=1.225 (222.7v), shoulder_l/r=(+-0.195, 0, 1.175 = 213.6v),
#   elbow=0.870 (158.2v), hand=0.705 (128.2v), grip=0.670 (121.8v).
HERO_V6_BUILD_KW = dict(
    ankle=0.10,
    shin=0.35,
    thigh=0.33,
    hip_w=0.075,
    spine=0.15,
    chest_h=0.295,
    shoulder_w=0.195,
    upper_arm=0.305,
    forearm=0.165,
    head_r=0.145,
)

# Topological parent-before-child bone list: (bone_name, parent_name, tail_offset_xyz)
BONE_HIERARCHY = (
    ("root",       None,         (0.0, 0.0,  0.08)),
    ("pelvis",     "root",       (0.0, 0.0,  0.08)),
    ("chest",      "pelvis",     (0.0, 0.0,  0.08)),
    ("neck",       "chest",      (0.0, 0.0,  0.08)),
    ("shoulder_l", "chest",      (0.0, 0.0, -0.08)),
    ("elbow_l",    "shoulder_l", (0.0, 0.0, -0.08)),
    ("hand_l",     "elbow_l",    (0.0, 0.0, -0.08)),
    ("shoulder_r", "chest",      (0.0, 0.0, -0.08)),
    ("elbow_r",    "shoulder_r", (0.0, 0.0, -0.08)),
    ("hand_r",     "elbow_r",    (0.0, 0.0, -0.08)),
    ("hip_l",      "pelvis",     (0.0, 0.0, -0.08)),
    ("knee_l",     "hip_l",      (0.0, 0.0, -0.08)),
    ("ankle_l",    "knee_l",     (0.0, 0.0, -0.08)),
    ("hip_r",      "pelvis",     (0.0, 0.0, -0.08)),
    ("knee_r",     "hip_r",      (0.0, 0.0, -0.08)),
    ("ankle_r",    "knee_r",     (0.0, 0.0, -0.08)),
)

BONE_NAMES = tuple(name for name, _, _ in BONE_HIERARCHY)

DEFAULT_CLOTH_KWARGS = dict(
    shirt_color="linen",
    sash_color="walnut",
    pants_color="olive",
    hat_color=None,
    hat_trim="#A67B3E",
    gloves_color="walnut",
    gloves_trim="#8C6D4E",
)


def _import_blender_modules():
    """Import IdleRealm's shared Blender modules safely (suppressing render_layers.main)."""
    os.environ["RL_NO_MAIN"] = "1"
    import common as C
    import hero_anims as H
    import render_characters as R
    import render_layers as RL
    return C, H, R, RL


def make_hero_v6_build():
    """Return `render_characters.Build` matching Hero V6's exact 300-voxel joints."""
    _, _, R, _ = _import_blender_modules()
    return R.Build(**HERO_V6_BUILD_KW)


# -----------------------------------------------------------------------------
# Dynamic Hero V6 Builder (with Region-Isolated Rig SDFs)
# -----------------------------------------------------------------------------

def build_hero_v6_with_rig(
    cloth_kwargs: dict | None = None,
    *,
    clean_passes: int = 1,
) -> tuple[VoxelCanvas, dict]:
    """Sculpt Hero V6 Male + Head + modular cloth outfit and return `(canvas, rig_sdfs)`.

    Dynamically invokes `sculpt_male_body(..., return_sdfs=True)`,
    `sculpt_male_head_and_hair`, and `equip_cloth_outfit` so any updates to
    garment modules (such as extended wrist-covering sleeves) are picked up
    automatically.
    """
    t0 = time.perf_counter()
    kw = dict(DEFAULT_CLOTH_KWARGS)
    if cloth_kwargs:
        kw.update(cloth_kwargs)

    canvas = VoxelCanvas.from_bounds(
        xmin=-76.0,
        xmax=76.0,
        ymin=-56.0,
        ymax=56.0,
        zmin=0.0,
        zmax=304.0,
    )

    pants_color = kw.get("pants_color")
    rig_sdfs = sculpt_male_body(canvas, underwear=(pants_color is None), return_sdfs=True)
    sculpt_male_head_and_hair(canvas)

    equip_cloth_outfit(
        canvas,
        rig_sdfs,
        style=kw.get("style", "adventurer"),
        pants_color=pants_color,
        shirt_color=kw.get("shirt_color"),
        gloves_color=kw.get("gloves_color"),
        hat_color=kw.get("hat_color"),
        pants_trim=kw.get("pants_trim"),
        shirt_trim=kw.get("shirt_trim"),
        sash_color=kw.get("sash_color"),
        gloves_trim=kw.get("gloves_trim"),
        hat_trim=kw.get("hat_trim"),
    )

    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == MAT_EYE)
        | (canvas.mat == MAT_HAIR)
        | (canvas.mat == MAT_CLOTH)
        | (gz < 10.0)
        | ((gz >= 104.0) & (gz <= 136.0))
        | ((gz >= 224.0) & (gz <= 258.0))
    )
    if clean_passes > 0:
        canvas.clean(protect_mask=protect, passes=clean_passes)

    bake_stylized_shading(canvas)

    dt = time.perf_counter() - t0
    st = canvas.stats()
    print(
        f"[HeroV6-Rig] Built voxel canvas (shirt={kw.get('shirt_color')}, "
        f"pants={kw.get('pants_color')}, gloves={kw.get('gloves_color')}, "
        f"hat={kw.get('hat_color')}) in {dt:.2f}s | "
        f"height_v={st['height_v']} | solid={st['solid_voxels']:,}",
        flush=True,
    )
    return canvas, rig_sdfs


# -----------------------------------------------------------------------------
# Blender Armature & Exact Rig Synchronization
# -----------------------------------------------------------------------------

def create_hero_v6_armature(rig):
    """Create `HeroV6_Armature` matching every joint of `rig` at exact rest world positions.

    Returns `(arm_obj, rest_info)` where `rest_info` stores pre-inverted rest
    matrices enabling exact single-pass synchronization from `rig.j[name].matrix_world`
    to `pose_bone.location` / `pose_bone.rotation_quaternion` with zero axis flips.
    """
    import bpy
    import mathutils

    bpy.context.view_layer.update()

    # Capture rest world matrices of every rig joint (must be in zero rest pose).
    rig_rest = {name: rig.j[name].matrix_world.copy() for name in BONE_NAMES}
    rig_rest_inv = {name: m.inverted() for name, m in rig_rest.items()}

    arm_data = bpy.data.armatures.new("HeroV6_Armature")
    arm_obj = bpy.data.objects.new("HeroV6_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)
    arm_obj.scale = (1.0, 1.0, 1.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for name, parent_name, tail_off in BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(name)
        head = rig_rest[name].translation.copy()
        eb.head = head
        eb.tail = head + mathutils.Vector(tail_off)
        eb.roll = 0.0
        eb.use_connect = False
        if parent_name is not None:
            eb.parent = edit_bones[parent_name]
        edit_bones[name] = eb

    bpy.ops.object.mode_set(mode="OBJECT")

    bone_mat_local = {}
    bone_mat_local_inv = {}
    for name in BONE_NAMES:
        ml = arm_data.bones[name].matrix_local.copy()
        bone_mat_local[name] = ml
        bone_mat_local_inv[name] = ml.inverted()
        pb = arm_obj.pose.bones[name]
        pb.rotation_mode = "QUATERNION"

    rest_info = {
        "rig_rest": rig_rest,
        "rig_rest_inv": rig_rest_inv,
        "bone_mat_local": bone_mat_local,
        "bone_mat_local_inv": bone_mat_local_inv,
    }
    return arm_obj, rest_info


def pose_rig_frame(rig, anim: str, frame_idx: int, yaw: float) -> None:
    """Pose `rig` at `(anim, frame_idx, yaw)` including `TWO_HAND` left-hand IK."""
    import bpy
    import mathutils

    _, H, _, _ = _import_blender_modules()
    _n, fn = H.ANIMS[anim]
    rig.pose(fn(rig.b, frame_idx), yaw)
    bpy.context.view_layer.update()
    if anim in H.TWO_HAND:
        target = rig.j["grip_r"].matrix_world @ mathutils.Vector(H.TWO_HAND[anim])
        H.solve_left_hand(rig, target)
        bpy.context.view_layer.update()


def sync_armature_from_rig(arm_obj, rig, rest_info: dict, frame: int | None = None) -> None:
    """Drive `HeroV6_Armature` pose bones so every bone's skinning matrix matches
    `rig.j[name].matrix_world @ rig_rest_inv[name]` identically.

    If `frame` is not None, inserts keyframes on `location` and `rotation_quaternion`.
    """
    rig_rest_inv = rest_info["rig_rest_inv"]
    bone_ml = rest_info["bone_mat_local"]
    bone_ml_inv = rest_info["bone_mat_local_inv"]

    # World-space deformation transform D[name] = E_posed[name] @ E_rest[name]^(-1)
    D = {name: rig.j[name].matrix_world @ rig_rest_inv[name] for name in BONE_NAMES}
    D_inv = {name: m.inverted() for name, m in D.items()}

    pose_bones = arm_obj.pose.bones
    for name, parent_name, _ in BONE_HIERARCHY:
        rel = D[name] if parent_name is None else (D_inv[parent_name] @ D[name])
        mb = bone_ml_inv[name] @ rel @ bone_ml[name]
        loc, rot_q, _scl = mb.decompose()
        pb = pose_bones[name]
        pb.location = loc
        pb.rotation_quaternion = rot_q
        if frame is not None:
            pb.keyframe_insert("location", frame=frame)
            pb.keyframe_insert("rotation_quaternion", frame=frame)


# -----------------------------------------------------------------------------
# Region-Isolated Per-Voxel Bone Weighting (Zero Tearing / Zero Cross-Pull)
# -----------------------------------------------------------------------------

def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    """Float32 Hermite smoothstep from 0 at `edge0` to 1 at `edge1`."""
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return (t * t * (np.float32(3.0) - np.float32(2.0) * t)).astype(np.float32)


def _sample_sdf_at(
    sdf: np.ndarray | None,
    sl: tuple[slice, slice, slice] | None,
    ii: np.ndarray,
    jj: np.ndarray,
    kk: np.ndarray,
    default: float = 1e4,
) -> np.ndarray:
    """Sample a sliced float32 SDF buffer at integer canvas indices `(ii, jj, kk)`."""
    out = np.full(len(ii), np.float32(default), dtype=np.float32)
    if sdf is None or sl is None or len(ii) == 0:
        return out
    sx, sy, sz = sl
    m = (
        (ii >= sx.start) & (ii < sx.stop)
        & (jj >= sy.start) & (jj < sy.stop)
        & (kk >= sz.start) & (kk < sz.stop)
    )
    if np.any(m):
        out[m] = sdf[ii[m] - sx.start, jj[m] - sy.start, kk[m] - sz.start]
    return out


def _compute_body_weights(
    ii: np.ndarray,
    jj: np.ndarray,
    kk: np.ndarray,
    x_hero: np.ndarray,
    z_hero: np.ndarray,
    parts: np.ndarray,
    rig_sdfs: dict | None,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized, region-isolated bone weights for Body voxels.

    Hero V6 coordinate convention:
        - `x_hero > 0`: anatomical LEFT  (`shoulder_l`, `elbow_l`, `hand_l`, `hip_l`, `knee_l`, `ankle_l`)
        - `x_hero < 0`: anatomical RIGHT (`shoulder_r`, `elbow_r`, `hand_r`, `hip_r`, `knee_r`, `ankle_r`)
        - `z_hero`: voxel height from floor sole (0..300)
    """
    n = len(ii)
    weights = {b: np.zeros(n, dtype=np.float32) for b in BONE_NAMES if b != "root"}

    if rig_sdfs is not None:
        d_core = _sample_sdf_at(rig_sdfs.get("d_core"), rig_sdfs.get("sl_core"), ii, jj, kk)
        d_arm_l = _sample_sdf_at(rig_sdfs.get("d_arm_l"), rig_sdfs.get("sl_arm_l"), ii, jj, kk)
        d_arm_r = _sample_sdf_at(rig_sdfs.get("d_arm_r"), rig_sdfs.get("sl_arm_r"), ii, jj, kk)
    else:
        d_core = np.full(n, np.float32(1e4), dtype=np.float32)
        d_arm_l = np.full(n, np.float32(1e4), dtype=np.float32)
        d_arm_r = np.full(n, np.float32(1e4), dtype=np.float32)

    is_glove = parts == np.uint8(PART_GLOVES)

    # 1. Left Arm (anatomical left: x_hero > 0)
    is_arm_l = (
        (is_glove & (x_hero >= np.float32(0.0)))
        | (
            (z_hero >= np.float32(100.0))
            & (x_hero > np.float32(22.0))
            & ((d_arm_l <= d_core + np.float32(0.5)) | (x_hero > np.float32(34.0)))
        )
    )

    # 2. Right Arm (anatomical right: x_hero < 0)
    is_arm_r = (~is_arm_l) & (
        (is_glove & (x_hero < np.float32(0.0)))
        | (
            (z_hero >= np.float32(100.0))
            & (x_hero < np.float32(-22.0))
            & ((d_arm_r <= d_core + np.float32(0.5)) | (x_hero < np.float32(-34.0)))
        )
    )

    # 3. Left & Right Legs (strictly isolated by sign of x_hero below z = 134)
    not_arms = (~is_arm_l) & (~is_arm_r)
    is_leg_l = not_arms & (z_hero < np.float32(134.0)) & (x_hero >= np.float32(0.0))
    is_leg_r = not_arms & (z_hero < np.float32(134.0)) & (x_hero < np.float32(0.0))

    # 4. Torso / Pelvis / Neck Core
    is_core = not_arms & (z_hero >= np.float32(134.0))

    # --- Assign Arm Chains (chest -> shoulder -> elbow -> hand) ---
    for mask, side, sign in ((is_arm_l, "l", 1.0), (is_arm_r, "r", -1.0)):
        if not np.any(mask):
            continue
        ax = (x_hero[mask] * np.float32(sign)).astype(np.float32)
        az = z_hero[mask]

        # Smooth chest -> shoulder transition ONLY in the upper shoulder bridge (z >= 184),
        # keeping the hanging arm/sleeve/glove strictly free of chest pull below armpit.
        t_sh_x = _smoothstep(24.0, 34.0, ax)
        t_sh_z = _smoothstep(184.0, 194.0, az)
        t_sh = np.float32(1.0) - t_sh_z * (np.float32(1.0) - t_sh_x)

        # Smooth elbow bend around z = 158 +- 7 (151..165)
        t_el = np.float32(1.0) - _smoothstep(151.0, 165.0, az)
        # Smooth wrist bend around z = 128 +- 5 (123..133)
        t_ha = np.float32(1.0) - _smoothstep(123.0, 133.0, az)

        weights["chest"][mask] = np.float32(1.0) - t_sh
        weights[f"shoulder_{side}"][mask] = t_sh * (np.float32(1.0) - t_el)
        weights[f"elbow_{side}"][mask] = t_sh * t_el * (np.float32(1.0) - t_ha)
        weights[f"hand_{side}"][mask] = t_sh * t_el * t_ha

    # --- Assign Leg Chains (pelvis -> hip -> knee -> ankle) ---
    for mask, side in ((is_leg_l, "l"), (is_leg_r, "r")):
        if not np.any(mask):
            continue
        lz = z_hero[mask]

        # Smooth pelvis -> hip transition at z = 118..134 (matches 100% pelvis at z = 134)
        t_hip = np.float32(1.0) - _smoothstep(118.0, 134.0, lz)
        # Smooth knee bend around z = 82 +- 8 (74..90)
        t_kn = np.float32(1.0) - _smoothstep(74.0, 90.0, lz)
        # Smooth ankle bend around z = 18 +- 5 (13..23)
        t_an = np.float32(1.0) - _smoothstep(13.0, 23.0, lz)

        weights["pelvis"][mask] = np.float32(1.0) - t_hip
        weights[f"hip_{side}"][mask] = t_hip * (np.float32(1.0) - t_kn)
        weights[f"knee_{side}"][mask] = t_hip * t_kn * (np.float32(1.0) - t_an)
        weights[f"ankle_{side}"][mask] = t_hip * t_kn * t_an

    # --- Assign Core Torso Chain (pelvis -> chest -> neck) ---
    if np.any(is_core):
        cz = z_hero[is_core]
        t_ch = _smoothstep(148.0, 178.0, cz)
        t_nk = _smoothstep(216.0, 228.0, cz)

        weights["pelvis"][is_core] = np.float32(1.0) - t_ch
        weights["chest"][is_core] = t_ch * (np.float32(1.0) - t_nk)
        weights["neck"][is_core] = t_ch * t_nk

    return weights


def _assign_quad_weights_fast(obj, quad_weights: dict[str, np.ndarray], quant_steps: int = 50) -> None:
    """Assign identical bone weights to all 4 corner vertices of each quad face.

    Quantizes non-zero weights into `quant_steps` bins (2% precision) so Blender's
    `vg.add(indices, weight, 'REPLACE')` executes in ~200 fast batch C calls
    instead of hundreds of thousands of per-vertex Python calls.
    """
    corner_offsets = np.arange(4, dtype=np.int32)[None, :]
    inv_steps = 1.0 / float(quant_steps)

    for bone_name, w_arr in quad_weights.items():
        if w_arr is None or len(w_arr) == 0:
            continue
        bins = np.rint(np.clip(w_arr, np.float32(0.0), np.float32(1.0)) * np.float32(quant_steps)).astype(np.int32)
        nz = bins > 0
        if not np.any(nz):
            continue

        vg = obj.vertex_groups.get(bone_name) or obj.vertex_groups.new(name=bone_name)
        for b_val in np.unique(bins[nz]):
            q_idx = np.flatnonzero(bins == b_val).astype(np.int32)
            v_idx = (q_idx[:, None] * np.int32(4) + corner_offsets).ravel().tolist()
            vg.add(v_idx, float(b_val) * inv_steps, "REPLACE")


def _build_skinned_group(
    canvas: VoxelCanvas,
    group_occ: np.ndarray,
    group_name: str,
    arm_obj,
    k_min: int,
    vox_size: float,
    *,
    rigid_bone: str | None = None,
    rig_sdfs: dict | None = None,
) -> tuple[list, int]:
    """Build culled-quad 1:1:1 voxel Blender meshes rotated 180 deg around Z to match Rig."""
    import bpy

    if not np.any(group_occ):
        return [], 0

    rgb = canvas.rgb
    mats = canvas.mat
    parts_grid = canvas.part
    gx0, gy0, _gz0 = canvas.origin
    vs32 = np.float32(vox_size)

    eff_mats = np.where(group_occ & (mats == 0), np.uint8(MAT_SKIN), mats)
    # Cull faces strictly against `group_occ` so Body neck-top and Head jaw-bottom stay capped!
    pad = np.pad(group_occ, 1, mode="constant", constant_values=False)
    nx, ny, nz = group_occ.shape

    objs = []
    total_quads = 0

    for mat_id, spec in _MAT_SPECS.items():
        mat_mask = group_occ & (eff_mats == mat_id)
        if not np.any(mat_mask):
            continue

        verts_list = []
        cols_list = []
        ii_list = []
        jj_list = []
        kk_list = []
        n_quads = 0

        for (dx, dy, dz), corners in _FACE_DEFS:
            nbr = pad[1 + dx:nx + 1 + dx, 1 + dy:ny + 1 + dy, 1 + dz:nz + 1 + dz]
            vis = mat_mask & (~nbr)
            if not np.any(vis):
                continue

            ii, jj, kk = np.where(vis)
            m = len(ii)

            cx_hero = ii.astype(np.float32) + np.float32(gx0)
            cy_hero = jj.astype(np.float32) + np.float32(gy0)
            cz_hero = kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)

            # Rotate 180 deg around Z: (wx, wy, wz) = (-cx, -cy, cz) * vox_size
            centers_rig = np.stack([-cx_hero * vs32, -cy_hero * vs32, cz_hero * vs32], axis=1)
            c_arr = np.array(corners, dtype=np.float32)
            c_rig = np.stack([-c_arr[:, 0], -c_arr[:, 1], c_arr[:, 2]], axis=1) * vs32

            quad_v = (centers_rig[:, None, :] + c_rig[None, :, :]).reshape(-1, 3)
            verts_list.append(quad_v)

            col_rgb = rgb[ii, jj, kk]
            rgba = np.concatenate([col_rgb, np.ones((m, 1), dtype=np.float32)], axis=1)
            quad_c = np.repeat(rgba[:, None, :], 4, axis=1).reshape(-1, 4)
            cols_list.append(quad_c)

            if rigid_bone is None:
                ii_list.append(ii.astype(np.int32))
                jj_list.append(jj.astype(np.int32))
                kk_list.append(kk.astype(np.int32))

            n_quads += m

        if n_quads == 0:
            continue

        all_verts = np.ascontiguousarray(np.concatenate(verts_list, axis=0), dtype=np.float32)
        all_cols = np.ascontiguousarray(np.concatenate(cols_list, axis=0), dtype=np.float32)
        total_quads += n_quads

        obj_name = f"HeroV6_{group_name}_{spec['name'].split('_', 1)[-1]}"
        mesh = bpy.data.meshes.new(obj_name + "_Mesh")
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

        mat = _make_voxel_material(spec)
        mesh.materials.append(mat)

        obj = bpy.data.objects.new(obj_name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj
        obj["hero_v6_group"] = group_name

        # Assign per-voxel bone weights
        if rigid_bone is not None:
            vg = obj.vertex_groups.new(name=rigid_bone)
            vg.add(list(range(len(all_verts))), 1.0, "REPLACE")
        else:
            all_ii = np.concatenate(ii_list, axis=0)
            all_jj = np.concatenate(jj_list, axis=0)
            all_kk = np.concatenate(kk_list, axis=0)
            x_hero = all_ii.astype(np.float32) + np.float32(gx0)
            z_hero = all_kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)
            p_arr = parts_grid[all_ii, all_jj, all_kk]
            q_weights = _compute_body_weights(all_ii, all_jj, all_kk, x_hero, z_hero, p_arr, rig_sdfs)
            _assign_quad_weights_fast(obj, q_weights)

        mod = obj.modifiers.new("HeroV6_Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True
        mod.use_bone_envelopes = False
        mod.use_deform_preserve_volume = True  # Dual Quaternion prevents limb volume collapse

        objs.append(obj)

    return objs, total_quads


def build_skinned_hero_meshes(
    canvas: VoxelCanvas,
    rig_sdfs: dict | None,
    arm_obj,
    *,
    target_world_height: float = TARGET_WORLD_HEIGHT,
    canonical_height: int = CANONICAL_HEIGHT,
) -> tuple[list, list, dict]:
    """Build separate skinned Body Group and Head Group meshes bound to `arm_obj`."""
    t0 = time.perf_counter()
    height_v, k_min, _k_max = canvas.height_voxels()
    ref_h = canonical_height if (canonical_height and canonical_height > 0) else max(height_v, 1)
    vox_size = float(target_world_height) / float(ref_h)

    head_mask = np.isin(canvas.part, np.array(HEAD_PART_IDS, dtype=np.uint8))
    body_occ = canvas.occ & (~head_mask)
    head_occ = canvas.occ & head_mask

    body_objs, body_quads = _build_skinned_group(
        canvas,
        body_occ,
        "Body",
        arm_obj,
        k_min,
        vox_size,
        rigid_bone=None,
        rig_sdfs=rig_sdfs,
    )
    head_objs, head_quads = _build_skinned_group(
        canvas,
        head_occ,
        "Head",
        arm_obj,
        k_min,
        vox_size,
        rigid_bone="neck",
        rig_sdfs=None,
    )

    dt = time.perf_counter() - t0
    stats = {
        "vox_size": vox_size,
        "body_quads": body_quads,
        "head_quads": head_quads,
        "total_quads": body_quads + head_quads,
        "build_sec": dt,
    }
    print(
        f"[HeroV6-Rig] Built skinned meshes in {dt:.2f}s | "
        f"body_quads={body_quads:,} | head_quads={head_quads:,}",
        flush=True,
    )
    return body_objs, head_objs, stats


# -----------------------------------------------------------------------------
# Exact IdleRealm Game Camera & Lighting Setup
# -----------------------------------------------------------------------------

def setup_ingame_scene(
    *,
    samples: int = 16,
    frame_size: int = 256,
    base_from_bottom: int = 60,
    scale: int = 2,
):
    """Configure Blender Cycles scene with IdleRealm's exact `render_layers.py` camera & lighting.

    Sets `ortho_scale` explicitly to `frame_size / (TILE_W * scale / sqrt(2))` so
    `scale=2` sprite pixel density matches `assets/rendered/layers/*.json`
    (`clothes.json`, `male_head1.json`, weapons) identically regardless of whether
    `data/art.json` is set to `art_scale: 1.0` or `2.0`.
    """
    import bpy

    C, _, _, _ = _import_blender_modules()
    scene = C.reset()
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.use_persistent_data = False

    cam = C.camera(frame_size, frame_size, base_from_bottom=base_from_bottom, ss=1)
    # Exact scale=2 orthographic width (2.828427u for F=256): equivalent to
    # `ortho_scale /= 2` when ART_SCALE=1.0 and 1x when ART_SCALE=2.0.
    px_per_unit = float(C.TILE_W) * float(scale) / math.sqrt(2.0)
    cam.data.ortho_scale = float(frame_size) / px_per_unit

    C.lights()
    if "Sun" in bpy.data.lights:
        bpy.data.lights["Sun"].angle = math.radians(34.0)

    return scene, cam


# -----------------------------------------------------------------------------
# Pure-NumPy 5x7 Pixel Font for Preview Contact Sheet Labels
# -----------------------------------------------------------------------------

_FONT_5X7 = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _draw_text(img: np.ndarray, x: int, y: int, text: str, color=(0.94, 0.94, 0.96), scale: int = 2) -> None:
    """Stamp crisp uppercase bitmap text onto an `(H, W, 4)` float32 RGBA image."""
    H, W = img.shape[:2]
    col = np.array(color, dtype=np.float32)
    cx = x
    for ch in text.upper():
        glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    y0 = y + ry * scale
                    x0 = cx + rx * scale
                    if 0 <= y0 and y0 + scale <= H and 0 <= x0 and x0 + scale <= W:
                        img[y0:y0 + scale, x0:x0 + scale, :3] = col
                        img[y0:y0 + scale, x0:x0 + scale, 3] = 1.0
        cx += 6 * scale


# -----------------------------------------------------------------------------
# Fast 13-Animation + 8-Frame SE Run Preview Sheet
# -----------------------------------------------------------------------------

def render_anim_preview(
    out_dir: str,
    cloth_kwargs: dict | None = None,
    *,
    samples: int = 12,
) -> str:
    """Render key action poses of all 13 `BODY_ANIMS` plus a full 8-frame SE `run` strip.

    Saves labeled visual contact sheet `hero_v6_anims_preview.png` inside `out_dir`.
    """
    import bpy

    t0 = time.perf_counter()
    os.makedirs(out_dir, exist_ok=True)
    C, _, R, _ = _import_blender_modules()

    canvas, rig_sdfs = build_hero_v6_with_rig(cloth_kwargs=cloth_kwargs)
    scene, cam = setup_ingame_scene(samples=samples, frame_size=256, base_from_bottom=60, scale=2)

    rig = R.Rig(make_hero_v6_build())
    arm_obj, rest_info = create_hero_v6_armature(rig)
    _body_objs, _head_objs, _stats = build_skinned_hero_meshes(canvas, rig_sdfs, arm_obj)

    yaws = R.row_yaws(cam)
    se_row = 5
    se_yaw = yaws[se_row]

    # Row 1 (7): core & melee actions; Row 2 (7): remaining actions + kneeling/fallen die
    action_specs = [
        ("stance", 0,  "STANCE F0"),
        ("run",    4,  "RUN F4"),
        ("slash",  4,  "SLASH F4"),
        ("stab",   4,  "STAB F4"),
        ("heavy",  4,  "HEAVY F4"),
        ("chop",   4,  "CHOP F4"),
        ("mine",   4,  "MINE F4"),
        ("bash",   4,  "BASH F4"),
        ("shoot",  4,  "SHOOT F4"),
        ("fish",   6,  "FISH F6"),
        ("block",  4,  "BLOCK F4"),
        ("throw",  4,  "THROW F4"),
        ("die",    8,  "DIE F8"),
        ("die",    15, "DIE F15"),
    ]
    run_strip_specs = [(f"run", i, f"RUN SE F{i}") for i in range(0, 16, 2)]

    # Deduplicate (anim, frame_idx) renders
    unique_keys = []
    seen = set()
    for anim, idx, _lbl in action_specs + run_strip_specs:
        k = (anim, idx)
        if k not in seen:
            seen.add(k)
            unique_keys.append(k)

    # Keyframe all unique preview frames so Cycles renders smoothly in one pass
    for f_num, (anim, idx) in enumerate(unique_keys, start=1):
        pose_rig_frame(rig, anim, idx, se_yaw)
        sync_armature_from_rig(arm_obj, rig, rest_info, frame=f_num)

    tmp_dir = os.path.join(out_dir, "_preview_frames")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    os.makedirs(tmp_dir, exist_ok=True)

    scene.frame_start = 1
    scene.frame_end = len(unique_keys)
    scene.render.filepath = os.path.join(tmp_dir, "p_")
    bpy.ops.render.render(animation=True)

    rendered = {}
    for f_num, k in enumerate(unique_keys, start=1):
        rendered[k] = C.load_rgba(os.path.join(tmp_dir, f"p_{f_num:04d}.png"))

    shutil.rmtree(tmp_dir, ignore_errors=True)

    # Stitch into a crisp 3-row labeled contact sheet:
    # Crop 204x204 centered around the character (y=24..228, x=26..230; anchor at (102, 172))
    cy0, cy1 = 24, 228
    cx0, cx1 = 26, 230
    tile_h = cy1 - cy0
    tile_w = cx1 - cx0
    anchor_x = 128 - cx0
    anchor_y = 196 - cy0

    label_h = 26
    pad = 10
    header_h = 34
    cols_max = 8  # Row 3 has 8 run frames; Rows 1-2 have 7 tiles each (centered)

    board_w = cols_max * tile_w + (cols_max + 1) * pad
    row_h = tile_h + label_h
    board_h = header_h + 3 * row_h + 4 * pad

    board = np.zeros((board_h, board_w, 4), dtype=np.float32)
    bg_outer = np.array([0.095, 0.100, 0.115], dtype=np.float32)
    bg_tile = np.array([0.165, 0.172, 0.195], dtype=np.float32)
    bg_label = np.array([0.125, 0.130, 0.150], dtype=np.float32)
    tick_col = np.array([0.40, 0.62, 0.45], dtype=np.float32)
    board[..., :3] = bg_outer
    board[..., 3] = 1.0

    _draw_text(
        board,
        pad,
        10,
        "HERO V6 300-VOXEL RIG PREVIEW - ALL 13 BODY ANIMS + 8-FRAME SE RUN",
        color=(0.95, 0.90, 0.72),
        scale=2,
    )

    rows_data = [
        action_specs[:7],
        action_specs[7:],
        run_strip_specs,
    ]

    for r_idx, row_items in enumerate(rows_data):
        n_cols = len(row_items)
        row_total_w = n_cols * tile_w + (n_cols - 1) * pad
        x_start = (board_w - row_total_w) // 2
        y_top = header_h + pad + r_idx * (row_h + pad)

        for c_idx, (anim, idx, lbl) in enumerate(row_items):
            x0 = x_start + c_idx * (tile_w + pad)
            # Label strip
            board[y_top:y_top + label_h, x0:x0 + tile_w, :3] = bg_label
            _draw_text(board, x0 + 8, y_top + 6, lbl, color=(0.93, 0.94, 0.97), scale=2)

            # Tile backdrop + subtle ground-anchor crosshair tick
            ty0 = y_top + label_h
            board[ty0:ty0 + tile_h, x0:x0 + tile_w, :3] = bg_tile
            board[ty0 + anchor_y, x0 + anchor_x - 10:x0 + anchor_x + 11, :3] = tick_col
            board[ty0 + anchor_y - 4:ty0 + anchor_y + 5, x0 + anchor_x, :3] = tick_col

            # Composite cropped RGBA sprite cleanly onto tile
            crop = rendered[(anim, idx)][cy0:cy1, cx0:cx1]
            a = crop[..., 3:4]
            dst = board[ty0:ty0 + tile_h, x0:x0 + tile_w, :3]
            board[ty0:ty0 + tile_h, x0:x0 + tile_w, :3] = crop[..., :3] * a + dst * (1.0 - a)

    out_path = os.path.join(out_dir, "hero_v6_anims_preview.png")
    C.save_rgba(board, out_path)
    dt = time.perf_counter() - t0
    print(
        f"[HeroV6-Rig] Rendered {len(unique_keys)} preview frames -> {out_path} in {dt:.1f}s",
        flush=True,
    )
    return out_path


# -----------------------------------------------------------------------------
# Full IdleRealm Layered Sprite Atlas Exporter (render_layers.py Compatible)
# -----------------------------------------------------------------------------

def _configure_layer_visibility(layer_name: str, body_objs: list, head_objs: list) -> None:
    """Set Cycles render visibility & holdout flags for the requested layer."""
    if layer_name == "clothes":
        for o in body_objs:
            o.hide_render = False
            o.is_holdout = False
        for o in head_objs:
            o.hide_render = True
            o.is_holdout = False
    elif layer_name in ("male_head1", "male_head3"):
        for o in body_objs:
            o.hide_render = False
            o.is_holdout = True
        for o in head_objs:
            o.hide_render = False
            o.is_holdout = False
    elif layer_name == "hero_full":
        for o in body_objs + head_objs:
            o.hide_render = False
            o.is_holdout = False
    else:
        raise ValueError(
            f"Unsupported Hero V6 layer {layer_name!r}; "
            "expected one of ('clothes', 'male_head1', 'male_head3', 'hero_full')."
        )


def export_hero_v6_layers(
    out_dir: str,
    work_dir: str,
    layers=("clothes", "male_head1"),
    dirs: list[int] | None = None,
    anims: list[str] | None = None,
    samples: int = 16,
    hat_on_head1: bool = False,
    cloth_kwargs: dict | None = None,
) -> list[str]:
    """Export Hero V6 animated layers in IdleRealm's exact `render_layers.py` atlas format.

    Produces `<out_dir>/<layer>.png` (and `<layer>_1.png` if needed) plus
    `<out_dir>/<layer>.json` via `render_layers.pack()` with exact `scale=2`,
    `F=256`, `base_from_bottom=60`, `anchor=(128, 196)`, `Sun.angle=34 deg`,
    and Cycles `is_holdout=True` body masking on head layers.
    """
    import bpy

    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)

    _, H, R, RL = _import_blender_modules()
    dir_list = list(range(8)) if dirs is None else [int(d) for d in dirs]
    anim_list = list(BODY_ANIMS) if anims is None else [a for a in anims if a in H.ANIMS]

    F = 256
    base_from_bottom = 60
    anchor = (F // 2, F - base_from_bottom)  # (128, 196)

    # Group requested layers by whether the voxel canvas needs the Adventurer Hat sculpted
    # so we never rebuild the 300-voxel canvas/armature unnecessarily.
    layer_hat_flags = {}
    for lname in layers:
        if lname == "male_head3":
            layer_hat_flags[lname] = True
        elif lname == "male_head1":
            layer_hat_flags[lname] = bool(hat_on_head1)
        elif lname == "hero_full":
            layer_hat_flags[lname] = bool((cloth_kwargs or {}).get("hat_color"))
        elif lname == "clothes":
            layer_hat_flags[lname] = False
        else:
            raise ValueError(f"Unknown layer: {lname!r}")

    # Partition layers into at most 2 scene builds: hat=False and hat=True
    batches = []
    for want_hat in (False, True):
        group_layers = [ln for ln in layers if layer_hat_flags[ln] == want_hat]
        if group_layers:
            batches.append((want_hat, group_layers))

    exported_jsons = []

    for want_hat, group_layers in batches:
        kw = dict(DEFAULT_CLOTH_KWARGS)
        if cloth_kwargs:
            kw.update(cloth_kwargs)
        if want_hat:
            if not kw.get("hat_color"):
                kw["hat_color"] = "bark"
            if not kw.get("hat_trim"):
                kw["hat_trim"] = "#A67B3E"
        else:
            kw["hat_color"] = None

        canvas, rig_sdfs = build_hero_v6_with_rig(cloth_kwargs=kw)
        scene, cam = setup_ingame_scene(
            samples=samples,
            frame_size=F,
            base_from_bottom=base_from_bottom,
            scale=2,
        )

        rig = R.Rig(make_hero_v6_build())
        arm_obj, rest_info = create_hero_v6_armature(rig)
        body_objs, head_objs, _stats = build_skinned_hero_meshes(canvas, rig_sdfs, arm_obj)

        yaws = R.row_yaws(cam)
        order = []
        f_num = 1
        t_key = time.perf_counter()
        for row in dir_list:
            yaw = yaws[row]
            for anim in anim_list:
                n_frames, _fn = H.ANIMS[anim]
                for i in range(n_frames):
                    pose_rig_frame(rig, anim, i, yaw)
                    sync_armature_from_rig(arm_obj, rig, rest_info, frame=f_num)
                    order.append((row, anim, i, f_num))
                    f_num += 1

        scene.frame_start = 1
        scene.frame_end = f_num - 1
        print(
            f"[HeroV6-Export] Keyed {len(order)} frames ({len(dir_list)} dirs x "
            f"{len(anim_list)} anims) in {time.perf_counter() - t_key:.2f}s for {group_layers}",
            flush=True,
        )

        for lname in group_layers:
            t_lay = time.perf_counter()
            _configure_layer_visibility(lname, body_objs, head_objs)

            d = os.path.join(work_dir, lname)
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d, exist_ok=True)
            scene.render.filepath = os.path.join(d, "f_")
            bpy.ops.render.render(animation=True)

            RL.pack(lname, order, d, out_dir, anchor, mask=False)
            json_path = os.path.join(out_dir, f"{lname}.json")
            exported_jsons.append(json_path)
            print(
                f"[HeroV6-Export] Finished layer '{lname}' -> {json_path} "
                f"in {time.perf_counter() - t_lay:.1f}s",
                flush=True,
            )

    return exported_jsons


# -----------------------------------------------------------------------------
# CLI Entrypoint
# -----------------------------------------------------------------------------

def _parse_cli(argv: list[str]) -> dict:
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    cfg = {
        "mode": "preview",
        "out_dir": "A:/IdleRealm/build/mockups/hero_v6_anims_preview",
        "work_dir": "A:/IdleRealm/build/hero_v6_work",
        "layers": ["clothes", "male_head1"],
        "dirs": None,
        "anims": None,
        "samples": None,
        "hat_on_head1": False,
        "cloth_kwargs": dict(DEFAULT_CLOTH_KWARGS),
    }

    for a in args:
        if a == "--preview":
            cfg["mode"] = "preview"
        elif a == "--export":
            cfg["mode"] = "export"
        elif a.startswith("--out="):
            cfg["out_dir"] = a.split("=", 1)[1]
        elif a.startswith("--work="):
            cfg["work_dir"] = a.split("=", 1)[1]
        elif a.startswith("--layers="):
            cfg["layers"] = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
        elif a.startswith("--dirs="):
            cfg["dirs"] = [int(x.strip()) for x in a.split("=", 1)[1].split(",") if x.strip()]
        elif a.startswith("--anims="):
            cfg["anims"] = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
        elif a.startswith("--samples="):
            cfg["samples"] = int(a.split("=", 1)[1])
        elif a == "--hat-on-head1":
            cfg["hat_on_head1"] = True
        elif a == "--hat":
            cfg["cloth_kwargs"]["hat_color"] = "bark"
        elif a.startswith("--shirt="):
            val = a.split("=", 1)[1]
            cfg["cloth_kwargs"]["shirt_color"] = None if val.lower() == "none" else val
        elif a.startswith("--pants="):
            val = a.split("=", 1)[1]
            cfg["cloth_kwargs"]["pants_color"] = None if val.lower() == "none" else val
        elif a.startswith("--gloves="):
            val = a.split("=", 1)[1]
            cfg["cloth_kwargs"]["gloves_color"] = None if val.lower() == "none" else val
        elif a.startswith("--sash="):
            val = a.split("=", 1)[1]
            cfg["cloth_kwargs"]["sash_color"] = None if val.lower() == "none" else val
        elif a.startswith("--hat-color="):
            val = a.split("=", 1)[1]
            cfg["cloth_kwargs"]["hat_color"] = None if val.lower() == "none" else val

    if cfg["samples"] is None:
        cfg["samples"] = 12 if cfg["mode"] == "preview" else 16

    return cfg


def main():
    cfg = _parse_cli(sys.argv)
    if cfg["mode"] == "preview":
        render_anim_preview(
            out_dir=cfg["out_dir"],
            cloth_kwargs=cfg["cloth_kwargs"],
            samples=cfg["samples"],
        )
    else:
        export_hero_v6_layers(
            out_dir=cfg["out_dir"],
            work_dir=cfg["work_dir"],
            layers=tuple(cfg["layers"]),
            dirs=cfg["dirs"],
            anims=cfg["anims"],
            samples=cfg["samples"],
            hat_on_head1=cfg["hat_on_head1"],
            cloth_kwargs=cfg["cloth_kwargs"],
        )


if __name__ == "__main__":
    main()
