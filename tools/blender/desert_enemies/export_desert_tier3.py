"""Tier 3 Production Sprite Atlas Exporter — Desert Enemies (A 2.0).

Exports all 7 approved Desert Enemies directly into `<repo>/assets/rendered/layers/`:
  1. giant_scorpion.{json,png}      (Giant Scorpion — 192 frames)
  2. dune_walker_nomad.{json,png}   (Dune Walker Sand Nomad — 192 frames)
  3. dune_walker_stalker.{json,png} (Dune Walker Shadow Stalker — 192 frames)
  4. dune_walker_raider.{json,png}  (Dune Walker Crimson Sun-Raider — 192 frames)
  5. ophidian_warrior.{json,png}    (Ophidian Warrior w/ Double Glaive — 192 frames)
  6. ophidian_slinger.{json,png}    (Ophidian Slinger w/ Loaded Sling — 192 frames)
  7. ophidian_shaman.{json,png}     (Ophidian Shaman w/ Venom Serpent Staff — 192 frames)

Exact Production Settings (matching export_humanoids_tier3.py):
  - KIT_ART_SCALE=2, Cycles 20 samples (configurable via --samples) + OIDN denoise
  - F=256, base_from_bottom=60, anchor=(128, 196), use_persistent_data=True
  - common.lights() + common.shadow_catcher()
  - Exact 8-dir row order: ["w", "nw", "n", "ne", "e", "se", "s", "sw"] via R.row_yaws(cam) + pi
  - Animations: stance(4), run(8), swing(4), block(2), die(6) x 8 dirs = 192 frames each
  - Exact JSON schema: {"scale": 2, "pages": [...], "anims": {...}}
  - Tightly trimmed RGBA frames with 2px padding on 4096-wide atlas page(s)

Usage (Blender 5.x headless):
    A:/Tools/blender/blender.exe -b --python tools/blender/desert_enemies/export_desert_tier3.py -- \\
        --only=giant_scorpion,ophidian_warrior --samples=20 --out-dir=assets/rendered/layers
"""

from __future__ import annotations

import json
import math
import os
import shutil
import sys
import time
import numpy as np

os.environ.setdefault("KIT_ART_SCALE", "2")
os.environ["RL_NO_MAIN"] = "1"

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
_REPO_ROOT = os.path.dirname(os.path.dirname(_BLENDER_DIR))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from desert_enemies.desert_common import VOX_SIZE as DESERT_VOX_SIZE
from desert_enemies.build_scorpion import (
    PART_BODY as SCORP_BODY,
    PART_LEFT_PINCER as SCORP_L_PINCER,
    PART_RIGHT_PINCER as SCORP_R_PINCER,
    PART_TAIL as SCORP_TAIL,
    PART_LEFT_LEGS as SCORP_L_LEGS,
    PART_RIGHT_LEGS as SCORP_R_LEGS,
    build_giant_scorpion,
)
from desert_enemies.build_dune_walker import (
    HERO_V6_VOX_SIZE,
    PART_WEAPON as DW_WEAPON,
    build_dune_walker_nomad,
    build_dune_walker_stalker,
    build_dune_walker_raider,
)
from desert_enemies.build_ophidians import (
    PART_TAIL as OPHID_TAIL,
    PART_TORSO as OPHID_TORSO,
    PART_HEAD as OPHID_HEAD,
    PART_RIGHT_ARM as OPHID_R_ARM,
    PART_LEFT_ARM as OPHID_L_ARM,
    build_ophidian_warrior,
    build_ophidian_slinger,
    build_ophidian_shaman,
)
from hero_v6.sdf_core import MAT_SKIN
from hero_v6.head_hair import PART_BROW, PART_EYE, PART_HAIR, PART_HEAD
from hero_v6.clothing.dye_system import PART_GLOVES, PART_HAT
from hero_v6.clothing.desert_outfits import PART_BOOTS
from hero_v6.render_engine import _FACE_DEFS, _MAT_SPECS, _make_voxel_material

DEFAULT_OUT_DIR = os.path.join(_REPO_ROOT, "assets", "rendered", "layers")
WORK_DIR = os.path.join(_REPO_ROOT, "build", "desert_tier3_work")
DEFAULT_SAMPLES = 20
FRAME = 256
BASE_FROM_BOTTOM = 60
ANCHOR = (FRAME // 2, FRAME - BASE_FROM_BOTTOM)  # (128, 196)

ANIM_SPECS = [
    ("stance", 4),
    ("run", 8),
    ("swing", 4),
    ("block", 2),
    ("die", 6),
]

# (layer_name, family, variant, builder_fn, vox_size, alpha_cutoff)
EXPORT_SPECS = [
    ("giant_scorpion",      "scorpion",    "scorpion", build_giant_scorpion,      DESERT_VOX_SIZE,  0.03),
    ("dune_walker_nomad",   "dune_walker", "nomad",    build_dune_walker_nomad,   HERO_V6_VOX_SIZE, 0.04),
    ("dune_walker_stalker", "dune_walker", "stalker",  build_dune_walker_stalker, HERO_V6_VOX_SIZE, 0.04),
    ("dune_walker_raider",  "dune_walker", "raider",   build_dune_walker_raider,  HERO_V6_VOX_SIZE, 0.04),
    ("ophidian_warrior",    "ophidian",    "warrior",  build_ophidian_warrior,    DESERT_VOX_SIZE,  0.04),
    ("ophidian_slinger",    "ophidian",    "slinger",  build_ophidian_slinger,    DESERT_VOX_SIZE,  0.04),
    ("ophidian_shaman",     "ophidian",    "shaman",   build_ophidian_shaman,     DESERT_VOX_SIZE,  0.04),
]


# -----------------------------------------------------------------------------
# Math & Smooth Weighting Helpers
# -----------------------------------------------------------------------------

def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - np.float32(edge0)) / np.float32(edge1 - edge0), np.float32(0.0), np.float32(1.0))
    return t * t * (np.float32(3.0) - np.float32(2.0) * t)


def _normalize_weights(weights: dict[str, np.ndarray], fallback_bone: str) -> dict[str, np.ndarray]:
    total = None
    for arr in weights.values():
        total = arr.copy() if total is None else (total + arr)
    assert total is not None
    zero_m = total <= np.float32(1e-5)
    if np.any(zero_m):
        weights[fallback_bone][zero_m] = np.float32(1.0)
        total[zero_m] = np.float32(1.0)
    inv = np.float32(1.0) / total
    for k in weights:
        weights[k] *= inv
    return weights


def _assign_quad_weights_fast(obj, quad_weights: dict[str, np.ndarray], quant_steps: int = 50) -> None:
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
# Rig Specifications per Enemy Family
# -----------------------------------------------------------------------------

SCORPION_HIERARCHY = (
    ("root",      None,        (0.0,  0.0,  0.08)),
    ("body",      "root",      (0.0, -0.10, 0.00)),
    ("l_pincer",  "body",      (0.08, -0.08, 0.00)),
    ("r_pincer",  "body",      (-0.08, -0.08, 0.00)),
    ("tail_base", "body",      (0.0,  0.08, 0.08)),
    ("tail_tip",  "tail_base", (0.0, -0.08, 0.08)),
    ("l_legs_f",  "body",      (0.08, -0.04, -0.04)),
    ("l_legs_r",  "body",      (0.08,  0.04, -0.04)),
    ("r_legs_f",  "body",      (-0.08, -0.04, -0.04)),
    ("r_legs_r",  "body",      (-0.08,  0.04, -0.04)),
)

