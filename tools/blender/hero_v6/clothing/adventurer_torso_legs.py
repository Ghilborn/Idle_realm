"""IdleRealm Hero V6 — Style #1 "Adventurer" Stylized Cloth Shirt & Pants Sculptor (V2 Polish).

Provides two strictly independent, varying-color procedural garment sculptors
registered cleanly onto Hero V6 Male's 300-voxel canonical rig (`sculpt_male_body(..., return_sdfs=True)`):

    1. `equip_adventurer_pants(canvas, rig, color="olive", trim_color=None)`
       Relaxed-woven adventurer trousers (Z = 19..154) bridging smoothly over the
       calves and knees (zero legging squeeze, zero vertical corduroy striation),
       with clean inner-leg daylight, 2–3 broad diagonal thigh/knee drape folds,
       subtle outer side seams, and chunky turned-up ankle cuffs (+4.2v) with a
       subtle overhang shadow lip right above the bare ankles. Evaluated strictly
       on arm-free `rig["d_core"]`.

    2. `equip_adventurer_shirt(canvas, rig, color="linen", trim_color=None, sash_color=None)`
       Signature adventurer linen shirt (Z = 126..229) built on a smooth, relaxed
       woven-cloth torso envelope that completely bridges bare chest/abs/back
       anatomy (zero nipple/6-pack/scapula bleed-through), soft linen blousing
       above a richer cinched waist-sash, wide folded medieval turn-down collar
       with crisp front clavicle lapel points, wider laced V-neck with tone-matched
       stitched placket & bold chunky 3D criss-cross cords, softer organically
       pleated inverted-V peplum tails, and full-length tailored linen sleeves
       extending cleanly from shoulder (Z = 221) over the elbow (Z = 158) down to
       a neat folded/gathered wrist cuff (Z = 126..134) strictly isolated on
       `d_arm_l` & `d_arm_r`.

Canonical Coordinate Contract (300-Voxel Scale):
    - 1.0 unit = 1 voxel (Z = 0 floor sole -> Z = 300 top hair spike)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera (+Y: back)
    - +Z: up
"""

from __future__ import annotations

import numpy as np

from ..sdf_core import (
    MAT_CLOTH,
    VoxelCanvas,
    sd_ellipsoid,
    sd_elliptic_capsule,
    sd_rotated_ellipsoid,
    sd_rounded_box,
    sd_tapered_capsule,
    smax,
    smin,
)
from .dye_system import (
    PART_GLOVES,
    PART_PANTS,
    PART_SHIRT,
    ClothDye,
    make_cloth_dye,
)

# -----------------------------------------------------------------------------
# Pure Float32 Local Slice & Math Helpers
# -----------------------------------------------------------------------------


