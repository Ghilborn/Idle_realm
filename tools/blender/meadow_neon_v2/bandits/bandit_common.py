"""IdleRealm Meadow Neon V2 — Shared Bandit Gear & Material Utilities on Hero V6 Male Base.

All sculpting operates strictly in Hero V6 Male's 300-voxel canonical coordinate space:
    - 1.0 unit = 1 voxel (body Z = 0..230, head Z = 226..278, canonical height = 300 -> 1.65u)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera (+Y: back)
    - +Z: up (flat soles strictly at Z = 0.0)

ZERO weapons are sculpted anywhere in this package. Hands stay 100% clean and weapon-free.
"""

from __future__ import annotations

import math
import numpy as np

from hero_v6.sdf_core import (
    MAT_CLOTH,
    MAT_EYE,
    MAT_GOLD,
    MAT_HAIR,
    MAT_LEATHER,
    MAT_SKIN,
    MAT_STEEL,
    VoxelCanvas,
    hex_to_lin,
    sd_box,
    sd_capsule,
    sd_curved_tuft,
    sd_ellipsoid,
    sd_elliptic_capsule,
    sd_rotated_ellipsoid,
    sd_rounded_box,
    sd_tapered_capsule,
    smax,
    smin,
    tuft_bbox,
)
from hero_v6.head_hair import PART_BROW, PART_EYE, PART_HAIR, PART_HEAD

# -----------------------------------------------------------------------------
# Bandit Equipment Part IDs (non-overlapping with Hero V6 body/head part IDs)
# -----------------------------------------------------------------------------

PART_TROUSERS = 30
PART_BOOTS = 31
PART_KNEE_GUARD = 32
PART_TUNIC = 33
PART_SKIRT = 34
PART_BELT = 35
PART_POUCH = 36
PART_PAULDRON = 37
PART_BRACER = 38
PART_GLOVE = 39
PART_HOOD = 40
PART_MASK = 41
PART_SCARF = 42
PART_CLOAK = 43
PART_QUIVER = 44
PART_FUR_MANTLE = 45
PART_HAT = 46
PART_BEARD = 47

# -----------------------------------------------------------------------------
# Pure Float32 Math & Color Ramp Helpers
# -----------------------------------------------------------------------------


def local_slice(
    xs: np.ndarray,
    ys: np.ndarray,
    zs: np.ndarray,
    xmin: float,
    xmax: float,
    ymin: float,
    ymax: float,
    zmin: float,
    zmax: float,
):
    """Return tight `(sub_sl, x, y, z)` float32 slice into a rig SDF buffer."""
    ix0 = int(np.searchsorted(xs, xmin, side="left"))
    ix1 = int(np.searchsorted(xs, xmax, side="right"))
    iy0 = int(np.searchsorted(ys, ymin, side="left"))
    iy1 = int(np.searchsorted(ys, ymax, side="right"))
    iz0 = int(np.searchsorted(zs, zmin, side="left"))
    iz1 = int(np.searchsorted(zs, zmax, side="right"))
    if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
        return None, None, None, None
    sub = (slice(ix0, ix1), slice(iy0, iy1), slice(iz0, iz1))
    return (
        sub,
        xs[ix0:ix1, None, None],
        ys[None, iy0:iy1, None],
        zs[None, None, iz0:iz1],
    )


def global_slice(parent_sl: tuple[slice, slice, slice], sub_sl: tuple[slice, slice, slice]):
    """Map a local rig sub-slice back onto the global `VoxelCanvas` slice."""
    return (
        slice(parent_sl[0].start + sub_sl[0].start, parent_sl[0].start + sub_sl[0].stop),
        slice(parent_sl[1].start + sub_sl[1].start, parent_sl[1].start + sub_sl[1].stop),
        slice(parent_sl[2].start + sub_sl[2].start, parent_sl[2].start + sub_sl[2].stop),
    )


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    """Hermite smoothstep in float32."""
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return t * t * (np.float32(3.0) - np.float32(2.0) * t)


def make_ramp(*hex_colors: str) -> np.ndarray:
    """Build an `(K, 3)` linear float32 RGB stop table from sRGB hex strings."""
    return np.stack([hex_to_lin(h) for h in hex_colors], axis=0).astype(np.float32)


def sample_ramp(stops: np.ndarray, tone: np.ndarray | float) -> np.ndarray:
    """Piecewise-linear float32 sampling across an `(K, 3)` linear RGB stop array."""
    k = stops.shape[0]
    t = np.clip(np.asarray(tone, dtype=np.float32), np.float32(0.0), np.float32(1.0))
    u = t * np.float32(k - 1)
    idx0 = np.minimum(u.astype(np.int32), np.int32(k - 2))
    frac = (u - idx0.astype(np.float32))[..., None]
    return (stops[idx0] + frac * (stops[idx0 + 1] - stops[idx0])).astype(np.float32)


def blend_rgb(base: np.ndarray, target: np.ndarray, w: np.ndarray | float) -> np.ndarray:
    """Linearly blend `(N, 3)` RGB array toward `(3,)` or `(N, 3)` target by weight `w`."""
    wf = np.clip(np.asarray(w, dtype=np.float32), np.float32(0.0), np.float32(1.0))
    if wf.ndim < base.ndim:
        wf = wf[..., None]
    tgt = target[None, :] if target.ndim == 1 else target
    return (base * (np.float32(1.0) - wf) + tgt * wf).astype(np.float32)


def weathering_noise(px: np.ndarray, py: np.ndarray, pz: np.ndarray, seed: float = 0.0) -> np.ndarray:
    """Deterministic organic multi-frequency weathering value in `[0, 1]` (albedo-only!)."""
    s = np.float32(seed)
    v = (
        np.float32(0.42) * np.sin(px * np.float32(0.21) + pz * np.float32(0.13) + s * np.float32(1.7))
        + np.float32(0.30) * np.cos(py * np.float32(0.27) - pz * np.float32(0.19) + px * np.float32(0.09) + s)
        + np.float32(0.18) * np.sin(px * np.float32(0.53) + py * np.float32(0.41) + pz * np.float32(0.37) - s * np.float32(2.3))
        + np.float32(0.10) * np.cos(px * np.float32(0.89) - py * np.float32(0.73) + pz * np.float32(0.61))
    )
    return np.clip(np.float32(0.5) + np.float32(0.5) * v, np.float32(0.0), np.float32(1.0))


# Shared Metallic & Material Ramps (AgX-safe linear RGB)
RAMP_IRON = make_ramp("#3A3E45", "#6B727D", "#A4ACB8", "#D6DDE8")
RAMP_BRONZE = make_ramp("#4A3420", "#7D5934", "#B3844E", "#DFB57C")
RAMP_GOLD = make_ramp("#6E4C18", "#A87B28", "#DCA83E", "#F8D476")
RAMP_DARK_LEATHER = make_ramp("#201510", "#3B261C", "#5B3C2B", "#7A543E")
RAMP_WORN_LEATHER = make_ramp("#2A1B12", "#4E3322", "#754F35", "#996B49")
RAMP_CHARCOAL_LEATHER = make_ramp("#181A1E", "#2A2D34", "#3F444E", "#585E6B")


# -----------------------------------------------------------------------------
# 1. Hair Tucking Utility (For Hoods & Hats — Zero Floating Hair Specks!)
# -----------------------------------------------------------------------------