SCORPION_JOINTS_V = {
    "root":      (  0.0,   0.0,  0.0),
    "body":      (  0.0,   0.0, 24.0),
    "l_pincer":  ( 16.5, -26.0, 23.0),
    "r_pincer":  (-16.5, -26.0, 23.0),
    "tail_base": (  0.0,  37.0, 28.5),
    "tail_tip":  (  0.0,  67.5, 71.5),
    "l_legs_f":  ( 19.0, -14.0, 21.0),
    "l_legs_r":  ( 19.0,  12.5, 21.5),
    "r_legs_f":  (-19.0, -14.0, 21.0),
    "r_legs_r":  (-19.0,  12.5, 21.5),
}

DUNE_WALKER_HIERARCHY = (
    ("root",    None,      (0.0, 0.0,  0.08)),
    ("pelvis",  "root",    (0.0, 0.0,  0.10)),
    ("chest",   "pelvis",  (0.0, 0.0,  0.12)),
    ("head",    "chest",   (0.0, 0.0,  0.12)),
    ("l_upper", "chest",   (0.0, 0.0, -0.10)),
    ("l_lower", "l_upper", (0.0, 0.0, -0.10)),
    ("r_upper", "chest",   (0.0, 0.0, -0.10)),
    ("r_lower", "r_upper", (0.0, 0.0, -0.10)),
    ("l_thigh", "pelvis",  (0.0, 0.0, -0.12)),
    ("l_shin",  "l_thigh", (0.0, 0.0, -0.12)),
    ("r_thigh", "pelvis",  (0.0, 0.0, -0.12)),
    ("r_shin",  "r_thigh", (0.0, 0.0, -0.12)),
)

DUNE_WALKER_JOINTS_V = {
    "root":    (  0.0, 0.0,   0.0),
    "pelvis":  (  0.0, 0.0, 142.0),
    "chest":   (  0.0, 0.0, 169.0),
    "head":    (  0.0, 0.0, 223.0),
    "l_upper": ( 35.5, 0.0, 214.0),
    "l_lower": ( 39.5, 0.0, 158.0),
    "r_upper": (-35.5, 0.0, 214.0),
    "r_lower": (-39.5, 0.0, 158.0),
    "l_thigh": ( 13.6, 0.0, 138.0),
    "l_shin":  ( 13.6, 0.0,  82.0),
    "r_thigh": (-13.6, 0.0, 138.0),
    "r_shin":  (-13.6, 0.0,  82.0),
}

OPHIDIAN_HIERARCHY = (
    ("root",      None,        (0.0, 0.0,  0.08)),
    ("tail_coil", "root",      (0.0, 0.0,  0.10)),
    ("waist",     "tail_coil", (0.0, 0.0,  0.10)),
    ("torso",     "waist",     (0.0, 0.0,  0.12)),
    ("head",      "torso",     (0.0, 0.0,  0.12)),
    ("r_arm",     "torso",     (0.0, 0.0, -0.12)),
    ("l_arm",     "torso",     (0.0, 0.0, -0.12)),
)


def _ophidian_joints_v(variant: str) -> dict[str, tuple[float, float, float]]:
    lean_y = {"warrior": 0.0, "slinger": -4.0, "shaman": -1.0}[variant]
    sh_y = -0.8 + lean_y * ((105.0 - 68.0) / 48.0)
    hd_y = -3.8 + lean_y * ((121.0 - 68.0) / 48.0)
    return {
        "root":      (  0.0,  0.0,   0.0),
        "tail_coil": (  0.0,  0.0,  12.0),
        "waist":     (  0.0, -3.2,  70.0),
        "torso":     (  0.0, -1.0 + lean_y * 0.55, 96.0),
        "head":      (  0.0, hd_y, 121.0),
        "r_arm":     (-18.5, sh_y, 105.0),
        "l_arm":     ( 18.5, sh_y, 105.0),
    }


def _get_rig_spec(family: str, variant: str):
    if family == "scorpion":
        return SCORPION_HIERARCHY, SCORPION_JOINTS_V
    if family == "dune_walker":
        return DUNE_WALKER_HIERARCHY, DUNE_WALKER_JOINTS_V
    if family == "ophidian":
        return OPHIDIAN_HIERARCHY, _ophidian_joints_v(variant)
    raise ValueError(f"Unknown family: {family!r}")


# -----------------------------------------------------------------------------
# Per-Family Smooth & Region-Isolated Skinning Weights
# -----------------------------------------------------------------------------

