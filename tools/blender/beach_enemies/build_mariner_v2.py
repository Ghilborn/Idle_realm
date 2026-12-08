"""Drowned Mariner v2: authored directly in VOXELS (1 voxel = 1/168 u) from the 3-view reference measurements.

Grid: feet z=0, x = anatomical left (+) / right (-), y: -y is the front. Figure ~300 voxels tall (1.8 u).
Reference columns (ref_grid.py): front 207, side 480, back 725 = x/y 0; 1 voxel = 1.918 ref px.
Iterated against the silhouettes by mariner_loop.py (IoU per view and per height band).
"""
from __future__ import annotations
import math, os, sys
import numpy as np

_BL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BL not in sys.path:
    sys.path.insert(0, _BL)
from swamp_enemies.swamp_common import (  # noqa: E402
    VoxelCanvas, MAT_SKIN, MAT_CLOTH, MAT_LEATHER, MAT_STEEL, MAT_EMISSIVE, hex_to_lin,
    sd_ellipsoid, sd_capsule, sd_tapered_capsule, sd_rounded_box,
)

VOX = 1.0 / 168.0
PARTS = ["pelvis", "torso", "head", "arm_r", "arm_l", "leg_r", "leg_l", "coat", "hood", "anchor", "lantern"]
PID = {n: i + 1 for i, n in enumerate(PARTS)}
P = {k: hex_to_lin(v) for k, v in dict(
    coat="#6b4a33", coat_hi="#a9774f", coat_tan="#c08a60", coat_lo="#3d2a1e", coat_wet="#2f3a36", moss="#55742f", moss_dk="#2d4a22",
    hood="#5d6b50", hood_dk="#3d4a3b", hood_hi="#7c8c62", skin="#8fb4b6", skin_dk="#587c80", bone="#cfd8cf", dark="#10181a",
    shirt="#78703f", shirt_dk="#50482c", belt="#4a2e1d", brass="#b08a3e", brass_dk="#6b5424", pants="#585640", pants_dk="#34331f",
    boot="#38261a", boot_hi="#5c4130", boot_dk="#2a1b12", rust="#8a4a2a", rust_lt="#b2693d", rust_dk="#4f2a18",
    glass="#59ffe0", glass_core="#d8fff6", iron="#33363a", rope="#8c7650",
).items()}


def hsh(x, y, z, s=0.0):
    h = np.sin(x * 12.9898 + y * 78.233 + z * 37.719 + s) * 43758.5453
    return (h - np.floor(h)).astype(np.float32)


def blob(x, y, z, sc, s=0.0):
    xs, ys, zs = x / sc, y / sc, z / sc
    xi, yi, zi = np.floor(xs), np.floor(ys), np.floor(zs)
    f = [xs - xi, ys - yi, zs - zi]
    f = [t * t * (3 - 2 * t) for t in f]
    o = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[0] if dx else 1 - f[0]) * (f[1] if dy else 1 - f[1]) * (f[2] if dz else 1 - f[2])
                o = o + w * hsh(xi + dx, yi + dy, zi + dz, s)
    return o


def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + np.asarray(b, np.float32) * t


class Sc:
    def __init__(self, cv):
        self.cv = cv

    def put(self, bb, sd, color, mat, part, jit=0.06, tint=None, keep=None, seed=0.0, over=True):
        sl, x, y, z = self.cv.bbox_slice(*bb, pad=2.0)
        if sl is None:
            return
        m = sd(x, y, z) < 0
        if keep is not None:
            m = m & keep(x, y, z)
        if not m.any():
            return
        col = np.broadcast_to(np.asarray(color, np.float32), m.shape + (3,)).copy()
        col *= (1.0 + jit * (2 * hsh(x, y, z, seed) - 1))[..., None]
        if tint is not None:
            col = tint(col, x, y, z)
        self.cv.fill_mask(sl, m, color=col, mat=mat, part=PID[part], overwrite=over)

    def carve(self, bb, sd):
        sl, x, y, z = self.cv.bbox_slice(*bb, pad=2.0)
        if sl is not None:
            self.cv.carve_mask(sl, sd(x, y, z) < 0)


