"""Voxel mage hero (blue robe with gold trim, belt gem, boots, gnarled staff with a glowing orb), after
reference_art/characters/hero_mage_robe_reference.png. Tier-1 still: one static model (not on the rig
yet), colour per voxel (colour attribute), real Cycles light from the upper left.
Standalone: its own scene, camera (game iso, 2:1 diamonds, art scale 2.0) and lights; no shared helpers.

Shapes are described in design units (the figure is 64 units to the top of the hair; x = the character's
right, y = forward, z = up, z=0 is the sole) and sampled on a voxel grid of --res voxels per unit, so the
same mage can be built at any density at the same size: --res=1 is about 4,100 visible voxels, --res=1.55
about 10,000.

    blender -b --python tools/blender/hero_vox_mage.py -- <out.png> [--res=1] [--zoom=1] [--turn=0.45] [--samples=16]
"""
import math
import os
import random
import sys

import bpy
import mathutils

F = 256
S = 1.0  # voxels per design unit (--res)
VOX = 1.62 / 64
G = {}  # fine voxel (X, Y, Z) -> linear rgb
FRONT = {}  # (X, Z) -> largest Y painted so far (the front surface)
E = set()  # emissive voxels

SKIN, SKIN_SH, SKIN_L = "#f2c29c", "#d49a78", "#f9d6b8"
HAIR = ("#93603a", "#6e4428", "#4f301b", "#331f10")
ROBE, ROBE_D, ROBE_L = "#2648bd", "#162c7c", "#3b63d8"
GOLD, GOLD_D, GOLD_L = "#d6a447", "#a3742c", "#f0cd78"
BOOT, BOOT_D, BOOT_L = "#6c4126", "#3e2414", "#8c5836"
PANTS, SHIRT, BELT = "#3c3b4a", "#ebe6da", "#5b3820"
WOOD, WOOD_D, WOOD_L = "#6e4527", "#4a2c17", "#8d5c35"
METAL, GEM, GEM_L, ORB, ORB_L = "#9c9ca8", "#2c63f0", "#8fb8ff", "#3070ff", "#a9cbff"


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hsh(*k):
    v = 0
    for a in k:
        v = (v * 1000003 + int(a) + 7919) & 0xFFFFFFFF
    return ((v * 2654435761) & 0xFFFFFFFF) / 4294967296.0


def put(P, h, jit=0.06, k=1.0, emit=False):
    """Colours one fine voxel P = (X, Y, Z)."""
    h = h.lstrip("#")
    j = k * (1 + (hsh(*P) - 0.5) * 2 * jit)
    G[P] = tuple(lin(min(1.0, int(h[i:i + 2], 16) / 255 * j)) for i in (0, 2, 4))
    k2 = (P[0], P[2])
    if FRONT.get(k2, -10 ** 9) < P[1]:
        FRONT[k2] = P[1]
    (E.add if emit else E.discard)(P)


# design <-> fine grid: fine X, Y sit at design X/S; fine layer Z at design (Z + 0.5)/S - 0.5
def dxy(X):
    return X / S


def dz(Z):
    return (Z + 0.5) / S - 0.5


def fxy(a, b):
    """Fine indices whose design centre lies in [a, b]."""
    return range(math.ceil(a * S), math.floor(b * S) + 1)


def fz(a, b):
    return range(math.ceil((a + 0.5) * S - 0.5), math.floor((b + 0.5) * S - 0.5) + 1)


def bxy(x):
    """Fine indices of design voxel column x."""
    return range(math.ceil((x - 0.5) * S), math.ceil((x + 0.5) * S))


def bz(z):
    return range(math.ceil(z * S - 0.5), math.ceil((z + 1) * S - 0.5))


def interp(tab, z):
    if z <= tab[0][0]:
        return tab[0][1:]
    for a, b in zip(tab, tab[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))
    return tab[-1][1:]


