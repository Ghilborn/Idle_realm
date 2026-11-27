"""IdleRealm Hero V6 — Male Figure A Heroic Physique & Underwear Sculptor (V2 Overhaul).

Canonical Coordinate Contract (300-Voxel Scale, ~5.8-Head Heroic JRPG Proportions):
    - 1.0 unit = 1 voxel (body spans Z = 0..230, head + hair sit on Z = 222..300)
    - +X: viewer's right / character's anatomical left
    - -Y: front facing camera (+Y: back)
    - +Z: up (flat planted soles strictly at k = 0, Z_bottom = 0.0)

Shifted Heroic ~5.8-Head Landmarks:
    - Ankles Z = 18, Mid-calf Z = 56, Knees Z = 82, Shorts hem Z = 120
    - Waistband top Z = 150, Navel Z = 163, Narrowest waist Z = 171
    - Lower pec shelf Z = 186, Mid-pec Z = 195, Deltoid center Z = 206 (top Z = 220)
    - Traps slope smoothly from Z = 219 up to Z = 228

Shared Neck Junction Contract (LOCKED with head_hair.py):
    - Centered at (X = 0.0, Y = 0.5) from Z = 216 up to Z = 230.0 (cleanly capped at Z = 230.0)
    - rx = 10.8, ry = 10.5 at Z = 222 tapering smoothly to rx = 10.0, ry = 9.8 at Z = 229

Skin Contract:
    - Base linear albedo: hex_to_lin("#E29B70") (100% seamless with Head module)
    - Subtle warm highlight lift (#EAA67B) on upper pecs, delts, quads, kneecaps
    - Subtle warm blush (#DD8F65) on knuckles, elbows, knees
    - Zero painted dark stripes on skin — 3D sculpted anatomy + Cycles + bake_stylized_shading
      carve all muscular shadows naturally.
"""

from __future__ import annotations

import numpy as np

from .sdf_core import (
    MAT_CLOTH,
    MAT_SKIN,
    VoxelCanvas,
    hex_to_lin,
    sd_capsule,
    sd_ellipsoid,
    sd_elliptic_capsule,
    sd_rotated_ellipsoid,
    sd_rounded_box,
    sd_tapered_capsule,
    smax,
    smin,
)

# -----------------------------------------------------------------------------
# Part IDs & Canonical Linear Albedo Palette
# -----------------------------------------------------------------------------

PART_BODY = 1
PART_UNDERWEAR = 2

C_SKIN_BASE = hex_to_lin("#E29B70")
C_SKIN_HI = hex_to_lin("#EAA67B")
C_SKIN_BLUSH = hex_to_lin("#DD8F65")

C_WAISTBAND = hex_to_lin("#E2DBD3")
C_WAIST_SEAM = hex_to_lin("#9A9088")
C_BRIEF_BASE = hex_to_lin("#CFC8C0")
C_BRIEF_FOLD = hex_to_lin("#BEB6AD")
C_BRIEF_HEM = hex_to_lin("#DBD5CD")


# -----------------------------------------------------------------------------
# Tight Sub-Slice Helper (Pure Float32, Millisecond Local SDF Evaluation)
# -----------------------------------------------------------------------------

def _local_slice(
    xs: np.ndarray,
    ys: np.ndarray,
    zs: np.ndarray,
    xmin: float, xmax: float,
    ymin: float, ymax: float,
    zmin: float, zmax: float,
):
    """Return (sl, x, y, z) tight index slice into a local SDF buffer."""
    ix0 = int(np.searchsorted(xs, xmin, side="left"))
    ix1 = int(np.searchsorted(xs, xmax, side="right"))
    iy0 = int(np.searchsorted(ys, ymin, side="left"))
    iy1 = int(np.searchsorted(ys, ymax, side="right"))
    iz0 = int(np.searchsorted(zs, zmin, side="left"))
    iz1 = int(np.searchsorted(zs, zmax, side="right"))
    if ix0 >= ix1 or iy0 >= iy1 or iz0 >= iz1:
        return None, None, None, None
    sl = (slice(ix0, ix1), slice(iy0, iy1), slice(iz0, iz1))
    return (
        sl,
        xs[ix0:ix1, None, None],
        ys[None, iy0:iy1, None],
        zs[None, None, iz0:iz1],
    )


# -----------------------------------------------------------------------------
# Anatomical Sub-Sculptors (Feet + Legs + Pelvis/Waist/Abs + Chest/Back/Neck)
# -----------------------------------------------------------------------------

def _sculpt_foot(x, y, z, sx: float) -> np.ndarray:
    """Sculpt one fuller, grounded athletic forward-aligned foot (0 deg along -Y, ankle +-16.2, y=-21..+8, Z=0..22)."""
    # Full rounded heel pad planted cleanly on k = 0 (rear reaches y ~ +8.2)
    d = sd_ellipsoid(x, y, z, sx * 16.2, 3.0, 4.4, 5.4, 5.2, 4.8)

    # Substantial plantar midfoot bridge
    d_mid = sd_tapered_capsule(x, y, z, sx * 16.2, 3.0, 4.8, sx * 16.4, -9.8, 4.2, 5.2, 5.9)
    d = smin(d, d_mid, 2.4)

    # Taller, sculpted dorsal instep arch sweeping from ankle down toward metatarsals
    d_instep = sd_rotated_ellipsoid(
        x, y, z, sx * 16.2, -2.5, 8.8, 5.2, 7.8, 4.6, rot=(-24.0, 0.0, 0.0)
    )
    d = smin(d, d_instep, 2.6)

    # Wider athletic forefoot / metatarsal ball (rx = 7.4, planted flush on k = 0)
    d_ball = sd_ellipsoid(x, y, z, sx * 16.6, -10.4, 3.6, 7.4, 5.6, 3.9)
    d = smin(d, d_ball, 2.2)

    # Lateral foot edge support for solid outer arch contact
    d_lat = sd_tapered_capsule(x, y, z, sx * 19.6, 2.4, 2.6, sx * 21.9, -9.8, 2.5, 2.8, 2.6)
    d = smin(d, d_lat, 2.0)

    # Thickened athletic ankle column (Z = 10..22, rx = 5.3, ry = 5.9 at Z = 18)
    d_ank = sd_elliptic_capsule(
        x, y, z, sx * 16.2, 1.5, 9.5, sx * 16.2, 1.5, 22.0, 5.5, 6.2, 5.3, 5.9
    )
    d = smin(d, d_ank, 2.4)

    # Medial (inner, higher) & lateral (outer, slightly lower/rear) ankle malleoli
    d_m_med = sd_ellipsoid(x, y, z, sx * 11.1, 1.2, 18.8, 1.6, 2.1, 2.3)
    d_m_lat = sd_ellipsoid(x, y, z, sx * 21.3, 2.3, 17.2, 1.6, 2.1, 2.3)
    d = smin(d, d_m_med, 1.4)
    d = smin(d, d_m_lat, 1.4)

    # Subtle medial plantar arch lift (carve under inner midfoot only)
    d_arch_cut = sd_ellipsoid(x, y, z, sx * 11.0, -1.6, 0.0, 3.2, 4.2, 1.5)
    d = smax(d, -d_arch_cut, 0.9)

    # 5 crisp forward-aligned toes (big toe medial -> pinky lateral, reaching y ~ -21.0, Z = 0..5.8)
    # Grid-aligned spacing guarantees a crisp 1-voxel groove between every adjacent toe!
    toe_specs = (
        # (x_abs, y_center, z_center, rx, ry, rz)
        (10.6, -17.1, 2.7, 1.52, 4.1, 2.80),  # Big toe (hallux, reaches y ~ -21.2)
        (14.2, -16.8, 2.4, 1.02, 3.9, 2.45),  # 2nd toe
        (17.3, -16.1, 2.2, 0.98, 3.6, 2.25),  # 3rd toe
        (20.3, -15.1, 2.1, 0.94, 3.4, 2.10),  # 4th toe
        (23.1, -13.9, 2.0, 0.88, 3.0, 1.95),  # Pinky toe (outer edge ~+-24.0)
    )
    d_toes = None
    for tx, ty, tz, rx, ry, rz in toe_specs:
        dt = sd_ellipsoid(x, y, z, sx * tx, ty, tz, rx, ry, rz)
        d_toes = dt if d_toes is None else np.minimum(d_toes, dt)

    d = smin(d, d_toes, 0.45)

    # Guarantee strictly flat floor grounding at Z >= 0 (no voxels ever below Z = 0)
    d = np.maximum(d, -z)
    return d


