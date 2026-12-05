"""The loading screen's scene, sculpted smooth (no voxels): a hero with torch and sword in a cave, a great
dragon's head out of the dark. Everything is placed in the pixels of the owner's reference
(reference_art/ui/loading_dragon_cave.jpg, 988 x 1999): outlines become rounded surfaces with real relief
(scales, grain), limbs and horns are tapered tubes, rocks are noise-broken stone, and a haze gives depth.
blender -b --python tools/blender/loading_scene_real.py -- <scene.png> [samples] [width]"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

W, H = 988, 1999
S = 6.6 / H  # world units per reference pixel at the hero's depth
RNG = random.Random(21)


GROW = [1.0, 570.0, 640.0]  # (scale, centre) applied while the dragon is built


def world(px, py, y):
    """The point at depth y that shows at reference pixel (px, py)."""
    if GROW[0] != 1.0:
        px, py = GROW[1] + (px - GROW[1]) * GROW[0], GROW[2] + (py - GROW[2]) * GROW[0]
    k = (10.0 + y) / 10.0
    return Vector(((px - W / 2) * S * k, y, 1.98 + (H / 2 - py) * S * k))


def lin(hex_):
    return [(int(hex_[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)]


# ---------------------------------------------------------------- materials
def material(name, rough=0.6, metal=0.0, bump=0.35, grain=28.0, colour=None, vertex=False, spec=0.5):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = grain
    fine.inputs["Detail"].default_value = 6.0
    nt.links.new(geo.outputs["Position"], fine.inputs["Vector"])
    if vertex:
        src = nt.nodes.new("ShaderNodeAttribute")
        src.attribute_name = "Col"
        out = src.outputs["Color"]
    else:
        src = nt.nodes.new("ShaderNodeRGB")
        src.outputs[0].default_value = (*lin(colour or "808080"), 1)
        out = src.outputs[0]
    # mottled: the base colour a little lighter and darker in blotches
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.32, 0.68
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.6, 1.45
    nt.links.new(fine.outputs["Fac"], ramp.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    nt.links.new(out, mul.inputs[0])
    nt.links.new(ramp.outputs["Result"], mul.inputs["Scale"])
    nt.links.new(mul.outputs[0], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.025
    nt.links.new(fine.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def glowing(name, colour, strength):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(colour), 1)
    b.inputs["Emission Color"].default_value = (*lin(colour), 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def link(name, me, mat):
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- sculpted outlines
def value_noise(X, Y, scale, seed):
    r = np.random.default_rng(seed).random((256, 256))
    x, y = X / scale, Y / scale
    i, j = np.floor(x).astype(int) % 255, np.floor(y).astype(int) % 255
    fx, fy = x - np.floor(x), y - np.floor(y)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return r[i, j] * (1 - fx) * (1 - fy) + r[i + 1, j] * fx * (1 - fy) + r[i, j + 1] * (1 - fx) * fy + r[i + 1, j + 1] * fx * fy


def scale_relief(X, Y, size, angle):
    """Overlapping scales: staggered rows of rounded tongues, each lifting towards its tip. Returns (height 0..1,
    how near the lit edge 0..1, an id per scale)."""
    c, s = math.cos(angle), math.sin(angle)
    u, v = X * c + Y * s, -X * s + Y * c
    height, tip, ident = np.zeros(X.shape), np.zeros(X.shape), np.zeros(X.shape)
    done = np.zeros(X.shape, bool)
    row0 = np.floor(v / size)
    for back in (1, 0):  # the row above lies over the row below
        row = row0 - back
        shift = (row % 2) * 0.5
        col = np.floor(u / size - shift + 0.5)
        du = u - (col + shift) * size
        dv = v - (row + 0.35) * size
        r = np.hypot(du / (size * 0.56), dv / (size * 1.3))
        inside = (r < 1) & (dv > -size * 0.5) & ~done
        rise = np.clip(0.35 + dv / (size * 1.5), 0, 1)
        height = np.where(inside, np.sqrt(np.clip(1 - r * r, 0, 1)) * 0.4 + rise * 0.75, height)
        tip = np.where(inside, np.clip((r - 0.62) / 0.38, 0, 1) * (dv > size * 0.2), tip)
        ident = np.where(inside, (col * 12.9898 + row * 78.233) % 1.0, ident)
        done |= inside
    return height, tip, ident


def sculpt(poly, depth, bulge, tones, mat, res=1.8, scales=0, angle=0.0, relief=0.05, lumps=0.02, lip=None, round_px=None, seed=1, fold=0):
    """A rounded surface filling a traced outline: domed towards the viewer by `bulge`, falling back to `depth` at
    its edge, with scales `scales` pixels big, soft lumps, or `fold` cloth creases."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    X, Y = np.meshgrid(np.arange(min(xs) - res, max(xs) + res * 2, res), np.arange(min(ys) - res, max(ys) + res * 2, res), indexing="ij")
    inside = np.zeros(X.shape, bool)
    d = np.full(X.shape, 1e9)
    nx, ny = X.copy(), Y.copy()
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        cross = (ay > Y) != (by > Y)
        inside ^= cross & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-9) + ax)
        vx, vy = bx - ax, by - ay
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1)
        ex, ey = ax + vx * t, ay + vy * t
        dist = np.hypot(X - ex, Y - ey)
        closer = dist < d
        d, nx, ny = np.where(closer, dist, d), np.where(closer, ex, nx), np.where(closer, ey, ny)
    R = round_px or max(6.0, min(55.0, float(d[inside].max()) if inside.any() else 6.0))
    dome = bulge * np.sqrt(np.clip(1 - (1 - np.clip(d / R, 0, 1)) ** 2, 0, 1))
    edge_fade = np.clip(d / 7.0, 0, 1)
    h = dome + (value_noise(X, Y, 14, seed) - 0.5) * lumps * 2 * edge_fade + (value_noise(X, Y, 5, seed + 1) - 0.5) * lumps * edge_fade
    tip = np.zeros(X.shape)
    ident = value_noise(X, Y, 30, seed + 2)
    if scales:
        warp = (value_noise(X, Y, 40, seed + 3) - 0.5) * scales * 0.8
        sh, tip, sid = scale_relief(X + warp, Y + warp * 0.6, scales, angle)
        h += sh * relief * (0.35 + 0.65 * edge_fade)
        ident = ident * 0.5 + sid * 0.5
    if fold:
        h += np.sin(X / fold + value_noise(X, Y, 45, seed + 4) * 5.0) * relief * edge_fade
    keep = inside | (d < res * 1.6)
    PX = np.where(inside, X, nx)
    PY = np.where(inside, Y, ny)
    h = np.where(inside, h, 0.0)
    cols = np.array([lin(t) for t in tones])
    pick = np.clip(ident, 0, 0.999) * (len(tones) - 1)
    lo = pick.astype(int)
    frac = (pick - lo)[..., None]
    colour = cols[lo] * (1 - frac) + cols[np.minimum(lo + 1, len(tones) - 1)] * frac
    if lip:
        colour = colour * (1 - tip[..., None] * 0.8) + np.array(lin(lip)) * tip[..., None] * 0.8
    if scales:  # shade the crevices between scales
        colour = colour * np.clip(0.35 + (h - dome) / max(relief, 1e-3), 0.3, 1.0)[..., None]
    index = -np.ones(X.shape, int)
    index[keep] = np.arange(int(keep.sum()))
    k = (10.0 + depth) / 10.0
    front = depth - h
    kk = (10.0 + front) / 10.0
    if GROW[0] != 1.0:
        PX, PY = GROW[1] + (PX - GROW[1]) * GROW[0], GROW[2] + (PY - GROW[2]) * GROW[0]
    verts = np.stack([(PX - W / 2) * S * kk, front, 1.98 + (H / 2 - PY) * S * kk], -1)[keep]
    a, b, c_, e = index[:-1, :-1], index[1:, :-1], index[1:, 1:], index[:-1, 1:]
    ok = (a >= 0) & (b >= 0) & (c_ >= 0) & (e >= 0)
    faces = np.stack([a[ok], e[ok], c_[ok], b[ok]], 1)
    me = bpy.data.meshes.new("s")
    me.from_pydata(verts.tolist(), [], faces.tolist())
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    rgba = np.ones((len(verts), 4), np.float32)
    rgba[:, :3] = colour[keep]
    attr.data.foreach_set("color", rgba.ravel())
    return link("s", me, mat)


