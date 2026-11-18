"""Parametric voxel buildings: walls (timber-framed plaster, stone, planks, plain plaster),
1-2 storeys, jetties, and real 3D roofs of overlapping tiles (gable, hip, cross-gable) in
clay, slate, blue tile or thatch, with chimneys, dormers, awnings, signs and towers.

Sizes are in tiles (1 world unit); the hero is 1.75 tall and a storey is ~2.3 (about 1.3x
a person, as in the game). The camera sees the -Y and +X faces.

    build(spec, origin) adds one building to the scene (voxelize the scene afterwards).
"""
import math

import bmesh
import bpy
import mathutils

import common as C

V3 = mathutils.Vector
STOREY = 2.3
FOOT = 0.35

_mats = {}


def mat(name):
    if name in _mats:
        return _mats[name]
    spec = {
        "plaster": [(0.0, "#b9ad90"), (1.0, "#d9cdb0")], "plaster_w": [(0.0, "#c9c3b4"), (1.0, "#e6e0d0")],
        "plaster_o": [(0.0, "#b89c6a"), (1.0, "#d4b884")],
        "timber": [(0.0, "#26180e"), (1.0, "#46301e")], "wood": [(0.0, "#4a3320"), (1.0, "#6e4e30")],
        "wood_d": [(0.0, "#33241a"), (1.0, "#4e3826")],
        "stone": [(0.0, "#4c4943"), (0.5, "#6a665e"), (1.0, "#8a857a")], "stone_l": [(0.0, "#6e6a60"), (1.0, "#9a9486")],
        "door": [(0.0, "#36220f"), (1.0, "#5a3a20")], "board": [(0.0, "#22180f"), (1.0, "#2e2016")],
        "red0": [(0.0, "#6e2a1c"), (1.0, "#9a4430")], "red1": [(0.0, "#7a3422"), (1.0, "#a85238")],
        "red2": [(0.0, "#5e2618"), (1.0, "#8a3c2a")],
        "slate0": [(0.0, "#2e333a"), (1.0, "#48505a")], "slate1": [(0.0, "#363c44"), (1.0, "#545c66")],
        "slate2": [(0.0, "#282c32"), (1.0, "#3e444c")],
        "blue0": [(0.0, "#22385e"), (1.0, "#3a5688")], "blue1": [(0.0, "#2a426c"), (1.0, "#46649a")],
        "blue2": [(0.0, "#1e3052"), (1.0, "#324c78")],
        "thatch0": [(0.0, "#6e5a30"), (1.0, "#a08848")], "thatch1": [(0.0, "#7a6436"), (1.0, "#b09650")],
        "thatch2": [(0.0, "#5e4c28"), (1.0, "#8e7840")],
        "cloth_r": [(0.0, "#7a2020"), (1.0, "#9a3030")], "cloth_w": [(0.0, "#c8bea8"), (1.0, "#e0d6c0")],
        "cloth_g": [(0.0, "#2a4a2a"), (1.0, "#3c6438")],
        "grass": [(0.0, "#22301a"), (1.0, "#34462a")], "road": [(0.0, "#4a4236"), (1.0, "#665a48")],
    }
    if name == "glass":
        _mats[name] = C.flat_material("glass", "#141c22", 0.15)
    elif name == "fire":
        m, nt, bsdf = C._nodes("fire")
        bsdf.inputs["Base Color"].default_value = (1.0, 0.5, 0.15, 1.0)
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.45, 0.1, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 6.0
        _mats[name] = m
    else:
        _mats[name] = C.noise_material(name, spec[name], scale=9.0, bump=0.0)
    return _mats[name]


class Mesh:
    """Collects many boxes per material into one mesh each (fast to build)."""

    def __init__(self):
        self.bms = {}

    def box(self, m, centre, size, axes=None):
        bm = self.bms.setdefault(m, bmesh.new())
        e, s, n = axes or (V3((1, 0, 0)), V3((0, 1, 0)), V3((0, 0, 1)))
        rot = mathutils.Matrix((e, s, n)).transposed().to_4x4()
        M = mathutils.Matrix.Translation(centre) @ rot @ mathutils.Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=M)

    def finish(self, name):
        objs = []
        for m, bm in self.bms.items():
            me = bpy.data.meshes.new(f"{name}_{m}")
            bm.to_mesh(me)
            bm.free()
            o = bpy.data.objects.new(f"{name}_{m}", me)
            bpy.context.scene.collection.objects.link(o)
            C.assign(o, mat(m))
            objs.append(o)
        self.bms = {}
        return objs