def _local_slice(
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
    """Return tight `(sub_sl, x, y, z)` broadcastable float32 slice into a rig buffer."""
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


def _global_slice(parent_sl: tuple[slice, slice, slice], sub_sl: tuple[slice, slice, slice]):
    """Map a local rig sub-slice back onto the global `VoxelCanvas` slice."""
    return (
        slice(parent_sl[0].start + sub_sl[0].start, parent_sl[0].start + sub_sl[0].stop),
        slice(parent_sl[1].start + sub_sl[1].start, parent_sl[1].start + sub_sl[1].stop),
        slice(parent_sl[2].start + sub_sl[2].start, parent_sl[2].start + sub_sl[2].stop),
    )


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    """Hermite smoothstep in float32."""
    inv = np.float32(1.0 / max(abs(float(edge1 - edge0)), 1e-6))
    t = np.clip((x - np.float32(edge0)) * inv, np.float32(0.0), np.float32(1.0))
    return t * t * (np.float32(3.0) - np.float32(2.0) * t)


def _seg_dist_2d(
    px: np.ndarray,
    pz: np.ndarray,
    ax: float,
    az: float,
    bx: float,
    bz: float,
) -> np.ndarray:
    """Exact 2D distance in X-Z plane from points `(px, pz)` to segment `A -> B`."""
    pax = px - np.float32(ax)
    paz = pz - np.float32(az)
    bax = np.float32(bx - ax)
    baz = np.float32(bz - az)
    inv_lsq = np.float32(1.0 / (float(bax) ** 2 + float(baz) ** 2 + 1e-8))
    t = np.clip((pax * bax + paz * baz) * inv_lsq, np.float32(0.0), np.float32(1.0))
    dx = pax - t * bax
    dz = paz - t * baz
    return np.sqrt(dx * dx + dz * dz)


def _sample_trim_ramp(trim_rgb: np.ndarray, tone: np.ndarray) -> np.ndarray:
    """Shade a `dye.trim` linear RGB accent across `[deep, shadow, mid, light]` in float32."""
    t = np.clip(np.asarray(tone, dtype=np.float32), np.float32(0.0), np.float32(1.0))
    c_deep = np.clip(trim_rgb * np.float32(0.38), np.float32(0.0), np.float32(1.0))
    c_shad = np.clip(trim_rgb * np.float32(0.68), np.float32(0.0), np.float32(1.0))
    c_mid = np.clip(trim_rgb, np.float32(0.0), np.float32(1.0))
    c_lit = np.clip(
        trim_rgb * np.float32(1.22) + np.float32(0.025),
        np.float32(0.0),
        np.float32(1.0),
    )
    stops = np.stack((c_deep, c_shad, c_mid, c_lit), axis=0)
    u = t * np.float32(3.0)
    idx0 = np.minimum(u.astype(np.int32), np.int32(2))
    frac = (u - idx0.astype(np.float32))[..., None]
    return (stops[idx0] + frac * (stops[idx0 + 1] - stops[idx0])).astype(np.float32)


def _sample_sash_color(
    dye: ClothDye,
    sash_dye: ClothDye | None,
    tone: np.ndarray,
) -> np.ndarray:
    """Sample waist-sash color from `sash_dye` if provided, else a rich ramp around `dye.trim`."""
    if sash_dye is not None:
        return sash_dye.sample_ramp(tone)
    return _sample_trim_ramp(dye.trim, tone)


# -----------------------------------------------------------------------------
# 1. Relaxed-Woven Adventurer Trousers (Strictly Arm-Free `d_core`)
# -----------------------------------------------------------------------------


def equip_adventurer_pants(
    canvas: VoxelCanvas,
    rig: dict,
    color: str = "olive",
    trim_color: str | None = None,
) -> None:
    """Sculpt smooth-draping woven adventurer trousers (`Z = 19..154`) onto `canvas`.

    Evaluated strictly on arm-free `rig["d_core"]` so zero cloth voxels ever touch
    the arms or fists. Bridges smoothly over calves and knees (no legging squeeze),
    eliminates vertical corduroy striation, and finishes with chunky `+4.2v` rolled
    ankle cuffs (`Z = 19..28`) with a subtle overhang shadow lip above the ankles.
    """
    sl_core = rig.get("sl_core")
    d_core = rig.get("d_core")
    if sl_core is None or d_core is None:
        raise ValueError("rig must contain 'sl_core' and 'd_core' from sculpt_male_body(..., return_sdfs=True)")

    dye = make_cloth_dye(color, trim_color=trim_color)

    cx = canvas.xs[sl_core[0]]
    cy = canvas.ys[sl_core[1]]
    cz = canvas.zs[sl_core[2]]

    sub_p, ux, uy, uz = _local_slice(cx, cy, cz, -36.0, 36.0, -23.5, 23.5, 18.0, 155.5)
    if sub_p is None:
        return

    d_body = d_core[sub_p]
    ax = np.abs(ux)

    # ------------------------------------------------------------------
    # Geometry (Z = 19..154): Smooth Relaxed Woven Trouser Silhouette
    # ------------------------------------------------------------------

    # 1. Tucked Waistband (Z = 148..154, +2.6v proud over waist/pelvis)
    d_wb_v = np.maximum(np.float32(148.0) - uz, uz - np.float32(154.0))
    d_waistband = smax(d_body - np.float32(2.60), d_wb_v, 0.22)

    # 2. Smooth Relaxed Trouser Leg Envelopes (Z = 27.5..148.2)
    # Bridges smoothly over calf gastrocnemius & lower-knee taper (+2.4..3.2v woven silhouette)
    # so trousers read as tailored woven cloth rather than tight compression leggings.
    d_legs_env = np.full_like(d_body, np.float32(1e4))
    for sx in (-1.0, 1.0):
        # Smooth lower-leg tapered cylinder (ankle-cuff Z=27 -> knee Z=82)
        d_shin_env = sd_elliptic_capsule(
            ux, uy, uz,
            sx * 16.0, 1.4, 27.0,
            sx * 15.3, 0.8, 82.0,
            9.1, 9.6, 11.0, 11.4,
        )
        # Smooth upper-leg tapered cylinder (knee Z=82 -> hip Z=136)
        d_thigh_env = sd_elliptic_capsule(
            ux, uy, uz,
            sx * 15.3, 0.8, 82.0,
            sx * 13.7, 0.5, 136.0,
            11.0, 11.4, 14.3, 15.2,
        )
        d_one_leg = smin(d_shin_env, d_thigh_env, 3.2)
        d_legs_env = np.minimum(d_legs_env, d_one_leg)

    # Safe minimum radial clearance over bare leg anatomy (+2.45..2.85v, easing cleanly on
    # the extreme inner-thigh seam below crotch so legs keep crisp daylight separation).
    hip_ease = _smoothstep(106.0, 134.0, uz)
    t_leg = np.float32(2.45) + np.float32(0.38) * hip_ease
    below_crotch = np.float32(1.0) - _smoothstep(115.0, 121.0, uz)
    inner_near = np.float32(1.0) - _smoothstep(2.0, 7.6, ax)
    t_leg = t_leg - np.float32(0.80) * below_crotch * inner_near

    # Blend smooth relaxed trouser cylinders with minimum anatomical clearance
    d_trouser_base = smin(d_body - t_leg, d_legs_env, 1.8)

    # Subtle localized diagonal cloth drape (<= 0.18v -> silky smooth woven legs, ZERO stairstep islands!)
    # Fold A: gentle lower-shin blousing right above the rolled ankle cuff (Z = 29..40)
    w_shin_f = np.exp(-((uz - np.float32(33.5)) * np.float32(1.0 / 4.8)) ** 2)
    geo_shin = np.float32(0.28) * w_shin_f
    # Fold B: very soft knee-flex ease (Z = 78..88)
    w_knee_f = np.exp(-((uz - np.float32(83.0)) * np.float32(1.0 / 5.5)) ** 2)
    geo_knee = np.float32(0.14) * w_knee_f * np.sin((uz - np.float32(83.0)) * np.float32(0.28) - ux * np.float32(0.06))

    d_trouser_shell = d_trouser_base - (geo_knee + geo_shin)

    # Smooth flat-fronted pelvis drape bridge (Z = 123..148) prevents crotch/pelvis hollows
    d_pelvis_front = sd_rounded_box(ux, uy, uz, 0.0, -5.2, 136.8, 18.0, 11.8, 10.8, r=4.0)
    d_pelvis_front = smax(d_pelvis_front, np.float32(-17.8) - uy, 0.70)
    d_trouser_hull = smin(d_trouser_shell, d_pelvis_front, 2.4)

    # Bound main trousers vertically to Z = 27.5..148.2
    d_tr_v = np.maximum(np.float32(27.5) - uz, uz - np.float32(148.2))
    d_trousers = smax(d_trouser_hull, d_tr_v, 0.22)

    # 3. Chunky Rolled Ankle Cuffs (Z = 19.0..28.0, +4.2v proud turned-up woven cloth cuff)
    # Rounded barrel profile with crisp overhang bottom lip right above the bare ankles!
    cuff_u = (uz - np.float32(23.5)) * np.float32(1.0 / 4.5)  # -1 at Z=19, 0 at Z=23.5, +1 at Z=28
    cuff_profile = np.float32(4.28) - np.float32(0.38) * (cuff_u * cuff_u)
    d_cuff_body = d_body - cuff_profile

    # Smooth cylindrical cuff envelope bridges cleanly over ankle malleoli bumps
    d_cuff_cyl = np.full_like(d_body, np.float32(1e4))
    cuff_r_mod = np.float32(1.0) - np.float32(0.035) * (cuff_u * cuff_u)
    for sx in (-1.0, 1.0):
        # Smooth rounded ankle cuff cylinder (rx ~ 10.0, ry ~ 10.5 -> +4.2..4.4v over bare ankle!)
        dx_c = (ux - np.float32(sx * 16.1)) / (np.float32(10.05) * cuff_r_mod)
        dy_c = (uy - np.float32(1.5)) / (np.float32(10.55) * cuff_r_mod)
        dc = (np.sqrt(dx_c * dx_c + dy_c * dy_c) - np.float32(1.0)) * np.float32(10.05)
        d_cuff_cyl = np.minimum(d_cuff_cyl, dc)

    d_cuff_shell = smin(d_cuff_body, d_cuff_cyl, 1.2)
    d_cuff_v = np.maximum(np.float32(19.0) - uz, uz - np.float32(28.0))
    d_cuffs = smax(d_cuff_shell, d_cuff_v, 0.16)
    # Enforce crisp flat horizontal overhang cutoff strictly at Z = 19.0
    d_cuffs = np.maximum(d_cuffs, np.float32(19.0) - uz)

    # Combine waistband + trousers + chunky rolled cuffs
    d_pants = np.minimum(d_waistband, np.minimum(d_trousers, d_cuffs))

    # Preserve crisp inner-leg daylight gap strictly below Z = 118.0 without ever exposing skin!
    gap_hw = np.float32(1.50) + np.float32(0.70) * (np.float32(1.0) - _smoothstep(106.0, 118.0, uz))
    d_leg_gap = np.maximum(ax - gap_hw, uz - np.float32(118.0))
    safe_carve = np.minimum(-d_leg_gap, d_body - np.float32(0.80))
    d_pants = np.maximum(d_pants, safe_carve)

    # Final hard vertical bounds (Z in [19.0, 154.0])
    d_pants = np.maximum(d_pants, np.maximum(np.float32(19.0) - uz, uz - np.float32(154.0)))

    pants_mask = d_pants <= np.float32(0.0)
    if not np.any(pants_mask):
        return

    g_sl = _global_slice(sl_core, sub_p)

    # Respect existing PART_SHIRT if shirt was equipped first (order independence!)
    write_mask = pants_mask & (canvas.part[g_sl] != np.uint8(PART_SHIRT))
    if not np.any(write_mask):
        return

    # ------------------------------------------------------------------
    # Clean, Smooth Woven Fabric Shading (ZERO Vertical Tree-Bark Stripes!)
    # ------------------------------------------------------------------
    ix, iy, iz = np.where(write_mask)
    px = ux[ix, 0, 0]
    py = uy[0, iy, 0]
    pz = uz[0, 0, iz]
    apx = np.abs(px)

    # Base cylindrical form light: smooth front quad/shin lift, grounded lower-leg gradient
    front_lift = np.clip((-py - np.float32(1.5)) * np.float32(1.0 / 16.0), np.float32(-0.11), np.float32(0.14))
    height_grad = (pz - np.float32(19.0)) * np.float32(0.08 / 135.0)

    # 2–3 broad, soft diagonal thigh & knee drape folds (smooth low-frequency, asymmetric!)
    # 1) Soft diagonal upper-thigh drape sweeping from outer hip toward inner mid-thigh
    diag_thigh = (
        np.exp(-((pz - np.float32(112.0)) * np.float32(1.0 / 12.5)) ** 2)
        * np.sin(pz * np.float32(0.16) + px * np.float32(0.065) + np.float32(0.4))
        * np.float32(0.10)
    )
    # 2) Soft diagonal knee-flex drape across Z = 74..92
    diag_knee = (
        np.exp(-((pz - np.float32(83.0)) * np.float32(1.0 / 8.5)) ** 2)
        * np.sin(pz * np.float32(0.20) - px * np.float32(0.055) - np.float32(0.6))
        * np.float32(0.09)
    )
    # 3) Soft lower-shin gather fold just above the rolled cuff (Z = 29..42)
    diag_shin = (
        np.exp(-((pz - np.float32(34.0)) * np.float32(1.0 / 6.5)) ** 2)
        * np.sin(pz * np.float32(0.22) + px * np.float32(0.045) + np.float32(0.9))
        * np.float32(0.07)
    )

    # Clean knee articulation shadow (deeper behind knee popliteal hollow, gentle front break)
    knee_band = np.exp(-((pz - np.float32(82.5)) * np.float32(1.0 / 4.2)) ** 2)
    back_knee = _smoothstep(-2.0, 6.0, py)
    knee_shade = knee_band * (np.float32(0.09) + np.float32(0.18) * back_knee)

    # Subtle outer side-seam line along y ~ 1.2 on outer leg flanks (Z = 28..148)
    outer_flank = _smoothstep(16.0, 21.0, apx) * ((pz > np.float32(28.2)) & (pz < np.float32(148.0))).astype(np.float32)
    side_seam_dark = np.exp(-((py - np.float32(1.2)) * np.float32(1.0 / 0.78)) ** 2) * outer_flank * np.float32(0.24)
    side_seam_hi = np.exp(-((py + np.float32(0.5)) * np.float32(1.0 / 0.90)) ** 2) * outer_flank * np.float32(0.06)

    # Clean crotch & inner-thigh fold shadow
    crotch_fold = (
        np.exp(-((pz - np.float32(122.0)) * np.float32(1.0 / 8.5)) ** 2)
        * np.exp(-(apx * np.float32(1.0 / 8.5)) ** 2)
        * np.float32(0.30)
    )
    inner_leg_sh = (
        (np.float32(1.0) - _smoothstep(4.5, 13.0, apx))
        * (pz < np.float32(124.0)).astype(np.float32)
        * np.float32(0.18)
    )

    # Subtle front fly stitch line (front pelvis Z = 131..147)
    fly_seam = (
        np.exp(-((px - np.float32(1.5)) * np.float32(1.0 / 0.85)) ** 2)
        * (py < np.float32(-11.0)).astype(np.float32)
        * ((pz > np.float32(131.0)) & (pz < np.float32(147.2))).astype(np.float32)
        * np.float32(0.20)
    )

    # Crisp horizontal crease shadow directly below waistband (Z ~ 148.0) & directly above ankle cuff (Z ~ 28.0)
    wb_crease = np.exp(-((pz - np.float32(148.1)) * np.float32(1.0 / 0.65)) ** 2) * np.float32(0.34)
    cuff_top_crease = np.exp(-((pz - np.float32(28.0)) * np.float32(1.0 / 0.85)) ** 2) * np.float32(0.46)

    # Rounded belly lift across chunky rolled ankle cuff (Z = 21.5..26.5)
    cuff_belly = np.exp(-((pz - np.float32(24.0)) * np.float32(1.0 / 2.4)) ** 2) * np.float32(0.15)
    # Subtle overhang shadow lip right at bottom edge of cuff above the bare ankles (Z = 19.0..20.5)
    cuff_bot_lip = np.exp(-((pz - np.float32(19.2)) * np.float32(1.0 / 1.05)) ** 2) * np.float32(0.36)

    tone = (
        np.float32(0.62)
        + front_lift
        + height_grad
        + diag_thigh
        + diag_knee
        + diag_shin
        + side_seam_hi
        + cuff_belly
        - knee_shade
        - side_seam_dark
        - crotch_fold
        - inner_leg_sh
        - fly_seam
        - wb_crease
        - cuff_top_crease
        - cuff_bot_lip
    )
    tone = np.clip(tone, np.float32(0.03), np.float32(0.97))

    col = dye.sample_ramp(tone)

    # Subtle tone-matched stitched upper waistband edge (Z = 152..154) when worn standalone
    wb_top_m = pz >= np.float32(152.2)
    if np.any(wb_top_m):
        col[wb_top_m] = dye.sample_ramp(np.clip(tone[wb_top_m] - np.float32(0.14), np.float32(0.05), np.float32(0.88)))

    canvas.occ[g_sl][write_mask] = True
    canvas.mat[g_sl][write_mask] = np.uint8(MAT_CLOTH)
    canvas.part[g_sl][write_mask] = np.uint8(PART_PANTS)
    canvas.rgb[g_sl][write_mask] = col


# -----------------------------------------------------------------------------
# 2. Signature Adventurer Linen Shirt (Torso + Collar + Sash + Peplum + Full Sleeves)
# -----------------------------------------------------------------------------


def _equip_shirt_core(
    canvas: VoxelCanvas,
    sl_core: tuple[slice, slice, slice],
    d_core: np.ndarray,
    dye: ClothDye,
    sash_dye: ClothDye | None,
) -> None:
    """Sculpt smooth-draped bloused torso, wide folded collar, wider laced V-neck,
    richer waist-sash, and organically pleated peplum strictly on `d_core`."""
    cx = canvas.xs[sl_core[0]]
    cy = canvas.ys[sl_core[1]]
    cz = canvas.zs[sl_core[2]]

    sub_s, ux, uy, uz = _local_slice(cx, cy, cz, -37.5, 37.5, -25.0, 24.0, 131.0, 230.5)
    if sub_s is None:
        return

    d_body = d_core[sub_s]
    ax = np.abs(ux)

    # ------------------------------------------------------------------
    # A. Smooth, Relaxed Woven-Cloth Torso Envelope (Z = 148..226.5)
    # ------------------------------------------------------------------
    # Completely bridges over bare pectoral cleft, nipple apexes, lower-pec undercut,
    # 6-pack abs/navel hollows, and back scapula/spine crevices!
    rx_env = (
        np.float32(25.8)
        + np.float32(6.6) * _smoothstep(186.5, 201.0, uz)
        - np.float32(3.6) * _smoothstep(206.0, 221.0, uz)
    )
    y_front = (
        np.float32(-17.4)
        - np.float32(3.8) * _smoothstep(150.0, 194.0, uz)
        + np.float32(6.4) * _smoothstep(202.0, 221.0, uz)
    )
    y_back = (
        np.float32(17.4)
        + np.float32(3.0) * _smoothstep(154.0, 196.0, uz)
        - np.float32(3.0) * _smoothstep(206.0, 222.0, uz)
    )
    y_c = np.float32(0.5) * (y_front + y_back)
    ry_env = np.float32(0.5) * (y_back - y_front)

    # Natural soft linen blousing right above the waist sash (Z = 154..172, +1.6..2.4v radial puff)
    # with broad, smooth asymmetric diagonal drape waves confined to the bloused waist band
    # so the upper chest & upper back stay completely free of concentric contour rings!
    blouse_env = np.exp(-((uz - np.float32(161.5)) * np.float32(1.0 / 5.8)) ** 2)
    broad_wave = (
        np.float32(0.62) * np.sin(uz * np.float32(0.24) + ux * np.float32(0.075) + np.float32(0.55))
        + np.float32(0.38) * np.sin(
            uz * np.float32(0.18) - ux * np.float32(0.085) + uy * np.float32(0.060) - np.float32(0.75)
        )
    )
    blouse_puff = blouse_env * (np.float32(2.20) + np.float32(0.32) * broad_wave)

    rx_eff = rx_env + np.float32(0.95) * blouse_puff
    ry_eff = ry_env + np.float32(0.96) * blouse_puff

    # Smooth rounded-elliptic XY cross-section (p = 2.28): completely bridges pecs/abs/scapulae
    # while curving naturally enough across front & back to eliminate flat-plane bullseye rings!
    p_se = np.float32(2.28)
    nx_se = ax / np.maximum(rx_eff, np.float32(1.0))
    ny_se = np.abs(uy - y_c) / np.maximum(ry_eff, np.float32(1.0))
    r_se = np.power(
        np.power(nx_se, p_se) + np.power(ny_se, p_se) + np.float32(1e-8),
        np.float32(1.0 / 2.28),
    )
    d_cloth_env = (r_se - np.float32(1.0)) * np.minimum(rx_eff, ry_eff)
    # Cap smooth envelope vertically to Z = 148..218.5 so upper traps flow naturally into collar
    d_cloth_env = smax(d_cloth_env, np.maximum(np.float32(147.8) - uz, uz - np.float32(218.5)), 2.2)

    # Minimum anatomical safety offset guarantees ZERO skin poke-through on sloping traps
    # & outer shoulders while letting `d_cloth_env` completely define the chest/abs/back!
    t_safety = np.float32(1.90) + np.float32(0.75) * _smoothstep(210.0, 222.0, uz)
    # Keep outer underarm lat flank (Z = 178..189, |x| > 22.5) tailored for crisp arm-waist daylight
    underarm_z_t = np.exp(-((uz - np.float32(185.0)) * np.float32(1.0 / 4.2)) ** 2)
    underarm_x_t = _smoothstep(22.5, 27.5, ax)
    t_safety = t_safety - np.float32(0.55) * underarm_z_t * underarm_x_t

    d_torso_cloth = smin(d_body - t_safety, d_cloth_env, 1.6)

    # Bound torso vertically to Z = 148.0..226.5 so sloping trapezius is 100% covered into collar
    d_torso_v = np.maximum(np.float32(148.0) - uz, uz - np.float32(226.5))
    d_torso = smax(d_torso_cloth, d_torso_v, 0.30)

    # Strict underarm daylight guard on torso flank below Z = 189 (carves only air where d_body > 0.70!)
    x_torso_max = np.float32(28.6) + np.float32(5.5) * _smoothstep(188.5, 195.0, uz)
    d_torso = np.maximum(d_torso, np.minimum(ax - x_torso_max, d_body - np.float32(0.70)))

    # Keep bare neck cylinder above traps (Z > 216.5) strictly outside the torso cap
    neck_r_sq = (ux * np.float32(1.0 / 11.1)) ** 2 + ((uy - np.float32(0.5)) * np.float32(1.0 / 10.9)) ** 2
    d_neck_bore = (np.sqrt(neck_r_sq) - np.float32(1.0)) * np.float32(10.9)
    d_neck_bore_cut = np.maximum(d_neck_bore, np.float32(216.5) - uz)
    d_torso = smax(d_torso, -d_neck_bore_cut, 0.35)

    # ------------------------------------------------------------------
    # B. Wider Triangular Laced V-Neck Opening Carve (Z = 197..220, front y < -8)
    # ------------------------------------------------------------------
    # Wider canonical V half-width: |x| < 7.6 * ((z - 197) / 23) + 1.4
    v_hw = np.float32(7.6 / 23.0) * (uz - np.float32(197.0)) + np.float32(1.4)
    v_hw_clamped = np.minimum(v_hw, np.float32(9.6))
    d_v_open = np.maximum(
        ax - v_hw_clamped,
        np.maximum(uy - np.float32(-8.0), np.float32(197.0) - uz),
    )
    d_torso = smax(d_torso, -d_v_open, 0.30)

    # Subtle +0.35v proud folded V-placket edge hugging the V-opening
    v_edge_dist = ax - np.maximum(v_hw_clamped, np.float32(1.4))
    placket_band = (
        (uy < np.float32(-8.0))
        & (uz >= np.float32(195.2))
        & (uz <= np.float32(220.5))
        & (
            ((uz >= np.float32(196.8)) & (v_edge_dist >= np.float32(-0.15)) & (v_edge_dist <= np.float32(1.75)))
            | ((uz < np.float32(197.0)) & (ax <= np.float32(2.85)))
        )
    )
    d_torso = np.where(placket_band, d_torso - np.float32(0.35), d_torso)

    # ------------------------------------------------------------------
    # C. Wide Folded Medieval Turn-Down Collar & Front Collar Points (Z = 214..229)
    # ------------------------------------------------------------------
    # 1) Standing-to-folded collar stand hugging back & sides of neck (+3.8..4.5v radial)
    collar_t = _smoothstep(217.5, 228.8, uz)
    collar_rad = np.float32(3.85) + np.float32(0.65) * collar_t
    d_col_stand_out = d_body - collar_rad
    # True open collar: leave neck skin interior strictly untouched!
    d_col_stand_shell = np.maximum(d_col_stand_out, -(d_body + np.float32(0.15)))
    d_col_stand_ring = sd_ellipsoid(ux, uy, uz, 0.0, 0.9, 223.2, 18.2, 17.6, 8.2)
    d_col_stand = smax(d_col_stand_shell, d_col_stand_ring, 0.85)
    d_col_stand = smax(d_col_stand, np.maximum(np.float32(217.0) - uz, uz - np.float32(229.0)), 0.25)

    # 2) Wide turned-down outer collar fold hugging back & sides of upper traps (Z = 215..227.5)
    # Turns proud +4.6..5.5v over back/shoulders with a crisp overhanging lower lip casting real shadow!
    fold_drop = _smoothstep(227.0, 216.0, uz)
    rx_fold = np.float32(15.6) + np.float32(4.6) * fold_drop
    ry_fold = np.float32(15.2) + np.float32(4.4) * fold_drop
    dx_f = ux / rx_fold
    dy_f = (uy - np.float32(1.5)) / ry_fold
    d_fold_outer = (np.sqrt(dx_f * dx_f + dy_f * dy_f) - np.float32(1.0)) * np.minimum(rx_fold, ry_fold)
    d_fold_inner = (np.sqrt(neck_r_sq) - np.float32(1.0)) * np.float32(10.9)
    d_col_cape = np.maximum(d_fold_outer, -d_fold_inner)
    d_col_cape = smax(d_col_cape, np.maximum(np.float32(215.5) - uz, uz - np.float32(227.8)), 0.40)
    # Restrict back/side cape to y > -9.5 so front collar points form crisp angled lapel wings
    d_col_cape = smax(d_col_cape, np.float32(-9.5) - uy, 1.0)

    d_collar_band = smin(d_col_stand, d_col_cape, 0.95)

    # Clean wide front throat opening framing collarbone & top of V-neck
    col_open_hw = np.float32(8.8) + np.float32(1.2) * _smoothstep(219.0, 229.0, uz)
    d_col_front_cut = np.maximum(
        ax - col_open_hw,
        np.maximum(uy - np.float32(-6.2), np.float32(215.5) - uz),
    )
    d_collar_band = smax(d_collar_band, -d_col_front_cut, 0.35)

    # 3) Crisp Wide Left & Right Folded Turn-Down Collar Points Framing Collarbone (Z = 213.5..225.5)
    d_lapels = np.full_like(d_body, np.float32(1e4))
    for sx in (-1.0, 1.0):
        # Broad folded upper collar wing sweeping from neck side outward-forward over clavicle
        d_lap_body = sd_rotated_ellipsoid(
            ux,
            uy,
            uz,
            sx * 14.6,
            -11.2,
            219.6,
            6.5,
            4.5,
            4.5,
            rot=(20.0, sx * -20.0, sx * -28.0),
        )
        # Crisp downward-outward medieval collar point resting proud on upper chest!
        d_lap_pt = sd_tapered_capsule(
            ux,
            uy,
            uz,
            sx * 14.6,
            -8.2,
            224.2,
            sx * 15.2,
            -17.8,
            214.4,
            3.45,
            1.85,
        )
        # Inner folded lapel edge sweeping cleanly along top corner of V-neck
        d_lap_in = sd_tapered_capsule(
            ux,
            uy,
            uz,
            sx * 10.6,
            -10.2,
            224.0,
            sx * 12.2,
            -17.4,
            215.2,
            2.65,
            1.65,
        )
        d_lap = smin(d_lap_body, smin(d_lap_pt, d_lap_in, 1.0), 1.2)
        # Ensure lapel flaps never block the wide open V-throat corridor
        d_lap = smax(d_lap, -d_v_open, 0.30)
        d_lap = smax(d_lap, -d_col_front_cut, 0.35)
        # Keep crisp lower lapel point edge at Z = 213.5 and clean top under Z = 226.5
        d_lap = np.maximum(d_lap, np.maximum(np.float32(213.5) - uz, uz - np.float32(226.5)))
        d_lapels = np.minimum(d_lapels, d_lap)

    d_collar = smin(d_collar_band, d_lapels, 0.95)
    # Keep inner neck column skin strictly clean inside the collar opening
    d_collar = np.maximum(d_collar, -(d_body + np.float32(0.15)))
    d_collar = np.maximum(d_collar, uz - np.float32(229.0))

    # ------------------------------------------------------------------
    # D. Softer Pleated Peplum Shirt-Tails with Organic Inverted-V Drape (Z = 132..148)
    # ------------------------------------------------------------------
    # Softly flares outward (+3.55v at Z=148 -> +4.75v at Z=132) clearly over trousers
    pep_t = np.clip((np.float32(148.0) - uz) * np.float32(1.0 / 16.0), np.float32(0.0), np.float32(1.0))
    # 3–4 broad, soft vertical pleat ripples around the tunic skirt circumference
    pep_ang = np.arctan2(ux, -uy + np.float32(1e-4))
    pep_pleats = (
        np.float32(0.55) * np.cos(pep_ang * np.float32(4.0) + np.float32(0.35))
        + np.float32(0.30) * np.sin(pep_ang * np.float32(3.0) - np.float32(0.50))
    )
    pep_flare = np.float32(3.60) + np.float32(1.15) * pep_t + np.float32(0.72) * pep_t * pep_pleats

    d_peplum_raw = d_body - pep_flare
    # Smooth front/back tunic skirt bridge clears trousers' pelvis drape cleanly!
    d_pep_front = sd_rounded_box(ux, uy, uz, 0.0, -5.8, 139.5, 19.8, 13.0, 9.2, r=4.0)
    d_peplum_shell = smin(d_peplum_raw, d_pep_front, 2.4)

    # Gentle organic bottom hem undulation (slightly lifted at front center split corners)
    hem_z_base = (
        np.float32(132.0)
        + np.float32(1.35) * np.exp(-((ax - np.float32(5.0)) * np.float32(1.0 / 5.5)) ** 2) * (uy < np.float32(-6.0)).astype(np.float32)
        - np.float32(0.45) * pep_pleats
    )
    d_peplum_v = np.maximum(hem_z_base - uz, uz - np.float32(148.5))
    d_peplum = smax(d_peplum_shell, d_peplum_v, 0.28)
    d_peplum = np.maximum(d_peplum, np.float32(131.6) - uz)

    # Soft organic inverted-V front drape opening (replaces stiff rectangular notch!)
    # Starts gently parted near Z = 146.5 and curves gracefully wider to ~5.6v half-width at Z = 132
    inv_v_t = np.clip((np.float32(147.2) - uz) * np.float32(1.0 / 15.2), np.float32(0.0), np.float32(1.0))
    split_hw = np.float32(0.75) + np.float32(5.10) * (inv_v_t ** np.float32(1.35))
    d_pep_split = np.maximum(
        ax - split_hw,
        np.maximum(uy - np.float32(-8.0), uz - np.float32(147.2)),
    )
    d_peplum = smax(d_peplum, -d_pep_split, 0.55)

    # ------------------------------------------------------------------
    # E. Richer Cinched Woven Waist-Sash + Front-Right Side Knot & Tab (Z = 147..155)
    # ------------------------------------------------------------------
    # +3.55v proud fuller wrapped cloth sash with 3 gentle layered wrap folds
    sash_u = (uz - np.float32(151.0)) * np.float32(0.25)  # -1 at 147, +1 at 155
    sash_pleat = np.float32(0.24) * np.sin((uz - np.float32(147.0)) * np.float32(2.15))
    sash_round = np.float32(0.28) * (np.float32(1.0) - sash_u * sash_u)
    d_sash_band = d_body - (np.float32(3.45) + sash_round + sash_pleat)
    # Subtle front drape bridge so sash sits smoothly cinched across the waist under the bloused shirt
    d_sash_front = sd_rounded_box(ux, uy, uz, 0.0, -5.4, 151.0, 20.0, 12.1, 4.0, r=2.6)
    d_sash_band = smin(d_sash_band, d_sash_front, 1.6)
    d_sash_v = np.maximum(np.float32(147.0) - uz, uz - np.float32(155.0))
    d_sash_band = smax(d_sash_band, d_sash_v, 0.22)

    # Sculpted compact side-knot & tucked sash tail at front-right hip (x ~ -16..-10, y < -10)
    d_knot_core = sd_rotated_ellipsoid(
        ux,
        uy,
        uz,
        -13.4,
        -15.4,
        150.8,
        3.5,
        2.8,
        3.2,
        rot=(0.0, 8.0, -28.0),
    )
    # Tucked hanging sash tab descending cleanly over right peplum (Z = 138..150)
    d_sash_tab = sd_tapered_capsule(
        ux,
        uy,
        uz,
        -13.8,
        -15.6,
        149.8,
        -15.2,
        -16.6,
        138.6,
        2.65,
        2.20,
    )
    d_sash_tab = smax(d_sash_tab, -(d_body - np.float32(3.5)), 0.45)
    d_sash_tab = smax(d_sash_tab, d_body - np.float32(6.05), 0.45)
    d_sash_tab = np.maximum(d_sash_tab, np.float32(138.0) - uz)

    d_sash_knot = smin(d_knot_core, d_sash_tab, 0.9)
    d_sash_knot = np.maximum(d_sash_knot, uy - np.float32(-9.5))
    d_sash = smin(d_sash_band, d_sash_knot, 0.65)

    # ------------------------------------------------------------------
    # F. Bold Chunky 3D Criss-Cross Woven Cord Laces Across Wider V-Neck
    # ------------------------------------------------------------------
    d_cords = np.full_like(d_body, np.float32(1e4))
    sub_c, lx, ly, lz = _local_slice(
        cx[sub_s[0]],
        cy[sub_s[1]],
        cz[sub_s[2]],
        -11.0,
        11.0,
        -23.5,
        -8.0,
        198.5,
        219.0,
    )
    if sub_c is not None:
        d_b_c = d_body[sub_c]
        # 4 pairs of eyelets along the wider V-placket edges -> 3 bold stacked X crossings!
        z_levels = (200.5, 205.8, 211.2, 216.5)
        x_levels = [7.6 * ((zv - 197.0) / 23.0) + 2.05 for zv in z_levels]

        d_c_loc = np.full_like(d_b_c, np.float32(1e4))
        for k in range(len(z_levels) - 1):
            za, zb = z_levels[k], z_levels[k + 1]
            xa, xb = x_levels[k], x_levels[k + 1]

            # Diagonal strand 1 (\): chunky 0.95v radius sitting cleanly proud over chest skin
            dist_1 = _seg_dist_2d(lx, lz, -xa, za, xb, zb)
            tube_1 = np.sqrt(dist_1 * dist_1 + (d_b_c - np.float32(1.48)) ** 2) - np.float32(0.95)

            # Diagonal strand 2 (/): slightly prouder at d_body ~ 1.85v so 3D X overlaps crisply!
            dist_2 = _seg_dist_2d(lx, lz, xa, za, -xb, zb)
            tube_2 = np.sqrt(dist_2 * dist_2 + (d_b_c - np.float32(1.85)) ** 2) - np.float32(0.95)

            d_c_loc = np.minimum(d_c_loc, np.minimum(tube_1, tube_2))

        # Keep cords strictly in front chest (y < -8.0)
        d_c_loc = np.maximum(d_c_loc, ly - np.float32(-8.0))
        d_cords[sub_c] = d_c_loc

    # ------------------------------------------------------------------
    # Combine All Core Shirt Parts & Mask
    # ------------------------------------------------------------------
    d_cloth_main = np.minimum(
        d_torso,
        np.minimum(d_collar, np.minimum(d_peplum, d_sash)),
    )
    d_all = np.minimum(d_cloth_main, d_cords)

    shirt_mask = d_all <= np.float32(0.0)
    if not np.any(shirt_mask):
        return

    # ------------------------------------------------------------------
    # Smooth Painterly Woven Cloth Shading (Zero Muscle Shadows, Zero Stripes!)
    # ------------------------------------------------------------------
    ix, iy, iz = np.where(shirt_mask)
    px = ux[ix, 0, 0]
    py = uy[0, iy, 0]
    pz = uz[0, 0, iz]
    apx = np.abs(px)

    d_tr_v_s = d_torso[ix, iy, iz]
    d_co_v_s = d_collar[ix, iy, iz]
    d_pe_v_s = d_peplum[ix, iy, iz]
    d_sa_v_s = d_sash[ix, iy, iz]
    d_cd_v_s = d_cords[ix, iy, iz]

    # Broad, soft asymmetric horizontal/diagonal woven-linen drape shading (matches geometry!)
    soft_drape = (
        np.float32(0.58) * np.sin(pz * np.float32(0.24) + px * np.float32(0.075) + np.float32(0.55))
        + np.float32(0.42) * np.sin(
            pz * np.float32(0.18) - px * np.float32(0.090) + py * np.float32(0.065) - np.float32(0.75)
        )
    )

    # Extra soft horizontal/diagonal blousing fold shading above the waist sash (Z = 154..174)
    blouse_sh_env = np.exp(-((pz - np.float32(162.5)) * np.float32(1.0 / 8.5)) ** 2)
    blouse_sh = blouse_sh_env * soft_drape * np.float32(0.11)

    # Broad vertical peplum pleat shading matching the 3–4 sculpted hem pleats (Z = 132..148)
    pep_env = ((pz >= np.float32(131.5)) & (pz <= np.float32(147.8))).astype(np.float32)
    p_ang = np.arctan2(px, -py + np.float32(1e-4))
    pep_fold = pep_env * (
        np.float32(0.65) * np.cos(p_ang * np.float32(4.0) + np.float32(0.35))
        + np.float32(0.35) * np.sin(p_ang * np.float32(3.0) - np.float32(0.50))
    ) * np.float32(0.14)

    # Clean studio form light: smooth front chest/shoulder lift, subtle height gradient
    front_lift = np.clip((-py - np.float32(1.0)) * np.float32(1.0 / 18.0), np.float32(-0.10), np.float32(0.14))
    upper_lift = np.clip((pz - np.float32(150.0)) * np.float32(0.10 / 76.0), np.float32(-0.04), np.float32(0.10))

    # Grounded shadow under bloused waist overhang (Z = 154..157) & under sash onto peplum (Z = 145..147.5)
    blouse_under = np.exp(-((pz - np.float32(155.2)) * np.float32(1.0 / 1.5)) ** 2) * np.float32(0.28)
    sash_cast = np.exp(-((pz - np.float32(146.5)) * np.float32(1.0 / 1.6)) ** 2) * np.float32(0.36)

    # Subtle side seams along outer torso flanks (y ~ 0.8, |x| > 20)
    torso_flank = _smoothstep(19.5, 24.0, apx) * ((pz > np.float32(155.0)) & (pz < np.float32(196.0))).astype(np.float32)
    side_seam = np.exp(-((py - np.float32(0.8)) * np.float32(1.0 / 0.82)) ** 2) * torso_flank * np.float32(0.20)

    # Crisp shadow tucked directly underneath wide folded collar points & back cape (Z = 212..216)
    is_collar = (d_co_v_s <= np.float32(0.0)) & (d_co_v_s <= d_tr_v_s + np.float32(0.25))
    lapel_under = (
        np.exp(-((pz - np.float32(213.4)) * np.float32(1.0 / 1.8)) ** 2)
        * (py < np.float32(-8.0)).astype(np.float32)
        * np.exp(-((apx - np.float32(13.5)) * np.float32(1.0 / 6.0)) ** 2)
        * (~is_collar).astype(np.float32)
        * np.float32(0.28)
    ) + (
        np.exp(-((pz - np.float32(215.2)) * np.float32(1.0 / 1.8)) ** 2)
        * (py > np.float32(4.0)).astype(np.float32)
        * np.exp(-(apx * np.float32(1.0 / 16.5)) ** 2)
        * (~is_collar).astype(np.float32)
        * np.float32(0.26)
    )
    # Soft collar turn-over fold crease & upper lapel highlight
    collar_crease = (
        np.exp(-((pz - np.float32(223.0)) * np.float32(1.0 / 1.6)) ** 2)
        * is_collar.astype(np.float32)
        * np.float32(0.18)
    )
    collar_top_hi = (
        np.exp(-((pz - np.float32(226.8)) * np.float32(1.0 / 2.0)) ** 2)
        * is_collar.astype(np.float32)
        * np.float32(0.11)
    )

    tone = (
        np.float32(0.65)
        + np.float32(0.08) * soft_drape
        + blouse_sh
        + pep_fold
        + front_lift
        + upper_lift
        + collar_top_hi
        - blouse_under
        - sash_cast
        - side_seam
        - lapel_under
        - collar_crease
    )
    tone = np.clip(tone, np.float32(0.04), np.float32(0.98))
    col = dye.sample_ramp(tone)

    # 1. Subtle Tone-Matched Stitched Placket Edging along Wider V-Neck (dye.shadow / dye.deep!)
    # Avoids stark bright tan trim on pale linen while framing the V-opening crisply!
    v_hw_s = np.minimum(np.float32(7.6 / 23.0) * (pz - np.float32(197.0)) + np.float32(1.4), np.float32(9.6))
    v_ed_s = apx - np.maximum(v_hw_s, np.float32(1.4))
    placket_m = (
        (py < np.float32(-8.0))
        & (pz >= np.float32(195.2))
        & (pz <= np.float32(220.5))
        & (
            ((pz >= np.float32(196.8)) & (v_ed_s >= np.float32(-0.2)) & (v_ed_s <= np.float32(1.75)))
            | ((pz < np.float32(197.0)) & (apx <= np.float32(2.85)))
        )
    )
    if np.any(placket_m):
        # Tone-matched stitched seam: shifts cleanly toward dye.shadow, deeper on inner seam lip
        plack_tone = np.clip(tone[placket_m] - np.float32(0.24), np.float32(0.06), np.float32(0.76))
        inner_lip = (v_ed_s[placket_m] <= np.float32(0.65)) | (pz[placket_m] < np.float32(197.0))
        plack_tone = np.where(inner_lip, np.maximum(plack_tone - np.float32(0.16), np.float32(0.02)), plack_tone)
        col[placket_m] = dye.sample_ramp(plack_tone)

    # 2. Dark Eyelet Dots along V-Placket Edges (4 pairs matching bold cord anchors!)
    eyelet_m = np.zeros(len(px), dtype=bool)
    for zv in (200.5, 205.8, 211.2, 216.5):
        xe = 7.6 * ((zv - 197.0) / 23.0) + 2.30
        d_eye_sq = (apx - np.float32(xe)) ** 2 + (pz - np.float32(zv)) ** 2
        eyelet_m |= (py < np.float32(-8.0)) & (d_eye_sq <= np.float32(1.10 ** 2))
    if np.any(eyelet_m):
        col[eyelet_m] = np.clip(dye.cord * np.float32(0.60), np.float32(0.0), np.float32(1.0))

    # 3. Subtle Tone-Matched Collar Edge Stitch (dye.shadow along outer folded lapel border)
    collar_edge = is_collar & (
        ((py < np.float32(-11.0)) & (pz >= np.float32(213.8)) & (pz <= np.float32(215.4)) & (apx >= np.float32(9.0)))
        | (pz >= np.float32(227.6))
    )
    if np.any(collar_edge):
        col[collar_edge] = dye.sample_ramp(np.clip(tone[collar_edge] - np.float32(0.18), np.float32(0.05), np.float32(0.82)))

    # 4. Refined Tone-Matched Peplum Stitched Hem (replaces stark bright tan hem border)
    inv_v_s = np.clip((np.float32(147.2) - pz) * np.float32(1.0 / 15.2), np.float32(0.0), np.float32(1.0))
    split_hw_s = np.float32(0.75) + np.float32(5.10) * (inv_v_s ** np.float32(1.35))
    pep_hem_m = (d_pe_v_s <= np.float32(0.0)) & (
        (pz <= np.float32(133.8))
        | ((py < np.float32(-8.0)) & (pz < np.float32(146.8)) & (apx >= split_hw_s - np.float32(0.2)) & (apx <= split_hw_s + np.float32(1.25)))
    )
    if np.any(pep_hem_m):
        col[pep_hem_m] = dye.sample_ramp(np.clip(tone[pep_hem_m] - np.float32(0.22), np.float32(0.04), np.float32(0.78)))

    # 5. Richer Cinched Woven Waist-Sash + Front-Right Side Knot & Tucked Tab
    is_sash = (d_sa_v_s <= np.float32(0.0)) & (d_sa_v_s <= np.minimum(d_tr_v_s, d_pe_v_s) + np.float32(0.15))
    if np.any(is_sash):
        spz = pz[is_sash]
        spx = px[is_sash]
        spy = py[is_sash]
        # Rich 3-fold horizontal woven wrap shading + crisp top/bottom sash edge shadow
        wrap_wave = np.sin((spz - np.float32(147.0)) * np.float32(2.15))
        wrap_seam = (
            np.exp(-((spz - np.float32(149.4)) * np.float32(1.0 / 0.45)) ** 2)
            + np.exp(-((spz - np.float32(152.3)) * np.float32(1.0 / 0.45)) ** 2)
        ) * np.float32(0.32)
        sash_edge_sh = (
            np.exp(-((spz - np.float32(147.1)) * np.float32(1.0 / 0.55)) ** 2)
            + np.exp(-((spz - np.float32(154.9)) * np.float32(1.0 / 0.55)) ** 2)
        ) * np.float32(0.18)
        knot_hi = (
            np.exp(-(((spx + np.float32(13.4)) * np.float32(0.28)) ** 2 + ((spz - np.float32(151.0)) * np.float32(0.32)) ** 2))
            * (spy < np.float32(-12.0)).astype(np.float32)
            * np.float32(0.24)
        )
        sash_tone = np.clip(
            np.float32(0.56)
            + np.float32(0.18) * wrap_wave
            + front_lift[is_sash]
            + knot_hi
            - wrap_seam
            - sash_edge_sh,
            np.float32(0.04),
            np.float32(0.95),
        )
        sash_col = _sample_sash_color(dye, sash_dye, sash_tone)
        # Subtle dark woven stitch at very bottom of tucked sash tail (Z <= 139.8)
        tab_tip = spz <= np.float32(139.8)
        if np.any(tab_tip):
            sash_col[tab_tip] = dye.cord
        col[is_sash] = sash_col

    # 6. Bold 3D Criss-Cross Woven Cord Laces (highest priority so cords pop at 132px!)
    is_cord = d_cd_v_s <= np.float32(0.0)
    if np.any(is_cord):
        cord_lift = np.float32(0.84) + np.float32(0.28) * np.clip(
            (np.float32(-13.5) - py[is_cord]) * np.float32(0.20),
            np.float32(-0.3),
            np.float32(1.0),
        )
        col[is_cord] = np.clip(dye.cord[None, :] * cord_lift[:, None], np.float32(0.0), np.float32(1.0))

    g_sl = _global_slice(sl_core, sub_s)
    canvas.occ[g_sl][shirt_mask] = True
    canvas.mat[g_sl][shirt_mask] = np.uint8(MAT_CLOTH)
    canvas.part[g_sl][shirt_mask] = np.uint8(PART_SHIRT)
    canvas.rgb[g_sl][shirt_mask] = col


def _equip_shirt_sleeve(
    canvas: VoxelCanvas,
    sl_arm: tuple[slice, slice, slice],
    d_arm: np.ndarray,
    sx: float,
    dye: ClothDye,
) -> None:
    """Sculpt one full-length tailored linen sleeve + folded wrist cuff (`Z = 126..221.5`) on `d_arm`."""
    ax_1d = canvas.xs[sl_arm[0]]
    ay_1d = canvas.ys[sl_arm[1]]
    az_1d = canvas.zs[sl_arm[2]]

    xmin = 25.0 if sx > 0 else -60.0
    xmax = 60.0 if sx > 0 else -25.0
    sub_a, ux, uy, uz = _local_slice(ax_1d, ay_1d, az_1d, xmin, xmax, -21.5, 20.5, 125.0, 223.0)
    if sub_a is None:
        return

    d_limb = d_arm[sub_a]
    apx_grid = np.abs(ux)

    # ------------------------------------------------------------------
    # Full-Length Tailored Linen Sleeve (Z = 133.6..221.5)
    # ------------------------------------------------------------------
    # Smooth relaxed woven-cloth cylinder over upper arm & elbow (deltoid -> elbow Z = 158)
    # bridges cleanly over bicep/tricep/brachialis hollows, then caps cleanly above the
    # lower forearm (Z = 152) so the sleeve tapers naturally down into the wrist & glove cuff.
    d_upper_env = sd_elliptic_capsule(
        ux, uy, uz,
        sx * 36.2, 0.4, 206.5,
        sx * 45.6, 2.7, 158.0,
        11.1, 11.4, 10.5, 10.9,
    )
    d_upper_env = smax(d_upper_env, np.float32(152.0) - uz, 3.0)

    # Soft gathered linen fullness over deltoid cap (Z = 200..220)
    delt_puff = np.float32(0.42) * np.exp(-((uz - np.float32(209.5)) * np.float32(1.0 / 9.0)) ** 2)

    # Smooth natural taper from upper sleeve (+2.92v) over elbow (Z = 158) down lower forearm (+1.94v)
    upper_w = _smoothstep(138.0, 166.0, uz)
    t_base = np.float32(1.94) + np.float32(0.98) * upper_w

    # Subtle soft elbow drape ease & low-frequency diagonal fold (Z = 152..166, decays to 0 by Z = 145)
    elbow_env = np.exp(-((uz - np.float32(159.0)) * np.float32(1.0 / 5.2)) ** 2)
    elbow_ease = np.float32(0.28) * elbow_env
    elbow_wave = np.float32(0.20) * elbow_env * np.sin(
        uz * np.float32(0.34) + uy * np.float32(0.14) + np.float32(0.6 * sx)
    )

    # Subtle soft gather directly above the wrist cuff (Z = 134..138, stays slim <= +2.02v under gloves)
    wrist_gather = np.float32(0.08) * np.exp(-((uz - np.float32(135.8)) * np.float32(1.0 / 2.2)) ** 2)

    t_sleeve = t_base + delt_puff + elbow_ease + elbow_wave + wrist_gather
    # Keep inner underarm seam tailored cleanly below Z = 189 to preserve full arm-waist daylight
    underarm_z_s = np.exp(-((uz - np.float32(185.0)) * np.float32(1.0 / 4.2)) ** 2)
    underarm_x_s = np.float32(1.0) - _smoothstep(30.5, 36.5, apx_grid)
    t_sleeve = t_sleeve - np.float32(1.55) * underarm_z_s * underarm_x_s

    # Smoothly union minimum anatomical clearance with relaxed upper-arm/elbow cloth cylinder
    d_body_shell = smin(
        d_limb - t_sleeve,
        d_upper_env - (elbow_ease * np.float32(0.50) + elbow_wave),
        1.6,
    )
    d_body_v = np.maximum(np.float32(133.6) - uz, uz - np.float32(221.5))
    d_upper = smax(d_body_shell, d_body_v, 0.24)

    # ------------------------------------------------------------------
    # Tailored Folded / Gathered Wrist Cuff (Z = 126.0..134.0, +2.1..2.36v)
    # ------------------------------------------------------------------
    # Covers WRIST_Z = 128.0 cleanly down to base of hand/fist (Z = 126.0) when bare-handed,
    # while remaining slim enough for Adventurer Gloves' flared cuff (Z = 132..145) to wrap over.
    cuff_u = (uz - np.float32(130.0)) * np.float32(1.0 / 4.0)  # -1 at Z=126, 0 at Z=130, +1 at Z=134
    cuff_r = np.float32(2.36) - np.float32(0.24) * np.minimum(cuff_u * cuff_u, np.float32(1.2))
    # Subtle horizontal fold crease at upper cuff seam (Z ~ 133.6)
    cuff_r = cuff_r - np.float32(0.14) * np.exp(-((uz - np.float32(133.6)) * np.float32(1.0 / 0.65)) ** 2)

    d_cuff_shell = d_limb - cuff_r
    d_cuff_v = np.maximum(np.float32(126.0) - uz, uz - np.float32(134.0))
    d_cuff = smax(d_cuff_shell, d_cuff_v, 0.16)
    # Crisp finished wrist cuff bottom edge strictly at Z = 126.0 (exposes bare hand Z < 126!)
    d_cuff = np.maximum(d_cuff, np.float32(126.0) - uz)

    d_sleeve = np.minimum(d_upper, d_cuff)

    # ------------------------------------------------------------------
    # Strict Armpit & Hip Daylight Guard (ZERO Arm-to-Torso/Hip Webbing Below Z = 188!)
    # ------------------------------------------------------------------
    x_inner_cut = np.float32(31.5) - np.float32(4.9) * _smoothstep(190.0, 198.5, uz)
    d_inward_guard = x_inner_cut - apx_grid
    d_sleeve = np.maximum(d_sleeve, np.minimum(d_inward_guard, d_limb - np.float32(0.70)))

    # Enforce hard vertical limits Z in [126.0, 221.5]
    d_sleeve = np.maximum(d_sleeve, np.maximum(np.float32(126.0) - uz, uz - np.float32(221.5)))

    g_sl = _global_slice(sl_arm, sub_a)
    sleeve_mask = d_sleeve <= np.float32(0.0)

    # Order independence: if gloves were already equipped on this arm, tuck the wrist cuff
    # cleanly inside the glove gauntlet (Z >= 134.5) and never overwrite existing PART_GLOVES!
    existing_part = canvas.part[g_sl]
    if np.any(existing_part == np.uint8(PART_GLOVES)):
        sleeve_mask &= (uz >= np.float32(134.5)) & (existing_part != np.uint8(PART_GLOVES))

    if not np.any(sleeve_mask):
        return

    # ------------------------------------------------------------------
    # Smooth Painterly Full-Sleeve, Soft Elbow Drape & Tailored Wrist Cuff Shading
    # ------------------------------------------------------------------
    ix, iy, iz = np.where(sleeve_mask)
    px = ux[ix, 0, 0]
    py = uy[0, iy, 0]
    pz = uz[0, 0, iz]
    apx = np.abs(px)

    # Smooth low-frequency diagonal woven-linen sleeve folds (zero high-frequency striping!)
    sl_fold = (
        np.float32(0.62) * np.sin(pz * np.float32(0.24) + py * np.float32(0.11) + np.float32(0.6 * sx))
        + np.float32(0.38) * np.cos(pz * np.float32(0.18) - px * np.float32(0.09) + np.float32(0.4))
    )

    front_lift = np.clip((-py - np.float32(0.5)) * np.float32(1.0 / 15.0), np.float32(-0.10), np.float32(0.14))
    top_delt_lift = (
        np.exp(-((pz - np.float32(211.0)) * np.float32(1.0 / 9.5)) ** 2)
        * _smoothstep(32.0, 42.0, apx)
        * np.float32(0.14)
    )

    # Subtle set-in shoulder seam line (gentle so shoulder flows organically into torso!)
    sh_seam = (
        np.exp(-((apx - np.float32(31.5)) * np.float32(1.0 / 1.3)) ** 2)
        * ((pz > np.float32(195.0)) & (pz < np.float32(218.0))).astype(np.float32)
        * np.float32(0.06)
    )

    # Soft elbow drape articulation: gentle inner-front flex crease + outer elbow highlight
    elbow_band = np.exp(-((pz - np.float32(158.5)) * np.float32(1.0 / 4.2)) ** 2)
    elbow_crease = elbow_band * (np.float32(1.0) - _smoothstep(-1.0, 5.5, py)) * np.float32(0.14)
    elbow_back_hi = (
        np.exp(-((pz - np.float32(157.5)) * np.float32(1.0 / 4.5)) ** 2)
        * _smoothstep(3.5, 9.5, py)
        * np.float32(0.08)
    )

    # Subtle soft linen gather shading just above wrist cuff (Z = 134..141)
    wrist_gather_sh = (
        np.exp(-((pz - np.float32(136.5)) * np.float32(1.0 / 3.5)) ** 2)
        * np.sin(pz * np.float32(0.45) + py * np.float32(0.18) + np.float32(0.5 * sx))
        * np.float32(0.07)
    )

    # Crisp horizontal crease shadow at top of tailored wrist cuff (Z = 134.0)
    cuff_top_crease = np.exp(-((pz - np.float32(134.0)) * np.float32(1.0 / 0.80)) ** 2) * np.float32(0.40)
    # Rounded fabric highlight across tailored wrist cuff belly (Z = 128..132)
    cuff_belly_hi = np.exp(-((pz - np.float32(130.0)) * np.float32(1.0 / 2.2)) ** 2) * np.float32(0.13)
    # Grounded underside overhang lip shadow at wrist cuff bottom edge (Z = 126.0..126.8)
    cuff_bot_sh = np.exp(-((pz - np.float32(126.1)) * np.float32(1.0 / 0.78)) ** 2) * np.float32(0.28)

    tone = (
        np.float32(0.65)
        + np.float32(0.085) * sl_fold
        + front_lift
        + top_delt_lift
        + elbow_back_hi
        + wrist_gather_sh
        + cuff_belly_hi
        - sh_seam
        - elbow_crease
        - cuff_top_crease
        - cuff_bot_sh
    )
    tone = np.clip(tone, np.float32(0.04), np.float32(0.98))
    col = dye.sample_ramp(tone)

    # Subtle tone-matched stitched wrist-cuff hem border (Z = 126.0..127.4)
    cuff_hem_m = (pz >= np.float32(126.0)) & (pz <= np.float32(127.4))
    if np.any(cuff_hem_m):
        col[cuff_hem_m] = dye.sample_ramp(
            np.clip(tone[cuff_hem_m] - np.float32(0.18), np.float32(0.04), np.float32(0.80))
        )

    canvas.occ[g_sl][sleeve_mask] = True
    canvas.mat[g_sl][sleeve_mask] = np.uint8(MAT_CLOTH)
    canvas.part[g_sl][sleeve_mask] = np.uint8(PART_SHIRT)
    canvas.rgb[g_sl][sleeve_mask] = col


def equip_adventurer_shirt(
    canvas: VoxelCanvas,
    rig: dict,
    color: str = "linen",
    trim_color: str | None = None,
    sash_color: str | None = None,
) -> None:
    """Sculpt signature adventurer linen shirt (`Z = 126..229`) onto `canvas`.

    Builds strictly from two region-isolated SDF sets (`rig["d_core"]` for smooth
    bloused torso, wide folded turn-down collar, wider laced V-neck, richer waist-sash,
    and organically pleated peplum; `rig["d_arm_l"]` & `rig["d_arm_r"]` for full-length
    tailored linen sleeves extending smoothly over the elbow down to folded wrist cuffs
    at `Z = 126..134`) with zero arm-to-torso/hip webbing below the armpit. Safe to
    call independently or in any order with `equip_adventurer_pants` and
    `equip_adventurer_gloves`.
    """
    sl_core = rig.get("sl_core")
    d_core = rig.get("d_core")
    if sl_core is None or d_core is None:
        raise ValueError("rig must contain 'sl_core' and 'd_core' from sculpt_male_body(..., return_sdfs=True)")

    dye = make_cloth_dye(color, trim_color=trim_color)
    sash_dye = make_cloth_dye(sash_color) if sash_color else None

    # 1. Core Torso + Wide Folded Collar + Wider Laced V-Neck + Richer Waist-Sash + Pleated Peplum
    _equip_shirt_core(canvas, sl_core, d_core, dye, sash_dye)

    # 2. Region-Isolated Full-Length Tailored Linen Sleeves + Folded Wrist Cuffs (Left & Right Arms)
    sl_arm_l, d_arm_l = rig.get("sl_arm_l"), rig.get("d_arm_l")
    if sl_arm_l is not None and d_arm_l is not None:
        _equip_shirt_sleeve(canvas, sl_arm_l, d_arm_l, +1.0, dye)

    sl_arm_r, d_arm_r = rig.get("sl_arm_r"), rig.get("d_arm_r")
    if sl_arm_r is not None and d_arm_r is not None:
        _equip_shirt_sleeve(canvas, sl_arm_r, d_arm_r, -1.0, dye)


__all__ = [
    "equip_adventurer_pants",
    "equip_adventurer_shirt",
]
