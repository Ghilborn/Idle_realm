"""Meadow Deer / Woodland Stag — Fresh Tier 1 A 2.0 Tactile Voxel Model (Meadow Neon V2 — Polish Pass).

Target world scale (at VOX_SIZE = 0.0125u):
  - Shoulder height: ~1.03u (~82v)
  - Antler tips: ~1.70u (~136v)
  - Nose-to-tail length: ~1.30u (~104v)

Refinements from visual comparison against meadow_animals_reference.jpg:
  - Fixed back saddle dip: smooth level-graceful woodland stag spine from withers to rump!
  - Deeper, fuller stag chest & ribcage (belly Z~40, back Z~80 -> ~50% real deer leg-to-body ratio!)
  - Eliminated white belly-bleed onto upper legs (belly white restricted cleanly to inner ventral belly)
  - Sleeker natural cervid hind-leg hock angle & articulated joints
  - Sweeping backward-then-upward royal 10-point antler rack matching reference silhouette in 3/4 & side!
  - Richer warm golden-tan flank transition contrasting with deep russet-chestnut back & dark dorsal stripe
"""

from __future__ import annotations

import numpy as np

from .voxel_sculpt import (
    VoxelCanvas,
    MAT_FUR,
    MAT_BRISTLE,
    MAT_HORN,
    MAT_NOSE,
    MAT_EYE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_rounded_box,
    fbm_fur_noise,
    value_noise_3d,
    palette_lookup,
    add_tapered_limb,
    add_curved_spike,
    add_voxel_polyline,
    add_stepped_fur_shell,
    add_paw_or_hoof,
    bake_animal_tactile_shading,
)


