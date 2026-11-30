"""Ground v7 (ground redesign, track A): the meadow's TALL grass (shin, knee, thigh, waist high) in the owner-approved v5-B style:
voxels at 1/84 u, the shared green palette, torus variants by (x mod 2, y mod 2), one tile split into a BACK half (voxels behind the
cell centre) and a FRONT half (in front) for the objects_front system, so the hero walks inside the grass.

    blender -b --python tools/blender/ground_v7.py -- <out_dir> [--levels=1,2,3,4] [--samples=16] --art-scale=2.0
Writes <out_dir>/v7_tall_L<level>_<i>_<j>_<back|front>.png (128 px cell, diamond in the bottom 64 px).
"""
import os
import sys
import time

import bpy
import numpy as np

os.environ["GROUND_V4_NO_MAIN"] = "1"
os.environ["GROUND_V5_NO_MAIN"] = "1"
sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import ground_v4 as G  # noqa: E402
import ground_v5 as V5  # noqa: E402

# (height range in u, blades per cell) per level; tall = thick stands that hide the hero to the shoulder at level 4
LEVELS = {1: ((0.22, 0.36), 7000), 2: ((0.34, 0.52), 7800), 3: ((0.46, 0.64), 8600), 4: ((0.56, 0.74), 9400)}


def make_world(level, seed=7):
    hr, n = LEVELS[level]
    P = 2
    rng = np.random.RandomState(seed + 40 + level)
    f = V5.Field(rng, P, n * P * P, hr, 0.016, V5.PALETTE, k=(0.03, 0.4), th=(0.0, 0.08), tall=0.2)  # near-vertical, stringy blades
    s = V5.Field(np.random.RandomState(seed + 60 + level), P, 1800 * P * P, V5.SHORT_H, 0.011, V5.PALETTE)
    return dict(kind="tall", P=P, ring=0.45, diamond=False, build="B", items=[f, s])


def render(W, i, j, half, out, samples):
    C.reset()
    G._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(128 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
    cam.data.ortho_scale /= 2
    C.lights()
    owned, rim = V5.collect_b(W, i, j, 0)
    sel = [p for p in owned if len(p[0])]
    keep = []
    for gx, gy, gz, col in sel:
        m = (gx - gy >= 0) if half == "front" else (gx - gy < 0)  # the camera sits at +x, -y: nearer it = front (a screen-horizontal split)
        keep.append((gx[m], gy[m], gz[m], col[m]))
    for name, parts, hold in (("own", keep, False), ("rim", [p for p in rim if len(p[0])], True)):
        parts = [p for p in parts if len(p[0])]
        if parts:
            V, Cc, F = V5.vox_mesh(parts)
            o = G.build_obj(name, V, Cc, F, G.mat(True), hold)
            o.data.polygons.foreach_set("use_smooth", np.zeros(len(F), dtype=bool))
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    C.save_rgba(C.downsample(C.load_rgba(out), 4), out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = argv[0]
    os.makedirs(out_dir, exist_ok=True)
    arg = lambda k, d: next((a[len(k) + 3:] for a in argv if a.startswith(f"--{k}=")), d)  # noqa: E731
    samples = int(arg("samples", "16"))
    for lv in [int(v) for v in arg("levels", "1,2,3,4").split(",")]:
        W = make_world(lv)
        ph = arg("phases", "all")
        phases = [(a, b) for a in range(2) for b in range(2)] if ph == "all" else [tuple(int(v) for v in s.split(",")) for s in ph.split(";")]
        for (i, j) in phases:
            for half in arg("halves", "back,front").split(","):
                t = time.time()
                name = f"v7_tall_L{lv}_{i}_{j}_{half}.png"
                render(W, i, j, half, os.path.join(out_dir, name), samples)
                print(f"v7 {name} {time.time() - t:.1f}s", flush=True)


main()
