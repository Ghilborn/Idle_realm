"""Meadow Cemetery Undead Humanoids — Procedural Blender Armature Rig & Animations.

Bridges all 4 approved Tier 1 voxel humanoid canvases (VOX_SIZE = 0.012u/vox):
    - skeleton_warrior (Sword & Round Shield, 1.66u)
    - skeleton_archer  (Recurve Bow & Back Quiver, 1.66u)
    - shade            (Hovering Wraith, 1.73u total, hover = 0.18u)
    - zombie           (Hunched Crypt Zombie, 1.62u)

Features:
    - 15-bone articulated humanoid Blender Armature (with Shade ethereal tail bones
      reusing leg bone slots or dedicated tail_mid/tail_tip bones cleanly)
    - Region-isolated 3D-segment-projected smooth skinning so weapons, shield, bow,
      quiver, skull, and clawed hands stay 100% rigid with zero joint tearing
    - Exact IdleRealm 8-dir yaw ordering ("w", "nw", "n", "ne", "e", "se", "s", "sw")
    - Full standalone creature animations: stance (4), run (8), swing (4), block (2), die (6)

Canonical Humanoid Frame (-Y front, +X anatomical left, +Z up):
    - +rx: hanging limb swings BACK (+Y); upright torso/head pitches FORWARD (-Y); knee bends (+rx)
    - -rx: hanging limb swings FORWARD (-Y); upright torso/head leans BACK (+Y); elbow flexes (-rx)
    - +ry: upright torso rolls LEFT (+X); hanging right arm (-X) abducts OUTWARD (-X)
    - -ry: upright torso rolls RIGHT (-X); hanging left arm (+X) abducts OUTWARD (+X)
    - +rz: torso/head/limb turns toward anatomical LEFT (+X)
    - -rz: torso/head/limb turns toward anatomical RIGHT (-X)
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
from meadow_undead.humanoids.undead_common import VOX_SIZE

# Exact IdleRealm 8-direction row names matching render_characters.ROW_ANGLES
DIR_NAMES = ("w", "nw", "n", "ne", "e", "se", "s", "sw")

# Topological parent-before-child humanoid bone hierarchy: (name, parent, tail_offset_world)
HUMANOID_BONE_HIERARCHY = (
    ("root",      None,       (0.0,  0.0,  0.08)),
    ("pelvis",    "root",     (0.0,  0.0,  0.10)),
    ("chest",     "pelvis",   (0.0,  0.0,  0.12)),
    ("head",      "chest",    (0.0,  0.0,  0.12)),
    ("l_upper",   "chest",    (0.0,  0.0, -0.10)),
    ("l_lower",   "l_upper",  (0.0,  0.0, -0.10)),
    ("r_upper",   "chest",    (0.0,  0.0, -0.10)),
    ("r_lower",   "r_upper",  (0.0,  0.0, -0.10)),
    ("l_thigh",   "pelvis",   (0.0,  0.0, -0.12)),
    ("l_shin",    "l_thigh",  (0.0,  0.0, -0.12)),
    ("r_thigh",   "pelvis",   (0.0,  0.0, -0.12)),
    ("r_shin",    "r_thigh",  (0.0,  0.0, -0.12)),
    ("tail_mid",  "pelvis",   (0.0,  0.0, -0.10)),
    ("tail_tip",  "tail_mid", (0.0,  0.0, -0.10)),
)

HUMANOID_BONE_NAMES = tuple(b[0] for b in HUMANOID_BONE_HIERARCHY)


# -----------------------------------------------------------------------------
# Per-Model Joint Coordinates (in Canvas Voxel Coords, Z = voxel Z above floor)
# Note: For Shade, canvas voxels span Z = 15..144; build_skinned_humanoid shifts
# voxel Z by k_min so mesh rest Z starts at 0, and arm_obj hovers at base_hover_z!
# Therefore Shade joint coords below are given in CANVAS coords and automatically
# shifted by k_min inside build_skinned_humanoid!
# -----------------------------------------------------------------------------

HUMANOID_RIG_SPEC = {
    "skeleton_warrior": {
        "hover_z": 0.0,
        "joints_v": {
            "root":     (  0.0,   0.0,   0.0),
            "pelvis":   (  0.0,   0.5,  69.0),
            "chest":    (  0.0,   1.5,  84.0),
            "head":     (  0.0,   0.0, 117.0),
            "l_upper":  ( 17.5,   0.5, 108.5),
            "l_lower":  ( 23.0,  -2.5,  88.5),
            "r_upper":  (-17.5,   0.5, 108.5),
            "r_lower":  (-26.0,   2.5,  88.5),
            "l_thigh":  (  8.4,   0.2,  66.0),
            "l_shin":   ( 10.0,  -5.2,  34.5),
            "r_thigh":  ( -8.4,   0.8,  66.0),
            "r_shin":   (-10.0,  -1.2,  34.5),
            "tail_mid": (  0.0,   0.0,  55.0),
            "tail_tip": (  0.0,   0.0,  35.0),
        },
        "arm_segs": {
            "l_wrist": ( 20.5, -14.5, 86.5),
            "r_wrist": (-30.5,  -8.5, 74.5),
        },
        "leg_segs": {
            "l_ankle": ( 10.2, -3.2, 4.5),
            "r_ankle": (-10.2,  2.2, 4.5),
        },
    },
    "skeleton_archer": {
        "hover_z": 0.0,
        "joints_v": {
            "root":     (  0.0,   0.0,   0.0),
            "pelvis":   (  0.0,   0.5,  69.0),
            "chest":    (  0.0,   1.5,  84.0),
            "head":     (  0.0,   0.0, 117.0),
            "l_upper":  ( 17.5,   0.5, 108.5),
            "l_lower":  ( 21.0, -11.5,  98.5),
            "r_upper":  (-17.5,   0.5, 108.5),
            "r_lower":  (-24.0,   1.5,  95.5),
            "l_thigh":  (  8.4,   0.2,  66.0),
            "l_shin":   ( 10.0,  -5.2,  34.5),
            "r_thigh":  ( -8.4,   0.8,  66.0),
            "r_shin":   (-10.0,  -1.2,  34.5),
            "tail_mid": (  0.0,   0.0,  55.0),
            "tail_tip": (  0.0,   0.0,  35.0),
        },
        "arm_segs": {
            "l_wrist": ( 17.5, -24.5, 96.5),
            "r_wrist": ( -4.5, -13.5, 96.0),
        },
        "leg_segs": {
            "l_ankle": ( 10.2, -3.2, 4.5),
            "r_ankle": (-10.2,  2.2, 4.5),
        },
    },
    "shade": {
        "hover_z": 0.18,
        "joints_v": {
            "root":     (  0.0,   0.0,  15.0),
            "pelvis":   (  0.0,   0.5,  74.0),
            "chest":    (  0.0,   0.5,  88.0),
            "head":     (  0.0,  -1.0, 116.0),
            "l_upper":  ( 16.5,   0.0, 107.0),
            "l_lower":  ( 24.5,  -1.5,  89.5),
            "r_upper":  (-16.5,   0.0, 107.0),
            "r_lower":  (-24.5,  -1.5,  89.5),
            "l_thigh":  (  6.0,   0.0,  60.0),
            "l_shin":   (  6.0,   0.0,  38.0),
            "r_thigh":  ( -6.0,   0.0,  60.0),
            "r_shin":   ( -6.0,   0.0,  38.0),
            "tail_mid": (  0.0,   0.5,  55.0),
            "tail_tip": (  0.0,   0.5,  33.0),
        },
        "arm_segs": {
            "l_wrist": ( 28.0, -10.0, 78.0),
            "r_wrist": (-28.0, -10.0, 78.0),
        },
        "leg_segs": {
            "l_ankle": ( 6.0, 0.0, 18.0),
            "r_ankle": (-6.0, 0.0, 18.0),
        },
    },
    "zombie": {
        "hover_z": 0.0,
        "joints_v": {
            "root":     (  0.0,   0.0,   0.0),
            "pelvis":   (  0.0,   0.6,  67.0),
            "chest":    (  0.0,  -2.2,  84.0),
            "head":     (  0.0,  -9.5, 115.0),
            "l_upper":  ( 16.0,  -5.0, 104.5),
            "l_lower":  ( 21.8, -13.0,  89.5),
            "r_upper":  (-16.0,  -5.0, 104.5),
            "r_lower":  (-22.0, -11.5,  86.0),
            "l_thigh":  (  8.2,   0.4,  64.0),
            "l_shin":   (  9.6, -10.5,  31.0),
            "r_thigh":  ( -8.2,   1.2,  64.0),
            "r_shin":   (-10.2,  -2.5,  32.5),
            "tail_mid": (  0.0,   0.0,  55.0),
            "tail_tip": (  0.0,   0.0,  35.0),
        },
        "arm_segs": {
            "l_wrist": ( 18.2, -29.0, 84.5),
            "r_wrist": (-19.0, -26.5, 78.5),
        },
        "leg_segs": {
            "l_ankle": (  9.5, -6.2, 4.2),
            "r_ankle": ( -9.5,  4.8, 4.2),
        },
    },
}
HUMANOID_RIG_SPEC["lich"] = HUMANOID_RIG_SPEC["shade"]


# -----------------------------------------------------------------------------
# Region-Isolated 3D-Segment-Projected Smooth Skinning (Zero Joint Tears!)
# -----------------------------------------------------------------------------

def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return (t * t * (np.float32(3.0) - np.float32(2.0) * t)).astype(np.float32)


def _dist_to_segment(
    xv: np.ndarray, yv: np.ndarray, zv: np.ndarray,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
) -> np.ndarray:
    ax, ay, az = np.float32(a[0]), np.float32(a[1]), np.float32(a[2])
    bx, by, bz = np.float32(b[0] - a[0]), np.float32(b[1] - a[1]), np.float32(b[2] - a[2])
    denom = float(bx * bx + by * by + bz * bz) + 1e-6
    t = np.clip(((xv - ax) * bx + (yv - ay) * by + (zv - az) * bz) * np.float32(1.0 / denom), np.float32(0.0), np.float32(1.0))
    dx = (xv - ax) - t * bx
    dy = (yv - ay) - t * by
    dz = (zv - az) - t * bz
    return np.sqrt(dx * dx + dy * dy + dz * dz)


def _blend_arm_weights(
    weights: dict[str, np.ndarray],
    mask: np.ndarray,
    xv: np.ndarray, yv: np.ndarray, zv: np.ndarray,
    sh: tuple[float, float, float],
    el: tuple[float, float, float],
    wr: tuple[float, float, float],
    up_bone: str,
    lo_bone: str,
    shoulder_blend_dist: float = 4.5,
):
    """Smoothly weight arm voxels between chest -> upper -> lower using 3D bone segments."""
    if not np.any(mask):
        return
    ax, ay, az = xv[mask], yv[mask], zv[mask]
    # Extend wrist slightly past hand so forearm/cuffs stay 100% lower-arm
    w_dir = np.array([wr[0] - el[0], wr[1] - el[1], wr[2] - el[2]], dtype=np.float32)
    w_ext = (wr[0] + float(w_dir[0]) * 0.6, wr[1] + float(w_dir[1]) * 0.6, wr[2] + float(w_dir[2]) * 0.6)

    d_up = _dist_to_segment(ax, ay, az, sh, el)
    d_lo = _dist_to_segment(ax, ay, az, el, w_ext)
    # Distance from shoulder socket to blend shoulder root gently into chest
    d_sh = np.sqrt((ax - sh[0]) ** 2 + (ay - sh[1]) ** 2 + (az - sh[2]) ** 2)
    t_arm = _smoothstep(0.0, shoulder_blend_dist, d_sh)
    t_lo = _smoothstep(-2.4, 2.4, d_up - d_lo)

    weights["chest"][mask] = np.float32(1.0) - t_arm
    weights[up_bone][mask] = t_arm * (np.float32(1.0) - t_lo)
    weights[lo_bone][mask] = t_arm * t_lo


def compute_humanoid_weights(
    kind: str,
    xv: np.ndarray,
    yv: np.ndarray,
    zv: np.ndarray,
    parts: np.ndarray,
) -> dict[str, np.ndarray]:
    """Compute strictly normalized, part-aware bone weights in CANVAS voxel coords (zv = original canvas Z)."""
    spec = HUMANOID_RIG_SPEC[kind]
    jv = spec["joints_v"]
    arm_segs = spec["arm_segs"]
    leg_segs = spec["leg_segs"]

    n = len(xv)
    weights = {b: np.zeros(n, dtype=np.float32) for b in HUMANOID_BONE_NAMES if b != "root"}

    if kind in ("skeleton_warrior", "skeleton_archer"):
        # Rigid weapons & gear first (100% single-bone -> zero rubber-bending!)
        m_sword  = np.isin(parts, [30, 31])
        m_shield = np.isin(parts, [32, 33])
        m_quiver = np.isin(parts, [34, 35])
        m_bow    = np.isin(parts, [36, 37])
        m_head   = (parts == 10)
        m_pauld  = np.isin(parts, [15, 16])
        m_hands  = (parts == 8)
        m_feet   = (parts == 9)
        m_belt   = np.isin(parts, [19, 20])
        m_pelvis = (parts == 4)
        m_strap  = (parts == 17)
        m_arms   = (parts == 6) | (m_strap & (zv >= 52.0))
        m_legs   = (parts == 7) | (m_strap & (zv < 52.0))
        m_torso  = (~(m_sword | m_shield | m_quiver | m_bow | m_head | m_pauld | m_hands | m_feet | m_belt | m_pelvis | m_arms | m_legs))

        weights["r_lower"][m_sword] = 1.0
        weights["l_lower"][m_shield] = 1.0
        weights["chest"][m_quiver] = 1.0
        weights["l_lower"][m_bow] = 1.0
        weights["head"][m_head] = 1.0
        weights["chest"][m_pauld] = 1.0

        # Hands -> rigid on respective forearm
        weights["l_lower"][m_hands & (xv >= 0.0)] = 1.0
        weights["r_lower"][m_hands & (xv <  0.0)] = 1.0

        # Feet -> rigid on respective shin
        weights["l_shin"][m_feet & (xv >= 0.0)] = 1.0
        weights["r_shin"][m_feet & (xv <  0.0)] = 1.0

        # Belt, loincloth & pelvis -> rigid pelvis
        weights["pelvis"][m_belt | m_pelvis] = 1.0

        # Arms (left +X, right -X) with 3D segment projection!
        _blend_arm_weights(weights, m_arms & (xv >= 0.0), xv, yv, zv, jv["l_upper"], jv["l_lower"], arm_segs["l_wrist"], "l_upper", "l_lower", shoulder_blend_dist=3.5)
        _blend_arm_weights(weights, m_arms & (xv <  0.0), xv, yv, zv, jv["r_upper"], jv["r_lower"], arm_segs["r_wrist"], "r_upper", "r_lower", shoulder_blend_dist=3.5)

        # Legs (left +X, right -X): pelvis -> thigh -> shin
        for mask, th_b, sh_b, hp, kn, an in (
            (m_legs & (xv >= 0.0), "l_thigh", "l_shin", jv["l_thigh"], jv["l_shin"], leg_segs["l_ankle"]),
            (m_legs & (xv <  0.0), "r_thigh", "r_shin", jv["r_thigh"], jv["r_shin"], leg_segs["r_ankle"]),
        ):
            if not np.any(mask):
                continue
            lz = zv[mask]
            t_leg = np.float32(1.0) - _smoothstep(61.0, 67.5, lz)
            t_sh = np.float32(1.0) - _smoothstep(30.5, 38.5, lz)
            weights["pelvis"][mask] = np.float32(1.0) - t_leg
            weights[th_b][mask] = t_leg * (np.float32(1.0) - t_sh)
            weights[sh_b][mask] = t_leg * t_sh

        # Spine, ribcage, sternum, clavicles, scapulae & archer baldric strap
        if np.any(m_torso):
            tz = zv[m_torso]
            t_ch = _smoothstep(74.0, 86.0, tz)
            t_hd = _smoothstep(115.0, 119.5, tz)
            weights["pelvis"][m_torso] = np.float32(1.0) - t_ch
            weights["chest"][m_torso] = t_ch * (np.float32(1.0) - t_hd)
            weights["head"][m_torso] = t_ch * t_hd

    elif kind in ("shade", "lich"):
        m_skull  = (parts == 10)
        m_hood   = (parts == 5)
        m_mantle = (parts == 4)
        m_hands  = (parts == 8)
        m_sleeve = (parts == 6)
        m_flames = (parts == 40)
        m_sparks = (parts == 41)
        m_tendr  = (parts == 42)
        m_flaps  = (parts == 3)
        m_core   = np.isin(parts, [1, 2])

        # Skull + glowing eyes = 100% head
        weights["head"][m_skull] = 1.0
        # Hood = head above Z=118, gentle blend into chest at lower hood rim Z=113..118
        if np.any(m_hood):
            th = _smoothstep(113.0, 119.0, zv[m_hood])
            weights["head"][m_hood] = th
            weights["chest"][m_hood] = np.float32(1.0) - th

        # Jagged shoulder mantle = 100% chest
        weights["chest"][m_mantle] = 1.0

        # Elongated spectral claws = 100% forearm
        weights["l_lower"][m_hands & (xv >= 0.0)] = 1.0
        weights["r_lower"][m_hands & (xv <  0.0)] = 1.0

        # Tattered sleeves -> 3D segment blend chest -> upper -> lower
        _blend_arm_weights(weights, m_sleeve & (xv >= 0.0), xv, yv, zv, jv["l_upper"], jv["l_lower"], arm_segs["l_wrist"], "l_upper", "l_lower", shoulder_blend_dist=4.5)
        _blend_arm_weights(weights, m_sleeve & (xv <  0.0), xv, yv, zv, jv["r_upper"], jv["r_lower"], arm_segs["r_wrist"], "r_upper", "r_lower", shoulder_blend_dist=4.5)

        # Flames (part 40): shoulder crest wisps -> chest, hand/wrist flames -> forearms
        m_fl_sh = m_flames & (zv >= 111.0)
        m_fl_l  = m_flames & (~m_fl_sh) & (xv >= 0.0)
        m_fl_r  = m_flames & (~m_fl_sh) & (xv <  0.0)
        weights["chest"][m_fl_sh] = 1.0
        weights["l_lower"][m_fl_l] = 1.0
        weights["r_lower"][m_fl_r] = 1.0

        # Floating ember sparks (part 41): follow nearest body region
        m_sp_sh = m_sparks & (zv >= 115.0)
        m_sp_l  = m_sparks & (~m_sp_sh) & (zv >= 65.0) & (xv >= 0.0)
        m_sp_r  = m_sparks & (~m_sp_sh) & (zv >= 65.0) & (xv <  0.0)
        m_sp_tl = m_sparks & (zv < 65.0)
        weights["chest"][m_sp_sh] = 1.0
        weights["l_lower"][m_sp_l] = 1.0
        weights["r_lower"][m_sp_r] = 1.0
        weights["tail_tip"][m_sp_tl] = 1.0

        # Torso core, hanging tattered flaps, back cloak & lower ethereal tendrils -> smooth vertical chain!
        m_body = m_core | m_flaps | m_tendr
        if np.any(m_body):
            bz = zv[m_body]
            # Above 84: chest | 62..84: pelvis->chest | 42..62: tail_mid->pelvis | below 42: tail_tip->tail_mid
            t_ch = _smoothstep(76.0, 90.0, bz)
            t_tm = np.float32(1.0) - _smoothstep(50.0, 66.0, bz)
            t_tt = np.float32(1.0) - _smoothstep(26.0, 42.0, bz)
            weights["chest"][m_body] = t_ch
            weights["pelvis"][m_body] = (np.float32(1.0) - t_ch) * (np.float32(1.0) - t_tm)
            weights["tail_mid"][m_body] = (np.float32(1.0) - t_ch) * t_tm * (np.float32(1.0) - t_tt)
            weights["tail_tip"][m_body] = (np.float32(1.0) - t_ch) * t_tm * t_tt

    else:  # zombie
        m_head   = (parts == 10)
        m_neck   = (parts == 5)
        m_hands  = (parts == 8)
        m_feet   = (parts == 9)
        m_arms   = (parts == 6)
        m_legs   = (parts == 7)
        m_belt   = (parts == 19)
        m_rag_lo = (parts == 20)
        m_calf_r = m_rag_lo & (zv < 35.0)
        m_loin   = m_rag_lo & (zv >= 35.0)
        m_shirt  = (parts == 21)
        m_sh_sl_l = m_shirt & (xv > 14.2)
        m_sh_sl_r = m_shirt & (xv < -14.2)
        m_torso  = (~(m_head | m_neck | m_hands | m_feet | m_arms | m_legs | m_belt | m_rag_lo | m_sh_sl_l | m_sh_sl_r))

        weights["head"][m_head] = 1.0
        if np.any(m_neck):
            tn = _smoothstep(109.0, 117.0, zv[m_neck])
            weights["head"][m_neck] = tn
            weights["chest"][m_neck] = np.float32(1.0) - tn

        weights["l_lower"][m_hands & (xv >= 0.0)] = 1.0
        weights["r_lower"][m_hands & (xv <  0.0)] = 1.0
        weights["l_shin"][m_feet & (xv >= 0.0)] = 1.0
        weights["r_shin"][m_feet & (xv <  0.0)] = 1.0
        weights["l_shin"][m_calf_r] = 1.0
        weights["pelvis"][m_belt | m_loin] = 1.0

        # Rotting outstretched arms + tattered shoulder sleeve shreds
        _blend_arm_weights(weights, (m_arms | m_sh_sl_l) & (xv >= 0.0), xv, yv, zv, jv["l_upper"], jv["l_lower"], arm_segs["l_wrist"], "l_upper", "l_lower", shoulder_blend_dist=4.0)
        _blend_arm_weights(weights, (m_arms | m_sh_sl_r) & (xv <  0.0), xv, yv, zv, jv["r_upper"], jv["r_lower"], arm_segs["r_wrist"], "r_upper", "r_lower", shoulder_blend_dist=4.0)

        # Legs
        for mask, th_b, sh_b in (
            (m_legs & (xv >= 0.0), "l_thigh", "l_shin"),
            (m_legs & (xv <  0.0), "r_thigh", "r_shin"),
        ):
            if not np.any(mask):
                continue
            lz = zv[mask]
            t_leg = np.float32(1.0) - _smoothstep(59.0, 65.5, lz)
            t_sh = np.float32(1.0) - _smoothstep(27.5, 35.5, lz)
            weights["pelvis"][mask] = np.float32(1.0) - t_leg
            weights[th_b][mask] = t_leg * (np.float32(1.0) - t_sh)
            weights[sh_b][mask] = t_leg * t_sh

        # Hunched torso, ribs, spine & torso burial shirt
        if np.any(m_torso):
            tz = zv[m_torso]
            t_ch = _smoothstep(71.0, 84.0, tz)
            weights["pelvis"][m_torso] = np.float32(1.0) - t_ch
            weights["chest"][m_torso] = t_ch

    # Strict normalization so every vertex sums to 1.0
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

def build_skinned_humanoid(kind: str, canvas: VoxelCanvas, fx_palette: dict | None = None):
    """Build articulated Blender Armature + culled-quad smooth-skinned meshes for `kind`.

    Returns `(arm_obj, mesh_objs, info)`.
    """
    import bpy
    import mathutils

    spec = HUMANOID_RIG_SPEC[kind]
    occ = canvas.occ
    rgb = canvas.rgb
    mats = canvas.mat
    parts = canvas.part
    gx0, gy0, _gz0 = canvas.origin

    height_v, k_min, _k_max = canvas.height_voxels()
    vs = float(VOX_SIZE)
    vs32 = np.float32(vs)

    # 1. Create Blender Armature with bone heads shifted cleanly by k_min to match mesh local Z >= 0
    arm_data = bpy.data.armatures.new(f"{kind}_Armature")
    arm_obj = bpy.data.objects.new(f"{kind}_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    arm_obj.location = (0.0, 0.0, float(spec["hover_z"]))
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    joints_v = spec["joints_v"]
    edit_bones = {}
    for bname, parent_name, tail_off in HUMANOID_BONE_HIERARCHY:
        eb = arm_data.edit_bones.new(bname)
        jx, jy, jz = joints_v[bname]
        # Shift Z by k_min so bone head matches mesh local Z = (kk - k_min + 0.5) * vs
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
    for bname in HUMANOID_BONE_NAMES:
        ml = arm_data.bones[bname].matrix_local.copy()
        rest_ml[bname] = ml
        rest_ml_inv[bname] = ml.inverted()
        pb = arm_obj.pose.bones[bname]
        pb.rotation_mode = "QUATERNION"

    # 2. Build culled-quad meshes grouped by material ID & assign region-isolated smooth weights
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

        mesh = bpy.data.meshes.new(f"{kind}_{mspec['name']}_Mesh")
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

        obj = bpy.data.objects.new(f"{kind}_{mspec['name']}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = arm_obj

        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj
        mod.use_vertex_groups = True

        q_weights = compute_humanoid_weights(kind, all_xv, all_yv, all_zv_can, all_parts)
        _assign_quad_weights_fast(obj, q_weights, quant_steps=50)
        mesh_objs.append(obj)

    fx_map = None
    if kind == "shade":
        from meadow_undead.humanoids.shade_fx import attach_shade_swing_fx
        fx_map = attach_shade_swing_fx(arm_obj, emission_strength=1.45, fx_palette=fx_palette)
    elif kind == "lich":
        from meadow_undead.humanoids.shade_fx import attach_shade_swing_fx
        if fx_palette is None:
            from swamp_enemies.build_lich import LICH_FX_PALETTE
            fx_palette = LICH_FX_PALETTE
        fx_map = attach_shade_swing_fx(
            arm_obj,
            emission_strength=1.45,
            fx_palette=fx_palette,
            name_prefix="Lich",
        )

    info = {
        "kind": kind,
        "hover_z": float(spec["hover_z"]),
        "rest_ml": rest_ml,
        "rest_ml_inv": rest_ml_inv,
        "total_quads": total_quads,
        "height_v": height_v,
        "k_min": int(k_min),
        "fx_map": fx_map,
    }
    return arm_obj, mesh_objs, info


# -----------------------------------------------------------------------------
# World-Axis Pose Application & Grounding / Hovering
# -----------------------------------------------------------------------------

def apply_humanoid_pose(
    arm_obj,
    mesh_objs,
    info: dict,
    pose: dict,
    yaw: float = 0.0,
    ground_mode: str = "snap_zero",
) -> None:
    """Apply canonical Euler XYZ bone rotations & root offset/scale, then enforce Z=0 or hover height."""
    import bpy
    import mathutils

    rest_ml = info["rest_ml"]
    rest_ml_inv = info["rest_ml_inv"]
    pose_bones = arm_obj.pose.bones

    rloc = mathutils.Vector(pose.get("root_loc", (0.0, 0.0, 0.0)))
    rot_z = mathutils.Matrix.Rotation(yaw, 3, "Z")
    arm_obj.location = rot_z @ rloc
    arm_obj.rotation_euler = (0.0, 0.0, yaw)
    arm_obj.scale = tuple(pose.get("root_scale", (1.0, 1.0, 1.0)))

    for bname in HUMANOID_BONE_NAMES:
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

    bpy.context.view_layer.update()

    if ground_mode in ("snap_zero", "clamp_zero", "hover") and mesh_objs:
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
            elif ground_mode == "hover":
                target_z = info["hover_z"] + float(pose.get("hover_delta", 0.0))
                arm_obj.location.z += (target_z - min_z)
                bpy.context.view_layer.update()


# -----------------------------------------------------------------------------
# Per-Model Procedural Animations: stance(4), run(8), swing(4), block(2), die(6)
# -----------------------------------------------------------------------------

def _stance_pose(kind: str, i: int) -> tuple[dict, str]:
    ph = (i / 4.0) * math.tau
    s = math.sin(ph)
    c = math.cos(ph)

    if kind == "skeleton_warrior":
        return {
            "pelvis":   ( 1.5 * s, 0.0, 2.0 * c),
            "chest":    ( 2.5 * s, 0.0, 3.0 * c),
            "head":     (-2.0 * s, 0.0, -3.5 * c),
            "r_upper":  ( 4.0 * s, 2.0 * c, 0.0),
            "r_lower":  (-5.0 * s, 0.0, 0.0),
            "l_upper":  (-3.0 * s, -2.0 * c, 0.0),
            "l_lower":  (-3.0 * c, 0.0, 0.0),
            "pelvis_loc": (0.0, 0.0, -0.012 * s),
        }, "snap_zero"

    if kind == "skeleton_archer":
        return {
            "pelvis":   ( 1.2 * s, 0.0, 2.0 * c),
            "chest":    ( 2.0 * s, 0.0, 3.5 * c),
            "head":     (-1.5 * s, 0.0, -3.5 * c),
            "l_upper":  (-3.5 * s, 0.0, 2.0 * c),
            "r_upper":  ( 3.0 * s, 2.0 * c, -2.0 * c),
            "r_lower":  (-4.0 * s, 0.0, 0.0),
            "pelvis_loc": (0.0, 0.0, -0.010 * s),
        }, "snap_zero"

    if kind in ("shade", "lich"):
        # Eerie floating hover bob + undulating violet tendrils & breathing claws
        return {
            "pelvis":   ( 2.5 * s, 2.0 * c, 3.0 * c),
            "chest":    ( 3.0 * s, -2.5 * c, 4.0 * c),
            "head":     (-4.0 * s, 2.0 * c, -4.5 * c),
            "l_upper":  (-6.0 * s, -5.0 * c, 4.0 * s),
            "l_lower":  (-8.0 * c, 0.0, 0.0),
            "r_upper":  ( 6.0 * s,  5.0 * c, -4.0 * s),
            "r_lower":  ( 8.0 * c, 0.0, 0.0),
            "tail_mid": ( 8.0 * s, 7.0 * c, 8.0 * s),
            "tail_tip": (12.0 * c, -10.0 * s, 14.0 * c),
            "hover_delta": 0.032 * s,
        }, "hover"

    # zombie: hunched eerie breathing & swaying shamble
    return {
        "pelvis":   ( 2.5 * s, 3.5 * c, 3.0 * c),
        "chest":    ( 4.0 * s, -4.5 * c, 4.0 * c),
        "head":     ( 5.0 * s, 5.0 * c, -6.0 * c),
        "l_upper":  (-6.0 * s, -3.0 * c, 0.0),
        "l_lower":  (-5.0 * c, 0.0, 0.0),
        "r_upper":  ( 6.0 * s,  3.0 * c, 0.0),
        "r_lower":  ( 5.0 * c, 0.0, 0.0),
        "pelvis_loc": (0.0, 0.0, -0.014 * s),
    }, "snap_zero"


def _run_pose(kind: str, i: int) -> tuple[dict, str]:
    ph = (i / 8.0) * math.tau
    s = math.sin(ph)
    c = math.cos(ph)
    bob = abs(s)

    if kind == "skeleton_warrior":
        # Rattling armored march/charge: dynamic opposite arm/leg swing, shield braced, sword pumping!
        return {
            "pelvis":   ( 8.0,  3.0 * s,  7.0 * s),
            "chest":    ( 8.0, -3.0 * s, -12.0 * s),
            "head":     (-8.0,  0.0,  5.0 * s),
            "l_thigh":  (-28.0 * s - 4.0, 0.0, 0.0),
            "l_shin":   ( 30.0 * max(0.0, c) + 6.0, 0.0, 0.0),
            "r_thigh":  ( 28.0 * s - 4.0, 0.0, 0.0),
            "r_shin":   ( 30.0 * max(0.0, -c) + 6.0, 0.0, 0.0),
            # Right sword arm pumps opposite right leg; left shield arm steadies forward
            "r_upper":  (-22.0 * s + 6.0, 6.0, 0.0),
            "r_lower":  (-18.0 - 8.0 * s, 0.0, 0.0),
            "l_upper":  ( 12.0 * s - 10.0, -4.0, 6.0 * s),
            "l_lower":  (-8.0 + 6.0 * c, 0.0, 0.0),
            "root_loc": (0.0, -0.02 * bob, 0.025 * bob),
        }, "snap_zero"

    if kind == "skeleton_archer":
        # Nimble stalking jog holding bow low-ready in left hand, right hand poised
        return {
            "pelvis":   (10.0,  3.0 * s,  6.0 * s),
            "chest":    ( 8.0, -3.0 * s, -10.0 * s),
            "head":     (-10.0, 0.0,  4.0 * s),
            "l_thigh":  (-32.0 * s - 5.0, 0.0, 0.0),
            "l_shin":   ( 34.0 * max(0.0, c) + 6.0, 0.0, 0.0),
            "r_thigh":  ( 32.0 * s - 5.0, 0.0, 0.0),
            "r_shin":   ( 34.0 * max(0.0, -c) + 6.0, 0.0, 0.0),
            "l_upper":  ( 10.0 * s - 6.0, -5.0, 5.0 * s),
            "l_lower":  (-6.0 + 4.0 * c, 0.0, 0.0),
            "r_upper":  (-20.0 * s + 10.0, 8.0, -5.0 * s),
            "r_lower":  (-14.0 - 8.0 * s, 0.0, 0.0),
            "root_loc": (0.0, -0.02 * bob, 0.030 * bob),
        }, "snap_zero"

    if kind in ("shade", "lich"):
        # Fast eerie forward-leaning spectral glide with trailing violet wisps & swept-back claws!
        return {
            "pelvis":   (14.0 + 3.0 * s, 4.0 * c, 5.0 * c),
            "chest":    (12.0 + 3.0 * c, -4.0 * c, 6.0 * s),
            "head":     (-12.0, 0.0, -6.0 * s),
            "l_upper":  ( 18.0 + 10.0 * s, -12.0, -6.0 * c),
            "l_lower":  (-12.0 + 8.0 * c, 0.0, 0.0),
            "r_upper":  ( 18.0 - 10.0 * s,  12.0,  6.0 * c),
            "r_lower":  (-12.0 - 8.0 * c, 0.0, 0.0),
            # Ethereal tendrils trail dramatically backward (+rx swings downward tail toward +Y!)
            "tail_mid": (24.0 + 9.0 * s, 10.0 * c, 10.0 * s),
            "tail_tip": (22.0 + 12.0 * c, -12.0 * s, 16.0 * c),
            "hover_delta": 0.035 + 0.028 * math.sin(ph * 2.0),
            "root_loc": (0.0, -0.03, 0.0),
        }, "hover"

    # zombie: uneven lurching shambling gait with forward hunch & clawing outstretched arms!
    lurch = math.sin(ph - 0.4)
    return {
        "pelvis":   (10.0 + 4.0 * lurch,  6.0 * s,  8.0 * s),
        "chest":    (12.0 + 5.0 * c,     -7.0 * s, -10.0 * s),
        "head":     (-6.0 + 6.0 * s,      8.0 * c,  6.0 * s),
        "l_thigh":  (-24.0 * s - 8.0, 0.0, 0.0),
        "l_shin":   ( 28.0 * max(0.0, c) + 10.0, 0.0, 0.0),
        "r_thigh":  ( 20.0 * s - 4.0, 0.0, 0.0),
        "r_shin":   ( 20.0 * max(0.0, -c) + 8.0, 0.0, 0.0),
        # Outstretched clawing arms reach hungrily forward & sway asymmetrically
        "l_upper":  (-16.0 - 12.0 * s, -6.0, 6.0 * c),
        "l_lower":  (-12.0 + 8.0 * c, 0.0, 0.0),
        "r_upper":  (-14.0 + 12.0 * s,  6.0, -6.0 * c),
        "r_lower":  (-10.0 - 8.0 * c, 0.0, 0.0),
        "root_loc": (0.0, -0.025 * bob, 0.0),
    }, "snap_zero"


def _swing_pose(kind: str, i: int) -> tuple[dict, str]:
    if kind == "skeleton_warrior":
        # 0: wind-up sword high-back, shield tucked | 1: explosive forward slash | 2: follow-through | 3: recover
        frames = [
            {
                "pelvis": (4.0, 0.0, -16.0), "chest": (-6.0, 0.0, -24.0), "head": (2.0, 0.0, 26.0),
                "r_upper": (-68.0, 28.0, -22.0), "r_lower": (-42.0, 0.0, 0.0),
                "l_upper": (-18.0, -10.0, 18.0), "l_lower": (-22.0, 0.0, 14.0),
                "l_thigh": (-12.0, 0.0, 0.0), "l_shin": (14.0, 0.0, 0.0),
                "r_thigh": (12.0, 0.0, 0.0), "r_shin": (10.0, 0.0, 0.0),
                "root_loc": (0.0, 0.05, 0.0),
            },
            {
                "pelvis": (10.0, 0.0, 12.0), "chest": (16.0, 0.0, 22.0), "head": (-12.0, 0.0, -22.0),
                "r_upper": (-48.0, -12.0, 28.0), "r_lower": (-14.0, 0.0, 18.0),
                "l_upper": (16.0, -16.0, -16.0), "l_lower": (-10.0, 0.0, 0.0),
                "l_thigh": (-20.0, 0.0, 0.0), "l_shin": (22.0, 0.0, 0.0),
                "r_thigh": (18.0, 0.0, 0.0), "r_shin": (10.0, 0.0, 0.0),
                "root_loc": (0.0, -0.08, 0.0),
            },
            {
                "pelvis": (12.0, 0.0, 14.0), "chest": (16.0, 0.0, 22.0), "head": (-12.0, 0.0, -22.0),
                "r_upper": (-8.0, 8.0, 16.0), "r_lower": (-6.0, 0.0, 14.0),
                "l_upper": (18.0, -14.0, -14.0), "l_lower": (-6.0, 0.0, 0.0),
                "l_thigh": (-18.0, 0.0, 0.0), "l_shin": (20.0, 0.0, 0.0),
                "r_thigh": (14.0, 0.0, 0.0), "r_shin": (8.0, 0.0, 0.0),
                "root_loc": (0.0, -0.10, 0.0),
            },
            {
                "pelvis": (4.0, 0.0, 6.0), "chest": (6.0, 0.0, 8.0), "head": (-4.0, 0.0, -8.0),
                "r_upper": (-6.0, 4.0, 8.0), "r_lower": (-6.0, 0.0, 6.0),
                "l_upper": (4.0, -4.0, -4.0), "l_lower": (-4.0, 0.0, 0.0),
                "l_thigh": (-6.0, 0.0, 0.0), "l_shin": (8.0, 0.0, 0.0),
                "root_loc": (0.0, -0.03, 0.0),
            },
        ]
        return frames[i], "snap_zero"

    if kind == "skeleton_archer":
        # 0: raise bow & nock | 1: deep full draw back! | 2: loose arrow & crisp release recoil! | 3: recover
        frames = [
            {
                "pelvis": (2.0, 0.0, -10.0), "chest": (-2.0, 0.0, -14.0), "head": (0.0, 0.0, 16.0),
                "l_upper": (-24.0, 0.0, 14.0), "l_lower": (-6.0, 0.0, 0.0),
                "r_upper": (-24.0, 6.0, 18.0), "r_lower": (-16.0, 0.0, 14.0),
                "l_thigh": (-8.0, 0.0, 0.0), "l_shin": (10.0, 0.0, 0.0),
                "root_loc": (0.0, 0.02, 0.0),
            },
            {
                "pelvis": (4.0, 0.0, -20.0), "chest": (-8.0, 0.0, -28.0), "head": (4.0, 0.0, 32.0),
                "l_upper": (-18.0, 0.0, 24.0), "l_lower": (-4.0, 0.0, 0.0),
                "r_upper": (34.0, 42.0, -32.0), "r_lower": (-36.0, 0.0, -24.0),
                "l_thigh": (-14.0, 0.0, 0.0), "l_shin": (16.0, 0.0, 0.0),
                "r_thigh": (12.0, 0.0, 0.0), "r_shin": (10.0, 0.0, 0.0),
                "root_loc": (0.0, 0.06, 0.0),
            },
            {
                "pelvis": (2.0, 0.0, -14.0), "chest": (-12.0, 0.0, -20.0), "head": (-4.0, 0.0, 22.0),
                "l_upper": (-38.0, -12.0, 22.0), "l_lower": (-12.0, 0.0, 0.0),
                "r_upper": (48.0, 56.0, -42.0), "r_lower": (18.0, 0.0, -24.0),
                "l_thigh": (-10.0, 0.0, 0.0), "l_shin": (12.0, 0.0, 0.0),
                "root_loc": (0.0, 0.07, 0.0),
            },
            {
                "pelvis": (2.0, 0.0, -4.0), "chest": (-2.0, 0.0, -6.0), "head": (0.0, 0.0, 6.0),
                "l_upper": (-8.0, 0.0, 6.0), "l_lower": (-2.0, 0.0, 0.0),
                "r_upper": (8.0, 8.0, -6.0), "r_lower": (-4.0, 0.0, 0.0),
                "root_loc": (0.0, 0.02, 0.0),
            },
        ]
        return frames[i], "snap_zero"

    if kind in ("shade", "lich"):
        # 0: rear back raising glowing claws wide | 1: explosive double-claw soul-lash lunge | 2: deep swipe follow-through | 3: hover recoil
        frames = [
            {
                "pelvis": (-12.0, 0.0, 0.0), "chest": (-16.0, 0.0, 0.0), "head": (10.0, 0.0, 0.0),
                "l_upper": (-54.0, -28.0, -14.0), "l_lower": (-28.0, 0.0, 0.0),
                "r_upper": (-54.0,  28.0,  14.0), "r_lower": (-28.0, 0.0, 0.0),
                "tail_mid": (-14.0, 0.0, 0.0), "tail_tip": (-16.0, 0.0, 0.0),
                "hover_delta": 0.075, "root_loc": (0.0, 0.08, 0.0),
            },
            {
                "pelvis": (18.0, 0.0, 0.0), "chest": (22.0, 0.0, 8.0), "head": (-16.0, 0.0, -8.0),
                "l_upper": (-72.0, 12.0, 24.0), "l_lower": (-14.0, 0.0, 16.0),
                "r_upper": (-68.0, -12.0, -24.0), "r_lower": (-14.0, 0.0, -16.0),
                "tail_mid": (32.0, 0.0, 0.0), "tail_tip": (26.0, 0.0, 0.0),
                "hover_delta": 0.04, "root_loc": (0.0, -0.12, 0.0),
            },
            {
                "pelvis": (20.0, 0.0, 0.0), "chest": (24.0, 0.0, -8.0), "head": (-14.0, 0.0, 8.0),
                "l_upper": (16.0, -16.0, -14.0), "l_lower": (-16.0, 0.0, 0.0),
                "r_upper": (16.0,  16.0,  14.0), "r_lower": (-16.0, 0.0, 0.0),
                "tail_mid": (24.0, 8.0, 0.0), "tail_tip": (20.0, -10.0, 0.0),
                "hover_delta": 0.01, "root_loc": (0.0, -0.10, 0.0),
            },
            {
                "pelvis": (6.0, 0.0, 0.0), "chest": (6.0, 0.0, 0.0), "head": (-4.0, 0.0, 0.0),
                "l_upper": (-12.0, -6.0, 0.0), "l_lower": (-8.0, 0.0, 0.0),
                "r_upper": (-12.0,  6.0, 0.0), "r_lower": (-8.0, 0.0, 0.0),
                "tail_mid": (8.0, 0.0, 0.0), "tail_tip": (8.0, 0.0, 0.0),
                "hover_delta": 0.015, "root_loc": (0.0, -0.03, 0.0),
            },
        ]
        return frames[i], "hover"

    # zombie: heavy double-arm claw/bite lunge swipe!
    frames = [
        {
            "pelvis": (-8.0, 0.0, -10.0), "chest": (-14.0, 0.0, -14.0), "head": (-10.0, 0.0, 12.0),
            "l_upper": (-58.0, -18.0, -10.0), "l_lower": (-28.0, 0.0, 0.0),
            "r_upper": (-52.0,  22.0,  10.0), "r_lower": (-24.0, 0.0, 0.0),
            "l_thigh": (-10.0, 0.0, 0.0), "l_shin": (14.0, 0.0, 0.0),
            "root_loc": (0.0, 0.06, 0.0),
        },
        {
            "pelvis": (14.0, 0.0, 12.0), "chest": (22.0, 0.0, 16.0), "head": (12.0, 0.0, -14.0),
            "l_upper": (-46.0, 10.0, 22.0), "l_lower": (-12.0, 0.0, 12.0),
            "r_upper": (-42.0, -10.0, -22.0), "r_lower": (-10.0, 0.0, -12.0),
            "l_thigh": (-22.0, 0.0, 0.0), "l_shin": (26.0, 0.0, 0.0),
            "r_thigh": (16.0, 0.0, 0.0), "r_shin": (12.0, 0.0, 0.0),
            "root_loc": (0.0, -0.11, 0.0),
        },
        {
            "pelvis": (16.0, 0.0, 14.0), "chest": (24.0, 0.0, 18.0), "head": (16.0, 0.0, -12.0),
            "l_upper": (16.0, 8.0, 18.0), "l_lower": (-14.0, 0.0, 0.0),
            "r_upper": (12.0, -8.0, -18.0), "r_lower": (-12.0, 0.0, 0.0),
            "l_thigh": (-20.0, 0.0, 0.0), "l_shin": (24.0, 0.0, 0.0),
            "root_loc": (0.0, -0.10, 0.0),
        },
        {
            "pelvis": (6.0, 0.0, 4.0), "chest": (8.0, 0.0, 6.0), "head": (4.0, 0.0, -4.0),
            "l_upper": (-8.0, 0.0, 6.0), "l_lower": (-6.0, 0.0, 0.0),
            "r_upper": (-8.0, 0.0, -6.0), "r_lower": (-6.0, 0.0, 0.0),
            "root_loc": (0.0, -0.03, 0.0),
        },
    ]
    return frames[i], "snap_zero"


def _block_pose(kind: str, i: int) -> tuple[dict, str]:
    s = 1.0 if i == 0 else 1.25
    if kind == "skeleton_warrior":
        # Raised round shield braced across chest, sword pulled back ready!
        return {
            "pelvis":   ( 6.0 * s, 0.0, -14.0 * s),
            "chest":    ( 8.0 * s, 0.0, -18.0 * s),
            "head":     (-4.0 * s, 0.0,  22.0 * s),
            "l_upper":  (-28.0 * s, 14.0 * s, -22.0 * s),
            "l_lower":  (-24.0 * s, 0.0, -18.0 * s),
            "r_upper":  ( 16.0 * s, 12.0 * s, -10.0 * s),
            "r_lower":  (-18.0 * s, 0.0, 0.0),
            "l_thigh":  (-16.0 * s, 0.0, 0.0),
            "l_shin":   ( 20.0 * s, 0.0, 0.0),
            "r_thigh":  ( 14.0 * s, 0.0, 0.0),
            "r_shin":   ( 12.0 * s, 0.0, 0.0),
            "root_loc": (0.0, 0.04 * s, 0.0),
        }, "snap_zero"

    if kind == "skeleton_archer":
        # Recoil brace tilting bow diagonally defensively
        return {
            "pelvis":   (-4.0 * s, 0.0, -10.0 * s),
            "chest":    (-8.0 * s, 0.0, -14.0 * s),
            "head":     ( 6.0 * s, 0.0,  16.0 * s),
            "l_upper":  (-20.0 * s, 10.0 * s, -14.0 * s),
            "l_lower":  (-16.0 * s, 0.0, 0.0),
            "r_upper":  (-18.0 * s, 16.0 * s, 0.0),
            "r_lower":  (-22.0 * s, 0.0, 0.0),
            "l_thigh":  (-12.0 * s, 0.0, 0.0),
            "l_shin":   ( 16.0 * s, 0.0, 0.0),
            "root_loc": (0.0, 0.05 * s, 0.0),
        }, "snap_zero"

    if kind in ("shade", "lich"):
        # Spectral recoil & crossed clawed forearms warding off blow
        return {
            "pelvis":   (-10.0 * s, 0.0, 0.0),
            "chest":    (-14.0 * s, 0.0, 0.0),
            "head":     ( 12.0 * s, 0.0, 0.0),
            "l_upper":  (-34.0 * s, 22.0 * s, -22.0 * s),
            "l_lower":  (-28.0 * s, 0.0, -14.0 * s),
            "r_upper":  (-34.0 * s, -22.0 * s, 22.0 * s),
            "r_lower":  (-28.0 * s, 0.0, 14.0 * s),
            "tail_mid": (-16.0 * s, 0.0, 0.0),
            "tail_tip": (-18.0 * s, 0.0, 0.0),
            "hover_delta": 0.04 * s,
            "root_loc": (0.0, 0.06 * s, 0.0),
        }, "hover"

    # zombie: hunched flinch / arm-shielded recoil
    return {
        "pelvis":   (-6.0 * s, 0.0, -8.0 * s),
        "chest":    (-10.0 * s, 0.0, -12.0 * s),
        "head":     ( 10.0 * s, 8.0 * s, 12.0 * s),
        "l_upper":  (-36.0 * s, 12.0 * s, -16.0 * s),
        "l_lower":  (-30.0 * s, 0.0, 0.0),
        "r_upper":  (-28.0 * s, -10.0 * s, 16.0 * s),
        "r_lower":  (-26.0 * s, 0.0, 0.0),
        "l_thigh":  (-14.0 * s, 0.0, 0.0),
        "l_shin":   ( 18.0 * s, 0.0, 0.0),
        "root_loc": (0.0, 0.05 * s, 0.0),
    }, "snap_zero"


def _die_pose(kind: str, i: int) -> tuple[dict, str]:
    """6-frame dramatic collapse onto Z=0 (staying cleanly inside 256x256 frame)."""
    if kind in ("skeleton_warrior", "skeleton_archer"):
        # Crumple/buckle to knees then collapse backward-sideways into a pile of bones & gear on Z=0!
        frames = [
            {  # F0: Stagger hit back
                "pelvis": (-12.0, 4.0, -8.0), "chest": (-16.0, 4.0, -10.0), "head": (-18.0, 0.0, 10.0),
                "r_upper": (-26.0, 22.0, 0.0), "r_lower": (-14.0, 0.0, 0.0),
                "l_upper": (-20.0, -22.0, 0.0), "l_lower": (-12.0, 0.0, 0.0),
                "l_thigh": (-16.0, 0.0, 0.0), "l_shin": (22.0, 0.0, 0.0),
                "r_thigh": (-10.0, 0.0, 0.0), "r_shin": (16.0, 0.0, 0.0),
                "root_loc": (0.0, 0.05, 0.0),
            },
            {  # F1: Knees buckle sharply, torso pitching
                "pelvis": (-26.0, 12.0, -12.0), "chest": (-20.0, 10.0, -12.0), "head": (-24.0, 8.0, 12.0),
                "r_upper": (-18.0, 38.0, 0.0), "r_lower": (-10.0, 0.0, 0.0),
                "l_upper": (-14.0, -34.0, 0.0), "l_lower": (-10.0, 0.0, 0.0),
                "l_thigh": (-48.0, -6.0, 0.0), "l_shin": (72.0, 0.0, 0.0),
                "r_thigh": (-42.0,  6.0, 0.0), "r_shin": (66.0, 0.0, 0.0),
                "root_loc": (0.0, 0.10, 0.0),
            },
            {  # F2: Falling sideways-back
                "pelvis": (-52.0, 26.0, -16.0), "chest": (-18.0, 16.0, -10.0), "head": (-14.0, 12.0, 10.0),
                "r_upper": ( 12.0, 52.0, 0.0), "r_lower": (-16.0, 0.0, 0.0),
                "l_upper": (  8.0, -48.0, 0.0), "l_lower": (-16.0, 0.0, 0.0),
                "l_thigh": (-54.0, -12.0, 0.0), "l_shin": (84.0, 0.0, 0.0),
                "r_thigh": (-46.0,  10.0, 0.0), "r_shin": (74.0, 0.0, 0.0),
                "root_loc": (0.0, 0.12, 0.0),
            },
            {  # F3: Hitting ground Z=0, limbs & sword dropping flat
                "pelvis": (-78.0, 32.0, -18.0), "chest": (-10.0, 12.0, -6.0), "head": (10.0, 14.0, 12.0),
                "r_upper": ( 14.0, 30.0, 24.0), "r_lower": ( 14.0, 0.0, 14.0),
                "l_upper": ( 20.0, -56.0, -12.0), "l_lower": (-20.0, 0.0, 0.0),
                "l_thigh": (-38.0, -16.0, 0.0), "l_shin": (78.0, 0.0, 0.0),
                "r_thigh": (-28.0,  14.0, 0.0), "r_shin": (62.0, 0.0, 0.0),
                "root_loc": (0.0, 0.10, 0.0),
            },
            {  # F4: Settling flat into bone/gear pile (sword resting on Z=0!)
                "pelvis": (-88.0, 28.0, -16.0), "chest": ( 6.0, 6.0, 0.0), "head": (22.0, 18.0, 18.0),
                "r_upper": (  8.0, 16.0, 32.0), "r_lower": ( 26.0, 0.0, 22.0),
                "l_upper": ( 24.0, -62.0, -16.0), "l_lower": (-24.0, 0.0, 0.0),
                "l_thigh": (-28.0, -18.0, 0.0), "l_shin": (72.0, 0.0, 0.0),
                "r_thigh": (-20.0,  18.0, 0.0), "r_shin": (58.0, 0.0, 0.0),
                "root_scale": (1.0, 1.0, 0.85),
                "root_loc": (0.0, 0.08, 0.0),
            },
            {  # F5: Collapsed motionless bone pile & flat gear on Z=0
                "pelvis": (-90.0, 26.0, -16.0), "chest": ( 8.0, 4.0, 0.0), "head": (28.0, 22.0, 22.0),
                "r_upper": (  6.0, 12.0, 36.0), "r_lower": ( 32.0, 0.0, 24.0),
                "l_upper": ( 26.0, -66.0, -18.0), "l_lower": (-26.0, 0.0, 0.0),
                "l_thigh": (-24.0, -20.0, 0.0), "l_shin": (68.0, 0.0, 0.0),
                "r_thigh": (-18.0,  20.0, 0.0), "r_shin": (54.0, 0.0, 0.0),
                "root_scale": (1.02, 1.02, 0.72),
                "root_loc": (0.0, 0.08, 0.0),
            },
        ]
        return frames[i], "snap_zero"

    if kind in ("shade", "lich"):
        # Dissipate & sink cleanly down onto Z=0 into fading violet wisps & collapsed dark hood/robes!
        frames = [
            {  # F0: Spectral shriek, flaring arms up
                "pelvis": (-14.0, 0.0, 0.0), "chest": (-20.0, 0.0, 10.0), "head": (-22.0, 0.0, -10.0),
                "l_upper": (-64.0, -34.0, 0.0), "l_lower": (-22.0, 0.0, 0.0),
                "r_upper": (-64.0,  34.0, 0.0), "r_lower": (-22.0, 0.0, 0.0),
                "tail_mid": (14.0, 12.0, 18.0), "tail_tip": (20.0, -16.0, 28.0),
                "hover_delta": 0.05,
            },
            {  # F1: Losing levitation, twisting downward
                "pelvis": (14.0, 10.0, 22.0), "chest": (22.0, -8.0, 26.0), "head": (24.0, 12.0, -14.0),
                "l_upper": (-32.0, -44.0, 14.0), "l_lower": (-18.0, 0.0, 0.0),
                "r_upper": (-32.0,  44.0, -14.0), "r_lower": (-18.0, 0.0, 0.0),
                "tail_mid": (28.0, -18.0, 34.0), "tail_tip": (34.0, 22.0, 44.0),
                "hover_delta": -0.06, "root_scale": (1.02, 1.02, 0.90),
            },
            {  # F2: Sinking rapidly, cloak crumpling
                "pelvis": (34.0, 16.0, 36.0), "chest": (32.0, -10.0, 32.0), "head": (30.0, 14.0, -16.0),
                "l_upper": ( 10.0, -56.0, 24.0), "l_lower": (-24.0, 0.0, 0.0),
                "r_upper": ( 10.0,  56.0, -24.0), "r_lower": (-24.0, 0.0, 0.0),
                "tail_mid": (42.0, 24.0, 46.0), "tail_tip": (48.0, -26.0, 56.0),
                "hover_delta": -0.14, "root_scale": (1.06, 1.06, 0.72),
            },
            {  # F3: Touching Z=0, collapsing into dark robes & wisps
                "pelvis": (58.0, 18.0, 46.0), "chest": (28.0, -8.0, 28.0), "head": (26.0, 10.0, 0.0),
                "l_upper": ( 26.0, -64.0, 28.0), "l_lower": (-30.0, 0.0, 0.0),
                "r_upper": ( 26.0,  64.0, -28.0), "r_lower": (-30.0, 0.0, 0.0),
                "tail_mid": (58.0, -28.0, 54.0), "tail_tip": (64.0, 30.0, 64.0),
                "root_scale": (1.10, 1.10, 0.50),
            },
            {  # F4: Flattening into fading violet mist puddle on Z=0
                "pelvis": (76.0, 16.0, 54.0), "chest": (18.0, 0.0, 20.0), "head": (18.0, 0.0, 0.0),
                "l_upper": ( 34.0, -70.0, 32.0), "l_lower": (-32.0, 0.0, 0.0),
                "r_upper": ( 34.0,  70.0, -32.0), "r_lower": (-32.0, 0.0, 0.0),
                "tail_mid": (68.0, 20.0, 60.0), "tail_tip": (74.0, -24.0, 70.0),
                "root_scale": (1.12, 1.12, 0.30),
            },
            {  # F5: Dissipated flat violet wisp & empty hood remnants on Z=0
                "pelvis": (84.0, 14.0, 60.0), "chest": (10.0, 0.0, 14.0), "head": (12.0, 0.0, 0.0),
                "l_upper": ( 40.0, -76.0, 36.0), "l_lower": (-34.0, 0.0, 0.0),
                "r_upper": ( 40.0,  76.0, -36.0), "r_lower": (-34.0, 0.0, 0.0),
                "tail_mid": (74.0, -18.0, 66.0), "tail_tip": (80.0, 20.0, 76.0),
                "root_scale": (1.05, 1.05, 0.16),
            },
        ]
        return frames[i], "hover" if i < 3 else "snap_zero"

    # zombie: heavy shambling slump face-down/sideways onto Z=0!
    frames = [
        {  # F0: Heavy jolt, hunching over
            "pelvis": (14.0, -6.0, 8.0), "chest": (20.0, -6.0, 10.0), "head": (22.0, 8.0, -10.0),
            "l_upper": (-22.0, -18.0, 0.0), "l_lower": (-14.0, 0.0, 0.0),
            "r_upper": (-18.0,  18.0, 0.0), "r_lower": (-12.0, 0.0, 0.0),
            "l_thigh": (-20.0, 0.0, 0.0), "l_shin": (28.0, 0.0, 0.0),
            "r_thigh": (-12.0, 0.0, 0.0), "r_shin": (20.0, 0.0, 0.0),
            "root_loc": (0.0, -0.04, 0.0),
        },
        {  # F1: Knees give out, pitching forward-left
            "pelvis": (32.0, -16.0, 14.0), "chest": (26.0, -12.0, 12.0), "head": (24.0, 10.0, -12.0),
            "l_upper": (-36.0, -28.0, 10.0), "l_lower": (-16.0, 0.0, 0.0),
            "r_upper": (-28.0,  28.0, -10.0), "r_lower": (-14.0, 0.0, 0.0),
            "l_thigh": (-44.0, -8.0, 0.0), "l_shin": (74.0, 0.0, 0.0),
            "r_thigh": (-34.0,  8.0, 0.0), "r_shin": (62.0, 0.0, 0.0),
            "root_loc": (0.0, -0.08, 0.0),
        },
        {  # F2: Toppling forward-sideways
            "pelvis": (56.0, -28.0, 18.0), "chest": (22.0, -14.0, 10.0), "head": (18.0, 12.0, -14.0),
            "l_upper": (-48.0, -40.0, 18.0), "l_lower": (-14.0, 0.0, 0.0),
            "r_upper": (-36.0,  42.0, -14.0), "r_lower": (-14.0, 0.0, 0.0),
            "l_thigh": (-48.0, -12.0, 0.0), "l_shin": (80.0, 0.0, 0.0),
            "r_thigh": (-32.0,  12.0, 0.0), "r_shin": (66.0, 0.0, 0.0),
            "root_loc": (0.0, -0.10, 0.0),
        },
        {  # F3: Impacting Z=0 face-down/sideways with arms splaying flat along floor
            "pelvis": (78.0, -34.0, 20.0), "chest": (12.0, -10.0, 6.0), "head": (-8.0, 16.0, -22.0),
            "l_upper": ( 14.0, -62.0, 16.0), "l_lower": ( 14.0, 0.0, 0.0),
            "r_upper": ( 16.0,  62.0, -16.0), "r_lower": ( 14.0, 0.0, 0.0),
            "l_thigh": (-34.0, -14.0, 0.0), "l_shin": (66.0, 0.0, 0.0),
            "r_thigh": (-18.0,  14.0, 0.0), "r_shin": (48.0, 0.0, 0.0),
            "root_loc": (0.0, -0.10, 0.0),
        },
        {  # F4: Slumping flat onto Z=0
            "pelvis": (86.0, -32.0, 18.0), "chest": ( 4.0, -6.0, 4.0), "head": (-16.0, 20.0, -26.0),
            "l_upper": ( 20.0, -70.0, 18.0), "l_lower": ( 22.0, 0.0, 0.0),
            "r_upper": ( 20.0,  70.0, -18.0), "r_lower": ( 22.0, 0.0, 0.0),
            "l_thigh": (-24.0, -16.0, 0.0), "l_shin": (52.0, 0.0, 0.0),
            "r_thigh": (-12.0,  16.0, 0.0), "r_shin": (36.0, 0.0, 0.0),
            "root_scale": (1.0, 1.0, 0.85),
            "root_loc": (0.0, -0.09, 0.0),
        },
        {  # F5: Motionless fallen corpse completely flat on Z=0
            "pelvis": (89.0, -30.0, 18.0), "chest": ( 2.0, -4.0, 2.0), "head": (-18.0, 22.0, -28.0),
            "l_upper": ( 24.0, -74.0, 20.0), "l_lower": ( 26.0, 0.0, 0.0),
            "r_upper": ( 24.0,  74.0, -20.0), "r_lower": ( 26.0, 0.0, 0.0),
            "l_thigh": (-20.0, -16.0, 0.0), "l_shin": (46.0, 0.0, 0.0),
            "r_thigh": (-10.0,  16.0, 0.0), "r_shin": (32.0, 0.0, 0.0),
            "root_scale": (1.0, 1.0, 0.78),
            "root_loc": (0.0, -0.09, 0.0),
        },
    ]
    return frames[i], "snap_zero"


def get_humanoid_pose(kind: str, anim: str, frame: int) -> tuple[dict, str]:
    """Return `(pose_dict, ground_mode)` for `(kind, anim, frame)`."""
    if anim == "stance":
        return _stance_pose(kind, frame % 4)
    if anim == "run":
        return _run_pose(kind, frame % 8)
    if anim in ("swing", "shoot"):
        return _swing_pose(kind, frame % 4)
    if anim == "block":
        return _block_pose(kind, frame % 2)
    if anim == "die":
        return _die_pose(kind, min(max(frame, 0), 5))
    return {}, "hover" if kind in ("shade", "lich") else "snap_zero"