def _sculpt_leg(x, y, z, sx: float) -> np.ndarray:
    """Sculpt one strong athletic leg (ankle x=+-16.2 Z=18 -> calf Z=56 -> knee x=+-15.2 Z=82 -> hip x=+-13.5 Z=136)."""
    # --- Sturdy Shins & Crisp-Tapered Athletic Calves (Z = 18..82) ---
    # Crisp athletic ankles (rx=5.3, ry=5.9) sweeping smoothly up to strong knees (rx=8.0, ry=8.4)
    d_shin_core = sd_elliptic_capsule(
        x, y, z, sx * 16.2, 1.5, 18.0, sx * 15.2, 0.0, 81.5, 5.3, 5.9, 8.0, 8.4
    )

    # Solid Achilles tendon (Z = 17..46)
    d_achilles = sd_tapered_capsule(
        x, y, z, sx * 16.2, 5.6, 17.0, sx * 15.6, 6.9, 46.0, 2.7, 3.8
    )
    d_calf = smin(d_shin_core, d_achilles, 2.2)

    # Fuller muscular gastrocnemius & soleus (+8-10%, crisp taper into knee & ankle)
    d_gast_lat = sd_rotated_ellipsoid(
        x, y, z, sx * 19.2, 4.6, 59.5, 5.5, 6.5, 15.8, rot=(4.0, sx * -5.0, 0.0)
    )
    d_gast_med = sd_rotated_ellipsoid(
        x, y, z, sx * 11.8, 5.3, 55.0, 5.3, 6.3, 14.4, rot=(4.0, sx * 5.0, 0.0)
    )
    d_soleus = sd_ellipsoid(x, y, z, sx * 15.6, 5.2, 42.0, 5.9, 5.5, 12.2)

    d_calf = smin(d_calf, d_gast_lat, 2.3)
    d_calf = smin(d_calf, d_gast_med, 2.3)
    d_calf = smin(d_calf, d_soleus, 2.5)

    # Defined anterior shin (tibia) & muscular outer tibialis anterior
    d_tibia = sd_tapered_capsule(
        x, y, z, sx * 15.8, -2.5, 22.0, sx * 15.1, -6.7, 77.0, 2.3, 3.5
    )
    d_tib_ant = sd_rotated_ellipsoid(
        x, y, z, sx * 18.6, -3.0, 53.5, 4.0, 4.6, 16.5, rot=(-4.0, sx * -4.0, 0.0)
    )
    d_calf = smin(d_calf, d_tibia, 1.8)
    d_calf = smin(d_calf, d_tib_ant, 2.2)

    # --- Sturdy Athletic Knees (Z = 74..90, center x = +-15.2, z = 82.0, rx=8.1, ry=8.4, rz=8.0) ---
    d_knee = sd_ellipsoid(x, y, z, sx * 15.2, -0.2, 82.0, 8.1, 8.4, 8.0)
    # Proud sculpted patella kneecap
    d_patella = sd_rotated_ellipsoid(
        x, y, z, sx * 15.1, -7.5, 82.5, 4.2, 3.1, 4.4, rot=(-8.0, 0.0, 0.0)
    )
    # Patellar tendon ridge
    d_pat_tend = sd_tapered_capsule(
        x, y, z, sx * 15.1, -7.5, 80.0, sx * 15.0, -6.7, 73.5, 2.2, 2.0
    )
    # Subtle femoral condyles
    d_cond_m = sd_ellipsoid(x, y, z, sx * 10.1, -0.2, 83.5, 2.8, 4.6, 4.5)
    d_cond_l = sd_ellipsoid(x, y, z, sx * 20.3, 0.4, 83.5, 2.7, 4.4, 4.3)

    d_knee = smin(d_knee, d_patella, 1.6)
    d_knee = smin(d_knee, d_pat_tend, 1.5)
    d_knee = smin(d_knee, d_cond_m, 1.8)
    d_knee = smin(d_knee, d_cond_l, 1.8)

    d_leg = smin(d_calf, d_knee, 2.5)

    # --- Heroic Organic Athletic Thighs (Z = 84..136, knee +-15.2 -> hip +-13.5) ---
    # +8-10% fuller athletic quads (+1.2v front/outer sweep) with ZERO outer-thigh saddlebag shelf!
    d_thigh = sd_elliptic_capsule(
        x, y, z, sx * 15.2, -0.2, 84.0, sx * 13.5, 0.5, 136.0, 8.1, 8.5, 12.1, 13.1
    )

    # Rectus femoris (bolder heroic front quad sweep, +1.2v proud)
    d_rectus = sd_rotated_ellipsoid(
        x, y, z, sx * 14.9, -6.8, 108.5, 6.2, 7.2, 23.0, rot=(-4.0, sx * 3.0, 0.0)
    )
    # Vastus lateralis with fuller outer athletic sweep, smoothly blended (k = 4.0) for zero saddlebag shelf
    d_vlat = sd_rotated_ellipsoid(
        x, y, z, sx * 18.2, -1.0, 108.5, 7.2, 8.6, 26.5, rot=(0.0, sx * -4.0, 0.0)
    )
    # Vastus medialis teardrop bulge just above inner knee (Z = 89..102)
    d_vmed = sd_rotated_ellipsoid(
        x, y, z, sx * 10.9, -5.6, 95.0, 4.7, 5.5, 9.8, rot=(-5.0, sx * 12.0, 0.0)
    )
    # Full athletic hamstring behind (balanced 3D side profile)
    d_ham = sd_rotated_ellipsoid(
        x, y, z, sx * 14.4, 5.9, 110.0, 7.4, 8.0, 22.5, rot=(4.0, sx * -2.0, 0.0)
    )

    d_thigh = smin(d_thigh, d_rectus, 3.0)
    d_thigh = smin(d_thigh, d_vlat, 4.0)
    d_thigh = smin(d_thigh, d_vmed, 2.2)
    d_thigh = smin(d_thigh, d_ham, 3.2)

    d_leg = smin(d_leg, d_thigh, 3.0)

    # Recessed popliteal hollow behind knee (Z = 82)
    d_pop = sd_ellipsoid(x, y, z, sx * 15.2, 9.0, 82.0, 4.0, 3.0, 5.4)
    d_leg = smax(d_leg, -d_pop, 1.8)

    # Keep inner-thigh daylight strictly clean below shorts hem (Z < 120)
    inner_trim = sd_ellipsoid(x, y, z, 0.0, 0.0, 110.5, 2.6, 16.0, 11.0)
    d_leg = smax(d_leg, -inner_trim, 0.8)

    return d_leg


