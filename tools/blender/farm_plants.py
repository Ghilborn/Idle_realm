"""Every plant of the game as one sprite model on its own tile(s) (owner list 2026-12-20).

    Farmable grasses   wheat, flax, jute, hops, barley                young, maturing, mature
    Farmable crops     tomatoes, potatoes, cotton, onions, garlic,    young, maturing, mature
                       grapes
    Farmable fruiting  apple, peach, date palm, banana                sapling, grown (no fruit), grown with fruit
    Wild plants        wild berries, nightshade, chanterelle,         mature only
                       cattail root,
                       morel, skunk cabbage, aloe, prickly pear,
                       desert truffle, ginseng, silk cocoon, blood moss

Owner rules (2026-12-20): one young model shared by every grass and crop, one sapling shared by every fruiting
plant; parts reused wherever plants are alike (farm_hd's grain, leaf, fruit and tree builders; onions and garlic
share one allium; the palms share a trunk); every plant fills one tile, fruiting plants four (2 x 2); a tree's
model carries no ground; one facing for every plant, two for the fruiting plants.

The ground drawn round a plant here (the tilled field tile, grass, sand, marsh, forest floor) is preview context
only, not part of the plant: `Plant(...).build(context=False)` gives the plant alone.

    Plant(name, stage="mature", facing=0).build()  ->  farm_geo.Batches
"""
import math

import numpy as np

import farm_geo as G
import farm_hd as FH
from farm_geo import lin
from farm_hd import PAL, jit, flower_template

PLANTS = {
    # name: group, label, footprint (cells), preview ground
    "wheat": ("grass", "Wheat", 1, "field"), "flax": ("grass", "Flax", 1, "field"), "jute": ("grass", "Jute", 1, "field"),
    "hops": ("grass", "Hops", 1, "field"), "barley": ("grass", "Barley", 1, "field"),
    "tomatoes": ("crop", "Tomatoes", 1, "field"), "potatoes": ("crop", "Potatoes", 1, "field"),
    "cotton": ("crop", "Cotton", 1, "field"), "onions": ("crop", "Onions", 1, "field"),
    "garlic": ("crop", "Garlic", 1, "field"), "grapes": ("crop", "Grapes", 1, "field"),
    "apple": ("fruit", "Apple tree", 2, "lawn"), "peach": ("fruit", "Peach tree", 2, "lawn"),
    "date_palm": ("fruit", "Date palm", 2, "sand"), "banana": ("fruit", "Banana plant", 2, "lawn"),
    "wild_berries": ("wild", "Wild berries", 1, "lawn"), "nightshade": ("wild", "Nightshade", 1, "lawn"),
    "chanterelle": ("wild", "Chanterelle", 1, "forest"), "cattail": ("wild", "Cattail root", 1, "marsh"),
    "morel": ("wild", "Morel", 1, "forest"), "skunk_cabbage": ("wild", "Skunk cabbage", 1, "marsh"),
    "aloe": ("wild", "Aloe", 1, "sand"), "prickly_pear": ("wild", "Prickly pear", 1, "sand"),
    "desert_truffle": ("wild", "Desert truffle", 1, "sand"), "ginseng": ("wild", "Ginseng", 1, "forest"),
    "silk_cocoon": ("wild", "Silk cocoon", 1, "lawn"), "blood_moss": ("wild", "Blood moss", 1, "forest"),
    # the shared young models and the fields (ground tiles)
    "young": ("shared", "Young (every grass and crop)", 1, "field"),
    "sapling": ("shared", "Sapling (every fruiting plant)", 2, "lawn"),
    "field": ("field", "Tilled field", 3, "field"), "desert_field": ("field", "Desert field", 3, "desert_field"),
}
STAGE_NAMES = {"grass": ("Young", "Maturing", "Mature"), "crop": ("Young", "Maturing", "Mature"),
               "fruit": ("Sapling", "Grown, no fruit", "Grown, with fruit")}

P2 = {k: lin(v) for k, v in dict(
    sprout="#6cae3e", sprout_dk="#3f7a26", onion_leaf="#5f9a6a", onion_dry="#b5a15e", onion_bulb="#c58a3e",
    onion_skin="#e0b46a", garlic_leaf="#6a9e58", garlic_bulb="#efe8dc", garlic_purple="#9a6a8a",
    palm_trunk="#7a6248", palm_frond="#5e8a3e", palm_frond_dk="#3e6a2e", date="#b4561c", date_dk="#6e2a12",
    date_stalk="#d99a3a", banana_stem="#7ea04a", banana_leaf="#4e9a36", banana_dry="#9a7a46", banana="#b8cc48",
    banana_ripe="#e8c840", banana_bud="#6a2440", berry_cane="#7a3a34", berry_leaf="#3e7a2e", blackberry="#1e1020",
    raspberry="#b8203a", sage_leaf="#8aa48a", sage_flower="#8a6ad0", chanterelle="#f0a63a", chanterelle_dk="#c47a1e",
    cattail_leaf="#5e8a3a", cattail_head="#5a3420", morel="#b89a6e", morel_dk="#5a4430", morel_stem="#ece2cc",
    skunk_leaf="#3e8a2a", spathe="#f2d230", spadix="#9aa83a", aloe="#7a9e7a", aloe_spot="#b8d0b0", aloe_flower="#e8642a",
    pear_pad="#5e9a46", pear_fruit="#b0204a", pear_flower="#f2d44a", spine="#f0ead8", sand="#d8bc8a",
    truffle="#b89670", truffle_dk="#7a5a3a", rockrose="#8aa070", rockrose_flower="#f6f0e0",
    ginseng_leaf="#4a8a32", ginseng_berry="#d8141e", cocoon="#f8f4e8", twig="#6e5a44", twig_leaf="#4c8c30",
    moss="#8a1424", moss_tip="#d43040", moss_dk="#4a0a14", stone="#8a8680",
    forest="#4a3a26", leaf_litter="#9a6a34", marsh="#3a3a24", water="#2e3a2e", grass_lawn="#5f8a36",
).items()}


