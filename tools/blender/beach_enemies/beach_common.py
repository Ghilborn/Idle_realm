"""Beach Enemies — High-Detail 300-Voxel Dark Gothic Coastal Helpers (VOX_SIZE = 0.0055).

Canonical Coordinate Contract (300-voxel Hero V6 scale, 0.0055 u/vox -> 300v = 1.65u):
    - -Y: front facing viewer
    - +Y: back
    - +X: character's anatomical left (viewer's right in front view)
    - -X: character's anatomical right (viewer's left in front view)
    - +Z: up (Z = 0 ground plane)
"""

from __future__ import annotations

import math
import os
import sys
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import (
    VoxelCanvas,
    MAT_EMPTY,
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_STEEL,
    MAT_GOLD,
    MAT_EMISSIVE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_box,
    sd_rounded_box,
    bake_stylized_shading,
)
from hero_v6.head_hair import PART_HAIR, PART_EYE, PART_BROW, PART_HEAD
from meadow_neon_v2.animals.voxel_sculpt import value_noise_3d, palette_lookup

# Canonical Hero V6 voxel size (300v * 0.0055 = 1.650u)
VOX_SIZE_V6 = 0.0055

# Semantic Material Aliases
MAT_FLESH = MAT_SKIN
MAT_RAG = MAT_CLOTH
MAT_LEATH = MAT_LEATHER
MAT_IRON = MAT_STEEL
MAT_BRASS = MAT_GOLD
MAT_GLOW = MAT_EMISSIVE
MAT_BONE = MAT_LEATHER
MAT_WOOD = MAT_LEATHER

# -----------------------------------------------------------------------------
# High-Contrast Dark Gothic Coastal Palettes
# -----------------------------------------------------------------------------

# Bloated pale-blue drowned corpse skin
DROWNED_SKIN_PAL = ["#415763", "#587382", "#7492a1", "#93b1bf", "#b5ced9"]
DROWNED_DARK_SKIN_PAL = ["#26353e", "#384c57", "#4d6470", "#657e8a"]
DROWNED_VOID_PAL = ["#0a0e12", "#12181f", "#1b242e"]

# Deep near-black wet oilskin & slate-teal sea coats (high contrast vs pale barnacles!)
OILSKIN_PAL = ["#12161a", "#1b2126", "#262e35", "#343e47", "#45515c"]
SEA_COAT_TEAL_PAL = ["#101f20", "#193031", "#234344", "#305859", "#406e6f"]
WOOL_TUNIC_PAL = ["#313330", "#454843", "#5b5f58", "#737870", "#8a9087"]
SALT_HOOD_PAL = ["#364044", "#4a575c", "#617177", "#7c8d94"]
TROUSER_WET_PAL = ["#14171a", "#1f2328", "#2d333a", "#3e464f"]

# Rich weathered leather, wet timber, rope, kelp
LEATHER_WET_PAL = ["#1c120c", "#2d1d13", "#422b1d", "#593b27", "#704c34"]
ROPE_PAL = ["#544632", "#705e44", "#8f7958", "#ad956f"]
WOOD_WET_PAL = ["#1e150e", "#332318", "#4a3424", "#634731", "#7d5c41"]
KELP_PAL = ["#101f0f", "#1a3017", "#264521", "#355c2d", "#47733c"]

# Pitted rusted iron, dark iron & tarnished brass
RUST_IRON_PAL = ["#2b1a13", "#47291c", "#693b25", "#8a4d2f", "#52555c"]
DARK_IRON_PAL = ["#1a1e24", "#292f38", "#3d4552", "#556070", "#738094"]
BRASS_PAL = ["#4d3b1e", "#6e552c", "#94743d", "#bd9852"]