def ell(z0, z1, fn, paint):
    """Elliptical slices over design z0..z1; fn(z) -> (cx, cy, rx, ry);
    paint(P, x, y, z, u, v): P fine voxel, x y z its design position, u v in -1..1."""
    for Z in fz(z0 - 0.5, z1 + 0.49):
        z = dz(Z)
        cx, cy, rx, ry = fn(z)
        for X in fxy(cx - rx - 1, cx + rx + 1):
            x = dxy(X)
            for Y in fxy(cy - ry - 1, cy + ry + 1):
                y = dxy(Y)
                u, v = (x - cx) / rx, (y - cy) / ry
                if u * u + v * v <= 1.0:
                    paint((X, Y, Z), x, y, z, u, v)


def blob(c, r, paint):
    """Ball of design radius r; paint(P, d) with d the design offset from the centre."""
    for X in fxy(c[0] - r - 1, c[0] + r + 1):
        for Y in fxy(c[1] - r - 1, c[1] + r + 1):
            for Z in fz(c[2] - r - 1, c[2] + r + 1):
                d = (dxy(X) - c[0], dxy(Y) - c[1], dz(Z) - c[2])
                if d[0] ** 2 + d[1] ** 2 + d[2] ** 2 <= (r + 0.2) ** 2:
                    paint((X, Y, Z), d)


def seg(p0, p1, r0, r1, paint):
    n = int(max(abs(a - b) for a, b in zip(p0, p1)) * 2 * S) + 1
    for i in range(n + 1):
        t = i / n
        blob([a + (b - a) * t for a, b in zip(p0, p1)], r0 + (r1 - r0) * t, paint)


def front(X, Z, keys=None):
    return (FRONT if keys is None else keys).get((X, Z))


def on_front(x, z, h, out=0, keys=None, jit=0.04):
    """Paints the front surface of design voxel (x, z), or `out` voxels proud of it."""
    for X in bxy(x):
        for Z in bz(z):
            Y = front(X, Z, keys)
            if Y is not None:
                put((X, Y + out, Z), h, jit=jit)


def boxd(x0, x1, y0, y1, z0, z1, hf):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for X in bxy(x):
                    for Y in bxy(y):
                        for Z in bz(z):
                            put((X, Y, Z), *hf(x, y, z))


def lit(d, h_l, h, h_d):
    """Baked tone on round parts: lighter toward the top/front, darker underneath."""
    m = math.sqrt(sum(a * a for a in d)) or 1.0
    s = (0.75 * d[2] + 0.35 * d[1] - 0.2 * d[0]) / m
    return h_l if s > 0.55 else h if s > -0.35 else h_d


# ---------------------------------------------------------------- legs and boots
def legs():
    for s in (1, -1):
        cx = s * 3.6

        def boot(P, x, y, z, u, v, s=s):
            zi = round(z)
            h = BOOT
            if zi == 0 or zi == 10:
                h = BOOT_D
            elif zi <= 2 and v > 0.45:
                h = BOOT_L
            elif zi == 6:
                h = METAL
            elif zi >= 8:
                h = "#5c3520"
            put(P, h, k=0.9 if u * s < -0.4 else 1.0)

        ell(0, 10, lambda z: (cx, 1.6, 2.9, 4.4) if z <= 2.5 else (cx, 1.2, 2.8, 3.7) if z <= 3.5
            else (cx, 0.4, 2.6, 2.8) if z <= 7.5 else (cx, 0.3, 3.1, 3.1), boot)
        on_front(round(cx), 6, "#d4d4dc")

        def pants(P, x, y, z, u, v, s=s):
            put(P, PANTS, k=0.82 if hsh(round(z), s) < 0.3 and v > 0 else 1.0)

        ell(11, 24, lambda z: (cx * (1 - (z - 11) / 40), 0.2, 2.5, 2.6), pants)


