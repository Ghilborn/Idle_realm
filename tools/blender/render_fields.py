"""Voxel farm-field tiles: ploughed furrows with a crop on the ridges (wheat, cabbages, leafy roots,
young sprouts) or lying fallow, the furrows running along map x or y, two variants each. One row of
64 x 64 tiles (the cell's diamond in the bottom 32 px), rendered at 2x and halved, in this order:
for crop in CROPS, for rows in (x, y), for variant in (0, 1).

    blender -b --python tools/blender/render_fields.py -- <out.png> <work_dir>
"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxelize as V  # noqa: E402

CROPS = ["wheat", "cabbage", "greens", "sprouts", "fallow"]
_m = {}


def mat(name, lo, hi):
    if name not in _m:
        _m[name] = C.noise_material(name, [(0.0, lo), (1.0, hi)], scale=12.0, bump=0.0)
    return _m[name]


def box(m, c, s, rz=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=c)
    o = bpy.context.active_object
    o.scale = s
    o.rotation_euler = (0.0, 0.0, rz)
    C.assign(o, m)


def field(crop, along_y, rnd):
    def at(u, v, z):  # u along the furrows, v across
        return (v, u, z) if along_y else (u, v, z)

    def size(su, sv, sz):
        return (sv, su, sz) if along_y else (su, sv, sz)
    box(mat("soil", "#3a2a1a", "#4a3622"), (0, 0, -0.01), (1.0, 1.0, 0.02))
    ridges = (-0.375, -0.125, 0.125, 0.375)
    for v in ridges:  # raised furrow ridges, a little uneven
        for k in range(5):
            u = -0.4 + k * 0.2
            box(mat("ridge", "#4e3a24", "#5e4630"), at(u, v + rnd.uniform(-0.01, 0.01), 0.02), size(0.21, 0.13, rnd.uniform(0.03, 0.05)))
    for v in ridges:
        for k in range(8 if crop != "cabbage" else 4):
            u = -0.44 + k * (0.125 if crop != "cabbage" else 0.25) + rnd.uniform(-0.03, 0.03)
            vv = v + rnd.uniform(-0.03, 0.03)
            if crop == "wheat":
                for _ in range(3):
                    h = rnd.uniform(0.45, 0.7)
                    du, dv = rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03)
                    box(mat("stalk", "#a8883a", "#c8a448"), at(u + du, vv + dv, 0.04 + h / 2), (0.023, 0.023, h))
                    box(mat("ear", "#d0a848", "#e8c460"), at(u + du, vv + dv, 0.04 + h + 0.04), (0.04, 0.04, 0.09))
            elif crop == "cabbage":
                r = rnd.uniform(0.07, 0.1)
                box(mat("cab", "#4a7a32", "#6a9a46"), at(u, vv, 0.05 + r), (r * 2, r * 2, r * 1.8))
                box(mat("cab_l", "#7aa856", "#94c06a"), at(u, vv, 0.05 + r * 1.6), (r * 1.3, r * 1.3, r * 0.8))
            elif crop == "greens":
                for _ in range(4):
                    h = rnd.uniform(0.1, 0.18)
                    box(mat("leaf", "#3e6a2a", "#5e8a3a"), at(u + rnd.uniform(-0.03, 0.03), vv + rnd.uniform(-0.03, 0.03), 0.04 + h / 2), (0.03, 0.03, h))
            elif crop == "sprouts":
                h = rnd.uniform(0.04, 0.08)
                box(mat("sprout", "#5a8a36", "#7aaa4a"), at(u, vv, 0.04 + h / 2), (0.03, 0.03, h))
    if crop == "fallow":
        for _ in range(5):  # clods and a weed or two
            box(mat("clod", "#4a3824", "#5e4a32"), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0.05), (0.06, 0.05, 0.05))
        for _ in range(2):
            box(mat("weed", "#3e5a26", "#5a7a32"), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), 0.08), (0.025, 0.025, 0.1))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = argv[0], argv[1]
    os.makedirs(work, exist_ok=True)
    cells = []
    k = 0
    for crop in CROPS:
        for along_y in (False, True):
            for v in range(2):
                C.reset()
                _m.clear()
                scene = bpy.context.scene
                scene.cycles.samples = 24
                cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=1)  # 2x supersampled cell, ART_SCALE px per world px
                cam.data.ortho_scale /= 2
                C.lights()
                field(crop, along_y, C.rng(700 + k))
                V.voxelize([o for o in bpy.data.objects if o.type == "MESH"], 0.022727, world=True)
                path = os.path.join(work, f"field_{k}.png")
                scene.render.filepath = path
                bpy.ops.render.render(write_still=True)
                cells.append(C.downsample(C.load_rgba(path), 2))
                print("field", crop, along_y, v, flush=True)
                k += 1
    C.save_rgba(np.concatenate(cells, axis=1), out)
    print("fields ->", out, flush=True)


main()