def cap_bb(a, b, r):
    return (min(a[0], b[0]) - r, max(a[0], b[0]) + r, min(a[1], b[1]) - r, max(a[1], b[1]) + r, min(a[2], b[2]) - r, max(a[2], b[2]) + r)


def sd_loft(x, y, z, zs, cx, cy, hx, hy):
    """Elliptic cross-section loft: per-height centre and half-axes (np.interp)."""
    X = np.interp(z, zs, cx); Y = np.interp(z, zs, cy); A = np.interp(z, zs, hx); B = np.interp(z, zs, hy)
    q = np.sqrt(((x - X) / A) ** 2 + ((y - Y) / B) ** 2)
    return (q - 1.0) * np.minimum(A, B)


def build_legs(sc):
    # figure's right leg (x<0): trouser + tall boot; left leg (x>0): trouser to z55 then bare pale shin and foot
    def trouser(side):
        return lambda x, y, z: sd_tapered_capsule(x, y, z, side * 17, 1, 136, side * 25, 1, 46, 16, 13.5)
    sc.put((-45, -5, -20, 25, 50, 135), trouser(-1), P["pants"], MAT_CLOTH, "leg_r", over=False,
           tint=lambda c, x, y, z: mix(c, P["pants_dk"], blob(x, y, z, 6, 2) * 0.8 - 0.2))
    sc.put((5, 45, -20, 25, 50, 135), trouser(1), P["pants"], MAT_CLOTH, "leg_l", over=False,
           tint=lambda c, x, y, z: mix(c, P["pants_dk"], blob(x, y, z, 6, 3) * 0.8 - 0.2))
    # boot (right): shaft z20-62, foot
    sc.put((-48, -8, -30, 24, 0, 66), lambda x, y, z: sd_rounded_box(x, y, z, -28, -1, 38, 12.5, 12.5, 18, 3.0), P["boot"], MAT_LEATHER, "leg_r",
           tint=lambda c, x, y, z: mix(c, P["boot_hi"], blob(x, y, z, 5, 5) * 0.6 - 0.15))
    sc.put((-52, -8, -32, 24, 0, 26), lambda x, y, z: sd_rounded_box(x, y, z, -27.5, -4, 11, 15.5, 22, 11, 5.0), P["boot"], MAT_LEATHER, "leg_r")
    sc.put((-52, -8, -32, 24, 0, 6), lambda x, y, z: sd_rounded_box(x, y, z, -27.5, -4, 2.5, 16.0, 23.5, 2.5, 1.2), P["boot_dk"], MAT_LEATHER, "leg_r")
    sc.put((-50, -8, -30, 24, 54, 70), lambda x, y, z: sd_rounded_box(x, y, z, -28, -1, 53, 13.5, 13.5, 4.5, 3.0), P["boot_hi"], MAT_LEATHER, "leg_r", tint=lambda c, x, y, z: mix(c, P["boot_dk"], blob(x, y, z, 4, 8) * 0.7))
    sc.put((-46, -12, -30, 24, 6, 32), lambda x, y, z: sd_ellipsoid(x, y, z, -27.5, -19, 12, 12, 8, 9), P["boot"], MAT_LEATHER, "leg_r", tint=lambda c, x, y, z: mix(c, P["boot_hi"], blob(x, y, z, 4, 9) * 0.6))
    # bare left shin + foot (pale, blue-grey)
    sc.put((8, 44, -12, 14, 6, 62), lambda x, y, z: sd_tapered_capsule(x, y, z, 27, 1, 56, 30, 0, 16, 8.5, 7.0), P["skin"], MAT_SKIN, "leg_l",
           tint=lambda c, x, y, z: mix(c, P["skin_dk"], blob(x, y, z, 5, 7) * 0.7 - 0.2))
    sc.put((10, 50, -30, 18, 0, 18), lambda x, y, z: sd_rounded_box(x, y, z, 33, -5, 8, 13.5, 22, 8, 4.5), P["skin"], MAT_SKIN, "leg_l",
           tint=lambda c, x, y, z: mix(c, P["skin_dk"], blob(x, y, z, 4, 8) * 0.6))


