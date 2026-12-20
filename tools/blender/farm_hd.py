"""Farm field and crops, detailed 3D (Garrett 2026-12-20: the voxel draft looked low quality; "a very thorough redesign
of each ... aim for a much higher standard", the 2027 AAA mobile bar he is taking the hero and all game assets to).

Real geometry, built with farm_geo's vectorised batches and rendered smooth through the kit's Cycles rig
(farm_hd_render.py): every stem is a tube, every leaf a bent, folded blade with its own shape (lance, ovate, heart,
three- and five-lobed), grain ears are spikelets with awns, fruit are glossy balls with a blush, the ground is a
displaced mesh of furrows, clods, stones and straw. Leaves are translucent (sunlight through them), fruit waxy,
peach skin velvety, grapes with a dusty bloom.

Crops: field (tilled soil), wheat, barley, flax (in flower), jute, tomatoes (stakes, twine, straw mulch), potatoes
(earthed-up ridges, flowering), cotton (open bolls), apple, peach, mulberry (orchard trees, one to 3 x 3 cells),
hops (poles, top wire, twine in a V), grapes (posts, three wires, cordon-trained vines).

Units: 1 = one map cell (the hero is 1.9 tall). Rows run along x; a crop's pattern repeats on whole cells (per_u x
per_v), so any field size, up to the 100 x 100 farm, is a grid of the same tiles.

    build(crop, cu, cv, stage)  ->  farm_geo.Batches of the crop planted on cells [0, cu) x [0, cv)
"""
import math

import numpy as np

import farm_geo as G
from farm_geo import lin

CROPS = {
    "field":    dict(rows=4, per_u=1, per_v=1, ridge=0.05, label="Tilled field"),
    "wheat":    dict(rows=4, per_u=1, per_v=1, ridge=0.04, label="Wheat"),
    "barley":   dict(rows=4, per_u=1, per_v=1, ridge=0.04, label="Barley"),
    "flax":     dict(rows=5, per_u=1, per_v=1, ridge=0.035, label="Flax (in flower)"),
    "jute":     dict(rows=3, per_u=1, per_v=1, ridge=0.04, label="Jute"),
    "tomatoes": dict(rows=1, per_u=1, per_v=1, ridge=0.04, hill=0.03, label="Tomatoes on stakes"),
    "potatoes": dict(rows=1, per_u=1, per_v=1, ridge=0.04, hill=0.11, label="Potatoes in hills"),
    "cotton":   dict(rows=1, per_u=1, per_v=1, ridge=0.045, label="Cotton"),
    "apple":    dict(rows=1, per_u=3, per_v=3, ridge=0.0, label="Apple tree"),
    "peach":    dict(rows=1, per_u=3, per_v=3, ridge=0.0, label="Peach tree"),
    "mulberry": dict(rows=1, per_u=3, per_v=3, ridge=0.0, label="Mulberry"),
    "hops":     dict(rows=0.5, per_u=3, per_v=2, ridge=0.04, hill=0.03, label="Hops on poles"),
    "grapes":   dict(rows=0.5, per_u=2, per_v=2, ridge=0.035, hill=0.02, label="Grapes on a trellis"),
}

PAL = {k: lin(v) for k, v in dict(
    soil="#6a4a30", soil_dry="#8c6a48", soil_wet="#43301f", stone="#8a8478", stone_dk="#615c54",
    straw="#c9a45c", straw_dk="#8e6c38", grass="#5f8a36", grass_dk="#3e6226", grass_lt="#86ad48",
    wheat_stem="#e2b860", wheat_stem_dk="#b08a44", wheat_ear="#f2c96a", wheat_leaf="#d4ac62",
    barley_stem="#dcc27a", barley_ear="#ead08a", barley_awn="#f4e4b0",
    flax_stem="#6d9a5c", flax_leaf="#7aa86a", flax_flower="#5d86e8", flax_eye="#e8e0a0",
    jute_stem="#4e8a36", jute_red="#8a4632", jute_leaf="#4f8f32",
    leaf="#4b8a30", leaf_dk="#2f6422", leaf_lt="#6aa53e",
    tomato="#d8301c", tomato_or="#ec7a26", tomato_green="#9ab848", calyx="#3f7a2a",
    stake="#9a7a54", twine="#d6c49a",
    potato_leaf="#4f8834", potato_flower="#f2ecf4", potato_eye="#f0c830", tuber="#c79e66",
    cotton_stem="#7a4e34", cotton_leaf="#4c7c30", cotton_red="#9a4a2c", boll="#f6f3ea", bract="#6e4c30",
    bark="#6e5a48", bark_dk="#4e3e30", apple_leaf="#46842e", apple="#c4261c", apple_yel="#d8b440",
    peach_leaf="#5a9a34", peach="#f2a05c", peach_red="#d2483a",
    mul_leaf="#4a8e2c", mulberry="#3a1028", mulberry_red="#b02a3a", mulberry_pale="#d8c0b0",
    pole="#8e7356", wire="#6e6e6c",
    hop_leaf="#3f7e2c", hop_cone="#cfe88a", hop_bine="#5a6e34",
    post="#8a7a66", vine="#6e5238", grape_leaf="#4c8a2e", grape="#3a1846", grape_red="#7a2040",
).items()}


def jit(R, col, n, amt=0.12):
    """n colours round col, each channel scaled together by +-amt with a little hue drift."""
    f = 1 + amt * R.uniform(-1, 1, (n, 1))
    h = 1 + 0.35 * amt * R.uniform(-1, 1, (n, 3))
    return np.asarray(col)[None, :] * f * h