def _sculpt_pelvis_waist_abs(x, y, z) -> np.ndarray:
    """Sculpt deeper pelvis (ry=15.2), rounded glutes (ry=9.2), V-taper waist (Z=171), and flat-fronted 6-pack abs."""
    # --- Full 3D Pelvis & Hips (Z = 120..152, ry = 15.2) ---
    d = sd_ellipsoid(x, y, z, 0.0, 0.8, 136.0, 23.4, 15.2, 15.5)

    # Hip / trochanter pads & full rounded athletic glutes (ry = 9.2)
    for sx in (-1.0, 1.0):
        d_hip = sd_ellipsoid(x, y, z, sx * 17.8, 0.4, 134.5, 8.8, 12.2, 14.0)
        d = smin(d, d_hip, 3.6)

        # Rounded 3D athletic gluteal lobes (y = +4..+17.4, Z = 122..148)
        d_glute = sd_rotated_ellipsoid(
            x, y, z, sx * 10.6, 8.2, 134.5, 10.4, 9.2, 12.8, rot=(6.0, sx * -5.0, 0.0)
        )
        d = smin(d, d_glute, 3.0)

    # Crotch / perineum floor bridging pelvis cleanly inside shorts (Z >= 122)
    d_crotch = sd_ellipsoid(x, y, z, 0.0, 0.4, 127.5, 8.8, 9.6, 4.8)
    d = smin(d, d_crotch, 2.0)

    # Crisp gluteal cleft along X = 0 in back
    d_gcleft = sd_tapered_capsule(x, y, z, 0.0, 17.6, 122.0, 0.0, 17.2, 146.0, 2.0, 1.8)
    d = smax(d, -d_gcleft, 1.3)

    # Keep inner-thigh daylight strictly clean below shorts hem (Z < 120)
    d_crotch_cut = sd_ellipsoid(x, y, z, 0.0, 0.0, 116.5, 3.2, 16.0, 4.8)
    d = smax(d, -d_crotch_cut, 0.7)

    # --- Deep Athletic V-Taper Waist (narrowest at Z = 171, ry = 13.2..14.4) ---
    d_waist_lo = sd_elliptic_capsule(
        x, y, z, 0.0, 0.5, 142.0, 0.0, 0.3, 171.0, 24.0, 14.4, 21.0, 13.2
    )
    d_waist_hi = sd_elliptic_capsule(
        x, y, z, 0.0, 0.3, 171.0, 0.0, 0.8, 196.0, 21.0, 13.2, 27.6, 15.8
    )
    d_waist = smin(d_waist_lo, d_waist_hi, 3.6)
    d = smin(d, d_waist, 3.6)

    # Sculpted External Oblique Pads (|x| = 16..24, Z = 154..181) + Apollo's Belt V-line
    for sx in (-1.0, 1.0):
        d_oblique = sd_rotated_ellipsoid(
            x, y, z, sx * 19.0, -1.8, 167.5, 4.8, 8.2, 13.5, rot=(0.0, sx * 10.0, sx * 8.0)
        )
        d = smin(d, d_oblique, 2.6)

        # Iliac crest / Apollo's belt V-line angling cleanly down toward waistband top Z = 150
        d_vline = sd_tapered_capsule(
            x, y, z, sx * 19.2, -8.2, 161.5, sx * 7.8, -12.6, 149.5, 2.6, 2.0
        )
        d = smin(d, d_vline, 1.8)

    # --- Crisp Flat-Fronted 6-Pack Rectus Abdominis (Z = 152..184, navel at Z = 163) ---
    # Front ab plane sits cleanly at y ~ -15.3, recessed ~2.7v behind the -18.0 flat pec shelf!
    ab_rows = (
        # (z_center, x_abs, y_center, rx, ry, rz, rot_x)
        (180.5, 4.9, -12.7, 4.1, 2.8, 4.1, 3.0),   # Upper pair (tucks cleanly under Z=186 pec shelf)
        (171.5, 4.8, -12.6, 4.0, 2.8, 4.0, 1.5),   # Middle pair (at narrowest waist Z=171)
        (162.5, 4.4, -12.5, 3.8, 2.7, 4.2, -2.5),  # Lower pair (flanking navel at Z=163)
        (154.0, 3.6, -12.4, 3.6, 2.4, 4.6, -5.0),  # Lower rectus taper into waistband Z=150
    )
    d_abs = None
    for az, ax, ay, rx, ry, rz, rx_ang in ab_rows:
        for sx in (-1.0, 1.0):
            d_pad = sd_rotated_ellipsoid(
                x, y, z, sx * ax, ay, az, rx, ry, rz, rot=(rx_ang, 0.0, sx * -4.0)
            )
            d_abs = d_pad if d_abs is None else smin(d_abs, d_pad, 0.9)

    # Flatten front face of 6-pack cleanly at y = -15.3 (recessed ~2.7v behind -18.0 chest!)
    d_abs = smax(d_abs, np.float32(-15.3) - y, 1.2)
    d = smin(d, d_abs, 1.35)

    # Crisp vertical linea alba center groove along X = 0
    d_linea = sd_tapered_capsule(x, y, z, 0.0, -15.6, 153.0, 0.0, -15.8, 185.0, 1.35, 1.55)
    d = smax(d, -d_linea, 0.75)

    # Subtle horizontal tendinous creases separating the 3 paired ab pillows
    for gz in (176.0, 167.0, 158.0):
        d_crease = sd_capsule(x, y, z, -8.8, -15.7, gz, 8.8, -15.7, gz, 1.25)
        d = smax(d, -d_crease, 0.70)

    # Subtle lateral linea semilunaris framing the 6-pack against obliques
    for sx in (-1.0, 1.0):
        d_semi = sd_tapered_capsule(
            x, y, z, sx * 10.0, -14.2, 156.0, sx * 11.2, -14.4, 183.5, 1.3, 1.4
        )
        d = smax(d, -d_semi, 0.90)

    # Clean small carved navel pit at (0.0, -14.8, 163.0)
    d_navel = sd_ellipsoid(x, y, z, 0.0, -14.8, 163.0, 1.55, 2.4, 1.85)
    d = smax(d, -d_navel, 0.50)

    # Natural athletic lumbar spinal groove in lower back
    d_lumbar = sd_tapered_capsule(x, y, z, 0.0, 15.8, 146.0, 0.0, 15.2, 178.0, 2.1, 2.0)
    d = smax(d, -d_lumbar, 1.5)

    return d