def toes(sc):
    for i in range(5):
        sc.put((10, 50, -34, -10, 0, 12), lambda x, y, z, i=i: sd_ellipsoid(x, y, z, 24 + i * 4.6, -26.5 + (1.5 if i in (0, 4) else 0), 4.5, 2.1, 3.0, 3.2), P["skin"], MAT_SKIN, "leg_l",
               tint=lambda c, x, y, z: mix(c, P["bone"], 0.25))


def build_coat(sc):
    zs = [40, 62, 90, 120, 150, 180, 205, 225, 242, 252]
    cx = [0, -1, -1, 0, 0, 0, 0, 0, 0, 0]
    cy = [0, 0, 0, 0, -1, -2, -2, -2, -2, -3]
    hx = [49, 52, 47, 41, 37, 36, 37, 40, 40, 33]
    hy = [28, 29, 27, 26, 27, 30, 31, 28, 24, 20]

    def coat_sd(x, y, z):
        return sd_loft(x, y, z, zs, cx, cy, hx, hy)

    def hem(x, y, z):
        saw = np.abs(((x * 0.21 + np.sign(y) * 1.7) % 2.0) - 1.0)
        base = 60 + 14 * saw + 9 * (blob(x, y, z, 7, 4) - 0.5) + 6 * np.abs(x) / 50
        return z > base

    def tint(c, x, y, z):
        w = blob(x, y, z, 9, 1)
        c = mix(c, P["coat_hi"], (w - 0.55) * 3.0)
        c = mix(c, P["coat_lo"], (blob(x, y, z, 14, 6) - 0.62) * 3.0)
        c = mix(c, P["coat_wet"], np.clip((95 - z) / 60, 0, 1) * 0.5 * blob(x, y, z, 8, 9))
        c = mix(c, P["moss"], np.where((y > 5) & (np.abs(x - 12) < 6) & (z > 90) & (z < 240), 0.7, 0) * blob(x, y, z, 4, 3) * 1.4)
        edge = (z - 60 - 0) < 7
        return mix(c, P["coat_tan"], np.where(edge, 0.55, 0))
    sc.put((-60, 60, -36, 36, 40, 255), coat_sd, P["coat"], MAT_CLOTH, "coat", jit=0.1, tint=tint, keep=hem, seed=2.0)
    # front opening: lower slit (belt down) and chest V
    sc.carve((-34, 34, -40, 0, 40, 156), lambda x, y, z: np.maximum(np.abs(x) - (12 + np.clip((150 - z) * 0.07, 0, 9) + 2.5 * np.sin(z * 0.35)), y + 1.0))
    sc.carve((-45, 45, -40, 0, 148, 247), lambda x, y, z: np.maximum(np.abs(x) - (7 + np.clip((z - 150) * 0.25, 0, 30)), y + 1.0))


def build_yoke(sc):
    def yoke_keep(x, y, z):
        saw = np.abs(((x * 0.33 + np.sign(y) * 0.7) % 2.0) - 1.0)
        return z > 208 + 14 * saw + 6 * (blob(x, y, z, 5, 3) - 0.5)
    sc.put((-62, 62, -34, 34, 200, 252), lambda x, y, z: sd_loft(x, y, z, [200, 225, 248], [0, 0, 0], [-2, -2, -2], [52, 50, 38], [31, 30, 22]), P["coat"], MAT_CLOTH, "coat", jit=0.1, keep=yoke_keep, seed=5.0,
           tint=lambda c, x, y, z: mix(mix(c, P["coat_tan"], np.clip((218 - z) / 8 + (blob(x, y, z, 5, 4) - 0.5) * 1.5, 0, 1)), P["coat_lo"], (blob(x, y, z, 9, 1) - 0.55) * 2.0))
    carve_front = ((-30, 30, -40, 0, 150, 250), lambda x, y, z: np.maximum(np.abs(x) - (7 + np.clip((z - 150) * 0.25, 0, 30)), y + 1.0))
    sc.carve(*carve_front)