# Chalky pale bone-white volcanic barnacles, pitch-black craters, dark violet-black mussels
BARNACLE_PAL = ["#999488", "#bab4a6", "#d6d0c3", "#ebe6db", "#f7f4ec"]
BARNACLE_CORE_PAL = ["#0e1012", "#181b1f", "#262a30"]
MUSSEL_PAL = ["#0e0f1a", "#17192b", "#242742", "#353a5e"]
REEF_STONE_PAL = ["#1d2024", "#2d3238", "#40464f", "#565e69"]

# Ghostly teal storm-lantern glow
LANTERN_GLOW_PAL = ["#189488", "#2fd1c2", "#68f5e6", "#c4fff8"]

# Grizzled salt-grey sailor beard
BEARD_SALT_PAL = ["#22262b", "#353b42", "#4c545e", "#68727d", "#88929e"]


# -----------------------------------------------------------------------------
# High-Detail 300v Sculpting Primitives
# -----------------------------------------------------------------------------

def mottled_fill_v6(
    canvas: VoxelCanvas,
    sl,
    x, y, z,
    mask: np.ndarray,
    hex_stops: list[str],
    mat: int,
    part: int = 1,
    scale=(6.5, 6.5, 6.5),
    seed: int = 7,
    z_grad: float = 0.0,
    z_ref: float = 150.0,
    overwrite: bool = True,
):
    """Fill SDF mask with crisp, subtle 300v material variation (no muddy speckle)."""
    if not np.any(mask):
        return
    bx, by, bz = np.broadcast_arrays(x, y, z)
    n1 = value_noise_3d(bx, by, bz, scale=scale, seed=seed)
    n2 = value_noise_3d(bx, by, bz, scale=(scale[0] * 0.45, scale[1] * 0.45, scale[2] * 0.45), seed=seed + 71)
    t = n1 * np.float32(0.65) + n2 * np.float32(0.35)
    if abs(z_grad) > 1e-6:
        t = t + (bz - np.float32(z_ref)) * np.float32(z_grad)
    t = np.clip(t, np.float32(0.0), np.float32(1.0))
    cols = palette_lookup(t, hex_stops)
    canvas.fill_mask(sl, mask, color=cols, mat=mat, part=part, overwrite=overwrite)


def add_capsule_v6(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    r_a: float,
    r_b: float | None = None,
    pal: list[str] = DROWNED_SKIN_PAL,
    mat: int = MAT_FLESH,
    part: int = 1,
    seed: int = 11,
    scale=(6.5, 6.5, 6.5),
    overwrite: bool = True,
):
    rb = r_a if r_b is None else r_b
    rmax = max(r_a, rb) + 3.0
    sl, x, y, z = canvas.bbox_slice(
        min(a[0], b[0]) - rmax, max(a[0], b[0]) + rmax,
        min(a[1], b[1]) - rmax, max(a[1], b[1]) + rmax,
        min(a[2], b[2]) - rmax, max(a[2], b[2]) + rmax,
    )
    if sl is None:
        return
    d = sd_tapered_capsule(x, y, z, a[0], a[1], a[2], b[0], b[1], b[2], r_a, rb)
    mottled_fill_v6(canvas, sl, x, y, z, d <= np.float32(0.0), pal, mat, part=part, scale=scale, seed=seed, overwrite=overwrite)


def add_ellipsoid_v6(
    canvas: VoxelCanvas,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    pal: list[str],
    mat: int,
    part: int = 1,
    seed: int = 17,
    scale=(6.5, 6.5, 6.5),
    overwrite: bool = True,
):
    cx, cy, cz = center
    rx, ry, rz = radii
    sl, x, y, z = canvas.bbox_slice(cx - rx - 3, cx + rx + 3, cy - ry - 3, cy + ry + 3, cz - rz - 3, cz + rz + 3)
    if sl is None:
        return
    d = sd_ellipsoid(x, y, z, cx, cy, cz, rx, ry, rz)
    mottled_fill_v6(canvas, sl, x, y, z, d <= np.float32(0.0), pal, mat, part=part, scale=scale, seed=seed, overwrite=overwrite)


