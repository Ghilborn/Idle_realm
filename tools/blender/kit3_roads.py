"""Tier-1 road art mock-ups (create_art_assets ladder): cobble trade road, dirt road + path + signpost
junction, timber bridge, raised swamp boardwalk, props (lamppost day/dusk, milestone, split-rail fence).
One direction (SE iso), A 2.0 (art scale 2.0), 1:1 phone-pixel frame = the 2x render halved.

  KIT_ART_SCALE=2 blender -b --python tools/blender/kit3_roads.py -- <out dir> [piece ...] [--samples=12]
pieces: trade junction bridge boardwalk props props_dusk montage   (default: all but montage; montage last)
The montage needs the six frames plus the two references downscaled in <out dir>/ref_*.png
(made by `--refs=<dir with the jpgs>`).
"""
import math
import os
import random
import sys
import time

import bmesh
import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

W1, H1 = 440, 330          # 1:1 phone-pixel frame; rendered at 2x
BASE = 125                 # origin height above the 1x frame bottom
LREG = 6.6                 # region edge in cells


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def tone(c, t):
    return tuple(max(0.0, min(1.0, v * t)) for v in c)


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def hsh(*a):
    h = 2166136261
    for v in a:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return h / 4294967296.0


def vn(x, y, seed=1):
    """Smooth value noise 0..1."""
    xi, yi = math.floor(x), math.floor(y)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hsh(xi, yi, seed), hsh(xi + 1, yi, seed)
    c, d = hsh(xi, yi + 1, seed), hsh(xi + 1, yi + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


CUBE_V = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


class B:
    """Collects voxel-ish geometry into one mesh with a per-face colour layer."""

    def __init__(s, name):
        s.name = name
        s.bm = bmesh.new()
        s.col = s.bm.loops.layers.color.new("c")

    def _face(s, vs, rgb):
        try:
            f = s.bm.faces.new(vs)
        except ValueError:
            return
        for l in f.loops:
            l[s.col] = (rgb[0], rgb[1], rgb[2], 1.0)

    def box(s, c, size, rgb, rot=(0, 0, 0), t=1.0):
        """Centre c, full size (x, y, z), optional Euler rotation about the centre."""
        m = mathutils.Euler(rot, "XYZ").to_matrix() if any(rot) else None
        vs = []
        for p in CUBE_V:
            v = mathutils.Vector((p[0] * size[0] / 2, p[1] * size[1] / 2, p[2] * size[2] / 2))
            if m:
                v = m @ v
            vs.append(s.bm.verts.new((c[0] + v.x, c[1] + v.y, c[2] + v.z)))
        for fi, f in enumerate(CUBE_F):
            tt = t * (1.0 if fi == 1 else 0.93 if fi in (2, 5) else 0.84 if fi in (3, 4) else 0.7)
            s._face([vs[i] for i in f], tone(rgb, tt))

    def blob(s, c, r, rgb, rotz=0.0, seg=(8, 5), t=1.0):
        """Flattened-sphere (rounded stone) with radii r = (rx, ry, rz)."""
        n, m = seg
        rings = []
        for j in range(1, m):
            a = math.pi * j / m
            rr, zz = math.sin(a), math.cos(a)
            rings.append([(rr * math.cos(2 * math.pi * i / n), rr * math.sin(2 * math.pi * i / n), zz) for i in range(n)])
        cz, sz = math.cos(rotz), math.sin(rotz)

        def vert(p):
            x, y, z = p[0] * r[0], p[1] * r[1], p[2] * r[2]
            return s.bm.verts.new((c[0] + x * cz - y * sz, c[1] + x * sz + y * cz, c[2] + z))

        top, bot = vert((0, 0, 1)), vert((0, 0, -1))
        rv = [[vert(p) for p in ring] for ring in rings]
        for i in range(n):
            k = (i + 1) % n
            sh = t * (1.0 if i in (n - 2, n - 3) else 0.85)  # no fancy: faces vary a little
            s._face([top, rv[0][k], rv[0][i]], tone(rgb, 1.05 * t))
            for j in range(len(rv) - 1):
                s._face([rv[j][i], rv[j][k], rv[j + 1][k], rv[j + 1][i]], tone(rgb, t * (1.05 - 0.2 * j / max(1, m - 2))))
            s._face([bot, rv[-1][i], rv[-1][k]], tone(rgb, 0.6 * t))

    def cyl(s, c, r, h, rgb, r2=None, seg=8, rot=(0, 0, 0), t=1.0):
        """Z-axis cylinder/cone centred on c (r2 = top radius)."""
        r2 = r if r2 is None else r2
        m = mathutils.Euler(rot, "XYZ").to_matrix()

        def vert(x, y, z):
            v = m @ mathutils.Vector((x, y, z))
            return s.bm.verts.new((c[0] + v.x, c[1] + v.y, c[2] + v.z))

        lo = [vert(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), -h / 2) for i in range(seg)]
        hi = [vert(r2 * math.cos(2 * math.pi * i / seg), r2 * math.sin(2 * math.pi * i / seg), h / 2) for i in range(seg)]
        for i in range(seg):
            k = (i + 1) % seg
            s._face([lo[i], lo[k], hi[k], hi[i]], tone(rgb, t * (0.8 + 0.25 * math.cos(2 * math.pi * (i + .5) / seg + 2.3))))
        if r2 > 0:
            s._face(hi[::1], tone(rgb, 1.05 * t))
        else:
            pass
        s._face(lo[::-1], tone(rgb, 0.6 * t))

    def pyramid(s, c, w, h, rgb):
        s.cyl(c, w / 2 * 1.414, h, rgb, r2=0.0001, seg=4, rot=(0, 0, math.pi / 4))

    def finish(s, mat):
        bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces[:])
        me = bpy.data.meshes.new(s.name)
        s.bm.to_mesh(me)
        s.bm.free()
        ob = bpy.data.objects.new(s.name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.data.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = False
        return ob


def mat_vc(name="vc", rough=0.85, bump=0.25, emit=0.0, noise_scale=70.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "c"
    nt.links.new(at.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = rough
    if emit > 0:
        nt.links.new(at.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    else:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = noise_scale
        no.inputs["Detail"].default_value = 4
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
        nt.links.new(no.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bs.inputs["Normal"])
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    return m


def water_tiles(b, rng, z, half, kind="light"):
    """The game's water tile look (terrain sheet row 13 / swamp row 15): flat blue slab, lighter horizontal
    ripple streaks, a few white sparkles (swamp: murky, duckweed specks)."""
    base, lights, spark = {
        "light": (lin("#3a5c83"), [lin("#4b7aa6"), lin("#3f6890"), lin("#58849f")], lin("#e4eef6")),
        "swamp": (lin("#3a4b4c"), [lin("#4d6663"), lin("#455c5a"), lin("#5a7a3a")], lin("#c9d6c0")),
    }[kind]
    b.box((0, 0, z - 0.1), (2 * half, 2 * half, 0.2), base)
    for _ in range(int(2 * half * 2 * half * 22)):
        x, y = rng.uniform(-half, half), rng.uniform(-half, half)
        ln, w = rng.uniform(0.12, 0.42), rng.uniform(0.035, 0.08)
        b.box((x, y, z + 0.006), (ln, w, 0.014), pick(rng, lights), rot=(0, 0, math.pi / 4))
    for _ in range(int(2 * half * 2 * half * 0.5)):
        b.box((rng.uniform(-half, half), rng.uniform(-half, half), z + 0.012), (0.045, 0.045, 0.012), spark)


# ---- palette -------------------------------------------------------------------------------
PAL = {
    "grass": [lin(h) for h in ("#5f8a3a", "#6c9742", "#52803a", "#79a24a", "#4a7436")],
    "cobble": [lin(h) for h in ("#a2a4ab", "#98a8bd", "#8693a2", "#bcb099", "#b4ad9c", "#7f8288", "#a9b2c0")],
    "cobble_w": [3, 3, 2, 2, 1.5, 1.2, 2],
    "mortar": lin("#2e2c2b"),
    "dirt": [lin(h) for h in ("#8c6c46", "#7d5f3d", "#9a7a50", "#86683f")],
    "rut": lin("#5a4430"),
    "path": [lin(h) for h in ("#a2865a", "#947a52", "#ab9064")],
    "pebble": [lin(h) for h in ("#8f8a80", "#a89c86", "#76736d", "#6c7078")],
    "timber": [lin(h) for h in ("#6a4a2d", "#7a5836", "#5d3f26", "#84623c")],
    "plank": [lin(h) for h in ("#8a6a42", "#7c5e3a", "#957550", "#6f5333", "#a2825a")],
    "iron": lin("#2a2b2e"),
    "stone": lin("#8b8e92"),
    "mud": [lin(h) for h in ("#4b4a34", "#3f4430", "#55503a", "#47532f")],
    "reed": [lin(h) for h in ("#7a8a3c", "#8f9a4a", "#6b7a34", "#a29a58")],
}


def pick(rng, lst, w=None):
    return rng.choices(lst, weights=w)[0]


def grass_col(x, y, rng):
    n = vn(x * 1.3, y * 1.3, 5)
    c = PAL["grass"][min(4, int(n * 5))]
    return tone(c, 0.9 + 0.2 * rng.random())


def terrain(b, rng, fn, step=0.08, lo=-0.22, half=LREG / 2):
    """Column field: fn(x, y) -> (height, rgb) or None (a hole)."""
    n = int(2 * half / step)
    for i in range(n):
        for j in range(n):
            x, y = -half + (i + .5) * step, -half + (j + .5) * step
            r = fn(x, y)
            if r is None:
                continue
            h, c = r
            b.box((x, y, (h + lo) / 2), (step, step, h - lo), c)


def tufts(b, rng, region, count, z=0.0, ok=None):
    x0, x1, y0, y1 = region
    for _ in range(count):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if ok and not ok(x, y):
            continue
        g = pick(rng, PAL["grass"])
        for _k in range(rng.randint(3, 6)):
            hh = rng.uniform(0.07, 0.17)
            b.box((x + rng.uniform(-.05, .05), y + rng.uniform(-.05, .05), z + hh / 2), (0.022, 0.022, hh),
                  tone(g, rng.uniform(0.9, 1.25)), rot=(rng.uniform(-.3, .3), rng.uniform(-.3, .3), 0))
        if rng.random() < 0.07:
            fc = pick(rng, [lin("#e8d85a"), lin("#f0f0e8"), lin("#d86a8a")])
            b.box((x, y, z + 0.14), (0.04, 0.04, 0.03), fc)


# ---- hero marker ---------------------------------------------------------------------------
def hero(b, x, y, z=0.0, rz=0.0):
    c, s = math.cos(rz), math.sin(rz)

    def at(dx, dy):
        return (x + dx * c - dy * s, y + dx * s + dy * c)

    parts = [  # dx, dy, z centre, sx, sy, sz, colour
        (-0.07, 0, 0.17, 0.11, 0.12, 0.34, lin("#3b2f28")), (0.07, 0, 0.17, 0.11, 0.12, 0.34, lin("#3b2f28")),
        (-0.07, 0, 0.5, 0.11, 0.12, 0.32, lin("#5a4a3a")), (0.07, 0, 0.5, 0.11, 0.12, 0.32, lin("#5a4a3a")),
        (0, 0, 0.9, 0.3, 0.17, 0.46, lin("#3f5f8f")), (0, 0, 0.68, 0.31, 0.18, 0.05, lin("#4a3524")),
        (-0.2, 0, 0.88, 0.09, 0.1, 0.4, lin("#3f5f8f")), (0.2, 0, 0.88, 0.09, 0.1, 0.4, lin("#3f5f8f")),
        (0, 0, 1.28, 0.2, 0.2, 0.2, lin("#c99a76")), (0, 0.01, 1.4, 0.22, 0.22, 0.09, lin("#4b3320")),
    ]
    for dx, dy, zz, sx, sy, sz, col in parts:
        px, py = at(dx, dy)
        b.box((px, py, z + zz), (sx, sy, sz), col, rot=(0, 0, rz))


# ---- surfaces ------------------------------------------------------------------------------
def yc_bend(x):
    return 0.95 * math.tanh(x / 1.8) / 1.0


def sett(b, c, size, rgb, rot, t=1.0):
    """Flat-topped sett with a slight bevel: full-size body plus a slightly inset, lighter cap."""
    sx, sy, sz = size
    b.box((c[0], c[1], c[2] + sz * 0.35), (sx, sy, sz * 0.7), tone(rgb, 0.92 * t), rot=(0, 0, rot))
    b.box((c[0], c[1], c[2] + sz * 0.7 + 0.004), (sx - 0.03, sy - 0.03, sz * 0.4), tone(rgb, 1.05 * t), rot=(0, 0, rot))


def cobbles(b, rng, yc, half_w=1.5, x0=-LREG / 2, x1=LREG / 2, only=None):
    """Brick-bond rows of larger flat-topped mixed setts along the road."""
    spx, spv = 0.25, 0.21
    rows = int((2 * half_w + 0.5) / spv)
    nx = int((x1 - x0) / spx)
    for j in range(rows):
        v0 = -half_w - 0.25 + j * spv
        for i in range(nx):
            x = x0 + i * spx + (spx / 2 if j % 2 else 0) + rng.uniform(-.012, .012)
            v = v0 + rng.uniform(-.01, .01)
            e = half_w + 0.07 * (vn(x * 2.7, 0.3, 11) - 0.5) * 2 + 0.05 * (vn(x * 7, v < 0, 12) - .5)
            if abs(v) > e + 0.02 and not (abs(v) < e + 0.1 and rng.random() < 0.25):
                continue
            if only and not only(x, v):
                continue
            edge = abs(v) > e - 0.12
            if edge and rng.random() < 0.18:
                continue
            dy = (yc(x + 0.01) - yc(x - 0.01)) / 0.02
            ang = math.atan(dy)
            y = yc(x) + v
            k = 0.82 if edge else 1.0
            sx = rng.uniform(0.2, 0.235) * k
            sy = rng.uniform(0.17, 0.19) * k
            sz = rng.uniform(0.065, 0.085) * (0.8 if edge else 1)
            lane = min(abs(abs(v) - 0.72), 9)
            col = pick(rng, PAL["cobble"], PAL["cobble_w"])
            t = rng.uniform(0.9, 1.1) * (0.92 if lane < 0.2 else 1.0)
            if edge and rng.random() < 0.3:
                col = mix(col, pick(rng, PAL["dirt"]), 0.5)
            sett(b, (x, y, -0.03 - (0.015 if edge else 0)), (sx, sy, sz), col, ang + rng.uniform(-.1, .1), t)


def build_trade(b, rng, bend=True, hero_at=None):
    yc = yc_bend if bend else (lambda x: 0.0)

    def fn(x, y):
        v = y - yc(x)
        e = 1.5 + 0.07 * (vn(x * 2.7, 0.3, 11) - 0.5) * 2
        av = abs(v)
        if av < e - 0.05:
            return (-0.03, tone(PAL["mortar"], 0.8 + 0.4 * rng.random()))
        if av < e + 0.22:
            t = (av - e) / 0.22
            if vn(x * 5, y * 5, 7) + 0.25 > t * 1.1 + 0.2:
                return (0.0 + rng.random() * 0.012, tone(pick(rng, PAL["dirt"]), 0.95 + 0.1 * rng.random()))
        return (0.005 + rng.random() * 0.035, grass_col(x, y, rng))

    terrain(b, rng, fn)
    cobbles(b, rng, yc)
    return yc


def pebbles(b, rng, region, n, ok):
    x0, x1, y0, y1 = region
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if ok(x, y):
            r = rng.uniform(0.022, 0.05)
            b.blob((x, y, 0.0), (r, r * rng.uniform(.7, 1), r * 0.6), pick(rng, PAL["pebble"]), rotz=rng.random() * 3, seg=(6, 4))


def build_junction(b, rng):
    """Trade road along x (y 0), dirt road leaving to +y at x=1.2 (width 2), path to -y at x=-1.6 (width 1)."""
    DX, PX = 1.25, -1.7

    def dirt_w(y):
        return 1.0 + 0.55 * max(0.0, 1 - (y - 1.45) / 0.9)

    def path_w(y):
        return 0.5 + 0.3 * max(0.0, 1 - (-1.45 - y) / 0.7)

    def kind(x, y):
        if abs(y) < 1.5 + 0.06 * (vn(x * 2.7, 0.3, 11) - .5) * 2:
            return "trade"
        wob = 0.12 * (vn(y * 2, 4, 21) - 0.5) * 2
        if y > 0 and abs(x - DX - wob) < dirt_w(y) + 0.05 * (vn(y * 4, 8, 22) - .5):
            return "dirt"
        if y < 0 and abs(x - PX - wob) < path_w(y) + 0.05 * (vn(y * 4, 9, 23) - .5):
            return "path"
        return None

    def fn(x, y):
        k = kind(x, y)
        if k == "trade":
            return (-0.03, tone(PAL["mortar"], 0.8 + 0.4 * rng.random()))
        if k == "dirt":
            wob = 0.12 * (vn(y * 2, 4, 21) - 0.5) * 2
            d = x - DX - wob
            rut = min(abs(abs(d) - 0.42), 9) < 0.095 and y > 1.9
            if rut:
                return (-0.035, tone(PAL["rut"], 0.85 + 0.3 * rng.random()))
            if abs(d) < 0.12 and vn(x * 6, y * 6, 3) < 0.38 and y > 2.2:
                return (0.025, grass_col(x, y, rng))
            return (0.0 + 0.012 * rng.random(), tone(pick(rng, PAL["dirt"]), 0.92 + 0.16 * rng.random()))
        if k == "path":
            if vn(x * 5, y * 5, 31) < 0.27 and abs(x - PX) < 0.5:
                return (0.02, grass_col(x, y, rng))
            return (-0.005 + 0.01 * rng.random(), tone(pick(rng, PAL["path"]), 0.93 + 0.14 * rng.random()))
        return (0.005 + rng.random() * 0.035, grass_col(x, y, rng))

    terrain(b, rng, fn)
    cobbles(b, rng, lambda x: 0.0, only=lambda x, v: True)
    h = LREG / 2
    pebbles(b, rng, (-h, h, -h, h), 260, lambda x, y: kind(x, y) in ("dirt", "path"))
    # a few loose stones spilled where the dirt meets the cobbles
    return DX, PX


# ---- props ---------------------------------------------------------------------------------
FONT = {
    "H": "101101111101101", "A": "010101111101101", "V": "101101101101010", "E": "111100110100111", "N": "101111111101101",
    "M": "111111101101101", "I": "111010010010111", "L": "100100100100111", "F": "111100110100100", "O": "111101101101111",
    "R": "110101110101101", "D": "110101101101110", "T": "111010010010010", "W": "101101101111101", "K": "101110100110101",
    "S": "011100010001110", "U": "101101101101111", "B": "110101110101110",
}


def board_text(b, c, yaw, text, ln, z, vox=0.034):
    """Dark pixel lettering on the camera-facing side of a board; reads left to right as seen."""
    d = mathutils.Vector((math.cos(yaw), math.sin(yaw), 0))
    n = mathutils.Vector((-d.y, d.x, 0))
    if n.dot(mathutils.Vector((0.707, -0.707, 0))) < 0:
        n = -n
    r = mathutils.Vector((0, 0, 1)).cross(n)  # viewer's right
    wtot = len(text) * 4 * vox - vox
    mid = mathutils.Vector((c[0], c[1], z))
    for li, ch in enumerate(text):
        g = FONT[ch]
        for k, bit in enumerate(g):
            if bit == "1":
                col, row = k % 3, k // 3
                u = -wtot / 2 + (li * 4 + col) * vox + vox / 2
                p = mid + r * u + n * 0.022 + mathutils.Vector((0, 0, (2 - row) * vox))
                b.box((p.x, p.y, p.z), (vox, vox, vox), lin("#120b06"), rot=(0, 0, yaw))


def signpost(b, rng, x, y, boards):
    """boards: list of (yaw radians, z, length, text). Post with arrow boards pointing along the yaw."""
    post = pick(rng, PAL["timber"])
    b.box((x, y, 0.03), (0.34, 0.34, 0.06), PAL["stone"], t=0.9)
    b.box((x, y, 0.95), (0.12, 0.12, 1.9), post)
    b.box((x, y, 1.92), (0.16, 0.16, 0.05), tone(post, 1.15))
    for yaw, z, ln, text in boards:
        col = tone(pick(rng, PAL["plank"]), 1.6)
        d = mathutils.Vector((math.cos(yaw), math.sin(yaw), 0))
        c = (x + d.x * (0.07 + ln / 2), y + d.y * (0.07 + ln / 2), z)
        b.box(c, (ln, 0.04, 0.24), col, rot=(0, 0, yaw))
        tip = (x + d.x * (0.07 + ln + 0.05), y + d.y * (0.07 + ln + 0.05), z)
        b.box(tip, (0.14, 0.04, 0.14), col, rot=(0, 0, yaw + math.pi / 4))
        for u in (0.1, ln * 0.9):
            b.box((x + d.x * u, y + d.y * u, z + 0.07), (0.025, 0.05, 0.025), tone(PAL["iron"], 1.8), rot=(0, 0, yaw))
        board_text(b, c, yaw, text, ln, z)


def lamppost(b, em, rng, x, y, dusk=False):
    post = PAL["timber"][0]
    b.box((x, y, 0.1), (0.36, 0.36, 0.2), PAL["stone"], t=0.95)
    b.box((x, y, 0.23), (0.28, 0.28, 0.06), tone(PAL["stone"], 1.1))
    b.box((x, y, 1.15), (0.1, 0.1, 1.9), post)
    b.box((x, y, 0.5), (0.13, 0.13, 0.05), PAL["iron"], t=1.4)
    # bracket arm toward -x (towards the road side is arbitrary) with a curl, lantern hangs at its end
    b.box((x - 0.17, y, 2.0), (0.34, 0.05, 0.05), PAL["iron"], t=1.5)
    b.box((x - 0.08, y, 1.9), (0.2, 0.04, 0.04), PAL["iron"], t=1.5, rot=(0, 0.7, 0))
    lx, lz = x - 0.34, 1.86
    b.box((lx, y, 1.99), (0.02, 0.02, 0.13), PAL["iron"], t=1.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((lx + sx * 0.085, y + sy * 0.085, lz), (0.025, 0.025, 0.26), PAL["iron"], t=1.4)
    b.box((lx, y, lz - 0.14), (0.22, 0.22, 0.03), PAL["iron"], t=1.3)
    b.pyramid((lx, y, lz + 0.2), 0.3, 0.13, PAL["iron"])
    b.box((lx, y, lz + 0.285), (0.05, 0.05, 0.05), PAL["iron"], t=1.5)
    em.box((lx, y, lz), (0.15, 0.15, 0.24), lin("#ffcf7a"))
    return (lx, y, lz)


def milestone(b, rng, x, y, rz=0.0):
    st = PAL["stone"]
    b.box((x, y, 0.04), (0.5, 0.3, 0.08), tone(st, 0.9), rot=(0, 0, rz))
    b.box((x, y, 0.38), (0.34, 0.18, 0.64), st, rot=(0, 0, rz))
    b.blob((x, y, 0.69), (0.19, 0.105, 0.12), tone(st, 1.05), rotz=rz, seg=(10, 5))
    cz, sz = math.cos(rz), math.sin(rz)
    for k, (zz, w) in enumerate(((0.55, 0.2), (0.46, 0.13), (0.36, 0.2))):  # carved lines
        b.box((x + 0.0, y - 0.095 * cz, zz), (w, 0.02, 0.025), tone(st, 0.45), rot=(0, 0, rz))
    b.box((x, y - 0.096, 0.66), (0.05, 0.02, 0.05), tone(PAL["iron"], 1.8), rot=(0, 0, rz))
    for dx in (-.2, .22):
        b.blob((x + dx, y + 0.2, 0.02), (0.07, 0.06, 0.04), tone(st, .8), seg=(6, 4))


def fence(b, rng, p0, p1, post_gap=1.05, z=0.0):
    """Split-rail run from p0 to p1 (xy). Posts with two weathered rails each span."""
    d = mathutils.Vector((p1[0] - p0[0], p1[1] - p0[1], 0))
    ln = d.length
    n = max(1, round(ln / post_gap))
    yaw = math.atan2(d.y, d.x)
    pts = [(p0[0] + d.x * i / n, p0[1] + d.y * i / n) for i in range(n + 1)]
    wood = PAL["plank"]
    for i, (px, py) in enumerate(pts):
        hh = 0.78 + rng.uniform(-.03, .05)
        b.box((px, py, hh / 2 - 0.04), (0.085, 0.085, hh), tone(pick(rng, PAL["timber"]), 1.0), rot=(0, 0, yaw + rng.uniform(-.1, .1)))
        b.box((px, py, hh - 0.04), (0.07, 0.07, 0.03), tone(wood[0], 0.8))
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        for zz in (0.28, 0.58):
            for k in range(2):
                off = (k - 0.5) * 0.04
                nx, ny = -math.sin(yaw) * (0.065 + 0.0 * k), math.cos(yaw) * 0.065
                col = tone(pick(rng, wood), rng.uniform(.75, 1.05))
                mid = ((ax + bx) / 2 + nx * (1 if k else -1) * 0.55, (ay + by) / 2 + ny * (1 if k else -1) * 0.55, zz + off)
                b.box(mid, (ln / n * 1.04, 0.055, 0.09), col, rot=(0, rng.uniform(-.02, .02) + (0.02 if k else -0.02), yaw))
                break  # one rail per level per span keeps the silhouette like the reference's rails
        # crossed split rail ends at the posts
        b.box((ax, ay, 0.43), (0.12, 0.2, 0.06), tone(wood[1], 0.9), rot=(0, 0, yaw))


# ---- timber works --------------------------------------------------------------------------
def planks(b, rng, x0, x1, y0, y1, zt, th=0.06):
    """Deck boards laid along x (road direction), butt joints staggered."""
    pw = 0.2
    n = int(round((y1 - y0) / pw))
    w = (y1 - y0) / n
    for k in range(n):
        yy = y0 + (k + .5) * w
        x = x0 - rng.uniform(0, 0.8)
        while x < x1:
            ln = rng.uniform(0.9, 1.8)
            xa, xb = max(x, x0), min(x + ln, x1)
            if xb - xa > 0.05:
                b.box(((xa + xb) / 2, yy, zt - th / 2), (xb - xa - 0.012, w - 0.016, th),
                      tone(pick(rng, PAL["plank"]), rng.uniform(.85, 1.08)))
                for nx in (xa + 0.1, xb - 0.1):  # nail heads
                    if x0 + .05 < nx < x1 - .05:
                        b.box((nx, yy, zt + 0.002), (0.02, 0.02, 0.008), tone(PAL["iron"], 1.8))
            x += ln


def rails(b, rng, x0, x1, ys, zt, post_h=0.95, gap=1.25):
    n = max(1, round((x1 - x0) / gap))
    for y in ys:
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            b.box((x, y, zt + post_h / 2 - 0.02), (0.1, 0.1, post_h), pick(rng, PAL["timber"]))
            b.box((x, y, zt + post_h - 0.0), (0.13, 0.13, 0.04), tone(pick(rng, PAL["timber"]), 1.2))
        for zz, hh in ((post_h * 0.93, 0.1), (post_h * 0.52, 0.08)):
            col = tone(pick(rng, PAL["plank"]), rng.uniform(.8, 1))
            b.box(((x0 + x1) / 2, y + (0.065 if y < 0 else -0.065), zt + zz), (x1 - x0, 0.045, hh), col)


def piles(b, rng, xs, ys, ztop, zbot, ztop_beam):
    for x in xs:
        for y in ys:
            b.box((x, y, (ztop + zbot) / 2), (0.15, 0.15, ztop - zbot), pick(rng, PAL["timber"]))
        # cap beam across the road under the deck, diagonal braces
        b.box((x, 0, ztop_beam), (0.16, ys[-1] - ys[0] + 0.3, 0.14), tone(pick(rng, PAL["timber"]), 1.1))
        if len(ys) > 1:
            for a in range(len(ys) - 1):
                ym = (ys[a] + ys[a + 1]) / 2
                span = ys[a + 1] - ys[a]
                for sg in (1, -1):
                    ang = math.atan2(ztop_beam - 0.08 - (zbot + 0.1), span / 2)
                    ln = math.hypot(span / 2, ztop_beam - 0.08 - (zbot + 0.1))
                    b.box((x, ym + sg * span / 4, (ztop_beam - 0.08 + zbot + 0.1) / 2), (0.07, ln, 0.07), PAL["timber"][2],
                          rot=(sg * (math.pi / 2 - ang) * -1 * 1.0, 0, 0))


def ramp(b, rng, xa, xb, za, zb, ys=(-1.5, 1.5), th=0.06, rail_h=0.95, rails_on=True):
    """Deck ramp from (xa, za) down/up to (xb, zb) so the deck meets the ground with no step; with rails."""
    ln = abs(xb - xa)
    sgn = 1 if xb > xa else -1
    ang = math.atan2(za - zb, ln) * sgn   # rotation about y: positive tilts +x down
    n = max(1, int(round(ln / 0.6)))
    pw = 0.2
    k = int(round((ys[1] - ys[0]) / pw))
    w = (ys[1] - ys[0]) / k

    def zs(x):
        return za + (zb - za) * abs(x - xa) / ln

    for i in range(n):
        x0 = xa + sgn * ln * i / n
        x1 = xa + sgn * ln * (i + 1) / n
        xm, zm = (x0 + x1) / 2, (zs(x0) + zs(x1)) / 2
        seg = math.hypot(ln / n, (za - zb) / n) + 0.01
        for q in range(k):
            yy = ys[0] + (q + .5) * w
            b.box((xm, yy, zm - th / 2), (seg, w - 0.016, th), tone(pick(rng, PAL["plank"]), rng.uniform(.85, 1.08)), rot=(0, ang, 0))
    for y in (ys[0] + 0.2, 0.0, ys[1] - 0.2):
        b.box(((xa + xb) / 2, y, (za + zb) / 2 - th - 0.06), (math.hypot(ln, za - zb), 0.14, 0.12), pick(rng, PAL["timber"]), rot=(0, ang, 0))
    if rails_on:
        m = max(1, int(round(ln / 0.65)))
        for y in ys:
            for i in range(1, m + 1):
                x = xa + sgn * ln * i / m
                b.box((x, y, zs(x) + rail_h / 2 - 0.02), (0.1, 0.1, rail_h), pick(rng, PAL["timber"]))
                b.box((x, y, zs(x) + rail_h), (0.13, 0.13, 0.04), tone(pick(rng, PAL["timber"]), 1.2))
            for zz, hh in ((rail_h * 0.93, 0.1), (rail_h * 0.52, 0.08)):
                yo = 0.065 if y < 0 else -0.065
                b.box(((xa + xb) / 2, y + yo, (za + zb) / 2 + zz), (math.hypot(ln, za - zb), 0.045, hh),
                      tone(pick(rng, PAL["plank"]), rng.uniform(.8, 1)), rot=(0, ang, 0))
    b.box((xb, 0, zb - 0.03), (0.14, 3.2, 0.08), tone(PAL["timber"][2], 1.0))  # ground sill: deck meets earth flush
    return zs


def bridge(b, rng):
    zt = 0.36
    x0, x1 = -1.9, 1.9
    planks(b, rng, x0, x1, -1.5, 1.5, zt)
    for y in (-1.25, 0.0, 1.25):  # stringers under the deck
        b.box(((x0 + x1) / 2, y, zt - 0.14), (x1 - x0, 0.14, 0.16), pick(rng, PAL["timber"]))
    zsr = None
    for sg in (-1, 1):
        zsr = ramp(b, rng, sg * 1.9, sg * 3.15, zt, 0.04)
    piles(b, rng, [-1.7, -0.57, 0.57, 1.7], [-1.4, 0.0, 1.4], zt - 0.1, -0.9, zt - 0.28)
    piles(b, rng, [-2.5, 2.5], [-1.4, 0.0, 1.4], zsr(2.5) - 0.1, -0.9, zsr(2.5) - 0.28)
    rails(b, rng, x0, x1, [-1.5, 1.5], zt)
    for x in (-0.57, 0.57):
        b.box((x, 0, -0.02), (0.07, 2.9, 0.07), tone(PAL["timber"][2], 0.8))


def boardwalk(b, rng):
    zt = 0.26
    x0, x1 = -2.1, 2.1
    planks(b, rng, x0, x1, -1.5, 1.5, zt, th=0.055)
    for y in (-1.3, 0.0, 1.3):
        b.box((0, y, zt - 0.12), (x1 - x0, 0.13, 0.12), pick(rng, PAL["timber"]))
    for sg in (-1, 1):
        ramp(b, rng, sg * 2.1, sg * 3.3, zt, 0.045, th=0.055, rail_h=0.8)
    piles(b, rng, [-1.8, -0.6, 0.6, 1.8], [-1.4, 0.0, 1.4], zt - 0.08, -0.3, zt - 0.22)
    rails(b, rng, x0, x1, [-1.5, 1.5], zt, post_h=0.8, gap=1.05)


def reeds(b, rng, x, y, z, n=7):
    for _ in range(n):
        hh = rng.uniform(0.5, 1.15)
        ox, oy = rng.uniform(-.13, .13), rng.uniform(-.13, .13)
        col = tone(pick(rng, PAL["reed"]), rng.uniform(.85, 1.15))
        tilt = (rng.uniform(-.18, .18), rng.uniform(-.18, .18), 0)
        b.box((x + ox, y + oy, z + hh / 2), (0.028, 0.028, hh), col, rot=tilt)
        if rng.random() < 0.35:
            b.box((x + ox + tilt[1] * hh * .5, y + oy - tilt[0] * hh * .5, z + hh * .86), (0.045, 0.045, 0.16), lin("#5a3a22"), rot=tilt)


def lily(b, rng, x, y, z):
    r = rng.uniform(0.1, 0.17)
    ang = rng.random() * 6
    b.cyl((x, y, z), r, 0.012, tone(pick(rng, PAL["grass"]), 0.85), seg=9)
    b.box((x + math.cos(ang) * r * .55, y + math.sin(ang) * r * .55, z + 0.003), (r * 1.1, 0.02, 0.014),
          (0, 0, 0), rot=(0, 0, ang))  # notch (dark wedge)
    if rng.random() < 0.28:
        b.blob((x + 0.01, y, z + 0.035), (0.04, 0.04, 0.035), pick(rng, [lin("#f0e8ee"), lin("#e88aa6")]), seg=(6, 4))


def marsh_terrain(b, rng, lilies, reedlist):
    """Mud islands + water cells; walkway swath mostly water so the piles stand in it."""
    def island(x, y):
        n = vn(x * 0.9, y * 0.9, 41) * 0.7 + vn(x * 2.3, y * 2.3, 42) * 0.3
        return n

    def fn(x, y):
        n = island(x, y)
        near = abs(y) < 1.75
        land = n > (0.74 if near else 0.5)
        if abs(x) > 2.15 and abs(y) < 1.95:
            return (0.03 + 0.01 * rng.random(), tone(pick(rng, PAL["path"]), 0.8 + 0.1 * rng.random()))
        if land:
            return (0.03 + 0.03 * rng.random(), tone(pick(rng, PAL["mud"]), 0.85 + 0.3 * rng.random()))
        return (-0.25, lin("#1a3b3f"))

    terrain(b, rng, fn, step=0.1)
    for _ in range(420):
        x, y = rng.uniform(-3.2, 3.2), rng.uniform(-3.2, 3.2)
        if island(x, y) > (0.74 if abs(y) < 1.75 else 0.5) + 0.04:
            if abs(y) > 1.62 and rng.random() < 0.5:
                reedlist.append((x, y))
    for _ in range(90):
        x, y = rng.uniform(-3.2, 3.2), rng.uniform(-3.2, 3.2)
        if island(x, y) < (0.74 if abs(y) < 1.75 else 0.5) - 0.03 and abs(y) > 1.65:
            lilies.append((x, y))


# ---- scene runner --------------------------------------------------------------------------
def set_dusk(strength=10.0):
    w = bpy.context.scene.world.node_tree.nodes["Background"]
    w.inputs["Color"].default_value = (0.2, 0.26, 0.5, 1)
    w.inputs["Strength"].default_value = 0.42
    for ob in bpy.data.objects:
        if ob.name.startswith("Sun"):
            ob.data.energy = 0.55
            ob.data.color = (1.0, 0.55, 0.38)
        if ob.name.startswith("Fill"):
            ob.data.energy = 0.12
            ob.data.color = (0.45, 0.55, 1.0)


def proj(pt):
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    v = world_to_camera_view(sc, sc.camera, mathutils.Vector(pt))
    return v.x * sc.render.resolution_x, (1 - v.y) * sc.render.resolution_y


def glow_sprite(px, cx, cy, radius, col=(1.0, 0.72, 0.35), amp=1.0):
    """Additive share-normalised radial glow (the in-game glow sprite), composited into px (h, w, 4)."""
    h, w = px.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (radius ** 2)
    g = (np.exp(-d2 * 3.0) * amp)[..., None]
    add = g * np.array(col, dtype=np.float32)
    px[..., :3] = np.clip(px[..., :3] + add, 0, 1)
    px[..., 3] = np.clip(np.maximum(px[..., 3], g[..., 0] * 0.9), 0, 1)
    return px


def pool_sprite(px, cx, cy, rx, ry, col=(1.0, 0.68, 0.34), amp=0.5):
    """Additive elliptical light pool on the ground (iso 2:1), only where there is ground."""
    h, w = px.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    g = (np.exp(-d2 * 2.2) * amp)[..., None] * px[..., 3:4]
    px[..., :3] = np.clip(px[..., :3] + g * np.array(col, dtype=np.float32), 0, 1)
    return px


def scene(name, out, samples, builder, dusk=False, size=(W1, H1), base=BASE):
    t0 = time.time()
    sc = C.reset()
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    C.camera(size[0] * 2, size[1] * 2, base * 2)
    C.lights(5.2)
    sc.view_settings.exposure = 0.35
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.1
    em_strength = 9.0 if dusk else 1.4
    if dusk:
        set_dusk()
    rng = random.Random(7)
    b, em = B("ground"), B("emit")
    extra = builder(b, em, rng, dusk)
    b.finish(mat_vc("vc"))
    em.finish(mat_vc("em", emit=em_strength))
    if dusk and extra and extra.get("lamp"):
        lp = bpy.data.lights.new("lamp", "POINT")
        lp.energy = 420
        lp.color = (1.0, 0.7, 0.4)
        lp.shadow_soft_size = 0.12
        o = bpy.data.objects.new("lamp", lp)
        o.location = extra["lamp"]
        sc.collection.objects.link(o)
    raw = os.path.join(out, name + "_2x.png")
    C.render(raw)
    px = C.load_rgba(raw)
    if dusk and extra and extra.get("lamp"):
        cx, cy = proj(extra["lamp"])
        gx, gy = proj((extra["lamp"][0] + 0.34, extra["lamp"][1], 0.0))
        px = pool_sprite(px, gx, gy, 300, 150, amp=0.5)   # wide warm pool on the ground
        px = pool_sprite(px, gx, gy, 130, 65, amp=0.35)
        px = glow_sprite(px, cx, cy, 30, amp=0.35)
        px = glow_sprite(px, cx, cy, 12, amp=0.35)
        C.save_rgba(px, raw)
    h, w = px.shape[0] // 2 * 2, px.shape[1] // 2 * 2
    a = px[:h, :w, 3:4]
    pm = np.concatenate([px[:h, :w, :3] * a, a], axis=2).reshape(h // 2, 2, w // 2, 2, 4).mean(axis=(1, 3))
    o = pm.copy()
    nz = pm[..., 3:4] > 1e-6
    o[..., :3] = np.where(nz, pm[..., :3] / np.maximum(pm[..., 3:4], 1e-6), 0)
    C.save_rgba(o, os.path.join(out, name + ".png"))
    print("saved", name, "%.1fs" % (time.time() - t0))


# builders ---------------------------------------------------------------------------------
def b_trade(b, em, rng, dusk):
    build_trade(b, rng, bend=True)
    hero(b, -0.6, -0.05 + yc_bend(-0.6) * 1.0, z=-0.0, rz=0.0)
    tufts(b, rng, (-3.2, 3.2, -3.2, 3.2), 260, ok=lambda x, y: abs(y - yc_bend(x)) > 1.78)


def b_junction(b, em, rng, dusk):
    DX, PX = build_junction(b, rng)
    hero(b, 0.0, -0.45, rz=0.0)
    signpost(b, rng, -0.35, 1.95, [(math.radians(80), 1.6, 0.8, "HAVEN"), (math.radians(8), 1.33, 0.75, "MILL"), (math.radians(188), 1.06, 0.7, "FORD")])
    tufts(b, rng, (-3.2, 3.2, -3.2, 3.2), 230, ok=lambda x, y: abs(y) > 1.75 and abs(x - DX) > (1.7 if y > 0 else 1.2) and abs(x - PX) > 0.9)


def b_bridge(b, em, rng, dusk):
    wl = -0.3
    wb = B("water")
    water_tiles(wb, rng, wl, LREG / 2, "light")
    wb.finish(mat_vc("wv", bump=0.0, rough=0.9))

    def fn(x, y):
        edge = 2.7 + 0.2 * (vn(y * 1.5, 3, 33) - .5) * 2
        if abs(x) < edge:
            return None
        dist = abs(x) - edge
        h = 0.0 + 0.03 * rng.random()
        if dist < 0.1:
            return (h - 0.05, tone(PAL["mud"][0], 0.9))
        if abs(y) < 1.62 and dist < 3:
            return (h, tone(pick(rng, PAL["dirt"]), 0.9 + 0.2 * rng.random()))
        return (h + rng.random() * 0.03, grass_col(x, y, rng))

    terrain(b, rng, fn, step=0.08)
    hero(b, 0.8, 0.5, z=0.36, rz=math.pi)
    bridge(b, rng)
    tufts(b, rng, (-3.3, 3.3, -3.3, 3.3), 200, ok=lambda x, y: abs(x) > 2.9 and abs(y) > 1.8)
    for p in ((-2.9, 2.4), (2.9, -2.6), (-3.0, -2.2)):
        reeds(b, rng, p[0], p[1], 0.0, 6)
    for _ in range(26):  # foam / flotsam at the piles
        pass
    for x in (-2.1, -0.7, 0.7, 2.1):
        for y in (-1.4, 0.0, 1.4):
            b.blob((x, y, wl + 0.01), (0.2, 0.2, 0.012), lin("#cfdede"), seg=(8, 3))
    return {}


def b_boardwalk(b, em, rng, dusk):
    wl = -0.05
    wb = B("water")
    water_tiles(wb, rng, wl, LREG / 2, "swamp")
    wb.finish(mat_vc("wv", bump=0.0, rough=0.9))
    lil, rds = [], []
    marsh_terrain(b, rng, lil, rds)
    boardwalk(b, rng)
    hero(b, -0.7, 0.0, z=0.26, rz=0.0)
    for x, y in rds[:150]:
        reeds(b, rng, x, y, 0.03, 4)
    for x, y in lil[:70]:
        lily(b, rng, x, y, wl + 0.01)
    return {}


def b_props(b, em, rng, dusk):
    yc = lambda x: 0.0

    def fn(x, y):
        v = abs(y + 0.9)
        if v < 1.45:
            return (-0.03, tone(PAL["mortar"], 0.8 + 0.4 * rng.random()))
        if v < 1.65 and vn(x * 5, y * 5, 7) > 0.35:
            return (0.0, tone(pick(rng, PAL["dirt"]), 1.0))
        return (0.005 + rng.random() * 0.035, grass_col(x, y, rng))

    terrain(b, rng, fn)
    cobbles(b, rng, lambda x: -0.9, half_w=1.45)
    hero(b, -0.9, -1.0, rz=0.0)
    lamp = lamppost(b, em, rng, 1.65, 1.35, dusk)
    milestone(b, rng, -0.9, 1.1, rz=0.15)
    fence(b, rng, (-3.2, 1.3), (-1.75, 1.45))
    fence(b, rng, (-0.1, 1.5), (0.95, 2.6), post_gap=1.0)
    fence(b, rng, (0.95, 2.6), (0.95, 3.2), post_gap=1.0)
    tufts(b, rng, (-3.2, 3.2, 0.7, 3.2), 150, ok=lambda x, y: y > 0.62)
    return {"lamp": lamp}


FRAMES = {
    "trade": (b_trade, False),
    "junction": (b_junction, False),
    "bridge": (b_bridge, False),
    "boardwalk": (b_boardwalk, False),
    "props": (b_props, False),
    "props_dusk": (b_props, True),
}
ORDER = ["trade", "junction", "bridge", "boardwalk", "props", "props_dusk"]


NAME = "t1b_roads.png"


def montage(out):
    G = 10
    refs = [os.path.join(out, "ref_cobble.png"), os.path.join(out, "ref_bridge.png")]
    ims = [C.load_rgba(os.path.join(out, n + ".png")) for n in ORDER]
    rf = [C.load_rgba(p) for p in refs if os.path.exists(p)]
    fw, fh = W1, H1
    refw = max([r.shape[1] for r in rf] + [0])
    tw = 3 * fw + 4 * G + (refw + G if rf else 0)
    th = max(2 * fh + 3 * G, 0)
    refh = sum(r.shape[0] for r in rf) + G * (len(rf) + 1)
    th = max(th, refh)
    cv = np.zeros((th, tw, 4), dtype=np.float32)
    cv[...] = (0.09, 0.1, 0.12, 1.0)
    for i, im in enumerate(ims):
        r, c = divmod(i, 3)
        x, y = G + c * (fw + G), G + r * (fh + G)
        cv[y:y + fh, x:x + fw, :3] = (0.16, 0.17, 0.2) if i != 5 else (0.1, 0.12, 0.2)
        a = im[..., 3:4]
        cv[y:y + im.shape[0], x:x + im.shape[1], :3] = cv[y:y + im.shape[0], x:x + im.shape[1], :3] * (1 - a) + im[..., :3] * a
    y = G
    for r in rf:
        x = 3 * (fw + G) + G
        cv[y:y + r.shape[0], x:x + r.shape[1]] = r
        y += r.shape[0] + G
    C.save_rgba(cv, os.path.join(out, NAME))
    print("montage", cv.shape[1], "x", cv.shape[0])


def refs(src, out):
    for name, dst in (("cobble_road_wagon.jpg", "ref_cobble.png"), ("swamp_bridge_wagon.jpg", "ref_bridge.png")):
        img = bpy.data.images.load(os.path.join(src, name))
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
        f = max(1, int(round(w / 240)))
        hh, ww = h // f * f, w // f * f
        s = px[:hh, :ww].reshape(hh // f, f, ww // f, f, 4).mean(axis=(1, 3))
        s[..., 3] = 1.0
        C.save_rgba(s, os.path.join(out, dst))
        print("ref", dst, s.shape)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    out = a[0]
    os.makedirs(out, exist_ok=True)
    samples = 12
    todo = []
    for x in a[1:]:
        if x.startswith("--samples="):
            samples = int(x.split("=")[1])
        elif x.startswith("--refs="):
            refs(x.split("=", 1)[1], out)
        else:
            todo.append(x)
    todo = todo or ORDER
    for n in todo:
        if n == "montage":
            montage(out)
        else:
            f, d = FRAMES[n]
            scene(n, out, samples, f, dusk=(n == "props_dusk"))


if __name__ == "__main__":
    main()
