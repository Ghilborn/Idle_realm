"""Meadow Cemetery Undead — Crypt Zombie Voxel Builder (Pass 2 Polished).

Target World Scale: ~1.62u slightly hunched forward (~135v @ 0.012u/vox = 1.62u):
    - Gaunt decaying corpse with pale grey-green/ash necrotic flesh & subtle dried-blood grime
    - Exposed yellowed ivory ribs on sunken torso, protruding spine on back, & rotting bone patches on limbs
    - Gaping jaw with crisp jagged teeth & hollow sunken dark eye sockets
    - Organic tattered oatmeal-linen burial shirt strips & frayed brown-crimson loincloth held by cracked belt
    - Bare gnarled rotting feet grounded at Z = 0 & outstretched shambling clawing hands
"""

from __future__ import annotations

import math
import numpy as np

from meadow_undead.humanoids.undead_common import (
    VoxelCanvas,
    VOX_SIZE,
    MAT_BONE,
    MAT_FLESH,
    MAT_IRON,
    MAT_LEATHER,
    MAT_RAG,
    MAT_DARK_VOID,
    BONE_PAL,
    BONE_DARK_PAL,
    IRON_PAL,
    LEATHER_PAL,
    ZOMBIE_FLESH_PAL,
    ZOMBIE_BLOOD_PAL,
    ZOMBIE_LINEN_PAL,
    ZOMBIE_LOIN_PAL,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_box,
    sd_rounded_box,
    value_noise_3d,
    mottled_fill,
    add_bone_segment,
    add_curved_rib,
    add_skull,
    add_tattered_flap,
    add_bony_hand,
    add_skeletal_foot,
    bake_undead_tactile_shading,
)


def _add_rotting_limb(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    ra: float,
    rb: float,
    expose_bone: bool = False,
    blood_patch: bool = True,
    part: int = 7,
    seed: int = 900,
):
    """Build a gaunt decaying corpse limb with necrotic mottling, optional exposed bone wound & subtle blood."""
    rmax = max(ra, rb) + 3.0
    lo = np.minimum(a, b) - rmax
    hi = np.maximum(a, b) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    ax, ay, az = a
    bx, by, bz = b
    d_limb = sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, ra, rb)
    n_rot = value_noise_3d(x, y, z, scale=(2.8, 2.8, 3.8), seed=seed) - np.float32(0.5)
    d_flesh = d_limb + n_rot * np.float32(1.0)

    flesh_m = d_flesh <= np.float32(0.0)
    if expose_bone:
        mx, my, mz = (ax + bx) * 0.5, (ay + by) * 0.5, (az + bz) * 0.5
        wound = sd_ellipsoid(x, y, z, mx, my - ra * 0.55, mz, ra * 0.90, ra * 0.85, max(5.2, abs(bz - az) * 0.28))
        d_bone = sd_tapered_capsule(x, y, z, ax, ay, az, bx, by, bz, ra * 0.56, rb * 0.56)
        flesh_cut = flesh_m & (wound > np.float32(0.0))
        bone_m = (d_bone <= np.float32(0.0)) & (wound <= np.float32(1.2))
        blood_rim = flesh_cut & (wound <= np.float32(1.35))

        mottled_fill(canvas, sl, x, y, z, flesh_cut, ZOMBIE_FLESH_PAL, mat=MAT_FLESH, part=part, scale=(3.0, 3.0, 4.0), seed=seed)
        mottled_fill(canvas, sl, x, y, z, bone_m, BONE_PAL, mat=MAT_BONE, part=part, scale=(2.6, 2.6, 3.6), seed=seed + 5)
        mottled_fill(canvas, sl, x, y, z, blood_rim, ZOMBIE_BLOOD_PAL, mat=MAT_FLESH, part=part, scale=(2.2, 2.2, 2.2), seed=seed + 9)
    else:
        mottled_fill(canvas, sl, x, y, z, flesh_m, ZOMBIE_FLESH_PAL, mat=MAT_FLESH, part=part, scale=(3.0, 3.0, 4.0), seed=seed)
        if blood_patch:
            n_b = value_noise_3d(x, y, z, scale=(3.0, 3.0, 3.0), seed=seed + 23)
            bm = flesh_m & (n_b < np.float32(0.16))
            mottled_fill(canvas, sl, x, y, z, bm, ZOMBIE_BLOOD_PAL, mat=MAT_FLESH, part=part, scale=(2.5, 2.5, 2.5), seed=seed + 29)


