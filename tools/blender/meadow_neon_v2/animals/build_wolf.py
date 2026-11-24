"""Timber Wolf — Fresh Tier 1 A 2.0 Tactile Voxel Model (Meadow Neon V2 — Polish Pass).

Target world scale (at VOX_SIZE = 0.0125u):
  - Shoulder height: ~0.85u (~68v), rising to ~1.05u (~84v) at dense shaggy hackle crest/ears
  - Nose-to-tail length: ~1.42u (~114v)

Refinements from visual comparison against meadow_animals_reference.jpg:
  - Dense, chunky, layered stepped voxel hackle mane (no thin porcupine gaps!)
  - Bright pale-cream & silver-ash facial markings framing fierce amber eyes & dark mask
  - Fuller, larger wolf head with prominent cheek ruffs, snarling open jaw, fangs & upright ears
  - Organic mottled transition from dark flanks into pale-cream chest, belly & lower legs/paws
  - Fuller mid-back, muscular loins & thicker bushy layered tail
"""

from __future__ import annotations

import numpy as np

from .voxel_sculpt import (
    VoxelCanvas,
    MAT_FUR,
    MAT_BRISTLE,
    MAT_HORN,
    MAT_NOSE,
    MAT_FLESH,
    MAT_GLOW_EYE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_box,
    sd_rounded_box,
    fbm_fur_noise,
    value_noise_3d,
    palette_lookup,
    add_tapered_limb,
    add_curved_spike,
    add_stepped_fur_shell,
    add_paw_or_hoof,
    bake_animal_tactile_shading,
)


