"""The loading screen's scene (while a character is made or loaded): a hero with torch and sword in a cave, a
great dragon's head looming out of the dark above. All voxels, modelled here; layout after the owner's
reference (reference_art/ui/loading_dragon_cave.jpg).
KIT_ART_SCALE=1 blender -b --python tools/blender/loading_scene.py -- <scene.png> [samples]"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

os.environ["RL_NO_MAIN"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
sys.path.append(os.path.join(HERE, "hero_base"))
import common as C  # noqa: E402
import hero_model as OLD  # noqa: E402
import rig as HR  # noqa: E402

RNG = random.Random(21)
NPR = np.random.default_rng(21)
CAM = Vector((0.0, -10.0, 1.98))
FRAME_H = 6.6  # world units the picture spans at the hero's depth


def at(u, v, depth=0.0):
    """World point that shows at share (u, v) of the picture (from the top left), `depth` behind the hero."""
    k = (10.0 + depth) / 10.0
    x = (u - 0.5) * FRAME_H * 0.5625
    z = 1.98 + (0.5 - v) * FRAME_H
    return Vector((x * k, depth, 1.98 + (z - 1.98) * k))


def mat(hex_, rough=0.85, glow=0.0):
    name = "%s_%d" % (hex_, int(glow * 10))
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    col = (*[(int(hex_[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)], 1.0)
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value = rough
    if glow:
        b.inputs["Emission Color"].default_value = col
        b.inputs["Emission Strength"].default_value = glow
    return m


def cubes(cells, size, material):
    if len(cells) == 0:
        return
    h = size / 2
    corner = np.array([(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h), (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)])
    face = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    cells = np.asarray(cells, dtype=float)
    pts = (cells[:, None, :] + corner[None]).reshape(-1, 3)
    faces = (face[None] + (np.arange(len(cells)) * 8)[:, None, None]).reshape(-1, 4)
    me = bpy.data.meshes.new("v")
    me.from_pydata(pts.tolist(), [], faces.tolist())
    me.materials.append(material)
    bpy.context.collection.objects.link(bpy.data.objects.new("v", me))


class Voxels:
    """A solid made of blobs and tapered bones, turned into surface cubes in a few close tones."""

    def __init__(self, size):
        self.size = size
        self.shapes = []  # (kind, args)

    def blob(self, c, r):
        self.shapes.append(("e", np.array(c, float), np.array(r, float)))

    def bone(self, a, b, ra, rb):
        self.shapes.append(("b", np.array(a, float), np.array(b, float), ra, rb))

    def make(self, tones, rough=0.8, patch=3.0):
        lo = np.full(3, 1e9)
        hi = -lo
        for s in self.shapes:
            pts = [(s[1], s[2].max())] if s[0] == "e" else [(s[1], s[3]), (s[2], s[4])]
            for p, r in pts:
                lo, hi = np.minimum(lo, p - r), np.maximum(hi, p + r)
        n = np.ceil((hi - lo) / self.size).astype(int) + 2
        grid = np.indices(n).reshape(3, -1).T * self.size + lo
        inside = np.zeros(len(grid), bool)
        for s in self.shapes:
            if s[0] == "e":
                inside |= (((grid - s[1]) / s[2]) ** 2).sum(1) <= 1
            else:
                a, b = s[1], s[2]
                v = b - a
                t = np.clip(((grid - a) @ v) / (v @ v + 1e-9), 0, 1)
                inside |= np.linalg.norm(grid - a - t[:, None] * v, axis=1) <= s[3] + (s[4] - s[3]) * t
        g = inside.reshape(n)
        core = g.copy()
        for ax in range(3):
            core &= np.roll(g, 1, ax) & np.roll(g, -1, ax)
        idx = np.argwhere(g & ~core)
        pos = idx * self.size + lo
        # scales: small staggered plates, each its own tone, the odd one standing proud
        key = (idx // max(1, int(patch))).astype(np.int64)
        h = (key[:, 0] * 73856093 ^ key[:, 1] * 19349663 ^ (key[:, 2] + key[:, 0] % 2) * 83492791) % 997
        proud = (h % 7 == 0)
        pos[proud] += np.array((0, -self.size * 0.6, self.size * 0.4))
        for k, tone in enumerate(tones):
            cubes(pos[h % len(tones) == k], self.size, mat(tone, rough))


def spike(base, tip, r, tones, size):
    v = Voxels(size)
    v.bone(base, tip, r, size * 0.35)
    v.make(tones, 0.6, 2)


def curve(points, radii, tones, size, rough=0.55, patch=2, rings=0.0):
    """A tapered curve of voxels through `points` (a horn, a brow, a spine); `rings` swells it in bands."""
    v = Voxels(size)
    pts, rs = [], []
    n = len(points) - 1
    for i in range(n * 8 + 1):
        t = i / 8.0
        k = min(int(t), n - 1)
        u = t - k
        p0, p1, p2, p3 = (np.array(points[max(0, min(n, k + d))]) for d in (-1, 0, 1, 2))
        pts.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
        rs.append((radii[k] + (radii[k + 1] - radii[k]) * u) * (1.0 + rings * (i % 4 == 0)))
    for i in range(len(pts) - 1):
        v.bone(pts[i], pts[i + 1], rs[i], rs[i + 1])
    v.make(tones, rough, patch)


def dragon():
    d = 3.2  # how far behind the hero the head hangs
    P = lambda u, v, dd=0.0: np.array(at(0.585 + (u - 0.585) * 1.2, 0.30 + (v - 0.30) * 1.16, d + dd))  # noqa: E731
    skin = ["29302f", "333c3a", "222828", "3a423e"]
    plate = ["414b47", "4c5750", "38413f"]
    warm = ["37271d", "2c2019", "443023"]
    horn = ["4a463c", "5a5446", "3a372f"]
    s = 0.026
    M = 0.575  # the head's middle line, drifting left towards the nose
    # skull behind, and a snout that narrows between the eyes then flares at the nostrils
    base = Voxels(s)
    base.blob(P(0.60, 0.285, 0.55), (0.50, 0.55, 0.46))
    base.make(skin, 0.6, 3)
    curve([P(0.595, 0.275, 0.0), P(0.575, 0.315, -0.55), P(0.560, 0.348, -1.0), P(0.553, 0.370, -1.3)],
          [0.27, 0.17, 0.16, 0.17], skin, s, 0.55, 3)
    for side in (-1, 1):
        # cheekbone and the jaw hinge flaring out
        curve([P(M + side * 0.045, 0.34, -0.7), P(M + side * 0.095, 0.318, -0.1), P(0.60 + side * 0.125, 0.305, 0.6)],
              [0.07, 0.13, 0.11], skin, s)
        curve([P(0.60 + side * 0.10, 0.33, 0.2), P(M + side * 0.085, 0.375, -0.2), P(M + side * 0.05, 0.388, -0.8)],
              [0.16, 0.11, 0.07], warm, s)
        # nostril mounds with dark pits
        curve([P(M - 0.022 + side * 0.037, 0.357, -1.28), P(M - 0.022 + side * 0.042, 0.372, -1.42)], [0.095, 0.075], plate, 0.022)
        cubes([P(M - 0.022 + side * 0.047 + i * 0.004, 0.368 + j * 0.004, -1.52) for i in range(-2, 3) for j in range(-1, 2)
               if abs(i) + abs(j) < 3], 0.03, mat("070504"))
        # the eye: deep in a dark socket, almond, slit pupil, under a brow that drops towards the nose
        eu, ev = 0.595 + side * 0.075, 0.300
        socket = Voxels(0.024)
        socket.blob(P(eu, ev, -0.28), (0.17, 0.07, 0.095))
        socket.make(["0e0b0a"], 0.9)
        for i in range(-9, 10):
            for j in range(-3, 4):
                if (i / 9.5) ** 2 + ((j - i * side * -0.16) / 2.6) ** 2 <= 1:
                    tone = "ffcf5a" if abs(i) < 5 and abs(j) < 2 else "ff6a10"
                    cubes([P(eu + i * 0.0034, ev + j * 0.0030 - i * side * 0.0006, -0.42)], 0.021, mat(tone, 0.3, 2.2))
        cubes([P(eu, ev + k * 0.0030, -0.47) for k in range(-2, 3)], 0.022, mat("100502"))
        curve([P(0.592 + side * 0.017, 0.299, -0.55), P(eu - side * 0.012, 0.281, -0.52), P(eu + side * 0.055, 0.268, -0.2),
               P(0.60 + side * 0.17, 0.245, 0.45)], [0.055, 0.095, 0.08, 0.03], plate, s, 0.5, 2, 0.1)
        curve([P(eu - side * 0.03, 0.318, -0.45), P(eu + side * 0.035, 0.314, -0.28)], [0.04, 0.045], skin, 0.022)  # lower lid
        # two pairs of ridged horns sweeping back and up
        curve([P(0.60 + side * 0.055, 0.252, 0.1), P(0.60 + side * 0.105, 0.205, 0.55), P(0.60 + side * 0.15, 0.172, 1.1),
               P(0.60 + side * 0.165, 0.125, 1.5)], [0.15, 0.12, 0.08, 0.018], horn, 0.026, 0.45, 2, 0.16)
        curve([P(0.60 + side * 0.10, 0.268, 0.4), P(0.60 + side * 0.18, 0.245, 0.9), P(0.60 + side * 0.245, 0.198, 1.4)],
              [0.10, 0.065, 0.014], horn, 0.026, 0.45, 2, 0.16)
        curve([P(0.60 + side * 0.018, 0.245, 0.15), P(0.60 + side * 0.04, 0.200, 0.6), P(0.60 + side * 0.05, 0.160, 1.0)],
              [0.09, 0.06, 0.012], horn, 0.024, 0.45, 2, 0.16)
        for k in range(5):  # the frill: long blades laid back along the jaw
            v0 = 0.288 + k * 0.022
            curve([P(0.60 + side * 0.115, v0, 0.4), P(0.60 + side * (0.165 - k * 0.006), v0 - 0.002 + k * 0.004, 0.9),
                   P(0.60 + side * (0.205 - k * 0.014), v0 - 0.018 + k * 0.01, 1.3)], [0.09 - k * 0.008, 0.055, 0.01],
                  skin if k < 3 else warm, 0.028, 0.6, 2)
        # fangs and teeth down the lip
        for u, v0, ln, r in ((0.035, 0.384, 0.036, 0.040), (0.021, 0.389, 0.019, 0.027), (0.048, 0.377, 0.018, 0.027),
                             (0.059, 0.370, 0.014, 0.023), (0.007, 0.392, 0.013, 0.022)):
            u_ = M - 0.022 + side * u
            curve([P(u_, v0, -1.32 + u * 5), P(u_ - side * 0.002, v0 + ln, -1.38 + u * 5)], [r, 0.007], ["8a7a58", "75674a"], 0.018, 0.4)
        for u, v0, ln in ((0.030, 0.424, 0.026), (0.047, 0.413, 0.015), (0.012, 0.430, 0.011)):
            u_ = M - 0.022 + side * u
            curve([P(u_, v0, -1.1 + u * 5), P(u_, v0 - ln, -1.15 + u * 5)], [0.030, 0.007], ["6e6046", "5c503a"], 0.018, 0.4)
        # upper lip edge
        curve([P(M - 0.022, 0.386, -1.38), P(M - 0.022 + side * 0.045, 0.376, -1.12), P(M + side * 0.07, 0.352, -0.55)],
              [0.05, 0.055, 0.06], warm, 0.022)
    # scales: overlapping chevrons down the bridge of the nose, and a crest up the forehead
    for k in range(13):
        t = k / 12.0
        mid_u, v0, dd = 0.595 - 0.044 * t, 0.246 + 0.106 * t, -0.28 - 1.22 * t
        wide = 0.030 - 0.012 * math.sin(t * math.pi) + 0.004 * (k > 10)
        for side in (-1, 1):
            curve([P(mid_u, v0 + 0.006, dd - 0.06), P(mid_u + side * wide, v0 - 0.004, dd + 0.08)], [0.042, 0.026], plate, 0.02, 0.4, 1)
        if k < 8:
            curve([P(mid_u, v0, dd - 0.05), P(mid_u, v0 - 0.02 + t * 0.008, dd + 0.12)], [0.04, 0.006], horn, 0.018, 0.4, 1)
    # the open maw and the lower jaw hanging below it
    maw = Voxels(0.03)
    maw.bone(P(M - 0.022, 0.402, -0.95), P(M, 0.375, -0.2), 0.14, 0.2)
    maw.make(["120705", "1a0a06"], 0.9)
    curve([P(0.60, 0.372, 0.35), P(0.575, 0.422, -0.5), P(M - 0.022, 0.436, -1.12)], [0.24, 0.125, 0.095], warm, s, 0.65, 3)
    for u, ln in ((-0.028, 0.026), (-0.008, 0.045), (0.014, 0.034), (0.033, 0.022), (-0.045, 0.018)):  # beard of spines
        u_ = M - 0.018 + u
        curve([P(u_, 0.440, -0.95), P(u_ + u * 0.15, 0.450 + ln, -0.9)], [0.055, 0.008], warm, 0.022, 0.6)
    body = Voxels(0.075)  # neck coiling away, barely out of the dark
    body.bone(P(0.61, 0.30, 1.4), P(0.34, 0.30, 3.0), 0.55, 0.9)
    body.bone(P(0.34, 0.30, 3.0), P(0.10, 0.50, 3.2), 0.9, 0.6)
    body.bone(P(0.34, 0.33, 2.8), P(0.30, 0.52, 2.4), 0.5, 0.3)
    body.make(["121819", "192021", "0e1314"], 0.75, 2)


def rocks():
    stone = ["242a2a", "1d2224", "2c3230", "181c1e"]
    moss = ["2c3d1c", "3a4a22", "223218", "4a4e24"]
    s = 0.075

    def pile(u, v, depth, rx, rz, n, mossy=True):
        c = np.array(at(u, v, depth))
        body, top = Voxels(s), Voxels(s * 0.7)
        for _ in range(n):
            p = c + np.array((RNG.uniform(-rx, rx), RNG.uniform(-0.4, 0.4), RNG.uniform(-rz, rz)))
            r = np.array((RNG.uniform(0.16, 0.42), 0.35, RNG.uniform(0.14, 0.5)))
            body.blob(p, r)
            if mossy and RNG.random() < 0.5:
                top.blob(p + np.array((0, -0.12, r[2] * 0.82)), (r[0] * 0.8, 0.3, 0.07))
        body.make(stone, 0.9, 2)
        if top.shapes:
            top.make(moss, 0.95, 1)

    for side, u in ((-1, -0.02), (1, 1.03)):
        pile(u, 0.76, 0.4, 0.28, 0.55, 22)
        pile(u - side * 0.07, 0.83, -0.6, 0.35, 0.25, 14)
        pile(u, 0.60, 1.8, 0.35, 1.0, 22)
        pile(u - side * 0.1, 0.70, 2.6, 0.5, 0.6, 18)
        pile(u + side * 0.05, 0.32, 3.4, 0.35, 2.0, 24, False)
    for i in range(26):  # stalactites and the cave's roof
        u = RNG.random()
        edge = abs(u - 0.5) * 2
        depth = RNG.uniform(0.4, 4.0)
        top = at(u, -0.01, depth)
        length = (0.2 + edge ** 2 * 1.3) * RNG.uniform(0.4, 1.0)
        spike(np.array(top), np.array(top) - np.array((0, 0, length)), 0.12 + 0.1 * RNG.random(), ["10161a", "161d22", "0b1014"], 0.05)
    pile(0.15, 0.0, 1.5, 0.6, 0.2, 12, False)
    pile(0.88, 0.0, 1.5, 0.6, 0.2, 12, False)


def ground():
    s = 0.065
    xs = np.arange(-3.4, 3.4, s)
    ys = np.arange(-3.6, 6.5, s)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    rough = NPR.random(X.shape)
    low = NPR.random((40, 60))
    L = low[((X + 3.4) * 5).astype(int) % 40, ((Y + 3.6) * 5).astype(int) % 60]
    path = np.abs(X - 0.06 - 0.25 * np.sin(Y * 0.7)) < 0.75 + 0.25 * L
    Z = -s / 2 + np.round((L - 0.5) * 2.2) * s * 0.5 + np.where(path, 0, np.minimum(0.5, np.maximum(0, np.abs(X) - 0.9) * 0.3)) + (rough > 0.93) * s * 0.7
    pts = np.stack([X, Y, Z], -1)
    for mask, tones in ((path, ["3e2e20", "4a3826", "33261c", "55422c"]), (~path, ["22301a", "2c3a1e", "1a2416", "30301e"])):
        pick = (rough * 97).astype(int) % len(tones)
        for k, tone in enumerate(tones):
            sel = mask & (pick == k)
            cubes(pts[sel], s, mat(tone, 0.95))
            cubes(pts[sel] - np.array((0, 0, s)), s, mat(tone, 0.95))
    for _ in range(46):  # loose stones, mostly to the sides of the path
        x = RNG.choice((-1, 1)) * RNG.uniform(0.5, 2.2)
        v = Voxels(0.05)
        v.blob((x, RNG.uniform(-3.0, 2.5), 0.03 + max(0, abs(x) - 0.9) * 0.3), (RNG.uniform(0.07, 0.22), 0.14, RNG.uniform(0.05, 0.13)))
        v.make(["2a2c2a", "383a34", "1e2020"], 0.9, 2)


def plants(lights):
    def mushroom(u, v, depth, scale, cap, glow):
        p = np.array(at(u, v, depth))
        q = 0.032
        cubes([p + np.array((0, 0, k * q)) for k in range(int(4 * scale))], q, mat("b8ac8c"))
        top = p + np.array((0, 0, int(4 * scale) * q))
        cells = [top + np.array((i * q, j * q, k * q)) for i in range(-3, 4) for j in range(-3, 4) for k in range(3)
                 if (i / (3.4 * scale)) ** 2 + (j / (3.4 * scale)) ** 2 + (k / (2.4 * scale)) ** 2 <= 1]
        cubes(cells, q, mat(cap, 0.6, glow))

    for u, v, depth, sc in ((0.225, 0.715, -0.2, 1.0), (0.10, 0.665, 0.6, 0.8), (0.12, 0.69, 0.4, 0.55)):
        mushroom(u, v, depth, sc, "3ee0b0", 3.0)
        lights.append((np.array(at(u, v - 0.01, depth - 0.2)), 5.0, (0.2, 1.0, 0.7)))
    for u, v, depth, sc in ((0.035, 0.745, -1.0, 1.1), (0.825, 0.715, 0.0, 1.0), (0.31, 0.745, 0.5, 0.65), (0.80, 0.755, -0.4, 0.5), (0.07, 0.77, -1.2, 0.6)):
        mushroom(u, v, depth, sc, "c8903e", 0.5)
    for _ in range(420):  # tufts and little leaves
        side = RNG.choice((-1, 1))
        x, y = side * RNG.uniform(0.75, 2.1), RNG.uniform(-2.6, 2.6)
        z = max(0, abs(x) - 0.9) * 0.3
        tone = RNG.choice(["2f5a2c", "24481f", "3c6a30", "1e5a48"])
        cubes([(x, y, z + k * 0.03) for k in range(RNG.randint(1, 4))], 0.03, mat(tone, 0.9))


def hero(lights):
    rig = HR.hero_rig("m")
    HR.show(rig, "m", "base")
    for piece in ("boots_leather", "legs_leather", "gloves_leather", "armor_leather"):
        HR.show(rig, "m", piece)
    HR.hair(rig, "m", "short", "show", True)
    pose = {"shoulder_r": (10, -30, 0), "elbow_r": (24, 0, 0), "hip_l": (0, 11, 0), "hip_r": (0, -11, 0), "ankle_l": (0, -8, 0),
            "ankle_r": (0, 8, 0), "neck": (-6, 0, -26), "chest": (0, 0, -6)}
    root = Matrix.Translation((0.03, 0.0, 0.0)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Scale(1.12, 4)
    want = Vector((0.68, -0.28, 1.38))

    def miss(a):
        pose["shoulder_l"], pose["elbow_l"] = (a[0], a[1], a[2]), (a[3], 0, 0)
        rig.pose(pose, 0.0)
        rig.j["root"].matrix_basis = root
        bpy.context.view_layer.update()
        return (rig.j["hand_l"].matrix_world.translation - want).length + abs(a[2]) * 0.0005

    best = [30.0, 30.0, 0.0, 60.0]
    for step in (40, 20, 10, 5, 2):
        for _ in range(3):
            for i in range(4):
                best = min(([v + (d if k == i else 0) for k, v in enumerate(best)] for d in (-step, 0, step)), key=miss)
    miss(best)
    print("arm", best, flush=True)
    # a deep leather hood, open to the front, and a short cape down the back
    neck = rig.j["neck"].matrix_world
    turn = neck.to_3x3().normalized()
    centre = neck.translation + turn @ Vector((0, 0.0, 0.23))
    q = 0.0227
    for tone_k, tone in enumerate(("3a2618", "46301e", "2e1d12")):
        cells = []
        for i in range(-13, 14):
            for j in range(-13, 14):
                for k in range(-14, 15):
                    local = Vector((i * q, j * q, k * q))  # (+Y: the way the hero faces)
                    e = (local.x / 0.22) ** 2 + (local.y / 0.23) ** 2 + (local.z / 0.255) ** 2
                    opening = local.y > -0.01 and (local.x / 0.17) ** 2 + ((local.z + 0.04) / 0.215) ** 2 < 1
                    if 0.7 < e <= 1.12 and not opening and local.z > -0.19 and (i * 7 + j * 3 + k * 5) % 11 % 3 == tone_k:
                        cells.append([float(v) for v in centre + turn @ local])
        cubes(cells, q * 1.1, mat(tone, 0.85))
    cape = Voxels(0.03)
    cape.bone(np.array(centre + Vector((0, 0.12, -0.26))), np.array((0.03, 0.24, 0.8)), 0.19, 0.25)
    cape.make(["2c1c12", "352216", "241610"], 0.9, 2)
    hand = {k: np.array(rig.j["hand_" + k].matrix_world.translation) for k in "lr"}
    print("hands", {k: [round(float(a), 2) for a in v] for k, v in hand.items()}, flush=True)
    q = 0.024
    top = hand["l"] + np.array((0.0, -0.06, 0.34))
    for k in range(-9, 15):
        cubes([hand["l"] + np.array((0, -0.06, k * q))], q * 1.5, mat("4a2e1a"))
    cubes([top + np.array((i * q, j * q - 0.0, k * q)) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0)], q, mat("6a4a2a"))
    for layer, (tone, glow, radius, height) in enumerate((("ff5a10", 4.0, 0.105, 0.42), ("ff9a20", 7.0, 0.075, 0.32), ("ffe27a", 10.0, 0.045, 0.2))):
        cells = []
        for _ in range(260 - layer * 60):
            t = RNG.random() ** 1.4
            r = radius * (1 - t) ** 0.6 * (0.6 + math.sin(min(1, t * 3) * math.pi / 2) * 0.5)
            a = RNG.random() * 6.28
            cells.append(top + np.array((math.cos(a) * r * RNG.random() + math.sin(t * 7) * 0.03, math.sin(a) * r - 0.02 * layer,
                                         0.05 + t * height)))
        cubes(cells, q, mat(tone, 0.5, glow))
    cubes([top + np.array((RNG.uniform(-0.16, 0.16), 0, RNG.uniform(0.4, 0.95))) for _ in range(22)], 0.016, mat("ff8a20", 0.5, 6.0))
    lights.append((top + np.array((0.0, -0.28, 0.12)), 45.0, (1.0, 0.52, 0.18)))
    # the sword, held low and out
    h = hand["r"] + np.array((0.0, -0.05, 0.0))
    d = np.array((-0.80, -0.12, -0.55))
    d /= np.linalg.norm(d)
    side = np.cross(d, (0, 1, 0))
    for k in range(-6, 4):
        cubes([h + d * k * q], q * 1.5, mat("3a2416"))
    cubes([h + d * 4 * q + side * i * q for i in range(-5, 6)], q * 1.4, mat("8a6a34", 0.35))
    for k in range(5, 46):
        wide = 1 if k < 41 else 0
        for i in range(-wide, wide + 1):
            cubes([h + d * k * q + side * i * q], q * 1.15, mat("d8d4c8" if i == 1 or wide == 0 else "8e8a84", 0.22))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, samples = argv[0], int(argv[1]) if len(argv) > 1 else 24
    C.reset()
    OLD.set_metal(None)
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    data = bpy.data.cameras.new("c")
    data.sensor_fit = "VERTICAL"
    data.sensor_height = 36.0
    data.lens = 36.0 * 10.0 / FRAME_H
    cam = bpy.data.objects.new("c", data)
    cam.location, cam.rotation_euler = CAM, (math.pi / 2, 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    lights = []
    hero(lights)
    dragon()
    rocks()
    ground()
    plants(lights)
    cubes([(x * 0.6, 8.0, z * 0.6) for x in range(-16, 17) for z in range(-6, 18)], 0.62, mat("0a1114", 1.0))
    world = bpy.data.worlds.new("cave")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.006, 0.011, 0.015, 1)
    # warm light from the torch, cool light on the dragon from above, a little teal in the depths
    lights += [(np.array(at(0.30, 0.13, 1.2)), 85.0, (0.5, 0.68, 0.85)),   # cool key on the brow and snout
               (np.array(at(0.78, 0.13, 4.2)), 130.0, (0.45, 0.6, 0.8)),   # rim behind the horns
               (np.array(at(0.80, 0.47, 1.4)), 42.0, (1.0, 0.45, 0.14)),   # torchlight under the jaw
               (np.array(at(0.45, 0.50, 1.6)), 14.0, (1.0, 0.45, 0.18)),
               (np.array(at(0.12, 0.55, 2.0)), 34.0, (0.2, 0.55, 0.6)), (np.array(at(0.80, 0.68, -1.5)), 16.0, (1.0, 0.55, 0.25)),
               (np.array(at(0.15, 0.62, -2.0)), 16.0, (0.35, 0.5, 0.65)), (np.array((0.5, -0.85, 1.9)), 5.0, (1.0, 0.62, 0.32))]
    for p, power, colour in lights:
        light = bpy.data.lights.new("l", "POINT")
        light.energy, light.color, light.shadow_soft_size = power, colour, 0.1
        o = bpy.data.objects.new("l", light)
        o.location = Vector([float(a) for a in p])
        scene.collection.objects.link(o)
    scene.render.film_transparent = False
    scene.view_settings.exposure = 0.35
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("saved", out)


main()
