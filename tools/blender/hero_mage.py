"""Voxel mage hero, built from scratch after reference_art/characters/hero_mage_robe_reference.png.

The model is a numpy voxel grid (x = the character's right, y = forward, z = up, z=0 the sole), about 64
voxels to the top of the hair, with proportions measured from the reference (as fractions of the height:
boot tops 0.16, front hem 0.19, belt 0.50, collar gem 0.66, shoulders 0.70, chin 0.77, eyes 0.82, orb 0.90).
Every voxel is drawn as its own cube with a darker rim, like the reference. Standalone: own scene, camera
(game iso: 30 degree elevation, 2:1 diamonds, art scale 2.0), lights and materials.

    blender -b --python tools/blender/hero_mage.py -- <out.png> [--zoom=1] [--turn=0.45] [--samples=24]
        [--compare=<reference.png>]   also writes <out>_compare.png: reference | render, same height
        [--paste=<game shot.png> --at=X,Y]   also writes <out>_ingame.png: the zoom-1 sprite pasted 1:1
                                             with its feet at X,Y, plus a 2x crop
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

VOX = 1.62 / 64  # world units per voxel (the hero is 1.62 units to the hair top)
FRAME = 256  # sprite frame at zoom 1, art scale 2.0; feet at (128, 196)
FOOT_FROM_BOTTOM = 60
PX_PER_UNIT = 64 * 2.0 / math.sqrt(2.0)

XS, YS, ZS = np.arange(-26, 27), np.arange(-18, 19), np.arange(0, 74)
X, Y, Z = (a.astype(np.float64) for a in np.meshgrid(XS, YS, ZS, indexing="ij"))
FILL = np.zeros(X.shape, bool)
COL = np.zeros(X.shape + (3,), np.float64)  # sRGB 0..1
EMIT = np.zeros(X.shape, bool)
NOISE = np.random.default_rng(7).random(X.shape)


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def paint(mask, colour, jit=0.06, emit=False):
    if not mask.any():
        return
    k = 1.0 + (NOISE[mask] - 0.5) * 2.0 * jit
    COL[mask] = np.clip(hexc(colour)[None, :] * k[:, None], 0, 1)
    FILL[mask] = True
    EMIT[mask] = emit


def paint_ramp(mask, shades, t, jit=0.05, emit=False):
    """Paints each voxel of mask with shades[i], i picked from t (0..1)."""
    idx = np.clip((t * len(shades)).astype(int), 0, len(shades) - 1)
    for i, s in enumerate(shades):
        paint(mask & (idx == i), s, jit, emit)


def light(nx, ny, nz):
    """Baked light term for a surface direction: from above, the front and the character's right
    (which faces the screen's upper left in the reference pose)."""
    m = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    return 0.5 + 0.38 * nz / m + 0.22 * nx / m + 0.16 * ny / m


def ellipsoid(c, r):
    return ((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2 <= 1.0


def capsule(p0, p1, r0, r1):
    """Tapered capsule; returns (mask, t along the axis, nx, ny, nz offset from the axis)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L2 = float(d @ d) or 1e-9
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1] + (Z - p0[2]) * d[2]) / L2, 0, 1)
    cx, cy, cz = p0[0] + t * d[0], p0[1] + t * d[1], p0[2] + t * d[2]
    nx, ny, nz = X - cx, Y - cy, Z - cz
    return nx * nx + ny * ny + nz * nz <= (r0 + (r1 - r0) * t) ** 2, t, nx, ny, nz


def chain(points, radii):
    m = np.zeros(X.shape, bool)
    n = [np.zeros(X.shape) for _ in range(3)]
    for a in range(len(points) - 1):
        ma, _, nx, ny, nz = capsule(points[a], points[a + 1], radii[a], radii[a + 1])
        new = ma & ~m
        for arr, v in zip(n, (nx, ny, nz)):
            arr[new] = v[new]
        m |= ma
    return m, n


def at(x, y, z):
    return (X == x) & (Y == y) & (Z == z)


def front_y(mask, x, z):
    """Largest y of mask in column (x, z), or None."""
    i, k = x - XS[0], z - ZS[0]
    col = np.nonzero(mask[i, :, k])[0]
    return int(YS[col.max()]) if col.size else None


def stamp(mask_src, x, z, colour, out=0, jit=0.03, emit=False):
    y = front_y(mask_src, x, z)
    if y is not None:
        paint(at(x, y + out, z), colour, jit, emit)


# ---------------------------------------------------------------- palette
SKIN = ("#c98a6c", "#e3a985", "#f2c4a0", "#f9d8bd")
HAIR = ("#2c190c", "#462915", "#613a20", "#80502d", "#9c6a3d")
ROBE = ("#18286e", "#21399a", "#2a4bb8", "#3660d2", "#4a76e2")
LINING = "#121d52"
GOLD = ("#93652a", "#c08f3c", "#ddb055", "#f2d48a")
BOOT = ("#3a2214", "#573420", "#71452a", "#8d5a37")
PANTS = ("#2a2834", "#3a3846", "#4a4858")
WOOD = ("#3b2414", "#59371f", "#76492a", "#94603a")
BELT = ("#3e2615", "#5a3820", "#76502e")
SILVER = ("#6f7078", "#a3a4ad", "#d5d6de")
SHIRT = ("#b9b3a6", "#ded9cd", "#f3efe6")
ORB = ("#0f2c9e", "#2453e6", "#4f8cff", "#9cc8ff", "#e4f2ff")
GEM = ("#13348f", "#2d62e8", "#8fbaff")


# ---------------------------------------------------------------- body parts
def boots_and_legs():
    for s in (1, -1):
        cx = s * 3.4
        sole = (((X - cx) / 3.1) ** 2 + ((Y - 1.3) / 4.6) ** 2 <= 1) & (Z <= 1)
        foot = (((X - cx) / 3.0) ** 2 + ((Y - 1.0) / 4.1) ** 2 <= 1) & (Z >= 2) & (Z <= 4)
        shaft = (((X - cx) / 2.8) ** 2 + ((Y - 0.1) / 2.8) ** 2 <= 1) & (Z >= 5) & (Z <= 8)
        cuff = (((X - cx) / 3.25) ** 2 + ((Y - 0.1) / 3.2) ** 2 <= 1) & (Z >= 9) & (Z <= 10)
        paint(sole, BOOT[0])
        t = light((X - cx) / 3, (Y - 1) / 4, (Z - 3) / 3)
        paint_ramp(foot | shaft, BOOT[1:], t)
        paint_ramp(cuff, BOOT[2:], t + 0.1)
        paint(shaft & (Z == 5), SILVER[1])  # ankle strap
        paint(foot & (Z == 3) & (Y >= 3), SILVER[1])  # instep strap
        paint(cuff & (Z == 10) & (np.abs(Y - 2) < 0.6) & (np.abs(X - cx) < 0.6), SILVER[2])
        leg, t2, nx, ny, nz = capsule((cx, 0.1, 10), (s * 2.6, 0.2, 25), 2.5, 2.3)
        tl = light(nx, ny, nz) - 0.18 * ((np.round(Z) % 4 == 0) & (ny > 0))  # fabric folds
        paint_ramp(leg & (Z >= 11), PANTS, tl)


def robe():
    zt = [5, 12, 20, 28, 31, 33, 38, 44, 46, 47]
    rxt = [10.8, 10.0, 8.6, 7.0, 6.6, 6.4, 6.9, 7.7, 7.1, 5.2]
    ryt = [7.2, 6.8, 5.8, 4.8, 4.5, 4.3, 4.5, 4.9, 4.7, 3.9]
    rx, ry = np.interp(Z, zt, rxt), np.interp(Z, zt, ryt)
    f = np.clip(27 - Z, 0, None)
    cx, cy = -0.10 * f, -0.3 - 0.07 * f
    rxs = np.where(X < cx, rx * (1 + 0.02 * f), rx)  # the cape flares out on the character's left
    u, v = (X - cx) / rxs, (Y - cy) / ry
    r2 = u * u + v * v
    inner = ((X - cx) / np.maximum(rxs - 1.8, 0.5)) ** 2 + ((Y - cy) / np.maximum(ry - 1.8, 0.5)) ** 2
    hem = 12.6 + 1.0 * v - 7.5 * np.clip(-u, 0, 1) * (v < 0.45) * (1 + 0.15 * np.sin(Y * 1.7))
    body = (r2 <= 1) & ((inner > 1) | (Z >= 45)) & (Z >= hem) & (Z <= 47)
    w = np.where(Z < 30.5, 1.0 + (30.5 - Z) * 0.21, np.where(Z > 32.5, 0.5 + (Z - 33) * 0.17, -9.0))
    body &= ~((v > 0) & (np.abs(X) < w))
    outer = r2 > 0.68
    # cloth: vertical folds below the belt, lighter crests and darker valleys
    a = np.arctan2(v, u)
    fold = np.sin(a * 9 + Z * 0.08) * np.clip((31 - Z) / 12, 0, 1)
    t = light(u, v, np.where(Z > 44, 0.8, 0.12)) + 0.16 * fold + (NOISE - 0.5) * 0.22
    paint_ramp(body & outer, ROBE, t, jit=0.04)
    paint(body & ~outer, LINING, jit=0.05)
    # gold trim along the opening and the hem
    edge = body & (v > 0) & (w > 0) & (np.abs(X) - w < 1.5)
    paint_ramp(edge, GOLD[1:], light(u, v, 0.2), jit=0.04)
    paint_ramp(body & (Z < hem + 1.3), GOLD[:3], light(u, v, -0.2) + 0.15, jit=0.05)
    # embroidery: small gold crosses in a band above the hem
    sarc = np.round(a * (rx + ry) / 2.0)
    ds = (sarc % 6) - 3
    h = np.round(Z - hem - 3.2)
    motif = ((np.abs(ds) <= 1) & (h == 0)) | ((ds == 0) & (np.abs(h) <= 1))
    paint(body & outer & motif & ~edge & (Z >= hem + 1.3), GOLD[1], jit=0.06)
    # a few gold glyphs on the chest panels
    glyph = (Z >= 35) & (Z <= 42) & (np.abs(X) >= 2.5) & (NOISE < 0.05)
    paint(body & outer & glyph & ~edge, GOLD[2], jit=0.05)
    return cx, cy


def shirt_belt_collar():
    shirt = (((X / 5.2) ** 2 + ((Y - 0.1) / 3.8) ** 2) <= 1) & (Z >= 33) & (Z <= 46) & ~FILL
    paint_ramp(shirt, SHIRT, 0.55 + 0.4 * (NOISE - 0.5) - 0.3 * ((np.abs(X) == 1) & (Z % 3 == 0)))
    neck, _, nx, ny, nz = capsule((0, 0.3, 45), (0, 0.3, 49), 1.9, 1.8)
    paint(neck, SKIN[1])
    # belt
    rxb, ryb = 7.2, 5.1
    belt = (((X / rxb) ** 2 + ((Y + 0.3) / ryb) ** 2) <= 1) & (Z >= 30) & (Z <= 32)
    paint_ramp(belt, BELT, np.where(Z == 31, 0.75, 0.3) + (NOISE - 0.5) * 0.3)
    yb = front_y(FILL, 0, 31)
    for x in range(-2, 3):
        for z in range(29, 34):
            frame = abs(x) == 2 or z in (29, 33)
            paint(at(x, yb + 1, z), GOLD[2] if frame and (x + z) % 2 else GOLD[1] if frame else GEM[0])
    for x, z, c in ((-1, 32, GEM[2]), (0, 32, GEM[1]), (1, 32, GEM[1]), (-1, 31, GEM[1]), (0, 31, GEM[2]),
                    (1, 31, GEM[1]), (0, 30, GEM[0])):
        paint(at(x, yb + 1, z), c)
    paint(at(0, yb + 2, 31), GEM[2], jit=0)
    # pouch on the left hip
    pouch = (X >= -7) & (X <= -5) & (Y >= 1) & (Y <= 3) & (Z >= 24) & (Z <= 29)
    paint_ramp(pouch, BELT, 0.35 + 0.4 * (Z >= 28) + (NOISE - 0.5) * 0.3)
    paint(at(-6, 4, 28), GOLD[2])
    # high collar: open at the front, taller at the back, gold rim
    rc = 5.0 + (Z - 43) * 0.27
    cu, cv = X / rc, (Y + 0.8) / (rc * 0.85)
    cr = cu * cu + cv * cv
    ztop = 50.5 + 3.5 * np.clip(-cv, 0, 1)
    vopen = 0.28 - (Z - 43) * 0.03
    collar = (cr <= 1) & (cr >= 0.6) & (Z >= 43) & (Z <= ztop) & (cv < vopen)
    rim = collar & ((Z >= ztop - 1) | (cv > vopen - 0.22))
    paint_ramp(collar & (cr > 0.8) & ~rim, ROBE, light(cu, cv, 0.3) + (NOISE - 0.5) * 0.2)
    paint(collar & (cr <= 0.8) & ~rim, LINING)
    paint_ramp(rim, GOLD[1:], light(cu, cv, 0.5))
    # clasp: gold diamond with a blue gem
    for x in range(-2, 3):
        for z in range(41, 46):
            d = abs(x) + abs(z - 43)
            if d <= 2:
                stamp(FILL, x, z, GEM[1] if d == 0 else GEM[2] if (x, z) == (-1, 44) else GEM[0] if d == 1 else GOLD[2],
                      out=1)
    stamp(FILL, 0, 43, GEM[2], out=1)


def arms():
    def sleeve(points, radii, cuff_from):
        m, (nx, ny, nz) = chain(points, radii)
        m &= ~(FILL & ~m)  # do not paint over the body
        paint_ramp(m, ROBE, light(nx, ny, nz) + (NOISE - 0.5) * 0.25)
        end = np.array(points[-1], float)
        d = end - np.array(points[-2], float)
        d /= np.linalg.norm(d)
        along = (X - end[0]) * d[0] + (Y - end[1]) * d[1] + (Z - end[2]) * d[2]
        paint_ramp(m & (along > -cuff_from), GOLD[1:], light(nx, ny, nz))
        hollow, _, _, _, _ = capsule(end - d * 1.4, end + d * 2, radii[-1] - 1.0, radii[-1] - 1.0)
        FILL[hollow & m] = False
        return end, d

    # left arm (the character's left, screen right) hangs at the side
    end, d = sleeve([(-6.8, -0.6, 45), (-8.0, 0.0, 37), (-8.7, 0.6, 30.5)], [2.5, 2.9, 3.5], 1.2)
    br, _, nx, ny, nz = capsule((-8.7, 0.7, 31), (-8.8, 0.8, 28.6), 1.7, 1.7)
    paint_ramp(br, BELT, light(nx, ny, nz))
    hand, _, nx, ny, nz = capsule((-8.8, 0.9, 28.2), (-8.9, 1.3, 25.4), 1.55, 1.35)
    paint_ramp(hand, SKIN, light(nx, ny, nz), jit=0.02)
    for z in (26, 27):
        stamp(hand, -8, z, SKIN[0])
    # right arm reaches out to the staff
    sleeve([(6.8, -0.6, 45), (10.0, 1.0, 38.6), (12.7, 3.7, 37.7)], [2.5, 2.9, 3.6], 1.2)
    drape, (nx, ny, nz) = chain([(10.6, 1.9, 37.2), (11.2, 2.5, 32.8)], [2.6, 2.1])
    drape &= ~FILL
    paint_ramp(drape, ROBE, light(nx, ny, nz) + (NOISE - 0.5) * 0.25)
    paint_ramp(drape & (Z <= 33.5), GOLD[1:], light(nx, ny, nz))
    br, _, nx, ny, nz = capsule((12.8, 3.8, 37.6), (13.7, 4.6, 37.4), 1.7, 1.7)
    paint_ramp(br, BELT, light(nx, ny, nz))


def staff():
    sx, sy = 14.3, 5.0
    for z in range(0, 56):
        ox = round(0.7 * math.sin(z * 0.47) + 0.4 * math.sin(z * 1.31))
        oy = round(0.5 * math.cos(z * 0.39))
        knot = z in (13, 14, 22, 33, 34, 46, 47)
        r = 1.6 if knot else 1.05
        sl = (np.abs(X - sx - ox) <= r) & (np.abs(Y - sy - oy) <= r) & (Z == z)
        if not knot and z % 3 == 1:  # round off the corners on some layers
            sl &= ~((np.abs(X - sx - ox) > 0.6) & (np.abs(Y - sy - oy) > 0.6))
        t = 0.45 + 0.3 * (Y - sy - oy) + 0.25 * (X - sx - ox) + (NOISE - 0.5) * 0.5
        paint_ramp(sl, WOOD, t, jit=0.08)
    ring = ((X - sx) ** 2 + (Y - sy) ** 2 <= 2.6) & (Z >= 6) & (Z <= 7)
    paint_ramp(ring, SILVER, light(X - sx, Y - sy, 0.3))
    oc = np.array([sx, sy, 60.5])
    cup = ((X - sx) ** 2 + (Y - sy) ** 2 <= 5.5) & (Z >= 54) & (Z <= 56)
    paint_ramp(cup, WOOD, 0.5 + (NOISE - 0.5) * 0.6)
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3
        c, s = math.cos(a), math.sin(a)
        m, (nx, ny, nz) = chain([(sx + c * 1.6, sy + s * 1.6, 55), (sx + c * 4.2, sy + s * 4.2, 59),
                                 (sx + c * 3.4, sy + s * 3.4, 63.2)], [1.0, 0.85, 0.55])
        paint_ramp(m, WOOD[1:], light(nx, ny, nz) + (NOISE - 0.5) * 0.3, jit=0.08)
    orb = ellipsoid(oc, (3.7, 3.7, 3.7))
    nx, ny, nz = X - oc[0], Y - oc[1], Z - oc[2]
    t = 0.45 + 0.35 * nz / 3.7 + 0.25 * nx / 3.7 + 0.15 * ny / 3.7 + (NOISE - 0.5) * 0.35
    paint_ramp(orb, ORB, t, jit=0.06, emit=True)
    rng = np.random.default_rng(3)
    n = 0
    while n < 10:
        a, e, rr = rng.uniform(0, 2 * math.pi), rng.uniform(-0.7, 0.9), rng.uniform(5.2, 8.5)
        p = (round(oc[0] + rr * math.cos(a)), round(oc[1] + rr * math.sin(a) * 0.6), round(oc[2] + rr * e))
        size = 1 if n % 3 else 2
        m = (X >= p[0]) & (X < p[0] + size) & (Y >= p[1]) & (Y < p[1] + size) & (Z >= p[2]) & (Z < p[2] + size)
        paint(m, ORB[2] if n % 2 else ORB[1], jit=0.1, emit=True)
        n += 1


def hand_on_staff():
    hand, _, nx, ny, nz = capsule((14.3, 5.0, 39.0), (14.3, 5.1, 35.6), 1.95, 1.95)
    paint_ramp(hand, SKIN, light(nx, ny, nz), jit=0.02)
    for z in (36, 37, 38):  # finger gaps on the front
        stamp(hand, 15, z, SKIN[0])
    paint(at(13, 7, 39), SKIN[2])  # thumb over the top


def head_and_hair():
    hc = (0.0, 0.7, 54.4)
    sq = np.clip(1 - (53 - Z) * 0.085, 0.45, 1)  # narrower jaw
    head = ((X - hc[0]) / (4.9 * sq)) ** 2 + ((Y - hc[1]) / (4.6 * sq)) ** 2 + ((Z - hc[2]) / 5.6) ** 2 <= 1
    ears = (np.abs(np.abs(X) - 5) < 0.6) & (Y >= 0) & (Y <= 1) & (Z >= 51) & (Z <= 54)
    head |= ears
    paint_ramp(head, SKIN, light(X - hc[0], Y - hc[1] + 2.0, Z - hc[2]) + 0.1, jit=0.02)

    # hair: a cap that leaves the face open, then messy locks
    cap = ellipsoid((0, -0.4, 56.9), (6.1, 5.9, 6.3))
    cap &= ~((Y > 1.2) & (Z < 57.6) & (np.abs(X) < 4.4))
    cap &= ~((Y > -1) & (Z < 50.5) & (np.abs(X) < 4.6))
    cap &= Z >= 49
    hair = cap.copy()
    hn = [X - 0.0, Y + 0.4, Z - 56.9]
    rng = np.random.default_rng(11)
    locks = []
    for i, x in enumerate(np.linspace(-4.3, 4.3, 7)):  # fringe over the forehead, ending above the eyes
        sgn = 1 if i % 2 else -1
        locks.append(([(x, 2.4, 61.6), (x + 0.5 * sgn, 5.4, 58.2), (x + 1.1 * sgn, 6.1, 55.7 + 0.4 * (i % 3 == 1))],
                      [1.35, 0.95, 0.45]))
    for s in (1, -1):  # side locks in front of the ears
        locks.append(([(s * 5.2, 2.0, 58.5), (s * 5.8, 3.0, 53.5), (s * 5.4, 3.6, 50.6)], [1.3, 0.9, 0.45]))
    for _ in range(30):  # messy locks on the crown, sides and back, curling down at the ends
        a = rng.uniform(0, 2 * math.pi)
        e = rng.uniform(0.1, 0.95)
        q = math.sqrt(1 - e * e)
        n = np.array([math.cos(a) * q, math.sin(a) * q, e])
        if n[1] > 0.35 and e < 0.75:
            continue
        p0 = np.array([0, -0.4, 56.9]) + n * np.array([5.0, 4.8, 5.2])
        l1, l2 = rng.uniform(1.8, 3.2), rng.uniform(1.4, 2.6)
        p1 = p0 + n * l1 + np.array([0, 0, 0.8])
        p2 = p1 + (n * 0.7 + np.array([rng.uniform(-0.4, 0.4), -0.2, -1.0])) * l2
        locks.append(([tuple(p0), tuple(p1), tuple(p2)], [1.45, 1.0, 0.45]))
    lock_shift = np.zeros(X.shape)
    for k, (pts, rr) in enumerate(locks):
        m, (nx, ny, nz) = chain(pts, rr)
        new = m & ~hair
        for arr, v in zip(hn, (nx, ny, nz)):
            arr[new] = v[new]
        lock_shift[m] = (k * 0.37) % 0.3 - 0.15
        hair |= m
    t = light(hn[0], hn[1], hn[2]) + lock_shift + (NOISE - 0.5) * 0.22
    paint_ramp(hair, HAIR, t, jit=0.04)
    skin = head & ~hair

    # face, drawn on the front of the skin
    for s in (1, -1):
        for x, c in ((2, HAIR[1]), (3, HAIR[1])):
            stamp(skin, s * x, 56, c)
        for x in (1, 2, 3, 4):
            stamp(skin, s * x, 55 if x == 4 else 54, "#24161c", jit=0)
        for (x, z), c in {(1, 53): GEM[0], (2, 53): "#ffffff", (3, 53): GEM[0],
                          (1, 52): GEM[1], (2, 52): GEM[2], (3, 52): GEM[1], (4, 54): "#24161c"}.items():
            stamp(skin, s * x, z, c, jit=0)
        stamp(skin, s * 4, 51, "#eba08a")
    stamp(skin, 0, 51, SKIN[0])
    stamp(skin, 0, 49, "#a65a4e", jit=0)
    stamp(skin, 1, 49, "#a65a4e", jit=0)
    stamp(skin, -1, 50, SKIN[1])


def build_model():
    boots_and_legs()
    robe()
    shirt_belt_collar()
    arms()
    staff()
    hand_on_staff()
    head_and_hair()


# ---------------------------------------------------------------- mesh, materials, render
FACES = (((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
         ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
         ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
         ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
         ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
         ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))))


def make_mesh(parent):
    pad = np.pad(FILL, 1)
    verts, cols, mats = [], [], []
    shown = np.zeros(FILL.shape, bool)
    for (dx, dy, dz), corners in FACES:
        nb = pad[1 + dx:1 + dx + FILL.shape[0], 1 + dy:1 + dy + FILL.shape[1], 1 + dz:1 + dz + FILL.shape[2]]
        ex = FILL & ~nb
        shown |= ex
        idx = np.argwhere(ex)
        base = np.stack([XS[idx[:, 0]] - 0.5, YS[idx[:, 1]] - 0.5, ZS[idx[:, 2]].astype(float)], 1)
        for c in corners:
            pass
        quad = base[:, None, :] + np.array(corners, float)[None, :, :]
        verts.append(quad.reshape(-1, 3))
        cols.append(COL[ex])
        mats.append(EMIT[ex])
    v = np.concatenate(verts) * VOX
    c = np.concatenate(cols)
    m = np.concatenate(mats).astype(int)
    nf = len(m)
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    me = bpy.data.meshes.new("mage")
    me.from_pydata(v.tolist(), [], np.arange(nf * 4).reshape(nf, 4).tolist())
    me.materials.append(material("cube", False))
    me.materials.append(material("glow", True))
    me.polygons.foreach_set("material_index", m.tolist())
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.tile([0, 0, 1, 0, 1, 1, 0, 1], nf).astype(np.float32))
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    rgba = np.concatenate([lin, np.ones((nf, 1))], 1)
    ca.data.foreach_set("color", np.repeat(rgba, 4, 0).ravel().astype(np.float32))
    ob = bpy.data.objects.new("mage", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    return int(FILL.sum()), int(shown.sum())


def material(name, glow):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    col = nt.nodes.new("ShaderNodeAttribute")
    col.attribute_name = "Col"
    if glow:
        nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(col.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 3.0
        return mat
    # darker rim on every cube face: 0.7 at the edge, 1.0 from 14% in
    uvn = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uvn.outputs["UV"], sep.inputs[0])

    def m(op, a, b):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    u, v = sep.outputs["X"], sep.outputs["Y"]
    e = m("MINIMUM", m("MINIMUM", u, m("SUBTRACT", 1.0, u)), m("MINIMUM", v, m("SUBTRACT", 1.0, v)))
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.clamp = True
    nt.links.new(e, rng.inputs["Value"])
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = 0.0, 0.14
    rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 0.7, 1.0
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    nt.links.new(col.outputs["Color"], mul.inputs[0])
    nt.links.new(rng.outputs[0], mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], bsdf.inputs["Base Color"])
    return mat


def setup_scene(zoom, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "CUDA"
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception:
        sc.render.threads_mode = "FIXED"
        sc.render.threads = max(1, (os.cpu_count() or 4) - 2)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    size = FRAME * zoom
    sc.render.resolution_x = sc.render.resolution_y = size
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = size / (PX_PER_UNIT * zoom)
    cd.shift_y = (size / 2 - FOOT_FROM_BOTTOM * zoom) / size
    cd.clip_end = 300
    cam = bpy.data.objects.new("cam", cd)
    rot = mathutils.Euler((math.radians(60), 0, math.radians(45)), "XYZ")
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0, 0, 80))
    sc.collection.objects.link(cam)
    sc.camera = cam
    m = rot.to_matrix()
    for name, e, col, d, ang in (("key", 3.6, (1.0, 0.95, 0.86), (-0.7, 0.65, 0.6), 6.0),
                                 ("fill", 0.7, (0.72, 0.82, 1.0), (0.85, 0.1, 0.5), 45.0)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy, ld.color, ld.angle = e, col, math.radians(ang)
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = (-(m @ mathutils.Vector(d)).normalized()).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.45, 0.5, 0.62, 1)
    bg.inputs["Strength"].default_value = 0.6
    sc.world = w
    return sc, m


# ---------------------------------------------------------------- pictures for review
def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    return np.array(im.pixels[:]).reshape(h, w, 4)[::-1].copy()


def save(img, path):
    o = bpy.data.images.new(os.path.basename(path), img.shape[1], img.shape[0], alpha=True)
    o.pixels = img[::-1].ravel()
    o.filepath_raw = path
    o.file_format = "PNG"
    o.save()


def resize(img, h):
    H, W = img.shape[:2]
    w = max(1, round(W * h / H))
    return img[(np.arange(h) * H / h).astype(int)][:, (np.arange(w) * W / w).astype(int)]


def over(img, bg):
    a = img[..., 3:4]
    out = img.copy()
    out[..., :3] = img[..., :3] * a + np.array(bg)[None, None, :] * (1 - a)
    out[..., 3] = 1
    return out


def side_by_side(ims, bg=(0.16, 0.165, 0.19), gap=24):
    H = max(i.shape[0] for i in ims)
    W = sum(i.shape[1] for i in ims) + gap * (len(ims) + 1)
    can = np.zeros((H + 2 * gap, W, 4))
    can[..., :3] = bg
    can[..., 3] = 1
    x = gap
    for i in ims:
        can[gap:gap + i.shape[0], x:x + i.shape[1]] = i
        x += i.shape[1] + gap
    return can


def compare(out, ref_path, h=900):
    ref = load(ref_path)
    H, W = ref.shape[:2]
    ref = ref[int(H * 0.28):int(H * 0.83), int(W * 0.08):int(W * 0.98)]
    img = load(out)
    ys, xs = np.nonzero(img[..., 3] > 0.05)
    img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rh = round(h * 1.0)
    save(side_by_side([resize(ref, rh), resize(over(img, (0.16, 0.165, 0.19)), round(h * 0.93))]),
         out[:-4] + "_compare.png")


def paste(out, shot_path, foot):
    shot = load(shot_path)
    spr = load(out)
    x0, y0 = foot[0] - FRAME // 2, foot[1] - (FRAME - FOOT_FROM_BOTTOM)
    sub = shot[y0:y0 + FRAME, x0:x0 + FRAME]
    a = spr[..., 3:4]
    sub[..., :3] = spr[..., :3] * a + sub[..., :3] * (1 - a)
    view = shot[:768]
    cx0, cy0 = max(0, foot[0] - 130), max(0, foot[1] - 230)
    crop = view[cy0:cy0 + 300, cx0:cx0 + 320]
    save(side_by_side([view, np.repeat(np.repeat(crop, 2, 0), 2, 1)]), out[:-4] + "_ingame.png")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = [a for a in argv if not a.startswith("--")][0]
    opt = {a[2:].split("=")[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in argv if a.startswith("--")}
    zoom = int(opt.get("zoom", 1))
    build_model()
    sc, m = setup_scene(zoom, int(opt.get("samples", 24)))
    root = bpy.data.objects.new("root", None)
    sc.collection.objects.link(root)
    right = mathutils.Vector((m[0][0], m[1][0], 0)).normalized()
    to_cam = mathutils.Vector((m[0][2], m[1][2], 0)).normalized()
    f = to_cam - float(opt.get("turn", 0.45)) * right
    root.rotation_euler = (0, 0, math.atan2(f.y, f.x) - math.pi / 2)
    total, shown = make_mesh(root)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    if "compare" in opt:
        compare(out, opt["compare"])
    if "paste" in opt:
        paste(out, opt["paste"], [int(v) for v in opt.get("at", "215,318").split(",")])
    zs = np.nonzero(FILL.any(axis=(0, 1)))[0]
    print(f"voxels={total} visible={shown} height={zs.max() - zs.min() + 1} -> {out}", flush=True)


main()
