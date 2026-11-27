"""IdleRealm Hero V6 — Stylized ~5.8-Head JRPG Male Head, Confident Blue Eyes & Chunky Tousled Chestnut Hair.

Canonical Coordinate Contract:
    - Scale: 1.0 unit = 1 voxel (TARGET_HEIGHT = 300 voxels)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera
    - +Z: up (Z = 0 floor sole to Z = 300 top hair crest, exact max voxel k = 299)

Shared ~5.8-Head Neck Junction Contract (LOCKED with body_physique.py):
    - Body module builds heroic neck centered at (X = 0.0, Y = 0.5) up to Z = 230.0
      (rx = 10.8, ry = 10.5 at Z = 222 tapering to rx = 10.0, ry = 9.8 at Z = 229).
    - Head blends seamlessly onto this neck from Z = 226 upward using identical
      skin base hex_to_lin("#E29B70"), bare head Z = 226..278 (height 52v),
      cheek width ~38-39v, strong heroic V-chin at Z = 226.0 (k = 226), Y ~ -16.8.
"""

from __future__ import annotations

import numpy as np

from .sdf_core import (
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    VoxelCanvas,
    hex_to_lin,
    smin,
    smax,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_curved_tuft,
    tuft_bbox,
)

# -----------------------------------------------------------------------------
# Part IDs (non-overlapping with lower body parts)
# -----------------------------------------------------------------------------

PART_HEAD = 10
PART_HAIR = 11
PART_EYE = 12
PART_BROW = 13

# -----------------------------------------------------------------------------
# Canonical Stylized Palette (Linear float32 RGB)
# -----------------------------------------------------------------------------

SKIN_BASE = hex_to_lin("#E29B70")
SKIN_HIGHLIGHT = hex_to_lin("#EDA87E")
SKIN_CHEEK_BLUSH = hex_to_lin("#E89267")
SKIN_SHADOW_SOFT = hex_to_lin("#C47D56")
SKIN_NOSE_SHADOW = hex_to_lin("#B4704E")
SKIN_MOUTH_CREASE = hex_to_lin("#945036")

EYE_LASH = hex_to_lin("#141B26")
EYE_SCLERA = hex_to_lin("#E4D8CE")
EYE_SCLERA_SHADE = hex_to_lin("#CBBDB2")
EYE_IRIS_RIM = hex_to_lin("#122448")
EYE_IRIS_UPPER = hex_to_lin("#163468")
EYE_IRIS_MID = hex_to_lin("#2663B6")
EYE_IRIS_LOWER_A = hex_to_lin("#3A95E2")
EYE_IRIS_LOWER_B = hex_to_lin("#5FB9FA")
EYE_PUPIL = hex_to_lin("#101824")
EYE_CATCHLIGHT = hex_to_lin("#FFFFFF")

BROW_BASE = hex_to_lin("#3A2114")
BROW_HIGHLIGHT = hex_to_lin("#543320")

HAIR_ROOT = hex_to_lin("#2A160D")
HAIR_BODY = hex_to_lin("#52311E")
HAIR_RIDGE = hex_to_lin("#74472E")
HAIR_TIP = hex_to_lin("#925E3F")


