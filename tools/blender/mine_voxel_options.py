"""Mock-up: the wall rock as REAL cubes (flat-shaded, crisp, one tint per cube) at three voxel sizes: 1/12, 1/20, 1/32, 1/84 u.

    set KIT_ART_SCALE=1.4286
    blender -b --python tools/blender/mine_voxel_options.py -- voxels <out.png> [--samples=24]

Same scene as mine_rock_options.py (4-tile back wall, broken front rim, floor, hero). The wall is an occupancy grid (x along the wall, j = depth
into the rock, z up): the face recedes with height in stepped blocks (D(x, z) from mine_rock_options.blocks, deep set-backs and protrusions of
several cubes), plus stepped, downward-pointing drips on the upper face. The top fades to black as whole cubes. Only exposed faces become quads.
"""
import os
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import mine_kit as K  # noqa: E402
import mine_walls as W  # noqa: E402
import mine_rock_options as R  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
SIZES = {1: 1.0 / 12.0, 2: 1.0 / 20.0, 3: 1.0 / 32.0, 4: 1.0 / 84.0}
X0, X1 = -3.6, 3.6
RIM_Y = R.FLOOR_END


def hash01(a):
    return (np.sin(a.astype(np.float64) * 12.9898 + 78.233) * 43758.5453) % 1.0


