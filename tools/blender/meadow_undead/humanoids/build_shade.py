"""Meadow Cemetery Undead — Shade (Hovering Wraith) Voxel Builder (Pass 2 Polished).

Target World Scale: ~1.70u total height, HOVERING ~0.18u (15v) above Z = 0.
Built from Z = 15..142 (~127v geometry @ 0.012u/vox = 1.524u + 0.18u hover = 1.704u):
    - Deep tattered dark-indigo/charcoal hood with high-contrast stepped folds & spectral violet rim
    - Shadowy grinning skull recessed inside the hood with glowing violet-purple eyes (MAT_GLOW)
    - Jagged upturned layered shoulder mantle & long ragged torn robes dissolving into shreds
    - Clearly readable elongated skeletal/spectral clawed hands wreathed in thin curling violet fire
    - Swirling, lacy, separated floating violet-purple ethereal tendrils & embers (NO feet!)
"""

from __future__ import annotations

import math
import numpy as np

from meadow_undead.humanoids.undead_common import (
    VoxelCanvas,
    VOX_SIZE,
    MAT_BONE,
    MAT_RAG,
    MAT_GLOW,
    MAT_DARK_VOID,
    SHADE_SKULL_PAL,
    hex_to_lin,
    smin,
    sd_sphere,
    sd_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_box,
    sd_rounded_box,
    sd_curved_tuft,
    value_noise_3d,
    mottled_fill,
    add_skull,
    add_tattered_flap,
    add_bony_hand,
    bake_undead_tactile_shading,
)

# High-contrast dark-indigo robe palette (reads crisp against #28282b studio!)
_ROBE_PAL = ["#161224", "#231c38", "#352a54", "#4d3c78", "#68509e"]
_ROBE_TRIM_PAL = ["#382561", "#54358f", "#7348bd", "#9464e0"]

DEFAULT_SHADE_PALETTE = {
    "robe_pal": _ROBE_PAL,
    "robe_trim_pal": _ROBE_TRIM_PAL,
    "void_hex": "#0a0810",
    "skull_pal": SHADE_SKULL_PAL,
    "claw_pal": ["#5c478f", "#8268bd", "#a98ee8", "#d4c2ff"],
    "eye_glow_hex": "#9c3cff",
    "eye_core_hex": "#f5e3ff",
    "flame_outer_pal": ["#25104d", "#3d187a", "#5622a8"],
    "flame_mid_pal": ["#4814a8", "#6b22db", "#8c3cf7", "#a85cff"],
    "flame_core_pal": ["#a354ff", "#c484ff", "#e2b8ff"],
    "spark_pal": ["#c785ff", "#8a38f2", "#5c1ec4"],
    "crevice_tint": (0.95, 0.92, 0.78),
}