def _lerp_color(c0: np.ndarray, c1: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Linearly interpolate (3,) colors by broadcastable float32 weight w in [0, 1]."""
    wf = np.clip(w, np.float32(0.0), np.float32(1.0))[..., None]
    return (c0 * (np.float32(1.0) - wf) + c1 * wf).astype(np.float32)


def _hair_ramp(tone: np.ndarray) -> np.ndarray:
    """Rich, deep 4-stop chestnut linear RGB ramp matching male_a_underwear.png.

    Deep shadow roots & inner crevices (#2A160D), rich dark-mid chestnut body
    (#52311E), warm chestnut lit midtone (#74472E), and sunlit outer ridge/tip
    highlight (#925E3F — strictly on upper-most outer edges, never pale peach).
    """
    t = np.clip(tone, np.float32(0.0), np.float32(1.0))
    # Stop 0.00 -> 0.44: deep shadow roots/crevices -> rich dark-mid chestnut body
    w0 = np.clip(t * np.float32(1.0 / 0.44), np.float32(0.0), np.float32(1.0))
    c01 = _lerp_color(HAIR_ROOT, HAIR_BODY, w0)
    # Stop 0.44 -> 0.80: rich dark-mid chestnut body -> warm chestnut lit midtone
    w1 = np.clip((t - np.float32(0.44)) * np.float32(1.0 / 0.36), np.float32(0.0), np.float32(1.0))
    c12 = _lerp_color(HAIR_BODY, HAIR_RIDGE, w1)
    # Stop 0.80 -> 1.00: warm chestnut midtone -> sunlit outer ridge/tip highlight
    w2 = np.clip((t - np.float32(0.80)) * np.float32(1.0 / 0.20), np.float32(0.0), np.float32(1.0))
    c23 = _lerp_color(HAIR_RIDGE, HAIR_TIP, w2)

    out = np.where((t < np.float32(0.44))[..., None], c01, c12)
    out = np.where((t >= np.float32(0.80))[..., None], c23, out)
    return out.astype(np.float32)


# -----------------------------------------------------------------------------
# 1. Larger ~5.8-Head Anime Face, Smooth Cheek Planes, V-Chin, Wedge Nose & Ears
# -----------------------------------------------------------------------------

def _sculpt_head_and_face(canvas: VoxelCanvas) -> None:
    """Sculpt the larger ~5.8-head JRPG face (Z=226..278, cheek width 38-39v),
    seamless neck junction, wedge nose, ears, clean mouth, eyes & bold brows."""
    sl, x, y, z = canvas.bbox_slice(-25.0, 25.0, -24.0, 25.0, 224.0, 281.0)
    if sl is None:
        return

    ax = np.abs(x)

    # --- Enlarged cranium dome (crown Z ~ 277.5-278, centered near (0, 1.5, 257)) ---
    d_cranium = sd_ellipsoid(x, y, z, 0.0, 1.5, 257.4, 18.5, 19.6, 20.4)

    # --- Fuller smooth cheeks / midface (cheek width 38-39v) ---
    d_midface = sd_ellipsoid(x, y, z, 0.0, -0.5, 248.2, 18.4, 17.8, 14.8)
    d_head = smin(d_cranium, d_midface, k=3.0)

    # --- Stronger heroic V-jawline & wide clean chin (Z = 226.0, Y ~ -16.8) ---
    # Upper cheek tapering cleanly to strong gonial jaw angle (Z = 234.5)
    d_jaw_ramus = sd_tapered_capsule(ax, y, z, 14.8, -0.5, 245.5, 11.6, -3.2, 234.6, 4.0, 3.4)
    # Jaw angle converging smoothly to widened heroic chin tip (end x = 3.2)
    d_jaw_v = sd_tapered_capsule(ax, y, z, 11.6, -3.2, 234.6, 3.2, -13.5, 228.8, 3.4, 2.8)
    # Wide solid heroic chin eminence (rx = 5.5, rz = 3.2 -> zero hanging 1-voxel teeth!)
    d_chin = sd_rotated_ellipsoid(x, y, z, 0.0, -13.3, 228.8, 5.5, 4.0, 3.2, rot=(-6.0, 0.0, 0.0))
    # Smooth lower-face / philtrum fullness connecting cheeks into chin
    d_muzzle = sd_ellipsoid(x, y, z, 0.0, -9.8, 236.0, 9.5, 7.8, 6.9)

    d_jaw = smin(d_jaw_ramus, d_jaw_v, k=2.2)
    d_jaw = smin(d_jaw, d_chin, k=1.8)
    d_jaw = smin(d_jaw, d_muzzle, k=2.2)
    d_head = smin(d_head, d_jaw, k=2.2)

    # --- Gently flatten front facial plane so eyes & cheeks sit cleanly with ZERO waffle-pitting ---
    # Front face sits cleanly around Y ~ -17.4 at eyes/cheeks, tapering subtly to Y ~ -16.8 at chin
    y_front_plane = np.float32(-17.45) + np.float32(0.032) * np.clip(
        np.float32(246.0) - z, np.float32(0.0), np.float32(20.0)
    )
    front_cut = y_front_plane - y
    d_head = smax(d_head, front_cut, k=2.4)

    # --- Subtle heroic brow ridge shelf above eye plane (Z = 252..255) ---
    d_brow_shelf = sd_ellipsoid(x, y, z, 0.0, -13.2, 253.8, 13.8, 4.8, 2.2)
    d_head = smin(d_head, d_brow_shelf, k=2.0)

    # --- Clean submental under-chin shelf: flat solid chin base at k = 226 (Z = 226.0), slopes up behind chin ---
    jaw_floor = np.float32(225.95) + np.float32(0.32) * np.clip(
        y + np.float32(13.2), np.float32(0.0), np.float32(8.5)
    )
    submental_cut = np.where(y < np.float32(-5.2), jaw_floor - z, np.float32(-10.0))
    d_head = smax(d_head, submental_cut, k=0.55)

    # --- Seamless upper neck junction (matches body neck at Z = 226..230, (0, 0.5), rx=10.0..10.4, ry=9.8..10.2) ---
    d_neck = sd_elliptic_capsule(
        x, y, z,
        0.0, 0.5, 227.5,
        0.0, 1.5, 241.5,
        10.15, 9.95,
        10.4, 10.2,
    )
    d_neck = smax(d_neck, np.float32(227.4) - z, k=0.25)
    d_head = smin(d_head, d_neck, k=2.0)

    # --- Subtle clean chin contour hollow just below mouth (Z = 231.0) ---
    d_dimple = sd_ellipsoid(x, y, z, 0.0, -17.5, 231.2, 3.0, 0.9, 0.85)
    d_head = smax(d_head, -d_dimple, k=0.8)

    # --- Soft tapered triangular anime wedge nose (Z = 239.5..247.0, NO rigid stick!) ---
    d_nose = sd_elliptic_capsule(
        x, y, z,
        0.0, -16.6, 247.0,
        0.0, -18.55, 240.5,
        1.00, 1.05,
        2.10, 1.70,
    )
    # Crisp slanted wedge underside cut
    nose_under = np.float32(239.6) + np.float32(0.35) * (-np.float32(18.6) - y)
    d_nose = smax(d_nose, nose_under - z, k=0.55)
    d_head = smin(d_head, d_nose, k=1.30)

    # --- Sculpted ears proportional to larger head (Z = 240..253, |x| = 19.5..22.0) ---
    d_helix = sd_rotated_ellipsoid(ax, y, z, 19.5, 2.2, 247.3, 2.75, 3.3, 6.4, rot=(-10.0, 8.0, -16.0))
    d_lobe = sd_ellipsoid(ax, y, z, 19.0, 1.7, 241.8, 2.0, 2.1, 1.8)
    d_ear = smin(d_helix, d_lobe, k=1.2)
    d_concha = sd_rotated_ellipsoid(ax, y, z, 20.3, 0.9, 247.0, 1.45, 2.0, 3.8, rot=(-8.0, 6.0, -16.0))
    d_ear = smax(d_ear, -d_concha, k=0.65)
    d_head = smin(d_head, d_ear, k=1.15)

    # Hard lower clamp strictly >= k = 226 (z = 226.5) so zero stray voxels dip below Z = 226.0
    m_head = (d_head <= np.float32(0.0)) & (z >= np.float32(226.4))
    canvas.fill_mask(sl, m_head, color=SKIN_BASE, mat=MAT_SKIN, part=PART_HEAD, overwrite=True)

    # -------------------------------------------------------------------------
    # Local Facial Shading & Clean Painted Features on Front Surface
    # -------------------------------------------------------------------------
    _, by, _ = m_head.shape
    rgb_sl = canvas.rgb[sl]

    # Frontmost occupied Y index per (ix, iz) column for crisp surface painting
    has_any = m_head.any(axis=1)
    j_front = np.argmax(m_head, axis=1)  # smallest Y index = frontmost (-Y) voxel
    jj = np.arange(by, dtype=np.int32)[None, :, None]
    front_shell = m_head & has_any[:, None, :] & (jj >= j_front[:, None, :]) & (jj <= j_front[:, None, :] + 1)
    front_deep = m_head & has_any[:, None, :] & (jj >= j_front[:, None, :]) & (jj <= j_front[:, None, :] + 2)

    # Subtle warm shadow inside ear concha hollow
    m_ear_shade = m_head & (ax > np.float32(18.0)) & (d_concha < np.float32(0.85)) & (y < np.float32(4.2))
    if np.any(m_ear_shade):
        rgb_sl[m_ear_shade] = (
            rgb_sl[m_ear_shade] * np.float32(0.55) + SKIN_SHADOW_SOFT * np.float32(0.45)
        )

    # Subtle underside shadow (#B4704E) directly beneath wedge nose tip
    m_nose_under = (
        front_shell
        & (ax <= np.float32(2.15))
        & (z >= np.float32(238.9))
        & (z <= np.float32(240.3))
        & (y < np.float32(-15.5))
    )
    if np.any(m_nose_under):
        w_n = np.clip((np.float32(2.35) - ax) * np.float32(0.85), np.float32(0.45), np.float32(0.85))
        wn = np.broadcast_to(w_n, m_head.shape)[m_nose_under]
        rgb_sl[m_nose_under] = (
            rgb_sl[m_nose_under] * (np.float32(1.0) - wn[:, None])
            + SKIN_NOSE_SHADOW[None, :] * wn[:, None]
        )

    # Subtle sunlit highlight along wedge nose bridge
    m_nose_hi = (
        front_shell
        & (ax <= np.float32(1.05))
        & (z >= np.float32(241.0))
        & (z <= np.float32(246.2))
        & (y < np.float32(-17.4))
    )
    if np.any(m_nose_hi):
        rgb_sl[m_nose_hi] = (
            rgb_sl[m_nose_hi] * np.float32(0.55) + SKIN_HIGHLIGHT * np.float32(0.45)
        )

    # Clean, confident, subtle 1-voxel-tall horizontal warm-umber mouth crease at Z = 234.0
    # (|x| <= 4.6, 60% blend into skin; ZERO pale lower-lip "buck tooth" stripe!)
    m_mouth = (
        front_shell
        & (ax <= np.float32(4.65))
        & (z >= np.float32(233.9))
        & (z <= np.float32(234.9))
        & (y < np.float32(-14.0))
    )
    if np.any(m_mouth):
        # Clean 60% blend across main mouth line, tapering softly at outermost corners
        w_mouth = np.clip((np.float32(4.95) - ax) * np.float32(0.60), np.float32(0.32), np.float32(0.60))
        w_m = np.broadcast_to(w_mouth, m_head.shape)[m_mouth]
        rgb_sl[m_mouth] = (
            rgb_sl[m_mouth] * (np.float32(1.0) - w_m[:, None])
            + SKIN_MOUTH_CREASE[None, :] * w_m[:, None]
        )

    # Subtle clean chin contour shadow below mouth (Z = 231.0..232.0)
    m_chin_contour = (
        front_shell
        & (ax <= np.float32(2.65))
        & (z >= np.float32(230.9))
        & (z <= np.float32(232.1))
        & (y < np.float32(-14.2))
    )
    if np.any(m_chin_contour):
        rgb_sl[m_chin_contour] = (
            rgb_sl[m_chin_contour] * np.float32(0.72) + SKIN_SHADOW_SOFT * np.float32(0.28)
        )

    # Subtle warm cheek tone (#E89267) beneath outer eyes
    blush_r2 = ((ax - np.float32(12.2)) * np.float32(1.0 / 3.8)) ** 2 + (
        (z - np.float32(241.8)) * np.float32(1.0 / 2.4)
    ) ** 2
    blush_w = np.clip(np.float32(1.0) - blush_r2, np.float32(0.0), np.float32(1.0)) * np.float32(0.38)
    m_blush = front_shell & (blush_w > np.float32(0.02)) & (y < np.float32(-11.0))
    if np.any(m_blush):
        wb = np.broadcast_to(blush_w, m_head.shape)[m_blush]
        rgb_sl[m_blush] = (
            rgb_sl[m_blush] * (np.float32(1.0) - wb[:, None])
            + SKIN_CHEEK_BLUSH[None, :] * wb[:, None]
        )

    # -------------------------------------------------------------------------
    # 2. Confident Horizontal Anime Blue Eyes (~9v wide x 6v tall, Z = 244.5..250.5)
    # -------------------------------------------------------------------------
    _paint_anime_eyes(canvas, sl, x, y, z, front_deep, front_shell)

    # -------------------------------------------------------------------------
    # 3. Bold 3D Determined Eyebrows (Z = 252.0..254.5, |x| = 3.8..13.8)
    # -------------------------------------------------------------------------
    _sculpt_eyebrows(canvas)


def _paint_anime_eyes(
    canvas: VoxelCanvas,
    sl,
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    front_deep: np.ndarray,
    front_shell: np.ndarray,
) -> None:
    """Paint confident horizontal JRPG blue eyes (~9v wide x 6v tall, centered |x|=9.0)."""
    rgb_sl = canvas.rgb[sl]
    mat_sl = canvas.mat[sl]
    part_sl = canvas.part[sl]
    shape = front_deep.shape

    for side in (-1.0, 1.0):
        # Eye spans |x| = 4.6..13.6 (9 exact voxel columns 5.5..13.5, iris centered at |x| = 9.0)
        xc = np.float32(side * 9.0)
        ax_s = x * np.float32(side)
        u_sym = ax_s - np.float32(9.0)    # -4.5 (inner) .. +4.5 (outer)
        x_view = x - xc                   # viewer horizontal: < 0 is viewer's LEFT on BOTH eyes!

        # Confident, flatter horizontal upper eyelash arch (1.5-2v thick, Z = 249.0..250.5)
        z_lash_top = (
            np.float32(250.75)
            - np.float32(0.028) * (u_sym - np.float32(0.5)) ** 2
        )
        outer_wing = np.clip((u_sym - np.float32(2.2)) * np.float32(1.0 / 2.2), np.float32(0.0), np.float32(1.0))
        inner_dip = np.clip((-u_sym - np.float32(2.8)) * np.float32(1.0 / 1.8), np.float32(0.0), np.float32(1.0))
        z_lash_bot = (
            np.float32(249.15)
            - np.float32(0.018) * (u_sym * u_sym)
            - np.float32(0.65) * outer_wing
            - np.float32(0.35) * inner_dip
        )
        # Clean slightly curved lower eyelid boundary sitting crisply on k = 245 (6v tall: k=245..250)
        z_eye_bot = np.float32(244.95) + np.float32(0.032) * (u_sym * u_sym)

        in_x = (ax_s >= np.float32(4.6)) & (ax_s <= np.float32(13.6))
        inner_corner_cut = (ax_s < np.float32(5.8)) & (z < np.float32(245.6))
        outer_corner_cut = (ax_s > np.float32(12.8)) & (z < np.float32(245.6))
        in_eye_2d = in_x & (z >= z_eye_bot) & (z <= z_lash_top) & (~inner_corner_cut) & (~outer_corner_cut)
        in_eye = front_deep & in_eye_2d & (y < np.float32(-11.0))
        if not np.any(in_eye):
            continue

        # Subtle lower-lid shadow on skin just beneath eye
        m_lower_lid = (
            front_shell
            & in_x
            & (z >= z_eye_bot - np.float32(1.0))
            & (z < z_eye_bot)
            & (y < np.float32(-11.0))
        )
        if np.any(m_lower_lid):
            rgb_sl[m_lower_lid] = (
                rgb_sl[m_lower_lid] * np.float32(0.76) + SKIN_SHADOW_SOFT * np.float32(0.24)
            )

        # Mark all eye voxels with MAT_EYE so bake_stylized_shading keeps them vivid & crisp
        mat_sl[in_eye] = np.uint8(MAT_EYE)
        part_sl[in_eye] = np.uint8(PART_EYE)

        # 1. Clear warm-white sclera (#E4D8CE) on inner & outer corners with gentle lash shadow
        under_lash = (z >= z_lash_bot - np.float32(0.75)) & (z < z_lash_bot)
        m_sclera = in_eye & (z < z_lash_bot)
        if np.any(m_sclera):
            rgb_sl[m_sclera] = EYE_SCLERA
        m_sclera_sh = m_sclera & under_lash
        if np.any(m_sclera_sh):
            rgb_sl[m_sclera_sh] = EYE_SCLERA_SHADE

        # 2. Rich tall-oval iris (~5.2v wide x 5.0v tall, centered at |x| = 9.0, z = 247.3)
        r_iris = np.sqrt(
            (u_sym * np.float32(1.0 / 2.60)) ** 2
            + ((z - np.float32(247.30)) * np.float32(1.0 / 2.50)) ** 2
        )
        m_iris = m_sclera & (r_iris <= np.float32(1.0))
        if np.any(m_iris):
            v_iris = np.clip((z - np.float32(245.0)) * np.float32(1.0 / 4.4), np.float32(0.0), np.float32(1.0))
            v_b = np.broadcast_to(v_iris, shape)[m_iris]
            r_b = np.broadcast_to(r_iris, shape)[m_iris]

            # Vivid sky-cyan lower crescent (v < 0.45): #5FB9FA -> #3A95E2
            w_low = np.clip((v_b - np.float32(0.08)) * np.float32(1.0 / 0.37), np.float32(0.0), np.float32(1.0))
            col_low = _lerp_color(EYE_IRIS_LOWER_B, EYE_IRIS_LOWER_A, w_low)

            # Mid-to-upper deep royal cobalt: #3A95E2 -> #2663B6 -> #163468
            w_mid = np.clip((v_b - np.float32(0.43)) * np.float32(1.0 / 0.25), np.float32(0.0), np.float32(1.0))
            col_mid = _lerp_color(EYE_IRIS_LOWER_A, EYE_IRIS_MID, w_mid)
            w_hi = np.clip((v_b - np.float32(0.64)) * np.float32(1.0 / 0.28), np.float32(0.0), np.float32(1.0))
            col_hi = _lerp_color(EYE_IRIS_MID, EYE_IRIS_UPPER, w_hi)

            iris_col = np.where((v_b < np.float32(0.43))[:, None], col_low, col_mid)
            iris_col = np.where((v_b >= np.float32(0.64))[:, None], col_hi, iris_col)

            # Crisp dark navy outer iris rim
            rim_w = np.clip((r_b - np.float32(0.80)) * np.float32(5.0), np.float32(0.0), np.float32(1.0))
            rim_w = rim_w * (np.float32(0.35) + np.float32(0.65) * v_b)
            iris_col = _lerp_color(iris_col, EYE_IRIS_RIM, rim_w)
            rgb_sl[m_iris] = iris_col

        # 3. Dark central pupil (#101824 — compact 2x2 so vivid sky-cyan crescent glows beneath!)
        r_pupil = np.sqrt(
            (u_sym * np.float32(1.0 / 1.15)) ** 2
            + ((z - np.float32(247.70)) * np.float32(1.0 / 0.95)) ** 2
        )
        m_pupil = m_iris & (r_pupil <= np.float32(1.0))
        if np.any(m_pupil):
            rgb_sl[m_pupil] = EYE_PUPIL

        # 4. Crisp 1.5x1.5 pure white upper-left catchlight (#FFFFFF, viewer's left on BOTH eyes!)
        m_catch = (
            m_sclera
            & (x_view >= np.float32(-2.25))
            & (x_view <= np.float32(-0.65))
            & (z >= np.float32(247.70))
            & (z <= np.float32(249.25))
            & (r_iris <= np.float32(1.08))
        )
        if np.any(m_catch):
            rgb_sl[m_catch] = EYE_CATCHLIGHT

        # 5. Bold confident dark upper eyelash arch (#141B26, 1.5-2v thick)
        m_lash = in_eye & (z >= z_lash_bot)
        if np.any(m_lash):
            rgb_sl[m_lash] = EYE_LASH


def _sculpt_eyebrows(canvas: VoxelCanvas) -> None:
    """Sculpt bold 3D determined eyebrows (Z = 252.0..254.5, |x| = 3.8..13.8) angled down toward nose."""
    for side in (-1.0, 1.0):
        # Sits cleanly 1.2-1.5v above upper lash (Z=250.5), firmly angled down at nose bridge
        p0 = (side * 3.9, -17.6, 252.4)   # determined inner head angled firmly down
        p1 = (side * 8.9, -17.7, 253.9)   # bold heroic mid-brow bar
        p2 = (side * 13.7, -15.6, 253.5)  # strong outer temple taper

        bbox = tuft_bbox(p0, p1, p2, max_r=1.8, pad=1.5)
        sl, x, y, z = canvas.bbox_slice(*bbox)
        if sl is None:
            continue

        d = sd_curved_tuft(
            x, y, z,
            p0, p1, p2,
            rx0=1.25, ry0=1.15,
            rx1=1.45, ry1=1.25,
            rx2=0.75, ry2=0.80,
            tip_sharp=0.95,
            segments=8,
            up_hint=(0.0, -1.0, 0.0),
            bbox_pad=1.0,
        )
        # Keep strictly above eye lash band (z >= 251.9) and never overwrite eyes
        m = (
            (d <= np.float32(0.0))
            & (z >= np.float32(251.9))
            & (canvas.mat[sl] != np.uint8(MAT_EYE))
        )
        if not np.any(m):
            continue

        hi = np.clip((z - np.float32(253.2)) * np.float32(0.55), np.float32(0.0), np.float32(1.0))
        col = _lerp_color(BROW_BASE, BROW_HIGHLIGHT, hi)
        col = np.broadcast_to(col, m.shape + (3,))
        canvas.fill_mask(sl, m, color=col, mat=MAT_HAIR, part=PART_BROW, overwrite=True)


# -----------------------------------------------------------------------------
# 4. Inner Cranium Hair Cap (Zero Bald Patches, Deep Crevice Shadow Base)
# -----------------------------------------------------------------------------

def _sculpt_inner_hair_cap(canvas: VoxelCanvas) -> None:
    """Build a snug inner cranium hair cap so skin never pokes through between chunky locks."""
    sl, x, y, z = canvas.bbox_slice(-24.0, 24.0, -19.0, 26.0, 231.0, 285.0)
    if sl is None:
        return

    ax = np.abs(x)

    # Full volumetric scalp cap wrapping snugly over enlarged crown, temples & occiput
    d_crown = sd_ellipsoid(x, y, z, 0.0, 2.2, 260.0, 20.6, 21.8, 20.4)
    # Rear occiput & nape extension down to Z = 233 at Y > 5
    d_nape = sd_ellipsoid(x, y, z, 0.0, 9.5, 247.5, 18.0, 14.5, 15.0)
    d_cap = smin(d_crown, d_nape, k=3.0)

    # Clean forehead hairline opening so brows (Z=252..254.5) & eyes remain 100% open
    temple_drop = np.clip((ax - np.float32(12.2)) * np.float32(0.70), np.float32(0.0), np.float32(7.0))
    widow_dip = np.float32(1.4) * np.exp(-((x + np.float32(3.5)) * np.float32(0.24)) ** 2)
    z_hairline = np.float32(260.8) - widow_dip - temple_drop
    face_open = np.minimum(z_hairline - z, np.float32(-6.8) - y)
    d_cap = smax(d_cap, face_open, k=1.4)

    # Carve clean ear pocket so sculpted ears (Z=240..253, |x|=19.5..22.0) peek naturally out
    ear_clear = sd_ellipsoid(ax, y, z, 20.2, 2.0, 246.8, 3.8, 4.6, 6.8)
    d_cap = smax(d_cap, -ear_clear, k=1.0)

    # Clean nape bottom edge around Z = 233.5..235.5
    nape_bot = np.float32(233.5) + np.float32(0.22) * np.clip(np.float32(12.0) - y, np.float32(0.0), np.float32(12.0))
    d_cap = smax(d_cap, nape_bot - z, k=0.9)

    m_cap = (
        (d_cap <= np.float32(0.0))
        & (canvas.mat[sl] != np.uint8(MAT_EYE))
        & (canvas.part[sl] != np.uint8(PART_BROW))
    )
    # Never overwrite front face skin below hairline
    m_front_skin = (canvas.mat[sl] == np.uint8(MAT_SKIN)) & (y < np.float32(-10.5)) & (z < np.float32(258.5))
    m_cap = m_cap & (~m_front_skin)
    if not np.any(m_cap):
        return

    # Deep shadow roots inside cap (#2A160D) so overlapping ruffled locks pop with crisp crevices
    h_t = np.clip((z - np.float32(236.0)) * np.float32(1.0 / 48.0), np.float32(0.0), np.float32(1.0))
    tone = np.float32(0.00) + np.float32(0.12) * h_t
    col = _hair_ramp(np.broadcast_to(tone, m_cap.shape))
    canvas.fill_mask(sl, m_cap, color=col, mat=MAT_HAIR, part=PART_HAIR, overwrite=True)


# -----------------------------------------------------------------------------
# 5. Wide, Lush, Ruffled Tousled Chestnut Mop (44 Medium-Chunky Tapered Locks)
# -----------------------------------------------------------------------------

def _stamp_hair_tuft(
    canvas: VoxelCanvas,
    p0, p1, p2,
    rx0: float, ry0: float,
    rx1: float, ry1: float,
    rx2: float, ry2: float,
    tip_sharp: float = 1.12,
    roll: float = 0.0,
    up_hint=None,
    layer_light: float = 0.0,
    segments: int = 10,
) -> None:
    """Evaluate and stamp a medium-chunky tapered ruffled hair lock with rich chestnut shading."""
    max_r = max(rx0, ry0, rx1, ry1, rx2, ry2)
    bbox = tuft_bbox(p0, p1, p2, max_r=max_r, pad=1.5)
    xmin, xmax, ymin, ymax, zmin, zmax = bbox
    zmax = min(zmax, 299.95)
    if zmin > zmax:
        return

    sl, x, y, z = canvas.bbox_slice(xmin, xmax, ymin, ymax, zmin, zmax)
    if sl is None:
        return

    d = sd_curved_tuft(
        x, y, z,
        p0, p1, p2,
        rx0, ry0, rx1, ry1, rx2, ry2,
        tip_sharp=tip_sharp,
        segments=segments,
        roll=roll,
        up_hint=up_hint,
        bbox_pad=1.0,
    )

    # Strict k <= 299 clamp (z voxel center <= 299.5), never overwrite eyes or eyebrows
    m = (
        (d <= np.float32(0.0))
        & (z <= np.float32(299.6))
        & (canvas.mat[sl] != np.uint8(MAT_EYE))
        & (canvas.part[sl] != np.uint8(PART_BROW))
    )
    if not np.any(m):
        return

    # Rich deep chestnut shading matching male_a_underwear.png:
    # Deep shadow roots/undersides (#2A160D), dark-mid chestnut body (#52311E),
    # warm chestnut lit midtone (#74472E), and sunlit highlight (#925E3F)
    # strictly reserved for upper-most outer ridges & tips!
    p0x, p0y, p0z = np.float32(p0[0]), np.float32(p0[1]), np.float32(p0[2])
    p1z = np.float32(p1[2])
    p2x, p2y, p2z = np.float32(p2[0]), np.float32(p2[1]), np.float32(p2[2])

    cx = p2x - p0x
    cy = p2y - p0y
    cz = p2z - p0z
    inv_lsq = np.float32(1.0 / (float(cx * cx + cy * cy + cz * cz) + 1e-5))

    ii, jj, kk = np.where(m)
    vx = x[ii, 0, 0]
    vy = y[0, jj, 0]
    vz = z[0, 0, kk]

    t = np.clip(
        ((vx - p0x) * cx + (vy - p0y) * cy + (vz - p0z) * cz) * inv_lsq,
        np.float32(0.0),
        np.float32(1.0),
    )
    om = np.float32(1.0) - t
    z_spine = om * om * p0z + np.float32(2.0) * om * t * p1z + t * t * p2z

    # Vertical ridge position across each lock: underside = deep #2A160D crevice, top = sunlit ridge
    inv_r = np.float32(1.0 / max(float(max_r) * 0.56, 1.6))
    dz_ridge = np.clip((vz - z_spine) * inv_r, np.float32(-1.0), np.float32(1.0))

    r_dist = np.sqrt(vx * vx + (vy - np.float32(1.5)) ** 2 + (vz - np.float32(257.0)) ** 2)
    outer_exp = np.clip((r_dist - np.float32(20.0)) * np.float32(1.0 / 15.0), np.float32(0.0), np.float32(1.0))
    h_exp = np.clip((vz - np.float32(250.0)) * np.float32(1.0 / 50.0), np.float32(0.0), np.float32(1.0))

    ridge_lift = np.float32(0.5) * dz_ridge + np.float32(0.5)  # 0 = dark underside -> 1 = top ridge
    ridge_hi = ridge_lift * ridge_lift * ridge_lift  # concentrate brightest highlight strictly on top crest
    tone = np.clip(
        np.float32(0.04)
        + np.float32(0.22) * t
        + np.float32(0.38) * (ridge_lift * ridge_lift)
        + np.float32(0.18) * outer_exp * (np.float32(0.35) + np.float32(0.65) * ridge_hi)
        + np.float32(0.22) * h_exp
        + np.float32(layer_light),
        np.float32(0.0),
        np.float32(1.0),
    )

    cols = _hair_ramp(tone)

    occ_sl = canvas.occ[sl]
    rgb_sl = canvas.rgb[sl]
    mat_sl = canvas.mat[sl]
    part_sl = canvas.part[sl]

    occ_sl[ii, jj, kk] = True
    rgb_sl[ii, jj, kk] = cols
    mat_sl[ii, jj, kk] = np.uint8(MAT_HAIR)
    part_sl[ii, jj, kk] = np.uint8(PART_HAIR)


def _build_male_hair_tufts() -> list[dict]:
    """Return 44 medium-chunky, crisply tapered tousled chestnut locks across 4 lush tiers.

    Matches male_a_underwear.png:
      - Wide, full, lower-domed ruffled fantasy cloud (X = -26..+26 on crown, flaring
        outward-and-back to |x| = 24..30 across Z = 256..288)
      - Medium-chunky, crisply tapered locks (rx0=4.2..5.4, rx1=3.4..4.4, rx2=0.85..1.35,
        tip_sharp=1.05..1.20) — zero fat rounded hotdog/sausage tubes!
      - Clean asymmetrically parted forehead bangs with crisp tapered tips keeping BOTH
        bold 3D eyebrows and blue anime eyes 100% unobstructed
      - Natural cohesive ruffled crown skyline (surrounding tufts at Z=291..297) with a
        central ruffled crown cluster peaking cleanly at exact k = 299 (Z_top = 300.0)!
    """
    tufts: list[dict] = []

    def add(p0, p1, p2, rx0, ry0, rx1, ry1, rx2, ry2, tip_sharp=1.12, roll=0.0, up_hint=None, layer_light=0.0):
        tufts.append({
            "p0": p0, "p1": p1, "p2": p2,
            "rx0": rx0, "ry0": ry0,
            "rx1": rx1, "ry1": ry1,
            "rx2": rx2, "ry2": ry2,
            "tip_sharp": tip_sharp,
            "roll": roll,
            "up_hint": up_hint,
            "layer_light": layer_light,
        })

    # =========================================================================
    # TIER 1: Nape & Lower-Back Shaggy Feathered Cascade (10 locks)
    # Lush tousled rear wrap down to Z = 233..236 and outward-back to Y = +24..+29
    # =========================================================================
    # Lower nape fringe (4 crisp tapered downward-flaring locks)
    add((-12.0, 11.8, 250.0), (-15.8, 19.5, 241.5), (-15.2, 22.0, 234.0), 4.4, 3.0, 3.6, 2.5, 0.95, 0.78, 1.15,  12.0, (0, 1, 0), -0.22)
    add(( -4.2, 13.8, 251.0), ( -5.4, 22.2, 241.5), ( -4.6, 23.0, 233.2), 4.6, 3.2, 3.8, 2.6, 1.00, 0.80, 1.14,   4.0, (0, 1, 0), -0.22)
    add((  4.5, 13.8, 251.0), (  5.6, 22.0, 241.5), (  4.8, 22.8, 233.5), 4.6, 3.2, 3.8, 2.6, 1.00, 0.80, 1.14,  -4.0, (0, 1, 0), -0.22)
    add(( 12.2, 11.8, 250.0), ( 16.0, 19.2, 241.8), ( 15.4, 21.8, 234.2), 4.4, 3.0, 3.6, 2.5, 0.95, 0.78, 1.15, -12.0, (0, 1, 0), -0.22)

    # Mid-occiput feathered back flares (6 staggered overlapping tousled peaks)
    add((-14.2,  9.5, 263.0), (-21.2, 18.8, 256.8), (-24.6, 23.6, 246.5), 4.8, 3.2, 3.9, 2.6, 1.05, 0.82, 1.14,  16.0, (0, 0, 1), -0.10)
    add(( -8.6, 12.2, 265.5), (-12.5, 22.8, 258.5), (-14.2, 27.2, 247.8), 5.0, 3.4, 4.1, 2.7, 1.10, 0.85, 1.12,   8.0, (0, 0, 1), -0.09)
    add(( -2.6, 13.5, 267.0), ( -3.4, 24.8, 260.0), ( -3.8, 28.5, 249.0), 5.1, 3.5, 4.2, 2.8, 1.15, 0.88, 1.10,   2.0, (0, 0, 1), -0.08)
    add((  3.4, 13.5, 266.8), (  4.2, 24.6, 259.6), (  4.8, 28.2, 248.6), 5.1, 3.5, 4.2, 2.8, 1.15, 0.88, 1.10,  -3.0, (0, 0, 1), -0.08)
    add((  9.0, 12.0, 265.2), ( 13.0, 22.5, 258.2), ( 14.8, 26.8, 247.5), 5.0, 3.4, 4.1, 2.7, 1.10, 0.85, 1.12,  -8.0, (0, 0, 1), -0.09)
    add(( 14.4,  9.5, 262.8), ( 21.4, 18.6, 256.4), ( 24.8, 23.4, 246.2), 4.8, 3.2, 3.9, 2.6, 1.05, 0.82, 1.14, -16.0, (0, 0, 1), -0.10)

    # =========================================================================
    # TIER 2: Wide Side, Temple & Upper-Side Feathered Flaring Cloud (12 locks)
    # Natural ruffled outward-and-back feathered peaks across |x| = 24..30,
    # Z = 256..288, giving the wide fluffy tousled silhouette of male_a_underwear!
    # =========================================================================
    # Viewer's left (-X) — 6 staggered outward-and-back ruffled locks
    add((-15.8,  5.5, 252.0), (-21.8,  9.8, 246.5), (-24.4, 13.8, 239.2), 4.4, 3.0, 3.6, 2.5, 0.95, 0.78, 1.16,  14.0, (0, 0, 1), -0.12)
    add((-16.0,  2.4, 260.5), (-23.8,  6.2, 259.4), (-28.6, 11.4, 253.8), 4.8, 3.2, 3.9, 2.6, 1.05, 0.82, 1.14,  10.0, (0, 0, 1), -0.04)
    add((-15.2, -4.6, 265.0), (-22.6, -1.6, 264.6), (-27.0,  4.4, 259.2), 4.6, 3.1, 3.7, 2.5, 1.00, 0.80, 1.15,  -8.0, (0, 0, 1), -0.02)
    add((-14.2, -2.0, 272.4), (-22.6,  2.8, 276.2), (-29.0, 10.4, 272.2), 5.0, 3.4, 4.1, 2.7, 1.15, 0.88, 1.10,   8.0, (0, 0, 1),  0.04)
    add((-13.4,  6.4, 273.5), (-22.0, 14.6, 277.6), (-28.0, 23.0, 271.5), 5.0, 3.4, 4.1, 2.7, 1.15, 0.88, 1.10,  14.0, (0, 0, 1),  0.04)
    add((-12.0, -5.6, 276.0), (-19.8, -1.4, 284.4), (-26.2,  6.8, 283.2), 5.0, 3.4, 4.1, 2.7, 1.15, 0.88, 1.10,  12.0, (0, 0, 1),  0.08)

    # Viewer's right (+X) — 6 staggered outward-and-back ruffled locks (organic asymmetry)
    add(( 15.8,  5.2, 252.4), ( 22.0,  9.5, 246.8), ( 24.6, 13.4, 239.6), 4.4, 3.0, 3.6, 2.5, 0.95, 0.78, 1.16, -14.0, (0, 0, 1), -0.12)
    add(( 16.0,  2.8, 261.0), ( 23.6,  6.6, 260.0), ( 28.4, 11.8, 254.5), 4.8, 3.2, 3.9, 2.6, 1.05, 0.82, 1.14, -10.0, (0, 0, 1), -0.04)
    add(( 15.2, -4.4, 265.4), ( 22.8, -1.2, 265.0), ( 27.2,  4.8, 259.8), 4.6, 3.1, 3.7, 2.5, 1.00, 0.80, 1.15,   8.0, (0, 0, 1), -0.02)
    add(( 14.2, -1.6, 272.8), ( 22.8,  3.2, 276.6), ( 29.2, 10.8, 272.8), 5.0, 3.4, 4.1, 2.7, 1.15, 0.88, 1.10,  -8.0, (0, 0, 1),  0.04)
    add(( 13.6,  6.2, 273.2), ( 22.2, 14.2, 277.2), ( 28.2, 22.6, 271.2), 5.0, 3.4, 4.1, 2.7, 1.15, 0.88, 1.10, -14.0, (0, 0, 1),  0.04)
    add(( 12.2, -5.2, 276.2), ( 20.0, -1.0, 284.8), ( 26.4,  7.2, 283.6), 5.0, 3.4, 4.1, 2.7, 1.15, 0.88, 1.10, -12.0, (0, 0, 1),  0.08)

    # =========================================================================
    # TIER 3: Asymmetrically Parted Tapered Forehead Bangs (7 locks)
    # Clean crisp tapered tips (rx2 = 0.88..1.05, tip_sharp = 1.12..1.18);
    # leaves BOTH bold 3D eyebrows & blue anime eyes 100% unobstructed!
    # =========================================================================
    # 1. Hero central diagonal strand dipping cleanly BETWEEN the inner brows (x ~ 0, z = 254.8)
    add(( -3.8, -11.5, 277.0), ( -2.2, -19.8, 266.8), (  0.2, -19.6, 254.8), 4.4, 3.0, 3.6, 2.4, 0.90, 0.74, 1.16,   8.0, (0, -1, 0),  0.05)
    # 2. Secondary staggered central-right layered bang tuck (stops well above right brow)
    add((  1.2, -12.0, 278.5), (  4.8, -20.5, 270.0), (  7.4, -20.0, 259.4), 4.5, 3.0, 3.6, 2.4, 0.95, 0.76, 1.14, -10.0, (0, -1, 0),  0.06)
    # 3. Mid-right diagonal sweeping bang kissing cleanly above outer right brow
    add((  5.2, -11.6, 277.2), ( 11.2, -19.8, 268.2), ( 15.8, -17.6, 258.5), 4.6, 3.1, 3.7, 2.5, 1.00, 0.80, 1.13, -15.0, (0, -1, 0),  0.05)
    # 4. Outer-right temple & cheek framing lock (sweeps cleanly outside right eye)
    add(( 11.8,  -9.8, 274.2), ( 17.8, -14.2, 263.8), ( 20.2,  -9.5, 250.2), 4.4, 3.0, 3.5, 2.4, 0.95, 0.76, 1.15, -20.0, (0, -1, 0), -0.02)
    # 5. Mid-left diagonal sweeping bang from part kissing cleanly above left brow
    add(( -5.8, -11.5, 277.0), (-10.8, -20.0, 267.8), (-15.5, -17.8, 258.2), 4.6, 3.1, 3.7, 2.5, 1.00, 0.80, 1.13,  15.0, (0, -1, 0),  0.04)
    # 6. Upper-left staggered tousled forehead fluff adding layered browline depth
    add(( -8.2, -10.8, 278.5), (-14.6, -18.2, 271.5), (-19.4, -13.8, 262.8), 4.4, 3.0, 3.5, 2.4, 0.95, 0.76, 1.14,  18.0, (0, -1, 0),  0.04)
    # 7. Outer-left temple & cheek framing lock (sweeps cleanly outside left eye)
    add((-12.2,  -9.5, 273.8), (-18.0, -13.8, 263.4), (-20.4,  -9.2, 249.8), 4.4, 3.0, 3.5, 2.4, 0.95, 0.76, 1.15,  20.0, (0, -1, 0), -0.02)

    # =========================================================================
    # TIER 4: Wide, Full, Lower-Domed Ruffled Crown Cloud (15 locks)
    # Broad tousled canopy across X = -26..+26, Z = 282..299 with natural
    # staggered feathered peaks (surrounding skyline Z = 291..297) and a cohesive
    # central ruffled cluster peaking cleanly at exact k = 299 (Z_top = 300.0)!
    # =========================================================================
    # Front-upper ruffled fringe wave (3 locks arching across upper browline, peaks ~289..293)
    add(( -4.8, -11.5, 277.5), (-11.2, -14.8, 288.6), (-18.2, -10.8, 284.8), 4.8, 3.2, 3.9, 2.6, 1.05, 0.82, 1.12,  10.0, (0, 0, 1),  0.07)
    add(( -2.0, -10.8, 278.5), (  1.8, -15.6, 291.2), (  7.2, -14.8, 285.0), 4.9, 3.3, 4.0, 2.6, 1.05, 0.82, 1.12,  -8.0, (0, 0, 1),  0.08)
    add((  5.2, -11.2, 277.8), ( 12.2, -14.2, 289.0), ( 18.8,  -9.6, 284.6), 4.8, 3.2, 3.9, 2.6, 1.05, 0.82, 1.12, -10.0, (0, 0, 1),  0.07)

    # Wide lateral upper-crown ruffled dome (4 locks spanning X = ±16..±26, peaks ~291..294)
    add(( -8.5,  -6.5, 279.0), (-17.2,  -3.5, 292.6), (-24.6,   3.4, 288.8), 5.2, 3.5, 4.2, 2.8, 1.20, 0.92, 1.08,  14.0, (0, 0, 1),  0.09)
    add((  8.8,  -6.2, 279.2), ( 17.5,  -3.0, 293.0), ( 24.8,   4.0, 289.2), 5.2, 3.5, 4.2, 2.8, 1.20, 0.92, 1.08, -14.0, (0, 0, 1),  0.09)
    add(( -9.5,   2.0, 279.5), (-18.2,   8.4, 293.8), (-25.2,  16.8, 287.5), 5.2, 3.5, 4.2, 2.8, 1.20, 0.92, 1.08,  16.0, (0, 0, 1),  0.09)
    add((  9.8,   2.2, 279.5), ( 18.6,   8.8, 294.2), ( 25.4,  17.0, 288.0), 5.2, 3.5, 4.2, 2.8, 1.20, 0.92, 1.08, -16.0, (0, 0, 1),  0.09)

    # Mid-crown ruffled canopy (4 locks framing apex cohesively at Z = 294..297)
    add(( -4.5,  -5.2, 280.8), (-10.4,   0.8, 297.6), (-17.2,   9.4, 293.4), 5.3, 3.6, 4.3, 2.9, 1.25, 0.95, 1.07,  12.0, (0, 0, 1),  0.11)
    add((  4.8,  -4.8, 281.0), ( 10.8,   1.4, 298.0), ( 17.5,  10.0, 293.8), 5.3, 3.6, 4.3, 2.9, 1.25, 0.95, 1.07, -12.0, (0, 0, 1),  0.11)
    add(( -5.2,   3.8, 280.8), (-11.0,  12.4, 297.6), (-16.6,  22.0, 289.2), 5.3, 3.6, 4.3, 2.9, 1.25, 0.95, 1.07,  14.0, (0, 0, 1),  0.11)
    add((  5.5,   4.0, 280.8), ( 11.4,  12.6, 297.8), ( 17.0,  22.2, 289.6), 5.3, 3.6, 4.3, 2.9, 1.25, 0.95, 1.07, -14.0, (0, 0, 1),  0.11)

    # Rear-crown sweeping cascade (2 locks bridging rear dome smoothly at Z = 293..295)
    add(( -2.8,   8.0, 280.2), ( -5.8,  18.2, 295.4), ( -8.8,  27.0, 283.2), 5.2, 3.5, 4.2, 2.8, 1.20, 0.92, 1.08,   8.0, (0, 0, 1),  0.10)
    add((  3.2,   8.2, 280.2), (  6.2,  18.5, 295.8), (  9.2,  27.2, 283.6), 5.2, 3.5, 4.2, 2.8, 1.20, 0.92, 1.08,  -8.0, (0, 0, 1),  0.10)

    # Cohesive central ruffled crown apex cluster (2 interlocking locks: companion at k=297..298,
    # apex lock peaking cleanly at EXACT k = 299 / Z_top = 300.0 without sticking out!)
    add((  2.0,  -4.8, 282.4), (  4.4,   2.8, 299.2), (  8.2,  13.8, 295.8), 5.0, 3.4, 4.1, 2.7, 1.15, 0.88, 1.10, -10.0, (0, 0, 1),  0.12)
    add(( -1.6,  -5.8, 283.0), ( -3.2,   1.0, 301.2), ( -6.8,  11.6, 297.6), 5.1, 3.4, 4.2, 2.7, 1.15, 0.88, 1.10,   9.0, (0, 0, 1),  0.13)

    return tufts


def _sculpt_tousled_shaggy_hair(canvas: VoxelCanvas) -> None:
    """Sculpt the snug inner hair cap and 44 medium-chunky, crisply tapered ruffled chestnut locks."""
    _sculpt_inner_hair_cap(canvas)
    for spec in _build_male_hair_tufts():
        _stamp_hair_tuft(canvas, **spec)


# -----------------------------------------------------------------------------
# Public Entry Point
# -----------------------------------------------------------------------------

def sculpt_male_head_and_hair(canvas: VoxelCanvas) -> None:
    """Sculpt IdleRealm Hero V6 (Male Figure A) ~5.8-head face, blue eyes & ruffled chestnut hair.

    Mutates `canvas` in place. Adheres strictly to the canonical 300-voxel contract:
      - Seamless neck blend onto Z = 226..230 neck at (0, 0.5), skin #E29B70
      - Larger ~5.8-head face (Z = 226..278, bare height 52v, cheek width 38-39v)
      - Strong heroic V-chin at exact min_z_index = 226 (Z = 226.0, Y ~ -16.8), zero hanging nubs
      - Confident horizontal vivid blue anime eyes (~9v wide x 6v tall, MAT_EYE) + bold 3D brows
      - Clean warm-umber mouth crease (zero pale lower-lip artifact) & soft tapered wedge nose
      - 44 medium-chunky, crisply tapered ruffled chestnut locks (MAT_HAIR, #2A160D -> #925E3F),
        wide lower-domed silhouette flaring outward-and-back around temples/sides
      - Exact highest occupied voxel at k = 299 (Z_top = 300.0)
    """
    _sculpt_head_and_face(canvas)
    _sculpt_tousled_shaggy_hair(canvas)
