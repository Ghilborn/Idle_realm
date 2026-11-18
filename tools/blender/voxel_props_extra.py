"""Voxel desert and wild extras, sized against the hero (1.75 tall).

    EXTRA: name -> builder()
"""
import math

import common as C
import voxel_props as P
from voxel_props import ball, box, cyl, rod

P.COLS.update({
    "cactus": [(0.0, "#2a4a26"), (1.0, "#4a7040")], "bleach": [(0.0, "#a89e88"), (1.0, "#d8ceb6")],
    "sand_rock": [(0.0, "#8a7458"), (1.0, "#b89c78")], "dry": [(0.0, "#6a5634"), (1.0, "#9a8250")],
    "violet": [(0.0, "#5a3a7a"), (1.0, "#8a5aaa")], "pink": [(0.0, "#a04a6a"), (1.0, "#d07090")],
})


def saguaro():
    cyl("cactus", (0, 0, 1.3), 0.2, 2.6, 0.17)
    ball("cactus", (0, 0, 2.6), 0.18)
    for s, h in ((-1, 1.1), (1, 1.5)):
        rod("cactus", (0, 0, h), (s * 0.45, 0, h), 0.12)
        rod("cactus", (s * 0.45, 0, h), (s * 0.45, 0, h + 0.7), 0.12)
        ball("cactus", (s * 0.45, 0, h + 0.72), 0.12)
    for k in range(8):
        ball("bleach", (math.cos(k) * 0.2, math.sin(k) * 0.2, 0.4 + k * 0.25), 0.015)


def barrel_cactus():
    ball("cactus", (0, 0, 0.3), 0.32, (1, 1, 0.95))
    for k in range(6):
        ball("pink", (math.cos(k) * 0.1, math.sin(k) * 0.1, 0.6), 0.05)


def skull_ribs():
    ball("bleach", (-0.35, -0.1, 0.15), 0.16, (1.2, 0.9, 0.8))
    for x in (-0.42, -0.28):
        box("dark", (x, -0.24, 0.17), (0.05, 0.03, 0.05))
    rod("bleach", (-0.1, 0, 0.08), (0.5, 0.1, 0.08), 0.04)
    for k in range(5):
        x = -0.02 + k * 0.12
        for s in (-1, 1):
            rod("bleach", (x, 0.05, 0.08), (x + 0.03, s * 0.25, 0.3), 0.02)


def bleached_rock():
    import bpy
    before = set(bpy.data.objects)
    P._outcrop((0, 0, 0.1), 3, 0.25, 0.32, 21)
    for o in set(bpy.data.objects) - before:
        C.assign(o, P.mat("sand_rock"))


def tumbleweed():
    r = C.rng(5)
    for k in range(40):
        a, b = r.uniform(0, math.tau), r.uniform(-1, 1)
        p = (math.cos(a) * 0.3 * math.sqrt(1 - b * b), math.sin(a) * 0.3 * math.sqrt(1 - b * b), 0.3 + b * 0.27)
        q = (p[0] * 0.2, p[1] * 0.2, 0.3 + (p[2] - 0.3) * 0.2)
        rod("dry", q, p, 0.012)


def wildflowers():
    r = C.rng(8)
    for k in range(18):
        x, y = r.uniform(-0.4, 0.4), r.uniform(-0.4, 0.4)
        h = r.uniform(0.2, 0.45)
        rod("leaf", (x, y, 0), (x, y, h), 0.012)
        ball(r.choice(("violet", "pink", "gold", "cloth_w")), (x, y, h), 0.04)


EXTRA = {f.__name__: f for f in (saguaro, barrel_cactus, skull_ribs, bleached_rock, tumbleweed, wildflowers)}