def _sculpt_chest_back_neck(x, y, z) -> np.ndarray:
    """Sculpt deep chest (ry=16.2), organic heroic pecs, sleek back, sloping traps & neck (Z=180..230)."""
    # --- Full 3D Athletic Ribcage Core (ry = 16.2, width ~57 at Z = 198) ---
    d = sd_ellipsoid(x, y, z, 0.0, 1.0, 198.5, 28.4, 16.2, 18.2)
    d_upper = sd_ellipsoid(x, y, z, 0.0, 0.8, 209.5, 26.2, 14.4, 9.8)
    d = smin(d, d_upper, 3.4)

    # --- Broad, Softly-Domed Organic Heroic Pectorals (Z = 186..209, mid-pec Z = 196) ---
    # Wide, shallowly-curved rotated ellipsoids angled subtly outward/upward toward anterior
    # deltoid and blended smoothly (smin k = 3.4) -> ZERO flat tile stickers & ZERO bullseyes!
    for sx in (-1.0, 1.0):
        d_pec_main = sd_rotated_ellipsoid(
            x, y, z, sx * 13.5, -11.9, 196.2, 13.5, 5.5, 9.2, rot=(-9.0, sx * -8.0, sx * 8.0)
        )
        # Upper-outer clavicular pec tie-in sweeping seamlessly into anterior deltoid
        d_pec_up = sd_rotated_ellipsoid(
            x, y, z, sx * 22.8, -8.8, 203.2, 9.0, 5.2, 6.2, rot=(-12.0, sx * -10.0, sx * 18.0)
        )
        d_pec = smin(d_pec_main, d_pec_up, 3.0)
        d = smin(d, d_pec, 3.4)

        # --- Sleek Athletic Upper Back: Raised/Smoothed Lats & Flattened Scapulae ---
        # Zero serratus rib-gills; zero circular scapula plates or mid-back bumps!
        d_lat = sd_rotated_ellipsoid(
            x, y, z, sx * 19.5, 6.4, 198.0, 8.2, 8.4, 18.0, rot=(6.0, sx * -14.0, sx * 10.0)
        )
        d_scap = sd_rotated_ellipsoid(
            x, y, z, sx * 12.2, 13.8, 204.0, 7.6, 2.0, 9.6, rot=(-4.0, sx * -8.0, sx * 12.0)
        )
        d = smin(d, d_lat, 4.2)
        d = smin(d, d_scap, 3.8)

        # --- Full Muscular Sloping Trapezius (ra = 7.6 -> rb = 5.2, Z = 219 up to Z = 228) ---
        # Eliminates any flat horizontal shoulder shelf and flows cleanly into the thicker neck!
        d_trap = sd_tapered_capsule(
            x, y, z, sx * 27.5, 1.8, 213.5, sx * 6.0, 1.6, 223.0, 7.6, 5.2
        )
        d = smin(d, d_trap, 3.2)

        # --- Gently Tucked Clavicles (r = 1.1, soft smin k = 2.6 — never protrudes like a pipe!) ---
        d_clav = sd_tapered_capsule(
            x, y, z, sx * 4.2, -11.0, 213.2, sx * 25.5, -5.2, 215.0, 1.1, 1.1
        )
        d = smin(d, d_clav, 2.6)

    # Full posterior trapezius neck-base bridge
    d_trap_back = sd_ellipsoid(x, y, z, 0.0, 5.2, 217.5, 14.5, 6.8, 6.2)
    d = smin(d, d_trap_back, 3.0)

    # Clean curved lower-pectoral undercut shelf at Z = 186 (~2.5-3.0v proud of upper abs)
    for sx in (-1.0, 1.0):
        d_under_in = sd_tapered_capsule(
            x, y, z, sx * 1.8, -17.6, 185.6, sx * 12.2, -17.9, 184.9, 1.50, 1.55
        )
        d_under_out = sd_tapered_capsule(
            x, y, z, sx * 12.2, -17.9, 184.9, sx * 23.2, -13.8, 187.5, 1.55, 1.35
        )
        d_under_pec = smin(d_under_in, d_under_out, 1.4)
        d = smax(d, -d_under_pec, 1.0)

    # Soft central sternal valley (|x| < 1.8, Z = 187..207)
    d_stern = sd_tapered_capsule(x, y, z, 0.0, -17.5, 187.5, 0.0, -16.4, 206.5, 1.55, 1.30)
    d = smax(d, -d_stern, 1.25)

    # Thoracic spinal groove along X = 0
    d_spine = sd_tapered_capsule(x, y, z, 0.0, 16.0, 178.0, 0.0, 17.6, 214.0, 2.0, 2.0)
    d = smax(d, -d_spine, 1.6)

    # Subtle suprasternal notch at (0.0, -11.2, 214.0)
    d_notch = sd_ellipsoid(x, y, z, 0.0, -11.2, 214.0, 2.2, 2.2, 2.0)
    d = smax(d, -d_notch, 1.0)

    # --- Shared Neck Junction Contract (LOCKED with head_hair.py, Z = 216..230.0) ---
    # Centered strictly at (X = 0.0, Y = 0.5):
    # rx = 10.8, ry = 10.5 at Z = 222 tapering linearly to rx = 10.0, ry = 9.8 at Z = 229,
    # cleanly capped at Z = 230.0.
    t_n = np.clip((z - np.float32(222.0)) * np.float32(1.0 / 7.0), np.float32(-0.86), np.float32(1.15))
    rx_neck = np.float32(10.8) - np.float32(0.8) * t_n
    ry_neck = np.float32(10.5) - np.float32(0.7) * t_n
    rm_neck = np.minimum(rx_neck, ry_neck)
    dy_n = y - np.float32(0.5)
    d_neck_cyl = (np.sqrt((x / rx_neck) ** 2 + (dy_n / ry_neck) ** 2) - np.float32(1.0)) * rm_neck
    d_neck = np.maximum(d_neck_cyl, np.maximum(np.float32(216.0) - z, z - np.float32(230.0)))

    # Subtle sternocleidomastoid (SCM) contours tucked neatly inside the contract envelope
    for sx in (-1.0, 1.0):
        d_scm = sd_tapered_capsule(
            x, y, z, sx * 2.8, -8.8, 214.5, sx * 7.6, -1.5, 227.5, 1.7, 1.5
        )
        d_neck = smin(d_neck, d_scm, 1.4)

    d = smin(d, d_neck, 2.6)

    # Enforce strict clean neck cap at Z = 230.0 (zero voxels above Z = 230 from body module)
    d = np.maximum(d, z - np.float32(230.0))
    return d


