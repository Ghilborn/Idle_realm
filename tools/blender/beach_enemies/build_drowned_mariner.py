"""Drowned Mariner (beach / shipwreck enemy): a 600-voxel-high, part-by-part voxel sculpt on a VoxelCanvas.

Design reference: reference_art/enemies/beach/drowned_sailor_reference.png (guides proportions, palette and the
set of props; the shapes and every detail are sculpted, nothing is extruded or copied from the image).

Units: the sculpt is authored in REFERENCE PIXELS (1 px = K voxels, K = 600 / 439, so the hood tip lands on voxel
600). x = reference column - 205 (anatomical left is +X), z = 505 - reference row (feet on 0), -Y is the front.
Voxel size is 0.003 u (the swamp enemies use 0.012), so the figure stands ~1.8 u tall.

Parts (rig ids): pelvis, torso, head, arm_r, arm_l, leg_r, leg_l, coat, hood, anchor, lantern.
Run through tools/blender/beach_enemies/render_tier1_mariner.py with `blender -b`.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

_BLENDER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from swamp_enemies.swamp_common import (  # noqa: E402
    VoxelCanvas, MAT_SKIN, MAT_CLOTH, MAT_LEATHER, MAT_STEEL, MAT_EMISSIVE,
    hex_to_lin, sd_ellipsoid, sd_capsule, sd_tapered_capsule, sd_rounded_box, bake_undead_tactile_shading,
)

# MARINER_HEIGHT_VOX: voxel height of the figure (600 = 0.003 u voxels; 300 = 1/168 u, the game standard)
HEIGHT_VOX = float(os.environ.get('MARINER_HEIGHT_VOX', '302.4'))
K = (HEIGHT_VOX / 439.0) * (600.0 / 618.0)
VOX = 1.8 / HEIGHT_VOX  # 302.4 -> exactly 1/168 u
CX = 205
PARTS = ["pelvis", "torso", "head", "arm_r", "arm_l", "leg_r", "leg_l", "coat", "hood", "anchor", "lantern"]
PID = {n: i + 1 for i, n in enumerate(PARTS)}

PAL = {k: hex_to_lin(v) for k, v in dict(
    coat="#59453a", coat_hi="#7b6347", lapel="#65503c", coat_lo="#33291f", coat_wet="#2b3a38", salt="#b4c4c6", barnacle="#c9d0cc", shell="#d8c9b0",
    hood="#566358", hood_dk="#363f3b", hood_hi="#6f7d70", skin="#8ea9a8", skin_dk="#4a6362", bone="#d1cfba", gum="#3a2226",
    shirt="#65573f", shirt_dk="#4d4233", belt="#2a2019", strap="#6a4a30", brass="#a68a43", brass_dk="#6b5a2c",
    pants="#2e3d3b", pants_hi="#555a47", boot="#4a3626", boot_dk="#2a1e16", boot_hi="#6a5039",
    ghost="#8dc5dd", ghost_dk="#4e7e98", ghost_hi="#bfe6f2",
    rust="#7e4629", rust_lt="#a96a3d", rust_dk="#4f2c1b", rust_black="#2b1a12",
    weed="#2e6a35", weed_dk="#1c4222", iron="#2a2c2e", iron_lt="#454a4d", glass="#5dffd9", glass_core="#d8fff4",
    rope="#8a7550", rope_dk="#5a4a30", lamp_teal="#2aa896",
).items()}


def _hash(x, y, z, seed=0.0):
    h = np.sin(x * 12.9898 + y * 78.233 + z * 37.719 + seed) * 43758.5453
    return (h - np.floor(h)).astype(np.float32)


def blob(x, y, z, scale, seed=0.0):
    xs, ys, zs = x / scale, y / scale, z / scale
    xi, yi, zi = np.floor(xs), np.floor(ys), np.floor(zs)
    xf, yf, zf = xs - xi, ys - yi, zs - zi
    xf, yf, zf = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf), zf * zf * (3 - 2 * zf)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (xf if dx else 1 - xf) * (yf if dy else 1 - yf) * (zf if dz else 1 - zf)
                out = out + w * _hash(xi + dx, yi + dy, zi + dz, seed)
    return out


def lerp(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)[..., None]


def tint_to(col, target, t):
    return lerp(col, np.broadcast_to(target, col.shape), t)


class Sculptor:
    """All coordinates in reference pixels; the canvas grid is K times denser."""

    def __init__(self, cv: VoxelCanvas):
        self.cv = cv
        self.xf = None      # (scale, pivot_z, dz): model -> world  z' = pivot + s*(z-pivot) + dz (x, y scaled about 0)

    def _fw(self, bb):
        if self.xf is None:
            return bb
        s, pz, dz = self.xf
        return (bb[0] * s, bb[1] * s, bb[2] * s, bb[3] * s, pz + s * (bb[4] - pz) + dz, pz + s * (bb[5] - pz) + dz)

    def _inv(self, x, y, z):
        if self.xf is None:
            return x, y, z
        s, pz, dz = self.xf
        return x / s, y / s, pz + (z - dz - pz) / s

    def put(self, bb, sd, color, mat, part, jitter=0.05, tint=None, keep=None, bump=None, seed=0.0):
        sl, xv, yv, zv = self.cv.bbox_slice(*[v * K for v in self._fw(bb)], pad=2.0)
        if sl is None:
            return
        x, y, z = self._inv(xv / K, yv / K, zv / K)
        d = sd(x, y, z)
        if bump:
            d = d + bump[0] * (2 * blob(x, y, z, bump[1], seed) - 1)
        mask = d < 0
        if keep is not None:
            mask = mask & keep(x, y, z)
        if not mask.any():
            return
        col = np.broadcast_to(np.asarray(color, np.float32), mask.shape + (3,)).copy()
        col *= (1.0 + jitter * (2 * _hash(xv, yv, zv, seed) - 1))[..., None]
        if tint is not None:
            col = tint(col, x, y, z)
        self.cv.fill_mask(sl, mask, color=col, mat=mat, part=PID[part])

    def carve(self, bb, sd):
        sl, xv, yv, zv = self.cv.bbox_slice(*[v * K for v in self._fw(bb)], pad=2.0)
        if sl is not None:
            self.cv.carve_mask(sl, sd(*self._inv(xv / K, yv / K, zv / K)) < 0)

    # ---- repeated small details -------------------------------------------------------------------------------
    def dots(self, pts, r, color, mat, part, flat=0.55, jitter=0.03):
        for p in pts:
            self.put((p[0] - r - 2, p[0] + r + 2, p[1] - r - 2, p[1] + r + 2, p[2] - r - 2, p[2] + r + 2),
                     lambda x, y, z, p=p: sd_ellipsoid(x, y, z, p[0], p[1], p[2], r, r * flat, r), color, mat, part, jitter=jitter)

    def stitches(self, p0, p1, n, r, color, mat, part):
        pts = [tuple(np.array(p0) + (np.array(p1) - np.array(p0)) * (i + 0.5) / n) for i in range(n)]
        self.dots(pts, r, color, mat, part)

    def threads(self, starts, color, part, seed=3, lo=7, hi=20, r=0.9, mat=MAT_CLOTH):
        rng = np.random.RandomState(seed)
        for (x0, y0, z0) in starts:
            ln = rng.uniform(lo, hi)
            sway = rng.uniform(-3, 3)
            q = (x0 + sway, y0 + rng.uniform(-1.5, 1.5), z0 - ln)
            self.put((min(x0, q[0]) - 3, max(x0, q[0]) + 3, min(y0, q[1]) - 3, max(y0, q[1]) + 3, q[2] - 3, z0 + 3),
                     lambda x, y, z, p=(x0, y0, z0), q=q: sd_tapered_capsule(x, y, z, *p, *q, r, r * 0.45), color, mat, part, jitter=0.1, seed=seed + x0)

    def barnacles(self, centre, n, spread, part, seed=1, mat=MAT_CLOTH, size=(1.4, 3.0)):
        rng = np.random.RandomState(seed)
        for _ in range(n):
            p = np.array(centre) + rng.normal(0, spread, 3) * np.array([1, 0.4, 1])
            r = rng.uniform(*size)
            self.put((p[0] - r - 3, p[0] + r + 3, p[1] - r - 3, p[1] + r + 3, p[2] - r - 3, p[2] + r + 3),
                     lambda x, y, z, p=p, r=r: sd_ellipsoid(x, y, z, p[0], p[1], p[2], r, r * 0.9, r * 1.1), PAL["barnacle"], mat, part, jitter=0.08, seed=seed)
            self.carve((p[0] - 1.4, p[0] + 1.4, p[1] - r - 1, p[1] - r + 2, p[2] - 1.4, p[2] + 1.4),
                       lambda x, y, z, p=p, r=r: sd_ellipsoid(x, y, z, p[0], p[1] - r * 0.85, p[2], r * 0.32, r * 0.3, r * 0.32))

    def button(self, cx, cy, cz, part, r=4.2):
        self.put((cx - r - 2, cx + r + 2, cy - 4, cy + 4, cz - r - 2, cz + r + 2), lambda x, y, z: sd_ellipsoid(x, y, z, cx, cy, cz, r, 1.7, r), PAL["brass"], MAT_STEEL, part, jitter=0.03)
        self.carve((cx - r, cx + r, cy - 4, cy, cz - r, cz + r), lambda x, y, z: sd_ellipsoid(x, y, z, cx, cy - 1.7, cz, r * 0.58, 0.9, r * 0.58))
        for dx in (-0.9, 0.9):
            self.carve((cx - 3, cx + 3, cy - 4, cy, cz - 3, cz + 3), lambda x, y, z, dx=dx: sd_ellipsoid(x, y, z, cx + dx, cy - 1.0, cz, 0.55, 1.2, 0.55))


def chain(x, y, z, pts, r0, r1=None):
    r1 = r0 if r1 is None else r1
    n = len(pts) - 1
    d = None
    for i, (p, q) in enumerate(zip(pts[:-1], pts[1:])):
        ra, rb = r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n
        t = sd_tapered_capsule(x, y, z, *map(float, p), *map(float, q), ra, rb)
        d = t if d is None else np.minimum(d, t)
    return d


def band(x, y, z, cx, cy, zc, rx, ry, half_h, th):
    """Elliptical strap / ring of thickness th around a vertical limb."""
    e = (np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) - 1.0) * min(rx, ry)
    return np.maximum(np.abs(e) - th, np.abs(z - zc) - half_h)


def helix(p0, p1, r, turns, n=26, phase=0.0):
    pts = []
    for i in range(n + 1):
        t = i / n
        a = phase + turns * 2 * math.pi * t
        pts.append((p0[0] + (p1[0] - p0[0]) * t + r * math.cos(a), p0[1] + (p1[1] - p0[1]) * t + r * math.sin(a), p0[2] + (p1[2] - p0[2]) * t))
    return pts


# ======================================================================================================================
def build_legs(sc: Sculptor):
    # ---- right leg (viewer-left): wet trousers, knee patch, mended tears, tall sea boot with straps and laces ----
    def cloth_folds(x, y, z):
        return 0.9 * np.sin(0.55 * z + 2.0 * np.sin(0.13 * x)) + 0.5 * np.sin(1.1 * z + 0.4 * x)
    sc.put((-62, 12, -32, 32, 60, 218), lambda x, y, z: chain(x, y, z, [(-18, 0, 205), (-26, -6, 130), (-33, 0, 100)], 24, 19) + 0.35 * cloth_folds(x, y, z), PAL["pants"], MAT_CLOTH, "leg_r",
           tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["pants_hi"], 0.4 * blob(x, y, z, 7.0, 4.0)), PAL["coat_wet"], 0.35 * np.clip((140 - z) / 60.0, 0, 1)), bump=(0.5, 3.0))
    sc.put((-48, -6, -34, -14, 104, 150), lambda x, y, z: sd_ellipsoid(x, y, z, -27, -24, 128, 15, 5.5, 20), PAL["coat_hi"], MAT_CLOTH, "leg_r",
           tint=lambda c, x, y, z: tint_to(c, PAL["coat_lo"], 0.5 * blob(x, y, z, 5.0, 2.0)))                                       # knee patch
    sc.stitches((-39, -29, 112), (-39, -29, 146), 9, 0.9, PAL["rope_dk"], MAT_CLOTH, "leg_r")
    sc.stitches((-15, -29, 112), (-15, -29, 146), 9, 0.9, PAL["rope_dk"], MAT_CLOTH, "leg_r")
    sc.stitches((-39, -29, 148), (-15, -29, 148), 6, 0.9, PAL["rope_dk"], MAT_CLOTH, "leg_r")
    sc.stitches((-39, -29, 110), (-15, -29, 110), 6, 0.9, PAL["rope_dk"], MAT_CLOTH, "leg_r")
    sc.carve((-30, -16, -40, -10, 160, 176), lambda x, y, z: sd_ellipsoid(x, y, z, -23, -22, 168, 6, 8, 7))                        # a tear above the knee
    sc.threads([(-28 + i * 2.5, -21, 163) for i in range(5)], PAL["pants"], "leg_r", seed=9, lo=3, hi=7, r=0.6)
    # boot shaft: layered leather, welt, buckled straps, laces
    sc.put((-72, 6, -36, 32, 6, 106), lambda x, y, z: chain(x, y, z, [(-34, 0, 100), (-35, -2, 55), (-36, -3, 24)], 26, 25), PAL["boot"], MAT_LEATHER, "leg_r",
           tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["boot_dk"], 0.6 * blob(x, y, z, 6.0)), PAL["boot_hi"], 0.35 * blob(x, y, z, 3.0, 8.0)), bump=(0.55, 2.5))
    sc.put((-74, 8, -38, 34, 80, 114), lambda x, y, z: sd_ellipsoid(x, y, z, -34, 0, 98, 31, 28, 11) + 0.6 * np.sin(1.4 * x), PAL["boot_dk"], MAT_LEATHER, "leg_r", bump=(0.5, 2.0))   # folded cuff
    for zc in (74, 48):
        sc.put((-74, 8, -38, 34, zc - 8, zc + 8), lambda x, y, z, zc=zc: band(x, y, z, -35, -1, zc, 26.5, 25.5, 4.5, 1.6), PAL["strap"], MAT_LEATHER, "leg_r", jitter=0.06)
        sc.put((-70, -50, -38, -22, zc - 7, zc + 7), lambda x, y, z, zc=zc: np.maximum(sd_rounded_box(x, y, z, -61, -29, zc, 4.2, 2.2, 5.0, 1.0), -sd_rounded_box(x, y, z, -61, -29, zc, 2.2, 3.0, 2.8, 0.5)), PAL["brass"], MAT_STEEL, "leg_r", jitter=0.02)
    for i in range(6):                                                                                                                  # laces crossing the front
        zc = 56 + i * 7.5
        for sx in (-1, 1):
            sc.put((-60, -10, -40, -24, zc - 6, zc + 6), lambda x, y, z, zc=zc, sx=sx: sd_capsule(x, y, z, -35 + sx * 9, -28, zc - 3, -35 - sx * 9, -28, zc + 3, 0.9), PAL["rope"], MAT_CLOTH, "leg_r", jitter=0.08)
    sc.put((-74, 6, -66, 26, 0, 28), lambda x, y, z: sd_rounded_box(x, y, z, -40, -16, 12, 29, 36, 11, 7), PAL["boot"], MAT_LEATHER, "leg_r", bump=(0.5, 2.5),
           tint=lambda c, x, y, z: tint_to(c, PAL["boot_dk"], 0.5 * blob(x, y, z, 5.0, 2.0)))                                        # foot with toe cap
    sc.put((-74, 6, -66, 26, 0, 9), lambda x, y, z: sd_rounded_box(x, y, z, -40, -16, 3.5, 30.5, 37.5, 3.6, 2), PAL["boot_dk"], MAT_LEATHER, "leg_r")
    sc.put((-62, -18, -62, -26, 6, 18), lambda x, y, z: sd_ellipsoid(x, y, z, -40, -44, 11, 16, 8, 8), PAL["boot_hi"], MAT_LEATHER, "leg_r", jitter=0.06)     # toe cap
    sc.stitches((-67, -50, 7), (-13, -50, 7), 24, 0.9, PAL["rope"], MAT_CLOTH, "leg_r")                                                   # welt stitching
    sc.put((-70, -14, -4, 26, 0, 14), lambda x, y, z: sd_rounded_box(x, y, z, -34, 12, 6, 17, 10, 6, 2.5), PAL["boot_dk"], MAT_LEATHER, "leg_r")  # heel block
    # ---- left leg (viewer-right): trousers to the knee, then the drowned ghost-pale shin and bare foot, a step back ----
    sc.put((0, 72, -32, 42, 100, 218), lambda x, y, z: chain(x, y, z, [(18, 0, 205), (28, 0, 130), (44, 6, 100)], 24, 17) + 0.35 * cloth_folds(x, y, z), PAL["pants"], MAT_CLOTH, "leg_l",
           tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["pants_hi"], 0.35 * blob(x, y, z, 7.0, 6.0)), PAL["coat_wet"], 0.5 * np.clip((150 - z) / 50.0, 0, 1)), bump=(0.5, 3.0))
    sc.put((22, 92, -32, 42, 14, 112), lambda x, y, z: chain(x, y, z, [(44, 6, 105), (56, 8, 62), (62, 8, 30)], 17, 13), PAL["ghost"], MAT_SKIN, "leg_l",
           tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["ghost_dk"], 0.5 * blob(x, y, z, 5.0, 2.0)), PAL["ghost_hi"], 0.35 * blob(x, y, z, 3.0, 9.0)), bump=(0.5, 2.0))
    for sx in (-1, 1):                                                                                                                 # ankle bones
        sc.put((40, 90, -2, 28, 24, 46), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, 62 + sx * 11, 8, 34, 4.5, 4.0, 5.0), PAL["ghost_hi"], MAT_SKIN, "leg_l")
    sc.put((24, 100, -40, 42, 0, 26), lambda x, y, z: sd_rounded_box(x, y, z, 66, -8, 10, 20, 32, 9, 6), PAL["ghost"], MAT_SKIN, "leg_l", bump=(0.5, 2.0))
    for k in range(5):                                                                                                                  # toes with nails
        tx = 50 + k * 7.5
        sc.put((tx - 7, tx + 7, -52, -22, 0, 16), lambda x, y, z, tx=tx: sd_capsule(x, y, z, tx, -30, 6, tx, -43, 5, 3.9), PAL["ghost"], MAT_SKIN, "leg_l")
        sc.put((tx - 4, tx + 4, -52, -34, 3, 14), lambda x, y, z, tx=tx: sd_ellipsoid(x, y, z, tx, -45, 8, 2.6, 1.6, 2.2), PAL["bone"], MAT_SKIN, "leg_l", jitter=0.03)
    sc.put((24, 100, -34, 42, 40, 78), lambda x, y, z: sd_ellipsoid(x, y, z, 58, 8, 62, 19, 17, 13) + 0.7 * np.sin(1.3 * x + 0.5 * z), PAL["ghost_dk"], MAT_CLOTH, "leg_l", bump=(0.7, 2.0))   # frayed cuff
    sc.threads([(44 + i * 3.4, 8 + 14 * math.sin(i), 52) for i in range(9)], PAL["ghost_dk"], "leg_l", seed=17, lo=4, hi=11, r=0.7)
    wr = helix((50, 8, 98), (60, 8, 34), 17.5, 2.6, n=34, phase=0.4)                                                                  # kelp wound round the shin
    sc.put((28, 94, -14, 30, 24, 108), lambda x, y, z: chain(x, y, z, wr, 2.4), PAL["weed"], MAT_CLOTH, "leg_l", jitter=0.15, tint=lambda c, x, y, z: tint_to(c, PAL["weed_dk"], 0.5 * blob(x, y, z, 4.0, 2.0)))


def build_body(sc: Sculptor):
    sc.put((-52, 52, -36, 36, 170, 244), lambda x, y, z: sd_ellipsoid(x, y, z, 0, 0, 205, 41, 28, 30), PAL["pants"], MAT_CLOTH, "pelvis", bump=(0.4, 3.0))
    sc.put((-48, 48, -34, 34, 205, 368), lambda x, y, z: chain(x, y, z, [(0, 0, 215), (0, 0, 290), (0, 0, 345)], 34, 38), PAL["shirt"], MAT_CLOTH, "torso",
           tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["shirt_dk"], 0.6 * blob(x, y, z, 9.0, 3.0)), PAL["skin_dk"], 0.45 * (z > 322) * blob(x, y, z, 8.0, 5.0)), bump=(0.5, 2.6))
    # open shirt: bare chest with ribs, laces crossed over it
    sc.put((-18, 18, -40, -24, 292, 342), lambda x, y, z: sd_ellipsoid(x, y, z, 0, -30, 318, 17, 6, 27), PAL["skin"], MAT_SKIN, "torso", tint=lambda c, x, y, z: tint_to(c, PAL["skin_dk"], 0.5 * blob(x, y, z, 5.0, 8.0)))
    for i in range(5):
        zc = 300 + i * 9
        sc.put((-22, 22, -40, -22, zc - 5, zc + 5), lambda x, y, z, zc=zc: sd_capsule(x, y, z, -13, -31, zc + 2, 13, -31, zc + 2, 1.8), PAL["bone"], MAT_SKIN, "torso", jitter=0.04)
    for i in range(4):
        zc = 296 + i * 10
        for sx in (-1, 1):
            sc.put((-14, 14, -46, -26, zc - 6, zc + 6), lambda x, y, z, zc=zc, sx=sx: sd_capsule(x, y, z, sx * 6, -34, zc, -sx * 6, -34, zc + 9, 0.8), PAL["rope"], MAT_CLOTH, "torso", jitter=0.08)
    # belt: stitched leather with grommets, a framed brass buckle and a pouch
    sc.put((-52, 52, -36, 36, 208, 242), lambda x, y, z: sd_ellipsoid(x, y, z, 0, 0, 222, 43, 30, 11) + 0.3 * np.sin(2.0 * x), PAL["belt"], MAT_LEATHER, "pelvis", bump=(0.35, 2.0))
    sc.put((-52, 52, -36, 36, 208, 242), lambda x, y, z: np.abs(sd_ellipsoid(x, y, z, 0, 0, 222, 43.5, 30.5, 11)) - 0.5, PAL["strap"], MAT_LEATHER, "pelvis", keep=lambda x, y, z: (np.abs(z - 229.5) < 0.9) | (np.abs(z - 214.5) < 0.9), jitter=0.05)
    sc.stitches((-30, -36, 229), (30, -36, 229), 22, 0.8, PAL["rope"], MAT_CLOTH, "pelvis")
    for gx in (-38, -30, -22, 22, 30, 38):
        sc.carve((gx - 2, gx + 2, -40, -26, 217, 227), lambda x, y, z, gx=gx: sd_ellipsoid(x, y, z, gx, -33, 222, 1.7, 3.0, 1.7))
    sc.put((-18, 18, -44, -22, 204, 242), lambda x, y, z: np.maximum(sd_rounded_box(x, y, z, 0, -33, 222, 12, 3.2, 13, 2), -sd_rounded_box(x, y, z, 0, -33, 222, 8, 4.5, 9, 1.2)), PAL["brass"], MAT_STEEL, "pelvis", jitter=0.03)
    sc.put((-3, 3, -44, -22, 210, 234), lambda x, y, z: sd_capsule(x, y, z, 0, -34, 232, 0, -34, 214, 1.5), PAL["brass_dk"], MAT_STEEL, "pelvis", jitter=0.03)           # prong
    sc.put((26, 64, -48, -8, 190, 232), lambda x, y, z: sd_rounded_box(x, y, z, 45, -26, 208, 12, 7, 15, 3), PAL["strap"], MAT_LEATHER, "pelvis", bump=(0.4, 2.0))   # belt pouch
    sc.put((30, 62, -52, -14, 212, 232), lambda x, y, z: sd_rounded_box(x, y, z, 45, -30, 222, 13, 3.4, 8, 2), PAL["boot"], MAT_LEATHER, "pelvis")
    sc.button(45, -34.5, 222, "pelvis", r=3.0)
    sc.put((-24, 24, -24, 24, 338, 382), lambda x, y, z: chain(x, y, z, [(0, 3, 340), (0, -1, 372)], 17), PAL["skin"], MAT_SKIN, "head", bump=(0.4, 2.0))              # neck
    for sx in (-1, 1):                                                                                                                  # neck tendons
        sc.put((-24, 24, -24, 12, 340, 376), lambda x, y, z, sx=sx: sd_capsule(x, y, z, sx * 8, -10, 342, sx * 5, -12, 368, 3.2), PAL["skin_dk"], MAT_SKIN, "head")


def build_head(sc: Sculptor):
    sc.xf = (0.75, 390.0, -19.0)
    sc.put((-36, 36, -42, 36, 358, 428), lambda x, y, z: sd_ellipsoid(x, y, z, 0, -5, 396, 25, 27, 32), PAL["skin"], MAT_SKIN, "head", bump=(0.45, 2.2),
           tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["skin_dk"], 0.55 * blob(x, y, z, 6.0, 5.0)), PAL["bone"], 0.6 * np.clip((blob(x, y, z, 4.0, 14.0) - 0.7) * 6, 0, 1) * (y < -10)))
    sc.put((-28, 28, -44, 10, 354, 394), lambda x, y, z: sd_ellipsoid(x, y, z, 0, -10, 371, 17, 20, 15), PAL["skin"], MAT_SKIN, "head", bump=(0.35, 2.0))              # jaw
    sc.put((-9, 9, -48, -30, 350, 366), lambda x, y, z: sd_ellipsoid(x, y, z, 0, -33, 358, 8, 5, 6), PAL["bone"], MAT_SKIN, "head", jitter=0.03)                  # chin
    for sx in (-1, 1):
        sc.put((sx * 19 - 9, sx * 19 + 9, -42, -12, 372, 400), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, sx * 19, -23, 386, 8, 7, 9), PAL["skin"], MAT_SKIN, "head")  # cheekbones
        sc.put((sx * 11 - 12, sx * 11 + 12, -46, -14, 408, 424), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, sx * 12, -25, 416, 13, 6, 4), PAL["skin"], MAT_SKIN, "head")  # brow ridge
        sc.carve((sx * 10 - 10, sx * 10 + 10, -48, -14, 390, 420), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, sx * 10, -26, 405, 7.5, 8.5, 8.5))
        sc.put((sx * 10 - 8, sx * 10 + 8, -40, -14, 395, 416), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, sx * 10, -20, 406, 4.4, 3.5, 4.8), PAL["glass"], MAT_EMISSIVE, "head", jitter=0.0)
        sc.put((sx * 10 - 4, sx * 10 + 4, -36, -18, 400, 412), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, sx * 10, -24, 407, 2.0, 1.6, 2.4), PAL["glass_core"], MAT_EMISSIVE, "head", jitter=0.0)
    sc.carve((-9, 9, -48, -18, 376, 398), lambda x, y, z: sd_ellipsoid(x, y, z, 0, -30, 388, 4.2, 6.0, 7.5))                                             # nasal opening
    sc.put((-2, 2, -42, -26, 380, 398), lambda x, y, z: sd_rounded_box(x, y, z, 0, -30, 389, 0.9, 1.6, 8, 0.4), PAL["bone"], MAT_SKIN, "head", jitter=0.03)         # septum
    sc.carve((-17, 17, -48, -10, 350, 380), lambda x, y, z: sd_ellipsoid(x, y, z, 0, -28, 366, 12.8, 10, 10.5))                                         # mouth
    sc.put((-17, 17, -34, -10, 352, 378), lambda x, y, z: sd_ellipsoid(x, y, z, 0, -22, 366, 12, 4, 9.5), PAL["gum"], MAT_SKIN, "head", jitter=0.05)                # dark throat
    missing = {(0, 6), (1, 2)}
    for row, (zc, n) in enumerate(((377, 9), (355, 8))):
        for i in range(n):
            if (row, i) in missing:
                continue
            tx = (i - (n - 1) / 2) * 3.35
            hh = 4.4 - (0.55 * abs(i - (n - 1) / 2) / n)
            sc.put((tx - 3, tx + 3, -40, -22, zc - 6, zc + 6), lambda x, y, z, tx=tx, zc=zc, hh=hh: sd_rounded_box(x, y, z, tx, -30, zc, 1.45, 1.7, hh, 0.6), PAL["bone"], MAT_SKIN, "head", jitter=0.06, seed=tx)
    sc.stitches((-9, -36, 378), (9, -36, 378), 6, 0.5, PAL["gum"], MAT_SKIN, "head")                                                                          # gum line
    sc.barnacles((-22, -36, 384), 7, 3.2, "head", seed=4, mat=MAT_SKIN, size=(1.0, 2.2))                                                                    # growth on the cheek
    sc.xf = (1.0, 390.0, -16.0)
    # ---- hood: folded shell with a rolled rim, pointed peak, stitched seam and frayed hem ----
    def hood(x, y, z):
        outer = np.minimum(sd_ellipsoid(x, y, z, 0, 6, 400, 37, 44, 47), chain(x, y, z, [(0, 18, 424), (0, 26, 438), (0, 36, 440), (0, 48, 428)], 17, 5))
        inner = sd_ellipsoid(x, y, z, 0, -2, 398, 32, 35, 42)
        ang = np.arctan2(x, y - 6.0)
        return np.maximum(outer, -inner) + 1.3 * np.sin(11 * ang + 0.04 * z) * np.clip((z - 350) / 30, 0, 1)
    def hood_tint(c, x, y, z):
        c = tint_to(tint_to(c, PAL["hood_dk"], 0.6 * blob(x, y, z, 8.0, 2.0)), PAL["hood_hi"], 0.4 * blob(x, y, z, 4.0, 12.0))
        c = tint_to(c, PAL["coat_wet"], 0.5 * np.clip((380 - z) / 30.0, 0, 1))
        return tint_to(c, PAL["salt"], 0.5 * np.clip((blob(x, y, z, 5.0, 8.0) - 0.74) * 5, 0, 1) * (z > 410))
    sc.put((-48, 48, -50, 56, 344, 462), hood, PAL["hood"], MAT_CLOTH, "hood", tint=hood_tint, bump=(0.45, 2.2),
           keep=lambda x, y, z: ~((np.abs(x) < 24 + 0.2 * np.maximum(z - 350, 0)) & (y < -14) & (z > 344) & (z < 430)) | ((z > 424) & (y > -26)))
    ring = lambda x, y, z: np.maximum(sd_ellipsoid(x, y, z, 0, -14, 393, 31, 28, 47) * 1.0, -sd_ellipsoid(x, y, z, 0, -14, 393, 27.5, 40, 43)) + 0.0
    sc.put((-40, 40, -50, -10, 346, 440), ring, PAL["hood_dk"], MAT_CLOTH, "hood", keep=lambda x, y, z: (y < -17) & (np.abs(x) > 22 + 0.18 * np.maximum(z - 350, 0)) | ((y < -17) & (z > 430)), bump=(0.4, 2.0))
    sc.stitches((0, 52, 412), (0, 51, 360), 22, 0.9, PAL["rope"], MAT_CLOTH, "hood")                                                                       # back seam
    sc.put((-4, 4, 44, 56, 356, 424), lambda x, y, z: sd_rounded_box(x, y, z, 0, 50, 392, 1.6, 4.5, 32, 1.2), PAL["hood_dk"], MAT_CLOTH, "hood", keep=lambda x, y, z: y > 47, jitter=0.05)
    sc.barnacles((-26, -4, 418), 11, 6.0, "hood", seed=6)
    sc.barnacles((30, 20, 405), 6, 5.0, "hood", seed=8)
    sc.threads([(-30 + i * 6.7, 36 * math.sin(math.pi * (i + 1) / 10) + 4, 346) for i in range(9)], PAL["hood_dk"], "hood", seed=21, lo=5, hi=13, r=0.8)
    sc.xf = (1.0, 390.0, -24.0)
    # cowl over the shoulders
    sc.put((-72, 72, -46, 52, 320, 374), lambda x, y, z: np.maximum(sd_ellipsoid(x, y, z, 0, 8, 344, 57, 38, 19), -sd_ellipsoid(x, y, z, 0, 0, 344, 44, 30, 30)) + 1.0 * np.sin(0.45 * x + 0.1 * y), PAL["hood"], MAT_CLOTH, "hood",
           tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["hood_dk"], 0.55 * blob(x, y, z, 8.0, 2.0)), PAL["salt"], 0.4 * np.clip((blob(x, y, z, 5.0, 3.0) - 0.7) * 5, 0, 1)), bump=(0.4, 2.0))
    sc.xf = None


def build_arms(sc: Sculptor):
    for sx, part in ((-1, "arm_r"), (1, "arm_l")):
        ox = 9 if sx > 0 else 0
        sh, el, wr = (sx * 50, 0, 345), (sx * 66 + ox, -12, 284), (sx * 68 + ox, -18, 244)
        lo_x, hi_x = (-112, -34) if sx < 0 else (34, 112)
        sc.put((lo_x, hi_x, -44, 28, 188, 374), lambda x, y, z, sh=sh, el=el, wr=wr: chain(x, y, z, [sh, el, wr], 19, 14) + 1.0 * np.sin(0.38 * z + 0.6 * np.sin(0.2 * x)) * np.clip((330 - z) / 60, 0, 1), PAL["coat"], MAT_CLOTH, part,
               tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["coat_lo"], 0.55 * blob(x, y, z, 8.0, 1.0)), PAL["salt"], 0.4 * np.clip((blob(x, y, z, 5.0, 9.0) - 0.74) * 5, 0, 1)), bump=(0.5, 2.4))
        sc.put((lo_x - 10, hi_x + 10, -46, 8, 260, 312), lambda x, y, z, el=el: sd_ellipsoid(x, y, z, el[0], el[1] - 12, 284, 16, 7, 16), PAL["strap"], MAT_LEATHER, part, bump=(0.4, 2.0))   # elbow patch
        sc.stitches((el[0] - 12, el[1] - 18, 284), (el[0] + 12, el[1] - 18, 284), 6, 0.8, PAL["rope"], MAT_CLOTH, part)
        sc.put((min(sx * 40, sx * 124), max(sx * 40, sx * 124), -48, 24, 200, 266), lambda x, y, z, wr=wr: sd_ellipsoid(x, y, z, wr[0], wr[1], wr[2], 18, 17, 13) + 0.5 * np.sin(1.2 * z), PAL["coat_hi"], MAT_CLOTH, part, bump=(0.5, 2.0))  # cuff
        for k in range(3):
            sc.button(wr[0] - 6 + k * 6 * sx * 0 + (k - 1) * 8, wr[1] - 22, wr[2] + 2, part, r=2.4)
        sc.threads([(wr[0] + (i - 3) * 7, wr[1] - 2, wr[2] - 11) for i in range(7)], PAL["coat_hi"], part, seed=30 + sx, lo=4, hi=10, r=0.7)
        # ---- hand: palm, thumb, four fingers of three segments, knuckles, nails, tendons ----
        hx, hy, hz = sx * 72 + ox, -20, 224
        lo, hi = (hx - 22, hx + 22)
        sc.put((lo, hi, hy - 24, hy + 14, hz - 24, hz + 24), lambda x, y, z: sd_rounded_box(x, y, z, hx, hy, hz + 4, 12, 7, 12, 4.5), PAL["ghost"], MAT_SKIN, part,
               tint=lambda c, x, y, z: tint_to(tint_to(c, PAL["ghost_dk"], 0.5 * blob(x, y, z, 4.0, 2.0)), PAL["ghost_hi"], 0.3 * blob(x, y, z, 3.0, 5.0)), bump=(0.35, 1.8))
        for f in range(4):
            fx = hx + (f - 1.5) * 6.0
            seg = [(fx, hy - 4, hz - 6), (fx, hy - 13, hz - 12), (fx, hy - 19, hz - 22), (fx, hy - 17, hz - 31)]
            sc.put((fx - 6, fx + 6, hy - 30, hy + 4, hz - 40, hz), lambda x, y, z, seg=seg: chain(x, y, z, seg, 3.3, 2.5), PAL["ghost"], MAT_SKIN, part, jitter=0.05)
            for si in (1, 2):
                sc.put((fx - 5, fx + 5, hy - 30, hy + 2, hz - 40, hz), lambda x, y, z, p=seg[si], fx=fx: sd_ellipsoid(x, y, z, p[0], p[1], p[2], 3.5, 3.1, 3.2), PAL["ghost_dk"], MAT_SKIN, part, jitter=0.04)  # knuckles
            sc.put((fx - 3, fx + 3, hy - 26, hy - 8, hz - 38, hz - 22), lambda x, y, z, p=seg[3], fx=fx: sd_ellipsoid(x, y, z, p[0], p[1] - 1.4, p[2] - 1.6, 2.1, 1.2, 2.0), PAL["bone"], MAT_SKIN, part, jitter=0.02)   # nail
        sc.put((hx - 22, hx + 22, hy - 24, hy + 10, hz - 20, hz + 14), lambda x, y, z: chain(x, y, z, [(hx - sx * 11, hy - 3, hz + 4), (hx - sx * 16, hy - 12, hz - 4), (hx - sx * 14, hy - 20, hz - 12)], 4.2, 2.8), PAL["ghost"], MAT_SKIN, part)  # thumb
        for t in range(3):                                                                                                              # back-of-hand tendons
            tx = hx + (t - 1) * 5.5
            sc.put((tx - 3, tx + 3, hy - 4, hy + 12, hz - 4, hz + 22), lambda x, y, z, tx=tx: sd_capsule(x, y, z, tx, hy + 5.5, hz + 14, tx, hy + 5.5, hz - 4, 1.2), PAL["ghost_dk"], MAT_SKIN, part)


def build_coat(sc: Sculptor):
    def coat_tint(c, x, y, z):
        c = tint_to(c, PAL["coat_lo"], 0.55 * blob(x, y, z, 12.0, 1.0))
        c = tint_to(c, PAL["coat_hi"], 0.35 * blob(x, y, z, 5.0, 14.0))
        crust = np.clip((blob(x, y, z, 6.0, 9.0) - 0.70) * 5, 0, 1) * np.clip((165 - z) / 45.0, 0, 1)
        c = tint_to(c, PAL["salt"], 0.6 * crust)
        wet = np.clip((blob(x * 0.35, y * 0.35, z * 1.4, 7.0, 13.0) - 0.45) * 3, 0, 1)
        c = tint_to(c, PAL["coat_wet"], 0.55 * wet)
        c = tint_to(c, hex_to_lin("#2e5e55"), 0.4 * np.clip((blob(x, y, z, 10.0, 21.0) - 0.62) * 5, 0, 1) * (z < 230))
        navy = np.clip((x - 4.0) / 14.0, 0, 1) * 0.72
        return tint_to(c, hex_to_lin("#24383c"), navy)
    def upper(x, y, z):
        outer = sd_ellipsoid(x, y, z, 0, 3, 298, 55, 38, 82)
        inner = sd_ellipsoid(x, y, z, 0, 0, 298, 43, 29, 86)
        ang = np.arctan2(x, y + 1.0)
        return np.maximum(outer, -inner) + 0.8 * np.sin(7 * ang + 0.05 * z)
    sc.put((-64, 64, -46, 48, 222, 386), upper, PAL["coat"], MAT_CLOTH, "coat", tint=coat_tint, bump=(0.5, 2.4),
           keep=lambda x, y, z: ~((np.abs(x) < 17 + 0.28 * np.maximum(z - 300, 0)) & (y < -4) & (z < 352)))
    def skirt(x, y, z):
        t = np.clip((236 - z) / 130.0, 0, 1)
        rx, ry = 54 + 22 * t, 36 + 11 * t
        def cyl(cy, a, b):
            return np.maximum((np.sqrt((x / a) ** 2 + ((y - cy) / b) ** 2) - 1.0) * np.minimum(a, b), np.maximum(100.0 - z, z - 240.0))
        ang = np.arctan2(x, y - 3.0)
        return np.maximum(cyl(3, rx, ry), -cyl(1, rx - 10, ry - 9)) + 1.1 * np.sin(9 * ang + 0.03 * z) * t
    def ragged(x, y, z):
        return z > 104 + 26.0 * blob(x * 1.3, y, z * 0.25, 9.0, 5.0) + 9.0 * blob(x, y, z, 4.5, 7.0)
    front_gap = lambda x, y, z: ~((np.abs(x) < 13 + 0.16 * (240 - z)) & (y < -6))
    sc.put((-84, 84, -52, 54, 94, 248), skirt, PAL["coat"], MAT_CLOTH, "coat", tint=coat_tint, bump=(0.55, 2.4), keep=lambda x, y, z: ragged(x, y, z) & front_gap(x, y, z))
    # torn hem: loose threads and barnacle clusters
    pts = []
    for th in np.linspace(-1.35, 1.35 + math.pi * 0, 46):
        for ang in (th, math.pi - th):
            xr, yr = 76 * math.cos(ang), 3 + 47 * math.sin(ang)
            if abs(xr) < 15 and yr < -6:
                continue
            zh = 104 + 26.0 * float(blob(np.float32(xr * 1.3), np.float32(yr), np.float32(110 * 0.25), 9.0, 5.0)) + 9.0 * float(blob(np.float32(xr), np.float32(yr), np.float32(110), 4.5, 7.0))
            pts.append((xr * 0.97, yr * 0.97, zh + 1))
    sc.threads(pts[::2], PAL["coat_lo"], "coat", seed=40, lo=6, hi=22, r=0.95)
    for i, c in enumerate([(-62, -2, 118), (-24, -42, 124), (36, -40, 120), (66, 6, 122), (20, 52, 124), (-54, 30, 126)]):
        sc.barnacles(c, 8, 5.0, "coat", seed=50 + i)
    # patches, pockets with flaps, stitching
    for sx in (-1, 1):
        sc.put((sx * 56 - 22, sx * 56 + 22, -64, -34, 146, 192), lambda x, y, z, sx=sx: sd_rounded_box(x, y, z, sx * 56, -50, 172, 17, 3.2, 8.5, 1.6), PAL["coat_lo"], MAT_CLOTH, "coat", bump=(0.35, 2.0))   # pocket flaps
        sc.stitches((sx * 56 - 15, -53, 163), (sx * 56 + 15, -53, 163), 9, 0.7, PAL["rope"], MAT_CLOTH, "coat")
        sc.button(sx * 56, -54, 171, "coat", r=3.3)
    # collar, lapels with piping, double row of buttons, salt-crusted epaulettes
    sc.put((-58, 58, -36, 46, 312, 362), lambda x, y, z: np.maximum(sd_ellipsoid(x, y, z, 0, 9, 336, 50, 33, 20), -sd_ellipsoid(x, y, z, 0, 3, 336, 34, 24, 24)) + 0.9 * np.sin(0.5 * x), PAL["coat_lo"], MAT_CLOTH, "coat", tint=coat_tint, bump=(0.4, 2.0))
    for sx in (-1, 1):
        lap = lambda x, y, z, sx=sx: sd_rounded_box(x, y, z, sx * (24 + 0.1 * (z - 300)), -35, 297, 9, 4.5, 50, 3)
        sc.put((sx * 16 - 20, sx * 16 + 20, -48, -24, 246, 348), lap, PAL["lapel"], MAT_CLOTH, "coat", tint=coat_tint, bump=(0.4, 2.0))
        sc.put((sx * 16 - 20, sx * 16 + 20, -48, -24, 246, 348), lambda x, y, z, sx=sx: np.abs(lap(x, y, z, sx)) - 0.8, PAL["brass_dk"], MAT_CLOTH, "coat", keep=lambda x, y, z: y < -34, jitter=0.04)   # piping
        sc.put((sx * 56 - 30, sx * 56 + 30, -34, 34, 324, 376), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, sx * 54, 1, 349, 26, 24, 14) + 0.8 * np.sin(0.7 * x), PAL["salt"], MAT_CLOTH, "coat",
               tint=lambda c, x, y, z: tint_to(c, PAL["coat"], 0.55 * blob(x, y, z, 5.0, 4.0)), bump=(0.7, 2.0))
        sc.barnacles((sx * 54, -8, 356), 7, 6.0, "coat", seed=70 + sx)
        for zb in (322, 298, 274, 250):
            sc.button(sx * 24, -39.5, zb, "coat", r=3.6)
    sc.put((-14, 40, -46, -24, 226, 358), lambda x, y, z: chain(x, y, z, [(10 + 16 * math.sin(u * 4.2), -39, 232 + 120 * u) for u in np.linspace(0, 1, 11)], 3.6), PAL["weed"], MAT_CLOTH, "torso", jitter=0.15,
           tint=lambda c, x, y, z: tint_to(c, PAL["weed_dk"], 0.5 * blob(x, y, z, 4.0, 6.0)))                                                       # kelp strand across the chest
    for u in np.linspace(0.1, 0.95, 7):
        px_, pz_ = 10 + 16 * math.sin(u * 4.2), 232 + 120 * u
        side = 1 if int(u * 100) % 2 else -1
        sc.put((px_ - 12, px_ + 12, -48, -30, pz_ - 8, pz_ + 8), lambda x, y, z, px_=px_, pz_=pz_, side=side: sd_ellipsoid(x, y, z, px_ + side * 7, -41, pz_ + 2, 7, 1.6, 3.6), PAL["weed"], MAT_CLOTH, "torso", jitter=0.12)  # leaves
    # back: vent seam, belt strap, buttons
    sc.put((-46, 46, 6, 54, 214, 232), lambda x, y, z: sd_ellipsoid(x, y, z, 0, 4, 223, 50, 38, 6.5), PAL["belt"], MAT_LEATHER, "coat", keep=lambda x, y, z: y > 14)
    sc.put((-5, 5, 20, 56, 106, 234), lambda x, y, z: sd_rounded_box(x, y, z, 0, 40, 170, 2.2, 18, 63, 1), PAL["coat_lo"], MAT_CLOTH, "coat", keep=lambda x, y, z: y > 28)
    for zb in (232, 205):
        sc.button(0, 46, zb, "coat", r=3.6)
    sc.stitches((-6, 49, 108), (-6, 49, 230), 28, 0.6, PAL["rope"], MAT_CLOTH, "coat")
    sc.stitches((6, 49, 108), (6, 49, 230), 28, 0.6, PAL["rope"], MAT_CLOTH, "coat")


def build_anchor(sc: Sculptor):
    def rust(c, x, y, z):
        c = tint_to(c, PAL["rust_dk"], 0.6 * blob(x, y, z, 6.0, 1.0))
        c = tint_to(c, PAL["rust_lt"], 0.4 * blob(x, y, z, 3.5, 6.0))
        return tint_to(c, PAL["rust_black"], 0.5 * np.clip((blob(x, y, z, 2.2, 17.0) - 0.72) * 6, 0, 1))
    def barn(c, x, y, z):
        c = rust(c, x, y, z)
        return tint_to(c, PAL["salt"], 0.6 * np.clip((blob(x, y, z, 5.0, 11.0) - 0.72) * 5, 0, 1) * (z < 118))
    top, crown = (-62, -20, 232), (-130, -22, 26)
    sc.put((-148, -42, -42, 10, 12, 246), lambda x, y, z: sd_tapered_capsule(x, y, z, *top, *crown, 7.5, 9.0), PAL["rust"], MAT_LEATHER, "anchor", tint=barn, bump=(0.8, 2.2))     # shank
    for t in (0.1, 0.55):                                                                                                               # forged collars on the shank
        c = (top[0] + (crown[0] - top[0]) * t, top[1] + (crown[1] - top[1]) * t, top[2] + (crown[2] - top[2]) * t)
        sc.put((c[0] - 14, c[0] + 14, c[1] - 14, c[1] + 14, c[2] - 8, c[2] + 8), lambda x, y, z, c=c: np.maximum(sd_ellipsoid(x, y, z, c[0], c[1], c[2], 12.5, 12, 4.6), -sd_ellipsoid(x, y, z, c[0], c[1], c[2], 6.5, 6, 9)), PAL["rust_dk"], MAT_LEATHER, "anchor", tint=rust, bump=(0.5, 2.0))
    a, b2 = (-116, -19, 173), (-66, -19, 148)
    sc.put((-130, -52, -36, 2, 132, 190), lambda x, y, z: sd_capsule(x, y, z, *a, *b2, 7.0), PAL["rust"], MAT_LEATHER, "anchor", tint=barn, bump=(0.7, 2.0))                      # stock
    for p in (a, b2):
        sc.put((p[0] - 13, p[0] + 13, -38, 2, p[2] - 13, p[2] + 13), lambda x, y, z, p=p: sd_ellipsoid(x, y, z, *p, 10, 10, 10), PAL["rust_dk"], MAT_LEATHER, "anchor", tint=barn, bump=(0.6, 2.0))
    sc.put((-96, -74, -34, -4, 148, 176), lambda x, y, z: sd_rounded_box(x, y, z, -85, -19.5, 161, 6, 8.5, 6.5, 1.6), PAL["iron_lt"], MAT_STEEL, "anchor", tint=rust, bump=(0.4, 2.0))   # bolt block
    left = [(-130, -22, 30), (-148, -22, 34), (-162, -22, 56), (-160, -22, 92), (-158, -22, 118)]
    right = [(-130, -22, 30), (-108, -22, 28), (-86, -22, 38), (-68, -22, 58)]
    sc.put((-186, -118, -36, -2, 12, 136), lambda x, y, z: chain(x, y, z, left, 9.5, 7.0), PAL["rust"], MAT_LEATHER, "anchor", tint=barn, bump=(0.8, 2.2))
    sc.put((-142, -50, -36, -2, 12, 82), lambda x, y, z: chain(x, y, z, right, 9.5, 7.0), PAL["rust"], MAT_LEATHER, "anchor", tint=barn, bump=(0.8, 2.2))
    sc.put((-190, -128, -34, -8, 94, 142), lambda x, y, z: np.minimum(sd_tapered_capsule(x, y, z, -158, -22, 108, -160, -22, 138, 12, 1.2), np.minimum(sd_tapered_capsule(x, y, z, -158, -22, 108, -178, -22, 100, 7, 1.0), sd_tapered_capsule(x, y, z, -158, -22, 108, -140, -22, 100, 7, 1.0))),
           PAL["rust_dk"], MAT_LEATHER, "anchor", tint=barn, bump=(0.6, 2.0))                                                                       # barbed left fluke tip
    sc.put((-100, -44, -34, -8, 40, 92), lambda x, y, z: np.minimum(sd_tapered_capsule(x, y, z, -74, -22, 62, -50, -22, 80, 12, 1.2), np.minimum(sd_tapered_capsule(x, y, z, -74, -22, 62, -64, -22, 44, 7, 1.0), sd_tapered_capsule(x, y, z, -74, -22, 62, -90, -22, 78, 7, 1.0))),
           PAL["rust_dk"], MAT_LEATHER, "anchor", tint=barn, bump=(0.6, 2.0))                                                                       # barbed right fluke tip
    sc.put((-154, -106, -38, -2, 4, 58), lambda x, y, z: sd_ellipsoid(x, y, z, -130, -22, 28, 18, 12, 12), PAL["rust_dk"], MAT_LEATHER, "anchor", tint=barn, bump=(0.7, 2.0))                  # crown
    # hand-wound rope coils above the stock, loose end, barnacles, weed
    rope = helix((-70, -20, 226), (-82, -20, 188), 11.5, 4.2, n=48, phase=0.3)
    sc.put((-100, -48, -40, 4, 178, 240), lambda x, y, z: chain(x, y, z, rope, 3.0) + 0.35 * np.sin(2.4 * z), PAL["rope"], MAT_CLOTH, "anchor", jitter=0.1,
           tint=lambda c, x, y, z: tint_to(c, PAL["rope_dk"], 0.5 * blob(x, y, z, 3.0, 5.0)))
    sc.put((-110, -66, -36, 4, 130, 190), lambda x, y, z: chain(x, y, z, [(-82, -25, 188), (-90, -31, 168), (-86, -29, 150), (-96, -26, 134)], 2.8, 1.6), PAL["rope"], MAT_CLOTH, "anchor", jitter=0.1)
    sc.barnacles((-150, -26, 70), 14, 8.0, "anchor", seed=90, size=(1.4, 3.0))
    sc.barnacles((-104, -26, 54), 10, 8.0, "anchor", seed=91)
    sc.put((-160, -110, -34, 0, 60, 130), lambda x, y, z: chain(x, y, z, [(-132, -26, 118), (-138, -27, 96), (-134, -27, 76), (-140, -27, 58)], 2.4, 1.0), PAL["weed"], MAT_CLOTH, "anchor", jitter=0.12)


def build_lantern(sc: Sculptor):
    cx, cy = 52.0, -28.0
    sc.put((28, 100, -46, -8, 196, 236), lambda x, y, z: np.minimum(sd_capsule(x, y, z, 80, -22, 208, 62, -26, 224, 2.6), np.minimum(sd_capsule(x, y, z, 62, -26, 224, 50, -28, 208, 2.6), sd_capsule(x, y, z, 50, -28, 208, 52, -28, 198, 2.6))),
           PAL["iron"], MAT_STEEL, "lantern", jitter=0.03, bump=(0.3, 2.0))                                                                          # carry handle
    for k, (px_, pz_) in enumerate(((72, 214), (66, 221))):                                                                              # links of the hand chain
        sc.put((px_ - 8, px_ + 8, -42, -12, pz_ - 8, pz_ + 8), lambda x, y, z, px_=px_, pz_=pz_, k=k: np.maximum(sd_ellipsoid(x, y, z, px_, -24, pz_, 5.5, 2.8, 3.6), -sd_ellipsoid(x, y, z, px_, -24, pz_, 3.2, 4.0, 1.6)), PAL["iron_lt"], MAT_STEEL, "lantern", jitter=0.03)
    sc.put((cx - 24, cx + 24, cy - 20, cy + 20, 180, 214), lambda x, y, z: np.minimum(sd_ellipsoid(x, y, z, cx, cy, 191, 18, 18, 10), sd_rounded_box(x, y, z, cx, cy, 188, 17, 17, 4.5, 2)), PAL["iron"], MAT_STEEL, "lantern", jitter=0.03, bump=(0.35, 2.0))            # domed cap
    for a in range(8):                                                                                                                  # vent holes ring
        ang = a * math.pi / 4
        sc.carve((cx - 20, cx + 20, cy - 20, cy + 20, 190, 204), lambda x, y, z, ang=ang: sd_ellipsoid(x, y, z, cx + 11 * math.cos(ang), cy + 11 * math.sin(ang), 197, 1.5, 1.5, 3.2))
    sc.put((cx - 6, cx + 6, cy - 6, cy + 6, 200, 216), lambda x, y, z: sd_ellipsoid(x, y, z, cx, cy, 207, 3.6, 3.6, 5.5), PAL["iron_lt"], MAT_STEEL, "lantern", jitter=0.03)    # finial
    sc.put((cx - 24, cx + 24, cy - 20, cy + 20, 104, 132), lambda x, y, z: np.minimum(sd_rounded_box(x, y, z, cx, cy, 118, 17.5, 17.5, 5.5, 2.5), sd_ellipsoid(x, y, z, cx, cy, 108, 14, 14, 6)), PAL["iron"], MAT_STEEL, "lantern", jitter=0.03, bump=(0.35, 2.0))  # base and oil bowl
    for sx in (-1, 1):
        for sy in (-1, 1):
            sc.put((cx - 22, cx + 22, cy - 20, cy + 20, 100, 190), lambda x, y, z, sx=sx, sy=sy: sd_capsule(x, y, z, cx + sx * 15, cy + sy * 15, 124, cx + sx * 15, cy + sy * 15, 186, 2.8), PAL["iron"], MAT_STEEL, "lantern", jitter=0.03)
            for zz in (132, 150, 168):                                                                                                    # rivets
                sc.dots([(cx + sx * 15, cy + sy * 15 + (-2.6 if sy < 0 else 2.6), zz)], 1.4, PAL["iron_lt"], MAT_STEEL, "lantern")
            sc.put((cx + sx * 15 - 5, cx + sx * 15 + 5, cy + sy * 15 - 5, cy + sy * 15 + 5, 98, 112), lambda x, y, z, sx=sx, sy=sy: sd_capsule(x, y, z, cx + sx * 15, cy + sy * 15, 108, cx + sx * 17, cy + sy * 17, 98, 3.0), PAL["iron"], MAT_STEEL, "lantern", jitter=0.03)  # feet
    def pane(x, y, z):
        return sd_rounded_box(x, y, z, cx, cy, 156, 13, 13, 29, 1.6)
    def glass_tint(c, x, y, z):
        h = np.clip((z - 128) / 56.0, 0, 1)
        c = lerp(c, np.broadcast_to(PAL["glass_core"], c.shape), 0.45 * np.exp(-((h - 0.45) / 0.3) ** 2))
        return tint_to(c, PAL["lamp_teal"], 0.35 * np.clip((blob(x, y, z, 4.0, 5.0) - 0.4) * 2, 0, 1))
    sc.put((cx - 18, cx + 18, cy - 17, cy + 17, 122, 188), pane, PAL["glass"], MAT_EMISSIVE, "lantern", jitter=0.1, tint=glass_tint, keep=lambda x, y, z: y < cy + 6)
    sc.put((cx - 18, cx + 18, cy - 17, cy + 17, 122, 188), pane, hex_to_lin("#3b5f5a"), MAT_STEEL, "lantern", jitter=0.05, keep=lambda x, y, z: y >= cy + 6)
    for zz in (141, 170):                                                                                                                # mullions: cross bars over the glass
        sc.put((cx - 18, cx + 18, cy - 18, cy - 8, zz - 3, zz + 3), lambda x, y, z, zz=zz: sd_rounded_box(x, y, z, cx, cy - 13.5, zz, 13.5, 1.0, 1.1, 0.4), PAL["iron"], MAT_STEEL, "lantern", jitter=0.02)
    sc.put((cx - 3, cx + 3, cy - 18, cy - 8, 124, 188), lambda x, y, z: sd_rounded_box(x, y, z, cx, cy - 13.5, 156, 1.1, 1.0, 31, 0.4), PAL["iron"], MAT_STEEL, "lantern", jitter=0.02)


def lantern_light(cv: VoxelCanvas):
    """The lantern washes the coat, trousers and hand near it in teal (as in the reference): tint voxels toward teal by distance."""
    cx, cy, cz = 52.0, -28.0, 156.0
    r = 105.0
    sl, xv, yv, zv = cv.bbox_slice(*[v * K for v in (cx - r, cx + r, cy - r, cy + r, cz - r, cz + r)], pad=1.0)
    if sl is None:
        return
    x, y, z = xv / K, yv / K, zv / K
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2)
    occ = cv.occ[sl] & (cv.mat[sl] != MAT_EMISSIVE) & (cv.part[sl] != PID["lantern"])
    t = np.clip(1.0 - d / r, 0, 1) ** 1.6 * 0.55
    t = np.where(occ, t * (0.55 + 0.45 * np.clip((cy + 40 - y) / 40.0, 0, 1)), 0)           # stronger on surfaces facing out toward the camera
    teal = PAL["lamp_teal"]
    cv.rgb[sl] = cv.rgb[sl] * (1 - t[..., None]) + teal * t[..., None] * 0.9


def build_canvas() -> VoxelCanvas:
    cv = VoxelCanvas.from_bounds(xmin=-205 * K, xmax=127 * K, ymin=-56 * K, ymax=56 * K, zmin=0.0, zmax=506 * K)
    sc = Sculptor(cv)
    for fn in (build_legs, build_body, build_arms, build_coat, build_head, build_anchor, build_lantern):
        fn(sc)
    cv.clean(passes=1)
    lantern_light(cv)
    bake_undead_tactile_shading(cv, ao_radius=6, pocket_strength=0.30, underside_strength=0.16, top_lift=0.10, crevice_tint=(0.84, 0.90, 0.96))
    return cv
