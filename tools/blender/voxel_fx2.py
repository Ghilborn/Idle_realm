"""Voxel weapon special attacks (data/specials.json "fx") and the found-item flourish, as
flipbooks like tools/blender/voxel_fx.py. Directional ones are rendered facing SE (world +X)
and NE (world +Y); the game mirrors them for SW and NW.

    blender -b --python tools/blender/voxel_fx2.py -- <out_dir> <sheets_dir> [effect ...]
"""
import math
import os
import sys

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxel_fx as X  # noqa: E402
from voxel_fx import blob, cube, emit, fire_col, flame, seg  # noqa: E402

STEEL = "#e8f0ff"
WIND = "#a8c8ff"
DUST = ["#6a5a46", "#8a7a62"]


def _dir(name):
    return (1.0, 0.0) if name == "se" else (0.0, 1.0)


def _trail(points, r0, mat_core, mat_glow):
    """A tapering streak through `points` (a slash or thrust trail)."""
    for i, (p, q) in enumerate(zip(points, points[1:])):
        t = i / max(1, len(points) - 2)
        seg(p, q, r0 * (0.3 + 0.7 * t), mat_core)
        seg(p, q, r0 * (0.6 + 1.2 * t), mat_glow)


def sweep(d):
    def fn(f, n, rng):
        a0 = math.atan2(d[1], d[0])
        t = (f + 1) / n
        span = math.radians(150) * min(1.0, t * 1.6)
        fade = 1.0 if t < 0.7 else (1.0 - t) / 0.3 + 0.2
        pts = []
        for k in range(14):
            a = a0 - math.radians(75) + span * k / 13
            pts.append((math.cos(a) * 0.85, math.sin(a) * 0.85, 1.0 - 0.25 * k / 13))
        _trail(pts, 0.04, emit(STEEL, 2.4 * fade), emit(WIND, 0.9 * fade))
    return fn


def whirl(f, n, rng):
    t = (f + 1) / n
    for ring in range(2):
        z = 0.7 + ring * 0.45
        a0 = t * math.tau * 1.5 + ring
        pts = [(math.cos(a0 + k * 0.35) * (0.8 - ring * 0.1), math.sin(a0 + k * 0.35) * (0.8 - ring * 0.1), z + k * 0.01) for k in range(14)]
        _trail(pts, 0.035, emit(STEEL, 2.2), emit(WIND, 0.8))
    for k in range(10):
        a = k * math.tau / 10 + t * 3
        blob((math.cos(a) * 0.75, math.sin(a) * 0.75, 0.08), 0.1, emit(DUST[k % 2], 0.25), (1, 1, 0.6))


def thrust(d):
    def fn(f, n, rng):
        t = (f + 1) / n
        reach = 0.4 + 1.3 * min(1.0, t * 1.5)
        pts = [(d[0] * (0.3 + (reach - 0.3) * k / 9), d[1] * (0.3 + (reach - 0.3) * k / 9), 1.0) for k in range(10)]
        _trail(pts, 0.05, emit(STEEL, 2.6), emit(WIND, 1.0))
        tip = pts[-1]
        for k in range(3):
            rr = 0.12 + k * 0.08 + t * 0.1
            for j in range(12):
                a = j * math.tau / 12
                side = (-d[1], d[0])
                cube((tip[0] - d[0] * k * 0.15 + side[0] * math.cos(a) * rr, tip[1] - d[1] * k * 0.15 + side[1] * math.cos(a) * rr,
                      tip[2] + math.sin(a) * rr), 0.025, emit(WIND, 1.6 * (1.0 - k * 0.25)))
    return fn


def _blade(c, ang, mat):
    tip = (c[0] + math.cos(ang) * 0.32, c[1] + math.sin(ang) * 0.32, c[2])
    seg(c, tip, 0.03, mat)
    seg((c[0] - math.sin(ang) * 0.08, c[1] + math.cos(ang) * 0.08, c[2]), (c[0] + math.sin(ang) * 0.08, c[1] - math.cos(ang) * 0.08, c[2]), 0.02, emit("#d8b040", 1.2))


def storm(f, n, rng):
    t = f / n
    for k in range(6):
        a = k * math.tau / 6 + t * math.tau
        c = (math.cos(a) * 0.6, math.sin(a) * 0.6, 0.9 + 0.2 * math.sin(a * 2 + t * 6))
        _blade(c, a + math.pi / 2, emit(STEEL, 2.2))
        for j in range(1, 5):
            b = a - j * 0.12
            cube((math.cos(b) * 0.6, math.sin(b) * 0.6, c[2]), 0.03, emit(WIND, 1.2 - j * 0.2))