def build_deer() -> VoxelCanvas:
    # Span X:[-36, 36], Y:[-58, 56], Z:[0, 144]
    c = VoxelCanvas.from_bounds(-36.0, 36.0, -58.0, 56.0, 0.0, 144.0)

    col_base = hex_to_lin("#a86a34")
    col_cream = hex_to_lin("#e8dec8")
    col_hoof = hex_to_lin("#1a1715")
    col_nose = hex_to_lin("#1c1816")
    col_eye = hex_to_lin("#131110")
    col_antler = hex_to_lin("#d9cab0")

    # -------------------------------------------------------------------------
    # 1. Proportional Stag Torso (Smooth Level Back, Deep Barrel Chest, Full Haunches)
    # -------------------------------------------------------------------------
    def deer_torso_sdf(x, y, z):
        # Deep sculpted stag chest (belly down to Z~40, top ~80 -> strong proportional deer body!)
        chest = sd_rotated_ellipsoid(x, y, z, 0.0, -14.0, 59.5, 12.2, 17.5, 18.8, rot=(-6.0, 0.0, 0.0))
        # Smooth continuous dorsal spine & ribcage barrel from withers (Y=-14, Z=65) to rump (Y=25, Z=65)
        # NO awkward dip/saddle!
        barrel = sd_elliptic_capsule(x, y, z, 0.0, -14.0, 62.5, 0.0, 22.0, 63.5, 11.6, 16.5, 10.6, 15.0)
        # Subtle natural withers crest blending smoothly into neck & back
        withers = sd_rotated_ellipsoid(x, y, z, 0.0, -15.0, 72.5, 8.8, 14.5, 8.8, rot=(-6.0, 0.0, 0.0))
        # Rounded muscular hindquarters / rump matching spine height cleanly
        rump = sd_rotated_ellipsoid(x, y, z, 0.0, 26.0, 63.5, 12.2, 16.5, 15.8, rot=(8.0, 0.0, 0.0))
        # Proud muscular upright-angled stag neck rising seamlessly from chest & withers
        neck = sd_elliptic_capsule(x, y, z, 0.0, -21.0, 66.0, 0.0, -34.5, 97.5, 9.8, 12.2, 6.0, 7.0)
        brisket = sd_rotated_ellipsoid(x, y, z, 0.0, -23.0, 56.5, 9.4, 10.2, 12.0, rot=(18.0, 0.0, 0.0))

        d = smin(chest, barrel, k=5.5)
        d = smin(d, withers, k=5.5)
        d = smin(d, rump, k=5.5)
        d = smin(d, neck, k=5.0)
        d = smin(d, brisket, k=4.5)

        # Gentle natural deer abdominal tuck behind ribs (subtle, NOT hollow!)
        tuck = sd_ellipsoid(x, y, z, 0.0, 12.0, 38.0, 12.5, 10.5, 7.5)
        d = smax(d, -tuck, k=2.8)
        return d

    add_stepped_fur_shell(
        c, deer_torso_sdf,
        bounds=(-19.0, 19.0, -42.0, 44.0, 38.0, 104.0),
        color=col_base, mat=MAT_FUR, part=1,
        tuft_amp=1.55, tuft_scale=(2.8, 5.2, 2.8),
        ridge_amp=0.72, ridge_freq=0.36, seed=303,
    )

    # -------------------------------------------------------------------------
    # 2. Fluffy Cascading Cream-White Throat & Chest Ruff
    # -------------------------------------------------------------------------
    ruff_layers = [
        (-35.0, 90.5, -2.5, -6.5, 2.6, 1.9, [0.0, -3.2, 3.2]),
        (-33.5, 83.5, -3.5, -7.5, 3.0, 2.2, [0.0, -4.2, 4.2]),
        (-31.5, 75.5, -4.0, -8.5, 3.4, 2.5, [0.0, -5.0, 5.0]),
        (-29.5, 67.5, -4.2, -9.0, 3.6, 2.6, [0.0, -5.4, 5.4]),
        (-27.0, 59.0, -3.5, -8.5, 3.5, 2.5, [0.0, -5.0, 5.0]),
        (-24.0, 51.0, -2.2, -7.2, 3.1, 2.2, [0.0, -4.0, 4.0]),
    ]
    for yr, zr, dy, dz, r0, r1, xs in ruff_layers:
        for x_off in xs:
            add_curved_spike(
                c,
                (x_off, yr, zr),
                (x_off * 1.12, yr + dy * 0.85, zr + dz * 0.55),
                (x_off * 1.08, yr + dy * 0.5, zr + dz),
                r0=r0, r1=r1, r2=0.85,
                color=col_cream, mat=MAT_BRISTLE, part=4,
                rx_ratio=0.85, tip_sharp=1.1,
            )

    # Tactile layered flank & shoulder fur stepping ridges
    for sx in (-1.0, 1.0):
        for yr, zr in [
            (-16.0, 58.0), (-7.0, 57.0), (2.0, 57.0), (12.0, 58.0), (22.0, 59.0),
            (-12.0, 68.0), (-2.0, 68.0), (9.0, 68.0), (20.0, 69.0),
        ]:
            x0 = sx * 10.6
            add_curved_spike(
                c,
                (x0, yr, zr),
                (x0 + sx * 1.6, yr + 4.5, zr - 2.2),
                (x0 + sx * 2.0, yr + 8.5, zr - 4.4),
                r0=2.4, r1=1.8, r2=0.75,
                color=col_base, mat=MAT_FUR, part=1,
            )

    # -------------------------------------------------------------------------
    # 3. Proportional Sturdy-Yet-Graceful Articulated Deer Legs & Black Hooves
    # -------------------------------------------------------------------------
    front_legs = [
        ( 1, -15.5, -18.5),  # left front slightly forward
        (-1, -13.5, -13.5),  # right front planted
    ]
    for sx, y_sh, y_hoof in front_legs:
        pts = [
            (sx * 8.2, y_sh + 0.5,  59.0),
            (sx * 7.8, y_sh + 2.0,  43.5),  # muscular forearm blending cleanly from deep chest
            (sx * 7.4, y_hoof + 1.5, 29.0), # crisp carpal knee
            (sx * 7.0, y_hoof + 1.2, 11.0), # sturdy-slender cannon
            (sx * 7.0, y_hoof + 0.0,  4.8), # fetlock
        ]
        rads = [5.8, 4.1, 2.95, 2.35, 2.5]
        add_tapered_limb(c, pts, rads, col_base, mat=MAT_FUR, part=2, joint_bulge=0.75, rough_amp=0.35, rough_seed=60 + sx)
        add_paw_or_hoof(c, sx * 7.0, y_hoof - 0.8, width=2.6, length=3.7, height=4.8,
                        color=col_hoof, kind="hoof", mat=MAT_HORN, part=3)

    # Natural graceful cervid hind leg (gentler, truer deer hock angle!)
    hind_legs = [
        ( 1, 26.5, 27.5),
        (-1, 27.5, 32.5),
    ]
    for sx, y_hip, y_hoof in hind_legs:
        pts = [
            (sx * 8.6, y_hip,        61.0),  # full muscular thigh
            (sx * 8.4, y_hip - 3.0,  45.5),  # stifle
            (sx * 7.6, y_hoof + 4.8, 30.0),  # sleek natural hock (not overly jutting back!)
            (sx * 7.2, y_hoof + 1.2, 11.0),  # hind cannon
            (sx * 7.2, y_hoof + 0.0,  4.8),  # fetlock
        ]
        rads = [7.0, 5.2, 3.1, 2.4, 2.5]
        add_tapered_limb(c, pts, rads, col_base, mat=MAT_FUR, part=2, joint_bulge=0.75, rough_amp=0.38, rough_seed=70 + sx)
        add_paw_or_hoof(c, sx * 7.2, y_hoof - 0.8, width=2.6, length=3.7, height=4.8,
                        color=col_hoof, kind="hoof", mat=MAT_HORN, part=3)

    # -------------------------------------------------------------------------
    # 4. Alert Stag Head, Crisp White Nose Ring, Glossy Dark Eyes & Ears
    # -------------------------------------------------------------------------
    sl_h, xh, yh, zh = c.bbox_slice(-18.0, 18.0, -56.0, -26.0, 88.0, 120.0)
    skull = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -37.0, 102.0, 5.9, 7.8, 5.9, rot=(14.0, 0.0, 0.0))
    muzzle = sd_elliptic_capsule(xh, yh, zh, 0.0, -40.0, 100.0, 0.0, -52.0, 97.0, 4.5, 4.4, 2.6, 2.5)
    jaw = sd_elliptic_capsule(xh, yh, zh, 0.0, -37.5, 96.8, 0.0, -50.4, 95.2, 3.9, 2.5, 2.1, 1.5)
    ped_l = sd_tapered_capsule(xh, yh, zh,  2.8, -36.0, 105.0,  3.8, -35.0, 108.5, 2.2, 1.9)
    ped_r = sd_tapered_capsule(xh, yh, zh, -2.8, -36.0, 105.0, -3.8, -35.0, 108.5, 2.2, 1.9)

    hd = smin(skull, muzzle, k=2.0)
    hd = smin(hd, jaw, k=1.8)
    hd = smin(hd, np.minimum(ped_l, ped_r), k=1.0)
    c.fill_mask(sl_h, hd <= 0.0, color=col_base, mat=MAT_FUR, part=5)

    # Crisp cream-white nose ring & chin
    ring_mask = c.occ[sl_h] & (yh < -46.8) & (yh > -50.8)
    c.paint_mask(sl_h, ring_mask, color=col_cream)
    chin_mask = c.occ[sl_h] & (yh < -41.0) & (zh < 96.0)
    c.paint_mask(sl_h, chin_mask, color=col_cream)

    # Dark nose pad
    nose = sd_rounded_box(xh, yh, zh, 0.0, -52.4, 97.1, 2.1, 1.5, 1.8, r=0.5)
    c.fill_mask(sl_h, nose <= 0.0, color=col_nose, mat=MAT_NOSE, part=5)

    # Glossy dark eyes with subtle pale eye-ring
    for sx in (-1.0, 1.0):
        pale_ring = sd_sphere(xh, yh, zh, sx * 4.5, -41.2, 101.8, 2.0)
        c.paint_mask(sl_h, pale_ring <= 0.0, color=hex_to_lin("#dec8a6"))
        eye = sd_sphere(xh, yh, zh, sx * 5.0, -41.6, 101.9, 1.4)
        c.fill_mask(sl_h, eye <= 0.0, color=col_eye, mat=MAT_EYE, part=5)

    # Large alert cupped ears
    for sx in (-1.0, 1.0):
        add_curved_spike(
            c,
            (sx * 4.8, -33.5, 104.0),
            (sx * 10.0, -31.8, 109.0),
            (sx * 14.0, -29.8, 113.5),
            r0=3.1, r1=2.6, r2=0.8,
            color=hex_to_lin("#7c4723"), mat=MAT_FUR, part=5,
            rx_ratio=0.58, tip_sharp=1.05,
        )
        sl_e, xe, ye, ze = c.bbox_slice(min(sx * 5.0, sx * 13.5) - 2.0, max(sx * 5.0, sx * 13.5) + 2.0, -37.0, -28.0, 103.0, 114.0)
        if sl_e is not None:
            ie = sd_tapered_capsule(xe, ye, ze, sx * 6.0, -34.8, 105.0, sx * 12.0, -32.0, 111.5, 1.6, 0.7)
            c.paint_mask(sl_e, ie <= 0.0, color=col_cream)

    # -------------------------------------------------------------------------
    # 5. Majestic Sweeping Royal 10-Point Antlers (Swept Back & Wide Like Reference!)
    # -------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        asym_z = 1.2 if sx > 0 else -0.8
        asym_y = -0.8 if sx > 0 else 0.7

        # Sweeping backward-outward-then-forward lyre main beam (iconic stag profile!)
        beam_pts = [
            (sx * 3.6,  -35.0, 107.5),
            (sx * 9.0,  -28.5, 112.5),
            (sx * 16.5, -21.0 + asym_y * 0.5, 118.0 + asym_z * 0.4),
            (sx * 23.0, -20.5 + asym_y, 124.5 + asym_z * 0.6),
            (sx * 25.5, -26.5 + asym_y, 130.5 + asym_z),
            (sx * 23.5, -34.0 + asym_y, 135.5 + asym_z),
        ]
        beam_rads = [1.85, 1.65, 1.55, 1.40, 1.25, 0.95]
        add_voxel_polyline(c, beam_pts, beam_rads, col_antler, mat=MAT_HORN, part=6)

        # Point 1: Brow tine curving forward & up
        brow_pts = [
            (sx * 7.5,  -30.5, 111.5),
            (sx * 9.8,  -37.5, 114.5),
            (sx * 9.5,  -43.0, 119.5),
        ]
        add_voxel_polyline(c, brow_pts, [1.35, 1.15, 0.85], col_antler, mat=MAT_HORN, part=6)

        # Point 2: Bez / forward-mid rising tine
        bez_pts = [
            (sx * 13.5, -24.5, 116.0),
            (sx * 15.8, -30.0, 122.5),
            (sx * 15.2, -35.0, 129.0),
        ]
        add_voxel_polyline(c, bez_pts, [1.35, 1.15, 0.85], col_antler, mat=MAT_HORN, part=6)

        # Point 3: Tall central trez tine soaring upward
        trez_pts = [
            (sx * 19.5, -20.8 + asym_y * 0.6, 121.0 + asym_z * 0.5),
            (sx * 21.0, -21.5 + asym_y * 0.6, 129.5 + asym_z * 0.8),
            (sx * 19.0, -25.0 + asym_y * 0.6, 137.0 + asym_z),
        ]
        add_voxel_polyline(c, trez_pts, [1.35, 1.15, 0.85], col_antler, mat=MAT_HORN, part=6)

        # Point 4: Rear royal fork sweeping back-upward (gives gorgeous side-profile sweep!)
        rear_pts = [
            (sx * 22.8, -21.5 + asym_y, 125.0 + asym_z * 0.7),
            (sx * 28.0, -17.0 + asym_y, 130.5 + asym_z),
            (sx * 29.0, -14.5 + asym_y, 136.0 + asym_z),
        ]
        add_voxel_polyline(c, rear_pts, [1.25, 1.08, 0.82], col_antler, mat=MAT_HORN, part=6)

    # -------------------------------------------------------------------------
    # 6. Short Woodland Deer Tail (chestnut top + bright cream-white underside)
    # -------------------------------------------------------------------------
    sl_t, xt, yt, zt = c.bbox_slice(-8.0, 8.0, 38.0, 54.0, 52.0, 74.0)
    tail_d = sd_elliptic_capsule(xt, yt, zt, 0.0, 41.5, 66.0, 0.0, 48.5, 59.5, 3.6, 3.2, 2.0, 1.8)
    c.fill_mask(sl_t, tail_d <= 0.0, color=col_cream, mat=MAT_FUR, part=7)
    tail_top = (tail_d <= 0.0) & (zt > (65.0 - (yt - 41.5) * 0.75))
    c.paint_mask(sl_t, tail_top, color=hex_to_lin("#5e3218"))

    # -------------------------------------------------------------------------
    # 7. Rich Woodland Stag Coat Palette (Clean Belly Boundary — NO Leg Bleed!)
    # -------------------------------------------------------------------------
    X, Y, Z = c.coords()
    fur_mask = c.occ & ((c.mat == MAT_FUR) | (c.mat == MAT_BRISTLE))
    body_fur = fur_mask & (c.part != 4) & (c.part != 7)
    preserve_head_white = (c.part == 5) & (
        ((Y < -46.8) & (Y > -50.8))
        | ((Y < -41.0) & (Z < 96.0))
        | ((np.abs(X) > 5.0) & (Z > 104.0) & (Y < -31.5))
    )
    body_fur = body_fur & (~preserve_head_white)

    n_macro = fbm_fur_noise(X, Y - np.float32(0.32) * Z, Z, scale=(4.0, 7.0, 4.0), seed=808)
    n_micro = value_noise_3d(X, Y, Z, scale=(2.2, 3.5, 2.2), seed=909)
    mottle = np.clip(n_macro * np.float32(0.70) + n_micro * np.float32(0.30), 0.0, 1.0)

    # Dark dorsal spine stripe
    dorsal_spine = np.clip(np.float32(1.0) - np.abs(X) * np.float32(1.0 / 5.5), 0.0, 1.0) * np.clip((Z - np.float32(72.0)) * np.float32(1.0 / 9.0), 0.0, 1.0)
    # Deep russet-chestnut upper back & rump
    upper_back = np.clip((Z - np.float32(63.0)) * np.float32(1.0 / 15.0), 0.0, 1.0)
    # Warm golden-tan lower-mid flanks (bright, tactile, reference-matched!)
    mid_flank = np.clip(np.float32(1.0) - np.abs(Z - np.float32(53.0)) * np.float32(1.0 / 11.0), 0.0, 1.0) * np.where((Y > -22.0) & (Y < 32.0), 1.0, 0.0)
    # Bright cream-white belly strictly on torso part==1 and inner ventral belly (NEVER bleeding onto outer legs!)
    belly_white = (
        np.clip((np.float32(47.0) - Z) * np.float32(1.0 / 6.5), 0.0, 1.0)
        * np.clip(np.float32(1.0) - (np.abs(X) - np.float32(4.0)) * np.float32(1.0 / 5.0), 0.0, 1.0)
        * np.where((c.part == 1) & (Y > -18.0) & (Y < 24.0), 1.0, 0.0)
    )
    # Cohesive cream-white throat & brisket under-coat behind the stepped cream ruff tufts!
    throat_front = (
        np.where((c.part == 1) & (Z > 45.0) & (Z < 93.0) & (np.abs(X) < 7.8), 1.0, 0.0)
        * np.clip((-Y - (np.float32(20.5) + (Z - np.float32(48.0)) * np.float32(0.28))) * np.float32(1.0 / 3.5), 0.0, 1.0)
        * np.clip(np.float32(1.0) - (np.abs(X) - np.float32(3.5)) * np.float32(1.0 / 4.2), 0.0, 1.0)
    )
    # Bright white rump mirror patch under tail
    rump_white = np.where((Y > 36.5) & (Z > 48.0) & (Z < 68.0) & (np.abs(X) < 8.0), np.clip((Y - np.float32(36.5)) * np.float32(1.0 / 4.5), 0.0, 1.0), 0.0)
    # Subtle darker warm-chestnut lower legs
    lower_leg_dark = np.clip((np.float32(26.0) - Z) * np.float32(1.0 / 22.0), 0.0, 1.0) * np.float32(0.16)

    t = (
        np.float32(0.47)
        - upper_back * np.float32(0.20)
        - dorsal_spine * np.float32(0.28)
        - lower_leg_dark
        + mid_flank * np.float32(0.22)
        + belly_white * np.float32(0.48)
        + throat_front * np.float32(0.55)
        + rump_white * np.float32(0.55)
        + (mottle - np.float32(0.5)) * np.float32(0.42)
    )
    t = np.clip(t, np.float32(0.0), np.float32(1.0))

    deer_stops = [
        "#3c2314",  # dark dorsal umber
        "#63371b",  # deep chestnut
        "#8a4f26",  # rich russet-chestnut
        "#ad6b35",  # warm stag brown
        "#cc8c4e",  # warm golden-tan flank
        "#dfa96e",  # sunlit sandy-tan
        "#ece2cc",  # bright cream-white belly/rump
    ]
    painted = palette_lookup(t, deer_stops)
    c.rgb[body_fur] = painted[body_fur]

    # Mottled cream chest ruff
    ruff_mask = c.occ & (c.part == 4)
    ruff_t = np.clip(np.float32(0.76) + (mottle - np.float32(0.5)) * np.float32(0.30), 0.56, 1.0)
    ruff_stops = ["#c4a982", "#ddd0b3", "#efe7d6", "#f8f3e7"]
    c.rgb[ruff_mask] = palette_lookup(ruff_t[ruff_mask], ruff_stops)

    # Weathered bone-ivory antler shading
    antler_mask = c.occ & (c.part == 6)
    ant_t = np.clip((Z - np.float32(107.0)) * np.float32(1.0 / 26.0) + (mottle - np.float32(0.5)) * np.float32(0.20), 0.0, 1.0)
    ant_stops = ["#826f53", "#b8a483", "#d8c7a8", "#ece2cc"]
    c.rgb[antler_mask] = palette_lookup(ant_t[antler_mask], ant_stops)

    protect = (c.mat == MAT_EYE) | (c.part == 6) | (c.part == 5) | (c.part == 4) | (c.part == 3) | (c.part == 7)
    c.clean(protect_mask=protect, passes=1)

    bake_animal_tactile_shading(
        c,
        ao_radius=5,
        pocket_strength=0.24,
        underside_strength=0.12,
        top_lift=0.10,
        crevice_warmth=(0.74, 0.90, 1.06),
    )
    return c