# -----------------------------------------------------------------------------
# Heroic Arms, Chunkier Forearms & ~1.35x Bolder Closed Fists (Arm-Only Slice!)
# -----------------------------------------------------------------------------

def _sculpt_arm(x, y, z, sx: float) -> np.ndarray:
    """Sculpt one heroic arm (deltoid Z=206/top 220 -> elbow Z=158 -> wrist Z=128 -> fist bottom Z=108)."""
    # --- 3-Head Sculpted Deltoids (center Z = 206, top Z = 220) ---
    d_delt_lat = sd_rotated_ellipsoid(
        x, y, z, sx * 36.2, 0.4, 206.5, 8.8, 9.4, 13.5, rot=(0.0, sx * -12.0, 0.0)
    )
    d_delt_ant = sd_rotated_ellipsoid(
        x, y, z, sx * 33.2, -5.8, 206.5, 7.4, 7.6, 11.2, rot=(-10.0, sx * -10.0, sx * -18.0)
    )
    d_delt_post = sd_rotated_ellipsoid(
        x, y, z, sx * 33.4, 6.2, 207.0, 7.4, 7.6, 11.2, rot=(10.0, sx * -10.0, sx * 18.0)
    )
    d = smin(d_delt_lat, d_delt_ant, 2.6)
    d = smin(d, d_delt_post, 2.6)

    # --- Thickened Upper Arm (+12%): Shoulder (+-35.5, 0.2, 202) -> Elbow (+-45.5, 3.2, 158) ---
    d_humerus = sd_tapered_capsule(
        x, y, z, sx * 35.5, 0.2, 202.0, sx * 45.5, 3.2, 158.0, 7.9, 6.9
    )
    # Full biceps peak (front)
    d_biceps = sd_rotated_ellipsoid(
        x, y, z, sx * 40.2, -2.4, 181.0, 6.2, 6.8, 14.8, rot=(-8.0, sx * -12.0, 0.0)
    )
    # Horseshoe triceps (lateral & long heads in back)
    d_tri_lat = sd_rotated_ellipsoid(
        x, y, z, sx * 43.8, 5.2, 182.5, 6.0, 6.5, 13.8, rot=(8.0, sx * -12.0, 0.0)
    )
    d_tri_long = sd_rotated_ellipsoid(
        x, y, z, sx * 38.8, 6.4, 184.5, 5.4, 5.9, 13.0, rot=(6.0, sx * -10.0, 0.0)
    )
    # Brachialis outer bulge separating biceps & triceps
    d_brach = sd_rotated_ellipsoid(
        x, y, z, sx * 45.4, 1.6, 170.0, 4.9, 5.4, 9.2, rot=(0.0, sx * -10.0, 0.0)
    )
    # Elbow olecranon point (Z = 158)
    d_elbow = sd_ellipsoid(x, y, z, sx * 45.8, 6.8, 157.5, 3.7, 4.0, 4.2)

    d_upper = smin(d_humerus, d_biceps, 2.2)
    d_upper = smin(d_upper, d_tri_lat, 2.2)
    d_upper = smin(d_upper, d_tri_long, 2.2)
    d_upper = smin(d_upper, d_brach, 2.0)
    d_upper = smin(d_upper, d_elbow, 1.8)

    d = smin(d, d_upper, 2.4)

    # --- Chunkier Heroic Forearm: Elbow (+-45.5, 3.2, 158) -> Wrist (+-43.2, -5.8, 128) ---
    d_forearm = sd_elliptic_capsule(
        x, y, z, sx * 45.5, 3.2, 158.0, sx * 43.2, -5.8, 128.0, 7.2, 7.5, 5.4, 5.8
    )
    # Strong brachioradialis bulge below outer elbow
    d_brachiorad = sd_rotated_ellipsoid(
        x, y, z, sx * 48.0, -1.0, 151.0, 6.0, 6.8, 13.0, rot=(-18.0, sx * 5.0, 0.0)
    )
    # Forearm flexor belly (inner-rear)
    d_flexor = sd_rotated_ellipsoid(
        x, y, z, sx * 42.6, 2.4, 148.5, 5.4, 6.2, 12.0, rot=(-16.0, sx * 6.0, 0.0)
    )
    # Subtle ulnar styloid bump at outer-back wrist
    d_ulna = sd_ellipsoid(x, y, z, sx * 47.0, -3.4, 129.0, 1.7, 1.9, 2.0)

    d_forearm = smin(d_forearm, d_brachiorad, 2.4)
    d_forearm = smin(d_forearm, d_flexor, 2.4)
    d_forearm = smin(d_forearm, d_ulna, 1.3)

    d = smin(d, d_forearm, 2.6)

    # --- ~1.35x Bolder Closed Hero Fist (Z = 108..128) ---
    # Metacarpal back-of-hand slab (rx=4.8, ry=7.0, rz=8.0; palms inward, thumbs forward along -Y)
    d_hand = sd_rotated_ellipsoid(
        x, y, z, sx * 44.0, -7.8, 121.0, 4.8, 7.0, 8.0, rot=(-12.0, sx * -4.0, 0.0)
    )
    # Bold palm heel pads (thenar front-inner, hypothenar rear-inner)
    d_thenar = sd_ellipsoid(x, y, z, sx * 40.4, -12.0, 120.5, 3.2, 3.8, 4.8)
    d_hypothen = sd_ellipsoid(x, y, z, sx * 41.4, -3.4, 120.0, 3.0, 3.4, 5.0)
    d_hand = smin(d_hand, d_thenar, 1.8)
    d_hand = smin(d_hand, d_hypothen, 1.8)

    # Chunky knuckle ridge + 4 curled RPG fingers (r = 1.9..2.1, bottom reaches Z = 108)
    # Hard minimum across fingers keeps crisp sculptural finger separation!
    finger_specs = (
        # (y_pos, z_knuckle, z_pip, z_tip, r_prox)
        (-13.2, 115.6, 110.9, 112.2, 2.05),  # Index
        ( -9.6, 115.0, 110.4, 111.8, 2.10),  # Middle (bottom reaches exact Z = 108)
        ( -6.0, 115.4, 110.9, 112.4, 2.00),  # Ring
        ( -2.6, 116.2, 112.0, 113.5, 1.90),  # Pinky
    )
    d_fingers = None
    for fy, z_kn, z_pip, z_tip, r_f in finger_specs:
        # MCP knuckle bump on outer ridge
        d_kn = sd_ellipsoid(x, y, z, sx * 46.2, fy, z_kn, 2.10, 1.95, 2.10)
        # Proximal phalanx descending from knuckle to PIP joint
        d_p1 = sd_tapered_capsule(
            x, y, z, sx * 45.8, fy, z_kn, sx * 45.3, fy - 0.5, z_pip, r_f, r_f * 0.94
        )
        # Curled middle + distal phalanx wrapping cleanly inward toward palm hollow
        d_p2 = sd_tapered_capsule(
            x, y, z, sx * 45.3, fy - 0.5, z_pip, sx * 39.2, fy - 0.1, z_tip, r_f * 0.94, r_f * 0.86
        )
        d_f = smin(d_kn, smin(d_p1, d_p2, 0.8), 0.8)
        d_fingers = d_f if d_fingers is None else np.minimum(d_fingers, d_f)

    d_hand = smin(d_hand, d_fingers, 1.0)

    # Bold hero thumb (2.6 -> 2.1 -> 1.9) tucked cleanly along the front/index side
    d_th1 = sd_tapered_capsule(
        x, y, z, sx * 41.2, -13.0, 121.5, sx * 38.8, -16.4, 116.2, 2.60, 2.15
    )
    d_th2 = sd_tapered_capsule(
        x, y, z, sx * 38.8, -16.4, 116.2, sx * 37.8, -14.8, 111.2, 2.15, 1.90
    )
    d_thumb = smin(d_th1, d_th2, 0.8)
    d_hand = smin(d_hand, d_thumb, 1.2)

    d = smin(d, d_hand, 2.2)
    return d


