"""Meadow grass v3 (ground redesign, track A): real tapered blade meshes instead of voxels. Two tiles: the base grass
cell (periodic ground plane + short blades) and one long-grass carpet cell (blades only, over a shadow catcher).
Each blade is a curved ribbon of a few segments, wide at the root and tapering to a point, with per-vertex colour
(dark root, lighter tip, hue jitter within green); blades near a cell edge are also drawn one cell over so the tile
repeats seamlessly. Rendered 4x supersampled then box-filtered to the 128 px cell (A 2.0), key light upper left.

    blender -b --python tools/blender/grass_v3.py -- <out_dir> [--only=base,long] [--var=N] [--samples=24] --art-scale=2.0
Writes <out_dir>/v3_<kind>_<var>.png.
"""
import math
import os
import sys
import time

import bmesh
import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
os.environ["TERRAIN_NO_MAIN"] = "1"
import common as C  # noqa: E402
import render_terrain as T  # noqa: E402

SS = 4  # supersampling of the final 128 px cell


def srgb(h):
    h = h.lstrip("#")
    return [(int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4)]


# (root, tip) greens; each blade picks one and jitters within green.
TONES = [("#1c3214", "#7ea63c"), ("#1f3a16", "#86b044"), ("#24401a", "#6f9a38"), ("#2a4a1c", "#92b84a"), ("#1a3012", "#68923a"), ("#26401a", "#78a83e")]


def add_blade(bm, layer, rnd, x, y, h, w0, wrap=True):
    az = rnd.uniform(0, math.tau)
    th0 = rnd.uniform(0.0, 0.32)
    k = rnd.uniform(0.25, 1.35)  # how far it droops over
    wa = az + math.pi / 2 + rnd.uniform(-0.8, 0.8)
    wd = (math.cos(wa), math.sin(wa), 0.0)
    root_c, tip_c = TONES[rnd.randrange(len(TONES))]
    root, tip = srgb(root_c), srgb(tip_c)
    j = rnd.uniform(0.85, 1.15)
    tip = [min(1.0, tip[0] * rnd.uniform(0.9, 1.1)), min(1.0, tip[1] * j), tip[2] * rnd.uniform(0.85, 1.15)]
    segs = 5
    pts, p, step = [], [0.0, 0.0, 0.0], h / segs
    for i in range(segs + 1):
        pts.append(tuple(p))
        t = i / segs
        th = th0 + k * t
        p = [p[0] + math.sin(th) * math.cos(az) * step, p[1] + math.sin(th) * math.sin(az) * step, p[2] + math.cos(th) * step]
    reach = h * 0.9
    offs = [(dx, dy) for dx in (-1.0, 0.0, 1.0) for dy in (-1.0, 0.0, 1.0)
            if (-0.5 - reach <= x + dx <= 0.5 + reach and -0.5 - reach <= y + dy <= 0.5 + reach)] if wrap else [(0.0, 0.0)]
    for dx, dy in offs:
        vs = []
        for i, q in enumerate(pts):
            t = i / segs
            w = w0 * (1.0 - t) ** 0.75
            col = [root[c] + (tip[c] - root[c]) * t ** 0.85 for c in range(3)]
            ao = 0.55 + 0.45 * min(1.0, t * 2.5)  # darker at the root
            col = [min(1.0, c * ao) for c in col] + [1.0]
            cx, cy, cz = x + dx + q[0], y + dy + q[1], q[2]
            if i == segs:
                v = bm.verts.new((cx, cy, cz))
                v[layer] = col
                vs.append((v,))
            else:
                a = bm.verts.new((cx - wd[0] * w, cy - wd[1] * w, cz))
                b = bm.verts.new((cx + wd[0] * w, cy + wd[1] * w, cz))
                a[layer] = col
                b[layer] = col
                vs.append((a, b))
        for i in range(segs - 1):
            bm.faces.new((vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0]))
        bm.faces.new((vs[segs - 1][0], vs[segs - 1][1], vs[segs][0]))


def grass_material():
    m = bpy.data.materials.new("blades")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "col"
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.55
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")  # light through the thin blade (backlight)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.35
    nt.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(attr.outputs["Color"], trans.inputs["Color"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def blades(rnd, n, hr, w0, bm, layer):
    for _ in range(n):
        h = rnd.uniform(*hr) * (1.0 if rnd.random() > 0.15 else 1.3)
        add_blade(bm, layer, rnd, rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), h, w0 * rnd.uniform(0.8, 1.25))


def build(kind, rnd, seed):
    bm = bmesh.new()
    layer = bm.verts.layers.float_color.new("col")
    if kind == "base":
        spec = dict(T.GROUNDS["grass"])
        spec["bump"] *= 0.5
        spec["colors"] = [(0.0, "#16240f"), (0.4, "#243a17"), (0.7, "#32491d"), (1.0, "#46602a")]  # shaded earth/under-grass
        pm = T._periodic_ground(f"base3_{seed}", seed=seed, **spec)
        bpy.ops.mesh.primitive_plane_add(size=1.08, location=(0, 0, 0))
        C.assign(bpy.context.active_object, pm)
        blades(rnd, 3200, (0.035, 0.11), 0.011, bm, layer)
    elif kind == "short":  # carpet over a ground tile: the same sward as the base, blades only
        blades(rnd, 3200, (0.035, 0.11), 0.011, bm, layer)
    else:
        blades(rnd, 900, (0.05, 0.14), 0.013, bm, layer)
        blades(rnd, 3600, (0.14, 0.38), 0.017, bm, layer)
    me = bpy.data.meshes.new("blades")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(grass_material())
    o = bpy.data.objects.new("blades", me)
    bpy.context.scene.collection.objects.link(o)


def diamond_mask(px):
    h, w = px.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.abs(xs + 0.5 - w / 2) / (w / 2 * 1.04) + np.abs(ys + 0.5 - h * 0.75) / (h / 4 * 1.04)
    px = px.copy()
    px[..., 3] = np.minimum(px[..., 3], np.clip((1.0 - d) * h / 4, 0.0, 1.0))
    return px


def render(kind, seed, out, samples):
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
    cam.data.ortho_scale /= 2
    C.lights()
    build(kind, C.rng(seed), seed)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    px = C.downsample(C.load_rgba(out), SS)
    if kind == "base":
        px = diamond_mask(px)
    C.save_rgba(px, out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    os.makedirs(out_dir, exist_ok=True)
    only = next((a[7:].split(",") for a in argv if a.startswith("--only=")), ["base", "long"])  # also "short" (carpet cells 0-21)
    nvar = next((int(a[6:]) for a in argv if a.startswith("--var=")), 1)
    samples = next((int(a[10:]) for a in argv if a.startswith("--samples=")), 24)
    for kind in only:
        for v in range(nvar):
            t = time.time()
            render(kind, 1200 + 17 * v + len(kind), os.path.join(out_dir, f"v3_{kind}_{v}.png"), samples)
            print(f"v3 {kind} {v} {time.time() - t:.1f}s", flush=True)


main()