def _compute_weights(
    family: str,
    variant: str,
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    hierarchy, joints_v = _get_rig_spec(family, variant)
    bone_names = [b[0] for b in hierarchy if b[0] != "root"]
    n = len(xv)
    w = {b: np.zeros(n, dtype=np.float32) for b in bone_names}

    if family == "scorpion":
        m_body = parts == np.uint8(SCORP_BODY)
        m_lp = parts == np.uint8(SCORP_L_PINCER)
        m_rp = parts == np.uint8(SCORP_R_PINCER)
        m_tail = parts == np.uint8(SCORP_TAIL)
        m_ll = parts == np.uint8(SCORP_L_LEGS)
        m_rl = parts == np.uint8(SCORP_R_LEGS)

        w["body"][m_body] = np.float32(1.0)
        w["l_pincer"][m_lp] = np.float32(1.0)
        w["r_pincer"][m_rp] = np.float32(1.0)

        # Tail smoothly splits into lower arch (tail_base) and upper venom-stinger arch (tail_tip)
        if np.any(m_tail):
            t_tip = _smoothstep(58.0, 78.0, zv[m_tail])
            w["tail_base"][m_tail] = np.float32(1.0) - t_tip
            w["tail_tip"][m_tail] = t_tip

        # Legs cleanly partitioned by Y < 0 (front 2 pairs) vs Y >= 0 (rear 2 pairs)
        w["l_legs_f"][m_ll & (yv < np.float32(0.0))] = np.float32(1.0)
        w["l_legs_r"][m_ll & (yv >= np.float32(0.0))] = np.float32(1.0)
        w["r_legs_f"][m_rl & (yv < np.float32(0.0))] = np.float32(1.0)
        w["r_legs_r"][m_rl & (yv >= np.float32(0.0))] = np.float32(1.0)
        return _normalize_weights(w, "body")

    if family == "dune_walker":
        # Rigid right-hand curved desert dagger -> 100% r_lower (zero distortion!)
        m_weap = parts == np.uint8(DW_WEAPON)
        w["r_lower"][m_weap] = np.float32(1.0)

        # Head, hair, eyes, brows -> 100% head
        m_head = np.isin(parts, np.array([PART_HEAD, PART_HAIR, PART_EYE, PART_BROW], dtype=np.uint8))
        w["head"][m_head] = np.float32(1.0)

        # Desert hood/turban/scarf: upper tracks head, lower cowl blends smoothly into chest
        m_hat = parts == np.uint8(PART_HAT)
        if np.any(m_hat):
            t_h = _smoothstep(208.0, 224.0, zv[m_hat])
            w["head"][m_hat] = t_h
            w["chest"][m_hat] = np.float32(1.0) - t_h

        # Gloves -> forearms, boots -> shins
        m_gloves = parts == np.uint8(PART_GLOVES)
        w["l_lower"][m_gloves & (xv >= np.float32(0.0))] = np.float32(1.0)
        w["r_lower"][m_gloves & (xv < np.float32(0.0))] = np.float32(1.0)

        m_boots = parts == np.uint8(PART_BOOTS)
        w["l_shin"][m_boots & (xv >= np.float32(0.0))] = np.float32(1.0)
        w["r_shin"][m_boots & (xv < np.float32(0.0))] = np.float32(1.0)

        rem = (~m_weap) & (~m_head) & (~m_hat) & (~m_gloves) & (~m_boots)

        # Arms: outside torso X > 25 or X < -25, Z >= 100
        m_arm_l = rem & (zv >= np.float32(100.0)) & (xv > np.float32(25.0))
        m_arm_r = rem & (zv >= np.float32(100.0)) & (xv < np.float32(-25.0))
        for mask, up_b, lo_b, sign in ((m_arm_l, "l_upper", "l_lower", 1.0), (m_arm_r, "r_upper", "r_lower", -1.0)):
            if not np.any(mask):
                continue
            ax = xv[mask] * np.float32(sign)
            az = zv[mask]
            t_sh = _smoothstep(25.0, 34.0, ax)
            t_el = np.float32(1.0) - _smoothstep(150.0, 166.0, az)
            w["chest"][mask] = np.float32(1.0) - t_sh
            w[up_b][mask] = t_sh * (np.float32(1.0) - t_el)
            w[lo_b][mask] = t_sh * t_el

        not_arms = rem & (~m_arm_l) & (~m_arm_r)

        # Legs: Z < 134
        m_leg_l = not_arms & (zv < np.float32(134.0)) & (xv >= np.float32(0.0))
        m_leg_r = not_arms & (zv < np.float32(134.0)) & (xv < np.float32(0.0))
        for mask, th_b, sh_b in ((m_leg_l, "l_thigh", "l_shin"), (m_leg_r, "r_thigh", "r_shin")):
            if not np.any(mask):
                continue
            lz = zv[mask]
            t_hip = np.float32(1.0) - _smoothstep(118.0, 134.0, lz)
            t_kn = np.float32(1.0) - _smoothstep(74.0, 90.0, lz)
            w["pelvis"][mask] = np.float32(1.0) - t_hip
            w[th_b][mask] = t_hip * (np.float32(1.0) - t_kn)
            w[sh_b][mask] = t_hip * t_kn

        # Core torso: Z >= 134
        m_core = not_arms & (zv >= np.float32(134.0))
        if np.any(m_core):
            cz = zv[m_core]
            t_ch = _smoothstep(146.0, 174.0, cz)
            t_hd = _smoothstep(215.0, 227.0, cz)
            w["pelvis"][m_core] = np.float32(1.0) - t_ch
            w["chest"][m_core] = t_ch * (np.float32(1.0) - t_hd)
            w["head"][m_core] = t_ch * t_hd

        return _normalize_weights(w, "chest")

    if family == "ophidian":
        m_head = parts == np.uint8(OPHID_HEAD)
        m_rarm = parts == np.uint8(OPHID_R_ARM)
        m_larm = parts == np.uint8(OPHID_L_ARM)
        m_body = (~m_head) & (~m_rarm) & (~m_larm)

        w["head"][m_head] = np.float32(1.0)

        # Arms + held glaive/sling/staff: rigid on r_arm/l_arm with tiny shoulder-socket blend so
        # deltoids stay watertight while weapons never warp or bend!
        sh_r = joints_v["r_arm"]
        sh_l = joints_v["l_arm"]
        for mask, bname, sh in ((m_rarm, "r_arm", sh_r), (m_larm, "l_arm", sh_l)):
            if not np.any(mask):
                continue
            dx = xv[mask] - np.float32(sh[0])
            dy = yv[mask] - np.float32(sh[1])
            dz = zv[mask] - np.float32(sh[2])
            dist = np.sqrt(dx * dx + dy * dy + dz * dz)
            # Only blend inner shoulder cap (dist < 4.5v) slightly into torso
            t_arm = _smoothstep(0.5, 4.8, dist)
            w[bname][mask] = np.float32(0.35) + np.float32(0.65) * t_arm
            w["torso"][mask] = np.float32(0.65) * (np.float32(1.0) - t_arm)

        # Serpentine tail_coil -> waist -> torso smooth vertical chain
        if np.any(m_body):
            bz = zv[m_body]
            t_w = _smoothstep(40.0, 64.0, bz)
            t_t = _smoothstep(76.0, 94.0, bz)
            w["tail_coil"][m_body] = np.float32(1.0) - t_w
            w["waist"][m_body] = t_w * (np.float32(1.0) - t_t)
            w["torso"][m_body] = t_w * t_t

        return _normalize_weights(w, "torso")

    raise ValueError(f"Unknown family: {family!r}")


# -----------------------------------------------------------------------------
# Procedural Animations (stance(4), run(8), swing(4), block(2), die(6))
# Coordinate contract (-Y front, +X anatomical left, +Z up):
#   +rx: upright torso/head pitches FORWARD (-Y); hanging limb swings BACK (+Y); knee bends
#   -rx: upright torso/head leans BACK (+Y); hanging limb swings FORWARD (-Y); elbow flexes
#   +rz: yaw toward anatomical LEFT (+X)
#   -rz: yaw toward anatomical RIGHT (-X)
# -----------------------------------------------------------------------------

def _get_scorpion_pose(anim: str, fi: int) -> tuple[dict, str]:
    if anim == "stance":
        ph = 2.0 * math.pi * (fi / 4.0)
        s = math.sin(ph)
        c = math.cos(ph)
        return ({
            "root_loc": (0.0, 0.0, 0.012 * s),
            "body": (1.8 * s, 1.2 * c, 0.0),
            "l_pincer": (-4.0 * s, 2.0 * c, -4.5 * s),
            "r_pincer": (-4.0 * s, -2.0 * c, 4.5 * s),
            "tail_base": (4.5 * s, 0.0, 4.0 * c),
            "tail_tip": (6.5 * s, 0.0, 5.0 * c),
        }, "snap_zero")

    if anim == "run":
        ph = 2.0 * math.pi * (fi / 8.0)
        s = math.sin(ph)
        c = math.cos(ph)
        bob = abs(math.sin(ph)) * 0.025
        # Alternating arachnid tripod gait: (l_f + r_r) vs (r_f + l_r)
        return ({
            "root_loc": (0.0, -0.02 * c, bob),
            "body": (3.0 + 2.5 * c, 3.2 * s, 2.5 * s),
            "l_pincer": (-6.0 + 3.0 * s, 2.0 * c, -5.0 - 4.0 * s),
            "r_pincer": (-6.0 - 3.0 * s, 2.0 * c, 5.0 - 4.0 * s),
            "tail_base": (6.0 + 3.5 * c, 0.0, -7.0 * s),
            "tail_tip": (8.0 + 5.0 * c, 0.0, -10.0 * s),
            "l_legs_f": (0.0, -9.0 * max(0.0, s), 13.0 * c),
            "r_legs_r": (0.0,  9.0 * max(0.0, s), -13.0 * c),
            "r_legs_f": (0.0,  9.0 * max(0.0, -s), -13.0 * c),
            "l_legs_r": (0.0, -9.0 * max(0.0, -s), 13.0 * c),
        }, "snap_zero")

    if anim == "swing":
        # Dramatic overhead venom-stinger strike + snapping pincers
        frames = [
            # f0: windup — rear back, coil tail back, spread pincers wide
            {
                "root_loc": (0.0, 0.05, 0.02),
                "body": (-10.0, 0.0, 0.0),
                "l_pincer": (-14.0, -6.0, 18.0),
                "r_pincer": (-14.0,  6.0, -18.0),
                "tail_base": (-18.0, 0.0, 0.0),
                "tail_tip": (-22.0, 0.0, 0.0),
            },
            # f1: impact — lunge forward, whip tail overhead & down, snap pincers shut!
            {
                "root_loc": (0.0, -0.10, 0.0),
                "body": (12.0, 0.0, 0.0),
                "l_pincer": (6.0, 4.0, -22.0),
                "r_pincer": (6.0, -4.0, 22.0),
                "tail_base": (32.0, 0.0, 0.0),
                "tail_tip": (46.0, 0.0, 0.0),
            },
            # f2: follow-through — hold strike & recoil
            {
                "root_loc": (0.0, -0.05, 0.0),
                "body": (6.0, 0.0, 0.0),
                "l_pincer": (2.0, 2.0, -14.0),
                "r_pincer": (2.0, -2.0, 14.0),
                "tail_base": (18.0, 0.0, 0.0),
                "tail_tip": (24.0, 0.0, 0.0),
            },
            # f3: recover
            {
                "root_loc": (0.0, -0.01, 0.0),
                "body": (1.5, 0.0, 0.0),
                "l_pincer": (-2.0, 0.0, -4.0),
                "r_pincer": (-2.0, 0.0, 4.0),
                "tail_base": (4.0, 0.0, 0.0),
                "tail_tip": (6.0, 0.0, 0.0),
            },
        ]
        return (frames[fi], "snap_zero")

    if anim == "block":
        # Raised defensive pincer shield + low crouched carapace
        t = 0.0 if fi == 0 else 1.0
        return ({
            "root_loc": (0.0, 0.03, -0.03),
            "body": (-6.0 - 2.0 * t, 0.0, 0.0),
            "l_pincer": (-26.0 - 4.0 * t, 8.0, -18.0 - 3.0 * t),
            "r_pincer": (-26.0 - 4.0 * t, -8.0, 18.0 + 3.0 * t),
            "tail_base": (10.0 + 2.0 * t, 0.0, 0.0),
            "tail_tip": (14.0 + 3.0 * t, 0.0, 0.0),
            "l_legs_f": (0.0, -6.0, 4.0),
            "r_legs_f": (0.0,  6.0, -4.0),
        }, "snap_zero")

    if anim == "die":
        # Collapse & curl onto sand
        u = fi / 5.0
        u2 = u * u
        return ({
            "root_loc": (0.0, 0.08 * u, 0.0),
            "body": (12.0 * u, 52.0 * u2, 10.0 * u),
            "l_pincer": (22.0 * u, -16.0 * u, -20.0 * u),
            "r_pincer": (26.0 * u,  18.0 * u,  22.0 * u),
            "tail_base": (-34.0 * u, 14.0 * u2, 16.0 * u),
            "tail_tip": (-42.0 * u, 18.0 * u2, 12.0 * u),
            "l_legs_f": (0.0, -32.0 * u, -14.0 * u),
            "l_legs_r": (0.0, -28.0 * u,  12.0 * u),
            "r_legs_f": (0.0,  32.0 * u,  14.0 * u),
            "r_legs_r": (0.0,  28.0 * u, -12.0 * u),
        }, "snap_zero")

    raise ValueError(f"Unknown scorpion anim: {anim!r}")


def _get_dune_walker_pose(anim: str, fi: int) -> tuple[dict, str]:
    if anim == "stance":
        ph = 2.0 * math.pi * (fi / 4.0)
        s = math.sin(ph)
        c = math.cos(ph)
        return ({
            "pelvis": (2.0, 0.0, -5.0),
            "chest": (4.0 + 2.2 * s, 0.0, 6.0 + 1.5 * c),
            "head": (-3.0 - 1.5 * s, 0.0, -4.0),
            "r_upper": (-22.0 - 3.0 * s, 10.0, -6.0),
            "r_lower": (-26.0 - 2.5 * s, 0.0, 8.0),
            "l_upper": (-12.0 + 2.5 * s, -8.0, 4.0),
            "l_lower": (-22.0 + 2.0 * s, 0.0, -6.0),
            "l_thigh": (-8.0, -3.0, 4.0),
            "l_shin": (12.0, 0.0, 0.0),
            "r_thigh": (6.0, 3.0, -4.0),
            "r_shin": (8.0, 0.0, 0.0),
        }, "snap_zero")

    if anim == "run":
        ph = 2.0 * math.pi * (fi / 8.0)
        s = math.sin(ph)
        c = math.cos(ph)
        stride = 36.0 * s
        l_knee = 12.0 + 44.0 * max(0.0, -c)
        r_knee = 12.0 + 44.0 * max(0.0, c)
        bob = abs(math.cos(ph)) * 0.045
        return ({
            "root_loc": (0.0, -0.02, bob),
            "pelvis": (8.0, 3.5 * s, -7.0 * s),
            "chest": (12.0, -4.0 * s, 11.0 * s),
            "head": (-10.0, 0.0, -4.0 * s),
            "l_thigh": (-stride, 0.0, 0.0),
            "l_shin": (l_knee, 0.0, 0.0),
            "r_thigh": (stride, 0.0, 0.0),
            "r_shin": (r_knee, 0.0, 0.0),
            # Right arm holds curved dagger ready-low while pumping
            "r_upper": (-14.0 - 26.0 * s, 10.0, 0.0),
            "r_lower": (-28.0 - 10.0 * max(0.0, s), 0.0, 0.0),
            "l_upper": (-6.0 + 30.0 * s, -8.0, 0.0),
            "l_lower": (-36.0 - 12.0 * max(0.0, -s), 0.0, 0.0),
        }, "snap_zero")

    if anim == "swing":
        # Fast curved-dagger diagonal slash
        frames = [
            # f0: windup — coil right, raise dagger high & wide
            {
                "pelvis": (4.0, 0.0, -14.0),
                "chest": (-4.0, 0.0, -24.0),
                "head": (2.0, 0.0, 22.0),
                "r_upper": (-86.0, 28.0, -12.0),
                "r_lower": (-24.0, 0.0, 0.0),
                "l_upper": (-32.0, -12.0, 14.0),
                "l_lower": (-38.0, 0.0, 0.0),
                "l_thigh": (-16.0, 0.0, 0.0),
                "l_shin": (20.0, 0.0, 0.0),
                "r_thigh": (14.0, 0.0, 0.0),
                "r_shin": (14.0, 0.0, 0.0),
            },
            # f1: slash apex — lunge forward & whip curved blade across!
            {
                "root_loc": (0.0, -0.09, 0.0),
                "pelvis": (10.0, 0.0, 16.0),
                "chest": (14.0, 0.0, 28.0),
                "head": (-10.0, 0.0, -22.0),
                "r_upper": (-26.0, -28.0, 32.0),
                "r_lower": (-14.0, 0.0, 12.0),
                "l_upper": (22.0, -16.0, -12.0),
                "l_lower": (-24.0, 0.0, 0.0),
                "l_thigh": (-26.0, 0.0, 0.0),
                "l_shin": (28.0, 0.0, 0.0),
                "r_thigh": (20.0, 0.0, 0.0),
                "r_shin": (16.0, 0.0, 0.0),
            },
            # f2: follow-through
            {
                "root_loc": (0.0, -0.05, 0.0),
                "pelvis": (8.0, 0.0, 12.0),
                "chest": (10.0, 0.0, 18.0),
                "head": (-8.0, 0.0, -14.0),
                "r_upper": (12.0, -16.0, 22.0),
                "r_lower": (-18.0, 0.0, 8.0),
                "l_upper": (14.0, -10.0, -8.0),
                "l_lower": (-22.0, 0.0, 0.0),
                "l_thigh": (-18.0, 0.0, 0.0),
                "l_shin": (22.0, 0.0, 0.0),
                "r_thigh": (12.0, 0.0, 0.0),
                "r_shin": (12.0, 0.0, 0.0),
            },
            # f3: recover
            {
                "pelvis": (3.0, 0.0, -2.0),
                "chest": (5.0, 0.0, 4.0),
                "head": (-3.0, 0.0, -2.0),
                "r_upper": (-20.0, 6.0, 0.0),
                "r_lower": (-24.0, 0.0, 4.0),
                "l_upper": (-10.0, -8.0, 4.0),
                "l_lower": (-22.0, 0.0, 0.0),
                "l_thigh": (-10.0, 0.0, 0.0),
                "l_shin": (14.0, 0.0, 0.0),
                "r_thigh": (8.0, 0.0, 0.0),
                "r_shin": (10.0, 0.0, 0.0),
            },
        ]
        return (frames[fi], "snap_zero")

    if anim == "block":
        # Low crouched dagger parry / defensive cross-guard
        t = 0.0 if fi == 0 else 1.0
        return ({
            "pelvis": (10.0, 0.0, -10.0),
            "chest": (12.0 + 2.0 * t, 0.0, 12.0),
            "head": (-10.0, 0.0, -6.0),
            "r_upper": (-66.0 - 4.0 * t, -18.0, 24.0),
            "r_lower": (-44.0 - 4.0 * t, 0.0, 14.0),
            "l_upper": (-50.0 - 3.0 * t, 14.0, -16.0),
            "l_lower": (-52.0, 0.0, -10.0),
            "l_thigh": (-22.0, -6.0, 0.0),
            "l_shin": (34.0, 0.0, 0.0),
            "r_thigh": (-14.0, 6.0, 0.0),
            "r_shin": (28.0, 0.0, 0.0),
        }, "snap_zero")

    if anim == "die":
        # Stagger and collapse backward onto the desert sand
        frames = [
            # f0: hit recoil
            {
                "pelvis": (-10.0, 4.0, 6.0),
                "chest": (-16.0, 4.0, 8.0),
                "head": (-18.0, 0.0, 0.0),
                "r_upper": (-20.0, 26.0, 0.0),
                "r_lower": (-14.0, 0.0, 0.0),
                "l_upper": (-26.0, -24.0, 0.0),
                "l_lower": (-16.0, 0.0, 0.0),
                "l_thigh": (-10.0, 0.0, 0.0),
                "l_shin": (18.0, 0.0, 0.0),
                "r_thigh": (-8.0, 0.0, 0.0),
                "r_shin": (16.0, 0.0, 0.0),
            },
            # f1: knees buckle
            {
                "root_loc": (0.0, 0.08, 0.0),
                "pelvis": (-26.0, 6.0, 10.0),
                "chest": (-20.0, 6.0, 10.0),
                "head": (-22.0, 6.0, 0.0),
                "r_upper": (8.0, 38.0, 0.0),
                "r_lower": (-12.0, 0.0, 0.0),
                "l_upper": (6.0, -34.0, 0.0),
                "l_lower": (-14.0, 0.0, 0.0),
                "l_thigh": (-24.0, -6.0, 0.0),
                "l_shin": (46.0, 0.0, 0.0),
                "r_thigh": (-18.0, 6.0, 0.0),
                "r_shin": (42.0, 0.0, 0.0),
            },
            # f2: falling backward
            {
                "root_loc": (0.0, 0.16, 0.0),
                "pelvis": (-52.0, 8.0, 12.0),
                "chest": (-14.0, 6.0, 8.0),
                "head": (-14.0, 8.0, 0.0),
                "r_upper": (16.0, 48.0, 0.0),
                "r_lower": (-10.0, 0.0, 0.0),
                "l_upper": (14.0, -44.0, 0.0),
                "l_lower": (-12.0, 0.0, 0.0),
                "l_thigh": (12.0, -8.0, 0.0),
                "l_shin": (28.0, 0.0, 0.0),
                "r_thigh": (18.0, 8.0, 0.0),
                "r_shin": (22.0, 0.0, 0.0),
            },
            # f3: hitting sand
            {
                "root_loc": (0.0, 0.24, 0.0),
                "pelvis": (-76.0, 8.0, 12.0),
                "chest": (-8.0, 4.0, 4.0),
                "head": (-6.0, 10.0, 0.0),
                "r_upper": (12.0, 56.0, 0.0),
                "r_lower": (-8.0, 0.0, 0.0),
                "l_upper": (12.0, -52.0, 0.0),
                "l_lower": (-10.0, 0.0, 0.0),
                "l_thigh": (6.0, -10.0, 0.0),
                "l_shin": (14.0, 0.0, 0.0),
                "r_thigh": (10.0, 10.0, 0.0),
                "r_shin": (10.0, 0.0, 0.0),
            },
            # f4: settled flat
            {
                "root_loc": (0.0, 0.28, 0.0),
                "pelvis": (-86.0, 6.0, 12.0),
                "chest": (-4.0, 2.0, 2.0),
                "head": (4.0, 12.0, 6.0),
                "r_upper": (6.0, 62.0, 0.0),
                "r_lower": (-6.0, 0.0, 0.0),
                "l_upper": (8.0, -58.0, 0.0),
                "l_lower": (-8.0, 0.0, 0.0),
                "l_thigh": (2.0, -12.0, 0.0),
                "l_shin": (8.0, 0.0, 0.0),
                "r_thigh": (4.0, 12.0, 0.0),
                "r_shin": (6.0, 0.0, 0.0),
            },
            # f5: final rest
            {
                "root_loc": (0.0, 0.29, 0.0),
                "pelvis": (-88.0, 6.0, 12.0),
                "chest": (-2.0, 2.0, 2.0),
                "head": (6.0, 14.0, 8.0),
                "r_upper": (4.0, 64.0, 0.0),
                "r_lower": (-5.0, 0.0, 0.0),
                "l_upper": (6.0, -60.0, 0.0),
                "l_lower": (-6.0, 0.0, 0.0),
                "l_thigh": (2.0, -12.0, 0.0),
                "l_shin": (6.0, 0.0, 0.0),
                "r_thigh": (4.0, 12.0, 0.0),
                "r_shin": (4.0, 0.0, 0.0),
            },
        ]
        return (frames[fi], "snap_zero")

    raise ValueError(f"Unknown dune_walker anim: {anim!r}")


def _get_ophidian_pose(variant: str, anim: str, fi: int) -> tuple[dict, str]:
    if anim == "stance":
        ph = 2.0 * math.pi * (fi / 4.0)
        s = math.sin(ph)
        c = math.cos(ph)
        return ({
            "tail_coil": (0.0, 0.0, 4.0 * c),
            "waist": (2.5 * s, 1.5 * c, -4.0 * c),
            "torso": (2.5 * s, 0.0, 3.0 * c),
            "head": (-3.5 * s, 0.0, -4.0 * c),
            "r_arm": (-4.0 * s, 2.0 * c, 0.0),
            "l_arm": (-3.5 * s, -2.0 * c, 0.0),
        }, "snap_zero")

    if anim == "run":
        # Serpentine undulating forward slither
        ph = 2.0 * math.pi * (fi / 8.0)
        s = math.sin(ph)
        c = math.cos(ph)
        return ({
            "root_loc": (0.03 * s, -0.03 * abs(c), 0.0),
            "tail_coil": (2.0, 4.0 * s, 18.0 * s),
            "waist": (10.0 + 3.0 * c, -4.5 * s, -15.0 * s),
            "torso": (8.0 - 2.0 * c, 3.0 * s, 11.0 * s),
            "head": (-12.0, 0.0, -9.0 * s),
            "r_arm": (-12.0 - 12.0 * c, 8.0 + 4.0 * s, 0.0),
            "l_arm": (-14.0 + 14.0 * c, -8.0 - 4.0 * s, 0.0),
        }, "snap_zero")

    if anim == "swing":
        if variant == "warrior":
            # Powerful double-ended glaive thrust
            frames = [
                # f0: coil back
                {
                    "tail_coil": (0.0, 0.0, -8.0),
                    "waist": (-6.0, 0.0, -14.0),
                    "torso": (-4.0, 0.0, -20.0),
                    "head": (4.0, 0.0, 26.0),
                    "r_arm": (24.0, 14.0, -10.0),
                    "l_arm": (-26.0, -10.0, 12.0),
                },
                # f1: thrust forward!
                {
                    "root_loc": (0.0, -0.10, 0.0),
                    "tail_coil": (0.0, 0.0, 10.0),
                    "waist": (16.0, 0.0, 16.0),
                    "torso": (10.0, 0.0, 24.0),
                    "head": (-12.0, 0.0, -24.0),
                    "r_arm": (-54.0, -10.0, 18.0),
                    "l_arm": (18.0, -14.0, -14.0),
                },
                # f2: follow-through
                {
                    "root_loc": (0.0, -0.05, 0.0),
                    "tail_coil": (0.0, 0.0, 6.0),
                    "waist": (10.0, 0.0, 10.0),
                    "torso": (6.0, 0.0, 14.0),
                    "head": (-8.0, 0.0, -14.0),
                    "r_arm": (-34.0, -6.0, 12.0),
                    "l_arm": (8.0, -8.0, -8.0),
                },
                # f3: recover
                {
                    "waist": (3.0, 0.0, 2.0),
                    "torso": (2.0, 0.0, 4.0),
                    "head": (-2.0, 0.0, -4.0),
                    "r_arm": (-10.0, 0.0, 4.0),
                    "l_arm": (-4.0, -2.0, 0.0),
                },
            ]
            return (frames[fi], "snap_zero")

        if variant == "slinger":
            # Whip-crack overhead sling cast
            frames = [
                # f0: coil right & draw sling high-back
                {
                    "tail_coil": (0.0, 0.0, -10.0),
                    "waist": (-8.0, 0.0, -16.0),
                    "torso": (-6.0, 0.0, -24.0),
                    "head": (4.0, 0.0, 28.0),
                    "r_arm": (-102.0, 24.0, -12.0),
                    "l_arm": (-32.0, -12.0, 16.0),
                },
                # f1: snap sling forward-down!
                {
                    "root_loc": (0.0, -0.08, 0.0),
                    "tail_coil": (0.0, 0.0, 12.0),
                    "waist": (14.0, 0.0, 18.0),
                    "torso": (12.0, 0.0, 26.0),
                    "head": (-12.0, 0.0, -26.0),
                    "r_arm": (-20.0, -16.0, 22.0),
                    "l_arm": (22.0, -16.0, -14.0),
                },
                # f2: follow-through
                {
                    "root_loc": (0.0, -0.04, 0.0),
                    "waist": (8.0, 0.0, 10.0),
                    "torso": (8.0, 0.0, 14.0),
                    "head": (-6.0, 0.0, -12.0),
                    "r_arm": (14.0, -10.0, 14.0),
                    "l_arm": (10.0, -8.0, -8.0),
                },
                # f3: recover
                {
                    "waist": (2.0, 0.0, 2.0),
                    "torso": (2.0, 0.0, 4.0),
                    "r_arm": (-8.0, 2.0, 4.0),
                    "l_arm": (-4.0, -2.0, 0.0),
                },
            ]
            return (frames[fi], "snap_zero")

        # shaman: staff raise & emerald venom spell surge
        frames = [
            # f0: channel — raise serpent staff high, draw spell hand to chest
            {
                "waist": (-6.0, 0.0, -8.0),
                "torso": (-8.0, 0.0, -10.0),
                "head": (-10.0, 0.0, 12.0),
                "r_arm": (-34.0, 14.0, -6.0),
                "l_arm": (-44.0, 10.0, -16.0),
            },
            # f1: cast surge — thrust staff skyward/forward & unleash venom wisp!
            {
                "root_loc": (0.0, -0.06, 0.0),
                "waist": (10.0, 0.0, 8.0),
                "torso": (8.0, 0.0, 12.0),
                "head": (-14.0, 0.0, -10.0),
                "r_arm": (-48.0, 8.0, 10.0),
                "l_arm": (-68.0, -14.0, 10.0),
            },
            # f2: afterglow
            {
                "root_loc": (0.0, -0.03, 0.0),
                "waist": (6.0, 0.0, 4.0),
                "torso": (4.0, 0.0, 6.0),
                "head": (-8.0, 0.0, -6.0),
                "r_arm": (-28.0, 4.0, 6.0),
                "l_arm": (-42.0, -8.0, 6.0),
            },
            # f3: recover
            {
                "waist": (2.0, 0.0, 0.0),
                "torso": (1.0, 0.0, 2.0),
                "r_arm": (-10.0, 2.0, 2.0),
                "l_arm": (-14.0, -2.0, 2.0),
            },
        ]
        return (frames[fi], "snap_zero")

    if anim == "block":
        # Braced coiled guard
        t = 0.0 if fi == 0 else 1.0
        return ({
            "tail_coil": (0.0, 0.0, -6.0),
            "waist": (12.0 + 2.0 * t, 0.0, 8.0),
            "torso": (8.0 + 2.0 * t, 0.0, 12.0),
            "head": (-12.0, 0.0, -10.0),
            "r_arm": (-34.0 - 4.0 * t, -14.0, 18.0),
            "l_arm": (-40.0 - 4.0 * t, 12.0, -14.0),
        }, "snap_zero")

    if anim == "die":
        # Collapsing serpentine coil slumping onto sand
        u = fi / 5.0
        u2 = u * u
        return ({
            "root_loc": (0.0, 0.10 * u, 0.0),
            "tail_coil": (10.0 * u, 16.0 * u2, -14.0 * u),
            "waist": (36.0 * u, 42.0 * u2, 16.0 * u),
            "torso": (28.0 * u, 20.0 * u2, 12.0 * u),
            "head": (22.0 * u, 16.0 * u, -14.0 * u),
            "r_arm": (18.0 * u, 38.0 * u, -12.0 * u),
            "l_arm": (14.0 * u, -42.0 * u, 14.0 * u),
        }, "snap_zero")

    raise ValueError(f"Unknown ophidian anim: {anim!r}")


def get_enemy_pose(family: str, variant: str, anim: str, fi: int) -> tuple[dict, str]:
    if family == "scorpion":
        return _get_scorpion_pose(anim, fi)
    if family == "dune_walker":
        return _get_dune_walker_pose(anim, fi)
    if family == "ophidian":
        return _get_ophidian_pose(variant, anim, fi)
    raise ValueError(f"Unknown family: {family!r}")


# -----------------------------------------------------------------------------
# Blender Armature & Culled-Quad Skinned Voxel Mesh Builder
# -----------------------------------------------------------------------------

def _tune_emissive_strength(strength: float):
    import bpy

    for mat in bpy.data.materials:
        if mat.name.startswith("HeroV6_Emissive") and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                    node.inputs["Emission Strength"].default_value = float(strength)


def build_skinned_desert_enemy(layer_name: str, family: str, variant: str, canvas, vox_size: float):
    """Build articulated Blender Armature + culled-quad smooth-skinned meshes."""
    import bpy
    import mathutils

    hierarchy, joints_v = _get_rig_spec(family, variant)
    bone_names = tuple(b[0] for b in hierarchy)

    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    parts = canvas.part
    gx0, gy0, _gz0 = canvas.origin

    height_v, k_min, _k_max = canvas.height_voxels()
    vs = float(vox_size)
    vs32 = np.float32(vs)

    # 1. Create Blender Armature with bone heads shifted by k_min to match mesh local Z >= 0
    arm_data = bpy.data.armatures.new(f"{layer_name}_Armature")
    arm_obj = bpy.data.objects.new(f"{layer_name}_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for bname, parent_name, tail_off in hierarchy:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = joints_v[bname]
        jz_local = max(0.0, float(jz) - float(k_min))
        head = mathutils.Vector((jx * vs, jy * vs, jz_local * vs))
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
    for bname in bone_names:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # 2. Build culled-quad meshes grouped by material ID & assign smooth/rigid vertex weights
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
        xv_list, yv_list, zv_can_list, part_list = [], [], [], []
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
            vz_local = kk.astype(np.float32) - np.float32(k_min) + np.float32(0.5)
            vz_canvas = kk.astype(np.float32) + np.float32(0.5)

            xv_list.append(vx)
            yv_list.append(vy)
            zv_can_list.append(vz_canvas)
            part_list.append(parts[ii, jj, kk])

            centers = np.stack([vx * vs32, vy * vs32, vz_local * vs32], axis=1)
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
        all_zv_can = np.concatenate(zv_can_list, axis=0)
        all_parts = np.concatenate(part_list, axis=0)
        total_quads += n_quads

        mesh = bpy.data.meshes.new(f"{layer_name}_{mspec['name']}_Mesh")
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

        obj = bpy.data.objects.new(f"{layer_name}_{mspec['name']}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        q_weights = _compute_weights(family, variant, all_xv, all_yv, all_zv_can, all_parts)
        _assign_quad_weights_fast(obj, q_weights, quant_steps=50)
        mesh_objs.append(obj)

    info = {
        "layer_name": layer_name,
        "family": family,
        "variant": variant,
        "bone_names": bone_names,
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "total_quads": total_quads,
        "height_v": height_v,
        "k_min": int(k_min),
    }
    return arm_obj, mesh_objs, info


def _compute_pose_ground_z(arm_obj, mesh_objs, info: dict, pose: dict) -> float:
    """Evaluate deformed mesh min world Z once per pose (independent of Z-yaw!)."""
    import bpy
    import mathutils

    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    pose_bones = arm_obj.pose.bones

    arm_obj.location = mathutils.Vector(pose.get("root_loc", (0.0, 0.0, 0.0)))
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)
    arm_obj.scale = tuple(pose.get("root_scale", (1.0, 1.0, 1.0)))

    for bname in info["bone_names"]:
        pb = pose_bones[bname]
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        R_can = mathutils.Euler((math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])), "XYZ").to_matrix().to_4x4()
        head_p = rest_ml[bname].translation
        T_world = mathutils.Matrix.Translation(head_p) @ R_can @ mathutils.Matrix.Translation(-head_p)
        mb = rest_ml_inv[bname] @ T_world @ rest_ml[bname]
        loc, rot_q, _scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q

    bpy.context.view_layer.update()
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

    if min_z >= 1e8:
        return 0.0
    # Preserve intentional vertical lift (`root_loc.z > 0`) while keeping ground contact at Z = 0
    desired_z = max(0.0, float(pose.get("root_loc", (0.0, 0.0, 0.0))[2]))
    return desired_z - min_z