def joshua_tree():
    """Shaggy forked trunk, each branch ending in a spiky ball of leaves; ~2x the hero."""
    P.COLS.setdefault("joshua_bark", [(0.0, "#3a3226"), (1.0, "#5e5240")])
    P.COLS.setdefault("joshua_leaf", [(0.0, "#4a5a30"), (1.0, "#7a8a50")])
    r = C.rng(31)
    tips = []

    def grow(a, d, length, rad, depth):
        b = (a[0] + d[0] * length, a[1] + d[1] * length, a[2] + d[2] * length)
        rod("joshua_bark", a, b, rad)
        if depth == 0:
            tips.append(b)
            return
        for k in range(2):
            t = r.uniform(0, math.tau)
            nd = (d[0] * 0.5 + math.cos(t) * 0.7, d[1] * 0.5 + math.sin(t) * 0.7, 0.75)
            n = math.sqrt(sum(c * c for c in nd))
            grow(b, tuple(c / n for c in nd), length * 0.72, rad * 0.75, depth - 1)

    grow((0, 0, 0), (0, 0, 1), 1.5, 0.16, 3)
    for tp in tips:
        for k in range(22):
            t, u = r.uniform(0, math.tau), r.uniform(-0.4, 1.0)
            s = math.sqrt(max(0.0, 1 - u * u))
            e = (tp[0] + math.cos(t) * s * 0.32, tp[1] + math.sin(t) * s * 0.32, tp[2] + u * 0.32)
            rod("joshua_leaf", tp, e, 0.022)


def prickly_pear():
    """Flat oval pads growing from pads, with red fruit on the rims."""
    r = C.rng(32)
    pads = [((0, 0, 0.3), 0.0, 0)]
    out = []
    while pads:
        c, rz, depth = pads.pop()
        o = ball("cactus", c, 0.24, (1.0, 0.28, 1.3))
        o.rotation_euler = (0, r.uniform(-0.4, 0.4), rz)
        out.append(c)
        if depth < 2:
            for k in range(2):
                ang = r.uniform(-0.9, 0.9)
                pads.append(((c[0] + math.sin(ang) * 0.3, c[1] + r.uniform(-0.15, 0.15), c[2] + 0.38), r.uniform(-0.8, 0.8), depth + 1))
    for c in out[-4:]:
        ball("red", (c[0], c[1], c[2] + 0.3), 0.05, (1, 1, 1.3))


def cholla():
    """Branching segmented arms covered in pale spines."""
    P.COLS.setdefault("cholla", [(0.0, "#6a7a4a"), (1.0, "#a8b07a")])
    r = C.rng(33)

    def arm(a, d, n):
        for k in range(n):
            b = (a[0] + d[0] * 0.28, a[1] + d[1] * 0.28, a[2] + d[2] * 0.28)
            rod("cholla", a, b, 0.07)
            ball("bleach", b, 0.075)
            if r.random() < 0.35 and n - k > 1:
                t = r.uniform(0, math.tau)
                arm(b, (math.cos(t) * 0.6, math.sin(t) * 0.6, 0.8), n - k - 1)
            a = b
            d = (d[0] + r.uniform(-0.3, 0.3), d[1] + r.uniform(-0.3, 0.3), max(0.5, d[2]))
            nrm = math.sqrt(sum(c * c for c in d))
            d = tuple(c / nrm for c in d)

    rod("dry", (0, 0, 0), (0, 0, 0.5), 0.09)
    for k in range(3):
        t = k * math.tau / 3
        arm((0, 0, 0.5), (math.cos(t) * 0.6, math.sin(t) * 0.6, 0.8), 4)


def organ_pipe():
    """Many upright ribbed columns from one base, taller than the hero."""
    r = C.rng(34)
    for k in range(9):
        t = r.uniform(0, math.tau)
        d = r.uniform(0.0, 0.3)
        x, y = math.cos(t) * d, math.sin(t) * d
        h = r.uniform(1.4, 2.4)
        lean = (x * 0.6, y * 0.6)
        rod("cactus", (x * 0.3, y * 0.3, 0), (x + lean[0], y + lean[1], h), 0.09)
        ball("cactus", (x + lean[0], y + lean[1], h), 0.09)


EXTRA.update({f.__name__: f for f in (joshua_tree, prickly_pear, cholla, organ_pipe)})