# ---------------------------------------------------------------- tubes, balls, rocks
def tube(points, radii, mat, rings=0.0, ring_every=0.07, sides=14, jag=0.0, seed=0):
    """A smooth tapered tube through world points; `rings` swells it in bands (horn growth rings)."""
    n = len(points) - 1
    pts, rs = [], []
    steps = 22
    for i in range(n * steps + 1):
        t = i / steps
        k = min(int(t), n - 1)
        u = t - k
        p0, p1, p2, p3 = (points[max(0, min(n, k + d))] for d in (-1, 0, 1, 2))
        pts.append(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3))
        rs.append(radii[k] + (radii[k + 1] - radii[k]) * u)
    length = 0.0
    verts, faces = [], []
    side = Vector((0, 1, 0))
    for i, p in enumerate(pts):
        ahead = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = ahead.orthogonal().normalized() if i == 0 else (side - ahead * side.dot(ahead)).normalized()
        side = a
        b = ahead.cross(a)
        if i:
            length += (p - pts[i - 1]).length
        saw = (length / ring_every) % 1.0
        r = rs[i] * (1.0 + rings * (1.0 - saw))
        for j in range(sides):
            ang = j / sides * math.tau
            off = (a * math.cos(ang) + b * math.sin(ang)) * r
            if jag:
                off *= 1.0 + noise.noise(Vector((i * 0.35, j * 0.8, seed))) * jag
            verts.append(p + off)
    for i in range(len(pts) - 1):
        for j in range(sides):
            q = i * sides + j
            q2 = i * sides + (j + 1) % sides
            faces.append((q, q2, q2 + sides, q + sides))
    faces.append(tuple(range(sides))[::-1])
    faces.append(tuple(range((len(pts) - 1) * sides, len(pts) * sides)))
    me = bpy.data.meshes.new("t")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    return link("t", me, mat)


def P(px, py, y):
    return world(px, py, y)


def T(spec, y, mat, **kw):
    """A tube given as (px, py, depth offset, radius in pixels)."""
    return tube([world(px, py, y + dy) for px, py, dy, _r in spec], [r * GROW[0] * S * (10 + y) / 10 for *_a, r in spec], mat, **kw)