def tuck_hair_for_headgear(
    canvas: VoxelCanvas,
    mode: str = "hood",
    hair_tint_ramp: np.ndarray | None = None,
) -> None:
    """Cleanly carve Hero V6 spiky hair so zero tufts poke through hoods or hats.

    mode == 'hood': removes all PART_HAIR outside the snug brow-fringe tucked inside hood.
    mode == 'hat': trims upper crown & wide side spikes above/around the hat seat,
                   preserving tidy sideburns & nape hair (and optionally re-tinting hair).
    """
    sl, x, y, z = canvas.bbox_slice(-36.0, 36.0, -34.0, 36.0, 228.0, 304.0)
    if sl is None:
        return

    is_hair = canvas.part[sl] == np.uint8(PART_HAIR)
    if not np.any(is_hair):
        return

    if mode == "hood":
        # Under a tight outlaw hood, remove all spiky hair except a tiny dark forehead shadow band
        keep = (y < np.float32(-12.5)) & (z >= np.float32(252.0)) & (z <= np.float32(258.0)) & (np.abs(x) < np.float32(13.5))
        carve = is_hair & (~keep)
        canvas.carve_mask(sl, carve)
        if np.any(is_hair & keep):
            canvas.rgb[sl][is_hair & keep] = hex_to_lin("#1D1612")
        return

    # mode == 'hat' (for Bandit Captain tricorne/cavalier hat)
    dx = x
    dy = y - np.float32(1.5)
    r_xy = np.sqrt(dx * dx + dy * dy)
    z_seat = np.minimum(np.float32(264.5) + np.float32(0.08) * (y + np.float32(10.0)), np.float32(267.5))
    tuck_upper = (z >= np.float32(256.0)) & (y > np.float32(-5.0)) & (r_xy > np.float32(20.2))
    tuck_side = (
        (z >= np.float32(242.0))
        & (z < np.float32(256.0))
        & (y > np.float32(-3.0))
        & (r_xy > np.float32(21.4) + (np.float32(256.0) - z) * np.float32(0.18))
    )
    tuck_top = z > z_seat
    carve = is_hair & (tuck_top | tuck_upper | tuck_side)
    canvas.carve_mask(sl, carve)

    # Flood-fill prune any disconnected floating hair specks
    sub_occ = canvas.occ[sl]
    sub_part = canvas.part[sl]
    rem_hair = sub_occ & (sub_part == np.uint8(PART_HAIR))
    if np.any(rem_hair):
        attached = sub_occ & (sub_part == np.uint8(PART_HEAD))
        frontier = attached.copy()
        for _ in range(40):
            nxt = np.zeros_like(frontier)
            nxt[1:, :, :] |= frontier[:-1, :, :]
            nxt[:-1, :, :] |= frontier[1:, :, :]
            nxt[:, 1:, :] |= frontier[:, :-1, :]
            nxt[:, :-1, :] |= frontier[:, 1:, :]
            nxt[:, :, 1:] |= frontier[:, :, :-1]
            nxt[:, :, :-1] |= frontier[:, :, 1:]
            nxt &= rem_hair & (~attached)
            if not np.any(nxt):
                break
            attached |= nxt
            frontier = nxt
        floating = rem_hair & (~attached)
        if np.any(floating):
            canvas.carve_mask(sl, floating)

        if hair_tint_ramp is not None:
            kept = canvas.occ[sl] & (canvas.part[sl] == np.uint8(PART_HAIR))
            if np.any(kept):
                ii, jj, kk = np.where(kept)
                pz = z[0, 0, kk]
                t_h = np.clip((pz - np.float32(236.0)) * np.float32(1.0 / 32.0), np.float32(0.0), np.float32(1.0))
                canvas.rgb[sl][ii, jj, kk] = sample_ramp(hair_tint_ramp, t_h)


# -----------------------------------------------------------------------------
# 2. Rugged Outlaw Trousers (Arm-Free `d_core`, Z = 44..154)
# -----------------------------------------------------------------------------


def sculpt_bandit_trousers(
    canvas: VoxelCanvas,
    rig: dict,
    cloth_ramp: np.ndarray,
    seed: float = 1.0,
) -> None:
    """Sculpt dark fitted outlaw trousers tucked cleanly into heavy boots (Z = 44..154)."""
    sl_core, d_core = rig["sl_core"], rig["d_core"]
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]

    sub, ux, uy, uz = local_slice(cx, cy, cz, -36.0, 36.0, -23.0, 23.0, 44.0, 155.0)
    if sub is None:
        return

    d_body = d_core[sub]
    ax = np.abs(ux)

    # Smooth trouser leg cylinders bridging knees and thighs without compression-legging look
    d_legs = np.full_like(d_body, np.float32(1e4))
    for sx in (-1.0, 1.0):
        d_shin = sd_elliptic_capsule(
            ux, uy, uz, sx * 15.8, 1.2, 44.0, sx * 15.2, 0.5, 82.0, 9.6, 10.1, 10.6, 11.0
        )
        d_thigh = sd_elliptic_capsule(
            ux, uy, uz, sx * 15.2, 0.5, 82.0, sx * 13.6, 0.5, 136.0, 10.6, 11.0, 14.0, 14.8
        )
        d_legs = np.minimum(d_legs, smin(d_shin, d_thigh, 2.8))

    below_crotch = np.float32(1.0) - smoothstep(114.0, 121.0, uz)
    inner_near = np.float32(1.0) - smoothstep(2.0, 7.2, ax)
    t_off = np.float32(2.35) - np.float32(0.75) * below_crotch * inner_near

    d_tr = smin(d_body - t_off, d_legs, 1.8)
    d_pelvis_front = sd_rounded_box(ux, uy, uz, 0.0, -5.0, 137.0, 18.0, 11.6, 11.0, r=3.8)
    d_tr = smin(d_tr, d_pelvis_front, 2.2)

    # Slight cloth blousing directly above boot cuffs (Z = 56..68)
    blouse = np.float32(0.75) * np.exp(-((uz - np.float32(62.5)) * np.float32(1.0 / 5.5)) ** 2)
    d_tr = d_tr - blouse

    d_tr = smax(d_tr, np.maximum(np.float32(45.0) - uz, uz - np.float32(154.0)), 0.25)
    # Keep inner-leg daylight clean
    d_gap = sd_ellipsoid(ux, uy, uz, 0.0, 0.0, 105.0, 2.2, 18.0, 17.0)
    d_tr = smax(d_tr, -d_gap, 0.5)

    mask = d_tr <= np.float32(0.0)
    if not np.any(mask):
        return

    g_sl = global_slice(sl_core, sub)
    ix, iy, iz = np.where(mask)
    px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]

    wn = weathering_noise(px, py, pz, seed=seed)
    folds = np.float32(0.5) + np.float32(0.5) * np.sin(
        pz * np.float32(0.24) + px * np.float32(0.14) + py * np.float32(0.10)
    )
    front_lift = np.clip((-py - np.float32(2.0)) * np.float32(1.0 / 16.0), np.float32(0.0), np.float32(1.0))
    tone = np.float32(0.24) + np.float32(0.32) * front_lift + np.float32(0.24) * folds + np.float32(0.20) * wn

    canvas.occ[g_sl][mask] = True
    canvas.mat[g_sl][mask] = np.uint8(MAT_CLOTH)
    canvas.part[g_sl][mask] = np.uint8(PART_TROUSERS)
    canvas.rgb[g_sl][mask] = sample_ramp(cloth_ramp, tone)