def add_barnacle_cluster_v6(
    canvas: VoxelCanvas,
    center: tuple[float, float, float],
    normal: tuple[float, float, float],
    count: int = 6,
    r_base: float = 6.5,
    height: float = 11.0,
    spread: float = 12.0,
    part: int = 2,
    seed: int = 41,
):
    """True 300v hollow volcanic-cone barnacles with ridged limestone shells & pitch-black craters."""
    rng = np.random.default_rng(seed)
    nx, ny, nz = normal
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nx, ny, nz = nx / nl, ny / nl, nz / nl

    ref = (0.0, 0.0, 1.0) if abs(nz) < 0.85 else (1.0, 0.0, 0.0)
    tx = ny * ref[2] - nz * ref[1]
    ty = nz * ref[0] - nx * ref[2]
    tz = nx * ref[1] - ny * ref[0]
    tl = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-6
    tx, ty, tz = tx / tl, ty / tl, tz / tl
    bx = ny * tz - nz * ty
    by = nz * tx - nx * tz
    bz = nx * ty - ny * tx

    for i in range(count):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        dist = 0.0 if i == 0 else rng.uniform(0.35, 1.0) * spread
        off_t = math.cos(ang) * dist
        off_b = math.sin(ang) * dist
        rb = r_base * (1.22 if i == 0 else rng.uniform(0.50, 0.95))
        rt = rb * rng.uniform(0.48, 0.64)
        h = height * (1.20 if i == 0 else rng.uniform(0.50, 0.95))

        tilt_t = rng.uniform(-0.24, 0.24)
        tilt_b = rng.uniform(-0.24, 0.24)
        dx = nx + tx * tilt_t + bx * tilt_b
        dy = ny + ty * tilt_t + by * tilt_b
        dz = nz + tz * tilt_t + bz * tilt_b
        dl = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
        dx, dy, dz = dx / dl, dy / dl, dz / dl

        p0 = (
            center[0] + tx * off_t + bx * off_b - dx * 2.5,
            center[1] + ty * off_t + by * off_b - dy * 2.5,
            center[2] + tz * off_t + bz * off_b - dz * 2.5,
        )
        p1 = (p0[0] + dx * h, p0[1] + dy * h, p0[2] + dz * h)

        # Build cone shell with subtle vertical flutes + carved hollow mouth
        rmax = rb + 4.0
        sl, x, y, z = canvas.bbox_slice(
            min(p0[0], p1[0]) - rmax, max(p0[0], p1[0]) + rmax,
            min(p0[1], p1[1]) - rmax, max(p0[1], p1[1]) + rmax,
            min(p0[2], p1[2]) - rmax, max(p0[2], p1[2]) + rmax,
        )
        if sl is None:
            continue

        rx = x - np.float32(p0[0])
        ry = y - np.float32(p0[1])
        rz = z - np.float32(p0[2])
        u = rx * np.float32(dx) + ry * np.float32(dy) + rz * np.float32(dz)
        # Radial vector perpendicular to cone axis
        px = rx - u * np.float32(dx)
        py = ry - u * np.float32(dy)
        pz = rz - u * np.float32(dz)
        rad = np.sqrt(px * px + py * py + pz * pz + np.float32(1e-6))

        t_h = np.clip(u * np.float32(1.0 / max(h, 1.0)), np.float32(0.0), np.float32(1.0))
        # Subtle 6-flute volcanic shell ridge
        ang_flute = np.arctan2(
            px * np.float32(bx) + py * np.float32(by) + pz * np.float32(bz),
            px * np.float32(tx) + py * np.float32(ty) + pz * np.float32(tz),
        )
        flute = np.float32(0.85) * np.cos(ang_flute * np.float32(6.0) + np.float32(i))
        r_outer = np.float32(rb) * (np.float32(1.0) - t_h) + np.float32(rt) * t_h + flute * (np.float32(1.0) - t_h * np.float32(0.4))

        in_cone = (u >= np.float32(0.0)) & (u <= np.float32(h)) & (rad <= r_outer)
        # Carve deep pitch-black hollow crater into top 40% of cone
        in_crater = (u >= np.float32(h * 0.58)) & (u <= np.float32(h + 1.5)) & (rad <= np.float32(rt * 0.62))
        shell_m = in_cone & (~in_crater)
        crater_floor = (u >= np.float32(h * 0.50)) & (u <= np.float32(h * 0.68)) & (rad <= np.float32(rt * 0.62))

        mottled_fill_v6(canvas, sl, x, y, z, shell_m, BARNACLE_PAL, MAT_BONE, part=part, scale=(4.5, 4.5, 4.5), seed=seed + i * 13)
        mottled_fill_v6(canvas, sl, x, y, z, crater_floor, BARNACLE_CORE_PAL, MAT_RAG, part=part, scale=(3.5, 3.5, 3.5), seed=seed + i * 29)
        # Actually hollow out the very top rim opening so it catches real Cycles AO shadow!
        carve_m = (u >= np.float32(h * 0.70)) & (u <= np.float32(h + 1.0)) & (rad <= np.float32(rt * 0.52))
        if np.any(carve_m):
            canvas.occ[sl][carve_m] = False


