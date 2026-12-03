"""Mock-up (no game assets): mine props built from visible 1/32 u cubes, flat-shaded, one tint per cube, on the approved wall_b2 rock face.

    set KIT_ART_SCALE=1.4286      (art scale 2.0 x in-game zoom 0.7143: one render pixel = one phone pixel)
    blender -b --python tools/blender/mine_props_mockup.py -- pall [--samples=24] [--out=build/mockups/mine_v2]
    (also: pscene | psheet)

Props: wall torch, timber shoring, tunnel mouth, decline, rails (straight + 90 degree curve, no gaps) with sleepers, minecart with ore,
stalagmites, ore veins and one crystal cluster in the wall. Walls are an L (a +y facing wall A and a +x facing wall B).
Everything lives in one voxel grid (Grid); wall props are placed through Mount, a frame (s along the wall, h up, d out of the face).
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import mine_kit as K  # noqa: E402
import mine_walls as W  # noqa: E402
import mine_rock_options as R  # noqa: E402
import mine_voxel_options as V  # noqa: E402
import mine_rock32 as RK  # noqa: E402
import mine_v2_mockup as M  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
args = sys.argv[sys.argv.index("--") + 1:]
v = 1.0 / 32.0
OW, HK, PW = 41, 75, 7      # tunnel opening width and height, post thickness (cubes)
NC = 2                      # wall props sit on a face this many cubes behind the wall line

_src = open(os.path.join(HERE, "kit2_style_mockup.py"), encoding="utf-8").read().split("\n")
_a = next(i for i, ln in enumerate(_src) if ln.startswith("FONT = {"))
_b = next(i for i, ln in enumerate(_src) if ln.startswith("def bbox_crop"))
exec("\n".join(_src[_a:_b]), globals())          # FONT, text(), blank(), paste()


def opt(name, default):
    for a in args:
        if a.startswith(f"--{name}="):
            return type(default)(a.split("=", 1)[1])
    return default


def n01(x, z, scale, octaves, seed):
    return np.clip(K.fbm(x, z, scale, octaves, seed) * 0.5 + 0.5, 0, 1)


def h01(*a):
    x = 0
    for n_, p in zip(a, (7919, 104729, 1299709, 15485863)):
        x = x + np.asarray(n_, np.int64) * p
    return V.hash01(np.asarray(x))


def hx(s):
    return np.array(C.hex_rgb(s), np.float32)


# --- colour functions (take three index arrays) -------------------------------------------------------------------------

def wood(base="#6b4a2d", axis=0, var=0.22):
    b = hx(base)
    gy = hx("#857a6b")

    def f(a, b_, c):
        idx = (a, b_, c)
        o = [idx[i] for i in range(3) if i != axis]
        gr = h01(o[0], o[1], 11)                                   # grain streak along the long axis
        pc = h01(a * 3 + 1, b_ * 5 + 2, c * 7 + 3)
        fac = (0.70 + 0.55 * gr) * (1 + (pc - 0.5) * var)
        col = b * fac[..., None]
        wg = (h01(o[0] // 2, o[1] // 2, 29) > 0.87).astype(np.float32)[..., None] * 0.45       # weathered grey patches
        return np.clip(col * (1 - wg) + gy * wg * fac[..., None], 0, 1)
    return f


def iron(base="#3a393c", rust=0.16):
    b = hx(base)
    rs = hx("#7b4a33")

    def f(a, b_, c):
        pc = h01(a * 3 + 1, b_ * 5 + 2, c * 7 + 3)
        col = b * (0.8 + 0.4 * pc)[..., None]
        m = (pc > 1 - rust).astype(np.float32)[..., None]
        return col * (1 - m) + rs * (0.7 + 0.5 * pc)[..., None] * m
    return f


def dirt(a, b_, c):
    sh = a.shape
    col = W.dirt_rgb((a * v).ravel().astype(np.float32), (c * v + b_ * v).ravel().astype(np.float32)).reshape(sh + (3,))
    return col * (0.85 + 0.3 * h01(a, b_, c))[..., None]


# --- the grid ---------------------------------------------------------------------------------------------------------------

class Grid:
    def __init__(s, x0, x1, y0, y1, zlo=-0.625, zhi=2.0, vox=v):
        s.v = vox
        s.x0, s.y0, s.zlo = x0, y0, zlo
        s.nx, s.ny = int(round((x1 - x0) / s.v)), int(round((y1 - y0) / s.v))
        s.nz = int(round((zhi - zlo) / s.v))
        s.zoff = int(round(-zlo / s.v))
        s.occ = np.zeros((s.nx, s.ny, s.nz), bool)
        s.col = np.zeros((s.nx, s.ny, s.nz, 3), np.float32)
        s.emit = np.zeros((s.nx, s.ny, s.nz), np.float32)
        s.flatmask = np.zeros((s.nx, s.ny), bool)

    def ix(s, x):
        return int(round((x - s.x0) / s.v))

    def iy(s, y):
        return int(round((y - s.y0) / s.v))

    def flat(s, x0, x1, y0, y1):
        s.flatmask[max(s.ix(x0), 0):max(s.ix(x1), 0), max(s.iy(y0), 0):max(s.iy(y1), 0)] = True

    def flat_path(s, P, rad):
        r = int(rad / s.v)
        for (px, py) in P[::6]:
            i, j = s.ix(px), s.iy(py)
            s.flatmask[max(i - r, 0):max(i + r, 0), max(j - r, 0):max(j + r, 0)] = True

    def put(s, I, J, Kk, col, emit=0.0):
        I, J, Kk = np.asarray(I), np.asarray(J), np.asarray(Kk)
        ok = (I >= 0) & (I < s.nx) & (J >= 0) & (J < s.ny) & (Kk >= 0) & (Kk < s.nz)
        c = np.asarray(col, np.float32)
        if c.ndim == 1:
            c = np.broadcast_to(c, I.shape + (3,))
        s.occ[I[ok], J[ok], Kk[ok]] = True
        s.col[I[ok], J[ok], Kk[ok]] = c[ok]
        s.emit[I[ok], J[ok], Kk[ok]] = emit

    def box(s, i0, i1, j0, j1, k0, k1, col, emit=0.0):
        I, J, Kk = np.meshgrid(np.arange(i0, i1), np.arange(j0, j1), np.arange(k0, k1), indexing="ij")
        c = col(I, J, Kk) if callable(col) else col
        s.put(I, J, Kk, c, emit)

    def clear(s, i0, i1, j0, j1, k0, k1):
        i0, j0, k0 = max(i0, 0), max(j0, 0), max(k0, 0)
        s.occ[i0:i1, j0:j1, k0:k1] = False
        s.emit[i0:i1, j0:j1, k0:k1] = 0.0


class Mount:
    """Frame on a wall face. orient 'A': wall along x facing +y (s -> x, d -> y); 'B': along y facing +x (s -> y, d -> x).
    i0 = index of s = 0, f = index of d = 0 (first cube in front of the face), k0 = z index of h = 0."""

    def __init__(s, g, orient, i0, f, k0):
        s.g, s.o, s.i0, s.f, s.k0 = g, orient, i0, f, k0

    def abs(s, S, H, D):
        if s.o == "A":
            return s.i0 + S, s.f + D, s.k0 + H
        return s.f + D, s.i0 + S, s.k0 + H

    def box(s, s0, s1, h0, h1, d0, d1, col, emit=0.0):
        S, H, D = np.meshgrid(np.arange(s0, s1), np.arange(h0, h1), np.arange(d0, d1), indexing="ij")
        c = col(S, H, D) if callable(col) else col
        I, J, Kk = s.abs(S, H, D)
        s.g.put(I, J, Kk, c, emit)

    def clear(s, s0, s1, h0, h1, d0, d1):
        S, H, D = np.meshgrid(np.arange(s0, s1), np.arange(h0, h1), np.arange(d0, d1), indexing="ij")
        I, J, Kk = s.abs(S, H, D)
        ok = (I >= 0) & (I < s.g.nx) & (J >= 0) & (J < s.g.ny) & (Kk >= 0) & (Kk < s.g.nz)
        s.g.occ[I[ok], J[ok], Kk[ok]] = False
        s.g.emit[I[ok], J[ok], Kk[ok]] = 0.0

    def world(s, S, H, D):
        I, J, Kk = s.abs(np.array(S), np.array(H), np.array(D))
        gv = s.g.v
        return s.g.x0 + (float(I) + 0.5) * gv, s.g.y0 + (float(J) + 0.5) * gv, s.g.zlo + (float(Kk) + 0.5) * gv


# --- floor and rock walls (the approved wall_b2 face, one tint per cube) -------------------------------------------------------

def floor_layer(g):
    nx, ny = g.nx, g.ny
    xs = g.x0 + (np.arange(nx) + 0.5) * v
    ys = g.y0 + (np.arange(ny) + 0.5) * v
    X, Y = (xs[:, None] * np.ones((1, ny))).astype(np.float32), (ys[None, :] * np.ones((nx, 1))).astype(np.float32)
    f1 = n01(X, Y, 0.35, 3, 61)
    base_h = 1 + (f1 > 0.62).astype(int) + (f1 > 0.8).astype(int)
    hsh = V.hash01((np.arange(nx)[:, None] * 73856 + np.arange(ny)[None, :] * 19349).astype(np.int64))
    dw = np.minimum(np.maximum(Y, 0), np.maximum(X, 0))
    p = 0.004 + 0.035 * np.exp(-dw / 0.4)
    peb = hsh > (1 - p)
    peb = peb | (np.roll(peb, 1, 0) & (V.hash01(np.arange(nx * ny).reshape(nx, ny) * 7 + 3) > 0.5))
    h = base_h + peb.astype(int) + (peb & (V.hash01(np.arange(nx * ny).reshape(nx, ny) * 13 + 5) > 0.7)).astype(int)
    base_h = np.where(g.flatmask, 1, base_h)
    h = np.where(g.flatmask, 1, h)
    peb = peb & ~g.flatmask
    for lvl in range(5):
        m = h > lvl
        i, j = np.nonzero(m)
        if not len(i):
            continue
        rgb = W.dirt_rgb(X[i, j], Y[i, j])
        rgb = rgb * (1 + (V.hash01(i * 31337 + j * 7727 + lvl * 911) - 0.5) * 0.35)[:, None]
        pb = peb[i, j] & (lvl >= base_h[i, j])
        if pb.any():
            rgb[pb] = R.palette(X[i, j][pb], Y[i, j][pb], np.full(pb.sum(), (lvl + 0.5) * v, np.float32), np.zeros(pb.sum(), np.float32)) * 0.9
        g.put(i, j, np.full(len(i), g.zoff - 1 + lvl), rgb)


ORE = {
    "copper": ["#b86d3d", "#7a4528", "#b86d3d", "#4fa88e", "#d58a52"],
    "iron": ["#7e4b3e", "#4b3a38", "#2f2b2d", "#9ba0a8", "#6b4638"],
}


def rock_wall(g, orient, seed_off, flats=(), tunnels=(), veins=()):
    A = orient == "A"
    n_al = g.nx if A else g.ny
    al0 = g.x0 if A else g.y0
    dep0 = g.y0 if A else g.x0
    fb = int(round(-dep0 / v))
    nzw = 60
    S = (al0 + (np.arange(n_al) + 0.5) * v).astype(np.float32)
    Z = ((np.arange(nzw) + 0.5) * v).astype(np.float32)
    Xg = (S[:, None] * np.ones((1, nzw))).astype(np.float32)
    Zg = (np.ones((n_al, 1)) * Z[None, :]).astype(np.float32)
    Xs = Xg + seed_off
    wx = Xs + 0.28 * K.fbm(Xs, Zg, 0.7, 3, 31)
    wz = Zg + 0.22 * K.fbm(Xs, Zg, 0.9, 3, 32)
    col_ = np.abs(K.fbm(wx * 3.2, wz * 0.55, 1.0, 3, 43))
    base = 1.0 - np.clip(col_ * 1.6, 0, 1)
    d = 0.26 * base + 0.10 * n01(wx * 2.0, wz * 0.7, 0.5, 2, 44)
    cr = RK.voronoi_edge(wx, wz, 0.55, 1.1, 80.0, 2.4, 9)
    d -= 0.20 * np.clip(1 - cr / 0.06, 0, 1)
    cr2 = RK.voronoi_edge(wx, wz, 0.8, 0.9, 35.0, 2.2, 10)
    d -= 0.10 * np.clip(1 - cr2 / 0.045, 0, 1)
    d = np.clip(d + 0.022 * np.sin(Zg * 11.0 + 3.0 * n01(Xs, Zg, 0.8, 2, 45)) + 0.03 * Zg, 0.0, 0.38)
    wander = 0.15 * K.fbm(Xs, Xs * 0 + 11.0, 1.4, 3, 71)
    n = np.round(d / v).astype(int) - np.round(wander / v).astype(int)
    xs1 = S + seed_off
    ht = R.HW * (0.92 + 0.25 * (n01(xs1, xs1 * 0 + 5.0, 0.6, 3, 46) - 0.5) * 2) + 0.22 * (np.sin(xs1 * 37.0 + 1.7) * 0.5 + 0.5) * (n01(xs1, xs1 * 0 + 8.0, 0.25, 2, 47) > 0.5)
    ntop = np.clip(np.round(ht / v).astype(int), 4, nzw)
    tint = 0.16 * (n01(Xs, Zg, 0.5, 3, 48) - 0.5) * 2 + 0.07 * np.sin(Zg * 9.0)
    for (s0, s1, nc) in flats:                                   # flat face behind a prop
        w = K.smoothstep(s0 - 0.12, s0, S) * (1 - K.smoothstep(s1, s1 + 0.12, S))
        n = np.round(n * (1 - w[:, None]) + nc * w[:, None]).astype(int)
    for tn in tunnels:                                           # the wall rises round a tunnel mouth
        w = K.smoothstep(tn["s"] - tn["hw"] - 0.45, tn["s"] - tn["hw"], S) * (1 - K.smoothstep(tn["s"] + tn["hw"], tn["s"] + tn["hw"] + 0.45, S))
        ntop = np.maximum(ntop, np.round(56 * w).astype(int))
    ii = np.arange(n_al)[:, None] * np.ones((1, nzw), int)
    kk = np.ones((n_al, 1), int) * np.arange(nzw)[None, :]
    ore = np.zeros((n_al, nzw), bool)
    orecol = np.zeros((n_al, nzw, 3), np.float32)
    for vn in veins:
        sd = vn["seed"]
        q = ((Xg - vn["s"]) / vn["rs"]) ** 2 + ((Zg - vn["z"]) / vn["rz"]) ** 2 + 0.5 * K.fbm(Xs * 3.0, Zg * 3.0, 1.0, 2, sd)
        m = (q < 1.0) & (h01(ii // 3, kk // 3, sd) < 0.72)
        pr = 1 + (h01(ii // 3, kk // 3, sd + 1) > 0.5).astype(int)
        n = np.where(m, n - pr, n)
        pal = [hx(c_) for c_ in ORE[vn["kind"]]]
        pick = (h01(ii // 3, kk // 3, sd + 2) * len(pal)).astype(int)
        for pi_, pc_ in enumerate(pal):
            sel = m & (pick == pi_)
            orecol[sel] = pc_
        ore |= m
    fcol = fb - n
    iz = np.arange(nzw)[None, :]
    ntc = ntop[:, None]
    thick = np.round(16 - 14 * K.smoothstep(0.6, 1.0, (iz + 0.5) / ntc)).astype(int)
    for t in range(16):
        m = (iz < ntc) & (thick > t) & (fcol - 1 - t >= 0)
        ai, kz = np.nonzero(m)
        jd = (fcol - 1 - t)[ai, kz]
        cube_t = (h01(ai, jd, kz) - 0.5) * 0.30
        rgb = R.palette(S[ai], dep0 + (jd + 0.5) * v, Z[kz], tint[ai, kz] + cube_t)
        if t < 3:
            isore = ore[ai, kz]
            if isore.any():
                rgb[isore] = orecol[ai, kz][isore] * (0.85 + 0.35 * h01(ai, jd, kz + 5))[isore, None]
        fr = (kz + 0.5) / ntop[ai]
        f = np.round(K.smoothstep(0.45, 0.95, fr) * 10.0) / 10.0
        f = np.maximum(f, (kz >= ntop[ai] - 2).astype(np.float32))
        rgb = rgb * (1 - f)[:, None]
        if A:
            g.put(ai, jd, kz + g.zoff, rgb)
        else:
            g.put(jd, ai, kz + g.zoff, rgb)
    return fb


# --- props on the wall ----------------------------------------------------------------------------------------------------------

def mount(g, orient, fb, s_u, z_u=0.0, s_off=0):
    i0 = (g.ix(s_u) if orient == "A" else g.iy(s_u)) + s_off
    return Mount(g, orient, i0, fb - NC, g.zoff + int(round(z_u / g.v)))


def torch(g, orient, fb, s_u, z_u=0.28):
    """After the reference: a dark iron back strap clamped to the rock, a stave leaning out to a cage of iron bars round an orange flame."""
    m = mount(g, orient, fb, s_u, z_u)
    fe = iron("#403e44", 0.0)
    fb_ = iron("#57545b", 0.0)
    stave = wood("#5c3d24", axis=1, var=0.18)
    dc = 10
    m.box(-2, 2, 0, 34, 0, 2, fe)                                             # slim iron back strap
    m.box(-3, 3, 2, 5, 0, 4, fb_)                                             # lower foot ring
    m.box(-4, 4, 15, 19, 0, 4, fb_)                                           # mid clamp plate
    m.box(-2, 2, 16, 18, 4, 7, fb_)                                           # tie arm to stave
    for hh in range(3, 28):
        d = 2 + ((hh - 3) * 7) // 24
        m.box(-1, 2, hh, hh + 1, d, d + 3, stave)                             # wooden/iron stave leaning out from foot
    m.box(-5, 5, 27, 29, dc - 5, dc + 5, fe)                                  # cage base
    for a_ in range(-5, 5):
        for b_ in range(dc - 5, dc + 5):
            edge = a_ in (-5, 4) or b_ in (dc - 5, dc + 4)
            ia, ib = a_ + 5, b_ - dc + 5
            if edge and ia in (0, 4, 5, 9) and ib in (0, 4, 5, 9):
                m.box(a_, a_ + 1, 29, 43, b_, b_ + 1, fb_)                    # bars with 3-cube gaps between
            if edge:
                m.box(a_, a_ + 1, 43, 45, b_, b_ + 1, fe)                     # top ring
    for (a_, b_, da, db) in ((-5, dc - 5, -1, -1), (4, dc - 5, 1, -1), (-5, dc + 4, -1, 1), (4, dc + 4, 1, 1)):
        m.box(a_ + da, a_ + da + 1, 45, 48, b_ + db, b_ + db + 1, fe)         # crown prongs
    m.box(-4, 4, 29, 38, dc - 4, dc + 4, (1.0, 0.42, 0.08), 0.40)             # flame inside the cage
    m.box(-2, 2, 30, 36, dc - 2, dc + 2, (1.0, 0.70, 0.20), 0.55)
    m.box(-3, 3, 38, 44, dc - 3, dc + 3, (1.0, 0.45, 0.10), 0.40)
    m.box(-2, 2, 44, 49, dc - 2, dc + 2, (1.0, 0.38, 0.08), 0.38)
    m.box(-1, 1, 49, 54, dc - 1, dc + 1, (0.95, 0.30, 0.06), 0.35)
    return m.world(0, 36, dc)


def timber_set(g, orient, fb, s_u, width=46):
    """Pit prop: two posts and a cap beam, about 2.3 u tall (the hero is 1.8 u)."""
    m = mount(g, orient, fb, s_u, 0.0)
    ph = 70
    m.box(0, 6, 0, ph, 0, 6, wood(axis=1))
    m.box(width - 6, width, 0, ph, 0, 6, wood(axis=1))
    m.box(-4, width + 4, ph, ph + 7, 0, 7, wood("#5f4128", axis=0))
    for r in range(9):
        m.box(6 + r, 7 + r, ph - 2 - r, ph - r, 0, 4, wood("#5a3e26", axis=0))
        m.box(width - 7 - r, width - 6 - r, ph - 2 - r, ph - r, 0, 4, wood("#5a3e26", axis=0))
    m.box(-3, 9, 0, 3, 0, 8, wood("#4a3520", axis=0))                         # foot planks
    m.box(width - 9, width + 3, 0, 3, 0, 8, wood("#4a3520", axis=0))
    return m


def carve_mouth(g, fb, sc_u, hk=HK, ow=OW):
    """Mouth carved into a +y wall (orient A). Returns the mount (s = 0 at the left edge of the opening)."""
    m = Mount(g, "A", g.ix(sc_u) - ow // 2, fb - NC, g.zoff)
    m.clear(0, ow, 0, hk, -20, 0)
    m.box(0, ow, 0, hk, -20, -17, (0.0, 0.0, 0.0))                            # black plug
    m.box(-PW, 0, 0, hk, 0, PW, wood(axis=1))                                 # frame
    m.box(ow, ow + PW, 0, hk, 0, PW, wood(axis=1))
    m.box(-PW - 1, ow + PW + 1, hk, hk + 8, 0, 8, wood("#5f4128", axis=0))    # lintel
    m.box(-PW + 1, ow + PW - 1, hk + 8, hk + 11, 0, 5, wood("#4f3822", axis=0))  # head board
    for r in range(8):
        m.box(r, r + 1, hk - 8 + r, hk - 5 + r, 0, 5, wood("#5a3e26", axis=0))             # knee braces
        m.box(ow - 1 - r, ow - r, hk - 8 + r, hk - 5 + r, 0, 5, wood("#5a3e26", axis=0))
    m.box(-PW - 1, 0, 0, 3, 0, PW + 2, wood("#4a3520", axis=0))               # sills
    m.box(ow, ow + PW + 1, 0, 3, 0, PW + 2, wood("#4a3520", axis=0))
    for dd in (-8, -16):                                                      # inner ribs, going dark
        m.box(0, 4, 0, hk - 4, dd, dd + 3, wood(axis=1))
        m.box(ow - 4, ow, 0, hk - 4, dd, dd + 3, wood(axis=1))
        m.box(0, ow, hk - 4, hk, dd, dd + 3, wood("#5f4128", axis=0))
    return m


def darken_mouth(g, m, ow=OW, hk=HK):
    I0, I1 = m.i0 - 6, m.i0 + ow + 6
    J0, J1 = m.f - 20, m.f
    K0, K1 = g.zoff - 1, g.zoff + hk
    sub = g.occ[I0:I1, J0:J1, K0:K1]
    jj = np.arange(J0, J1)[None, :, None] * np.ones(sub.shape, int)
    fac = 0.05 + 0.95 * np.clip(1 - (m.f - jj) * v / 0.26, 0, 1) ** 1.4
    g.col[I0:I1, J0:J1, K0:K1] *= np.where(sub, fac, 1.0)[..., None]


def decline(g, fb, yc, hk=HK, ow=OW):
    """Tunnel going DOWN into a +x wall (orient B): a tall timber frame like the mouth cut into the wall, and a long steep stepped ramp
    (a trench lined with planks) falling to a black hole. Nothing roofs the floor in front; a stop beam crosses the top of the slope
    (the track ends there)."""
    m = Mount(g, "B", g.iy(yc) - ow // 2, fb - NC, g.zoff)
    DEEP, LEN, RATE = 36, 60, 1.7

    def drop(D):
        return min(DEEP, max(0, int((LEN - D) / RATE)))
    dd0 = -drop(0)
    for D in range(-20, LEN + 1):
        kt = -1 - drop(D)
        m.clear(-2, ow + 2, kt + 1, hk, D, D + 1)
        m.box(-2, ow + 2, kt, kt + 1, D, D + 1, lambda S, H, Dd: dirt(S, H, Dd) * 0.8)
        m.box(-5, -2, kt, 0, D, D + 1, dirt)
        m.box(ow + 2, ow + 5, kt, 0, D, D + 1, dirt)
        if D >= PW:
            m.box(-2, 0, kt + 1, 3, D, D + 1, wood("#5a3e26", axis=2))         # lining boards
            m.box(ow, ow + 2, kt + 1, 3, D, D + 1, wood("#5a3e26", axis=2))
    m.box(-2, ow + 2, -g.zoff + 1, hk, -20, -17, (0.0, 0.0, 0.0))             # black plug
    lo = dd0 - 2
    m.box(-PW, 0, lo, hk, 0, PW, wood(axis=1))                                 # frame, as the mouth
    m.box(ow, ow + PW, lo, hk, 0, PW, wood(axis=1))
    m.box(-PW - 1, ow + PW + 1, hk, hk + 8, 0, 8, wood("#5f4128", axis=0))
    m.box(-PW + 1, ow + PW - 1, hk + 8, hk + 11, 0, 5, wood("#4f3822", axis=0))
    for r in range(8):
        m.box(r, r + 1, hk - 8 + r, hk - 5 + r, 0, 5, wood("#5a3e26", axis=0))
        m.box(ow - 1 - r, ow - r, hk - 8 + r, hk - 5 + r, 0, 5, wood("#5a3e26", axis=0))
    for dd in (-8, -16):
        b0 = -1 - drop(dd) + 1
        m.box(0, 4, b0, hk - 4, dd, dd + 3, wood(axis=1))
        m.box(ow - 4, ow, b0, hk - 4, dd, dd + 3, wood(axis=1))
        m.box(0, ow, hk - 4, hk, dd, dd + 3, wood("#5f4128", axis=0))
    m.box(-5, ow + 5, 0, 5, LEN + 1, LEN + 6, wood("#4a3520", axis=0))        # stop beam across the top of the slope
    m.box(-5, -2, 0, 9, LEN + 1, LEN + 6, wood("#4a3520", axis=1))            # with a post at each end
    m.box(ow + 2, ow + 5, 0, 9, LEN + 1, LEN + 6, wood("#4a3520", axis=1))
    return m


def darken_decline(g, m, ow=OW, hk=HK):
    I0, I1 = 0, g.ix(2.0)
    J0, J1 = m.i0 - 7, m.i0 + ow + 7
    K0, K1 = 0, g.zoff + hk
    sub = g.occ[I0:I1, J0:J1, K0:K1]
    xx = (g.x0 + (np.arange(I0, I1) + 0.5) * v)[:, None, None] * np.ones(sub.shape)
    kk = np.arange(K0, K1)[None, None, :] * np.ones(sub.shape)
    dz = np.maximum(0, g.zoff - 1 - kk)
    f1 = 0.04 + 0.96 * np.clip(1 - dz / 24.0, 0, 1) ** 1.3
    f2 = 0.04 + 0.96 * np.clip(1 - (0.2 - xx) / 0.7, 0, 1) ** 1.5
    fac = np.minimum(f1, np.where(xx < 0.2, f2, 1.0))
    g.col[I0:I1, J0:J1, K0:K1] *= np.where(sub, fac, 1.0)[..., None]


# --- rails and cart ---------------------------------------------------------------------------------------------------------------

def sample_path(segs, step=0.3):
    Ps, Ts = [], []
    for sg in segs:
        if sg[0] == "line":
            (x0, y0), (x1, y1) = sg[1], sg[2]
            L = math.hypot(x1 - x0, y1 - y0)
            n = int(L / (step * v)) + 1
            t = np.linspace(0, 1, n)
            Ps.append(np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t], -1))
            Ts.append(np.tile([(x1 - x0) / L, (y1 - y0) / L], (n, 1)))
        else:
            (cx, cy), r, a0, a1 = sg[1], sg[2], math.radians(sg[3]), math.radians(sg[4])
            n = int(r * abs(a1 - a0) / (step * v)) + 1
            a = np.linspace(a0, a1, n)
            sgn = 1.0 if a1 > a0 else -1.0
            Ps.append(np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], -1))
            Ts.append(np.stack([-sgn * np.sin(a), sgn * np.cos(a)], -1))
    P, T = np.concatenate(Ps), np.concatenate(Ts)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    return P, T, s


def lay_track(g, P, T, s, gauge=12.0):
    """Sleepers every 6.5 cubes, two rails as dense discs along offset curves (no gaps), on a continuous path."""
    z0 = g.zoff
    sid = -np.ones((g.nx, g.ny), int)
    k = 0
    pos = 0.0
    while pos < s[-1]:
        idx = int(np.searchsorted(s, pos))
        idx = min(idx, len(P) - 1)
        c, t = P[idx], T[idx]
        nrm = np.array([-t[1], t[0]])
        ci, cj = g.ix(c[0]), g.iy(c[1])
        Ig, Jg = np.meshgrid(np.arange(ci - 14, ci + 15), np.arange(cj - 14, cj + 15), indexing="ij")
        dx = (g.x0 + (Ig + 0.5) * v - c[0]) / v
        dy = (g.y0 + (Jg + 0.5) * v - c[1]) / v
        dt, dn = dx * t[0] + dy * t[1], dx * nrm[0] + dy * nrm[1]
        m = (np.abs(dt) <= 1.5) & (np.abs(dn) <= gauge / 2 + 3.5)
        ok = m & (Ig >= 0) & (Ig < g.nx) & (Jg >= 0) & (Jg < g.ny)
        sid[Ig[ok], Jg[ok]] = k
        k += 1
        pos += 6.5 * v
    i, j = np.nonzero(sid >= 0)
    for dz in (0, 1):
        kk = np.full(len(i), z0 + dz)
        tone = (0.70 + 0.5 * h01(sid[i, j], 3, 5))[:, None] * (1 + (h01(i, j, dz + 9) - 0.5) * 0.3)[:, None]
        g.put(i, j, kk, hx("#523a24")[None, :] * tone)
    rail = np.zeros((g.nx, g.ny), bool)
    for off in (-gauge / 2, gauge / 2):
        Q = P + np.stack([-T[:, 1], T[:, 0]], -1) * off * v
        qi, qj = (Q[:, 0] - g.x0) / v, (Q[:, 1] - g.y0) / v
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                ci_, cj_ = np.floor(qi).astype(int) + di, np.floor(qj).astype(int) + dj
                d2 = np.hypot(ci_ + 0.5 - qi, cj_ + 0.5 - qj)
                ok = (d2 <= 1.0) & (ci_ >= 0) & (ci_ < g.nx) & (cj_ >= 0) & (cj_ < g.ny)
                rail[ci_[ok], cj_[ok]] = True
    i, j = np.nonzero(rail)
    pc = h01(i, j, 1)
    g.put(i, j, np.full(len(i), z0 + 2), iron("#3e3d44", 0.1)(i, j, np.full(len(i), 2)))
    top = hx("#8e8f98")[None, :] * (0.8 + 0.4 * pc)[:, None]
    rust = (h01(i, j, 4) > 0.9)[:, None]
    top = np.where(rust, hx("#8a5a3c")[None, :], top)
    g.put(i, j, np.full(len(i), z0 + 3), top)


def minecart(g, x, y, along="y"):
    """Wooden cart with iron bands and rim, four wheels on the rails, heaped with ore. Rails at x +- 6 cubes."""
    z0 = g.zoff
    ci, cj = g.ix(x), g.iy(y)
    Wd, Ln, Hh = 18, 26, 12
    kb = z0 + 9
    wy = wood("#6a4a2b", axis=1)
    wx_ = wood("#5f4128", axis=0)
    # wheels and axles
    for sx in (-6, 6):
        for sy in (-8, 8):
            for dj in range(-2, 3):
                for dk in range(-2, 3):
                    if dj * dj + dk * dk <= 5:
                        g.put(np.array([ci + sx, ci + sx + 1]), np.array([cj + sy + dj] * 2), np.array([z0 + 6 + dk] * 2), iron("#2d2c30", 0.05)(np.array([1, 2]), np.array([dj] * 2), np.array([dk] * 2)))
    for sy in (-8, 8):
        g.box(ci - 6, ci + 8, cj + sy, cj + sy + 1, z0 + 6, z0 + 7, iron())
    # body: floor, side planks (long along y), end planks, flare at the top
    g.box(ci - Wd // 2, ci + Wd // 2, cj - Ln // 2, cj + Ln // 2, kb, kb + 1, wy)
    for k_ in range(Hh):
        fl = 1 if k_ >= Hh - 4 else 0
        x0_, x1_ = ci - Wd // 2 - fl, ci + Wd // 2 + fl
        y0_, y1_ = cj - Ln // 2 - fl, cj + Ln // 2 + fl
        g.box(x0_, x0_ + 1, y0_, y1_, kb + 1 + k_, kb + 2 + k_, wy)
        g.box(x1_ - 1, x1_, y0_, y1_, kb + 1 + k_, kb + 2 + k_, wy)
        g.box(x0_ + 1, x1_ - 1, y0_, y0_ + 1, kb + 1 + k_, kb + 2 + k_, wx_)
        g.box(x0_ + 1, x1_ - 1, y1_ - 1, y1_, kb + 1 + k_, kb + 2 + k_, wx_)
    ftop = kb + Hh + 1
    ir = iron("#35343a", 0.12)
    for dy_ in (-9, 0, 9):                                                  # vertical iron bands
        g.box(ci - Wd // 2 - 1, ci - Wd // 2, cj + dy_, cj + dy_ + 1, kb + 1, ftop, ir)
        g.box(ci + Wd // 2, ci + Wd // 2 + 1, cj + dy_, cj + dy_ + 1, kb + 1, ftop, ir)
    g.box(ci - Wd // 2 - 1, ci + Wd // 2 + 1, cj - Ln // 2 - 1, cj + Ln // 2 + 1, ftop - 1, ftop, lambda a, b, c: ir(a, b, c))
    g.clear(ci - Wd // 2 + 1, ci + Wd // 2 - 1, cj - Ln // 2 + 1, cj + Ln // 2 - 1, ftop - 1, ftop)
    # ore heap
    ii, jj = np.meshgrid(np.arange(ci - Wd // 2 + 1, ci + Wd // 2 - 1), np.arange(cj - Ln // 2 + 1, cj + Ln // 2 - 1), indexing="ij")
    ax, ay = (Wd - 2) / 2.0, (Ln - 2) / 2.0
    q = 1 - ((ii - ci + 0.5) / ax) ** 2 - ((jj - cj + 0.5) / ay) ** 2
    hh = np.round(np.clip(q, 0, 1) ** 0.7 * 9 + 2 + (h01(ii, jj, 3) - 0.5) * 3).astype(int)
    pal = [hx(c_) for c_ in ("#7a7068", "#b86d3d", "#4b3a38", "#8a6a50", "#7e4b3e", "#9ba0a8")]
    for lvl in range(13):
        m = (hh > lvl) & (q > 0)
        a, b = np.nonzero(m)
        if not len(a):
            continue
        pick = (h01(ii[a, b] // 2, jj[a, b] // 2, lvl // 2 + 40) * len(pal)).astype(int)
        col = np.stack([pal[p_] for p_ in pick]) * (0.75 + 0.5 * h01(ii[a, b], jj[a, b], lvl))[:, None]
        g.put(ii[a, b], jj[a, b], np.full(len(a), kb + 1 + lvl), col)


# --- stalagmites, crystals ---------------------------------------------------------------------------------------------------

def stalagmite(g, x, y, H, r0, lean=(0.0, 0.0), seed=1, dark=0.0):
    ci, cj = g.ix(x), g.iy(y)
    for k in range(H):
        fr = (k // 2 * 2) / H                                               # steps every 2 cubes
        r = max(0.6, math.floor((r0 * (1 - fr) ** 0.85 + 0.2) * 2 + 0.5) / 2.0)
        cx, cy = ci + lean[0] * k, cj + lean[1] * k
        I, J = np.meshgrid(np.arange(int(cx - r - 1), int(cx + r + 2)), np.arange(int(cy - r - 1), int(cy + r + 2)), indexing="ij")
        m = ((I - cx) ** 2 + (J - cy) ** 2 <= r * r + 0.3) | ((I == int(round(cx))) & (J == int(round(cy))))
        a, b = I[m], J[m]
        xc, yc = g.x0 + (a + 0.5) * v, g.y0 + (b + 0.5) * v
        zc = (k + 0.5) * v
        tn = 0.13 + 0.12 * fr - dark + (h01(a, b, k + seed) - 0.5) * 0.3
        rgb = R.palette(xc, yc, np.full(len(a), zc, np.float32), tn.astype(np.float32))
        g.put(a, b, np.full(len(a), g.zoff - 1 + k), rgb)


def crystals(g, orient, fb, s_u, z_u):
    """One small cluster in the wall face: 2-cube prisms tapering to 1, leaning out and up, a faint glow."""
    m = mount(g, orient, fb, s_u, z_u)
    specs = [(0, 0, 1, 3, 16, "#8fd8ee"), (-4, 1, 1, 2, 12, "#a995f2"), (4, -1, 2, 2, 11, "#7fc4ea"), (2, 5, 0, 3, 10, "#b8a6f5"), (-2, -3, 2, 1, 9, "#8fd8ee")]
    for (s_, h_, o_, u_, L, c_) in specs:
        base = hx(c_)
        for i in range(L):
            w = 3 if i < L * 0.35 else 2 if i < L * 0.75 else 1
            pos_d = -2 + int(o_ * i * 0.3)
            pos_h = h_ + int(u_ * i * 0.8)
            tip = i >= L - 3
            fac = 0.8 + 0.4 * h01(s_ + i, pos_h, 7)
            col = np.clip(base * fac + (0.18 if tip else 0.0), 0, 1)
            m.box(s_, s_ + w, pos_h, pos_h + w, pos_d, pos_d + w, col, 0.45 if tip else 0.22)


# --- mesh ------------------------------------------------------------------------------------------------------------------------

def props_material():
    mat, nt, bsdf = C._nodes("props_m")
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for ch, an in zip(("Red", "Green", "Blue"), ("colr", "colg", "colb")):
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = an
        nt.links.new(at.outputs["Fac"], comb.inputs[ch])
    nt.links.new(comb.outputs["Color"], bsdf.inputs["Base Color"])
    ae = nt.nodes.new("ShaderNodeAttribute")
    ae.attribute_name = "cole"
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 6.0
    nt.links.new(ae.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(comb.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.02
    return mat


def emit_grid(g):
    gv = g.v
    occ = g.occ
    ix, jj, iz = np.nonzero(occ)
    colr, em = g.col[ix, jj, iz], g.emit[ix, jj, iz]
    pad = np.pad(occ, 1)
    nb = {"+x": ~pad[ix + 2, jj + 1, iz + 1], "-x": ~pad[ix, jj + 1, iz + 1], "+y": ~pad[ix + 1, jj + 2, iz + 1],
          "-y": ~pad[ix + 1, jj, iz + 1], "+z": ~pad[ix + 1, jj + 1, iz + 2]}
    xl, yl, zl = g.x0 + ix * gv, g.y0 + jj * gv, g.zlo + iz * gv
    x1, y1, z1 = xl + gv, yl + gv, zl + gv
    verts, cols, ems = [], [], []

    def quad(mask, corners):
        if not mask.any():
            return
        verts.append(np.stack([np.stack([cx[mask], cy[mask], cz[mask]], -1) for (cx, cy, cz) in corners], 1))
        cols.append(np.repeat(colr[mask][:, None, :], 4, 1))
        ems.append(np.repeat(em[mask][:, None], 4, 1))
    quad(nb["+x"], [(x1, yl, zl), (x1, y1, zl), (x1, y1, z1), (x1, yl, z1)])
    quad(nb["-x"], [(xl, yl, zl), (xl, yl, z1), (xl, y1, z1), (xl, y1, zl)])
    quad(nb["+y"], [(xl, y1, zl), (xl, y1, z1), (x1, y1, z1), (x1, y1, zl)])
    quad(nb["-y"], [(xl, yl, zl), (x1, yl, zl), (x1, yl, z1), (xl, yl, z1)])
    quad(nb["+z"], [(xl, yl, z1), (x1, yl, z1), (x1, y1, z1), (xl, y1, z1)])
    Vt = np.concatenate(verts).reshape(-1, 3).astype(np.float32)
    Cc = np.concatenate(cols).reshape(-1, 3).astype(np.float32)
    Ee = np.concatenate(ems).reshape(-1).astype(np.float32)
    faces = np.arange(len(Vt), dtype=np.int32).reshape(-1, 4)
    attrs = {"colr": Cc[:, 0], "colg": Cc[:, 1], "colb": Cc[:, 2], "cole": Ee}
    ob = K.mesh_from_arrays("props", Vt, faces, False, attrs)
    C.assign(ob, props_material())
    return ob


def render_grid(g, w, h, oy, samples):
    W.setup_scene(samples, w, h, h - oy)
    scene = bpy.context.scene
    emit_grid(g)
    for o in scene.objects:
        if o.type == "MESH":
            o.scale = (1.0, -1.0, 1.0)
    bpy.context.view_layer.update()
    img = W.render_to(os.path.join(os.environ.get("TEMP", "."), "props_raw.png"))
    return img, scene, scene.camera


def proj(scene, cam, w, h, gx, gy, z):
    p = world_to_camera_view(scene, cam, mathutils.Vector((gx, -gy, z)))
    return p.x * w, (1 - p.y) * h


# --- the scene -------------------------------------------------------------------------------------------------------------------

TRACK = [("line", (5.2, -0.45), (5.2, 1.95)), ("arc", (3.6, 1.95), 1.6, 0.0, 90.0), ("line", (3.6, 3.55), (2.0, 3.55))]


def build_scene():
    g = Grid(-1.0, 8.0, -1.0, 6.0, zlo=-1.25)
    P, T, s = sample_path(TRACK)
    g.flat_path(P, 0.4)
    g.flat(-1.0, 2.0, 2.7, 4.5)
    g.flat(2.1, 3.8, -1.0, 0.6)
    g.flat(3.6, 4.4, -1.0, 0.5)
    g.flat(0.0, 0.9, 0.7, 1.6)
    flatsA = [(2.25, 3.55, NC), (3.9, 4.2, NC), (4.4, 6.0, NC), (6.4, 7.1, NC)]
    flatsB = [(2.9, 4.3, NC), (0.9, 1.3, NC)]
    floor_layer(g)
    fb = rock_wall(g, "A", 0.0, flatsA, [dict(s=5.2, hw=0.5)], [dict(s=0.9, z=0.55, rs=0.45, rz=0.3, kind="copper", seed=5)])
    rock_wall(g, "B", 40.0, flatsB, [dict(s=3.6, hw=0.5)], [dict(s=5.2, z=0.5, rs=0.5, rz=0.28, kind="iron", seed=8)])
    lights = []
    lights.append(torch(g, "A", fb, 4.05))
    lights.append(torch(g, "B", fb, 1.1))
    timber_set(g, "A", fb, 2.35)
    mm = carve_mouth(g, fb, 5.2)
    dm = decline(g, fb, 3.6)
    crystals(g, "A", fb, 6.75, 0.62)
    lay_track(g, P, T, s)
    minecart(g, 5.2, 1.1)
    for (x, y, H, r0, ln) in ((6.7, 4.6, 24, 5, (0.0, 0.05)), (7.1, 5.0, 17, 4, (-0.05, 0.0)), (6.35, 5.1, 12, 3, (0.0, 0.0)), (7.4, 0.28, 20, 4, (0.0, 0.05)), (0.3, 2.3, 18, 4, (0.04, 0.0))):
        stalagmite(g, x, y, H, r0, ln)
    darken_mouth(g, mm)
    darken_decline(g, dm)
    return g, lights


def compose_scene(img, scene, cam, w, h, g, lights, hero_xy):
    hx_, hy_ = proj(scene, cam, w, h, hero_xy[0], hero_xy[1], 0.0)
    hero, off = M.hero_frame()
    n = int(round(200 * M.HERO_SCALE))
    pm = hero.copy()
    pm[..., :3] *= pm[..., 3:4]
    im = bpy.data.images.new("hs", 200, 200, alpha=True)
    im.pixels = np.ascontiguousarray(pm[::-1]).ravel()
    im.scale(n, n)
    pm = np.array(im.pixels[:], np.float32).reshape(n, n, 4)[::-1]
    bpy.data.images.remove(im)
    hero = np.concatenate([pm[..., :3] / np.maximum(pm[..., 3:4], 1e-4), pm[..., 3:4]], -1).astype(np.float32)
    hh, ww = hero.shape[:2]
    y0, x0 = int(hy_) - int(round(170 * M.HERO_SCALE)), int(hx_) - int(round(100 * M.HERO_SCALE))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    al = img[..., 3:4]
    base = img[..., :3] * al + np.array([0.02, 0.03, 0.025], np.float32) * (1 - al)
    sh = np.clip(1 - np.hypot((xx - hx_) / 19.0, (yy - hy_) / 8.0), 0, 1)[..., None]
    base = base * (1 - 0.5 * sh * (al > 0.5))
    a = hero[..., 3:4]
    base[y0:y0 + hh, x0:x0 + ww] = hero[..., :3] * a + base[y0:y0 + hh, x0:x0 + ww] * (1 - a)
    pools = [(hx_, hy_ - 40, 300, (0.70, 0.46, 0.27))]
    for (lx, ly, lz) in lights:
        tx, ty = proj(scene, cam, w, h, lx, ly, lz)
        pools.append((tx, ty, 200, (0.80, 0.49, 0.23)))
    L = K.pools_lightmap(w, h, (0.36, 0.33, 0.45), pools)
    lit = np.clip(base * L, 0, 1)
    for (lx, ly, lz) in lights:                                              # the flames stay bright
        tx, ty = proj(scene, cam, w, h, lx, ly, lz)
        fm = np.clip(1 - np.hypot((xx - tx) / 9.0, (yy - ty) / 12.0), 0, 1)[..., None]
        lit = np.clip(lit + fm * np.array([0.9, 0.6, 0.25], np.float32) * 0.6, 0, 1)
    out = np.ones((h, w, 4), np.float32)
    out[..., :3] = lit
    return out


def scene_cmd(outdir, samples):
    w, h, oy = 860, 560, 170
    g, lights = build_scene()
    img, scene, cam = render_grid(g, w, h, oy, samples)
    out = compose_scene(img, scene, cam, w, h, g, lights, (6.3, 2.6))
    a = img[..., 3] > 0.05
    ys, xs = np.where(a)
    out = out[max(ys.min() - 8, 0):ys.max() + 9, max(xs.min() - 8, 0):xs.max() + 9]
    C.save_rgba(out, os.path.join(outdir, "props_scene.png"))
    C.save_rgba(np.repeat(np.repeat(out, 2, 0), 2, 1), os.path.join(outdir, "props_scene_2x.png"))
    # also an unlit (daylight) version for checking the shapes
    day = np.ones((h, w, 4), np.float32)
    al = img[..., 3:4]
    day[..., :3] = img[..., :3] * al + np.array([0.08, 0.08, 0.09], np.float32) * (1 - al)
    day = day[max(ys.min() - 8, 0):ys.max() + 9, max(xs.min() - 8, 0):xs.max() + 9]
    C.save_rgba(np.repeat(np.repeat(day, 2, 0), 2, 1), os.path.join(outdir, "props_scene_day_2x.png"))
    print("scene saved", out.shape, flush=True)


# --- the sheet: each prop alone, in daylight ---------------------------------------------------------------------------------------

def strip(orient, length=2.8):
    if orient == "A":
        return Grid(-0.4, -0.4 + length, -1.0, 1.6)
    return Grid(-1.0, 1.6, -0.4, -0.4 + length)


def panel(kind):
    if kind in ("torchA", "torchB", "timberA", "timberB", "ore", "stalag"):
        o = "B" if kind.endswith("B") else "A"
        g = strip(o, 3.4 if kind == 'ore' else 2.8)
        c = 1.0
        flats = [(c - 0.45, c + 0.45, NC)] if kind in ("torchA", "torchB") else [(0.5, 1.8, NC)] if kind.startswith("timber") else [(2.4, 3.1, NC)] if kind == "ore" else []
        for (a0, a1, _) in flats:
            g.flat(a0, a1, -1, 0.5) if o == "A" else g.flat(-1, 0.5, a0, a1)
        floor_layer(g)
        veins = [dict(s=0.7, z=0.55, rs=0.38, rz=0.3, kind="copper", seed=5), dict(s=1.6, z=0.45, rs=0.4, rz=0.25, kind="iron", seed=8)] if kind == "ore" else []
        fb = rock_wall(g, o, 0.0 if o == "A" else 40.0, flats, (), veins)
        if kind.startswith("torch"):
            torch(g, o, fb, c)
        elif kind.startswith("timber"):
            timber_set(g, o, fb, 0.6)
        elif kind == "ore":
            crystals(g, o, fb, 2.75, 0.62)
        else:
            stalagmite(g, 1.4, 0.6, 24, 5, (0.0, 0.05))
            stalagmite(g, 1.85, 0.95, 17, 4, (-0.05, 0.0))
            stalagmite(g, 1.0, 0.85, 12, 3)
            stalagmite(g, 0.2, 0.12, 20, 4, (0.0, 0.05))
        return g
    if kind == "mouth":
        g = Grid(-0.4, 3.2, -1.0, 1.9)
        Pp, Tp, sp = sample_path([("line", (1.4, -0.45), (1.4, 1.7))])
        g.flat_path(Pp, 0.35)
        floor_layer(g)
        fb = rock_wall(g, "A", 0.0, [(0.7, 2.1, NC)], [dict(s=1.4, hw=0.5)])
        mm = carve_mouth(g, fb, 1.4)
        lay_track(g, Pp, Tp, sp)
        darken_mouth(g, mm)
        return g
    if kind == "decline":
        g = Grid(-1.0, 2.6, -0.4, 2.8, zlo=-1.25)
        g.flat(-1, 2.3, 0.2, 2.4)
        floor_layer(g)
        fb = rock_wall(g, "B", 40.0, [(0.3, 1.9, NC)], [dict(s=1.1, hw=0.5)])
        dm = decline(g, fb, 1.1)
        darken_decline(g, dm)
        return g
    if kind == "rails":
        g = Grid(-0.2, 4.4, -0.2, 3.5, zhi=0.8)
        Pp, Tp, sp = sample_path([("line", (0.7, 0.0), (0.7, 1.4)), ("arc", (2.4, 1.4), 1.7, 180.0, 90.0), ("line", (2.4, 3.1), (4.2, 3.1))])
        g.flat_path(Pp, 0.4)
        floor_layer(g)
        lay_track(g, Pp, Tp, sp)
        minecart(g, 0.7, 0.8)
        return g
    raise ValueError(kind)


def sheet_cmd(outdir, samples):
    kinds = [("torchA", "WALL TORCH  +Y WALL"), ("torchB", "WALL TORCH  +X WALL"), ("ore", "ORE VEINS AND ONE CRYSTAL CLUSTER"),
             ("timberA", "TIMBER SHORING  +Y WALL"), ("timberB", "TIMBER SHORING  +X WALL"), ("stalag", "STALAGMITES  GROUP AND WALL FOOT"),
             ("mouth", "TUNNEL MOUTH  LEVEL 1 ENTRY"), ("decline", "DECLINE  SLOPES DOWN"), ("rails", "RAILS  90 DEG CURVE  CART WITH ORE")]
    cw, ch = 340, 300
    sheet = blank(cw * 3, ch * 3, (0.10, 0.10, 0.11))
    for n, (kind, label) in enumerate(kinds):
        g = panel(kind)
        img, scene, cam = render_grid(g, 460, 470, 190, samples)
        a = img[..., 3:4]
        rgb = img[..., :3] * a
        ys, xs = np.where(img[..., 3] > 0.05)
        crop = np.concatenate([rgb, a], -1)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        px_, py_ = (n % 3) * cw + (cw - crop.shape[1]) // 2, (n // 3) * ch + 30 + (ch - 34 - crop.shape[0]) // 2
        paste(sheet, crop, max(px_, (n % 3) * cw), py_)
        print("panel", kind, flush=True)
    big = np.repeat(np.repeat(sheet, 2, 0), 2, 1)
    for n, (kind, label) in enumerate(kinds):
        text(big, label, (n % 3) * cw * 2 + 14, (n // 3) * ch * 2 + 14, 3)
    C.save_rgba(big, os.path.join(outdir, "props_sheet.png"))
    print("sheet saved", big.shape, flush=True)


# --- production sprites (sheet assets/rendered/mine/mine_props.png + .json), art scale 2.0, origin = the point on the floor/face ---------

def sprite_grid(name):
    """(grid, flame_point or None). A-type faces +y (wall at y < 0), B-type +x; the origin is the middle of the wall face on the floor."""
    kind, o = name.rsplit("_", 1) if name.rsplit("_", 1)[-1] in ("a", "b") else (name, "")
    O = o.upper()
    if kind == "decline" and O == "A":                     # the B build, mirrored across the diagonal
        gb, fl = sprite_grid("decline_b")
        ga = Grid(-1.6, 1.6, -0.6, 2.4, zlo=-1.25, zhi=3.2)
        ga.occ, ga.col, ga.emit = gb.occ.transpose(1, 0, 2).copy(), gb.col.transpose(1, 0, 2, 3).copy(), gb.emit.transpose(1, 0, 2).copy()
        return ga, fl
    if kind == "torch":
        tv = v * 0.5                                       # 50% smaller cave/mine wall torch (1/64 u cubes)
        g = Grid(-0.9, 0.9, -0.4, 1.4, zlo=-0.2, zhi=2.6, vox=tv) if O == "A" else Grid(-0.4, 1.4, -0.9, 0.9, zlo=-0.2, zhi=2.6, vox=tv)
        fb = g.iy(0.0) if O == "A" else g.ix(0.0)
        flame = torch(g, O, fb, 0.0, 1.38)
        return g, flame
    if kind in ("timber", "mouth", "decline"):
        g = Grid(-1.6, 1.6, -0.6, 2.4, zlo=-1.25, zhi=3.2) if O == "A" else Grid(-0.6, 2.4, -1.6, 1.6, zlo=-1.25, zhi=3.2)
        fb = g.iy(0.0) if O == "A" else g.ix(0.0)
        flame = None
        if kind == "timber":
            timber_set(g, O, fb, -0.72)
        else:
            m = carve_mouth(g, fb, 0.0) if kind == "mouth" else decline(g, fb, 0.0)
            ow, top = OW, HK
            m.clear(-10, ow + 10, -g.zoff, top + 4, -22, -4)
            m.box(0 if kind == "mouth" else -2, ow if kind == "mouth" else ow + 2, 0 if kind == "mouth" else -37, top, -4, 0, (0.0, 0.0, 0.0))
            if kind == "decline":
                darken_decline(g, m)
        return g, flame
    raise ValueError(name)


def sprite_grid2(name):
    parts = name.split("_")
    if parts[0] == "stal":
        g = Grid(-0.8, 0.8, -0.8, 0.8, zlo=-0.1, zhi=1.4)
        spec = {0: [(0.0, 0.0, 24, 5, (0.0, 0.05)), (0.38, 0.3, 17, 4, (-0.05, 0.0)), (-0.3, 0.25, 12, 3, (0, 0))],
                1: [(-0.15, 0.0, 20, 4, (0.03, 0.0)), (0.2, 0.2, 13, 3, (0, 0))],
                2: [(-0.3, -0.2, 16, 4, (0, 0.04)), (0.1, -0.3, 22, 5, (0, 0)), (0.35, 0.1, 12, 3, (-0.04, 0)), (-0.1, 0.3, 9, 3, (0, 0))],
                3: [(0.0, 0.0, 28, 5, (0.0, 0.0))], 4: [(0.0, 0.0, 15, 4, (0.02, 0.0))],
                5: [(-0.1, 0.0, 22, 4, (0.0, 0.04)), (0.25, -0.15, 10, 3, (0, 0))]}[int(parts[1])]
        for (x, y, H, r0, ln) in spec:
            stalagmite(g, x, y, H, r0, ln, seed=int(parts[1]) * 7, dark=0.14)
        return g, None
    if parts[0] == "cart":
        g = Grid(-0.7, 0.7, -0.7, 0.7, zlo=-0.1, zhi=1.0)
        if parts[1] == "y":
            minecart(g, 0.0, 0.0)
        else:
            t = Grid(-0.7, 0.7, -0.7, 0.7, zlo=-0.1, zhi=1.0)
            minecart(t, 0.0, 0.0)
            g.occ, g.col, g.emit = t.occ.transpose(1, 0, 2).copy(), t.col.transpose(1, 0, 2, 3).copy(), t.emit.transpose(1, 0, 2).copy()
        return g, None
    return sprite_grid(name)


SPRITES = ["torch_a", "torch_b", "timber_a", "timber_b", "mouth_a", "mouth_b", "decline_a", "decline_b", "cart_x", "cart_y"] + ["stal_%d" % i for i in range(6)]


def props_sprites_cmd(outdir, samples, only=None):
    import json
    global NC
    NC = 0
    w, h, oy = 700, 760, 520
    pieces, ims, flames = {}, [], {}
    for name in SPRITES:
        if only and name not in only:
            continue
        g, flame = sprite_grid2(name)
        w_, h_, oy_ = (w, h, oy) if not name.startswith(("stal", "cart")) else (320, 300, 200)
        img, scene, cam = render_grid(g, w_, h_, oy_, samples)
        ys, xs = np.where(img[..., 3] > 0.02)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        ims.append((name, img[y0:y1, x0:x1].copy(), (w_ / 2 - x0, oy_ - y0)))
        if flame is not None:
            fx, fy = proj(scene, cam, w_, h_, *flame)
            flames[name] = [round(float(fx - w_ / 2), 1), round(float(fy - oy_), 1)]
        print("sprite", name, flush=True)
    X = Y = rowh = 0
    sw = 4000
    for name, im, anc in sorted(ims, key=lambda t: -t[1].shape[0]):
        ih, iw = im.shape[:2]
        if X + iw + 2 > sw:
            X, Y, rowh = 0, Y + rowh + 2, 0
        pieces[name] = [int(X), int(Y), int(iw), int(ih), round(float(anc[0]), 1), round(float(anc[1]), 1)]
        X += iw + 2
        rowh = max(rowh, ih)
    sheet = np.zeros((Y + rowh, sw, 4), np.float32)
    for name, im, anc in ims:
        x, y, iw, ih = pieces[name][:4]
        sheet[y:y + ih, x:x + iw] = im
    base = os.path.join(ROOT, "assets", "rendered", "mine")
    if only:
        print("partial run: not writing the sheet")
        return
    C.save_rgba(sheet, os.path.join(base, "mine_props.png"))
    with open(os.path.join(base, "mine_props.json"), "w") as fh:
        json.dump({"scale": 2.0, "pieces": pieces, "flames": flames}, fh)
    print("props sheet", sheet.shape, flush=True)


def main():
    outdir = opt("out", os.path.join(ROOT, "build", "mockups", "mine_v2"))
    os.makedirs(outdir, exist_ok=True)
    samples = opt("samples", 24)
    RK.X0, RK.X1 = -3.0, 9.8
    K.PERIOD = None
    cmd = args[0]
    if cmd == "psprites":
        props_sprites_cmd(outdir, samples, [a for a in args[1:] if not a.startswith("--")] or None)
    if cmd == "pdecline":
        g = panel("decline")
        img, scene, cam = render_grid(g, 460, 470, 190, samples)
        o = np.ones(img.shape, np.float32)
        o[..., :3] = img[..., :3] * img[..., 3:4] + 0.1 * (1 - img[..., 3:4])
        C.save_rgba(np.repeat(np.repeat(o, 2, 0), 2, 1), os.path.join(outdir, "props_decline_test.png"))
    if cmd in ("pall", "pscene"):
        scene_cmd(outdir, samples)
    if cmd in ("pall", "psheet"):
        sheet_cmd(outdir, max(12, samples // 2))


main()