def _add_spectral_flame_tendril(
    canvas: VoxelCanvas,
    pts: list[tuple[float, float, float]],
    radii: list[float],
    seed: int = 800,
    part: int = 40,
    noise_amp: float = 1.15,
    core_ratio: float = 0.42,
    flame_outer_pal: list[str] | None = None,
    flame_mid_pal: list[str] | None = None,
    flame_core_pal: list[str] | None = None,
):
    """Add a lacy, swirling ghostly flame wisp with deep non-emissive outer smoke & glowing inner core."""
    outer_pal = DEFAULT_SHADE_PALETTE["flame_outer_pal"] if flame_outer_pal is None else flame_outer_pal
    mid_pal = DEFAULT_SHADE_PALETTE["flame_mid_pal"] if flame_mid_pal is None else flame_mid_pal
    core_pal = DEFAULT_SHADE_PALETTE["flame_core_pal"] if flame_core_pal is None else flame_core_pal

    arr = np.asarray(pts, dtype=np.float32)
    rmax = float(max(radii)) + noise_amp + 2.5
    lo = arr.min(axis=0) - rmax
    hi = arr.max(axis=0) + rmax
    sl, x, y, z = canvas.bbox_slice(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], pad=1.0)
    if sl is None:
        return

    d = np.full(np.broadcast_shapes(x.shape, y.shape, z.shape), np.float32(1e4), dtype=np.float32)
    d_glow = np.full_like(d, np.float32(1e4))
    d_core = np.full_like(d, np.float32(1e4))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ra, rb = float(radii[i]), float(radii[i + 1])
        d = smin(d, sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra, rb), k=1.0)
        d_glow = smin(d_glow, sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra * 0.72, rb * 0.78), k=0.8)
        d_core = smin(d_core, sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], ra * core_ratio, rb * core_ratio), k=0.6)

    # Crisp jagged voxel fire flicker + wispy cutouts so flames feel ethereal, not solid!
    n = value_noise_3d(x, y, z, scale=(2.3, 2.3, 3.6), seed=seed) - np.float32(0.5)
    n_hole = value_noise_3d(x, y, z, scale=(2.0, 2.0, 2.8), seed=seed + 41)
    d_disp = d + n * np.float32(noise_amp * 2.1)

    outer_smoke = (d_disp <= np.float32(0.0)) & (n_hole > np.float32(0.24))
    glow_m = outer_smoke & ((d_glow + n * np.float32(noise_amp * 1.3)) <= np.float32(0.0))
    core_m = glow_m & ((d_core + n * np.float32(noise_amp * 0.8)) <= np.float32(0.0))

    # Layer 1: Deep spectral aura (non-emissive matte cloth -> anchors vivid silhouette!)
    mottled_fill(
        canvas, sl, x, y, z, outer_smoke & (~glow_m),
        outer_pal,
        mat=MAT_RAG, part=part, scale=(2.6, 2.6, 3.8), seed=seed,
    )
    # Layer 2: Rich saturated glowing flame (emissive!)
    mottled_fill(
        canvas, sl, x, y, z, glow_m & (~core_m),
        mid_pal,
        mat=MAT_GLOW, part=part, scale=(2.6, 2.6, 4.0), seed=seed + 11,
    )
    # Layer 3: Slender luminous inner flame spine
    mottled_fill(
        canvas, sl, x, y, z, core_m,
        core_pal,
        mat=MAT_GLOW, part=part, scale=(2.2, 2.2, 3.2), seed=seed + 23,
    )


def _add_floating_sparks(
    canvas: VoxelCanvas,
    centers: list[tuple[float, float, float, float]],
    part: int = 41,
    spark_pal: list[str] | None = None,
):
    """Scatter crisp detached floating spectral ember voxels around hands and lower tendrils."""
    sp = DEFAULT_SHADE_PALETTE["spark_pal"] if spark_pal is None else spark_pal
    for idx, (cx, cy, cz, r) in enumerate(centers):
        sl, x, y, z = canvas.bbox_slice(cx - r - 1.5, cx + r + 1.5, cy - r - 1.5, cy + r + 1.5, cz - r - 1.5, cz + r + 1.5)
        if sl is None:
            continue
        m = sd_sphere(x, y, z, cx, cy, cz, r) <= 0.0
        col = sp[idx % len(sp)]
        canvas.fill_mask(sl, m, color=hex_to_lin(col), mat=MAT_GLOW, part=part)


