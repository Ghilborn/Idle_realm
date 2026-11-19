"""Building kit pieces for the procedural cities (milestone 14.11), spec in docs/art/building_kit.md.

Pure geometry plus district material sets. Every piece is built from boxes and prisms in world
units (1 unit = one tile edge), then voxelized by the caller (voxelize.py, world=True). Walls
run along the grid axes only and are centred on tile edges. Imported by kit_mockup.py; later
tiers render each piece on its own.

Screen facts (common.camera): the lit wall faces -Y (screen lower left), the shaded one +X.
"""
import math
import os
import sys

import bpy

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

V_PX = C.PX_PER_UNIT * math.cos(C.ELEVATION)  # screen px per world unit of height (~39.2)


def pxh(px):
    """Screen pixels of height -> world units."""
    return px / V_PX


STOREY = pxh(84)  # floor to floor
DOOR_H = pxh(80)
DOOR_W = 0.56
WIN_SILL, WIN_TOP, WIN_W = pxh(34), pxh(66), 0.34
LEVEL = pxh(32)  # one terrain height level
WALL_T = 0.22
POST = 0.13  # timber post width
JETTY = 0.32  # upper storey overhang

# --- Materials ---------------------------------------------------------------------------

_cache = {}


def banded(name, colors, scale=7.0, band_axis="Z", bands=0.0, band_mix=0.45, seed=0.0):
    """Noise colour, optionally mixed with stripes along an axis (roof courses, planks)."""
    key = name
    if key in _cache:
        return _cache[key]
    mat, nt, bsdf = C._nodes(name)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (seed * 5.1, seed * 2.3, seed * 1.7)
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 5.0
    nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
    fac = nz.outputs["Fac"]
    if bands > 0:
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"
        wv.bands_direction = band_axis
        wv.wave_profile = "SAW"
        wv.inputs["Scale"].default_value = bands
        wv.inputs["Distortion"].default_value = 0.6
        nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "FLOAT"
        mix.inputs["Factor"].default_value = band_mix
        nt.links.new(fac, mix.inputs["A"])
        nt.links.new(wv.outputs["Fac"], mix.inputs["B"])
        fac = mix.outputs["Result"]
    ramp = C._ramp(nt, colors, fac)
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.15
    _cache[key] = mat
    return mat


def _r(lo, hi, mid=None):
    return [(0.0, lo), (0.5, mid or lo), (1.0, hi)] if mid else [(0.0, lo), (1.0, hi)]


# Five district sets. Keys: wall (infill / masonry), frame (timber), plinth, roof, door,
# trim (window frames, quoins), accent (shutters, banners), void (openings).
PALETTES = {
    "slum": dict(wall=("#5e4b36", "#8a7154", "#735e45"), frame=("#2a2119", "#4a3b2b"),
                 plinth=("#36322c", "#4f4a41"), roof=("#3e3420", "#76633c", "#5c4d30"),
                 door=("#57514a", "#7a7266"), trim=("#3a3128", "#54483a"),
                 accent=("#4a3a2a", "#6a5238"), roof_kind="thatch"),
    "common": dict(wall=("#a8987a", "#cdbf9e", "#bcad8c"), frame=("#1e1610", "#35271b"),
                   plinth=("#45413a", "#625c52"), roof=("#5a2618", "#8a4630", "#733823"),
                   door=("#36231a", "#583a24"), trim=("#2a1f16", "#3e2e20"),
                   accent=("#34412f", "#4c5b42"), roof_kind="tile"),
    "wealthy": dict(wall=("#a88a58", "#c9aa72", "#b99a64"), frame=("#2e1410", "#4a2219"),
                    plinth=("#7e6c50", "#a08c6c", "#8f7c5e"), roof=("#22262c", "#3e454e", "#30363e"),
                    door=("#24170f", "#3d281a"), trim=("#8f7c5e", "#ae9a78"),
                    accent=("#4a1814", "#6e241c"), roof_kind="slate"),
    "civic": dict(wall=("#7f7b71", "#a39e90", "#918c80"), frame=("#2a2620", "#3c362e"),
                  plinth=("#5e5a52", "#77726a"), roof=("#1d2126", "#363c45", "#2a2f36"),
                  door=("#2a1a10", "#46301e"), trim=("#b0aa9a", "#c6c0ae"),
                  accent=("#5a1612", "#7e221a"), roof_kind="slate"),
    "castle": dict(wall=("#2f2d2b", "#6e6a64", "#4c4a46"), frame=("#2a2620", "#3c362e"),
                   plinth=("#323130", "#4a4845"), roof=("#1c1f23", "#30353c"),
                   door=("#2c2016", "#46321f"), trim=("#55534f", "#706d67"),
                   accent=("#4a0f0d", "#701812"), roof_kind="slate"),
}