def add_mussel_cluster_v6(
    canvas: VoxelCanvas,
    center: tuple[float, float, float],
    count: int = 6,
    spread: float = 9.0,
    part: int = 2,
    seed: int = 73,
):
    """Dark blue-black wet mussel shells clinging in tight gothic clusters."""
    rng = np.random.default_rng(seed)
    for i in range(count):
        ox = rng.uniform(-spread, spread)
        oy = rng.uniform(-spread, spread)
        oz = rng.uniform(-spread * 0.8, spread * 0.8)
        p0 = (center[0] + ox, center[1] + oy, center[2] + oz)
        p1 = (
            p0[0] + rng.uniform(-4.5, 4.5),
            p0[1] + rng.uniform(-4.5, 4.5),
            p0[2] - rng.uniform(4.0, 8.5),
        )
        add_capsule_v6(
            canvas, p0, p1, 3.0, 1.3,
            pal=MUSSEL_PAL, mat=MAT_LEATH, part=part, seed=seed + i * 17, scale=(4.0, 4.0, 4.0),
        )


def add_kelp_drape_v6(
    canvas: VoxelCanvas,
    start: tuple[float, float, float],
    length: float = 38.0,
    drift: tuple[float, float] = (0.0, -3.0),
    radius: float = 2.6,
    part: int = 2,
    seed: int = 31,
):
    """Hanging wet dark kelp ribbon with organic wave at 300v scale."""
    steps = 7
    pts = []
    for i in range(steps + 1):
        t = i / steps
        wave_x = math.sin(t * math.pi * 2.2 + seed) * 3.4
        wave_y = math.cos(t * math.pi * 1.8 + seed * 0.5) * 2.4
        pts.append((
            start[0] + drift[0] * t + wave_x * t,
            start[1] + drift[1] * t + wave_y * t,
            start[2] - length * t,
        ))
    for i in range(steps):
        ra = radius * (1.0 - 0.38 * (i / steps))
        rb = radius * (1.0 - 0.38 * ((i + 1) / steps))
        add_capsule_v6(
            canvas, pts[i], pts[i + 1], ra, rb,
            pal=KELP_PAL, mat=MAT_RAG, part=part, seed=seed + i * 7, scale=(4.5, 4.5, 4.5),
        )