def apply_desert_pose(arm_obj, info: dict, pose: dict, yaw: float, dz_ground: float = 0.0) -> None:
    """Apply canonical Euler XYZ bone rotations & yaw with precomputed Z-ground shift."""
    import mathutils

    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    pose_bones = arm_obj.pose.bones

    rloc = mathutils.Vector(pose.get("root_loc", (0.0, 0.0, 0.0)))
    rot_z = mathutils.Matrix.Rotation(yaw, 3, "Z")
    loc_w = rot_z @ rloc
    loc_w.z += float(dz_ground)
    arm_obj.location = loc_w
    arm_obj.rotation_euler = (0.0, 0.0, yaw)
    arm_obj.scale = tuple(pose.get("root_scale", (1.0, 1.0, 1.0)))

    for bname in info["bone_names"]:
        pb = pose_bones[bname]
        deg = pose.get(bname, (0.0, 0.0, 0.0))
        R_can = mathutils.Euler((math.radians(deg[0]), math.radians(deg[1]), math.radians(deg[2])), "XYZ").to_matrix().to_4x4()
        head_p = rest_ml[bname].translation
        T_world = mathutils.Matrix.Translation(head_p) @ R_can @ mathutils.Matrix.Translation(-head_p)
        mb = rest_ml_inv[bname] @ T_world @ rest_ml[bname]
        loc, rot_q, _scl = mb.decompose()
        pb.location = loc
        pb.rotation_quaternion = rot_q


