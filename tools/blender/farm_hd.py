"""Farm field and crops, detailed 3D (Garrett 2026-12-20: the voxel draft looked low quality; "a very thorough redesign
of each ... aim for a much higher standard", the 2027 AAA mobile bar he is taking the hero and all game assets to).

Real geometry, built with farm_geo's vectorised batches and rendered smooth through the kit's Cycles rig
(farm_hd_render.py): every stem is a tube, every leaf a bent, folded blade with its own shape (lance, ovate, heart,
three- and five-lobed), grain ears are spikelets with awns, fruit are glossy balls with a blush, the ground is a
displaced mesh of furrows, clods, stones and straw. Leaves are translucent (sunlight through them), fruit waxy,
peach skin velvety, grapes with a dusty bloom.

Crops: field (tilled soil), wheat, barley, flax (in flower), jute, tomatoes (stakes, twine, straw mulch), potatoes
(earthed-up ridges, one bush a plant), cotton (one bush a plant), apple, peach (orchard trees, one to 3 x 3 cells),
hops (poles, top wire, twine in a V), grapes (posts, three wires, cordon-trained vines).

Units: 1 = one map cell (the hero is 1.9 tall). Rows run along x; a crop's pattern repeats on whole cells (per_u x
per_v), so any field size, up to the 100 x 100 farm, is a grid of the same tiles.

    Farm(crop, cu, cv, stage, single).build()  ->  farm_geo.Batches of the crop on cells [0, cu) x [0, cv)

Stages (owner 2026-12-20): young, maturing, mature (ready to harvest); fruit trees: sapling, grown without fruit,
grown with fruit. A single plant (single=True) is what one seed grows into, in the middle of its patch.
Mulberry was dropped from the list (owner 2026-12-20).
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
    apple_hd="#e41e18", apple_hd_yel="#f4c428", peach_hd="#ffa43a", peach_hd_red="#ec3c2a",
    pole="#8e7356", wire="#6e6e6c",
    hop_leaf="#3f7e2c", hop_cone="#bfe25e", hop_cone_hd="#e6f45a", hop_bine="#5a6e34",
    post="#8a7a66", vine="#6e5238", grape_leaf="#4c8a2e", grape="#5e2290", grape_red="#7e2272",
).items()}


def jit(R, col, n, amt=0.12):
    """n colours round col, each channel scaled together by +-amt with a little hue drift."""
    f = 1 + amt * R.uniform(-1, 1, (n, 1))
    h = 1 + 0.35 * amt * R.uniform(-1, 1, (n, 3))
    return np.asarray(col)[None, :] * f * h


class Farm:
    STAGES = ("young", "maturing", "mature")

    def __init__(self, crop, cu, cv, stage="mature", seed=3, single=False):
        """stage: young, maturing or mature (ready to harvest); fruit trees: young = a sapling, maturing = grown
        without fruit, mature = with fruit. single: one plant (one seed) in the middle of the patch."""
        self.crop, self.cu, self.cv, self.stage, self.seed, self.single = crop, cu, cv, stage, seed, single
        self.s = self.STAGES.index(stage)
        self.tile = False          # one plant filling one map tile (farm_plants.py): no field-edge thinning, no mulch
        self.soil = "field"        # field | desert_field: the tilled ground drawn under the plants
        self.desert = False
        self.spec = CROPS[crop]
        self.sp = 1.0 / self.spec["rows"]
        self.B = G.Batches()
        self.split = False         # fruit drawn into self.FR (its own sprite over the plant: farm_plants.py)
        self.FR = G.Batches()
        self.fruit_to = None       # where a builder puts fruit while it draws into a sub-batch (scaled with the plant)

    def fb(self, B):
        """The batch a builder's fruit goes in: the fruit sprite's when the plant is split, else the plant's own."""
        return self.fruit_to if (self.split and self.fruit_to is not None) else (self.FR if self.split else B)

    def grow_split(self, fn, x, y, z, scale):
        """Draw a plant into a sub-batch (its fruit into another) and scale both about its foot."""
        sub, subf = G.Batches(), G.Batches()
        self.fruit_to = subf
        fn(sub)
        self.fruit_to = None
        G.absorb(self.B, sub, scale, (x, y, z))
        G.absorb(self.FR, subf, scale, (x, y, z))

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
        lo_c, hi_c = (lin("#a77c4e"), lin("#dcb985")) if self.desert else (PAL["soil_wet"], PAL["soil_dry"])
        C = lo_c[None, None, :] + (hi_c - lo_c)[None, None, :] * (0.15 + 0.85 * t)[..., None]
        if self.desert:     # a dry crust: thin dark cracks across the ridges
            Xc, Yc = X * 9.0, Y * 9.0
            crack = np.abs(np.sin(Xc + 1.7 * np.sin(Yc * 0.9)) * np.sin(Yc + 1.3 * np.sin(Xc * 1.1)))
            C = C * (1 - 0.35 * (crack < 0.06)[..., None])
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
        if self.crop not in ("apple", "peach"):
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

    # ------------------------------------------------------------------------------------------------- planting --
    def spots(self, per_cell):
        """Plant positions: one in the middle for a single plant, else per_cell along every row of every cell."""
        if self.single:
            return [(self.cu / 2, self.cv / 2, 0, 0)]
        out = []
        for a in range(self.cu):
            for j, v in enumerate(self.rows()):
                for s in range(per_cell):
                    out.append((a + (s + 0.5) / per_cell, v, a, s))
        return out

    def grow(self, sub, x, y, z, scale):
        G.absorb(self.B, sub, scale, (x, y, z))

    # ---------------------------------------------------------------------------------------------- small grains --
    def grain(self, barley):
        B, R, st = self.B, self.rng(10), self.s
        if self.single:     # one seed: a clump of tillers from one crown, leaning outwards
            n = 9 if not barley else 8
            ang = np.arange(n) * 2 * np.pi / n + R.uniform(-0.3, 0.3, n)
            u = self.cu / 2 + 0.01 * np.cos(ang)
            v = self.cv / 2 + 0.01 * np.sin(ang)
            lean = 0.1 * np.stack([np.cos(ang), np.sin(ang)], 1) + R.normal(0, 0.02, (n, 2))
        else:
            per_row = 64
            us, vs = [], []
            for a in range(self.cu):
                for j, v in enumerate(self.rows()):
                    r = self.rng(11, a % self.spec["per_u"], j % 4)
                    us.append(a + (np.arange(per_row) + r.uniform(0.1, 0.9, per_row)) / per_row)
                    vs.append(v + r.normal(0, 0.035, per_row))
            u, v = np.concatenate(us), np.concatenate(vs)
            n = len(u)
            lean = R.normal(0, 0.045, (n, 2)) + np.array([0.02, -0.02])
        z0 = self.gz(u, v) - 0.01
        H = (0.8 if barley else 0.95) * R.uniform(0.86, 1.06, n) * (0.3, 0.85, 1.0)[st]
        if not self.single and not self.tile:     # edge plants a little shorter: the field reads as a crop, not a hedge
            e = np.clip(np.minimum.reduce([u, self.cu - u, v, self.cv - v]) / 0.3, 0, 1)
            H *= 0.82 + 0.18 * e
        if st < 2:
            lean = lean * 0.6
        K = 7
        t = np.linspace(0, 1, K)[None, :, None]
        base = np.stack([u, v, z0], 1)[:, None, :]
        top = np.stack([lean[:, 0], lean[:, 1], H], 1)[:, None, :]
        P = base + top * t * np.array([0.6, 0.6, 1]) + np.stack([lean[:, 0], lean[:, 1], np.zeros(n)], 1)[:, None, :] * 0.4 * t ** 2
        if st == 0:
            stem0, stem1, lcol = lin("#5e9436"), lin("#7cb048"), lin("#6aa83c")
        elif st == 1:
            stem0, stem1, lcol = lin("#6f9a3a"), lin("#a8b456"), lin("#86a446")
        elif barley:
            stem0, stem1, lcol = PAL["barley_stem"] * 0.75, PAL["barley_stem"], PAL["barley_stem"] * 0.9
        else:
            stem0, stem1, lcol = PAL["wheat_stem_dk"], PAL["wheat_stem"], PAL["wheat_leaf"]
        sc = jit(R, np.ones(3), n, 0.1)
        col = (stem0[None, None, :] + (stem1 - stem0)[None, None, :] * t) * sc[:, None, :]
        B.tubes("straw" if st == 2 else "stem", P, 0.0048 * (1 - 0.35 * t[..., 0]) * (0.8 if st == 0 else 1.0), col, sides=4)
        # leaves: young plants are mostly leaf, arching from the crown; ripe ones keep a few dry blades
        nleaf, p_leaf, t_lo, t_hi = ((4, 0.95, 0.02, 0.5), (3, 0.85, 0.1, 0.6), (2, 0.55, 0.15, 0.55))[st]
        for k in range(nleaf):
            m = R.uniform(size=n) < p_leaf
            idx = np.nonzero(m)[0]
            tt = R.uniform(t_lo, t_hi, len(idx))
            p0 = base[idx, 0] + (top[idx, 0]) * tt[:, None] * np.array([0.6, 0.6, 1])
            a = R.uniform(0, 6.3, len(idx))
            d = np.stack([np.cos(a), np.sin(a), np.zeros(len(idx))], 1)
            ln = R.uniform(0.16, 0.26, len(idx)) * (0.9 if st == 0 else 1.0)
            KK = 6
            s = np.linspace(0, 1, KK)[None, :, None]
            rise = (1.1, 0.75, 0.55)[st]
            Pl = p0[:, None, :] + d[:, None, :] * ln[:, None, None] * s + np.array([0, 0, 1.0]) * (ln[:, None, None] * (rise * s - 0.75 * s ** 2))
            W = (0.0085 if st < 2 else 0.0065) * np.sin(np.pi * np.clip(s[..., 0] * 0.9 + 0.08, 0, 1)) + 0.001
            side = np.cross(d, np.array([0, 0, 1.0]))
            B.ribbons("leaf" if st < 2 else "leaf_dry", Pl, np.broadcast_to(W, (len(idx), KK)), side, jit(R, lcol, len(idx), 0.15), fold=0.35)
        if st == 0:
            return
        ear_col = (PAL["barley_ear"] if barley else PAL["wheat_ear"]) if st == 2 else lin("#9cb852")
        awn_col = (PAL["barley_awn"] if barley else PAL["wheat_ear"] * 1.12) if st == 2 else lin("#b4c86a")
        tipd = G.unit(P[:, -1] - P[:, -3])
        if barley:
            droop = 0.55 if st == 2 else 0.1
            dn = G.unit(tipd * 0.45 + np.stack([lean[:, 0], lean[:, 1], np.zeros(n)], 1) * 6 + np.array([0, 0, -droop]))
            M = G.frames(dn, up=np.cross(dn, np.array([0, 0, 1.0])) + 1e-3)
            B.inst("ear", ear_template(barley=True), M, P[:, -1], 0.1 * R.uniform(0.85, 1.1, n)[:, None] * np.ones(3), jit(R, ear_col, n, 0.08))
            B.inst("awn", awn_template(barley=True), M, P[:, -1], 0.1 * np.ones((n, 3)), jit(R, awn_col, n, 0.06))
        else:
            M = G.frames(tipd, up=np.stack([-tipd[:, 1], tipd[:, 0], np.zeros(n)], 1) + 1e-3)
            B.inst("ear", ear_template(barley=False), M, P[:, -1] - tipd * 0.01, 0.11 * R.uniform(0.85, 1.1, n)[:, None] * np.ones(3), jit(R, ear_col, n, 0.08))
            B.inst("awn", awn_template(barley=False), M, P[:, -1] - tipd * 0.01, 0.11 * np.ones((n, 3)), jit(R, awn_col, n, 0.06))

    # ---------------------------------------------------------------------------------------------------- flax --
    def flax(self):
        B, R, st = self.B, self.rng(20), self.s
        if self.single:
            n = 5
            ang = np.arange(n) * 1.3
            u = self.cu / 2 + 0.008 * np.cos(ang)
            v = self.cv / 2 + 0.008 * np.sin(ang)
            lean = 0.05 * np.stack([np.cos(ang), np.sin(ang)], 1)
        else:
            us, vs = [], []
            for a in range(self.cu):
                for j, vv in enumerate(self.rows()):
                    r = self.rng(21, a, j % 5)
                    k = 50
                    us.append(a + (np.arange(k) + r.uniform(0.1, 0.9, k)) / k)
                    vs.append(vv + r.normal(0, 0.03, k))
            u, v = np.concatenate(us), np.concatenate(vs)
            n = len(u)
            lean = R.normal(0, 0.035, (n, 2))
        z0 = self.gz(u, v) - 0.01
        H = R.uniform(0.6, 0.78, n) * (0.35, 1.0, 1.0)[st]
        K = 7
        t = np.linspace(0, 1, K)[None, :, None]
        base = np.stack([u, v, z0], 1)[:, None, :]
        P = base + np.stack([lean[:, 0], lean[:, 1], H], 1)[:, None, :] * np.concatenate([t ** 2, t ** 2, t], -1)
        scol = PAL["flax_stem"] if st < 2 else lin("#b8924e")
        B.tubes("stem" if st < 2 else "straw", P, 0.0028, jit(R, scol, n, 0.1), sides=4)
        # narrow leaves all up the stem (dry and fewer when ripe)
        m = (12, 10, 5)[st]
        idx = np.repeat(np.arange(n), m)
        tt = np.tile(np.linspace(0.08, 0.85, m), n) + R.uniform(-0.03, 0.03, n * m)
        pos = base[idx, 0] + np.stack([lean[idx, 0] * tt ** 2, lean[idx, 1] * tt ** 2, H[idx] * tt], 1)
        a = R.uniform(0, 6.3, n * m)
        f = np.stack([np.cos(a), np.sin(a), np.full(n * m, 1.1)], 1)
        lc = PAL["flax_leaf"] if st < 2 else lin("#a8894c")
        B.inst("leaf" if st < 2 else "leaf_dry", G.leaf("narrow", 5, 3, droop=0.15, fold=0.2), G.frames(f), pos,
               np.stack([np.full(n * m, 0.07), np.full(n * m, 0.1), np.full(n * m, 0.07)], 1) * (1.1 - 0.5 * tt[:, None]),
               jit(R, lc, n * m, 0.12))
        if st == 0:
            return
        # the top branches into short stalks, each with a flower facing the sky (or, ripe, a round seed boll)
        top = P[:, -1]
        nb = R.integers(3, 6, n)
        idx = np.repeat(np.arange(n), nb)
        nn = len(idx)
        a = R.uniform(0, 6.3, nn)
        rr = R.uniform(0.02, 0.05, nn)
        tip = top[idx] + np.stack([np.cos(a) * rr, np.sin(a) * rr, R.uniform(0.03, 0.08, nn)], 1)
        Pb = np.stack([top[idx], (top[idx] + tip) / 2 + np.array([0, 0, 0.01]), tip], 1)
        B.tubes("stem" if st < 2 else "straw", Pb, 0.0018, jit(R, scol, nn, 0.1), sides=3)
        if st == 2:
            B.inst("ear", G.sphere(8, 6), np.repeat(np.eye(3)[None], nn, 0), tip, 0.011, jit(R, lin("#b08c4c"), nn, 0.1))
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
        B, R, st = self.B, self.rng(30), self.s
        if self.single:
            u, v = np.array([self.cu / 2]), np.array([self.cv / 2])
            lean = np.zeros((1, 2))
        else:
            us, vs = [], []
            for a in range(self.cu):
                for j, vv in enumerate(self.rows()):
                    r = self.rng(31, a, j % 3)
                    k = 10
                    us.append(a + (np.arange(k) + r.uniform(0.15, 0.85, k)) / k)
                    vs.append(vv + r.normal(0, 0.03, k))
            u, v = np.concatenate(us), np.concatenate(vs)
            lean = R.normal(0, 0.03, (len(u), 2))
        n = len(u)
        z0 = self.gz(u, v) - 0.01
        H = R.uniform(1.5, 1.85, n) * (0.32, 0.65, 1.0)[st]
        K = 9
        t = np.linspace(0, 1, K)[None, :, None]
        base = np.stack([u, v, z0], 1)[:, None, :]
        P = base + np.stack([lean[:, 0], lean[:, 1], H], 1)[:, None, :] * np.concatenate([t ** 2, t ** 2, t], -1)
        col = PAL["jute_red"][None, None, :] + (PAL["jute_stem"] - PAL["jute_red"])[None, None, :] * np.clip(t * 1.6, 0, 1)
        B.tubes("stem", P, 0.009 * (1 - 0.55 * t[..., 0]) * (0.6, 0.8, 1.0)[st], col * jit(R, np.ones(3), n, 0.08)[:, None, :], sides=5)
        # long serrated leaves on short stalks up the upper two thirds (all the way down while young)
        m = (10, 14, 16)[st]
        idx = np.repeat(np.arange(n), m)
        tt = np.tile(np.linspace((0.1, 0.25, 0.35)[st], 1.0, m) ** 0.8, n)
        pos = base[idx, 0] + np.stack([lean[idx, 0] * tt ** 2, lean[idx, 1] * tt ** 2, H[idx] * tt], 1)
        a = np.tile(np.arange(m) * 2.4, n) + R.uniform(0, 6.3, n * m)
        f = np.stack([np.cos(a), np.sin(a), 0.15 + 0.6 * tt], 1)
        size = (0.27 - 0.1 * tt) * R.uniform(0.8, 1.15, n * m) * (0.8, 0.95, 1.0)[st]
        B.inst("leaf", G.leaf("lance", 8, 5, droop=0.35, fold=0.1, serr=0.12), G.frames(f), pos,
               np.stack([size, size * 1.7, size], 1), jit(R, PAL["jute_leaf"], n * m, 0.14))
        if st == 2:     # ready to cut: small yellow flowers at the tops
            top = P[:, -1]
            nf = 5
            idx = np.repeat(np.arange(n), nf)
            fp = top[idx] + np.stack([R.normal(0, 0.03, n * nf), R.normal(0, 0.03, n * nf), R.uniform(-0.06, 0.02, n * nf)], 1)
            up = G.unit(np.stack([R.normal(0, 0.5, n * nf), R.normal(0, 0.5, n * nf), np.ones(n * nf)], 1))
            M = G.frames(np.cross(up, np.array([0.3, 1, 0.0])), up=up)
            B.inst("petal", flower_template(5), M, fp, np.full((n * nf, 3), 0.016), jit(R, lin("#f2cc3a"), n * nf, 0.08))

    # ------------------------------------------------------------------------------------------------- tomatoes --
    def tomatoes(self):
        if not self.tile:
            self.mulch(0.33)
        for (u, v, a, s) in self.spots(2):
            r = self.rng(41, a, s)
            u = u + (0 if self.single else r.uniform(-0.03, 0.03))
            z0 = float(self.gz(u, v))
            sc = (0.42, 0.78, 1.0)[self.s] * (1.22 if self.tile else 1.0)
            if self.split:
                sc = 1.22
            # the stake, a split cane a little out of true, as tall as the grown plant from the day it goes in
            st = np.array([u + 0.035, v + 0.03, z0 - 0.05])
            stt = st + np.array([r.normal(0, 0.012), r.normal(0, 0.012), 1.32])
            self.B.tubes("wood", np.linspace(st, stt, 4)[None], np.array([0.013, 0.013, 0.012, 0.011])[None],
                         jit(r, PAL["stake"], 1, 0.1), sides=4)
            for tz in ((0.3,), (0.3, 0.65), (0.3, 0.65, 1.0))[self.s]:
                c = np.array([u, v, z0 + 1.18 * tz * sc])
                ring = np.array([[c[0] + 0.018 + 0.032 * np.cos(q), c[1] + 0.015 + 0.028 * np.sin(q), c[2] + 0.004 * np.sin(2 * q)] for q in np.linspace(0, 6.3, 9)])
                self.B.tubes("twine", ring[None], 0.004, PAL["twine"], sides=3)
            self.grow_split(lambda sub: self.tomato_plant(sub, r, u, v, z0), u, v, z0, sc)

    def tomato_plant(self, B, r, u, v, z0):
        st = self.s
        leaflet = G.leaf("ovate", 6, 5, droop=0.2, fold=0.18, serr=0.1)
        K = 18
        tt = np.linspace(0, 1, K)
        stem = np.stack([u + 0.02 * np.cos(tt * 9), v + 0.02 * np.sin(tt * 9), z0 + 1.18 * tt], 1)
        B.tubes("stem", stem[None], (0.012 - 0.006 * tt)[None], PAL["leaf"] * 0.75, sides=5)
        # compound leaves: a stalk with 7 leaflets round and up the plant (owner round 4: bigger leaves, read when
        # the game is zoomed out; fewer of them so the plant stays open)
        big = 1.45 if self.split else 1.0
        nlv = 16 if self.split else 18
        for k in range(nlv):
            ti = 0.08 + 0.88 * k / nlv
            p0 = stem[int(ti * (K - 1))]
            ang = k * 2.4 + r.uniform(-0.4, 0.4)
            L = (0.28 - 0.1 * ti) * r.uniform(0.85, 1.15) * big
            d = np.array([np.cos(ang), np.sin(ang), 0.25])
            pts = np.array([p0 + d * L * q + np.array([0, 0, -0.12 * L * q * q]) for q in np.linspace(0, 1, 5)])
            B.tubes("stem", pts[None], 0.0045, PAL["leaf"] * 0.8, sides=3)
            qs = np.array([0.3, 0.3, 0.6, 0.6, 0.85, 0.85, 1.0])
            sd = np.array([1, -1, 1, -1, 1, -1, 0.0])
            side = np.cross(d, [0, 0, 1.0])
            side /= np.linalg.norm(side) + 1e-9
            pos = np.array([pts[int(q * 4)] for q in qs])
            f = d[None, :] * 0.6 + side[None, :] * sd[:, None] + np.array([0, 0, 0.15])
            f[-1] = d + np.array([0, 0, -0.1])
            sz = L * np.array([0.42, 0.42, 0.48, 0.48, 0.42, 0.42, 0.5]) * r.uniform(0.9, 1.1, 7)
            B.inst("leaf", leaflet, G.frames(f), pos, np.stack([sz, sz * 0.9, sz], 1), jit(r, PAL["leaf"] * (0.85 + 0.3 * ti), 7, 0.1))
        if st == 0:
            return
        FB = self.fb(B)
        # three trusses, two or three big fruit each (owner: fewer tomatoes, bigger); flowers and green fruit first
        for k in range(3):
            ti = (0.28, 0.45, 0.62)[k] + r.uniform(-0.04, 0.04)
            p0 = stem[int(ti * (K - 1))]
            ang = k * 2.1 + 0.6 + r.uniform(-0.3, 0.3)
            out = np.array([np.cos(ang), np.sin(ang), 0.0])
            R0 = 0.085 if self.split else 0.054            # owner round 4: bigger tomatoes
            reach = 0.13 + (0.1 if self.split else 0.0)
            hang = p0 + out * reach + np.array([0, 0, -0.03])
            B.tubes("stem", np.array([[p0, (p0 + hang) / 2 + np.array([0, 0, 0.02]), hang]]), 0.005, PAL["leaf"] * 0.7, sides=4)
            nf = 3 if (k == 0 or r.uniform() < 0.4) else 2
            sp = R0 / 0.054
            if self.split:      # a cluster: the fruit side by side round the truss's end, not strung down it
                ca = r.uniform(0, 6.3) + np.arange(nf) * 2 * np.pi / nf
                fp = hang[None, :] + np.stack([np.cos(ca) * R0 * 1.05, np.sin(ca) * R0 * 1.05,
                                               -R0 * 1.25 - 0.3 * R0 * np.arange(nf)], 1)
            else:
                fp = hang[None, :] + np.stack([out[0] * 0.05 * sp * np.arange(nf) + r.normal(0, 0.012, nf),
                                               out[1] * 0.05 * sp * np.arange(nf) + r.normal(0, 0.012, nf),
                                               -0.06 * sp - 0.045 * sp * np.arange(nf)], 1)
            if st == 1 and not self.split:
                rad = r.uniform(0.03, 0.038, nf)
                cols = np.tile(PAL["tomato_green"], (nf, 1))
                up = np.tile([0, 0, 1.0], (nf, 1))
                fl = hang[None, :] + np.array([[0.05 * out[0], 0.05 * out[1], 0.03], [0.03 - 0.02 * out[1], 0.03 + 0.02 * out[0], 0.0]])
                fup = np.tile([0, 0, 1.0], (2, 1))
                B.inst("petal", flower_template(5, pointed=True), G.frames(np.cross(fup, [0.3, 1.0, 0]), up=fup), fl,
                       np.full((2, 3), 0.024), jit(r, lin("#f2d43a"), 2, 0.05))
            else:
                rad = r.uniform(0.92, 1.08, nf) * R0
                ripe = r.uniform(size=nf)
                cols = np.where((ripe < 0.8)[:, None], PAL["tomato"], PAL["tomato_or"])
            M = G.rot_z(r.uniform(0, 6.3, nf))
            FB.inst("fruit", TOMATO, M, fp, np.stack([rad, rad, rad], 1), cols * jit(r, np.ones(3), nf, 0.05))
            FB.inst("leaf", G.star(5, 0.3, 0.3), M, fp + np.array([0, 0, 1.0]) * rad[:, None] * 0.74, (rad * 0.8)[:, None] * np.ones(3),
                   jit(r, PAL["calyx"], nf, 0.1))
            FB.tubes("stem", np.stack([fp + np.array([0, 0, 1.0]) * rad[:, None] * 0.7, fp + np.array([0, 0, 1.0]) * rad[:, None] * 1.05], 1),
                     0.004, PAL["calyx"], sides=4)

    def mulch(self, band):
        """Straw laid along the row, under the plants."""
        R = self.rng(42)
        n = int(900 * self.cu * self.cv * band)
        u = R.uniform(0, self.cu, n)
        rows = [self.cv / 2] if self.single else self.rows()
        v = np.array(rows)[R.integers(0, len(rows), n)] + R.normal(0, band * 0.45, n)
        a = R.uniform(0, 6.3, n)
        f = np.stack([np.cos(a), np.sin(a), R.uniform(-0.05, 0.12, n)], 1)
        T = np.stack([u, v, self.gz(u, v) + R.uniform(0.0, 0.012, n)], 1)
        self.B.inst("straw", G.leaf("narrow", 4, 3, droop=0.0, fold=0.3), G.frames(f), T,
                    np.stack([R.uniform(0.06, 0.13, n), np.full(n, 0.04), np.full(n, 0.05)], 1), jit(R, PAL["straw"], n, 0.18))

    # ------------------------------------------------------------------------------------------------- potatoes --
    def potatoes(self):
        for (u, v, a, s) in self.spots(2):
            r = self.rng(51, a, s)
            z0 = float(self.gz(u, v))
            sub = G.Batches()
            self.potato_bush(sub, r, u, v, z0)
            sc = np.array(((0.38, 0.38, 0.34), (1.0, 1.0, 1.0), (0.95, 0.95, 0.72))[self.s]) * (1.75 if self.tile else 1.0)
            if self.tile and self.s:      # owner round 4: one model for maturing and mature, only its colour turns
                sc = np.full(3, 1.6)
            self.grow(sub, u, v, z0, sc)
            if self.s == 2 and not self.tile:   # ready to lift: tubers showing round the foot of the dying-back bush
                nt = r.integers(4, 7)
                ang = r.uniform(0, 6.3, nt)
                rr = r.uniform(0.14, 0.24, nt) * (1.6 if self.tile else 1.0)
                tx, ty = u + np.cos(ang) * rr, v + np.sin(ang) * rr
                tz = self.gz(tx, ty) + 0.008
                sz = r.uniform(0.032, 0.045, nt)
                self.B.inst("tuber", G.rock(seed=4, n=12), G.rot_z(ang), np.stack([tx, ty, tz], 1),
                            np.stack([sz, sz * 0.78, sz * 0.75], 1), jit(r, PAL["tuber"], nt, 0.1))

    def potato_bush(self, B, r, u, v, z0):
        """One potato plant as one rounded bush: stems from a single crown arching out, compound leaves over a dome."""
        st = self.s
        leaflet = G.leaf("ovate", 6, 5, droop=0.15, fold=0.15)
        if st == 2:
            lcols = [lin("#9aa23c"), lin("#c2ac42"), lin("#b8923e"), lin("#82983a")]     # dying back: ready to lift
        else:
            lcols = [PAL["potato_leaf"], PAL["potato_leaf"] * 1.1, lin("#5a9a3a"), PAL["potato_leaf"] * 0.95]
        nst = 10 if self.tile else 13
        big = 1.3 if self.tile else 1.0                  # owner round 4: bigger leaves on a one-tile plant
        for k in range(nst):
            ang = k * 2.4 + r.uniform(-0.25, 0.25)
            el = r.uniform(0.35, 1.25)                    # elevation of the stem's tip over the crown
            L = r.uniform(0.2, 0.26)
            tip = np.array([u + np.cos(ang) * np.cos(el) * L * 0.8, v + np.sin(ang) * np.cos(el) * L * 0.8, z0 + 0.06 + np.sin(el) * L * 1.15])
            mid = np.array([u + np.cos(ang) * 0.03, v + np.sin(ang) * 0.03, z0 + 0.05]) * 0.5 + tip * 0.5 + np.array([0, 0, 0.04])
            pts = np.array([[u, v, z0 - 0.01], mid, tip])
            B.tubes("stem", pts[None], np.array([0.009, 0.007, 0.004])[None], PAL["potato_leaf"] * 0.7, sides=4)
            for q in (0.4, 0.75, 1.0):
                p0 = pts[1] + (tip - pts[1]) * (q - 0.5) * 2 if q > 0.5 else pts[0] + (pts[1] - pts[0]) * (q * 2)
                la = ang + r.uniform(-0.9, 0.9)
                d = np.array([np.cos(la), np.sin(la), 0.25])
                Ll = r.uniform(0.15, 0.2) * big
                side = np.cross(d, [0, 0, 1.0])
                side /= np.linalg.norm(side) + 1e-9
                qs = np.array([0.35, 0.35, 0.7, 0.7, 1.0])
                sd = np.array([1, -1, 1, -1, 0.0])
                pos = p0[None, :] + d[None, :] * Ll * qs[:, None]
                f = d[None, :] * 0.5 + side[None, :] * sd[:, None] + np.array([0, 0, 0.2])
                f[-1] = d
                sz = Ll * np.array([0.5, 0.5, 0.55, 0.55, 0.6]) * r.uniform(0.9, 1.1, 5)
                lc = lcols[r.integers(len(lcols))]
                B.inst("leaf", leaflet, G.frames(f), pos, np.stack([sz, sz * 0.85, sz], 1), jit(r, lc, 5, 0.1))
        if st != 1 or self.tile:
            return
        # flower clusters held above the leaves
        for k in range(r.integers(4, 7)):
            ang = r.uniform(0, 6.3)
            rr = r.uniform(0, 0.1)
            c = np.array([u + np.cos(ang) * rr, v + np.sin(ang) * rr, z0 + r.uniform(0.38, 0.44)])
            B.tubes("stem", np.array([[c - np.array([0, 0, 0.12]), c]]), 0.0025, PAL["potato_leaf"], sides=3)
            nf = 5
            fp = c[None, :] + np.stack([r.normal(0, 0.022, nf), r.normal(0, 0.022, nf), r.normal(0, 0.008, nf)], 1)
            up = G.unit(np.stack([r.normal(0, 0.4, nf), r.normal(0, 0.4, nf), np.ones(nf)], 1))
            M = G.frames(np.cross(up, np.array([0.3, 1.0, 0])), up=up)
            B.inst("petal", flower_template(5, pointed=True), M, fp, np.full((nf, 3), 0.018), jit(r, PAL["potato_flower"], nf, 0.04))
            B.inst("fruit", G.sphere(6, 4, squash=1.4), np.repeat(np.eye(3)[None], nf, 0), fp + up * 0.004, 0.005,
                   jit(r, PAL["potato_eye"], nf, 0.05))

    # ----------------------------------------------------------------------------------------------------- cotton --
    def cotton(self):
        for (u, v, a, s) in self.spots(1):
            r = self.rng(61, a, s)
            z0 = float(self.gz(u, v))
            sc = 1.25 if self.split else (0.36, 0.82, 1.0)[self.s] * (1.25 if self.tile else 1.0)
            self.grow_split(lambda sub: self.cotton_bush(sub, r, u, v, z0), u, v, z0, sc)

    def cotton_bush(self, B, r, u, v, z0):
        """One cotton plant as one bush: a woody stem, branches longest at mid height (an egg shape), leaves all
        through it; flowers and green bolls while maturing, open white bolls when ready to pick."""
        st = self.s
        leaf = G.lobed(5, depth=0.35, droop=0.1, cup=0.1)
        H = r.uniform(0.95, 1.05)
        top = np.array([u + r.normal(0, 0.015), v + r.normal(0, 0.015), z0 + H])
        main = np.linspace([u, v, z0 - 0.01], top, 7)
        main[:, :2] += r.normal(0, 0.006, (7, 2))
        B.tubes("wood", main[None], np.linspace(0.016, 0.005, 7)[None], PAL["cotton_stem"], sides=6)
        ends, leaves = [top], []
        nbr = 16
        for k in range(nbr):
            ti = 0.12 + 0.82 * k / nbr
            p0 = main[0] + (top - main[0]) * ti
            ang = k * 2.4 + r.uniform(-0.25, 0.25)
            L = 0.34 * np.sin(np.pi * (0.15 + 0.85 * ti)) ** 0.8 + 0.05
            e = p0 + np.array([np.cos(ang) * L, np.sin(ang) * L, 0.08 + 0.1 * (1 - ti)])
            mid = (p0 + e) / 2 + np.array([0, 0, 0.03])
            B.tubes("wood", np.array([[p0, mid, e]]), np.array([[0.007, 0.005, 0.003]]), PAL["cotton_stem"] * 1.1, sides=4)
            ends += [mid + (e - mid) * 0.4, e]
            leaves += [(mid, ang), (e, ang), (p0 + (e - p0) * 0.3, ang)]
        red = 0.0 if (st < 2 or self.split) else 0.18
        big = 1.35 if self.split else 1.0                 # owner round 4: bigger leaves, fewer of them
        for (p, ang) in leaves:
            if (st == 2 or self.split) and r.uniform() < (0.35 if self.split else 0.15):
                continue
            la = ang + r.uniform(-0.9, 0.9)
            d = np.array([np.cos(la), np.sin(la), 0.3])
            col = PAL["cotton_leaf"] if r.uniform() >= red else PAL["cotton_red"]
            sz = r.uniform(0.2, 0.26) * big
            B.inst("leaf", leaf, G.frames(d[None]), (p + np.array([0, 0, 0.015]))[None], np.array([[sz, sz, sz]]), jit(r, col, 1, 0.1))
        if st == 0:
            return
        ends = np.array(ends)
        if self.split:      # fewer, bigger bolls on the outside of the bush
            ctr = np.array([u, v, z0 + 0.5])
            out = np.linalg.norm((ends - ctr) * np.array([1, 1, 0.6]), axis=1)
            ends = ends[np.argsort(-out)[:16]]
            ends = ends + G.unit(ends - ctr) * 0.03
        nb = len(ends)
        up = G.unit(np.stack([r.normal(0, 0.4, nb), r.normal(0, 0.4, nb), np.ones(nb)], 1))
        M = G.frames(np.cross(up, np.array([0.3, 1.0, 0])), up=up)
        if st == 1:
            # cream and pink flowers and closed green bolls
            fl = r.uniform(size=nb) < 0.45
            pk = r.uniform(size=nb) < 0.4
            fcol = np.where(pk[:, None], lin("#e9a2b8"), lin("#f4e6b8"))
            B.inst("petal", flower_template(5), M[fl], ends[fl] + up[fl] * 0.01, np.full((fl.sum(), 3), 0.035), fcol[fl] * jit(r, np.ones(3), fl.sum(), 0.05))
            g = ~fl
            B.inst("fruit", G.sphere(8, 6, squash=1.3), M[g], ends[g] + up[g] * 0.02, np.full((g.sum(), 3), 0.022), jit(r, lin("#7aa040"), g.sum(), 0.08))
            B.inst("leaf", G.star(5, 0.45, 0.35), M[g], ends[g], np.full((g.sum(), 3), 0.03), jit(r, PAL["cotton_leaf"], g.sum(), 0.1))
            return
        # open boll: a dry brown star of bracts, four fluffy locks bulging out of it
        FB = self.fb(B)
        k = 1.7 if self.split else 1.0
        FB.inst("leaf_dry", G.star(5, 0.45, 0.45), M, ends, np.full((nb, 3), 0.03 * k), jit(r, PAL["bract"], nb, 0.12))
        lock = LOCK if self.split else G.sphere(8, 6)
        for q in range(4):
            ang = q * np.pi / 2 + 0.4
            off = np.einsum("nij,j->ni", M, np.array([np.cos(ang) * 0.015, np.sin(ang) * 0.015, 0.016]) * k)
            rad = r.uniform(0.016, 0.021, nb) * k
            FB.inst("cotton", lock, G.frames(np.einsum("nij,j->ni", M, np.array([np.cos(ang), np.sin(ang), 0.6])), up=up), ends + off,
                    np.stack([rad, rad, rad * 1.1], 1), jit(r, PAL["boll"], nb, 0.03))

    # --------------------------------------------------------------------------------------------- orchard trees --
    TREES = {
        "apple": dict(trunk=0.75, r0=0.085, limbs=6, spread=1.0, rise=0.8, leaf="ovate", lsz=0.1, nleaf=40, centre=1,
                      lcol=PAL["apple_leaf"], fruit=PAL["apple"], fr=0.048, nfr=110),
        "peach": dict(trunk=0.55, r0=0.07, limbs=5, spread=1.0, rise=0.75, leaf="lance", lsz=0.14, nleaf=55, reach=0.95,
                      centre=3, lcol=PAL["peach_leaf"], fruit=PAL["peach"], fr=0.05, nfr=80),
    }

    def trees(self, kind):
        pu, pv = self.spec["per_u"], self.spec["per_v"]
        c = dict(self.TREES[kind])
        if self.s == 0:     # a sapling: a whip with a few side shoots, tied to a stake
            c.update(trunk=c["trunk"] * 0.75, r0=0.028, limbs=4, reach=0.38, depth=1, nleaf=22, nfr=0, centre=1,
                     lsz=c["lsz"] * 0.9)
        elif self.s == 1:   # grown, between crops: no fruit
            c.update(nfr=0)
        for a in range(self.cu):
            for b in range(self.cv):
                if a % pu != pu // 2 or b % pv != pv // 2:
                    continue
                r = self.rng(70, a // pu, b // pv)
                x, y = a + 0.5, b + 0.5
                base = np.array([x, y, float(self.gz(x, y))])
                if self.s == 0:
                    self.B.tubes("wood", np.linspace(base + [0.06, 0.05, -0.08], base + [0.06, 0.05, 1.0], 4)[None], 0.014,
                                 PAL["stake"], sides=5)
                    ring = np.array([[x + 0.03 + 0.045 * np.cos(q), y + 0.025 + 0.035 * np.sin(q), base[2] + 0.55] for q in np.linspace(0, 6.3, 9)])
                    self.B.tubes("twine", ring[None], 0.005, PAL["twine"], sides=3)
                self.tree(r, base, kind, c)

    def tree(self, r, base, kind, c):
        B = self.B
        # mulch ring (not on a tree's own sprite: the model carries no ground)
        n = 0 if self.tile else 260
        ang, rad = r.uniform(0, 6.3, n), 0.5 * np.sqrt(r.uniform(0, 1, n))
        T = np.stack([base[0] + np.cos(ang) * rad, base[1] + np.sin(ang) * rad, base[2] + r.uniform(0, 0.012, n)], 1)
        f = np.stack([np.cos(a2 := r.uniform(0, 6.3, n)), np.sin(a2), r.uniform(-0.05, 0.1, n)], 1)
        B.inst("straw", G.leaf("narrow", 4, 3, droop=0.0, fold=0.3), G.frames(f), T,
               np.stack([r.uniform(0.05, 0.1, n), np.full(n, 0.05), np.full(n, 0.05)], 1), jit(r, PAL["straw_dk"], n, 0.2))
        # trunk with a root flare
        K = 7
        tt = np.linspace(0, 1, K)
        fork = base + np.array([r.normal(0, 0.03), r.normal(0, 0.03), c["trunk"]])
        trunk = base[None, :] + (fork - base)[None, :] * tt[:, None] + np.stack([0.03 * np.sin(tt * 3), -0.02 * np.sin(tt * 2), 0 * tt], 1) * (c["r0"] / 0.08)
        trunk[0, 2] -= 0.04
        rr = c["r0"] * (1.0 + 0.6 * np.exp(-tt * 10)) * (1 - 0.25 * tt)
        B.tubes("bark", trunk[None], rr[None], PAL["bark"], sides=9)
        tips = []
        maxd = c.get("depth", 2)

        def branch(p0, d, L, r0, depth):
            KK = 6
            s = np.linspace(0, 1, KK)
            bend = np.array([0, 0, 0.18 if kind != "peach" else 0.08]) * L
            wob = r.normal(0, 0.05 * L, (KK, 3)) * s[:, None]
            pts = p0[None, :] + d[None, :] * L * s[:, None] + bend[None, :] * np.sin(np.pi * s * 0.8)[:, None] + wob
            B.tubes("bark", pts[None], (r0 * (1 - 0.65 * s))[None], PAL["bark"] * (1.05 if depth else 1.0), sides=7 if depth == 0 else 5)
            if depth >= maxd:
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

        reach = c.get("reach", 1.0)
        for k in range(c["limbs"]):
            ang = 2 * np.pi * k / c["limbs"] + r.uniform(-0.3, 0.3)
            d = G.unit(np.array([np.cos(ang) * c["spread"], np.sin(ang) * c["spread"], c["rise"]]))
            branch(fork, d, r.uniform(1.05, 1.3) * reach, c["r0"] * 0.62, 0)
        # leaders up the middle, so the crown has no hole in it (owner: a gap showed in the peach)
        for k in range(c.get("centre", 0)):
            ang = r.uniform(0, 6.3)
            d = G.unit(np.array([np.cos(ang) * 0.25, np.sin(ang) * 0.25, 1.0]))
            branch(fork, d, r.uniform(0.85, 1.05) * reach, c["r0"] * 0.5, 1 if maxd > 1 else maxd)
        tips = np.array(tips)
        # leaves in clusters round every twig end
        nl = c["nleaf"]
        idx = np.repeat(np.arange(len(tips)), nl)
        N = len(idx)
        cl = np.array([0.27, 0.27, 0.21]) * (0.6 if maxd < 2 else 1.0)
        off = G.unit(r.normal(0, 1, (N, 3))) * (r.uniform(0, 1, (N, 1)) ** 0.6) * cl
        pos = tips[idx] + off
        ctr = tips.mean(0)
        outw = G.unit(pos - ctr + np.array([0, 0, 0.2]))
        f = G.unit(outw * 0.7 + r.normal(0, 0.6, (N, 3)) + np.array([0, 0, -0.1]))
        up = G.unit(np.array([0, 0, 1.0]) + r.normal(0, 0.45, (N, 3)) + outw * 0.3)
        if c["leaf"] == "lance":
            tpl = G.leaf("lance", 8, 5, droop=0.3, fold=0.18, curl=0.05)
        else:
            tpl = G.leaf("ovate", 7, 5, droop=0.2, fold=0.15, serr=0.05)
        sz = c["lsz"] * r.uniform(0.8, 1.15, N)
        dist = np.linalg.norm((pos - ctr) / np.array([1, 1, 0.8]), axis=1)
        k = np.clip(dist / (dist.max() + 1e-6), 0, 1)[:, None]
        col = jit(r, c["lcol"], N, 0.16) * (0.8 + 0.35 * k)
        B.inst("leaf", tpl, G.frames(f, up=up), pos, np.stack([sz, sz, sz], 1), col)
        nf = c["nfr"]
        if not nf:
            return
        # fruit, hanging on short stalks from the outer twigs
        FB = self.fb(B)
        if self.split:      # owner round 4: much bigger, brighter fruit, out on the crown's surface where it shows
            dd = np.linalg.norm((tips - ctr) * np.array([1, 1, 0.8]), axis=1)
            outer = np.argsort(-dd)[:max(8, int(len(tips) * 0.6))]
            pick = outer[r.permutation(len(outer))[:nf] % len(outer)] if nf <= len(outer) else outer[r.integers(0, len(outer), nf)]
            fo = G.unit(tips[pick] - ctr + r.normal(0, 0.35, (nf, 3)) * np.array([1, 1, 0.3]))
            fp = tips[pick] + fo * r.uniform(0.14, 0.24, (nf, 1)) + np.array([0, 0, -0.05])
        else:
            pick = r.integers(0, len(tips), nf)
            fo = G.unit(tips[pick] - ctr + r.normal(0, 0.5, (nf, 3)) * np.array([1, 1, 0.3]))
            fp = tips[pick] + fo * r.uniform(0.04, 0.16, (nf, 1)) + np.array([0, 0, -0.06])
        rad = c["fr"] * r.uniform(0.85, 1.1, nf)
        if kind == "apple":
            fc, fy = (PAL["apple_hd"], PAL["apple_hd_yel"]) if self.split else (c["fruit"], PAL["apple_yel"])
            cols = np.where((r.uniform(size=nf) < 0.85)[:, None], fc, fy)
            tpl = G.sphere(16, 12, squash=0.9, dimple=0.2, blush=np.array([1.2, 0.85, 0.7]) if self.split else np.array([1.15, 0.9, 0.85]))
            FB.inst("apple" if self.split else "fruit", tpl, G.rot_z(r.uniform(0, 6.3, nf)), fp, np.stack([rad, rad, rad], 1), cols * jit(r, np.ones(3), nf, 0.06))
        else:
            pc, pr = (PAL["peach_hd"], PAL["peach_hd_red"]) if self.split else (PAL["peach"], PAL["peach_red"])
            tpl = PEACH if self.split else G.sphere(12, 9, squash=0.95, dimple=0.12, blush=pr / pc)
            if self.split:
                tpl = G.Tpl(tpl.V, tpl.Q, tpl.T, tpl.C * 1.0)
                bl = np.clip(-(tpl.V[:, 0] + tpl.V[:, 1]) / 1.4 + 0.2 * tpl.V[:, 2] + 0.45, 0, 1)
                tpl.C = tpl.C * (1 + (pr / pc - 1)[None, :] * bl[:, None] ** 0.8)
            FB.inst("peach", tpl, G.rot_z(r.uniform(0, 6.3, nf)), fp, np.stack([rad, rad, rad], 1), jit(r, pc, nf, 0.06))
        top = fp + np.array([0, 0, 1.0]) * rad[:, None] * 0.75
        FB.tubes("bark", np.stack([top, top + np.array([0, 0, 1.0]) * (rad[:, None] * 0.55 + 0.02)], 1), 0.0045 if self.split else 0.003,
                 PAL["bark"], sides=4)
        if self.split:      # a leaf at each fruit's stalk
            lf = G.leaf("ovate" if kind == "apple" else "lance", 7, 5, droop=0.25, fold=0.2)
            a = r.uniform(0, 6.3, nf)
            f = np.stack([np.cos(a), np.sin(a), np.full(nf, 0.3)], 1)
            ls = c["lsz"] * 1.1
            FB.inst("leaf", lf, G.frames(f), top + np.array([0, 0, 0.02]), np.full((nf, 3), ls), jit(r, c["lcol"], nf, 0.1))
        n2 = 0 if self.tile else 6     # windfalls
        ang, rad2 = r.uniform(0, 6.3, n2), r.uniform(0.25, 0.75, n2)
        wx, wy = base[0] + np.cos(ang) * rad2, base[1] + np.sin(ang) * rad2
        wp = np.stack([wx, wy, self.gz(wx, wy) + c["fr"] * 0.75], 1)
        rr2 = np.full((n2, 3), c["fr"])
        if kind == "apple":
            B.inst("fruit", G.sphere(12, 9, squash=0.9, dimple=0.18), G.rot_z(ang), wp, rr2, jit(r, PAL["apple"] * 0.8, n2, 0.1))
        else:
            B.inst("peach", G.sphere(12, 9, squash=0.95, dimple=0.12), G.rot_z(ang), wp, rr2, jit(r, PAL["peach"] * 0.85, n2, 0.1))

    # ------------------------------------------------------------------------------------------------------- hops --
    def hop_bine(self, B, r, path, reach, side_seed):
        """A bine twining up `path` (K, 3) as far as the fraction `reach`, with leaf pairs, and cones when ripe."""
        leaf = G.lobed(3, depth=0.5, droop=0.2, cup=0.1, spread=1.0)
        cone = cone_template()
        K = len(path)
        kk = max(2, int(reach * K))
        B.tubes("stem", path[:kk][None], 0.0055, PAL["hop_bine"], sides=4)
        nl = int(40 * reach) + 2
        for k in range(nl):
            q = (0.12 + 0.86 * k / nl) * reach
            p = path[min(int(q * (K - 1)), kk - 1)]
            for pair in (0, np.pi):
                la = k * 1.3 + pair + side_seed + r.uniform(-1.0, 1.0)
                d = np.array([np.cos(la), np.sin(la), r.uniform(-0.7, 0.35)])
                sz = r.uniform(0.2, 0.32) * (0.75 + 0.35 * q / max(reach, 0.3)) * (1.25 if self.split else 1.0)
                p = p + r.normal(0, 0.025, 3)
                B.inst("leaf", leaf, G.frames(d[None]), p[None], np.array([[sz, sz, sz]]), jit(r, PAL["hop_leaf"], 1, 0.12))
            if self.s == 2 and q > 0.3 and r.uniform() < (0.75 if self.split else 0.8):
                FB = self.fb(B)
                la = k * 1.3 + 1.57 + side_seed
                if self.split:     # owner: the cones far more visible: big, bright, held out past the leaves
                    la = -0.8 + r.uniform(-1.3, 1.3) if r.uniform() < 0.7 else la
                d = np.array([np.cos(la), np.sin(la), -0.2])
                big = 2.3 if self.split else 1.0
                arm_end = p + d * (0.34 if self.split else 0.16)
                FB.tubes("stem", np.array([[p, arm_end]]), 0.003, PAL["hop_bine"], sides=3)
                nc = r.integers(2, 4) if self.split else r.integers(3, 7)
                cp = arm_end[None, :] + np.stack([r.normal(0, 0.025 * big, nc), r.normal(0, 0.025 * big, nc), -0.03 * big - r.uniform(0, 0.07 * big, nc)], 1)
                M = G.frames(np.tile(np.array([[0, 0, -1.0]]), (nc, 1)) + r.normal(0, 0.15, (nc, 3)))
                FB.inst("cone", cone, M, cp, np.full((nc, 3), 0.07 * big), jit(r, PAL["hop_cone_hd"] if self.split else PAL["hop_cone"], nc, 0.06))

    def hops(self):
        B, H = self.B, 3.25
        reach = (0.28, 0.66, 1.0)[self.s]
        if self.single:     # one hill: three bines twining straight up a single tall pole beside the crown
            x, y = self.cu / 2, self.cv / 2
            r = self.rng(80)
            z0 = float(self.gz(x, y))
            px, py = x + 0.07, y + 0.05
            B.tubes("wood", np.linspace([px, py, z0 - 0.08], [px, py, H], 6)[None], np.linspace(0.045, 0.034, 6)[None], PAL["pole"], sides=8)
            for b in range(3):
                s = np.linspace(0, 0.97, 90)
                ang = s * 34 + b * 2.1
                path = np.stack([px + 0.05 * np.cos(ang), py + 0.05 * np.sin(ang), z0 + (H - z0) * s], 1)
                path[:6] = np.linspace([x + 0.02 * np.cos(b * 2.1), y + 0.02 * np.sin(b * 2.1), z0], path[6], 6)
                self.hop_bine(B, r, path, reach, b * 2.1)
            return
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
                    s = np.linspace(0, 0.96, 90)
                    ax = bot[None, :] + (top - bot)[None, :] * s[:, None]
                    perp1 = G.unit(np.cross(top - bot, [1.0, 0, 0]))
                    perp2 = G.unit(np.cross(top - bot, perp1))
                    ang = s * 30 + side
                    path = ax + 0.012 * (np.cos(ang)[:, None] * perp1 + np.sin(ang)[:, None] * perp2)
                    self.hop_bine(B, r, path, reach, side)

    # ----------------------------------------------------------------------------------------------------- grapes --
    def grapes(self):
        B = self.B
        wires = (0.75, 1.1, 1.45)
        rows = [self.cv / 2] if self.single else self.rows()
        for j, v in enumerate(rows):
            posts = [0, 1] if self.single else list(range(0, self.cu + 1, 2))
            if self.single:
                posts = [0.04, self.cu - 0.04]
            for a in posts:
                z0 = float(self.gz(a, v))
                B.tubes("wood", np.linspace([a, v, z0 - 0.06], [a, v, z0 + 1.6], 4)[None], 0.033, PAL["post"], sides=6)
            for wz in wires:
                s = np.linspace(0, 1, 40)
                w = np.stack([posts[0] + (posts[-1] - posts[0]) * s, np.full(40, v), wz - 0.012 * np.sin(np.pi * s * max(1, len(posts) - 1))], 1)
                B.tubes("wire", w[None], 0.003, PAL["wire"], sides=4)
            for a in range(self.cu):
                r = self.rng(91, a % 2, j)
                u = a + 0.5
                z0 = float(self.gz(u, v))
                if self.s == 0:
                    self.young_vine(r, u, v, z0, wires)
                else:
                    self.vine(r, u, v, z0, wires)

    def young_vine(self, r, u, v, z0, wires):
        """A first-year vine: one thin cane tied up a stake towards the low wire, a few young leaves."""
        B = self.B
        leaf = G.lobed(5, depth=0.3, droop=0.18, cup=0.14)
        B.tubes("wood", np.linspace([u + 0.03, v + 0.02, z0 - 0.06], [u + 0.03, v + 0.02, wires[0] + 0.05], 3)[None], 0.008, PAL["stake"], sides=4)
        K = 8
        tt = np.linspace(0, 1, K)
        cane = np.stack([u + 0.01 * np.sin(tt * 6), v + 0.01 * np.cos(tt * 5), z0 - 0.02 + 0.62 * tt], 1)
        B.tubes("stem", cane[None], (0.009 - 0.004 * tt)[None], PAL["vine"] * 1.15, sides=4)
        for k in range(9):
            q = 0.2 + 0.8 * k / 9
            p = cane[int(q * (K - 1))]
            ang = k * 2.4
            d = np.array([np.cos(ang), np.sin(ang), 0.35])
            sz = r.uniform(0.17, 0.22) * (0.7 + 0.4 * q)
            B.inst("leaf", leaf, G.frames(d[None]), p[None], np.array([[sz, sz, sz]]), jit(r, PAL["grape_leaf"] * 1.12, 1, 0.12))
        for tz in (0.25, 0.5):
            c = cane[int(tz / 0.62 * (K - 1))]
            ring = np.array([[c[0] + 0.015 + 0.025 * np.cos(q), c[1] + 0.01 + 0.02 * np.sin(q), c[2]] for q in np.linspace(0, 6.3, 9)])
            B.tubes("twine", ring[None], 0.003, PAL["twine"], sides=3)

    def vine(self, r, u, v, z0, wires):
        B, st = self.B, self.s
        leaf = G.lobed(5, depth=0.3, droop=0.18, cup=0.14)
        K = 8
        tt = np.linspace(0, 1, K)
        trunk = np.stack([u + 0.03 * np.sin(tt * 5), v + 0.025 * np.cos(tt * 4), z0 - 0.03 + (wires[0] - z0 + 0.03) * tt], 1)
        B.tubes("bark", trunk[None], (0.04 - 0.012 * tt)[None], PAL["vine"], sides=7)
        grow = 0.75 if (st == 1 and not self.split) else 1.0
        big = 1.3 if self.split else 1.0
        for sd in (-1, 1):
            cs = np.linspace(0, 1, 8)
            cord = np.stack([u + sd * 0.5 * cs, v + 0.01 * np.sin(cs * 7), wires[0] + 0.01 + 0.015 * np.sin(cs * 9)], 1)
            B.tubes("bark", cord[None], (0.026 - 0.012 * cs)[None], PAL["vine"], sides=6)
            for k in range(4):
                s0 = cord[min(1 + 2 * k, 7)]
                hgt = r.uniform(0.75, 0.95) * grow
                sh = np.stack([s0 + np.array([r.normal(0, 0.02), r.normal(0, 0.03), hgt * q]) for q in np.linspace(0, 1, 6)])
                sh[-2:] += np.array([sd * 0.05, r.normal(0, 0.06), -0.05])
                B.tubes("stem", sh[None], np.linspace(0.008, 0.004, 6)[None], PAL["vine"] * 1.2, sides=4)
                for q in np.linspace(0.3, 1.0, 6):
                    p = sh[int(q * 5)]
                    for pair in (-1, 1):
                        d = np.array([r.normal(0, 0.6), pair * 1.0, r.uniform(0.0, 0.5)])
                        if self.split and r.uniform() < 0.3:
                            continue
                        sz = r.uniform(0.21, 0.26) * big
                        B.inst("leaf", leaf, G.frames(d[None]), (p + np.array([0, pair * 0.02, 0]))[None], np.array([[sz, sz, sz]]),
                               jit(r, PAL["grape_leaf"], 1, 0.14))
        # bunches hanging below the cordon: small and green while maturing, full and dark when ready
        FB = self.fb(B)
        if self.split and st == 2:          # owner round 4: big bright purple bunches, their own sprite
            for k, (uu, sd) in enumerate(((u - 0.3, -1), (u + 0.05, -1), (u + 0.36, -1), (u - 0.1, 1), (u + 0.25, 1))):
                rk = self.rng(95, k)
                top = np.array([uu + rk.normal(0, 0.03), v + sd * 0.12, wires[0] - 0.05])
                FB.tubes("wood", np.array([[top + np.array([0, -sd * 0.1, 0.1]), top + np.array([0, -sd * 0.03, 0.04]), top]]), 0.005, PAL["vine"], sides=4)
                self.bunch(FB, rk, top, 0.3, 0.085, 0.019, PAL["grape"] if k != 3 else PAL["grape_red"])
            return
        for k in range(4):
            uu = u + r.uniform(-0.42, 0.42)
            sd = r.choice([-1, 1])
            top = np.array([uu, v + sd * 0.13, wires[0] - 0.07])
            B.tubes("stem", np.array([[top + np.array([0, -sd * 0.1, 0.09]), top]]), 0.003, PAL["vine"], sides=3)
            nb = 60 if st == 2 else 34
            t = np.sqrt(np.linspace(0, 1, nb))
            ln = 0.2 if st == 2 else 0.13
            rr = (0.05 * (1 - t) + 0.012) * np.sqrt(r.uniform(0.2, 1, nb)) * (1.0 if st == 2 else 0.7)
            ang = r.uniform(0, 6.3, nb)
            bp = top[None, :] + np.stack([np.cos(ang) * rr, np.sin(ang) * rr, -ln * t - 0.012], 1)
            rad = r.uniform(0.0105, 0.0125, nb) * (1.0 if st == 2 else 0.7)
            col = (PAL["grape"] if r.uniform() < 0.8 else PAL["grape_red"]) if st == 2 else lin("#8fb04a")
            B.inst("berry_bloom" if st == 2 else "fruit", G.sphere(8, 6), np.repeat(np.eye(3)[None], nb, 0), bp,
                   np.stack([rad, rad, rad * 1.1], 1), jit(r, col, nb, 0.08))

    def bunch(self, B, r, top, ln, wid, rad, col):
        """A grape bunch hanging from `top`: berries packed round a tapering cone (a shoulder near the top), on a
        branched stalk, each berry a little oval."""
        # rachis and its side branches
        B.tubes("stem", np.array([[top, top + np.array([0, 0, -ln * 0.85])]]), 0.0045, lin("#7a8a3a"), sides=4)
        pts = []
        z = 0.0
        while z < ln:
            q = z / ln
            w = wid * (1.0 - 0.75 * q) * (1.15 if q < 0.25 else 1.0)
            n = max(3, int(2 * np.pi * w / (rad * 1.9)))
            a = r.uniform(0, 6.3) + np.arange(n) * 2 * np.pi / n
            rr = w * r.uniform(0.75, 1.0, n)
            pts.append(np.stack([top[0] + np.cos(a) * rr, top[1] + np.sin(a) * rr, np.full(n, top[2] - rad - z) + r.normal(0, rad * 0.15, n)], 1))
            if w > rad * 1.6:     # an inner ring, so the bunch is full, not hollow
                m = max(2, n // 2)
                a2 = r.uniform(0, 6.3) + np.arange(m) * 2 * np.pi / m
                pts.append(np.stack([top[0] + np.cos(a2) * w * 0.45, top[1] + np.sin(a2) * w * 0.45, np.full(m, top[2] - rad - z - rad * 0.5)], 1))
            z += rad * 1.55
        bp = np.concatenate(pts)
        nb = len(bp)
        rr = rad * r.uniform(0.88, 1.1, nb)
        B.inst("berry_bloom", GRAPE, G.rot_z(r.uniform(0, 6.3, nb)), bp, np.stack([rr, rr, rr * 1.12], 1), jit(r, col, nb, 0.1))

    def build(self, lawn=0.7):
        self.ground(lawn)
        c = self.crop
        if c in ("wheat", "barley"):
            self.grain(c == "barley")
        elif c in ("apple", "peach"):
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
            parts.append(G.Tpl(V, t.Q, None, np.ones_like(V) * (0.85 + 0.2 * q), t.U))
    return merge(parts)


def merge(tpls):
    V, Q, T, C, U, o = [], [], [], [], [], 0
    for t in tpls:
        V.append(t.V)
        C.append(t.C)
        U.append(t.U)
        if len(t.Q):
            Q.append(t.Q + o)
        if len(t.T):
            T.append(t.T + o)
        o += len(t.V)
    return G.Tpl(np.concatenate(V), np.concatenate(Q) if Q else None, np.concatenate(T) if T else None, np.concatenate(C), np.concatenate(U))


def tomato_template():
    """A ripe tomato: a squat ball with soft lobes round the shoulders, a dimple where the stalk was."""
    t = G.sphere(24, 16, squash=0.82, dimple=0.12)
    V = t.V.copy()
    ph = np.arctan2(V[:, 1], V[:, 0])
    top = np.clip(V[:, 2] / 0.82, 0, 1)
    k = 1 + 0.06 * np.cos(5 * ph) * np.sin(np.pi * np.clip(top * 1.2, 0, 1))
    V[:, :2] *= k[:, None]
    C = np.ones_like(V) * (0.96 + 0.06 * np.cos(5 * ph)[:, None] * top[:, None])
    return G.Tpl(V, t.Q, t.T, C)


TOMATO = tomato_template()


def lock_template():
    """One lock of an open cotton boll: a soft ball, creased into lumps (the seeds inside the fibre)."""
    t = G.sphere(16, 12)
    V = t.V.copy()
    R = np.random.default_rng(5)
    ph, th = np.arctan2(V[:, 1], V[:, 0]), np.arccos(np.clip(V[:, 2], -1, 1))
    k = 1 + 0.09 * np.sin(3 * ph + 1) * np.sin(2 * th) + 0.05 * np.sin(7 * ph) * np.sin(4 * th) + R.normal(0, 0.02, len(V))
    V *= k[:, None]
    C = np.ones_like(V) * np.clip(0.86 + 0.6 * (k - 1), 0.75, 1.05)[:, None]
    return G.Tpl(V, t.Q, t.T, C)


LOCK = lock_template()


def grape_template():
    """A grape: a slightly oval berry with a darker scar at its stalk end and a paler bloom low down."""
    t = G.sphere(12, 9)
    C = np.ones_like(t.V) * (1.0 + 0.12 * np.clip(-t.V[:, 2], 0, 1))[:, None]
    C[t.V[:, 2] > 0.9] *= 0.6
    return G.Tpl(t.V, t.Q, t.T, C)


GRAPE = grape_template()


def peach_template():
    """A peach: a round fruit with the seam (suture) down one side and a deep stalk end."""
    t = G.sphere(20, 14, squash=0.96, dimple=0.16)
    V = t.V.copy()
    ph = np.arctan2(V[:, 1], V[:, 0])
    seam = np.exp(-(np.angle(np.exp(1j * ph)) / 0.18) ** 2) * np.sin(np.arccos(np.clip(V[:, 2] / 0.96, -1, 1)))
    V[:, :2] *= (1 - 0.06 * seam)[:, None]
    C = np.ones_like(V) * (1 - 0.12 * seam)[:, None]
    return G.Tpl(V, t.Q, t.T, C)


PEACH = peach_template()