# -----------------------------------------------------------------------------
# Subtle Warm Skin Albedo Variation (Zero Fake Dark Stripes!)
# -----------------------------------------------------------------------------

def _compute_skin_rgb(x, y, z, mask: np.ndarray) -> np.ndarray:
    """Compute subtle warm muscular highlight lift & joint blush on occupied skin voxels.

    Returns (N, 3) linear float32 colors for the True entries of `mask`.
    """
    ix, iy, iz = np.where(mask)
    px = x[ix, 0, 0]
    py = y[0, iy, 0]
    pz = z[0, 0, iz]
    ax = np.abs(px)

    # Subtle warm muscular highlight lift (#EAA67B) on upper pecs, deltoids, quads, kneecaps
    w_hi = np.zeros(len(px), dtype=np.float32)

    # Upper pectorals
    w_hi = np.maximum(
        w_hi,
        np.exp(-(((ax - 14.0) / 11.5) ** 2 + ((py + 16.5) / 6.5) ** 2 + ((pz - 201.5) / 7.0) ** 2))
        * np.float32(0.55),
    )
    # Upper deltoid caps
    w_hi = np.maximum(
        w_hi,
        np.exp(-(((ax - 37.5) / 9.0) ** 2 + ((py + 1.0) / 8.5) ** 2 + ((pz - 211.0) / 8.5) ** 2))
        * np.float32(0.60),
    )
    # Front quadriceps sweep
    w_hi = np.maximum(
        w_hi,
        np.exp(-(((ax - 15.6) / 8.8) ** 2 + ((py + 11.2) / 6.8) ** 2 + ((pz - 108.0) / 15.0) ** 2))
        * np.float32(0.45),
    )
    # Proud kneecap top highlight
    w_hi = np.maximum(
        w_hi,
        np.exp(-(((ax - 15.1) / 4.5) ** 2 + ((py + 9.8) / 3.8) ** 2 + ((pz - 83.0) / 4.2) ** 2))
        * np.float32(0.50),
    )

    # Subtle warm skin blush (#DD8F65) on knuckles, elbows, knees
    w_blush = np.zeros(len(px), dtype=np.float32)
    # Knuckles & fingers
    w_blush = np.maximum(
        w_blush,
        np.exp(-(((ax - 45.0) / 5.8) ** 2 + ((py + 8.0) / 7.2) ** 2 + ((pz - 114.0) / 6.8) ** 2))
        * np.float32(0.52),
    )
    # Elbows (back/outer)
    w_blush = np.maximum(
        w_blush,
        np.exp(-(((ax - 46.0) / 6.0) ** 2 + ((py - 6.2) / 5.0) ** 2 + ((pz - 157.5) / 6.2) ** 2))
        * np.float32(0.50),
    )
    # Lower knee / patella border
    w_blush = np.maximum(
        w_blush,
        np.exp(-(((ax - 15.2) / 5.8) ** 2 + ((py + 8.2) / 4.8) ** 2 + ((pz - 79.5) / 4.8) ** 2))
        * np.float32(0.42),
    )

    col = (
        C_SKIN_BASE[None, :]
        + w_hi[:, None] * (C_SKIN_HI - C_SKIN_BASE)[None, :]
        + w_blush[:, None] * (C_SKIN_BLUSH - C_SKIN_BASE)[None, :]
    ).astype(np.float32)
    return col


# -----------------------------------------------------------------------------
# Clean Athletic Boxer-Briefs (ZERO Geometric Noise / Contour Rings, Arm-Free!)
# -----------------------------------------------------------------------------