# ---------------------------------------------------------------- robe, shirt, belt, collar
def robe():
    tab = [(9, 10.4, 7.0), (16, 9.5, 6.4), (24, 7.6, 5.3), (29, 6.6, 4.7), (33, 6.2, 4.3), (38, 6.6, 4.5),
           (43, 7.2, 4.7), (45, 7.0, 4.5), (46, 6.0, 4.2), (47, 4.2, 3.4)]

    def open_w(z):
        if z < 29.5:
            return 0.8 + (30 - z) * 0.22
        if z > 32.5:
            return 0.3 + (z - 33) * 0.17
        return -1

    def fn(z):
        f = max(0, 26 - z)
        rx, ry = interp(tab, z)
        return -0.16 * f, -0.3 - 0.08 * f, rx * (1 + 0.01 * f), ry

    def paint(P, x, y, z, u, v):
        cx, cy, rx, ry = fn(z)
        shell = ((x - cx) / (rx - 1.6)) ** 2 + ((y - cy) / (ry - 1.6)) ** 2 > 1.0 if rx > 2.6 else True
        if z < 44.5 and not shell:
            return
        hem = 13 + 4.2 * v + 3.0 * min(0.0, u) * (v < 0.3)
        if z < hem:
            return
        w = open_w(z)
        if v > 0 and abs(x) < w:
            return
        outer = (u * u + v * v) > 0.72
        h = ROBE if outer else ROBE_D
        if v > 0 and abs(x) - w < 1.4 and w > 0:
            h = GOLD if outer else GOLD_D
        if z < hem + 1.2:
            h = GOLD_D if v < -0.3 else GOLD
        elif outer and hem + 2 <= z <= hem + 5 and hsh(*P) < 0.14:
            h = GOLD_D
        elif outer and h == ROBE and (v + 0.4 * u) > 0.75:
            h = ROBE_L
        put(P, h, jit=0.08)

    ell(6, 47, fn, paint)
    ell(33, 46, lambda z: (0, 0.0, 5.0, 3.6), lambda P, x, y, z, u, v: G.get(P) or put(P, SHIRT, jit=0.04))
    # belt with a gold buckle and a blue gem, a pouch on the left hip
    ell(30, 32, lambda z: (0, -0.3, 6.9, 5.0), lambda P, x, y, z, u, v: put(P, BELT, k=0.8 if round(z) != 31 else 1.0))
    for x in (-1, 0, 1):
        for z in (29, 30, 31, 32, 33):
            on_front(x, z, GOLD if abs(x) + abs(z - 31) < 3 else GOLD_D, out=1)
    on_front(0, 31, GEM, out=1)
    on_front(0, 32, GEM_L, out=1)
    boxd(-8, -6, 0, 2, 25, 29, lambda x, y, z: (BELT, 0.06, 1.15 if z == 29 else 0.95))
    # clasp at the collar: gold ring, blue gem
    for x in (-1, 0, 1):
        for z in (42, 43, 44, 45):
            on_front(x, z, GOLD if (x, z) not in ((0, 43), (0, 44)) else GEM, out=1)
    on_front(0, 44, GEM_L)
    # high open collar around the neck
    for z in range(45, 54):
        r = 4.4 + (z - 45) * 0.42

        def col(P, x, y, zz, u, v, z=z):
            if v > 0.3 or u * u + v * v < 0.55:
                return
            put(P, GOLD if z >= 52 or (v > 0.05 and z > 47) else ROBE if u * u + v * v > 0.8 else ROBE_D)

        ell(z, z, lambda zz, r=r: (0, -0.7, r, r * 0.85), col)


# ---------------------------------------------------------------- arms and staff
def arms():
    sleeve = lambda P, d: put(P, lit(d, ROBE_L, ROBE, ROBE_D), jit=0.08)
    gold = lambda P, d: put(P, lit(d, GOLD_L, GOLD, GOLD_D))
    skin = lambda P, d: put(P, lit(d, SKIN_L, SKIN, SKIN_SH), jit=0.03)
    # left arm hangs at the side
    seg((-7.0, -0.4, 45), (-8.7, 0.3, 31.5), 2.4, 3.2, sleeve)
    seg((-8.7, 0.3, 31.9), (-8.8, 0.4, 31.2), 3.25, 3.25, gold)
    seg((-8.8, 0.6, 29.5), (-8.9, 0.9, 26.5), 1.5, 1.4, skin)
    for z in (26, 27):
        on_front(-8, z, SKIN_SH)
    # right arm holds the staff out to the side
    seg((7.0, -0.4, 45), (9.6, 0.6, 38.5), 2.4, 2.8, sleeve)
    seg((9.6, 0.6, 38.5), (11.8, 2.4, 36.4), 2.8, 3.2, sleeve)
    seg((10.4, 1.0, 36.5), (10.6, 1.2, 31.5), 2.6, 2.2, sleeve)
    seg((10.6, 1.2, 31.6), (10.6, 1.2, 31.0), 2.25, 2.25, gold)
    seg((11.7, 2.3, 36.5), (11.9, 2.5, 36.4), 3.25, 3.25, gold)
    staff()
    seg((13.2, 3.2, 37.0), (13.2, 3.4, 34.0), 1.9, 1.9, skin)
    for z in (34, 35, 36):
        on_front(14, z, SKIN_SH)


