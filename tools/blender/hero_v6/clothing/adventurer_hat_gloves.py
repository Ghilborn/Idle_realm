"""IdleRealm Hero V6 — Style #1 ("adventurer") Cloth Gloves & Slouch Cap (V2 Polish).

Two strictly independent, varying-color garment sculptors operating on a
300-voxel `VoxelCanvas` and the `rig` dictionary returned by
`sculpt_male_body(..., return_sdfs=True)`:

1. `equip_adventurer_gloves(canvas, rig, color="walnut", trim_color=None)`
   - Sleek articulated cloth hand & curled fist wrap (Z = 106..132, +0.95..1.10v)
     preserving crisp knuckle bevels, curled finger separation, and distinct
     front-tucked thumb with zero oven-mitt puffiness.
   - Tailored narrow 2v dark-stitched knuckle & wrist seams (`dye.deep` / `dye.cord`)
     with zero distracting back-of-hand patch.
   - Streamlined flared cloth wrist cuff (Z = 132..144.6, +2.3v -> +3.0v) wrapping
     cleanly over long linen shirt sleeves with a neat contrasting stitched cuff band
     (`dye.trim`, Z = 134..137) and subtle outer-wrist clasp dot (`dye.cord`).
   - Evaluated strictly on `rig["sl_arm_l"]`/`rig["d_arm_l"]` and
     `rig["sl_arm_r"]`/`rig["d_arm_r"]` — zero voxels touch torso, hips, or pants.

2. `equip_adventurer_hat(canvas, rig, color="bark", trim_color=None)`
   - Cleanly tucks `PART_HAIR` above the seated hairline plane and tightens lateral
     hair behind the ears (`r_xy > 20.5` above Z = 258 for y > -4 plus smooth
     lower-side tuck) so zero sideways spider-twigs or crown spikes escape while
     preserving forehead bangs, sideburns, and tidy nape hair.
   - Sculpted jaunty low-crown adventurer slouch cap (Z = 262..289, Z_top ≈ 288..289):
     broad, soft felt crown leaning ~15 deg back-left with a subtle pinched top
     crease, wider asymmetric flared adventurer brim (+5.6..6.8v, forward visor peak
     to Y ~ -26.5, swept-up sides/back), sleek 3.5v woven hatband (`dye.trim`),
     and crisp 3D angled `+X` side-feather / plume (`dye.trim`) with `dye.cord` pin.

Canonical Coordinate Contract:
    - Scale: 1.0 unit = 1 voxel (TARGET_HEIGHT = 300 voxels, k = 0..299)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera (+Y: back)
    - +Z: up (Z = 0 floor sole to Z = 300 top hair crest)
"""

from __future__ import annotations

import numpy as np

from ..head_hair import PART_BROW, PART_EYE, PART_HAIR, PART_HEAD
from ..sdf_core import (
    MAT_CLOTH,
    VoxelCanvas,
    sd_curved_tuft,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_tapered_capsule,
    smax,
    smin,
)
from .dye_system import (
    PART_GLOVES,
    PART_HAT,
    PART_SHIRT,
    make_cloth_dye,
)


# -----------------------------------------------------------------------------
# Internal Helpers
# -----------------------------------------------------------------------------