# -----------------------------------------------------------------------------
# 3. Heavy Cuffed & Strapped Outlaw Boots + Sculpted Knee Guards (Z = 0..92)
# -----------------------------------------------------------------------------


def sculpt_bandit_boots_and_knees(
    canvas: VoxelCanvas,
    rig: dict,
    boot_ramp: np.ndarray,
    cuff_ramp: np.ndarray,
    knee_ramp: np.ndarray,
    metal_ramp: np.ndarray,
    metal_mat: int = MAT_STEEL,
    seed: float = 2.0,
) -> None:
    """Sculpt heavy cuffed/strapped outlaw boots (grounded Z = 0..64) and riveted knee guards (Z = 73..92)."""
    sl_core, d_core = rig["sl_core"], rig["d_core"]
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]

    sub, ux, uy, uz = local_slice(cx, cy, cz, -36.0, 36.0, -28.0, 22.0, 0.0, 95.0)
    if sub is None:
        return
    g_sl = global_slice(sl_core, sub)
    d_body = d_core[sub]

    # --- A. Heavy Outlaw Boots (Z = 0..62) ---
    d_boot_all = np.full_like(d_body, np.float32(1e4))
    d_sole_all = np.full_like(d_body, np.float32(1e4))
    d_cuff_all = np.full_like(d_body, np.float32(1e4))
    d_strap_all = np.full_like(d_body, np.float32(1e4))
    d_buckle_all = np.full_like(d_body, np.float32(1e4))

    for sx in (-1.0, 1.0):
        # Chunky grounded boot sole + heel block (strictly Z >= 0.0!)
        d_sole_heel = sd_rounded_box(ux, uy, uz, sx * 16.4, 2.2, 3.0, 7.6, 8.0, 3.0, r=1.4)
        d_sole_fore = sd_rounded_box(ux, uy, uz, sx * 16.6, -11.5, 2.6, 8.8, 11.4, 2.6, r=1.6)
        d_sole = smin(d_sole_heel, d_sole_fore, 1.8)
        d_sole = np.maximum(d_sole, -uz)
        d_sole_all = np.minimum(d_sole_all, d_sole)

        # Armored / reinforced rounded toe box + vamp
        d_vamp = sd_ellipsoid(ux, uy, uz, sx * 16.6, -12.6, 6.2, 8.4, 10.6, 5.4)
        d_instep = sd_rotated_ellipsoid(ux, uy, uz, sx * 16.4, -2.5, 11.8, 7.6, 9.6, 6.4, rot=(-22.0, 0.0, 0.0))
        d_heel = sd_ellipsoid(ux, uy, uz, sx * 16.3, 4.2, 7.5, 7.2, 6.8, 6.8)
        d_foot = smin(d_vamp, smin(d_instep, d_heel, 2.2), 2.4)

        # Rugged boot shaft rising from ankle (Z=14) to upper calf (Z=54)
        d_shaft = sd_elliptic_capsule(
            ux, uy, uz, sx * 16.2, 1.6, 14.0, sx * 15.6, 1.2, 54.0, 7.8, 8.6, 10.2, 10.8
        )
        d_boot_one = smin(d_foot, d_shaft, 2.2)
        d_boot_one = np.maximum(d_boot_one, np.maximum(-uz, uz - np.float32(55.0)))
        d_boot_all = np.minimum(d_boot_all, d_boot_one)

        # Heavy folded/turned-down leather boot cuff (Z = 48..62, proud +2.4v)
        d_cuff = sd_elliptic_capsule(
            ux, uy, uz, sx * 15.6, 1.1, 49.0, sx * 15.4, 1.0, 61.5, 11.4, 11.8, 12.2, 12.5
        )
        # Subtle V-notch dip at front shin of boot cuff
        d_cuff_notch = sd_ellipsoid(ux, uy, uz, sx * 15.4, -11.5, 62.5, 3.6, 4.0, 3.6)
        d_cuff = smax(d_cuff, -d_cuff_notch, 0.8)
        d_cuff = smax(d_cuff, np.maximum(np.float32(47.8) - uz, uz - np.float32(62.2)), 0.35)
        d_cuff_all = np.minimum(d_cuff_all, d_cuff)

        # Two rugged horizontal leather boot straps (ankle Z=21, mid-shin Z=38)
        for sz_s, rx_s, ry_s in ((21.5, 8.8, 9.8), (37.5, 9.8, 10.6)):
            d_st = sd_elliptic_capsule(
                ux, uy, uz, sx * 16.0, 1.0, sz_s - 2.0, sx * 15.9, 1.0, sz_s + 2.0, rx_s, ry_s, rx_s, ry_s
            )
            d_st = smax(d_st, np.maximum(np.float32(sz_s - 2.0) - uz, uz - np.float32(sz_s + 2.0)), 0.2)
            d_strap_all = np.minimum(d_strap_all, d_st)

            # Outer metallic strap buckle
            d_bk = sd_rounded_box(ux, uy, uz, sx * (16.0 + rx_s + 0.3), -1.0, sz_s, 1.4, 2.6, 2.3, r=0.45)
            d_buckle_all = np.minimum(d_buckle_all, d_bk)

    # Combine boots (ensure bare foot skin inside boot is completely replaced)
    m_sole = d_sole_all <= np.float32(0.0)
    m_boot = (d_boot_all <= np.float32(0.0)) & (~m_sole)
    m_cuff = d_cuff_all <= np.float32(0.0)
    m_strap = d_strap_all <= np.float32(0.0)
    m_buckle = d_buckle_all <= np.float32(0.0)

    # Stamp sole (very dark treaded rubber/leather)
    if np.any(m_sole):
        ix, iy, iz = np.where(m_sole)
        pz = uz[0, 0, iz]
        c_sole = np.where(
            (pz < np.float32(2.2))[:, None],
            hex_to_lin("#191412")[None, :],
            hex_to_lin("#2B211B")[None, :],
        ).astype(np.float32)
        canvas.occ[g_sl][m_sole] = True
        canvas.mat[g_sl][m_sole] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_sole] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_sole] = c_sole

    # Stamp boot main shaft & vamp
    if np.any(m_boot):
        ix, iy, iz = np.where(m_boot)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=seed + 3.1)
        toe_hi = np.exp(-((py + np.float32(15.5)) * np.float32(1.0 / 6.0)) ** 2) * np.float32(0.28)
        h_grad = np.clip((pz - np.float32(4.0)) * np.float32(1.0 / 50.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.26) + np.float32(0.26) * h_grad + toe_hi + np.float32(0.22) * wn
        canvas.occ[g_sl][m_boot] = True
        canvas.mat[g_sl][m_boot] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_boot] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_boot] = sample_ramp(boot_ramp, tone)

    # Stamp boot top cuff
    if np.any(m_cuff):
        ix, iy, iz = np.where(m_cuff)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=seed + 7.4)
        rim = np.clip((pz - np.float32(55.0)) * np.float32(1.0 / 7.0), np.float32(0.0), np.float32(1.0))
        tone = np.float32(0.30) + np.float32(0.38) * rim + np.float32(0.22) * wn
        canvas.occ[g_sl][m_cuff] = True
        canvas.mat[g_sl][m_cuff] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_cuff] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_cuff] = sample_ramp(cuff_ramp, tone)

    # Stamp boot straps
    if np.any(m_strap):
        ix, iy, iz = np.where(m_strap)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=seed + 11.0)
        tone = np.float32(0.18) + np.float32(0.32) * wn
        canvas.occ[g_sl][m_strap] = True
        canvas.mat[g_sl][m_strap] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_strap] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_strap] = sample_ramp(RAMP_DARK_LEATHER, tone)

    # Stamp boot buckles
    if np.any(m_buckle):
        ix, iy, iz = np.where(m_buckle)
        pz = uz[0, 0, iz]
        tone = np.float32(0.55) + np.float32(0.30) * np.sin(pz * np.float32(0.5))
        canvas.occ[g_sl][m_buckle] = True
        canvas.mat[g_sl][m_buckle] = np.uint8(metal_mat)
        canvas.part[g_sl][m_buckle] = np.uint8(PART_BOOTS)
        canvas.rgb[g_sl][m_buckle] = sample_ramp(metal_ramp, tone)

    # --- B. Sculpted Armored Leather Knee Guards (Z = 72..92) ---
    d_knee_all = np.full_like(d_body, np.float32(1e4))
    d_knee_riv = np.full_like(d_body, np.float32(1e4))
    for sx in (-1.0, 1.0):
        # Curved front kneecap plate + rear tie strap
        d_cap = sd_rotated_ellipsoid(
            ux, uy, uz, sx * 15.2, -9.2, 82.5, 8.6, 5.2, 8.8, rot=(-6.0, 0.0, 0.0)
        )
        d_cap = smax(d_cap, -(d_body - np.float32(0.5)), 0.8)  # keep strictly outside inner knee
        # Rear knee strap
        d_kstrap = sd_elliptic_capsule(
            ux, uy, uz, sx * 15.2, 0.8, 79.5, sx * 15.2, 0.8, 84.5, 11.2, 11.4, 11.2, 11.4
        )
        d_kstrap = smax(d_kstrap, np.maximum(np.float32(79.5) - uz, uz - np.float32(84.5)), 0.25)
        d_knee_all = np.minimum(d_knee_all, np.minimum(d_cap, d_kstrap))

        # Two crisp metallic studs flanking kneecap
        for dx_r in (-4.4, 4.4):
            d_r = sd_ellipsoid(ux, uy, uz, sx * 15.2 + dx_r, -13.3, 83.0, 1.15, 1.15, 1.15)
            d_knee_riv = np.minimum(d_knee_riv, d_r)

    m_knee = d_knee_all <= np.float32(0.0)
    if np.any(m_knee):
        ix, iy, iz = np.where(m_knee)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=seed + 19.0)
        crest = np.exp(-((pz - np.float32(84.5)) * np.float32(1.0 / 5.5)) ** 2) * (py < np.float32(-6.0)).astype(np.float32)
        tone = np.float32(0.28) + np.float32(0.42) * crest + np.float32(0.22) * wn
        canvas.occ[g_sl][m_knee] = True
        canvas.mat[g_sl][m_knee] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_knee] = np.uint8(PART_KNEE_GUARD)
        canvas.rgb[g_sl][m_knee] = sample_ramp(knee_ramp, tone)

    m_kriv = d_knee_riv <= np.float32(0.0)
    if np.any(m_kriv):
        canvas.occ[g_sl][m_kriv] = True
        canvas.mat[g_sl][m_kriv] = np.uint8(metal_mat)
        canvas.part[g_sl][m_kriv] = np.uint8(PART_KNEE_GUARD)
        canvas.rgb[g_sl][m_kriv] = sample_ramp(metal_ramp, np.float32(0.75))