def mats(district):
    p = PALETTES[district]
    d = district
    roof_bands = {"thatch": 9.0, "tile": 22.0, "slate": 26.0}[p["roof_kind"]]
    return dict(
        wall=banded(f"{d}_wall", _r(*p["wall"][:2], p["wall"][2] if len(p["wall"]) > 2 else None),
                    scale=(16.0 if d == "castle" else 9.0),
                    bands=(14.0 if d in ("civic", "castle", "wealthy") else 0.0),
                    band_mix=(0.45 if d == "castle" else 0.25)),
        frame=banded(f"{d}_frame", _r(*p["frame"]), scale=14.0),
        plinth=banded(f"{d}_plinth", _r(*p["plinth"][:2]), scale=11.0, bands=16.0, band_mix=0.3),
        roof=banded(f"{d}_roof", _r(*p["roof"][:2], p["roof"][2] if len(p["roof"]) > 2 else None),
                    scale=12.0 if p["roof_kind"] == "thatch" else 6.0, bands=roof_bands,
                    band_mix=0.35 if p["roof_kind"] == "thatch" else 0.5),
        door=banded(f"{d}_door", _r(*p["door"]), scale=8.0, band_axis="X", bands=28.0, band_mix=0.5),
        trim=banded(f"{d}_trim", _r(*p["trim"]), scale=10.0),
        accent=banded(f"{d}_accent", _r(*p["accent"]), scale=10.0),
        void=C.flat_material(f"{d}_void", "#0c0a08", 1.0),
        iron=C.flat_material("iron", "#1c1a19", 0.6),
    )


# --- Geometry ------------------------------------------------------------------------------

def _mesh(name, verts, faces, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


_BOX_FACES = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]


def box(name, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    v = [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0),
         (x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)]
    return _mesh(name, v, _BOX_FACES, mat)


def hexa(name, v8, mat):
    """Box from 8 corners: bottom 4 then top 4, same order as box()."""
    return _mesh(name, v8, _BOX_FACES, mat)


def _ax(axis, u, n, z):
    """Wall-local (u along the wall, n across it) -> world xyz. axis 'x': wall runs along X."""
    return (u, n, z) if axis == "x" else (n, u, z)


def lbox(name, axis, u0, u1, n0, n1, z0, z1, mat):
    a = _ax(axis, u0, n0, z0)
    b = _ax(axis, u1, n1, z1)
    return box(name, a[0], a[1], a[2], b[0], b[1], b[2], mat)


def brace(name, axis, u0, z0, u1, z1, n0, n1, mat, w=POST * 0.8):
    """A diagonal timber strip in the wall plane (decoration on the face only)."""
    du, dz = u1 - u0, z1 - z0
    ln = math.hypot(du, dz)
    pu, pz = -dz / ln * w / 2, du / ln * w / 2
    q = [(u0 - pu, z0 - pz), (u0 + pu, z0 + pz), (u1 + pu, z1 + pz), (u1 - pu, z1 - pz)]
    v = [_ax(axis, u, n0, z) for u, z in q] + [_ax(axis, u, n1, z) for u, z in q]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return _mesh(name, v, faces, mat)