def slam(f, n, rng):
    t = (f + 1) / n
    for k in range(10):
        a = k * math.tau / 10 + rng.uniform(-0.1, 0.1)
        L = 0.3 + 0.7 * min(1.0, t * 2)
        seg((0, 0, 0.01), (math.cos(a) * L, math.sin(a) * L, 0.01), 0.03, emit("#1a1410", 0.0))
        seg((0, 0, 0.02), (math.cos(a) * L * 0.6, math.sin(a) * L * 0.6, 0.02), 0.015, fire_col(2, 1.2))
    for k in range(12):
        a = rng.uniform(0, math.tau)
        d = 0.3 + 0.6 * t
        blob((math.cos(a) * d, math.sin(a) * d, 0.1 + t * 0.3), 0.14 * (0.5 + t), emit(DUST[k % 2], 0.25))
    for k in range(10):
        a = rng.uniform(0, math.tau)
        d = 0.2 + 0.9 * t
        cube((math.cos(a) * d, math.sin(a) * d, 0.2 + math.sin(t * math.pi) * 0.6), 0.05, emit("#5a5248", 0.2))


def shock(f, n, rng):
    t = (f + 1) / n
    rad = 0.3 + 1.9 * t
    m = int(30 + 30 * t)
    for k in range(m):
        a = k * math.tau / m
        blob((math.cos(a) * rad, math.sin(a) * rad, 0.15 + 0.08 * math.sin(a * 6 + f)), 0.07, emit("#ffe28a", 1.8 * (1.15 - t)))
        if k % 5 == 0:
            X.zigzag((math.cos(a) * rad, math.sin(a) * rad, 0.15), (math.cos(a) * (rad - 0.35), math.sin(a) * (rad - 0.35), 0.4), 2, 0.08, 0.015,
                     emit("#fff4c8", 2.0 * (1.15 - t)), rng)


def quake(f, n, rng):
    t = (f + 1) / n
    rock = emit("#4e4840", 0.0)
    for k in range(9):
        a = k * math.tau / 9 + 0.3
        L = 0.4 + 1.6 * min(1.0, t * 1.5)
        pts = [(math.cos(a + math.sin(j) * 0.15) * L * j / 5, math.sin(a + math.sin(j) * 0.15) * L * j / 5, 0.01) for j in range(6)]
        for p, q in zip(pts, pts[1:]):
            seg(p, q, 0.04, emit("#120e0a", 0.0))
        for j in range(1, 5):
            if rng.random() < 0.6:
                p = pts[j]
                seg((p[0], p[1], 0), (p[0] + rng.uniform(-0.05, 0.05), p[1] + rng.uniform(-0.05, 0.05), rng.uniform(0.15, 0.45) * math.sin(t * math.pi) + 0.05), 0.07, rock)
    for k in range(14):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.2, 1.8) * t
        blob((math.cos(a) * d, math.sin(a) * d, 0.15 + t * 0.3), 0.16, emit(DUST[k % 2], 0.25))


def _arrow(tail, d, glow=True):
    wood, steel, feather = emit("#6a4a2a", 0.0), emit("#c8ccd4", 0.6), emit("#e8e0d0", 0.2)
    head = (tail[0] + d[0] * 0.9, tail[1] + d[1] * 0.9, tail[2] + d[2] * 0.9)
    seg(tail, head, 0.018, wood)
    seg(head, (head[0] + d[0] * 0.12, head[1] + d[1] * 0.12, head[2] + d[2] * 0.12), 0.035, steel)
    for s in (-1, 1):
        seg(tail, (tail[0] - d[0] * 0.1 + s * 0.05 * d[1], tail[1] - d[1] * 0.1 - s * 0.05 * d[0], tail[2] + 0.03), 0.02, feather)
    if glow:
        for k in range(1, 6):
            cube((tail[0] - d[0] * k * 0.12, tail[1] - d[1] * k * 0.12, tail[2] - d[2] * k * 0.12), 0.02, emit(WIND, 1.0 - k * 0.15))


def arrows(d):
    def fn(f, n, rng):
        _arrow((-d[0] * 0.45, -d[1] * 0.45, 1.1), (d[0], d[1], 0.0))
    return fn


def rain(f, n, rng):
    t = (f + 1) / n
    for k in range(12):
        a, r = rng.uniform(0, math.tau), rng.uniform(0.0, 1.6)
        g = (math.cos(a) * r, math.sin(a) * r)
        fall = (0.25, -0.25, -1.0)
        nrm = math.sqrt(sum(c * c for c in fall))
        fall = tuple(c / nrm for c in fall)
        h = max(0.0, 2.6 * (1.0 - t * 1.4) + rng.uniform(-0.3, 0.3))
        tail = (g[0] - fall[0] * (h + 1.0), g[1] - fall[1] * (h + 1.0), h + 0.95)
        _arrow(tail, fall, glow=h > 0.2)