# -----------------------------------------------------------------------------
# 4. Strapped Leather Forearm Bracers & Weapon-Free Fingerless Wraps/Gloves
# -----------------------------------------------------------------------------


def sculpt_bandit_sleeves_bracers_gloves(
    canvas: VoxelCanvas,
    rig: dict,
    sleeve_ramp: np.ndarray,
    bracer_ramp: np.ndarray,
    glove_ramp: np.ndarray,
    metal_ramp: np.ndarray,
    metal_mat: int = MAT_STEEL,
    fingerless: bool = True,
    sleeve_mat: int = MAT_CLOTH,
    seed: float = 4.0,
) -> None:
    """Sculpt sleeves, strapped leather forearm bracers, and clean EMPTY-HAND wraps/gloves.

    Strictly evaluated on `d_arm_l` and `d_arm_r` so arms NEVER fuse with torso, belts, or skirts!
    """
    for sx, sl_arm, d_arm in (
        (1.0, rig["sl_arm_l"], rig["d_arm_l"]),
        (-1.0, rig["sl_arm_r"], rig["d_arm_r"]),
    ):
        if sl_arm is None or d_arm is None:
            continue

        x = canvas.xs[sl_arm[0], None, None]
        y = canvas.ys[None, sl_arm[1], None]
        z = canvas.zs[None, None, sl_arm[2]]
        ax = x * np.float32(sx)

        # --- A. Upper Arm + Elbow Sleeve (Z = 148..221, +2.3v cloth) ---
        d_slv = smax(d_arm - np.float32(2.35), np.maximum(np.float32(146.0) - z, z - np.float32(221.0)), 0.35)
        # Elbow pad / sleeve gather at Z = 156..166
        elbow_gather = np.float32(0.7) * np.exp(-((z - np.float32(160.0)) * np.float32(1.0 / 5.0)) ** 2)
        d_slv = d_slv - elbow_gather
        m_slv = (d_slv <= np.float32(0.0)) & (ax >= np.float32(23.5))
        if np.any(m_slv):
            ix, iy, iz = np.where(m_slv)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            wn = weathering_noise(px, py, pz, seed=seed)
            folds = np.float32(0.5) + np.float32(0.5) * np.sin(pz * np.float32(0.30) + py * np.float32(0.18))
            tone = np.float32(0.25) + np.float32(0.35) * folds + np.float32(0.25) * wn
            canvas.occ[sl_arm][m_slv] = True
            canvas.mat[sl_arm][m_slv] = np.uint8(sleeve_mat)
            canvas.part[sl_arm][m_slv] = np.uint8(PART_TUNIC)
            canvas.rgb[sl_arm][m_slv] = sample_ramp(sleeve_ramp, tone)

        # --- B. Rugged Strapped Leather Forearm Bracer (Z = 128..155, flared toward elbow) ---
        t_br = np.clip((z - np.float32(128.0)) * np.float32(1.0 / 27.0), np.float32(0.0), np.float32(1.0))
        br_off = np.float32(2.40) + np.float32(1.30) * t_br
        d_bracer = smax(d_arm - br_off, np.maximum(np.float32(128.5) - z, z - np.float32(155.0)), 0.30)
        # Raised horizontal cinch straps at Z = 133, 141.5, 150
        d_straps = np.full_like(d_arm, np.float32(1e4))
        d_studs = np.full_like(d_arm, np.float32(1e4))
        for zs_b in (133.0, 141.5, 150.0):
            tb = (zs_b - 128.0) / 27.0
            st_off = 2.40 + 1.30 * tb + 0.85
            d_st = smax(d_arm - np.float32(st_off), np.maximum(np.float32(zs_b - 1.5) - z, z - np.float32(zs_b + 1.5)), 0.18)
            d_straps = np.minimum(d_straps, d_st)

            # Outer forearm metal stud/buckle
            t_arm = (158.0 - zs_b) / 30.0
            xc_arm = 45.5 - 2.3 * t_arm
            yc_arm = 3.2 - 9.0 * t_arm
            r_out = 7.2 - 1.8 * t_arm + st_off + 0.3
            d_stud = sd_ellipsoid(ax, y, z, xc_arm + r_out, yc_arm - 1.0, zs_b, 1.3, 1.8, 1.6)
            d_studs = np.minimum(d_studs, d_stud)

        m_bracer = (d_bracer <= np.float32(0.0)) & (ax >= np.float32(29.0))
        if np.any(m_bracer):
            ix, iy, iz = np.where(m_bracer)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            wn = weathering_noise(px, py, pz, seed=seed + 5.2)
            outer_lift = np.clip((px * np.float32(sx) - np.float32(42.0)) * np.float32(1.0 / 12.0), np.float32(0.0), np.float32(1.0))
            tone = np.float32(0.26) + np.float32(0.38) * outer_lift + np.float32(0.24) * wn
            canvas.occ[sl_arm][m_bracer] = True
            canvas.mat[sl_arm][m_bracer] = np.uint8(MAT_LEATHER)
            canvas.part[sl_arm][m_bracer] = np.uint8(PART_BRACER)
            canvas.rgb[sl_arm][m_bracer] = sample_ramp(bracer_ramp, tone)

        m_straps = (d_straps <= np.float32(0.0)) & (ax >= np.float32(29.0))
        if np.any(m_straps):
            ix, iy, iz = np.where(m_straps)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            wn = weathering_noise(px, py, pz, seed=seed + 8.3)
            tone = np.float32(0.18) + np.float32(0.28) * wn
            canvas.occ[sl_arm][m_straps] = True
            canvas.mat[sl_arm][m_straps] = np.uint8(MAT_LEATHER)
            canvas.part[sl_arm][m_straps] = np.uint8(PART_BRACER)
            canvas.rgb[sl_arm][m_straps] = sample_ramp(RAMP_DARK_LEATHER, tone)

        m_studs = (d_studs <= np.float32(0.0)) & (ax >= np.float32(30.0))
        if np.any(m_studs):
            canvas.occ[sl_arm][m_studs] = True
            canvas.mat[sl_arm][m_studs] = np.uint8(metal_mat)
            canvas.part[sl_arm][m_studs] = np.uint8(PART_BRACER)
            canvas.rgb[sl_arm][m_studs] = sample_ramp(metal_ramp, np.float32(0.76))

        # --- C. Clean Weapon-Free Hand Wraps / Gloves (Z = 107..129.5) ---
        if fingerless:
            # Fingerless leather/cloth wraps covering palm, wrist & knuckles (Z = 115.5..129.5)
            # leaving curled fingers & fingertips cleanly bare skin!
            d_wrap = smax(d_arm - np.float32(1.15), np.maximum(np.float32(115.8) - z, z - np.float32(129.8)), 0.25)
            m_wrap = (d_wrap <= np.float32(0.0)) & (ax >= np.float32(31.0))
            if np.any(m_wrap):
                ix, iy, iz = np.where(m_wrap)
                px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
                band = np.float32(0.5) + np.float32(0.5) * np.sin((pz + py * np.float32(0.35)) * np.float32(1.1))
                tone = np.float32(0.28) + np.float32(0.36) * band
                canvas.occ[sl_arm][m_wrap] = True
                canvas.mat[sl_arm][m_wrap] = np.uint8(MAT_LEATHER)
                canvas.part[sl_arm][m_wrap] = np.uint8(PART_GLOVE)
                canvas.rgb[sl_arm][m_wrap] = sample_ramp(glove_ramp, tone)
        else:
            # Sleek dark leather gloves preserving crisp curled knuckles (Z = 106.5..129.8)
            finger_t = np.clip((np.float32(118.0) - z) * np.float32(1.0 / 6.0), np.float32(0.0), np.float32(1.0))
            g_off = np.float32(1.10) - np.float32(0.18) * finger_t
            d_glv = smax(d_arm - g_off, np.maximum(np.float32(106.5) - z, z - np.float32(129.8)), 0.28)
            m_glv = (d_glv <= np.float32(0.0)) & (ax >= np.float32(31.0))
            if np.any(m_glv):
                ix, iy, iz = np.where(m_glv)
                px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
                knuckle_hi = np.exp(-((pz - np.float32(119.5)) * np.float32(1.0 / 1.8)) ** 2) * np.float32(0.32)
                wn = weathering_noise(px, py, pz, seed=seed + 13.0)
                tone = np.float32(0.25) + knuckle_hi + np.float32(0.25) * wn
                canvas.occ[sl_arm][m_glv] = True
                canvas.mat[sl_arm][m_glv] = np.uint8(MAT_LEATHER)
                canvas.part[sl_arm][m_glv] = np.uint8(PART_GLOVE)
                canvas.rgb[sl_arm][m_glv] = sample_ramp(glove_ramp, tone)