def wall(tag, axis, line, u0, u1, z0, h, m, out=-1, kind="plain", style="frame",
         open_shop=True, half_cut=False):
    """One wall run [u0,u1] on grid line `line` (y for axis x, x for axis y), from z0, height h.
    `out`: which side is the street/outside (-1 or +1 along n). kind: plain | window | door |
    shop. style: frame (timber + infill) | daub (rough posts) | stone | ashlar.
    Openings are centred on the run. Returns nothing; adds objects."""
    n0, n1 = line - WALL_T / 2, line + WALL_T / 2
    face = n0 if out < 0 else n1  # outer surface
    fo = face + out * 0.04  # timber / trim stands proud of the face
    mid = (u0 + u1) / 2
    holes = []
    if kind == "door":
        holes.append((mid - DOOR_W / 2, mid + DOOR_W / 2, 0.0, DOOR_H))
    elif kind == "window":
        holes.append((mid - WIN_W / 2, mid + WIN_W / 2, WIN_SILL, WIN_TOP))
    elif kind == "shop":
        holes.append((mid - 0.7, mid + 0.7, pxh(26), pxh(70)))
    elif kind == "tall":  # civic / great hall window
        holes.append((mid - 0.17, mid + 0.17, pxh(18), pxh(74)))
    elif kind == "loop":  # arrow loop
        holes.append((mid - 0.04, mid + 0.04, pxh(28), pxh(62)))
    elif kind == "double":  # double door for civic buildings
        holes.append((mid - 0.42, mid + 0.42, 0.0, pxh(88)))
    wm = m["wall"] if style in ("frame", "daub") else m["wall"]
    # Masonry / infill around holes (simple slicing: columns between holes, then above/below).
    cuts = sorted(holes)
    x = u0
    for (a, b, lo, hi) in cuts:
        lbox(f"{tag}_w", axis, x, a, n0, n1, z0, z0 + h, wm)
        lbox(f"{tag}_wb", axis, a, b, n0, n1, z0, z0 + lo, wm) if lo > 0 else None
        lbox(f"{tag}_wt", axis, a, b, n0, n1, z0 + hi, z0 + h, wm)
        x = b
    lbox(f"{tag}_w", axis, x, u1, n0, n1, z0, z0 + h, wm)
    # Openings: dark void behind, frames, doors, shutters.
    for (a, b, lo, hi) in holes:
        lbox(f"{tag}_v", axis, a, b, line - 0.02, line + 0.02, z0 + lo, z0 + hi, m["void"])
        t = POST * 0.7
        if kind in ("door", "double"):
            # Closed plank door set back a little, with strap hinges.
            lbox(f"{tag}_d", axis, a + 0.02, b - 0.02, face - out * 0.06, face - out * 0.02,
                 z0, z0 + hi - 0.02, m["door"])
            for zz in (0.25, 0.75):
                lbox(f"{tag}_hinge", axis, a + 0.04, b - 0.12, face - out * 0.02, face,
                     z0 + hi * zz, z0 + hi * zz + 0.05, m["iron"])
        if kind == "shop":
            # Lower shutter dropped as a counter, upper shutter propped as an awning.
            depth = 0.42
            lbox(f"{tag}_ctr", axis, a, b, face, face + out * depth, z0 + lo - 0.06, z0 + lo, m["accent"])
            for uu in (a + 0.05, b - 0.09):
                lbox(f"{tag}_leg", axis, uu, uu + 0.05, face + out * (depth - 0.06), face + out * depth,
                     z0, z0 + lo - 0.06, m["frame"])
            if open_shop:
                awn = [(a, face, z0 + hi), (b, face, z0 + hi)]
                # Awning slab sloping down and out.
                lo_z = z0 + hi - 0.22
                v = [_ax(axis, a, face, z0 + hi), _ax(axis, a, face + out * depth, lo_z),
                     _ax(axis, b, face + out * depth, lo_z), _ax(axis, b, face, z0 + hi)]
                v2 = [(p[0], p[1], p[2] + 0.05) for p in v]
                hexa(f"{tag}_awn", v + v2, m["accent"])
                del awn
            # Goods on the counter: a few crates / bolts.
            for i, uu in enumerate((a + 0.15, a + 0.55, a + 0.95)):
                if uu + 0.2 > b:
                    break
                lbox(f"{tag}_good{i}", axis, uu, uu + 0.22, face + out * 0.06, face + out * 0.3,
                     z0 + lo, z0 + lo + (0.12 + 0.05 * (i % 2)), m["trim"] if i % 2 else m["frame"])
        # Frame around the opening.
        fm = m["trim"] if style in ("stone", "ashlar") else m["frame"]
        lbox(f"{tag}_fl", axis, a - t, a, face, fo, z0 + lo, z0 + hi + t, fm)
        lbox(f"{tag}_fr", axis, b, b + t, face, fo, z0 + lo, z0 + hi + t, fm)
        lbox(f"{tag}_ft", axis, a - t, b + t, face, fo, z0 + hi, z0 + hi + t, fm)
        if kind == "double":
            lbox(f"{tag}_split", axis, (a + b) / 2 - 0.015, (a + b) / 2 + 0.015, face - out * 0.03, face,
                 z0, z0 + hi, m["iron"])
        if kind in ("window", "tall"):
            lbox(f"{tag}_sill", axis, a - t, b + t, face, fo + out * 0.03, z0 + lo - 0.05, z0 + lo, fm)
            lbox(f"{tag}_mull", axis, (a + b) / 2 - 0.02, (a + b) / 2 + 0.02, line, face, z0 + lo, z0 + hi, fm)
            if style in ("frame", "daub"):
                # Open shutters folded back beside the window.
                lbox(f"{tag}_shl", axis, a - t - 0.16, a - t, face, fo, z0 + lo, z0 + hi, m["accent"])
                lbox(f"{tag}_shr", axis, b + t, b + t + 0.16, face, fo, z0 + lo, z0 + hi, m["accent"])
    # Face decoration by style.
    if style == "frame":
        fm = m["frame"]
        lbox(f"{tag}_sill_b", axis, u0, u1, face, fo, z0, z0 + POST, fm)
        lbox(f"{tag}_plate", axis, u0, u1, face, fo, z0 + h - POST, z0 + h, fm)
        lbox(f"{tag}_rail", axis, u0, u1, face, fo, z0 + h * 0.5 - POST / 2, z0 + h * 0.5 + POST / 2, fm) \
            if kind == "plain" else None
        step = 0.5
        u = u0
        while u <= u1 + 1e-6:
            blocked = any(a - POST < u < b + POST for (a, b, _lo, _hi) in holes)
            if not blocked:
                lbox(f"{tag}_stud", axis, u - POST / 2, u + POST / 2, face, fo, z0, z0 + h, fm)
            u += step
        if kind == "plain" and u1 - u0 >= 1.0:
            brace(f"{tag}_br", axis, u0 + 0.05, z0 + h * 0.5, u0 + 0.5, z0 + h - POST, face, fo, fm)
            brace(f"{tag}_br2", axis, u1 - 0.05, z0 + h * 0.5, u1 - 0.5, z0 + h - POST, face, fo, fm)
    elif style == "daub":
        fm = m["frame"]
        for u in (u0 + 0.06, mid, u1 - 0.06):
            if any(a - POST < u < b + POST for (a, b, _lo, _hi) in holes):
                continue
            lbox(f"{tag}_post", axis, u - 0.07, u + 0.07, face, fo + out * 0.02, z0, z0 + h + 0.05, fm)
        # A patch of grey planks nailed over the daub.
        pu = u0 + (u1 - u0) * 0.22
        if not any(a - 0.4 < pu < b for (a, b, _lo, _hi) in holes):
            lbox(f"{tag}_patch", axis, pu, pu + 0.38, face, fo, z0 + h * 0.2, z0 + h * 0.62, m["door"])
    elif style in ("stone", "ashlar"):
        lbox(f"{tag}_plinth", axis, u0, u1, face, face + out * 0.06, z0, z0 + 0.22, m["plinth"])
        if style == "ashlar":
            lbox(f"{tag}_string", axis, u0, u1, face, face + out * 0.05, z0 + h - 0.1, z0 + h, m["trim"])