def _blend_color(base: np.ndarray, target: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Linearly blend `(N, 3)` linear RGB array `base` toward `(3,)` `target` by `w` in [0, 1]."""
    wf = np.clip(w, np.float32(0.0), np.float32(1.0))[:, None]
    return (base * (np.float32(1.0) - wf) + target[None, :] * wf).astype(np.float32)


def _trim_ramp_color(dye, shade: np.ndarray) -> np.ndarray:
    """Modulate `dye.trim` cleanly with subtle cloth shading (`shade` in [0, 1])."""
    s = np.clip(shade, np.float32(0.0), np.float32(1.0))[:, None]
    dark_trim = (dye.trim * np.float32(0.62) + dye.deep * np.float32(0.38)).astype(np.float32)
    light_trim = np.minimum(
        dye.trim * np.float32(1.16) + np.float32(0.025),
        np.float32(1.0),
    ).astype(np.float32)
    return np.where(
        s < np.float32(0.55),
        dark_trim[None, :] + (s / np.float32(0.55)) * (dye.trim - dark_trim)[None, :],
        dye.trim[None, :] + ((s - np.float32(0.55)) / np.float32(0.45)) * (light_trim - dye.trim)[None, :],
    ).astype(np.float32)


# -----------------------------------------------------------------------------
# 1. Sleek Articulated Adventurer Cloth Gloves & Tailored Wrist Cuffs (Z = 106..145)
# -----------------------------------------------------------------------------

def equip_adventurer_gloves(
    canvas: VoxelCanvas,
    rig: dict,
    color: str = "walnut",
    trim_color: str | None = None,
) -> None:
    """Equip sleek articulated adventurer cloth gloves & tailored wrist cuffs (Z = 106..144.6).

    Operates strictly on `rig["sl_arm_l"]`/`rig["d_arm_l"]` and
    `rig["sl_arm_r"]`/`rig["d_arm_r"]` — zero voxels touch torso, hips, or pants.
    """
    dye = make_cloth_dye(color, trim_color=trim_color)

    arm_entries = (
        (1.0, rig.get("sl_arm_l"), rig.get("d_arm_l")),
        (-1.0, rig.get("sl_arm_r"), rig.get("d_arm_r")),
    )

    for sx, sl_arm, d_arm in arm_entries:
        if sl_arm is None or d_arm is None:
            continue

        # Tight Z sub-slice strictly covering Z = 105.0..146.0 inside the arm SDF buffer
        zs_arm = canvas.zs[sl_arm[2]]
        iz0 = int(np.searchsorted(zs_arm, 105.0, side="left"))
        iz1 = int(np.searchsorted(zs_arm, 146.0, side="right"))
        if iz0 >= iz1:
            continue

        g_sl = (
            sl_arm[0],
            sl_arm[1],
            slice(sl_arm[2].start + iz0, sl_arm[2].start + iz1),
        )
        d_sub = d_arm[:, :, iz0:iz1]

        x = canvas.xs[g_sl[0], None, None]
        y = canvas.ys[None, g_sl[1], None]
        z = canvas.zs[None, None, g_sl[2]]

        sx_f = np.float32(sx)
        ax = x * sx_f  # positive outward along this arm

        # ------------------------------------------------------------------
        # 1a. Slim Articulated Cloth Hand & Curled Fist Wrap (Z = 106..132.8)
        # ------------------------------------------------------------------
        # Slim +1.10v across metacarpals/wrist tapering to +0.95v on distal
        # curled fingers & front-tucked thumb — crisp knuckles, ZERO oven-mitt blob!
        finger_taper = np.clip((np.float32(118.5) - z) * np.float32(1.0 / 6.0), np.float32(0.0), np.float32(1.0))
        thumb_taper = (
            np.clip((-np.float32(12.2) - y) * np.float32(1.0 / 3.5), np.float32(0.0), np.float32(1.0))
            * np.clip((np.float32(122.5) - z) * np.float32(1.0 / 4.5), np.float32(0.0), np.float32(1.0))
        )
        taper_w = np.maximum(finger_taper, thumb_taper * np.float32(0.90))
        hand_offset = np.float32(1.10) - np.float32(0.15) * taper_w

        d_hand_shell = d_sub - hand_offset
        d_hand = smax(d_hand_shell, np.maximum(np.float32(106.0) - z, z - np.float32(133.0)), k=0.30)

        # ------------------------------------------------------------------
        # 1b. Streamlined Turned-Back Cloth Wrist Cuff (Z = 132..144.6)
        # ------------------------------------------------------------------
        # Sleek flared gauntlet cuff (+2.3v at wrist Z = 132 -> +3.0v at Z = 144) so it
        # wraps cleanly over full-length shirt sleeves (+1.9..2.1v) with zero poke-through!
        t_cuff = np.clip((z - np.float32(132.0)) * np.float32(1.0 / 12.0), np.float32(0.0), np.float32(1.0))
        cuff_offset = np.float32(2.30) + np.float32(0.70) * t_cuff

        d_cuff_shell = d_sub - cuff_offset
        d_cuff_v = np.maximum(np.float32(132.0) - z, z - np.float32(144.6))
        d_cuff = smax(d_cuff_shell, d_cuff_v, k=0.32)

        # Neat contrasting stitched cuff band (Z = 134..137, subtle +0.38v proud of cuff)
        d_band_shell = d_sub - (cuff_offset + np.float32(0.38))
        d_band_v = np.maximum(np.float32(134.0) - z, z - np.float32(137.0))
        d_band = smax(d_band_shell, d_band_v, k=0.20)

        # Subtle outer-wrist clasp dot centered cleanly on the cuff band (Z = 135.5)
        band_mid_mask = (
            (d_band <= np.float32(0.0))
            & (z >= np.float32(134.5))
            & (z <= np.float32(136.5))
            & (y >= np.float32(-5.2))
            & (y <= np.float32(-2.2))
        )
        if np.any(band_mid_mask):
            bx_i = np.where(band_mid_mask)[0]
            btn_ax = float(np.max(ax[bx_i, 0, 0]))
        else:
            btn_ax = 51.4

        d_clasp = sd_ellipsoid(
            ax, y, z,
            btn_ax + 0.22, -3.7, 135.5,
            0.95, 1.30, 1.20,
        )

        # Combine all glove solids cleanly (strictly keeping |x| >= 30.0 and Z <= 144.6)
        d_glove = np.minimum(d_hand, d_cuff)
        d_glove = np.minimum(d_glove, d_band)
        d_glove = np.minimum(d_glove, d_clasp)

        glove_mask = (
            (d_glove <= np.float32(0.0))
            & (ax >= np.float32(30.0))
            & (z >= np.float32(106.0))
            & (z <= np.float32(144.6))
        )
        if not np.any(glove_mask):
            continue

        # ------------------------------------------------------------------
        # 1c. Tailored Cloth Shading, Dark Knuckle/Wrist Seams & Cuff Trim
        # ------------------------------------------------------------------
        ix, iy, iz = np.where(glove_mask)
        px = x[ix, 0, 0]
        py = y[0, iy, 0]
        pz = z[0, 0, iz]
        pax = px * sx_f
        d_arm_v = d_sub[ix, iy, iz]

        # Local forearm/hand center axis for cylindrical cloth shading
        t_arm = np.clip((np.float32(158.0) - pz) * np.float32(1.0 / 30.0), np.float32(0.0), np.float32(1.2))
        x_axis = np.float32(45.5) - np.float32(2.3) * t_arm
        y_axis = np.float32(3.2) - np.float32(9.0) * t_arm
        dx_a = pax - x_axis
        dy_a = py - y_axis
        theta = np.arctan2(dy_a, dx_a)

        # Broad organic woven cloth folds (albedo-only — crisp silhouette!)
        fold_wave = (
            np.float32(0.40) * np.sin(theta * np.float32(3.0) + pz * np.float32(0.18) + sx_f * np.float32(0.5))
            + np.float32(0.28) * np.cos(theta * np.float32(5.0) - pz * np.float32(0.14))
            + np.float32(0.16) * np.sin(pz * np.float32(0.36) + dy_a * np.float32(0.22))
        )
        outer_w = np.clip((dx_a + np.float32(4.0)) * np.float32(1.0 / 12.0), np.float32(0.0), np.float32(1.0))
        cuff_lift = np.clip((pz - np.float32(131.5)) * np.float32(1.0 / 13.0), np.float32(0.0), np.float32(1.0))

        # Subtle highlight lift along knuckle ridge (Z ~ 119.5..121.0) so fist facets read crisply
        knuckle_ridge = (
            np.exp(-((pz - np.float32(119.8)) * np.float32(1.0 / 1.35)) ** 2)
            * np.clip((pax - np.float32(43.5)) * np.float32(1.0 / 3.5), np.float32(0.0), np.float32(1.0))
            * ((py >= np.float32(-13.5)) & (py <= np.float32(-1.5))).astype(np.float32)
        )

        tone = (
            np.float32(0.46)
            + np.float32(0.22) * outer_w
            + np.float32(0.14) * cuff_lift
            + np.float32(0.13) * fold_wave
            + np.float32(0.12) * knuckle_ridge
        )

        # Darken palm hollow & finger curl creases into dye.deep for crisp articulated fist
        palm_w = (
            np.clip((np.float32(43.0) - pax) * np.float32(1.0 / 4.2), np.float32(0.0), np.float32(1.0))
            * (pz < np.float32(128.5)).astype(np.float32)
        )
        # Inter-finger separation grooves on lower curled fingers (Z < 118.2)
        f_groove = (
            np.exp(-((py + np.float32(11.4)) * np.float32(1.0 / 0.80)) ** 2)
            + np.exp(-((py + np.float32(7.8)) * np.float32(1.0 / 0.80)) ** 2)
            + np.exp(-((py + np.float32(4.3)) * np.float32(1.0 / 0.80)) ** 2)
        ) * (pz < np.float32(118.2)).astype(np.float32)
        # Thumb tuck crease on front-inner fist
        thumb_crease = (
            np.exp(-((py + np.float32(13.2)) * np.float32(1.0 / 1.05)) ** 2)
            * np.clip((np.float32(42.8) - pax) * np.float32(1.0 / 3.2), np.float32(0.0), np.float32(1.0))
            * ((pz > np.float32(110.5)) & (pz < np.float32(122.5))).astype(np.float32)
        )
        # Crisp fold-under wrist crease right below cuff (Z ~ 131.8)
        cuff_under_seam = np.exp(-((pz - np.float32(131.8)) * np.float32(1.0 / 0.82)) ** 2)

        # Hollow-cuff interior shadow right around top rim where sleeve/forearm emerges
        top_inner_rim = (
            (pz >= np.float32(143.4))
            & (d_arm_v <= np.float32(2.25))
        ).astype(np.float32)

        tone = np.clip(
            tone
            - np.float32(0.32) * palm_w
            - np.float32(0.32) * np.minimum(f_groove, np.float32(1.0))
            - np.float32(0.28) * thumb_crease
            - np.float32(0.30) * cuff_under_seam
            - np.float32(0.45) * top_inner_rim,
            np.float32(0.0),
            np.float32(1.0),
        )
        col = dye.sample_ramp(tone)

        # Sleek narrow 2v dark-stitched knuckle seam (Z = 121.0..123.0, outer back of hand)
        # Replaces V1 pale Band-Aid patch with authentic dark tailored seam in dye.deep/dye.cord!
        m_knuckle_seam = (
            (pz >= np.float32(121.0))
            & (pz <= np.float32(123.0))
            & (pax >= np.float32(43.2))
            & (py >= np.float32(-13.2))
            & (py <= np.float32(-1.6))
        )
        if np.any(m_knuckle_seam):
            seam_center = np.exp(-((pz[m_knuckle_seam] - np.float32(122.0)) * np.float32(1.0 / 0.72)) ** 2)
            # Subtle stitched dash rhythm along the 2v seam
            dash = np.float32(0.5) + np.float32(0.5) * np.sin(py[m_knuckle_seam] * np.float32(1.55))
            col[m_knuckle_seam] = _blend_color(
                col[m_knuckle_seam], dye.deep, seam_center * np.float32(0.55)
            )
            col[m_knuckle_seam] = _blend_color(
                col[m_knuckle_seam], dye.cord, seam_center * dash * np.float32(0.40)
            )

        # Sleek narrow dark-stitched wrist-flex seam right below cuff (Z = 130.6..132.2)
        m_wrist_seam = (pz >= np.float32(130.6)) & (pz <= np.float32(132.2))
        if np.any(m_wrist_seam):
            w_seam = np.exp(-((pz[m_wrist_seam] - np.float32(131.4)) * np.float32(1.0 / 0.58)) ** 2)
            col[m_wrist_seam] = _blend_color(col[m_wrist_seam], dye.cord, w_seam * np.float32(0.45))

        # Crisp top cuff rim highlight on outer rolled edge (Z = 143.6..144.6)
        m_cuff_rim = (pz >= np.float32(143.6)) & (d_arm_v > np.float32(2.35))
        if np.any(m_cuff_rim):
            col[m_cuff_rim] = _blend_color(
                col[m_cuff_rim], dye.light, np.full(int(m_cuff_rim.sum()), 0.30, dtype=np.float32)
            )

        # Neat contrasting stitched cuff band (dye.trim, Z = 134..137)
        d_band_v = d_band[ix, iy, iz]
        m_band = (d_band_v <= np.float32(0.12)) & (pz >= np.float32(134.0)) & (pz <= np.float32(137.0))
        if np.any(m_band):
            band_shade = np.clip(
                np.float32(0.44)
                + np.float32(0.30) * outer_w[m_band]
                + np.float32(0.10) * np.sin((pz[m_band] - np.float32(134.0)) * np.float32(1.047)),
                np.float32(0.0),
                np.float32(1.0),
            )
            col[m_band] = _trim_ramp_color(dye, band_shade)
            # Fine dark border stitch along top & bottom of cuff band
            m_band_edge = m_band & ((pz <= np.float32(134.5)) | (pz >= np.float32(136.5)))
            if np.any(m_band_edge):
                col[m_band_edge] = _blend_color(
                    col[m_band_edge], dye.cord, np.full(int(m_band_edge.sum()), 0.42, dtype=np.float32)
                )

        # Subtle tucked shadow directly above & below the cuff band
        m_band_shadow = (~m_band) & (
            ((pz >= np.float32(133.2)) & (pz < np.float32(134.0)))
            | ((pz > np.float32(137.0)) & (pz <= np.float32(137.7)))
        )
        if np.any(m_band_shadow):
            col[m_band_shadow] = _blend_color(
                col[m_band_shadow], dye.deep, np.full(int(m_band_shadow.sum()), 0.42, dtype=np.float32)
            )

        # Subtle outer-wrist clasp dot (dye.cord)
        d_clasp_v = d_clasp[ix, iy, iz]
        m_clasp = d_clasp_v <= np.float32(0.14)
        if np.any(m_clasp):
            cl_hi = np.clip((pz[m_clasp] - np.float32(135.2)) * np.float32(0.45), np.float32(0.0), np.float32(0.32))
            cl_col = dye.cord[None, :] * (np.float32(1.0) + cl_hi[:, None] * np.float32(0.55))
            col[m_clasp] = np.clip(cl_col, np.float32(0.0), np.float32(1.0)).astype(np.float32)

        # Cleanly tuck any long-sleeve wrist cuff voxels protruding outside the slim glove hand (Z <= 134.5)
        tuck_shirt = (
            (canvas.part[g_sl] == np.uint8(PART_SHIRT))
            & (~glove_mask)
            & (ax >= np.float32(34.0))
            & (d_sub <= np.float32(4.0))
            & (z <= np.float32(134.5))
        )
        if np.any(tuck_shirt):
            canvas.carve_mask(g_sl, tuck_shirt)

        # Stamp directly onto canvas
        canvas.occ[g_sl][glove_mask] = True
        canvas.mat[g_sl][glove_mask] = np.uint8(MAT_CLOTH)
        canvas.part[g_sl][glove_mask] = np.uint8(PART_GLOVES)
        canvas.rgb[g_sl][glove_mask] = col


# -----------------------------------------------------------------------------
# 2. Jaunty Low-Crown Adventurer Slouch Cap & Side-Feather (Z = 262..289)
# -----------------------------------------------------------------------------

def equip_adventurer_hat(
    canvas: VoxelCanvas,
    rig: dict,
    color: str = "bark",
    trim_color: str | None = None,
) -> None:
    """Equip jaunty low-crown adventurer slouch cap (Z = 262..289, Z_top ≈ 288..289).

    Cleanly tucks `PART_HAIR` above the seated hairline plane and trims sideways
    spider-twigs behind the ears while preserving forehead bangs, sideburns, and
    tidy nape hair — zero hair spikes above brim, zero exposed scalp, 100% open eyes & brows.
    """
    dye = make_cloth_dye(color, trim_color=trim_color)

    landmarks = rig.get("landmarks", {}) if isinstance(rig, dict) else {}
    cran_c = landmarks.get("CRANIUM_CENTER", (0.0, 1.5, 257.4))
    cx_head = float(cran_c[0])
    cy_head = float(cran_c[1])

    # ------------------------------------------------------------------
    # 2a. CRITICAL — Clean Hair-Under-Hat Tucking (ONLY PART_HAIR == 11!)
    # ------------------------------------------------------------------
    # Covers full head hair volume down to Z = 232 so sideways spider-twigs
    # behind the ears are tucked cleanly and any severed floating hair specks
    # are automatically pruned (0 floating islands!).
    sl_hair, xh, yh, zh = canvas.bbox_slice(-34.0, 34.0, -32.0, 34.0, 232.0, 302.0)
    if sl_hair is None:
        return

    # Seated hairline plane: Z ~ 266.2 at forehead bangs, ~267.6 at sides, ~269.4 at back
    z_seat_h = np.minimum(
        np.float32(266.8) + np.float32(0.08) * (yh + np.float32(10.0)),
        np.float32(269.8),
    )
    dx_h = xh - np.float32(cx_head)
    dy_h = yh - np.float32(cy_head)
    r_xy_h = np.sqrt(dx_h * dx_h + dy_h * dy_h)
    abs_xh = np.abs(dx_h)

    # Tight lateral tuck above Z = 258 for y > -4 (r_xy > 20.5) plus smooth
    # lateral ear-behind trim (Z = 246..258) eliminating horizontal spider-twigs
    # while preserving downward forehead bangs (y <= -4), sideburns, and tidy nape hair!
    tuck_upper_lat = (zh >= np.float32(258.0)) & (yh > np.float32(-4.0)) & (r_xy_h > np.float32(20.5))
    tuck_mid_side = (
        (zh >= np.float32(246.0))
        & (zh < np.float32(258.0))
        & (yh > np.float32(-2.0))
        & (
            (abs_xh > np.float32(20.0) + (np.float32(258.0) - zh) * np.float32(0.16))
            | (r_xy_h > np.float32(21.8) + (np.float32(258.0) - zh) * np.float32(0.28))
        )
    )
    # Also tuck any wild temple tip sticking wider than brim root above Z = 263
    tuck_temple_high = (zh >= np.float32(263.0)) & (r_xy_h > np.float32(21.5))

    is_hair = canvas.part[sl_hair] == np.uint8(PART_HAIR)
    carve_hair = is_hair & ((zh > z_seat_h) | tuck_upper_lat | tuck_mid_side | tuck_temple_high)
    canvas.carve_mask(sl_hair, carve_hair)

    # Prune any disconnected floating hair specks left behind after lateral tucking
    # by flood-filling remaining PART_HAIR strictly from attached PART_HEAD voxels.
    sub_occ = canvas.occ[sl_hair]
    sub_part = canvas.part[sl_hair]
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
            canvas.carve_mask(sl_hair, floating)

    # ------------------------------------------------------------------
    # 2b. Broad, Soft Low-Crown Slouch Cap (Z = 262..289, leaning ~15° back-left)
    # ------------------------------------------------------------------
    # Tight evaluation slice strictly covering hat brim, low crown, and +X angled feather
    sl, x, y, z = canvas.bbox_slice(-35.0, 37.0, -33.0, 35.0, 260.0, 293.0)
    if sl is None:
        return

    z_seat = np.minimum(
        np.float32(266.8) + np.float32(0.08) * (y + np.float32(10.0)),
        np.float32(269.8),
    )

    hx = x - np.float32(cx_head)
    hy = y - np.float32(cy_head + 0.6)  # hat axis centered at Y = 2.1

    # Polar coordinates around hat axis: phi = 0 at front (-Y), +pi/2 at +X, -pi/2 at -X, +-pi at back (+Y)
    phi = np.arctan2(hx, -hy)
    c_phi = np.cos(phi)
    s_phi = np.sin(phi)
    front_peak = np.power(np.maximum(c_phi, np.float32(0.0)), np.float32(2.0))
    side_w = s_phi * s_phi
    back_w = np.maximum(-c_phi, np.float32(0.0))
    right_side = np.power(np.maximum(s_phi, np.float32(0.0)), np.float32(1.4))  # +X feather side

    # Snug, wide lower cranium dome (rx=22.0, ry=22.8, rz=12.4 -> zero scalp poke-through, low profile!)
    d_dome = sd_ellipsoid(x, y, z, cx_head, cy_head + 0.6, 272.2, 22.0, 22.8, 12.4)

    # Broad, low felt slouch crown leaning jauntily ~15 deg back-left (-X, +Y)
    # Peaks organically around Z ~ 288.2..288.8 (rounded felt crest — zero flat-top clipping!)
    d_slouch_main = sd_rotated_ellipsoid(
        x, y, z,
        cx_head - 2.6, cy_head + 4.4, 279.1,
        17.8, 19.2, 7.6,
        rot=(-15.0, -13.0, 8.0),
    )
    # Broad, soft draped rear-left slouch fold resting gently behind the crown
    d_slouch_drape = sd_tapered_capsule(
        x, y, z,
        cx_head - 2.2, cy_head + 5.2, 280.6,
        cx_head - 5.4, cy_head + 18.5, 277.4,
        10.6, 6.0,
    )
    d_crown = smin(d_dome, d_slouch_main, k=5.8)
    d_crown = smin(d_crown, d_slouch_drape, k=5.0)

    # Gentle organic pinched / creased top crown fold so it reads unmistakably as soft woven felt!
    d_top_pinch = sd_tapered_capsule(
        x, y, z,
        cx_head + 5.2, cy_head - 5.8, 289.2,
        cx_head - 3.6, cy_head + 9.8, 290.4,
        4.0, 3.6,
    )
    d_crown = smax(d_crown, -d_top_pinch, k=2.8)

    # Clean crown base trim below hairline seat so brim seals seamlessly 360 deg
    d_crown = smax(d_crown, (z_seat - np.float32(2.2)) - z, k=0.6)
    # Safety upper bound strictly within Z_top <= 290
    d_crown = smax(d_crown, z - np.float32(289.6), k=0.6)

    # ------------------------------------------------------------------
    # 2c. Wider, Jauntier Asymmetric Folded Adventurer Brim (+5.6..6.8v)
    # ------------------------------------------------------------------
    rx_b = np.float32(21.6)
    ry_b = np.float32(22.0)
    rho = np.sqrt((hx / rx_b) ** 2 + (hy / ry_b) ** 2)
    dr = (rho - np.float32(1.0)) * np.float32(21.6)

    # Wide flared overhang: +5.6v back, +6.3..6.7v sides, +6.7v forward visor peak (Y ~ -26.6)
    brim_out = (
        np.float32(5.6)
        + np.float32(1.1) * front_peak
        + np.float32(0.7) * side_w
        + np.float32(0.4) * right_side
    )
    brim_in = np.float32(-2.4)
    r_mid = np.float32(0.5) * (brim_in + brim_out)
    r_half = np.float32(0.5) * (brim_out - brim_in)

    # Radial progress from crown root (0) to outer flared brim rim (1)
    t_r = np.clip(dr / np.maximum(brim_out, np.float32(1.0)), np.float32(0.0), np.float32(1.0))

    # Dynamic felt brim elevation:
    # - Angled forward visor peak over forehead (dipping cleanly to Z ~ 263..266, well above brows!)
    # - Swept-up flared sides & back, with jaunty extra +1.6v upward fold on +X feather side!
    z_root = (
        np.float32(267.4)
        - np.float32(2.4) * front_peak
        + np.float32(0.7) * back_w
        + np.float32(0.5) * right_side
    )
    z_sweep = (
        -np.float32(1.45) * front_peak * (t_r * t_r)
        + np.float32(2.60) * side_w * (t_r ** np.float32(1.35))
        + np.float32(2.05) * back_w * (t_r ** np.float32(1.35))
        + np.float32(1.60) * right_side * (t_r ** np.float32(1.25))
    )
    z_brim_mid = z_root + z_sweep

    # Sleeker tapered felt brim thickness (4.0v at fold root -> 3.0v crisp edge, NOT a sausage ring!)
    z_half = np.float32(2.00) - np.float32(0.45) * t_r
    z_brim_bot = z_brim_mid - z_half
    z_brim_top = z_brim_mid + z_half

    rr = np.float32(0.95)
    qr = np.abs(dr - r_mid) - np.maximum(r_half - rr, np.float32(0.35))
    qz = np.abs(z - z_brim_mid) - np.maximum(z_half - rr, np.float32(0.35))
    d_brim = (
        np.sqrt(np.maximum(qr, np.float32(0.0)) ** 2 + np.maximum(qz, np.float32(0.0)) ** 2)
        + np.minimum(np.maximum(qr, qz), np.float32(0.0))
        - rr
    )

    # Crisp sculpted crown-to-brim fold crease right where brim meets hatband
    r_crease = dr - np.float32(1.45)
    z_crease = z - (z_root + np.float32(1.75))
    d_crease = np.sqrt(r_crease * r_crease + z_crease * z_crease) - np.float32(0.85)
    d_brim = smax(d_brim, -d_crease, k=0.35)

    # ------------------------------------------------------------------
    # 2d. Sleek 3.5v Woven Hatband & Crisp 3D Angled +X Side-Feather / Plume
    # ------------------------------------------------------------------
    # Seated cleanly in the crown-brim crease, evenly visible 360 deg (front, sides & back!)
    z_band_bot = z_root + np.float32(1.55) + np.float32(0.65) * back_w + np.float32(0.40) * side_w
    z_band_top = z_band_bot + np.float32(3.50)
    d_band = smax(
        d_crown - np.float32(1.18),
        np.maximum(z_band_bot - z, z - z_band_top),
        k=0.18,
    )

    # Crisp 3D angled side-feather / tucked plume on +X side sticking ~7-8v out-and-back!
    # Sweeps jauntily out (+X), back (+Y), and upward (+Z <= 288.5) so it pops in 3/4, front, side & 132px!
    f_p0 = (cx_head + 21.6, cy_head - 2.6, 271.8)
    f_p1 = (cx_head + 27.6, cy_head + 3.0, 279.8)
    f_p2 = (cx_head + 30.8, cy_head + 10.6, 287.8)
    d_feather = sd_curved_tuft(
        x, y, z,
        p0=f_p0,
        p1=f_p1,
        p2=f_p2,
        rx0=1.25, ry0=0.92,
        rx1=2.90, ry1=1.22,
        rx2=0.82, ry2=0.68,
        tip_sharp=0.92,
        segments=10,
        roll=-24.0,
        up_hint=(0.0, 1.0, 0.0),
        bbox_pad=1.5,
    )
    # Subtle cord clasp pin securing the feather stem onto the +X hatband
    d_pin = sd_ellipsoid(
        x, y, z,
        cx_head + 23.2, cy_head - 2.5, 272.8,
        1.25, 1.45, 1.45,
    )

    # Combine all hat solids cleanly
    d_hat = smin(d_crown, d_brim, k=0.35)
    d_hat = np.minimum(d_hat, d_band)
    d_hat = np.minimum(d_hat, d_feather)
    d_hat = np.minimum(d_hat, d_pin)

    # Protect eyes, eyebrows, and lower face skin unconditionally
    part_sl = canvas.part[sl]
    protected = (
        (part_sl == np.uint8(PART_EYE))
        | (part_sl == np.uint8(PART_BROW))
        | ((part_sl == np.uint8(PART_HEAD)) & (z < np.float32(261.0)))
    )
    hat_mask = (
        (d_hat <= np.float32(0.0))
        & (z >= np.float32(261.5))
        & (z <= np.float32(289.6))
        & (~protected)
    )
    if not np.any(hat_mask):
        return

    # ------------------------------------------------------------------
    # 2e. Painterly Felt Slouch Folds, Top Crease, Brim & Feather Shading
    # ------------------------------------------------------------------
    ix, iy, iz = np.where(hat_mask)
    px = x[ix, 0, 0]
    py = y[0, iy, 0]
    pz = z[0, 0, iz]

    dr_v = dr[ix, iy, 0]
    z_root_v = z_root[ix, iy, 0]
    z_top_v = z_brim_top[ix, iy, 0]
    z_bot_v = z_brim_bot[ix, iy, 0]
    d_brim_v = d_brim[ix, iy, iz]
    d_crown_v = d_crown[ix, iy, iz]
    d_pinch_v = d_top_pinch[ix, iy, iz]
    d_band_v = d_band[ix, iy, iz]
    d_feather_v = d_feather[ix, iy, iz]
    d_pin_v = d_pin[ix, iy, iz]

    # Broad organic diagonal felt slouch folds across crown & flared brim (albedo-only!)
    slouch_folds = (
        np.float32(0.46) * np.sin(px * np.float32(0.16) + py * np.float32(0.15) - pz * np.float32(0.22) + np.float32(0.6))
        + np.float32(0.28) * np.cos(px * np.float32(0.12) - py * np.float32(0.18) + pz * np.float32(0.15))
        + np.float32(0.16) * np.sin(px * np.float32(0.26) + pz * np.float32(0.14) - np.float32(0.4))
    )

    # Sunlit crown height gradient tuned to the new lower Z = 270..289 profile
    crown_h = np.clip((pz - np.float32(270.0)) * np.float32(1.0 / 18.5), np.float32(0.0), np.float32(1.0))
    front_lit = np.clip((-py + np.float32(16.0)) * np.float32(1.0 / 36.0), np.float32(0.0), np.float32(1.0))

    # Crisp dark shading inside the crown-brim crease, top pinch crease & brim underside
    fold_crease_w = np.exp(
        -(((dr_v - np.float32(1.45)) / np.float32(1.35)) ** 2 + ((pz - (z_root_v + np.float32(1.6))) / np.float32(1.15)) ** 2)
    )
    top_pinch_shade = np.clip((np.float32(2.2) - d_pinch_v) * np.float32(1.0 / 2.2), np.float32(0.0), np.float32(1.0)) * (
        pz > np.float32(280.0)
    ).astype(np.float32)
    brim_under_w = (
        np.clip((z_bot_v + np.float32(1.8) - pz) * np.float32(1.0 / 2.0), np.float32(0.0), np.float32(1.0))
        * np.clip((dr_v - np.float32(0.8)) * np.float32(1.0 / 3.2), np.float32(0.0), np.float32(1.0))
    )
    # Crisp flared outer brim lip highlight
    brim_ridge_w = (
        (d_brim_v <= d_crown_v + np.float32(0.35))
        & (dr_v > np.float32(3.0))
        & (pz > z_bot_v + np.float32(1.6))
    ).astype(np.float32) * np.float32(0.18)

    # Subtle shadow tuck under rear slouch drape
    back_slouch_shade = (
        np.exp(-((pz - (np.float32(276.5) - np.float32(0.10) * py)) / np.float32(2.2)) ** 2)
        * np.clip((py - np.float32(5.0)) * np.float32(1.0 / 12.0), np.float32(0.0), np.float32(1.0))
        * np.float32(0.20)
    )

    tone = np.clip(
        np.float32(0.36)
        + np.float32(0.30) * crown_h
        + np.float32(0.14) * front_lit
        + np.float32(0.15) * slouch_folds
        + brim_ridge_w
        - np.float32(0.36) * fold_crease_w
        - np.float32(0.24) * top_pinch_shade
        - np.float32(0.34) * brim_under_w
        - back_slouch_shade,
        np.float32(0.0),
        np.float32(1.0),
    )
    col = dye.sample_ramp(tone)

    # Paint sleek 3.5v woven hatband (dye.trim) cleanly in the crown-brim crease
    z_bb_v = z_band_bot[ix, iy, 0]
    z_bt_v = z_band_top[ix, iy, 0]
    m_band = (
        (d_band_v <= np.float32(0.15))
        & (pz >= z_bb_v)
        & (pz <= z_bt_v)
        & ((d_brim_v > np.float32(-0.15)) | (pz >= z_top_v - np.float32(0.15)))
    )
    if np.any(m_band):
        band_v_t = np.clip((pz[m_band] - z_bb_v[m_band]) * np.float32(1.0 / 3.5), np.float32(0.0), np.float32(1.0))
        weave = np.float32(0.08) * np.sin(px[m_band] * np.float32(0.65) + py[m_band] * np.float32(0.65))
        band_shade = np.clip(
            np.float32(0.46)
            + np.float32(0.24) * front_lit[m_band]
            + np.float32(0.10) * np.sin(band_v_t * np.float32(3.14159))
            + weave,
            np.float32(0.0),
            np.float32(1.0),
        )
        col[m_band] = _trim_ramp_color(dye, band_shade)
        # Subtle dark cord stitch borders along top & bottom rim of hatband
        m_band_rim = m_band & ((pz <= z_bb_v + np.float32(0.50)) | (pz >= z_bt_v - np.float32(0.50)))
        if np.any(m_band_rim):
            col[m_band_rim] = _blend_color(
                col[m_band_rim], dye.cord, np.full(int(m_band_rim.sum()), 0.36, dtype=np.float32)
            )

    # Paint crisp 3D angled +X side-feather / plume (dye.trim with warm quill root & sunlit tip)
    m_feather = (d_feather_v <= np.float32(0.18)) & (d_feather_v <= d_crown_v + np.float32(0.35))
    if np.any(m_feather):
        f_t = np.clip((pz[m_feather] - np.float32(271.2)) * np.float32(1.0 / 15.5), np.float32(0.0), np.float32(1.0))
        # Subtle feather barb striping + sunlit upper vane lift
        barb = np.float32(0.07) * np.sin(pz[m_feather] * np.float32(1.25) - py[m_feather] * np.float32(0.75))
        f_shade = np.clip(np.float32(0.42) + np.float32(0.48) * f_t + barb, np.float32(0.0), np.float32(1.0))
        f_col = _trim_ramp_color(dye, f_shade)
        # Blend lower quill stem subtly toward dye.cord for crisp tucked-feather realism
        quill_w = np.clip((np.float32(0.22) - f_t) * np.float32(1.0 / 0.22), np.float32(0.0), np.float32(1.0)) * np.float32(0.55)
        col[m_feather] = _blend_color(f_col, dye.cord, quill_w)

    # Paint small cord clasp pin securing the feather stem onto the hatband (dye.cord)
    m_pin = d_pin_v <= np.float32(0.18)
    if np.any(m_pin):
        pin_hi = np.clip((pz[m_pin] - np.float32(272.0)) * np.float32(0.45), np.float32(0.0), np.float32(0.35))
        pin_col = dye.cord[None, :] * (np.float32(1.0) + pin_hi[:, None] * np.float32(0.55))
        col[m_pin] = np.clip(pin_col, np.float32(0.0), np.float32(1.0)).astype(np.float32)

    # Stamp hat cleanly onto canvas
    canvas.occ[sl][hat_mask] = True
    canvas.mat[sl][hat_mask] = np.uint8(MAT_CLOTH)
    canvas.part[sl][hat_mask] = np.uint8(PART_HAT)
    canvas.rgb[sl][hat_mask] = col