def _keyframe_armature(arm_obj, bone_names: tuple[str, ...], frame_num: int):
    arm_obj.keyframe_insert("location", frame=frame_num)
    arm_obj.keyframe_insert("rotation_euler", frame=frame_num)
    arm_obj.keyframe_insert("scale", frame=frame_num)
    pose_bones = arm_obj.pose.bones
    for bname in bone_names:
        pb = pose_bones[bname]
        pb.keyframe_insert("location", frame=frame_num)
        pb.keyframe_insert("rotation_quaternion", frame=frame_num)


# -----------------------------------------------------------------------------
# Scene Setup & Export Driver
# -----------------------------------------------------------------------------

def _setup_tier3_scene(samples: int):
    import common as C
    import render_characters as R

    scene = C.reset()
    scene.cycles.samples = int(samples)
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.filter_size = 0.9
    scene.render.use_persistent_data = True
    cam = C.camera(FRAME, FRAME, base_from_bottom=BASE_FROM_BOTTOM, ss=1)
    C.lights()
    C.shadow_catcher()
    # IdleRealm row_yaws assumes +Y front; all 7 desert enemies face -Y -> add +pi!
    yaws_plus_y = R.row_yaws(cam)
    yaws_minus_y = [y + math.pi for y in yaws_plus_y]
    return scene, yaws_minus_y