# -----------------------------------------------------------------------------
# 5. Layered Leather Shoulder Pauldrons (2 Stacked Riveted Lames + Trim)
# -----------------------------------------------------------------------------


def sculpt_layered_pauldrons(
    canvas: VoxelCanvas,
    rig: dict,
    leather_ramp: np.ndarray,
    trim_ramp: np.ndarray,
    metal_ramp: np.ndarray,
    trim_mat: int = MAT_LEATHER,
    metal_mat: int = MAT_STEEL,
    scale: float = 1.0,
    seed: float = 6.0,
) -> None:
    """Sculpt 3 crisp overlapping shingled leather armor pauldron lames with beveled trim & rivets."""
    for sx, sl_arm, d_arm in (
        (1.0, rig["sl_arm_l"], rig["d_arm_l"]),
        (-1.0, rig["sl_arm_r"], rig["d_arm_r"]),
    ):
        if sl_arm is None or d_arm is None:
            continue

        x = canvas.xs[sl_arm[0], None, None]
        y = canvas.ys[None, sl_arm[1], None]
        z = canvas.zs[None, None, sl_arm[2]]
        ax = x * np.float32(sx)

        # 3 shingled curved armor lames conforming closely to Hero V6 deltoid (zero bulbous balls!)
        # Bottom -> Middle -> Top so each upper plate crisply overhangs the plate below!
        lame_specs = (
            # (z_lo, z_hi, offset, x_min, trim_w, rivet_z)
            (187.5, 197.5, 3.6 * scale, 31.5, 2.0, 192.5),
            (196.8, 207.8, 4.4 * scale, 29.0, 2.1, 202.0),
            (207.0, 222.5, 5.2 * scale, 25.0, 2.2, 212.5),
        )
        for idx_l, (z_lo, z_hi, off, x_min, trim_w, riv_z) in enumerate(lame_specs):
            # Subtle arched shoulder curve: slightly lower on outer edge, curving up toward neck
            arch = np.float32(0.18) * np.maximum(ax - np.float32(34.0), np.float32(0.0))
            z_lo_eff = np.float32(z_lo) - arch
            z_hi_eff = np.float32(z_hi) - arch * np.float32(0.65)
            # Slight flared bottom lip per shingled lame for crisp shadow separation
            flare = np.float32(0.95) * np.clip((z_hi_eff - z) * np.float32(1.0 / max(z_hi - z_lo, 1.0)), np.float32(0.0), np.float32(1.0))
            d_plate = d_arm - (np.float32(off) + flare)
            # Keep strictly as an outer shoulder armor shell (carve inner armpit/chest side)
            d_plate = smax(d_plate, np.maximum(z_lo_eff - z, z - z_hi_eff), 0.35)
            d_plate = smax(d_plate, np.float32(x_min) - ax, 0.7)
            # Crisp 0.9v beveled outer silhouette cap on topmost lame
            if idx_l == 2:
                d_cap_limit = sd_rotated_ellipsoid(ax, y, z, 36.5, 0.4, 208.5, 15.2 * scale, 15.8 * scale, 14.5 * scale, rot=(0.0, -14.0, 0.0))
                d_plate = smax(d_plate, d_cap_limit, 0.9)

            m_lame = (d_plate <= np.float32(0.0)) & (d_arm > np.float32(-1.5))
            if not np.any(m_lame):
                continue

            ix, iy, iz = np.where(m_lame)
            px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
            pax = px * np.float32(sx)
            p_arch = np.float32(0.18) * np.maximum(pax - np.float32(34.0), np.float32(0.0))
            p_zlo = np.float32(z_lo) - p_arch
            p_zhi = np.float32(z_hi) - p_arch * np.float32(0.65)

            wn = weathering_noise(px, py, pz, seed=seed + idx_l * 3.7)
            h_t = np.clip((pz - p_zlo) * np.float32(1.0 / max(z_hi - z_lo, 1.0)), np.float32(0.0), np.float32(1.0))
            # Darken tucked top under overhang of upper plate, brighten lower beveled lip
            tone = np.float32(0.24) + np.float32(0.38) * (np.float32(1.0) - np.float32(0.45) * h_t) + np.float32(0.24) * wn

            col = sample_ramp(leather_ramp, tone)
            mat_arr = np.full(len(ix), np.uint8(MAT_LEATHER), dtype=np.uint8)

            # Crisp beveled trim border along lower edge & front/back edges of each armor lame
            is_trim = (pz <= p_zlo + np.float32(trim_w)) | ((idx_l == 2) & (pax <= np.float32(x_min + 2.2)))
            if np.any(is_trim):
                col[is_trim] = sample_ramp(trim_ramp, np.clip(tone[is_trim] + np.float32(0.28), np.float32(0.35), np.float32(1.0)))
                mat_arr[is_trim] = np.uint8(trim_mat)

            canvas.occ[sl_arm][ix, iy, iz] = True
            canvas.mat[sl_arm][ix, iy, iz] = mat_arr
            canvas.part[sl_arm][ix, iy, iz] = np.uint8(PART_PAULDRON)
            canvas.rgb[sl_arm][ix, iy, iz] = col

            # Find exact outer surface X on this lame to seat 3 crisp gleaming metallic rivets flush!
            for ry_r in (-6.8, 0.4, 7.4):
                probe = m_lame & (np.abs(z - np.float32(riv_z)) < np.float32(1.5)) & (np.abs(y - np.float32(ry_r)) < np.float32(1.5))
                if np.any(probe):
                    pi = np.where(probe)[0]
                    r_ax = float(np.max(ax[pi, 0, 0])) + 0.3
                    d_riv = sd_ellipsoid(ax, y, z, r_ax, ry_r, riv_z, 1.35, 1.35, 1.35)
                    m_riv = d_riv <= np.float32(0.0)
                    if np.any(m_riv):
                        canvas.occ[sl_arm][m_riv] = True
                        canvas.mat[sl_arm][m_riv] = np.uint8(metal_mat)
                        canvas.part[sl_arm][m_riv] = np.uint8(PART_PAULDRON)
                        canvas.rgb[sl_arm][m_riv] = sample_ramp(metal_ramp, np.float32(0.82))


