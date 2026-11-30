"""Ground v7 (ground redesign, track A): the meadow's TALL grass, double height: 128 x 256 px cells (diamond in the bottom 64 px, feet on
the cell centre like other tall things), voxels at 1/84 u, the shared v5-B palette, near-vertical stringy blades about waist to chest high on
the hero. Torus variants by (x mod 2, y mod 2); each tile is split into a BACK half (voxels behind the cell centre) and a FRONT half
(in front) for the objects_front layer. Edge masks (bit0 -x, bit1 +x, bit2 -y, bit3 +y; 9 of them, like the long carpet): towards a lower
neighbour the tall blades thin out and shorten over the whole cell (noisy, per variant) while short-grass blades fill in, so tall grass
grades through mid height into the carpet.

    blender -b --python tools/blender/ground_v7.py -- <out_dir> [--masks=0,1,2,4,8,5,6,9,10] [--phases=all] [--halves=back,front] [--samples=12]
            --art-scale=2.0
Writes <out_dir>/v7_tall_m<mask>_<i>_<j>_<back|front>.png (128 x 256 px).  ground_v7_sheet.py packs them into assets/rendered/tall_grass.png.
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

TALL_H = (0.95, 1.45)  # u (about 90 px per u in the sheet; the hero is about 190 px tall): waist to chest
N_TALL = 11000  # blades per cell
N_SHORT = 2400
SHORT_H = (0.035, 0.12)


def make_world(seed=7):
    P = 2
    tall = V5.Field(np.random.RandomState(seed + 71), P, N_TALL * P * P, TALL_H, 0.015, V5.PALETTE, k=(0.03, 0.4), th=(0.0, 0.08), role="L", tall=0.15)
    short = V5.Field(np.random.RandomState(seed + 72), P, N_SHORT * P * P, SHORT_H, 0.011, V5.PALETTE, role="S")
    for f in (tall, short):
        f.noise = G.pfbm(f.x, f.y, P, seed + 5, (1.2, 2.5, 5), (1.0, 0.6, 0.35))  # 0..1, periodic: the same in every variant
    return dict(kind="tall", P=P, ring=0.45, diamond=False, build="B", items=[tall, short])


def hfun(mask):
    def H(x, y):
        h = np.ones_like(x)
        for bit, (axis, sign) in enumerate((("x", -1), ("x", 1), ("y", -1), ("y", 1))):
            if mask >> bit & 1:
                a = x if axis == "x" else y
                d = (a + 0.5) if sign < 0 else (0.5 - a)
                h = h * G.smooth(d / 1.0)
        return h
    return H


def ramp(it, idx, hv):
    """hv 1 = full tall .. 0 = carpet. Tall blades thin and shorten (unevenly: noise), short ones fill in."""
    nz = it.noise[idx]
    if it.role == "L":
        hv = np.clip(hv * (0.45 + 1.1 * nz), 0, 1)  # (stays 0 on a flagged edge: no step against the neighbour)
        keep = it.u[idx] < hv ** 0.9
        mul = 0.18 + 0.82 * hv ** 0.8
        return idx[keep], mul[keep]
    keep = it.v[idx] < 0.22 + 0.78 * (1 - hv)
    return idx[keep], np.ones(keep.sum())


def collect(W, i, j, mask, half):
    P, ring = W["P"], W["ring"]
    H = hfun(mask)
    owned, rim = [], []
    for it in W["items"]:
        x, y = it.roots()
        for sx in (-P, 0, P):
            for sy in (-P, 0, P):
                xw, yw = x + sx - i, y + sy - j
                own = (np.abs(xw) <= 0.5) & (np.abs(yw) <= 0.5)
                near = (np.abs(xw) <= 0.5 + ring) & (np.abs(yw) <= 0.5 + ring) & ~own
                for sel, dst in ((own, owned), (near, rim)):
                    idx = np.nonzero(sel)[0]
                    if len(idx) == 0:
                        continue
                    idx, hmul = ramp(it, idx, H(xw[idx], yw[idx]))
                    if len(idx) == 0:
                        continue
                    gx, gy, gz, col = it.vox(idx, (sx - i, sy - j), hmul)
                    if dst is owned:
                        m = (gx - gy >= 0) if half == "front" else (gx - gy < 0)  # the camera sits at +x, -y: nearer it = front
                        gx, gy, gz, col = gx[m], gy[m], gz[m], col[m]
                    dst.append((gx, gy, gz, col))
    return owned, rim


def render(W, i, j, mask, half, out, samples):
    C.reset()
    G._mats.clear()
    scene = bpy.context.scene
    scene.cycles.samples = samples
    cam = C.camera(round(128 * C.ART_SCALE), round(256 * C.ART_SCALE), base_from_bottom=round(32 * C.ART_SCALE), ss=2)
    cam.data.ortho_scale /= 2
    C.lights()
    owned, rim = collect(W, i, j, mask, half)
    for name, parts, hold in (("own", owned, False), ("rim", rim, True)):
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
    samples = int(arg("samples", "12"))
    W = make_world()
    ph = arg("phases", "all")
    phases = [(a, b) for a in range(2) for b in range(2)] if ph == "all" else [tuple(int(v) for v in s.split(",")) for s in ph.split(";")]
    for m in [int(v) for v in arg("masks", "0,1,2,4,8,5,6,9,10").split(",")]:
        for (i, j) in phases:
            for half in arg("halves", "back,front").split(","):
                t = time.time()
                name = f"v7_tall_m{m}_{i}_{j}_{half}.png"
                render(W, i, j, m, half, os.path.join(out_dir, name), samples)
                print(f"v7 {name} {time.time() - t:.1f}s", flush=True)


main()