def _remove_stale_pages(out_dir: str, layer_name: str, kept_pages: set[str]):
    for k in range(1, 8):
        fn = f"{layer_name}_{k}.png"
        p = os.path.join(out_dir, fn)
        if fn not in kept_pages and os.path.exists(p):
            os.remove(p)


def export_one_enemy(
    layer_name: str,
    family: str,
    variant: str,
    builder,
    vox_size: float,
    alpha_cutoff: float,
    samples: int,
    out_dir: str,
    dry_run: bool = False,
) -> dict:
    import bpy
    import common as C
    import render_layers as RL

    t0 = time.perf_counter()
    canvas = builder()
    t_build = time.perf_counter() - t0

    scene, yaws = _setup_tier3_scene(samples)
    t1 = time.perf_counter()
    arm_obj, mesh_objs, info = build_skinned_desert_enemy(layer_name, family, variant, canvas, vox_size)
    _tune_emissive_strength(1.45)
    t_rig = time.perf_counter() - t1

    # Precompute Z-ground offset once per unique (anim_name, fi) pose
    t2 = time.perf_counter()
    pose_cache: dict[tuple[str, int], tuple[dict, float]] = {}
    for anim_name, n_frames in ANIM_SPECS:
        for fi in range(n_frames):
            pose, gm = get_enemy_pose(family, variant, anim_name, fi)
            dz_g = _compute_pose_ground_z(arm_obj, mesh_objs, info, pose) if gm == "snap_zero" else 0.0
            pose_cache[(anim_name, fi)] = (pose, dz_g)

    work_sub = os.path.join(WORK_DIR, layer_name)
    shutil.rmtree(work_sub, ignore_errors=True)
    os.makedirs(work_sub, exist_ok=True)

    if dry_run:
        # Fast 1-frame SE stance smoke test (does not touch out_dir)
        se_yaw = yaws[5]  # row 5 = SE
        pose, dz_g = pose_cache[("stance", 0)]
        scene.frame_set(1)
        apply_desert_pose(arm_obj, info, pose, yaw=se_yaw, dz_ground=dz_g)
        _keyframe_armature(arm_obj, info["bone_names"], 1)
        test_png = os.path.join(work_sub, "dry_run_se.png")
        scene.render.filepath = test_png
        t3 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        t_render = time.perf_counter() - t3
        im = C.load_rgba(test_png)
        opaque_px = int((im[..., 3] > alpha_cutoff).sum())
        assert im.shape[:2] == (FRAME, FRAME) and opaque_px > 200, (
            f"Dry-run render failed for {layer_name}: shape={im.shape}, opaque_px={opaque_px}"
        )
        shutil.rmtree(work_sub, ignore_errors=True)
        total_s = time.perf_counter() - t0
        print(
            f"[TIER3-DRYRUN] {layer_name}: quads={info['total_quads']:,} opaque_px={opaque_px:,} "
            f"times=(build {t_build:.1f}s, rig {t_rig:.1f}s, render1f {t_render:.1f}s, total {total_s:.1f}s)",
            flush=True,
        )
        return {"name": layer_name, "dry_run": True, "opaque_px": opaque_px, "total_s": round(total_s, 1)}

    # Keyframe all 8 directions x 24 animation frames = 192 frames in canonical W..SW order
    order = []
    f_num = 1
    for row in range(8):
        yaw = yaws[row]
        for anim_name, n_frames in ANIM_SPECS:
            for fi in range(n_frames):
                scene.frame_set(f_num)
                pose, dz_g = pose_cache[(anim_name, fi)]
                apply_desert_pose(arm_obj, info, pose, yaw=yaw, dz_ground=dz_g)
                _keyframe_armature(arm_obj, info["bone_names"], f_num)
                order.append((row, anim_name, fi, f_num))
                f_num += 1
    t_key = time.perf_counter() - t2

    # Render full 192-frame sequence in one warm Cycles animation pass
    t3 = time.perf_counter()
    scene.frame_start = 1
    scene.frame_end = f_num - 1
    scene.render.filepath = os.path.join(work_sub, "f_")
    bpy.ops.render.render(animation=True)
    t_render = time.perf_counter() - t3

    # Pack tightly into 4096-wide RGBA PNG page(s) + exact IdleRealm JSON schema
    t4 = time.perf_counter()
    os.makedirs(out_dir, exist_ok=True)
    RL.pack(
        layer_name,
        order,
        work_sub,
        out_dir,
        anchor=ANCHOR,
        mask=False,
        cutoff=alpha_cutoff,
    )
    t_pack = time.perf_counter() - t4

    # Strictly validate exported JSON & PNG pages
    json_path = os.path.join(out_dir, f"{layer_name}.json")
    with open(json_path, "r", encoding="utf-8") as fh:
        meta = json.load(fh)

    assert list(meta.keys()) == ["scale", "pages", "anims"], f"Bad keys in {json_path}: {list(meta.keys())}"
    assert meta["scale"] == 2 and "art_scale" not in meta, f"Bad scale schema in {json_path}"
    assert "stand" not in meta["anims"], f"Forbidden 'stand' key in {json_path}"

    _remove_stale_pages(out_dir, layer_name, set(meta["pages"]))

    pages_info = []
    for pg in meta["pages"]:
        pg_path = os.path.join(out_dir, pg)
        im = C.load_rgba(pg_path)
        assert im.shape[0] <= 4096 and im.shape[1] <= 4096, f"Page {pg} exceeds 4096x4096: {im.shape}"
        sz_mb = os.path.getsize(pg_path) / (1024.0 * 1024.0)
        pages_info.append(f"{pg}({im.shape[1]}x{im.shape[0]}, {sz_mb:.2f}MB)")

    for anim_name, n_frames in ANIM_SPECS:
        rows = meta["anims"][anim_name]
        assert len(rows) == 8, f"{layer_name}.{anim_name} rows={len(rows)}"
        for r_idx, r_frames in enumerate(rows):
            assert len(r_frames) == n_frames, f"{layer_name}.{anim_name}[{r_idx}] len={len(r_frames)}"
            for fr in r_frames:
                assert len(fr) == 7 and fr[3] > 0 and fr[4] > 0, (
                    f"Empty/bad frame in {layer_name}.{anim_name}[{r_idx}]: {fr}"
                )

    shutil.rmtree(work_sub, ignore_errors=True)

    total_s = time.perf_counter() - t0
    print(
        f"[TIER3] {layer_name}: frames={len(order)} pages=[{', '.join(pages_info)}] "
        f"times=(build {t_build:.1f}s, rig {t_rig:.1f}s, key {t_key:.1f}s, "
        f"render {t_render:.1f}s, pack {t_pack:.1f}s, total {total_s:.1f}s)",
        flush=True,
    )
    return {
        "name": layer_name,
        "frames": len(order),
        "pages": pages_info,
        "total_s": round(total_s, 1),
    }


