"""Seamless voxel roof textures: shingles (or thatch bundles) on a pitched plane, seen as the
game sees it, one texture per roof material and per slope facing (a = facing the front-left,
+y/v, ridge along x; b = facing the front-right, +x/u, ridge along y). Because every roof
slope in the game has about the same pitch, one repeating screen-space tile per facing
covers any roof the game draws (the polygons are textured in screen space).

Pitch: rise 36/44 = 0.818 per unit of run, so the lattice of 1x1-unit shingle cells repeats
every 128 x 64 screen pixels (256 x 128 here, at 2x). The shingle pattern depends only on the
cell's class ((i+j) mod 4 for a, (i-j) mod 4 for b), which makes the tile seamless.

    blender -b --python tools/blender/render_roofs.py -- <out_dir> [material ...]
Outputs roof_<material>_<a|b>.png (RGBA, 256x128).
"""
import math
import os
import sys

import bpy
import mathutils
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import voxel_buildings as B  # noqa: E402
import voxelize as V  # noqa: E402

V3 = mathutils.Vector
RISE = 36.0 / 44.0
TILE_W, TILE_H = 256, 128
N = 7  # cells each way (the dormer piece shrinks it)
KINDS = {"red": ("red", 0.24, 0.5, 0.05, 3, 4), "blue": ("blue", 0.24, 0.5, 0.05, 3, 4),
         "slate": ("slate", 0.22, 0.46, 0.035, 3, 4), "thatch": ("thatch", 0.4, 0.55, 0.12, 3, 2)}


def patch(kind, facing):
    name, tw, tl, tt, rows, cols = KINDS[kind]
    mesh = B.Mesh()
    if facing == "a":
        E, S = V3((1, 0, 0)), V3((0, 1, 0))
        cls = lambda i, j: (i + j) % 4  # noqa: E731
    else:
        E, S = V3((0, 1, 0)), V3((-1, 0, 0))
        cls = lambda i, j: (i - j) % 4  # noqa: E731
    up = V3((0, 0, 1))
    b = S + up * RISE  # one unit of run, up the slope
    s_dir = b.normalized()
    n = E.cross(s_dir)
    if n.z < 0:
        n = -n
    lift = math.radians(7 if kind != "thatch" else 3)
    s2 = (s_dir - n * math.tan(lift)).normalized()
    n2 = E.cross(s2)
    if n2.z < 0:
        n2 = -n2

    for i in range(-N, N):
        for j in range(-N, N):
            k = cls(i, j)
            rnd = C.rng(100 + k)
            base = E * i + b * j
            # (a thin board under the cell so gaps between tiles show roof colour)
            mesh.box(f"{name}2", base + E * 0.5 + b * 0.5 - n * 0.03, (1.0, b.length, 0.05), (E, s_dir, n))
            for r in range(rows):
                for c in range(cols):
                    off = (0.5 / cols) * (r % 2) if kind != "thatch" else 0.0
                    x = (c + 0.5) / cols + off
                    if x > 1.0:
                        x -= 1.0  # wraps inside the cell, so cells stay identical copies
                    y = (r + 0.5) / rows
                    m = f"{name}{rnd.randrange(3)}"
                    jit = rnd.uniform(-0.015, 0.015)
                    centre = base + E * x + b * y + n * (tt / 2 + 0.02)
                    mesh.box(m, centre, (tw * (0.94 if kind != "thatch" else 1.05), tl, tt * rnd.uniform(0.85, 1.15)),
                             (E, s2 + E * jit, n2))
    return mesh.finish("roof")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    kinds = argv[1:] or list(KINDS)
    os.makedirs(out_dir, exist_ok=True)
    W, H = 1500, 900
    for kind in kinds:
        for facing in "ab":
            C.reset()
            B._mats.clear()
            scene = bpy.context.scene
            scene.cycles.samples = 16
            cam = C.camera(W, H, base_from_bottom=H // 2, ss=1)
            cam.data.ortho_scale /= 2
            C.lights()
            objs = patch(kind, facing)
            V.voxelize(objs, 0.022727, world=True)
            path = os.path.join(out_dir, f"_raw_{kind}_{facing}.png")
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            px = C.load_rgba(path)
            x0, y0 = W // 2 - TILE_W // 2, H // 2 - TILE_H // 2
            tile = px[y0:y0 + TILE_H, x0:x0 + TILE_W].copy()
            print(kind, facing, "alpha min", float(tile[..., 3].min()), flush=True)
            tile[..., 3] = 1.0
            C.save_rgba(tile, os.path.join(out_dir, f"roof_{kind}_{facing}.png"))


if __name__ == "__main__":
    main()