def corner(tag, x, y, z0, h, m, style="frame"):
    """Corner post / quoin column at a grid vertex."""
    if style == "frame" or style == "daub":
        s = WALL_T / 2 + 0.05
        box(f"{tag}_cp", x - s, y - s, z0, x + s, y + s, z0 + h + (0.05 if style == "daub" else 0), m["frame"])
    else:
        s = WALL_T / 2 + 0.05
        box(f"{tag}_q", x - s, y - s, z0, x + s, y + s, z0 + h, m["wall"])
        # Alternating quoin stones in the trim colour.
        z = z0
        i = 0
        while z < z0 + h - 0.05:
            zz = min(z + 0.2, z0 + h)
            if i % 2 == 0:
                box(f"{tag}_qs", x - s - 0.03, y - s - 0.03, z, x + s + 0.03, y + s + 0.03, zz, m["trim"])
            z = zz
            i += 1


def floor_slab(tag, x0, y0, x1, y1, z, m, mat_key="frame", t=0.1):
    box(f"{tag}_floor", x0, y0, z - t, x1, y1, z, m[mat_key])


def jetty_beam(tag, axis, line, u0, u1, z, out, m):
    """Bressumer and projecting joist ends under a jettied upper storey on grid line `line`."""
    n_face = line + out * (WALL_T / 2)
    for u in [u0 + 0.12 + i * 0.25 for i in range(int((u1 - u0) / 0.25))]:
        lbox(f"{tag}_joist", axis, u - 0.05, u + 0.05, n_face, line + out * JETTY, z - 0.12, z, m["frame"])
    lbox(f"{tag}_bress", axis, u0 - JETTY, u1 + JETTY, line + out * (JETTY - 0.08),
         line + out * (JETTY + 0.04), z - 0.04, z + 0.12, m["frame"])


