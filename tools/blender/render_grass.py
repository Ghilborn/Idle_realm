"""Voxel grass carpet tiles (the lush ankle-high grass of the approved voxel_hd mock-up): a
blanket of blades over one map cell, some with yellow, white or red flowers, clover or pebbles,
so every grassy cell of the world can wear one. One row of 64 x 64 tiles (the cell's diamond in
the bottom 32 px, like the terrain sheet), rendered at 2x and halved.

    blender -b --python tools/blender/render_grass.py -- <out.png> <work_dir>
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
GREENS = [("g0", ["#2e4a22", "#3e5e2a"]), ("g1", ["#3a5a26", "#4e7232"]), ("g2", ["#4a6a2c", "#5e8238"]), ("g3", ["#56742e", "#6e8e3c"])]
FLOWERS = {"yellow": ["#d8b428", "#f0d040"], "white": ["#d8d8d0", "#f4f4ec"], "red": ["#a82020", "#d03030"], "violet": ["#6a3a9a", "#8a52c0"]}
# (blade count, flower colour or None, flower count, pebbles, blade height range)
ANKLE = (0.05, 0.16)
SHORT = (0.025, 0.07)
LONG = (0.12, 0.32)
VARIANTS = [(420, None, 0, 0, ANKLE), (380, None, 0, 0, ANKLE), (460, None, 0, 0, ANKLE), (340, None, 0, 1, ANKLE), (420, None, 0, 0, ANKLE),
            (400, None, 0, 0, ANKLE), (380, "yellow", 9, 0, ANKLE), (380, "yellow", 5, 0, ANKLE), (380, "white", 8, 0, ANKLE),
            (380, "red", 5, 0, ANKLE), (380, "violet", 6, 0, ANKLE), (300, None, 0, 3, ANKLE),
            # 12-15: sparse, for the edges of paths, roads and shores (the ground shows through)
            (150, None, 0, 0, ANKLE), (120, None, 0, 1, ANKLE), (170, None, 0, 0, SHORT), (130, None, 0, 0, ANKLE),
            # 16-21: short, grazed or trodden grass
            (520, None, 0, 0, SHORT), (480, None, 0, 0, SHORT), (560, None, 0, 1, SHORT), (500, None, 0, 0, SHORT), (540, None, 0, 0, SHORT),
            (500, None, 0, 0, SHORT),
            # 22-27: long grass, shin high
            (380, None, 0, 0, LONG), (420, None, 0, 0, LONG), (360, None, 0, 0, LONG), (400, None, 0, 0, LONG), (380, None, 0, 0, LONG),
            (420, None, 0, 0, LONG)]


def blade(o, h, lean, mat):
    """A grass blade: a thin box from the ground, leaning."""
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    b = bpy.context.active_object
    b.scale = (0.024, 0.024, h)
    b.location = (o[0] + lean[0] * h * 0.5, o[1] + lean[1] * h * 0.5, h / 2)
    b.rotation_euler = (lean[1] * 0.9, -lean[0] * 0.9, 0.0)
    C.assign(b, mat)


def tile(k, seed):
    n, flower, nf, pebbles, hr = VARIANTS[k]
    rnd = C.rng(seed)
    mats = [C.noise_material(nm, [(0.0, c[0]), (1.0, c[1])], scale=14.0, bump=0.0) for nm, c in GREENS]
    for _ in range(n):
        x, y = rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5)
        h = rnd.uniform(*hr)
        lean = (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35))
        blade((x, y), h, lean, mats[min(3, int((h - hr[0]) / (hr[1] - hr[0]) * 4))])
    if flower:
        fm = C.noise_material("fl_" + flower, [(0.0, FLOWERS[flower][0]), (1.0, FLOWERS[flower][1])], scale=10.0, bump=0.0)
        stem = mats[1]
        for _ in range(nf):
            x, y = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4)
            h = rnd.uniform(0.14, 0.22)
            blade((x, y), h, (0.0, 0.0), stem)
            for dx, dy in ((0, 0), (0.025, 0), (-0.025, 0), (0, 0.025), (0, -0.025)):
                bpy.ops.mesh.primitive_cube_add(size=0.03, location=(x + dx, y + dy, h + 0.01))
                C.assign(bpy.context.active_object, fm)
    pm = C.noise_material("pebble", [(0.0, "#6a665e"), (1.0, "#9a948a")], scale=12.0, bump=0.0)
    for _ in range(pebbles):
        x, y = rnd.uniform(-0.35, 0.35), rnd.uniform(-0.35, 0.35)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, 0.03))
        p = bpy.context.active_object
        p.scale = (rnd.uniform(0.06, 0.12), rnd.uniform(0.05, 0.1), 0.06)
        C.assign(p, pm)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = argv[0], argv[1]
    os.makedirs(work, exist_ok=True)
    cells = []
    for k in range(len(VARIANTS)):
        C.reset()
        scene = bpy.context.scene
        scene.cycles.samples = 24
        cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=1)  # 2x supersampled cell, ART_SCALE px per world px
        cam.data.ortho_scale /= 2
        C.lights()
        C.shadow_catcher(size=1.0)
        tile(k, 300 + k)
        V.voxelize([o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher], 0.022727, world=True)
        path = os.path.join(work, f"grass_{k}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        cells.append(C.downsample(C.load_rgba(path), 2))
        print("grass", k, flush=True)
    sheet = np.concatenate(cells, axis=1)
    C.save_rgba(sheet, out)
    print("grass ->", out, flush=True)


main()
