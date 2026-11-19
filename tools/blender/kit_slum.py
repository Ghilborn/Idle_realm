"""Slum pieces for the 14.11 kit (rev 3): warm ramshackle timber, stacked and leaning.

Fieldstone base course, decks on crooked posts (jetty on posts / stilts), balconies, lean-tos
and add-on box rooms with single-pitch shingle roofs, shaggy ragged thatch, stone/brick
chimneys, laundry lines, clutter, puddles. Built on kit_pieces (same units and conventions).
"""
import math
import os
import sys
import zlib

import bpy
import mathutils

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_pieces as K  # noqa: E402

WALL_T = K.WALL_T


def _h(*k):
    """Deterministic 0..1 hash (repeatable art, never the global RNG)."""
    return (zlib.crc32(repr(k).encode()) & 0xFFFF) / 65535.0


def _glow(name):
    """Warm lamplight seen through a window."""
    mat, nt, bsdf = C._nodes(name)
    bsdf.inputs["Base Color"].default_value = (*C.hex_rgb("#3a2008"), 1.0)
    bsdf.inputs["Emission Color"].default_value = (*C.hex_rgb("#ffb24a"), 1.0)
    bsdf.inputs["Emission Strength"].default_value = 3.0
    return mat


def _puddle(name):
    mat, nt, bsdf = C._nodes(name)
    bsdf.inputs["Base Color"].default_value = (*C.hex_rgb("#17130d"), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.08
    return mat


def mats():
    """The slum set plus its extras. Voxel-only: brick, stone, glow (windows glow: void=glow).
    Smooth-only: roof/roof_y (thatch), shingle, metal, moss, puddle, cloths."""
    m = K.mats("slum")
    b = K.banded
    m.update(
        brick=b("slum_brick", [(0.0, "#5a2216"), (0.5, "#7e3420"), (1.0, "#a04a2c")], scale=16.0, bands=30.0,
                band_mix=0.4),
        stone=b("slum_stone", [(0.0, "#3a3328"), (0.45, "#6e6450"), (0.7, "#8a8068"), (1.0, "#56602e")],
                scale=22.0),
        glow=_glow("slum_glow"),
        roof_y=b("slum_roof_y", [(0.0, "#3e2c12"), (0.45, "#7a5a28"), (1.0, "#b08a44")], scale=12.0,
                 band_axis="Y", bands=60.0, band_mix=0.5),
        shingle=b("slum_shingle", [(0.0, "#3a2412"), (0.5, "#6a4422"), (1.0, "#9a6634")], scale=7.0, bands=30.0,
                  band_mix=0.55),
        metal=b("slum_metal", [(0.0, "#3e3028"), (0.5, "#5e4a3c"), (1.0, "#8a5434")], scale=9.0),
        moss=b("slum_moss", [(0.0, "#2e3a14"), (1.0, "#6a7a2c")], scale=20.0),
        puddle=_puddle("slum_puddle"),
        cloths=[C.flat_material(f"slum_cl{i}", c, 1.0) for i, c in
                enumerate(("#9a3424", "#c4923c", "#4e6488", "#d2c49a", "#5e7036", "#a2582c"))],
    )
    m["void"] = m["glow"]
    return m


# --- Helpers ---------------------------------------------------------------------------------

def snapshot():
    return set(o.name for o in bpy.data.objects)


def since(names):
    return [o for o in bpy.data.objects if o.name not in names]


def lean(objs, pivot, rx=0.0, ry=0.0):
    """Tilt a finished group of parts about a pivot (degrees): crooked, leaning storeys."""
    R = mathutils.Matrix.Rotation(math.radians(rx), 4, "X") @ mathutils.Matrix.Rotation(math.radians(ry), 4, "Y")
    T = mathutils.Matrix.Translation(pivot)
    M = T @ R @ T.inverted()
    for o in objs:
        o.matrix_world = M @ o.matrix_world


def strut(name, a, b, mat, w=0.035):
    """A square timber between two points (posts, braces, poles, rafters)."""
    a, b = mathutils.Vector(a), mathutils.Vector(b)
    d = (b - a).normalized()
    side = d.cross(mathutils.Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = mathutils.Vector((1, 0, 0))
    side = side.normalized() * w
    up = side.cross(d).normalized() * w
    c = [a - side - up, a - side + up, a + side + up, a + side - up]
    e = [p + (b - a) for p in c]
    return K.hexa(name, [tuple(p) for p in c] + [tuple(p) for p in e], mat)


# --- Pieces ----------------------------------------------------------------------------------

def fieldstone_base(tag, x0, y0, x1, y1, h, m):
    """Rough fieldstone base course under the timber walls: a core plus two rows of bulging
    stones on each face."""
    K.box(f"{tag}_core", x0, y0, 0, x1, y1, h, m["stone"])
    faces = (("x", y0, x0, x1, -1), ("y", x1, y0, y1, 1), ("x", y1, x0, x1, 1), ("y", x0, y0, y1, -1))
    for side, (axis, line, u0, u1, out) in enumerate(faces):
        for k, (za, zb) in enumerate(((0.0, h * 0.52), (h * 0.48, h))):
            u = u0 + (0.08 if k else 0.0)
            i = 0
            while u < u1 - 0.06:
                w = 0.13 + 0.15 * _h(tag, side, k, i)
                sh = 0.03 + 0.05 * _h(tag, side, k, i, "o")
                K.lbox(f"{tag}_st", axis, u, min(u + w - 0.025, u1), line, line + out * sh,
                       za + 0.012, zb - 0.012, m["stone"])
                u += w
                i += 1


def deck(tag, x0, y0, x1, y1, z, m, posts=(), t=0.09):
    """Plank floor on joists held up by crooked posts with knee struts: the jetty-on-posts /
    stilts piece. posts: ground points [(x, y)] under the deck edge."""
    K.box(f"{tag}_deck", x0, y0, z - t, x1, y1, z, m["plank_x"])
    n = int((x1 - x0) / 0.3) + 1
    for i in range(n):
        x = min(x0 + 0.05 + i * 0.3, x1 - 0.05)
        K.box(f"{tag}_joist", x - 0.04, y0 - 0.07, z - t - 0.1, x + 0.04, y1, z - t, m["frame"])
    cx = (x0 + x1) / 2
    for i, (px, py) in enumerate(posts):
        lx = (_h(tag, i) - 0.5) * 0.18
        ly = (_h(tag, i, 1) - 0.5) * 0.18
        strut(f"{tag}_post{i}", (px, py, 0.0), (px + lx, py + ly, z - t), m["frame"], w=0.06)
        sx = -0.4 if px > cx else 0.4
        strut(f"{tag}_strut{i}", (px + lx * 0.7, py + ly * 0.7, z - 0.65), (px + sx, py, z - t - 0.06),
              m["frame"], w=0.035)


def balcony(tag, axis, line, u0, u1, z, out, m, depth=0.5):
    """Small plank balcony with a crooked rail on brackets."""
    n1 = line + out * depth
    K.lbox(f"{tag}_deck", axis, u0, u1, line, n1, z - 0.08, z, m["plank_x" if axis == "x" else "plank_y"])
    for u in (u0 + 0.06, u1 - 0.06):
        strut(f"{tag}_br{u}", K._ax(axis, u, line, z - 0.55), K._ax(axis, u, n1 - out * 0.05, z - 0.08), m["frame"])
    nr = n1 - out * 0.04
    for i in range(int((u1 - u0) / 0.2) + 1):
        u = min(u0 + 0.04 + i * 0.2, u1 - 0.04)
        hh = 0.44 + 0.08 * (_h(tag, i) - 0.5)
        K.lbox(f"{tag}_bal{i}", axis, u - 0.025, u + 0.025, nr - 0.025, nr + 0.025, z, z + hh, m["frame"])
    K.lbox(f"{tag}_rail", axis, u0, u1, nr - 0.045, nr + 0.045, z + 0.42, z + 0.49, m["frame"])
    for su in (u0, u1 - 0.05):
        K.lbox(f"{tag}_srail", axis, su, su + 0.05, line, n1, z + 0.42, z + 0.49, m["frame"])


def mono_roof(tag, x0, y0, x1, y1, z_hi, z_lo, m, low="+x", key="shingle", over=0.16, sag=0.05, t=0.05):
    """Single-pitch roof for lean-tos and add-on rooms: rough shingles (or scrap metal), a slight
    sag, rafter ends poking out past the low eave."""
    def k_of(x, y):
        if low == "+x":
            return (x - x0) / (x1 - x0)
        if low == "-x":
            return (x1 - x) / (x1 - x0)
        if low == "-y":
            return (y1 - y) / (y1 - y0)
        return (y - y0) / (y1 - y0)

    def fn(fu, fv):
        x = x0 - over + (x1 - x0 + 2 * over) * fu
        y = y0 - over + (y1 - y0 + 2 * over) * fv
        z = z_hi + (z_lo - z_hi) * k_of(x, y) - sag * math.sin(math.pi * fu) * math.sin(math.pi * fv)
        return (x, y, z + 0.02 * (_h(tag, round(fu, 3), round(fv, 3)) - 0.5))
    K.surface(f"{tag}_mono", fn, 6, 6, t, m[key])
    for i in range(3):
        f = 0.2 + 0.3 * i
        if low in ("+x", "-x"):
            e = fn(1.0 if low == "+x" else 0.0, f)
            s = 1 if low == "+x" else -1
            a, b = (e[0] - s * 0.35, e[1], e[2] + 0.14), (e[0] + s * 0.16, e[1], e[2] - 0.06)
        else:
            e = fn(f, 0.0 if low == "-y" else 1.0)
            s = -1 if low == "-y" else 1
            a, b = (e[0], e[1] - s * 0.35, e[2] + 0.14), (e[0], e[1] + s * 0.16, e[2] - 0.06)
        strut(f"{tag}_raft{i}", a, b, m["frame"], w=0.03)


def thatch_gable(tag, x0, y0, x1, y1, ze, m, ridge="x", pitch=48.0, over=0.42, t=0.36, sag=0.1,
                 ends="ab"):
    """Shaggy straw thatch: thick, overhanging, with ragged eaves and verges, a ridge roll,
    moss on the lit slope, and crossed poles poking out at the gable apexes. Gable walls are
    plank triangles (voxel). `ends`: which ridge ends ('a' = low u, 'b' = high u) get a gable,
    verge overhang and poles; kit slices use "" (mid), "a" or "b" with sag=0, and their
    raggedness is keyed to world position so neighbouring slices meet. Returns the ridge height."""
    tp = math.tan(math.radians(pitch))
    if ridge == "x":
        ua, ub, va, vb = x0, x1, y0, y1
    else:
        ua, ub, va, vb = y0, y1, x0, x1
    vm, half = (va + vb) / 2, (vb - va) / 2
    zr = ze + half * tp
    oa = over if "a" in ends else 0.0
    ob = over if "b" in ends else 0.0

    def P(u, v, z):
        return (u, v, z) if ridge == "x" else (v, u, z)
    mat = m["roof"] if ridge == "x" else m["roof_y"]
    ze2 = ze - over * tp
    nu = max(7, int(round((ub - ua + oa + ob) * 14)))
    for side, ve in ((-1, va - over), (1, vb + over)):
        def fn(fu, fv, side=side, ve=ve):
            uu = ua - oa + (ub - ua + oa + ob) * fu
            r = _h(side, round(uu, 2), round(fv, 3))
            rag = (0.08 + 0.26 * r) if fv < 1e-6 else (0.07 * r if fv < 0.25 else 0.0)  # tufts hang at the eave
            if fu < 1e-6 and oa > 0:
                uu -= 0.12 * r
            elif fu > 1 - 1e-6 and ob > 0:
                uu += 0.12 * r
            v = ve + (vm - ve) * fv + side * rag * 0.5
            z = ze2 + (zr - ze2) * fv - rag - sag * math.sin(math.pi * fu) * (0.4 + 0.6 * fv)
            return P(uu, v, z + 0.09 * (r - 0.5))
        K.surface(f"{tag}_th{side}", fn, nu, 9, t, mat)
    # Ridge roll.
    a = P(ua - oa + (0.06 if oa else 0.0), vm - 0.16, zr + t * 0.5 - sag)
    b = P(ub + ob - (0.06 if ob else 0.0), vm + 0.16, zr + t + 0.1 - sag * 0.4)
    K.smooth(K.box(f"{tag}_roll", min(a[0], b[0]), min(a[1], b[1]), a[2], max(a[0], b[0]), max(a[1], b[1]),
                   b[2], mat))
    # Moss on the lit (-v) slope.
    for i in range(3 if ub - ua > 1.5 else 1):
        fu0 = 0.08 + 0.3 * i + 0.12 * _h(tag, "mu", i)
        fv0 = 0.1 + 0.45 * _h(tag, "mv", i)

        def mf(fu, fv, fu0=fu0, fv0=fv0):
            uu = ua - oa + (ub - ua + oa + ob) * (fu0 + 0.14 * fu)
            f = fv0 + 0.25 * fv
            v = (va - over) + (vm - va + over) * f
            z = ze2 + (zr - ze2) * f + t * 0.98 - sag * 0.7
            return P(uu, v, z)
        K.surface(f"{tag}_moss{i}", mf, 2, 2, 0.02, m["moss"])
    key = "plank_y" if ridge == "x" else "plank_x"
    for u, e in ((ua, "a"), (ub, "b")):
        if e not in ends:
            continue
        tri = [P(u - WALL_T / 2, va, ze), P(u - WALL_T / 2, vb, ze), P(u - WALL_T / 2, vm, zr),
               P(u + WALL_T / 2, va, ze), P(u + WALL_T / 2, vb, ze), P(u + WALL_T / 2, vm, zr)]
        K._mesh(f"{tag}_gable", tri, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], m[key])
        uo = u + (-over - 0.04 if e == "a" else over + 0.04)
        for s in (-1, 1):
            strut(f"{tag}_pole{u}{s}", P(uo, vm + s * 0.5, zr - 0.5 * tp + t),
                  P(uo, vm - s * 0.2, zr + t + 0.28), m["frame"], w=0.03)
    return zr


def chimney(tag, x, y, z0, z1, m, w=0.32):
    """Fieldstone stack with a brick top."""
    K.box(f"{tag}_stack", x - w / 2, y - w / 2, z0, x + w / 2, y + w / 2, z1 - 0.35, m["stone"])
    K.box(f"{tag}_brick", x - w / 2 - 0.03, y - w / 2 - 0.03, z1 - 0.35, x + w / 2 + 0.03, y + w / 2 + 0.03, z1,
          m["brick"])


def box_room(tag, x0, y0, x1, y1, z0, h, m, windows=("-y",), low="+x", door=None):
    """Boxy add-on room bolted on at an odd offset: plank walls, a lit window, a mono roof."""
    def kind(side):
        if door == side:
            return "door"
        return "window" if side in windows else "plain"
    K.wall(f"{tag}_s", "x", y0, x0, x1, z0, h, m, out=-1, kind=kind("-y"), style="plank")
    K.wall(f"{tag}_e", "y", x1, y0, y1, z0, h, m, out=1, kind=kind("+x"), style="plank")
    K.wall(f"{tag}_n", "x", y1, x0, x1, z0, h, m, out=1, style="plank")
    K.wall(f"{tag}_w", "y", x0, y0, y1, z0, h, m, out=-1, style="plank")
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        K.box(f"{tag}_cp", x - 0.08, y - 0.08, z0, x + 0.08, y + 0.08, z0 + h + 0.06, m["frame"])
    K.box(f"{tag}_fl", x0 - 0.05, y0 - 0.05, z0 - 0.08, x1 + 0.05, y1 + 0.05, z0, m["frame"])
    mono_roof(f"{tag}_r", x0, y0, x1, y1, z0 + h + 0.35, z0 + h, m, low=low,
              key=("metal" if _h(tag) > 0.6 else "shingle"))


def lean_to(tag, x0, y0, x1, y1, h_lo, h_hi, m, low="+x", open_side=None):
    """Lean-to shed against a wall: plank sides on posts, shingle roof."""
    K.box(f"{tag}_w1", x0, y0, 0, x1, y0 + 0.06, h_lo, m["plank_x"]) if open_side != "-y" else None
    K.box(f"{tag}_w2", x1 - 0.06, y0, 0, x1, y1, h_lo, m["plank_y"]) if open_side != "+x" else None
    for x, y in ((x1, y0), (x1, y1), (x0, y0)):
        K.box(f"{tag}_p", x - 0.06, y - 0.06, 0, x + 0.06, y + 0.06, h_lo + 0.06, m["frame"])
    mono_roof(f"{tag}_r", x0, y0, x1, y1, h_hi, h_lo, m, low=low)


def laundry_line(tag, a, b, m, n=4, sag=0.16):
    """A sagging line between two points with coloured cloths pegged on it (smooth)."""
    A, B = mathutils.Vector(a), mathutils.Vector(b)

    def at(f):
        p = A.lerp(B, f)
        p.z -= sag * math.sin(math.pi * f)
        return p
    for i in range(10):
        K.smooth(strut(f"{tag}_ln{i}", tuple(at(i / 10)), tuple(at((i + 1) / 10)), m["cloths"][3], w=0.018))
    d = B - A
    d.z = 0
    d.normalize()
    for i in range(n):
        f0 = (i + 0.2 + 0.4 * _h(tag, i)) / (n + 0.3)
        w = 0.26 + 0.18 * _h(tag, i, "w")
        ln = 0.3 + 0.28 * _h(tag, i, "l")
        p0 = at(f0)
        col = m["cloths"][int(_h(tag, i, "c") * 997) % len(m["cloths"])]

        def fn(fu, fv, p0=p0, w=w, ln=ln, i=i):
            p = p0 + d * (w * fu)
            wob = 0.03 * math.sin(fu * 6 + i) * fv
            return (p.x + wob, p.y - wob, p.z - ln * fv)
        K.surface(f"{tag}_cloth{i}", fn, 3, 3, 0.012, col)


def pole(tag, x, y, h, m):
    strut(f"{tag}_pole", (x, y, 0.0), (x + 0.03, y - 0.02, h), m["frame"], w=0.04)


def barrel(tag, x, y, m, h=0.36, r=0.15):
    o = C.cylinder(r, h, (x, y, h / 2), verts=12)
    o.name = f"{tag}_barrel"
    o.data.materials.append(m["frame"] if _h(tag) < 0.5 else m["door"])
    K.box(f"{tag}_hoop", x - r - 0.01, y - r - 0.01, h * 0.7, x + r + 0.01, y + r + 0.01, h * 0.77, m["iron"])


def crate(tag, x, y, s, m, z=0.0):
    K.box(f"{tag}_crate", x - s / 2, y - s / 2, z, x + s / 2, y + s / 2, z + s, m["plank_x"])
    K.box(f"{tag}_crate_b", x - s / 2 - 0.01, y - s / 2 - 0.01, z + s * 0.4, x + s / 2 + 0.01, y + s / 2 + 0.01,
          z + s * 0.55, m["frame"])


def sack(tag, x, y, m, s=0.15):
    o = C.ico(s, (x, y, s * 0.85), subdiv=2)
    o.scale = (1.0, 0.9, 1.15)
    o.name = f"{tag}_sack"
    o.data.materials.append(m["cloths"][3])
    K.smooth(o)


def hide_rack(tag, x, y, m):
    """Two posts and a bar with a stretched hide (tanner clutter)."""
    for dx in (-0.3, 0.3):
        K.box(f"{tag}_hp{dx}", x + dx - 0.03, y - 0.03, 0, x + dx + 0.03, y + 0.03, 0.95, m["frame"])
    K.box(f"{tag}_hb", x - 0.33, y - 0.03, 0.9, x + 0.33, y + 0.03, 0.95, m["frame"])
    K.surface(f"{tag}_hide", lambda fu, fv: (x - 0.24 + 0.48 * fu + 0.04 * math.sin(fv * 3), y + 0.01,
                                             0.88 - 0.55 * fv - 0.05 * math.sin(math.pi * fu)), 3, 3, 0.015,
              m["cloths"][5])


def puddle(tag, x, y, rx, ry, m):
    """Mud patch with a glossy puddle in it."""
    K.box(f"{tag}_mud", x - rx * 1.35, y - ry * 1.35, 0, x + rx * 1.35, y + ry * 1.35, 0.01, m["mud"])

    def fn(fu, fv):
        a = 2 * math.pi * fu
        rr = fv * (0.75 + 0.3 * _h(tag, round(fu % 1.0, 3)))
        return (x + rx * rr * math.cos(a), y + ry * rr * math.sin(a), 0.016)
    K.surface(f"{tag}_pud", fn, 12, 2, 0.004, m["puddle"])