def build_zombie() -> VoxelCanvas:
    """Build Tier 1 Crypt Zombie (~1.62u tall hunched forward, shambling outstretched clawing pose)."""
    canvas = VoxelCanvas(nx=136, ny=136, nz=160)

    # --- 1. Shambling Bare Rotting Feet & Gaunt Legs (grounded at Z = 0) ---
    r_ankle = (-9.5,   4.8,  4.2)
    l_ankle = ( 9.5,  -6.2,  4.2)
    r_knee  = (-10.2, -2.5, 32.5)
    l_knee  = (  9.6, -10.5, 31.0)
    r_hip   = ( -8.2,  1.2, 64.0)
    l_hip   = (  8.2,  0.4, 64.0)

    add_skeletal_foot(canvas, r_ankle, yaw_deg=-14.0, pal=ZOMBIE_FLESH_PAL, mat=MAT_FLESH, part=9, seed=901)
    add_skeletal_foot(canvas, l_ankle, yaw_deg= 10.0, pal=ZOMBIE_FLESH_PAL, mat=MAT_FLESH, part=9, seed=902)
    for ax, ay in ((r_ankle[0], r_ankle[1]), (l_ankle[0], l_ankle[1])):
        sl, x, y, z = canvas.bbox_slice(ax - 6, ax + 6, ay - 10, ay + 4, 0, 4)
        if sl is not None:
            toe_stain = canvas.occ[sl] & (y < ay - 5.0) & (z <= 2.2)
            mottled_fill(canvas, sl, x, y, z, toe_stain, ZOMBIE_BLOOD_PAL, mat=MAT_FLESH, part=9, seed=905)

    # Gaunt rotting shins (right shin has exposed tibia bone wound!) & thighs
    _add_rotting_limb(canvas, r_ankle, r_knee, ra=2.7, rb=3.6, expose_bone=True,  part=7, seed=910)
    _add_rotting_limb(canvas, l_ankle, l_knee, ra=2.8, rb=3.7, expose_bone=False, part=7, seed=911)
    _add_rotting_limb(canvas, r_knee,  r_hip,  ra=3.8, rb=4.6, expose_bone=False, part=7, seed=912)
    _add_rotting_limb(canvas, l_knee,  l_hip,  ra=3.8, rb=4.6, expose_bone=True,  part=7, seed=913)

    # Exposed bony kneecap on left knee + tattered calf rag wrap on left shin
    sl, x, y, z = canvas.bbox_slice(5, 14, -15, -6, 27, 35)
    if sl is not None:
        mottled_fill(canvas, sl, x, y, z, sd_ellipsoid(x, y, z, l_knee[0], l_knee[1] - 2.4, l_knee[2], 2.2, 1.5, 2.3) <= 0.0, BONE_PAL, mat=MAT_BONE, part=7, seed=915)
    add_tattered_flap(canvas, (l_ankle[0] + 0.5, l_ankle[1] - 3.0, 21.5), 3.8, 4.6, 14.0, 1.7, tilt_y=-1.2, tilt_x=0.8, pal=ZOMBIE_LINEN_PAL, part=20, seed=918)
    add_tattered_flap(canvas, (l_ankle[0] + 0.5, l_ankle[1] + 3.0, 21.5), 3.8, 4.6, 13.5, 1.7, tilt_y= 1.2, tilt_x=0.5, pal=ZOMBIE_LINEN_PAL, part=20, seed=919)

    # --- 2. Hunched Gaunt Decaying Torso + Exposed Ribs & Protruding Spine (Z = 62..114) ---
    sl, x, y, z = canvas.bbox_slice(-18, 18, -18, 14, 60, 116)
    if sl is not None:
        d_hips  = sd_ellipsoid(x, y, z, 0.0,  0.8,  68.5, 10.6, 7.5, 8.2)
        d_belly = sd_tapered_capsule(x, y, z, 0.0,  0.0, 71.0, 0.0, -4.2, 92.0, 8.4, 10.2)
        d_chest = sd_ellipsoid(x, y, z, 0.0, -5.2, 102.0, 12.8, 9.2, 11.0)
        d_hunch = sd_ellipsoid(x, y, z, 0.0,  0.5, 105.0, 10.5, 7.4, 9.5)
        d_torso = smin(smin(d_hips, d_belly, k=2.2), smin(d_chest, d_hunch, k=2.5), k=2.2)

        # Emaciated hollow abdomen
        d_gut_cut = sd_ellipsoid(x, y, z, 0.0, -10.5, 81.0, 6.8, 4.8, 7.6)
        d_torso = smax(d_torso, -d_gut_cut, k=1.5)

        n_t = value_noise_3d(x, y, z, scale=(3.2, 3.2, 4.0), seed=920) - np.float32(0.5)
        d_torso = d_torso + n_t * np.float32(1.0)

        # Focused lower-chest & flank wounds exposing crisp curved ivory ribs (NO huge flat upper-chest red slab!)
        d_rib_wound = sd_ellipsoid(x, y, z,  4.8, -11.8, 92.5, 5.8, 4.6, 7.2)
        d_rib_wound2 = sd_ellipsoid(x, y, z, -5.5, -11.4, 89.0, 4.0, 3.8, 5.0)
        wounds = np.minimum(d_rib_wound, d_rib_wound2)

        torso_m = (d_torso <= 0.0) & (wounds > 0.0)
        cavity_m = (d_torso <= 0.0) & (wounds <= 0.0) & (wounds >= -2.8)
        blood_rim = torso_m & (wounds <= 1.35)

        mottled_fill(canvas, sl, x, y, z, torso_m, ZOMBIE_FLESH_PAL, mat=MAT_FLESH, part=1, scale=(3.2, 3.2, 4.2), seed=921)
        canvas.fill_mask(sl, cavity_m, color=hex_to_lin("#19090a"), mat=MAT_DARK_VOID, part=1)
        mottled_fill(canvas, sl, x, y, z, blood_rim, ZOMBIE_BLOOD_PAL, mat=MAT_FLESH, part=1, scale=(2.2, 2.2, 2.2), seed=922)

    # Crisp exposed yellowed-ivory ribs spanning across the carved dark rib wounds!
    for r_i, (zr, xw, side_r) in enumerate([
        ( 97.5, 12.2,  1),
        ( 93.5, 12.5,  1),
        ( 89.5, 11.8,  1),
        ( 85.8, 10.6,  1),
        ( 91.5, 11.6, -1),
        ( 87.5, 10.8, -1),
    ]):
        add_curved_rib(canvas, zr + 1.5, zr, y_back=1.5, y_front=-12.2, x_width=xw, radius=1.18, side=side_r, pal=BONE_PAL, part=3, seed=930 + r_i, front_gap=1.4)

    # Protruding bony spine vertebrae erupting along hunched upper back (+Y)
    for idx, vz in enumerate(range(73, 115, 4)):
        t = (vz - 73.0) / 41.0
        vy = 5.6 + 2.8 * math.sin(t * math.pi) - t * 4.4
        sl, x, y, z = canvas.bbox_slice(-5, 5, vy - 2, vy + 5, vz - 3, vz + 3)
        if sl is None:
            continue
        spur = sd_tapered_capsule(x, y, z, 0.0, vy - 0.5, vz, 0.0, vy + 3.2, vz - 0.8, 1.35, 0.85) <= 0.0
        mottled_fill(canvas, sl, x, y, z, spur, BONE_PAL, mat=MAT_BONE, part=3, seed=940 + idx)
        seam = (sd_ellipsoid(x, y, z, 0.0, vy + 0.3, vz, 2.4, 1.4, 1.6) <= 0.0) & (~spur) & canvas.occ[sl]
        mottled_fill(canvas, sl, x, y, z, seam, ZOMBIE_BLOOD_PAL, mat=MAT_FLESH, part=1, seed=945 + idx)

    # --- 3. Organic Tattered Oatmeal-Linen Burial Shirt (Vertical Ragged Strips, NO Boxy Block!) ---
    sl, x, y, z = canvas.bbox_slice(-21, 21, -18, 14, 78, 116)
    if sl is not None:
        d_sh_chest = sd_ellipsoid(x, y, z, 0.0, -5.0, 102.5, 14.4, 10.4, 12.2)
        d_sh_back  = sd_ellipsoid(x, y, z, 0.0,  0.5, 104.0, 12.0,  8.4, 10.8)
        d_sh_out   = smin(d_sh_chest, d_sh_back, k=2.2)
        d_sh_in    = smin(
            sd_ellipsoid(x, y, z, 0.0, -5.0, 102.5, 12.8, 8.8, 10.6),
            sd_ellipsoid(x, y, z, 0.0,  0.5, 104.0, 10.4, 6.8,  9.2),
            k=2.0,
        )
        n_sh = value_noise_3d(x, y, z, scale=(2.8, 2.8, 4.5), seed=950)
        # Diagonal rip across left-front ribs & lower belly + vertical tear down center of back exposing spine!
        tear_front = (y < -6.0) & (((x > -0.5) & (z < 100.5)) | (z < 92.0 + np.sin(x * 0.5) * 4.5))
        tear_spine = (y > 3.5) & (np.abs(x) < 2.8) & (z > 82.0) & (z < 110.0)
        tear_holes = n_sh < np.float32(0.22)
        collar_cut = sd_ellipsoid(x, y, z, 0.0, -9.2, 113.5, 6.4, 7.5, 5.5) <= 0.0
        shirt_m = (d_sh_out <= 0.0) & (d_sh_in > 0.0) & (z >= 85.0) & (~tear_front) & (~tear_spine) & (~tear_holes) & (~collar_cut)
        mottled_fill(canvas, sl, x, y, z, shirt_m, ZOMBIE_LINEN_PAL, mat=MAT_RAG, part=21, scale=(2.8, 2.8, 4.5), seed=951)
        # Subtle grimy dried-blood flecks ONLY along jagged lower tear rim
        smear = shirt_m & (n_sh < 0.27) & (z < 94.0)
        mottled_fill(canvas, sl, x, y, z, smear, ZOMBIE_BLOOD_PAL, mat=MAT_RAG, part=21, seed=952)

    # Organic hanging tattered linen strips draping from chest, shoulders & back (matches reference!)
    add_tattered_flap(canvas, (-8.5, -11.2,  99.0), 4.8, 6.0, 24.0, 1.7, tilt_y=-2.2, tilt_x=-1.5, pal=ZOMBIE_LINEN_PAL, part=21, seed=955, notch_freq=0.72)
    add_tattered_flap(canvas, ( 9.5,  -9.2, 102.0), 3.6, 4.6, 15.5, 1.6, tilt_y=-1.8, tilt_x= 1.6, pal=ZOMBIE_LINEN_PAL, part=21, seed=956, notch_freq=0.75)
    add_tattered_flap(canvas, (-6.2,   7.2,  97.0), 4.6, 5.8, 24.0, 1.7, tilt_y= 2.6, tilt_x=-1.2, pal=ZOMBIE_LINEN_PAL, part=21, seed=957, notch_freq=0.68)
    add_tattered_flap(canvas, ( 6.2,   7.2,  97.0), 4.6, 5.8, 23.0, 1.7, tilt_y= 2.6, tilt_x= 1.2, pal=ZOMBIE_LINEN_PAL, part=21, seed=958, notch_freq=0.68)

    # --- 4. Cracked Leather Belt & Frayed Brown-Crimson Loincloth Rags ---
    sl, x, y, z = canvas.bbox_slice(-15, 15, -11, 11, 64, 75)
    if sl is not None:
        d_bo = sd_ellipsoid(x, y, z, 0.0, 0.4, 69.2, 12.0, 8.5, 8.0)
        d_bi = sd_ellipsoid(x, y, z, 0.0, 0.4, 69.2, 10.1, 6.6, 10.0)
        belt_m = (d_bo <= 0.0) & (d_bi > 0.0) & (z >= 66.8) & (z <= 71.8)
        mottled_fill(canvas, sl, x, y, z, belt_m, LEATHER_PAL, mat=MAT_LEATHER, part=19, seed=960)
        bk = (sd_rounded_box(x, y, z, -1.2, -8.1, 69.4, 2.8, 1.3, 2.6, r=0.45) <= 0.0) & (
            sd_box(x, y, z, -1.2, -8.5, 69.4, 1.1, 1.8, 1.1) > 0.0
        )
        mottled_fill(canvas, sl, x, y, z, bk, IRON_PAL, mat=MAT_IRON, part=19, seed=961)

    add_tattered_flap(canvas, ( 0.0, -7.2, 67.8), 7.8, 9.6, 25.5, 1.8, tilt_y=-2.8, tilt_x= 0.5, pal=ZOMBIE_LOIN_PAL, part=20, seed=965, notch_freq=0.68)
    add_tattered_flap(canvas, ( 0.0,  7.4, 67.8), 8.2, 9.8, 27.0, 1.8, tilt_y= 2.6, tilt_x=-0.4, pal=ZOMBIE_LOIN_PAL, part=20, seed=966, notch_freq=0.65)
    add_tattered_flap(canvas, (-10.8, 0.4, 67.8), 4.0, 5.2, 22.0, 1.7, tilt_y= 0.6, tilt_x=-2.4, pal=ZOMBIE_LOIN_PAL, part=20, seed=967)
    add_tattered_flap(canvas, ( 10.8, 0.4, 67.8), 4.0, 5.2, 20.5, 1.7, tilt_y=-0.8, tilt_x= 2.4, pal=ZOMBIE_LOIN_PAL, part=20, seed=968)

    # --- 5. Gaunt Outstretched Shambling Clawing Arms (Reaching Menacingly Forward!) ---
    r_sh = (-16.0,  -5.0, 104.5)
    r_el = (-22.0, -11.5,  86.0)
    r_wr = (-19.0, -26.5,  78.5)
    _add_rotting_limb(canvas, r_sh, r_el, ra=3.4, rb=2.8, expose_bone=False, part=6, seed=970)
    _add_rotting_limb(canvas, r_el, r_wr, ra=2.7, rb=2.1, expose_bone=True,  part=6, seed=971)
    add_tattered_flap(canvas, (r_sh[0] - 1.5, r_sh[1], r_sh[2] + 3.0), 4.4, 5.4, 17.5, 1.8, tilt_y=-1.4, tilt_x=-2.2, pal=ZOMBIE_LINEN_PAL, part=21, seed=972)

    l_sh = ( 16.0,  -5.0, 104.5)
    l_el = ( 21.8, -13.0,  89.5)
    l_wr = ( 18.2, -29.0,  84.5)
    _add_rotting_limb(canvas, l_sh, l_el, ra=3.4, rb=2.8, expose_bone=False, part=6, seed=973)
    _add_rotting_limb(canvas, l_el, l_wr, ra=2.7, rb=2.1, expose_bone=True,  part=6, seed=974)
    add_tattered_flap(canvas, (l_sh[0] + 1.5, l_sh[1], l_sh[2] + 3.0), 4.4, 5.4, 16.5, 1.8, tilt_y=-1.6, tilt_x= 2.2, pal=ZOMBIE_LINEN_PAL, part=21, seed=975)

    # Outstretched clawing decaying hands reaching forward-downward
    add_bony_hand(canvas, r_wr, fwd_dir=( 0.12, -0.86, -0.50), down_dir=(0.0, -0.45, -0.89), pal=ZOMBIE_FLESH_PAL, mat=MAT_FLESH, scale=1.12, claw_curl=0.62, part=8, seed=976)
    add_bony_hand(canvas, l_wr, fwd_dir=(-0.14, -0.88, -0.45), down_dir=(0.0, -0.42, -0.90), pal=ZOMBIE_FLESH_PAL, mat=MAT_FLESH, scale=1.12, claw_curl=0.62, part=8, seed=977)
    for wx, wy, wz in (r_wr, l_wr):
        sl, x, y, z = canvas.bbox_slice(wx - 6, wx + 6, wy - 12, wy - 3, wz - 10, wz + 2)
        if sl is not None:
            tip_m = canvas.occ[sl] & (y < wy - 6.8)
            mottled_fill(canvas, sl, x, y, z, tip_m, ZOMBIE_BLOOD_PAL, mat=MAT_FLESH, part=8, seed=978)

    # --- 6. Hunched Neck & Gaping Decaying Head (Top Z ~ 135 -> 1.62u!) ---
    _add_rotting_limb(canvas, (0.0, -5.2, 108.0), (0.0, -11.0, 117.5), ra=4.0, rb=3.3, expose_bone=False, part=5, seed=980)

    add_skull(
        canvas,
        cx=0.0, cy=-12.2, cz=124.2,
        scale=1.08,
        pitch_deg=-12.0,
        yaw_deg=-5.0,
        jaw_open=0.58,
        pal=ZOMBIE_FLESH_PAL,
        mat=MAT_FLESH,
        eye_glow_hex=None,
        part=10,
        seed=985,
    )

    sl, x, y, z = canvas.bbox_slice(-12, 12, -24, 0, 111, 138)
    if sl is not None:
        # Exposed bone cranium patch on forehead/temple
        bone_patch = canvas.occ[sl] & (sd_sphere(x, y, z, 3.8, -13.5, 131.5, 4.4) <= 0.0)
        mottled_fill(canvas, sl, x, y, z, bone_patch, BONE_PAL, mat=MAT_BONE, part=10, seed=986)

        # Subtle dried blood trickle on chin (leaving teeth & jawbone crisp!)
        jaw_blood = canvas.occ[sl] & (sd_ellipsoid(x, y, z, 0.8, -18.2, 114.5, 2.4, 2.4, 2.8) <= 0.0)
        mottled_fill(canvas, sl, x, y, z, jaw_blood, ZOMBIE_BLOOD_PAL, mat=MAT_FLESH, part=10, seed=987)

        # Tiny sunken pale-yellow dead eye pinpoints deep inside the hollow dark sockets
        pe_l = sd_sphere(x, y, z,  3.2, -17.2, 123.5, 0.68) <= 0.0
        pe_r = sd_sphere(x, y, z, -3.2, -17.2, 123.5, 0.68) <= 0.0
        canvas.fill_mask(sl, pe_l | pe_r, color=hex_to_lin("#d4c478"), mat=MAT_BONE, part=10)

        # Patchy wispy corpse hair scraps on sides/back of scalp
        for hx, hy, hz, hdx, hdy, hdz in (
            (-6.5, -10.5, 129.0, -1.5, 1.2, -3.2),
            ( 6.8,  -9.5, 128.0,  1.6, 1.5, -3.0),
            (-3.0,  -4.2, 131.0, -0.5, 2.2, -3.5),
            ( 2.8,  -4.0, 130.5,  0.8, 2.0, -3.8),
        ):
            dh = sd_tapered_capsule(x, y, z, hx, hy, hz, hx + hdx, hy + hdy, hz + hdz, 1.35, 0.55) <= 0.0
            canvas.fill_mask(sl, dh, color=hex_to_lin("#3d3a33"), mat=MAT_RAG, part=10)

    bake_undead_tactile_shading(canvas, ao_radius=4, pocket_strength=0.30, underside_strength=0.16, top_lift=0.10)
    return canvas