class Plant(FH.Farm):
    def __init__(self, name, stage="mature", facing=0, seed=5):
        group, label, cells, ground = PLANTS[name]
        crop = name if name in FH.CROPS else "field"
        super().__init__(crop, cells, cells, stage=stage, seed=seed, single=True)
        self.name, self.group, self.label, self.ground_kind, self.facing = name, group, label, ground, facing
        self.tile = True
        self.desert = ground == "desert_field"
        self.flat = ground not in ("field", "desert_field")
        if name in ("onions", "garlic"):
            self.spec = dict(rows=3, per_u=1, per_v=1, ridge=0.035)
            self.sp = 1 / 3
        if self.flat:
            self.spec = dict(self.spec, ridge=0.0, hill=0.0)

    def rng(self, *k):
        return np.random.default_rng([self.seed, sum(map(ord, self.name))] + [abs(int(v)) for v in k])

    def soil_h(self, X, Y):
        if self.flat:
            return np.zeros_like(np.asarray(X, np.float64)) - 0.004
        return super().soil_h(X, Y)

    # ------------------------------------------------------------------------------------------------- build --
    def build(self, context=True):
        n, s = self.name, self.s
        if context:
            self.context()
        c = self.cu / 2
        if self.group == "field":
            pass
        elif n == "young" or (self.group in ("grass", "crop") and s == 0):
            self.seedlings()
        elif n == "sapling" or (self.group == "fruit" and s == 0):
            self.sapling()
        elif n in ("wheat", "barley"):
            self.single = False
            self.grain(n == "barley")
        elif n in ("flax", "jute"):
            self.single = False
            getattr(self, n)()
        elif n in ("apple", "peach"):
            cfg = dict(self.TREES[n])
            if s == 1:
                cfg.update(nfr=0)
            sub, B0 = G.Batches(), self.B
            self.B = sub
            self.tree(self.rng(70), np.array([c, c, 0.0]), n, cfg)
            self.B = B0
            G.absorb(self.B, sub, 0.8, (c, c, 0.0))      # a crown about two tiles across
        elif n in ("onions", "garlic"):
            self.allium(n == "garlic")
        elif self.group == "wild" and n not in ("chanterelle", "morel", "cattail", "blood_moss"):
            # every plant fills its tile (owner 2026-12-20): drawn, then scaled up about its foot to span the tile
            sub, B0 = G.Batches(), self.B
            self.B = sub
            getattr(self, n)()
            self.B = B0
            lo, hi = sub.bounds()
            ext = max(hi[0] - lo[0], hi[1] - lo[1])
            G.absorb(self.B, sub, float(np.clip(0.92 / max(ext, 1e-3), 1.0, 2.2)), (c, c, 0.0))
        else:
            getattr(self, n)()
        if self.facing:
            G.rotate_z(self.B, math.pi / 2 * self.facing, (c, c, 0.0))
        return self.B

    def context(self):
        """The ground round the plant for previews: the tilled field tile and a ring of grass, or grass, sand,
        marsh or forest floor under and round the plant's own tile(s)."""
        if self.ground_kind in ("field", "desert_field"):
            spec = self.spec
            self.spec = dict(spec, ridge=FH.CROPS["field"]["ridge"]) if self.group in ("shared", "field") else spec
            self.ground(0.3 if self.group != "field" else 0.5)
            self.spec = spec
            return
        w = 0.3
        R = self.rng(3)
        res = 1 / 40
        x = np.arange(-w, self.cu + w + 1e-9, res)
        X, Y = np.meshgrid(x, x, indexing="ij")
        k = self.ground_kind
        base = {"lawn": (PAL["grass_dk"], PAL["grass"]), "sand": (lin("#c8a672"), lin("#e4cc9c")),
                "marsh": (lin("#2c2a1c"), lin("#4a4630")), "forest": (lin("#3a2c1c"), lin("#5a4630"))}[k]
        t = 0.5 + 0.5 * np.sin(X * 7.1 + np.sin(Y * 5.3)) * np.cos(Y * 6.2)
        Z = np.full(X.shape, -0.012)
        if k == "sand":
            Z = Z + 0.006 * np.sin(X * 23 + Y * 9 + np.sin(Y * 4))
        C = base[0][None, None, :] + (base[1] - base[0])[None, None, :] * t[..., None]
        out = (X < 0) | (X > self.cu) | (Y < 0) | (Y > self.cv)
        C = C * np.where(out, 0.78, 1.0)[..., None]       # the plant's own tile(s) a shade lighter than round them
        self.B.grid("lawn" if k != "marsh" else "mud", X, Y, Z, C)
        area = (self.cu + 2 * w) ** 2
        if k in ("lawn", "forest", "marsh"):
            n = int({"lawn": 5200, "forest": 1400, "marsh": 1800}[k] * area)
            px, py = R.uniform(-w, self.cu + w, n), R.uniform(-w, self.cu + w, n)
            h = R.uniform(0.025, 0.07, n) * (1.6 if k == "marsh" else 1.0)
            lean = R.normal(0, 0.012, (n, 2))
            K = 4
            tt = np.linspace(0, 1, K)[None, :, None]
            b0 = np.stack([px, py, np.full(n, -0.012)], 1)[:, None, :]
            P = b0 + np.stack([lean[:, 0], lean[:, 1], h], 1)[:, None, :] * tt + np.stack([lean[:, 0], lean[:, 1], 0 * h], 1)[:, None, :] * tt ** 2
            W = 0.0035 * (1 - np.linspace(0, 1, K)) ** 0.7 + 0.0005
            a = R.uniform(0, 6.3, n)
            col = jit(R, PAL["grass"] if k == "lawn" else lin("#4f7a2e") if k == "forest" else lin("#6a7a34"), n, 0.25)
            col = col * np.where((px < 0) | (px > self.cu) | (py < 0) | (py > self.cv), 0.72, 1.0)[:, None]
            self.B.ribbons("grass", P, np.broadcast_to(W, (n, K)), np.stack([np.cos(a), np.sin(a), 0 * a], 1), col, fold=0.2)
        if k == "forest":    # leaf litter and moss
            n = int(260 * area)
            a = R.uniform(0, 6.3, n)
            f = np.stack([np.cos(a), np.sin(a), R.uniform(-0.1, 0.15, n)], 1)
            T = np.stack([R.uniform(-w, self.cu + w, n), R.uniform(-w, self.cu + w, n), np.full(n, -0.008)], 1)
            cols = np.where((R.uniform(size=n) < 0.5)[:, None], P2["leaf_litter"], lin("#7a4e26"))
            self.B.inst("leaf_dry", G.leaf("ovate", 5, 3, droop=-0.05, fold=0.1), G.frames(f), T,
                        np.stack([np.full(n, 0.07), np.full(n, 0.07), np.full(n, 0.07)], 1) * R.uniform(0.7, 1.3, (n, 1)), cols * jit(R, np.ones(3), n, 0.15))
        if k in ("sand", "marsh", "forest"):   # a few stones
            n = int(30 * area)
            s = R.uniform(0.01, 0.03, n)
            T = np.stack([R.uniform(-w, self.cu + w, n), R.uniform(-w, self.cu + w, n), -0.012 + 0.2 * s], 1)
            self.B.inst("stone", G.rock(seed=2), G.rot_z(R.uniform(0, 6.3, n)), T, np.stack([s, s * 0.8, s * 0.7], 1),
                        jit(R, PAL["stone"] * (1.15 if k == "sand" else 0.85), n, 0.2))

    # --------------------------------------------------------------------------------------------- shared young --
    def seedlings(self):
        """The one young model for every grass and crop: a small clump of fresh seedlings, some with two seed leaves
        and their first true leaves, some as grass-like shoots."""
        B, R = self.B, self.rng(100)
        c = self.cu / 2
        tpl = G.leaf("ovate", 6, 5, droop=0.1, fold=0.2)
        spots = [((i + 0.5) / 5 + R.normal(0, 0.025), (j + 0.5) / 4) for j in range(4) for i in range(5)]
        for k, (fx, fy) in enumerate(spots):      # four rows of five across the whole tile, on the ridges
            x, y = fx * self.cu, fy * self.cv
            z0 = float(self.gz(x, y))
            if (k + k // 5) % 2 == 1:      # a grass shoot: four blades from one point
                n = 4
                ang = R.uniform(0, 6.3) + np.arange(n) * 1.6
                L = R.uniform(0.12, 0.2, n)
                K = 5
                s = np.linspace(0, 1, K)[None, :, None]
                d = np.stack([np.cos(ang), np.sin(ang), 0 * ang], 1)
                P = np.array([x, y, z0])[None, None, :] + d[:, None, :] * L[:, None, None] * s * 0.45 + np.array([0, 0, 1.0]) * (L[:, None, None] * (s - 0.25 * s ** 2))
                W = 0.0055 * (1 - s[..., 0]) ** 0.6 + 0.0008
                B.ribbons("leaf", P, np.broadcast_to(W, (n, K)), np.cross(d, [0, 0, 1.0]), jit(R, P2["sprout"], n, 0.12), fold=0.3)
                continue
            h = R.uniform(0.07, 0.12)
            top = np.array([x + R.normal(0, 0.01), y + R.normal(0, 0.01), z0 + h])
            B.tubes("stem", np.linspace([x, y, z0 - 0.005], top, 4)[None], 0.0035, P2["sprout_dk"] * 1.3, sides=4)
            # two seed leaves, then two first true leaves above them
            a0 = R.uniform(0, 6.3)
            for j, (sz, dz, rot) in enumerate(((0.045, 0.0, 0.0), (0.045, 0.0, math.pi), (0.065, 0.025, 1.57), (0.06, 0.03, 4.71))):
                d = np.array([math.cos(a0 + rot), math.sin(a0 + rot), 0.35])
                col = P2["sprout"] * (1.08 if j < 2 else 0.95)
                B.inst("leaf", tpl, G.frames(d[None]), (top + np.array([0, 0, dz]))[None], np.array([[sz, sz * 0.9, sz]]), jit(R, col, 1, 0.08))

    def sapling(self):
        """The one sapling for every fruiting plant: a staked whip with a few side shoots (farm_hd's tree builder)."""
        c = self.cu / 2
        cfg = dict(self.TREES["apple"])
        cfg.update(trunk=0.56, r0=0.028, limbs=4, reach=0.38, depth=1, nleaf=22, nfr=0, centre=1, lsz=0.09, lcol=lin("#4e8e32"))
        base = np.array([c, c, 0.0])
        self.B.tubes("wood", np.linspace(base + [0.06, 0.05, -0.08], base + [0.06, 0.05, 1.0], 4)[None], 0.014, PAL["stake"], sides=5)
        ring = np.array([[c + 0.03 + 0.045 * np.cos(q), c + 0.025 + 0.035 * np.sin(q), 0.55] for q in np.linspace(0, 6.3, 9)])
        self.B.tubes("twine", ring[None], 0.005, PAL["twine"], sides=3)
        self.tree(self.rng(71), base, "apple", cfg)

    # ---------------------------------------------------------------------------------------------- onion, garlic --
    def allium(self, garlic):
        """Onions and garlic share one plant: a bulb sitting in the soil and its leaves (round hollow tubes for
        onions, flat straps for garlic). Three rows of three to a tile. Maturing: upright green leaves (garlic with
        curling flower stalks). Mature: the leaves yellow and fall over, the bulb swollen and showing."""
        B, st = self.B, self.s
        for j in range(3):
            for i in range(3):
                r = self.rng(110, i, j)
                x, y = (i + 0.5) / 3 * self.cu + r.normal(0, 0.02), (j + 0.5) / 3 * self.cv + r.normal(0, 0.02)
                z0 = float(self.gz(x, y))
                bsz = (0.045 if st == 1 else 0.075) * r.uniform(0.85, 1.15)
                if garlic:
                    bcol = P2["garlic_bulb"]
                    tpl = G.sphere(12, 8, squash=0.8, dimple=0.25)
                else:
                    bcol = P2["onion_bulb"] if st == 2 else lin("#d8c890")
                    tpl = G.sphere(12, 8, squash=0.85, dimple=0.1)
                show = 0.8 if st == 2 else 0.4
                B.inst("fruit" if not garlic else "garlic", tpl, G.rot_z(np.array([r.uniform(0, 6.3)])),
                       np.array([[x, y, z0 - bsz * (1 - show) * 0.9]]), np.array([[bsz, bsz, bsz * 0.9]]), jit(r, bcol, 1, 0.06))
                if not garlic and st == 2:      # papery skin flakes and the neck
                    B.tubes("leaf_dry", np.array([[[x, y, z0 + bsz * 0.6], [x, y, z0 + bsz * 1.2]]]), 0.008, P2["onion_skin"], sides=5)
                nl = 7 if st == 1 else 4
                for k in range(nl):
                    a = k * 2.4 + r.uniform(-0.3, 0.3)
                    if st == 1:
                        L = r.uniform(0.3, 0.42)
                        el = r.uniform(1.15, 1.4)
                        col = P2["garlic_leaf"] if garlic else P2["onion_leaf"]
                    else:
                        L = r.uniform(0.22, 0.3)
                        el = r.uniform(0.05, 0.35)          # flopped over
                        col = P2["onion_dry"] if r.uniform() < 0.5 else lin("#8a9a4e")
                    s = np.linspace(0, 1, 6)
                    d = np.array([np.cos(a), np.sin(a), 0.0])
                    base = np.array([x, y, z0 + bsz * 0.6])
                    P = base[None, :] + d[None, :] * (L * np.cos(el) * s)[:, None] + np.array([0, 0, 1.0])[None, :] * (L * np.sin(el) * s - (0.0 if st == 1 else 0.12) * L * s ** 2)[:, None]
                    if garlic:
                        W = 0.011 * (1 - s ** 2) + 0.002
                        B.ribbons("leaf" if st == 1 else "leaf_dry", P[None], W[None], np.cross(d, [0, 0, 1.0])[None], jit(r, col, 1, 0.1), fold=0.4)
                    else:
                        B.tubes("leaf" if st == 1 else "leaf_dry", P[None], (0.007 * (1 - 0.7 * s))[None], jit(r, col, 1, 0.1), sides=5)
                if garlic and st == 1 and r.uniform() < 0.6:   # a scape curling over, a bud at its tip
                    tt = np.linspace(0, 1, 14)
                    P = np.stack([x + 0.06 * np.sin(tt * 5), y + 0.06 * (1 - np.cos(tt * 5)), z0 + 0.42 * tt + 0.08 * np.sin(tt * 6)], 1)
                    B.tubes("stem", P[None], 0.004, P2["garlic_leaf"] * 1.1, sides=4)
                    B.inst("fruit", G.sphere(8, 6, squash=1.6), np.eye(3)[None], P[-1][None], np.array([[0.012, 0.012, 0.012]]), jit(r, lin("#c8d4a8"), 1, 0.05))

    # ------------------------------------------------------------------------------------------- palms (shared) --
    def palm_trunk(self, r, x, y, H, r0, r1, col, scars=True):
        """The trunk the date palm and banana share: a tube with ringed leaf scars (old frond bases on the palm)."""
        K = 24
        t = np.linspace(0, 1, K)
        P = np.stack([x + 0.04 * np.sin(t * 2.2) * H, y + 0.02 * np.sin(t * 1.7) * H, -0.02 + H * t], 1)
        R = r0 + (r1 - r0) * t
        if scars:
            R = R * (1 + 0.08 * (np.arange(K) % 2))
        cols = col[None, :] * (1 + 0.12 * ((np.arange(K) % 2) - 0.5))[:, None]
        self.B.tubes("bark" if scars else "stem", P[None], R[None], cols[None], sides=12)
        return P[-1]

    def date_palm(self):
        B, R, st = self.B, self.rng(120), self.s
        c = self.cu / 2
        H = 2.5
        top = self.palm_trunk(R, c, c, H, 0.15, 0.11, P2["palm_trunk"])
        # old frond stubs round the crown base
        n = 16
        a = R.uniform(0, 6.3, n)
        d = np.stack([np.cos(a), np.sin(a), R.uniform(-0.6, 0.2, n)], 1)
        B.tubes("bark", np.stack([np.tile(top - [0, 0, 0.15], (n, 1)), top - [0, 0, 0.15] + d * 0.18], 1), 0.03, P2["palm_trunk"] * 1.1, sides=5)
        # fronds: an arching midrib with narrow leaflets in a V on both sides
        nf = 26
        for k in range(nf):
            ang = k * 2.4 + R.uniform(-0.2, 0.2)
            el = R.uniform(-0.15, 0.9) if k > 5 else R.uniform(0.9, 1.25)
            L = R.uniform(1.15, 1.45)
            s = np.linspace(0, 1, 12)
            d = np.array([np.cos(ang), np.sin(ang), 0.0])
            rise = L * (np.sin(el) * s - 0.55 * s ** 2)
            P = top[None, :] + d[None, :] * (L * np.cos(el) * s + 0.25 * L * s ** 2 * (1 - np.cos(el)))[:, None] + np.array([0, 0, 1.0]) * rise[:, None]
            col = P2["palm_frond"] if k > 3 else P2["palm_frond_dk"]
            B.tubes("stem", P[None], (0.016 * (1 - 0.8 * s))[None], col * 0.9, sides=4)
            nl = 26
            q = np.linspace(0.18, 0.98, nl)
            base = np.stack([np.interp(q, s, P[:, a2]) for a2 in range(3)], 1)
            tg = G.unit(np.gradient(base, axis=0))
            side = G.unit(np.cross(tg, [0, 0, 1.0]))
            for sd in (-1, 1):
                ll = 0.3 * np.sin(np.pi * (0.1 + 0.85 * q)) + 0.06
                dirn = G.unit(side * sd * 0.9 + tg * 0.5 + np.array([0, 0, 0.35]))
                tipp = base + dirn * ll[:, None]
                Pl = np.stack([base, (base + tipp) / 2 + np.array([0, 0, 0.01]), tipp], 1)
                W = np.stack([np.full(nl, 0.008), np.full(nl, 0.009), np.full(nl, 0.0015)], 1)
                B.ribbons("leaf", Pl, W, np.cross(dirn, tg), jit(R, col, nl, 0.12), fold=0.6)
        if st < 2:
            return
        # bunches of dates hanging from orange stalks under the crown
        for k in range(5):
            ang = k * 1.26 + R.uniform(-0.2, 0.2)
            d = np.array([np.cos(ang), np.sin(ang), 0.0])
            p0 = top - np.array([0, 0, 0.12])
            p1 = p0 + d * 0.28 + np.array([0, 0, -0.1])
            p2 = p1 + d * 0.12 + np.array([0, 0, -0.32])
            B.tubes("wood", np.array([[p0, p1, p2]]), 0.018, P2["date_stalk"], sides=5)
            ns = 18
            for j in range(ns):
                a2 = R.uniform(0, 6.3)
                st0 = p1 + (p2 - p1) * R.uniform(0.2, 1.0)
                st1 = st0 + np.array([np.cos(a2) * 0.05, np.sin(a2) * 0.05, -R.uniform(0.2, 0.32)])
                B.tubes("wood", np.array([[st0, st1]]), 0.004, P2["date_stalk"], sides=3)
                nd = 8
                tt = R.uniform(0.25, 1.0, nd)
                dp = st0[None, :] + (st1 - st0)[None, :] * tt[:, None] + R.normal(0, 0.012, (nd, 3))
                cols = np.where((R.uniform(size=nd) < 0.7)[:, None], P2["date"], P2["date_dk"])
                B.inst("fruit", G.sphere(8, 6, squash=1.5), G.rot_z(R.uniform(0, 6.3, nd)), dp, np.full((nd, 3), 0.014),
                       cols * jit(R, np.ones(3), nd, 0.08))

    def banana(self):
        B, R, st = self.B, self.rng(130), self.s
        c = self.cu / 2
        H = 1.55
        top = self.palm_trunk(R, c, c, H, 0.13, 0.09, P2["banana_stem"], scars=False)
        leaves = [G.leaf("oblong", 26, 9, droop=0.3, fold=0.1, curl=0.05, veins=0.13, tears=t, seed=t) for t in (2, 4, 6)]
        leaf = leaves[0]
        nl = 10
        for k in range(nl):
            ang = k * 2.4 + R.uniform(-0.2, 0.2)
            old = k >= nl - 2
            el = R.uniform(0.6, 1.15) if not old else R.uniform(-0.9, -0.5)
            d = np.array([np.cos(ang) * np.cos(el), np.sin(ang) * np.cos(el), np.sin(el)])
            pet = top + d * 0.2
            B.tubes("stem", np.array([[top - [0, 0, 0.05], pet]]), 0.02, P2["banana_stem"], sides=5)
            f = G.unit(np.array([np.cos(ang), np.sin(ang), np.sin(el) * 0.9]))
            sz = R.uniform(1.15, 1.4) * (0.8 if old else 1.0)
            col = P2["banana_dry"] if old else P2["banana_leaf"]
            B.inst("leaf" if not old else "leaf_dry", leaves[k % 3], G.frames(f[None]), pet[None], np.array([[sz, sz * 1.1, sz]]), jit(R, col, 1, 0.1))
        # two young suckers at the foot
        for k in range(2):
            a = R.uniform(0, 6.3)
            p = np.array([c + np.cos(a) * 0.22, c + np.sin(a) * 0.22, 0.0])
            B.tubes("stem", np.linspace(p - [0, 0, 0.02], p + [0, 0, 0.35], 4)[None], 0.04, P2["banana_stem"] * 1.1, sides=8)
            for j in range(3):
                aa = a + j * 2.1
                f = np.array([np.cos(aa), np.sin(aa), 1.4])
                B.inst("leaf", leaf, G.frames(f[None]), (p + [0, 0, 0.3])[None], np.array([[0.4, 0.45, 0.4]]), jit(R, P2["banana_leaf"] * 1.1, 1, 0.1))
        if st < 2:
            return
        # the bunch: a stalk arching out and down, hands of fingers curving up, the purple bud at its end
        a = 0.7
        d = np.array([np.cos(a), np.sin(a), 0.0])
        s = np.linspace(0, 1, 10)
        P = top[None, :] + d[None, :] * (0.35 * np.sin(s * 1.4))[:, None] + np.array([0, 0, 1.0]) * (0.05 - 0.75 * s ** 1.3)[:, None]
        B.tubes("stem", P[None], 0.025, P2["banana_stem"] * 0.9, sides=6)
        for h in range(6):
            q = 0.25 + 0.11 * h
            hp = np.array([np.interp(q, s, P[:, k]) for k in range(3)])
            nfg = 12
            ang = np.linspace(-1.9, 1.9, nfg) + R.uniform(-0.1, 0.1, nfg) + a
            for g in range(nfg):
                fd = np.array([np.cos(ang[g]), np.sin(ang[g]), 0.0])
                tt = np.linspace(0, 1, 6)
                fp = hp[None, :] + fd[None, :] * (0.05 + 0.1 * tt)[:, None] + np.array([0, 0, 1.0]) * (0.02 + 0.13 * tt ** 1.5)[:, None]
                col = P2["banana"] if h > 0 else P2["banana_ripe"]
                B.tubes("fruit", fp[None], (0.018 * np.sin(np.pi * (0.15 + 0.7 * tt)) + 0.006)[None], jit(R, col, 1, 0.06), sides=6)
        bud = P[-1] + np.array([0, 0, -0.08])
        B.inst("berry", G.sphere(10, 8, squash=1.8), np.eye(3)[None], bud[None], np.array([[0.05, 0.05, 0.05]]), P2["banana_bud"][None])

    # ------------------------------------------------------------------------------------------------ wild plants --
    def bush_frame(self, r, n, H, W, col, ends_per=2, mat="wood", off=(0.0, 0.0)):
        """Arching stems from one crown out over a dome (shared by the berry bramble, sage and the cocoon shrub);
        returns the points along them where leaves and fruit go."""
        c = self.cu / 2
        cx, cy = c + off[0], c + off[1]
        pts = []
        for k in range(n):
            a = k * 2.4 + r.uniform(-0.3, 0.3)
            el = r.uniform(0.5, 1.35)
            L = r.uniform(0.7, 1.0) * max(H, W)
            s = np.linspace(0, 1, 7)
            d = np.array([np.cos(a), np.sin(a), 0.0])
            P = np.array([cx, cy, -0.01])[None, :] + d[None, :] * (W * np.cos(el) * s * 1.1)[:, None] + np.array([0, 0, 1.0]) * (H * np.sin(el) * (s * 1.4 - 0.55 * s ** 2))[:, None]
            self.B.tubes(mat, P[None], np.linspace(0.012, 0.004, 7)[None], col, sides=5)
            pts += list(P[2:])
        return np.array(pts)

    def wild_berries(self):
        B, R = self.B, self.rng(140)
        pts = self.bush_frame(R, 14, 0.62, 0.42, P2["berry_cane"])
        leaflet = G.leaf("ovate", 6, 5, droop=0.15, fold=0.15, serr=0.12)
        for p in pts:   # three-leaflet leaves
            a = R.uniform(0, 6.3)
            for j, (rot, sz) in enumerate(((0, 0.085), (1.0, 0.07), (-1.0, 0.07))):
                f = np.array([np.cos(a + rot), np.sin(a + rot), R.uniform(-0.1, 0.4)])
                B.inst("leaf", leaflet, G.frames(f[None]), (p + R.normal(0, 0.02, 3))[None], np.array([[sz, sz * 0.9, sz]]),
                       jit(R, P2["berry_leaf"], 1, 0.12))
        # clusters of blackberries (with a few red, unripe ones) on the outside
        ctr = np.array([self.cu / 2, self.cv / 2, 0.3])
        pick = R.choice(len(pts), 34, replace=False)
        for i in pick:
            p = pts[i] + G.unit(pts[i] - ctr) * 0.05
            nb = R.integers(2, 5)
            bp = p[None, :] + R.normal(0, 0.025, (nb, 3))
            ripe = R.uniform(size=nb) < 0.7
            cols = np.where(ripe[:, None], P2["blackberry"], P2["raspberry"])
            B.inst("berry", G.sphere(8, 6, squash=1.2), G.rot_z(R.uniform(0, 6.3, nb)), bp, np.full((nb, 3), 0.017), cols * jit(R, np.ones(3), nb, 0.1))

    def nightshade(self):
        """Nightshade (owner 2026-12-20: replaces sage, "it can look the same"): the sage model under a new name."""
        B, R = self.B, self.rng(150)
        pts = self.bush_frame(R, 18, 0.38, 0.4, lin("#7a6a54"))
        tpl = G.leaf("ovate", 6, 5, droop=0.1, fold=0.25, curl=0.05)
        for p in pts:
            nl = 3
            a = R.uniform(0, 6.3, nl)
            f = np.stack([np.cos(a), np.sin(a), R.uniform(0.0, 0.6, nl)], 1)
            sz = R.uniform(0.06, 0.085, nl)
            B.inst("velvet", tpl, G.frames(f), p[None, :] + R.normal(0, 0.015, (nl, 3)), np.stack([sz, sz * 0.75, sz], 1), jit(R, P2["sage_leaf"], nl, 0.1))
        for k in range(6):     # violet flower spikes
            p = pts[R.integers(len(pts))]
            top = p + np.array([R.normal(0, 0.03), R.normal(0, 0.03), R.uniform(0.18, 0.26)])
            B.tubes("stem", np.array([[p, top]]), 0.003, lin("#7a8a6a"), sides=3)
            nfl = 10
            tt = np.linspace(0.35, 1.0, nfl)
            fp = p[None, :] + (top - p)[None, :] * tt[:, None] + R.normal(0, 0.008, (nfl, 3))
            B.inst("petal", G.sphere(6, 4, squash=0.8), G.rot_z(R.uniform(0, 6.3, nfl)), fp, np.full((nfl, 3), 0.011), jit(R, P2["sage_flower"], nfl, 0.1))

    def mushroom(self, kind, x, y, h, cap, r):
        """Chanterelle (a golden funnel with a wavy rim) or morel (a honeycombed cone on a pale stem): one lathe each."""
        if kind == "chanterelle":
            prof = [(cap * 0.22, -0.01), (cap * 0.24, h * 0.4), (cap * 0.45, h * 0.75), (cap * 0.85, h * 0.95), (cap, h), (cap * 0.9, h * 1.02),
                    (cap * 0.45, h * 0.9), (cap * 0.15, h * 0.86)]
            tpl = G.lathe(prof, 18, wave=0.09, waves=5, seed=int(r.integers(99)))
            self.B.inst("mushroom", tpl, G.rot_z(np.array([r.uniform(0, 6.3)])), np.array([[x, y, 0.0]]), 1.0, jit(r, P2["chanterelle"], 1, 0.06))
        else:
            st = [(cap * 0.5, -0.01), (cap * 0.55, h * 0.35)]
            self.B.inst("mushroom", G.lathe(st + [(cap * 0.45, h * 0.36)], 10), G.rot_z(np.array([0.0])), np.array([[x, y, 0.0]]), 1.0, P2["morel_stem"][None])
            prof = [(cap * 0.95, h * 0.33), (cap * 1.0, h * 0.5), (cap * 0.85, h * 0.72), (cap * 0.55, h * 0.9), (cap * 0.12, h * 1.0), (0.0, h * 1.01)]
            tpl = G.lathe(prof, 14)
            n = len(tpl.V)
            pit = (np.sin(tpl.V[:, 2] / max(h, 1e-6) * 40 + np.arctan2(tpl.V[:, 1], tpl.V[:, 0]) * 3) * np.sin(np.arctan2(tpl.V[:, 1], tpl.V[:, 0]) * 9 + tpl.V[:, 2] * 60)) > 0.1
            tpl.C = np.where(pit[:, None], 0.55, 1.15) * np.ones((n, 3))
            self.B.inst("morel", tpl, G.rot_z(np.array([r.uniform(0, 6.3)])), np.array([[x, y, 0.0]]), 1.0, jit(r, P2["morel"], 1, 0.06))

    def chanterelle(self):
        R, c = self.rng(160), self.cu / 2
        for k in range(15):
            a, rr = k * 2.4, 0.0 if k == 0 else 0.42 * np.sqrt((k + R.uniform(0, 0.8)) / 15)
            self.mushroom("chanterelle", c + np.cos(a) * rr, c + np.sin(a) * rr, R.uniform(0.07, 0.12), R.uniform(0.055, 0.09), R)

    def morel(self):
        R, c = self.rng(170), self.cu / 2
        for k in range(11):
            a, rr = k * 2.4, 0.0 if k == 0 else 0.4 * np.sqrt((k + R.uniform(0, 0.8)) / 11)
            self.mushroom("morel", c + np.cos(a) * rr, c + np.sin(a) * rr, R.uniform(0.12, 0.19), R.uniform(0.035, 0.05), R)

    def cattail(self):
        B, R, c = self.B, self.rng(180), self.cu / 2
        n = 46
        a = R.uniform(0, 6.3, n)
        rr = np.sqrt(R.uniform(0, 1, n)) * 0.3
        bx, by = c + np.cos(a) * rr, c + np.sin(a) * rr
        L = R.uniform(1.1, 1.65, n)
        lean = G.unit(np.stack([np.cos(a), np.sin(a), 0 * a], 1)) * R.uniform(0.05, 0.25, (n, 1))
        K = 7
        s = np.linspace(0, 1, K)[None, :, None]
        P = np.stack([bx, by, np.full(n, -0.01)], 1)[:, None, :] + np.array([0, 0, 1.0]) * L[:, None, None] * s + lean[:, None, :] * L[:, None, None] * s ** 2
        W = 0.011 * (1 - s[..., 0] ** 1.5) + 0.0015
        side = np.cross(np.stack([np.cos(a), np.sin(a), 0 * a], 1), [0, 0, 1.0])
        B.ribbons("leaf", P, np.broadcast_to(W, (n, K)), side, jit(R, P2["cattail_leaf"], n, 0.14), fold=0.35)
        for k in range(7):     # flower stalks with the brown heads
            a2, r2 = R.uniform(0, 6.3), R.uniform(0, 0.18)
            x, y = c + np.cos(a2) * r2, c + np.sin(a2) * r2
            h = R.uniform(1.2, 1.5)
            top = np.array([x + R.normal(0, 0.04), y + R.normal(0, 0.04), h])
            B.tubes("stem", np.linspace([x, y, -0.01], top, 5)[None], 0.006, P2["cattail_leaf"] * 0.9, sides=4)
            hb = top - np.array([0, 0, 0.2])
            B.tubes("velvet", np.linspace(hb, top - np.array([0, 0, 0.02]), 5)[None], np.array([0.018, 0.026, 0.027, 0.026, 0.02])[None], jit(R, P2["cattail_head"], 1, 0.06), sides=8)
            B.tubes("stem", np.array([[top - [0, 0, 0.02], top + [0, 0, 0.12]]]), 0.0025, lin("#8a7a4a"), sides=3)

    def skunk_cabbage(self):
        B, R, c = self.B, self.rng(190), self.cu / 2
        tpl = G.leaf("paddle", 18, 9, droop=0.32, fold=0.25, curl=0.16, veins=0.12)
        for k in range(12):
            a = k * 2.4 + R.uniform(-0.2, 0.2)
            el = R.uniform(0.55, 1.05)
            f = np.array([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)])
            sz = R.uniform(0.42, 0.6)
            B.inst("leaf", tpl, G.frames(f[None]), np.array([[c + np.cos(a) * 0.04, c + np.sin(a) * 0.04, 0.0]]), np.array([[sz, sz * 0.95, sz]]),
                   jit(R, P2["skunk_leaf"], 1, 0.12))
        spathe = G.leaf("ovate", 8, 7, droop=-0.35, fold=0.9, curl=0.3)
        for k in range(2):
            a = R.uniform(0, 6.3)
            p = np.array([c + np.cos(a) * 0.12, c + np.sin(a) * 0.12, 0.0])
            f = np.array([np.cos(a) * 0.25, np.sin(a) * 0.25, 1.0])
            B.inst("petal", spathe, G.frames(f[None]), p[None], np.array([[0.32, 0.22, 0.32]]), P2["spathe"][None])
            B.tubes("velvet", np.array([[p + [0, 0, 0.04], p + f * 0.12 + [0, 0, 0.04]]]), 0.022, P2["spadix"], sides=8)

    def aloe(self):
        B, R, c = self.B, self.rng(200), self.cu / 2
        tpl = G.fleshy(0.24, 0.1, 0.18)
        n = len(tpl.V)
        spots = (np.random.default_rng(3).uniform(size=n) < 0.12)
        tpl.C = np.where(spots[:, None], P2["aloe_spot"] / P2["aloe"], 1.0) * np.ones((n, 3))
        for k in range(22):
            a = k * 2.4
            el = 0.35 + 0.8 * (1 - k / 22) ** 1.5 * 0 + R.uniform(0.2, 0.9) * (0.5 + 0.5 * k / 22)
            f = np.array([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)])
            sz = (0.42 - 0.22 * k / 22) * R.uniform(0.9, 1.1)
            B.inst("fleshy", tpl, G.frames(f[None]), np.array([[c, c, 0.0]]), np.array([[sz, sz, sz]]), jit(R, P2["aloe"], 1, 0.08))
        top = np.array([c + 0.05, c - 0.03, 0.78])
        B.tubes("stem", np.linspace([c, c, 0.05], top, 5)[None], 0.008, lin("#8a8a5a"), sides=4)
        nf = 18
        tt = np.linspace(0.0, 1.0, nf)
        fp = top[None, :] + np.stack([R.normal(0, 0.02, nf), R.normal(0, 0.02, nf), 0.12 * tt], 1)
        B.inst("petal", G.sphere(6, 4, squash=2.2), G.rot_z(R.uniform(0, 6.3, nf)), fp, np.full((nf, 3), 0.011), jit(R, P2["aloe_flower"], nf, 0.08))

    def prickly_pear(self):
        B, R, c = self.B, self.rng(210), self.cu / 2
        pad = G.sphere(12, 10)
        pads = []

        def grow_pad(base, d, sz, depth):
            centre = base + d * sz * 0.9
            M = G.frames(d[None], up=np.cross(d, [0.3, 1.0, 0.0])[None] + 1e-4)
            B.inst("fleshy", pad, M, centre[None], np.array([[sz, sz * 0.75, 0.05]]), jit(R, P2["pear_pad"], 1, 0.1))
            pads.append((centre, d, sz, M[0]))
            if depth == 0:
                return
            for k in range(R.integers(1, 3)):
                nd = G.unit(d + np.array([R.normal(0, 0.6), R.normal(0, 0.6), 0.5]))
                grow_pad(centre + d * sz * 0.75, nd, sz * R.uniform(0.75, 0.9), depth - 1)

        for k in range(3):
            a = k * 2.1 + R.uniform(-0.3, 0.3)
            grow_pad(np.array([c, c, 0.0]), G.unit(np.array([np.cos(a) * 0.5, np.sin(a) * 0.5, 1.0])), 0.17, 2)
        for (p, d, sz, M) in pads:    # areoles with short spines
            na = 10
            u = R.uniform(-0.75, 0.75, (na, 2))
            side, nrm = M[:, 1], M[:, 2]
            ap = p[None, :] + d[None, :] * u[:, 0:1] * sz + side[None, :] * u[:, 1:2] * sz * 0.7
            ap = ap + 0 * nrm
            for sg in (-1, 1):
                q = ap + nrm[None, :] * sg * 0.04 * np.sqrt(np.clip(1 - (u ** 2).sum(1, keepdims=True), 0.05, 1))
                B.tubes("spine", np.stack([q, q + nrm[None, :] * sg * 0.03 + R.normal(0, 0.01, (na, 3))], 1), 0.0015, P2["spine"], sides=3)
        top = sorted(pads, key=lambda t: -t[0][2])[:5]
        for (p, d, sz, M) in top:      # fruit on the upper pads' rims, a flower or two
            for j in range(R.integers(2, 4)):
                fp = p + d * sz * 0.95 + np.array([R.normal(0, 0.06), R.normal(0, 0.06), 0.02])
                B.inst("fruit", G.sphere(10, 8, squash=1.3), np.eye(3)[None], fp[None], np.array([[0.032, 0.032, 0.032]]), jit(R, P2["pear_fruit"], 1, 0.08))
        p, d, sz, M = top[0]
        up = np.array([[0, 0, 1.0]])
        B.inst("petal", flower_template(8), G.frames(np.array([[1.0, 0, 0]]), up=up), (p + d * sz + [0.05, 0, 0.05])[None], np.array([[0.05, 0.05, 0.05]]), P2["pear_flower"][None])

    def desert_truffle(self):
        B, R, c = self.B, self.rng(220), self.cu / 2
        # the heaved, cracked sand where the truffles push up (part of the plant: it is how they are found)
        res = 1 / 60
        x = np.arange(c - 0.44, c + 0.44 + 1e-9, res)
        X, Y = np.meshgrid(x, x, indexing="ij")
        d = np.hypot(X - c, Y - c) / 0.44
        Z = 0.075 * np.clip(1 - d, 0, 1) ** 1.5 - 0.012
        ang = np.arctan2(Y - c, X - c)
        crack = (np.abs(np.sin(ang * 5 + d * 2)) < 0.12) & (d < 0.8)
        C = np.where(crack[..., None], lin("#a88a5e"), P2["sand"])
        B.grid("lawn", X, Y, Z, C)
        for k in range(6):
            a, rr = k * 1.7 + 0.4, 0.0 if k == 0 else R.uniform(0.1, 0.24)
            p = np.array([c + np.cos(a) * rr, c + np.sin(a) * rr, 0.0])
            sz = R.uniform(0.06, 0.09)
            p[2] = 0.075 * max(0.0, 1 - rr / 0.44) ** 1.5 - sz * 0.2
            B.inst("tuber", G.rock(seed=int(R.integers(9)), n=14), G.rot_z(np.array([a])), p[None], np.array([[sz, sz * 0.9, sz * 0.85]]),
                   jit(R, P2["truffle"] if k else P2["truffle_dk"], 1, 0.1))
        # the low rockrose they grow with, white flowered
        pts = self.bush_frame(R, 11, 0.32, 0.26, lin("#7a6650"), off=(0.26, 0.18))
        tpl = G.leaf("lance", 6, 5, droop=0.1, fold=0.2)
        for p in pts:
            a = R.uniform(0, 6.3, 3)
            f = np.stack([np.cos(a), np.sin(a), R.uniform(0.1, 0.6, 3)], 1)
            B.inst("velvet", tpl, G.frames(f), p[None, :] + R.normal(0, 0.012, (3, 3)), np.full((3, 3), 0.07), jit(R, P2["rockrose"], 3, 0.1))
        for k in range(5):
            p = pts[R.integers(len(pts))] + np.array([0, 0, 0.02])
            B.inst("petal", flower_template(5), G.frames(np.array([[1.0, 0, 0]]), up=np.array([[0, 0, 1.0]])), p[None], np.full((1, 3), 0.045), P2["rockrose_flower"][None])

    def ginseng(self):
        B, R, c = self.B, self.rng(230), self.cu / 2
        leaflet = G.leaf("ovate", 6, 5, droop=0.12, fold=0.12, serr=0.1)
        for pl, (dx, dy, scl) in enumerate(((0.0, 0.0, 1.0), (0.13, -0.09, 0.75), (-0.11, 0.11, 0.65))):
            x, y = c + dx, c + dy
            H = 0.42 * scl
            top = np.array([x, y, H])
            B.tubes("stem", np.linspace([x, y, -0.01], top, 4)[None], 0.006 * scl + 0.002, lin("#6a7a3a"), sides=4)
            for k in range(3):     # a whorl of three leaves, five leaflets each
                a = k * 2.09 + R.uniform(-0.2, 0.2)
                d = np.array([np.cos(a), np.sin(a), 0.1])
                pet = top + d * 0.14 * scl
                B.tubes("stem", np.array([[top, pet]]), 0.003, lin("#6a7a3a"), sides=3)
                for j, (rot, sz) in enumerate(((0, 0.15), (0.55, 0.13), (-0.55, 0.13), (1.1, 0.08), (-1.1, 0.08))):
                    f = np.array([np.cos(a + rot), np.sin(a + rot), 0.12])
                    B.inst("leaf", leaflet, G.frames(f[None]), pet[None], np.array([[sz, sz * 0.8, sz]]) * scl, jit(R, P2["ginseng_leaf"], 1, 0.1))
            if scl == 1.0:     # the bright red berry cluster on its own stalk
                bt = top + np.array([0.0, 0.0, 0.14])
                B.tubes("stem", np.array([[top, bt]]), 0.0025, lin("#6a7a3a"), sides=3)
                nb = 16
                bp = bt[None, :] + G.unit(R.normal(0, 1, (nb, 3))) * 0.022
                B.inst("berry", G.sphere(8, 6), np.repeat(np.eye(3)[None], nb, 0), bp, np.full((nb, 3), 0.012), jit(R, P2["ginseng_berry"], nb, 0.06))

    def silk_cocoon(self):
        B, R = self.B, self.rng(240)
        pts = self.bush_frame(R, 12, 0.6, 0.38, P2["twig"])
        tpl = G.leaf("heart", 7, 5, droop=0.18, fold=0.1, serr=0.08)
        keep = R.uniform(size=len(pts)) < 0.7
        for p in pts[keep]:
            a = R.uniform(0, 6.3, 2)
            f = np.stack([np.cos(a), np.sin(a), R.uniform(-0.1, 0.4, 2)], 1)
            sz = R.uniform(0.08, 0.11, 2)
            B.inst("leaf", tpl, G.frames(f), p[None, :] + R.normal(0, 0.015, (2, 3)), np.stack([sz, sz, sz], 1), jit(R, P2["twig_leaf"], 2, 0.12))
        pick = R.choice(len(pts), 9, replace=False)
        for i in pick:   # white cocoons hung in loose silk
            p = pts[i] + np.array([0, 0, -0.03])
            a = R.uniform(0, 6.3)
            f = np.array([np.cos(a), np.sin(a), R.uniform(-0.6, 0.6)])
            B.inst("cocoon", G.sphere(10, 8, squash=1.0), G.frames(f[None]), p[None], np.array([[0.04, 0.025, 0.025]]), jit(R, P2["cocoon"], 1, 0.03))
            for j in range(3):
                q = pts[R.integers(len(pts))]
                if np.linalg.norm(q - p) < 0.18:
                    B.tubes("twine", np.array([[p, (p + q) / 2 + [0, 0, -0.02], q]]), 0.0012, P2["cocoon"], sides=3)

    def blood_moss(self):
        B, R, c = self.B, self.rng(250), self.cu / 2
        B.inst("stone", G.rock(seed=7, n=16), G.rot_z(np.array([0.6])), np.array([[c, c, 0.02]]), np.array([[0.3, 0.24, 0.22]]), P2["stone"][None])
        # dense crimson cushions over the stone and round its foot: thousands of tiny fronds
        n = 9000
        u = R.uniform(0, 6.3, n)
        rr = np.sqrt(R.uniform(0, 1, n)) * 0.46
        x, y = c + np.cos(u) * rr, c + np.sin(u) * rr
        ex = ((x - c) / 0.3) ** 2 + ((y - c) / 0.24) ** 2
        z = np.where(ex < 1, 0.02 + 0.13 * np.sqrt(np.clip(1 - ex, 0, 1)), -0.005)
        h = R.uniform(0.012, 0.03, n)
        K = 3
        s = np.linspace(0, 1, K)[None, :, None]
        nrm = G.unit(np.stack([(x - c) * 0.8, (y - c) * 0.8, np.ones(n)], 1))
        P = np.stack([x, y, z], 1)[:, None, :] + nrm[:, None, :] * h[:, None, None] * s + R.normal(0, 0.004, (n, 1, 3)) * s
        W = 0.0035 * (1 - s[..., 0]) + 0.0012
        tip = R.uniform(size=n)
        col = P2["moss_dk"] + (P2["moss_tip"] - P2["moss_dk"]) * tip[:, None] ** 0.6
        a = R.uniform(0, 6.3, n)
        B.ribbons("moss", P, np.broadcast_to(W, (n, K)), np.stack([np.cos(a), np.sin(a), 0 * a], 1), col, fold=0.3)
        m = 260     # spore stalks with dark capsules
        idx = R.choice(n, m, replace=False)
        p0 = P[idx, -1]
        p1 = p0 + nrm[idx] * R.uniform(0.04, 0.07, (m, 1))
        B.tubes("stem", np.stack([p0, p1], 1), 0.0012, P2["moss_tip"] * 0.8, sides=3)
        B.inst("berry", G.sphere(6, 4, squash=1.6), np.repeat(np.eye(3)[None], m, 0), p1, np.full((m, 3), 0.004), jit(R, lin("#3a0810"), m, 0.1))
