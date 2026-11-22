"""Hand-built voxel hero base, underwear only, ~6,000 voxels (58 tall), after
reference_art/characters/hero_voxel_mage_reference.png. Procedural voxel rules (tubes, ellipsoids, hair
strands and locks, front-surface face features), flat colour per voxel, light from the upper left.
Coordinates: x right, y forward, z up (z=0 is the sole); voxel (x, y, z) fills x-.5..x+.5, y-.5..y+.5, z..z+1.
Parts hang on the shared rig (render_characters.Rig); the head is on `neck`.

    blender -b --python tools/blender/hero_vox_hand60.py -- <out.png> [--zoom=1] [--row=5] [--samples=24] [--lx=0.55]
"""
import math
import os
import random
import sys

import bpy

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402

F = 256
VOX = 0.045 * 36 / 58
BUILD = R.Build(head_r=0.17, thigh=0.225, shin=0.18, ankle=0.11, hip_w=0.09, spine=0.09, chest_h=0.315,
                shoulder_w=0.2475, upper_arm=0.18, forearm=0.16)
PAL = {
    "skin_l": "#f6c9a8", "skin": "#eab08c", "skin_sh": "#cc8c6c", "skin_dk": "#a96d52",
    "hair_d": "#2a180c", "hair": "#4b2b18", "hair_m": "#6c3f22", "hair_l": "#8f5b33",
    "blue_d": "#1d3f9e", "blue": "#2d6bea", "blue_l": "#7db0ff", "white": "#f8f4ec", "line": "#2b1a24",
    "brow": "#3a2414", "mouth": "#b5574a", "blush": "#e58c7c",
    "short_l": "#f4f0e2", "short": "#e8e3d4", "short_sh": "#c4bead", "short_dk": "#9e9888",
    "band_l": "#a39d8f", "band": "#8e887b", "band_sh": "#6f6a5e", "nail": "#f4c8aa",
}
ORDER = list(PAL)
SKIN = ("skin_l", "skin", "skin_sh", "skin_dk")
SHORT = ("short_l", "short", "short_sh", "short_dk")
BAND = ("band_l", "band", "band_sh", "band_sh")
HAIR = ("hair_l", "hair_m", "hair", "hair_d")
LX = 0.55
G = {}  # (x, y, z) -> (colour, tag)


def light():
    v = (LX, -0.25, 0.85)
    n = math.sqrt(sum(a * a for a in v))
    return tuple(a / n for a in v)


def tone(n, pal):
    m = math.sqrt(sum(a * a for a in n)) or 1.0
    L = light()
    d = sum(a * b for a, b in zip(n, L)) / m
    return pal[0] if d > 0.55 else pal[1] if d > 0.05 else pal[2] if d > -0.4 else pal[3]