def build_wolf() -> VoxelCanvas:
    # Span X:[-28, 28], Y:[-62, 64], Z:[0, 92]
    c = VoxelCanvas.from_bounds(-28.0, 28.0, -62.0, 64.0, 0.0, 92.0)

    col_base = hex_to_lin("#60646b")
    col_cream = hex_to_lin("#e2ddd1")
    col_dark = hex_to_lin("#292d34")
    col_claw = hex_to_lin("#262422")
    col_fang = hex_to_lin("#f5f1e8")
    col_mouth_dark = hex_to_lin("#211114")
    col_tongue = hex_to_lin("#962e34")
    col_eye = hex_to_lin("#f6ad22") * np.float32(1.25)

    # -------------------------------------------------------------------------
    # 1. Core Torso, Massive Shaggy Shoulder Mantle, Fuller Loins & Thick Neck
    # -------------------------------------------------------------------------
    def wolf_torso_sdf(x, y, z):
        # Broad deep muscular chest
        chest = sd_rotated_ellipsoid(x, y, z, 0.0, -16.0, 49.0, 12.8, 17.5, 15.2, rot=(-10.0, 0.0, 0.0))
        # Tall dense shoulder/hackle mantle base (supports chunky layered fur plates!)
        mantle = sd_rotated_ellipsoid(x, y, z, 0.0, -16.5, 62.5, 11.4, 16.5, 12.2, rot=(-16.0, 0.0, 0.0))
        # Solid muscular mid-back & ribcage (smooth transition behind shoulders)
        mid = sd_elliptic_capsule(x, y, z, 0.0, -10.0, 52.0, 0.0, 16.0, 50.0, 11.4, 13.5, 9.6, 11.2)
        # Muscular haunches / pelvis
        hips = sd_rotated_ellipsoid(x, y, z, 0.0, 22.5, 49.0, 11.4, 15.0, 12.2, rot=(8.0, 0.0, 0.0))
        # Thick powerful neck rising into tall ruff and sloping forward to snarling head
        neck = sd_elliptic_capsule(x, y, z, 0.0, -18.0, 57.5, 0.0, -35.0, 56.5, 11.8, 14.5, 9.4, 10.6)
        ruff = sd_rotated_ellipsoid(x, y, z, 0.0, -25.0, 59.5, 13.2, 13.0, 14.0, rot=(16.0, 0.0, 0.0))

        d = smin(chest, mantle, k=5.0)
        d = smin(d, mid, k=5.0)
        d = smin(d, hips, k=5.0)
        d = smin(d, neck, k=5.0)
        d = smin(d, ruff, k=4.5)

        # Clean athletic abdominal tuck-up under waist (not overly thin)
        tuck = sd_ellipsoid(x, y, z, 0.0, 9.0, 28.5, 13.5, 12.5, 9.5)
        d = smax(d, -tuck, k=3.0)
        return d

    add_stepped_fur_shell(
        c, wolf_torso_sdf,
        bounds=(-22.0, 22.0, -42.0, 40.0, 28.0, 80.0),
        color=col_base, mat=MAT_FUR, part=1,
        tuft_amp=2.0, tuft_scale=(2.8, 5.2, 2.8),
        ridge_amp=0.9, ridge_freq=0.38, seed=101,
    )

    # -------------------------------------------------------------------------
    # 2. Sturdy Planted Canine Legs & Wide Pale 3-Toe Paws
    # -------------------------------------------------------------------------
    front_legs = [
        ( 1, -15.5, -26.5),  # anatomical left (+X) slightly forward
        (-1, -13.5, -20.5),  # anatomical right (-X) planted back
    ]
    for sx, y_sh, y_paw in front_legs:
        pts = [
            (sx * 9.8,  y_sh + 1.0,  50.0),
            (sx * 10.8, y_sh + 4.5,  35.0),  # muscular elbow
            (sx * 10.2, y_paw + 5.0, 21.0),  # forearm
            (sx * 9.8,  y_paw + 2.5, 10.5),  # wrist
            (sx * 9.8,  y_paw + 0.5,  3.5),  # ankle into wide paw
        ]
        rads = [6.6, 5.4, 4.4, 3.8, 4.0]
        add_tapered_limb(c, pts, rads, col_base, mat=MAT_FUR, part=2, joint_bulge=0.75, rough_amp=0.85, rough_seed=20 + sx)
        for dz in (0.0, -5.5):
            add_curved_spike(
                c,
                (sx * 10.4, y_sh + 5.5, 35.5 + dz),
                (sx * 11.0, y_sh + 10.5, 32.5 + dz),
                (sx * 10.4, y_sh + 14.5, 27.5 + dz),
                2.8, 2.2, 0.85, col_base, mat=MAT_BRISTLE, part=2,
            )
        add_paw_or_hoof(c, sx * 9.8, y_paw - 1.2, width=4.9, length=6.3, height=4.8,
                        color=col_cream, claw_color=col_claw, kind="paw", mat=MAT_FUR, part=3)

    hind_legs = [
        ( 1, 22.5, 25.0),
        (-1, 23.5, 30.5),
    ]
    for sx, y_hip, y_paw in hind_legs:
        pts = [
            (sx * 9.8,  y_hip,        49.0),
            (sx * 10.8, y_hip - 5.0,  34.5),  # muscular stifle
            (sx * 10.0, y_paw + 7.5,  20.5),  # crisp angular hock
            (sx * 9.4,  y_paw + 2.5,  10.5),  # sturdy lower leg
            (sx * 9.4,  y_paw + 0.5,   3.5),
        ]
        rads = [7.8, 6.0, 4.3, 3.6, 3.9]
        add_tapered_limb(c, pts, rads, col_base, mat=MAT_FUR, part=2, joint_bulge=0.8, rough_amp=0.9, rough_seed=30 + sx)
        add_curved_spike(
            c,
            (sx * 10.6, y_hip + 5.5, 40.5),
            (sx * 11.2, y_hip + 11.5, 36.5),
            (sx * 10.4, y_hip + 15.0, 30.5),
            3.4, 2.5, 0.9, col_base, mat=MAT_BRISTLE, part=2,
        )
        add_paw_or_hoof(c, sx * 9.4, y_paw - 1.2, width=4.8, length=6.1, height=4.6,
                        color=col_cream, claw_color=col_claw, kind="paw", mat=MAT_FUR, part=3)

    # -------------------------------------------------------------------------
    # 3. Dense, Chunky Layered Neck & Shoulder Hackle Mane (NO thin quills!)
    # -------------------------------------------------------------------------
    hackle_rows = [
        # (y_root, z_root, dy_tip, dz_tip, r0, r1, spread_xs) — brick-staggered for organic shaggy fur!
        (-32.0, 65.0,  8.0,  8.5, 3.8, 2.8, [0.0, -5.0, 5.0, -9.0, 9.0]),
        (-27.0, 67.5, 10.5, 11.5, 4.3, 3.2, [-2.5, 2.5, -7.2, 7.2, -10.5, 10.5]),
        (-21.5, 69.5, 12.0, 12.5, 4.6, 3.4, [0.0, -5.2, 5.2, -9.8, 9.8]),
        (-15.5, 69.0, 12.5, 12.0, 4.5, 3.3, [-2.8, 2.8, -7.6, 7.6, -11.0, 11.0]),
        ( -9.5, 67.0, 12.0, 10.0, 4.2, 3.1, [0.0, -5.0, 5.0, -9.8, 9.8]),
        ( -3.0, 64.0, 11.0,  8.0, 3.9, 2.8, [-2.5, 2.5, -7.2, 7.2, -10.2, 10.2]),
        (  3.5, 61.0, 10.0,  6.2, 3.6, 2.5, [0.0, -4.5, 4.5, -8.5, 8.5]),
        ( 10.5, 58.5,  9.0,  4.8, 3.3, 2.3, [-2.2, 2.2, -6.2, 6.2]),
        ( 18.0, 57.0,  8.5,  3.8, 3.0, 2.1, [0.0, -4.0, 4.0]),
    ]
    for ri, (yr, zr, dyt, dzt, r0, r1, xs) in enumerate(hackle_rows):
        for xi, x_off in enumerate(xs):
            side_drop = abs(x_off) * 0.52
            out_flare = np.sign(x_off) * (2.2 + 0.14 * abs(x_off))
            jy = ((ri * 7 + xi * 13) % 5 - 2) * 0.5
            p0 = (x_off, yr + jy, zr - side_drop)
            p1 = (x_off + out_flare * 0.5, yr + dyt * 0.55 + jy, zr - side_drop + dzt * 0.68)
            p2 = (x_off + out_flare, yr + dyt + jy, zr - side_drop + dzt)
            add_curved_spike(
                c, p0, p1, p2,
                r0=r0, r1=r1, r2=1.0,
                color=col_base, mat=MAT_BRISTLE, part=4,
                rx_ratio=0.92, tip_sharp=1.05,
            )

    # Shaggy side-shoulder & flank overlapping fur clumps
    for sx in (-1.0, 1.0):
        for yr, zr, dzt in [
            (-29.0, 54.0, -6.5),
            (-23.0, 49.0, -7.5),
            (-16.0, 46.0, -7.0),
            ( -8.0, 46.0, -6.0),
            (  0.0, 45.0, -5.5),
            (  9.0, 45.0, -5.0),
            ( 18.0, 46.0, -5.5),
        ]:
            x0 = sx * (11.4 if yr < -8 else 10.2)
            add_curved_spike(
                c,
                (x0, yr, zr),
                (x0 + sx * 2.2, yr + 5.2, zr + dzt * 0.55),
                (x0 + sx * 2.8, yr + 10.0, zr + dzt),
                r0=3.2, r1=2.4, r2=0.9,
                color=col_base, mat=MAT_BRISTLE, part=4,
                rx_ratio=0.88,
            )

    # Front chest thick cream-white hanging mane ruff
    for x_off in (-5.5, 0.0, 5.5):
        add_curved_spike(
            c,
            (x_off, -28.0, 46.5),
            (x_off * 1.1, -30.5, 39.0),
            (x_off * 1.15, -27.5, 32.0),
            r0=3.8, r1=2.9, r2=1.0,
            color=col_cream, mat=MAT_BRISTLE, part=4,
        )

    # -------------------------------------------------------------------------
    # 4. Larger, Fiercer Snarling Wolf Head, Pale Muzzle/Brows, Fangs & Ears
    # -------------------------------------------------------------------------
    sl_h, xh, yh, zh = c.bbox_slice(-20.0, 20.0, -60.0, -26.0, 38.0, 84.0)
    # Fuller muscular wolf cranium
    skull = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -37.5, 58.8, 9.6, 10.2, 8.4, rot=(10.0, 0.0, 0.0))
    # Prominent furrowed brow ridges
    brow_l = sd_rotated_ellipsoid(xh, yh, zh,  4.8, -43.5, 62.6, 4.0, 4.2, 2.5, rot=(-10.0, -14.0, -12.0))
    brow_r = sd_rotated_ellipsoid(xh, yh, zh, -4.8, -43.5, 62.6, 4.0, 4.2, 2.5, rot=(-10.0,  14.0,  12.0))
    # Bold tapered upper snout / muzzle
    snout = sd_elliptic_capsule(xh, yh, zh, 0.0, -42.5, 55.8, 0.0, -55.2, 53.4, 6.0, 5.2, 3.4, 3.2)
    lip_l = sd_ellipsoid(xh, yh, zh,  3.1, -50.2, 53.2, 2.2, 4.5, 2.0)
    lip_r = sd_ellipsoid(xh, yh, zh, -3.1, -50.2, 53.2, 2.2, 4.5, 2.0)

    head_d = smin(skull, smin(brow_l, brow_r, k=1.2), k=2.2)
    head_d = smin(head_d, snout, k=2.4)
    head_d = smin(head_d, smin(lip_l, lip_r, k=1.0), k=1.2)

    sock_l = sd_sphere(xh, yh, zh,  5.6, -44.6, 59.8, 2.5)
    sock_r = sd_sphere(xh, yh, zh, -5.6, -44.6, 59.8, 2.5)
    head_d = smax(head_d, -np.minimum(sock_l, sock_r), k=0.6)

    mouth_cut = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -49.0, 49.4, 4.2, 7.6, 3.1, rot=(-12.0, 0.0, 0.0))
    head_d = smax(head_d, -mouth_cut, k=0.4)

    c.fill_mask(sl_h, head_d <= 0.0, color=col_base, mat=MAT_FUR, part=5)

    # Dropped snarling lower jaw
    jaw = sd_elliptic_capsule(xh, yh, zh, 0.0, -40.5, 50.4, 0.0, -53.2, 45.4, 4.9, 2.6, 2.7, 1.9)
    c.fill_mask(sl_h, jaw <= 0.0, color=col_cream, mat=MAT_FUR, part=5)

    # Dark inner mouth & crimson tongue
    inner_m = sd_rotated_ellipsoid(xh, yh, zh, 0.0, -45.8, 49.8, 3.2, 5.8, 2.3, rot=(-12.0, 0.0, 0.0))
    c.fill_mask(sl_h, inner_m <= 0.0, color=col_mouth_dark, mat=MAT_FLESH, part=5)
    tongue = sd_elliptic_capsule(xh, yh, zh, 0.0, -44.5, 48.6, 0.0, -51.8, 46.4, 2.4, 1.2, 1.6, 0.9)
    c.fill_mask(sl_h, tongue <= 0.0, color=col_tongue, mat=MAT_FLESH, part=5)

    # Crisp pale voxel fangs
    for sx in (-1.0, 1.0):
        uf = sd_tapered_capsule(xh, yh, zh, sx * 2.7, -51.8, 52.0, sx * 2.7, -52.3, 48.5, 1.0, 0.48)
        c.fill_mask(sl_h, uf <= 0.0, color=col_fang, mat=MAT_HORN, part=5)
        lf = sd_tapered_capsule(xh, yh, zh, sx * 2.2, -51.0, 46.4, sx * 2.3, -51.4, 48.9, 0.9, 0.45)
        c.fill_mask(sl_h, lf <= 0.0, color=col_fang, mat=MAT_HORN, part=5)
        bt = sd_box(xh, yh, zh, sx * 3.4, -48.0, 51.0, 0.7, 2.2, 0.8)
        c.fill_mask(sl_h, bt <= 0.0, color=col_fang, mat=MAT_HORN, part=5)

    # Crisp dark nose pad
    nose = sd_rounded_box(xh, yh, zh, 0.0, -55.8, 53.6, 2.5, 1.7, 2.0, r=0.6)
    c.fill_mask(sl_h, nose <= 0.0, color=hex_to_lin("#17181c"), mat=MAT_NOSE, part=5)

    # Piercing amber eyes recessed in crisp dark eye mask
    for sx in (-1.0, 1.0):
        rim = sd_sphere(xh, yh, zh, sx * 5.4, -44.2, 59.8, 2.0)
        c.fill_mask(sl_h, rim <= 0.0, color=hex_to_lin("#16181c"), mat=MAT_NOSE, part=5)
        eye = sd_sphere(xh, yh, zh, sx * 5.7, -45.0, 59.8, 1.35)
        c.fill_mask(sl_h, eye <= 0.0, color=col_eye, mat=MAT_GLOW_EYE, part=5)

    # Wide flared shaggy cheek ruffs framing the wolf's face (cream-white lower cheeks!)
    for sx in (-1.0, 1.0):
        for dz, dy in ((0.0, 0.0), (-3.8, 1.5), (3.4, 1.2)):
            add_curved_spike(
                c,
                (sx * 7.8, -38.0 + dy, 55.2 + dz),
                (sx * 12.4, -34.2 + dy, 53.8 + dz),
                (sx * 15.0, -30.2 + dy, 51.8 + dz),
                r0=3.1, r1=2.3, r2=0.85,
                color=col_cream if dz <= 0 else col_base, mat=MAT_BRISTLE, part=5,
            )

    # Pointed triangular upright wolf ears (crisp dark outer, warm cream inner)
    for sx in (-1.0, 1.0):
        add_curved_spike(
            c,
            (sx * 6.4, -35.0, 64.5),
            (sx * 8.2, -34.5, 72.0),
            (sx * 9.0, -33.5, 78.8),
            r0=4.0, r1=2.7, r2=0.8,
            color=col_dark, mat=MAT_FUR, part=5,
            rx_ratio=0.68, tip_sharp=1.1,
        )

    # -------------------------------------------------------------------------
    # 5. Thick, Full Bushy Layered Wolf Tail
    # -------------------------------------------------------------------------
    tail_pts = [
        (0.0, 32.5, 51.0),
        (0.0, 41.5, 45.5),
        (0.0, 49.0, 35.5),
        (0.0, 54.5, 26.5),
        (0.0, 58.0, 20.5),
    ]
    tail_rads = [5.8, 7.2, 6.8, 5.4, 2.8]
    add_tapered_limb(c, tail_pts, tail_rads, col_base, mat=MAT_BRISTLE, part=6, rough_amp=1.4, rough_seed=77)
    for ti in range(len(tail_pts) - 1):
        ax, ay, az = tail_pts[ti]
        bx, by, bz = tail_pts[ti + 1]
        mx, my, mz = (ax + bx) * 0.5, (ay + by) * 0.5, (az + bz) * 0.5
        for sx in (-1.0, 0.0, 1.0):
            add_curved_spike(
                c,
                (mx + sx * 2.8, my, mz),
                (mx + sx * 4.8, my + 4.8, mz - 4.0),
                (mx + sx * 5.5, my + 8.5, mz - 7.5),
                r0=3.1, r1=2.4, r2=0.9,
                color=col_base, mat=MAT_BRISTLE, part=6,
                rx_ratio=0.88,
            )

    # -------------------------------------------------------------------------
    # 6. High-Contrast Reference-Matched Timber Wolf Coat & Facial Markings
    # -------------------------------------------------------------------------
    X, Y, Z = c.coords()
    fur_mask = c.occ & ((c.mat == MAT_FUR) | (c.mat == MAT_BRISTLE))

    n_macro = fbm_fur_noise(X, Y - np.float32(0.4) * Z, Z, scale=(4.5, 8.2, 4.5), seed=404)
    n_micro = value_noise_3d(X, Y, Z, scale=(2.3, 3.6, 2.3), seed=505)
    mottle = np.clip(n_macro * np.float32(0.72) + n_micro * np.float32(0.28), 0.0, 1.0)

    # Dorsal mantle & hackles: mottled charcoal/slate/warm ash-taupe (not flat black!)
    back_z = np.where(Y < -5.0, np.float32(64.0), np.float32(57.0))
    dorsal = np.clip((Z - (back_z - np.float32(14.0))) * np.float32(1.0 / 24.0), 0.0, 1.0)
    center_x = np.clip(np.float32(1.0) - np.abs(X) * np.float32(1.0 / 14.0), 0.0, 1.0)

    # Organic mottled light transition up the legs (not sharp white socks!)
    leg_noise = (mottle - np.float32(0.5)) * np.float32(9.0)
    low_leg = np.clip((np.float32(28.0) + leg_noise - Z) * np.float32(1.0 / 18.0), 0.0, 1.0)

    # Belly & chest bright cream-ash
    under_belly = np.clip((np.float32(43.0) - Z) * np.float32(1.0 / 12.0), 0.0, 1.0) * np.where((Y > -32.0) & (Y < 28.0), 1.0, 0.0)
    front_chest = np.clip((-Y - np.float32(20.0)) * np.float32(1.0 / 12.0), 0.0, 1.0) * np.clip((np.float32(55.0) - Z) * np.float32(1.0 / 16.0), 0.0, 1.0)

    # Tail: mottled silver-ash with dark charcoal tip and pale cream underside
    tail_dark = np.where(Y > 44.0, np.clip((Y - np.float32(44.0)) * np.float32(1.0 / 15.0), 0.0, 1.0), 0.0)
    tail_under = np.where((Y > 33.0) & (Z < 38.0), np.float32(0.26), np.float32(0.0))

    # Reference Wolf FACE markings:
    # - Pale cream-white lower muzzle, cheeks, upper lips & eyebrow spots
    # - Silver-grey snout bridge & forehead center
    # - Dark charcoal mask ONLY on crown, ear backs & eye-border bands
    lower_face = np.where(Y < -34.0, np.clip((np.float32(57.5) - Z) * np.float32(1.0 / 6.5), 0.0, 1.0), 0.0)
    brow_accent = np.where(
        (Y < -39.0) & (Y > -47.0) & (Z > 60.5) & (Z < 64.5) & (np.abs(X) > 2.0) & (np.abs(X) < 7.0),
        np.float32(0.36), np.float32(0.0),
    )
    cheek_light = np.where((Y < -30.0) & (Y > -46.0) & (np.abs(X) > 6.0) & (Z < 58.0), np.float32(0.34), np.float32(0.0))
    ear_dark = np.where((Y < -30.0) & (Z > 66.0), np.float32(0.40), np.float32(0.0))
    eye_band = np.where(
        (Y < -40.0) & (Y > -48.0) & (Z > 57.2) & (Z < 61.5) & (np.abs(X) > 3.2),
        np.float32(0.32), np.float32(0.0),
    )

    # Tone t in [0, 1]: lifted dark floor so charcoal-slate cubic planes stay rich & readable!
    t = (
        np.float32(0.48)
        - dorsal * (np.float32(0.26) + np.float32(0.16) * center_x)
        - tail_dark * np.float32(0.28)
        - ear_dark
        - eye_band
        + tail_under
        + low_leg * np.float32(0.40)
        + under_belly * np.float32(0.36)
        + front_chest * np.float32(0.34)
        + lower_face * np.float32(0.46)
        + brow_accent
        + cheek_light
        + (mottle - np.float32(0.5)) * np.float32(0.64)
    )
    t = np.clip(t, np.float32(0.0), np.float32(1.0))

    wolf_stops = [
        "#24282f",  # lifted dark charcoal (catches voxel plane lighting!)
        "#373c45",  # dark slate-grey
        "#555a63",  # medium wolf slate
        "#7c7c7b",  # cool ash-grey
        "#a49d92",  # warm ash-taupe
        "#cac3b7",  # pale silver-cream
        "#e6e1d6",  # bright cream-white
    ]
    painted = palette_lookup(t, wolf_stops)
    c.rgb[fur_mask] = painted[fur_mask]

    # Inner ear subtle pale-ash front cup (keeping crisp dark ear rim & tip!)
    inner_ear = fur_mask & (Y < -35.2) & (Y > -38.8) & (Z > 66.0) & (Z < 74.0) & (np.abs(X) > 5.2) & (np.abs(X) < 8.5)
    c.rgb[inner_ear] = hex_to_lin("#9f988c")

    # Crisp dark-charcoal stripe along very top of snout bridge
    snout_top = fur_mask & (Y < -44.5) & (Z > 55.2) & (np.abs(X) < 2.6)
    c.rgb[snout_top] *= np.float32(0.68)

    # Bright cream paws with slight subtle mottling
    paw_mask = c.occ & (c.part == 3) & (c.mat == MAT_FUR)
    t_paw = np.clip(np.float32(0.78) + (mottle - np.float32(0.5)) * np.float32(0.24), 0.58, 1.0)
    c.rgb[paw_mask] = palette_lookup(t_paw[paw_mask], wolf_stops)

    protect = (c.mat == MAT_GLOW_EYE) | (c.mat == MAT_HORN) | (c.part == 4) | (c.part == 5) | (c.part == 6)
    c.clean(protect_mask=protect, passes=1)

    bake_animal_tactile_shading(
        c,
        ao_radius=5,
        pocket_strength=0.26,
        underside_strength=0.12,
        top_lift=0.10,
        crevice_warmth=(0.82, 0.88, 0.96),
    )
    return c