def build_shade(palette: dict | None = None) -> VoxelCanvas:
    """Build Tier 1 Shade (~1.70u total height, hovering 0.18u above ground Z=0).

    Pass an optional `palette` dict (overriding keys in `DEFAULT_SHADE_PALETTE`) to
    recolor the exact same wraith geometry (e.g. bright necromantic green Swamp Lich).
    """
    p = DEFAULT_SHADE_PALETTE if palette is None else {**DEFAULT_SHADE_PALETTE, **palette}
    robe_pal = p["robe_pal"]
    robe_trim_pal = p["robe_trim_pal"]
    void_hex = p["void_hex"]
    skull_pal = p["skull_pal"]
    claw_pal = p["claw_pal"]
    eye_glow_hex = p["eye_glow_hex"]
    eye_core_hex = p["eye_core_hex"]
    flame_kw = {
        "flame_outer_pal": p["flame_outer_pal"],
        "flame_mid_pal": p["flame_mid_pal"],
        "flame_core_pal": p["flame_core_pal"],
    }
    spark_pal = p["spark_pal"]
    crevice_tint = p["crevice_tint"]

    canvas = VoxelCanvas(nx=136, ny=136, nz=160)

    # --- 1. Inner Shadowy Wraith Torso Core (Z = 50..114) ---
    sl, x, y, z = canvas.bbox_slice(-18, 18, -14, 15, 46, 118)
    if sl is not None:
        d_chest = sd_ellipsoid(x, y, z, 0.0, 0.0, 99.0, 12.2, 8.8, 14.5)
        d_waist = sd_tapered_capsule(x, y, z, 0.0, 0.5, 92.0, 0.0, 0.8, 68.0, 8.8, 7.2)
        d_skirt = sd_tapered_capsule(x, y, z, 0.0, 0.8, 72.0, 0.0, 1.4, 52.0, 8.2, 12.4)
        d_core = smin(d_chest, smin(d_waist, d_skirt, k=2.0), k=2.0)

        # Deep sculpted vertical robe folds
        angle = np.arctan2(y - np.float32(0.5), x)
        folds = np.sin(angle * np.float32(9.0) + z * np.float32(0.08)) * np.float32(1.4)
        n_rag = value_noise_3d(x, y, z, scale=(3.0, 3.0, 5.5), seed=51) - np.float32(0.5)
        d_core = d_core + folds + n_rag * np.float32(1.4)

        # Dramatic jagged lower robe dissolution hem
        hem_jag = np.float32(54.0) + np.sin(angle * np.float32(5.0)) * np.float32(5.2) + np.cos(angle * np.float32(11.0)) * np.float32(2.6)
        robe_m = (d_core <= 0.0) & (z >= hem_jag)
        mottled_fill(canvas, sl, x, y, z, robe_m, robe_pal, mat=MAT_RAG, part=1, scale=(3.2, 3.2, 5.0), seed=52)

        # Crossed tattered binding sashes & waist cinch with crisp trim highlights
        sash1 = robe_m & (np.abs((z - 94.0) - x * 0.75) < 2.2) & (y < -2.0)
        sash2 = robe_m & (np.abs((z - 94.0) + x * 0.75) < 2.2) & (y < -2.0)
        belt_s = robe_m & (z >= 73.0) & (z <= 78.5)
        mottled_fill(canvas, sl, x, y, z, sash1 | sash2 | belt_s, robe_trim_pal, mat=MAT_RAG, part=2, seed=55)

    # --- 2. Long Jagged Tattered Robe Panels & Layered Back Cloak (Z = 38..108) ---
    # Extending thin dark tattered strips further down so tendrils weave BETWEEN the ragged cloth!
    flap_specs = [
        ((  0.0, -7.8, 76.0), 5.8,  8.6, 36.0, 1.9, -4.8,  0.0, 601),
        (( -8.2, -5.8, 75.5), 4.6,  7.0, 34.0, 1.9, -3.5, -5.4, 602),
        ((  8.2, -5.8, 75.5), 4.6,  7.0, 34.0, 1.9, -3.5,  5.4, 603),
        ((  0.0,  8.2, 77.0), 7.6, 11.2, 38.0, 2.0,  5.8,  0.0, 604),
        ((-10.5,  3.5, 76.0), 4.8,  7.8, 35.0, 1.9,  2.8, -6.2, 605),
        (( 10.5,  3.5, 76.0), 4.8,  7.8, 35.0, 1.9,  2.8,  6.2, 606),
        # Upper back ragged cloak cape draping over shoulders & upper back
        ((  0.0,  9.2, 110.0), 14.5, 17.5, 46.0, 2.1,  5.2,  0.0, 607),
    ]
    for tc, wt, wb, ln, th, ty, tx, sd in flap_specs:
        add_tattered_flap(canvas, tc, wt, wb, ln, th, ty, tx, pal=robe_pal, mat=MAT_RAG, part=3, seed=sd, notch_freq=0.72)

    # --- 3. Jagged Layered Shoulder Mantle & Upturned Phantom Spikes ---
    sl, x, y, z = canvas.bbox_slice(-29, 29, -16, 17, 92, 126)
    if sl is not None:
        d_m1 = sd_ellipsoid(x, y, z, 0.0, 0.5, 111.0, 19.8, 12.8, 7.6)
        d_m1_in = sd_ellipsoid(x, y, z, 0.0, 0.5, 107.0, 15.0, 9.2, 8.0)
        angle = np.arctan2(y, x)
        jag_cut = np.float32(104.2) + np.sin(angle * np.float32(7.0)) * np.float32(3.8) - np.abs(np.cos(angle * np.float32(3.0))) * np.float32(2.2)
        mantle = (d_m1 <= 0.0) & (d_m1_in > 0.0) & (z >= jag_cut)
        d_tab = sd_tapered_capsule(x, y, z, 0.0, -9.8, 108.0, 0.0, -11.5, 92.0, 5.2, 1.2) <= 0.0
        mottled_fill(canvas, sl, x, y, z, mantle | d_tab, robe_pal, mat=MAT_RAG, part=4, scale=(2.8, 2.8, 3.6), seed=610)

        # Upturned jagged shoulder mantle horns/pauldrons with spectral edge trim
        for side in (-1, 1):
            s = float(side)
            d_sp1 = sd_curved_tuft(
                x, y, z,
                (s * 13.5, 0.5, 111.5),
                (s * 20.8, 1.0, 115.5),
                (s * 25.5, 2.5, 121.5),
                2.8, 4.5, 2.2, 3.2, 0.7, 0.9,
                tip_sharp=1.2, segments=9,
            )
            d_sp2 = sd_curved_tuft(
                x, y, z,
                (s * 14.5, -1.5, 107.0),
                (s * 22.0, -1.0, 108.8),
                (s * 27.0,  0.5, 112.0),
                2.4, 3.8, 1.8, 2.6, 0.6, 0.8,
                tip_sharp=1.2, segments=8,
            )
            sp_m = np.minimum(d_sp1, d_sp2) <= 0.0
            mottled_fill(canvas, sl, x, y, z, sp_m, robe_trim_pal, mat=MAT_RAG, part=4, seed=615 + side)

    # --- 4. Deep Tattered Hood (Z = 113..142) ---
    sl, x, y, z = canvas.bbox_slice(-17, 17, -18, 20, 112, 145)
    if sl is not None:
        d_hood_base = sd_ellipsoid(x, y, z, 0.0, 0.6, 125.5, 13.4, 14.2, 13.5)
        d_hood_peak = sd_curved_tuft(
            x, y, z,
            (0.0,  2.5, 132.0),
            (0.0,  6.5, 138.5),
            (0.0, 11.5, 141.5),
            8.0, 7.2, 4.5, 4.2, 1.1, 1.1,
            tip_sharp=1.2, segments=10,
        )
        d_rim = sd_ellipsoid(x, y, z, 0.0, -4.8, 126.5, 11.4, 10.6, 12.2)
        d_hood_out = smin(smin(d_hood_base, d_hood_peak, k=2.5), d_rim, k=2.0)

        n_h = value_noise_3d(x, y, z, scale=(3.2, 3.2, 3.8), seed=630) - np.float32(0.5)
        d_hood_out = d_hood_out + n_h * np.float32(1.2)

        d_cavity = sd_ellipsoid(x, y, z, 0.0, -5.8, 123.5, 8.6, 10.2, 9.6)
        d_face_open = sd_ellipsoid(x, y, z, 0.0, -11.5, 122.0, 8.4, 8.5, 9.2)
        hood_m = (d_hood_out <= 0.0) & (d_cavity > 0.0) & (d_face_open > 0.0) & (z >= 113.0)
        mottled_fill(canvas, sl, x, y, z, hood_m, robe_pal, mat=MAT_RAG, part=5, scale=(3.0, 3.0, 3.6), seed=631)

        rim_edge = hood_m & (y < -6.2) & (d_face_open < 2.4)
        mottled_fill(canvas, sl, x, y, z, rim_edge, robe_trim_pal, mat=MAT_RAG, part=5, seed=632)

        void_in = (d_cavity <= 0.0) & (y > -1.0) & (z >= 115.0)
        canvas.fill_mask(sl, void_in, color=hex_to_lin(void_hex), mat=MAT_DARK_VOID, part=5)

    # --- 5. Shadowy Grinning Skull inside Hood + Glowing Spectral Eyes ---
    add_skull(
        canvas,
        cx=0.0, cy=-2.8, cz=123.5,
        scale=0.96,
        pitch_deg=-10.0,
        yaw_deg=0.0,
        jaw_open=0.38,
        pal=skull_pal,
        mat=MAT_BONE,
        eye_glow_hex=eye_glow_hex,
        eye_core_hex=eye_core_hex,
        part=10,
        seed=650,
    )

    # --- 6. Wide Tattered Sleeves + Clearly Visible Elongated Spectral Clawed Hands ---
    for side in (-1, 1):
        s = float(side)
        sh = (s * 16.5,  0.0, 107.0)
        el = (s * 24.5, -1.5,  89.5)
        wr = (s * 28.0, -10.0, 78.0)

        sl, x, y, z = canvas.bbox_slice(min(sh[0], wr[0]) - 8, max(sh[0], wr[0]) + 8, -16, 10, 62, 114)
        if sl is not None:
            d_uarm = sd_tapered_capsule(x, y, z, sh[0], sh[1], sh[2], el[0], el[1], el[2], 4.4, 5.0)
            d_farm = sd_tapered_capsule(x, y, z, el[0], el[1], el[2], wr[0], wr[1], wr[2], 4.8, 3.0)
            d_drape = sd_tapered_capsule(x, y, z, el[0], el[1], el[2] - 1.0, el[0] + s * 2.5, el[1] + 2.0, 65.0, 4.4, 1.2)
            n_sl = value_noise_3d(x, y, z, scale=(2.5, 2.5, 3.8), seed=660 + side) - np.float32(0.5)
            sl_m = (smin(d_uarm, smin(d_farm, d_drape, k=1.5), k=1.5) + n_sl * np.float32(1.1)) <= 0.0
            mottled_fill(canvas, sl, x, y, z, sl_m, robe_pal, mat=MAT_RAG, part=6, seed=662 + side)

        # Thin curling flame wisps licking BACK/UP off forearm & wrist (leaving the claws cleanly visible!)
        _add_spectral_flame_tendril(
            canvas,
            pts=[
                (wr[0] + s * 1.2, wr[1] + 1.5, wr[2] + 1.5),
                (wr[0] + s * 5.2, wr[1] + 2.0, wr[2] + 9.0),
                (wr[0] + s * 3.8, wr[1] + 3.5, wr[2] + 17.5),
                (wr[0] + s * 6.0, wr[1] + 4.5, wr[2] + 24.0),
            ],
            radii=[2.1, 1.8, 1.3, 0.6],
            seed=810 + side * 7,
            part=40,
            noise_amp=0.85,
            core_ratio=0.38,
            **flame_kw,
        )
        _add_spectral_flame_tendril(
            canvas,
            pts=[
                (wr[0] + s * 3.8, wr[1] - 6.5, wr[2] - 6.5),
                (wr[0] + s * 8.2, wr[1] - 7.5, wr[2] - 1.5),
                (wr[0] + s * 9.8, wr[1] - 4.0, wr[2] + 6.5),
            ],
            radii=[1.5, 1.35, 0.65],
            seed=820 + side * 7,
            part=40,
            noise_amp=0.75,
            core_ratio=0.35,
            **flame_kw,
        )
        # Subtle shoulder-crest spirit flame wisps licking up off the jagged mantle spikes
        _add_spectral_flame_tendril(
            canvas,
            pts=[
                (s * 21.5, 1.5, 116.5),
                (s * 25.5, 2.5, 122.5),
                (s * 24.0, 3.8, 129.0),
            ],
            radii=[1.6, 1.25, 0.55],
            seed=830 + side * 7,
            part=40,
            noise_amp=0.65,
            core_ratio=0.35,
            **flame_kw,
        )

        # Draw elongated skeletal spectral clawed hands AFTER wrist wisps so claws stay razor-crisp on top!
        add_bony_hand(
            canvas,
            wrist=(wr[0] + s * 0.8, wr[1] - 1.2, wr[2] - 0.5),
            fwd_dir=(s * 0.45, -0.78, -0.44),
            down_dir=(0.0, -0.4, -0.9),
            pal=claw_pal,
            mat=MAT_BONE,
            scale=1.28,
            claw_curl=0.52,
            part=8,
            seed=670 + side,
        )

    # --- 7. Slender, Lacy, Swirling Floating Ethereal Tendrils (Z = 15..56, NO FEET!) ---
    # Separated, sinuous S-curve spirit ribbons with clear negative space between them (matches reference!)
    _add_spectral_flame_tendril(
        canvas,
        pts=[
            ( 0.0,  0.5, 55.0),
            (-4.8, -2.5, 45.0),
            ( 3.6,  2.2, 34.5),
            (-3.2, -1.8, 24.5),
            ( 1.5,  1.2, 17.8),
            ( 0.2,  2.0, 15.0),
        ],
        radii=[4.4, 3.6, 2.9, 2.2, 1.4, 0.7],
        seed=850,
        part=42,
        noise_amp=1.15,
        core_ratio=0.40,
        **flame_kw,
    )
    _add_spectral_flame_tendril(
        canvas,
        pts=[
            ( 9.5, -2.8, 52.0),
            (14.0, -4.5, 41.0),
            (11.0,  1.5, 31.0),
            (13.8,  4.2, 22.5),
            ( 9.5,  2.5, 17.0),
        ],
        radii=[2.8, 2.3, 1.8, 1.3, 0.65],
        seed=860,
        part=42,
        noise_amp=0.95,
        core_ratio=0.38,
        **flame_kw,
    )
    _add_spectral_flame_tendril(
        canvas,
        pts=[
            ( -9.5,  2.0, 52.0),
            (-14.2,  0.5, 40.5),
            (-11.2, -4.0, 30.0),
            (-14.5, -2.2, 21.0),
            (-10.5,  0.5, 16.8),
        ],
        radii=[2.8, 2.3, 1.8, 1.25, 0.65],
        seed=870,
        part=42,
        noise_amp=0.95,
        core_ratio=0.38,
        **flame_kw,
    )
    _add_spectral_flame_tendril(
        canvas,
        pts=[
            ( 1.8,  9.0, 51.0),
            (-3.5, 12.8, 39.5),
            ( 3.2, 10.5, 28.0),
            (-1.5, 12.0, 19.8),
        ],
        radii=[2.6, 2.1, 1.6, 0.75],
        seed=880,
        part=42,
        noise_amp=0.90,
        core_ratio=0.36,
        **flame_kw,
    )

    # Crisp floating ember sparks around hands & lower ethereal vortex
    _add_floating_sparks(
        canvas,
        [
            (-36.5, -13.0, 82.0, 1.15),
            (-31.5,  -4.0, 99.0, 0.95),
            ( 36.5, -13.0, 81.0, 1.15),
            ( 32.0,  -4.0, 98.0, 0.95),
            (-17.0,  -6.0, 36.0, 1.20),
            ( 16.5,  -4.5, 34.0, 1.15),
            ( -8.0,  -7.0, 22.0, 1.05),
            (  7.0,   6.5, 24.5, 1.05),
            ( -2.5,  -5.0, 15.8, 1.00),
            ( 15.5,   6.0, 46.0, 0.95),
            (-16.0,   6.5, 45.0, 0.95),
            ( 27.5,   3.5, 130.0, 0.85),
            (-27.5,   3.5, 130.0, 0.85),
        ],
        spark_pal=spark_pal,
    )

    bake_undead_tactile_shading(
        canvas,
        ao_radius=4,
        pocket_strength=0.26,
        underside_strength=0.14,
        top_lift=0.14,
        crevice_tint=crevice_tint,
    )
    return canvas