def _parse_args(argv: list[str]) -> dict:
    # Slice after '--' when invoked under Blender
    if "--" in argv:
        args = argv[argv.index("--") + 1:]
    else:
        args = argv[1:]

    opts = {
        "only": None,
        "samples": DEFAULT_SAMPLES,
        "out_dir": DEFAULT_OUT_DIR,
        "dry_run": False,
        "help": False,
    }
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("-h", "--help"):
            opts["help"] = True
        elif a == "--dry-run":
            opts["dry_run"] = True
        elif a == "--only" and i + 1 < len(args):
            i += 1
            opts["only"] = {x.strip().lower() for x in args[i].split(",") if x.strip()}
        elif a.startswith("--only="):
            opts["only"] = {x.strip().lower() for x in a.split("=", 1)[1].split(",") if x.strip()}
        elif a == "--samples" and i + 1 < len(args):
            i += 1
            opts["samples"] = int(args[i])
        elif a.startswith("--samples="):
            opts["samples"] = int(a.split("=", 1)[1])
        elif a == "--out-dir" and i + 1 < len(args):
            i += 1
            opts["out_dir"] = args[i]
        elif a.startswith("--out-dir="):
            opts["out_dir"] = a.split("=", 1)[1]
        i += 1

    if not os.path.isabs(opts["out_dir"]):
        opts["out_dir"] = os.path.join(_REPO_ROOT, opts["out_dir"])
    return opts


