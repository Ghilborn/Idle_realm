"""Every plant of the game as one sprite model on its own tile(s) (owner list 2026-12-20).

    Farmable grasses   wheat, flax, jute, hops, barley                young, maturing, mature
    Farmable crops     tomatoes, potatoes, cotton, onions, garlic,    young, maturing, mature
                       grapes
    Farmable fruiting  apple, peach, banana                           sapling, grown (no fruit), grown with fruit
    Wild plants        wild berries, nightshade, chanterelle,         mature only
                       cattail root,
                       morel, skunk cabbage, aloe,
                       desert truffle, ginseng, silk cocoon, blood moss

Owner round 4 (2026-12-20): date palm and prickly pear dropped (the owner has models); the banana has its own
sapling (a pup); grapes, hops, tomatoes, cotton and the fruiting plants are one model when maturing and mature, the
fruit a sprite of its own over it (`Plant.FR`, rendered with the plant as a holdout); potatoes one model, recoloured
when mature; bigger features everywhere (the game is zoomed out); onions and garlic one big plant per tile;
mushrooms single, the desert truffle a recoloured chanterelle.

Owner rules (2026-12-20): one young model shared by every grass and crop, one sapling shared by every fruiting
plant; parts reused wherever plants are alike (farm_hd's grain, leaf, fruit and tree builders; onions and garlic
share one allium; the mushrooms share one lathe); every plant fills one tile, fruiting plants four (2 x 2); a tree's
model carries no ground; one facing for every plant, two for the fruiting plants.

The ground drawn round a plant here (the tilled field tile, grass, sand, marsh, forest floor) is preview context
only, not part of the plant: `Plant(...).build(context=False)` gives the plant alone.

    Plant(name, stage="mature", facing=0).build()  ->  farm_geo.Batches (and Plant.FR: the fruit, for split plants)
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
    "banana": ("fruit", "Banana plant", 2, "lawn"),
    "wild_berries": ("wild", "Wild berries", 1, "lawn"), "nightshade": ("wild", "Nightshade", 1, "lawn"),
    "chanterelle": ("wild", "Chanterelle", 1, "forest"), "cattail": ("wild", "Cattail root", 1, "marsh"),
    "morel": ("wild", "Morel", 1, "forest"), "skunk_cabbage": ("wild", "Skunk cabbage", 1, "marsh"),
    "aloe": ("wild", "Aloe", 1, "sand"),
    "desert_truffle": ("wild", "Desert truffle", 1, "sand"), "ginseng": ("wild", "Ginseng", 1, "forest"),
    "silk_cocoon": ("wild", "Silk cocoon", 1, "lawn"), "blood_moss": ("wild", "Blood moss", 1, "forest"),
    # the shared young models and the fields (ground tiles)
    "young": ("shared", "Young (every grass and crop)", 1, "field"),
    "sapling": ("shared", "Sapling (apple and peach)", 2, "lawn"),
    "field": ("field", "Tilled field", 3, "field"), "desert_field": ("field", "Desert field", 3, "desert_field"),
}
SPLIT = ("tomatoes", "cotton", "hops", "grapes", "apple", "peach", "banana")    # fruit drawn as a sprite of its own
STAGE_NAMES = {"grass": ("Young", "Maturing", "Mature"), "crop": ("Young", "Maturing", "Mature"),
               "fruit": ("Sapling", "Grown, no fruit", "Grown, with fruit")}

P2 = {k: lin(v) for k, v in dict(
    sprout="#6cae3e", sprout_dk="#3f7a26", onion_leaf="#5f9a6a", onion_dry="#b5a15e", onion_bulb="#c58a3e",
    onion_skin="#e0b46a", garlic_leaf="#6a9e58", garlic_bulb="#efe8dc", garlic_purple="#9a6a8a",
    banana_stem="#7ea04a", banana_leaf="#4e9a36", banana_dry="#9a7a46", banana="#b8cc48",
    banana_ripe="#e8c840", banana_bright="#ffe02a", banana_bud="#6a2440", berry_cane="#7a3a34", berry_leaf="#3e7a2e", blackberry="#1e1020",
    raspberry="#b8203a", sage_leaf="#8aa48a", sage_flower="#8a6ad0", chanterelle="#f0a63a", chanterelle_dk="#c47a1e",
    cattail_leaf="#5e8a3a", cattail_head="#5a3420", morel="#b89a6e", morel_dk="#5a4430", morel_stem="#ece2cc",
    skunk_leaf="#3e8a2a", spathe="#f2d230", spadix="#9aa83a", aloe="#7a9e7a", aloe_spot="#b8d0b0", aloe_flower="#e8642a",
    sand="#d8bc8a",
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
            self.spec = dict(rows=1, per_u=1, per_v=1, ridge=0.035, hill=0.04)
            self.sp = 1.0
        if name in SPLIT and self.s > 0:     # one model for maturing and mature: the grown plant, its fruit apart
            self.split = True
            self.s = 2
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
        elif n == "banana" and s == 0:
            self.banana_pup()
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
            if self.split:      # owner round 4: bigger leaves and much bigger, brighter fruit
                cfg.update(lsz=cfg["lsz"] * 1.3, nleaf=int(cfg["nleaf"] * 0.62), fr=0.105 if n == "apple" else 0.13,
                           nfr=34 if n == "apple" else 28)
            sub, subf, B0 = G.Batches(), G.Batches(), self.B
            self.B, self.fruit_to = sub, subf
            self.tree(self.rng(70), np.array([c, c, 0.0]), n, cfg)
            self.B, self.fruit_to = B0, None
            G.absorb(self.B, sub, 0.8, (c, c, 0.0))      # a crown about two tiles across
            G.absorb(self.FR, subf, 0.8, (c, c, 0.0))
        elif n in ("onions", "garlic"):     # owner: as drawn, but 30% smaller
            sub, B0 = G.Batches(), self.B
            self.B = sub
            self.allium(n == "garlic")
            self.B = B0
            G.absorb(self.B, sub, 0.7, (c, c, float(self.gz(c, c))))
        elif n in ("chanterelle", "morel", "desert_truffle"):
            self.mushroom_one(n)
        elif self.group == "wild" and n not in ("cattail", "blood_moss"):
            # every plant fills its tile (owner 2026-12-20): drawn, then scaled up about its foot to span the tile
            sub, B0 = G.Batches(), self.B
            self.B = sub
            getattr(self, n)()
            self.B = B0
            V = np.concatenate([p[0] for lst in sub.parts.values() for p in lst])
            lo, hi = np.percentile(V, 3, axis=0), np.percentile(V, 97, axis=0)      # a stray leaf tip does not count
            ext = max(hi[0] - lo[0], hi[1] - lo[1])
            G.absorb(self.B, sub, float(np.clip(1.05 / max(ext, 1e-3), 1.0, 2.2)), (c, c, 0.0))
        else:
            getattr(self, n)()
        if self.facing:
            G.rotate_z(self.B, math.pi / 2 * self.facing, (c, c, 0.0))
            G.rotate_z(self.FR, math.pi / 2 * self.facing, (c, c, 0.0))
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
        """Onions and garlic share one plant, one to a tile (owner round 4: one big plant, easy to read): a bulb in
        the soil and its leaves (round hollow tubes for onions, flat straps from a short stem for garlic).
        Maturing: upright blue-green leaves, the bulb swelling at the surface (garlic with a curling flower stalk).
        Mature: the leaves yellow and fall over, the bulb sitting up out of the soil, its papery skin showing."""
        B, st, r = self.B, self.s, self.rng(110)
        c = self.cu / 2
        z0 = float(self.gz(c, c))
        if garlic:
            bsz = 0.2                       # owner: the mature plant the same size as the maturing one
            tpl = GARLIC
            bcol = P2["garlic_bulb"]
        else:
            bsz = 0.22
            tpl = ONION
            bcol = lin("#d8c890") if st == 1 else P2["onion_bulb"]
        show = 1.0 if st == 2 else 0.6                  # how much of the bulb is out of the soil
        bz = z0 - bsz * (1 - show) * 0.85
        B.inst("garlic" if garlic else "fruit", tpl, G.rot_z(np.array([r.uniform(0, 6.3)])), np.array([[c, c, bz]]),
               np.array([[bsz, bsz, bsz]]), jit(r, bcol, 1, 0.04))
        top = np.array([c, c, bz + bsz * (0.95 if not garlic else 0.9)])
        if st == 2:      # roots showing under a lifted bulb, dry and wiry
            n = 14
            a = r.uniform(0, 6.3, n)
            p0 = np.stack([c + np.cos(a) * bsz * 0.25, c + np.sin(a) * bsz * 0.25, np.full(n, bz - bsz * 0.75)], 1)
            p1 = p0 + np.stack([np.cos(a) * 0.07, np.sin(a) * 0.07, np.full(n, -0.03)], 1)
            B.tubes("leaf_dry", np.stack([p0, (p0 + p1) / 2 + np.array([0, 0, -0.02]), p1], 1), 0.0025, lin("#d8c8a0"), sides=3)
        if garlic:       # the short false stem the leaves come from
            hs = 0.22 if st == 1 else 0.12
            B.tubes("stem" if st == 1 else "leaf_dry", np.linspace(top - [0, 0, 0.03], top + [0, 0, hs], 5)[None],
                    np.linspace(0.045, 0.033, 5)[None], P2["garlic_leaf"] * 1.1 if st == 1 else lin("#b8a46a"), sides=10)
        nl = 8 if st == 1 else 7
        for k in range(nl):
            a = k * 2.4 + r.uniform(-0.25, 0.25)
            d = np.array([np.cos(a), np.sin(a), 0.0])
            s = np.linspace(0, 1, 12)
            if st == 1:
                L = r.uniform(0.85, 1.1)
                el = r.uniform(1.0, 1.4)
                bend = 0.28
                col = P2["garlic_leaf"] if garlic else P2["onion_leaf"]
                col = col * (1.08 if k % 3 == 0 else 1.0)
            else:
                L = r.uniform(0.48, 0.6)                # owner: shorter than the maturing leaves
                el = r.uniform(0.15, 0.55)              # fallen over
                bend = 0.7
                col = [lin("#c8b468"), lin("#b09a52"), lin("#9aa24e"), lin("#d2bc78")][k % 4]
            base = top + (np.array([0, 0, (0.04 + 0.025 * k) * (0.22 if st == 1 else 0.12) / 0.22]) if garlic else 0)
            P = base[None, :] + d[None, :] * (L * np.cos(el) * s + bend * 0.3 * L * s ** 2)[:, None] \
                + np.array([0, 0, 1.0]) * (L * np.sin(el) * s - bend * 0.55 * L * s ** 2)[:, None]
            P[:, 2] = np.maximum(P[:, 2], self.gz(P[:, 0], P[:, 1]) + 0.012)
            mat = "leaf" if st == 1 else "leaf_dry"
            if garlic:
                W = 0.042 * (1 - s ** 2.2) + 0.004
                B.ribbons(mat, P[None], W[None], np.cross(d, [0, 0, 1.0])[None], jit(r, col, 1, 0.08), fold=0.35)
            else:
                B.tubes(mat, P[None], (0.034 * (1 - 0.8 * s ** 1.5) + 0.003)[None], jit(r, col, 1, 0.08), sides=8)
        if not garlic and st == 2:      # the dry neck where the leaves have folded
            B.tubes("leaf_dry", np.array([[top - [0, 0, 0.02], top + [0, 0, 0.05], top + [0.02, 0.01, 0.07]]]),
                    np.array([[0.045, 0.03, 0.016]]), P2["onion_skin"], sides=8)
        if garlic and st == 1:   # a scape curling into a loop, the pointed bud at its tip
            tt = np.linspace(0, 1, 30)
            hs = top + [0, 0, 0.2]
            P = np.stack([hs[0] + 0.15 * np.sin(tt * 4.4), hs[1] - 0.15 * (1 - np.cos(tt * 4.4)), hs[2] + 0.7 * tt - 0.15 * tt ** 3], 1)
            B.tubes("stem", P[None], 0.01, P2["garlic_leaf"] * 1.15, sides=6)
            d = G.unit(P[-1] - P[-3])
            B.inst("garlic", G.sphere(10, 8, squash=1.0), G.frames(d[None]), (P[-1] + d * 0.03)[None], np.array([[0.075, 0.03, 0.03]]),
                   jit(r, lin("#c8d8a8"), 1, 0.05))

    # ------------------------------------------------------------------------------------------------- banana --
    def palm_trunk(self, r, x, y, H, r0, r1, col, scars=True):
        """The banana's stem (and its pup's): a tube with ringed leaf scars (old frond bases on the palm)."""
        K = 24
        t = np.linspace(0, 1, K)
        P = np.stack([x + 0.04 * np.sin(t * 2.2) * H, y + 0.02 * np.sin(t * 1.7) * H, -0.02 + H * t], 1)
        R = r0 + (r1 - r0) * t
        if scars:
            R = R * (1 + 0.08 * (np.arange(K) % 2))
        cols = col[None, :] * (1 + 0.12 * ((np.arange(K) % 2) - 0.5))[:, None]
        self.B.tubes("bark" if scars else "stem", P[None], R[None], cols[None], sides=12)
        return P[-1]

    def banana(self):
        B, R, st = self.B, self.rng(130), self.s
        c = self.cu / 2
        H = 1.55 + 1.33     # owner 2026-12-20 (voxel previews): the plant 60% taller (2.21 -> 3.54 high), fruit the same size
        top = self.palm_trunk(R, c, c, H, 0.13, 0.09, P2["banana_stem"], scars=False)
        leaves = [G.leaf("oblong", 26, 9, droop=0.3, fold=0.1, curl=0.05, veins=0.13, tears=t, seed=t) for t in (2, 4, 6)]
        leaf = leaves[0]
        nl = 10
        for k in range(nl):
            ang = k * 2.4 + R.uniform(-0.2, 0.2)
            old = k >= nl - 2
            if old:            # owner: no dead leaves hanging down
                continue
            el = R.uniform(0.6, 1.15) if not old else R.uniform(-0.9, -0.5)
            d = np.array([np.cos(ang) * np.cos(el), np.sin(ang) * np.cos(el), np.sin(el)])
            pet = top + d * 0.2
            B.tubes("stem", np.array([[top - [0, 0, 0.05], pet]]), 0.02, P2["banana_stem"], sides=5)
            f = G.unit(np.array([np.cos(ang), np.sin(ang), np.sin(el) * 0.9]))
            sz = R.uniform(1.15, 1.4) * (0.8 if old else 1.0)
            col = P2["banana_dry"] if old else P2["banana_leaf"]
            B.inst("leaf" if not old else "leaf_dry", leaves[k % 3], G.frames(f[None]), pet[None], np.array([[sz, sz * 1.1, sz]]), jit(R, col, 1, 0.1))
        # two young suckers at the foot, round the back, clear of the bunch
        for k in range(2):
            a = 1.9 + 1.3 * k + R.uniform(-0.2, 0.2) - math.pi / 2 * self.facing
            p = np.array([c + np.cos(a) * 0.22, c + np.sin(a) * 0.22, 0.0])
            B.tubes("stem", np.linspace(p - [0, 0, 0.02], p + [0, 0, 0.35], 4)[None], 0.04, P2["banana_stem"] * 1.1, sides=8)
            for j in range(3):
                aa = a + j * 2.1
                f = np.array([np.cos(aa), np.sin(aa), 1.4])
                B.inst("leaf", leaf, G.frames(f[None]), (p + [0, 0, 0.3])[None], np.array([[0.4, 0.45, 0.4]]), jit(R, P2["banana_leaf"] * 1.1, 1, 0.1))
        if st < 2:
            return
        FB = self.fb(B)
        # the bunch (owner round 4: big and bright, turned to the front): a stalk arching out and down, hands of
        # fat fingers curving up, the maroon bud at its end
        # turned so it faces the camera in both facings (owner: hidden in facing 2), a little to the left in that one
        a = (-0.55, -1.05)[self.facing % 2] - math.pi / 2 * self.facing
        d = np.array([np.cos(a), np.sin(a), 0.0])
        s = np.linspace(0, 1, 14)
        P = top[None, :] + d[None, :] * (0.85 * np.sin(s * 1.5))[:, None] + np.array([0, 0, 1.0]) * (0.08 - 0.8 * s ** 1.4)[:, None]
        FB.tubes("stem", P[None], (0.034 - 0.012 * s)[None], P2["banana_stem"] * 0.85, sides=8)
        finger = BANANA
        for h in range(5):
            q = 0.28 + 0.13 * h
            hp = np.array([np.interp(q, s, P[:, k]) for k in range(3)])
            tg = G.unit(np.array([np.interp(q + 0.02, s, P[:, k]) for k in range(3)]) - hp)
            nfg = 8 - (h // 2)
            ang = np.linspace(-1.5, 1.5, nfg) + R.uniform(-0.08, 0.08, nfg) + a + 0.25 * (h % 2 - 0.5)
            fd = np.stack([np.cos(ang), np.sin(ang), np.full(nfg, 0.55)], 1)
            fd = G.unit(fd - (fd @ tg)[:, None] * tg[None, :] * 0.5)
            sz = (0.5 - 0.035 * h) * R.uniform(0.92, 1.05, nfg)
            # each finger: out from the stalk, then curving up (the template is bent along +x, curving to +z)
            up = np.tile([0, 0, 1.0], (nfg, 1))
            col = np.where((R.uniform(size=nfg) < 0.9)[:, None], P2["banana_bright"], P2["banana_ripe"])
            FB.inst("fruit", finger, G.frames(fd, up=up), hp[None, :] + fd * 0.025, np.stack([sz, sz, sz], 1), col * jit(R, np.ones(3), nfg, 0.05))
        bud = P[-1] + np.array([0, 0, -0.1])
        FB.tubes("stem", np.array([[P[-1], bud]]), 0.016, P2["banana_stem"] * 0.8, sides=6)
        FB.inst("petal", BUD, np.eye(3)[None], bud[None], np.array([[0.1, 0.1, 0.1]]), P2["banana_bud"][None])

    def banana_pup(self):
        """The banana's own young plant (owner round 4): a pup cut from a clump, a short stem with a few broad young
        leaves held up and the next one still rolled like a cigar."""
        B, R = self.B, self.rng(135)
        c = self.cu / 2
        top = self.palm_trunk(R, c, c, 0.5, 0.07, 0.05, P2["banana_stem"] * 1.08, scars=False)
        leaf = G.leaf("oblong", 22, 9, droop=0.22, fold=0.14, curl=0.05, veins=0.13, tears=1, seed=3)
        for k, (ang, el, sz) in enumerate(((0.3, 0.75, 0.62), (2.6, 0.95, 0.68), (4.4, 0.7, 0.58), (1.5, 1.2, 0.5))):
            d = np.array([np.cos(ang) * np.cos(el), np.sin(ang) * np.cos(el), np.sin(el)])
            pet = top + d * 0.08 - [0, 0, 0.04 * k]
            B.tubes("stem", np.array([[top - [0, 0, 0.08 + 0.04 * k], pet]]), 0.014, P2["banana_stem"], sides=5)
            f = G.unit(np.array([np.cos(ang), np.sin(ang), np.sin(el) * 1.1]))
            B.inst("leaf", leaf, G.frames(f[None]), pet[None], np.array([[sz, sz * 1.1, sz]]), jit(R, P2["banana_leaf"] * 1.12, 1, 0.08))
        cig = np.linspace(top, top + [0.02, -0.01, 0.34], 6)       # the next leaf, still rolled
        B.tubes("leaf", cig[None], np.linspace(0.026, 0.006, 6)[None], P2["banana_leaf"] * 1.3, sides=8)
        B.inst("stone", G.rock(seed=3, n=12), G.rot_z(np.array([0.4])), np.array([[c + 0.14, c - 0.12, -0.01]]), np.array([[0.05, 0.04, 0.03]]), PAL["soil"][None])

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
        pts = self.bush_frame(R, 10, 0.7, 0.5, P2["berry_cane"])
        leaflet = G.leaf("ovate", 9, 7, droop=0.15, fold=0.15, serr=0.12)
        for p in pts:   # three-leaflet leaves (owner round 4: bigger leaves, bigger berries, fewer of both)
            a = R.uniform(0, 6.3)
            for j, (rot, sz) in enumerate(((0, 0.135), (1.0, 0.11), (-1.0, 0.11))):
                f = np.array([np.cos(a + rot), np.sin(a + rot), R.uniform(-0.1, 0.4)])
                B.inst("leaf", leaflet, G.frames(f[None]), (p + R.normal(0, 0.02, 3))[None], np.array([[sz, sz * 0.9, sz]]),
                       jit(R, P2["berry_leaf"], 1, 0.12))
        # clusters of blackberries (with a few red, unripe ones) on the outside
        ctr = np.array([self.cu / 2, self.cv / 2, 0.3])
        far = np.argsort(-np.linalg.norm((pts - ctr) * np.array([1, 1, 0.7]), axis=1))[:30]
        pick = R.choice(far, 15, replace=False)
        for i in pick:
            p = pts[i] + G.unit(pts[i] - ctr) * 0.08
            nb = R.integers(2, 4)
            bp = p[None, :] + R.normal(0, 0.035, (nb, 3))
            ripe = R.uniform(size=nb) < 0.7
            cols = np.where(ripe[:, None], P2["blackberry"], P2["raspberry"])
            B.inst("berry", DRUPES, G.frames(np.tile([[0, 0, -1.0]], (nb, 1)) + R.normal(0, 0.3, (nb, 3))), bp, np.full((nb, 3), 0.03),
                   cols * jit(R, np.ones(3), nb, 0.1))
            B.inst("leaf", G.star(5, 0.4, 0.2), G.rot_z(R.uniform(0, 6.3, nb)), bp + np.array([0, 0, 0.03]), np.full((nb, 3), 0.022),
                   jit(R, P2["berry_leaf"], nb, 0.1))

    def nightshade(self):
        """Nightshade (owner 2026-12-20: replaces sage, "it can look the same"): the sage model under a new name."""
        B, R = self.B, self.rng(150)
        pts = self.bush_frame(R, 12, 0.38, 0.4, lin("#7a6a54"))
        tpl = G.leaf("ovate", 9, 7, droop=0.1, fold=0.25, curl=0.05)
        for p in pts:      # owner round 4: bigger leaves, fewer
            nl = 2
            a = R.uniform(0, 6.3, nl)
            f = np.stack([np.cos(a), np.sin(a), R.uniform(0.0, 0.6, nl)], 1)
            sz = R.uniform(0.1, 0.13, nl)
            B.inst("velvet", tpl, G.frames(f), p[None, :] + R.normal(0, 0.015, (nl, 3)), np.stack([sz, sz * 0.75, sz], 1), jit(R, P2["sage_leaf"], nl, 0.1))
        for k in range(6):     # violet flower spikes
            p = pts[R.integers(len(pts))]
            top = p + np.array([R.normal(0, 0.03), R.normal(0, 0.03), R.uniform(0.2, 0.28)])
            B.tubes("stem", np.array([[p, top]]), 0.004, lin("#7a8a6a"), sides=4)
            nfl = 7
            tt = np.linspace(0.35, 1.0, nfl)
            fp = p[None, :] + (top - p)[None, :] * tt[:, None] + R.normal(0, 0.01, (nfl, 3))
            B.inst("petal", G.sphere(8, 6, squash=0.85), G.rot_z(R.uniform(0, 6.3, nfl)), fp, np.full((nfl, 3), 0.019), jit(R, P2["sage_flower"], nfl, 0.1))

    def mushroom_one(self, name):
        """One big mushroom to a tile (owner round 4: a single mushroom, not a patch). The chanterelle and the
        desert truffle are one model (owner: the desert one recoloured); the morel its own."""
        B, R, c = self.B, self.rng(160), self.cu / 2
        if name == "morel":
            B.inst("mushroom", MOREL_STEM, G.rot_z(np.array([0.5])), np.array([[c, c, 0.0]]), 1.0, P2["morel_stem"][None])
            B.inst("morel", MOREL_CAP, G.rot_z(np.array([0.5])), np.array([[c, c, 0.0]]), 1.0, jit(R, P2["morel"], 1, 0.04))
        else:
            col = P2["chanterelle"] if name == "chanterelle" else lin("#d4ae7c")
            B.inst("mushroom", CHANTERELLE, G.rot_z(np.array([0.9])), np.array([[c, c, 0.0]]), 1.0, col[None])
        # a few things at its foot: needles or grit, so it stands in its ground
        n = 26
        a, rr = R.uniform(0, 6.3, n), R.uniform(0.12, 0.3, n)
        f = np.stack([np.cos(a2 := R.uniform(0, 6.3, n)), np.sin(a2), np.zeros(n)], 1)
        T = np.stack([c + np.cos(a) * rr, c + np.sin(a) * rr, np.full(n, -0.006)], 1)
        if name == "desert_truffle":
            B.inst("stone", G.rock(seed=4), G.rot_z(a), T, np.stack([R.uniform(0.01, 0.025, n)] * 3, 1) * np.array([1, 0.8, 0.6]), jit(R, lin("#c8a878"), n, 0.15))
        else:
            B.inst("leaf_dry", G.leaf("narrow", 4, 3, droop=0.0, fold=0.2), G.frames(f), T, np.stack([R.uniform(0.08, 0.14, n), np.full(n, 0.06), np.full(n, 0.06)], 1),
                   jit(R, lin("#9a6a38"), n, 0.2))

    def cattail(self):
        B, R, c = self.B, self.rng(180), self.cu / 2
        n = 40
        a = R.uniform(0, 6.3, n)
        rr = np.sqrt(R.uniform(0, 1, n)) * 0.3
        bx, by = c + np.cos(a) * rr, c + np.sin(a) * rr
        L = R.uniform(1.1, 1.65, n)
        lean = G.unit(np.stack([np.cos(a), np.sin(a), 0 * a], 1)) * R.uniform(0.05, 0.25, (n, 1))
        K = 7
        s = np.linspace(0, 1, K)[None, :, None]
        P = np.stack([bx, by, np.full(n, -0.01)], 1)[:, None, :] + np.array([0, 0, 1.0]) * L[:, None, None] * s + lean[:, None, :] * L[:, None, None] * s ** 2
        W = 0.019 * (1 - s[..., 0] ** 1.5) + 0.002
        side = np.cross(np.stack([np.cos(a), np.sin(a), 0 * a], 1), [0, 0, 1.0])
        B.ribbons("leaf", P, np.broadcast_to(W, (n, K)), side, jit(R, P2["cattail_leaf"], n, 0.14), fold=0.35)
        for k in range(5):     # flower stalks with the brown heads (owner round 4: fat, easy to see)
            a2, r2 = R.uniform(0, 6.3), R.uniform(0, 0.18)
            x, y = c + np.cos(a2) * r2, c + np.sin(a2) * r2
            h = R.uniform(1.2, 1.5)
            top = np.array([x + R.normal(0, 0.04), y + R.normal(0, 0.04), h])
            B.tubes("stem", np.linspace([x, y, -0.01], top, 5)[None], 0.008, P2["cattail_leaf"] * 0.9, sides=5)
            hb = top - np.array([0, 0, 0.3])
            B.tubes("velvet", np.linspace(hb, top - np.array([0, 0, 0.02]), 7)[None], np.array([0.03, 0.044, 0.048, 0.049, 0.048, 0.044, 0.032])[None],
                    jit(R, P2["cattail_head"], 1, 0.06), sides=12)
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
            B.inst("petal", spathe, G.frames(f[None]), p[None], np.array([[0.42, 0.29, 0.42]]), P2["spathe"][None])
            B.tubes("velvet", np.array([[p + [0, 0, 0.04], p + f * 0.16 + [0, 0, 0.04]]]), 0.03, P2["spadix"], sides=8)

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
        B.inst("petal", G.sphere(8, 6, squash=2.2), G.rot_z(R.uniform(0, 6.3, nf)), fp, np.full((nf, 3), 0.017), jit(R, P2["aloe_flower"], nf, 0.08))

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
                for j, (rot, sz) in enumerate(((0, 0.22), (0.6, 0.19), (-0.6, 0.19), (1.15, 0.11), (-1.15, 0.11))):
                    f = np.array([np.cos(a + rot), np.sin(a + rot), 0.12])
                    B.inst("leaf", leaflet, G.frames(f[None]), pet[None], np.array([[sz, sz * 0.8, sz]]) * scl, jit(R, P2["ginseng_leaf"], 1, 0.1))
            if scl == 1.0:     # the bright red berry cluster on its own stalk
                bt = top + np.array([0.0, 0.0, 0.14])
                B.tubes("stem", np.array([[top, bt]]), 0.0025, lin("#6a7a3a"), sides=3)
                nb = 14
                bp = bt[None, :] + G.unit(R.normal(0, 1, (nb, 3)) + [0, 0, 0.4]) * 0.04
                B.inst("berry", G.sphere(10, 8), np.repeat(np.eye(3)[None], nb, 0), bp, np.full((nb, 3), 0.022), jit(R, P2["ginseng_berry"], nb, 0.06))

    def silk_cocoon(self):
        B, R = self.B, self.rng(240)
        pts = self.bush_frame(R, 12, 0.6, 0.38, P2["twig"])
        tpl = G.leaf("heart", 7, 5, droop=0.18, fold=0.1, serr=0.08)
        keep = R.uniform(size=len(pts)) < 0.45
        for p in pts[keep]:
            a = R.uniform(0, 6.3, 2)
            f = np.stack([np.cos(a), np.sin(a), R.uniform(-0.1, 0.4, 2)], 1)
            sz = R.uniform(0.13, 0.17, 2)
            B.inst("leaf", tpl, G.frames(f), p[None, :] + R.normal(0, 0.015, (2, 3)), np.stack([sz, sz, sz], 1), jit(R, P2["twig_leaf"], 2, 0.12))
        pick = R.choice(len(pts), 6, replace=False)
        for i in pick:   # white cocoons hung in loose silk
            p = pts[i] + np.array([0, 0, -0.03])
            a = R.uniform(0, 6.3)
            f = np.array([np.cos(a), np.sin(a), R.uniform(-0.6, 0.6)])
            B.inst("cocoon", COCOON, G.frames(f[None]), p[None], np.array([[0.07, 0.044, 0.044]]), jit(R, P2["cocoon"], 1, 0.03))
            for j in range(3):
                q = pts[R.integers(len(pts))]
                if np.linalg.norm(q - p) < 0.18:
                    B.tubes("twine", np.array([[p, (p + q) / 2 + [0, 0, -0.02], q]]), 0.0012, P2["cocoon"], sides=3)

    def blood_moss(self):
        B, R, c = self.B, self.rng(250), self.cu / 2
        B.inst("stone", G.rock(seed=7, n=16), G.rot_z(np.array([0.6])), np.array([[c, c, 0.02]]), np.array([[0.3, 0.24, 0.22]]), P2["stone"][None])
        # dense crimson cushions over the stone and round its foot: thousands of tiny fronds
        n = 5200
        u = R.uniform(0, 6.3, n)
        rr = np.sqrt(R.uniform(0, 1, n)) * 0.46
        x, y = c + np.cos(u) * rr, c + np.sin(u) * rr
        ex = ((x - c) / 0.3) ** 2 + ((y - c) / 0.24) ** 2
        z = np.where(ex < 1, 0.02 + 0.13 * np.sqrt(np.clip(1 - ex, 0, 1)), -0.005)
        h = R.uniform(0.02, 0.05, n)
        K = 3
        s = np.linspace(0, 1, K)[None, :, None]
        nrm = G.unit(np.stack([(x - c) * 0.8, (y - c) * 0.8, np.ones(n)], 1))
        P = np.stack([x, y, z], 1)[:, None, :] + nrm[:, None, :] * h[:, None, None] * s + R.normal(0, 0.004, (n, 1, 3)) * s
        W = 0.006 * (1 - s[..., 0]) + 0.0018
        tip = R.uniform(size=n)
        col = P2["moss_dk"] + (P2["moss_tip"] - P2["moss_dk"]) * tip[:, None] ** 0.6
        a = R.uniform(0, 6.3, n)
        B.ribbons("moss", P, np.broadcast_to(W, (n, K)), np.stack([np.cos(a), np.sin(a), 0 * a], 1), col, fold=0.3)
        m = 140     # spore stalks with dark capsules
        idx = R.choice(n, m, replace=False)
        p0 = P[idx, -1]
        p1 = p0 + nrm[idx] * R.uniform(0.06, 0.1, (m, 1))
        B.tubes("stem", np.stack([p0, p1], 1), 0.002, P2["moss_tip"] * 0.8, sides=3)
        B.inst("berry", G.sphere(6, 4, squash=1.6), np.repeat(np.eye(3)[None], m, 0), p1, np.full((m, 3), 0.008), jit(R, lin("#3a0810"), m, 0.1))


# ------------------------------------------------------------------------------------------------- templates --
def tube_tpl(P, R, sides, C=None, cap=True):
    """A closed tube template along the polyline P (K, 3) with radii R (K,) (fruit fingers, stems)."""
    K = len(P)
    tg = np.gradient(P, axis=0)
    tg = G.unit(tg)
    ref = np.where(np.abs(tg[:, 2:3]) > 0.9, np.array([1.0, 0, 0]), np.array([0, 0, 1.0]))
    n = G.unit(np.cross(tg, ref))
    b = np.cross(tg, n)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    V = P[:, None, :] + R[:, None, None] * (np.cos(a)[None, :, None] * n[:, None, :] + np.sin(a)[None, :, None] * b[:, None, :])
    V = V.reshape(-1, 3)
    Q = [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j]
         for i in range(K - 1) for j in range(sides)]
    T = []
    if cap:
        V = np.concatenate([V, P[:1], P[-1:]])
        c0, c1 = len(V) - 2, len(V) - 1
        T = [[c0, (j + 1) % sides, j] for j in range(sides)] + [[c1, (K - 1) * sides + j, (K - 1) * sides + (j + 1) % sides] for j in range(sides)]
    Cv = np.ones((len(V), 3)) if C is None else C
    return G.Tpl(V, Q, T, Cv)


def banana_template():
    """One banana: length 1 along +x, curving up, five-sided, thick in the middle; green at the stalk end and a
    dark tip."""
    K = 14
    t = np.linspace(0, 1, K)
    P = np.stack([t, np.zeros(K), 0.28 * t ** 2], 1)
    R = 0.1 * np.sin(np.pi * np.clip(0.06 + 0.9 * t, 0, 1)) ** 0.55 + 0.02
    R[-1] = 0.02
    sides = 5
    C = np.repeat(np.ones(K), sides)[:, None] * np.ones(3)
    tt = np.repeat(t, sides)
    green = np.clip(1 - tt / 0.15, 0, 1)
    C = C * (1 - 0.6 * green[:, None] * (1 - lin("#8aa83a") / lin("#f0d040")))
    C[tt > 0.96] = 0.28
    C = np.concatenate([C, [[0.7, 0.8, 0.5]], [[0.25, 0.22, 0.2]]])
    return tube_tpl(P, R, sides, C)


def onion_template():
    """An onion bulb, unit size: round with a drawn-out neck, faint lengthwise stripes in the papery skin."""
    t = G.sphere(24, 16, squash=0.9)
    V = t.V.copy()
    top = np.clip(V[:, 2] / 0.9, 0, 1)
    shr = 1 - 0.75 * top ** 3
    V[:, :2] *= shr[:, None]
    V[:, 2] += 0.35 * top ** 4
    ph = np.arctan2(V[:, 1], V[:, 0])
    C = np.ones_like(V) * (0.92 + 0.08 * np.abs(np.sin(ph * 9)))[:, None] * (0.85 + 0.25 * top)[:, None]
    return G.Tpl(V, t.Q, t.T, C)


def garlic_template():
    """A garlic bulb, unit size: eight cloves bulging round a pointed top, purple streaks in the white skin."""
    t = G.sphere(32, 16, squash=0.85)
    V = t.V.copy()
    ph = np.arctan2(V[:, 1], V[:, 0])
    top = np.clip(V[:, 2] / 0.85, 0, 1)
    k = 1 + 0.09 * np.abs(np.sin(ph * 4)) - 0.04
    V[:, :2] *= (k * (1 - 0.7 * top ** 2.5))[:, None]
    V[:, 2] += 0.3 * top ** 4
    streak = (np.abs(np.sin(ph * 4)) < 0.25) & (V[:, 2] > -0.3)
    C = np.where(streak[:, None], lin("#c8a0c0") / lin("#efe8dc"), 1.0) * np.ones_like(V)
    return G.Tpl(V, t.Q, t.T, C)


def chanterelle_template():
    """A chanterelle about 0.62 tall with a cap 0.5 across: a stout stem flaring into a funnel, a wavy rim
    rolled under, and blunt false gills running down from the rim onto the stem."""
    h, cap = 0.5, 0.32
    prof = [(0.09, -0.01), (0.085, h * 0.12), (0.09, h * 0.26), (0.11, h * 0.4), (0.145, h * 0.54), (0.19, h * 0.67),
            (0.245, h * 0.8), (cap * 0.97, h * 0.92), (cap, h * 0.98), (cap * 0.95, h * 1.02), (cap * 0.8, h * 1.0),
            (cap * 0.55, h * 0.93), (cap * 0.3, h * 0.84), (cap * 0.1, h * 0.79), (0.0, h * 0.785)]
    t = G.lathe(prof, 72, wave=0.13, waves=5, seed=4)
    n = 72
    V = t.V.copy()
    ph = np.arctan2(V[:, 1], V[:, 0])
    ring = np.repeat(np.arange(len(prof)), n)
    under = (ring >= 2) & (ring <= 7)
    ridge = np.abs(np.sin(ph * 15 + 0.25 * np.sin(ph * 4)))
    V[under, :2] *= (1 + 0.035 * (ridge[under] - 0.5))[:, None]
    C = np.ones_like(V)
    C[under] = (0.86 + 0.18 * ridge[under])[:, None] * np.array([1.06, 1.02, 0.9])
    C[ring <= 1] = np.array([1.05, 1.0, 0.82])
    C[ring >= 9] *= (0.92 + 0.1 * np.sin(ph[ring >= 9] * 3 + V[ring >= 9, 0] * 20))[:, None]
    C[ring >= 12] *= 0.88
    return G.Tpl(V, t.Q, t.T, C)


def morel_templates():
    """A morel about 0.8 tall: a pale hollow stem, swollen at the foot, and a tall cone of a cap honeycombed with
    deep pits between pale ridges."""
    stem = G.lathe([(0.105, -0.01), (0.11, 0.05), (0.09, 0.15), (0.085, 0.25), (0.09, 0.3), (0.07, 0.31)], 28)
    rng = np.random.default_rng(9)
    stem.V[:, :2] *= (1 + 0.04 * rng.standard_normal(len(stem.V)))[:, None]
    n, rows = 60, 26
    z = np.linspace(0.27, 0.92, rows)
    q = (z - 0.27) / 0.65
    r0 = 0.19 * np.sin(np.pi * np.clip(0.12 + 0.88 * q, 0, 1)) ** 0.7 * (1 - 0.55 * q) + 0.01
    r0[-1] = 0.0
    t = G.lathe(list(zip(r0, z)), n)
    V = t.V.copy()
    ph = np.arctan2(V[:, 1], V[:, 0])
    zz = V[:, 2]
    rib = np.abs(np.sin(ph * 5 + 1.2 * np.sin(zz * 14)))                     # wavy lengthwise ribs
    cross = np.abs(np.sin(zz * 30 + 1.5 * np.sin(ph * 10)))                  # irregular cross ribs
    pit = np.clip(np.minimum(rib, cross) * 1.6, 0, 1) ** 1.5                 # 0 on a ridge, 1 deep in a pit
    V[:, :2] *= (1 - 0.22 * pit)[:, None]
    C = np.ones_like(V) * (1.25 - 0.75 * pit)[:, None]
    C *= np.where(pit[:, None] > 0.5, np.array([0.85, 0.8, 0.75]), 1.0)
    return stem, G.Tpl(V, t.Q, t.T, C)


def drupes_template():
    """A blackberry, unit size: little shiny drupelets packed over a short egg."""
    import farm_hd as _FH
    k = np.arange(26)
    z = 1 - 2 * (k + 0.5) / 26
    a = k * 2.39996
    rr = np.sqrt(1 - z ** 2)
    pts = np.stack([np.cos(a) * rr * 0.8, np.sin(a) * rr * 0.8, z * 1.0], 1)
    return _FH.merge([G.Tpl(G.sphere(6, 5).V * 0.32 + p, G.sphere(6, 5).Q, G.sphere(6, 5).T) for p in pts])


ONION, GARLIC, BANANA = onion_template(), garlic_template(), banana_template()
DRUPES = drupes_template()


def cocoon_template():
    """A silk cocoon along +x: a peanut-waisted oval wrapped in fine crossing silk (the colour factor)."""
    t = G.sphere(18, 12)
    V = t.V.copy()
    V[:, 1:] *= (1 - 0.1 * np.exp(-(V[:, 0] / 0.25) ** 2))[:, None]
    ph = np.arctan2(V[:, 2], V[:, 1])
    C = np.ones_like(V) * (0.92 + 0.08 * np.abs(np.sin(V[:, 0] * 14 + ph * 3)) * np.abs(np.sin(V[:, 0] * 11 - ph * 2)))[:, None]
    return G.Tpl(V, t.Q, t.T, C)


COCOON = cocoon_template()
BUD = G.Tpl(*(lambda t: (t.V * np.array([0.8, 0.8, 1.0]) * np.where(t.V[:, 2:3] < 0, 1.0, 1 + 0.6 * t.V[:, 2:3]) * [1, 1, 1], t.Q, t.T,
                         np.ones_like(t.V) * (0.8 + 0.25 * np.abs(np.sin(np.arctan2(t.V[:, 1], t.V[:, 0]) * 3)))[:, None]))(G.sphere(16, 12, squash=1.6)))
CHANTERELLE = chanterelle_template()
MOREL_STEM, MOREL_CAP = morel_templates()