def _sculpt_underwear(canvas: VoxelCanvas, sl_core, cx, cy, cz, d_core: np.ndarray) -> None:
    """Build clean flat-fronted athletic boxer-briefs (Z = 120..150) strictly from d_core.

    Uses ZERO sinusoidal geometric height displacement so curved pelvis surfaces never
    produce noisy grey contour rings; all soft fabric folds are purely albedo-only!
    """
    sub_u, ux, uy, uz = _local_slice(cx, cy, cz, -34.0, 34.0, -21.0, 22.0, 119.0, 151.5)
    if sub_u is None:
        return

    d_pelvis = d_core[sub_u]

    # Clean athletic front drape bridge across pelvis (Z = 127..149) so shorts hang with a
    # fuller cylindrical/flat-fronted profile and ZERO round crotch bullseye rings!
    d_front_panel = sd_rounded_box(ux, uy, uz, 0.0, -5.5, 138.2, 17.5, 10.8, 10.8, r=3.6)
    d_drape_hull = smin(d_pelvis - np.float32(1.60), d_front_panel, 2.2)

    # 1. Crisp 3-voxel waistband (Z = 147..150, #E2DBD3, proud +1.85v, zero geometric ripples!)
    d_wb_surf = smax(d_pelvis - np.float32(1.85), np.float32(-16.1) - uy, 0.5)
    d_wb_v = np.maximum(np.float32(147.0) - uz, uz - np.float32(150.0))
    d_waistband = smax(d_wb_surf, d_wb_v, 0.18)

    # 2. Clean fuller athletic boxer-brief main fabric (Z = 122..147.1, +1.60v proud)
    # Crisp flat-fronted plane at y = -16.0 (voxels flush at y = -15.5) -> ZERO bullseye contour rings!
    d_br_surf = smax(d_drape_hull, np.float32(-16.0) - uy, 0.55)
    d_br_v = np.maximum(np.float32(121.9) - uz, uz - np.float32(147.1))
    d_brief = smax(d_br_surf, d_br_v, 0.20)

    # 3. Clean horizontal leg hems (Z = 120..122, slightly proud +1.75v)
    d_hem_surf = smax(d_pelvis - np.float32(1.75), np.float32(-16.0) - uy, 0.55)
    d_hem_v = np.maximum(np.float32(120.0) - uz, uz - np.float32(122.1))
    d_hem = smax(d_hem_surf, d_hem_v, 0.18)

    d_cloth = np.minimum(d_waistband, np.minimum(d_brief, d_hem))
    # Crisp center daylight between left & right boxer-brief leg cuffs (Z = 120..124)
    d_hem_gap = sd_ellipsoid(ux, uy, uz, 0.0, 0.0, 120.0, 2.2, 18.0, 4.5)
    d_cloth = smax(d_cloth, -d_hem_gap, 0.45)
    cloth_mask = d_cloth <= np.float32(0.0)
    if not np.any(cloth_mask):
        return

    # Map sub_u slice back to global canvas slice
    g_sl = (
        slice(sl_core[0].start + sub_u[0].start, sl_core[0].start + sub_u[0].stop),
        slice(sl_core[1].start + sub_u[1].start, sl_core[1].start + sub_u[1].stop),
        slice(sl_core[2].start + sub_u[2].start, sl_core[2].start + sub_u[2].stop),
    )

    # Color only occupied cloth voxels with subtle ALBEDO-ONLY soft folds
    ix, iy, iz = np.where(cloth_mask)
    px = ux[ix, 0, 0]
    py = uy[0, iy, 0]
    pz = uz[0, 0, iz]

    # Gentle asymmetric albedo-only drape variation (uses signed px -> zero Rorschach symmetry)
    dr_albedo = (
        np.float32(0.45) * np.sin(px * np.float32(0.24) + pz * np.float32(0.07) + np.float32(0.6))
        + np.float32(0.30) * np.sin(
            px * np.float32(0.42) - pz * np.float32(0.09) + py * np.float32(0.14) - np.float32(1.0)
        )
        + np.float32(0.20) * np.cos(px * np.float32(0.18) + py * np.float32(0.26) + np.float32(0.3))
    )
    # Subtle asymmetric front fly stitch accent on anatomical left (x ~ +1.8, front only)
    fly_w = (
        np.exp(-((px - np.float32(1.8)) / np.float32(0.95)) ** 2)
        * (py < np.float32(-10.0)).astype(np.float32)
        * ((pz > np.float32(128.0)) & (pz < np.float32(146.5))).astype(np.float32)
        * np.float32(0.42)
    )
    fold_t = np.clip(
        np.float32(0.35) - np.float32(0.35) * dr_albedo + fly_w,
        np.float32(0.0),
        np.float32(1.0),
    )

    col = (
        C_BRIEF_BASE[None, :] + fold_t[:, None] * (C_BRIEF_FOLD - C_BRIEF_BASE)[None, :]
    ).astype(np.float32)

    # Clean horizontal cuffed leg hem tint (Z = 120..122.0)
    hem_mask = pz <= np.float32(122.0)
    col[hem_mask] = C_BRIEF_HEM

    # Subtle seam crease directly above leg hem (Z = 122.0..122.9)
    hem_seam = (pz > np.float32(122.0)) & (pz <= np.float32(122.9))
    col[hem_seam] = C_BRIEF_FOLD

    # Crisp horizontal seam directly below waistband (Z ~ 146.7)
    seam_w = np.exp(-((pz - np.float32(146.7)) / np.float32(0.55)) ** 2) * np.float32(0.72)
    col = col + seam_w[:, None] * (C_WAIST_SEAM - col)

    # Clean crisp 3-voxel waistband (Z = 147..150, #E2DBD3)
    wb_mask = pz >= np.float32(147.0)
    col[wb_mask] = C_WAISTBAND

    # Write cloth directly onto canvas (replaces exterior skin with MAT_CLOTH)
    canvas.occ[g_sl][cloth_mask] = True
    canvas.mat[g_sl][cloth_mask] = np.uint8(MAT_CLOTH)
    canvas.part[g_sl][cloth_mask] = np.uint8(PART_UNDERWEAR)
    canvas.rgb[g_sl][cloth_mask] = col


# -----------------------------------------------------------------------------
# Locked Hero V6 Male A Landmarks (300-Voxel Canonical Scale)
# -----------------------------------------------------------------------------

MALE_V6_LANDMARKS: dict[str, float | tuple[float, ...]] = {
    "ANKLE_Z": 18.0,
    "MID_CALF_Z": 56.0,
    "KNEE_Z": 82.0,
    "CROTCH_Z": 120.0,
    "WAISTBAND_Z": 150.0,
    "NAVEL_Z": 163.0,
    "WAIST_Z": 171.0,
    "LOWER_PEC_Z": 186.0,
    "MID_PEC_Z": 195.0,
    "DELTOID_Z": 206.0,
    "SHOULDER_TOP_Z": 220.0,
    "COLLAR_Z": 222.0,
    "NECK_TOP_Z": 230.0,
    "ELBOW_Z": 158.0,
    "WRIST_Z": 128.0,
    "FIST_MIN_Z": 108.0,
    "CRANIUM_CENTER": (0.0, 1.5, 257.4),
    "CRANIUM_RADII": (18.5, 19.6, 20.4),
    "EYE_Z": (244.5, 250.5),
    "BROW_Z": (252.0, 254.5),
}


# -----------------------------------------------------------------------------
# Public Entry Point
# -----------------------------------------------------------------------------

