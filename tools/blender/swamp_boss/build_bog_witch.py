"""Swamp Dungeon Boss — THE BOG WITCH v2 (3x Scale A 2.0 Ultra-Fine Procedural Voxel Model).

From-scratch redesign combining:
  - Primary silhouette, anatomy & proportions from `reference_art/enemies/swamp/swamp_sorceress_concepts.jpg`
    (*2. The Swamp Sorceress* & *4. The Fang of the Bog*): tall, gaunt, lanky female swamp witch
    striding out of shallow bog mire with exposed bony leg & bare muddy feet, parted shredded skirt
    strips with abundant negative space, narrow waist cinched by a 3-skull trophy belt, exposed gaunt
    shoulders with a single right-shoulder skull, long wet stringy dark-charcoal hair, lacy thorny
    deadwood-and-3-skull crown, tall crooked branch staff topped with an open woven dreamcatcher
    hoop & 2 dangling skulls, and an upturned left casting hand draped in dripping tattered sleeve
    curtains & dangling bone-beads.
  - Back cloak sweep & bog witch presence from `reference_art/enemies/swamp/swamp_boss_concepts.jpg`.
  - Mandatory stark, wispy, silk-thin BLACK & WHITE arcane magic replacing the green glow.

Scale Contract (3x Normal Swamp Enemy `lich` = 1.70u, Hero V6 = 1.65u):
  - VOX_SIZE = 0.013 world units / voxel (~76.92 voxels / world unit)
  - Target total height: ~5.00u (~384-386 voxels tall, Z = 0..385v)
    * At KIT_ART_SCALE=2 (RZ = 78.38 px/u), 1 voxel = ~1.02 sheet px (~0.5 phone px) -> ZERO blockiness!
  - Width: ~3.75-3.95u across open dreamcatcher staff hoop and outstretched casting hand.
  - Depth: ~1.85-2.20u from stepping bare foot to trailing back cloak hem.

Canonical Coordinate Contract (1 unit = 1 voxel):
  - -Y: front facing viewer (SE camera in IdleRealm looks at -Y head-on)
  - +Y: back
  - +X: Bog Witch's anatomical left (viewer's right — raised casting hand & stepping leg)
  - -X: Bog Witch's anatomical right (viewer's left — crooked dreamcatcher staff & shoulder skull)
  - +Z: up (Z = 0 ground plane)

All anatomical components carry distinct `PART_*` IDs on `canvas.part` for clean Tier 2 rigging.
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

from hero_v6.sdf_core import (
    VoxelCanvas,
    MAT_EMPTY,
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_STEEL,
    MAT_GOLD,
    MAT_EMISSIVE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_box,
    sd_rounded_box,
    face_neighbor_count,
    box_sum_3d,
    gaussian_smooth_3d,
)
from meadow_neon_v2.animals.voxel_sculpt import (
    value_noise_3d,
    palette_lookup,
)
from meadow_undead.humanoids.undead_common import (
    mottled_fill,
)

# -----------------------------------------------------------------------------
# Scale, Material Aliases, and Rig-Ready Anatomical Part IDs
# -----------------------------------------------------------------------------

VOX_SIZE = 0.013

# Semantic Material Aliases (mapped cleanly onto HeroV6 Principled BSDF materials)
MAT_MUD_WET = MAT_EYE          # Glistening dark wet bog mire puddles (roughness 0.15, coat 0.35)
MAT_BARK = MAT_LEATHER         # Gnarled swamp bark, dark leather straps, wet roots (roughness 0.60)
MAT_RAG = MAT_CLOTH            # Rotting matte dark-umber shredded rags & trailing cloak (roughness 0.85)
MAT_MOSS = MAT_CLOTH           # Sickly wet olive-ochre bog moss & algae drapes (roughness 0.85)
MAT_HAG_SKIN = MAT_SKIN        # Weathered ashen corpse-grey/olive witch skin (subtle matte SSS)
MAT_BONE = MAT_LEATHER         # Grimy bleached skulls, teeth, bone-beads (roughness 0.60, crisp highlights)
MAT_WET_HAIR = MAT_HAIR        # Wet stringy dark-charcoal/grey-streaked matted hair (slight sheen)
MAT_VOID_INK = MAT_CLOTH       # Pitch-black non-emissive obsidian void-smoke wisps (roughness 0.85)
MAT_WHITE_MAGIC = MAT_EMISSIVE # Luminous pure lunar-white hex fire, core orb, eyes & sparks

# Logical Anatomical Part IDs (for Tier 2 armature skinning & targeted shading)
PART_GROUND_DEBRIS = 1
PART_LEG_L = 2
PART_LEG_R = 3
PART_PELVIS_SKIRT = 4
PART_TORSO = 5
PART_SKULL_TROPHIES = 6
PART_CLOAK_BACK = 7
PART_HEAD_HAIR = 8
PART_EYES = 9
PART_CROWN = 10
PART_ARM_R_UPPER = 11
PART_ARM_R_LOWER = 12
PART_ARM_L_UPPER = 13
PART_ARM_L_LOWER = 14
PART_TATTERS_R = 15
PART_TATTERS_L = 16
PART_STAFF = 17
PART_MAGIC_STAFF = 18
PART_MAGIC_HAND = 19
PART_MAGIC_GROUND = 20

# -----------------------------------------------------------------------------
# Grounded Rotting Swamp Palette (Rich, Grungy, NO Purple) + Stark B&W Magic
# -----------------------------------------------------------------------------

# Glistening dark mire mud & swamp roots
MUD_MIRE_PAL = ["#12100d", "#1b1713", "#26201a", "#332a21"]
MUD_WET_PAL = ["#0e0c0a", "#171410", "#211c16", "#2c251d"]
BARK_DARK_PAL = ["#1c150f", "#291f16", "#33271c", "#443425", "#564230"]
TWIG_CROWN_PAL = ["#211912", "#33271c", "#463728", "#5b4835", "#705a43"]

# Rotting dark umber / charcoal-brown shredded rags & weathered bodice leather
RAG_UMBER_PAL = ["#1c1713", "#2c241d", "#3d3328", "#4d4133", "#5e5040"]
RAG_DEEP_PAL = ["#15120f", "#221c17", "#302821", "#3f352b"]
LEATHER_WRAP_PAL = ["#231912", "#34251a", "#473324", "#59412e"]

# Sickly muted olive-ochre wet moss & swamp algae streaks
MOSS_OLIVE_PAL = ["#252915", "#353a1d", "#4b5028", "#5e6433", "#73793f"]
MOSS_DARK_PAL = ["#1a1e10", "#292e17", "#3a4021", "#4b512a"]

# Weathered ashen corpse-grey/olive-tinted hag skin (brighter pale ashen face for crisp focal contrast!)
SKIN_HAG_PAL = ["#3d3a33", "#48453c", "#58544a", "#666156", "#787266"]
SKIN_FACE_PAL = ["#58544b", "#6b665c", "#7e796d", "#928c7f", "#a8a193"]
SKIN_MUDDY_PAL = ["#24201b", "#312c25", "#413b32", "#514a40"]

# Grimy bleached bone & weathered skulls
BONE_SKULL_PAL = ["#6b6250", "#8c816a", "#a3987f", "#b8ad94", "#cec4ac"]
BONE_AGED_PAL = ["#524a3b", "#6e6451", "#8c816a", "#a69b82"]

# Long wet stringy dark-charcoal hair with filthy grey streaks
HAIR_CHARCOAL_PAL = ["#131312", "#1d1c1b", "#292826", "#383633"]
HAIR_GREY_STREAK_PAL = ["#3a3936", "#504e49", "#696660", "#827f77"]

# Pitch-dark shadow cavity interior
VOID_CAVITY_HEX = "#080707"

# Stark Monochrome Black & White Arcane Magic (linear RGB <= 1.0!)
VOID_BLACK_LIN = np.array([0.010, 0.010, 0.014], dtype=np.float32)
VOID_CHAR_LIN = np.array([0.020, 0.020, 0.025], dtype=np.float32)
WHITE_CORE_LIN = np.array([0.96, 0.98, 1.00], dtype=np.float32)
WHITE_MID_LIN = np.array([0.84, 0.88, 0.95], dtype=np.float32)
WHITE_HALO_LIN = np.array([0.64, 0.69, 0.78], dtype=np.float32)
EYE_CORE_LIN = np.array([0.98, 0.99, 1.00], dtype=np.float32)
EYE_OUTER_LIN = np.array([0.82, 0.89, 1.00], dtype=np.float32)


# -----------------------------------------------------------------------------
# Smooth Organic Micro-Voxel Sculpting Primitives (Anti-Blocky!)
# -----------------------------------------------------------------------------

def _sample_polyline(pts: list[tuple[float, float, float]], radii: list[float], n_sub: int):
    """Smooth Catmull-Rom / quadratic subdivision of a 3D polyline and radius list."""
    arr = np.asarray(pts, dtype=np.float32)
    r_arr = np.asarray(radii, dtype=np.float32)
    m = len(arr)
    if m < 2:
        return arr, r_arr
    if m == 2:
        ts = np.linspace(0.0, 1.0, n_sub + 1, dtype=np.float32)
        p_out = arr[0][None, :] * (1.0 - ts[:, None]) + arr[1][None, :] * ts[:, None]
        r_out = r_arr[0] * (1.0 - ts) + r_arr[1] * ts
        return p_out, r_out

    # Catmull-Rom spline with phantom endpoints for silky organic curvature
    ext = np.vstack([2.0 * arr[0] - arr[1], arr, 2.0 * arr[-1] - arr[-2]])
    out_p = []
    out_r = []
    for k in range(n_sub + 1):
        u = (k / float(n_sub)) * (m - 1)
        seg = min(int(math.floor(u)), m - 2)
        t = u - seg
        t2 = t * t
        t3 = t2 * t
        p0, p1, p2, p3 = ext[seg], ext[seg + 1], ext[seg + 2], ext[seg + 3]
        p = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        r = float(r_arr[seg]) * (1.0 - t) + float(r_arr[seg + 1]) * t
        out_p.append(p)
        out_r.append(r)
    return np.asarray(out_p, dtype=np.float32), np.asarray(out_r, dtype=np.float32)


def _add_organic_spline(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    radii: list[float],
    pal: list[str],
    mat: int = MAT_BARK,
    part: int = PART_STAFF,
    seed: int = 100,
    noise_amp: float = 0.55,
    noise_scale: tuple[float, float, float] = (3.2, 3.2, 4.5),
    smin_k: float = 0.9,
    subdiv: int = 4,
    z_floor: float | None = None,
    moss_cap: bool = False,
    moss_thresh: float = 0.48,
    overwrite: bool = True,
):
    """Sculpt a smooth, organic curved branch, limb, twig, cord, or hair strand along Catmull-Rom spline."""
    n_sub = max(4, (len(pts) - 1) * subdiv)
    sp, sr = _sample_polyline(pts, radii, n_sub)
    rmax = float(sr.max()) + noise_amp + 2.2
    lo = sp.min(axis=0) - rmax
    hi = sp.max(axis=0) + rmax
    if z_floor is not None:
        lo[2] = max(lo[2], z_floor)
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    shape = np.broadcast_shapes(x.shape, y.shape, z.shape)
    d = np.full(shape, np.float32(1e4), dtype=np.float32)
    for k in range(len(sp) - 1):
        a, b = sp[k], sp[k + 1]
        seg = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], sr[k], sr[k + 1])
        d = smin(d, seg, k=smin_k) if smin_k > 0.0 else np.minimum(d, seg)

    if noise_amp > 1e-4:
        n1 = value_noise_3d(x, y, z, scale=noise_scale, seed=seed) - np.float32(0.5)
        n2 = value_noise_3d(
            x, y, z,
            scale=(noise_scale[0] * 0.48, noise_scale[1] * 0.48, noise_scale[2] * 0.48),
            seed=seed + 37,
        ) - np.float32(0.5)
        d = d + (n1 * np.float32(0.70) + n2 * np.float32(0.30)) * np.float32(noise_amp * 2.0)

    mask = d <= np.float32(0.0)
    if z_floor is not None:
        mask = mask & (z >= np.float32(z_floor))

    mottled_fill(
        canvas, sl, x, y, z, mask, pal,
        mat=mat, part=part, scale=(3.4, 3.4, 4.6), seed=seed + 11, overwrite=overwrite,
    )

    if moss_cap and np.any(mask):
        n_m = value_noise_3d(x, y, z, scale=(4.5, 4.5, 4.5), seed=seed + 71)
        m_pad = np.pad(mask, ((0, 0), (0, 0), (0, 1)), mode="constant", constant_values=False)
        top_skin = mask & (~m_pad[:, :, 1:])
        moss_m = top_skin & (n_m > np.float32(moss_thresh))
        mottled_fill(
            canvas, sl, x, y, z, moss_m, MOSS_OLIVE_PAL,
            mat=MAT_MOSS, part=part, scale=(3.0, 3.0, 3.0), seed=seed + 83, overwrite=True,
        )


def _add_tattered_cloth_strip(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    w_top: float,
    w_bot: float,
    thick: float = 2.4,
    yaw_deg: float = 0.0,
    pal: list[str] = RAG_UMBER_PAL,
    moss_frac: float = 0.35,
    fray_holes: float = 0.34,
    mat: int = MAT_RAG,
    part: int = PART_PELVIS_SKIRT,
    seed: int = 200,
    z_floor: float = 0.0,
    overwrite: bool = True,
):
    """Sculpt a razor-thin, undulating, frayed hanging cloth strip/ribbon with torn bottom tip & moss streaks.

    Width runs perpendicular to the strip's normal (oriented by `yaw_deg` around Z); thickness stays
    crisp (`2.0..3.6v`) so strips read as genuine fluttering shredded fabric with open air between them.
    """
    n_sub = max(8, (len(pts) - 1) * 5)
    sp, _ = _sample_polyline(pts, [1.0] * len(pts), n_sub)
    yr = math.radians(yaw_deg)
    # Normal faces outward (-Y rotated by yaw); width axis runs perpendicular in XY
    nx_u, ny_u = -math.sin(yr), -math.cos(yr)
    wx_u, wy_u = math.cos(yr), -math.sin(yr)

    wmax = max(w_top, w_bot) + thick + 4.5
    lo = sp.min(axis=0) - wmax
    hi = sp.max(axis=0) + wmax
    lo[2] = max(lo[2], z_floor)
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    shape = np.broadcast_shapes(x.shape, y.shape, z.shape)
    d = np.full(shape, np.float32(1e4), dtype=np.float32)
    t_closest = np.zeros(shape, dtype=np.float32)

    # Sweep thin elliptic-ribbon capsules along the spline (flat in normal dir, wide in tangent dir)
    half_th = max(0.85, thick * 0.5)
    for k in range(len(sp) - 1):
        f0 = k / float(len(sp) - 1)
        f1 = (k + 1) / float(len(sp) - 1)
        a, b = sp[k], sp[k + 1]
        ab = b - a
        ab_len2 = max(float(np.dot(ab, ab)), 1e-6)

        px = x - np.float32(a[0])
        py = y - np.float32(a[1])
        pz = z - np.float32(a[2])
        proj = np.clip(
            (px * np.float32(ab[0]) + py * np.float32(ab[1]) + pz * np.float32(ab[2])) * np.float32(1.0 / ab_len2),
            np.float32(0.0),
            np.float32(1.0),
        )
        rx = px - proj * np.float32(ab[0])
        ry = py - proj * np.float32(ab[1])
        rz = pz - proj * np.float32(ab[2])

        frac = np.float32(f0) + proj * np.float32(f1 - f0)
        # Organic tapering + slight fluttering wave along width
        half_w = (np.float32(w_top) * (np.float32(1.0) - frac) + np.float32(w_bot) * frac) * np.float32(0.5)
        # Project residual onto width axis (w_coord) and normal axis (n_coord)
        w_coord = rx * np.float32(wx_u) + ry * np.float32(wy_u)
        n_coord = rx * np.float32(nx_u) + ry * np.float32(ny_u)
        # Subtle longitudinal pleat/ripple across width
        pleat = np.sin(w_coord * np.float32(0.32) + frac * np.float32(4.2) + np.float32(seed * 0.3)) * np.float32(1.1)
        n_shift = n_coord - pleat

        # Elliptic-box cross section: thin along n_shift, broad along w_coord, smooth at ends
        dx_w = np.maximum(np.abs(w_coord) - np.maximum(half_w - np.float32(half_th), np.float32(0.2)), np.float32(0.0))
        seg_d = np.sqrt(dx_w * dx_w + n_shift * n_shift + rz * rz) - np.float32(half_th)

        better = seg_d < d
        d = np.where(better, seg_d, d)
        t_closest = np.where(better, frac, t_closest)

    # Organic weathered cloth edge & jagged tattered hem fraying near bottom (t_closest > 0.55)
    n_edge = value_noise_3d(x, y, z, scale=(3.0, 3.0, 6.5), seed=seed) - np.float32(0.5)
    n_hole = value_noise_3d(x, y, z, scale=(2.6, 2.6, 4.8), seed=seed + 41)
    n_strip = value_noise_3d(x, y, z, scale=(2.2, 2.2, 11.0), seed=seed + 73)

    d_rag = d + n_edge * np.float32(1.35)
    mask = (d_rag <= np.float32(0.0)) & (z >= np.float32(z_floor))

    # Carve jagged tears and moth-eaten gaps especially along bottom 45% of strip
    fray_zone = np.clip((t_closest - np.float32(0.48)) * np.float32(1.9), np.float32(0.0), np.float32(1.0))
    hole_cut = n_hole < (np.float32(fray_holes * 0.45) + fray_zone * np.float32(fray_holes))
    # Jagged vertical split near very bottom tip
    tip_cut = (t_closest > np.float32(0.84)) & (n_strip < np.float32(0.46))
    mask = mask & (~hole_cut) & (~tip_cut)

    if not np.any(mask):
        return

    # Paint rotting dark umber cloth with dark mire grime near bottom
    mottled_fill(
        canvas, sl, x, y, z, mask, pal,
        mat=mat, part=part, scale=(3.2, 3.2, 7.0), seed=seed + 13,
        z_grad=0.004, z_ref=110.0, overwrite=overwrite,
    )

    # Sickly wet olive-ochre swamp moss & algae streaks clinging along cloth folds
    if moss_frac > 0.01:
        n_m = value_noise_3d(x, y, z, scale=(3.4, 3.4, 9.0), seed=seed + 97)
        moss_m = mask & (n_m > np.float32(1.0 - moss_frac))
        mottled_fill(
            canvas, sl, x, y, z, moss_m, MOSS_OLIVE_PAL,
            mat=MAT_MOSS, part=part, scale=(2.8, 2.8, 6.0), seed=seed + 109, overwrite=True,
        )


def _add_detailed_skull(
    canvas: VoxelCanvas,
    cx: float, cy: float, cz: float,
    scale: float = 1.2,
    pitch_deg: float = 0.0,
    yaw_deg: float = 0.0,
    roll_deg: float = 0.0,
    jaw_open: float = 0.25,
    with_jaw: bool = True,
    pal: list[str] = BONE_SKULL_PAL,
    mat: int = MAT_BONE,
    moss_top: bool = False,
    part: int = PART_SKULL_TROPHIES,
    seed: int = 300,
    z_floor: float | None = None,
):
    """Sculpt a razor-crisp weathered human skull with deep sockets, zygomatic arches, nose & teeth."""
    r_pad = 15.0 * scale
    zmin = cz - r_pad if z_floor is None else max(cz - r_pad, z_floor)
    sl, x, y, z = canvas.bbox_slice(
        cx - r_pad, cx + r_pad,
        cy - r_pad, cy + r_pad,
        zmin, cz + r_pad,
        pad=1.5,
    )
    if sl is None:
        return

    dx = x - np.float32(cx)
    dy = y - np.float32(cy)
    dz = z - np.float32(cz)

    if abs(yaw_deg) > 1e-3:
        yr = math.radians(-yaw_deg)
        c0, s0 = np.float32(math.cos(yr)), np.float32(math.sin(yr))
        dx, dy = dx * c0 - dy * s0, dx * s0 + dy * c0
    if abs(pitch_deg) > 1e-3:
        pr = math.radians(-pitch_deg)
        c0, s0 = np.float32(math.cos(pr)), np.float32(math.sin(pr))
        dy, dz = dy * c0 - dz * s0, dy * s0 + dz * c0
    if abs(roll_deg) > 1e-3:
        rr = math.radians(-roll_deg)
        c0, s0 = np.float32(math.cos(rr)), np.float32(math.sin(rr))
        dx, dz = dx * c0 + dz * s0, -dx * s0 + dz * c0

    inv_s = np.float32(1.0 / scale)
    lx, ly, lz = dx * inv_s, dy * inv_s, dz * inv_s

    d_cran = sd_ellipsoid(lx, ly, lz, 0.0, 0.8, 3.0, 7.5, 8.5, 7.3)
    d_brow = sd_rounded_box(lx, ly, lz, 0.0, -5.7, 2.6, 6.4, 2.2, 1.45, r=0.8)
    d_cheek_l = sd_ellipsoid(lx, ly, lz,  5.5, -4.3, -1.5, 2.8, 3.3, 2.4)
    d_cheek_r = sd_ellipsoid(lx, ly, lz, -5.5, -4.3, -1.5, 2.8, 3.3, 2.4)
    d_maxilla = sd_rounded_box(lx, ly, lz, 0.0, -5.2, -3.9, 4.2, 3.1, 2.1, r=0.8)

    d_skull = smin(d_cran, d_brow, k=1.2)
    d_skull = smin(d_skull, np.minimum(d_cheek_l, d_cheek_r), k=1.1)
    d_skull = smin(d_skull, d_maxilla, k=0.9)

    jz = -7.4 - jaw_open * 2.1
    jy = -4.2 - jaw_open * 0.45
    if with_jaw:
        d_chin = sd_rounded_box(lx, ly, lz, 0.0, jy, jz, 3.5, 2.7, 1.5, r=0.75)
        d_ram_l = sd_capsule(lx, ly, lz,  4.0, -2.5, jz + 0.5,  5.3, 0.3, -2.3, 1.35)
        d_ram_r = sd_capsule(lx, ly, lz, -4.0, -2.5, jz + 0.5, -5.3, 0.3, -2.3, 1.35)
        d_jaw = smin(d_chin, np.minimum(d_ram_l, d_ram_r), k=0.8)
        d_skull = smin(d_skull, d_jaw, k=0.7)

    n_cr = value_noise_3d(lx, ly, lz, scale=(3.4, 3.4, 3.4), seed=seed) - np.float32(0.5)
    d_skull = d_skull + n_cr * np.float32(0.55)

    c_temp = np.minimum(
        sd_ellipsoid(lx, ly, lz,  7.1, -1.4, 1.6, 1.9, 3.0, 2.7),
        sd_ellipsoid(lx, ly, lz, -7.1, -1.4, 1.6, 1.9, 3.0, 2.7),
    )
    d_skull = np.maximum(d_skull, -c_temp)

    c_eyes = np.minimum(
        sd_ellipsoid(lx, ly, lz,  3.05, -6.4, 0.05, 2.4, 3.7, 2.3),
        sd_ellipsoid(lx, ly, lz, -3.05, -6.4, 0.05, 2.4, 3.7, 2.3),
    )
    c_nose = sd_ellipsoid(lx, ly, lz, 0.0, -7.2, -2.35, 1.25, 2.8, 1.7)
    gap_z = -5.65 - jaw_open * 1.1
    gap_h = 0.8 + jaw_open * 1.3
    c_mouth = sd_box(lx, ly, lz, 0.0, -6.5, gap_z, 3.5, 3.3, gap_h)
    c_sub = np.minimum(
        sd_ellipsoid(lx, ly, lz,  4.7, -4.4, -5.1, 2.2, 2.3, 2.0),
        sd_ellipsoid(lx, ly, lz, -4.7, -4.4, -5.1, 2.2, 2.3, 2.0),
    )
    carve = np.minimum(np.minimum(c_eyes, c_nose), np.minimum(c_mouth, c_sub))
    bone_m = (d_skull <= np.float32(0.0)) & (carve > np.float32(0.0))

    v_eye_l = sd_ellipsoid(lx, ly, lz,  3.05, -3.8, 0.05, 2.3, 2.2, 2.2) <= 0.0
    v_eye_r = sd_ellipsoid(lx, ly, lz, -3.05, -3.8, 0.05, 2.3, 2.2, 2.2) <= 0.0
    v_nose = sd_ellipsoid(lx, ly, lz, 0.0, -4.8, -2.35, 1.2, 1.7, 1.6) <= 0.0
    v_mouth = (sd_box(lx, ly, lz, 0.0, -3.8, gap_z, 3.4, 2.1, gap_h + 0.5) <= 0.0) if with_jaw else False
    void_m = v_eye_l | v_eye_r | v_nose | v_mouth

    if z_floor is not None:
        zf = z >= np.float32(z_floor)
        bone_m = bone_m & zf
        void_m = void_m & zf

    canvas.fill_mask(sl, void_m, color=hex_to_lin(VOID_CAVITY_HEX), mat=MAT_RAG, part=part)
    mottled_fill(canvas, sl, x, y, z, bone_m, pal, mat=mat, part=part, scale=(3.0, 3.0, 3.0), seed=seed)

    # Fine bony teeth
    tooth_col = hex_to_lin(pal[-1])
    xs_teeth = (-2.4, -0.8, 0.8, 2.4)
    for tx in xs_teeth:
        t_up = sd_box(lx, ly, lz, tx, -7.1, -5.15, 0.42, 0.8, 0.72) <= 0.0
        if z_floor is not None:
            t_up = t_up & (z >= np.float32(z_floor))
        canvas.fill_mask(sl, t_up, color=tooth_col, mat=mat, part=part)
        if with_jaw:
            t_lo = sd_box(lx, ly, lz, tx, -6.8 - jaw_open * 0.4, jz + 1.3, 0.40, 0.72, 0.62) <= 0.0
            if z_floor is not None:
                t_lo = t_lo & (z >= np.float32(z_floor))
            canvas.fill_mask(sl, t_lo, color=tooth_col, mat=mat, part=part)

    if moss_top:
        n_m = value_noise_3d(lx, ly, lz, scale=(2.8, 2.8, 2.8), seed=seed + 53)
        moss_m = bone_m & (lz > np.float32(5.0)) & (n_m > np.float32(0.44))
        mottled_fill(canvas, sl, x, y, z, moss_m, MOSS_OLIVE_PAL, mat=MAT_MOSS, part=part, scale=(2.6, 2.6, 2.6), seed=seed + 61)


def _add_bone_bead_chain(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    n_beads: int = 6,
    bead_r: float = 1.9,
    cord_r: float = 0.85,
    part: int = PART_TATTERS_L,
    seed: int = 500,
):
    """Hang a delicate dark sinew cord threaded with small bleached bone beads."""
    _add_organic_spline(
        canvas, pts, [cord_r] * len(pts), BARK_DARK_PAL,
        mat=MAT_BARK, part=part, seed=seed, noise_amp=0.12, subdiv=3, z_floor=1.0,
    )
    sp, _ = _sample_polyline(pts, [1.0] * len(pts), max(12, n_beads * 3))
    for i in range(1, n_beads + 1):
        idx = min(len(sp) - 1, int(round(i * (len(sp) - 1) / float(n_beads + 0.5))))
        bx, by, bz = float(sp[idx, 0]), float(sp[idx, 1]), float(sp[idx, 2])
        if bz < 2.0:
            continue
        r = bead_r * (1.0 - 0.18 * (i / float(n_beads)))
        sl, x, y, z = canvas.bbox_slice(bx - r - 2, bx + r + 2, by - r - 2, by + r + 2, bz - r * 1.4 - 2, bz + r * 1.4 + 2)
        if sl is None:
            continue
        m = sd_ellipsoid(x, y, z, bx, by, bz, r * 0.92, r * 0.92, r * 1.25) <= np.float32(0.0)
        mottled_fill(canvas, sl, x, y, z, m, BONE_SKULL_PAL, mat=MAT_BONE, part=part, scale=(2.0, 2.0, 2.0), seed=seed + i * 7)


def _add_moss_drip(
    canvas: VoxelCanvas,
    top: tuple[float, float, float],
    length: float,
    r_top: float = 1.8,
    r_bot: float = 0.65,
    sway_x: float = 0.0,
    sway_y: float = 0.0,
    part: int = PART_TATTERS_L,
    seed: int = 600,
    pal: list[str] = MOSS_OLIVE_PAL,
):
    """Hang a thin dripping wet olive-ochre swamp moss curtain tendril vertically downward."""
    tx, ty, tz = top
    pts = [
        (tx, ty, tz + 0.6),
        (tx + sway_x * 0.3 + math.sin(seed * 1.3) * 1.4, ty + sway_y * 0.3 + math.cos(seed * 0.9) * 1.0, tz - length * 0.34),
        (tx + sway_x * 0.7 - math.cos(seed * 1.7) * 1.5, ty + sway_y * 0.7 + math.sin(seed * 1.1) * 1.2, tz - length * 0.68),
        (tx + sway_x, ty + sway_y, tz - length),
    ]
    _add_organic_spline(
        canvas, pts, [r_top, r_top * 0.85, r_top * 0.62, r_bot], pal,
        mat=MAT_MOSS, part=part, seed=seed, noise_amp=0.48,
        noise_scale=(2.2, 2.2, 4.0), smin_k=0.6, subdiv=3, z_floor=0.0,
    )


def _add_wispy_magic_ribbon(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    radii: list[float],
    is_white: bool,
    part: int,
    seed: int = 800,
    wisp_noise: float = 0.55,
    gap_thresh: float = 0.16,
    subdiv: int = 5,
):
    """Sculpt a single silk-thin, organically curling black void-smoke OR pure-white hex-fire wisp."""
    n_sub = max(10, (len(pts) - 1) * subdiv)
    sp, sr = _sample_polyline(pts, radii, n_sub)
    rmax = float(sr.max()) + wisp_noise + 2.5
    lo = sp.min(axis=0) - rmax
    hi = sp.max(axis=0) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    shape = np.broadcast_shapes(x.shape, y.shape, z.shape)
    d = np.full(shape, np.float32(1e4), dtype=np.float32)
    for k in range(len(sp) - 1):
        a, b = sp[k], sp[k + 1]
        seg = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], sr[k], sr[k + 1])
        d = smin(d, seg, k=0.65)

    n1 = value_noise_3d(x, y, z, scale=(2.8, 2.8, 4.2), seed=seed) - np.float32(0.5)
    n_gap = value_noise_3d(x, y, z, scale=(2.4, 2.4, 3.6), seed=seed + 53)
    d_w = d + n1 * np.float32(wisp_noise * 2.0)

    if is_white:
        outer = (d_w <= np.float32(0.35)) & (n_gap > np.float32(gap_thresh))
        core = (d_w <= np.float32(-0.15)) & (n_gap > np.float32(gap_thresh * 0.6))
        canvas.fill_mask(sl, outer & (~core), color=WHITE_MID_LIN, mat=MAT_WHITE_MAGIC, part=part)
        canvas.fill_mask(sl, core, color=WHITE_CORE_LIN, mat=MAT_WHITE_MAGIC, part=part)
    else:
        ink_m = (d_w <= np.float32(0.0)) & (n_gap > np.float32(gap_thresh))
        canvas.fill_mask(sl, ink_m, color=VOID_BLACK_LIN, mat=MAT_VOID_INK, part=part)


def _add_magic_sparks(
    canvas: VoxelCanvas,
    sparks: list[tuple[float, float, float, float, bool]],
    part: int,
):
    """Place tiny crisp 1.0..2.2v floating pure-white arcane sparks and obsidian-black embers."""
    for cx, cy, cz, r, is_white in sparks:
        pad = r + 1.8
        sl, x, y, z = canvas.bbox_slice(cx - pad, cx + pad, cy - pad, cy + pad, cz - pad, cz + pad)
        if sl is None:
            continue
        dx = np.abs(x - np.float32(cx))
        dy = np.abs(y - np.float32(cy))
        dz = np.abs(z - np.float32(cz)) * np.float32(0.72)
        d_oct = dx + dy + dz
        m = d_oct <= np.float32(r)
        if is_white:
            canvas.fill_mask(sl, m, color=WHITE_CORE_LIN, mat=MAT_WHITE_MAGIC, part=part)
        else:
            canvas.fill_mask(sl, m, color=VOID_BLACK_LIN, mat=MAT_VOID_INK, part=part)


# -----------------------------------------------------------------------------
# Zone 1: Shallow Bog Mire Ring, Scattered Roots, Reeds & 4 Bleached Skulls
# -----------------------------------------------------------------------------

def _build_ground_mire_debris(canvas: VoxelCanvas):
    """Low, irregular bog mire ring & scattered skulls/reeds — NO bulky cone mound!"""
    # Shallow wet mire stepping-mud puddles & irregular bog ridges (Z = 0..10v)
    sl, x, y, z = canvas.bbox_slice(-108, 102, -62, 92, 0, 14)
    if sl is not None:
        # Irregular flat-ish stepping mire beneath feet, staff base, and trailing cloak
        r_xy = np.sqrt((x * np.float32(0.92)) ** 2 + ((y - np.float32(8.0)) * np.float32(1.18)) ** 2)
        ang = np.arctan2(y - np.float32(8.0), x)
        lobe = (
            np.float32(78.0)
            + np.cos(ang * np.float32(2.0) - np.float32(0.3)) * np.float32(14.0)
            + np.sin(ang * np.float32(5.0) + np.float32(1.1)) * np.float32(7.5)
            + np.cos(ang * np.float32(8.0)) * np.float32(4.0)
        )
        n1 = value_noise_3d(x, y, z * np.float32(0.5), scale=(11.0, 11.0, 11.0), seed=17) - np.float32(0.5)
        n2 = value_noise_3d(x, y, z, scale=(4.5, 4.5, 4.5), seed=29) - np.float32(0.5)

        rad_n = r_xy / np.maximum(lobe + n1 * np.float32(14.0), np.float32(12.0))
        # Very low profile: max ~6.5v under feet/back cloak, tapering to 1-3v scattered mud islands!
        h_base = np.float32(6.5) * np.clip(np.float32(1.0) - np.power(rad_n, np.float32(2.4)), np.float32(0.0), np.float32(1.0))
        h_surf = h_base + n2 * np.float32(3.6)

        # Break outer ring into organic scattered mire patches & puddles rather than a solid disc
        edge_break = (rad_n < np.float32(0.68)) | (n1 > np.float32(-0.08))
        mud_m = (z >= np.float32(0.0)) & (z <= h_surf) & (rad_n <= np.float32(1.02)) & edge_break

        mottled_fill(
            canvas, sl, x, y, z, mud_m, MUD_MIRE_PAL,
            mat=MAT_BARK, part=PART_GROUND_DEBRIS, scale=(5.0, 5.0, 3.5), seed=23,
        )
        # Glistening wet dark mire surface puddles
        wet_m = mud_m & (z <= np.float32(3.5)) & (z >= h_surf - np.float32(1.6)) & (n1 < np.float32(0.06))
        mottled_fill(
            canvas, sl, x, y, z, wet_m, MUD_WET_PAL,
            mat=MAT_MUD_WET, part=PART_GROUND_DEBRIS, scale=(4.5, 4.5, 3.5), seed=31,
        )
        # Sparse damp olive bog moss patches on higher mud clods
        n_ms = value_noise_3d(x, y, z, scale=(5.0, 5.0, 3.5), seed=43)
        moss_m = mud_m & (z >= np.float32(3.2)) & (z >= h_surf - np.float32(1.8)) & (n_ms > np.float32(0.52))
        mottled_fill(
            canvas, sl, x, y, z, moss_m, MOSS_OLIVE_PAL,
            mat=MAT_MOSS, part=PART_GROUND_DEBRIS, scale=(3.2, 3.2, 3.0), seed=47,
        )

    # Low creeping gnarled swamp roots hugging the mud
    root_paths = [
        [(-96, -12, 2.0), (-74, -22, 6.5), (-52, -16, 4.0), (-30, -4, 2.0)],
        [(-56, -42, 2.0), (-40, -34, 5.5), (-22, -24, 3.0)],
        [( 52, -36, 2.0), ( 68, -22, 5.8), ( 84, -10, 3.2), ( 94,  4, 1.5)],
        [( 34,  48, 2.5), ( 56,  38, 6.2), ( 76,  24, 3.5)],
        [(-64,  38, 2.0), (-48,  46, 5.5), (-24,  52, 3.0)],
    ]
    for idx, rpts in enumerate(root_paths):
        rads = [1.8, 3.1, 2.5, 1.4][:len(rpts)]
        _add_organic_spline(
            canvas, rpts, rads, BARK_DARK_PAL,
            mat=MAT_BARK, part=PART_GROUND_DEBRIS, seed=110 + idx * 11,
            noise_amp=0.65, z_floor=0.0, moss_cap=True, moss_thresh=0.45,
        )

    # 4 Scattered weathered bleached skulls half-sunk in the bog mire (matching reference!)
    ground_skulls = [
        # (cx, cy, cz, scale, pitch, yaw, roll, with_jaw)
        (-74.0, -34.0, 9.5, 1.18,  14.0, -24.0,  10.0, True),   # Left near staff base (prominent SE!)
        (-42.0, -44.0, 8.2, 1.02,  20.0,  12.0, -14.0, False),  # Front-right near her right foot
        ( 76.0, -24.0, 9.2, 1.14,  12.0,  34.0,  -8.0, True),   # Right foreground outside stepping foot
        ( 46.0,  54.0, 8.8, 1.08,  16.0, 148.0,  12.0, False),  # Back-left near trailing cloak
    ]
    for idx, (sx, sy, sz, sc, pt, yw, rl, wj) in enumerate(ground_skulls):
        _add_detailed_skull(
            canvas, sx, sy, sz,
            scale=sc, pitch_deg=pt, yaw_deg=yw, roll_deg=rl,
            with_jaw=wj, jaw_open=0.30,
            pal=BONE_SKULL_PAL if idx < 3 else BONE_AGED_PAL,
            mat=MAT_BONE, moss_top=True, part=PART_GROUND_DEBRIS,
            seed=310 + idx * 19, z_floor=0.0,
        )

    # Half-buried rib / femur fragments beside ground skulls
    bone_frags = [
        [(-56.0, -40.0, 2.5), (-48.0, -42.0, 9.5), (-43.0, -37.0, 12.0)],
        [( 62.0, -34.0, 2.5), ( 68.0, -36.0, 9.0), ( 72.0, -30.0, 11.5)],
        [( 84.0, -10.0, 2.0), ( 90.0, -14.0, 8.5), ( 87.0,  -4.0, 11.0)],
    ]
    for idx, bpts in enumerate(bone_frags):
        _add_organic_spline(
            canvas, bpts, [1.8, 1.6, 1.1], BONE_AGED_PAL,
            mat=MAT_BONE, part=PART_GROUND_DEBRIS, seed=365 + idx * 7,
            noise_amp=0.28, z_floor=0.0,
        )

    # Delicate sparse tufts of dead swamp reeds / bog sedges (1.2..1.9v thin!)
    reed_bases = [
        (-98.0, -24.0, -12.0, -4.0, 56.0),
        (-92.0, -18.0,  -8.0,  2.0, 44.0),
        (-86.0, -30.0, -14.0, -8.0, 38.0),
        ( 88.0, -18.0,  11.0, -5.0, 52.0),
        ( 94.0, -10.0,  14.0,  3.0, 42.0),
        ( 78.0,  32.0,  10.0,  8.0, 48.0),
        (-74.0,  36.0, -10.0,  9.0, 46.0),
    ]
    for idx, (rx, ry, lx, ly, rh) in enumerate(reed_bases):
        pts = [
            (rx, ry, 1.0),
            (rx + lx * 0.42, ry + ly * 0.42, rh * 0.54),
            (rx + lx, ry + ly, rh),
        ]
        _add_organic_spline(
            canvas, pts, [1.75, 1.25, 0.55], TWIG_CROWN_PAL,
            mat=MAT_BARK, part=PART_GROUND_DEBRIS, seed=390 + idx * 13,
            noise_amp=0.22, subdiv=3, z_floor=0.0,
        )


# -----------------------------------------------------------------------------
# Zone 2: Exposed Gaunt Bony Legs & Bare Muddy Feet (Dynamic Stalking Stride!)
# -----------------------------------------------------------------------------

def _add_bare_muddy_foot(
    canvas: VoxelCanvas,
    ankle: tuple[float, float, float],
    yaw_deg: float,
    part: int,
    seed: int,
):
    """Sculpt a slender bare muddy female foot with sculpted arch, heel, and 5 bony toes."""
    ax, ay, az = ankle
    yr = math.radians(yaw_deg)
    # Forward direction (-Y rotated by yaw_deg) and lateral (+X rotated)
    fx, fy = math.sin(yr), -math.cos(yr)
    rx, ry = math.cos(yr), math.sin(yr)

    # Heel, arch, and forefoot ball
    p_heel = (ax - fx * 6.0, ay - fy * 6.0, 4.2)
    p_mid = (ax + fx * 6.5, ay + fy * 6.5, 4.8)
    p_ball = (ax + fx * 15.5, ay + fy * 15.5, 3.6)

    sl, x, y, z = canvas.bbox_slice(ax - 24, ax + 24, ay - 26, ay + 24, 0, 22)
    if sl is None:
        return

    d_heel = sd_ellipsoid(x, y, z, p_heel[0], p_heel[1], p_heel[2], 4.8, 5.2, 4.2)
    d_arch = sd_tapered_capsule(x, y, z, p_heel[0], p_heel[1], 4.6, p_ball[0], p_ball[1], 3.8, 4.6, 5.4)
    d_instep = sd_tapered_capsule(x, y, z, ax, ay, 12.5, p_mid[0], p_mid[1], 6.0, 5.0, 4.5)
    d_foot = smin(smin(d_heel, d_arch, k=1.4), d_instep, k=1.5)
    # Flatten sole cleanly onto Z = 0.0
    d_foot = np.maximum(d_foot, np.float32(0.0) - z)

    # 5 slender splayed bony toes extending forward from forefoot ball
    toe_offsets = [(-3.9, 6.2, 1.55), (-1.9, 7.0, 1.35), (0.0, 6.6, 1.25), (1.9, 5.8, 1.15), (3.7, 4.7, 1.05)]
    for lat, tlen, trad in toe_offsets:
        bx = p_ball[0] + rx * lat
        by = p_ball[1] + ry * lat
        tx = bx + fx * tlen
        ty = by + fy * tlen
        d_toe = sd_tapered_capsule(x, y, z, bx, by, 2.8, tx, ty, 1.8, trad, trad * 0.72)
        d_foot = smin(d_foot, d_toe, k=0.6)

    foot_m = (d_foot <= np.float32(0.0)) & (z >= np.float32(0.0))
    # Mud-caked lower foot transitioning to ashen hag skin up the instep
    mud_coat = foot_m & (z <= np.float32(5.2))
    skin_coat = foot_m & (z > np.float32(5.2))
    mottled_fill(canvas, sl, x, y, z, mud_coat, SKIN_MUDDY_PAL, mat=MAT_BARK, part=part, scale=(3.0, 3.0, 3.0), seed=seed)
    mottled_fill(canvas, sl, x, y, z, skin_coat, SKIN_HAG_PAL, mat=MAT_HAG_SKIN, part=part, scale=(3.0, 3.0, 3.5), seed=seed + 5)


def _build_gaunt_legs(canvas: VoxelCanvas):
    """Zone 2: Slender exposed bony legs & bare muddy feet in a natural predatory stalking stride."""
    # --- Left Leg (+X, stepping boldly forward & outward — clearly exposed through parted skirt!) ---
    l_hip = (19.0, 2.0, 162.0)
    l_knee = (36.0, -24.0, 90.0)
    l_shin_mid = (36.5, -20.0, 50.0)
    l_ankle = (35.0, -14.0, 12.0)

    sl, x, y, z = canvas.bbox_slice(4, 58, -42, 22, 6, 174)
    if sl is not None:
        # Organic curved gaunt thigh, sculpted patella/knee, sinewy shin & calf
        d_thigh = sd_tapered_capsule(x, y, z, l_hip[0], l_hip[1], l_hip[2], l_knee[0], l_knee[1], l_knee[2], 13.5, 8.8)
        d_quad = sd_ellipsoid(x, y, z, 28.0, -14.0, 126.0, 9.5, 9.2, 26.0)
        d_patella = sd_ellipsoid(x, y, z, l_knee[0] + 0.8, l_knee[1] - 4.4, l_knee[2] + 1.5, 5.4, 4.5, 6.4)
        d_shin = sd_tapered_capsule(x, y, z, l_knee[0], l_knee[1], l_knee[2], l_ankle[0], l_ankle[1], l_ankle[2], 7.8, 5.0)
        d_calf = sd_ellipsoid(x, y, z, l_shin_mid[0] + 0.6, l_shin_mid[1] + 5.2, l_shin_mid[2] + 14.0, 6.8, 6.4, 21.0)
        d_leg = smin(smin(d_thigh, d_quad, k=3.0), smin(d_shin, smin(d_patella, d_calf, k=1.8), k=2.2), k=2.4)

        n_sk = value_noise_3d(x, y, z, scale=(3.8, 3.8, 6.5), seed=211) - np.float32(0.5)
        leg_m = (d_leg + n_sk * np.float32(0.60)) <= np.float32(0.0)
        mottled_fill(
            canvas, sl, x, y, z, leg_m, SKIN_HAG_PAL,
            mat=MAT_HAG_SKIN, part=PART_LEG_L, scale=(3.6, 3.6, 5.5), seed=213,
            z_grad=0.0025, z_ref=85.0,
        )
        n_md = value_noise_3d(x, y, z, scale=(3.2, 3.2, 4.5), seed=219)
        ankle_mud = leg_m & (z < np.float32(28.0)) & (n_md > (z - np.float32(6.0)) * np.float32(0.025))
        mottled_fill(canvas, sl, x, y, z, ankle_mud, SKIN_MUDDY_PAL, mat=MAT_BARK, part=PART_LEG_L, scale=(2.8, 2.8, 3.5), seed=221)
        moss_streak = leg_m & (z > np.float32(34.0)) & (z < np.float32(105.0)) & (n_md > np.float32(0.70))
        mottled_fill(canvas, sl, x, y, z, moss_streak, MOSS_OLIVE_PAL, mat=MAT_MOSS, part=PART_LEG_L, scale=(2.8, 2.8, 5.0), seed=223)

    _add_bare_muddy_foot(canvas, l_ankle, yaw_deg=22.0, part=PART_LEG_L, seed=227)

    # --- Right Leg (-X, weight-bearing slightly back & straighter, foot & lower shin peeking through tatters) ---
    r_hip = (-17.0, 4.0, 162.0)
    r_knee = (-24.0, -4.0, 88.0)
    r_ankle = (-23.0, 4.0, 12.0)

    sl, x, y, z = canvas.bbox_slice(-44, -2, -24, 26, 6, 174)
    if sl is not None:
        d_thigh = sd_tapered_capsule(x, y, z, r_hip[0], r_hip[1], r_hip[2], r_knee[0], r_knee[1], r_knee[2], 12.5, 8.0)
        d_patella = sd_ellipsoid(x, y, z, r_knee[0] - 0.5, r_knee[1] - 3.8, r_knee[2] + 1.0, 4.8, 4.2, 5.8)
        d_shin = sd_tapered_capsule(x, y, z, r_knee[0], r_knee[1], r_knee[2], r_ankle[0], r_ankle[1], r_ankle[2], 7.2, 4.8)
        d_calf = sd_ellipsoid(x, y, z, r_ankle[0], r_ankle[1] + 4.5, 58.0, 6.0, 5.5, 19.0)
        d_leg = smin(smin(d_thigh, d_shin, k=2.2), smin(d_patella, d_calf, k=1.8), k=2.0)

        n_sk = value_noise_3d(x, y, z, scale=(3.8, 3.8, 6.5), seed=231) - np.float32(0.5)
        leg_m = (d_leg + n_sk * np.float32(0.65)) <= np.float32(0.0)
        mottled_fill(
            canvas, sl, x, y, z, leg_m, SKIN_HAG_PAL,
            mat=MAT_HAG_SKIN, part=PART_LEG_R, scale=(3.6, 3.6, 5.5), seed=233,
            z_grad=0.0025, z_ref=85.0,
        )
        n_md = value_noise_3d(x, y, z, scale=(3.2, 3.2, 4.5), seed=237)
        ankle_mud = leg_m & (z < np.float32(28.0)) & (n_md > (z - np.float32(6.0)) * np.float32(0.025))
        mottled_fill(canvas, sl, x, y, z, ankle_mud, SKIN_MUDDY_PAL, mat=MAT_BARK, part=PART_LEG_R, scale=(2.8, 2.8, 3.5), seed=239)

    _add_bare_muddy_foot(canvas, r_ankle, yaw_deg=-12.0, part=PART_LEG_R, seed=241)


# -----------------------------------------------------------------------------
# Zone 3: Slender Torso, Narrow Waist, Parted Tattered Skirt & Skull Trophies
# -----------------------------------------------------------------------------

def _build_torso_skirt_and_skulls(canvas: VoxelCanvas):
    """Zone 3: Gaunt female torso, narrow waist, 3-skull belt, parted shredded skirt & right shoulder skull."""
    # --- 3A. Slender Gaunt Pelvis, Narrow Waist & Emaciated Ribcage (Z = 148..264v) ---
    sl, x, y, z = canvas.bbox_slice(-44, 44, -34, 34, 144, 270)
    if sl is not None:
        # Pelvis & narrow female hips (Z = 150..176v)
        d_pelvis = sd_ellipsoid(x, y, z, 1.0, 2.0, 162.0, 24.5, 16.0, 17.5)
        # Very slender emaciated waist (Z = 174..202v, rx ~16.5v, ry ~12.5v -> strong hourglass silhouette!)
        d_waist = sd_tapered_capsule(x, y, z, 0.5, 1.0, 168.0, 0.0, -3.0, 206.0, 17.0, 16.5)
        # Lean gaunt ribcage widening cleanly up toward shoulders (Z = 200..256v) with slight forward predatory lean
        d_ribs = sd_ellipsoid(x, y, z, 0.0, -4.5, 228.0, 24.5, 15.5, 28.0)
        # Subtle female bust contour under dark ragged bodice wrap
        d_bust_l = sd_ellipsoid(x, y, z,  10.5, -16.5, 228.0, 7.6, 6.2, 7.2)
        d_bust_r = sd_ellipsoid(x, y, z, -10.5, -16.5, 228.0, 7.6, 6.2, 7.2)
        # Slender upper chest & prominent bony clavicles / shoulder girdle (Z = 246..260v)
        d_clav_l = sd_tapered_capsule(x, y, z, 2.0, -11.5, 251.0,  32.0, -8.0, 250.0, 6.5, 7.2)
        d_clav_r = sd_tapered_capsule(x, y, z, -2.0, -11.5, 251.0, -32.0, -8.0, 250.0, 6.5, 7.2)
        d_sh_l = sd_ellipsoid(x, y, z,  32.0, -8.0, 249.0, 9.2, 8.8, 9.2)
        d_sh_r = sd_ellipsoid(x, y, z, -32.0, -8.0, 249.0, 9.2, 8.8, 9.2)
        # Upper back spine ridge
        d_spine = sd_tapered_capsule(x, y, z, 0.0, 12.0, 176.0, 0.0, 8.0, 254.0, 7.0, 9.0)

        d_body = smin(d_pelvis, d_waist, k=3.5)
        d_body = smin(d_body, d_ribs, k=4.0)
        d_body = smin(d_body, np.minimum(d_bust_l, d_bust_r), k=2.2)
        d_body = smin(d_body, smin(np.minimum(d_clav_l, d_clav_r), np.minimum(d_sh_l, d_sh_r), k=2.5), k=3.0)
        d_body = smin(d_body, d_spine, k=3.0)

        # Carve subtle emaciated rib hollows & hollow sternum/abdomen below bust
        rib_wave = np.sin(z * np.float32(0.75)) * np.float32(0.85)
        rib_zone = (z > np.float32(186.0)) & (z < np.float32(218.0)) & (y < np.float32(-2.0))
        d_body = np.where(rib_zone, d_body + rib_wave, d_body)

        n_skin = value_noise_3d(x, y, z, scale=(4.0, 4.0, 5.0), seed=251) - np.float32(0.5)
        body_m = (d_body + n_skin * np.float32(0.55)) <= np.float32(0.0)

        # Fill base exposed gaunt ashen skin (visible at upper chest, clavicles, shoulders, and gaunt midriff!)
        mottled_fill(
            canvas, sl, x, y, z, body_m, SKIN_HAG_PAL,
            mat=MAT_HAG_SKIN, part=PART_TORSO, scale=(3.6, 3.6, 4.8), seed=253,
        )

        # --- 3B. Shredded Dark Ragged Leather/Cloth Bodice Wrap (leaves upper chest & clavicles exposed!) ---
        d_bod_shell = (d_body <= np.float32(2.3)) & (d_body >= np.float32(-1.8))
        n_tear = value_noise_3d(x, y, z, scale=(4.2, 4.2, 5.5), seed=257)
        # Fitted dark ragged halter/bust wrap (Z=216..242v) + ragged waist-to-hip cloth wrap (Z=146..196v)
        # Leaving exposed gaunt ribcage/midriff & exposed clavicles/shoulders!
        bust_wrap = d_bod_shell & (z >= np.float32(216.0)) & (z <= np.float32(241.0)) & (np.abs(x) < np.float32(25.5))
        hip_wrap = d_bod_shell & (z >= np.float32(146.0)) & (z <= np.float32(186.0))
        # Diagonal rotting leather harness straps across emaciated midriff
        strap1 = d_bod_shell & (np.abs((z - np.float32(204.0)) - x * np.float32(0.65)) < np.float32(3.8)) & (z > np.float32(174.0)) & (z < np.float32(246.0))
        strap2 = d_bod_shell & (np.abs((z - np.float32(204.0)) + x * np.float32(0.65)) < np.float32(3.8)) & (z > np.float32(174.0)) & (z < np.float32(246.0))
        bodice_m = (bust_wrap & (n_tear > np.float32(0.24))) | hip_wrap | strap1 | strap2

        mottled_fill(
            canvas, sl, x, y, z, bodice_m, LEATHER_WRAP_PAL,
            mat=MAT_BARK, part=PART_TORSO, scale=(3.2, 3.2, 4.2), seed=261,
        )

        # Crisp olive-ochre algae/moss grime patches along bodice edges
        moss_bod = bodice_m & (n_tear > np.float32(0.68))
        mottled_fill(canvas, sl, x, y, z, moss_bod, MOSS_OLIVE_PAL, mat=MAT_MOSS, part=PART_TORSO, scale=(2.8, 2.8, 3.5), seed=265)

    # --- 3C. Hanging Bone-Bead & Fang Chest Necklace ---
    _add_bone_bead_chain(
        canvas,
        [(-16.0, -14.5, 248.0), (-8.5, -19.5, 232.0), (0.0, -21.5, 224.0), (8.5, -19.5, 232.0), (16.0, -14.5, 248.0)],
        n_beads=9, bead_r=1.8, cord_r=0.9, part=PART_TORSO, seed=271,
    )
    _add_bone_bead_chain(
        canvas,
        [(-13.0, -16.5, 244.0), (-6.0, -21.5, 218.0), (0.0, -22.5, 206.0), (6.0, -21.5, 218.0), (13.0, -16.5, 244.0)],
        n_beads=9, bead_r=1.55, cord_r=0.8, part=PART_TORSO, seed=277,
    )

    # --- 3D. Cinched Gnarled-Vine Waist Belt & Heavy Trophy Belt of 3 Sculpted Skulls (Z = 158..184v) ---
    belt_ring = []
    for k in range(13):
        ang = (k / 12.0) * math.pi * 2.0
        # Slight dip at front center for natural witch sash silhouette
        bx = math.cos(ang) * 23.8
        by = math.sin(ang) * 16.2 + 1.5
        bz = 172.0 - math.cos(ang + math.pi * 0.5) * 4.5 + math.sin(ang * 3.0) * 1.5
        belt_ring.append((bx, by, bz))
    _add_organic_spline(
        canvas, belt_ring, [3.2] * len(belt_ring), BARK_DARK_PAL,
        mat=MAT_BARK, part=PART_SKULL_TROPHIES, seed=281, noise_amp=0.55, subdiv=2, moss_cap=True,
    )
    # Second twisted vine rope wrapping the waist belt
    belt_ring2 = [(p[0] * 1.03, p[1] * 1.03, p[2] - 4.8 + math.sin(i * 1.1) * 1.8) for i, p in enumerate(belt_ring)]
    _add_organic_spline(
        canvas, belt_ring2, [2.1] * len(belt_ring2), LEATHER_WRAP_PAL,
        mat=MAT_BARK, part=PART_SKULL_TROPHIES, seed=287, noise_amp=0.40, subdiv=2,
    )

    # 3 Prominent Sculpted Skulls on the Waist Trophy Belt (matching *2. The Swamp Sorceress*!)
    belt_skulls = [
        (  1.5, -21.5, 166.0, 1.38,  -8.0,   4.0,  -4.0, False),  # Center-front belt skull!
        (-22.5, -14.5, 173.0, 1.24,  -6.0, -34.0,  10.0, False),  # Right-hip trophy skull
        ( 24.0, -11.5, 171.0, 1.18,  -5.0,  38.0, -10.0, False),  # Left-hip trophy skull
    ]
    for idx, (sx, sy, sz, sc, pt, yw, rl, wj) in enumerate(belt_skulls):
        _add_detailed_skull(
            canvas, sx, sy, sz,
            scale=sc, pitch_deg=pt, yaw_deg=yw, roll_deg=rl,
            with_jaw=wj, pal=BONE_SKULL_PAL, mat=MAT_BONE,
            moss_top=True, part=PART_SKULL_TROPHIES, seed=340 + idx * 17,
        )

    # --- 3E. Single Prominent Sculpted Skull Mounted on Her Right Shoulder (-X, matching reference!) ---
    # Small gnarled bark & ragged cloth pauldron cushion under right shoulder skull
    sl_p, x, y, z = canvas.bbox_slice(-54, -22, -24, 14, 240, 272)
    if sl_p is not None:
        d_pad = sd_ellipsoid(x, y, z, -36.5, -6.5, 253.0, 11.5, 10.5, 6.2)
        mottled_fill(canvas, sl_p, x, y, z, d_pad <= 0.0, RAG_DEEP_PAL, mat=MAT_RAG, part=PART_SKULL_TROPHIES, seed=349)

    _add_detailed_skull(
        canvas, -39.5, -7.5, 261.5,
        scale=1.52, pitch_deg=-8.0, yaw_deg=-26.0, roll_deg=12.0,
        with_jaw=True, jaw_open=0.35, pal=BONE_SKULL_PAL, mat=MAT_BONE,
        moss_top=True, part=PART_SKULL_TROPHIES, seed=355,
    )
    # Wet moss tendrils dripping down off right shoulder skull
    _add_moss_drip(canvas, (-46.0, -8.0, 256.0), length=36.0, r_top=1.7, r_bot=0.6, sway_x=-3.5, part=PART_TATTERS_R, seed=359)
    _add_moss_drip(canvas, (-34.0, -12.0, 252.0), length=28.0, r_top=1.4, r_bot=0.55, sway_x=-1.5, part=PART_TATTERS_R, seed=361)

    # --- 3F. Parted Asymmetric Tattered Skirt Strips (ZERO Solid Bell-Cone! Wide V-Slit over Left Leg!) ---
    # Each strip is a crisp 2.2..3.4v thin fluttering cloth ribbon with open air gaps between strips!
    skirt_strips = [
        # Front-center shredded loincloth hanging between thighs (reveals BOTH knees/shins on either side!)
        (
            [(2.0, -18.5, 162.0), (1.0, -21.5, 112.0), (-2.0, -23.0, 62.0), (-4.0, -20.0, 20.0)],
            15.0, 9.0, 2.8, 0.0, RAG_UMBER_PAL, 0.38, 0.32,
        ),
        # Front-right narrow tattered strip draping inside right thigh
        (
            [(-12.0, -17.0, 162.0), (-15.0, -19.0, 115.0), (-18.0, -17.0, 68.0), (-19.0, -13.0, 26.0)],
            11.0, 5.5, 2.5, -18.0, RAG_DEEP_PAL, 0.32, 0.36,
        ),
        # Outer-right layered shredded panels draping beside right leg (leaving ankle & bare foot visible!)
        (
            [(-23.0, -11.0, 164.0), (-30.0, -12.0, 114.0), (-35.0, -10.0, 64.0), (-38.0, -7.0, 18.0)],
            14.5, 7.5, 2.7, -56.0, RAG_UMBER_PAL, 0.42, 0.30,
        ),
        (
            [(-26.0, 2.0, 164.0), (-34.0, 4.0, 116.0), (-41.0, 7.0, 64.0), (-45.0, 10.0, 14.0)],
            15.0, 8.5, 2.8, -88.0, RAG_DEEP_PAL, 0.44, 0.28,
        ),
        # Narrow drifting strip behind outer-right hip
        (
            [(-21.0, 14.0, 164.0), (-29.0, 22.0, 110.0), (-35.0, 29.0, 58.0), (-40.0, 34.0, 14.0)],
            14.0, 8.0, 2.6, -128.0, RAG_UMBER_PAL, 0.38, 0.32,
        ),
        # Left side: PARTED WIDE OPEN over the stepping left knee & shin!
        # Short torn flap curling off upper left hip (ends ABOVE knee so bony knee shines cleanly!)
        (
            [(18.0, -13.0, 164.0), (26.0, -18.0, 134.0), (31.0, -21.0, 108.0)],
            11.5, 4.8, 2.4, 28.0, RAG_UMBER_PAL, 0.35, 0.38,
        ),
        # Flowing outer-left shredded panel framing the OUTSIDE of her stepping thigh & shin (just like reference!)
        (
            [(24.0, -4.0, 164.0), (41.0, -15.0, 118.0), (48.0, -15.0, 66.0), (54.0, -12.0, 14.0)],
            13.5, 7.2, 2.7, 58.0, RAG_UMBER_PAL, 0.48, 0.30,
        ),
        # Secondary thin tattered rag rib fluttering behind left calf
        (
            [(24.0, 8.0, 164.0), (39.0, 10.0, 116.0), (48.0, 12.0, 64.0), (55.0, 14.0, 16.0)],
            13.0, 6.5, 2.5, 92.0, RAG_DEEP_PAL, 0.40, 0.34,
        ),
        # Thin hanging moss-drenched rag ribbons between thighs & hips
        (
            [(11.0, -16.0, 160.0), (14.0, -17.0, 126.0), (16.0, -14.0, 92.0)],
            6.5, 2.8, 2.2, 16.0, MOSS_OLIVE_PAL, 0.70, 0.36,
        ),
        (
            [(-18.0, -14.0, 162.0), (-24.0, -15.0, 118.0), (-28.0, -13.0, 72.0)],
            6.8, 3.0, 2.2, -34.0, MOSS_OLIVE_PAL, 0.72, 0.36,
        ),
    ]
    for idx, (pts, wt, wb, th, yw, pal, mf, fh) in enumerate(skirt_strips):
        _add_tattered_cloth_strip(
            canvas, pts, w_top=wt, w_bot=wb, thick=th, yaw_deg=yw,
            pal=pal, moss_frac=mf, fray_holes=fh,
            mat=MAT_RAG, part=PART_PELVIS_SKIRT, seed=410 + idx * 17, z_floor=2.0,
        )

    # Dangling bone-bead charm cords hanging from her waist skull belt
    _add_bone_bead_chain(
        canvas,
        [(-14.0, -19.0, 164.0), (-16.0, -21.0, 134.0), (-17.5, -20.0, 104.0)],
        n_beads=5, bead_r=1.6, cord_r=0.8, part=PART_PELVIS_SKIRT, seed=481,
    )
    _add_bone_bead_chain(
        canvas,
        [(16.0, -18.0, 164.0), (20.0, -21.0, 136.0), (22.0, -20.0, 110.0)],
        n_beads=4, bead_r=1.55, cord_r=0.8, part=PART_PELVIS_SKIRT, seed=487,
    )


# -----------------------------------------------------------------------------
# Zone 4: Long Trailing Tattered Back Cloak & Moss Mantle (+Y Behind Her)
# -----------------------------------------------------------------------------

def _build_trailing_back_cloak(canvas: VoxelCanvas):
    """Zone 4: Sweeping shredded tattered mantle & rotting moss curtains draping behind her to the mud."""
    # Ragged mossy mantle collar across upper shoulders & back (Z = 242..268v, stays BEHIND neck/front!)
    sl, x, y, z = canvas.bbox_slice(-48, 48, -14, 34, 232, 274)
    if sl is not None:
        # Draped mantle over upper back and outer shoulders (carved cleanly away from front chest!)
        d_m = sd_ellipsoid(x, y, z, 0.0, 6.0, 250.0, 38.0, 19.0, 17.0)
        d_in = sd_ellipsoid(x, y, z, 0.0, -3.5, 245.0, 31.0, 16.5, 22.0)
        n_m = value_noise_3d(x, y, z, scale=(4.0, 4.0, 4.5), seed=511) - np.float32(0.5)
        mantle_m = ((d_m + n_m * np.float32(1.4)) <= np.float32(0.0)) & (d_in > np.float32(0.0)) & (y > np.float32(-8.0))
        mottled_fill(
            canvas, sl, x, y, z, mantle_m, RAG_UMBER_PAL,
            mat=MAT_RAG, part=PART_CLOAK_BACK, scale=(3.5, 3.5, 4.5), seed=513, overwrite=False,
        )
        # Lush rotting olive-ochre moss shoulders draping over the mantle (like reference!)
        n_ms = value_noise_3d(x, y, z, scale=(3.8, 3.8, 3.8), seed=517)
        moss_sh = mantle_m & (z > np.float32(252.0)) & (n_ms > np.float32(0.42))
        mottled_fill(canvas, sl, x, y, z, moss_sh, MOSS_OLIVE_PAL, mat=MAT_MOSS, part=PART_CLOAK_BACK, scale=(3.0, 3.0, 3.5), seed=519)

    # 9 Overlapping, Sculpted, Undulating Trailing Cloak Strips sweeping back (+Y) down to the mud!
    # Built as thin 3.0..3.8v fluttering strips so back view (NE) looks lush & layered, NEVER a chunky slab!
    cloak_strips = [
        # Center-back sweeping train
        (
            [(0.0, 16.0, 256.0), (0.0, 28.0, 185.0), (2.0, 44.0, 108.0), (5.0, 66.0, 34.0), (8.0, 82.0, 5.0)],
            20.0, 14.0, 3.5, 180.0, RAG_DEEP_PAL, 0.44, 0.24,
        ),
        # Inner-left back drape
        (
            [(14.0, 15.0, 255.0), (19.0, 27.0, 182.0), (26.0, 41.0, 104.0), (35.0, 60.0, 30.0), (42.0, 74.0, 6.0)],
            18.5, 12.0, 3.3, 160.0, RAG_UMBER_PAL, 0.48, 0.26,
        ),
        # Inner-right back drape
        (
            [(-14.0, 15.0, 255.0), (-19.0, 26.0, 182.0), (-26.0, 40.0, 105.0), (-34.0, 56.0, 32.0), (-40.0, 70.0, 6.0)],
            18.5, 12.0, 3.3, -160.0, RAG_UMBER_PAL, 0.42, 0.26,
        ),
        # Mid-left sweeping flank panel
        (
            [(26.0, 10.0, 252.0), (36.0, 22.0, 178.0), (46.0, 34.0, 98.0), (56.0, 48.0, 26.0), (64.0, 58.0, 6.0)],
            16.5, 10.0, 3.0, 138.0, RAG_DEEP_PAL, 0.50, 0.30,
        ),
        # Mid-right sweeping flank panel
        (
            [(-26.0, 10.0, 252.0), (-36.0, 21.0, 178.0), (-45.0, 32.0, 98.0), (-54.0, 44.0, 26.0), (-60.0, 52.0, 8.0)],
            16.5, 10.0, 3.0, -138.0, RAG_DEEP_PAL, 0.46, 0.30,
        ),
        # Outer-left hanging shredded ribbon (adds atmospheric backdrop behind left hip without touching waist!)
        (
            [(34.0, 2.0, 250.0), (44.0, 12.0, 175.0), (55.0, 18.0, 96.0), (64.0, 24.0, 28.0)],
            12.0, 5.5, 2.6, 118.0, RAG_UMBER_PAL, 0.52, 0.36,
        ),
        # Outer-right hanging shredded ribbon
        (
            [(-34.0, 2.0, 250.0), (-44.0, 10.0, 175.0), (-53.0, 16.0, 96.0), (-60.0, 20.0, 28.0)],
            12.0, 5.5, 2.6, -118.0, RAG_UMBER_PAL, 0.48, 0.36,
        ),
        # Long wet olive-ochre moss curtain draped down upper-left shoulder (signature of *2. The Swamp Sorceress*!)
        (
            [(22.0, -6.0, 258.0), (26.0, -4.0, 215.0), (30.0, -1.0, 170.0), (34.0, 2.0, 132.0)],
            9.5, 4.0, 2.4, 48.0, MOSS_OLIVE_PAL, 0.85, 0.34,
        ),
        # Long wet moss drape down upper-right chest/mantle edge
        (
            [(-24.0, -6.0, 258.0), (-29.0, -5.0, 212.0), (-33.0, -3.0, 168.0), (-36.0, -1.0, 128.0)],
            9.0, 3.8, 2.3, -46.0, MOSS_OLIVE_PAL, 0.80, 0.36,
        ),
    ]
    for idx, (pts, wt, wb, th, yw, pal, mf, fh) in enumerate(cloak_strips):
        _add_tattered_cloth_strip(
            canvas, pts, w_top=wt, w_bot=wb, thick=th, yaw_deg=yw,
            pal=pal, moss_frac=mf, fray_holes=fh,
            mat=MAT_RAG, part=PART_CLOAK_BACK, seed=530 + idx * 19, z_floor=1.0,
        )


# -----------------------------------------------------------------------------
# Zone 5: Gaunt Female Sorceress Head, Wet Stringy Hair & Thorny 3-Skull Crown
# -----------------------------------------------------------------------------

def _build_head_hair_and_crown(canvas: VoxelCanvas):
    """Zone 5: Slender neck, terrifying gaunt female hag face, wet matted hair & lacy thorny skull crown."""
    # --- 5A. Slender Sinewy Neck (Z = 250..280v) ---
    sl_n, x, y, z = canvas.bbox_slice(-18, 18, -26, 12, 248, 286)
    if sl_n is not None:
        d_neck = sd_tapered_capsule(x, y, z, 0.0, -8.5, 252.0, 0.0, -12.5, 280.0, 8.8, 7.2)
        # Taut sternocleidomastoid neck tendons
        d_ten_l = sd_tapered_capsule(x, y, z,  2.2, -13.0, 251.0,  6.2, -11.0, 278.0, 2.2, 1.8)
        d_ten_r = sd_tapered_capsule(x, y, z, -2.2, -13.0, 251.0, -6.2, -11.0, 278.0, 2.2, 1.8)
        d_n = smin(d_neck, np.minimum(d_ten_l, d_ten_r), k=1.4)
        mottled_fill(canvas, sl_n, x, y, z, d_n <= 0.0, SKIN_HAG_PAL, mat=MAT_HAG_SKIN, part=PART_HEAD_HAIR, seed=601)

    # --- 5B. Terrifying Gaunt Female Swamp Sorceress Face (center ~(0, -14.8, 297), crisp human proportions!) ---
    cx, cy, cz = 0.0, -14.8, 297.5
    scale = 2.08
    jaw_open = 0.46
    pitch_deg = -4.0

    r_pad = 16.5 * scale
    sl, x, y, z = canvas.bbox_slice(cx - r_pad, cx + r_pad, cy - r_pad, cy + r_pad, cz - r_pad, cz + r_pad, pad=1.5)
    if sl is not None:
        dx = x - np.float32(cx)
        dy = y - np.float32(cy)
        dz = z - np.float32(cz)
        pr = math.radians(-pitch_deg)
        cp, sp = np.float32(math.cos(pr)), np.float32(math.sin(pr))
        dy, dz = dy * cp - dz * sp, dy * sp + dz * cp

        inv_s = np.float32(1.0 / scale)
        lx, ly, lz = dx * inv_s, dy * inv_s, dz * inv_s

        # Naturalistic gaunt female cranium, expressive brow & razor cheekbones (not overly long!)
        d_cran = sd_ellipsoid(lx, ly, lz, 0.0, 1.0, 2.8, 7.6, 8.4, 7.5)
        # Fierce angled witch brow ridges
        d_brow_l = sd_rotated_ellipsoid(lx, ly, lz,  3.1, -5.8, 2.55, 3.6, 2.0, 1.25, rot=(0, 15, -8))
        d_brow_r = sd_rotated_ellipsoid(lx, ly, lz, -3.1, -5.8, 2.55, 3.6, 2.0, 1.25, rot=(0, -15, 8))
        # High sharp female cheekbones
        d_cheek_l = sd_ellipsoid(lx, ly, lz,  5.5, -4.6, -1.1, 2.8, 3.3, 2.35)
        d_cheek_r = sd_ellipsoid(lx, ly, lz, -5.5, -4.6, -1.1, 2.8, 3.3, 2.35)
        # Sharp narrow nose bridge & nostrils
        d_nose = sd_tapered_capsule(lx, ly, lz, 0.0, -6.4, 1.7, 0.0, -8.2, -1.4, 1.25, 0.98)
        d_nostrils = sd_ellipsoid(lx, ly, lz, 0.0, -7.2, -1.75, 1.75, 1.3, 0.95)
        # Upper snarling lip & maxilla
        d_max = sd_rounded_box(lx, ly, lz, 0.0, -5.5, -3.45, 3.9, 2.9, 1.65, r=0.85)
        # Naturalistic narrow female chin dropped open in a fierce snarl
        jz = -6.7 - jaw_open * 1.9
        jy = -4.7 - jaw_open * 0.40
        d_chin = sd_ellipsoid(lx, ly, lz, 0.0, jy - 0.6, jz, 2.8, 2.6, 1.65)
        d_jaw_l = sd_tapered_capsule(lx, ly, lz,  2.4, jy + 0.5, jz + 0.4,  5.2, -0.8, -2.3, 1.35, 1.6)
        d_jaw_r = sd_tapered_capsule(lx, ly, lz, -2.4, jy + 0.5, jz + 0.4, -5.2, -0.8, -2.3, 1.35, 1.6)
        # Taut cheek skin framing open mouth
        d_fold_l = sd_tapered_capsule(lx, ly, lz,  4.1, -4.9, -2.9,  3.1, -4.8, jz + 1.0, 1.0, 0.88)
        d_fold_r = sd_tapered_capsule(lx, ly, lz, -4.1, -4.9, -2.9, -3.1, -4.8, jz + 1.0, 1.0, 0.88)

        d_head = smin(d_cran, np.minimum(d_brow_l, d_brow_r), k=1.2)
        d_head = smin(d_head, np.minimum(d_cheek_l, d_cheek_r), k=1.2)
        d_head = smin(d_head, smin(d_nose, d_nostrils, k=0.6), k=0.85)
        d_head = smin(d_head, d_max, k=0.9)
        d_jaw = smin(d_chin, np.minimum(d_jaw_l, d_jaw_r), k=0.9)
        d_head = smin(d_head, smin(d_jaw, np.minimum(d_fold_l, d_fold_r), k=0.55), k=0.85)

        n_wr = value_noise_3d(lx, ly, lz, scale=(3.0, 3.0, 3.6), seed=611) - np.float32(0.5)
        d_head = d_head + n_wr * np.float32(0.28)

        # Carve sunken hollow eye sockets, gaunt hollow cheeks & open snarling mouth
        c_eyes = np.minimum(
            sd_ellipsoid(lx, ly, lz,  3.05, -6.5, 0.35, 2.15, 3.4, 1.55),
            sd_ellipsoid(lx, ly, lz, -3.05, -6.5, 0.35, 2.15, 3.4, 1.55),
        )
        c_hollow_chk = np.minimum(
            sd_ellipsoid(lx, ly, lz,  5.2, -4.5, -4.0, 1.9, 2.4, 2.0),
            sd_ellipsoid(lx, ly, lz, -5.2, -4.5, -4.0, 1.9, 2.4, 2.0),
        )
        gap_z = -5.1 - jaw_open * 0.95
        gap_h = 0.72 + jaw_open * 1.25
        c_mouth = sd_ellipsoid(lx, ly, lz, 0.0, -6.3, gap_z, 3.1, 3.8, gap_h + 0.3)
        carve = np.minimum(np.minimum(c_eyes, c_hollow_chk), c_mouth)
        face_m = (d_head <= np.float32(0.0)) & (carve > np.float32(0.0))

        v_eye_l = sd_ellipsoid(lx, ly, lz,  3.05, -4.1, 0.35, 2.1, 2.3, 1.5) <= 0.0
        v_eye_r = sd_ellipsoid(lx, ly, lz, -3.05, -4.1, 0.35, 2.1, 2.3, 1.5) <= 0.0
        v_mouth = sd_ellipsoid(lx, ly, lz, 0.0, -3.6, gap_z, 3.1, 2.8, gap_h + 0.5) <= 0.0
        canvas.fill_mask(sl, v_eye_l | v_eye_r | v_mouth, color=hex_to_lin(VOID_CAVITY_HEX), mat=MAT_RAG, part=PART_HEAD_HAIR)

        mottled_fill(canvas, sl, x, y, z, face_m, SKIN_FACE_PAL, mat=MAT_HAG_SKIN, part=PART_HEAD_HAIR, scale=(2.8, 2.8, 3.2), seed=613)

        # Dark sunken shadow rim around eye sockets for haunting contrast
        rim_eye = face_m & (
            (sd_ellipsoid(lx, ly, lz,  3.05, -6.2, 0.35, 2.85, 2.2, 2.05) <= 0.0)
            | (sd_ellipsoid(lx, ly, lz, -3.05, -6.2, 0.35, 2.85, 2.2, 2.05) <= 0.0)
        )
        mottled_fill(canvas, sl, x, y, z, rim_eye, SKIN_MUDDY_PAL, mat=MAT_HAG_SKIN, part=PART_HEAD_HAIR, scale=(2.4, 2.4, 2.4), seed=617)

        # Fine jagged upper & lower snarling hag teeth
        tooth_col = hex_to_lin("#e4dccb")
        for tx, tlen in [(-2.2, 0.78), (-1.25, 0.68), (-0.42, 0.82), (0.42, 0.80), (1.25, 0.68), (2.2, 0.76)]:
            t_up = sd_tapered_capsule(lx, ly, lz, tx, -6.75, -4.35, tx * 0.96, -7.0, -4.35 - tlen, 0.34, 0.15) <= 0.0
            t_lo = sd_tapered_capsule(lx, ly, lz, tx, -6.4 - jaw_open * 0.35, jz + 0.98, tx * 0.96, -6.65 - jaw_open * 0.35, jz + 0.98 + tlen * 0.75, 0.32, 0.14) <= 0.0
            canvas.fill_mask(sl, t_up | t_lo, color=tooth_col, mat=MAT_BONE, part=PART_HEAD_HAIR)

        # Piercing pure-white glowing almond eyes
        g_l = sd_ellipsoid(lx, ly, lz,  3.02, -5.25, 0.42, 1.35, 1.15, 0.78) <= 0.0
        g_r = sd_ellipsoid(lx, ly, lz, -3.02, -5.25, 0.42, 1.35, 1.15, 0.78) <= 0.0
        c_l = sd_ellipsoid(lx, ly, lz,  3.02, -5.75, 0.42, 0.92, 0.85, 0.54) <= 0.0
        c_r = sd_ellipsoid(lx, ly, lz, -3.02, -5.75, 0.42, 0.92, 0.85, 0.54) <= 0.0
        canvas.fill_mask(sl, g_l | g_r, color=EYE_OUTER_LIN, mat=MAT_WHITE_MAGIC, part=PART_EYES)
        canvas.fill_mask(sl, c_l | c_r, color=EYE_CORE_LIN, mat=MAT_WHITE_MAGIC, part=PART_EYES)

    # --- 5C. Long Wet Stringy Dark-Charcoal & Grey-Streaked Matted Hair (flowing S-curved locks!) ---
    sl_h, x, y, z = canvas.bbox_slice(-24, 24, -26, 12, 286, 326)
    if sl_h is not None:
        d_cap = sd_ellipsoid(x, y, z, 0.0, -10.5, 305.0, 17.5, 18.5, 16.5)
        d_face_cut = sd_ellipsoid(x, y, z, 0.0, -25.0, 295.5, 14.5, 14.5, 18.5)
        cap_m = (d_cap <= np.float32(0.0)) & (d_face_cut > np.float32(0.0)) & (z > np.float32(290.0))
        mottled_fill(canvas, sl_h, x, y, z, cap_m, HAIR_CHARCOAL_PAL, mat=MAT_WET_HAIR, part=PART_HEAD_HAIR, scale=(3.0, 3.0, 4.5), seed=629)

    hair_strands = []
    # Soft S-curving temple locks draping naturally around cheekbones & fanning gracefully over shoulders!
    for side in (-1.0, 1.0):
        for k in range(6):
            ang_deg = 28.0 + k * 13.5
            rad = math.radians(ang_deg)
            sx = side * (12.8 + math.sin(rad) * 5.2)
            sy = -20.5 + math.cos(rad) * 10.5
            sz = 313.5 - k * 1.4
            length = 66.0 + (k % 3) * 16.0 + (14.0 if k >= 3 else 0.0)
            out_x = side * (10.0 + k * 2.8)
            w1 = math.sin(k * 1.8 + side) * 3.8
            w2 = math.cos(k * 2.1 - side) * 4.2
            pts = [
                (sx * 0.88, sy, sz + 2.0),
                (sx + side * 4.2 + w1 * 0.6, sy - 0.5, sz - length * 0.30),
                (sx + out_x * 0.78 + w2, sy + 2.5 + k * 1.0, sz - length * 0.64),
                (sx + out_x + w1 * 0.8, sy + 4.5 + k * 1.4, sz - length),
            ]
            rads = [2.35, 1.95, 1.38, 0.68]
            is_grey = (k in (1, 4))
            hair_strands.append((pts, rads, is_grey))

    # Back cascading wet hair curtain (16 thin strands draping down neck & upper cloak back)
    for k in range(16):
        frac = (k / 15.0) * 2.0 - 1.0  # -1..+1 across back of skull
        ang = frac * 1.25
        sx = math.sin(ang) * 15.5
        sy = -8.0 + math.cos(ang) * 11.5
        sz = 311.0 - abs(frac) * 4.0
        length = 76.0 + (k % 4) * 14.0
        drift_x = frac * 14.0 + math.sin(k * 1.9) * 2.5
        pts = [
            (sx * 0.82, sy - 2.0, sz + 2.0),
            (sx + drift_x * 0.4, sy + 6.0, sz - length * 0.34),
            (sx + drift_x * 0.8, sy + 12.0, sz - length * 0.68),
            (sx + drift_x, sy + 16.0, sz - length),
        ]
        rads = [2.6, 2.15, 1.5, 0.78]
        is_grey = (k % 5 == 2)
        hair_strands.append((pts, rads, is_grey))

    for idx, (hpts, hrads, is_grey) in enumerate(hair_strands):
        _add_organic_spline(
            canvas, hpts, hrads,
            HAIR_GREY_STREAK_PAL if is_grey else HAIR_CHARCOAL_PAL,
            mat=MAT_WET_HAIR, part=PART_HEAD_HAIR, seed=640 + idx * 7,
            noise_amp=0.35, noise_scale=(2.2, 2.2, 5.5), smin_k=0.55, subdiv=3,
        )

    # --- 5D. Lacy, Delicate Thorny Deadwood-and-3-Skull Crown (Z = 312..385v = 4.06..5.00u!) ---
    # Twisted gnarled dark-bark headband circlet hugging her brow/hairline
    circlet_pts = []
    for k in range(13):
        ang = (k / 12.0) * math.pi * 2.0
        bx = math.cos(ang) * 17.5
        by = math.sin(ang) * 17.0 - 11.5
        bz = 316.0 - math.sin(ang) * 3.0 + math.cos(ang * 3.0) * 1.4
        circlet_pts.append((bx, by, bz))
    _add_organic_spline(
        canvas, circlet_pts, [2.35] * len(circlet_pts), TWIG_CROWN_PAL,
        mat=MAT_BARK, part=PART_CROWN, seed=701, noise_amp=0.45, subdiv=2, moss_cap=True,
    )

    # 3 Small Bleached Skulls Studded Along the Front & Temples of the Crown (matching reference!)
    crown_skulls = [
        (  0.0, -28.0, 323.5, 0.92, -10.0,   0.0,   0.0),  # Center forehead crown skull
        (-16.5, -21.0, 321.5, 0.88,  -8.0, -40.0,  14.0),  # Right temple crown skull
        ( 16.5, -21.0, 321.5, 0.88,  -8.0,  40.0, -14.0),  # Left temple crown skull
    ]
    for idx, (sx, sy, sz, sc, pt, yw, rl) in enumerate(crown_skulls):
        _add_detailed_skull(
            canvas, sx, sy, sz,
            scale=sc, pitch_deg=pt, yaw_deg=yw, roll_deg=rl,
            with_jaw=False, pal=BONE_SKULL_PAL, mat=MAT_BONE,
            moss_top=False, part=PART_CROWN, seed=710 + idx * 13,
        )

    # 10 Delicate Multi-Pronged Thorny Deadwood Crown Spires + Forked Side Thorns (Z = 318..384.5v!)
    # Lacy, razor-thin organic twigs (r = 2.4v tapering cleanly to 0.75v sharp tips -> ZERO blocky clubs!)
    crown_prongs = [
        # (main_pts, main_rads, list_of_side_twigs)
        # Tall center-right & center-left cathedral spires reaching Z = 384v (~5.00u total height!)
        (
            [(-7.5, -23.0, 319.0), (-11.0, -22.0, 342.0), (-14.5, -19.0, 366.0), (-11.5, -18.0, 384.5)],
            [2.4, 1.9, 1.35, 0.75],
            [
                ([(-11.0, -22.0, 342.0), (-5.0, -24.0, 354.0), (-2.0, -23.0, 363.0)], [1.4, 1.0, 0.65]),
                ([(-13.5, -20.0, 358.0), (-21.0, -20.0, 368.0), (-24.5, -19.0, 376.0)], [1.25, 0.9, 0.6]),
            ],
        ),
        (
            [( 7.5, -23.0, 319.0), ( 12.0, -21.5, 343.0), ( 16.0, -18.5, 367.0), ( 12.5, -17.5, 384.0)],
            [2.4, 1.9, 1.35, 0.75],
            [
                ([( 12.0, -21.5, 343.0), (  6.0, -23.5, 355.0), (  2.5, -22.5, 365.0)], [1.4, 1.0, 0.65]),
                ([( 15.0, -19.5, 360.0), ( 23.0, -19.0, 370.0), ( 26.5, -18.0, 377.5)], [1.25, 0.9, 0.6]),
            ],
        ),
        # Center short jagged thorn peak above forehead skull
        (
            [( 0.0, -25.0, 326.0), ( -1.5, -26.5, 344.0), (  1.2, -25.0, 362.0), (  0.0, -24.0, 372.0)],
            [2.0, 1.5, 1.05, 0.68],
            [
                ([( -1.0, -26.0, 346.0), ( -6.5, -27.0, 354.0)], [1.1, 0.6]),
                ([(  0.8, -25.5, 352.0), (  6.5, -26.5, 359.0)], [1.1, 0.6]),
            ],
        ),
        # Wide sweeping outer-right temple branch (asymmetric organic flare)
        (
            [(-16.0, -17.0, 318.0), (-29.0, -15.0, 336.0), (-41.0, -12.0, 356.0), (-48.0, -10.0, 372.0)],
            [2.5, 2.0, 1.4, 0.78],
            [
                ([(-29.0, -15.0, 336.0), (-39.0, -17.0, 342.0), (-47.0, -18.0, 349.0)], [1.35, 0.95, 0.62]),
                ([(-38.0, -13.0, 351.0), (-34.0, -13.0, 365.0), (-36.0, -12.0, 376.0)], [1.3, 0.9, 0.6]),
            ],
        ),
        # Wide sweeping outer-left temple branch
        (
            [( 16.0, -17.0, 318.0), ( 30.0, -14.5, 337.0), ( 43.0, -11.0, 358.0), ( 51.0,  -9.0, 374.5)],
            [2.5, 2.0, 1.4, 0.78],
            [
                ([( 30.0, -14.5, 337.0), ( 41.0, -16.5, 343.0), ( 49.0, -17.5, 350.0)], [1.35, 0.95, 0.62]),
                ([( 40.0, -12.0, 353.0), ( 36.0, -12.0, 367.0), ( 38.5, -11.0, 378.0)], [1.3, 0.9, 0.6]),
            ],
        ),
        # Side-flaring lower temple thorns (right & left)
        (
            [(-17.5, -12.0, 317.0), (-32.0, -10.0, 326.0), (-44.0,  -9.0, 335.0)],
            [1.9, 1.35, 0.72],
            [([(-32.0, -10.0, 326.0), (-38.0, -11.0, 338.0)], [1.05, 0.6])],
        ),
        (
            [( 17.5, -12.0, 317.0), ( 33.0,  -9.5, 327.0), ( 46.0,  -8.5, 336.5)],
            [1.9, 1.35, 0.72],
            [([( 33.0,  -9.5, 327.0), ( 39.0, -10.5, 339.5)], [1.05, 0.6])],
        ),
        # Back-crown thorns so NE back-3/4 silhouette is equally thorny & regal!
        (
            [(-11.0,  -1.0, 317.0), (-18.0,   4.0, 340.0), (-22.0,   8.0, 362.0)],
            [2.1, 1.5, 0.75],
            [([(-18.0, 4.0, 340.0), (-26.0, 5.0, 350.0)], [1.1, 0.62])],
        ),
        (
            [( 11.0,  -1.0, 317.0), ( 18.5,   4.5, 341.0), ( 23.0,   8.5, 364.0)],
            [2.1, 1.5, 0.75],
            [([( 18.5, 4.5, 341.0), ( 27.0, 5.5, 351.0)], [1.1, 0.62])],
        ),
        (
            [(  0.0,   3.0, 317.0), (  1.0,   9.0, 342.0), ( -1.0,  12.0, 364.0)],
            [2.0, 1.45, 0.72],
            [],
        ),
    ]
    for p_idx, (mpts, mrads, subs) in enumerate(crown_prongs):
        _add_organic_spline(
            canvas, mpts, mrads, TWIG_CROWN_PAL,
            mat=MAT_BARK, part=PART_CROWN, seed=730 + p_idx * 17,
            noise_amp=0.38, noise_scale=(2.4, 2.4, 3.8), smin_k=0.6, subdiv=3, moss_cap=True, moss_thresh=0.58,
        )
        for s_idx, (spts, srads) in enumerate(subs):
            _add_organic_spline(
                canvas, spts, srads, TWIG_CROWN_PAL,
                mat=MAT_BARK, part=PART_CROWN, seed=780 + p_idx * 19 + s_idx * 5,
                noise_amp=0.28, noise_scale=(2.2, 2.2, 3.2), smin_k=0.5, subdiv=3,
            )

    # Subtle dripping moss strands hanging off outer crown branches
    _add_moss_drip(canvas, (-36.0, -14.0, 343.0), length=24.0, r_top=1.15, r_bot=0.5, sway_x=-2.0, part=PART_CROWN, seed=791)
    _add_moss_drip(canvas, ( 37.0, -13.5, 344.0), length=26.0, r_top=1.15, r_bot=0.5, sway_x=2.2, part=PART_CROWN, seed=793)


# -----------------------------------------------------------------------------
# Zone 6: Outstretched Arms, Clawed Hands & Dripping Shredded Sleeve Tatters
# -----------------------------------------------------------------------------

def _add_clawed_witch_hand(
    canvas: VoxelCanvas,
    wrist: tuple[float, float, float],
    palm_dir: tuple[float, float, float],
    up_dir: tuple[float, float, float],
    side_sign: float,
    pose: str,  # "cast" or "grip"
    part: int,
    seed: int,
):
    """Sculpt a slender gaunt female witch hand with 5 articulated bony clawed fingers."""
    w = np.asarray(wrist, dtype=np.float32)
    f = np.asarray(palm_dir, dtype=np.float32)
    f = f / max(float(np.linalg.norm(f)), 1e-6)
    u = np.asarray(up_dir, dtype=np.float32)
    u = u - f * float(np.dot(u, f))
    u = u / max(float(np.linalg.norm(u)), 1e-6)
    r = np.cross(f, u) * np.float32(side_sign)
    r = r / max(float(np.linalg.norm(r)), 1e-6)

    palm_c = w + f * 6.8
    # Build palm + 5 individually sculpted slender fingers
    sl, x, y, z = canvas.bbox_slice(
        float(palm_c[0]) - 24, float(palm_c[0]) + 24,
        float(palm_c[1]) - 24, float(palm_c[1]) + 24,
        float(palm_c[2]) - 22, float(palm_c[2]) + 26,
    )
    if sl is None:
        return

    # Slender flattened palm
    p0 = w
    p1 = w + f * 10.5
    d_hand = sd_tapered_capsule(x, y, z, p0[0], p0[1], p0[2], p1[0], p1[1], p1[2], 4.2, 4.8)
    # Slight metacarpal width
    d_meta = sd_tapered_capsule(
        x, y, z,
        float(p1[0] - r[0] * 3.8), float(p1[1] - r[1] * 3.8), float(p1[2] - r[2] * 3.8),
        float(p1[0] + r[0] * 3.8), float(p1[1] + r[1] * 3.8), float(p1[2] + r[2] * 3.8),
        2.7, 2.7,
    )
    d_hand = smin(d_hand, d_meta, k=1.4)

    if pose == "cast":
        # Upturned dramatic splayed witch fingers cradling the hex fire!
        finger_specs = [
            # (lateral, splay_r, len1, curl_u1, len2, curl_u2, rad)
            (-4.2, -0.35, 6.2, 2.8, 5.2, 5.5, 1.35),  # index
            (-1.6, -0.10, 7.0, 2.6, 5.8, 6.0, 1.38),  # middle
            ( 1.2,  0.14, 6.4, 2.8, 5.4, 5.6, 1.32),  # ring
            ( 3.8,  0.38, 5.2, 3.0, 4.4, 5.0, 1.18),  # pinky
        ]
        for lat, spr, l1, cu1, l2, cu2, rad in finger_specs:
            base = p1 + r * lat
            dir1 = f + r * spr
            dir1 = dir1 / max(float(np.linalg.norm(dir1)), 1e-6)
            knuck = base + dir1 * l1 + u * cu1
            tip = knuck + dir1 * (l2 * 0.52) + u * cu2
            claw = tip + u * 2.2 - dir1 * 1.2
            d_f1 = sd_tapered_capsule(x, y, z, base[0], base[1], base[2], knuck[0], knuck[1], knuck[2], rad, rad * 0.85)
            d_f2 = sd_tapered_capsule(x, y, z, knuck[0], knuck[1], knuck[2], tip[0], tip[1], tip[2], rad * 0.85, rad * 0.62)
            d_cl = sd_tapered_capsule(x, y, z, tip[0], tip[1], tip[2], claw[0], claw[1], claw[2], rad * 0.58, 0.45)
            d_hand = smin(d_hand, smin(d_f1, smin(d_f2, d_cl, k=0.45), k=0.55), k=0.75)

        # Opposed thumb curling inward & upward
        tb = w + f * 4.5 - r * 4.2 + u * 1.0
        tm = tb + f * 3.8 - r * 3.6 + u * 3.8
        tt = tm + f * 2.2 - r * 1.2 + u * 4.6
        d_t1 = sd_tapered_capsule(x, y, z, tb[0], tb[1], tb[2], tm[0], tm[1], tm[2], 1.55, 1.25)
        d_t2 = sd_tapered_capsule(x, y, z, tm[0], tm[1], tm[2], tt[0], tt[1], tt[2], 1.25, 0.72)
        d_hand = smin(d_hand, smin(d_t1, d_t2, k=0.5), k=0.8)
    else:
        # Fingers wrapped firmly around the crooked wooden staff shaft!
        for lat, z_off in [(-3.6, 4.0), (-1.2, 1.4), (1.3, -1.2), (3.6, -3.8)]:
            base = p1 + u * z_off
            knuck = base + f * 5.0 - r * 2.2
            tip = knuck - f * 1.2 - r * 5.8
            d_f1 = sd_tapered_capsule(x, y, z, base[0], base[1], base[2], knuck[0], knuck[1], knuck[2], 1.45, 1.25)
            d_f2 = sd_tapered_capsule(x, y, z, knuck[0], knuck[1], knuck[2], tip[0], tip[1], tip[2], 1.25, 0.85)
            d_hand = smin(d_hand, smin(d_f1, d_f2, k=0.5), k=0.7)
        # Thumb wrapping around front of staff
        tb = w + f * 4.5 + u * 4.2
        tt = tb + f * 5.2 - r * 3.8 - u * 1.2
        d_th = sd_tapered_capsule(x, y, z, tb[0], tb[1], tb[2], tt[0], tt[1], tt[2], 1.55, 0.95)
        d_hand = smin(d_hand, d_th, k=0.75)

    mottled_fill(canvas, sl, x, y, z, d_hand <= 0.0, SKIN_HAG_PAL, mat=MAT_HAG_SKIN, part=part, scale=(2.8, 2.8, 3.0), seed=seed)


def _build_arms_and_tatters(canvas: VoxelCanvas):
    """Zone 6: Slender outstretched casting arms with generous negative space & dripping shredded sleeves."""
    # --- 6A. Right Arm (-X, extending cleanly outward to grip the crooked staff!) ---
    r_sh = (-32.0, -8.0, 249.0)
    r_el = (-66.0, -13.0, 218.0)
    r_wr = (-96.0, -23.0, 224.0)

    # Gaunt upper arm & slender forearm (clearly readable bones/sinew + torn fitted upper sleeve)
    _add_organic_spline(
        canvas, [r_sh, (-49.0, -10.5, 232.0), r_el], [7.2, 5.6, 5.2], SKIN_HAG_PAL,
        mat=MAT_HAG_SKIN, part=PART_ARM_R_UPPER, seed=801, noise_amp=0.35, subdiv=3,
    )
    _add_organic_spline(
        canvas, [r_el, (-81.0, -18.5, 220.0), r_wr], [5.1, 4.4, 3.8], SKIN_HAG_PAL,
        mat=MAT_HAG_SKIN, part=PART_ARM_R_LOWER, seed=805, noise_amp=0.30, subdiv=3,
    )
    # Torn rotting cloth upper sleeve wrapping shoulder-to-elbow
    _add_organic_spline(
        canvas, [(-34.0, -7.5, 250.0), (-51.0, -10.5, 233.0), (-64.0, -13.0, 220.0)],
        [9.2, 7.6, 6.8], RAG_UMBER_PAL,
        mat=MAT_RAG, part=PART_ARM_R_UPPER, seed=809, noise_amp=0.75, subdiv=3, moss_cap=True,
    )
    # Right hand firmly gripping the staff at (-104, -26, 226)
    _add_clawed_witch_hand(
        canvas, wrist=r_wr, palm_dir=(-0.94, -0.32, 0.12), up_dir=(0.0, 0.0, 1.0),
        side_sign=-1.0, pose="grip", part=PART_ARM_R_LOWER, seed=813,
    )

    # Thin dripping shredded sleeve tatters hanging vertically off right elbow & forearm (open air between!)
    r_tatters = [
        ([(-56.0, -11.0, 226.0), (-57.0, -11.0, 192.0), (-59.0, -9.0, 162.0)], 8.0, 3.2, 2.3, -10.0),
        ([(-68.0, -14.0, 218.0), (-70.0, -14.5, 180.0), (-72.0, -12.0, 144.0)], 9.5, 3.6, 2.4, -18.0),
        ([(-82.0, -19.0, 219.0), (-83.0, -19.5, 188.0), (-84.5, -18.0, 160.0)], 6.5, 2.6, 2.1, -24.0),
    ]
    for idx, (pts, wt, wb, th, yw) in enumerate(r_tatters):
        _add_tattered_cloth_strip(
            canvas, pts, w_top=wt, w_bot=wb, thick=th, yaw_deg=yw,
            pal=RAG_UMBER_PAL, moss_frac=0.45, fray_holes=0.38,
            part=PART_TATTERS_R, seed=820 + idx * 13,
        )
    _add_moss_drip(canvas, (-63.0, -12.5, 220.0), length=58.0, r_top=1.6, r_bot=0.55, sway_x=-2.5, part=PART_TATTERS_R, seed=829)
    _add_moss_drip(canvas, (-76.0, -17.0, 218.0), length=46.0, r_top=1.4, r_bot=0.50, sway_x=-1.5, part=PART_TATTERS_R, seed=831)

    # --- 6B. Left Arm (+X, gracefully outstretched & bent upward — iconic *Swamp Sorceress* casting pose!) ---
    l_sh = (32.0, -8.0, 249.0)
    l_el = (65.0, -14.0, 219.0)
    l_wr = (102.0, -26.0, 250.0)

    _add_organic_spline(
        canvas, [l_sh, (49.0, -11.5, 232.0), l_el], [7.2, 5.8, 5.4], SKIN_HAG_PAL,
        mat=MAT_HAG_SKIN, part=PART_ARM_L_UPPER, seed=841, noise_amp=0.35, subdiv=3,
    )
    _add_organic_spline(
        canvas, [l_el, (84.0, -21.0, 233.0), l_wr], [5.2, 4.4, 3.8], SKIN_HAG_PAL,
        mat=MAT_HAG_SKIN, part=PART_ARM_L_LOWER, seed=845, noise_amp=0.30, subdiv=3,
    )
    # Draped rotting ragged sleeve wrapping shoulder past elbow & flaring softly toward dripping tatters
    _add_organic_spline(
        canvas, [(33.0, -7.5, 250.0), (50.0, -11.0, 233.0), (66.0, -14.5, 220.0), (79.0, -19.0, 228.0)],
        [9.8, 8.6, 8.2, 6.2], RAG_UMBER_PAL,
        mat=MAT_RAG, part=PART_ARM_L_UPPER, seed=849, noise_amp=0.80, subdiv=3, moss_cap=True,
    )
    # Torn cloth wrap cuff near left wrist
    _add_organic_spline(
        canvas, [(87.0, -21.5, 236.0), (95.0, -24.0, 243.0), (99.0, -25.2, 247.0)],
        [5.5, 5.0, 4.7], LEATHER_WRAP_PAL,
        mat=MAT_BARK, part=PART_ARM_L_LOWER, seed=853, noise_amp=0.45, subdiv=2,
    )
    # Upturned clawed left casting hand cradling the B&W hex fire!
    _add_clawed_witch_hand(
        canvas, wrist=l_wr, palm_dir=(0.86, -0.34, 0.36), up_dir=(-0.34, -0.10, 0.94),
        side_sign=1.0, pose="cast", part=PART_ARM_L_LOWER, seed=857,
    )

    # --- 6C. Signature Dripping Shredded Sleeve Tatters, Moss Curtains & Bone-Bead Chains (Left Arm!) ---
    # Hanging vertically downward from left elbow & forearm into wide-open negative space (exact reference look!)
    l_tatters = [
        ([(55.0, -10.0, 229.0), (56.0, -10.0, 188.0), (58.0, -8.5, 148.0)], 9.0, 3.4, 2.3, 14.0),
        ([(67.0, -12.5, 222.0), (69.0, -13.0, 174.0), (71.0, -11.5, 124.0)], 10.5, 3.8, 2.4, 20.0),
        ([(80.0, -16.5, 232.0), (82.0, -17.0, 186.0), (84.0, -16.0, 138.0)], 8.5, 3.0, 2.2, 24.0),
        ([(92.0, -21.0, 242.0), (94.0, -21.5, 202.0), (95.5, -20.5, 164.0)], 6.8, 2.5, 2.1, 28.0),
    ]
    for idx, (pts, wt, wb, th, yw) in enumerate(l_tatters):
        _add_tattered_cloth_strip(
            canvas, pts, w_top=wt, w_bot=wb, thick=th, yaw_deg=yw,
            pal=RAG_UMBER_PAL if idx % 2 == 0 else RAG_DEEP_PAL,
            moss_frac=0.52, fray_holes=0.38,
            part=PART_TATTERS_L, seed=860 + idx * 13,
        )

    # Long vertical wet olive-ochre moss drips hanging from left forearm & wrist
    _add_moss_drip(canvas, (62.0, -11.5, 224.0), length=82.0, r_top=1.65, r_bot=0.55, sway_x=2.5, part=PART_TATTERS_L, seed=871)
    _add_moss_drip(canvas, (75.0, -15.0, 228.0), length=96.0, r_top=1.55, r_bot=0.52, sway_x=3.0, part=PART_TATTERS_L, seed=873)
    _add_moss_drip(canvas, (87.0, -19.5, 238.0), length=76.0, r_top=1.40, r_bot=0.50, sway_x=2.0, part=PART_TATTERS_L, seed=875)
    _add_moss_drip(canvas, (99.0, -24.0, 249.0), length=58.0, r_top=1.25, r_bot=0.48, sway_x=1.5, part=PART_TATTERS_L, seed=877)

    # 2 Iconic Dangling Bone-Bead Cord Chains hanging down from left forearm (directly from *2. The Swamp Sorceress*!)
    _add_bone_bead_chain(
        canvas,
        [(84.0, -18.0, 235.0), (85.0, -19.0, 188.0), (86.0, -18.5, 138.0)],
        n_beads=8, bead_r=1.55, cord_r=0.78, part=PART_TATTERS_L, seed=881,
    )
    _add_bone_bead_chain(
        canvas,
        [(95.0, -22.5, 245.0), (96.5, -23.5, 200.0), (98.0, -23.0, 152.0)],
        n_beads=7, bead_r=1.45, cord_r=0.75, part=PART_TATTERS_L, seed=887,
    )


# -----------------------------------------------------------------------------
# Zone 7: Tall Crooked Branch Staff + Open Woven Dreamcatcher Hoop + 2 Skulls
# -----------------------------------------------------------------------------

def _build_staff_and_dreamcatcher(canvas: VoxelCanvas):
    """Zone 7: Iconic crooked branch staff with open woven gnarled-twig dreamcatcher hoop & 2 dangling skulls."""
    # --- 7A. Tall Slender Crooked Branch Shaft (Z = 0..312v, passing cleanly through right hand!) ---
    staff_pts = [
        (-86.0, -23.0,   0.0),
        (-91.0, -24.5,  62.0),
        (-96.0, -23.5, 128.0),
        (-101.0, -25.5, 184.0),
        (-104.0, -26.0, 226.0),  # Right hand grip!
        (-109.0, -26.5, 266.0),
        (-116.0, -28.0, 306.0),  # Neck of dreamcatcher hoop
    ]
    staff_rads = [4.8, 4.1, 3.8, 3.6, 3.6, 3.9, 4.3]
    _add_organic_spline(
        canvas, staff_pts, staff_rads, BARK_DARK_PAL,
        mat=MAT_BARK, part=PART_STAFF, seed=901, noise_amp=0.68,
        noise_scale=(3.0, 3.0, 5.2), smin_k=0.85, subdiv=4, z_floor=0.0, moss_cap=True,
    )

    # Twisted climbing bog vine spiraling up the crooked staff shaft
    vine_pts = []
    for k in range(21):
        f = k / 20.0
        idx_f = f * (len(staff_pts) - 1)
        i0 = min(int(math.floor(idx_f)), len(staff_pts) - 2)
        t = idx_f - i0
        px = staff_pts[i0][0] * (1.0 - t) + staff_pts[i0 + 1][0] * t
        py = staff_pts[i0][1] * (1.0 - t) + staff_pts[i0 + 1][1] * t
        pz = staff_pts[i0][2] * (1.0 - t) + staff_pts[i0 + 1][2] * t
        ang = f * math.pi * 2.0 * 3.5
        vine_pts.append((px + math.cos(ang) * 4.4, py + math.sin(ang) * 4.4, pz))
    _add_organic_spline(
        canvas, vine_pts, [1.25] * len(vine_pts), TWIG_CROWN_PAL,
        mat=MAT_BARK, part=PART_STAFF, seed=907, noise_amp=0.22, subdiv=2, z_floor=4.0,
    )

    # Small gnarly side-sprout & mini bone-knot just below the hoop
    _add_organic_spline(
        canvas,
        [(-110.0, -26.5, 274.0), (-102.0, -27.5, 286.0), (-97.0, -28.0, 297.0)],
        [2.2, 1.5, 0.75], TWIG_CROWN_PAL,
        mat=MAT_BARK, part=PART_STAFF, seed=911, noise_amp=0.32, subdiv=3,
    )
    _add_detailed_skull(
        canvas, -108.5, -31.0, 282.0,
        scale=0.82, pitch_deg=-8.0, yaw_deg=-18.0, roll_deg=12.0,
        with_jaw=False, pal=BONE_SKULL_PAL, mat=MAT_BONE,
        part=PART_STAFF, seed=913,
    )

    # --- 7B. Iconic Open Woven Gnarled-Twig DREAMCATCHER HOOP (Z = 306..382v) ---
    # Centered at (-121, -28, 344), wide open circular ring tilted -30 deg around Z so its FULL
    # circular dreamcatcher aperture & crisscrossing web spokes face squarely toward the SE camera!
    hcx, hcy, hcz = -121.0, -28.0, 344.0
    hrx, hrz = 34.0, 36.0
    tilt = math.radians(-30.0)
    ct, st = math.cos(tilt), math.sin(tilt)

    def _hoop_pt(ang: float, r_mul: float = 1.0, off_y: float = 0.0, wob: float = 0.0):
        lx = math.cos(ang) * (hrx * r_mul + wob)
        lz = math.sin(ang) * (hrz * r_mul + wob)
        ly = off_y
        return (hcx + lx * ct - ly * st, hcy + lx * st + ly * ct, hcz + lz)

    # Primary gnarled outer branch ring (woven from 2 intertwined twisted branches!)
    ring1 = [_hoop_pt((k / 24.0) * math.pi * 2.0, 1.0, math.sin(k * 0.8) * 1.4, math.cos(k * 1.3) * 1.6) for k in range(25)]
    ring2 = [_hoop_pt((k / 24.0) * math.pi * 2.0, 1.05, -math.sin(k * 0.8 + 1.1) * 1.8, math.sin(k * 1.7) * 1.9) for k in range(25)]
    _add_organic_spline(
        canvas, ring1, [3.2] * len(ring1), BARK_DARK_PAL,
        mat=MAT_BARK, part=PART_STAFF, seed=917, noise_amp=0.58, subdiv=2, moss_cap=True,
    )
    _add_organic_spline(
        canvas, ring2, [2.1] * len(ring2), TWIG_CROWN_PAL,
        mat=MAT_BARK, part=PART_STAFF, seed=921, noise_amp=0.45, subdiv=2,
    )

    # 8 Delicate outward thorny twig spikes sprouting around the rim of the dreamcatcher hoop
    for idx, ang_deg in enumerate([20, 62, 108, 148, 186, 224, 305, 342]):
        ang = math.radians(ang_deg)
        p0 = _hoop_pt(ang, 1.0)
        p1 = _hoop_pt(ang + 0.08, 1.24, math.sin(idx * 1.3) * 2.0)
        p2 = _hoop_pt(ang + 0.16, 1.42, math.cos(idx * 1.7) * 3.0)
        _add_organic_spline(
            canvas, [p0, p1, p2], [1.9, 1.2, 0.62], TWIG_CROWN_PAL,
            mat=MAT_BARK, part=PART_STAFF, seed=930 + idx * 7, noise_amp=0.25, subdiv=2,
        )

    # Thin crisscrossing sinew/bone web spokes inside the hoop (leaving MASSIVE open negative space!)
    # 8 razor-thin radial spokes (1.15v) connecting outer ring to an inner web ring (r=0.48) around the magic orb!
    inner_ring = [_hoop_pt((k / 16.0) * math.pi * 2.0, 0.50, 0.0, math.sin(k * 1.5) * 0.8) for k in range(17)]
    _add_organic_spline(
        canvas, inner_ring, [1.05] * len(inner_ring), BONE_AGED_PAL,
        mat=MAT_BONE, part=PART_STAFF, seed=941, noise_amp=0.14, subdiv=2,
    )
    for k in range(8):
        ang = (k / 8.0) * math.pi * 2.0 + 0.22
        p_out = _hoop_pt(ang, 0.98)
        p_mid = _hoop_pt(ang + 0.14, 0.50)
        _add_organic_spline(
            canvas, [p_out, p_mid], [1.10, 0.95], BONE_AGED_PAL,
            mat=MAT_BONE, part=PART_STAFF, seed=945 + k * 3, noise_amp=0.10, subdiv=2,
        )

    # --- 7C. Two Small Bleached Skulls Dangling on Thin Cords Below the Dreamcatcher Hoop! ---
    # Directly matching *2. The Swamp Sorceress*!
    # Outer-left dangling skull (lower)
    d1_top = _hoop_pt(math.radians(212.0), 1.02)
    d1_bot = (d1_top[0] - 4.0, d1_top[1] - 1.0, d1_top[2] - 42.0)
    _add_organic_spline(
        canvas, [d1_top, (d1_top[0] - 2.0, d1_top[1], d1_top[2] - 20.0), d1_bot],
        [0.95, 0.88, 0.85], BARK_DARK_PAL, mat=MAT_BARK, part=PART_STAFF, seed=961, noise_amp=0.12, subdiv=2,
    )
    _add_detailed_skull(
        canvas, d1_bot[0], d1_bot[1], d1_bot[2] - 4.0,
        scale=0.96, pitch_deg=-4.0, yaw_deg=-15.0, roll_deg=8.0,
        with_jaw=False, pal=BONE_SKULL_PAL, mat=MAT_BONE,
        part=PART_STAFF, seed=963,
    )
    # Tiny bone tassel below outer dangling skull
    _add_bone_bead_chain(
        canvas, [(d1_bot[0], d1_bot[1], d1_bot[2] - 11.0), (d1_bot[0] - 1.0, d1_bot[1], d1_bot[2] - 28.0)],
        n_beads=3, bead_r=1.45, cord_r=0.75, part=PART_STAFF, seed=965,
    )

    # Inner-bottom dangling skull (higher)
    d2_top = _hoop_pt(math.radians(244.0), 1.02)
    d2_bot = (d2_top[0] - 2.0, d2_top[1] - 1.0, d2_top[2] - 28.0)
    _add_organic_spline(
        canvas, [d2_top, (d2_top[0] - 1.0, d2_top[1], d2_top[2] - 14.0), d2_bot],
        [0.90, 0.85, 0.82], BARK_DARK_PAL, mat=MAT_BARK, part=PART_STAFF, seed=967, noise_amp=0.12, subdiv=2,
    )
    _add_detailed_skull(
        canvas, d2_bot[0], d2_bot[1], d2_bot[2] - 3.5,
        scale=0.86, pitch_deg=-6.0, yaw_deg=10.0, roll_deg=-6.0,
        with_jaw=False, pal=BONE_SKULL_PAL, mat=MAT_BONE,
        part=PART_STAFF, seed=969,
    )


# -----------------------------------------------------------------------------
# Zone 8: Delicate, Wispy, Non-Blocky Stark BLACK & WHITE Arcane Magic
# -----------------------------------------------------------------------------

def _build_bw_magic(canvas: VoxelCanvas):
    """Zone 8: Ultra-delicate silk-thin obsidian-black void smoke + crisp pure lunar-white hex fire & sparks."""
    # --- 8A. Inside the Staff Dreamcatcher Hoop (center = (-121, -28, 344)) ---
    scx, scy, scz = -121.0, -28.0, 344.0
    sl, x, y, z = canvas.bbox_slice(scx - 24, scx + 24, scy - 22, scy + 22, scz - 24, scz + 24)
    if sl is not None:
        dist = np.sqrt((x - np.float32(scx)) ** 2 + (y - np.float32(scy)) ** 2 + (z - np.float32(scz)) ** 2)
        n_orb = value_noise_3d(x, y, z, scale=(2.6, 2.6, 2.6), seed=971)
        # Crisp, jewel-bright lunar-white core orb suspended in generous open negative space inside the hoop!
        core_m = dist <= np.float32(4.6)
        halo_m = (dist > np.float32(4.6)) & (dist <= np.float32(6.6)) & (n_orb > np.float32(0.46))
        canvas.fill_mask(sl, halo_m, color=WHITE_MID_LIN, mat=MAT_WHITE_MAGIC, part=PART_MAGIC_STAFF)
        canvas.fill_mask(sl, core_m, color=WHITE_CORE_LIN, mat=MAT_WHITE_MAGIC, part=PART_MAGIC_STAFF)

    # 3 Silk-thin swirling obsidian-black void-smoke ribbons cradling the white lunar orb inside the hoop
    staff_black_wisps = [
        (
            [(scx - 10, scy - 4, scz - 14), (scx - 16, scy - 3, scz + 2), (scx - 4, scy + 5, scz + 18), (scx + 12, scy + 4, scz + 22), (scx + 18, scy + 1, scz + 34)],
            [1.65, 1.85, 1.45, 1.05, 0.60],
        ),
        (
            [(scx + 13, scy - 3, scz - 12), (scx + 17, scy + 2, scz + 5), (scx + 5, scy - 6, scz + 19), (scx - 11, scy - 5, scz + 28), (scx - 17, scy - 2, scz + 38)],
            [1.55, 1.75, 1.35, 0.98, 0.58],
        ),
        (
            [(scx - 4, scy + 6, scz - 17), (scx + 10, scy + 5, scz - 12), (scx + 15, scy - 5, scz + 6), (scx + 9, scy - 7, scz + 18)],
            [1.45, 1.60, 1.20, 0.65],
        ),
    ]
    for idx, (pts, rads) in enumerate(staff_black_wisps):
        _add_wispy_magic_ribbon(
            canvas, pts, rads, is_white=False, part=PART_MAGIC_STAFF, seed=975 + idx * 11, wisp_noise=0.38, gap_thresh=0.18,
        )

    # 3 Razor-thin luminous pure-white arcane filaments arcing gently across the open dreamcatcher web
    staff_white_wisps = [
        (
            [(scx, scy, scz + 5), (scx - 9, scy - 5, scz + 15), (scx - 17, scy - 4, scz + 24), (scx - 12, scy - 2, scz + 35)],
            [1.20, 0.98, 0.78, 0.52],
        ),
        (
            [(scx + 4, scy - 2, scz + 2), (scx + 14, scy - 4, scz + 12), (scx + 20, scy - 1, scz + 21)],
            [1.15, 0.90, 0.55],
        ),
        (
            [(scx - 4, scy - 3, scz - 4), (scx - 15, scy - 3, scz - 14), (scx - 22, scy - 1, scz - 6)],
            [1.10, 0.86, 0.54],
        ),
    ]
    for idx, (pts, rads) in enumerate(staff_white_wisps):
        _add_wispy_magic_ribbon(
            canvas, pts, rads, is_white=True, part=PART_MAGIC_STAFF, seed=990 + idx * 13, wisp_noise=0.28, gap_thresh=0.14,
        )

    # Tiny crisp 1.1..1.5v floating pure-white sparks & obsidian motes inside/around the dreamcatcher hoop
    _add_magic_sparks(
        canvas,
        [
            (scx - 19, scy - 6, scz + 8,  1.35, True),
            (scx + 18, scy - 5, scz + 13, 1.30, True),
            (scx - 6,  scy - 8, scz + 26, 1.45, True),
            (scx + 10, scy - 6, scz - 18, 1.25, True),
            (scx - 24, scy - 3, scz + 28, 1.35, False),
            (scx + 23, scy + 2, scz + 26, 1.40, False),
            (scx + 3,  scy - 7, scz + 40, 1.30, True),
            (scx - 16, scy + 4, scz - 20, 1.35, False),
            (scx + 15, scy - 4, scz + 32, 1.20, True),
            (scx - 26, scy - 2, scz - 2,  1.25, True),
        ],
        part=PART_MAGIC_STAFF,
    )

    # --- 8B. Rising Ethereal B&W Hex-Fire Wisps Above Upturned Left Palm (center ~(112, -31, 268)) ---
    hcx, hcy, hcz = 112.0, -31.0, 268.0
    # Crisp jewel-like pure-white flame heart right above her upturned palm (small & sharp, NOT a blob!)
    sl_h, x, y, z = canvas.bbox_slice(hcx - 12, hcx + 12, hcy - 12, hcy + 12, hcz - 8, hcz + 14)
    if sl_h is not None:
        d_heart = sd_tapered_capsule(x, y, z, hcx, hcy, hcz, hcx + 1.0, hcy - 0.5, hcz + 6.5, 3.2, 1.2)
        n_ht = value_noise_3d(x, y, z, scale=(2.4, 2.4, 3.0), seed=1011) - np.float32(0.5)
        core_m = (d_heart + n_ht * np.float32(0.6)) <= np.float32(0.0)
        halo_m = (d_heart + n_ht * np.float32(0.9)) <= np.float32(0.85)
        canvas.fill_mask(sl_h, halo_m & (~core_m), color=WHITE_MID_LIN, mat=MAT_WHITE_MAGIC, part=PART_MAGIC_HAND)
        canvas.fill_mask(sl_h, core_m, color=WHITE_CORE_LIN, mat=MAT_WHITE_MAGIC, part=PART_MAGIC_HAND)

    # Rising graceful, widely separated S-curving pure-white hex-fire wisps (silk-thin 1.45..0.55v!)
    hand_white_wisps = [
        # Main sweeping lunar-white S-curve wisp (Z = 272..354v)
        (
            [(hcx, hcy, hcz + 3), (hcx + 10, hcy - 4, hcz + 22), (hcx - 8, hcy - 2, hcz + 46), (hcx + 11, hcy + 1, hcz + 70), (hcx + 3, hcy + 2, hcz + 86)],
            [1.55, 1.35, 1.10, 0.82, 0.54],
        ),
        # Secondary curling fine inner white filament (spaced cleanly apart from main wisp!)
        (
            [(hcx - 5, hcy - 3, hcz + 3), (hcx - 15, hcy - 5, hcz + 20), (hcx - 9, hcy + 2, hcz + 40), (hcx + 2, hcy - 3, hcz + 58), (hcx - 5, hcy - 2, hcz + 72)],
            [1.25, 1.08, 0.88, 0.68, 0.50],
        ),
        # Delicate outer spark-ribbon curling past fingertips
        (
            [(hcx + 7, hcy - 4, hcz + 2), (hcx + 19, hcy - 5, hcz + 18), (hcx + 15, hcy + 1, hcz + 36), (hcx + 22, hcy + 2, hcz + 50)],
            [1.15, 0.95, 0.72, 0.50],
        ),
    ]
    for idx, (pts, rads) in enumerate(hand_white_wisps):
        _add_wispy_magic_ribbon(
            canvas, pts, rads, is_white=True, part=PART_MAGIC_HAND, seed=1020 + idx * 13, wisp_noise=0.35, gap_thresh=0.18,
        )

    # Intertwining pitch-black obsidian void-smoke ribbons curling gracefully in open space around white wisps!
    hand_black_wisps = [
        # Primary dramatic dark ink-smoke ribbon counter-twisting up to Z = 358v
        (
            [(hcx - 7, hcy + 3, hcz + 2), (hcx - 18, hcy + 3, hcz + 22), (hcx + 8, hcy - 6, hcz + 44), (hcx - 12, hcy - 4, hcz + 68), (hcx + 6, hcy + 1, hcz + 90)],
            [1.85, 1.95, 1.55, 1.10, 0.60],
        ),
        # Right-flank sweeping obsidian smoke wisp
        (
            [(hcx + 8, hcy + 3, hcz + 4), (hcx + 22, hcy + 1, hcz + 26), (hcx + 13, hcy - 7, hcz + 50), (hcx + 25, hcy - 2, hcz + 74)],
            [1.70, 1.80, 1.35, 0.62],
        ),
        # Delicate dark curl drifting softly down off her fingertips
        (
            [(hcx + 10, hcy - 4, hcz - 2), (hcx + 16, hcy - 5, hcz - 16), (hcx + 12, hcy - 3, hcz - 30)],
            [1.30, 1.05, 0.58],
        ),
    ]
    for idx, (pts, rads) in enumerate(hand_black_wisps):
        _add_wispy_magic_ribbon(
            canvas, pts, rads, is_white=False, part=PART_MAGIC_HAND, seed=1040 + idx * 17, wisp_noise=0.42, gap_thresh=0.20,
        )

    # 20 Tiny crisp 1.1..1.5v floating pure-white arcane sparks & obsidian embers around her casting hand
    _add_magic_sparks(
        canvas,
        [
            (hcx - 17, hcy - 6, hcz + 14, 1.35, True),
            (hcx + 22, hcy - 5, hcz + 18, 1.30, True),
            (hcx - 10, hcy - 8, hcz + 32, 1.40, True),
            (hcx + 18, hcy - 4, hcz + 40, 1.35, True),
            (hcx - 21, hcy - 2, hcz + 46, 1.40, False),
            (hcx + 27, hcy - 3, hcz + 50, 1.30, True),
            (hcx - 2,  hcy - 6, hcz + 62, 1.45, True),
            (hcx + 16, hcy + 2, hcz + 64, 1.45, False),
            (hcx - 16, hcy - 4, hcz + 76, 1.30, True),
            (hcx + 11, hcy - 5, hcz + 82, 1.35, True),
            (hcx - 5,  hcy + 3, hcz + 92, 1.35, False),
            (hcx + 18, hcy - 2, hcz + 90, 1.25, True),
            (hcx + 25, hcy - 6, hcz + 30, 1.35, False),
            (hcx - 14, hcy + 4, hcz + 26, 1.25, True),
            (hcx + 5,  hcy - 9, hcz + 16, 1.25, True),
            (hcx + 23, hcy - 5, hcz + 6,  1.20, True),
            (hcx - 12, hcy - 6, hcz - 6,  1.25, False),
            (hcx + 14, hcy - 6, hcz - 18, 1.25, True),
        ],
        part=PART_MAGIC_HAND,
    )

    # --- 8C. Subtle, Whisper-Thin Ground B&W Curse Mist Around Ground Skulls (never overpowering the feet!) ---
    ground_wisps = [
        ([(-80, -34, 12), (-62, -40, 19), (-44, -44, 15), (-32, -36, 22)], [1.10, 0.95, 0.80, 0.52], True),
        ([(-76, -38, 10), (-56, -44, 17), (-36, -38, 22), (-22, -28, 29)], [1.45, 1.35, 1.05, 0.60], False),
        ([(66, -26, 12), (76, -24, 22), (62, -20, 31)], [1.05, 0.90, 0.52], True),
        ([(82, -20, 10), (70, -28, 19), (56, -26, 26)], [1.40, 1.20, 0.60], False),
    ]
    for idx, (pts, rads, is_w) in enumerate(ground_wisps):
        _add_wispy_magic_ribbon(
            canvas, pts, rads, is_white=is_w, part=PART_MAGIC_GROUND, seed=1070 + idx * 11, wisp_noise=0.35, gap_thresh=0.26,
        )

    _add_magic_sparks(
        canvas,
        [
            (-72, -36, 26, 1.25, True),
            (-44, -46, 20, 1.20, True),
            ( 74, -26, 28, 1.25, True),
            ( 58, -28, 18, 1.25, False),
            (-58, -36, 30, 1.30, False),
            ( 48,  52, 22, 1.20, True),
        ],
        part=PART_MAGIC_GROUND,
    )


# -----------------------------------------------------------------------------
# Boss Tactile Shading Baker (Protects Pure-White Magic AND Void-Black Ink!)
# -----------------------------------------------------------------------------

def _bake_boss_tactile_shading(canvas: VoxelCanvas) -> None:
    """Apply smooth crevice AO & subtle top-edge lift while protecting B&W magic and eyes."""
    occ = canvas.occ
    if not np.any(occ):
        return

    xs = np.where(occ.any(axis=(1, 2)))[0]
    ys = np.where(occ.any(axis=(0, 2)))[0]
    zs = np.where(occ.any(axis=(0, 1)))[0]
    pad = 6
    x0, x1 = max(0, int(xs[0]) - pad), min(canvas.nx, int(xs[-1]) + pad + 1)
    y0, y1 = max(0, int(ys[0]) - pad), min(canvas.ny, int(ys[-1]) + pad + 1)
    z0, z1 = max(0, int(zs[0]) - pad), min(canvas.nz, int(zs[-1]) + pad + 1)
    sl = (slice(x0, x1), slice(y0, y1), slice(z0, z1))

    occ_sub = occ[sl]
    fn = face_neighbor_count(occ_sub)
    surf = occ_sub & (fn < 6)
    if not np.any(surf):
        return

    occ_f = occ_sub.astype(np.float32)
    si, sj, sk = np.where(surf)

    r_med = 5
    vol_med = np.float32((2 * r_med + 1) ** 3)
    dens_med = box_sum_3d(occ_f, r_med)[si, sj, sk] / vol_med

    r_sm = 2
    vol_sm = np.float32((2 * r_sm + 1) ** 3)
    dens_sm = box_sum_3d(occ_f, r_sm)[si, sj, sk] / vol_sm

    pocket_med = np.clip((dens_med - np.float32(0.36)) * np.float32(1.0 / 0.38), np.float32(0.0), np.float32(1.0))
    pocket_sm = np.clip((dens_sm - np.float32(0.40)) * np.float32(1.0 / 0.36), np.float32(0.0), np.float32(1.0))
    pocket = np.power(pocket_med * np.float32(0.62) + pocket_sm * np.float32(0.38), np.float32(1.15))
    tip_expose = np.clip((np.float32(0.30) - dens_sm) * np.float32(1.0 / 0.22), np.float32(0.0), np.float32(1.0))

    smooth = gaussian_smooth_3d(occ_f, sigma=1.9)
    sp = np.pad(smooth, 1, mode="constant", constant_values=0.0)
    gx = (sp[si + 2, sj + 1, sk + 1] - sp[si, sj + 1, sk + 1]) * np.float32(0.5)
    gy = (sp[si + 1, sj + 2, sk + 1] - sp[si + 1, sj, sk + 1]) * np.float32(0.5)
    gz = (sp[si + 1, sj + 1, sk + 2] - sp[si + 1, sj + 1, sk]) * np.float32(0.5)
    inv_g = np.float32(1.0) / np.sqrt(gx * gx + gy * gy + gz * gz + np.float32(1e-8))
    nz_s = -gz * inv_g

    up = np.clip(nz_s, np.float32(0.0), np.float32(1.0))
    down = np.clip(-nz_s, np.float32(0.0), np.float32(1.0))

    mat_s = canvas.mat[sl][si, sj, sk]
    part_s = canvas.part[sl][si, sj, sk]

    # Protect BOTH luminous white magic AND pitch-black void smoke from AO/lift washout!
    is_magic_part = (
        (part_s == PART_MAGIC_STAFF)
        | (part_s == PART_MAGIC_HAND)
        | (part_s == PART_MAGIC_GROUND)
        | (part_s == PART_EYES)
    )
    w = np.ones(len(si), dtype=np.float32)
    w[mat_s == MAT_EMISSIVE] = np.float32(0.0)
    w[is_magic_part] = np.float32(0.0)

    sh = w * (
        np.float32(0.32) * pocket
        + np.float32(0.16) * down * (np.float32(0.5) + np.float32(0.5) * pocket)
    )
    # Grungy damp swamp-crevice shadow tint
    mul_r = np.clip(np.float32(1.0) - np.float32(0.96) * sh, np.float32(0.36), np.float32(1.0))
    mul_g = np.clip(np.float32(1.0) - np.float32(0.92) * sh, np.float32(0.35), np.float32(1.0))
    mul_b = np.clip(np.float32(1.0) - np.float32(0.96) * sh, np.float32(0.34), np.float32(1.0))

    lift = w * (np.float32(0.15) * up + np.float32(0.08) * tip_expose * (np.float32(0.45) + np.float32(0.55) * up))
    mul_r = mul_r * (np.float32(1.0) + lift * np.float32(1.03))
    mul_g = mul_g * (np.float32(1.0) + lift * np.float32(1.02))
    mul_b = mul_b * (np.float32(1.0) + lift * np.float32(0.96))

    cols = canvas.rgb[sl][si, sj, sk]
    cols[:, 0] *= mul_r
    cols[:, 1] *= mul_g
    cols[:, 2] *= mul_b

    non_em = mat_s != MAT_EMISSIVE
    cols[non_em] = np.clip(cols[non_em], np.float32(0.0), np.float32(1.0))
    canvas.rgb[sl][si, sj, sk] = cols


# -----------------------------------------------------------------------------
# Main Boss Builder Entrypoint
# -----------------------------------------------------------------------------

def build_bog_witch() -> VoxelCanvas:
    """Build ultra-fine 3x-scale Bog Witch Boss v2 (~5.00u tall @ VOX_SIZE = 0.013u)."""
    canvas = VoxelCanvas.from_bounds(
        xmin=-172.0, xmax=160.0,
        ymin=-88.0, ymax=108.0,
        zmin=0.0, zmax=392.0,
    )

    # 1. Shallow bog mire ring, creeping roots, dead swamp reeds & 4 bleached skulls
    _build_ground_mire_debris(canvas)

    # 2. Slender exposed gaunt bony legs & bare muddy feet in dynamic stalking stride
    _build_gaunt_legs(canvas)

    # 3. Gaunt female torso, narrow waist, 3-skull belt, parted shredded skirt & right shoulder skull
    _build_torso_skirt_and_skulls(canvas)

    # 4. Long trailing tattered back cloak & rotting olive-ochre moss mantle (+Y behind her)
    _build_trailing_back_cloak(canvas)

    # 5. Slender neck, terrifying gaunt female face, wet stringy dark hair & thorny 3-skull crown
    _build_head_hair_and_crown(canvas)

    # 6. Outstretched casting arms, clawed hands & dripping shredded sleeve tatters / bone-beads
    _build_arms_and_tatters(canvas)

    # 7. Tall crooked branch staff + open woven dreamcatcher hoop + 2 dangling skulls
    _build_staff_and_dreamcatcher(canvas)

    # 8. Delicate wispy stark BLACK & WHITE arcane magic (staff hoop, casting hand & mire mist)
    _build_bw_magic(canvas)

    # Clean single-voxel stray spurs while protecting thin twigs, sparks, teeth, eyes & dangling cords
    protect = (
        (canvas.part == PART_MAGIC_STAFF)
        | (canvas.part == PART_MAGIC_HAND)
        | (canvas.part == PART_MAGIC_GROUND)
        | (canvas.part == PART_EYES)
        | (canvas.part == PART_HEAD_HAIR)
        | (canvas.part == PART_CROWN)
        | (canvas.part == PART_STAFF)
        | (canvas.part == PART_TATTERS_L)
        | (canvas.part == PART_TATTERS_R)
    )
    canvas.clean(protect_mask=protect, passes=1)

    # Bake smooth boss crevice AO & top edge lift
    _bake_boss_tactile_shading(canvas)
    return canvas


if __name__ == "__main__":
    import time
    t0 = time.perf_counter()
    c = build_bog_witch()
    dt = time.perf_counter() - t0
    st = c.stats()
    bb = st["bbox_voxels"]
    print(
        f"VOX Bog Witch v2: solid={st['solid_voxels']} exposed={st['exposed_voxels']} "
        f"dim={bb['width_v']*VOX_SIZE:.3f}W x {bb['depth_v']*VOX_SIZE:.3f}D x {bb['height_v']*VOX_SIZE:.3f}H u "
        f"({bb['width_v']}x{bb['depth_v']}x{bb['height_v']}v) Time={dt:.2f}s"
    )