def wall_occupancy(v, seed=23):
    """occ[ix, j, iz]: j = 0 is the slice just in front of the wall line (drips live there), j = 1 the first rock slice."""
    nx = int((X1 - X0) / v)
    nz = int(round(R.HW / v))
    nj = int(1.0 / v) + 2
    xs = X0 + (np.arange(nx) + 0.5) * v
    # face function in world units, sampled per cube column and row; offsets are whole cubes
    D, T = R.blocks(seed, R.HW, 0.09, 0.22, 0.2, 0.6, 0.5, 0.05, tint=0.16)
    Dm = np.maximum.accumulate(D, axis=1)
    ii = np.clip(((xs - R.XS[0]) / R.STEP).astype(int), 0, R.NX - 1)
    kk = np.clip((((np.arange(nz) + 0.5) * v) / R.VOX).astype(int), 0, Dm.shape[1] - 1)
    nfront = np.round(Dm[np.ix_(ii, kk)] / v).astype(int)          # empty slices in front of the face, per (ix, iz)
    tint = T[np.ix_(ii, kk)]
    j = np.arange(nj)[None, :, None]
    occ = j >= (1 + nfront)[:, None, :]
    # stepped drips: downward-pointing, one cube proud of the face, on the upper face
    rs = np.random.RandomState(seed + 5)
    for _ in range(int(7.2 / 0.55)):
        x = rs.randint(2, nx - 2)
        ztop = rs.randint(int(nz * 0.55), nz - 1)
        ln = rs.randint(max(3, int(0.18 / v)), max(4, int(0.55 / v)))
        hw0 = max(1, int(round(rs.uniform(0.04, 0.09) / v)))
        for r in range(ln):
            hw = max(0, hw0 - (r * hw0) // max(1, ln - 1) if hw0 > 1 else (1 if r < ln // 2 else 0))
            for xx in range(x - hw, x + hw + 1):
                z = ztop - r
                if 0 <= xx < nx and 0 <= z < nz:
                    jj = nfront[xx, z]
                    if 0 <= jj < nj:
                        occ[xx, jj, z] = True
    return occ, tint, xs, nx, nz, nj


def rim_occupancy(v, seed=61):
    nx = int((X1 - X0) / v)
    nj = int(0.5 / v)
    nzr = int(round(R.HR / v))
    rs = np.random.RandomState(seed)
    hb = np.zeros(nx, int)
    i = 0
    while i < nx:
        w = max(2, int(rs.uniform(0.25, 0.6) / v))
        hb[i:i + w] = max(1, int(round(rs.uniform(0.26, R.HR) / v)))
        i += w
    jj = np.arange(nj)[None, :]
    h = np.minimum(hb[:, None] + (jj * 0.7).astype(int) // 1 * (rs.rand(nx, 1) > 0.5), nzr)   # stepped, a little higher away from the floor
    z = np.arange(nzr)[None, None, :]
    occ = z < h[:, :, None]
    return occ, nx, nj, nzr


def emit(occ, lo, v, y_sign, colour, name):
    """Quads for every exposed face of the cubes. lo = (x_lo, y_lo_ref, z_lo); y index j runs along y_sign (+1 = +y, -1 = -y)."""
    nx, nj, nz = occ.shape
    ix, jj, iz = np.nonzero(occ)
    x_lo = lo[0] + ix * v
    z_lo = lo[2] + iz * v
    if y_sign > 0:
        y_lo = lo[1] + jj * v
    else:
        y_lo = lo[1] - (jj + 1) * v
    pad = np.pad(occ, 1)
    nb = {
        "+x": ~pad[ix + 2, jj + 1, iz + 1], "-x": ~pad[ix, jj + 1, iz + 1],
        "+j": ~pad[ix + 1, jj + 2, iz + 1], "-j": ~pad[ix + 1, jj, iz + 1],
        "+z": ~pad[ix + 1, jj + 1, iz + 2],
    }
    # +y in game space is +j for the rim, -j for the wall
    plus_y = "+j" if y_sign > 0 else "-j"
    minus_y = "-j" if y_sign > 0 else "+j"
    verts, cols = [], []

    def quad(mask, corners):
        if not mask.any():
            return
        c = [np.stack([cx[mask], cy[mask], cz[mask]], -1) for (cx, cy, cz) in corners]
        verts.append(np.stack(c, 1))
        cols.append(np.repeat(colour[mask][:, None, :], 4, 1))
    x1, y1, z1 = x_lo + v, y_lo + v, z_lo + v
    quad(nb["+x"], [(x1, y_lo, z_lo), (x1, y1, z_lo), (x1, y1, z1), (x1, y_lo, z1)])
    quad(nb["-x"], [(x_lo, y_lo, z_lo), (x_lo, y_lo, z1), (x_lo, y1, z1), (x_lo, y1, z_lo)])
    quad(nb[plus_y], [(x_lo, y1, z_lo), (x_lo, y1, z1), (x1, y1, z1), (x1, y1, z_lo)])
    quad(nb[minus_y], [(x_lo, y_lo, z_lo), (x1, y_lo, z_lo), (x1, y_lo, z1), (x_lo, y_lo, z1)])
    quad(nb["+z"], [(x_lo, y_lo, z1), (x1, y_lo, z1), (x1, y1, z1), (x_lo, y1, z1)])
    V = np.concatenate(verts).reshape(-1, 3).astype(np.float32)
    Cc = np.concatenate(cols).reshape(-1, 3).astype(np.float32)
    nq = len(V) // 4
    faces = np.arange(nq * 4, dtype=np.int32).reshape(nq, 4)
    attrs = {"colr": Cc[:, 0], "colg": Cc[:, 1], "colb": Cc[:, 2]}
    ob = K.mesh_from_arrays(name, V, faces, False, attrs)
    C.assign(ob, W.baked_material(name + "_m"))
    return ob


def build(opt):
    v = SIZES[opt]
    K.PERIOD = None
    # wall
    occ, tint, xs, nx, nz, nj = wall_occupancy(v)
    ix, jj, iz = np.nonzero(occ)
    xc = X0 + (ix + 0.5) * v
    zc = (iz + 0.5) * v
    yc = v - (jj + 0.5) * v
    rs = np.random.RandomState(4)
    cube_t = (hash01(ix * 7919 + jj * 104729 + iz * 1299709) - 0.5) * 0.30          # one tint per cube
    t = tint[ix, iz] + cube_t
    rgb = R.palette(xc, yc, zc, t)
    f = K.smoothstep(0.55, 0.97, zc / R.HW)
    f = np.maximum(f, (iz >= nz - 1).astype(np.float32))                                 # whole cubes darken, the very top is black
    f = np.round(f * 6.0) / 6.0                                                           # in steps, not a smear
    rgb = rgb * (1 - f)[:, None] + np.array([0.004, 0.003, 0.002], np.float32) * f[:, None]
    col = np.zeros(occ.shape + (3,), np.float32)
    col[ix, jj, iz] = rgb
    emit(occ, (X0, v, 0.0), v, -1, _flat(col, occ), "wall")
    # rim
    rocc, rnx, rnj, rnz = rim_occupancy(v)
    rx, rj, rz = np.nonzero(rocc)
    rxc = X0 + (rx + 0.5) * v
    ryc = RIM_Y + (rj + 0.5) * v
    rzc = (rz + 0.5) * v
    rt = (hash01(rx * 31 + rj * 977 + rz * 15485863) - 0.5) * 0.24
    rrgb = R.palette(rxc, ryc, rzc, rt)
    rf = np.round(np.clip(K.smoothstep(0.6, 0.98, rzc / R.HR) * 0.6, 0, 1) * 5) / 5
    rrgb = rrgb * (1 - rf)[:, None] + np.array([0.004, 0.003, 0.002], np.float32) * rf[:, None]
    rcol = np.zeros(rocc.shape + (3,), np.float32)
    rcol[rx, rj, rz] = rrgb
    emit(rocc, (X0, RIM_Y, 0.0), v, +1, _flat(rcol, rocc), "rim")
    # floor, as before
    fx = np.arange(-3.6, 3.6, R.STEP).astype(np.float32)
    fy = np.arange(-0.2, R.FLOOR_END + 0.1, R.STEP).astype(np.float32)
    FX, FY = fx[:, None] * np.ones((1, len(fy)), np.float32), fy[None, :] * np.ones((len(fx), 1), np.float32)
    fz = K.quantise(0.012 * K.fbm(FX, FY, 0.2, 3, 41) + 0.02 * K.fbm(FX, FY, 0.8, 3, 42)).astype(np.float32)
    fl = K.grid_mesh("floor", fz, float(fx[0]), float(fy[0]), R.STEP, W.with_colour({}, W.dirt_rgb(FX, FY)))
    C.assign(fl, W.baked_material("dirt_baked"))
    rs2 = np.random.RandomState(3)
    pts = [(rs2.uniform(-3.4, 3.4), rs2.uniform(0.05, 2.8), -0.01) for _ in range(120)]
    sizes = [0.02 + rs2.rand() ** 2.4 * 0.08 for _ in pts]
    K.rubble("pebbles", pts, sizes, 6, K.cave_material("pebble", 9, veins=False), 1, True)


def _flat(col, occ):
    """Per-voxel colours in the order np.nonzero(occ) gives them."""
    ix, jj, iz = np.nonzero(occ)
    return col[ix, jj, iz]


def voxels_cmd():
    out = args[1]
    samples = 24
    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=")[1])
    rows = [[], []]
    R.build = build
    for option in (1, 2, 3, 4):
        img, feet, px = R.render_panel(option, samples, True)
        rows[0].append(R.compose(img, feet, True, px))
        rows[1].append(R.compose(img, feet, False, px))
        print("panel", option, flush=True)
    sheet = np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)
    C.save_rgba(sheet, out)
    C.save_rgba(np.repeat(np.repeat(sheet, 2, 0), 2, 1), out.replace(".png", "_2x.png"))
    print("saved", out, sheet.shape)


if args[0] == "voxels":
    voxels_cmd()