def flurry(f, n, rng):
    for k in range(3):
        a = rng.uniform(0, math.pi)
        c = (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0.7, 1.3))
        dx, dy = math.cos(a) * 0.4, math.sin(a) * 0.4
        pts = [(c[0] - dx + 2 * dx * j / 7, c[1] - dy * 0.5 + dy * j / 7, c[2] - dy + 2 * dy * j / 7) for j in range(8)]
        _trail(pts, 0.03, emit(STEEL, 2.4), emit(WIND, 0.9))


def dragon(d):
    def fn(f, n, rng):
        t = (f + 1) / n
        reach = 0.6 + 2.0 * min(1.0, t * 1.4)
        side = (-d[1], d[0])
        pts = []
        for k in range(16):
            s = k / 15 * reach
            w = math.sin(s * 3.2 - t * 6) * 0.25 * min(1.0, s)
            pts.append((d[0] * s + side[0] * w, d[1] * s + side[1] * w, 1.0 + math.sin(s * 2.0) * 0.2))
        for i, p in enumerate(pts[:-1]):
            r = 0.06 + 0.12 * (i / 15)
            blob(p, r, fire_col(3 - i / 15 * 2.5))
            blob(p, r * 0.5, fire_col(1, 2.2))
        head = pts[-1]
        blob(head, 0.2, fire_col(1, 2.2), (1.2, 1.2, 0.9))
        for s in (-1, 1):  # jaws
            seg(head, (head[0] + d[0] * 0.35, head[1] + d[1] * 0.35, head[2] + s * 0.14), 0.07, fire_col(2))
            cube((head[0] + side[0] * s * 0.1 + d[0] * 0.05, head[1] + side[1] * s * 0.1 + d[1] * 0.05, head[2] + 0.12), 0.05, emit("#fff8d0", 3.0))
            seg((head[0] - d[0] * 0.1, head[1] - d[1] * 0.1, head[2] + 0.1), (head[0] - d[0] * 0.4 + side[0] * s * 0.15, head[1] - d[1] * 0.4 + side[1] * s * 0.15, head[2] + 0.35), 0.03, fire_col(3))
        for k in range(10):
            p = pts[rng.randint(0, 14)]
            cube((p[0] + rng.uniform(-0.2, 0.2), p[1] + rng.uniform(-0.2, 0.2), p[2] + rng.uniform(0, 0.35)), 0.03, fire_col(1, 2.4))
    return fn


def _star(c, r, mat):
    for k in range(5):
        a = k * math.tau / 5 + math.pi / 2
        seg(c, (c[0] + math.cos(a) * r * 0.7, c[1] + math.cos(a) * r * 0.7, c[2] + math.sin(a) * r), 0.03, mat)


def stun(f, n, rng):
    for k in range(4):
        a = k * math.tau / 4 + f / n * math.tau
        _star((math.cos(a) * 0.35, math.sin(a) * 0.35, 2.0 + 0.06 * math.sin(a * 2)), 0.1, emit("#ffe060", 2.2))


def found(f, n, rng):
    t = (f + 1) / n
    c = (0, 0, 2.2)
    for k in range(12):
        a = k * math.tau / 12 + t * 1.5
        L = 0.3 + 0.6 * min(1.0, t * 2)
        seg((0, 0, 1.2), (math.cos(a) * L * 0.7, math.sin(a) * L * 0.7, 1.2 + math.sin(a) * L), 0.025, emit("#fff0a0", 2.2 * (1.1 - t)))
    for k in range(int(120 * min(1.0, t * 1.5))):
        u, v = rng.uniform(-1, 1), rng.uniform(0, math.tau)
        s = math.sqrt(1 - u * u)
        cube((math.cos(v) * s * 0.38, math.sin(v) * s * 0.38, c[2] + u * 0.38), 0.025, emit("#ffe8a0" if k % 4 else "#ffffff", 1.6))
    for k in range(10):
        a = rng.uniform(0, math.tau)
        d = 0.3 + t * 0.7
        cube((math.cos(a) * d, math.sin(a) * d, 1.2 + rng.uniform(-0.3, 0.6)), 0.03, emit("#ffffff", 2.6))


FX2 = {"sweep_se": (sweep(_dir("se")), 6), "sweep_ne": (sweep(_dir("ne")), 6), "whirl": (whirl, 6),
       "thrust_se": (thrust(_dir("se")), 4), "thrust_ne": (thrust(_dir("ne")), 4), "storm": (storm, 6), "slam": (slam, 6),
       "shock": (shock, 6), "quake": (quake, 6), "arrows_se": (arrows(_dir("se")), 1), "arrows_ne": (arrows(_dir("ne")), 1),
       "rain": (rain, 6), "flurry": (flurry, 6), "dragon_se": (dragon(_dir("se")), 6), "dragon_ne": (dragon(_dir("ne")), 6),
       "stun": (stun, 4), "found": (found, 8)}

if __name__ == "__main__":
    X.main(FX2, "fx2_review.png", ("shock", "quake", "rain", "dragon_se", "dragon_ne"))