def interp(tab, z):
    if z <= tab[0][0]:
        return tab[0][1:]
    for a, b in zip(tab, tab[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(p + (q - p) * t for p, q in zip(a[1:], b[1:]))
    return tab[-1][1:]


def tube(tag, z0, z1, fn, pal, nzf=None):
    """Fill elliptical slices z0..z1; fn(z) -> (cx, cy, rx, ry)."""
    for z in range(z0, z1 + 1):
        cx, cy, rx, ry = fn(z)
        if rx <= 0 or ry <= 0:
            continue
        nz = nzf(z) if nzf else (0.9 if z == z1 else -0.9 if z == z0 else 0.0)
        for x in range(int(cx - rx) - 1, int(cx + rx) + 3):
            for y in range(int(cy - ry) - 1, int(cy + ry) + 3):
                dx, dy = x - cx, y - cy
                if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0:
                    G[(x, y, z)] = (tone((dx / rx ** 2, dy / ry ** 2, nz), pal), tag)


def front(tag, x, z):
    ys = [k[1] for k, v in G.items() if k[0] == x and k[2] == z and v[1] == tag]
    return max(ys) if ys else None


def setc(x, y, z, c, tag=None):
    if (x, y, z) in G or tag:
        G[(x, y, z)] = (c, tag or G[(x, y, z)][1])


def hsh(i):
    return ((int(i) * 2654435761) % 4294967296) / 4294967296.0


# ---------------------------------------------------------------- body
def body():
    leg = [(3, 2.1, 2.1), (6, 2.4, 2.4), (9, 2.8, 2.7), (12, 3.0, 3.0), (14, 3.1, 3.1)]
    foot = [(0, 1.8, 3.3, 5.6), (1, 1.8, 3.6, 6.2), (2, 1.8, 3.6, 6.4), (3, 1.2, 2.7, 4.8), (4, 0.3, 2.2, 3.0)]
    for sg, tg in ((1, "legR"), (-1, "legL")):
        tube(tg, 3, 14, lambda z, sg=sg: (sg * 3.3, 0, *(interp(leg, z) * 1)[:2]), SKIN)
        tube(tg, 0, 4, lambda z, sg=sg: (sg * 3.4, interp(foot, z)[0], interp(foot, z)[1], interp(foot, z)[2]), SKIN)
        # toes: big-toe nail, gaps between toes
        yf = front(tg, sg * 4, 1)
        for x in (3, 5):
            for z in (0, 1):
                setc(sg * x, front(tg, sg * x, z), z, "skin_sh")
        setc(sg * 2, front(tg, sg * 2, 2), 2, "nail")
        setc(sg * 3, front(tg, sg * 3, 2), 2, "skin_l")
        # heel and ankle bones
        setc(sg * 5, 0, 4, "skin_sh")
    torso = [(22, 4.6, 3.5), (26, 4.9, 3.7), (30, 6.2, 4.1), (33, 6.4, 4.0), (34, 4.0, 3.2)]
    tube("torso", 22, 34, lambda z: (0, 0, interp(torso, z)[0], interp(torso, z)[1]), SKIN)
    tube("head", 34, 38, lambda z: (0, 0.3, 2.9, 2.7), SKIN)
    for x in range(-4, 5):  # pec line, collarbones, navel
        yf = front("torso", x, 28)
        if yf is not None and abs(x) >= 1:
            setc(x, yf, 28, "skin_sh")
        yf = front("torso", x, 33)
        if yf is not None and 1 <= abs(x) <= 4:
            setc(x, yf, 33, "skin_sh")
    setc(0, front("torso", 0, 25), 25, "skin_dk")
    for z in (25, 26):
        setc(0, front("torso", 0, z), z, "skin_sh")
    # arms
    armr = [(13, 1.9), (19, 2.0), (22, 2.1), (26, 2.3), (30, 2.4), (33, 2.2)]
    for sg, tg in ((1, "armR"), (-1, "armL")):
        tube(tg, 19, 33, lambda z, sg=sg: (sg * 8.3, 0, interp(armr, z)[0], interp(armr, z)[0]), SKIN)
        tube(tg, 15, 18, lambda z, sg=sg: (sg * 8.4, 0.3, 2.3, 2.0), SKIN)
        for i, x in enumerate((7, 8, 9, 10)):  # curled fingers
            c = "skin" if i % 2 == 0 else "skin_sh"
            for z in (12, 13, 14):
                for y in (-1, 0, 1):
                    if z == 12 and y == -1:
                        continue
                    if z == 14 and y == 1 and False:
                        continue
                    cc = c if (y == 1 or z < 14) else "skin_l"
                    G[(sg * x, y, z)] = (cc if y == 1 else "skin_sh" if y == -1 else "skin", tg)
        for (x, y, z, c) in ((6, 1, 16, "skin_l"), (6, 2, 16, "skin"), (6, 1, 15, "skin_sh"), (6, 2, 15, "skin_sh"),
                             (6, 3, 16, "nail"), (6, 3, 15, "skin_sh")):
            G[(sg * x, y, z)] = (c, tg)
    # shorts
    band = [(20, 5.2, 4.2), (22, 5.4, 4.4)]
    hips = [(15, 6.6, 4.8), (19, 5.9, 4.5), (20, 5.4, 4.3)]
    tube("shorts", 15, 19, lambda z: (0, 0, interp(hips, z)[0], interp(hips, z)[1]), SHORT)
    tube("band", 20, 22, lambda z: (0, 0, interp(band, z)[0], interp(band, z)[1]), BAND)
    for x in range(-6, 7):  # light top edge of waistband
        for y in range(-5, 6):
            if (x, y, 22) in G and G[(x, y, 22)][1] == "band":
                G[(x, y, 22)] = ("band_l", "band")
    for sg, tg in ((1, "legR"), (-1, "legL")):
        tube("shorts_" + tg, 10, 15, lambda z, sg=sg: (sg * 3.3, 0, 3.8 + 0.15 * (15 - z), 4.1 + 0.12 * (15 - z)), SHORT)
        for x in range(sg * 0, sg * 8, sg):  # hem
            for y in range(-6, 7):
                if (x, y, 10) in G and G[(x, y, 10)][1].startswith("shorts_"):
                    G[(x, y, 10)] = ("short_dk", G[(x, y, 10)][1])
    for z in range(15, 20):  # fly seam, diagonal folds
        setc(0, front("shorts", 0, z), z, "short_sh")
    for sg in (1, -1):
        for i in range(5):
            x, z = sg * (1 + i), 19 - i
            yf = front("shorts", x, z)
            if yf is None:
                yf = front("shorts_legR" if sg > 0 else "shorts_legL", x, z)
            if yf is not None:
                setc(x, yf, z, "short_sh")
                setc(x, yf, z - 1, "short_l") if i % 2 == 0 else None


# ---------------------------------------------------------------- head
def head():
    cz = 45.5

    def fn(z):
        t = max(-1.0, min(1.0, (z - cz) / 9.5))
        s = math.sqrt(max(0.0, 1 - t * t))
        k = 0.78 + 0.22 * (z - 36) / 6 if z < 42 else 1.0
        return 0, 0.5, 8.2 * s * k, 7.8 * s * k

    tube("head", 36, 55, fn, SKIN, nzf=lambda z: max(-1.0, min(1.0, (z - cz) / 9.5)))
    skin = {k: v for k, v in G.items() if v[1] == "head"}

    def fs(x, z):
        ys = [k[1] for k in skin if k[0] == x and k[2] == z]
        return max(ys) if ys else None

    # ears
    for s in (1, -1):
        for y in range(-1, 3):
            for z in range(41, 45):
                G[(s * 9, y, z)] = ("skin_sh" if 0 <= y <= 1 and 42 <= z <= 43 else "skin", "head")
        G[(s * 10, 0, 43)] = ("skin", "head")
    hair_()
    # face on the front skin surface
    eye = {46: ("line",) * 5, 45: ("blue_d",) * 4 + ("line",), 44: ("white", "blue", "blue", "blue_d", "line"),
           43: ("blue", "blue", "blue", "blue", "skin_sh"), 42: ("blue_l", "blue_l", "blue", "blue_l", "skin_sh")}
    for s in (1, -1):
        for z, cs in eye.items():
            for i, c in enumerate(cs):
                x = s * (2 + i)
                y = fs(x, z)
                if y is not None:
                    G[(x, y, z)] = (c, "head")
        for z, x in ((45, 3), (43, 5)):  # highlights
            y = fs(s * x, z)
            G[(s * x, y, z)] = ("white", "head")
        y = fs(s * 6, 47)
        G[(s * 7, fs(s * 7, 47) or 4, 47)] = ("line", "head")  # lash flick
        for x, z in ((2, 48), (3, 48), (4, 49), (5, 49), (6, 49)):
            G[(s * x, fs(s * x, z), z)] = ("brow", "head")
        for x in (4, 5, 6):  # blush
            for z in (39, 40):
                y = fs(s * x, z)
                if y is not None:
                    G[(s * x, y, z)] = ("blush", "head")
        G[(s * 2, fs(s * 2, 38), 39)] = ("skin_sh", "head")
    G[(0, fs(0, 41) + 1, 41)] = ("skin_l", "head")
    G[(0, fs(0, 40) + 1, 40)] = ("skin_sh", "head")
    for x in (-1, 0, 1):
        G[(x, fs(x, 38), 38)] = ("mouth", "head")
    G[(0, fs(0, 37), 37)] = ("skin_sh", "head")


def lock(p0, p1, w0, w1, base, seed=0):
    n = int(max(abs(a - b) for a, b in zip(p0, p1)) * 2) + 1
    L = light()
    for i in range(n + 1):
        t = i / n
        c = [a + (b - a) * t for a, b in zip(p0, p1)]
        r = w0 + (w1 - w0) * t
        for x in range(int(c[0] - r) - 1, int(c[0] + r) + 2):
            for y in range(int(c[1] - r) - 1, int(c[1] + r) + 2):
                for z in range(int(c[2] - r) - 1, int(c[2] + r) + 2):
                    d = (x - c[0], y - c[1], z - c[2])
                    if math.sqrt(sum(a * a for a in d)) <= r + 0.15:
                        e = sum(a * b for a, b in zip(d, L)) / (r + 0.3)
                        k = base + (-1 if e > 0.45 else 1 if e < -0.45 else 0)
                        G[(x, y, z)] = (HAIR[max(0, min(3, k))], "head")


def hair_():
    rnd = random.Random(11)
    cx, cy, cz, rx, ry, rz = 0.0, -0.8, 46.6, 9.6, 9.3, 10.4
    for x in range(-12, 13):
        for y in range(-12, 12):
            for z in range(34, 60):
                u = (x - cx, y - cy, z - cz)
                if (u[0] / rx) ** 2 + (u[1] / ry) ** 2 + (u[2] / rz) ** 2 > 1.0:
                    continue
                ax = abs(x)
                if y > 2:
                    if not (z >= 51 or (ax >= 8.5 and z >= 48)):
                        continue
                elif y > -3:
                    if z < (44 if ax > 7.5 else 48):
                        continue
                elif z < 37:
                    continue
                el = u[2] / rz
                ang = math.atan2(u[1], u[0])
                sid = math.floor(24 * ang / (2 * math.pi) + 2.5 * (1 - el))
                nrm = (u[0] / rx ** 2, u[1] / ry ** 2, u[2] / rz ** 2)
                m = math.sqrt(sum(a * a for a in nrm)) or 1
                L = light()
                d = sum(a * b for a, b in zip(nrm, L)) / m
                v = 0.9 * d + (hsh(sid) - 0.5) * 1.1
                G[(x, y, z)] = (("hair_l" if v > 0.85 else "hair_m" if v > 0.3 else "hair" if v > -0.25 else "hair_d"), "head")
    # fringe locks over the forehead, swept to the right
    for x0, ze, b in ((-7, 52, 2), (-5.5, 51.5, 1), (-3.8, 52.5, 2), (-2, 51.5, 1), (-0.2, 53, 2), (1.8, 51.5, 1),
                      (3.6, 52.5, 2), (5.5, 51.5, 1), (7, 52, 2)):
        lock((x0, 6.0, 56), (x0 + 1.4, 8.8, ze), 1.7, 0.5, b)
    # side locks in front of the ears and long back locks
    for s in (1, -1):
        lock((s * 8.0, 2.5, 52), (s * 8.8, 3.5, 47), 1.5, 0.5, 2)
        lock((s * 9.5, -3, 50), (s * 9.8, -4, 41), 1.6, 0.5, 3)
    for x0 in (-6, -3, 0, 3, 6):
        lock((x0, -8, 49), (x0 * 1.1, -9.5, 36), 1.8, 0.5, 3 if x0 % 2 else 2)
    # spiky tufts for a swept, layered silhouette
    for k in range(16):
        a = rnd.uniform(0, 2 * math.pi)
        e = rnd.uniform(0.15, 1.0)
        px = cx + rx * math.cos(a) * math.sqrt(1 - e * e)
        py = cy + ry * math.sin(a) * math.sqrt(1 - e * e)
        pz = cz + rz * e
        if py > 1 and pz < 52:
            continue
        ln = rnd.uniform(2.0, 3.8)
        dx, dy, dz = px - cx, py - cy, pz - cz
        m = math.sqrt(dx * dx + dy * dy + dz * dz)
        d = (dx / m + 0.3, dy / m, dz / m * 0.4 - 0.6)
        lock((px - d[0], py - d[1], pz - d[2]), (px + d[0] * ln, py + d[1] * ln, pz + d[2] * ln),
             1.5, 0.4, rnd.choice((1, 1, 2)))


# ---------------------------------------------------------------- parts
NB = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def split():
    keep = {k: v for k, v in G.items() if not all((k[0] + a, k[1] + b, k[2] + e) in G for a, b, e in NB)}
    P = {}

    def put(name, k, c):
        P.setdefault(name, {})[k] = c

    for k, (c, tag) in keep.items():
        z = k[2]
        if tag == "head":
            put("neck", k, c)
        elif tag == "torso":
            put("pelvis" if z <= 22 else "chest", k, c)
        elif tag == "band":
            put("pelvis", k, c)
        elif tag == "shorts":
            put("pelvis", k, c)
        elif tag.startswith("shorts_") or tag.startswith("leg"):
            sd = ("r" if tag[-1] == "R" else "l")
            put(("hip_" if z >= 11 else "knee_" if z >= 5 else "ankle_") + sd, k, c)
        elif tag.startswith("arm"):
            sd = ("r" if tag[-1] == "R" else "l")
            put(("shoulder_" if z >= 27 else "elbow_" if z >= 21 else "hand_") + sd, k, c)
    return P


QUADS = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
         (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
         (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}


def make_mesh(name, vox, joint, mats):
    verts, faces, midx, vi = [], [], [], {}

    def vert(p):
        if p not in vi:
            vi[p] = len(verts)
            verts.append((p[0] * VOX, p[1] * VOX, p[2] * VOX))
        return vi[p]

    for (x, y, z), c in vox.items():
        for (dx, dy, dz), cs in QUADS.items():
            if (x + dx, y + dy, z + dz) in vox:
                continue
            faces.append([vert((x - 0.5 + a, y - 0.5 + b, z + e)) for a, b, e in cs])
            midx.append(ORDER.index(c))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for m in mats:
        me.materials.append(m)
    for p, mi in zip(me.polygons, midx):
        p.material_index = mi
        p.use_smooth = False
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = joint
    o.matrix_parent_inverse = joint.matrix_world.inverted()
    return o


def main():
    global LX
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = [a for a in argv if not a.startswith("--")][0]
    opt = {a[2:].split("=")[0]: (a.split("=")[1] if "=" in a else "1") for a in argv if a.startswith("--")}
    LX = float(opt.get("lx", LX))
    zoom = int(opt.get("zoom", 1))
    body()
    head()
    parts = split()
    R._mats.clear()
    C.reset()
    scene = bpy.context.scene
    cam = C.camera(F * zoom, F * zoom, base_from_bottom=60 * zoom, ss=1)
    cam.data.ortho_scale /= zoom
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    rig = R.Rig(BUILD)
    bpy.context.view_layer.update()
    mats = [R.flat(k, v, 0.95) for k, v in PAL.items()]
    total = 0
    for jn, vox in parts.items():
        total += len(vox)
        make_mesh(jn, vox, rig.j[jn], mats)
    zs = [z for v in parts.values() for (_, _, z) in v]
    scene.cycles.samples = int(opt.get("samples", 24))
    yaw = R.row_yaws(cam)[int(opt.get("row", 5))]
    rig.pose(H.ANIMS["stance"][1](BUILD, 0), yaw)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"voxels={total} height={max(zs) + 1} -> {out}", flush=True)


main()