def add_chain_v6(
    canvas: VoxelCanvas,
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    link_r: float = 2.8,
    part: int = 2,
    seed: int = 55,
):
    """True 300v rusted iron chain with alternating wide/narrow interlocking links."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    dist = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    n_links = max(3, int(dist / (link_r * 2.2)))
    for i in range(n_links):
        t0 = i / n_links
        t1 = (i + 1) / n_links
        p0 = (a[0] + dx * t0, a[1] + dy * t0, a[2] + dz * t0)
        p1 = (a[0] + dx * t1, a[1] + dy * t1, a[2] + dz * t1)
        r = link_r * (1.18 if i % 2 == 0 else 0.78)
        add_capsule_v6(
            canvas, p0, p1, r, r,
            pal=RUST_IRON_PAL, mat=MAT_IRON, part=part, seed=seed + i * 5, scale=(4.0, 4.0, 4.0),
        )


def apply_drowned_undead_face_and_skin(canvas: VoxelCanvas, seed: int = 19):
    """Transform Hero V6 living human skin/head into a dark gothic drowned sailor corpse."""
    # 1. Remove Hero V6's spiky living hair so medieval hoods/caps sit cleanly
    hair_m = canvas.occ & (canvas.part == np.uint8(PART_HAIR))
    if np.any(hair_m):
        canvas.occ[hair_m] = False

    # 2. Recolor all Hero V6 skin to bloated pale-blue drowned corpse tones (preserving shading!)
    skin_m = canvas.occ & (canvas.mat == np.uint8(MAT_SKIN))
    if np.any(skin_m):
        # Extract luminance from Hero V6's anatomical shading and remap onto drowned pale-blue ramp
        lum = (
            canvas.rgb[skin_m, 0] * np.float32(0.299)
            + canvas.rgb[skin_m, 1] * np.float32(0.587)
            + canvas.rgb[skin_m, 2] * np.float32(0.114)
        )
        t = np.clip(lum * np.float32(1.45), np.float32(0.08), np.float32(0.95))
        canvas.rgb[skin_m] = palette_lookup(t, DROWNED_SKIN_PAL)

    # 3. Deepen eye sockets & add ghostly pale-teal corpse eye glints at Hero V6 eye landmarks (Z=245..251)
    for ex in (-6.8, 6.8):
        add_ellipsoid_v6(canvas, (ex, -16.8, 247.5), (4.6, 4.0, 4.2), DROWNED_VOID_PAL, MAT_RAG, PART_EYE, seed=seed + int(ex))
        add_ellipsoid_v6(canvas, (ex, -19.2, 247.8), (1.8, 1.8, 1.6), LANTERN_GLOW_PAL, MAT_GLOW, PART_EYE, seed=seed + 10 + int(ex))

    # 4. Dark hollow slack drowned mouth
    add_ellipsoid_v6(canvas, (0.0, -17.2, 236.2), (5.8, 3.6, 3.6), DROWNED_VOID_PAL, MAT_RAG, PART_HEAD, seed=seed + 25)


def darken_crevices_v6(canvas: VoxelCanvas, strength: float = 0.28):
    """Enhance voxel cavity/crevice contrast so folds, barnacles, and planks read crisply."""
    occ = canvas.occ
    # Count 6-connected occupied neighbors
    nbr = np.zeros(occ.shape, dtype=np.uint8)
    nbr[1:, :, :] += occ[:-1, :, :]
    nbr[:-1, :, :] += occ[1:, :, :]
    nbr[:, 1:, :] += occ[:, :-1, :]
    nbr[:, :-1, :] += occ[:, 1:, :]
    nbr[:, :, 1:] += occ[:, :, :-1]
    nbr[:, :, :-1] += occ[:, :, 1:]

    # Exposed voxels with 4 or 5 neighbors are inside tight crevices -> darken!
    crevice = occ & (nbr >= np.uint8(4)) & (nbr < np.uint8(6)) & (canvas.mat != np.uint8(MAT_EMISSIVE))
    if np.any(crevice):
        factor = np.where(nbr[crevice] == np.uint8(5), np.float32(1.0 - strength), np.float32(1.0 - strength * 0.5))
        canvas.rgb[crevice] *= factor[:, None]