def build_moss(sc):
    rng = np.random.RandomState(11)
    for k in range(22):
        x0 = rng.uniform(-30, 30) if k < 14 else rng.uniform(-62, 62)
        z0 = rng.uniform(205, 238) if k < 14 else rng.uniform(150, 215)
        ln = rng.uniform(22, 60); sway = rng.uniform(-4, 4); yb = 27 if k < 14 else rng.uniform(-6, 24)
        for j in range(int(ln // 4)):
            zz = z0 - j * 4; xx = x0 + sway * math.sin(j * 0.7)
            sc.put((xx - 4, xx + 4, yb - 5, yb + 8, zz - 4, zz + 4), lambda x, y, z, xx=xx, zz=zz, yb=yb: sd_ellipsoid(x, y, z, xx, yb, zz, 1.9 + 0.6 * (k % 3 == 0), 1.4, 3.2), P["moss"] if k % 2 else P["moss_dk"], MAT_CLOTH, "coat", jit=0.1)


def build_torso(sc):
    sc.put((-34, 34, -26, 26, 138, 244), lambda x, y, z: sd_loft(x, y, z, [138, 150, 200, 244], [0, 0, 0, 0], [0, 0, 0, -1], [29, 28, 29, 26], [19, 20, 22, 19]),
           P["shirt"], MAT_CLOTH, "torso", over=False, tint=lambda c, x, y, z: mix(c, P["shirt_dk"], blob(x, y, z, 5, 4) * 0.8 - 0.2))
    # belt + buckle
    sc.put((-52, 52, -34, 34, 140, 156), lambda x, y, z: sd_loft(x, y, z, [140, 156], [0, 0], [2, 2], [39, 39], [27, 27]) , P["belt"], MAT_LEATHER, "pelvis",
           keep=lambda x, y, z: np.abs(z - 148) < 6, over=False)
    sc.put((-9, 9, -33, -24, 140, 156), lambda x, y, z: sd_rounded_box(x, y, z, 0, -29, 148, 7, 2.2, 6, 1), P["brass"], MAT_STEEL, "pelvis")
    # belt strap across the open front, pouch and hanging strap
    sc.put((-40, 40, -36, -14, 138, 158), lambda x, y, z: sd_rounded_box(x, y, z, 0, -19, 148, 34, 4.5, 6, 1.5), P["belt"], MAT_LEATHER, "pelvis", jit=0.07)
    sc.put((-26, -8, -36, -14, 120, 150), lambda x, y, z: sd_rounded_box(x, y, z, -17, -22, 135, 6.5, 3.5, 8.5, 1.2), P["boot_hi"], MAT_LEATHER, "pelvis", jit=0.07)


def build_pelvis(sc):
    sc.put((-40, 40, -24, 24, 84, 146), lambda x, y, z: sd_loft(x, y, z, [84, 110, 146], [0, 0, 0], [0, 0, 0], [31, 32, 30], [18, 19, 19]), P["pants"], MAT_CLOTH, "pelvis", over=False,
           tint=lambda c, x, y, z: mix(mix(c, P["pants_dk"], blob(x, y, z, 5, 2) * 0.8 - 0.2), P["boot_hi"], (blob(x, y, z, 4, 6) - 0.66) * 3))


def hand(sc, cx, cy, ztop, part):
    """pale hand hanging from the cuff at ztop: palm ~9 wide, fingers curling, ~26 voxels long"""
    tint = lambda c, x, y, z: mix(mix(c, P["skin_dk"], blob(x, y, z, 3.0, 3) * 0.8 - 0.15), P["bone"], 0.2)
    bb = (cx - 14, cx + 14, cy - 12, cy + 12, ztop - 32, ztop)
    sc.put(bb, lambda x, y, z: sd_rounded_box(x, y, z, cx, cy, ztop - 8, 7.0, 3.8, 8.5, 2.2), P["skin"], MAT_SKIN, part, tint=tint)
    for i in range(4):
        fx = cx - 4.8 + i * 3.2; ln = 16 + (3 if i in (1, 2) else 0) - (3 if i == 3 else 0)
        sc.put(bb, lambda x, y, z, fx=fx, ln=ln: sd_tapered_capsule(x, y, z, fx, cy, ztop - 14, fx + 0.5, cy - 1.0, ztop - 14 - ln, 1.7, 1.3), P["skin"], MAT_SKIN, part, tint=tint)
        sc.put(bb, lambda x, y, z, fx=fx, ln=ln: sd_capsule(x, y, z, fx + 0.5, cy - 1.0, ztop - 14 - ln, fx + 0.2, cy - 3.0, ztop - 14 - ln - 2.5, 1.2), P["skin"], MAT_SKIN, part, tint=tint)
    sc.put(bb, lambda x, y, z: sd_tapered_capsule(x, y, z, cx + 6, cy - 1, ztop - 6, cx + 9, cy - 3, ztop - 16, 2.2, 1.5), P["skin"], MAT_SKIN, part, tint=tint)


def build_arms(sc):
    def sleeve(a, b, ra, rb, part, seed):
        sc.put(cap_bb(a, b, max(ra, rb)), lambda x, y, z: sd_tapered_capsule(x, y, z, *a, *b, ra, rb), P["coat"], MAT_CLOTH, part, jit=0.1, seed=seed,
               tint=lambda c, x, y, z: mix(mix(mix(c, P["coat_wet"], 0.4), P["coat_hi"], (blob(x, y, z, 5, seed) - 0.62) * 3.0), P["coat_lo"], (blob(x, y, z, 11, 9) - 0.6) * 3))
    # right arm (x<0): shoulder -> elbow -> wrist, A-pose ~20 deg
    sleeve((-42, 2, 226), (-61, 4, 190), 14, 12.5, "arm_r", 1)
    sleeve((-61, 4, 190), (-78, 8, 162), 12.5, 11.5, "arm_r", 2)
    sleeve((-78, 8, 162), (-80, 8, 157), 13.5, 13.5, "arm_r", 3)
    hand(sc, -83, 8, 157, "arm_r")
    # left arm (x>0)
    sleeve((40, 2, 224), (56, 4, 192), 14, 12.5, "arm_l", 4)
    sleeve((56, 4, 192), (71, 8, 160), 12.5, 11.5, "arm_l", 5)
    sleeve((71, 8, 160), (73, 8, 156), 13.5, 13.5, "arm_l", 6)
    hand(sc, 73, 8, 156, "arm_l")
    for sg, nm in ((-1, "arm_r"), (1, "arm_l")):
        pass


def build_head(sc):
    # hood: dome 21 wide each side, flat-ish crown at z 300, dark lining; face opening x -13..+10, z 250..290
    hood_tint = lambda c, x, y, z: mix(mix(c, P["hood_dk"], (blob(x, y, z, 6, 4) - 0.5) * 1.7), P["moss"], (blob(x, y, z, 4, 5) - 0.45) * 2.6 * np.clip((z - 266) / 8, 0, 1))
    sc.put((-30, 30, -46, 24, 232, 304), lambda x, y, z: np.minimum(sd_ellipsoid(x, y, z, 0, -12, 271, 22.5, 27, 29.5), sd_rounded_box(x, y, z, 0, -12, 254, 21.5, 26, 16, 10.0)), P["hood"], MAT_CLOTH, "hood", jit=0.09, seed=8.0, tint=hood_tint)
    sc.carve((-18, 18, -48, 0, 238, 300), lambda x, y, z: sd_ellipsoid(x, y, z, -1.5, -30, 268, 14, 18, 21.5))
    sc.put((-16, 16, -34, 6, 240, 296), lambda x, y, z: sd_ellipsoid(x, y, z, -1.5, -14, 268, 14.5, 15, 24), P["hood_dk"] * 0.45, MAT_CLOTH, "hood", over=False)
    def tint_skull(c, x, y, z):
        c = mix(c, P["skin"], 0.3)
        return mix(c, P["skin_dk"], np.clip(blob(x, y, z, 2.6, 2) * 0.9 - 0.25, 0, 0.6))
    # skull: x -10..+8, z 250..285; cheekbones, brow, jaw
    sc.put((-14, 14, -42, 0, 244, 292), lambda x, y, z: sd_ellipsoid(x, y, z, -1, -18, 269, 12.2, 12.5, 17.5), P["bone"], MAT_SKIN, "head", tint=tint_skull)
    sc.put((-14, 14, -42, 0, 244, 292), lambda x, y, z: sd_rounded_box(x, y, z, -1, -22, 252, 7.0, 6.5, 6.5, 2.2), P["bone"], MAT_SKIN, "head", tint=tint_skull)
    dark = P["dark"]
    for sx in (-1, 1):        # eye sockets: dark squares, x +-(3..8), z 267..275
        sc.carve((-14, 14, -45, -20, 262, 280), lambda x, y, z, sx=sx: sd_rounded_box(x, y, z, -1 + sx * 5.6, -30.5, 271.5, 2.6, 2.0, 4.6, 1.0))
        sc.put((-14, 14, -42, -20, 262, 280), lambda x, y, z, sx=sx: sd_rounded_box(x, y, z, -1 + sx * 5.6, -29.0, 271.5, 3.0, 1.8, 5.0, 1.0), dark, MAT_CLOTH, "head", jit=0.0)
    sc.put((-6, 6, -42, -20, 256, 268), lambda x, y, z: sd_ellipsoid(x, y, z, -1, -29, 261, 2.2, 2.2, 3.4), dark, MAT_CLOTH, "head", jit=0.0)   # nose
    sc.put((-12, 12, -42, -20, 247, 258), lambda x, y, z: sd_box_(x, y, z, -1, -30.5, 251.5, 6.8, 1.6, 1.0), dark, MAT_CLOTH, "head", jit=0.0)    # mouth gap
    for k in range(-3, 4):    # tooth lines
        sc.put((-12, 12, -42, -20, 247, 258), lambda x, y, z, k=k: sd_box_(x, y, z, -1 + k * 2.1, -30.6, 254.5, 0.4, 1.4, 2.0), P["skin_dk"], MAT_SKIN, "head", jit=0.0)
    # neck shadow + collar roll under the chin
    sc.put((-22, 22, -26, 8, 232, 252), lambda x, y, z: sd_loft(x, y, z, [232, 244, 252], [0, 0, 0], [-4, -4, -4], [20, 15, 11], [15, 13, 10]), P["shirt_dk"], MAT_CLOTH, "head", over=False)
    for sx in (-1, 1):
        sc.put((-46, 46, -30, 14, 226, 268), lambda x, y, z, sx=sx: sd_tapered_capsule(x, y, z, sx * 20, -16, 232, sx * 26, 3, 252, 8, 6), P["coat_hi"], MAT_CLOTH, "coat", jit=0.1)


def sd_box_(x, y, z, cx, cy, cz, hx, hy, hz):
    q = np.maximum(np.maximum(np.abs(x - cx) - hx, np.abs(y - cy) - hy), np.abs(z - cz) - hz)
    return q


def build_trim(sc):
    # lapels along the chest V, buttons, pocket flaps, cuffs
    for sx in (-1, 1):
        a = (sx * 9, -24, 152); b = (sx * 39, -20, 236)
        sc.put(cap_bb(a, b, 8), lambda x, y, z, a=a, b=b: sd_tapered_capsule(x, y, z, *a, *b, 4.6, 6.2), P["coat_hi"], MAT_CLOTH, "coat", jit=0.1,
               tint=lambda c, x, y, z: mix(c, P["coat_lo"], (blob(x, y, z, 6, 2) - 0.5) * 1.2))
        for zb in range(158, 232, 13):
            xe = sx * (7 + (zb - 150) * 0.25 + 8)
            sc.put((xe - 4, xe + 4, -34, -18, zb - 4, zb + 4), lambda x, y, z, xe=xe, zb=zb: sd_ellipsoid(x, y, z, xe, -25.5, zb, 2.6, 2.2, 2.6), P["brass"], MAT_STEEL, "coat", jit=0.04)
        for zb in range(62, 150, 16):
            xe = sx * (13 + np.clip((150 - zb) * 0.07, 0, 9) + 9)
            sc.put((xe - 4, xe + 4, -34, -18, zb - 4, zb + 4), lambda x, y, z, xe=xe, zb=zb: sd_ellipsoid(x, y, z, xe, -27, zb, 2.6, 2.2, 2.6), P["brass"], MAT_STEEL, "coat", jit=0.04)
        sc.put((sx * 24 - 11, sx * 24 + 11, -34, -20, 100, 122), lambda x, y, z, sx=sx: sd_rounded_box(x, y, z, sx * 26, -27, 112, 8, 1.4, 5, 0.6), P["coat_hi"], MAT_CLOTH, "coat", jit=0.08)
    # cuffs
    for (c, r, nm) in (((-80, 8, 160), 13.5, "arm_r"), ((73, 8, 160), 13.5, "arm_l")):
        sc.put((c[0] - 18, c[0] + 18, c[1] - 18, c[1] + 18, c[2] - 9, c[2] + 9), lambda x, y, z, c=c, r=r: np.maximum(np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2) - r, np.abs(z - c[2]) - 5.0), P["coat_tan"], MAT_CLOTH, nm, jit=0.08)


def build_anchor(sc):
    ay = 8.0
    rt = lambda c, x, y, z: mix(mix(c, P["rust_lt"], (blob(x, y, z, 4, 3) - 0.5) * 2.0), P["rust_dk"], (blob(x, y, z, 7, 6) - 0.62) * 2.5)
    # shank (slightly tapering), ring, stock, crown arms with pointed flukes
    sc.put((-90, -60, ay - 8, ay + 8, 14, 152), lambda x, y, z: np.maximum(np.abs(x + 75) - (4.2 + 3.0 * np.clip((z - 20) / 100.0, 0, 1) * 0 + 0.012 * (150 - z) * 0.4), np.maximum(np.abs(y - ay) - 4.2, np.abs(z - 83) - 66)), P["rust"], MAT_STEEL, "anchor", jit=0.07, tint=rt)
    sc.put((-104, -46, ay - 8, ay + 8, 90, 108), lambda x, y, z: np.maximum(np.maximum(np.abs(x + 75) - 24, np.abs(y - ay) - 4.4), np.abs(z - 99) - 4.6), P["rust"], MAT_STEEL, "anchor", jit=0.07, tint=rt)
    for sx in (-1, 1):   # stock end knobs
        sc.put((-104, -46, ay - 8, ay + 8, 90, 108), lambda x, y, z, sx=sx: sd_rounded_box(x, y, z, -75 + sx * 25.5, ay, 99, 2.5, 5.6, 5.6, 1.5), P["rust_dk"], MAT_STEEL, "anchor", tint=rt)
    def arms(x, y, z):
        dx, dz = (x + 76), (z - 52)
        r = np.sqrt(dx * dx + dz * dz)
        ang = np.arctan2(-dz, dx)   # 0 = +x, pi/2 = down
        in_arc = (dz < 12)
        return np.where(in_arc, np.maximum(np.abs(r - 31) - (5.8 - 1.6 * np.clip(np.abs(dx) / 40, 0, 1)), np.abs(y - ay) - 4.2), 1e3)
    sc.put((-118, -32, ay - 8, ay + 8, 4, 70), arms, P["rust"], MAT_STEEL, "anchor", jit=0.07, tint=rt)
    for sx in (-1, 1):   # flukes: flat pointed blades at the arm ends
        sc.put((-118, -32, ay - 8, ay + 8, 20, 72), lambda x, y, z, sx=sx: sd_tapered_capsule(x, y, z, -76 + sx * 30, ay, 44, -76 + sx * 33, ay, 64, 7.5, 0.8), P["rust_lt"], MAT_STEEL, "anchor", tint=rt)
        sc.put((-118, -32, ay - 8, ay + 8, 20, 72), lambda x, y, z, sx=sx: sd_ellipsoid(x, y, z, -76 + sx * 31, ay, 49, 8, 3.2, 12), P["rust"], MAT_STEEL, "anchor", tint=rt)
    sc.put((-90, -60, ay - 8, ay + 8, 2, 20), lambda x, y, z: sd_ellipsoid(x, y, z, -75, ay, 14, 7, 4.5, 8), P["rust_dk"], MAT_STEEL, "anchor", tint=rt)
    # ring + chain links at the top (the hand grips the lowest link)
    sc.put((-95, -55, ay - 8, ay + 8, 140, 176), lambda x, y, z: np.maximum(np.abs(np.sqrt(((x + 75) * 1.0) ** 2 + ((z - 160) * 0.62) ** 2) - 9) - 2.6, np.abs(y - ay) - 3.4), P["rust_dk"], MAT_STEEL, "anchor", tint=rt)
    sc.put((-95, -55, ay - 8, ay + 8, 140, 176), lambda x, y, z: np.maximum(np.abs(np.sqrt(((x + 75) * 0.62) ** 2 + ((z - 150) * 1.0) ** 2) - 6) - 2.0, np.abs(y - ay) - 3.0), P["rust_dk"], MAT_STEEL, "anchor", tint=rt)


def build_lantern(sc):
    """lantern swinging ~11 deg from a ring at (34, -16, 140); built upright in local coords then rotated"""
    px, py, pz, th = 40.0, -26.0, 140.0, 0.3
    c, sn = math.cos(th), math.sin(th)
    bb = (px - 20, px + 40, py - 14, py + 14, pz - 56, pz + 14)

    def L(fn):
        def f(x, y, z):
            dx, dz = x - px, z - pz
            return fn(c * dx + sn * dz, y - py, -sn * dx + c * dz)
        return f
    brass = P["brass"] * 0.85
    sc.put(bb, L(lambda u, v, w: sd_rounded_box(u, v, w, 0, 0, -23, 9.2, 8.2, 14, 1.2)), P["glass"], MAT_EMISSIVE, "lantern",
           tint=lambda col, x, y, z: mix(col, P["glass_core"], np.clip(1.0 - np.abs((c * (x - px) + sn * (z - pz))) / 7.0, 0, 1) * 0.6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            sc.put(bb, L(lambda u, v, w, sx=sx, sy=sy: sd_rounded_box(u, v, w, sx * 9.2, sy * 8.2, -23, 1.7, 1.7, 14.5, 0.5)), brass, MAT_STEEL, "lantern")
    sc.put(bb, L(lambda u, v, w: sd_rounded_box(u, v, w, 0, 8.4, -23, 1.0, 0.9, 14, 0.3)), brass, MAT_STEEL, "lantern")   # mullion front
    sc.put(bb, L(lambda u, v, w: sd_rounded_box(u, v, w, 0, -8.4, -23, 1.0, 0.9, 14, 0.3)), brass, MAT_STEEL, "lantern")
    sc.put(bb, L(lambda u, v, w: sd_rounded_box(u, v, w, 0, 0, -38.5, 12, 11, 2.2, 0.8)), brass, MAT_STEEL, "lantern")   # base plate
    sc.put(bb, L(lambda u, v, w: sd_rounded_box(u, v, w, 0, 0, -41.5, 7, 6, 1.6, 0.6)), P["brass_dk"], MAT_STEEL, "lantern")
    sc.put(bb, L(lambda u, v, w: sd_rounded_box(u, v, w, 0, 0, -8.5, 13.5, 12.5, 1.8, 0.8)), brass, MAT_STEEL, "lantern")   # roof eave
    sc.put(bb, L(lambda u, v, w: sd_tapered_capsule(u, v, w, 0, 0, -9, 0, 0, -3.5, 9.0, 3.2)), brass, MAT_STEEL, "lantern")   # roof cone
    sc.put(bb, L(lambda u, v, w: np.maximum(np.abs(np.sqrt(u * u + (w + 1.2) ** 2) - 3.4) - 0.9, np.abs(v) - 0.9)), P["iron"], MAT_STEEL, "lantern")   # ring
    sc.put(bb, L(lambda u, v, w: sd_capsule(u, v, w, 0, 0, -4.4, 0, 0, -6.5, 1.2)), P["iron"], MAT_STEEL, "lantern")
    # hanging chain up to the belt hook
    sc.put((px - 8, px + 8, py - 6, py + 6, pz, pz + 14), lambda x, y, z: sd_capsule(x, y, z, px - 0.5, py, pz + 3, px - 3, py - 2, pz + 12, 0.9), P["iron"], MAT_STEEL, "lantern")


def build_canvas():
    cv = VoxelCanvas.from_bounds(xmin=-118, xmax=92, ymin=-48, ymax=48, zmin=0.0, zmax=306.0)
    sc = Sc(cv)
    for fn in (build_coat, build_torso, build_pelvis, build_legs, toes, build_arms, build_yoke, build_trim, build_head, build_moss, build_anchor, build_lantern):
        fn(sc)
    cv.clean(passes=1)
    return cv
