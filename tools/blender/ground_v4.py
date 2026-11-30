"""Ground v4 (ground redesign, track A): realistic mesh ground tiles, no voxels. Kinds: grass (base), short (carpet),
flower (short + flower heads), long (carpet, with edge-transition masks into short), dirt, sand, field (wheat), lakebed.

Seamless without a visible grid: every kind lives on a P x P *torus* of cells. All blades / stones / twigs / flowers (and
the periodic height field and colours) are generated once for the whole torus from a seed. A tile is cell (i, j) of it:
the sprite keeps what the cell owns (items rooted inside it); the neighbours' items are in the scene as holdouts, so
light, shadow and occlusion are right and nothing is drawn twice. In game the variant is (x mod P, y mod P), which
makes every neighbour pair match exactly; repeats only after P cells and has no landmark blades.
Long grass has 16 edge masks (bit0 -x, bit1 +x, bit2 -y, bit3 +y of the cell: that edge borders short grass): blades
thin out and shorten towards a flagged edge and short-grass blades fill in, so a long patch fades into short grass.

    blender -b --python tools/blender/ground_v4.py -- <out_dir> --kind=grass[,short,...] [--phases=all|i,j;i,j] [--masks=0,1,..]
            [--samples=24] --art-scale=2.0
Writes <out_dir>/v4_<kind>_<i>_<j>[_m<mask>].png (128 px cell, diamond in the bottom 64 px).
"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

SS = 4
TAU = math.tau


def lin(h):
    h = h.lstrip("#")
    return np.array([(int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)])


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def pfbm(tx, ty, P, seed, cycles, amps):
    """Periodic (period P) value noise from cosine waves with integer wave numbers; `cycles` per unit length."""
    rng = np.random.RandomState(seed)
    out = np.zeros_like(tx, dtype=np.float64)
    tot = 0.0
    for f, a in zip(cycles, amps):
        n = max(1, int(round(f * P)))
        for _ in range(4):
            ka = rng.randint(-n, n + 1)
            kb = rng.randint(-n, n + 1)
            if ka == 0 and kb == 0:
                ka = n
            out += a * np.cos(TAU * (ka * tx + kb * ty) / P + rng.uniform(0, TAU))
            tot += a
    return 0.5 + 0.5 * out / (tot * 0.6) if tot else out


# --- items ------------------------------------------------------------------------------------------------------

class Blades:
    """Tapered curved ribbons (grass, stalks, weed)."""

    def __init__(self, rng, P, n, hr, w, tones, k=(0.25, 1.35), th=(0.0, 0.32), z0=None, role=None, xy=None, tall=0.15):
        self.P = P
        self.x = rng.uniform(0, P, n) if xy is None else xy[0]
        self.y = rng.uniform(0, P, n) if xy is None else xy[1]
        n = len(self.x)
        h = rng.uniform(hr[0], hr[1], n)
        self.h = h * np.where(rng.random(n) < tall, 1.3, 1.0)
        self.w = w * rng.uniform(0.8, 1.25, n)
        self.az = rng.uniform(0, TAU, n)
        self.th0 = rng.uniform(th[0], th[1], n)
        self.k = rng.uniform(k[0], k[1], n)
        self.wa = self.az + math.pi / 2 + rng.uniform(-0.8, 0.8, n)
        self.root = np.array([t[0] for t in tones])
        self.tip = np.array([t[1] for t in tones])
        self.tone = rng.randint(0, len(tones), n)
        self.jit = rng.uniform(0.88, 1.12, (n, 3))
        self.u = rng.random(n)
        self.v = rng.random(n)
        self.z0 = np.zeros(n) if z0 is None else z0(self.x, self.y)
        self.role = role
        self.veg = True

    def roots(self):
        return self.x, self.y

    def centerline(self, idx, hmul):
        h = self.h[idx] * hmul
        t = np.linspace(0, 1, 6)
        th = self.th0[idx, None] + self.k[idx, None] * t[None, :]
        step = h[:, None] / 5.0
        dx = np.sin(th) * np.cos(self.az[idx])[:, None] * step
        dy = np.sin(th) * np.sin(self.az[idx])[:, None] * step
        dz = np.cos(th) * step
        z6 = np.zeros((len(idx), 1))
        return (np.concatenate([z6, np.cumsum(dx[:, :5], 1)], 1), np.concatenate([z6, np.cumsum(dy[:, :5], 1)], 1),
                np.concatenate([z6, np.cumsum(dz[:, :5], 1)], 1), t)

    def tips(self, idx, shift=(0.0, 0.0)):
        cx, cy, cz, _ = self.centerline(idx, 1.0)
        return self.x[idx] + shift[0] + cx[:, -1], self.y[idx] + shift[1] + cy[:, -1], self.z0[idx] + cz[:, -1], self.th0[idx] + self.k[idx]

    def geom(self, idx, shift, hmul=1.0):
        n = len(idx)
        hmul = np.broadcast_to(hmul, (n,))
        cx, cy, cz, t = self.centerline(idx, hmul)
        w = (self.w[idx] * (0.55 + 0.45 * hmul))[:, None] * (1 - t[None, :]) ** 0.75
        wd = np.stack([np.cos(self.wa[idx]), np.sin(self.wa[idx])], 1)
        px = self.x[idx, None] + shift[0] + cx
        py = self.y[idx, None] + shift[1] + cy
        pz = self.z0[idx, None] + cz
        V = np.empty((n, 12, 3))
        V[:, 0::2, 0] = px - wd[:, 0, None] * w
        V[:, 1::2, 0] = px + wd[:, 0, None] * w
        V[:, 0::2, 1] = py - wd[:, 1, None] * w
        V[:, 1::2, 1] = py + wd[:, 1, None] * w
        V[:, 0::2, 2] = pz
        V[:, 1::2, 2] = pz
        root, tip = self.root[self.tone[idx]], np.clip(self.tip[self.tone[idx]] * self.jit[idx], 0, 1)
        tt = t ** 0.85
        col = root[:, None, :] + (tip - root)[:, None, :] * tt[None, :, None]
        ao = 0.55 + 0.45 * np.minimum(1.0, t * 2.5)
        col = np.clip(col * ao[None, :, None], 0, 1)
        Cc = np.ones((n, 12, 4))
        Cc[:, 0::2, :3] = col
        Cc[:, 1::2, :3] = col
        F = []
        for m in range(5):
            F += [(2 * m, 2 * m + 1, 2 * m + 3), (2 * m, 2 * m + 3, 2 * m + 2)]
        return V, Cc, np.array(F)


def _sphere_template(seg=8, rings=5):
    V = [(0, 0, 1.0)]
    for r in range(1, rings + 1):
        th = math.pi * r / (rings + 1)
        for s in range(seg):
            ph = TAU * s / seg
            V.append((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
    V.append((0, 0, -1.0))
    F = [(0, 1 + s, 1 + (s + 1) % seg) for s in range(seg)]
    for r in range(rings - 1):
        a, b = 1 + r * seg, 1 + (r + 1) * seg
        for s in range(seg):
            s2 = (s + 1) % seg
            F += [(a + s, b + s, b + s2), (a + s, b + s2, a + s2)]
    last, base = len(V) - 1, 1 + (rings - 1) * seg
    F += [(last, base + (s + 1) % seg, base + s) for s in range(seg)]
    return np.array(V), np.array(F)


SPH_V, SPH_F = _sphere_template()


class Lumps:
    """Rounded lumps (stones, clods, shells, ears) as noisy squashed ellipsoids."""

    def __init__(self, rng, P, n, size, squash, lo, hi, z0, bump=0.18, xy=None, tint=None, elongate=1.0, sink=0.35, tilt=0.0):
        self.P = P
        self.x = rng.uniform(0, P, n) if xy is None else xy[0]
        self.y = rng.uniform(0, P, n) if xy is None else xy[1]
        n = len(self.x)
        r = rng.uniform(size[0], size[1], n)
        self.rad = np.stack([r * rng.uniform(1.0, 1.5, n) * elongate, r, r * squash * rng.uniform(0.8, 1.2, n)], 1)
        self.az = rng.uniform(0, TAU, n)
        self.tilt = rng.uniform(-tilt, tilt, (n, 2))
        self.noise = 1.0 + bump * rng.uniform(-1, 1, (n, len(SPH_V)))
        mix = rng.random(n)[:, None]
        self.col = lo[None, :] + (hi - lo)[None, :] * mix
        self.shade = rng.uniform(0.9, 1.1, (n, len(SPH_V), 1))
        self.z0 = z0(self.x, self.y) + self.rad[:, 2] * sink
        self.veg = False

    def roots(self):
        return self.x, self.y

    def geom(self, idx, shift, hmul=1.0):
        n = len(idx)
        L = SPH_V[None, :, :] * self.rad[idx, None, :] * self.noise[idx, :, None]
        c, s = np.cos(self.az[idx])[:, None], np.sin(self.az[idx])[:, None]
        X = L[..., 0] * c - L[..., 1] * s + self.tilt[idx, 0, None] * L[..., 2]
        Y = L[..., 0] * s + L[..., 1] * c + self.tilt[idx, 1, None] * L[..., 2]
        V = np.stack([X + self.x[idx, None] + shift[0], Y + self.y[idx, None] + shift[1], L[..., 2] + self.z0[idx, None]], -1)
        top = 0.78 + 0.3 * (SPH_V[None, :, 2:3] * 0.5 + 0.5)
        Cc = np.ones((n, len(SPH_V), 4))
        Cc[..., :3] = np.clip(self.col[idx, None, :] * top * self.shade[idx], 0, 1)
        return V, Cc, SPH_F


class Twigs:
    def __init__(self, rng, P, n, length, rad, lo, hi, z0):
        self.P = P
        self.x, self.y = rng.uniform(0, P, n), rng.uniform(0, P, n)
        self.L = rng.uniform(*length, n)
        self.r = rng.uniform(*rad, n)
        self.az = rng.uniform(0, TAU, n)
        self.curve = rng.uniform(-0.25, 0.25, n)
        self.col = lo[None, :] + (hi - lo)[None, :] * rng.random(n)[:, None]
        self.z0 = z0(self.x, self.y)
        self.veg = False

    def roots(self):
        return self.x, self.y

    def geom(self, idx, shift, hmul=1.0):
        n = len(idx)
        m = np.linspace(0, 1, 6)[None, :]
        d = np.stack([np.cos(self.az[idx]), np.sin(self.az[idx])], 1)
        p = np.stack([-d[:, 1], d[:, 0]], 1)
        along = self.L[idx, None] * (m - 0.5)
        off = self.curve[idx, None] * self.L[idx, None] * np.sin(math.pi * m)
        cx = self.x[idx, None] + shift[0] + d[:, 0, None] * along + p[:, 0, None] * off
        cy = self.y[idx, None] + shift[1] + d[:, 1, None] * along + p[:, 1, None] * off
        rad = self.r[idx, None] * (1 - 0.45 * m)
        V = np.empty((n, 6, 4, 3))
        for q in range(4):
            a = q * math.pi / 2
            V[:, :, q, 0] = cx + p[:, 0, None] * np.cos(a) * rad
            V[:, :, q, 1] = cy + p[:, 1, None] * np.cos(a) * rad
            V[:, :, q, 2] = self.z0[idx, None] + self.r[idx, None] * 0.7 + np.sin(a) * rad
        Cc = np.ones((n, 6, 4, 4))
        Cc[..., :3] = (self.col[idx, None, None, :] * (0.8 + 0.25 * m[..., None, None]))
        F = []
        for a in range(5):
            for q in range(4):
                q2 = (q + 1) % 4
                A, B, Cq, D = a * 4 + q, a * 4 + q2, (a + 1) * 4 + q2, (a + 1) * 4 + q
                F += [(A, B, Cq), (A, Cq, D)]
        return V.reshape(n, 24, 3), Cc.reshape(n, 24, 4), np.array(F)


FLOWER_COLS = [("#c89a10", "#f4d63a", "#8a4a08"), ("#cfcfc4", "#fbfbf6", "#e0b020"), ("#8a1410", "#d4261a", "#1a0c06"),
               ("#5a30a0", "#9a68d8", "#e8d870"), ("#b04a8a", "#f4a0cc", "#e8c840")]


class Heads:
    """Flower heads: a ring of petals round a centre, tilted, on top of stems."""

    def __init__(self, rng, P, tips, size):
        x, y, z, tilt = tips
        n = len(x)
        self.P = P
        self.x, self.y, self.z = x, y, z
        self.size = rng.uniform(size[0], size[1], n)
        self.az = rng.uniform(0, TAU, n)
        self.pick = rng.randint(0, len(FLOWER_COLS), n)
        self.tiltx = rng.uniform(-0.5, 0.5, n)
        self.tilty = rng.uniform(-0.5, 0.5, n)
        self.veg = True
        petals = 8
        V = [(0, 0, 0.07)]
        for s in range(6):
            V.append((0.38 * math.cos(TAU * s / 6), 0.38 * math.sin(TAU * s / 6), 0.05))
        F = [(0, 1 + s, 1 + (s + 1) % 6) for s in range(6)]
        K = [0] * 7  # 0 heart, 1 petal base, 2 petal tip
        for a in range(petals):
            ang = TAU * a / petals
            d, p = np.array([math.cos(ang), math.sin(ang)]), np.array([-math.sin(ang), math.cos(ang)])
            b = len(V)
            for r, wdt, zz, kind in ((0.3, 0.14, 0.05, 1), (0.3, -0.14, 0.05, 1), (1.0, -0.3, 0.16, 2), (1.0, 0.3, 0.16, 2)):
                q = d * r + p * wdt
                V.append((q[0], q[1], zz))
                K.append(kind)
            F += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
        self.tV, self.tF, self.tK = np.array(V), np.array(F), np.array(K)
        self.cols = [(lin(a), lin(b), lin(c)) for a, b, c in FLOWER_COLS]

    def roots(self):
        return self.x, self.y

    def geom(self, idx, shift, hmul=1.0):
        n = len(idx)
        T = self.tV[None] * self.size[idx, None, None]
        ca, sa = np.cos(self.tiltx[idx])[:, None], np.sin(self.tiltx[idx])[:, None]
        y1, z1 = T[..., 1] * ca - T[..., 2] * sa, T[..., 1] * sa + T[..., 2] * ca
        cb, sb = np.cos(self.tilty[idx])[:, None], np.sin(self.tilty[idx])[:, None]
        x2, z2 = T[..., 0] * cb + z1 * sb, -T[..., 0] * sb + z1 * cb
        c, s = np.cos(self.az[idx])[:, None], np.sin(self.az[idx])[:, None]
        V = np.stack([x2 * c - y1 * s + self.x[idx, None] + shift[0], x2 * s + y1 * c + self.y[idx, None] + shift[1], z2 + self.z[idx, None]], -1)
        Cc = np.ones((n, len(self.tV), 4))
        for k, pi in enumerate(self.pick[idx]):
            heart, base, tip = self.cols[pi][2], self.cols[pi][0], self.cols[pi][1]
            Cc[k, self.tK == 0, :3] = heart
            Cc[k, self.tK == 1, :3] = base
            Cc[k, self.tK == 2, :3] = tip
        return V, Cc, self.tF


# --- kinds ------------------------------------------------------------------------------------------------------

GREEN_TONES = [(lin(a), lin(b)) for a, b in (("#1c3214", "#7ea63c"), ("#1f3a16", "#86b044"), ("#24401a", "#6f9a38"), ("#2a4a1c", "#92b84a"),
                                             ("#1a3012", "#68923a"), ("#26401a", "#78a83e"))]
WHEAT_TONES = [(lin(a), lin(b)) for a, b in (("#5a6a2a", "#c8a448"), ("#6a6a2c", "#d4b050"), ("#586426", "#bc9a3e"))]
WEED_TONES = [(lin(a), lin(b)) for a, b in (("#1c2a12", "#4a5e2e"), ("#22301a", "#58683a"), ("#1a2810", "#44582a"))]


def zero(x, y):
    return np.zeros_like(x)


def hf_grass(P):
    c0, c1, c2 = lin("#101c0a"), lin("#243a14"), lin("#38501e")

    def f(tx, ty):
        n = pfbm(tx, ty, P, 11, (1.5, 4, 9), (1.0, 0.6, 0.4))
        z = 0.012 * n
        col = np.where(n[..., None] < 0.5, c0 + (c1 - c0) * (n[..., None] * 2), c1 + (c2 - c1) * (n[..., None] * 2 - 1))
        return z, np.clip(col, 0, 1)
    return f


def hf_dirt(P):
    dark, mid, light = lin("#2c2016"), lin("#4a3826"), lin("#6c563c")

    def f(tx, ty):
        n = pfbm(tx, ty, P, 21, (2, 5, 11, 22), (1.0, 0.8, 0.6, 0.4))
        m = pfbm(tx, ty, P, 22, (1.2, 3), (1.0, 0.5))
        z = 0.03 * n + 0.012 * pfbm(tx, ty, P, 23, (30,), (1.0,))
        k = np.clip(n * 1.3 - 0.15, 0, 1)[..., None]
        col = dark + (mid - dark) * k
        col = col + (light - col) * np.clip((n - 0.62) * 3.0, 0, 1)[..., None] * 0.7
        col = col * (0.82 + 0.3 * m[..., None])
        return z, np.clip(col, 0, 1)
    return f


def hf_sand(P):
    crest, trough, damp = lin("#c9b384"), lin("#9a8660"), lin("#74643f")

    def f(tx, ty):
        warp = pfbm(tx, ty, P, 31, (1.5, 3.5), (1.0, 0.5)) - 0.5
        m = int(round(9 * P))
        ph = TAU * (m * (ty + 0.16 * warp) / P) + 3.0 * pfbm(tx, ty, P, 33, (0.8,), (1.0,))
        rip = np.sin(ph) * 0.5 + 0.5
        grain = pfbm(tx, ty, P, 32, (28, 46), (1.0, 0.7)) - 0.5
        z = 0.022 * rip + 0.004 * grain
        col = trough[None, None, :] + (crest - trough)[None, None, :] * (rip[..., None] ** 0.8)
        col = col * (1.0 + 0.28 * grain[..., None])
        wet = np.clip((pfbm(tx, ty, P, 34, (1.0, 2.2), (1.0, 0.6)) - 0.58) * 6.0, 0, 1)[..., None]
        col = col + (damp * (0.75 + 0.4 * rip[..., None]) - col) * wet * 0.8
        return z, np.clip(col, 0, 1)
    return f


def hf_lake(P):
    silt, pale, dark = lin("#6c6048"), lin("#8c7e5c"), lin("#4a4232")

    def f(tx, ty):
        warp = pfbm(tx, ty, P, 41, (1.5, 3.5), (1.0, 0.5)) - 0.5
        m = int(round(6 * P))
        rip = np.sin(TAU * m * (ty + 0.12 * warp + 0.05 * tx) / P) * 0.5 + 0.5
        n = pfbm(tx, ty, P, 42, (2, 5, 14), (1.0, 0.7, 0.5))
        z = 0.016 * rip + 0.01 * n
        col = silt + (pale - silt) * np.clip(n * 1.4 - 0.3, 0, 1)[..., None]
        col = col + (dark - col) * np.clip((0.4 - n) * 3, 0, 1)[..., None]
        col = col * (0.88 + 0.22 * rip[..., None])
        return z, np.clip(col, 0, 1)
    return f


def hf_field(P):
    soil_d, soil_r, soil_l = lin("#241811"), lin("#4a3524"), lin("#6a5238")

    def f(tx, ty):
        ridge = 0.5 + 0.5 * np.cos(TAU * 4 * ty)
        n = pfbm(tx, ty, P, 51, (3, 8, 18), (1.0, 0.8, 0.6))
        z = 0.05 * ridge ** 1.3 + 0.014 * n
        col = soil_d + (soil_r - soil_d) * np.clip(ridge * 1.2 + 0.25 * (n - 0.5), 0, 1)[..., None]
        col = col + (soil_l - col) * np.clip((n - 0.6) * 3, 0, 1)[..., None] * ridge[..., None]
        return z, np.clip(col, 0, 1)
    return f


def hf_ground(f):
    """z0(x, y) for items placed on a height field f(tx, ty) -> (z, col)."""
    return lambda x, y: f(x, y)[0]


def make_world(kind, seed=7):
    rng = np.random.RandomState(seed + sum(ord(c) for c in kind))
    W = dict(kind=kind, ring=0.45, diamond=False)
    if kind == "grass":
        P = 3
        hf = hf_grass(P)
        W.update(P=P, hf=hf, items=[Blades(rng, P, int(2400 * P * P), (0.035, 0.11), 0.011, GREEN_TONES, z0=hf_ground(hf))])
    elif kind in ("short", "flower"):
        P = 3
        rs = np.random.RandomState(seed + 5)  # same blades for short and flower cells
        items = [Blades(rs, P, int(2400 * P * P), (0.03, 0.09), 0.011, GREEN_TONES)]
        if kind == "flower":
            n = 7 * P * P
            stems = Blades(rng, P, n, (0.10, 0.2), 0.009, [(lin("#1c3214"), lin("#4e7a2e"))], k=(0.1, 0.5), th=(0.0, 0.15))
            idx = np.arange(n)
            tipsx = []
            heads = Heads(rng, P, stems.tips(idx), (0.026, 0.04))
            leaves = Blades(rng, P, 0, (0.04, 0.07), 0.02, GREEN_TONES, k=(0.9, 1.4), xy=(np.repeat(stems.x, 2), np.repeat(stems.y, 2)), tall=0.0)
            items += [stems, heads, leaves]
        W.update(P=P, items=items, diamond=False)
    elif kind == "long":
        P = 2
        W.update(P=P, diamond=False, items=[Blades(rng, P, int(2700 * P * P), (0.14, 0.38), 0.017, GREEN_TONES, role="L"),
                                             Blades(rng, P, int(2400 * P * P), (0.03, 0.09), 0.011, GREEN_TONES, role="S")])
    elif kind == "dirt":
        P = 3
        hf = hf_dirt(P)
        z0 = hf_ground(hf)
        W.update(P=P, hf=hf, items=[
            Lumps(rng, P, 260 * P * P, (0.012, 0.04), 0.55, lin("#3a2a1c"), lin("#6c5a42"), z0, bump=0.3),
            Lumps(rng, P, 34 * P * P, (0.014, 0.04), 0.6, lin("#5c5850"), lin("#9c9484"), z0, bump=0.2),
            Lumps(rng, P, 3 * P * P, (0.05, 0.08), 0.55, lin("#585248"), lin("#8c8474"), z0, bump=0.18),
            Twigs(rng, P, 8 * P * P, (0.1, 0.26), (0.005, 0.009), lin("#3a2a1a"), lin("#6a5238"), z0)])
    elif kind == "sand":
        P = 3
        hf = hf_sand(P)
        z0 = hf_ground(hf)
        W.update(P=P, hf=hf, items=[
            Lumps(rng, P, 16 * P * P, (0.012, 0.034), 0.6, lin("#78726a"), lin("#b4aa98"), z0, bump=0.15),
            Lumps(rng, P, 3 * P * P, (0.03, 0.05), 0.22, lin("#d8c8b0"), lin("#f0e2d0"), z0, bump=0.1, sink=0.6),
            Lumps(rng, P, 60 * P * P, (0.006, 0.014), 0.7, lin("#b8a074"), lin("#d4be90"), z0, bump=0.2)])
    elif kind == "lakebed":
        P = 3
        hf = hf_lake(P)
        z0 = hf_ground(hf)
        W.update(P=P, hf=hf, items=[
            Lumps(rng, P, 70 * P * P, (0.018, 0.06), 0.62, lin("#625c50"), lin("#9a8e78"), z0, bump=0.1),
            Lumps(rng, P, 50 * P * P, (0.008, 0.02), 0.7, lin("#6a6252"), lin("#8c8068"), z0, bump=0.12),
            Lumps(rng, P, 3 * P * P, (0.025, 0.04), 0.25, lin("#a89c86"), lin("#c8bca4"), z0, bump=0.08, sink=0.6),
            Blades(rng, P, 6 * P * P * 8, (0.05, 0.12), 0.015, WEED_TONES, k=(0.3, 1.0), z0=z0, xy=_clumps(rng, P, 6 * P * P, 8, 0.05))])
    elif kind == "field":
        P = 2
        hf = hf_field(P)
        z0 = hf_ground(hf)
        rows = np.arange(4 * P) / 4.0
        px = (np.arange(18 * P)[None, :] / 18.0 + rng.uniform(-0.015, 0.015, (len(rows), 18 * P))).ravel() % P
        py = (np.repeat(rows[:, None], 18 * P, 1) + rng.uniform(-0.012, 0.012, (len(rows), 18 * P))).ravel() % P
        sx, sy = np.repeat(px, 3) + rng.uniform(-0.02, 0.02, len(px) * 3), np.repeat(py, 3) + rng.uniform(-0.015, 0.015, len(px) * 3)
        stalks = Blades(rng, P, 0, (0.45, 0.7), 0.011, WHEAT_TONES, k=(0.1, 0.55), th=(0.0, 0.12), z0=z0, xy=(sx % P, sy % P), tall=0.0)
        idx = np.arange(len(sx))
        tx_, ty_, tz_, _ = stalks.tips(idx)
        ears = Lumps(rng, P, 0, (0.016, 0.02), 1.0, lin("#c8a040"), lin("#e8c460"), zero, bump=0.1, xy=(tx_ % P, ty_ % P), elongate=1.0, sink=0.0)
        ears.rad[:, 2] = ears.rad[:, 1] * 3.2
        ears.rad[:, 0] = ears.rad[:, 1] * 1.1
        ears.z0 = tz_ - 0.01
        awns = Blades(rng, P, 0, (0.04, 0.07), 0.005, [(lin("#c8a848"), lin("#f4e6a8"))], k=(0.05, 0.3), th=(0.0, 0.15), xy=(tx_ % P, ty_ % P), tall=0.0)
        awns.z0 = tz_ + 0.025
        lx, ly = np.repeat(px, 2) + rng.uniform(-0.03, 0.03, len(px) * 2), np.repeat(py, 2) + rng.uniform(-0.03, 0.03, len(px) * 2)
        leaves = Blades(rng, P, 0, (0.16, 0.3), 0.03, [(lin("#3e5a1e"), lin("#8a9a3a"))], k=(0.9, 1.5), th=(0.15, 0.5), z0=z0, xy=(lx % P, ly % P), tall=0.0)
        W.update(P=P, hf=hf, items=[stalks, ears, awns, leaves])
    return W


def _clumps(rng, P, nc, per, spread):
    cx, cy = rng.uniform(0, P, nc), rng.uniform(0, P, nc)
    return ((np.repeat(cx, per) + rng.normal(0, spread, nc * per)) % P, (np.repeat(cy, per) + rng.normal(0, spread, nc * per)) % P)


# --- rendering --------------------------------------------------------------------------------------------------

def Hfun(mask):
    def H(x, y):
        h = np.ones_like(x)
        for bit, (axis, sign) in enumerate((("x", -1), ("x", 1), ("y", -1), ("y", 1))):
            if mask >> bit & 1:
                a = x if axis == "x" else y
                d = (a + 0.5) if sign < 0 else (0.5 - a)
                h = h * smooth(d / 0.55)
        return h
    return H


def collect(W, i, j, mask):
    """(owned, ring) lists of (V, C, F, veg) for torus cell (i, j)."""
    P, ring = W["P"], W["ring"]
    H = Hfun(mask) if W["kind"] == "long" else None
    owned, rim = [], []
    for it in W["items"]:
        x, y = it.roots()
        for sx in (-P, 0, P):
            for sy in (-P, 0, P):
                xw, yw = x + sx - i, y + sy - j
                own = (np.abs(xw) <= 0.5) & (np.abs(yw) <= 0.5)
                near = (np.abs(xw) <= 0.5 + ring) & (np.abs(yw) <= 0.5 + ring) & ~own
                for sel, dst in ((own, owned), (near, rim)):
                    idx = np.nonzero(sel)[0]
                    if len(idx) == 0:
                        continue
                    hmul = 1.0
                    if H is not None and getattr(it, "role", None):
                        hv = H(xw[idx], yw[idx])
                        keep = it.u[idx] < hv if it.role == "L" else it.v[idx] < 0.28 + 0.72 * (1 - hv)
                        idx, hv = idx[keep], hv[keep]
                        if len(idx) == 0:
                            continue
                        hmul = 0.55 + 0.45 * hv if it.role == "L" else 1.0
                    V, Cc, F = it.geom(idx, (sx - i, sy - j), hmul)
                    dst.append((V.reshape(-1, 3), Cc.reshape(-1, 4), F, V.shape[1], it.veg))
    return owned, rim


def make_obj(name, parts, veg, holdout=False):
    sel = [p for p in parts if p[4] == veg]
    if not sel:
        return None
    Vs, Cs, Fs, off = [], [], [], 0
    for V, Cc, F, k, _ in sel:
        n = len(V) // k
        Vs.append(V)
        Cs.append(Cc)
        Fs.append((F[None, :, :] + (np.arange(n) * k)[:, None, None] + off).reshape(-1, 3))
        off += len(V)
    return build_obj(name, np.concatenate(Vs), np.concatenate(Cs), np.concatenate(Fs), mat(veg), holdout)


def build_obj(name, V, Cc, F, material, holdout=False):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 3)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 3).astype(np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(F), 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), dtype=bool))
    me.update()
    attr = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", Cc.astype(np.float32).ravel())
    me.materials.append(material)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if holdout:
        o.is_holdout = True
    return o


_mats = {}


def mat(veg):
    key = bool(veg)
    if key in _mats and _mats[key].name in bpy.data.materials:
        return _mats[key]
    m = bpy.data.materials.new("v4_veg" if veg else "v4_min")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "col"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.55 if veg else 0.85
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25 if veg else 0.2
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    if veg:
        trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = 0.35
        nt.links.new(attr.outputs["Color"], trans.inputs["Color"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    _mats[key] = m
    return m


def height_object(W, i, j):
    n = 132
    ax = np.linspace(-0.505, 0.505, n)  # the cell's square is the iso diamond: no pixel mask needed
    X, Y = np.meshgrid(ax, ax)
    z, col = W["hf"](X + i, Y + j)
    V = np.stack([X, Y, z], -1).reshape(-1, 3)
    Cc = np.ones((n * n, 4))
    Cc[:, :3] = col.reshape(-1, 3)
    g = np.arange(n * n).reshape(n, n)
    a, b, c, d = g[:-1, :-1].ravel(), g[:-1, 1:].ravel(), g[1:, 1:].ravel(), g[1:, :-1].ravel()
    F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    return build_obj("hf", V, Cc, F, mat(False))


def diamond_mask(px):
    h, w = px.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.abs(xs + 0.5 - w / 2) / (w / 2 * 1.04) + np.abs(ys + 0.5 - h * 0.75) / (h / 4 * 1.04)
    px = px.copy()
    px[..., 3] = np.minimum(px[..., 3], np.clip((1.0 - d) * h / 4, 0.0, 1.0))
    return px


def render(W, i, j, mask, out, samples):
    C.reset()
    _mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
    cam.data.ortho_scale /= 2
    C.lights()
    owned, rim = collect(W, i, j, mask)
    if "hf" in W:
        height_object(W, i, j)
    for veg in (True, False):
        make_obj(f"own{veg}", owned, veg)
        make_obj(f"rim{veg}", rim, veg, holdout=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    px = C.downsample(C.load_rgba(out), SS)
    if W["diamond"]:
        px = diamond_mask(px)
    C.save_rgba(px, out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    os.makedirs(out_dir, exist_ok=True)
    arg = lambda k, d: next((a[len(k) + 3:] for a in argv if a.startswith(f"--{k}=")), d)  # noqa: E731
    kinds = arg("kind", "grass").split(",")
    samples = int(arg("samples", "24"))
    masks = [int(m) for m in arg("masks", "0").split(",")]
    for kind in kinds:
        W = make_world(kind)
        P = W["P"]
        ph = arg("phases", "all")
        phases = [(a, b) for a in range(P) for b in range(P)] if ph == "all" else [tuple(int(v) for v in s.split(",")) for s in ph.split(";")]
        for (i, j) in phases:
            for m in (masks if kind == "long" else [0]):
                t = time.time()
                name = f"v4_{kind}_{i}_{j}" + (f"_m{m}" if kind == "long" else "") + ".png"
                render(W, i, j, m, os.path.join(out_dir, name), samples)
                print(f"v4 {name} {time.time() - t:.1f}s", flush=True)


if os.environ.get("GROUND_V4_NO_MAIN") != "1":
    main()