def _gable_end(mesh_name, m, a, b, top, thick):
    """A triangular wall between eave points a, b and the peak `top`, `thick` deep."""
    n = (b - a).cross(top - a).normalized() * thick / 2
    pts = [a - n, b - n, top - n, a + n, b + n, top + n]
    me = bpy.data.meshes.new(mesh_name)
    me.from_pydata(pts, [], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    o = bpy.data.objects.new(mesh_name, me)
    bpy.context.scene.collection.objects.link(o)
    C.assign(o, mat(m))


def _slope(mesh, kind, rnd, eave_mid, f, length0, length1, run, rise, over):
    """Tiles one roof slope: a trapezoid from the eave (`length0` wide, `over` past the
    wall) up to the ridge (`length1` wide), facing outward along `f`."""
    up = V3((0, 0, 1))
    full_run = run + over
    full_rise = rise + over * rise / run
    s = (-f * full_run + up * full_rise).normalized()
    e = V3((-f.y, f.x, 0.0))
    n = e.cross(s)
    if n.z < 0:
        e = -e
        n = -n
    span = math.hypot(full_run, full_rise)
    base = eave_mid - up * (over * rise / run)
    tw, tl, tt, step = {"red": (0.22, 0.3, 0.045, 0.72), "blue": (0.22, 0.3, 0.045, 0.72),
                        "slate": (0.2, 0.26, 0.03, 0.7), "thatch": (0.42, 0.3, 0.12, 0.62)}[kind]
    lift = math.radians(6 if kind != "thatch" else 3)
    s2 = (s - n * math.tan(lift)).normalized()
    n2 = e.cross(s2)
    if n2.z < 0:
        n2 = -n2
    # The roof boards under the tiles.
    if abs(length0 - length1) < 1e-6:
        mesh.box(f"{kind}2", base + s * span / 2 - n * 0.03, (length0, span, 0.05), (e, s, n))
    v = tl * 0.45
    row = 0
    while v < span - tl * 0.3:
        width = length0 + (length1 - length0) * (v / span)
        if width < tw * 0.6:
            break
        cols = max(1, int(width / tw))
        off = (tw / 2) if row % 2 else 0.0
        for c in range(cols + 1):
            x = -width / 2 + tw / 2 + c * tw - off
            if abs(x) > width / 2 - tw * 0.3:
                continue
            centre = base + s * v + e * x + n * (tt / 2 + 0.02)
            m = f"{kind}{rnd.randrange(3)}"
            j = (V3((rnd.uniform(-0.02, 0.02), 0, 0)))
            mesh.box(m, centre, (tw * (0.94 if kind != "thatch" else 1.05), tl, tt * rnd.uniform(0.85, 1.15)), (e, s2 + j, n2))
        v += tl * step
        row += 1


def _roof(mesh, rnd, kind, style, cx, cy, w, d, z, rise, over=0.3, cross=False, ends=True):
    """A roof over a w x d block (centre cx, cy) whose walls top out at height z."""
    ridge_x = w >= d
    L, D = (w, d) if ridge_x else (d, w)
    ax = V3((1, 0, 0)) if ridge_x else V3((0, 1, 0))
    side = V3((0, 1, 0)) if ridge_x else V3((1, 0, 0))
    c = V3((cx, cy, z))
    if style == "hip":
        rl = max(0.0, L - D)
        for sgn in (-1, 1):
            f = side * sgn
            _slope(mesh, kind, rnd, c + f * D / 2, f, L + 2 * over, rl, D / 2, rise, over)
            f2 = ax * sgn
            _slope(mesh, kind, rnd, c + f2 * L / 2, f2, D + 2 * over, 0.0, D / 2, rise, over)
        # A solid core just under the tiles, so gaps between them show roof, not sky.
        drop = V3((0, 0, -0.06))
        pts = [c + ax * a * L / 2 + side * b * D / 2 + drop for a in (-1, 1) for b in (-1, 1)]
        pts += [c + ax * a * rl / 2 + V3((0, 0, rise)) + drop for a in (-1, 1)]
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        me = bpy.data.meshes.new("hipcore")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new("hipcore", me)
        bpy.context.scene.collection.objects.link(o)
        C.assign(o, mat(f"{kind}2"))
    else:
        for sgn in (-1, 1):
            f = side * sgn
            _slope(mesh, kind, rnd, c + f * D / 2, f, L + 2 * over, L + 2 * over, D / 2, rise, over)
        wall = "stone" if kind == "slate" else "plaster"
        for sgn in ((-1, 1) if ends else ()):
            a = c + ax * sgn * L / 2 - side * (D / 2 + 0.02)
            b = c + ax * sgn * L / 2 + side * (D / 2 + 0.02)
            _gable_end(f"gable{rnd.random()}", wall if kind != "thatch" else "wood", a, b, c + ax * sgn * L / 2 + V3((0, 0, rise)), 0.16)
        # Ridge cap.
        k = 0
        while k * 0.26 < L + 2 * over:
            p = c + ax * (-(L + 2 * over) / 2 + 0.13 + k * 0.26) + V3((0, 0, rise + 0.05))
            mesh.box(f"{kind}0", p, (0.26, 0.16, 0.1) if ridge_x else (0.16, 0.26, 0.1))
            k += 1
    return ridge_x


def _walls(mesh, rnd, style, x0, y0, x1, y1, z0, z1, storey_lines):
    w, d = x1 - x0, y1 - y0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    h = z1 - z0
    fill = {"timber": "plaster", "stone": "stone", "wood": "wood", "plaster": "plaster_w", "ochre": "plaster_o"}[style]
    mesh.box(fill, V3((cx, cy, z0 + h / 2)), (w, d, h))
    faces = [("y", y0, -1, x0, x1), ("x", x1, 1, y0, y1), ("y", y1, 1, x0, x1), ("x", x0, -1, y0, y1)]
    for axis, at, sgn, a0, a1 in faces:
        def put(m, along, z, size_along, size_z, out=0.04, depth=0.08):
            if axis == "y":
                mesh.box(m, V3((along, at + sgn * out, z)), (size_along, depth, size_z))
            else:
                mesh.box(m, V3((at + sgn * out, along, z)), (depth, size_along, size_z))
        span = a1 - a0
        if style == "timber":
            n = max(2, int(span / 0.85))
            for k in range(n + 1):
                put("timber", a0 + span * k / n, z0 + h / 2, 0.13, h)
            for zl in [z0 + 0.06, z1 - 0.07] + storey_lines:
                put("timber", (a0 + a1) / 2, zl, span + 0.1, 0.13)
            for k in range(n):  # braces in alternate bays
                if k % 2 == 0:
                    for t in range(5):
                        put("timber", a0 + span * (k + (t + 0.5) / 5) / n, z0 + 0.2 + (h - 0.4) * (t + 0.5) / 5 * 0.45, span / n / 5 + 0.05, 0.1)
        elif style == "stone":
            zz = z0
            row = 0
            while zz < z1 - 0.05:
                bh = rnd.uniform(0.22, 0.3)
                aa = a0 - (0.15 if row % 2 else 0.0)
                while aa < a1:
                    bw = rnd.uniform(0.3, 0.5)
                    lo, hi = max(a0, aa), min(a1, aa + bw)
                    if hi - lo > 0.08:
                        put(rnd.choice(("stone", "stone_l")), (lo + hi) / 2, zz + bh / 2, hi - lo - 0.03, bh - 0.03, out=0.02, depth=0.06)
                    aa += bw
                zz += bh
                row += 1
        elif style == "wood":
            zz = z0
            while zz < z1:
                put(rnd.choice(("wood", "wood_d")), (a0 + a1) / 2, zz + 0.1, span, 0.18, out=0.03 + (0.015 if int(zz * 5) % 2 else 0.0))
                zz += 0.2
            for a in (a0, a1):
                put("wood_d", a, z0 + h / 2, 0.16, h, out=0.06)
        else:  # plaster with stone quoins
            for a in (a0 + 0.12, a1 - 0.12):
                zz = z0
                k = 0
                while zz < z1 - 0.1:
                    put("stone_l", a + (0.06 if k % 2 else -0.06) * (1 if a == a0 + 0.12 else -1), zz + 0.12, 0.34, 0.22, out=0.03)
                    zz += 0.25
                    k += 1


def _windows(mesh, rnd, x0, y0, x1, y1, base_z, storeys, door_face, door_at, shutters, all_faces=False, step=1.3):
    faces = [("y", y0, -1, x0, x1), ("x", x1, 1, y0, y1)] + ([("y", y1, 1, x0, x1), ("x", x0, -1, y0, y1)] if all_faces else [])
    for axis, at, sgn, a0, a1 in faces:
        span = a1 - a0
        n = max(1, int(span / step))
        for st in range(storeys):
            zc = base_z + st * STOREY + 1.35
            for k in range(n):
                a = a0 + span * (k + 0.5) / n
                if st == 0 and axis == door_face and at == (y0 if axis == "y" else x1) and abs(a - door_at) < 0.75:
                    continue
                def put(m, along, z, sa, sz, out, depth=0.08):
                    if axis == "y":
                        mesh.box(m, V3((along, at + sgn * out, z)), (sa, depth, sz))
                    else:
                        mesh.box(m, V3((at + sgn * out, along, z)), (depth, sa, sz))
                put("glass", a, zc, 0.46, 0.6, 0.04)
                put("timber", a, zc - 0.34, 0.62, 0.08, 0.08)
                put("timber", a, zc + 0.34, 0.62, 0.08, 0.08)
                put("timber", a, zc, 0.06, 0.6, 0.07)
                if shutters:
                    for sd in (-1, 1):
                        put(shutters, a + sd * 0.4, zc, 0.16, 0.66, 0.08)


def build(spec, origin):
    """spec: w, d (tiles), storeys, walls, roof, style, extras... origin: footprint corner."""
    rnd = C.rng(spec.get("seed", 1))
    mesh = Mesh()
    ox, oy = origin
    w, d = spec["w"], spec["d"]
    x0, y0, x1, y1 = ox, oy, ox + w, oy + d
    storeys = spec.get("storeys", 1)
    walls = spec.get("walls", "timber")
    roof = spec.get("roof", "red")
    style = spec.get("style", "gable")
    jetty = spec.get("jetty", False) and storeys > 1
    # Footing.
    mesh.box("stone", V3(((x0 + x1) / 2, (y0 + y1) / 2, FOOT / 2)), (w + 0.12, d + 0.12, FOOT))
    top = FOOT + storeys * STOREY
    if jetty:
        g = 0.3
        _walls(mesh, rnd, walls, x0, y0, x1, y1, FOOT, FOOT + STOREY, [])
        mesh.box("timber", V3(((x0 + x1) / 2, (y0 + y1) / 2, FOOT + STOREY + 0.06)), (w + 2 * g, d + 2 * g, 0.14))
        for k in range(int(w / 0.5) + 1):
            mesh.box("timber", V3((x0 + k * 0.5, y0 - g / 2, FOOT + STOREY - 0.08)), (0.12, g + 0.1, 0.12))
        _walls(mesh, rnd, walls, x0 - g, y0 - g, x1 + g, y1 + g, FOOT + STOREY + 0.12, top, [])
        rx0, ry0, rx1, ry1 = x0 - g, y0 - g, x1 + g, y1 + g
    else:
        lines = [FOOT + STOREY * k for k in range(1, storeys)]
        _walls(mesh, rnd, walls, x0, y0, x1, y1, FOOT, top, lines)
        rx0, ry0, rx1, ry1 = x0, y0, x1, y1
    door_face = spec.get("door", "y")
    door_at = (x0 + x1) / 2 if door_face == "y" else (y0 + y1) / 2
    door_at += spec.get("door_off", 0.0)
    dw = spec.get("door_w", 0.9)
    if door_face == "y":
        mesh.box("door", V3((door_at, y0 - 0.05, FOOT + 1.0)), (dw, 0.1, 2.0))
        mesh.box("timber", V3((door_at, y0 - 0.08, FOOT + 2.06)), (dw + 0.2, 0.14, 0.14))
        mesh.box("stone", V3((door_at, y0 - 0.3, 0.08)), (dw + 0.3, 0.5, 0.16))
    elif door_face == "x":
        mesh.box("door", V3((x1 + 0.05, door_at, FOOT + 1.0)), (0.1, dw, 2.0))
        mesh.box("timber", V3((x1 + 0.08, door_at, FOOT + 2.06)), (0.14, dw + 0.2, 0.14))
        mesh.box("stone", V3((x1 + 0.3, door_at, 0.08)), (0.5, dw + 0.3, 0.16))
    _windows(mesh, rnd, rx0, ry0, rx1, ry1, FOOT, storeys, door_face, door_at, spec.get("shutters"), spec.get("all_faces", False), spec.get("win_step", 1.3))
    rise = spec.get("rise", 0.75) * min(rx1 - rx0, ry1 - ry0) / 2 * 1.6
    cx, cy = (rx0 + rx1) / 2, (ry0 + ry1) / 2
    if style == "flat":
        mesh.box("stone", V3((cx, cy, top + 0.05)), (rx1 - rx0 + 0.1, ry1 - ry0 + 0.1, 0.1))
        for k in range(int((rx1 - rx0) / 0.5) + 1):
            for yy in (ry0, ry1):
                mesh.box("stone_l", V3((rx0 + k * 0.5, yy, top + 0.3)), (0.28, 0.24, 0.4))
        for k in range(int((ry1 - ry0) / 0.5) + 1):
            for xx in (rx0, rx1):
                mesh.box("stone_l", V3((xx, ry0 + k * 0.5, top + 0.3)), (0.24, 0.28, 0.4))
    else:
        _roof(mesh, rnd, roof, "hip" if style == "hip" else "gable", cx, cy, rx1 - rx0, ry1 - ry0, top, rise)
        if style == "cross":
            # A front gable over the door, its ridge running toward the viewer.
            if door_face == "y":
                fw = min(2.4, w * 0.45)
                _roof(mesh, rnd, roof, "gable", door_at, ry0 + 0.2, fw, 1.6, top, rise * 0.8, over=0.25)
                _walls(mesh, rnd, walls, door_at - fw / 2, ry0 - 0.6, door_at + fw / 2, ry0 + 0.9, top - 0.6, top, [])
            else:
                fw = min(2.4, d * 0.45)
                _roof(mesh, rnd, roof, "gable", rx1 - 0.2, door_at, 1.6, fw, top, rise * 0.8, over=0.25)
                _walls(mesh, rnd, walls, rx1 - 0.9, door_at - fw / 2, rx1 + 0.6, door_at + fw / 2, top - 0.6, top, [])
    for ch in spec.get("chimneys", []):
        px, py = x0 + ch[0] * w, y0 + ch[1] * d
        mesh.box("stone", V3((px, py, top + rise * 0.55)), (0.5, 0.5, rise * 1.1 + 0.8))
        mesh.box("stone_l", V3((px, py, top + rise * 1.1 + 0.42)), (0.62, 0.62, 0.12))
    if spec.get("awning"):
        cloth = spec["awning"]
        aw = min(3.0, (w if door_face == "y" else d) - 0.6)
        for k in range(int(aw / 0.25)):
            m = f"cloth_{cloth}" if k % 2 == 0 else "cloth_w"
            a = door_at - aw / 2 + 0.125 + k * 0.25
            if door_face == "y":
                mesh.box(m, V3((a, y0 - 0.45, FOOT + 2.4)), (0.25, 0.95, 0.04), (V3((1, 0, 0)), V3((0, 1, 0.45)).normalized(), V3((0, -0.45, 1)).normalized()))
            else:
                mesh.box(m, V3((x1 + 0.45, a, FOOT + 2.4)), (0.95, 0.25, 0.04), (V3((1, 0, -0.45)).normalized(), V3((0, 1, 0)), V3((0.45, 0, 1)).normalized()))
    if spec.get("sign"):
        sx, sy = (door_at + 0.9, y0 - 0.5) if door_face == "y" else (x1 + 0.5, door_at - 0.9)
        mesh.box("timber", V3((sx, (sy + y0) / 2 if door_face == "y" else sy, FOOT + 2.6)), (0.08, 0.6, 0.08) if door_face == "y" else (0.6, 0.08, 0.08))
        mesh.box("wood", V3((sx, sy, FOOT + 2.2)), (0.6, 0.06, 0.45) if door_face == "y" else (0.06, 0.6, 0.45))
    if spec.get("tower"):
        tx, ty = spec["tower"]
        tx, ty = x0 + tx * w, y0 + ty * d
        th = top + 2.2
        cyl = C.cylinder(0.85, th, (tx, ty, th / 2), verts=24)
        C.assign(cyl, mat("stone"))
        cone = C.cone(1.05, 0.0, 2.4, (tx, ty, th + 1.2), verts=24)
        C.assign(cone, mat(f"{'slate' if roof != 'thatch' else 'red'}1"))
        for k in range(3):
            a = -math.pi / 4 + k * 0.6
            mesh.box("glass", V3((tx + math.cos(a) * 0.86, ty + math.sin(a) * 0.86, top + 0.8)), (0.12, 0.12, 0.6))
    return mesh.finish(spec.get("name", "bld"))