class Farm:
    def __init__(self, crop, cu, cv, stage="ripe", seed=3):
        self.crop, self.cu, self.cv, self.stage, self.seed = crop, cu, cv, stage, seed
        self.spec = CROPS[crop]
        self.sp = 1.0 / self.spec["rows"]
        self.B = G.Batches()

    def rng(self, *k):
        return np.random.default_rng([self.seed, sum(map(ord, self.crop))] + [abs(int(v)) for v in k])

    def rows(self):
        return [(j + 0.5) * self.sp for j in range(int(round(self.cv / self.sp)))]

    # ----------------------------------------------------------------------------------------------------- ground --
    def soil_h(self, X, Y):
        sp, a, hill = self.sp, self.spec["ridge"], self.spec.get("hill", 0.0)
        ph = (Y / sp) % 1.0
        prof = np.cos(np.pi * (ph - 0.5)) ** 2
        if hill:
            prof = np.clip(1.5 * np.cos(np.pi * (ph - 0.5)) ** 2, 0, 1) ** 0.8
        tau = 2 * np.pi
        n = (0.45 * np.sin(tau * (3 * X + 2 * Y) + 1.3) + 0.3 * np.sin(tau * (5 * X - 4 * Y) + 0.4)
             + 0.22 * np.sin(tau * (11 * X + 7 * Y) + 2.1) + 0.18 * np.sin(tau * (17 * X - 13 * Y))
             + 0.12 * np.sin(tau * (29 * X + 23 * Y) + 0.7) + 0.1 * np.sin(tau * (41 * X - 37 * Y) + 1.9))
        h = (a + hill) * prof + 0.007 * n + 0.012
        # the field's edge eases down to the grass round it
        e = np.clip(np.minimum.reduce([X, self.cu - X, Y, self.cv - Y]) / 0.12, 0, 1)
        return h * (0.35 + 0.65 * e) - 0.012 * (1 - e)

    def gz(self, x, y):
        return self.soil_h(np.asarray(x, np.float64), np.asarray(y, np.float64))

    def ground(self, lawn=0.7):
        R = self.rng(1)
        res = 1 / 96
        x = np.arange(0, self.cu + 1e-9, res)
        y = np.arange(0, self.cv + 1e-9, res)
        X, Y = np.meshgrid(x, y, indexing="ij")
        Z = self.soil_h(X, Y)
        top = self.spec["ridge"] + self.spec.get("hill", 0.0) + 0.02
        t = np.clip(Z / max(top, 0.02), 0, 1)
        C = G.mix_cols(PAL["soil_wet"], PAL["soil_dry"], 0.15 + 0.85 * t) if hasattr(G, "mix_cols") else \
            PAL["soil_wet"][None, None, :] + (PAL["soil_dry"] - PAL["soil_wet"])[None, None, :] * (0.15 + 0.85 * t)[..., None]
        self.B.grid("soil", X, Y, Z, C)
        A = self.cu * self.cv
        # clods: lumps of soil on the ridges
        n = int(260 * A)
        cx, cy = R.uniform(0, self.cu, n), R.uniform(0, self.cv, n)
        s = R.uniform(0.008, 0.028, n)
        for k in range(4):
            m = (np.arange(n) % 4) == k
            tpl = G.rock(seed=k)
            M = G.rot_z(R.uniform(0, 6.3, m.sum()))
            T = np.stack([cx[m], cy[m], self.gz(cx[m], cy[m]) - 0.2 * s[m]], 1)
            self.B.inst("soil", tpl, M, T, np.stack([s[m], s[m] * R.uniform(0.7, 1, m.sum()), s[m]], 1),
                        jit(R, PAL["soil"] * 1.15, m.sum(), 0.18))
        # stones
        n = int(40 * A)
        cx, cy = R.uniform(0, self.cu, n), R.uniform(0, self.cv, n)
        s = R.uniform(0.008, 0.022, n)
        T = np.stack([cx, cy, self.gz(cx, cy) - 0.2 * s], 1)
        self.B.inst("stone", G.rock(seed=9), G.rot_z(R.uniform(0, 6.3, n)), T, np.stack([s, s * 0.8, s * 0.8], 1),
                    jit(R, PAL["stone"], n, 0.2))
        # last year's straw and stubble lying on the soil
        if self.crop not in ("apple", "peach", "mulberry"):
            n = int(140 * A)
            cx, cy = R.uniform(0, self.cu, n), R.uniform(0, self.cv, n)
            f = np.stack([np.cos(a := R.uniform(0, 6.3, n)), np.sin(a), R.uniform(-0.1, 0.05, n)], 1)
            T = np.stack([cx, cy, self.gz(cx, cy) + 0.002], 1)
            self.B.inst("straw", G.leaf("narrow", 4, 3, droop=0.0, fold=0.3), G.frames(f), T,
                        np.stack([R.uniform(0.04, 0.09, n), np.full(n, 0.035), np.full(n, 0.05)], 1),
                        jit(R, PAL["straw_dk"], n, 0.2))
        if lawn:
            self.lawn(lawn)

    def lawn(self, w):
        """A ring of meadow round the field (previews only)."""
        R = self.rng(2)
        res = 1 / 40
        x = np.arange(-w, self.cu + w + 1e-9, res)
        y = np.arange(-w, self.cv + w + 1e-9, res)
        X, Y = np.meshgrid(x, y, indexing="ij")
        Z = np.full(X.shape, -0.012)
        t = 0.5 + 0.5 * np.sin(X * 7.1 + np.sin(Y * 5.3)) * np.cos(Y * 6.2)
        C = PAL["grass_dk"][None, None, :] + (PAL["grass"] - PAL["grass_dk"])[None, None, :] * t[..., None]
        self.B.grid("lawn", X, Y, Z, C)
        area = (self.cu + 2 * w) * (self.cv + 2 * w) - self.cu * self.cv
        n = int(5200 * area)
        px, py = R.uniform(-w, self.cu + w, n * 2), R.uniform(-w, self.cv + w, n * 2)
        out = (px < -0.02) | (px > self.cu + 0.02) | (py < -0.02) | (py > self.cv + 0.02)
        px, py = px[out][:n], py[out][:n]
        n = len(px)
        h = R.uniform(0.025, 0.07, n)
        lean = R.normal(0, 0.012, (n, 2))
        K = 4
        t = np.linspace(0, 1, K)[None, :, None]
        base = np.stack([px, py, np.full(n, -0.012)], 1)[:, None, :]
        tipo = np.stack([lean[:, 0], lean[:, 1], h], 1)[:, None, :]
        P = base + tipo * t + np.stack([lean[:, 0], lean[:, 1], np.zeros(n)], 1)[:, None, :] * t ** 2
        W = 0.0035 * (1 - np.linspace(0, 1, K)) ** 0.7 + 0.0005
        a = R.uniform(0, 6.3, n)
        side = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1)
        col = jit(R, PAL["grass"], n, 0.25)
        col[R.uniform(size=n) < 0.3] *= 1.35
        self.B.ribbons("grass", P, np.broadcast_to(W, (n, K)), side, col, fold=0.2)

    # ---------------------------------------------------------------------------------------------- small grains --
    def grain(self, barley):
        B = self.B
        R = self.rng(10)
        per_row = 64
        rows = self.rows()
        us, vs = [], []
        for a in range(self.cu):
            for j, v in enumerate(rows):
                r = self.rng(11, a % self.spec["per_u"], j % 4)
                u = a + (np.arange(per_row) + r.uniform(0.1, 0.9, per_row)) / per_row
                us.append(u)
                vs.append(v + r.normal(0, 0.035, per_row))
        u, v = np.concatenate(us), np.concatenate(vs)
        n = len(u)
        z0 = self.gz(u, v) - 0.01
        H = (0.8 if barley else 0.95) * R.uniform(0.86, 1.06, n)
        # edge plants a little shorter: the field reads as a crop, not a hedge
        e = np.clip(np.minimum.reduce([u, self.cu - u, v, self.cv - v]) / 0.3, 0, 1)
        H *= 0.82 + 0.18 * e
        lean = R.normal(0, 0.045, (n, 2)) + np.array([0.02, -0.02])
        K = 7
        t = np.linspace(0, 1, K)[None, :, None]
        base = np.stack([u, v, z0], 1)[:, None, :]
        top = np.stack([lean[:, 0], lean[:, 1], H], 1)[:, None, :]
        P = base + top * t * np.array([0.6, 0.6, 1]) + np.stack([lean[:, 0], lean[:, 1], np.zeros(n)], 1)[:, None, :] * 0.4 * t ** 2
        stem0, stem1 = (PAL["barley_stem"] * 0.75, PAL["barley_stem"]) if barley else (PAL["wheat_stem_dk"], PAL["wheat_stem"])
        sc = jit(R, np.ones(3), n, 0.1)
        col = (stem0[None, None, :] + (stem1 - stem0)[None, None, :] * t) * sc[:, None, :]
        B.tubes("straw", P, 0.0048 * (1 - 0.35 * t[..., 0]), col, sides=4)
        # leaves: two or three dry blades arching off each stem
        L = []
        for k in range(3):
            m = R.uniform(size=n) < (0.55 if k < 2 else 0.0)
            idx = np.nonzero(m)[0]
            tt = R.uniform(0.15, 0.55, len(idx))
            p0 = base[idx, 0] + (top[idx, 0]) * tt[:, None] * np.array([0.6, 0.6, 1])
            a = R.uniform(0, 6.3, len(idx))
            d = np.stack([np.cos(a), np.sin(a), np.zeros(len(idx))], 1)
            ln = R.uniform(0.16, 0.26, len(idx))
            KK = 6
            s = np.linspace(0, 1, KK)[None, :, None]
            Pl = p0[:, None, :] + d[:, None, :] * ln[:, None, None] * s + np.array([0, 0, 1.0]) * (ln[:, None, None] * (0.55 * s - 0.75 * s ** 2))
            W = 0.0065 * np.sin(np.pi * np.clip(s[..., 0] * 0.9 + 0.08, 0, 1)) + 0.001
            side = np.cross(d, np.array([0, 0, 1.0]))
            lc = jit(R, PAL["wheat_leaf"] if not barley else PAL["barley_stem"] * 0.9, len(idx), 0.15)
            B.ribbons("leaf_dry", Pl, np.broadcast_to(W, (len(idx), KK)), side, lc, fold=0.35)
        # ears
        tipd = G.unit(P[:, -1] - P[:, -3])
        if barley:
            # nodding: the ear bends over from the top of the stem
            dn = G.unit(tipd * 0.45 + np.stack([lean[:, 0], lean[:, 1], np.zeros(n)], 1) * 6 + np.array([0, 0, -0.55]))
            tpl = ear_template(barley=True)
            M = G.frames(dn, up=np.cross(dn, np.array([0, 0, 1.0])) + 1e-3)
            B.inst("ear", tpl, M, P[:, -1], 0.1 * R.uniform(0.85, 1.1, n)[:, None] * np.ones(3), jit(R, PAL["barley_ear"], n, 0.08))
            aw = awn_template(barley=True)
            B.inst("awn", aw, M, P[:, -1], 0.1 * np.ones((n, 3)), jit(R, PAL["barley_awn"], n, 0.06))
        else:
            tpl = ear_template(barley=False)
            M = G.frames(tipd, up=np.stack([-tipd[:, 1], tipd[:, 0], np.zeros(n)], 1) + 1e-3)
            B.inst("ear", tpl, M, P[:, -1] - tipd * 0.01, 0.11 * R.uniform(0.85, 1.1, n)[:, None] * np.ones(3), jit(R, PAL["wheat_ear"], n, 0.08))
            aw = awn_template(barley=False)
            B.inst("awn", aw, M, P[:, -1] - tipd * 0.01, 0.11 * np.ones((n, 3)), jit(R, PAL["wheat_ear"] * 1.12, n, 0.06))

    # ---------------------------------------------------------------------------------------------------- flax --
    def flax(self):
        B, R = self.B, self.rng(20)
        us, vs = [], []
        for a in range(self.cu):
            for j, v in enumerate(self.rows()):
                r = self.rng(21, a, j % 5)
                k = 50
                us.append(a + (np.arange(k) + r.uniform(0.1, 0.9, k)) / k)
                vs.append(v + r.normal(0, 0.03, k))
        u, v = np.concatenate(us), np.concatenate(vs)
        n = len(u)
        z0 = self.gz(u, v) - 0.01
        H = R.uniform(0.6, 0.78, n)
        lean = R.normal(0, 0.035, (n, 2))
        K = 7
        t = np.linspace(0, 1, K)[None, :, None]
        base = np.stack([u, v, z0], 1)[:, None, :]
        P = base + np.stack([lean[:, 0], lean[:, 1], H], 1)[:, None, :] * np.concatenate([t ** 2, t ** 2, t], -1)
        B.tubes("stem", P, 0.0028, jit(R, PAL["flax_stem"], n, 0.1), sides=4)
        # narrow leaves all up the stem
        m = 10
        idx = np.repeat(np.arange(n), m)
        tt = np.tile(np.linspace(0.12, 0.85, m), n) + R.uniform(-0.03, 0.03, n * m)
        pos = base[idx, 0] + np.stack([lean[idx, 0] * tt ** 2, lean[idx, 1] * tt ** 2, H[idx] * tt], 1)
        a = R.uniform(0, 6.3, n * m)
        f = np.stack([np.cos(a), np.sin(a), np.full(n * m, 1.1)], 1)
        B.inst("leaf", G.leaf("narrow", 5, 3, droop=0.15, fold=0.2), G.frames(f), pos,
               np.stack([np.full(n * m, 0.07), np.full(n * m, 0.1), np.full(n * m, 0.07)], 1) * (1.1 - 0.5 * tt[:, None]),
               jit(R, PAL["flax_leaf"], n * m, 0.12))
        # the top branches into 2-4 short stalks, each with a flower facing the sky or a bud
        top = P[:, -1]
        nb = R.integers(3, 6, n)
        idx = np.repeat(np.arange(n), nb)
        nn = len(idx)
        a = R.uniform(0, 6.3, nn)
        rr = R.uniform(0.02, 0.05, nn)
        tip = top[idx] + np.stack([np.cos(a) * rr, np.sin(a) * rr, R.uniform(0.03, 0.08, nn)], 1)
        Pb = np.stack([top[idx], (top[idx] + tip) / 2 + np.array([0, 0, 0.01]), tip], 1)
        B.tubes("stem", Pb, 0.0018, jit(R, PAL["flax_stem"], nn, 0.1), sides=3)
        if self.stage == "ripe":
            B.inst("ear", G.sphere(6, 4), np.repeat(np.eye(3)[None], nn, 0), tip, 0.009, jit(R, PAL["straw"], nn, 0.1))
            return
        bud = R.uniform(size=nn) < 0.25
        fl = ~bud
        up = G.unit(np.stack([R.normal(0, 0.35, fl.sum()), R.normal(0, 0.35, fl.sum()) - 0.15, np.ones(fl.sum())], 1))
        M = G.frames(np.cross(up, np.array([0.3, 1, 0.0])), up=up)
        B.inst("petal", flower_template(5), M, tip[fl], R.uniform(0.024, 0.03, fl.sum())[:, None] * np.ones(3),
               jit(R, PAL["flax_flower"], fl.sum(), 0.12))
        B.inst("ear", G.sphere(6, 4), np.repeat(np.eye(3)[None], fl.sum(), 0), tip[fl] + up * 0.003, 0.004,
               jit(R, PAL["flax_eye"], fl.sum(), 0.05))
        B.inst("leaf", G.sphere(6, 4, squash=1.6), np.repeat(np.eye(3)[None], bud.sum(), 0), tip[bud], 0.006,
               jit(R, PAL["flax_stem"] * 1.1, bud.sum(), 0.1))

    # ---------------------------------------------------------------------------------------------------- jute --
    def jute(self):
        B, R = self.B, self.rng(30)
        us, vs = [], []
        for a in range(self.cu):
            for j, v in enumerate(self.rows()):
                r = self.rng(31, a, j % 3)
                k = 10
                us.append(a + (np.arange(k) + r.uniform(0.15, 0.85, k)) / k)
                vs.append(v + r.normal(0, 0.03, k))
        u, v = np.concatenate(us), np.concatenate(vs)
        n = len(u)
        z0 = self.gz(u, v) - 0.01
        H = R.uniform(1.5, 1.85, n)
        lean = R.normal(0, 0.03, (n, 2))
        K = 9
        t = np.linspace(0, 1, K)[None, :, None]
        base = np.stack([u, v, z0], 1)[:, None, :]
        P = base + np.stack([lean[:, 0], lean[:, 1], H], 1)[:, None, :] * np.concatenate([t ** 2, t ** 2, t], -1)
        col = PAL["jute_red"][None, None, :] + (PAL["jute_stem"] - PAL["jute_red"])[None, None, :] * np.clip(t * 1.6, 0, 1)
        B.tubes("stem", P, 0.009 * (1 - 0.55 * t[..., 0]), col * jit(R, np.ones(3), n, 0.08)[:, None, :], sides=5)
        # long serrated leaves on short stalks up the upper two thirds, a crowded tuft at the top
        m = 16
        idx = np.repeat(np.arange(n), m)
        tt = np.tile(np.linspace(0.35, 1.0, m) ** 0.8, n)
        pos = base[idx, 0] + np.stack([lean[idx, 0] * tt ** 2, lean[idx, 1] * tt ** 2, H[idx] * tt], 1)
        a = np.tile(np.arange(m) * 2.4, n) + R.uniform(0, 6.3, n * m)
        f = np.stack([np.cos(a), np.sin(a), 0.15 + 0.6 * tt], 1)
        size = (0.27 - 0.1 * tt) * R.uniform(0.8, 1.15, n * m)
        B.inst("leaf", G.leaf("lance", 8, 5, droop=0.35, fold=0.1, serr=0.12), G.frames(f), pos,
               np.stack([size, size * 1.7, size], 1), jit(R, PAL["jute_leaf"], n * m, 0.14))

    # ------------------------------------------------------------------------------------------------- tomatoes --
    def tomatoes(self):
        B, R = self.B, self.rng(40)
        self.mulch(0.33)
        leaflet = G.leaf("ovate", 6, 5, droop=0.2, fold=0.18, serr=0.1)
        for a in range(self.cu):
            for j, v in enumerate(self.rows()):
                for s in range(2):
                    r = self.rng(41, a, j, s)
                    u = a + 0.25 + 0.5 * s + r.uniform(-0.03, 0.03)
                    z0 = float(self.gz(u, v))
                    # the stake, a split cane a little out of true, tied at three heights
                    st = np.array([u + 0.035, v + 0.03, z0 - 0.05])
                    stt = st + np.array([r.normal(0, 0.012), r.normal(0, 0.012), 1.32])
                    B.tubes("wood", np.linspace(st, stt, 4)[None], np.array([0.013, 0.013, 0.012, 0.011])[None],
                            jit(r, PAL["stake"], 1, 0.1), sides=4)
                    # the main stem spiralling loosely up the stake
                    K = 18
                    tt = np.linspace(0, 1, K)
                    stem = np.stack([u + 0.02 * np.cos(tt * 9), v + 0.02 * np.sin(tt * 9), z0 + 1.18 * tt], 1)
                    B.tubes("stem", stem[None], (0.011 - 0.006 * tt)[None], PAL["leaf"] * 0.75, sides=5)
                    for tz in (0.3, 0.65, 1.0):
                        c = stem[int(tz / 1.18 * (K - 1))]
                        ring = np.array([[c[0] + 0.03 * np.cos(q), c[1] + 0.025 * np.sin(q), c[2] + 0.004 * np.sin(2 * q)] for q in np.linspace(0, 6.3, 9)])
                        B.tubes("twine", ring[None], 0.004, PAL["twine"], sides=3)
                    # compound leaves: a stalk with 7 leaflets, 18 of them round and up the plant
                    for k in range(18):
                        ti = 0.08 + 0.88 * k / 18
                        p0 = stem[int(ti * (K - 1))]
                        ang = k * 2.4 + r.uniform(-0.4, 0.4)
                        L = (0.26 - 0.1 * ti) * r.uniform(0.8, 1.15)
                        d = np.array([np.cos(ang), np.sin(ang), 0.25])
                        pts = np.array([p0 + d * L * q + np.array([0, 0, -0.12 * L * q * q]) for q in np.linspace(0, 1, 5)])
                        B.tubes("stem", pts[None], 0.004, PAL["leaf"] * 0.8, sides=3)
                        qs = np.array([0.3, 0.3, 0.6, 0.6, 0.85, 0.85, 1.0])
                        sd = np.array([1, -1, 1, -1, 1, -1, 0.0])
                        side = np.cross(d, [0, 0, 1.0])
                        side /= np.linalg.norm(side) + 1e-9
                        pos = np.array([pts[int(q * 4)] for q in qs])
                        f = d[None, :] * 0.6 + side[None, :] * sd[:, None] + np.array([0, 0, 0.15])
                        f[-1] = d + np.array([0, 0, -0.1])
                        sz = L * np.array([0.42, 0.42, 0.48, 0.48, 0.42, 0.42, 0.5]) * r.uniform(0.9, 1.1, 7)
                        B.inst("leaf", leaflet, G.frames(f), pos, np.stack([sz, sz * 0.9, sz], 1),
                               jit(r, PAL["leaf"] * (0.85 + 0.3 * ti), 7, 0.1))
                    # trusses of fruit hanging out of the foliage
                    for k in range(5):
                        ti = r.uniform(0.25, 0.72)
                        p0 = stem[int(ti * (K - 1))]
                        ang = r.uniform(0, 6.3)
                        hang = p0 + np.array([np.cos(ang) * 0.1, np.sin(ang) * 0.1, -0.03])
                        B.tubes("stem", np.array([[p0, hang]]), 0.003, PAL["leaf"] * 0.7, sides=3)
                        nf = r.integers(3, 6)
                        fp = hang[None, :] + np.stack([r.normal(0, 0.03, nf) + np.cos(ang) * 0.03 * np.arange(nf),
                                                       r.normal(0, 0.03, nf) + np.sin(ang) * 0.03 * np.arange(nf),
                                                       -0.04 - 0.035 * np.arange(nf) + r.normal(0, 0.01, nf)], 1)
                        ripe = r.uniform(size=nf)
                        cols = np.where((ripe < 0.65)[:, None], PAL["tomato"], np.where((ripe < 0.85)[:, None], PAL["tomato_or"], PAL["tomato_green"]))
                        rad = r.uniform(0.03, 0.038, nf)
                        M = G.rot_z(r.uniform(0, 6.3, nf))
                        B.inst("fruit", G.sphere(12, 8, squash=0.85, dimple=0.12), M, fp, np.stack([rad, rad, rad], 1), cols * jit(r, np.ones(3), nf, 0.06))
                        B.inst("leaf", G.star(5, 0.3, 0.3), M, fp + np.array([0, 0, 1.0]) * rad[:, None] * 0.75, (rad * 0.7)[:, None] * np.ones(3),
                               jit(r, PAL["calyx"], nf, 0.1))

    def mulch(self, band):
        """Straw laid along the row, under the plants."""
        R = self.rng(42)
        n = int(900 * self.cu * self.cv * band)
        u = R.uniform(0, self.cu, n)
        v = np.array(self.rows())[R.integers(0, len(self.rows()), n)] + R.normal(0, band * 0.45, n)
        a = R.uniform(0, 6.3, n)
        f = np.stack([np.cos(a), np.sin(a), R.uniform(-0.05, 0.12, n)], 1)
        T = np.stack([u, v, self.gz(u, v) + R.uniform(0.0, 0.012, n)], 1)
        self.B.inst("straw", G.leaf("narrow", 4, 3, droop=0.0, fold=0.3), G.frames(f), T,
                    np.stack([R.uniform(0.06, 0.13, n), np.full(n, 0.04), np.full(n, 0.05)], 1), jit(R, PAL["straw"], n, 0.18))

    # ------------------------------------------------------------------------------------------------- potatoes --
    def potatoes(self):
        B = self.B
        leaflet = G.leaf("ovate", 6, 5, droop=0.15, fold=0.15)
        for a in range(self.cu):
            for j, v in enumerate(self.rows()):
                for s in range(3):
                    r = self.rng(51, a, j, s)
                    u = a + (s + 0.5) / 3 + r.uniform(-0.04, 0.04)
                    z0 = float(self.gz(u, v))
                    nst = 9
                    for k in range(nst):
                        ang = k * 2.4 + r.uniform(-0.3, 0.3)
                        out = r.uniform(0.08, 0.2)
                        h = r.uniform(0.22, 0.4)
                        tip = np.array([u + np.cos(ang) * out, v + np.sin(ang) * out, z0 + h])
                        pts = np.array([[u, v, z0 - 0.01], [u + np.cos(ang) * out * 0.3, v + np.sin(ang) * out * 0.3, z0 + h * 0.5], tip])
                        B.tubes("stem", pts[None], np.array([0.008, 0.006, 0.004])[None], PAL["potato_leaf"] * 0.7, sides=4)
                        # compound leaves along the stem
                        for q in (0.45, 0.7, 0.95):
                            p0 = pts[1] + (tip - pts[1]) * q if q > 0.5 else pts[0] + (pts[1] - pts[0]) * (q * 2)
                            la = ang + r.uniform(-1.2, 1.2)
                            d = np.array([np.cos(la), np.sin(la), 0.15])
                            L = r.uniform(0.15, 0.21)
                            side = np.cross(d, [0, 0, 1.0])
                            side /= np.linalg.norm(side) + 1e-9
                            qs = np.array([0.35, 0.35, 0.7, 0.7, 1.0])
                            sd = np.array([1, -1, 1, -1, 0.0])
                            pos = p0[None, :] + d[None, :] * L * qs[:, None]
                            f = d[None, :] * 0.5 + side[None, :] * sd[:, None] + np.array([0, 0, 0.2])
                            f[-1] = d
                            sz = L * np.array([0.5, 0.5, 0.55, 0.55, 0.6]) * r.uniform(0.9, 1.1, 5)
                            B.inst("leaf", leaflet, G.frames(f), pos, np.stack([sz, sz * 0.85, sz], 1),
                                   jit(r, PAL["potato_leaf"], 5, 0.12))
                    # flower clusters held above the leaves
                    for k in range(r.integers(3, 6)):
                        ang = r.uniform(0, 6.3)
                        rr = r.uniform(0, 0.13)
                        c = np.array([u + np.cos(ang) * rr, v + np.sin(ang) * rr, z0 + r.uniform(0.4, 0.47)])
                        B.tubes("stem", np.array([[c - np.array([0, 0, 0.1]), c]]), 0.002, PAL["potato_leaf"], sides=3)
                        nf = 4
                        fp = c[None, :] + np.stack([r.normal(0, 0.02, nf), r.normal(0, 0.02, nf), r.normal(0, 0.008, nf)], 1)
                        up = G.unit(np.stack([r.normal(0, 0.4, nf), r.normal(0, 0.4, nf), np.ones(nf)], 1))
                        M = G.frames(np.cross(up, np.array([0.3, 1.0, 0])), up=up)
                        B.inst("petal", flower_template(5, pointed=True), M, fp, np.full((nf, 3), 0.016), jit(r, PAL["potato_flower"], nf, 0.04))
                        B.inst("fruit", G.sphere(6, 4, squash=1.4), np.repeat(np.eye(3)[None], nf, 0), fp + up * 0.004, 0.0045,
                               jit(r, PAL["potato_eye"], nf, 0.05))
                    if r.uniform() < 0.55:   # a tuber showing on the ridge's side
                        side = r.choice([-1, 1])
                        tp = np.array([u + r.uniform(-0.12, 0.12), v + side * 0.24, 0])
                        tp[2] = float(self.gz(tp[0], tp[1])) - 0.004
                        B.inst("soil", G.rock(seed=4), G.rot_z(np.array([r.uniform(0, 6)])), tp[None], np.array([[0.04, 0.03, 0.03]]),
                               PAL["tuber"][None])

    # ----------------------------------------------------------------------------------------------------- cotton --
    def cotton(self):
        B = self.B
        leaf = G.lobed(5, depth=0.35, droop=0.1, cup=0.1)
        for a in range(self.cu):
            for j, v in enumerate(self.rows()):
                for s in range(3):
                    r = self.rng(61, a, j, s)
                    u = a + (s + 0.5) / 3 + r.uniform(-0.04, 0.04)
                    z0 = float(self.gz(u, v))
                    H = r.uniform(0.85, 1.0)
                    top = np.array([u + r.normal(0, 0.02), v + r.normal(0, 0.02), z0 + H])
                    main = np.linspace([u, v, z0 - 0.01], top, 6)
                    main[:, :2] += r.normal(0, 0.008, (6, 2))
                    B.tubes("wood", main[None], np.linspace(0.013, 0.004, 6)[None], PAL["cotton_stem"], sides=5)
                    bolls, leaves = [], []
                    for k in range(10):
                        ti = 0.22 + 0.72 * k / 10
                        p0 = main[0] + (top - main[0]) * ti
                        ang = k * 2.4 + r.uniform(-0.3, 0.3)
                        L = 0.27 * (1.1 - ti) + 0.05
                        e = p0 + np.array([np.cos(ang) * L, np.sin(ang) * L, 0.1 + 0.06 * (1 - ti)])
                        mid = (p0 + e) / 2 + np.array([0, 0, 0.03])
                        B.tubes("wood", np.array([[p0, mid, e]]), np.array([[0.006, 0.0045, 0.003]]), PAL["cotton_stem"] * 1.1, sides=4)
                        bolls += [mid + (e - mid) * 0.3, e]
                        leaves.append((mid, ang))
                    bolls.append(top)
                    # few leaves left at picking time, some turned red
                    for (p, ang) in leaves:
                        for _lv in range(2):
                            d = np.array([np.cos(ang + r.uniform(-0.8, 0.8)), np.sin(ang + r.uniform(-0.8, 0.8)), 0.25])
                            col = PAL["cotton_leaf"] if r.uniform() < 0.85 else PAL["cotton_red"]
                            sz = r.uniform(0.15, 0.2)
                            B.inst("leaf", leaf, G.frames(d[None]), p[None], np.array([[sz, sz, sz]]), jit(r, col, 1, 0.1))
                    bolls = np.array(bolls)
                    nb = len(bolls)
                    # open boll: a dry brown star of bracts, four fluffy locks bulging out of it
                    up = G.unit(np.stack([r.normal(0, 0.4, nb), r.normal(0, 0.4, nb), np.ones(nb)], 1))
                    M = G.frames(np.cross(up, np.array([0.3, 1.0, 0])), up=up)
                    B.inst("leaf_dry", G.star(5, 0.45, 0.45), M, bolls, np.full((nb, 3), 0.03), jit(r, PAL["bract"], nb, 0.12))
                    for q in range(4):
                        ang = q * np.pi / 2 + 0.4
                        off = np.einsum("nij,j->ni", M, np.array([np.cos(ang) * 0.013, np.sin(ang) * 0.013, 0.014]))
                        rad = r.uniform(0.014, 0.019, nb)
                        B.inst("cotton", G.sphere(8, 6), np.repeat(np.eye(3)[None], nb, 0), bolls + off,
                               np.stack([rad, rad, rad * 1.1], 1), jit(r, PAL["boll"], nb, 0.03))

    # --------------------------------------------------------------------------------------------- orchard trees --
    def trees(self, kind):
        B = self.B
        pu, pv = self.spec["per_u"], self.spec["per_v"]
        cfg = {
            "apple": dict(trunk=0.75, r0=0.085, limbs=6, spread=1.0, rise=0.8, leaf="ovate", lsz=0.1, nleaf=40,
                          lcol=PAL["apple_leaf"], fruit=PAL["apple"], fr=0.048, nfr=110),
            "peach": dict(trunk=0.55, r0=0.07, limbs=5, spread=1.0, rise=0.75, leaf="lance", lsz=0.14, nleaf=55, reach=0.95,
                          lcol=PAL["peach_leaf"], fruit=PAL["peach"], fr=0.05, nfr=80),
            "mulberry": dict(trunk=0.45, r0=0.085, limbs=7, spread=0.9, rise=1.0, leaf="heart", lsz=0.115, nleaf=42,
                             lcol=PAL["mul_leaf"], fruit=PAL["mulberry"], fr=0.02, nfr=320),
        }[kind]
        for a in range(self.cu):
            for b in range(self.cv):
                if a % pu != pu // 2 or b % pv != pv // 2:
                    continue
                r = self.rng(70, a // pu, b // pv)
                x, y = a + 0.5, b + 0.5
                self.tree(r, np.array([x, y, float(self.gz(x, y))]), kind, cfg)

    def tree(self, r, base, kind, c):
        B = self.B
        # mulch ring and a few fallen leaves
        n = 260
        ang, rad = r.uniform(0, 6.3, n), 0.5 * np.sqrt(r.uniform(0, 1, n))
        T = np.stack([base[0] + np.cos(ang) * rad, base[1] + np.sin(ang) * rad, base[2] + r.uniform(0, 0.012, n)], 1)
        f = np.stack([np.cos(a2 := r.uniform(0, 6.3, n)), np.sin(a2), r.uniform(-0.05, 0.1, n)], 1)
        B.inst("straw", G.leaf("narrow", 4, 3, droop=0.0, fold=0.3), G.frames(f), T,
               np.stack([r.uniform(0.05, 0.1, n), np.full(n, 0.05), np.full(n, 0.05)], 1), jit(r, PAL["straw_dk"], n, 0.2))
        # trunk with a root flare
        K = 7
        tt = np.linspace(0, 1, K)
        fork = base + np.array([r.normal(0, 0.03), r.normal(0, 0.03), c["trunk"]])
        trunk = base[None, :] + (fork - base)[None, :] * tt[:, None] + np.stack([0.03 * np.sin(tt * 3), -0.02 * np.sin(tt * 2), 0 * tt], 1)
        trunk[0, 2] -= 0.04
        rr = c["r0"] * (1.0 + 0.6 * np.exp(-tt * 10)) * (1 - 0.25 * tt)
        B.tubes("bark", trunk[None], rr[None], PAL["bark"], sides=9)
        tips = []

        def branch(p0, d, L, r0, depth):
            KK = 6
            s = np.linspace(0, 1, KK)
            bend = np.array([0, 0, 0.18 if kind != "peach" else 0.08]) * L
            wob = r.normal(0, 0.05 * L, (KK, 3)) * s[:, None]
            pts = p0[None, :] + d[None, :] * L * s[:, None] + bend[None, :] * np.sin(np.pi * s * 0.8)[:, None] + wob
            B.tubes("bark", pts[None], (r0 * (1 - 0.65 * s))[None], PAL["bark"] * (1.05 if depth else 1.0), sides=7 if depth == 0 else 5)
            if depth >= 2:
                tips.append(pts[-1])
                tips.append(pts[-3])
                return
            nk = 4 if depth == 0 else 3
            for k in range(nk):
                q = 0.35 + 0.6 * (k + r.uniform(0, 0.7)) / nk
                p = pts[int(q * (KK - 1))]
                dd = G.unit(d + r.normal(0, 0.55, 3) + np.array([0, 0, 0.35]))
                branch(p, dd, L * r.uniform(0.5, 0.66), r0 * 0.5, depth + 1)
            tips.append(pts[-1])

        for k in range(c["limbs"]):
            ang = 2 * np.pi * k / c["limbs"] + r.uniform(-0.3, 0.3)
            d = G.unit(np.array([np.cos(ang) * c["spread"], np.sin(ang) * c["spread"], c["rise"]]))
            branch(fork, d, r.uniform(1.05, 1.3) * c.get("reach", 1.0), c["r0"] * 0.62, 0)
        tips = np.array(tips)
        # leaves in clusters round every twig end
        nl = c["nleaf"]
        idx = np.repeat(np.arange(len(tips)), nl)
        N = len(idx)
        off = r.normal(0, 1, (N, 3))
        off = G.unit(off) * (r.uniform(0, 1, (N, 1)) ** 0.6) * np.array([0.27, 0.27, 0.21])
        pos = tips[idx] + off
        ctr = tips.mean(0)
        outw = G.unit(pos - ctr + np.array([0, 0, 0.2]))
        f = G.unit(outw * 0.7 + r.normal(0, 0.6, (N, 3)) + np.array([0, 0, -0.1]))
        up = G.unit(np.array([0, 0, 1.0]) + r.normal(0, 0.45, (N, 3)) + outw * 0.3)
        if c["leaf"] == "lance":
            tpl = G.leaf("lance", 8, 5, droop=0.3, fold=0.18, curl=0.05)
        elif c["leaf"] == "heart":
            tpl = G.leaf("heart", 7, 5, droop=0.18, fold=0.1, serr=0.08)
        else:
            tpl = G.leaf("ovate", 7, 5, droop=0.2, fold=0.15, serr=0.05)
        sz = c["lsz"] * r.uniform(0.8, 1.15, N)
        # light-facing outer leaves a little yellower, inner ones deeper
        dist = np.linalg.norm((pos - ctr) / np.array([1, 1, 0.8]), axis=1)
        k = np.clip(dist / (dist.max() + 1e-6), 0, 1)[:, None]
        col = jit(r, c["lcol"], N, 0.16) * (0.8 + 0.35 * k) * np.array([1.0, 1.0, 0.92 + 0.08 * 0])
        B.inst("leaf", tpl, G.frames(f, up=up), pos, np.stack([sz, sz, sz], 1), col)
        # fruit, hanging on short stalks from the outer twigs
        nf = c["nfr"]
        pick = r.integers(0, len(tips), nf)
        fo = G.unit(tips[pick] - ctr + r.normal(0, 0.5, (nf, 3)) * np.array([1, 1, 0.3]))
        fp = tips[pick] + fo * r.uniform(0.04, 0.16, (nf, 1)) * (1.6 if kind == "mulberry" else 1.0) + np.array([0, 0, -0.06])
        if kind == "apple":
            cols = np.where((r.uniform(size=nf) < 0.82)[:, None], c["fruit"], PAL["apple_yel"])
            tpl = G.sphere(12, 9, squash=0.9, dimple=0.18, blush=np.array([1.15, 0.9, 0.85]))
            rad = c["fr"] * r.uniform(0.85, 1.1, nf)
            B.inst("fruit", tpl, G.rot_z(r.uniform(0, 6.3, nf)), fp, np.stack([rad, rad, rad], 1), cols * jit(r, np.ones(3), nf, 0.06))
        elif kind == "peach":
            tpl = G.sphere(12, 9, squash=0.95, dimple=0.12, blush=PAL["peach_red"] / PAL["peach"])
            rad = c["fr"] * r.uniform(0.85, 1.1, nf)
            B.inst("peach", tpl, G.rot_z(r.uniform(0, 6.3, nf)), fp, np.stack([rad, rad, rad], 1), jit(r, c["fruit"], nf, 0.06))
        else:
            ripe = r.uniform(size=nf)
            cols = np.where((ripe < 0.6)[:, None], PAL["mulberry"], np.where((ripe < 0.85)[:, None], PAL["mulberry_red"], PAL["mulberry_pale"]))
            rad = c["fr"] * r.uniform(0.85, 1.1, nf)
            tpl = G.sphere(8, 7, squash=1.7)
            B.inst("berry", tpl, G.rot_z(r.uniform(0, 6.3, nf)), fp, np.stack([rad, rad, rad], 1), cols * jit(r, np.ones(3), nf, 0.05))
        B.tubes("stem", np.stack([fp + np.array([0, 0, c["fr"] * 0.8]), fp + np.array([0, 0, c["fr"] * 1.6])], 1), 0.003,
                PAL["bark"], sides=3)
        if kind != "mulberry":   # windfalls
            n2 = 6
            ang, rad2 = r.uniform(0, 6.3, n2), r.uniform(0.25, 0.75, n2)
            wx, wy = base[0] + np.cos(ang) * rad2, base[1] + np.sin(ang) * rad2
            wp = np.stack([wx, wy, self.gz(wx, wy) + c["fr"] * 0.75], 1)
            rr2 = np.full((n2, 3), c["fr"])
            if kind == "apple":
                B.inst("fruit", G.sphere(12, 9, squash=0.9, dimple=0.18), G.rot_z(ang), wp, rr2, jit(r, PAL["apple"] * 0.8, n2, 0.1))
            else:
                B.inst("peach", G.sphere(12, 9, squash=0.95, dimple=0.12), G.rot_z(ang), wp, rr2, jit(r, PAL["peach"] * 0.85, n2, 0.1))

    # ------------------------------------------------------------------------------------------------------- hops --
    def hops(self):
        B, H = self.B, 3.25
        leaf = G.lobed(3, depth=0.5, droop=0.2, cup=0.1, spread=1.0)
        cone = cone_template()
        for j, v in enumerate(self.rows()):
            poles = list(range(0, self.cu + 1, 3))
            for a in poles:
                r = self.rng(81, a % 3, j)
                z0 = float(self.gz(a, v))
                p = np.linspace([a, v, z0 - 0.08], [a + r.normal(0, 0.015), v + r.normal(0, 0.01), H], 6)
                B.tubes("wood", p[None], np.linspace(0.045, 0.034, 6)[None], PAL["pole"], sides=8)
            for a0, a1 in zip(poles[:-1], poles[1:]):
                s = np.linspace(0, 1, 24)
                w = np.stack([a0 + (a1 - a0) * s, np.full(24, v), H - 0.03 - 0.06 * np.sin(np.pi * s)], 1)
                B.tubes("wire", w[None], 0.0035, PAL["wire"], sides=4)
            for a in range(self.cu):
                for side in (-1, 1):
                    r = self.rng(82, a % 3, j, side)
                    u = a + 0.5
                    z0 = float(self.gz(u, v))
                    bot = np.array([u, v, z0])
                    top = np.array([u + side * 0.24, v + side * 0.05, H - 0.07 - 0.05])
                    B.tubes("twine", np.stack([bot, top])[None], 0.0025, PAL["twine"], sides=3)
                    K = 90
                    s = np.linspace(0, 0.96, K)
                    ax = bot[None, :] + (top - bot)[None, :] * s[:, None]
                    perp1 = G.unit(np.cross(top - bot, [1.0, 0, 0]))
                    perp2 = G.unit(np.cross(top - bot, perp1))
                    ang = s * 30 + side
                    bine = ax + 0.012 * (np.cos(ang)[:, None] * perp1 + np.sin(ang)[:, None] * perp2)
                    B.tubes("stem", bine[None], 0.0055, PAL["hop_bine"], sides=4)
                    # opposite pairs of leaves; side arms with cones in the upper two thirds; bare at the foot
                    for k in range(40):
                        q = 0.12 + 0.86 * k / 40
                        p = bine[int(q * (K - 1))]
                        for pair in (0, np.pi):
                            la = k * 1.3 + pair + r.uniform(-0.3, 0.3)
                            d = np.array([np.cos(la), np.sin(la), 0.25])
                            sz = r.uniform(0.24, 0.3) * (0.75 + 0.35 * q)
                            B.inst("leaf", leaf, G.frames(d[None]), p[None], np.array([[sz, sz, sz]]), jit(r, PAL["hop_leaf"], 1, 0.12))
                        if q > 0.35 and r.uniform() < 0.8:
                            la = k * 1.3 + 1.57
                            d = np.array([np.cos(la), np.sin(la), -0.2])
                            arm_end = p + d * 0.16
                            B.tubes("stem", np.array([[p, arm_end]]), 0.003, PAL["hop_bine"], sides=3)
                            nc = r.integers(3, 7)
                            cp = arm_end[None, :] + np.stack([r.normal(0, 0.025, nc), r.normal(0, 0.025, nc), -0.03 - r.uniform(0, 0.07, nc)], 1)
                            M = G.frames(np.tile(np.array([[0, 0, -1.0]]), (nc, 1)) + r.normal(0, 0.15, (nc, 3)))
                            B.inst("cone", cone, M, cp, np.full((nc, 3), 0.07), jit(r, PAL["hop_cone"], nc, 0.08))

    # ----------------------------------------------------------------------------------------------------- grapes --
    def grapes(self):
        B = self.B
        wires = (0.75, 1.1, 1.45)
        leaf = G.lobed(5, depth=0.3, droop=0.18, cup=0.14)
        for j, v in enumerate(self.rows()):
            posts = list(range(0, self.cu + 1, 2))
            for a in posts:
                z0 = float(self.gz(a, v))
                B.tubes("wood", np.linspace([a, v, z0 - 0.06], [a, v, z0 + 1.6], 4)[None], 0.033, PAL["post"], sides=6)
            for wz in wires:
                s = np.linspace(0, 1, 40)
                w = np.stack([posts[0] + (posts[-1] - posts[0]) * s, np.full(40, v), wz - 0.012 * np.sin(np.pi * s * len(posts))], 1)
                B.tubes("wire", w[None], 0.003, PAL["wire"], sides=4)
            for a in range(self.cu):
                r = self.rng(91, a % 2, j)
                u = a + 0.5
                z0 = float(self.gz(u, v))
                # gnarled old trunk up to the low wire, then a cordon each way along it
                K = 8
                tt = np.linspace(0, 1, K)
                trunk = np.stack([u + 0.03 * np.sin(tt * 5), v + 0.025 * np.cos(tt * 4), z0 - 0.03 + (wires[0] - z0 + 0.03) * tt], 1)
                B.tubes("bark", trunk[None], (0.04 - 0.012 * tt)[None], PAL["vine"], sides=7)
                for sd in (-1, 1):
                    cs = np.linspace(0, 1, 8)
                    cord = np.stack([u + sd * 0.5 * cs, v + 0.01 * np.sin(cs * 7), wires[0] + 0.01 + 0.015 * np.sin(cs * 9)], 1)
                    B.tubes("bark", cord[None], (0.026 - 0.012 * cs)[None], PAL["vine"], sides=6)
                    # shoots: up through the wires, arching over at the top
                    for k in range(4):
                        s0 = cord[1 + 2 * k if 1 + 2 * k < 8 else 7]
                        hgt = r.uniform(0.75, 0.95)
                        sh = np.stack([s0 + np.array([r.normal(0, 0.02), r.normal(0, 0.03), hgt * q]) for q in np.linspace(0, 1, 6)])
                        sh[-2:] += np.array([sd * 0.05, r.normal(0, 0.06), -0.05])
                        B.tubes("stem", sh[None], np.linspace(0.008, 0.004, 6)[None], PAL["vine"] * 1.2, sides=4)
                        # leaves on both sides of the shoot: a dense curtain
                        for q in np.linspace(0.3, 1.0, 6):
                            p = sh[int(q * 5)]
                            for pair in (-1, 1):
                                d = np.array([r.normal(0, 0.6), pair * 1.0, r.uniform(0.0, 0.5)])
                                sz = r.uniform(0.21, 0.26)
                                B.inst("leaf", leaf, G.frames(d[None]), (p + np.array([0, pair * 0.02, 0]))[None], np.array([[sz, sz, sz]]),
                                       jit(r, PAL["grape_leaf"], 1, 0.14))
                # bunches hanging below the cordon, out of the leaves
                for k in range(4):
                    uu = u + r.uniform(-0.42, 0.42)
                    sd = r.choice([-1, 1])
                    top = np.array([uu, v + sd * 0.13, wires[0] - 0.07])
                    B.tubes("stem", np.array([[top + np.array([0, -sd * 0.1, 0.09]), top]]), 0.003, PAL["vine"], sides=3)
                    nb = 60
                    t = np.sqrt(np.linspace(0, 1, nb))
                    rr = (0.05 * (1 - t) + 0.012) * np.sqrt(r.uniform(0.2, 1, nb))
                    ang = r.uniform(0, 6.3, nb)
                    bp = top[None, :] + np.stack([np.cos(ang) * rr, np.sin(ang) * rr, -0.2 * t - 0.012], 1)
                    rad = r.uniform(0.0105, 0.0125, nb)
                    col = PAL["grape"] if r.uniform() < 0.8 else PAL["grape_red"]
                    B.inst("berry_bloom", G.sphere(8, 6), np.repeat(np.eye(3)[None], nb, 0), bp, np.stack([rad, rad, rad * 1.1], 1),
                           jit(r, col, nb, 0.08))

    def build(self, lawn=0.7):
        self.ground(lawn)
        c = self.crop
        if c in ("wheat", "barley"):
            self.grain(c == "barley")
        elif c in ("apple", "peach", "mulberry"):
            self.trees(c)
        elif c != "field":
            getattr(self, c)()
        return self.B


# ---------------------------------------------------------------------------------------------- shared templates --
def ear_template(barley=False):
    """A grain ear along +x (length 1): spikelets in two alternating rows (barley: six-row, slimmer, looser)."""
    parts = []
    ns = 14 if not barley else 16
    for k in range(ns):
        q = 0.06 + 0.9 * k / ns
        side = 1 if k % 2 else -1
        w = 0.09 * np.sin(np.pi * (0.15 + 0.8 * q)) + 0.035
        t = G.sphere(6, 4)
        V = t.V * np.array([0.065, w * (0.55 if barley else 0.7), w * 0.85])
        V = V @ G.rot_axis(np.array([0, 0, 1.0]), side * (0.45 if barley else 0.35)).T
        V += np.array([q, side * w * 0.35, 0])
        parts.append(G.Tpl(V, t.Q, t.T, np.ones_like(V) * (0.9 + 0.1 * q)))
    return merge(parts)


def awn_template(barley=False):
    """Bristles off the spikelets (barley: long, swept back past the tip; wheat: short, only near the top)."""
    parts = []
    ns = 16 if barley else 8
    for k in range(ns):
        q = (0.1 + 0.85 * k / ns) if barley else (0.55 + 0.45 * k / ns)
        side = 1 if k % 2 else -1
        L = (1.4 if barley else 0.45) * (0.8 + 0.2 * q)
        p0 = np.array([q, side * 0.02, 0.0])
        d = G.unit(np.array([1.0, side * (0.18 if barley else 0.3), 0.08]))
        s = np.linspace(0, 1, 4)
        P = p0[None, :] + d[None, :] * L * s[:, None]
        V = np.concatenate([P + np.array([0, 0, 0.006]), P - np.array([0, 0, 0.006])])
        Q = [[i, i + 1, i + 5, i + 4] for i in range(3)]
        parts.append(G.Tpl(V, Q, None, np.ones_like(V)))
    return merge(parts)


def flower_template(n=5, pointed=False):
    """A flat open flower facing +z: n petals as bent quads round a small centre."""
    V, Q, C = [], [], []
    for k in range(n):
        a = 2 * np.pi * k / n
        d = np.array([np.cos(a), np.sin(a), 0.0])
        s = np.array([-np.sin(a), np.cos(a), 0.0])
        w0, w1 = 0.12, (0.3 if pointed else 0.42)
        pts = [d * 0.12 - s * w0, d * 0.12 + s * w0, d * 0.65 + s * w1 + np.array([0, 0, 0.12]),
               d * 0.65 - s * w1 + np.array([0, 0, 0.12]), d * (1.0 if not pointed else 1.08) + np.array([0, 0, 0.2])]
        o = len(V)
        V += pts
        Q += [[o, o + 1, o + 2, o + 3]]
        Q += [[o + 3, o + 2, o + 4, o + 4]]
        C += [[0.85] * 3, [0.85] * 3, [1.0] * 3, [1.0] * 3, [1.05] * 3]
    return G.Tpl(np.array(V), np.array(Q), None, np.array(C))


def cone_template():
    """A hop cone along +x (length 1): rings of overlapping papery bracts."""
    parts = []
    for k in range(7):
        q = 0.08 + 0.85 * k / 7
        w = 0.32 * np.sin(np.pi * (0.1 + 0.85 * q)) + 0.05
        for m in range(5):
            a = 2 * np.pi * m / 5 + k * 0.6
            t = G.leaf("ovate", 4, 3, droop=-0.1, fold=0.3)
            V = t.V * np.array([0.32, 0.55 * w / 0.62, 0.3])
            V = V @ G.rot_axis(np.array([0, 1.0, 0]), -0.5).T
            V = V @ G.rot_axis(np.array([1.0, 0, 0]), a).T
            V += np.array([q - 0.1, np.cos(a) * w * 0.45, np.sin(a) * w * 0.45])
            parts.append(G.Tpl(V, t.Q, None, np.ones_like(V) * (0.85 + 0.2 * q)))
    return merge(parts)


def merge(tpls):
    V, Q, T, C, o = [], [], [], [], 0
    for t in tpls:
        V.append(t.V)
        C.append(t.C)
        if len(t.Q):
            Q.append(t.Q + o)
        if len(t.T):
            T.append(t.T + o)
        o += len(t.V)
    return G.Tpl(np.concatenate(V), np.concatenate(Q) if Q else None, np.concatenate(T) if T else None, np.concatenate(C))