# -----------------------------------------------------------------------------
# 6. Wide Leather Waist Belt, Metallic Buckle & Side Utility Pouches
# -----------------------------------------------------------------------------


def sculpt_bandit_belt_and_pouches(
    canvas: VoxelCanvas,
    rig: dict,
    belt_ramp: np.ndarray,
    pouch_ramp: np.ndarray,
    buckle_ramp: np.ndarray,
    buckle_mat: int = MAT_STEEL,
    buckle_scale: float = 1.0,
    z_center: float = 152.0,
    belt_half_h: float = 5.5,
    seed: float = 9.0,
) -> None:
    """Sculpt wide leather waist belt, crisp rectangular buckle, and rugged side/back pouches."""
    sl_core, d_core = rig["sl_core"], rig["d_core"]
    cx, cy, cz = canvas.xs[sl_core[0]], canvas.ys[sl_core[1]], canvas.zs[sl_core[2]]

    sub, ux, uy, uz = local_slice(cx, cy, cz, -36.0, 36.0, -25.0, 25.0, z_center - 18.0, z_center + 12.0)
    if sub is None:
        return
    g_sl = global_slice(sl_core, sub)
    d_body = d_core[sub]

    # Thick leather waist belt hugging d_core (+4.2v proud over tunic/trousers)
    d_belt_v = np.maximum(np.float32(z_center - belt_half_h) - uz, uz - np.float32(z_center + belt_half_h))
    d_belt = smax(d_body - np.float32(4.4), d_belt_v, 0.35)
    # Also ensure smooth front belly flatness so buckle seats solidly
    d_front_flat = sd_rounded_box(ux, uy, uz, 0.0, -4.0, z_center, 25.2, 16.5, belt_half_h, r=2.0)
    d_belt = smin(d_belt, d_front_flat, 1.2)
    d_belt = smax(d_belt, d_belt_v, 0.25)

    m_belt = d_belt <= np.float32(0.0)
    if np.any(m_belt):
        ix, iy, iz = np.where(m_belt)
        px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
        wn = weathering_noise(px, py, pz, seed=seed)
        edge = (np.abs(pz - np.float32(z_center)) > np.float32(belt_half_h - 1.3)).astype(np.float32)
        tone = np.float32(0.32) - np.float32(0.18) * edge + np.float32(0.28) * wn
        canvas.occ[g_sl][m_belt] = True
        canvas.mat[g_sl][m_belt] = np.uint8(MAT_LEATHER)
        canvas.part[g_sl][m_belt] = np.uint8(PART_BELT)
        canvas.rgb[g_sl][m_belt] = sample_ramp(belt_ramp, tone)

    # Crisp Rectangular Metallic Buckle Frame + Tongue at front center (0, -21.2, z_center)
    bw = 6.2 * buckle_scale
    bh = (belt_half_h + 1.2) * buckle_scale
    d_bk_out = sd_rounded_box(ux, uy, uz, 0.0, -21.0, z_center, bw, 2.2, bh, r=0.8)
    d_bk_in = sd_rounded_box(ux, uy, uz, 0.0, -21.4, z_center, bw - 2.1, 3.0, bh - 2.1, r=0.4)
    d_bk_frame = smax(d_bk_out, -d_bk_in, 0.15)
    d_bk_prong = sd_rounded_box(ux, uy, uz, -1.2, -22.2, z_center, 2.2 * buckle_scale, 0.9, 0.9, r=0.25)
    d_buckle = np.minimum(d_bk_frame, d_bk_prong)

    m_bk = d_buckle <= np.float32(0.0)
    if np.any(m_bk):
        ix, iy, iz = np.where(m_bk)
        px, pz = ux[ix, 0, 0], uz[0, 0, iz]
        sheen = np.clip(np.float32(0.65) + np.float32(0.25) * np.sin((px + pz) * np.float32(0.22)), np.float32(0.35), np.float32(1.0))
        canvas.occ[g_sl][m_bk] = True
        canvas.mat[g_sl][m_bk] = np.uint8(buckle_mat)
        canvas.part[g_sl][m_bk] = np.uint8(PART_BELT)
        canvas.rgb[g_sl][m_bk] = sample_ramp(buckle_ramp, sheen)

    # Rugged Side & Back-Hip Leather Pouches (strictly inside |x| <= 31.5 so ZERO arm collision!)
    pouch_specs = (
        # (cx, cy, cz, hx, hy, hz, yaw_sign)
        ( 22.8, -8.8, z_center - 5.5, 4.4, 5.2, 6.4),   # Left-front hip pouch
        (-22.8, -8.2, z_center - 5.5, 4.2, 5.0, 6.0),   # Right-front hip pouch
        ( 16.5, 16.8, z_center - 5.0, 5.2, 4.4, 6.2),   # Rear-left utility pouch
        (-15.5, 17.0, z_center - 5.2, 4.8, 4.2, 5.8),   # Rear-right pouch
    )
    for pcx, pcy, pcz, hx, hy, hz in pouch_specs:
        d_p = sd_rounded_box(ux, uy, uz, pcx, pcy, pcz, hx, hy, hz, r=1.6)
        # Flap overhang lid on top half of pouch
        d_flap = sd_rounded_box(ux, uy, uz, pcx, pcy + (0.6 if pcy > 0 else -0.6), pcz + 2.4, hx + 0.5, hy + 0.6, 2.8, r=1.0)
        d_pouch = np.minimum(d_p, d_flap)
        m_p = d_pouch <= np.float32(0.0)
        if np.any(m_p):
            ix, iy, iz = np.where(m_p)
            px, py, pz = ux[ix, 0, 0], uy[0, iy, 0], uz[0, 0, iz]
            wn = weathering_noise(px, py, pz, seed=seed + pcx * 0.2)
            is_flap = (pz >= np.float32(pcz + 0.2)).astype(np.float32)
            tone = np.float32(0.24) + np.float32(0.22) * is_flap + np.float32(0.26) * wn
            canvas.occ[g_sl][m_p] = True
            canvas.mat[g_sl][m_p] = np.uint8(MAT_LEATHER)
            canvas.part[g_sl][m_p] = np.uint8(PART_POUCH)
            canvas.rgb[g_sl][m_p] = sample_ramp(pouch_ramp, tone)

        # Tiny metallic clasp stud on pouch flap
        clasp_y = pcy + (hy + 0.8 if pcy > 0 else -(hy + 0.8))
        d_cl = sd_ellipsoid(ux, uy, uz, pcx, clasp_y, pcz + 0.6, 1.1, 1.1, 1.1)
        m_cl = d_cl <= np.float32(0.0)
        if np.any(m_cl):
            canvas.occ[g_sl][m_cl] = True
            canvas.mat[g_sl][m_cl] = np.uint8(buckle_mat)
            canvas.part[g_sl][m_cl] = np.uint8(PART_POUCH)
            canvas.rgb[g_sl][m_cl] = sample_ramp(buckle_ramp, np.float32(0.80))