def staff():
    rnd = random.Random(5)
    for Z in fz(0, 57):
        z = dz(Z)
        zi = round(z)
        cx = 13 + 0.6 * math.sin(z * 0.42)
        cy = 3 + 0.5 * math.cos(z * 0.29)
        r = 1.15 + (0.6 if zi in (14, 15, 27, 44, 45) else 0) + (0.3 if z > 52 else 0)
        for X in fxy(cx - r - 1, cx + r + 1):
            for Y in fxy(cy - r - 1, cy + r + 1):
                dx, dy = dxy(X) - cx, dxy(Y) - cy
                if dx * dx + dy * dy <= r * r + 0.3:
                    h = METAL if zi in (6, 7) else WOOD_D if hsh(X, Y, int(Z // (3 * S))) < 0.3 else WOOD
                    if h == WOOD and dy - dx > 0.6:
                        h = WOOD_L
                    put((X, Y, Z), h, jit=0.1)
    oc = (13.0, 3.0, 62.0)
    for a in range(4):
        t = a * math.pi / 2 + 0.4
        c, s = math.cos(t), math.sin(t)
        seg((13 + c * 1.0, 3 + s * 1.0, 56), (13 + c * 3.6, 3 + s * 3.6, 60), 0.9, 0.7,
            lambda P, d: put(P, WOOD, jit=0.12))
        seg((13 + c * 3.6, 3 + s * 3.6, 60), (13 + c * 3.2, 3 + s * 3.2, 62.5), 0.7, 0.4,
            lambda P, d: put(P, WOOD_L, jit=0.12))
    blob(oc, 3.5, lambda P, d: put(P, ORB_L if (d[2] - 0.5 * d[0] + 0.3 * d[1]) > 1.6 else ORB, jit=0.12, emit=True))
    n = 0
    while n < 9:
        a, e, rr = rnd.uniform(0, 2 * math.pi), rnd.uniform(-0.6, 1.0), rnd.uniform(4.5, 7.5)
        p = (round(oc[0] + rr * math.cos(a)), round(oc[1] + rr * math.sin(a)), round(oc[2] + rr * e))
        boxd(p[0], p[0], p[1], p[1], p[2], p[2], lambda x, y, z: (ORB, 0.2, 1.0, True))
        n += 1


# ---------------------------------------------------------------- head and hair
def head():
    ell(46, 49, lambda z: (0, 0.2, 1.9, 1.8), lambda P, x, y, z, u, v: put(P, SKIN_SH))

    def fn(z):
        t = (z - 54.5) / 6.0
        s = math.sqrt(max(0.05, 1 - t * t))
        k = 1.0 if z >= 52 else max(0.3, 0.72 + 0.14 * (z - 50))
        return 0, 0.6, 5.3 * s * k, 5.0 * s * k

    ell(49, 60, fn, lambda P, x, y, z, u, v: put(P, SKIN if v > -0.2 or z > 50 else SKIN_SH, jit=0.03))
    for s in (1, -1):
        boxd(s * 6, s * 6, 0, 1, 52, 53, lambda x, y, z: (SKIN if z == 53 else SKIN_SH, 0.06))
    hair()
    hd = dict(FRONT)
    for s in (1, -1):
        eye = {55: ("#3a2414", "#3a2414", "#3a2414"), 54: ("#22161e", "#22161e", "#22161e"),
               53: ("#1d3fa0", GEM, "#22161e"), 52: (GEM, GEM_L, None)}
        for z, cs in eye.items():
            for i, c in enumerate(cs):
                x = s * (1 + i) if z != 55 else s * (2 + i)
                if c:
                    on_front(x, z, c, keys=hd, jit=0.02)
        on_front(s * 2, 53, "#ffffff", keys=hd, jit=0)
        on_front(s * 3, 51, "#eaa58c", keys=hd, jit=0.02)
    on_front(0, 52, SKIN_SH, out=1, keys=hd)
    on_front(0, 50, "#b4574a", keys=hd)
    on_front(1, 50, "#c98673", keys=hd)


def lock(p0, p1, r0, r1, base):
    def paint(P, d):
        m = math.sqrt(sum(a * a for a in d)) or 1
        e = (0.8 * d[2] + 0.3 * d[1] - 0.3 * d[0]) / m
        k = base + (-1 if e > 0.5 else 1 if e < -0.45 else 0)
        put(P, HAIR[max(0, min(3, k))], jit=0.07)

    seg(p0, p1, r0, r1, paint)


def hair():
    rnd = random.Random(21)
    cx, cy, cz, rx, ry, rz = 0.0, -0.5, 56.5, 6.6, 6.4, 6.0
    for X in fxy(-8, 8):
        for Y in fxy(-8, 7):
            for Z in fz(49, 63):
                x, y, z = dxy(X), dxy(Y), dz(Z)
                u = ((x - cx) / rx, (y - cy) / ry, (z - cz) / rz)
                if u[0] ** 2 + u[1] ** 2 + u[2] ** 2 > 1.0:
                    continue
                if y > 1 and z < 56.5 and abs(x) < 5:
                    continue
                if y > -1 and z < 50.5:
                    continue
                if z < 49.5:
                    continue
                ang = math.atan2(u[1], u[0])
                sid = math.floor(18 * ang / (2 * math.pi) + 2 * (1 - u[2]))
                e = 0.9 * u[2] + 0.25 * u[1] - 0.25 * u[0] + (hsh(sid) - 0.5) * 0.9
                put((X, Y, Z), HAIR[0 if e > 0.75 else 1 if e > 0.2 else 2 if e > -0.35 else 3], jit=0.06)
    # fringe swept over the forehead, ends just above the eyes
    for i, x0 in enumerate((-4.6, -3.2, -1.8, -0.4, 1.0, 2.4, 3.8)):
        ze = (55.6, 55.2, 56.0, 55.4, 56.2, 55.4, 55.8)[i]
        lock((x0, 4.2, 61), (x0 + 0.9, 6.4, ze), 1.4, 0.45, 1 + i % 2)
    for s in (1, -1):
        lock((s * 5.6, 2.0, 58), (s * 6.0, 3.4, 51.5), 1.3, 0.45, 2)
        lock((s * 6.4, -1.5, 57), (s * 7.2, -2.0, 51), 1.4, 0.45, 2)
    for x0 in (-4.5, -1.5, 1.5, 4.5):
        lock((x0, -5.5, 56), (x0 * 1.15, -7.2, 49.5), 1.5, 0.5, 2 + int(abs(x0) > 3))
    # messy spikes for the windswept silhouette
    for _ in range(34):
        a = rnd.uniform(0, 2 * math.pi)
        e = rnd.uniform(0.05, 0.95)
        q = math.sqrt(1 - e * e)
        p = (cx + rx * math.cos(a) * q, cy + ry * math.sin(a) * q, cz + rz * e)
        if p[1] > 1.5 and p[2] < 60:
            continue
        d = [p[0] - cx, p[1] - cy - 1.0, (p[2] - cz) * 0.35 - 0.6]
        m = math.sqrt(sum(t * t for t in d))
        d = [t / m + rnd.uniform(-0.3, 0.3) for t in d]
        ln = rnd.uniform(1.8, 3.6)
        lock((p[0] - d[0], p[1] - d[1], p[2] - d[2]), (p[0] + d[0] * ln, p[1] + d[1] * ln, p[2] + d[2] * ln),
             1.5, 0.4, rnd.choice((0, 1, 1, 2)))


# ---------------------------------------------------------------- mesh and render
QUADS = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
         (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
         (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}


def material(name, emit):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    if emit:
        nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 4.0
    return mat


def build(root):
    verts, faces, cols, mi, vi = [], [], [], [], {}

    def vert(p):
        if p not in vi:
            vi[p] = len(verts)
            verts.append((p[0] * VOX, p[1] * VOX, p[2] * VOX))
        return vi[p]

    shown = 0
    for (x, y, z), c in G.items():
        any_face = False
        for (dx, dy, dz), cs in QUADS.items():
            if (x + dx, y + dy, z + dz) in G:
                continue
            any_face = True
            faces.append([vert((x - 0.5 + a, y - 0.5 + b, z + e)) for a, b, e in cs])
            cols.append(c)
            mi.append(1 if (x, y, z) in E else 0)
        shown += any_face
    me = bpy.data.meshes.new("mage")
    me.from_pydata(verts, [], faces)
    me.materials.append(material("vox", False))
    me.materials.append(material("vox_glow", True))
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    me.polygons.foreach_set("material_index", mi)
    flat = []
    for c in cols:  # 4 loops per quad, in polygon order
        flat.extend((c[0], c[1], c[2], 1.0) * 4)
    ca.data.foreach_set("color", flat)
    o = bpy.data.objects.new("mage", me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = root
    return shown


PX_PER_UNIT = 64 * 2.0 / math.sqrt(2.0)  # game tile 64 px wide, art scale 2.0
ELEV = math.radians(30.0)  # camera height angle -> 2:1 diamonds


def scene_setup(w, h, base):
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
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = max(w, h) / PX_PER_UNIT
    cd.shift_y = (h / 2.0 - base) / max(w, h)
    cd.clip_end = 200.0
    cam = bpy.data.objects.new("cam", cd)
    rot = mathutils.Euler((math.pi / 2 - ELEV, 0.0, math.radians(45.0)), "XYZ")
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0.0, 0.0, 60.0))
    sc.collection.objects.link(cam)
    sc.camera = cam
    m = rot.to_matrix()
    # warm key from the screen's upper left and a little toward the viewer, cool sky fill
    to_key = (m @ mathutils.Vector((-0.75, 0.6, 0.55))).normalized()
    for name, energy, col, d, ang in (("key", 3.4, (1.0, 0.94, 0.84), to_key, 8.0),
                                      ("fill", 0.6, (0.75, 0.85, 1.0), (m @ mathutils.Vector((0.8, 0.2, 0.6))).normalized(), 40.0)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy, ld.color, ld.angle = energy, col, math.radians(ang)
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.42, 0.48, 0.6, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    sc.world = world
    return sc, m


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = [a for a in argv if not a.startswith("--")][0]
    opt = {a[2:].split("=")[0]: (a.split("=")[1] if "=" in a else "1") for a in argv if a.startswith("--")}
    zoom = int(opt.get("zoom", 1))
    global S, VOX
    S = float(opt.get("res", 1))
    VOX = 1.62 / 64 / S
    legs()
    robe()
    arms()
    head()
    sc, m = scene_setup(F * zoom, F * zoom, 60 * zoom)
    sc.camera.data.ortho_scale /= zoom
    sc.camera.data.shift_y = (F / 2.0 - 60) / F
    root = bpy.data.objects.new("root", None)
    sc.collection.objects.link(root)
    # face the viewer, turned a little to the screen's left (three-quarter view, like the reference)
    right = mathutils.Vector((m[0][0], m[1][0], 0)).normalized()
    to_cam = mathutils.Vector((m[0][2], m[1][2], 0)).normalized()
    f = to_cam - float(opt.get("turn", 0.45)) * right
    root.rotation_euler = (0, 0, math.atan2(f.y, f.x) - math.pi / 2)
    shown = build(root)
    sc.cycles.samples = int(opt.get("samples", 16))
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    zs = [k[2] for k in G]
    print(f"res={S} voxels={len(G)} surface={shown} height={max(zs) + 1} -> {out}", flush=True)


main()
