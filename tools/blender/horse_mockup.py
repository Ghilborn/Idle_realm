"""Mock-up stills of the new horse (for approval only). The silhouettes are traced point for point from the
owner's photos (reference_art/horses/, in pixels of the photo enlarged 3x) and filled with rounded voxel volume,
so the side view keeps the photos' proportions.
blender -b --python tools/blender/horse_mockup.py -- <out dir>"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

V = 0.008  # voxel edge

GALLOP = dict(
    k=0.00277, cx=560, ground=872, poll=(222, 104), nose=(104, 288), ears=[[(180, 112), (172, 56), (204, 100)], [(204, 104), (210, 54), (232, 98)]],
    body=[(172, 60), (192, 92), (206, 58), (232, 88), (243, 104), (300, 118), (360, 155), (420, 205), (480, 255), (540, 296),
          (600, 310), (680, 312), (780, 306), (850, 325), (905, 362), (932, 415), (936, 470), (905, 520), (850, 562),
          (780, 585), (700, 575), (600, 592), (520, 585), (450, 565), (370, 545), (318, 505), (300, 450), (306, 395),
          (290, 330), (265, 272), (242, 254), (190, 278), (152, 296), (135, 318), (100, 308), (86, 272), (98, 244),
          (130, 188), (160, 140), (182, 108)],
    barrel_from=(300, 460), neck_r=0.14, head_r=0.11, body_r=0.27, head_x=260,
    legs=[  # (side: -1 near the viewer, polygon)
        (1, [(330, 480), (420, 530), (360, 570), (300, 590), (245, 622), (228, 680), (212, 722), (232, 758), (252, 768),
             (240, 826), (214, 806), (200, 772), (182, 740), (188, 705), (198, 668), (198, 628), (230, 590), (290, 540)]),
        (-1, [(410, 500), (500, 530), (488, 590), (450, 630), (410, 668), (388, 700), (415, 728), (448, 746), (482, 748),
              (505, 765), (521, 798), (496, 800), (478, 786), (428, 786), (400, 752), (356, 726), (342, 690), (372, 650),
              (398, 600), (404, 550)]),
        (-1, [(762, 470), (905, 470), (885, 530), (842, 585), (822, 640), (824, 700), (790, 722), (735, 748), (690, 790),
              (662, 822), (662, 868), (612, 874), (576, 872), (604, 842), (632, 806), (660, 772), (712, 728), (762, 682),
              (766, 630), (756, 570)]),
        (1, [(690, 520), (775, 520), (762, 590), (756, 660), (748, 706), (718, 750), (678, 800), (650, 822), (640, 800),
             (668, 760), (692, 716), (686, 650), (688, 585)]),
    ],
    hoof=[(235, 800, 40), (505, 784, 30), (622, 852, 44), (655, 815, 24)],
    sock=[(640, 822, 36)],
    eye=(194, 164), nostril=(103, 272), blaze=[(176, 118), (188, 130), (140, 205), (128, 198)],
    muzzle=(112, 285, 48),
    mane=[(232, 82), (300, 112), (370, 158), (440, 218), (505, 272), (560, 300)], mane_flow=(1.0, -0.22), mane_len=120,
    forelock=[(206, 80), (236, 94)], forelock_flow=(-0.5, 0.5),
    tail=[(918, 368), (934, 396)], tail_flow=(1.0, 0.08), tail_len=330, tail_droop=140,
    muscles=[(430, 440, 80, 0.045), (840, 430, 85, 0.05), (350, 500, 45, 0.02), (650, 480, 120, 0.015), (330, 250, 50, 0.012)],
)
STAND = dict(
    k=0.00245, cx=540, ground=1028, poll=(262, 214), nose=(138, 404), ears=[[(210, 220), (204, 168), (238, 212)], [(240, 212), (250, 160), (276, 216)]],
    body=[(212, 214), (240, 200), (272, 206), (282, 218), (315, 222), (370, 248), (440, 300), (485, 345),
          (522, 382), (570, 398), (640, 408), (720, 402), (780, 390), (860, 402), (915, 442), (940, 500), (944, 565),
          (930, 625), (885, 662), (790, 648), (700, 672), (620, 682), (520, 692), (440, 692), (385, 662), (342, 590),
          (336, 510), (320, 440), (292, 384), (245, 386), (190, 428), (140, 428), (118, 396), (128, 362), (172, 300),
          (178, 250), (196, 214)],
    barrel_from=(320, 540), neck_r=0.14, head_r=0.11, body_r=0.27, head_x=290,
    legs=[
        (1, [(370, 620), (462, 640), (455, 760), (450, 840), (462, 880), (464, 958), (456, 984), (450, 1012), (378, 1016),
             (386, 988), (420, 966), (427, 905), (418, 840), (414, 770), (390, 700)]),
        (-1, [(450, 630), (535, 640), (516, 780), (522, 860), (524, 940), (534, 970), (522, 1026), (455, 1030),
              (468, 992), (494, 962), (490, 880), (478, 830), (466, 740)]),
        (1, [(755, 590), (862, 600), (868, 710), (888, 772), (862, 880), (866, 950), (850, 992), (784, 992), (796, 966),
             (830, 942), (836, 862), (846, 796), (818, 745), (778, 670)]),
        (-1, [(835, 580), (938, 570), (924, 680), (932, 765), (924, 860), (936, 962), (932, 1000), (874, 1002),
              (880, 976), (900, 952), (900, 862), (894, 780), (868, 700)]),
    ],
    hoof=[(415, 1000, 42), (495, 1012, 44), (815, 982, 40), (905, 992, 38)],
    sock=[],
    eye=(228, 268), nostril=(138, 385), blaze=[(192, 250), (214, 244), (204, 270), (192, 268)],
    muzzle=None,
    mane=[(268, 200), (330, 232), (400, 272), (460, 322), (505, 368)], mane_flow=(0.35, 1.0), mane_len=105,
    forelock=[(240, 205), (262, 208)], forelock_flow=(-0.45, 1.0),
    tail=[(922, 470), (942, 520)], tail_flow=(0.12, 1.0), tail_len=400, tail_droop=0,
    muscles=[(420, 520, 80, 0.045), (860, 500, 85, 0.05), (650, 560, 130, 0.015)],
    tack=dict(
        gold=[(512, 366), (548, 380), (600, 420), (720, 396), (772, 412), (814, 562), (716, 568), (600, 562), (550, 540), (516, 470)],
        blue=[(530, 392), (600, 436), (722, 420), (762, 426), (792, 546), (600, 544), (558, 520), (532, 462)],
        saddle=[(530, 362), (556, 358), (600, 396), (640, 392), (684, 358), (712, 356), (708, 400), (722, 420), (660, 432),
                (640, 520), (600, 524), (588, 430), (548, 408)],
        pennant=[(648, 420), (716, 420), (718, 716), (688, 680), (654, 718), (650, 560)],
        emblems=[(678, 462, 20), (688, 630, 22)],
        lines=[  # (points, half width, colour)
            ([(146, 322), (226, 368)], 9, "leather_hi"), ([(280, 236), (212, 372), (200, 395)], 6, "leather_hi"),
            ([(212, 372), (330, 372), (440, 400), (530, 420)], 4, "leather_hi"),
            ([(612, 440), (622, 600)], 6, "leather_hi"), ([(604, 600), (598, 664), (644, 664), (634, 600), (604, 600)], 6, "steel"),
        ]),
)
COLOURS = {
    "chestnut": {"coat": ["8e3a14", "9c4519", "7d3010", "ac5222", "682609"], "hair": ["4a1c0a", "6a2a10", "3a1406", "7c3414"],
                 "points": "5a2410"},
    "black": {"coat": ["121013", "17151a", "0d0b0e", "232027", "09080a"], "hair": ["08070a", "100e13", "050406", "17151b"],
              "points": "0c0a0d"},
}
OTHER = {"hoof": "2e2622", "hoof_grey": "55504c", "white": "e4ded2", "eye": "060404", "muzzle": "3c1c12", "gold": "c8982e",
         "red": "93201c", "blue": "1c2656", "leather": "3b2a22", "leather_hi": "55423a", "steel": "c3c6ca"}


def inside(poly, X, Y):
    hit = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        cross = (ay > Y) != (by > Y)
        hit ^= cross & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-9) + ax)
    return hit


def line_distance(points, X, Y):
    d = np.full(X.shape, 1e9)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        vx, vy = bx - ax, by - ay
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(X - ax - vx * t, Y - ay - vy * t))
    return d


def edge_distance(poly, X, Y):
    return line_distance(poly + poly[:1], X, Y)


def noise(X, Y, scale, seed):
    r = np.random.default_rng(seed).random((256, 256))
    x, y = X / scale, Y / scale
    i, j = np.floor(x).astype(int) % 255, np.floor(y).astype(int) % 255
    fx, fy = x - np.floor(x), y - np.floor(y)
    return (r[i, j] * (1 - fx) * (1 - fy) + r[i + 1, j] * fx * (1 - fy) + r[i, j + 1] * (1 - fx) * fy + r[i + 1, j + 1] * fx * fy)


def build(T, coat_name, tacked):
    k = T["k"]
    step = V / k  # one voxel in trace pixels
    xs = np.arange(40, 1300, step)
    ys = np.arange(-90, T["ground"] + 6, step)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    grid = {}  # (column, depth, row) -> colour name
    # The coat's mottling is read in each part's own coordinates, so a patch stays on the same bit of horse as it moves.
    RX, RY = T["rest"](X, Y) if "rest" in T else (X, Y)
    nA, nB = noise(RX, RY, 55, 1), noise(RX, RY, 16, 2)

    def fill(mask, half, offset, names, gap_above=None):
        for i, r in zip(*np.nonzero(mask)):
            h = int(round(float(half[i, r]) / V))
            for j in range(-h, h + 1):
                if gap_above is not None and Y[i, r] < gap_above and abs(j) * V < 0.028:
                    continue  # (two ears, not one ridge)
                grid[(i, j + int(round(offset / V)), r)] = names[i, r]

    def bone_coords(joints, side):
        """(along, across) of every cell, measured on the nearest bone of a limb."""
        best = np.full(X.shape, 1e9)
        U, W = np.zeros(X.shape), np.zeros(X.shape)
        for n, ((ax, ay, ar), (bx, by, br)) in enumerate(zip(joints, joints[1:])):
            vx, vy = bx - ax, by - ay
            ln = math.hypot(vx, vy) + 1e-9
            t = np.clip(((X - ax) * vx + (Y - ay) * vy) / ln ** 2, 0, 1)
            near = np.hypot(X - ax - vx * t, Y - ay - vy * t) - (ar + (br - ar) * t)
            at = near < best
            best = np.where(at, near, best)
            U = np.where(at, 700 * n + 3000 * (side > 0) + t * ln, U)
            W = np.where(at, ((X - ax) * vy - (Y - ay) * vx) / ln, W)
        return U, W

    def coat_names(light, own=None):
        a_, b_ = (nA, nB) if own is None else (noise(*own, 55, 1), noise(*own, 16, 2))
        tones = COLOURS[coat_name]["coat"]
        out = np.empty(X.shape, object)
        v = a_ * 0.7 + b_ * 0.3
        out[:] = tones[0]
        out[v > 0.55] = tones[1]
        out[v < 0.4] = tones[2]
        out[light + (v - 0.5) * 1.6 + (b_ - 0.5) * 0.5 > 0.8] = tones[3]  # (a broken sheen over the big muscles, no hard discs)
        out[(light < 0.12) & (v < 0.36)] = tones[4]
        return out

    # trunk, neck and head
    body = inside(T["body"], X, Y)
    d = edge_distance(T["body"], X, Y) * k
    bx = T["barrel_from"][0]
    R = np.interp(X, [T["head_x"] - 20, T["head_x"] + 50, bx + 40, bx + 190], [T["head_r"], T["neck_r"], 0.19, T["body_r"]])
    half = np.where(d < R, np.sqrt(np.maximum(0, 2 * R * d - d * d)), R)
    light = np.zeros(X.shape)
    for mx, my, mr, mh in T["muscles"]:
        g = np.exp(-(((X - mx) / mr) ** 2 + ((Y - my) / (mr * 1.15)) ** 2))
        half = half + mh * g * np.minimum(1, d / 0.09)
        light = np.maximum(light, g * min(1.0, mh / 0.045))
    poll_y = min(p[1] for p in T["body"]) + 38
    fill(body, half, 0.0, coat_names(light), gap_above=poll_y)

    for side, poly in T["legs"]:
        m = inside(poly, X, Y)
        dl = edge_distance(poly, X, Y) * k
        top = min(p[1] for p in poly)
        Rl = np.interp(Y, [top, top + 130, top + 220], [0.12, 0.075, 0.055])
        hl = np.where(dl < Rl, np.sqrt(np.maximum(0, 2 * Rl * dl - dl * dl)), Rl) + V * 0.5
        names = coat_names(np.zeros(X.shape))
        names[Y > T["ground"] - 175] = COLOURS[coat_name]["points"] if coat_name == "black" else COLOURS[coat_name]["coat"][2]
        for sx, sy, sr in T["sock"]:
            names[np.hypot(X - sx, Y - sy) < sr] = "white"
        for hx, hy, hr in T["hoof"]:
            at = (np.hypot(X - hx, Y - hy) < hr) & (Y > hy - hr * 0.45)
            names[at] = "hoof_grey" if tacked else "hoof"
            hl = np.where(at, hl + V, hl)
        fill(m, hl, side * 0.125, names)

    for side, joints, hoof_name in T.get("chains", []):  # [(x, y, radius px), ...] from shoulder or hip to hoof
        half = np.full(X.shape, -1.0)
        for (ax, ay, ar), (bx, by, br) in zip(joints, joints[1:]):
            vx, vy = bx - ax, by - ay
            t = np.clip(((X - ax) * vx + (Y - ay) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1)
            dist = np.hypot(X - ax - vx * t, Y - ay - vy * t)
            r = ar + (br - ar) * t
            round_ = np.sqrt(np.maximum(0, r * r - dist * dist)) * k * 1.15
            half = np.where(dist < r, np.maximum(half, round_), half)
        names = coat_names(np.zeros(X.shape), bone_coords(joints, side))
        (fx, fy, fr), (hx, hy, hr) = joints[-2], joints[-1]
        names[Y > min(fy, hy) - 40] = COLOURS[coat_name]["coat"][2]
        names[np.hypot(X - hx, Y - hy) < hr * 1.05] = hoof_name
        if side < 0 and hoof_name == "sock":
            names[:] = names
        fill(half >= 0, half, side * 0.125, names)

    for side, joints in T.get("upper", []):  # shoulder blade and arm, or thigh: muscle riding on the flank
        best = np.zeros(X.shape)
        for (ax, ay, ar), (bx, by, br) in zip(joints, joints[1:]):
            vx, vy = bx - ax, by - ay
            t = np.clip(((X - ax) * vx + (Y - ay) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1)
            rad = ar + (br - ar) * t
            best = np.maximum(best, np.clip(1 - (np.hypot(X - ax - vx * t, Y - ay - vy * t) / rad) ** 2, 0, 1))
        own = bone_coords(joints, side)
        names = coat_names(best * 0.9, own)
        names[(best > 0) & (best < 0.22) & (noise(*own, 16, 2) < 0.62)] = COLOURS[coat_name]["coat"][4]  # (the crease round it)
        tall = np.sqrt(best)
        columns = {}
        for (i, j, r) in grid:
            lo, hi = columns.get((i, r), (j, j))
            columns[(i, r)] = (min(lo, j), max(hi, j))
        for i, r in zip(*np.nonzero(best > 0)):
            if (i, r) in columns:
                edge = columns[(i, r)][0 if side < 0 else 1]
                for q in range(int(round(0.05 * tall[i, r] / V)) + 1):
                    grid[(i, edge + side * q, r)] = names[i, r]
            else:  # below the belly or chest: the limb itself
                for q in range(-int(0.09 * tall[i, r] / V), int(0.09 * tall[i, r] / V) + 1):
                    grid[(i, int(round(side * 0.14 / V)) + q, r)] = names[i, r]

    outer = {}
    for (i, j, r) in grid:
        lo, hi = outer.get((i, r), (j, j))
        outer[(i, r)] = (min(lo, j), max(hi, j))

    def paint(mask, name, up=0):
        """Colours the outermost voxel of each column of `mask` on both flanks, standing `up` voxels proud."""
        for i, r in zip(*np.nonzero(mask)):
            if (i, r) in outer:
                for e, s in zip(outer[(i, r)], (-1, 1)):
                    for q in range(up + 1):
                        grid[(i, e + s * q, r)] = name

    paint(np.hypot(X - T["eye"][0], Y - T["eye"][1]) < 9, "eye")
    if T["muzzle"]:
        paint(body & (np.hypot(X - T["muzzle"][0], Y - T["muzzle"][1]) < T["muzzle"][2]) & (nB > 0.32), "muzzle")
    paint(np.hypot(X - T["nostril"][0], Y - T["nostril"][1]) < 9, "eye")
    paint(inside(T["blaze"], X, Y), "white")

    # mane, forelock and tail: locks of single voxels (flow in photo pixels, y downwards)
    rng = random.Random(7)
    tones = COLOURS[coat_name]["hair"]

    def locks(into, roots, flow, length, n, spread, droop, root_half, lift=0.0):
        norm = math.hypot(*flow)
        for _ in range(n):
            s = rng.randrange(len(roots) - 1)
            t = rng.random()
            px = roots[s][0] + (roots[s + 1][0] - roots[s][0]) * t
            py = roots[s][1] + (roots[s + 1][1] - roots[s][1]) * t
            z = rng.uniform(-root_half, root_half)
            dz = rng.gauss(0, spread * 0.25)
            a = rng.gauss(0, spread)
            fx, fy = flow[0] / norm, flow[1] / norm
            ux, uy = fx * math.cos(a) - fy * math.sin(a), fx * math.sin(a) + fy * math.cos(a)
            ln = length * rng.uniform(0.45, 1.1)
            wave, tone = rng.uniform(0, 6.3) - T.get("phase", 0.0) * 6.2832, rng.choice(tones)
            m = int(ln / step * 1.6) + 2
            thick = ((0, 0, 0), (0, 1, 0), (0, 0, 1), (0, 1, 1))
            for q in range(m):
                u = q / (m - 1)
                x = px + ux * ln * u
                y = (py + uy * ln * u + droop * u * u + math.sin(u * 7 + wave) * 6 * u - lift * math.sin(u * math.pi)
                     + math.sin(u * 4.5 - T.get("phase", 0.0) * 6.2832) * T.get("ripple", 0.0) * u * ln / 100.0)
                i = int(round((x - xs[0]) / step))
                r = int(round((y - ys[0]) / step))
                if 0 <= i < len(xs) and 0 <= r < len(ys) - 1:
                    j = int(round((z + dz * u + math.sin(u * 5 + wave) * 0.018 * u) / V))
                    for _, dj, dr in thick[:4 if u < 0.5 else 2 if u < 0.85 else 1]:
                        into[(i, j + dj, min(r + dr, len(ys) - 1))] = tone

    # Manes and saddles are layers of their own, worn over the bare horse: {"mane_<style>" | "saddle_<style>": cells}.
    layers = {}
    for style, m in T.get("manes", {"flowing": {}}).items():
        rng.seed(7)
        into = layers["mane_" + style] = {}
        flow = m.get("flow", T["mane_flow"])
        locks(into, T["mane"], flow, m.get("len", T["mane_len"]), m.get("n", 1100), m.get("spread", 0.22), m.get("droop", 10), 0.07)
        locks(into, T["forelock"], m.get("forelock", T["forelock_flow"]), m.get("forelock_len", 55), 60, 0.25, 8, 0.05)
    rng.seed(11)
    locks(grid, T["tail"], T["tail_flow"], T["tail_len"], 1500, 0.13 if T["tail_droop"] else 0.06, T["tail_droop"], 0.07,
          45 if T["tail_droop"] else 0)

    def cover(into, mask, name, up=0):
        """Lays `name` over both flanks of `mask`, a voxel or more outside the coat (which stays whole below)."""
        for i, r in zip(*np.nonzero(mask)):
            if (i, r) in outer:
                for e, side_ in zip(outer[(i, r)], (-1, 1)):
                    for q in range(1, up + 2):
                        into[(i, e + side_ * q, r)] = name

    for style, d in T.get("saddles", {}).items():
        into = layers["saddle_" + style] = {}
        if d.get("cloth"):
            cloth = inside(d["cloth"], X, Y) & body
            cover(into, cloth, d["colour"])
            cover(into, cloth & (edge_distance(d["cloth"], X, Y) < d.get("trim_wide", 12)), d["trim"], 1)
        seat = inside(d["seat"], X, Y)
        cover(into, seat, "leather", 2)
        cover(into, seat & (edge_distance(d["seat"], X, Y) < 8), "leather_hi", 3)
        for i, r in zip(*np.nonzero(seat)):  # (the tree of the saddle, standing on the back)
            for j in range(-int(0.12 / V), int(0.12 / V) + 1):
                if (i, j, r) not in grid:
                    into[(i, j, r)] = "leather"
        for points, wide, colour in d.get("lines", []):
            cover(into, line_distance(points, X, Y) < wide, colour, 2)
        if d.get("pennant"):
            pen = inside(d["pennant"], X, Y)
            rim = edge_distance(d["pennant"], X, Y) < 7
            reach = int(0.31 / V)
            for i, r in zip(*np.nonzero(pen)):
                for j in (-reach, reach):
                    into[(i, j, r)] = "gold" if rim[i, r] else "red"

    if tacked:  # saddle cloth, pennant, saddle and straps, over the hair
        t = T["tack"]
        gold = inside(t["gold"], X, Y)
        paint(gold, "gold", 1)
        paint(gold & (nB < 0.42), "red", 1)  # (the worked border)
        paint(inside(t["blue"], X, Y), "blue", 1)
        saddle = inside(t["saddle"], X, Y)
        paint(saddle, "leather", 2)
        paint(saddle & (edge_distance(t["saddle"], X, Y) < 9), "leather_hi", 2)
        for i, r in zip(*np.nonzero(saddle & (Y < 440))):  # the seat stands on the back
            for j in range(-int(0.13 / V), int(0.13 / V) + 1):
                grid.setdefault((i, j, r), "leather")
        reach = int(0.32 / V)
        pen = inside(t["pennant"], X, Y)
        edge = pen & (edge_distance(t["pennant"], X, Y) < 7)
        emblem = np.zeros(X.shape, bool)
        for ex, ey, er in t["emblems"]:
            r_ = np.abs(X - ex) + np.abs(Y - ey)
            emblem |= (r_ < er * 1.4) & ((nB > 0.42) | (r_ < er * 0.6))
        for i, r in zip(*np.nonzero(pen)):
            for j in (-reach, reach):
                grid[(i, j, r)] = "gold" if edge[i, r] or emblem[i, r] else "red"
        for points, w, colour in t["lines"]:
            near = line_distance(points, X, Y) < w
            paint(near, colour, 0 if points[0][0] < 400 and colour == "leather_hi" else 1)

    # Only the voxels that can be seen, one mesh per part and colour ("part|colour"); the trace faces left, the
    # horse is built facing +X.
    for part, cells_ in [("base", grid)] + list(layers.items()):
        by_colour = {}
        solid = grid if part == "base" else {**grid, **cells_}
        for (i, j, r), name in cells_.items():
            if all((i + a, j + b, r + c) in solid for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))):
                continue
            by_colour.setdefault(name, []).append(((T["cx"] - xs[i]) * k, j * V, (T["ground"] - ys[r]) * k))
        for name, cells in by_colour.items():
            cubes(part + "|" + name, cells, material(name))


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    hex_ = OTHER.get(name, name)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[(int(hex_[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)], 1)
    b.inputs["Roughness"].default_value = {"gold": 0.3, "steel": 0.25, "eye": 0.1, "red": 0.7, "blue": 0.75, "leather": 0.85, "leather_hi": 0.85}.get(name, 0.42)
    return m


def cubes(name, cells, mat=None):
    h = V / 2
    corner = np.array([(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h), (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)])
    face = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    pts = (np.array(cells)[:, None, :] + corner[None, :, :]).reshape(-1, 3)
    faces = (face[None, :, :] + (np.arange(len(cells)) * 8)[:, None, None]).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts.tolist(), [], faces.tolist())
    me.materials.append(mat or material(name))
    bpy.context.collection.objects.link(bpy.data.objects.new(name, me))


def render(out, name, T, coat, tacked, view):
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    build(T, coat, tacked)
    cam_data = bpy.data.cameras.new("c")
    cam_data.type = "ORTHO"
    cam = bpy.data.objects.new("c", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    C.lights(strength=2.2)
    if view == "side":
        direction, target = Vector((0, -1, 0.03)), Vector((-0.12, 0, 1.0))
        cam_data.ortho_scale = 3.5
        scene.render.resolution_x, scene.render.resolution_y = 1100, 800
        sun = bpy.data.lights.new("key", "SUN")
        sun.energy, sun.color, sun.angle = 2.6, (1.0, 0.95, 0.86), math.radians(10)
        light = bpy.data.objects.new("key", sun)
        light.rotation_euler = Vector((-0.45, 0.6, -0.65)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(light)
    else:  # the game's angle
        e = C.ELEVATION
        direction = Vector((math.sin(math.radians(45)) * math.cos(e), -math.cos(math.radians(45)) * math.cos(e), math.sin(e)))
        target = Vector((-0.1, 0, 0.9))
        cam_data.ortho_scale = 3.4
        scene.render.resolution_x, scene.render.resolution_y = 900, 800
    cam.location = target + direction.normalized() * 40
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    C.shadow_catcher(size=8.0)
    scene.render.film_transparent = True
    scene.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("saved", name, flush=True)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]
    os.makedirs(out, exist_ok=True)
    for view in ("side", "iso"):
        render(out, "gallop_" + view, GALLOP, "chestnut", False, view)