def _print_help():
    names = ", ".join(spec[0] for spec in EXPORT_SPECS)
    print(
        "Usage: blender -b --python tools/blender/desert_enemies/export_desert_tier3.py -- [OPTIONS]\n"
        "Options:\n"
        f"  --only=<list>    Comma-separated enemy names/families ({names})\n"
        f"  --samples=<int>  Cycles render samples (default: {DEFAULT_SAMPLES})\n"
        f"  --out-dir=<path> Output atlas directory (default: assets/rendered/layers)\n"
        "  --dry-run        Build, rig, and render 1 SE stance frame per selected enemy (no atlas write)\n"
        "  -h, --help       Show this help message and exit"
    )


def main():
    opts = _parse_args(sys.argv)
    if opts["help"]:
        _print_help()
        return

    only_set = opts["only"]
    samples = opts["samples"]
    out_dir = opts["out_dir"]
    dry_run = opts["dry_run"]

    os.makedirs(WORK_DIR, exist_ok=True)
    if not dry_run:
        os.makedirs(out_dir, exist_ok=True)

    t0_all = time.perf_counter()
    exported = 0
    for layer_name, family, variant, builder, vox_size, alpha_cutoff in EXPORT_SPECS:
        if only_set and layer_name not in only_set and family not in only_set and variant not in only_set:
            continue
        export_one_enemy(
            layer_name=layer_name,
            family=family,
            variant=variant,
            builder=builder,
            vox_size=vox_size,
            alpha_cutoff=alpha_cutoff,
            samples=samples,
            out_dir=out_dir,
            dry_run=dry_run,
        )
        exported += 1

    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR, ignore_errors=True)

    mode = "DRY-RUN" if dry_run else "DONE"
    print(
        f"[TIER3-{mode}] Processed {exported} desert enemy sheet(s) in {time.perf_counter() - t0_all:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
