"""Swamp Enemies — Bright-Green Swamp Lich (Ranged Necromantic Caster) Builder & Rig.

Identical in geometry, proportions, hover height (0.18u), 15-bone armature, and
4-frame swing cast FX structure to Meadow Undead `shade`, cleanly recolored to
bright necromantic green via `swamp_common.py` palettes.

Target World Scale: ~1.70u total height, hovering 0.18u (15v @ VOX_SIZE=0.012u) above Z = 0.
Canonical Coordinate Contract: -Y front, +Y back, +X anatomical left, +Z up.
"""

from __future__ import annotations

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import VoxelCanvas
from meadow_undead.humanoids.build_shade import build_shade
from meadow_undead.humanoids.humanoid_rig import (
    apply_humanoid_pose,
    build_skinned_humanoid,
    get_humanoid_pose,
)
from meadow_undead.humanoids.shade_fx import (
    attach_shade_swing_fx,
    build_shade_swing_fx_canvas,
    set_shade_fx_frame,
)
from swamp_enemies.swamp_common import (
    VOX_SIZE,
    LICH_ROBE_PAL,
    LICH_ROBE_TRIM_PAL,
    LICH_VOID_HEX,
    LICH_SKULL_PAL,
    LICH_CLAW_PAL,
    LICH_EYE_GLOW_HEX,
    LICH_EYE_CORE_HEX,
    LICH_FLAME_OUTER_PAL,
    LICH_FLAME_MID_PAL,
    LICH_FLAME_CORE_PAL,
    LICH_SPARK_PAL,
    LICH_FX_RIBBON_OUTER,
    LICH_FX_RIBBON_MID,
    LICH_FX_RIBBON_CORE,
    LICH_FX_RIBBON_DIM,
    LICH_FX_CRESCENT_WAKE,
    LICH_FX_CRESCENT_MID,
    LICH_FX_CRESCENT_LEAD,
    LICH_FX_CRESCENT_FRAC,
    LICH_FX_SPARKS,
)

LICH_HOVER_Z = 0.18

LICH_ANIMS = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
]

LICH_PALETTE = {
    "robe_pal": LICH_ROBE_PAL,
    "robe_trim_pal": LICH_ROBE_TRIM_PAL,
    "void_hex": LICH_VOID_HEX,
    "skull_pal": LICH_SKULL_PAL,
    "claw_pal": LICH_CLAW_PAL,
    "eye_glow_hex": LICH_EYE_GLOW_HEX,
    "eye_core_hex": LICH_EYE_CORE_HEX,
    "flame_outer_pal": LICH_FLAME_OUTER_PAL,
    "flame_mid_pal": LICH_FLAME_MID_PAL,
    "flame_core_pal": LICH_FLAME_CORE_PAL,
    "spark_pal": LICH_SPARK_PAL,
    "crevice_tint": (0.95, 0.78, 0.94),
}

LICH_FX_PALETTE = {
    "ribbon_outer": LICH_FX_RIBBON_OUTER,
    "ribbon_mid": LICH_FX_RIBBON_MID,
    "ribbon_core": LICH_FX_RIBBON_CORE,
    "ribbon_dim": LICH_FX_RIBBON_DIM,
    "crescent_wake": LICH_FX_CRESCENT_WAKE,
    "crescent_mid": LICH_FX_CRESCENT_MID,
    "crescent_lead": LICH_FX_CRESCENT_LEAD,
    "crescent_frac": LICH_FX_CRESCENT_FRAC,
    "sparks": LICH_FX_SPARKS,
}

# Maps armature object name -> (mesh_objs, rig_info) so pose_lich(arm, ...) stays ergonomic
_LICH_RIG_CACHE: dict[str, tuple[list, dict]] = {}


def build_lich() -> VoxelCanvas:
    """Build Bright-Green Swamp Lich (~1.70u total height, hovering 0.18u above ground Z=0)."""
    return build_shade(palette=LICH_PALETTE)


def build_lich_swing_fx_canvas(frame: int) -> VoxelCanvas:
    """Build one bright-green 3D voxel cast FX canvas for Lich swing frame `0..3`."""
    return build_shade_swing_fx_canvas(frame, fx_palette=LICH_FX_PALETTE)


def rig_lich(root, mesh_objs, canvas: VoxelCanvas, vox_size: float = VOX_SIZE):
    """Build skinned Blender Armature + meshes + bright-green cast FX for Swamp Lich.

    Reuses `humanoid_rig.build_skinned_humanoid("lich", ...)` with `LICH_FX_PALETTE`
    so skull, hood, mantle, claws, flames, sparks, and ethereal tendrils share the exact
    part-aware smooth skinning and 4-frame green cast FX of Shade.

    If pre-built unskinned `mesh_objs` are passed in, they are unlinked and replaced
    in-place with the skinned meshes so no duplicate geometry remains in the scene.
    If `root` is provided, the armature is parented to `root`.

    Returns `(arm_obj, skinned_mesh_objs, info)` where `info["fx_map"]` holds the
    4-frame bright-green swing cast FX objects.
    """
    import bpy

    if mesh_objs:
        for old_obj in list(mesh_objs):
            if old_obj is not None and old_obj.name in bpy.data.objects:
                bpy.data.objects.remove(old_obj, do_unlink=True)

    arm_obj, skinned_objs, info = build_skinned_humanoid("lich", canvas, fx_palette=LICH_FX_PALETTE)
    info["hover_z"] = float(LICH_HOVER_Z)
    info["vox_size"] = float(vox_size)

    if root is not None:
        arm_obj.parent = root

    if isinstance(mesh_objs, list):
        mesh_objs[:] = skinned_objs
        out_meshes = mesh_objs
    else:
        out_meshes = skinned_objs

    _LICH_RIG_CACHE[arm_obj.name] = (out_meshes, info)
    return arm_obj, out_meshes, info


def pose_lich(arm, anim: str, frame_idx: int, n_frames: int | None = None, fx_objs=None, yaw: float = 0.0):
    """Pose the Swamp Lich armature and toggle bright-green cast FX for `(anim, frame_idx)`.

    `arm` may be either the Blender Armature object returned by `rig_lich` (whose mesh list
    and rig metadata are cached automatically) or a `(arm_obj, mesh_objs, info)` tuple.
    `fx_objs` overrides `info["fx_map"]` when explicitly supplied.
    """
    if isinstance(arm, tuple) and len(arm) == 3:
        arm_obj, mesh_objs, info = arm
    else:
        arm_obj = arm
        cached = _LICH_RIG_CACHE.get(arm_obj.name)
        if cached is None:
            raise KeyError(
                f"Swamp Lich rig info not found for armature '{arm_obj.name}'. "
                "Call rig_lich(...) first or pass (arm_obj, mesh_objs, info)."
            )
        mesh_objs, info = cached

    fx_map = fx_objs if fx_objs is not None else info.get("fx_map")
    pose, ground_mode = get_humanoid_pose("lich", anim, frame_idx)
    set_shade_fx_frame(fx_map, anim, frame_idx)
    apply_humanoid_pose(arm_obj, mesh_objs, info, pose, yaw=yaw, ground_mode=ground_mode)
    return pose, ground_mode


__all__ = [
    "LICH_HOVER_Z",
    "LICH_ANIMS",
    "LICH_PALETTE",
    "LICH_FX_PALETTE",
    "build_lich",
    "build_lich_swing_fx_canvas",
    "rig_lich",
    "pose_lich",
    "attach_shade_swing_fx",
    "set_shade_fx_frame",
]