def ball(c, radii, mat, sub=4, rough_=0.0, scale_=3.0, seed=0, rot=0.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    turn = Matrix.Rotation(rot, 3, "Y")
    for v in bm.verts:
        if rough_:
            f = noise.fractal(v.co * scale_ + Vector((seed, seed * 2, 0)), 0.8, 2.1, 4)
            step = noise.noise(v.co * scale_ * 0.7 + Vector((0, seed, 7)))
            v.co *= 1.0 + f * rough_ + round(step * 4) / 4 * rough_ * 0.8
        v.co = turn @ Vector((v.co.x * radii[0], v.co.y * radii[1], v.co.z * radii[2])) + c
    me = bpy.data.meshes.new("b")
    bm.to_mesh(me)
    bm.free()
    o = link("b", me, mat)
    if rough_:  # stone keeps its facets
        o.data.polygons.foreach_set("use_smooth", np.zeros(len(o.data.polygons), bool))
    return o


# ---------------------------------------------------------------- the dragon
def dragon():
    y = 2.4
    hide = material("hide", 0.5, 0.15, 0.45, 18.0, vertex=True, spec=0.6)
    horn = material("horn", 0.45, 0.05, 0.6, 30.0, colour="5c5546")
    horn_dark = material("horn_d", 0.55, 0.05, 0.6, 30.0, colour="2e302c")
    tooth = material("tooth", 0.3, 0.0, 0.15, 40.0, colour="b8a47c")
    maw = material("maw", 0.5, 0.0, 0.5, 20.0, colour="2a0a06")
    stone = ["24302f", "334442", "2b3a3a", "405250"]
    warm = ["2e1d14", "4a2e1e", "3a241a", "5a3a26"]
    cool = ["3c5254", "5a7476", "486264", "6d8889"]
    # neck coiling off into the dark: far back and hardly lighter than the cave, so it only just shows
    gloom = material("gloom", 0.85, 0.0, 0.4, 14.0, vertex=True, spec=0.15)
    for poly, depth in (([(520, 560), (330, 470), (160, 520), (40, 700), (80, 960), (210, 960), (240, 760), (350, 650), (520, 700)], 6.3),
                        ([(0, 800), (130, 760), (260, 900), (330, 1090), (190, 1140), (0, 1080)], 6.0),
                        ([(330, 600), (470, 640), (520, 770), (470, 920), (360, 860), (290, 720)], 5.4)):
        sculpt(poly, depth, 0.5, ["060a0c", "0a1013", "080d0f"], gloom, 3.0, 34, 0.5, 0.07, 0.05, "101a1d", 80)
    # horns: thick, ridged, sweeping up and back
    T([(530, 520, 0.0, 34), (490, 430, 0.5, 27), (470, 360, 0.9, 16), (492, 292, 1.3, 2)], y, horn, rings=0.17, jag=0.07)
    T([(576, 505, 0.2, 24), (592, 420, 0.7, 20), (604, 352, 1.1, 11), (582, 290, 1.4, 2)], y, horn_dark, rings=0.18, jag=0.08, seed=1)
    T([(620, 505, 0.5, 18), (648, 420, 0.9, 13), (656, 350, 1.2, 7), (640, 290, 1.5, 1)], y, horn_dark, rings=0.16, jag=0.08, seed=2)
    T([(645, 565, -0.1, 36), (722, 480, 0.4, 28), (808, 402, 0.8, 16), (892, 292, 1.2, 2)], y, horn, rings=0.17, jag=0.07, seed=3)
    T([(668, 595, 0.3, 22), (748, 528, 0.8, 16), (836, 478, 1.2, 9), (916, 448, 1.5, 1)], y, horn_dark, rings=0.18, jag=0.08, seed=4)
    # frill blades along both jaws
    for k, (a, b, tip, r) in enumerate((((680, 590), (770, 572), (868, 548), 19), ((684, 636), (790, 618), (908, 606), 20),
                                        ((672, 680), (780, 678), (890, 712), 18), ((650, 722), (730, 740), (812, 786), 16),
                                        ((628, 760), (680, 790), (736, 842), 13), ((498, 530), (462, 500), (424, 478), 15),
                                        ((484, 578), (444, 558), (406, 548), 16), ((482, 628), (446, 626), (406, 642), 15),
                                        ((490, 672), (462, 686), (430, 724), 13), ((500, 712), (480, 740), (460, 790), 10))):
        T([(a[0], a[1], 0.1, r), (b[0], b[1], 0.5, r * 0.55), (tip[0], tip[1], 0.9, 1)], y, horn_dark, rings=0.1, jag=0.15, sides=8, seed=k)
    # skull, cheeks, jaw hinges
    sculpt([(462, 505), (520, 470), (600, 482), (668, 494), (714, 540), (734, 604), (712, 672), (666, 718), (620, 712), (592, 660), (520, 660), (462, 610), (448, 545)],
           y, 0.75, stone, hide, 1.6, 22, 0.0, 0.07, 0.03, "5c7474", 70, 5)
    sculpt([(628, 640), (704, 618), (756, 664), (738, 770), (672, 818), (624, 798), (606, 700)], y - 0.15, 0.5, warm[:3] + stone[:1], hide, 1.6, 20, -0.5, 0.075, 0.03, "6a4a34", 46, 6)
    sculpt([(456, 606), (508, 636), (514, 704), (494, 752), (470, 694)], y - 0.15, 0.35, stone, hide, 1.6, 17, 0.4, 0.06, 0.02, "587072", 24, 7)
    # eyes, deep in their sockets
    iris = glowing("iris", "ff7a10", 5.0)
    core = glowing("core", "ffd25a", 9.0)
    pupil = material("pupil", 0.2, 0.0, 0.0, 10.0, colour="0a0402")
    lid = material("lid", 0.55, 0.1, 0.5, 22.0, colour="4a3022")
    for cx, cy, w_, tilt in ((502, 594, 19, 0.35), (686, 601, 26, -0.33)):
        sculpt([(cx - w_ * 1.9, cy - 12), (cx - w_ * 0.4, cy - 30), (cx + w_ * 1.9, cy - 16), (cx + w_ * 1.4, cy + 30), (cx - w_ * 1.2, cy + 32)],
               y - 0.62, 0.02, ["0c0807", "18100c"], hide, 2.0, 0, 0, 0, 0.01, None, 14, 8)
        ball(P(cx, cy, y - 0.7), tuple(GROW[0] * v for v in (w_ * S * 1.15, 0.07, w_ * S * 0.66)), iris, 4, rot=tilt)
        ball(P(cx - 1, cy + 1, y - 0.76), tuple(GROW[0] * v for v in (w_ * S * 0.72, 0.045, w_ * S * 0.44)), core, 4, rot=tilt)
        ball(P(cx, cy, y - 0.83), tuple(GROW[0] * v for v in (3.0 * S * 1.2, 0.03, w_ * S * 0.66)), pupil, 3, rot=tilt * 0.4)
        T([(cx - w_ * 1.3, cy + 12 - tilt * 22, 0, 6), (cx, cy + 20, -0.05, 8), (cx + w_ * 1.3, cy + 12 + tilt * 22, 0, 6)], y - 0.76, lid, rings=0.12, ring_every=0.04)
        T([(cx - w_ * 1.35, cy + 26, 0, 4), (cx, cy + 36, -0.03, 5), (cx + w_ * 1.35, cy + 24, 0, 3)], y - 0.68, lid, rings=0.15, ring_every=0.035)
    # heavy brows, dropping to the nose
    sculpt([(470, 528), (506, 540), (534, 566), (558, 596), (570, 618), (540, 604), (506, 584), (480, 562)], y - 0.82, 0.3, cool, hide, 1.4, 15, -0.7, 0.05, 0.015, "9ab2b2", 26, 9)
    sculpt([(732, 508), (690, 508), (646, 538), (600, 578), (566, 618), (610, 610), (656, 590), (704, 562), (732, 540)], y - 0.82, 0.32, cool, hide, 1.4, 16, 0.7, 0.055, 0.015, "9ab2b2", 28, 10)
    # forehead crest and the small blades on it
    sculpt([(540, 466), (600, 462), (616, 530), (592, 600), (552, 600), (532, 530)], y - 0.6, 0.35, cool[:3] + stone[2:], hide, 1.4, 16, 0.0, 0.06, 0.015, "8ea8a8", 30, 11)
    for k, (a, tip, r) in enumerate((((566, 540), (578, 424), 11), ((534, 536), (488, 440), 9), ((604, 552), (684, 476), 11),
                                     ((512, 546), (462, 492), 7), ((628, 564), (736, 506), 9), ((590, 520), (622, 444), 7))):
        T([(a[0], a[1], 0, r), ((a[0] + tip[0]) / 2, (a[1] + tip[1]) / 2 - 8, -0.05, r * 0.6), (tip[0], tip[1], 0.15, 0.5)], y - 0.85, horn, rings=0.12, sides=8, seed=k)
    # muzzle: warm sides, then the long armoured bridge on top
    sculpt([(496, 686), (544, 662), (622, 682), (648, 740), (636, 802), (600, 822), (556, 806), (514, 814), (492, 784), (486, 730)],
           y - 0.9, 0.55, warm, hide, 1.4, 15, 0.0, 0.05, 0.02, "9a603a", 48, 12)
    sculpt([(540, 580), (592, 578), (616, 636), (632, 688), (606, 718), (574, 700), (540, 718), (502, 704), (496, 668), (520, 636), (532, 606)],
           y - 1.15, 0.55, cool, hide, 1.3, 19, 0.0, 0.065, 0.012, "b4cccc", 40, 13)
    for k, (cy, w_) in enumerate(((600, 13), (622, 17), (646, 20), (672, 22), (694, 18))):  # plates down the bridge
        sculpt([(566 - k * 3 - w_, cy + 8), (566 - k * 3, cy - 14), (566 - k * 3 + w_, cy + 6), (566 - k * 3, cy + 22)], y - 1.66 - k * 0.035, 0.14,
               ["6c8486", "90a8a9"], hide, 1.2, 0, 0, 0, 0.012, None, 12, 14 + k)
    for k, (cx, cy, rot) in enumerate(((510, 702, 0.5), (608, 692, -0.6))):  # nostrils: raised rims round dark slits
        sculpt([(cx - 20, cy - 36), (cx + 14, cy - 26), (cx + 24, cy + 20), (cx + 2, cy + 32), (cx - 20, cy + 6)] if k == 0 else
               [(cx - 34, cy + 2), (cx - 4, cy - 28), (cx + 20, cy - 30), (cx + 24, cy + 6), (cx - 6, cy + 38), (cx - 28, cy + 34)],
               y - 1.5, 0.3, cool[:2] + stone[2:], hide, 1.2, 11, rot, 0.03, 0.012, "90a8a8", 18, 20 + k)
        ball(P(cx + (6 if k == 0 else -4), cy + 12, y - 1.86), tuple(GROW[0] * v for v in (8 * S, 0.05, 23 * S)), pupil, 3, rot=rot)
    sculpt([(530, 712), (570, 712), (566, 790), (548, 802), (534, 786)], y - 1.55, 0.22, ["6a3c24", "8a5232", "52301e"], hide, 1.2, 13, 0.0, 0.035, 0.012, "b87850", 14, 22)
    # the mouth: a dark cavity and a tongue
    sculpt([(500, 792), (560, 796), (602, 802), (636, 776), (646, 800), (620, 848), (572, 868), (524, 858), (500, 830)], y - 0.95, 0.01, ["080201", "140604"], hide, 2.0, 0, 0, 0, 0.01, None, 30, 23)
    T([(522, 836, 0, 8), (560, 828, -0.15, 15), (604, 832, 0, 7)], y - 1.0, maw)
    # THE LOWER JAW: a thick U of bone under the mouth, rising to the hinge on the far side
    sculpt([(486, 806), (502, 830), (524, 848), (550, 858), (578, 858), (602, 848), (624, 826), (648, 776), (672, 748), (686, 782), (668, 840),
            (638, 878), (604, 900), (574, 914), (546, 916), (516, 892), (498, 864), (484, 834)], y - 1.1, 0.55, warm, hide, 1.4, 16, 0.0, 0.055, 0.02, "9a603a", 38, 24)
    T([(488, 808, 0.25, 8), (514, 842, -0.1, 12), (550, 860, -0.2, 13), (590, 856, -0.15, 12), (624, 828, 0, 10), (656, 772, 0.35, 8)], y - 1.55,
      material("lip", 0.4, 0.05, 0.5, 30.0, colour="7a4a30"), rings=0.14, ring_every=0.05)
    # teeth: curved cones, the upper row down and the lower row standing up out of the jaw
    for px, base, tip, r in ((510, 792, 846, 8), (524, 800, 828, 5), (536, 802, 822, 4), (549, 803, 819, 3.5), (565, 803, 819, 3.5),
                             (579, 804, 824, 4.5), (594, 804, 830, 5), (610, 800, 856, 8), (625, 792, 820, 4)):
        T([(px, base, 0.05, r), (px + 1.5, (base + tip) / 2, -0.08, r * 0.6), (px - 0.5, tip, -0.02, 0.4)], y - 1.72, tooth, sides=9)
    for px, base, tip, r in ((508, 838, 806, 6), (520, 850, 814, 8), (534, 856, 834, 4.5), (547, 859, 841, 3.5), (562, 860, 842, 3.5),
                             (577, 858, 838, 4.5), (592, 853, 816, 8), (606, 845, 820, 5), (620, 834, 806, 5), (633, 818, 792, 4)):
        T([(px, base, 0.05, r), (px - 1.5, (base + tip) / 2, -0.1, r * 0.6), (px + 0.5, tip, -0.04, 0.4)], y - 1.8, tooth, sides=9)
    for k, (px, base, tip, r) in enumerate(((522, 886, 924, 10), (552, 908, 952, 12), (582, 904, 934, 9), (612, 884, 920, 9), (644, 850, 890, 8), (498, 860, 892, 7))):
        T([(px, base, 0, r), (px + 2, tip, 0.1, 0.5)], y - 1.15, horn_dark, jag=0.15, sides=8, seed=k)


# ---------------------------------------------------------------- the hero
HEAD = []  # the face's objects and the torch's: voxelized finer than the rest
TORCH = []


def hero():
    def g(points):  # points read off the 2x grid crop of the hero
        return [(150 + x / 2.0, 1060 + y / 2.0) for x, y in points]

    def limb(spec, y, mat, **kw):
        return T([(150 + px / 2.0, 1060 + py / 2.0, dy, r / 2.0) for px, py, dy, r in spec], y, mat, **kw)

    leather = material("leather", 0.52, 0.0, 0.55, 55.0, colour="3c2416")
    tan = material("tan", 0.45, 0.0, 0.5, 60.0, colour="7a481f")
    dark = material("dark", 0.7, 0.0, 0.5, 50.0, colour="17191e")
    cloth = material("cloth", 0.85, 0.0, 0.7, 40.0, vertex=True)
    skin = material("skin", 0.55, 0.0, 0.25, 60.0, colour="b97a52")
    hair = material("beard", 0.8, 0.0, 0.8, 90.0, colour="3a2414")
    iron = material("iron", 0.32, 0.9, 0.3, 45.0, colour="9a989c")
    steel = material("steel", 0.18, 1.0, 0.08, 70.0, colour="d8d8dc")
    brass = material("brass", 0.3, 0.9, 0.3, 50.0, colour="b08440")
    plate = material("pad", 0.35, 0.55, 0.45, 40.0, colour="7a5a3a")
    plate_cool = material("pad_c", 0.35, 0.6, 0.45, 40.0, colour="39404c")
    sculpt(g([(590, 250), (760, 270), (840, 360), (870, 620), (830, 800), (700, 760), (560, 810), (500, 700), (540, 420)]), 0.25, 0.14,
           ["121519", "1c2026"], cloth, 1.6, 0, 0, 0.02, 0.012, None, 30, 40, 7)
    # legs: thighs, shins in tall boots, feet
    limb([(640, 600, 0.05, 62), (590, 730, -0.02, 55), (548, 850, 0.0, 42)], 0.05, dark, jag=0.06, seed=1)
    limb([(752, 600, 0.05, 62), (846, 730, -0.02, 55), (884, 848, 0.0, 42)], 0.05, dark, jag=0.06, seed=2)
    limb([(548, 848, 0, 47), (528, 930, -0.02, 46), (490, 1085, 0, 30)], 0.0, dark, jag=0.04, seed=3)
    limb([(884, 848, 0, 47), (878, 930, -0.02, 46), (890, 1085, 0, 30)], 0.0, leather, jag=0.04, seed=4)
    limb([(492, 1085, 0.0, 32), (470, 1118, -0.14, 34), (436, 1134, -0.24, 22)], 0.0, dark)
    limb([(890, 1085, 0.0, 32), (930, 1112, -0.14, 33), (990, 1118, -0.2, 20)], 0.0, leather)
    for cx, cy, mat in ((545, 850, tan), (886, 846, tan)):
        ball(world(*g([(cx, cy)])[0], -0.17), (24 * S, 0.06, 30 * S), leather, 4, 0.1, 2.5, cx)
    for spec in ([(496, 908, -0.1, 7), (535, 916, -0.19, 8), (586, 922, -0.1, 7)], [(836, 906, -0.1, 7), (880, 914, -0.19, 8), (924, 904, -0.1, 7)],
                 [(492, 1010, -0.06, 6), (512, 1016, -0.15, 6), (542, 1018, -0.08, 5)], [(840, 1008, -0.06, 6), (876, 1018, -0.15, 6), (918, 1010, -0.08, 5)]):
        limb(spec, 0.0, tan)
    # split coat skirts
    sculpt(g([(556, 568), (704, 578), (680, 700), (628, 800), (500, 748), (528, 650)]), -0.1, 0.16, ["2a190f", "452a18"], cloth, 1.4, 0, 0, 0.03, 0.012, None, 26, 41, 6)
    sculpt(g([(712, 576), (824, 566), (912, 734), (852, 782), (780, 690), (730, 650)]), -0.1, 0.16, ["4a2c18", "6c4422"], cloth, 1.4, 0, 0, 0.03, 0.012, None, 26, 42, 5)
    limb([(744, 590, 0, 7), (818, 668, -0.08, 8), (888, 744, 0, 6)], -0.24, tan)
    limb([(566, 592, 0, 6), (546, 670, -0.07, 7), (512, 738, 0, 5)], -0.22, leather)
    # torso: a leather cuirass with crossed straps and studs
    sculpt(g([(586, 264), (700, 282), (794, 262), (836, 330), (806, 440), (796, 548), (622, 548), (566, 500), (556, 362)]), -0.02, 0.34,
           ["301c10", "4c2e1a", "3c2414"], cloth, 1.2, 15, 0.0, 0.016, 0.006, "6c4426", 40, 43)
    limb([(628, 298, 0, 15), (718, 388, -0.1, 17), (806, 492, 0.02, 14)], -0.34, tan)
    limb([(792, 304, 0.02, 13), (704, 396, -0.08, 15), (602, 482, 0.02, 12)], -0.31, leather)
    for cx, cy in ((642, 316), (670, 346), (748, 430), (776, 462), (770, 330), (648, 450)):
        ball(world(*g([(cx, cy)])[0], -0.52), (5 * S, 0.025, 5 * S), brass, 3)
    ball(world(*g([(716, 388)])[0], -0.5), (9 * S, 0.02, 9 * S), iron, 3)
    # belt, buckle, pouches
    limb([(556, 540, 0.06, 24), (700, 548, -0.12, 26), (832, 540, 0.04, 23)], -0.24, leather)
    limb([(692, 522, 0, 6), (742, 522, 0, 6), (742, 572, 0, 6), (692, 572, 0, 6), (692, 522, 0, 6)], -0.52, iron)
    for cx, cy, rx, ry in ((574, 560, 34, 46), (830, 562, 28, 42)):
        ball(world(*g([(cx, cy)])[0], -0.34), (rx * S / 2.2, 0.1, ry * S / 2.1), leather, 4, 0.12, 2.0, cx)
        ball(world(*g([(cx, cy - ry * 0.45)])[0], -0.42), (rx * S / 2.0, 0.08, ry * S / 5.0), tan, 3)
    # arms
    limb([(600, 300, 0.0, 46), (500, 440, -0.12, 34), (462, 500, -0.16, 30)], -0.06, dark, jag=0.0, seed=5)
    limb([(464, 500, -0.16, 33), (424, 590, -0.28, 28), (404, 630, -0.34, 21)], -0.06, dark, jag=0.0, seed=6)
    limb([(450, 512, -0.18, 36), (430, 576, -0.26, 32)], -0.07, plate_cool, rings=0.14, ring_every=0.06)
    limb([(780, 300, 0.0, 48), (852, 348, -0.14, 36), (912, 372, -0.22, 31)], -0.08, leather, jag=0.0, seed=7)
    limb([(912, 372, -0.22, 33), (972, 350, -0.34, 28), (1026, 328, -0.42, 21)], -0.08, leather, jag=0.0, seed=8)
    limb([(930, 364, -0.24, 36), (986, 344, -0.36, 30)], -0.09, tan, rings=0.14, ring_every=0.06)
    # shoulder plates, three lames each
    for k in range(3):
        limb([(512 + k * 8, 330 + k * 34, 0.04, 17 - k), (566 + k * 3, 272 + k * 34, -0.14, 24 - k), (632 - k * 4, 286 + k * 32, -0.02, 15)], -0.24 - 0.03 * (2 - k), plate_cool)
        limb([(764 - k * 2, 266 + k * 32, -0.02, 15), (826 - k * 2, 258 + k * 32, -0.17, 25 - k), (874 - k * 8, 316 + k * 28, 0.0, 15)], -0.3 - 0.03 * (2 - k), plate)
    # hands round the grips
    for cx, cy, y_, mat in ((414, 640, -0.46, dark), (1038, 322, -0.56, leather)):
        ball(world(*g([(cx, cy)])[0], y_), (24 * S, 0.11, 28 * S), mat, 4)
        for k in range(4):
            limb([(cx - 24, cy - 22 + k * 15, 0.02, 7), (cx + 6, cy - 22 + k * 15, -0.1, 8), (cx + 28, cy - 18 + k * 15, 0.0, 6)], y_ - 0.05, mat)
    # neck and face, turned up to the right towards the dragon: forehead, brow, eyes, a straight nose, mouth,
    # jaw and short beard, each its own form (voxelized finer than the rest)
    before = {o.name for o in bpy.data.objects}
    face_skin = material("face", 0.6, 0.0, 0.1, 60.0, colour="c4875c")
    shade_skin = material("face_sh", 0.6, 0.0, 0.1, 60.0, colour="8a5236")
    white = material("eye_w", 0.3, 0, 0, 10, colour="d8cfc0")
    black = material("eye_d", 0.2, 0, 0, 10, colour="120a06")

    cx, cy, tilt = 508.0, 1146.0, math.radians(-24)  # the face's middle and how far it is tipped back
    size = 1.3

    def at_(u, v):
        """Face coordinates (u to the viewer's right, v down, in reference pixels) -> reference pixels."""
        return (cx + (u * math.cos(tilt) - v * math.sin(tilt)) * size, cy + (u * math.sin(tilt) + v * math.cos(tilt)) * size)

    def f(u, v, depth):
        return world(*at_(u, v), -0.4 + depth)

    def ft(spec, mat, **kw):  # [(u, v, depth, radius px)]
        return T([(*at_(u, v), d, r * size) for u, v, d, r in spec], -0.4, mat, **kw)

    def fb(u, v, d, ru, rv, deep, mat, turn=0.0):
        return ball(f(u, v, d), (ru * size * S, deep, rv * size * S), mat, 5, rot=-tilt + turn)

    lip_m = material("lips", 0.5, 0, 0, 30, colour="94503c")
    ft([(-8, 30, 0.1, 11), (-4, 16, 0.07, 11)], shade_skin)                      # neck
    fb(0, -1, 0.02, 17.5, 23, 0.11, face_skin)                                   # the head
    fb(3, -13, -0.04, 14, 9, 0.07, face_skin)                                    # forehead
    fb(-6, 5, -0.05, 8, 7, 0.06, face_skin)                                      # near cheekbone
    fb(11, 4, -0.05, 5, 6, 0.05, face_skin)                                      # far cheek
    fb(4, 17, -0.06, 11, 7, 0.06, face_skin)                                     # jaw and chin
    for u, w_ in ((-3.5, 5.2), (11.0, 3.6)):                                     # eyes: socket, white, iris, lid, brow
        fb(u, -4, -0.085, w_ + 1.5, 3.6, 0.025, shade_skin)
        fb(u, -3.4, -0.108, w_ * 0.74, 1.6, 0.012, white)
        fb(u + 2.2, -3.5, -0.122, 1.6, 1.7, 0.008, black)
        ft([(u - w_, -4.5, -0.118, 0.8), (u, -6.4, -0.126, 1.1), (u + w_, -5, -0.118, 0.7)], shade_skin)
        ft([(u - w_ - 1.5, -8, -0.1, 1.3), (u, -10.5, -0.125, 2.0), (u + w_ + 1, -9, -0.1, 1.1)], hair)
    ft([(4.6, -5, -0.11, 1.4), (6.2, 1, -0.128, 1.7), (7.4, 5.5, -0.14, 2.0)], face_skin)     # a small straight nose
    fb(7.2, 6.6, -0.132, 2.9, 1.9, 0.018, face_skin)
    fb(5.6, 7.4, -0.138, 0.9, 0.7, 0.006, shade_skin)
    ft([(-2.5, 12.5, -0.1, 0.8), (4, 11.6, -0.128, 1.1), (10, 11.8, -0.105, 0.7)], lip_m)     # mouth
    ft([(-4, 11, -0.098, 1.0), (1, 9.4, -0.125, 2.1), (5, 9.8, -0.134, 1.6), (9, 9.3, -0.124, 1.9), (13, 11, -0.098, 0.9)], hair)  # moustache
    ft([(-15, 4, -0.02, 2.6), (-11, 14, -0.07, 4.6), (-2, 20, -0.11, 5.6), (7, 20.5, -0.115, 5.2), (13, 14, -0.07, 3.6), (15, 7, -0.03, 1.8)],
       hair, jag=0.22, seed=3)                                                    # trimmed beard along the jaw
    ft([(0, 16, -0.12, 2.6), (6, 16.5, -0.128, 2.4)], hair, jag=0.2, seed=4)
    fb(-15, 0, -0.02, 4, 7, 0.03, shade_skin, 0.2)                                # ear
    ft([(-16, -14, 0.0, 4.5), (-4, -22, -0.07, 5.0), (10, -21, -0.06, 4.0), (17, -12, 0.0, 2.5)], hair, jag=0.2, seed=5)  # hair at the brow
    HEAD.extend(o.name for o in new_since(before))
    GROW[0], GROW[1], GROW[2] = 1.14, 508.0, 1148.0  # (the hood opens round the face)
    # the hood: a deep cowl round the face, its rim catching the torch; its dark inside behind the head
    ball(world(498, 1140, 0.02), (48 * S, 0.08, 60 * S), material("inside", 0.9, 0, 0.3, 40, colour="160d08"), 4, rot=0.35)
    sculpt(g([(598, 130), (640, 74), (722, 58), (776, 84), (766, 102), (724, 92), (694, 104), (672, 140), (676, 196), (698, 250), (738, 274), (722, 296), (640, 278), (596, 236), (582, 168)]),
           -0.3, 0.2, ["171a20", "262a32", "1c1a1a"], cloth, 1.1, 0, 0, 0.012, 0.012, None, 30, 45, 9)
    sculpt(g([(756, 90), (786, 150), (786, 232), (748, 286), (724, 292), (766, 232), (770, 170), (750, 108)]), -0.28, 0.1, ["2c1c12", "4c301c"], cloth, 1.1, 0, 0, 0.012, 0.008, None, 12, 46, 6)
    limb([(770, 100, 0, 7), (724, 88, -0.08, 8), (690, 106, -0.1, 8), (668, 146, -0.1, 8), (672, 202, -0.08, 8), (696, 254, -0.04, 8), (736, 280, 0, 7)], -0.46, leather)
    limb([(600, 236, 0, 20), (680, 290, -0.14, 24), (772, 272, -0.02, 18)], -0.2, leather, jag=0.1, seed=9)
    GROW[0], GROW[1], GROW[2] = 1.0, 570.0, 640.0
    # the sword: from the fist up and out at an angle, clear of the ground
    hx, hy = 357.0, 1380.0
    ux, uy = -0.62, -0.785  # the way the blade runs (reference pixels)
    nx, ny = -uy, ux

    def along(d, side=0.0):
        return (hx + ux * d + nx * side, hy + uy * d + ny * side)

    blade = [along(30, 11), along(232, 7), along(272, 0), along(232, -7), along(30, -11)]
    sculpt(blade, -0.52, 0.05, ["b8b8c0", "e8e6e2"], material("blade", 0.16, 1.0, 0.05, 80.0, vertex=True), 0.9, 0, 0, 0, 0.0, None, 7, 47)
    T([(*along(34), 0, 2.6), (*along(140), -0.01, 2.4), (*along(232), 0, 1.4)], -0.59, material("fuller", 0.3, 1.0, 0.0, 20, colour="4a4a52"))
    T([(*along(24, -36), 0, 5), (*along(29), -0.03, 8), (*along(24, 36), 0, 5)], -0.57, brass)
    T([(*along(24), 0, 7), (*along(-34), 0, 7)], -0.52, leather, rings=0.2, ring_every=0.03)
    ball(world(*along(-42), -0.52), (9 * S, 0.05, 9 * S), brass, 3)
    # the torch and its flame (voxelized finer, with the face)
    before = {o.name for o in bpy.data.objects}
    wood = material("wood", 0.7, 0, 0.9, 70, colour="5a3a1e")
    cloth_wrap = material("wrap", 0.85, 0, 0.9, 80, colour="7a5a36")
    pitch = material("pitch", 0.35, 0, 0.7, 60, colour="1c120c")
    collar = material("collar", 0.35, 0.9, 0.4, 60, colour="6c6660")

    def tt(spec, depth, mat, **kw):  # reference pixels
        return T(spec, depth, mat, **kw)

    tt([(679, 1282, 0, 5.2), (667, 1215, 0, 6.2), (664, 1146, 0, 7.4)], -0.58, wood, jag=0.06, seed=2)
    for y0 in (1250, 1261, 1272):  # leather grip bindings
        tt([(672 - (y0 - 1250) * -0.05, y0, 0, 7.6), (673 - (y0 - 1250) * -0.05, y0 + 6, 0, 7.4)], -0.6, leather)
    for k, y0 in enumerate((1150, 1158, 1166, 1174)):  # wrapped rags, each turn crossing the last
        tt([(650, y0 + (k % 2) * 6, 0.04, 3.4), (664, y0 + 4, -0.08, 4.6), (679, y0 - (k % 2) * 5 + 6, 0.04, 3.4)], -0.58, cloth_wrap, rings=0.2, ring_every=0.012)
    tt([(664, 1148, 0, 13), (663, 1128, 0, 15), (664, 1110, 0, 8)], -0.58, pitch, jag=0.3, seed=11)
    tt([(649, 1146, 0.03, 3.5), (664, 1149, -0.1, 4.5), (679, 1146, 0.03, 3.5)], -0.58, collar)
    for side, lean in ((-1, -5), (1, 5), (0, 0)):
        tt([(664 + side * 13, 1146, -0.02 - 0.09 * (side == 0), 2.4), (664 + side * 18, 1124, -0.02 - 0.1 * (side == 0), 2.2), (664 + side * 13 + lean, 1106, -0.09 * (side == 0), 0.8)], -0.58, collar)
    # tongues: wide deep-orange outside, yellow within, a white-gold heart; each curls one way then the other
    for k, (colour, strength, spread, tall, width, count) in enumerate((("e83a04", 2.2, 17, 118, 11, 9), ("ff8408", 5.0, 11, 90, 9, 8),
                                                                       ("ffc22e", 9.0, 7, 62, 7.5, 6), ("fff0c0", 16.0, 4, 34, 6, 3))):
        mat = glowing("flame%d" % k, colour, strength)
        for j in range(count):
            off = RNG.uniform(-1, 1)
            x0, y0 = 664 + off * spread * 0.7, 1124 - RNG.uniform(0, 8)
            height = tall * RNG.uniform(0.55, 1.1) * (1.0 - abs(off) * 0.3)
            curl = RNG.uniform(6, 15) * (1 if j % 2 else -1)
            tt([(x0, y0, 0, width * 0.7), (x0 + curl * 0.8 + off * 5, y0 - height * 0.3, -0.01, width),
                (x0 - curl * 0.6 + off * 3, y0 - height * 0.66, 0, width * 0.5), (x0 + curl * 0.5, y0 - height, 0.01, 0.4)], -0.62 - k * 0.045, mat, sides=10)
    for j in range(7):  # loose licks of flame above
        x0, y0 = RNG.uniform(648, 686), RNG.uniform(1006, 1052)
        tt([(x0, y0 + 12, 0, 2.6), (x0 + RNG.uniform(-6, 6), y0, 0, 1.8), (x0 + RNG.uniform(-8, 8), y0 - 12, 0, 0.3)], -0.68, glowing("flame1", "ff8408", 5.0), sides=7)
    for _ in range(46):  # sparks drifting up
        r = RNG.uniform(0.7, 1.8)
        ball(world(RNG.gauss(668, 24), RNG.uniform(940, 1075), -0.6 + RNG.uniform(-0.2, 0.2)), (r * S,) * 3, glowing("ember", "ffa028", 12.0), 1)
    TORCH.extend(o.name for o in new_since(before))


# ---------------------------------------------------------------- the cave
def stone_material(name, base, moss=True):
    m = material(name, 0.82, 0.0, 1.0, 9.0, colour=base)
    if not moss:
        return m
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    link_in = b.inputs["Base Color"].links[0]
    rock_out = link_in.from_socket
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    patch = nt.nodes.new("ShaderNodeTexNoise")
    patch.inputs["Scale"].default_value = 3.0
    patch.inputs["Detail"].default_value = 8.0
    nt.links.new(geo.outputs["Position"], patch.inputs["Vector"])
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    nt.links.new(sep.outputs["Z"], add.inputs[0])
    nt.links.new(patch.outputs["Fac"], add.inputs[1])
    step = nt.nodes.new("ShaderNodeMapRange")
    step.inputs["From Min"].default_value, step.inputs["From Max"].default_value = 0.95, 1.15
    nt.links.new(add.outputs[0], step.inputs["Value"])
    speck = nt.nodes.new("ShaderNodeTexNoise")
    speck.inputs["Scale"].default_value = 45.0
    nt.links.new(geo.outputs["Position"], speck.inputs["Vector"])
    green = nt.nodes.new("ShaderNodeValToRGB")
    green.color_ramp.elements[0].position, green.color_ramp.elements[1].position = 0.38, 0.66
    green.color_ramp.elements[0].color = (*lin("1c2c10"), 1)
    green.color_ramp.elements[1].color = (*lin("5a7228"), 1)
    nt.links.new(speck.outputs["Fac"], green.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(step.outputs["Result"], mix.inputs[0])
    nt.links.new(rock_out, mix.inputs[6])
    nt.links.new(green.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    return m


def rocks(px, py, depth, rx, ry, n, size, mat, seed):
    for i in range(n):
        c = world(px + RNG.uniform(-rx, rx), py + RNG.uniform(-ry, ry), depth + RNG.uniform(-0.45, 0.45))
        r = RNG.uniform(*size) * S
        ball(c, (r * RNG.uniform(0.8, 1.3), r * 0.9, r * RNG.uniform(0.65, 1.2)), mat, 4, 0.22, 1.7, seed + i * 3.1, RNG.uniform(-0.4, 0.4))


def cave(lights):
    wall = stone_material("wall", "1a2426", False)
    mossy = stone_material("mossy", "30363a")
    wet = material("soil", 0.38, 0.0, 1.0, 11.0, colour="33261a")
    far = stone_material("far", "121a1e", False)
    # the back of the cave and its arch
    for _ in range(150):
        px, py = RNG.uniform(-80, 1060), RNG.uniform(-40, 1500)
        ball(world(px, py, 7.6 + RNG.uniform(-0.5, 0.8)), (RNG.uniform(0.5, 1.2), 0.6, RNG.uniform(0.6, 1.6)), far, 4, 0.28, 1.4, RNG.uniform(0, 90))
    rocks(0, 520, 5.2, 70, 380, 26, (80, 170), wall, 3)
    rocks(1000, 640, 5.2, 70, 420, 26, (80, 170), wall, 11)
    rocks(-20, 900, 3.4, 50, 220, 16, (50, 110), wall, 19)
    rocks(1010, 1000, 3.2, 40, 210, 16, (50, 110), wall, 27)
    rocks(250, 1310, 4.4, 100, 110, 14, (45, 100), wall, 33)
    rocks(780, 1300, 4.2, 100, 130, 14, (45, 100), wall, 41)
    # mossy banks either side of the path
    for px, py, depth, rx, ry, n, size in ((10, 1180, 1.4, 40, 90, 12, (38, 80)), (40, 1400, 0.2, 55, 90, 18, (34, 70)), (130, 1520, -0.2, 90, 55, 16, (24, 58)),
                                           (20, 1640, -1.0, 80, 70, 14, (30, 70)), (985, 1240, 1.2, 35, 90, 12, (38, 80)), (935, 1420, 0.2, 55, 90, 18, (34, 70)),
                                           (850, 1520, -0.2, 90, 55, 16, (24, 58)), (970, 1660, -1.0, 80, 70, 14, (30, 70)), (280, 1450, 1.6, 70, 30, 10, (18, 40)),
                                           (720, 1430, 1.6, 70, 30, 10, (18, 40))):
        rocks(px, py, depth, rx, ry, n, size, mossy, px + py)
    # stalactites
    for x, length, w_, depth in ((16, 340, 48, 1.2), (96, 216, 32, 2.0), (168, 384, 27, 3.0), (252, 152, 24, 2.4), (332, 92, 19, 3.4), (424, 124, 20, 4.0),
                                 (612, 94, 18, 3.8), (734, 164, 24, 3.0), (832, 296, 31, 2.2), (906, 430, 35, 3.0), (968, 366, 52, 1.2), (60, 170, 62, 0.9),
                                 (928, 190, 72, 0.9), (204, 78, 84, 1.0), (794, 66, 92, 1.0)):
        tube([world(x, -90, depth), world(x + RNG.uniform(-9, 9), length * 0.45, depth), world(x + RNG.uniform(-12, 12), length, depth)],
             [w_ * S * 1.2, w_ * S * 0.55, 0.004], wall, jag=0.35, sides=11, seed=int(x))
    # floor: uneven wet earth, banking up at the sides
    n = 330
    xs, ys = np.linspace(-3.8, 3.8, n), np.linspace(-6.5, 8.0, n)
    verts = []
    for x in xs:
        for yy in ys:
            h = noise.fractal(Vector((x * 1.7, yy * 1.7, 3.0)), 0.9, 2.0, 5) * 0.07 + noise.noise(Vector((x * 6, yy * 6, 1))) * 0.018
            side = max(0.0, abs(x - 0.2 * math.sin(yy * 0.8)) - 0.85)
            verts.append((float(x), float(yy), float(-0.03 + h + min(0.55, side * 0.33))))
    faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)]
    me = bpy.data.meshes.new("floor")
    me.from_pydata(verts, [], faces)
    link("floor", me, wet)
    nt = wet.node_tree
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    pools = nt.nodes.new("ShaderNodeTexNoise")
    pools.inputs["Scale"].default_value = 1.6
    nt.links.new(geo.outputs["Position"], pools.inputs["Vector"])
    gloss = nt.nodes.new("ShaderNodeMapRange")
    gloss.inputs["From Min"].default_value, gloss.inputs["From Max"].default_value = 0.46, 0.56
    gloss.inputs["To Min"].default_value, gloss.inputs["To Max"].default_value = 0.85, 0.12
    nt.links.new(pools.outputs["Fac"], gloss.inputs["Value"])
    nt.links.new(gloss.outputs["Result"], nt.nodes["Principled BSDF"].inputs["Roughness"])
    pebble = stone_material("pebble", "3a3a34")
    for _ in range(420):
        x = RNG.choice((-1, 1)) * (abs(RNG.gauss(0.75, 0.35)) + 0.15)
        yy = RNG.uniform(-2.8, 2.5)
        r = RNG.uniform(0.012, 0.07) * (1.0 if abs(x) > 0.55 else 0.5)
        ball(Vector((x, yy, max(0.0, abs(x) - 0.85) * 0.33 + r * 0.2)), (r, r, r * 0.65), pebble, 2, 0.25, 2.0, RNG.uniform(0, 50))
    # ferns: curved blades in small crowns
    leaves = [material("leaf%d" % i, 0.55, 0.0, 0.4, 50.0, colour=c) for i, c in enumerate(("2c4a1e", "3c5e24", "1e3a2a"))]
    for _ in range(150):
        px = RNG.choice((RNG.uniform(0, 320), RNG.uniform(670, 988)))
        py = RNG.uniform(1390, 1730) - (abs(px - 494) - 170) * 0.3
        depth = RNG.uniform(-1.0, 0.2)
        base = world(px, py, depth)
        mat = RNG.choice(leaves)
        for k in range(RNG.randint(4, 7)):
            a = RNG.uniform(-1.3, 1.3)
            ln = RNG.uniform(0.07, 0.2)
            mid = base + Vector((math.sin(a) * ln * 0.5, RNG.uniform(-0.04, 0.04), math.cos(a) * ln * 0.7))
            end = base + Vector((math.sin(a) * ln * 1.15, RNG.uniform(-0.05, 0.05), math.cos(a) * ln * 0.75))
            tube([base, mid, end], [0.006, 0.011, 0.001], mat, sides=5)

    def mushroom(px, py, depth, w_, cap, stem):
        r = w_ * S * (10 + depth) / 10
        top = world(px, py, depth)
        tube([top + Vector((0.012, 0, -r * 1.6)), top + Vector((-0.006, 0, -r * 0.8)), top], [r * 0.2, r * 0.16, r * 0.2], stem, sides=9)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        for v in bm.verts:
            z = v.co.z if v.co.z > 0 else v.co.z * 0.15
            v.co = top + Vector((v.co.x * r, v.co.y * r, z * r * 0.72))
        me = bpy.data.meshes.new("cap")
        bm.to_mesh(me)
        bm.free()
        link("cap", me, cap)

    pale = material("stem", 0.6, 0.0, 0.3, 60.0, colour="b8ac8c")
    for px, py, depth, w_ in ((220, 1405, -0.2, 25), (112, 1350, 0.0, 20), (126, 1626, -1.5, 17), (96, 1648, -1.5, 13), (248, 1434, 0.0, 11), (872, 1558, -0.9, 12)):
        mushroom(px, py, depth, w_, glowing("teal", "4af0c4", 4.0), pale)
        lights.append((world(px, py - 12, depth - 0.25), 3.5, (0.2, 1.0, 0.72)))
    tan = material("cap_tan", 0.45, 0.0, 0.3, 45.0, colour="b8804a")
    for px, py, depth, w_ in ((36, 1466, -0.8, 37), (78, 1522, -1.0, 23), (815, 1404, -0.4, 21), (806, 1452, -0.5, 15), (306, 1492, -0.2, 18), (905, 1620, -1.5, 18)):
        mushroom(px, py, depth, w_, tan, pale)


def haze():
    """Thin mist filling the back of the cave: distance fades and the lights gain soft halos."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 4.8, 2.4))
    o = bpy.context.active_object
    o.scale = (11.0, 6.4, 9.0)
    m = bpy.data.materials.new("mist")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (0.35, 0.55, 0.62, 1)
    v.inputs["Density"].default_value = 0.028
    v.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    o.data.materials.append(m)


def voxelize(objects, size, name):
    """Turns the surfaces of `objects` into small touching cubes (edge `size`), keeping each one's material and,
    for the painted surfaces, its colour: a voxel-art grain without gaps."""
    by_material = {}
    for o in objects:
        me = o.data
        me.calc_loop_triangles()
        n = len(me.vertices)
        co = np.empty(n * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        mw = np.array(o.matrix_world)
        co = co @ mw[:3, :3].T + mw[:3, 3]
        tri = np.empty(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("vertices", tri)
        tri = tri.reshape(-1, 3)
        col = np.ones((n, 4))
        if "Col" in me.color_attributes:
            flat = np.empty(n * 4, np.float32)
            me.color_attributes["Col"].data.foreach_get("color", flat)
            col = flat.reshape(-1, 4)
        a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
        longest = np.max([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)], axis=0)
        steps = np.clip(np.ceil(longest / (size * 0.33)).astype(int), 1, 300)
        pts, cols = [], []
        for k in np.unique(steps):
            sel = steps == k
            i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
            keep = i + j <= k
            u, v = i[keep] / k, j[keep] / k
            w = 1 - u - v
            pts.append((w[None, :, None] * a[sel][:, None] + u[None, :, None] * b[sel][:, None] + v[None, :, None] * c[sel][:, None]).reshape(-1, 3))
            cc = (w[None, :, None] * col[tri[sel, 0]][:, None] + u[None, :, None] * col[tri[sel, 1]][:, None] + v[None, :, None] * col[tri[sel, 2]][:, None])
            cols.append(cc.reshape(-1, 4))
        cells = np.floor(np.concatenate(pts) / size).astype(np.int64)
        cells_u, first = np.unique(cells, axis=0, return_index=True)
        entry = by_material.setdefault(me.materials[0], [[], []])
        entry[0].append(cells_u)
        entry[1].append(np.concatenate(cols)[first])
        bpy.data.objects.remove(o)

    def key(c):
        return ((c[:, 0] + 4096) << 26) | ((c[:, 1] + 4096) << 13) | (c[:, 2] + 4096)

    everything = np.unique(np.concatenate([key(c) for e in by_material.values() for c in e[0]]))
    faces_of = (((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))), ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
                ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))), ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
                ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))), ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))))
    total = 0
    for mat, (cell_list, col_list) in by_material.items():
        cells = np.concatenate(cell_list)
        cols = np.concatenate(col_list)
        _, first = np.unique(key(cells), return_index=True)
        cells, cols = cells[first], cols[first]
        total += len(cells)
        quads, quad_cols = [], []
        for d, corners in faces_of:
            near = key(cells + np.array(d))
            at = np.minimum(np.searchsorted(everything, near), len(everything) - 1)
            show = everything[at] != near
            quads.append((cells[show][:, None] + np.array(corners)[None]).astype(np.float64) * size)
            quad_cols.append(cols[show])
        q = np.concatenate(quads)
        me = bpy.data.meshes.new(name)
        me.from_pydata(q.reshape(-1, 3).tolist(), [], np.arange(len(q) * 4).reshape(-1, 4).tolist())
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        attr.data.foreach_set("color", np.repeat(np.concatenate(quad_cols), 4, axis=0).astype(np.float32).ravel())
        me.materials.append(mat)
        bpy.context.collection.objects.link(bpy.data.objects.new(name, me))
    print("voxels", name, total, flush=True)


def new_since(before):
    return [o for o in bpy.data.objects if o.type == "MESH" and o.name not in before]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = argv[0]
    samples = int(argv[1]) if len(argv) > 1 else 64
    width = int(argv[2]) if len(argv) > 2 else 1080
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.volume_bounces = 0
    scene.render.resolution_x, scene.render.resolution_y = width, round(width * H / W)
    data = bpy.data.cameras.new("c")
    data.sensor_fit = "VERTICAL"
    data.sensor_height = 36.0
    data.lens = 36.0 * 10.0 / 6.6
    data.dof.use_dof = False
    data.dof.focus_distance = 10.2
    data.dof.aperture_fstop = 0.55
    cam = bpy.data.objects.new("c", data)
    cam.location, cam.rotation_euler = (0.0, -10.0, 1.98), (math.pi / 2, 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    lights = []
    GROW[0] = 1.16
    before = {o.name for o in bpy.data.objects}
    dragon()
    GROW[0] = 1.0
    voxelize(new_since(before), 0.0215, "vx_dragon")
    # (the hero, torch and sword are painted over the render: tools/blender/loading_hero.py)
    before = {o.name for o in bpy.data.objects}
    cave(lights)
    voxelize(new_since(before), 0.03, "vx_cave")
    haze()
    sky = bpy.data.worlds.new("cave")
    scene.world = sky
    sky.use_nodes = True
    sky.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.005, 0.008, 1)
    cool, warm = (0.55, 0.74, 0.95), (1.0, 0.46, 0.13)
    lights += [
        (world(390, 380, -0.2), 85.0, cool),                 # key on the dragon's brow and snout
        (world(930, 330, 3.0), 110.0, (0.35, 0.55, 0.8)),    # rim behind the horns
        (world(40, 640, 2.2), 22.0, (0.25, 0.5, 0.65)),      # cool glow along the neck
        (world(660, 940, 0.2), 26.0, warm),                  # torchlight under the jaws
        (world(668, 1075, -1.3), 34.0, (1.0, 0.52, 0.17)),  # the torch
        (world(570, 1122, -1.35), 8.0, (1.0, 0.72, 0.48)),   # on the face
        (world(230, 1180, -0.4), 22.0, cool),                # cool rim on the sword side
        (world(480, 1280, 3.2), 90.0, (0.2, 0.55, 0.68)),   # light in the mist behind the hero
        (world(160, 1120, -2.0), 22.0, (0.55, 0.75, 0.75)), (world(880, 1200, -2.0), 20.0, (0.9, 0.7, 0.45)),
        (world(520, 1750, -1.8), 7.0, warm),
    ]
    for p, power, colour in lights:
        light = bpy.data.lights.new("l", "POINT")
        light.energy, light.color, light.shadow_soft_size = power, colour, 0.14
        o = bpy.data.objects.new("l", light)
        o.location = p if isinstance(p, Vector) else Vector(p)
        scene.collection.objects.link(o)
    scene.render.film_transparent = False
    scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = 0.38
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("saved", out)


main()