# -----------------------------------------------------------------------------
# 7. Weathered Outlaw Hood & Lower-Face Cloth Mask (Archer & Rogue)
# -----------------------------------------------------------------------------


def sculpt_bandit_hood_and_mask(
    canvas: VoxelCanvas,
    hood_ramp: np.ndarray,
    mask_ramp: np.ndarray,
    fray_amount: float = 1.0,
    peak_back_shift: float = 14.0,
    seed: float = 12.0,
) -> None:
    """Sculpt dramatic weathered outlaw hood + lower-face cloth mask over Hero V6 head.

    Preserves Hero V6's expressive blue eyes & determined eyebrows cleanly under the
    shadowed hood brow opening!
    """
    tuck_hair_for_headgear(canvas, mode="hood")

    # --- A. Sculpted Lower-Face Cloth Mask (Z = 225..244.2, strictly below eyes Z = 244.5!) ---
    sl_m, xm, ym, zm = canvas.bbox_slice(-22.0, 22.0, -23.0, 8.0, 224.0, 246.0)
    if sl_m is not None:
        ax = np.abs(xm)
        # Nose bridge peak at center (x=0 -> z=243.8), curving smoothly down under cheekbones (|x|=14 -> z=240.0)
        z_mask_top = np.float32(243.6) - np.float32(0.018) * (ax * ax)
        # Wraps snugly over lower face, chin, and front neck
        d_face_mask = sd_ellipsoid(xm, ym, zm, 0.0, -3.5, 234.5, 18.2, 16.8, 12.5)
        d_nose_tent = sd_rotated_ellipsoid(xm, ym, zm, 0.0, -16.8, 237.5, 8.6, 5.2, 7.6, rot=(10.0, 0.0, 0.0))
        d_mask = smin(d_face_mask, d_nose_tent, 2.4)
        # Keep strictly front/sides & below eyes, down into neck scarf/collar
        d_mask = smax(d_mask, zm - z_mask_top, 0.45)
        d_mask = smax(d_mask, np.float32(224.5) - zm, 0.45)
        d_mask = smax(d_mask, ym - np.float32(4.0), 1.0)
        # Subtle diagonal cloth wrap fold creases across mask
        fold_m = np.float32(0.45) * np.sin((zm - np.float32(235.0)) * np.float32(0.85) + xm * np.float32(0.12))
        d_mask = d_mask - fold_m

        m_mask = (
            (d_mask <= np.float32(0.0))
            & (canvas.mat[sl_m] != np.uint8(MAT_EYE))
            & (canvas.part[sl_m] != np.uint8(PART_BROW))
        )
        if np.any(m_mask):
            ix, iy, iz = np.where(m_mask)
            px, py, pz = xm[ix, 0, 0], ym[0, iy, 0], zm[0, 0, iz]
            wn = weathering_noise(px, py, pz, seed=seed + 2.0)
            crease = np.float32(0.5) + np.float32(0.5) * np.sin((pz - np.float32(235.0)) * np.float32(0.85) + px * np.float32(0.12))
            front_w = np.clip((-py - np.float32(12.0)) * np.float32(1.0 / 9.0), np.float32(0.0), np.float32(1.0))
            tone = np.float32(0.20) + np.float32(0.32) * crease + np.float32(0.26) * front_w + np.float32(0.18) * wn
            canvas.occ[sl_m][m_mask] = True
            canvas.mat[sl_m][m_mask] = np.uint8(MAT_CLOTH)
            canvas.part[sl_m][m_mask] = np.uint8(PART_MASK)
            canvas.rgb[sl_m][m_mask] = sample_ramp(mask_ramp, tone)

    # --- B. Sleek Draped Angular Outlaw Hood & Shoulder Cowl (Z = 202..292) ---
    # Flows seamlessly down past the ears/cheeks into a ragged shoulder capelet —
    # ZERO mushroom puffiness and ZERO ear/side-nape skin poke-through!
    sl_h, x, y, z = canvas.bbox_slice(-38.0, 38.0, -34.0, 44.0, 200.0, 296.0)
    if sl_h is None:
        return

    ax = np.abs(x)
    # 1. Sleeker low-slung slouchy medieval hood crown (hugs cranium top Z=278 -> crest Z~284, zero tall cone!)
    t_crown = np.clip((z - np.float32(254.0)) * np.float32(1.0 / 28.0), np.float32(0.0), np.float32(1.0))
    d_head_wrap = sd_ellipsoid(x, y, z, 0.0, 2.2, 256.5, 23.6, 24.6, 20.4)
    # Subtle soft ridge pinch along upper-back seam without towering vertically
    ridge_pinch = np.float32(0.16) * t_crown * ax
    d_head_wrap = d_head_wrap + ridge_pinch

    # 2. Forward overhanging triangular outlaw brow visor (juts forward at center x=0, y=-23.5, z=259.5)
    d_brow_peak = sd_tapered_capsule(
        x, y, z,
        0.0, 6.0, 270.0,
        0.0, -22.5, 259.5,
        14.2, 6.6,
    )
    # Draped lateral hood cheek-wings wrapping fully over ears (|x|=19..24.5) down to collar (Z=222..260)
    d_side_drape = sd_elliptic_capsule(
        ax, y, z,
        19.2, 1.5, 257.5,
        21.6, 1.0, 224.0,
        5.8, 17.5, 7.6, 17.8,
    )
    # 3. Draped pointed medieval rear hood tail (slumping back and down over upper back)
    d_tail = sd_tapered_capsule(
        x, y, z,
        0.0, 10.0, 269.0,
        0.0, 21.0 + peak_back_shift, 254.5,
        13.2, 3.6,
    )
    # 4. Wide ragged draped shoulder cowl / capelet (Z = 205..232, wraps front collarbone & upper back!)
    d_cowl = sd_ellipsoid(x, y, z, 0.0, 2.8, 222.5, 31.0, 23.5, 16.5)
    theta_c = np.arctan2(x, -y)
    fray_z = np.float32(fray_amount) * (
        np.float32(3.8) * np.sin(theta_c * np.float32(7.0) + np.float32(seed))
        + np.float32(2.4) * np.cos(theta_c * np.float32(13.0) - np.float32(0.8))
    )
    # Slightly longer ragged drape on the back & shoulders, rising cleanly at front center
    z_cowl_bot = np.float32(209.0) + np.float32(5.5) * np.cos(theta_c) + fray_z
    d_cowl = smax(d_cowl, z_cowl_bot - z, 0.7)

    d_hood_outer = smin(d_head_wrap, d_brow_peak, 3.8)
    d_hood_outer = smin(d_hood_outer, d_side_drape, 3.6)
    d_hood_outer = smin(d_hood_outer, d_tail, 4.2)
    d_hood_outer = smin(d_hood_outer, d_cowl, 3.6)

    # Organic cloth drape folds cascading down the cowl & hood sides
    hood_fold = np.float32(0.95) * np.sin(y * np.float32(0.30) + ax * np.float32(0.22) - z * np.float32(0.12))
    d_hood_outer = d_hood_outer - hood_fold * smoothstep(216.0, 246.0, z)

    # Crisp angular front face-opening cavity (ONLY carves the front face window |x| <= 15.8, y < -5!)
    # Leaves side walls & ears 100% covered in front, side, and back views!
    arch_drop = np.float32(0.042) * (ax * ax)
    d_face_window = sd_ellipsoid(x, y, z, 0.0, -17.5, 244.8, 15.6, 14.2, 14.8)
    d_eye_corridor = sd_rotated_ellipsoid(x, y, z, 0.0, -23.0, 245.5, 14.6, 10.5, 11.2, rot=(5.0, 0.0, 0.0))
    d_cut = smin(d_face_window, d_eye_corridor, 2.2)
    # Keep hood brow lip sharply angled in a dramatic pointed arch above the eyes (Z ~ 256.5 at center)
    d_cut = smax(d_cut, z - (np.float32(256.8) - arch_drop), 1.2)
    # Strictly limit cavity to front of face (y < -4.5) so side hood flaps & ears stay 100% solid!
    d_cut = smax(d_cut, y + np.float32(4.5), 1.2)

    d_hood = smax(d_hood_outer, -d_cut, 0.85)
    # Clean front-center chest V-opening in cowl so scarf / chest straps pop cleanly
    d_front_v = sd_ellipsoid(x, y, z, 0.0, -20.0, 211.0, 12.2, 10.5, 12.5)
    d_hood = smax(d_hood, -d_front_v, 1.3)

    m_hood = (
        (d_hood <= np.float32(0.0))
        & (canvas.mat[sl_h] != np.uint8(MAT_EYE))
        & (canvas.part[sl_h] != np.uint8(PART_BROW))
        & (canvas.part[sl_h] != np.uint8(PART_MASK))
        & (~((canvas.part[sl_h] == np.uint8(PART_HEAD)) & (y < np.float32(-11.0)) & (ax < np.float32(15.2)) & (z < np.float32(254.5))))
    )
    if not np.any(m_hood):
        return

    ix, iy, iz = np.where(m_hood)
    px, py, pz = x[ix, 0, 0], y[0, iy, 0], z[0, 0, iz]
    wn = weathering_noise(px, py, pz, seed=seed + 5.5)
    fold_s = np.float32(0.5) + np.float32(0.5) * np.sin(py * np.float32(0.30) + np.abs(px) * np.float32(0.22) - pz * np.float32(0.12))
    top_lift = np.clip((pz - np.float32(236.0)) * np.float32(1.0 / 48.0), np.float32(0.0), np.float32(1.0))
    in_recess = ((py < np.float32(-13.0)) & (pz < np.float32(256.5)) & (np.abs(px) < np.float32(16.5))).astype(np.float32)
    tone = np.float32(0.22) + np.float32(0.36) * top_lift + np.float32(0.22) * fold_s + np.float32(0.20) * wn - np.float32(0.30) * in_recess

    canvas.occ[sl_h][m_hood] = True
    canvas.mat[sl_h][m_hood] = np.uint8(MAT_CLOTH)
    canvas.part[sl_h][m_hood] = np.uint8(PART_HOOD)
    canvas.rgb[sl_h][m_hood] = sample_ramp(hood_ramp, tone)


