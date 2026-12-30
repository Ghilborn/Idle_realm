"""Builder for the tiered weapons (original, procedural). A weapon is a list of parts in real metres: the middle of the
grip at the origin, tip up +Z, blade width along X (docs/outfit_install_guide.md A1). `finish` joins the parts, unwraps
them, bakes colour / normal / ORM / glow sheets and writes the .glb the game hangs in the hero's hand.

    from forge import *
    w = Weapon("sword_t3"); w.blade(...); w.lathe(...); w.finish(out_dir)
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

TAU = math.tau

# Metal stays under three quarters, steel dark: the game has no surroundings to mirror, full metal turns black there and pale steel
# burns out to white in its sun.
# name: colour, second colour (blotches), roughness, metal, blotch size, bump depth, worn edge colour, glow
MATS = {
    "crude_iron": ((0.150, 0.146, 0.142), (0.150, 0.100, 0.070), 0.72, 0.75, 26, 0.55, (0.36, 0.34, 0.32), 0),
    "crude_edge": ((0.30, 0.295, 0.29), (0.20, 0.175, 0.155), 0.55, 0.85, 40, 0.40, (0.50, 0.48, 0.46), 0),
    "rag": ((0.21, 0.135, 0.075), (0.10, 0.062, 0.035), 0.92, 0.0, 50, 0.50, (0.33, 0.23, 0.14), 0),
    "cord": ((0.25, 0.155, 0.075), (0.13, 0.078, 0.036), 0.95, 0.0, 90, 0.40, (0.48, 0.38, 0.25), 0),
    "steel": ((0.27, 0.29, 0.32), (0.22, 0.235, 0.265), 0.42, 0.72, 14, 0.04, (0.52, 0.55, 0.59), 0),
    "steel_dark": ((0.095, 0.10, 0.12), (0.070, 0.075, 0.09), 0.38, 0.95, 18, 0.05, (0.50, 0.53, 0.58), 0),
    "brass": ((0.46, 0.255, 0.062), (0.34, 0.175, 0.040), 0.34, 0.60, 30, 0.05, (0.72, 0.48, 0.17), 0),
    "gold": ((0.64, 0.385, 0.085), (0.51, 0.29, 0.058), 0.34, 0.60, 30, 0.05, (0.72, 0.48, 0.17), 0),
    "leather": ((0.080, 0.028, 0.018), (0.045, 0.016, 0.012), 0.62, 0.0, 60, 0.25, (0.20, 0.085, 0.05), 0),
    "fine_gold": ((0.50, 0.295, 0.072), (0.30, 0.160, 0.036), 0.32, 0.60, 40, 0.12, (0.80, 0.56, 0.22), 0),
    "back_iron": ((0.120, 0.118, 0.118), (0.130, 0.070, 0.038), 0.70, 0.70, 22, 0.50, (0.30, 0.29, 0.28), 0),
    "beaten_iron": ((0.200, 0.196, 0.192), (0.200, 0.085, 0.032), 0.62, 0.70, 24, 0.50, (0.42, 0.40, 0.38), 0),
    "blue_drop": ((0.02, 0.10, 0.62), (0.03, 0.26, 0.92), 0.12, 0.0, 45, 0.0, (0.45, 0.72, 1.0), 0),
    "sapphire": ((0.02, 0.10, 0.62), (0.03, 0.26, 0.92), 0.12, 0.0, 45, 0.0, (0.45, 0.72, 1.0), 0),
    "godsteel": ((0.36, 0.39, 0.45), (0.28, 0.32, 0.41), 0.40, 0.66, 10, 0.02, (1.0, 0.98, 0.92), 0),
    "spike": ((0.36, 0.39, 0.45), (0.28, 0.32, 0.41), 0.40, 0.66, 10, 0.02, (1.0, 0.98, 0.92), 0),
    "flame": ((1.0, 0.42, 0.06), (0.85, 0.16, 0.02), 0.45, 0.0, 40, 0.10, (1.0, 0.72, 0.25), 0.9),
    "godgold": ((0.66, 0.42, 0.125), (0.54, 0.32, 0.085), 0.30, 0.55, 22, 0.03, (0.80, 0.58, 0.25), 0),
    "white_leather": ((0.30, 0.31, 0.40), (0.20, 0.21, 0.30), 0.55, 0.0, 60, 0.18, (0.60, 0.62, 0.72), 0),
    "light": ((0.015, 0.24, 0.90), (0.05, 0.48, 1.0), 0.30, 0.0, 30, 0.0, (0.35, 0.82, 1.0), 1.0),
    "rune": ((0.30, 0.78, 1.0), (0.42, 0.86, 1.0), 0.30, 0.0, 30, 0.0, (0.55, 0.92, 1.0), 0.9),
}


MATS.update({
    "rust_iron": ((0.215, 0.205, 0.195), (0.23, 0.075, 0.018), 0.74, 0.45, 24, 0.45, (0.36, 0.34, 0.32), 0),
    "stone": ((0.225, 0.210, 0.197), (0.150, 0.138, 0.128), 0.80, 0.10, 30, 0.35, (0.55, 0.53, 0.50), 0),
    "old_wood": ((0.27, 0.135, 0.055), (0.13, 0.060, 0.024), 0.85, 0.0, 34, 0.45, (0.42, 0.24, 0.11), 0),
    "cloth": ((0.23, 0.155, 0.090), (0.15, 0.098, 0.055), 0.95, 0.0, 60, 0.35, (0.54, 0.42, 0.28), 0),
    "steel_mid": ((0.150, 0.160, 0.185), (0.120, 0.128, 0.150), 0.45, 0.70, 18, 0.05, (0.26, 0.28, 0.31), 0),
    "bronze": ((0.190, 0.105, 0.045), (0.135, 0.072, 0.030), 0.45, 0.50, 40, 0.08, (0.40, 0.24, 0.10), 0),
    "godgold_dark": ((0.34, 0.19, 0.050), (0.25, 0.13, 0.034), 0.45, 0.45, 40, 0.08, (0.55, 0.35, 0.12), 0),
    "bone": ((0.46, 0.36, 0.22), (0.30, 0.215, 0.12), 0.70, 0.0, 34, 0.25, (0.66, 0.56, 0.39), 0),
    "wood": ((0.130, 0.050, 0.022), (0.075, 0.028, 0.013), 0.55, 0.0, 40, 0.20, (0.25, 0.11, 0.05), 0),
    "blue_steel": ((0.115, 0.150, 0.225), (0.080, 0.105, 0.170), 0.40, 0.60, 22, 0.05, (0.25, 0.32, 0.44), 0),
    "crystal": ((0.40, 0.50, 0.58), (0.28, 0.37, 0.46), 0.20, 0.0, 30, 0.0, (0.75, 0.83, 0.88), 0),
    "frost": ((0.26, 0.44, 0.60), (0.19, 0.34, 0.50), 0.25, 0.10, 26, 0.0, (0.55, 0.75, 0.88), 0),
    "bark": ((0.115, 0.058, 0.030), (0.060, 0.030, 0.018), 0.70, 0.0, 40, 0.30, (0.27, 0.155, 0.075), 0),
    "vine": ((0.250, 0.135, 0.058), (0.150, 0.075, 0.034), 0.60, 0.0, 40, 0.25, (0.46, 0.29, 0.14), 0),
    "antler": ((0.215, 0.120, 0.185), (0.130, 0.070, 0.115), 0.50, 0.0, 30, 0.10, (0.42, 0.29, 0.38), 0),
    "char": ((0.060, 0.050, 0.050), (0.034, 0.028, 0.030), 0.62, 0.10, 34, 0.30, (0.165, 0.130, 0.125), 0),
    "horn": ((0.095, 0.060, 0.056), (0.055, 0.036, 0.036), 0.50, 0.10, 34, 0.20, (0.235, 0.150, 0.135), 0),
    "lava": ((1.0, 0.24, 0.022), (0.34, 0.035, 0.008), 0.40, 0.0, 60, 0.0, (1.0, 0.55, 0.12), 0.75),
    "ember": ((0.85, 0.060, 0.010), (1.0, 0.18, 0.020), 0.20, 0.0, 18, 0.0, (1.0, 0.55, 0.12), 0.7),
    "amethyst": ((0.30, 0.13, 0.72), (0.16, 0.10, 0.55), 0.16, 0.0, 30, 0.0, (0.62, 0.42, 0.95), 0.12),
    "prism": ((0.55, 0.36, 0.95), (0.25, 0.62, 0.95), 0.14, 0.0, 26, 0.0, (0.85, 0.80, 1.0), 0.35),
    "emerald": ((0.035, 0.42, 0.17), (0.10, 0.62, 0.28), 0.16, 0.0, 26, 0.0, (0.45, 0.90, 0.60), 0.35),
    "ebony": ((0.045, 0.032, 0.042), (0.026, 0.019, 0.028), 0.45, 0.0, 40, 0.20, (0.125, 0.095, 0.120), 0),
    "royal": ((0.022, 0.050, 0.235), (0.014, 0.032, 0.160), 0.62, 0.0, 30, 0.10, (0.060, 0.100, 0.330), 0),
    "night": ((0.016, 0.022, 0.085), (0.010, 0.014, 0.052), 0.55, 0.0, 30, 0.05, (0.045, 0.060, 0.180), 0),
    "fur": ((0.022, 0.021, 0.023), (0.012, 0.012, 0.014), 0.80, 0.0, 60, 0.30, (0.060, 0.058, 0.062), 0),
    "white": ((0.72, 0.68, 0.60), (0.55, 0.51, 0.44), 0.75, 0.0, 60, 0.10, (0.85, 0.82, 0.76), 0),
    "page": ((0.62, 0.50, 0.32), (0.50, 0.39, 0.23), 0.85, 0.0, 26, 0.05, (0.72, 0.62, 0.44), 0),
    "page_edge": ((0.40, 0.30, 0.175), (0.24, 0.17, 0.095), 0.85, 0.0, 60, 0.30, (0.52, 0.42, 0.27), 0),
    "ink": ((0.070, 0.045, 0.028), (0.045, 0.030, 0.020), 0.85, 0.0, 30, 0.0, (0.12, 0.08, 0.05), 0),
    "patch_red": ((0.170, 0.075, 0.045), (0.110, 0.048, 0.030), 0.85, 0.0, 40, 0.25, (0.26, 0.14, 0.09), 0),
    "patch_blue": ((0.120, 0.130, 0.145), (0.080, 0.088, 0.100), 0.85, 0.0, 40, 0.25, (0.21, 0.22, 0.24), 0),
    "patch_green": ((0.170, 0.165, 0.080), (0.115, 0.112, 0.055), 0.85, 0.0, 40, 0.25, (0.27, 0.26, 0.15), 0),
    "sack": ((0.235, 0.150, 0.080), (0.150, 0.092, 0.048), 0.85, 0.0, 34, 0.30, (0.35, 0.25, 0.15), 0),
    "string": ((0.36, 0.25, 0.14), (0.22, 0.145, 0.075), 0.90, 0.0, 200, 0.40, (0.50, 0.40, 0.27), 0),
    "back_wood": ((0.150, 0.075, 0.034), (0.085, 0.040, 0.019), 0.75, 0.0, 30, 0.45, (0.27, 0.15, 0.07), 0),
    "strap": ((0.120, 0.048, 0.026), (0.070, 0.027, 0.016), 0.65, 0.0, 70, 0.35, (0.26, 0.12, 0.065), 0),
    "red_leather": ((0.175, 0.055, 0.028), (0.105, 0.032, 0.018), 0.58, 0.0, 60, 0.22, (0.34, 0.13, 0.07), 0),
    "gold_dark": ((0.330, 0.180, 0.040), (0.240, 0.125, 0.027), 0.50, 0.40, 40, 0.10, (0.40, 0.23, 0.08), 0),
    "damascus": ((0.31, 0.32, 0.34), (0.165, 0.174, 0.195), 0.42, 0.72, 15, 0.06, (0.88, 0.90, 0.93), 0),
    "night_leather": ((0.050, 0.055, 0.105), (0.030, 0.032, 0.065), 0.55, 0.0, 60, 0.18, (0.13, 0.14, 0.24), 0),
    "star": ((0.10, 0.50, 1.0), (0.30, 0.74, 1.0), 0.15, 0.0, 40, 0.0, (0.80, 0.96, 1.0), 0.9),
})
SPOTS = {"rust_iron": (10.0, -5.4)}  # blotches with a hard edge, over less of the piece: (gain, bias)
WAVES = {"damascus"}  # folded steel: flowing dark lines

# The real length each weapon must have, tier by tier the same (owner 2026-12-24: spears, bardiches, quarterstaffs and magic
# staffs are full length, however short a picture draws them). `finish` refuses anything more than 6 % off.
# No auras round any weapon (owner 2026-12-24): tier 4 shows its power in lit gems and runes only.
LENGTHS = {"sword": 0.95, "dagger": 0.35, "battle_axe": 0.75, "mace": 0.70, "spear": 2.62, "bardiche": 1.70, "quarterstaff": 2.16,
           "mage_staff": 2.04, "bow": 1.40, "wand": 0.30, "plate_shield": 0.96}


def shrink(ol, d):
    """An outline [(x, z)] drawn in by d all round."""
    P = np.array(ol, float)
    a, b = np.roll(P, 1, 0), np.roll(P, -1, 0)
    e1, e2 = P - a, b - P
    e1 /= np.linalg.norm(e1, axis=1)[:, None] + 1e-9
    e2 /= np.linalg.norm(e2, axis=1)[:, None] + 1e-9
    area = np.sum(P[:, 0] * b[:, 1] - b[:, 0] * P[:, 1])
    n = np.c_[-(e1 + e2)[:, 1], (e1 + e2)[:, 0]] * np.sign(area)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    k = np.clip(np.sum(n * np.c_[-e1[:, 1], e1[:, 0]], 1) * np.sign(area), 0.5, 1)
    return [tuple(q) for q in P + n * (d / k)[:, None]]


def both(right):
    """The right half of an outline, top to bottom, made whole."""
    return list(right) + [(-x, z) for x, z in right[::-1] if abs(x) > 1e-6]


def scroll(x, z, r, turns=1.25, a0=0.0, hand=1, n=11):
    """A curl of a vine, from its outer end inward."""
    t = np.linspace(0, 1, n)
    a = a0 + hand * turns * TAU * t
    q = r * (1 - 0.80 * t)
    return [(x + q_ * math.cos(a_), z + q_ * math.sin(a_)) for q_, a_ in zip(q, a)]


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def curve(pts, x):
    """Smooth (Catmull-Rom like) reading of [(x, y), ...]."""
    p = np.array(pts, float)
    m = np.gradient(p[:, 1], p[:, 0])
    i = np.clip(np.searchsorted(p[:, 0], x) - 1, 0, len(p) - 2)
    h = p[i + 1, 0] - p[i, 0]
    t = np.clip((x - p[i, 0]) / h, 0, 1)
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * p[i, 1] + (t ** 3 - 2 * t ** 2 + t) * h * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * p[i + 1, 1] + (t ** 3 - t ** 2) * h * m[i + 1])


def spline(pts, n):
    p = np.array(pts, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n)
    return np.stack([[curve(np.c_[s, p[:, k]], x) for x in q] for k in range(p.shape[1])], 1)


class Weapon:
    def __init__(self, name, seed=1):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name, self.parts, self.rng = name, [], np.random.default_rng(seed)
        self.fine = False  # parts made while this is on go into the picture sheets only, not into the model
        self.fines = []
        self.keep_fines = False
        self.picture = None  # paint.Picture: the surface is taken from the owner's picture
        self.warp = None  # bends every part as it is made: f(point) -> point (a shield's curve, a quiver's round)
        self.faces = (1, -1)  # which faces `strokes` and `kite` work on: -1 the front, 1 the back

    # ---- raw parts
    def mesh(self, V, F, mat, flat=False, bevel=0.0, mid=None, deep=None):
        """deep: the half depth, so that the picture can turn the corner on to an edge-on side (0: straight through; -1: such sides keep their own surface).
        mid: for a round part, the x of its axis at each point: the picture is wrapped round it instead of pressed through it."""
        if self.warp:
            V = [self.warp(np.array(v, float)) for v in V]
        if deep is None:
            deep = -1.0 if self.warp else float(max(abs(v[1]) for v in V))
        me = bpy.data.meshes.new(mat)
        me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
        for tag, v in (("mid", mid if mid is not None else [0.0] * len(V)), ("round", [float(mid is not None)] * len(V)), ("deep", [deep] * len(V))):
            me.attributes.new(tag, "FLOAT", "POINT").data.foreach_set("value", np.asarray(v, np.float32))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        if bevel:
            es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 0.6]
            bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(mat, me)
        bpy.context.collection.objects.link(o)
        me.materials.append(material(mat))
        for p in me.polygons:
            p.use_smooth = not flat
        if not flat:
            me.set_sharp_from_angle(angle=math.radians(38))
        (self.fines if self.fine else self.parts).append(o)
        return o

    def rings(self, R, mat, close=True, axis=False, **kw):
        """R: (n rings, m points, 3) lofted into a closed skin."""
        R = np.asarray(R, float)
        n, m = R.shape[:2]
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
        if close:
            F += [tuple(range(m))[::-1], tuple((n - 1) * m + j for j in range(m))]
        if axis:
            kw["mid"] = np.repeat(R[..., 0].mean(1), m) if axis is True else np.full(n * m, float(axis[0]))
        return self.mesh(R.reshape(-1, 3), F, mat, **kw)

    def lathe(self, prof, mat, seg=14, squash=1.0, at=(0, 0, 0), **kw):
        """prof: [(z, radius)], turned about Z; squash flattens it front to back."""
        a = np.arange(seg) / seg * TAU
        R = [np.stack([r * np.cos(a), r * squash * np.sin(a), np.full(seg, z)], 1) + at for z, r in prof]
        return self.rings(R, mat, axis=(at[0],), **kw)

    def tube(self, pts, rad, mat, n=28, seg=10, squash=1.0, **kw):
        """A bar along pts [(x, y, z)], rad: [(share 0..1, radius)]; squash: its depth (y) against its width."""
        P = spline(pts, n)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        up = np.array([0, 1.0, 0])
        a = np.arange(seg) / seg * TAU
        R = []
        for i in range(n):
            u = up - T[i] * (up @ T[i])
            if np.linalg.norm(u) < 0.2:  # running straight front to back: keep the last ring's own way up
                u = (last if i else np.array([0, 0, 1.0]))
                u = u - T[i] * (u @ T[i])
            u /= np.linalg.norm(u)
            last = u
            s = np.cross(T[i], u)
            r = max(float(curve(rad, i / (n - 1))), 1e-4)
            R.append(P[i] + r * (np.cos(a)[:, None] * s + squash * np.sin(a)[:, None] * u))
        d = np.abs(np.asarray(P[-1]) - P[0])
        return self.rings(R, mat, axis=bool(d[2] > 2 * d[0]), **kw)

    def slab(self, outline, thick, mat, y=0.0, bevel=0.0015, mirror=False, **kw):
        """A flat outline [(x, z)] given a thickness, with cut edges."""
        for sx in ((1, -1) if mirror else (1,)):
            p = [(sx * x, z) for x, z in outline]
            n = len(p)
            V = [(x, y - thick / 2, z) for x, z in p] + [(x, y + thick / 2, z) for x, z in p]
            F = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            self.mesh(V, F, mat, bevel=bevel, flat=True, **kw)

    def gem(self, at, r, mat, tall=1.0, deep=1.0, seg=8):
        prof = [(-tall * r, 0.02 * r), (-tall * r * 0.45, 0.80 * r), (0, r), (tall * r * 0.45, 0.80 * r), (tall * r, 0.02 * r)]
        self.lathe(prof, mat, seg=seg, squash=deep, at=at, flat=True)

    # ---- weapon pieces
    def blade(self, z0, z1, width, thick, mat, edge_mat, fuller=0.0, fuller_to=0.8, core=None, nicks=0.0, bend=0.0, n=70, cuts=(), rows=None):
        """width, thick: [(share, half size)] along the blade. fuller: its half width as a share of the blade's.
        core: a material laid in the fuller. nicks: how badly the edge is chipped."""
        ts = np.linspace(0, 1, n) if rows is None else np.array(rows)
        body, edges, cores = [], {1: [], -1: []}, []
        for t in ts:
            w, d = float(curve(width, t)), float(curve(thick, t))
            z, cx = z0 + (z1 - z0) * t, bend * t * t
            wl, wr = w, w
            if nicks and 0.03 < t < 0.97:
                wl *= 1 - nicks * (0.12 * self.rng.random() + self.rng.random() ** 9)
                wr *= 1 - nicks * (0.12 * self.rng.random() + self.rng.random() ** 9)
            for at, side, deep_, half_ in cuts:  # a chip out of the edge: (share, side, depth as a share of the width, half length)
                c_ = deep_ * max(0.0, 1 - abs(t - at) / half_)
                wr, wl = (wr * (1 - c_), wl) if side > 0 else (wr, wl * (1 - c_))
            f = fuller * float(1 - smooth(fuller_to - 0.06, fuller_to, t))
            deep = d * (1 - 0.6 * min(1.0, f / max(fuller, 1e-6)) if fuller else 1)
            half = [(0.70, 0.62), (f + 0.10, 1.0), (max(f, 0.02), 0.97)]
            ring = [(cx + wr * a, -d * b) for a, b in half] + [(cx, -deep)] + [(cx - wl * a, -d * b) for a, b in half[::-1]]
            ring += [(x, -y) for x, y in ring[::-1]]
            body.append([(x, y, z) for x, y in ring])
            for s, ww in ((1, wr), (-1, wl)):
                edges[s].append([(cx + s * ww * 0.69, -d * 0.62, z), (cx + s * ww, -d * 0.02, z), (cx + s * ww, d * 0.02, z), (cx + s * ww * 0.69, d * 0.62, z)])
            if core and f > 0.02:
                cores.append([(cx + w * f * 0.62, -deep * 1.25, z), (cx - w * f * 0.62, -deep * 1.25, z), (cx - w * f * 0.62, deep * 1.25, z), (cx + w * f * 0.62, deep * 1.25, z)])
        self.rings(body, mat)
        for s in (1, -1):
            self.rings(edges[s], edge_mat)
        if cores:
            self.rings(cores, core)

    def wrap(self, z0, z1, r, mat, turns, thick=0.003, wide=0.9, wobble=0.0, squash=0.8, seg=10):
        """A strip wound round the grip."""
        n = int(turns * seg)
        pitch = (z1 - z0) / turns
        R = []
        for i in range(n + 1):
            a = i / seg * TAU
            z = z0 + (z1 - z0) * i / n + wobble * self.rng.normal()
            c, s = math.cos(a), math.sin(a) * squash
            rr = r + wobble * 0.5 * self.rng.normal()
            h = pitch * wide / 2
            R.append([(c * (rr - thick), s * (rr - thick), z - h), (c * (rr + thick * 0.5), s * (rr + thick * 0.5), z - h * 0.8), (c * (rr + thick), s * (rr + thick), z),
                      (c * (rr + thick * 0.5), s * (rr + thick * 0.5), z + h * 0.8), (c * (rr - thick), s * (rr - thick), z + h)])
        self.rings(R, mat, axis=(0.0,))

    def strokes(self, lines, y, wide, mat, thick=0.0008):
        """Thin raised lines [(x, z), ...] on both faces of a blade at depth y."""
        for ln in lines:
            for (x0, z0), (x1, z1) in zip(ln, ln[1:]):
                d = np.array([x1 - x0, z1 - z0])
                L = np.linalg.norm(d)
                d = d / L
                q = np.array([-d[1], d[0]]) * wide / 2
                e = d * wide * 0.35
                c = [(x0 + q[0] - e[0], z0 + q[1] - e[1]), (x1 + q[0] + e[0], z1 + q[1] + e[1]), (x1 - q[0] + e[0], z1 - q[1] + e[1]), (x0 - q[0] - e[0], z0 - q[1] - e[1])]
                was, self.fine = self.fine, True
                for s in self.faces:
                    self.slab(c, thick, mat, y=s * y, bevel=0)
                self.fine = was

    def kite(self, x, z, wide, tall, base, high, mat, bezel=None):
        """A cut stone, pointed at its four ends, on both faces: half width, half height, where it sits, how far it stands."""
        for s in self.faces:
            V = [(x + wide, s * base, z), (x, s * base, z + tall), (x - wide, s * base, z), (x, s * base, z - tall)]
            V += [(x + (v[0] - x) * 0.42, s * (base + high), z + (v[2] - z) * 0.42) for v in V]
            self.mesh(V, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(4, 5, 6, 7), (3, 2, 1, 0)], mat, flat=True)
        if bezel:
            self.slab([(x + wide * 1.42, z), (x, z + tall * 1.36), (x - wide * 1.42, z), (x, z - tall * 1.36)], base * 2 + high * 0.7, bezel, bevel=0.0010)

    def engraved(self, outline, half, lines, rim=0.0026, wide=0.0025, gold="gold", ground="gold_dark"):
        """A gold plate with a dark sunk ground and scrollwork standing on it, both faces."""
        self.slab(outline, half * 2, gold, bevel=0.0012)
        self.fine = True
        self.slab(shrink(outline, rim), half * 2 + 0.0007, ground, bevel=0)
        self.fine = False
        self.strokes(lines, half + 0.0004, wide, gold, thick=0.0016)

    def cord(self, pts, r, mat="cord", n=20):
        self.tube(pts, [(0, r), (0.5, r * 1.05), (1, r * 0.8)], mat, n=max(6, n // 2), seg=5)

    def cone(self, p, d, r, length, mat, seg=5, **kw):
        """A spike from p along d."""
        p, d = np.array(p, float), np.array(d, float)
        d /= np.linalg.norm(d)
        self.tube([tuple(p), tuple(p + d * length * 0.5), tuple(p + d * length)], [(0, r), (0.5, r * 0.52), (1, r * 0.03)], mat, n=3, seg=seg, flat=True, **kw)

    def edge(self, inner, outer, half, mat):
        """A ground edge: from a body `half` thick along `inner` to a keen line along `outer` (both [(x, z)], as many points)."""
        self.rings([[(a[0], -half, a[1]), (b[0], -0.0004, b[1]), (b[0], 0.0004, b[1]), (a[0], half, a[1])] for a, b in zip(inner, outer)], mat)

    # ---- finishing
    def finish(self, out, size=None):
        size = size or (1024 if self.picture else 512)
        os.makedirs(out, exist_ok=True)
        def join(objs):
            bpy.ops.object.select_all(action="DESELECT")
            for o in objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = objs[0]
            bpy.ops.object.join()
            return bpy.context.object

        full = []  # everything, to be pictured on the plain model
        for o in self.parts + ([] if self.picture and not self.keep_fines else self.fines):
            c = o.copy()
            c.data = o.data.copy()
            bpy.context.collection.objects.link(c)
            full.append(c)
        for o in self.fines:
            bpy.data.objects.remove(o)
        full = join(full)
        ob = join(self.parts)
        ob.name = ob.data.name = self.name
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        unroll = dict(angle_limit=math.radians(60), island_margin=0.004, area_weight=0.6)
        zs = np.array([v.co.z for v in ob.data.vertices])
        if np.ptp(zs) > 1.0:  # a long weapon is unrolled in short bands, or its shaft would be one strip across an empty sheet
            bands = int(np.ptp(zs) / 0.3) + 1
            for b in range(bands):
                bpy.ops.mesh.select_all(action="DESELECT")
                bpy.ops.object.mode_set(mode="OBJECT")
                hit = 0
                for p in ob.data.polygons:
                    p.select = min(bands - 1, int((p.center.z - zs.min()) / np.ptp(zs) * bands)) == b
                    hit += p.select
                bpy.ops.object.mode_set(mode="EDIT")
                bpy.ops.mesh.select_mode(type="FACE")
                if hit:
                    bpy.ops.uv.smart_project(**unroll)
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.average_islands_scale()
            bpy.ops.uv.pack_islands(margin=0.004)
            bpy.ops.mesh.quads_convert_to_tris()
        else:
            bpy.ops.mesh.quads_convert_to_tris()
            bpy.ops.uv.smart_project(**unroll)
        bpy.ops.object.mode_set(mode="OBJECT")
        if self.picture:
            import paint
            PIC["now"], PIC["back"], PIC["skip"] = paint.lay(self.picture, ob, self.name, out), None, self.picture.skip
            PIC["hide"] = self.picture.hide
            if self.picture.back is not None:
                PIC["back"] = paint.lay(self.picture, ob, self.name + "_b", out, self.picture.back)
        sheets = bake(ob, full, size, self.name, out)
        bpy.data.objects.remove(full)
        ob.data.materials.clear()
        ob.data.materials.append(sheet_material(self.name, sheets))
        for p in ob.data.polygons:
            p.material_index = 0
        if not all(np.isfinite(v.co).all() for v in ob.data.vertices):
            raise SystemExit(f"Error: {self.name} has broken points")
        px = np.array(sheets["col"].pixels[:]).reshape(size, size, 4)[:, :, :3].max(2)
        uv = np.array([np.mean([ob.data.uv_layers.active.data[k].uv for k in p.loop_indices], axis=0) for p in ob.data.polygons])
        at = np.clip((uv * size).astype(int), 0, size - 1)
        if (px[at[:, 1], at[:, 0]] < 0.004).mean() > 0.3:
            raise SystemExit(f"Error: {self.name}: its colour sheet came out black")
        path = os.path.join(out, self.name + ".glb")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_image_format="WEBP", export_image_quality=82, export_animations=False)
        P = np.array([v.co for v in ob.data.vertices])
        want = LENGTHS.get(self.name.rsplit("_t", 1)[0])
        if want and abs(np.ptp(P[:, 2]) / want - 1) > 0.06:
            raise SystemExit(f"Error: {self.name} is {np.ptp(P[:, 2]):.2f} m long, it must be {want}")
        print("MADE", self.name, "tris", len(ob.data.polygons), "kb", os.path.getsize(path) // 1024, "lo", P.min(0).round(3), "hi", P.max(0).round(3))
        return ob


PIC = {"now": None, "back": None, "skip": (), "hide": ()}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    c1, c2, rough, metal, scale, bump, worn, glow = MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()

    def mix(a, b, f, kind="MIX"):
        x = N.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", kind
        for sock, v in ((x.inputs[6], a), (x.inputs[7], b), (x.inputs[0], f)):
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, sock)
            else:
                sock.default_value = (*v, 1) if isinstance(v, tuple) else v
        return x.outputs[2]

    def math_(op, a, b, c=None):
        x = N.new("ShaderNodeMath")
        x.operation, x.use_clamp = op, True
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, x.inputs[i])
            else:
                x.inputs[i].default_value = v
        return x.outputs[0]

    co = N.new("ShaderNodeTexCoord").outputs["Object"]
    no = N.new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 5
    L.new(co, no.inputs["Vector"])
    fac = math_("MULTIPLY_ADD", no.outputs[0], *SPOTS.get(name, (3.0, -1.0)))
    if name in WAVES:
        wv = N.new("ShaderNodeTexWave")
        wv.inputs["Scale"].default_value, wv.inputs["Distortion"].default_value = 34, 5
        wv.inputs["Detail"].default_value, wv.inputs["Detail Scale"].default_value = 0.0, 0.55
        L.new(co, wv.inputs["Vector"])
        fac = math_("MULTIPLY_ADD", wv.outputs[1], 2.4, -1.2)
    bev = N.new("ShaderNodeBevel")
    bev.samples = 8
    bev.inputs["Radius"].default_value = 0.0022
    geo = N.new("ShaderNodeNewGeometry")
    dot = N.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L.new(bev.outputs[0], dot.inputs[0])
    L.new(geo.outputs["Normal"], dot.inputs[1])
    edge = math_("MULTIPLY_ADD", math_("SUBTRACT", 1.0, dot.outputs["Value"]), 9.0, -0.25)
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.02
    occ = math_("MULTIPLY_ADD", ao.outputs["AO"], 1.1, -0.05)
    col = mix(mix(c1, c2, fac), worn, edge)
    shade = 0.25 if glow else 0.75
    col = mix(col, mix(col, (0.12, 0.10, 0.10), 1.0, "MULTIPLY"), math_("MULTIPLY", math_("SUBTRACT", 1.0, occ), shade))
    bm = N.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = min(1.0, bump * 1.5), 0.002
    L.new(no.outputs[0], bm.inputs["Height"])
    L.new(bev.outputs[0], bm.inputs["Normal"])
    cb = N.new("ShaderNodeCombineColor")
    L.new(occ, cb.inputs[0])
    L.new(math_("MULTIPLY_ADD", fac, 0.12, rough), cb.inputs[1])
    cb.inputs[2].default_value = metal
    bs = N.new("ShaderNodeBsdfPrincipled")
    L.new(bm.outputs[0], bs.inputs["Normal"])
    N.new("ShaderNodeOutputMaterial").name = "out"
    em = N.new("ShaderNodeEmission")
    em.name = "em"
    glowc = mix((0, 0, 0), col, glow)
    m["_"] = 1
    CH[name] = {"col": col, "orm": cb.outputs[0], "glow": glowc, "nrm": bs.outputs[0]}
    return m


CH = {}


# as grey as the pictures' ground, or as bright as their halo: these keep the picture whatever it shows
KEEP = {"beaten_iron", "steel", "steel_mid", "steel_dark", "damascus", "godsteel", "rust_iron", "crude_iron", "stone", "crystal", "frost", "blue_steel", "star", "sapphire", "ember", "lava", "amethyst",
        "prism", "emerald", "page", "white", "royal", "night", "old_wood"}


def pictured(name):
    """Give a material the picture's surface: its colours, its engraving as relief, and this material's own metal, shine and grain."""
    c1, c2, rough, metal, scale, bump, worn, glow = MATS[name]
    pic, relief, shine, (x0, z0, wide, tall), stray = PIC["now"]
    own = CH[name]["col"]  # the material's made-up colour, for where the picture has nothing to give
    nt = bpy.data.materials[name].node_tree
    N, L = nt.nodes, nt.links

    def new(kind, **inputs):
        x = N.new(kind)
        for k, v in inputs.items():
            sock = x.inputs[int(k[1:])] if k[1:].isdigit() else x.inputs[k.replace("_", " ")]
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, sock)
            else:
                sock.default_value = v
        return x

    def calc(op, a, b, c=0.0, clamp=True):
        x = new("ShaderNodeMath", i0=a, i1=b, i2=c)
        x.operation, x.use_clamp = op, clamp
        return x.outputs[0]

    co = N.new("ShaderNodeTexCoord").outputs["Object"]
    sep = new("ShaderNodeSeparateXYZ", i0=co)
    mid, rnd = N.new("ShaderNodeAttribute"), N.new("ShaderNodeAttribute")
    mid.attribute_name, rnd.attribute_name = "mid", "round"
    nrm = new("ShaderNodeSeparateXYZ", i0=N.new("ShaderNodeNewGeometry").outputs["Normal"])
    turned = calc("GREATER_THAN", calc("ABSOLUTE", nrm.outputs[0], 0), calc("ABSOLUTE", nrm.outputs[1], 0))
    turned = calc("MULTIPLY", turned, rnd.outputs["Fac"])
    across = calc("ADD", calc("MULTIPLY", sep.outputs[0], calc("SUBTRACT", 1.0, turned), clamp=False), calc("MULTIPLY", calc("ADD", mid.outputs["Fac"], sep.outputs[1], clamp=False), turned, clamp=False), clamp=False)
    # a side seen edge-on: the drawing beside the edge, turned round the corner
    deep = N.new("ShaderNodeAttribute")
    deep.attribute_name = "deep"
    side = calc("MULTIPLY", calc("SUBTRACT", 1.0, rnd.outputs["Fac"]), calc("LESS_THAN", calc("ABSOLUTE", nrm.outputs[1], 0), 0.4))
    turn = calc("MULTIPLY", side, calc("MINIMUM", calc("SUBTRACT", deep.outputs["Fac"], calc("ABSOLUTE", sep.outputs[1], 0, clamp=False)), 0.05))
    across = calc("SUBTRACT", across, calc("MULTIPLY", turn, nrm.outputs[0], clamp=False), clamp=False)
    down = calc("SUBTRACT", sep.outputs[2], calc("MULTIPLY", turn, nrm.outputs[2], clamp=False), clamp=False)
    loose = calc("SUBTRACT", 1.0, calc("COMPARE", deep.outputs["Fac"], 0.0, 1e-6))  # cut out along the drawing: nothing strays
    bare = calc("MULTIPLY", side, calc("LESS_THAN", deep.outputs["Fac"], -0.5))
    # deep = -2: every side that leans away, softly
    bare = calc("MAXIMUM", bare, calc("MULTIPLY", calc("LESS_THAN", deep.outputs["Fac"], -1.5), calc("MULTIPLY", calc("SUBTRACT", 0.92, calc("ABSOLUTE", nrm.outputs[1], 0)), 5.0)))
    at = new("ShaderNodeCombineXYZ", i0=calc("DIVIDE", calc("SUBTRACT", across, x0, clamp=False), wide), i1=calc("DIVIDE", calc("SUBTRACT", down, z0, clamp=False), tall)).outputs[0]

    behind = calc("GREATER_THAN", nrm.outputs[1], 0.02)

    def tex(im, k=0):
        def one(i):
            t = new("ShaderNodeTexImage", i0=at)
            t.image, t.interpolation, t.extension = i, "Cubic", "EXTEND"
            return t.outputs[0]
        if not PIC["back"] or PIC["back"][k] is None:
            return one(im)
        x = N.new("ShaderNodeMix")
        x.data_type = "RGBA"
        L.new(behind, x.inputs[0])
        L.new(one(im), x.inputs[6])
        L.new(one(PIC["back"][k]), x.inputs[7])
        return x.outputs[2]

    fibre = metal < 0.3 and not glow
    # grain: long scratches along a metal, pores and fibres along wood and leather
    stretch = new("ShaderNodeMapping", i0=co)
    stretch.inputs["Scale"].default_value = (1, 1, 0.10 if fibre else 0.05)
    grain = new("ShaderNodeTexNoise", i0=stretch.outputs[0], Scale=900.0, Detail=4.0).outputs[0]
    pits = new("ShaderNodeTexNoise", i0=co, Scale=420.0, Detail=6.0).outputs[0]
    cloud = new("ShaderNodeTexNoise", i0=co, Scale=60.0, Detail=5.0).outputs[0]
    hard = rough < 0.25  # a cut stone: no grain
    vary = calc("ADD", 0.80 if not hard else 0.95, calc("MULTIPLY", grain, 0.22 if not hard else 0.05), calc("MULTIPLY", cloud, 0.18), clamp=False)
    vary = calc("ADD", vary, calc("MULTIPLY", cloud, 0.18 if not hard else 0.05), clamp=False)
    gain = 1.12
    face = tex(pic)
    # a face seen edge-on has nothing in the picture but one smeared line: it gets the material's own surface
    off = None
    if not hard:
        off = bare
    if name not in KEEP:
        lost = calc("MULTIPLY", tex(stray, 4), loose)
        if PIC["back"]:  # the back of a book is covered to its edges
            lost = calc("MULTIPLY", lost, calc("SUBTRACT", 1.0, behind))
        off = calc("MAXIMUM", off, lost) if off else lost
    if name in PIC["hide"]:
        off = calc("SUBTRACT", 1.0, behind)
    if off:
        x = N.new("ShaderNodeMix")
        x.data_type = "RGBA"
        L.new(off, x.inputs[0])
        L.new(face, x.inputs[6])
        L.new(own, x.inputs[7])
        face = x.outputs[2]
    tone = new("ShaderNodeVectorMath", i0=face)
    tone.operation = "SCALE"
    tone.inputs["Scale"].default_value = 1.0
    L.new(calc("MULTIPLY", vary, gain, clamp=False), tone.inputs["Scale"])
    ao = N.new("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 8, 0.012
    occ = calc("MULTIPLY_ADD", ao.outputs["AO"], 0.75, 0.28)
    col = new("ShaderNodeVectorMath", i0=tone.outputs[0])
    col.operation = "SCALE"
    L.new(occ, col.inputs["Scale"])
    rel = tex(relief, 1)
    # raised, rubbed places shine; sunk ones are dull with old dirt
    ro = calc("ADD", rough, calc("MULTIPLY", calc("SUBTRACT", 0.5, rel, clamp=False), 0.55, clamp=False), clamp=False)
    ro = calc("ADD", ro, calc("MULTIPLY", calc("SUBTRACT", grain, 0.5, clamp=False), 0.05 if hard else 0.30, clamp=False))
    orm = new("ShaderNodeCombineColor", i0=occ, i1=ro, i2=metal)
    b1 = new("ShaderNodeBump", Strength=0.75, Distance=0.0022, Height=rel)
    b2 = new("ShaderNodeBump", Strength=0.0 if hard else (0.30 if fibre else 0.10 + bump * 0.6), Distance=0.0006, Height=grain if bump < 0.3 else pits, Normal=b1.outputs[0])
    bs = new("ShaderNodeBsdfPrincipled", Normal=b2.outputs[0])
    lit = None
    if shine:
        lit = tex(shine, 2)
        if off:
            x = N.new("ShaderNodeMix")
            x.data_type = "RGBA"
            L.new(off, x.inputs[0])
            L.new(lit, x.inputs[6])
            x.inputs[7].default_value = (0, 0, 0, 1)
            lit = x.outputs[2]
    CH[name] = {"col": col.outputs[0], "orm": orm.outputs[0], "nrm": bs.outputs[0], "glow": lit}


def bake(ob, full, size, name, out):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.render.threads_mode, sc.render.threads = "FIXED", max(1, os.cpu_count() - 2)
    sc.render.bake.margin = 6
    sheets = {}
    if PIC["now"]:
        for m in full.data.materials:
            if m.name not in PIC["skip"]:
                pictured(m.name)
    glows = PIC["now"][2] is not None if PIC["now"] else any(MATS[m.name][7] for m in full.data.materials)
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences
        cp.compute_device_type = "CUDA"
        cp.get_devices()
        for d in cp.devices:
            d.use = d.type == "CUDA"
        sc.cycles.device = "GPU" if any(d.use for d in cp.devices) else "CPU"
    except (KeyError, TypeError):
        pass
    ob.data.materials.clear()
    plain = bpy.data.materials.new("plain")
    plain.use_nodes = True
    ob.data.materials.append(plain)
    target = plain.node_tree.nodes.new("ShaderNodeTexImage")
    plain.node_tree.nodes.active = target
    for p in ob.data.polygons:
        p.material_index = 0
    bpy.ops.object.select_all(action="DESELECT")
    full.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    for kind in ("col", "orm", "nrm") + (("glow",) if glows else ()):
        im = bpy.data.images.new(f"{name}_{kind}", size, size, alpha=False)
        im.colorspace_settings.name = "sRGB" if kind in ("col", "glow") else "Non-Color"
        target.image = im
        for m in full.data.materials:
            N, L = m.node_tree.nodes, m.node_tree.links
            if kind == "nrm":
                L.new(CH[m.name]["nrm"], N["out"].inputs[0])
            else:
                L.new(CH[m.name][kind], N["em"].inputs[0])
                L.new(N["em"].outputs[0], N["out"].inputs[0])
        bpy.ops.object.bake(type="NORMAL" if kind == "nrm" else "EMIT", use_selected_to_active=True, cage_extrusion=0.0035, max_ray_distance=0.009)
        im.filepath_raw, im.file_format = os.path.join(out, f"{name}_{kind}.png"), "PNG"
        im.save()
        sheets[kind] = im
    return sheets


def sheet_material(name, sheets):
    m = bpy.data.materials.new(name + "_mat")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bs = N["Principled BSDF"]

    def tex(k):
        t = N.new("ShaderNodeTexImage")
        t.image = sheets[k]
        return t.outputs[0]
    L.new(tex("col"), bs.inputs["Base Color"])
    sp = N.new("ShaderNodeSeparateColor")
    L.new(tex("orm"), sp.inputs[0])
    L.new(sp.outputs[1], bs.inputs["Roughness"])
    L.new(sp.outputs[2], bs.inputs["Metallic"])
    nm = N.new("ShaderNodeNormalMap")
    L.new(tex("nrm"), nm.inputs["Color"])
    L.new(nm.outputs[0], bs.inputs["Normal"])
    if "glow" in sheets:
        L.new(tex("glow"), bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = 1.0
    return m