def gable_roof(tag, x0, y0, x1, y1, ze, m, ridge="x", pitch=50.0, over=0.18, t=None, end_wall=True):
    """Gable roof over [x0,x1]x[y0,y1], eaves at ze, ridge along `ridge`. Two slabs plus
    gable triangles in the wall material (the wall set's 'gable' piece)."""
    kind = None
    for d, p in PALETTES.items():
        if m["roof"].name.startswith(d):
            kind = p["roof_kind"]
    t = t or {"thatch": 0.3, "tile": 0.12, "slate": 0.1}.get(kind, 0.12)
    tp = math.tan(math.radians(pitch))
    if ridge == "x":
        ua, ub, va, vb = x0, x1, y0, y1
    else:
        ua, ub, va, vb = y0, y1, x0, x1
    vm = (va + vb) / 2
    half = (vb - va) / 2
    zr = ze + half * tp
    ga, gb = ua - over, ub + over

    def P(u, v, z):
        return (u, v, z) if ridge == "x" else (v, u, z)
    dz = t / math.cos(math.radians(pitch))
    for side, vedge in ((-1, va - over), (1, vb + over)):
        ze2 = ze - over * tp
        bot = [P(ga, vedge, ze2), P(ga, vm, zr), P(gb, vm, zr), P(gb, vedge, ze2)]
        top = [(p[0], p[1], p[2] + dz) for p in bot]
        # hexa wants bottom (a,b,c,d) then top; order as box(): x0y0,x0y1,x1y1,x1y0.
        hexa(f"{tag}_slab{side}", bot + top, m["roof"])
    # Ridge cap.
    a = P(ga, vm - 0.07, zr + dz - 0.02)
    b = P(gb, vm + 0.07, zr + dz + 0.07)
    box(f"{tag}_ridge", a[0], a[1], a[2], b[0], b[1], b[2], m["roof"] if kind == "thatch" else m["frame"] if kind == "tile" else m["roof"])
    if end_wall:
        for u in (ua, ub):
            tri = [P(u - WALL_T / 2, va, ze), P(u - WALL_T / 2, vb, ze), P(u - WALL_T / 2, vm, zr)]
            tri2 = [P(u + WALL_T / 2, va, ze), P(u + WALL_T / 2, vb, ze), P(u + WALL_T / 2, vm, zr)]
            _mesh(f"{tag}_gable", tri + tri2, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)],
                  m["wall"])
    return zr