# -----------------------------------------------------------------------------
# 8. Pure-NumPy Crisp Pixel Banner Text (For Clean Lineup Board Labels)
# -----------------------------------------------------------------------------

_FONT_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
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
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_label(
    img: np.ndarray,
    text: str,
    cx: int,
    cy: int,
    scale: int = 2,
    color=(0.92, 0.89, 0.80),
    shadow=(0.06, 0.06, 0.07),
) -> None:
    """Draw centered crisp uppercase bitmap label onto an `(H, W, 4)` float32 RGBA image."""
    s = text.upper()
    char_w = 6 * scale
    total_w = len(s) * char_w - scale
    total_h = 7 * scale
    x0 = int(cx - total_w // 2)
    y0 = int(cy - total_h // 2)
    H, W = img.shape[:2]

    def _blit(ox: int, oy: int, col):
        c_arr = np.array(col, dtype=np.float32)
        for idx, ch in enumerate(s):
            glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
            gx0 = ox + idx * char_w
            for ry, row in enumerate(glyph):
                for rx, bit in enumerate(row):
                    if bit != "1":
                        continue
                    py0 = max(0, oy + ry * scale)
                    py1 = min(H, oy + (ry + 1) * scale)
                    px0 = max(0, gx0 + rx * scale)
                    px1 = min(W, gx0 + (rx + 1) * scale)
                    if py0 < py1 and px0 < px1:
                        img[py0:py1, px0:px1, :3] = c_arr

    _blit(x0 + 1, y0 + 1, shadow)
    _blit(x0, y0, color)