def sculpt_male_body(
    canvas: VoxelCanvas,
    underwear: bool = True,
    return_sdfs: bool = False,
) -> dict | None:
    """Sculpt IdleRealm Hero V6 Male Figure A athletic physique (Z = 0..230) onto `canvas`.

    Parameters
    ----------
    canvas : VoxelCanvas
        Target 300-voxel sculpting canvas (1 unit = 1 voxel, Z = 0 floor sole).
    underwear : bool, default True
        When True, sculpts clean flat-fronted off-white athletic boxer-briefs (Z = 120..150)
        strictly from the pelvis/thigh SDF (isolated from arms/wrists/fists).
    return_sdfs : bool, default False
        When True, returns a rig dictionary containing the region-isolated float32 SDF
        buffers (`sl_core`/`d_core`, `sl_arm_l`/`d_arm_l`, `sl_arm_r`/`d_arm_r`) and
        locked `landmarks` for modular equipment layering. When False, returns None.
    """
    # ------------------------------------------------------------------
    # 1. Core Torso + Pelvis + Legs + Feet + Neck Buffer (Strictly Arm-Free!)
    # ------------------------------------------------------------------
    sl_core, x_c, y_c, z_c = canvas.bbox_slice(-38.0, 38.0, -25.0, 24.0, 0.0, 232.0)
    if sl_core is None:
        return None

    cx = x_c[:, 0, 0]
    cy = y_c[0, :, 0]
    cz = z_c[0, 0, :]
    d_core = np.full((len(cx), len(cy), len(cz)), np.float32(1e4), dtype=np.float32)

    # 1a. Feet (left & right evaluated in tiny tight slices)
    for sx in (-1.0, 1.0):
        xmin = 6.0 if sx > 0 else -27.5
        xmax = 27.5 if sx > 0 else -6.0
        sub, lx, ly, lz = _local_slice(cx, cy, cz, xmin, xmax, -24.0, 12.0, 0.0, 25.0)
        if sub is not None:
            d_core[sub] = np.minimum(d_core[sub], _sculpt_foot(lx, ly, lz, sx))

    # 1b. Calves, Knees & Thighs (left & right evaluated separately for crisp inner-leg daylight)
    for sx in (-1.0, 1.0):
        xmin = 0.0 if sx > 0 else -32.0
        xmax = 32.0 if sx > 0 else 0.0
        sub, lx, ly, lz = _local_slice(cx, cy, cz, xmin, xmax, -18.0, 18.0, 16.0, 140.0)
        if sub is not None:
            d_leg = _sculpt_leg(lx, ly, lz, sx)
            d_core[sub] = smin(d_core[sub], d_leg, 2.4)

    # 1c. Pelvis, Glutes, Waist, Obliques & Flat-Fronted 6-Pack Abs
    sub, lx, ly, lz = _local_slice(cx, cy, cz, -34.0, 34.0, -20.0, 22.0, 118.0, 198.0)
    if sub is not None:
        d_pwa = _sculpt_pelvis_waist_abs(lx, ly, lz)
        d_core[sub] = smin(d_core[sub], d_pwa, 3.0)

    # 1d. Heroic Deep Chest, Flat-Fronted Pecs, Sleek Back, Sloping Traps & Shared Neck Junction
    sub, lx, ly, lz = _local_slice(cx, cy, cz, -37.5, 37.5, -22.0, 23.0, 178.0, 232.0)
    if sub is not None:
        d_cbn = _sculpt_chest_back_neck(lx, ly, lz)
        d_core[sub] = smin(d_core[sub], d_cbn, 3.2)
        # Re-enforce strict Z <= 230.0 neck cap after smooth union
        d_core[sub] = np.maximum(d_core[sub], lz - np.float32(230.0))

    # Paint Core Skin onto canvas
    core_mask = d_core <= np.float32(0.0)
    if np.any(core_mask):
        core_rgb = _compute_skin_rgb(x_c, y_c, z_c, core_mask)
        canvas.occ[sl_core][core_mask] = True
        canvas.mat[sl_core][core_mask] = np.uint8(MAT_SKIN)
        canvas.part[sl_core][core_mask] = np.uint8(PART_BODY)
        canvas.rgb[sl_core][core_mask] = core_rgb

    # ------------------------------------------------------------------
    # 2. Heroic Arms & Bolder Closed Fists (Smooth-Blended at Shoulder Z >= 184!)
    # ------------------------------------------------------------------
    sl_arm_l = d_arm_l = None
    sl_arm_r = d_arm_r = None
    for sx in (-1.0, 1.0):
        ax_min = 21.0 if sx > 0 else -60.0
        ax_max = 60.0 if sx > 0 else -21.0
        sl_arm, ax, ay, az = canvas.bbox_slice(ax_min, ax_max, -22.0, 20.0, 104.0, 226.0)
        if sl_arm is None:
            continue

        d_arm = _sculpt_arm(ax, ay, az, sx)

        # Smooth-blend deltoid/axilla organically into chest/traps down to Z = 184 (k = 3.6)
        # Zero dark vertical deltopectoral trench; crisp daylight preserved below armpit!
        ox0 = max(sl_arm[0].start, sl_core[0].start)
        ox1 = min(sl_arm[0].stop, sl_core[0].stop)
        oy0 = max(sl_arm[1].start, sl_core[1].start)
        oy1 = min(sl_arm[1].stop, sl_core[1].stop)
        iz_sh = int(np.searchsorted(canvas.zs, 184.0, side="left"))
        oz0 = max(sl_arm[2].start, sl_core[2].start, iz_sh)
        oz1 = min(sl_arm[2].stop, sl_core[2].stop)

        if ox0 < ox1 and oy0 < oy1 and oz0 < oz1:
            sl_a_ov = (
                slice(ox0 - sl_arm[0].start, ox1 - sl_arm[0].start),
                slice(oy0 - sl_arm[1].start, oy1 - sl_arm[1].start),
                slice(oz0 - sl_arm[2].start, oz1 - sl_arm[2].start),
            )
            sl_c_ov = (
                slice(ox0 - sl_core[0].start, ox1 - sl_core[0].start),
                slice(oy0 - sl_core[1].start, oy1 - sl_core[1].start),
                slice(oz0 - sl_core[2].start, oz1 - sl_core[2].start),
            )
            d_arm[sl_a_ov] = smin(d_core[sl_c_ov], d_arm[sl_a_ov], 3.6)

        arm_mask = d_arm <= np.float32(0.0)
        if np.any(arm_mask):
            arm_rgb = _compute_skin_rgb(ax, ay, az, arm_mask)
            canvas.occ[sl_arm][arm_mask] = True
            canvas.mat[sl_arm][arm_mask] = np.uint8(MAT_SKIN)
            canvas.part[sl_arm][arm_mask] = np.uint8(PART_BODY)
            canvas.rgb[sl_arm][arm_mask] = arm_rgb

        if return_sdfs:
            if sx > 0:
                sl_arm_l, d_arm_l = sl_arm, d_arm
            else:
                sl_arm_r, d_arm_r = sl_arm, d_arm

    # ------------------------------------------------------------------
    # 3. Clean Athletic Boxer-Briefs (Strictly from Arm-Free d_core!)
    # ------------------------------------------------------------------
    if underwear:
        _sculpt_underwear(canvas, sl_core, cx, cy, cz, d_core)

    if return_sdfs:
        return {
            "sl_core": sl_core,
            "d_core": d_core,
            "sl_arm_l": sl_arm_l,
            "d_arm_l": d_arm_l,
            "sl_arm_r": sl_arm_r,
            "d_arm_r": d_arm_r,
            "landmarks": dict(MALE_V6_LANDMARKS),
        }
    return None
