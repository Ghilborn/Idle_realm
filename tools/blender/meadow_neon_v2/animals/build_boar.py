"""Wild Boar — Fresh Tier 1 A 2.0 Tactile Voxel Model (Meadow Neon V2 — Polish Pass).

Target world scale (at VOX_SIZE = 0.0125u):
  - Arched shoulder crest height: ~0.84u (~67v)
  - Nose-to-tail length: ~1.28u (~102v)

Refinements from visual comparison against meadow_animals_reference.jpg:
  - Stronger projecting conical boar head & broader flat pink-grey snout
  - Bolder, thicker upward-curving lower tusks + clearly visible upper tusks
  - Chunkier, denser stepped dorsal bristle ridge rising seamlessly from the massive hunched shoulder
  - More clearly visible glowing reddish-amber eyes framed under heavy dark brow & warm cheek highlight
  - Lifted dark-umber lower legs so thick blocky cubic leg muscles & cloven hooves read crisply
"""

from __future__ import annotations

import numpy as np

from .voxel_sculpt import (
    VoxelCanvas,
    MAT_FUR,
    MAT_BRISTLE,
    MAT_HORN,
    MAT_NOSE,
    MAT_GLOW_EYE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_elliptic_capsule,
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


def build_boar() -> VoxelCanvas:
    # Span X:[-26, 26], Y:[-58, 56], Z:[0, 78]
    c = VoxelCanvas.from_bounds(-26.0, 26.0, -58.0, 56.0, 0.0, 78.0)

    col_base = hex_to_lin("#6b472d")
    col_soot = hex_to_lin("#2d231d")
    col_hoof = hex_to_lin("#1c1815")
    col_snout = hex_to_lin("#b48e82")
    col_nostril = hex_to_lin("#201413")
    col_tusk = hex_to_lin("#efe6d2")
    col_eye = hex_to_lin("#ff4d18") * np.float32(1.75)

    # -------------------------------------------------------------------------
    # 1. Massive Hulking Hunched Barrel Torso & Thick Wedge Neck
    # -------------------------------------------------------------------------
    def boar_torso_sdf(x, y, z):
        shoulder = sd_rotated_ellipsoid(x, y, z, 0.0, -10.5, 40.0, 16.8, 21.0, 20.0, rot=(-10.0, 0.0, 0.0))
        hump = sd_rotated_ellipsoid(x, y, z, 0.0, -9.0, 51.5, 12.2, 18.0, 12.0, rot=(-12.0, 0.0, 0.0))
        barrel = sd_elliptic_capsule(x, y, z, 0.0, -10.0, 37.5, 0.0, 22.0, 35.0, 16.0, 17.8, 13.6, 14.8)
        rump = sd_rotated_ellipsoid(x, y, z, 0.0, 24.0, 35.5, 13.8, 15.8, 14.4, rot=(18.0, 0.0, 0.0))
        neck = sd_elliptic_capsule(x, y, z, 0.0, -16.0, 40.0, 0.0, -32.0, 33.5, 14.5, 16.4, 11.6, 12.6)

        d = smin(shoulder, hump, k=5.2)
        d = smin(d, barrel, k=5.0)
        d = smin(d, rump, k=5.0)
        d = smin(d, neck, k=5.0)
        return d

    add_stepped_fur_shell(
        c, boar_torso_sdf,
        bounds=(-23.0, 23.0, -38.0, 42.0, 14.0, 67.0),
        color=col_base, mat=MAT_FUR, part=1,
        tuft_amp=2.1, tuft_scale=(3.0, 5.2, 3.0),
        ridge_amp=0.95, ridge_freq=0.40, seed=202,
    )

    # -------------------------------------------------------------------------
    # 2. Thick, Short, Sturdy Legs & Cloven Hooves
    # -------------------------------------------------------------------------
    front_legs = [
        ( 1, -14.5, -19.5),
        (-1, -12.5, -14.0),
    ]
    for sx, y_sh, y_hoof in front_legs:
        pts = [
            (sx * 11.4, y_sh + 1.0,  32.0),
            (sx * 11.8, y_sh + 2.5,  21.5),
            (sx * 11.4, y_hoof + 2.5, 12.0),
            (sx * 11.2, y_hoof + 0.5,  4.0),
        ]
        rads = [7.4, 6.0, 4.8, 4.3]
        add_tapered_limb(c, pts, rads, col_soot, mat=MAT_FUR, part=2, joint_bulge=0.75, rough_amp=0.9, rough_seed=40 + sx)
        add_paw_or_hoof(c, sx * 11.2, y_hoof - 0.6, width=4.4, length=5.0, height=5.0,
                        color=col_hoof, kind="hoof", mat=MAT_HORN, part=3)

    hind_legs = [
        ( 1, 22.0, 25.0),
        (-1, 23.0, 30.0),
    ]
    for sx, y_hip, y_hoof in hind_legs:
        pts = [
            (sx * 11.2, y_hip,        33.0),
            (sx * 11.4, y_hip - 2.0,  22.5),
            (sx * 10.8, y_hoof + 4.5, 13.5),
            (sx * 10.6, y_hoof + 0.5,  4.0),
        ]
        rads = [7.8, 6.0, 4.6, 4.2]
        add_tapered_limb(c, pts, rads, col_soot, mat=MAT_FUR, part=2, joint_bulge=0.75, rough_amp=0.9, rough_seed=50 + sx)
        add_paw_or_hoof(c, sx * 10.6, y_hoof - 0.6, width=4.3, length=4.8, height=5.0,
                        color=col_hoof, kind="hoof", mat=MAT_HORN, part=3)

    # -------------------------------------------------------------------------
    # 3. Dense Chunky Stepped Dorsal Bristle Crest (Rich Sculpted Mane!)
    # -------------------------------------------------------------------------
    crest_rows = [
        # Brick-staggered organic dorsal bristle mane
        (-30.0, 46.5,  6.8,  7.5, 3.4, 2.5, [0.0, -4.6, 4.6]),
        (-24.0, 51.5,  8.5, 10.0, 4.0, 3.0, [-2.4, 2.4, -7.2, 7.2, -10.5, 10.5]),
        (-17.5, 55.5,  9.8, 11.0, 4.3, 3.2, [0.0, -5.2, 5.2, -10.5, 10.5]),
        (-10.5, 56.5, 10.2, 10.8, 4.3, 3.2, [-2.6, 2.6, -7.8, 7.8, -11.2, 11.2]),
        ( -3.5, 55.5,  9.8,  9.5, 4.0, 3.0, [0.0, -5.0, 5.0, -10.2, 10.2]),
        (  3.5, 53.0,  9.2,  8.0, 3.7, 2.7, [-2.4, 2.4, -7.0, 7.0, -9.8, 9.8]),
        ( 10.5, 49.8,  8.4,  6.5, 3.4, 2.4, [0.0, -4.4, 4.4]),
        ( 17.5, 46.5,  7.5,  4.8, 3.0, 2.1, [-2.0, 2.0, -5.6, 5.6]),
        ( 24.5, 43.0,  6.5,  3.2, 2.6, 1.8, [0.0]),
    ]
    for ri, (yr, zr, dyt, dzt, r0, r1, xs) in enumerate(crest_rows):
        for xi, x_off in enumerate(xs):
            side_drop = abs(x_off) * 0.55
            out_flare = np.sign(x_off) * (1.8 + 0.14 * abs(x_off))
            jy = ((ri * 11 + xi * 7) % 5 - 2) * 0.5
            p0 = (x_off, yr + jy, zr - side_drop)
            p1 = (x_off + out_flare * 0.5, yr + dyt * 0.55 + jy, zr - side_drop + dzt * 0.7)
            p2 = (x_off + out_flare, yr + dyt + jy, zr - side_drop + dzt)
            add_curved_spike(
                c, p0, p1, p2,
                r0=r0, r1=r1, r2=1.0,
                color=col_soot, mat=MAT_BRISTLE, part=4,
                rx_ratio=0.90, tip_sharp=1.08,
            )

    # Shaggy side-shoulder & flank fur ridges
    for sx in (-1.0, 1.0):
        for yr, zr in [
            (-20.0, 35.0), (-12.0, 33.0), (-4.0, 32.0), (4.0, 31.0), (13.0, 30.0), (21.0, 31.0),
            (-16.0, 43.0), (-7.0, 42.0), (2.0, 41.0), (11.0, 39.0),
        ]:
            x0 = sx * (14.8 if yr < 6.0 else 12.8)
            add_curved_spike(
                c,
                (x0, yr, zr),
                (x0 + sx * 2.0, yr + 4.8, zr - 2.6),
                (x0 + sx * 2.6, yr + 9.0, zr - 5.2),
                r0=3.0, r1=2.3, r2=0.9,
                color=col_base, mat=MAT_FUR, part=4,
                rx_ratio=0.88,
            )

    # -------------------------------------------------------------------------
    # 4. Bold Projecting Conical Boar Head, Broad Snout, Fierce Glowing Eyes & Ears
    # -------------------------------------------------------------------------
    sl_h, xh, yh, zh = c.bbox_slice(-20.0, 20.0, -56.0, -18.0, 14.0, 58.0)
    # Longer, stronger wedge boar skull extending forward cleanly
    skull = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -32.5, 35.5, 10.8, 12.0, 10.2, rot=(25.0, 0.0, 0.0))
    bridge = sd_elliptic_capsule(xh, yh, zh, 0.0, -34.0, 32.5, 0.0, -49.2, 24.8, 8.6, 8.0, 5.6, 5.2)
    brow_l = sd_rotated_ellipsoid(xh, yh, zh,  6.2, -34.5, 39.8, 4.2, 4.6, 2.6, rot=(10.0, -16.0, -10.0))
    brow_r = sd_rotated_ellipsoid(xh, yh, zh, -6.2, -34.5, 39.8, 4.2, 4.6, 2.6, rot=(10.0,  16.0,  10.0))
    jowl = sd_ellipsoid(xh, yh, zh, 0.0, -35.0, 24.5, 9.8, 10.4, 6.2)
    lower_jaw = sd_elliptic_capsule(xh, yh, zh, 0.0, -35.5, 22.5, 0.0, -47.0, 20.2, 6.8, 4.0, 4.8, 2.8)

    hd = smin(skull, bridge, k=3.2)
    hd = smin(hd, smin(brow_l, brow_r, k=1.2), k=2.2)
    hd = smin(hd, jowl, k=2.8)
    hd = smin(hd, lower_jaw, k=2.0)

    # Recessed eye socket positioned clearly on side-front cheek
    sock_l = sd_sphere(xh, yh, zh,  8.0, -35.8, 35.8, 2.3)
    sock_r = sd_sphere(xh, yh, zh, -8.0, -35.8, 35.8, 2.3)
    hd = smax(hd, -np.minimum(sock_l, sock_r), k=0.5)
    hd = smax(hd, -(yh + np.float32(51.0)), k=0.5)
    c.fill_mask(sl_h, hd <= 0.0, color=col_soot, mat=MAT_FUR, part=5)

    # Broad flat dusty pink-grey pig snout disk + crisp dark nostrils
    snout_disk = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -50.6, 24.6, 5.8, 2.3, 4.5, rot=(-16.0, 0.0, 0.0))
    snout_disk = smax(snout_disk, -(yh + np.float32(52.0)), k=0.3)
    c.fill_mask(sl_h, snout_disk <= 0.0, color=col_snout, mat=MAT_NOSE, part=5)
    for sx in (-1.0, 1.0):
        nost = sd_ellipsoid(xh, yh, zh, sx * 2.4, -51.7, 24.8, 1.35, 1.35, 1.55)
        c.fill_mask(sl_h, nost <= 0.0, color=col_nostril, mat=MAT_NOSE, part=5)

    # Small fierce glowing reddish-amber eyes clearly visible in 3/4 & side profile!
    for sx in (-1.0, 1.0):
        rim = sd_sphere(xh, yh, zh, sx * 7.8, -35.6, 35.8, 1.9)
        c.fill_mask(sl_h, rim <= 0.0, color=hex_to_lin("#140f0d"), mat=MAT_NOSE, part=5)
        eye = sd_sphere(xh, yh, zh, sx * 8.4, -36.5, 35.8, 1.35)
        c.fill_mask(sl_h, eye <= 0.0, color=col_eye, mat=MAT_GLOW_EYE, part=5)

    # Alert pointed tufted boar ears set high behind brow (clearly visible silhouette!)
    for sx in (-1.0, 1.0):
        add_curved_spike(
            c,
            (sx * 7.8, -28.0, 43.0),
            (sx * 11.4, -27.0, 49.0),
            (sx * 13.0, -25.5, 53.5),
            r0=3.7, r1=2.6, r2=0.9,
            color=col_soot, mat=MAT_FUR, part=5,
            rx_ratio=0.68, tip_sharp=1.1,
        )

    # Shaggy cheek/jowl bristles framing tusks
    for sx in (-1.0, 1.0):
        for dz in (0.0, -3.8):
            add_curved_spike(
                c,
                (sx * 9.0, -34.0, 28.0 + dz),
                (sx * 12.6, -30.5, 26.5 + dz),
                (sx * 14.2, -26.5, 24.5 + dz),
                r0=3.0, r1=2.2, r2=0.85,
                color=col_base, mat=MAT_BRISTLE, part=5,
            )

    # -------------------------------------------------------------------------
    # 5. HUGE Sweeping Upward-Curving Ivory Lower Tusks + Smaller Upper Tusks
    # -------------------------------------------------------------------------
    for sx in (-1.0, 1.0):
        lower_tusk_pts = [
            (sx * 5.6,  -43.5, 21.8),
            (sx * 9.8,  -46.2, 23.2),
            (sx * 13.4, -48.0, 27.5),
            (sx * 14.2, -48.2, 33.2),
            (sx * 13.2, -46.8, 37.5),
        ]
        lower_tusk_rads = [2.65, 2.4, 2.05, 1.55, 0.9]
        add_voxel_polyline(c, lower_tusk_pts, lower_tusk_rads, col_tusk, mat=MAT_HORN, part=6)

        upper_tusk_pts = [
            (sx * 6.2,  -41.2, 25.8),
            (sx * 9.2,  -42.6, 26.8),
            (sx * 11.0, -43.2, 29.4),
        ]
        upper_tusk_rads = [2.0, 1.65, 0.9]
        add_voxel_polyline(c, upper_tusk_pts, upper_tusk_rads, col_tusk, mat=MAT_HORN, part=6)

    # -------------------------------------------------------------------------
    # 6. Small Tufted Boar Tail
    # -------------------------------------------------------------------------
    tail_pts = [
        (0.0, 38.5, 37.0),
        (0.0, 44.5, 36.0),
        (0.0, 48.0, 32.5),
        (0.0, 50.0, 29.5),
    ]
    add_tapered_limb(c, tail_pts, [2.5, 2.0, 2.2, 1.5], col_soot, mat=MAT_BRISTLE, part=7, rough_amp=0.5, rough_seed=88)
    add_curved_spike(
        c,
        (0.0, 47.0, 33.0),
        (0.0, 50.0, 30.2),
        (0.0, 51.8, 26.5),
        r0=2.4, r1=2.0, r2=0.8,
        color=col_soot, mat=MAT_BRISTLE, part=7,
    )

    # -------------------------------------------------------------------------
    # 7. Rich Soot-Umber / Russet / Chestnut Mottled Boar Palette (Lifted Dark Floor)
    # -------------------------------------------------------------------------
    X, Y, Z = c.coords()
    fur_mask = c.occ & ((c.mat == MAT_FUR) | (c.mat == MAT_BRISTLE))

    n_macro = fbm_fur_noise(X, Y - np.float32(0.35) * Z, Z, scale=(4.2, 7.2, 4.2), seed=606)
    n_micro = value_noise_3d(X, Y, Z, scale=(2.2, 3.4, 2.2), seed=707)
    mottle = np.clip(n_macro * np.float32(0.70) + n_micro * np.float32(0.30), 0.0, 1.0)

    dorsal = np.clip((Z - np.float32(47.0)) * np.float32(1.0 / 16.0), 0.0, 1.0)
    center_x = np.clip(np.float32(1.0) - np.abs(X) * np.float32(1.0 / 13.0), 0.0, 1.0)
    low_leg = np.clip((np.float32(20.0) - Z) * np.float32(1.0 / 15.0), 0.0, 1.0)
    flank_band = np.clip((np.abs(X) - np.float32(6.5)) * np.float32(1.0 / 8.0), 0.0, 1.0) * np.clip((Z - np.float32(18.0)) * np.float32(1.0 / 14.0), 0.0, 1.0)
    face_dark = np.where(Y < -34.0, np.clip((-Y - np.float32(34.0)) * np.float32(1.0 / 14.0), 0.0, 1.0), 0.0)
    # Warm russet cheek accent below the fierce eye so the face reads with crisp depth
    cheek_warm = np.where((Y < -28.0) & (Y > -42.0) & (Z > 24.0) & (Z < 34.0) & (np.abs(X) > 6.5), np.float32(0.24), np.float32(0.0))

    t = (
        np.float32(0.48)
        - dorsal * (np.float32(0.22) + np.float32(0.20) * center_x)
        - low_leg * np.float32(0.32)
        - face_dark * np.float32(0.22)
        + flank_band * np.float32(0.28)
        + cheek_warm
        + (mottle - np.float32(0.5)) * np.float32(0.56)
    )
    t = np.clip(t, np.float32(0.0), np.float32(1.0))

    boar_stops = [
        "#251c17",  # lifted rich dark soot-umber (keeps voxel steps readable!)
        "#38281e",  # deep umber
        "#523724",  # dark chestnut-umber
        "#734c2f",  # rich russet-umber
        "#94643c",  # warm russet
        "#b57f4d",  # golden-chestnut highlight
        "#ca9660",  # sunlit tuft tip
    ]
    painted = palette_lookup(t, boar_stops)
    c.rgb[fur_mask] = painted[fur_mask]

    # Weathered cream-ivory tusks
    tusk_mask = c.occ & (c.part == 6)
    tusk_t = np.clip(
        (np.abs(X) - np.float32(5.5)) * np.float32(1.0 / 6.5)
        + (Z - np.float32(22.0)) * np.float32(1.0 / 16.0)
        + (mottle - np.float32(0.5)) * np.float32(0.14),
        0.0, 1.0,
    )
    tusk_stops = ["#968568", "#cfc2a4", "#eae0c8", "#f7f2e3"]
    c.rgb[tusk_mask] = palette_lookup(tusk_t[tusk_mask], tusk_stops)

    protect = (c.mat == MAT_GLOW_EYE) | (c.part == 6) | (c.part == 4) | (c.part == 5) | (c.part == 7)
    c.clean(protect_mask=protect, passes=1)

    bake_animal_tactile_shading(
        c,
        ao_radius=5,
        pocket_strength=0.26,
        underside_strength=0.13,
        top_lift=0.10,
        crevice_warmth=(0.76, 0.88, 1.02),
    )
    return c
