"""Parametric voxel fish generator + mock-up sheet (approval round, tier 1).

Run:  blender -b --python tools/blender/fish_voxel.py -- <out dir> [--samples=12] [--only=a,b]
Writes <out>/parts/<fish>_96.png and _192.png (side view, light from the upper left) and
<out>/mockup_sheet.png (row 1 = 96 px icons, row 2 = 2x, needs Pillow in the system python
or falls back to numpy in Blender).

A fish is a dict (see FISH below). Grid: x along the body (head to the right), z up, y toward
the camera is negative. Everything is made of unit voxels; only exposed faces are meshed.
"""
import math
import os
import sys
import time

import bpy
import mathutils

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def hexl(h):
    return C.hex_rgb(h) + (1.0,)


def interp(pts, t):
    """Cosine interpolation through (t, value) control points."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if t <= b:
            u = (t - a) / (b - a) if b > a else 0
            u = (1 - math.cos(u * math.pi)) / 2
            return va + (vb - va) * u
    return pts[-1][1]


def hash3(a, b, c=0):
    n = (a * 73856093) ^ (b * 19349663) ^ (c * 83492791)
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def build_voxels(f):
    """Return {(x, y, z): '#hex'}. Head is at +x; i counts from the head (0) to the tail."""
    L = f["L"]
    hp, wp = f["h"], f["w"]  # half-height / half-width profiles over t = 0 (head) .. 1 (tail)
    H, W = f["H"], f["W"]
    wave = f.get("wave")  # (amplitude, period) centre-line sway, for eels
    flat = f.get("flat", False)
    back, side, belly = f["back"], f["side"], f["belly"]
    fin = f["fin"]
    vox = {}
    cen = {}
    for i in range(L):
        t = i / (L - 1)
        x = L - 1 - i
        c = round(wave[0] * math.sin(i * 2 * math.pi / wave[1])) if wave else 0
        cen[i] = c
        h = interp(hp, t) * H
        w = interp(wp, t) * W
        if h < 0.35:
            continue
        for z in range(int(-h - 1) + c, int(h + 1) + c + 1):
            dz = z - c
            for y in range(-int(w + 1), int(w + 1) + 1):
                if (dz / (h + 0.5)) ** 2 + (y / (w + 0.5)) ** 2 > 1.0:
                    continue
                fz = dz / (h + 0.5)  # -1 belly .. +1 back
                if flat:
                    # seen from above: fz is across the body, use the mottled upper side only
                    col = side
                    if abs(fz) > 0.85:
                        col = back
                else:
                    col = back if fz > f.get("back_cut", 0.35) else (belly if fz < -f.get("belly_cut", 0.3) else side)
                    # soft blend zone one voxel wide
                    if abs(fz - f.get("back_cut", 0.35)) < 0.09 and f.get("blend", True):
                        col = side if hash3(x, z) < 0.5 else back
                vox[(x, y, z)] = col
    # --- patterns on the visible side (y = most negative filled)
    def side_y(x, z):
        ys = [k[1] for k in vox if k[0] == x and k[2] == z]
        return min(ys) if ys else None

    for pat in f.get("patterns", []):
        kind = pat[0]
        col = pat[1]
        for (x, y, z) in list(vox):
            i = L - 1 - x
            if y > -1 and not flat:
                pass
            dz = z - cen.get(i, 0)
            h = interp(hp, i / (L - 1)) * H + 0.5
            fz = dz / h
            if kind == "stripes":  # oblique stripes: period, width, fz_min, fz_max, slope, i0, i1
                _, _, per, wd, z0, z1, slope, i0, i1 = pat
                if z0 <= fz <= z1 and i0 <= i / L <= i1 and ((i + slope * dz) % per) < wd:
                    vox[(x, y, z)] = col
            elif kind == "bars":  # vertical bars through the side colour
                _, _, per, wd, i0, i1 = pat
                if i0 <= i / L <= i1 and i % per < wd and -0.8 < fz < 0.7:
                    vox[(x, y, z)] = col
            elif kind == "band":  # horizontal stripe at fz in [a, b]
                _, _, a, b, i0, i1 = pat
                if a <= fz <= b and i0 <= i / L <= i1:
                    vox[(x, y, z)] = col
            elif kind == "spots":  # random sparse spots: density, fz range, i range
                _, _, dens, z0, z1, i0, i1 = pat
                if z0 <= fz <= z1 and i0 <= i / L <= i1 and hash3(x // 2 * 3 + 1, z // 2 * 5 + 2, 7) < dens:
                    vox[(x, y, z)] = col
            elif kind == "scales":  # diamond lattice
                _, _, dens, z0, z1 = pat
                if z0 <= fz <= z1 and (x + z) % 3 == 0 and (x - z) % 3 != 1 and hash3(x, z, 3) < dens:
                    vox[(x, y, z)] = col
            elif kind == "dots":  # explicit (i frac, fz) dots, each a 2x2
                _, _, pts = pat
                for (pi, pz) in pts:
                    if abs(i - pi * L) < 1.0 and abs(fz - pz) < 0.2:
                        vox[(x, y, z)] = col
    # --- noise on all colours (grain, same hue)
    out = {}
    for k, col in vox.items():
        out[k] = shade(col, 0.07 * (hash3(*k) - 0.5) * 2 + f.get("light_top", 0.0) * 0)
    vox = out
    # --- fins (single-voxel thick unless noted), coloured with fin colour(s)
    for fn in f.get("fins", []):
        kind = fn[0]
        if kind in ("dorsal", "anal"):  # (kind, i0, i1, height, shape)
            _, a, b, fh, shape = fn[:5]
            fcol = fn[5] if len(fn) > 5 else fin
            up = 1 if kind == "dorsal" else -1
            for i in range(int(a * L), int(b * L)):
                t = i / (L - 1)
                x = L - 1 - i
                c = cen.get(i, 0)
                h = interp(hp, t) * H
                u = max(0.0, min(1.0, (i - a * L) / max(1, (b - a) * L)))
                if shape == "tri":
                    hh = fh * (1 - u)
                elif shape == "tri_rev":
                    hh = fh * u
                elif shape == "sail":
                    hh = fh * (0.55 + 0.45 * math.sin(min(1, u * 1.15) * math.pi * 0.5)) * (1 - 0.35 * max(0, u - 0.8) / 0.2)
                elif shape == "low":
                    hh = fh
                else:  # "hump": rises then falls
                    hh = fh * math.sin(u * math.pi) ** 0.7
                for j in range(int(round(hh))):
                    z = c + up * (int(h + 0.5) + j)
                    if (x, 0, z) not in vox:
                        vox[(x, 0, z)] = shade(fcol, 0.1 * (hash3(x, z, 9) - 0.5))
        elif kind == "finlets":  # (kind, i0, i1, count, colour): little triangles above/below
            _, a, b, n, fcol = fn
            for k in range(n):
                i = int((a + (b - a) * k / max(1, n - 1)) * L)
                x = L - 1 - i
                h = interp(hp, i / (L - 1)) * H
                for sgn in (1, -1):
                    vox[(x, 0, sgn * (int(h + 0.5) + 0))] = fcol
                    vox[(x, 0, sgn * (int(h + 0.5) + 1))] = fcol
        elif kind == "tail":  # (kind, length, spread, base, fork)
            _, tl, sp, base, fork = fn[:5]
            fcol = fn[5] if len(fn) > 5 else fin
            c0 = cen.get(L - 1, 0)
            for j in range(tl):
                half = base + (sp - base) * (j / max(1, tl - 1)) ** 0.9
                for dz in range(-int(half), int(half) + 1):
                    if abs(dz) < half * fork * (j / tl) ** 1.5 - 0.5:
                        continue
                    if flat is False and "tail_tilt" in f:
                        pass
                    vox[(-1 - j, 0, c0 + dz)] = shade(fcol, 0.1 * (hash3(j, dz, 4) - 0.5))
        elif kind == "pect":  # (kind, i, length, height) fin on the near side
            _, pi, pl, ph = fn[:4]
            fcol = fn[4] if len(fn) > 4 else fin
            i0 = int(pi * L)
            c = cen.get(i0, 0)
            for j in range(pl):
                for dz in range(int(round(ph * (1 - j / pl)))):
                    x = L - 1 - (i0 + j)
                    z = c + int(fn[5] if len(fn) > 5 else -1) - dz
                    ys = [k[1] for k in vox if k[0] == x and k[2] == z and k[1] <= 0]
                    yy = (min(ys) - 1) if ys else -1
                    vox[(x, yy, z)] = fcol
        elif kind == "bill":  # (kind, length, dz, thick, colour)
            _, bl, bz, th, bc = fn
            c = cen.get(0, 0)
            for j in range(bl):
                for t_ in range(th):
                    for yy in range(th):
                        vox[(L + j, yy - th // 2, c + bz + t_)] = bc
        elif kind == "whiskers":  # (kind, count, length, colour)
            _, n, wl, wc = fn
            for k in range(n):
                zz = -1 - k
                for j in range(wl):
                    vox[(L + j, -2 - k % 2, zz - j // 2)] = wc
        elif kind == "fringe":  # flatfish: ring of fin voxels round the outline, y = 0
            xy = {(k[0], k[2]) for k in vox if k[1] == 0}
            for (x, z) in list(xy):
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    p = (x + dx, z + dz)
                    if p not in xy and L - 1 - (x + dx) > 4:
                        vox[(p[0], 0, p[1])] = shade(fn[1], 0.1 * (hash3(*p) - 0.5))
        elif kind == "ridge":  # sturgeon scutes: bumps along a row at fz
            _, rz, col = fn
            for i in range(int(0.2 * L), int(0.95 * L), 3):
                x = L - 1 - i
                zz = [k[2] for k in vox if k[0] == x and k[1] == -1]
                if zz:
                    z = int(rz * max(zz)) if rz > 0 else int(rz * -min(zz))
                    ys = [k[1] for k in vox if k[0] == x and k[2] == z]
                    if ys:
                        vox[(x, min(ys) - 1, z)] = col
    # --- eye(s)
    ex = f.get("eye", (0.12, 0.25, 2, "#f2c14a"))  # i frac, fz, size, ring colour
    i = int(ex[0] * L)
    h = interp(hp, ex[0]) * H
    c = cen.get(i, 0)
    ze = c + int(round(ex[1] * h))
    for dx in range(ex[2]):
        for dz in range(ex[2]):
            x = L - 1 - i - dx
            z = ze + dz
            ys = [k[1] for k in vox if k[0] == x and k[2] == z]
            if ys:
                y0 = min(ys)
                core = ex[2] == 1 or (dx == 0 and dz == 0)
                vox[(x, y0, z)] = hexl_str("#0a0a0a") if core else ex[3]
                if flat and f.get("eye2"):
                    vox[(x, y0, z + f["eye2"])] = hexl_str("#0a0a0a") if core else ex[3]
    if flat:  # lie on the ground, eyes up: (x, y, z) -> (x, z, -y)
        vox = {(k[0], k[2], -k[1]): c for k, c in vox.items()}
    return upsample(vox, f.get("up", 2))


def upsample(vox, k):
    """Split every voxel into k^3 finer ones with their own colour grain (A 2.0 density)."""
    out = {}
    for (x, y, z), col in vox.items():
        for a in range(k):
            for b in range(k):
                for c in range(k):
                    key = (x * k + a, y * k + b, z * k + c)
                    out[key] = shade(col, 0.11 * (hash3(*key) - 0.5) * 2)
    return out


def hexl_str(h):
    return h


def shade(col, amt):
    if isinstance(col, tuple):
        return col
    h = col.lstrip("#")
    r, g, b = [int(h[k:k + 2], 16) for k in (0, 2, 4)]
    m = 1.0 + amt
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * m))) for v in (r, g, b))


def voxels_to_mesh(vox, name="fish"):
    verts, vid, faces, colors = [], {}, [], []
    dirs = [((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),
            ((-1, 0, 0), [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)]),
            ((0, 1, 0), [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)]),
            ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
            ((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),
            ((0, 0, -1), [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)])]
    for (x, y, z), col in vox.items():
        lin = hexl(col)
        for d, quad in dirs:
            if (x + d[0], y + d[1], z + d[2]) in vox:
                continue
            idx = []
            for q in quad:
                p = (x + q[0], y + q[1], z + q[2])
                if p not in vid:
                    vid[p] = len(verts)
                    verts.append(p)
                idx.append(vid[p])
            faces.append(tuple(idx))
            colors.extend([lin] * 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ca = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    ca.data.foreach_set("color", [v for c in colors for v in c])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bv = ob.modifiers.new("soft", "BEVEL")  # soft cube edges
    bv.width = 0.16
    bv.segments = 2
    bv.limit_method = "ANGLE"
    m = bpy.data.materials.new("fishmat")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    att = nt.nodes.new("ShaderNodeVertexColor")
    att.layer_name = "col"
    nt.links.new(att.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    if FISH.get(name, {}).get("flat"):  # no sheen on the big flat top (it washed out)
        bsdf.inputs["Roughness"].default_value = 0.9
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    ob.data.materials.append(m)
    return ob


def setup_render(res, samples):
    scene = C.reset()
    scene.cycles.samples = samples
    scene.render.resolution_x = scene.render.resolution_y = res
    return scene


def render_fish(f, vox, res, samples, path, yaw=0.0, span=None):
    """Isometric 3/4 view (30 deg elevation, 45 deg turned like the game camera), tight fit."""
    scene = setup_render(res, samples)
    ob = voxels_to_mesh(vox, f["name"])
    xs = [k[0] for k in vox]; ys = [k[1] for k in vox]; zs = [k[2] for k in vox]
    c0 = mathutils.Vector(((min(xs) + max(xs) + 1) / 2, (min(ys) + max(ys) + 1) / 2, (min(zs) + max(zs) + 1) / 2))
    ob.location = -c0
    ob.rotation_euler = (0, 0, math.radians(yaw))
    # rotate about the centre: parent-free trick, offset after rotation
    ob.location = mathutils.Matrix.Rotation(math.radians(yaw), 3, "Z") @ (-c0)
    rot = mathutils.Euler((math.pi / 2 - C.ELEVATION, 0.0, math.radians(45.0)), "XYZ")
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.clip_start, cd.clip_end = 1, 400
    cam = bpy.data.objects.new("Cam", cd)
    cam.rotation_euler = rot
    cam.location = rot.to_matrix() @ mathutils.Vector((0, 0, 150))
    scene.collection.objects.link(cam)
    scene.camera = cam
    # tight fit in screen space
    m = rot.to_matrix()
    right, up = m @ mathutils.Vector((1, 0, 0)), m @ mathutils.Vector((0, 1, 0))
    R = mathutils.Matrix.Rotation(math.radians(yaw), 3, "Z")
    pts = [R @ (mathutils.Vector((x, y, z)) - c0) for x in (min(xs), max(xs) + 1) for y in (min(ys), max(ys) + 1) for z in (min(zs), max(zs) + 1)]
    u = [p.dot(right) for p in pts]; v = [p.dot(up) for p in pts]
    cd.ortho_scale = (span if span else max(max(u) - min(u), max(v) - min(v))) * 1.1 + 2
    cd.shift_x = ((max(u) + min(u)) / 2) / cd.ortho_scale
    cd.shift_y = ((max(v) + min(v)) / 2) / cd.ortho_scale
    C.lights(strength=3.4)
    C.render(path)


def fit_span(vox, yaws):
    xs = [k[0] for k in vox]; ys = [k[1] for k in vox]; zs = [k[2] for k in vox]
    c0 = mathutils.Vector(((min(xs) + max(xs) + 1) / 2, (min(ys) + max(ys) + 1) / 2, (min(zs) + max(zs) + 1) / 2))
    rot = mathutils.Euler((math.pi / 2 - C.ELEVATION, 0.0, math.radians(45.0)), "XYZ").to_matrix()
    right, up = rot @ mathutils.Vector((1, 0, 0)), rot @ mathutils.Vector((0, 1, 0))
    best = 0
    for yaw in yaws:
        R = mathutils.Matrix.Rotation(math.radians(yaw), 3, "Z")
        pts = [R @ (mathutils.Vector((x, y, z)) - c0) for x in (min(xs), max(xs) + 1) for y in (min(ys), max(ys) + 1) for z in (min(zs), max(zs) + 1)]
        u = [p.dot(right) for p in pts]; v = [p.dot(up) for p in pts]
        best = max(best, max(u) - min(u), max(v) - min(v))
    return best


# ---------------------------------------------------------------------------------------
# Species. h/w = half-height / half-width profile vs t (0 head .. 1 tail), scaled by H/W voxels.
FISH = {
    "mackerel": dict(
        name="mackerel", L=44, H=5.5, W=4.2,
        h=[(0, .25), (.08, .6), (.3, 1), (.6, .8), (.85, .35), (1, .22)],
        w=[(0, .4), (.12, .85), (.35, 1), (.8, .45), (1, .2)],
        back="#2f6f8a", side="#7fb0b8", belly="#e4eef0", fin="#3b6a82", back_cut=0.2, belly_cut=0.35,
        patterns=[("stripes", "#14262e", 5, 1, 0.15, 1.0, 1.0, 0.1, 0.85)],
        fins=[("dorsal", 0.3, 0.45, 3, "tri"), ("dorsal", 0.62, 0.7, 2, "tri"), ("anal", 0.62, 0.72, 2, "tri"),
              ("finlets", 0.76, 0.9, 4, "#4f7f92"), ("tail", 7, 7, 1.5, 0.5), ("pect", 0.22, 4, 3)],
        eye=(0.1, 0.2, 2, "#dfe8e8")),
    "halibut": dict(
        name="halibut", L=36, H=11, W=1.9, flat=True, eye2=3,
        h=[(0, .35), (.1, .8), (.4, 1), (.75, .85), (1, .25)],
        w=[(0, 1), (1, 1)],
        back="#3f3e2a", side="#5f5839", belly="#e8e4d4", fin="#4a472f",
        patterns=[("spots", "#332f20", 0.28, -0.8, 0.8, 0.1, 1.0), ("spots", "#7d7650", 0.14, -0.8, 0.8, 0.1, 1.0)],
        fins=[("fringe", "#4a472f"), ("tail", 6, 5, 3, 0.0, "#4a472f")],
        eye=(0.08, 0.1, 2, "#e6d27a")),
    "eel": dict(
        name="eel", L=70, H=3.8, W=3.6, wave=(7, 52),
        h=[(0, .6), (.05, .9), (.3, 1), (.8, .85), (1, .3)],
        w=[(0, .6), (.1, 1), (1, .5)],
        back="#3b4a22", side="#5a6a30", belly="#d9c15a", fin="#2c3a1a", back_cut=0.25, belly_cut=0.15,
        fins=[("dorsal", 0.14, 0.99, 2, "low"), ("anal", 0.35, 0.99, 2, "low"), ("tail", 4, 2, 1.0, 0.0, "#2c3a1a"),
              ("pect", 0.1, 3, 2, "#4a5a28")],
        eye=(0.03, 0.35, 1, "#d6c85a")),
    "tuna": dict(
        name="tuna", L=52, H=9, W=7.5,
        h=[(0, .22), (.1, .65), (.35, 1), (.65, .8), (.9, .25), (1, .15)],
        w=[(0, .3), (.12, .8), (.4, 1), (.8, .4), (1, .15)],
        back="#173f6e", side="#5f87a8", belly="#e3ebf0", fin="#1c4372", back_cut=0.15, belly_cut=0.3,
        patterns=[("band", "#c9d6df", -0.18, -0.08, 0.15, 0.85)],
        fins=[("dorsal", 0.28, 0.42, 5, "tri"), ("dorsal", 0.5, 0.58, 3, "tri"), ("anal", 0.5, 0.58, 3, "tri", "#c6cbb4"),
              ("finlets", 0.62, 0.82, 6, "#f0d03a"), ("tail", 10, 11, 1.2, 0.55, "#1c4372"), ("pect", 0.28, 7, 5, "#1c4372")],
        eye=(0.1, 0.2, 3, "#d6d9d0")),
    "koi_golden": dict(
        name="koi_golden", L=44, H=7, W=6,
        h=[(0, .3), (.08, .7), (.3, 1), (.7, .85), (1, .3)],
        w=[(0, .35), (.12, .85), (.4, 1), (.8, .5), (1, .2)],
        back="#e8a21a", side="#f4bd30", belly="#fbe69a", fin="#ffd860", back_cut=0.1, belly_cut=0.5,
        patterns=[("scales", "#ffe48a", 0.9, -0.2, 0.9)],
        fins=[("dorsal", 0.3, 0.62, 5, "hump", "#ffd24a"), ("anal", 0.65, 0.75, 4, "tri", "#ffe27a"),
              ("tail", 12, 12, 2.5, 0.35, "#ffe27a"), ("pect", 0.25, 8, 6, "#ffe27a")],
        eye=(0.1, 0.2, 2, "#fff1b0")),
    "sailfish": dict(
        name="sailfish", L=56, H=5.8, W=4.4,
        h=[(0, .2), (.08, .6), (.3, 1), (.7, .7), (.9, .3), (1, .2)],
        w=[(0, .3), (.12, .8), (.35, 1), (.8, .4), (1, .15)],
        back="#1a3f8a", side="#4a78b8", belly="#e8eef4", fin="#1f3f8a", back_cut=0.1, belly_cut=0.3,
        patterns=[("bars", "#7fa6d6", 6, 1, 0.3, 0.9)],
        fins=[("dorsal", 0.14, 0.62, 13, "sail", "#1e3a9c"), ("dorsal", 0.7, 0.76, 2, "tri"), ("anal", 0.68, 0.76, 3, "tri"),
              ("tail", 9, 10, 1.2, 0.6, "#1f3f8a"), ("bill", 20, -1, 2, "#6c7c96"), ("pect", 0.27, 6, 4, "#1f3f8a")],
        eye=(0.09, 0.25, 2, "#e8e8e0")),
}
# sail spots (dark dots) are added in post: see sail_spots()
ORDER = ["mackerel", "halibut", "eel", "tuna", "koi_golden", "sailfish"]


def _sp(name, L, H, W, h, w, back, side, belly, fin, fins, eye, **kw):
    d = dict(name=name, L=L, H=H, W=W, h=h, w=w, back=back, side=side, belly=belly, fin=fin, fins=fins, eye=eye)
    d.update(kw)
    FISH[name] = d


_T = [(0, .25), (.1, .65), (.35, 1), (.7, .75), (.9, .3), (1, .2)]
_TW = [(0, .35), (.12, .8), (.4, 1), (.8, .4), (1, .18)]
_DEEP = [(0, .3), (.1, .75), (.38, 1), (.7, .8), (.9, .3), (1, .2)]
_SLIM = [(0, .3), (.1, .7), (.35, 1), (.75, .6), (1, .25)]
_LONG = [(0, .5), (.08, .9), (.4, 1), (.85, .8), (1, .3)]
# ocean
_sp("sardine", 34, 3.6, 2.8, _SLIM, _TW, "#2f7a78", "#a9c4cc", "#eef3f4", "#4a7f86",
    [("dorsal", 0.38, 0.5, 2, "tri"), ("anal", 0.62, 0.7, 1, "tri"), ("tail", 5, 4.5, 1.2, 0.55), ("pect", 0.25, 3, 2)],
    (0.09, 0.2, 2, "#e8eee8"), back_cut=0.25, belly_cut=0.3,
    patterns=[("dots", "#1e2e3a", [(0.3, 0.15), (0.4, 0.15), (0.5, 0.12)])])
_sp("red_snapper", 40, 8, 4.6, _DEEP, _TW, "#c0322e", "#df5a52", "#f3b8ae", "#c2332f",
    [("dorsal", 0.28, 0.72, 4, "hump"), ("anal", 0.65, 0.78, 3, "tri"), ("tail", 6, 8, 2, 0.15), ("pect", 0.25, 5, 4, "#d9453d")],
    (0.1, 0.25, 2, "#e03030"), back_cut=0.1, belly_cut=0.4)
_sp("lingcod", 52, 6, 5, _LONG, _TW, "#5d5a38", "#7c7a4a", "#cdc9a8", "#6b6a40",
    [("dorsal", 0.25, 0.7, 3, "low"), ("dorsal", 0.72, 0.9, 2, "low"), ("anal", 0.65, 0.9, 2, "low"), ("tail", 6, 6, 3, 0.0), ("pect", 0.2, 6, 4)],
    (0.1, 0.3, 2, "#e8d878"), back_cut=0.2, belly_cut=0.4,
    patterns=[("spots", "#c8c49a", 0.2, -0.5, 0.9, 0.1, 1.0), ("spots", "#3b3a22", 0.2, -0.3, 1.0, 0.1, 1.0)])
_sp("mahi_mahi", 52, 8, 4, [(0, .75), (.06, 1), (.25, .95), (.7, .6), (.9, .25), (1, .2)], _TW, "#1f9a7a", "#e2c43a", "#f2e9b4", "#2aa286",
    [("dorsal", 0.1, 0.8, 4, "low", "#27a888"), ("anal", 0.55, 0.85, 3, "tri", "#d6c04a"), ("tail", 8, 10, 2, 0.6, "#d9c040"), ("pect", 0.3, 5, 3, "#d6c04a")],
    (0.08, 0.35, 2, "#f4f0c0"), back_cut=0.35, belly_cut=0.3,
    patterns=[("spots", "#2d7f9a", 0.12, -0.2, 0.7, 0.2, 0.85)])
_sp("swordfish", 58, 6.8, 5.6, _T, _TW, "#3b2f4a", "#6a5f78", "#d9d4dc", "#2f2640",
    [("dorsal", 0.3, 0.42, 7, "tri"), ("dorsal", 0.75, 0.8, 2, "tri"), ("anal", 0.72, 0.78, 2, "tri"), ("tail", 9, 12, 1.2, 0.6, "#2f2640"),
     ("bill", 22, -1, 2, "#50505c"), ("pect", 0.3, 6, 3, "#2f2640")],
    (0.09, 0.2, 3, "#d8d8c8"), back_cut=0.2, belly_cut=0.3)
_sp("oarfish", 90, 4.5, 2.2, [(0, .7), (.05, 1), (.5, .9), (1, .35)], [(0, .6), (.1, 1), (1, .5)], "#aab4c0", "#cdd5de", "#eef1f4", "#d02828",
    [("dorsal", 0.04, 0.98, 4, "low", "#d02828"), ("dorsal", 0.0, 0.1, 9, "tri", "#e03030"), ("pect", 0.12, 5, 7, "#d02828", -4), ("tail", 3, 2, 1, 0.0, "#d02828")],
    (0.03, 0.35, 3, "#e8e8e8"), back_cut=0.3, belly_cut=0.3, wave=(3, 60),
    patterns=[("spots", "#4c5666", 0.12, -0.5, 0.8, 0.1, 1.0)])
# river / lake / oasis / marsh
_sp("perch", 36, 6.2, 3.6, _DEEP, _TW, "#4a6a24", "#9a9a3a", "#eee6a8", "#d6421e",
    [("dorsal", 0.22, 0.42, 4, "tri", "#4f6a2a"), ("dorsal", 0.46, 0.62, 3, "hump", "#6a7a30"), ("anal", 0.62, 0.75, 3, "tri", "#d6421e"),
     ("tail", 5, 6, 2, 0.3, "#d6421e"), ("pect", 0.24, 4, 3, "#d6421e", -2)],
    (0.09, 0.25, 2, "#e8b020"), back_cut=0.2, belly_cut=0.4,
    patterns=[("bars", "#1f2a14", 4, 1, 0.25, 0.8)])
_sp("trout", 44, 5, 3.6, _SLIM, _TW, "#5d6b34", "#9aa070", "#eef0e0", "#6b7340",
    [("dorsal", 0.35, 0.46, 3, "tri"), ("anal", 0.65, 0.75, 2, "tri"), ("tail", 6, 7, 2, 0.2), ("pect", 0.25, 4, 3, "#c8a890")],
    (0.09, 0.25, 2, "#e8e8d8"), back_cut=0.3, belly_cut=0.35,
    patterns=[("band", "#d9788a", -0.08, 0.2, 0.15, 0.9), ("spots", "#1a1a14", 0.2, 0.0, 1.0, 0.1, 1.0)])
_sp("salmon", 54, 6, 4.2, _SLIM, _TW, "#4a5c76", "#a8b6c4", "#f0f3f6", "#5a6a82",
    [("dorsal", 0.34, 0.46, 3, "tri"), ("dorsal", 0.8, 0.84, 1, "tri"), ("anal", 0.65, 0.76, 2, "tri"), ("tail", 7, 8, 2, 0.25), ("pect", 0.25, 5, 3)],
    (0.09, 0.25, 2, "#e8e8e0"), back_cut=0.3, belly_cut=0.35,
    patterns=[("spots", "#1a2230", 0.14, 0.15, 0.9, 0.1, 0.9)])
_sp("pike", 66, 4.6, 3.6, [(0, .3), (.1, .6), (.4, 1), (.8, .9), (1, .35)], [(0, .35), (.1, .8), (.45, 1), (1, .4)], "#3c5a22", "#6b8a3a", "#e6e2b0", "#58722e",
    [("dorsal", 0.68, 0.84, 4, "tri"), ("anal", 0.7, 0.84, 3, "tri"), ("tail", 6, 7, 2, 0.3), ("pect", 0.2, 4, 3, "#c87a30")],
    (0.07, 0.35, 2, "#e8d040"), back_cut=0.15, belly_cut=0.35,
    patterns=[("spots", "#d6d89a", 0.28, -0.3, 0.7, 0.12, 0.95)])
_sp("sturgeon", 80, 5.6, 4.8, [(0, .25), (.12, .7), (.4, 1), (.8, .7), (1, .3)], [(0, .3), (.15, .8), (.45, 1), (.8, .5), (1, .2)], "#4a4a3e", "#7a7664", "#e0dac8", "#5a5848",
    [("dorsal", 0.65, 0.76, 3, "tri"), ("anal", 0.7, 0.8, 2, "tri"), ("tail", 8, 9, 1.5, 0.15), ("tail", 4, 3, 0.5, 0.0), ("ridge", 0.9, "#b8b095"), ("ridge", 0.0, "#b8b095"), ("pect", 0.3, 6, 3),
     ("bill", 8, -2, 3, "#8a8672"), ("whiskers", 2, 3, "#c8c0a0")],
    (0.1, 0.35, 2, "#e0d8a0"), back_cut=0.2, belly_cut=0.4)
_sp("bluegill", 28, 8, 3.2, [(0, .3), (.12, .85), (.4, 1), (.75, .75), (1, .25)], [(0, .4), (.15, .9), (.4, 1), (.8, .45), (1, .2)], "#3a5a2a", "#6a8a40", "#f0a22c", "#4a6a30",
    [("dorsal", 0.25, 0.65, 4, "hump"), ("anal", 0.55, 0.75, 3, "tri"), ("tail", 4, 5, 2, 0.3), ("pect", 0.25, 4, 3, "#e8c860")],
    (0.12, 0.25, 2, "#e0a020"), back_cut=0.1, belly_cut=-0.1,
    patterns=[("bars", "#2c4020", 5, 1, 0.3, 0.8), ("dots", "#101010", [(0.2, 0.0)])])
_sp("largemouth_bass", 44, 6.5, 4.6, _DEEP, _TW, "#3a5a28", "#7c9a48", "#ece8c8", "#4d6a30",
    [("dorsal", 0.28, 0.45, 4, "tri"), ("dorsal", 0.5, 0.64, 3, "hump"), ("anal", 0.65, 0.76, 2, "tri"), ("tail", 6, 7, 2, 0.2), ("pect", 0.25, 4, 3)],
    (0.1, 0.3, 2, "#e8c030"), back_cut=0.3, belly_cut=0.35,
    patterns=[("band", "#1e2c18", -0.15, 0.1, 0.1, 0.95)])
_sp("walleye", 50, 5, 3.8, _SLIM, _TW, "#6a6a2a", "#b09a3c", "#efe9c8", "#7a7a38",
    [("dorsal", 0.3, 0.42, 4, "tri", "#6a6a2a"), ("dorsal", 0.5, 0.62, 3, "hump", "#7a7a38"), ("anal", 0.65, 0.76, 2, "tri"), ("tail", 6, 7, 2, 0.3), ("pect", 0.25, 4, 3)],
    (0.09, 0.3, 3, "#e8f0e0"), back_cut=0.25, belly_cut=0.35,
    patterns=[("spots", "#4a4a1e", 0.25, 0.1, 1.0, 0.15, 0.9)])
_sp("carp", 46, 8, 5.2, [(0, .3), (.1, .75), (.3, 1), (.7, .85), (.9, .35), (1, .25)], _TW, "#6b4a1a", "#b88a2c", "#e9d8a0", "#7a5a22",
    [("dorsal", 0.22, 0.65, 4, "low"), ("anal", 0.65, 0.76, 3, "tri"), ("tail", 7, 8, 2, 0.3, "#8a5a22"), ("pect", 0.24, 5, 3, "#a0702a"), ("whiskers", 2, 2, "#d8c070")],
    (0.1, 0.3, 2, "#e8d878"), back_cut=0.15, belly_cut=0.4, patterns=[("scales", "#d8b050", 0.9, -0.3, 0.9)])
_sp("tilapia", 40, 7, 4, _DEEP, _TW, "#6a7060", "#9ea890", "#e8c8c0", "#6a7a66",
    [("dorsal", 0.2, 0.7, 4, "low", "#6a7a66"), ("anal", 0.68, 0.8, 3, "tri"), ("tail", 6, 7, 2, 0.1, "#7a6a66"), ("pect", 0.25, 4, 3, "#d0a8a0")],
    (0.1, 0.3, 2, "#d04030"), back_cut=0.2, belly_cut=0.4,
    patterns=[("bars", "#4a5046", 5, 1, 0.25, 0.85)])
_sp("catfish", 56, 5, 5.6, [(0, .6), (.1, .8), (.3, 1), (.8, .7), (1, .3)], [(0, .9), (.1, 1), (.4, 1), (.8, .45), (1, .2)], "#3a3630", "#585248", "#c8c0a8", "#3a3630",
    [("dorsal", 0.28, 0.36, 3, "tri"), ("dorsal", 0.7, 0.78, 1, "tri"), ("anal", 0.5, 0.92, 2, "low"), ("tail", 6, 6, 2, 0.1), ("pect", 0.22, 4, 3), ("whiskers", 4, 6, "#2c2a26")],
    (0.12, 0.45, 1, "#e0e0d0"), back_cut=0.3, belly_cut=0.4)
_sp("barbel", 50, 4.8, 3.6, _SLIM, _TW, "#6a5a2a", "#a89040", "#f0e8b8", "#8a6a30",
    [("dorsal", 0.34, 0.46, 4, "tri"), ("anal", 0.66, 0.76, 2, "tri"), ("tail", 6, 7, 2, 0.3, "#8a6a30"), ("pect", 0.24, 4, 3, "#c0904a"), ("whiskers", 4, 3, "#d8c070")],
    (0.1, 0.3, 2, "#e8d070"), back_cut=0.25, belly_cut=0.35)
_sp("cichlid", 30, 7.4, 3.4, _DEEP, _TW, "#2a6ac0", "#3fa0d8", "#f2d030", "#f0c030",
    [("dorsal", 0.15, 0.78, 4, "low", "#2a6ac0"), ("anal", 0.6, 0.82, 3, "tri", "#f2d030"), ("tail", 5, 6, 2, 0.1, "#f0c030"), ("pect", 0.25, 4, 3, "#f2d030")],
    (0.1, 0.3, 2, "#e04820"), back_cut=0.2, belly_cut=0.2,
    patterns=[("bars", "#1c3f8a", 4, 1, 0.25, 0.85)])
_sp("golden_mahseer", 56, 8, 5.4, _DEEP, _TW, "#7a5a1c", "#e0b030", "#fbeaa0", "#d84a28",
    [("dorsal", 0.3, 0.46, 5, "tri", "#d84a28"), ("anal", 0.65, 0.76, 3, "tri", "#d84a28"), ("tail", 9, 10, 2, 0.45, "#d84a28"), ("pect", 0.25, 6, 4, "#d84a28"), ("whiskers", 2, 3, "#e8c860")],
    (0.1, 0.3, 2, "#fff0a0"), back_cut=0.15, belly_cut=0.4, patterns=[("scales", "#ffe070", 0.95, -0.3, 0.9)])
_sp("bullhead", 30, 4.4, 4.6, [(0, .6), (.12, .85), (.3, 1), (.8, .7), (1, .35)], [(0, .9), (.12, 1), (.4, 1), (.8, .45), (1, .2)], "#3a3022", "#5a4a2a", "#d6c47a", "#3a3022",
    [("dorsal", 0.28, 0.38, 3, "tri"), ("anal", 0.55, 0.9, 2, "low"), ("tail", 4, 5, 2, 0.0), ("pect", 0.22, 3, 3), ("whiskers", 4, 4, "#2c2418")],
    (0.12, 0.4, 1, "#d8d8c0"), back_cut=0.3, belly_cut=0.3)
_sp("crappie", 32, 8, 3, [(0, .3), (.12, .85), (.4, 1), (.75, .8), (1, .25)], [(0, .4), (.15, .9), (.4, 1), (.8, .45), (1, .2)], "#4a5a3a", "#aab69a", "#eef2e4", "#6a7a5a",
    [("dorsal", 0.3, 0.7, 5, "hump", "#6a7a5a"), ("anal", 0.55, 0.78, 4, "hump", "#7a8a6a"), ("tail", 4, 5, 2, 0.2), ("pect", 0.25, 4, 3)],
    (0.12, 0.25, 2, "#d8e0d0"), back_cut=0.2, belly_cut=0.4,
    patterns=[("spots", "#1e2a1a", 0.32, -0.4, 0.9, 0.2, 0.9)])
_sp("bowfin", 54, 5.4, 4.2, _LONG, _TW, "#4a5a22", "#6c7c34", "#cdd6a0", "#4a6a2a",
    [("dorsal", 0.22, 0.92, 4, "low", "#4a6a2a"), ("anal", 0.8, 0.9, 2, "tri"), ("tail", 4, 5, 2.5, 0.0, "#4a6a2a"), ("pect", 0.2, 4, 3, "#6a7a34")],
    (0.1, 0.35, 2, "#e0d060"), back_cut=0.2, belly_cut=0.4,
    patterns=[("spots", "#2a3a14", 0.3, -0.2, 1.0, 0.15, 0.95), ("dots", "#101810", [(0.92, 0.2)])])
_sp("alligator_gar", 78, 6, 5.4, [(0, .3), (.1, .7), (.35, 1), (.85, .85), (1, .35)], [(0, .6), (.12, .9), (.4, 1), (.85, .6), (1, .25)], "#4a4228", "#7a6a3a", "#d6cc9a", "#5a4a2a",
    [("dorsal", 0.74, 0.84, 3, "tri"), ("anal", 0.74, 0.84, 3, "tri"), ("tail", 6, 7, 2, 0.0, "#5a4a2a"), ("pect", 0.28, 4, 3), ("bill", 8, -2, 3, "#6a5e38")],
    (0.1, 0.4, 2, "#e8d070"), back_cut=0.15, belly_cut=0.4, patterns=[("scales", "#a89a58", 0.8, -0.3, 0.9)])

# item id -> generator spec
IDS = ["sardine", "mackerel", "red_snapper", "tuna", "sailfish", "lingcod", "halibut", "mahi_mahi", "swordfish", "oarfish",
       "perch", "trout", "salmon", "pike", "sturgeon", "bluegill", "largemouth_bass", "walleye", "carp", "golden_koi",
       "tilapia", "catfish", "barbel", "cichlid", "golden_mahseer", "bullhead", "crappie", "bowfin", "eel", "alligator_gar"]
SPEC = {i: i for i in IDS}
SPEC["golden_koi"] = "koi_golden"


def sail_spots(vox, f):
    for k in list(vox):
        if k[1] == 0 and k[2] > 14 and k[0] % 7 < 2 and k[2] % 7 < 2 and ((k[0] // 7 + k[2] // 7) % 2 == 0):
            vox[k] = "#0a1640"


def make(name):
    f = FISH[name]
    v = build_voxels(f)
    if name == "sailfish":
        sail_spots(v, f)
    if f.get("flat"):  # flat top faces catch the sun full on and wash out: darken the albedo
        v = {k: shade(c, 0.2) for k, c in v.items()}
    return f, v


def compose(out, names):
    parts = os.path.join(out, "parts")
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("Pillow missing in Blender python; sheet composed outside")
        return
    bg = (150, 160, 170, 255)
    n = len(names)
    w = n * 200 + 8
    sheet = Image.new("RGBA", (w, 96 + 192 + 50), bg)
    d = ImageDraw.Draw(sheet)
    for k, nm in enumerate(names):
        a = Image.open(os.path.join(parts, nm + "_96.png"))
        b = Image.open(os.path.join(parts, nm + "_192.png"))
        sheet.alpha_composite(a, (8 + k * 200 + 48, 20))
        sheet.alpha_composite(b, (8 + k * 200 + 4, 130))
        d.text((8 + k * 200 + 4, 4), nm, fill=(20, 20, 20, 255))
    sheet.save(os.path.join(out, "mockup_sheet.png"))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else "build/mockups/fish"
    samples = 12
    only = None
    for a in argv[1:]:
        if a.startswith("--samples="):
            samples = int(a.split("=")[1])
        if a.startswith("--only="):
            only = a.split("=")[1].split(",")
    os.makedirs(os.path.join(out, "parts"), exist_ok=True)
    names = only or ORDER
    t0 = time.time()
    if "--final" in argv:  # items: out = assets/rendered/items; 96 px icon + 256 px large, SE-facing, transparent
        os.makedirs(os.path.join(out, "fish_large"), exist_ok=True)
        for iid in (only or IDS):
            f, v = make(SPEC[iid])
            BASE = 200.0
            sp = fit_span(v, [BASE])
            render_fish(f, v, 96, samples, os.path.join(out, iid + ".png"), BASE, sp)
            render_fish(f, v, 256, samples, os.path.join(out, "fish_large", iid + ".png"), BASE, sp)
            print("saved", iid, len(v), "voxels", flush=True)
        print("Time render %.1fs" % (time.time() - t0))
        return
    for nm in names:
        f, v = make(nm)
        BASE = 200.0  # head toward the lower right of the screen
        for res in (96, 192):
            render_fish(f, v, res, samples, os.path.join(out, "parts", "%s_%d.png" % (nm, res)), BASE, fit_span(v, [BASE]))
        sp = fit_span(v, [BASE, BASE + 120, BASE + 240])
        for k in range(3):
            render_fish(f, v, 96, samples, os.path.join(out, "parts", "%s_t%d.png" % (nm, k)), BASE + 120 * k, sp)
        print("saved", nm, len(v), "voxels")
    print("Time render %.1fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