def stepped_gable(tag, axis_ridge, u, va, vb, ze, zr, m, n=6, t=WALL_T + 0.08):
    """Crow-stepped stone gable at ridge position u (civic / wealthy stone sets)."""
    vm, half = (va + vb) / 2, (vb - va) / 2
    dz = (zr - ze) / n
    for k in range(n):
        w = half * (1 - k / n) + 0.04
        z0, z1 = ze + k * dz, ze + (k + 1) * dz + 0.06
        if axis_ridge == "x":
            box(f"{tag}_st{k}", u - t / 2, vm - w, z0, u + t / 2, vm + w, z1, m["wall"])
            box(f"{tag}_sc{k}", u - t / 2 - 0.02, vm - w - 0.02, z1 - 0.06, u + t / 2 + 0.02, vm + w + 0.02, z1,
                m["trim"])
        else:
            box(f"{tag}_st{k}", vm - w, u - t / 2, z0, vm + w, u + t / 2, z1, m["wall"])
            box(f"{tag}_sc{k}", vm - w - 0.02, u - t / 2 - 0.02, z1 - 0.06, vm + w + 0.02, u + t / 2 + 0.02, z1,
                m["trim"])


def hip_roof(tag, x0, y0, x1, y1, ze, m, pitch=42.0, over=0.2):
    """Solid hip roof (the 'hip' roof family)."""
    x0, y0, x1, y1 = x0 - over, y0 - over, x1 + over, y1 + over
    tp = math.tan(math.radians(pitch))
    ze2 = ze - over * tp
    w, d = x1 - x0, y1 - y0
    h = min(w, d) / 2
    zr = ze2 + h * tp
    if w >= d:
        r0, r1 = (x0 + h, (y0 + y1) / 2, zr), (x1 - h, (y0 + y1) / 2, zr)
    else:
        r0, r1 = ((x0 + x1) / 2, y0 + h, zr), ((x0 + x1) / 2, y1 - h, zr)
    v = [(x0, y0, ze2), (x0, y1, ze2), (x1, y1, ze2), (x1, y0, ze2), r0, r1]
    if w >= d:
        faces = [(0, 3, 2, 1), (0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (3, 5, 2)]
    else:
        faces = [(0, 3, 2, 1), (0, 4, 3), (1, 2, 5), (0, 1, 5, 4), (3, 4, 5, 2)]
    _mesh(f"{tag}_hip", v, faces, m["roof"])
    return zr


def crenels(tag, x0, y0, x1, y1, z, m, h=0.38, merlon=0.36, gap=0.24, t=0.2, sides="all"):
    """Parapet with merlons round a rectangle's top (the 'battlement' pieces)."""
    runs = []
    if "S" in sides or sides == "all":
        runs.append(("x", y0 + t / 2, x0, x1))
    if "N" in sides or sides == "all":
        runs.append(("x", y1 - t / 2, x0, x1))
    if "W" in sides or sides == "all":
        runs.append(("y", x0 + t / 2, y0, y1))
    if "E" in sides or sides == "all":
        runs.append(("y", x1 - t / 2, y0, y1))
    for i, (axis, line, u0, u1) in enumerate(runs):
        lbox(f"{tag}_par{i}", axis, u0, u1, line - t / 2, line + t / 2, z, z + 0.14, m["wall"])
        u = u0
        while u < u1 - 0.05:
            lbox(f"{tag}_mer{i}", axis, u, min(u + merlon, u1), line - t / 2, line + t / 2, z + 0.14, z + h,
                 m["wall"])
            u += merlon + gap
