"""Mock-up: sculpted cave rock voxelised at 1/32 u (owner's cube size), two variants, floor at 1/32 too.

    set KIT_ART_SCALE=1.4286
    blender -b --python tools/blender/mine_rock32.py -- rock32 <out.png> [--samples=24]

The wall face is a depth field d(x, z) in cubes (1-6 deep): domain-warped fBm plus a few soft strata and Voronoi cracks, sampled on the cube grid;
the top edge is ragged (own height per column), tints are per cube, the top fades to black in whole-cube steps.
  (a) rounded and lumpy      (b) sharper, columnar and jagged (ridged noise stretched vertically, deep vertical and diagonal cracks)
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
import mine_voxel_options as V  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
v = 1.0 / 32.0
X0, X1 = V.X0, V.X1


def n01(x, z, scale, octaves, seed):
    return np.clip(K.fbm(x, z, scale, octaves, seed) * 0.5 + 0.5, 0, 1)


def voronoi_edge(x, z, sx, sz, ang, stretch, seed):
    """Distance-like value near the borders of stretched Voronoi cells (0 on a crack), cells long along `ang`."""
    rs = np.random.RandomState(seed)
    import math
    a = math.radians(ang)
    pts = [(gx + rs.uniform(0, sx), gz + rs.uniform(0, sz)) for gx in np.arange(X0 - sx, X1 + sx, sx) for gz in np.arange(-sz, 2.2, sz)]
    d1 = np.full(x.shape, 9.0, np.float32)
    d2 = np.full(x.shape, 9.0, np.float32)
    for (px, pz) in pts:
        dx, dz = x - px, z - pz
        u = (dx * math.cos(a) + dz * math.sin(a)) / stretch
        w = -dx * math.sin(a) + dz * math.cos(a)
        d = np.sqrt(u * u + w * w)
        m1 = d < d1
        d2 = np.where(m1, d1, np.minimum(d2, d))
        d1 = np.where(m1, d, d1)
    return d2 - d1


def wall_fields(variant):
    nx = int((X1 - X0) / v)
    nz = int(round(R.HW * 1.25 / v))
    xs = X0 + (np.arange(nx) + 0.5) * v
    zs = (np.arange(nz) + 0.5) * v
    X, Z = xs[:, None] * np.ones((1, nz), np.float32), zs[None, :] * np.ones((nx, 1), np.float32)
    X, Z = X.astype(np.float32), Z.astype(np.float32)
    wx = X + 0.28 * K.fbm(X, Z, 0.7, 3, 31)          # domain warp
    wz = Z + 0.22 * K.fbm(X, Z, 0.9, 3, 32)
    if variant == 1:    # rounded, lumpy
        base = n01(wx * 1.0, wz * 1.4, 0.8, 4, 41)
        d = 0.15 * base + 0.05 * n01(wx, wz, 0.25, 2, 42)
        cr = voronoi_edge(wx, wz, 0.9, 0.9, 60.0, 1.3, 7)
        d -= 0.05 * np.clip(1 - cr / 0.07, 0, 1)
    else:               # sharp, columnar
        col = np.abs(K.fbm(wx * 3.2, wz * 0.55, 1.0, 3, 43))                # ridged, long vertical ridges
        base = 1.0 - np.clip(col * 1.6, 0, 1)
        d = 0.14 * base + 0.06 * n01(wx * 2.0, wz * 0.7, 0.5, 2, 44)
        cr = voronoi_edge(wx, wz, 0.55, 1.1, 80.0, 2.4, 9)
        d -= 0.11 * np.clip(1 - cr / 0.05, 0, 1)
        cr2 = voronoi_edge(wx, wz, 0.8, 0.9, 35.0, 2.2, 10)
        d -= 0.06 * np.clip(1 - cr2 / 0.04, 0, 1)
    strata = 0.022 * np.sin(Z * 11.0 + 3.0 * n01(X, Z, 0.8, 2, 45))        # a few soft strata
    d = np.clip(d + strata + 0.02 * Z, 0.0, 0.2)
    n = np.round(d / v).astype(int)
    # ragged top edge: each column has its own height
    ht = R.HW * (0.92 + 0.25 * (n01(xs, xs * 0 + 5.0, 0.6, 3, 46) - 0.5) * 2)
    if variant == 2:
        ht = ht + 0.22 * (np.sin(xs * 37.0 + 1.7) * 0.5 + 0.5) * (n01(xs, xs * 0 + 8.0, 0.25, 2, 47) > 0.5)
    ntop = np.clip(np.round(ht / v).astype(int), 4, nz)
    if SPECS is not None:
        hx = (Z * (prot > 0.02)).max(axis=1)
        ntop = np.clip(np.maximum(ntop, np.round(hx / v).astype(int) + 1), 4, nz)
    tint = 0.16 * (n01(X, Z, 0.5, 3, 48) - 0.5) * 2 + 0.07 * np.sin(Z * 9.0)
    return n, ntop, tint, nx, nz, xs


def wall(variant):
    n, ntop, tint, nx, nz, xs = wall_fields(variant)
    nj = 6 + int(0.5 / v)
    j = np.arange(nj)[None, :, None]
    iz = np.arange(nz)[None, None, :]
    occ = (j >= (1 + n)[:, None, :]) & (iz < ntop[:, None, None])
    ix, jj, kz = np.nonzero(occ)
    xc = X0 + (ix + 0.5) * v
    zc = (kz + 0.5) * v
    yc = v - (jj + 0.5) * v
    cube_t = (V.hash01(ix * 7919 + jj * 104729 + kz * 1299709) - 0.5) * 0.30
    rgb = R.palette(xc, yc, zc, tint[ix, kz] + cube_t)
    fr = (kz + 0.5) / ntop[ix]
    f = np.round(K.smoothstep(0.55, 0.97, fr) * 6.0) / 6.0
    f = np.maximum(f, (kz >= ntop[ix] - 1).astype(np.float32))
    rgb = rgb * (1 - f)[:, None] + np.array([0.004, 0.003, 0.002], np.float32) * f[:, None]
    col = np.zeros(occ.shape + (3,), np.float32)
    col[ix, jj, kz] = rgb
    V.emit(occ, (X0, v, 0.0), v, -1, V._flat(col, occ), "wall")


def rim(variant):
    nx = int((X1 - X0) / v)
    nj = int(0.55 / v)
    xs = X0 + (np.arange(nx) + 0.5) * v
    js = (np.arange(nj) + 0.5) * v
    X, J = xs[:, None] * np.ones((1, nj), np.float32), js[None, :] * np.ones((nx, 1), np.float32)
    fld = n01(X * (1.0 if variant == 1 else 2.2), J * 1.6, 0.6, 4, 51)
    hh = np.round(R.HR * np.clip(0.25 + 1.1 * fld, 0, 1) / v).astype(int)
    if variant == 2:
        hh = np.round(hh * (0.6 + 0.4 * (np.abs(K.fbm(X * 3.0, J * 0.8, 0.7, 2, 52)) * 1.3 > 0.3))).astype(int)
    j0 = np.round(0.14 * n01(xs, xs * 0 + 2.0, 0.5, 3, 53) / v).astype(int)       # ragged front edge
    jj = np.arange(nj)[None, :]
    keep = (jj >= j0[:, None]) & (np.arange(nj)[None, :] < nj - np.round(0.1 * n01(xs, xs * 0 + 4.0, 0.4, 2, 54) / v).astype(int)[:, None])
    nzr = int(round(R.HR / v)) + 1
    occ = (np.arange(nzr)[None, None, :] < hh[:, :, None]) & keep[:, :, None]
    rx, rj, rz = np.nonzero(occ)
    rxc, ryc, rzc = X0 + (rx + 0.5) * v, R.FLOOR_END + (rj + 0.5) * v, (rz + 0.5) * v
    rt = (V.hash01(rx * 31 + rj * 977 + rz * 15485863) - 0.5) * 0.28
    rgb = R.palette(rxc, ryc, rzc, rt)
    rf = np.round(np.clip(K.smoothstep(0.6, 0.98, rzc / R.HR) * 0.6, 0, 1) * 5) / 5
    rgb = rgb * (1 - rf)[:, None] + np.array([0.004, 0.003, 0.002], np.float32) * rf[:, None]
    col = np.zeros(occ.shape + (3,), np.float32)
    col[rx, rj, rz] = rgb
    V.emit(occ, (X0, R.FLOOR_END, 0.0), v, +1, V._flat(col, occ), "rim")


def floor32():
    nx = int((X1 - X0) / v)
    ny = int((R.FLOOR_END + 0.05) / v)
    xs = X0 + (np.arange(nx) + 0.5) * v
    ys = -0.05 + (np.arange(ny) + 0.5) * v
    X, Y = xs[:, None] * np.ones((1, ny), np.float32), ys[None, :] * np.ones((nx, 1), np.float32)
    f1, f2 = n01(X, Y, 0.35, 3, 61), n01(X, Y, 0.12, 2, 62)
    h = 1 + (f1 > 0.62).astype(int) + (f1 > 0.8).astype(int)
    peb = V.hash01((np.arange(nx)[:, None] * 73856 + np.arange(ny)[None, :] * 19349).astype(np.int64)) > 0.965
    h = h + peb.astype(int)
    z = np.arange(3 + 1)[None, None, :]
    occ = z < h[:, :, None]                                             # j axis = y here
    ix, jy, kz = np.nonzero(occ)
    rgb = W.dirt_rgb((X0 + (ix + 0.5) * v).astype(np.float32), (-0.05 + (jy + 0.5) * v).astype(np.float32))
    rgb = rgb * (1 + (V.hash01(ix * 31337 + jy * 7727 + kz * 911) - 0.5) * 0.35)[:, None]
    pb = peb[ix, jy] & (kz == h[ix, jy] - 1)
    rgb[pb] = R.palette((X0 + (ix[pb] + 0.5) * v), (-0.05 + (jy[pb] + 0.5) * v), (kz[pb] + 0.5) * v, np.zeros(pb.sum(), np.float32)) * 0.9
    col = np.zeros(occ.shape + (3,), np.float32)
    col[ix, jy, kz] = rgb
    V.emit(occ, (X0, -0.05, -v), v, +1, V._flat(col, occ), "floor")


def build(variant):
    K.PERIOD = None
    wall(variant)
    rim(variant)
    floor32()


def rock32_cmd():
    out = args[1]
    samples = 24
    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=")[1])
    rows = [[], []]
    R.build = build
    for variant in (1, 2):
        img, feet, px = R.render_panel(variant, samples, True)
        rows[0].append(R.compose(img, feet, True, px))
        rows[1].append(R.compose(img, feet, False, px))
        print("panel", variant, flush=True)
    sheet = np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)
    C.save_rgba(sheet, out)
    C.save_rgba(np.repeat(np.repeat(sheet, 2, 0), 2, 1), out.replace(".png", "_2x.png"))
    print("saved", out, sheet.shape)


if args[0] == "rock32":
    rock32_cmd()


# --- b2: b's columnar rock with buttresses jutting onto the floor, deeper relief, trimmed top, fewer pebbles ----------------------------------------

P = 30   # empty slices in front of the wall line that a protrusion may use (0.8 u)


SPECS = None


def buttress_field(X, Z, specs):
    import math
    reach = np.zeros_like(X)
    for sp in specs:
        lean = math.tan(math.radians(sp.get('lean', 0.0)))
        for (dx, w, r, hp) in sp['cols']:
            cx = sp['x'] + dx + lean * Z
            fl = 1.0 + 0.7 * np.clip(1 - Z / hp, 0, 1) ** 2                  # flares at the foot, merging into the wall
            u = (X - cx) / (w / 2 * fl)
            prof = np.sqrt(np.clip(1 - u * u, 0, 1)) ** 0.6
            rz = r * np.clip(1 - (Z / hp) ** 1.5 * sp.get('taper', 0.55), 0.15, 1)
            hpz = hp + sp.get('jag', 0.15) * (n01(X * 4.0, X * 0 + 3.0, 0.3, 2, 90) - 0.5) * 2
            top = 1 - K.smoothstep(0.78, 1.0, Z / hpz) * 0.9                  # the top breaks up
            rough = 0.7 + 0.6 * n01(X * 5.0, Z * 1.6, 0.4, 3, 81)
            val = rz * prof * (Z < hpz) * top * rough
            if sp['kind'] == 'split':                                          # two cracks, 1-2 cubes wide, one diagonal
                val = np.where(np.abs(X - (cx + 0.03 + 0.14 * (Z / hp - 0.5))) < 0.04, 0.0, val)
                val = np.where(np.abs(X - (cx - 0.12) - 0.25 * (Z - 0.4)) < 0.03, 0.0, val)
                val = np.where(X > cx + 0.03, val * 0.7, val)
            reach = np.maximum(reach, val)
    return reach.astype(np.float32)


def wall_b2():
    nx = int((X1 - X0) / v)
    nz = int(round(R.HW * 1.25 / v))
    xs = X0 + (np.arange(nx) + 0.5) * v
    zs = (np.arange(nz) + 0.5) * v
    X, Z = (xs[:, None] * np.ones((1, nz))).astype(np.float32), (zs[None, :] * np.ones((nx, 1))).astype(np.float32)
    wx = X + 0.28 * K.fbm(X, Z, 0.7, 3, 31)
    wz = Z + 0.22 * K.fbm(X, Z, 0.9, 3, 32)
    col = np.abs(K.fbm(wx * 3.2, wz * 0.55, 1.0, 3, 43))
    base = 1.0 - np.clip(col * 1.6, 0, 1)
    d = 0.26 * base + 0.10 * n01(wx * 2.0, wz * 0.7, 0.5, 2, 44)
    cr = voronoi_edge(wx, wz, 0.55, 1.1, 80.0, 2.4, 9)
    d -= 0.20 * np.clip(1 - cr / 0.06, 0, 1)
    cr2 = voronoi_edge(wx, wz, 0.8, 0.9, 35.0, 2.2, 10)
    d -= 0.10 * np.clip(1 - cr2 / 0.045, 0, 1)
    d = np.clip(d + 0.022 * np.sin(Z * 11.0 + 3.0 * n01(X, Z, 0.8, 2, 45)) + 0.03 * Z, 0.0, 0.38)
    n = np.round(d / v).astype(int)
    # the wall line wanders +-0.15 u
    wander = 0.15 * K.fbm(X, X * 0 + 11.0, 1.4, 3, 71)
    if SPECS is not None:
        prot = buttress_field(X, Z, SPECS)
    else:
        # buttresses: every 0.9-1.8 u, 0.2-0.6 u wide, reaching 0.3-0.5 u onto the floor, some full height, some shoulders that taper
        rs = np.random.RandomState(77)
        prot = np.zeros_like(X)
        x = X0 + 0.2
        while x < X1:
            x += rs.uniform(0.9, 1.8)
            w, r = rs.uniform(0.2, 0.6), rs.uniform(0.3, 0.5)
            hp = R.HW * 1.15 if rs.rand() < 0.4 else rs.uniform(0.5, 1.0)
            u = (X - x) / (w / 2)
            prof = np.sqrt(np.clip(1 - u * u, 0, 1)) ** 0.7
            taper = np.clip(1 - (Z / hp) ** 1.6 * 0.65, 0, 1) * (Z < hp)
            jag = 0.8 + 0.4 * n01(X * 3.0, Z * 1.2, 0.5, 2, 80 + int(x * 10))
            prot = np.maximum(prot, r * prof * taper * jag)
    idx_ = np.arange(nx)[:, None] * 131 + np.arange(nz)[None, :] * 17
    jit = np.where(prot > 0.02, np.round((V.hash01(idx_) - 0.5) * 2.4), 0).astype(int)       # per-cube jaggedness along every contour
    n = n - np.round(prot / v).astype(int) - np.round(wander / v).astype(int) + jit
    xs1 = xs
    ht = R.HW * (0.92 + 0.25 * (n01(xs1, xs1 * 0 + 5.0, 0.6, 3, 46) - 0.5) * 2) + 0.22 * (np.sin(xs1 * 37.0 + 1.7) * 0.5 + 0.5) * (n01(xs1, xs1 * 0 + 8.0, 0.25, 2, 47) > 0.5)
    ntop = np.clip(np.round(ht / v).astype(int), 4, nz)
    tint = 0.16 * (n01(X, Z, 0.5, 3, 48) - 0.5) * 2 + 0.07 * np.sin(Z * 9.0)
    nj = P + 1 + 14 + 16
    j = np.arange(nj)[None, :, None]
    iz = np.arange(nz)[None, None, :]
    thick = np.round(16 - 14 * K.smoothstep(0.6, 1.0, (iz + 0.5) / ntop[:, None, None])).astype(int)    # the cap thins out: little top surface to see
    start = (P + 1 + n)[:, None, :]
    occ = (j >= start) & (j < start + thick) & (iz < ntop[:, None, None])
    if SPECS is not None:
        rsf = np.random.RandomState(5)
        for sp in SPECS:
            for _ in range(sp.get('fallen', 0)):
                xx = sp['x'] + rsf.uniform(-0.7, 0.7)
                i = int((xx - X0) / v)
                dd = sp['cols'][0][2] + rsf.uniform(0.05, 0.6)
                jf = int(P + 1 - round(dd / v))
                sx, sj, sz_ = (int(rsf.randint(1, 4)), int(rsf.randint(1, 3)), int(rsf.randint(1, 3))) if rsf.rand() < 0.4 else (1, 1, int(rsf.randint(1, 3)))
                for a_ in range(sx):
                    for b_ in range(sj):
                        for c_ in range(sz_):
                            if 0 <= i + a_ < nx and 0 <= jf - b_ < nj and not occ[i + a_, jf - b_, c_]:
                                occ[i + a_, jf - b_, c_] = True
    ix, jj, kz = np.nonzero(occ)
    xc, zc, yc = X0 + (ix + 0.5) * v, (kz + 0.5) * v, (P + 1) * v - (jj + 0.5) * v
    cube_t = (V.hash01(ix * 7919 + jj * 104729 + kz * 1299709) - 0.5) * 0.30
    rgb = R.palette(xc, yc, zc, tint[ix, kz] + cube_t)
    fr = (kz + 0.5) / ntop[ix]
    f = np.round(K.smoothstep(0.45, 0.95, fr) * 10.0) / 10.0
    f = np.maximum(f, (kz >= ntop[ix] - 2).astype(np.float32))
    rgb = rgb * (1 - f)[:, None] + np.array([0.0, 0.0, 0.0], np.float32) * f[:, None]
    colr = np.zeros(occ.shape + (3,), np.float32)
    colr[ix, jj, kz] = rgb
    V.emit(occ, (X0, (P + 1) * v, 0.0), v, -1, V._flat(colr, occ), "wall")


def rim_b2():
    Pr = 12
    nx = int((X1 - X0) / v)
    nj = int(0.55 / v)
    xs = X0 + (np.arange(nx) + 0.5) * v
    js = (np.arange(nj) + 0.5) * v
    X, J = (xs[:, None] * np.ones((1, nj))).astype(np.float32), (js[None, :] * np.ones((nx, 1))).astype(np.float32)
    fld = n01(X * 2.2, J * 1.6, 0.6, 4, 51)
    hh = np.round(R.HR * np.clip(0.25 + 1.1 * fld, 0, 1) / v).astype(int)
    hh = np.round(hh * (0.6 + 0.4 * (np.abs(K.fbm(X * 3.0, J * 0.8, 0.7, 2, 52)) * 1.3 > 0.3))).astype(int)
    lump = np.zeros(nx)
    rs = np.random.RandomState(91)
    x = X0 + 0.3
    while x < X1:
        x += rs.uniform(0.8, 1.7)
        w, r = rs.uniform(0.3, 0.7), rs.uniform(0.15, 0.3)
        lump = np.maximum(lump, r * np.sqrt(np.clip(1 - ((xs - x) / (w / 2)) ** 2, 0, 1)))
    jfront = Pr + np.round(0.1 * n01(xs, xs * 0 + 2.0, 0.5, 3, 53) / v).astype(int) - np.round(lump / v).astype(int)
    jj = np.arange(Pr + nj)[None, :]
    hcol = hh[:, np.clip(jj[0] - Pr, 0, nj - 1)]
    nzr = int(round(R.HR / v)) + 1
    occ = (np.arange(nzr)[None, None, :] < hcol[:, :, None]) & (jj >= jfront[:, None])[:, :, None]
    rx, rj, rz = np.nonzero(occ)
    rxc, ryc, rzc = X0 + (rx + 0.5) * v, R.FLOOR_END - Pr * v + (rj + 0.5) * v, (rz + 0.5) * v
    rt = (V.hash01(rx * 31 + rj * 977 + rz * 15485863) - 0.5) * 0.28
    rgb = R.palette(rxc, ryc, rzc, rt)
    rf = np.round(np.clip(K.smoothstep(0.6, 0.98, rzc / R.HR) * 0.6, 0, 1) * 5) / 5
    rgb = rgb * (1 - rf)[:, None]
    colr = np.zeros(occ.shape + (3,), np.float32)
    colr[rx, rj, rz] = rgb
    V.emit(occ, (X0, R.FLOOR_END - Pr * v, 0.0), v, +1, V._flat(colr, occ), "rim")


def floor_b2():
    nx = int((X1 - X0) / v)
    ny = int((R.FLOOR_END + 0.05) / v)
    xs = X0 + (np.arange(nx) + 0.5) * v
    ys = -0.05 + (np.arange(ny) + 0.5) * v
    X, Y = (xs[:, None] * np.ones((1, ny))).astype(np.float32), (ys[None, :] * np.ones((nx, 1))).astype(np.float32)
    f1 = n01(X, Y, 0.35, 3, 61)
    h = 1 + (f1 > 0.62).astype(int) + (f1 > 0.8).astype(int)
    hsh = V.hash01((np.arange(nx)[:, None] * 73856 + np.arange(ny)[None, :] * 19349).astype(np.int64))
    p = 0.004 + 0.035 * np.exp(-np.maximum(Y, 0) / 0.4)                       # a third as many, clustered at the wall feet
    peb = hsh > (1 - p)
    peb = peb | (np.roll(peb, 1, 0) & (V.hash01(np.arange(nx * ny).reshape(nx, ny) * 7 + 3) > 0.5))
    h = h + peb.astype(int) + (peb & (V.hash01(np.arange(nx * ny).reshape(nx, ny) * 13 + 5) > 0.7)).astype(int)
    occ = np.arange(5)[None, None, :] < h[:, :, None]
    ix, jy, kz = np.nonzero(occ)
    rgb = W.dirt_rgb((X0 + (ix + 0.5) * v).astype(np.float32), (-0.05 + (jy + 0.5) * v).astype(np.float32))
    rgb = rgb * (1 + (V.hash01(ix * 31337 + jy * 7727 + kz * 911) - 0.5) * 0.35)[:, None]
    pb = peb[ix, jy] & (kz >= 1 + (f1[ix, jy] > 0.62) + (f1[ix, jy] > 0.8))
    rgb[pb] = R.palette(X0 + (ix[pb] + 0.5) * v, -0.05 + (jy[pb] + 0.5) * v, (kz[pb] + 0.5) * v, np.zeros(pb.sum(), np.float32)) * 0.9
    colr = np.zeros(occ.shape + (3,), np.float32)
    colr[ix, jy, kz] = rgb
    V.emit(occ, (X0, -0.05, -v), v, +1, V._flat(colr, occ), "floor")


def build_b2(variant):
    K.PERIOD = None
    if variant == 2:
        build(2)
        return
    wall_b2()
    rim_b2()
    floor_b2()


def b2_cmd():
    out = args[1]
    samples = 24
    rows = [[], []]
    R.build = build_b2
    for variant in (2, 3):
        img, feet, px = R.render_panel(variant, samples, True)
        rows[0].append(R.compose(img, feet, True, px))
        rows[1].append(R.compose(img, feet, False, px))
        print("panel", variant, flush=True)
    sheet = np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)
    C.save_rgba(sheet, out)
    C.save_rgba(np.repeat(np.repeat(sheet, 2, 0), 2, 1), out.replace(".png", "_2x.png"))
    print("saved", out, sheet.shape)


if args[0] == "b2":
    b2_cmd()


BUTT = [
    dict(kind='tall', x=-4.4, cols=[(0, 0.24, 0.3, 1.7)], taper=0.3),
    dict(kind='wide shoulder', x=-3.2, cols=[(0, 0.6, 0.4, 0.8)], taper=0.8),
    dict(kind='twin', x=-1.9, cols=[(-0.27, 0.24, 0.4, 1.55), (0.27, 0.22, 0.3, 1.1)]),
    dict(kind='lean', x=-0.5, cols=[(0, 0.38, 0.4, 1.4)], lean=12.0, taper=0.4),
    dict(kind='cluster', x=1.0, cols=[(-0.42, 0.22, 0.4, 1.5), (0.0, 0.3, 0.34, 0.9), (0.4, 0.2, 0.24, 0.5)]),
    dict(kind='split', x=2.4, cols=[(0, 0.55, 0.4, 1.7)], taper=0.4),
    dict(kind='broken', x=3.6, cols=[(0, 0.4, 0.38, 0.95)], jag=0.3, fallen=18, taper=0.25),
    dict(kind='single', x=4.6, cols=[(0, 0.45, 0.4, 1.75)], taper=0.5),
]
SHEET_B = [
    dict(kind='broken', x=-4.2, cols=[(0, 0.4, 0.38, 1.0)], jag=0.3, fallen=18, taper=0.25),
    dict(kind='wide', x=-3.0, cols=[(0, 0.6, 0.4, 1.5)], taper=0.5),
    dict(kind='narrow rib', x=-1.8, cols=[(0, 0.2, 0.3, 1.3)], taper=0.3),
    dict(kind='low shoulder', x=-0.6, cols=[(0, 0.5, 0.35, 0.55)], taper=0.7),
    dict(kind='lean other way', x=0.8, cols=[(0, 0.36, 0.4, 1.4)], lean=-12.0, taper=0.4),
    dict(kind='twin', x=2.4, cols=[(-0.25, 0.22, 0.38, 1.4), (0.25, 0.24, 0.32, 1.0)]),
    dict(kind='cluster', x=4.0, cols=[(-0.4, 0.2, 0.3, 1.2), (0.0, 0.3, 0.4, 1.6), (0.4, 0.22, 0.25, 0.7)]),
]


def sheet_cmd():
    """Two panels of wall face with the buttresses in daylight (no hero): the first six of BUTT, then SHEET_B."""
    global X0, X1, SPECS
    out = args[1]
    X0, X1 = -5.0, 5.0
    V.X0, V.X1 = X0, X1
    R.PW, R.PH, R.SHIFT = 760, 470, 1.5
    R.ORIGIN_UP = 230
    R.build = build_b2
    panels = []
    for specs in (BUTT[:7], SHEET_B):
        SPECS = specs
        img, feet, px = R.render_panel(3, 20, False)
        a = img[..., 3:4]
        o = np.ones((R.PH, R.PW, 4), np.float32)
        o[..., :3] = img[..., :3] * a + np.array([0.02, 0.03, 0.025], np.float32) * (1 - a)
        panels.append(o)
    sheet = np.concatenate(panels, axis=0)
    C.save_rgba(sheet, out)
    print("saved", out, sheet.shape)


def buttresses_cmd():
    global X0, X1, SPECS
    out = args[1]
    X0, X1 = -5.0, 5.0
    V.X0, V.X1 = X0, X1
    SPECS = BUTT
    R.PW, R.PH, R.SHIFT = 760, 470, 1.5
    R.TORCH_R = 460
    import mine_rock_options as R2
    R2.ORIGIN_UP = 230
    rows = [[], []]
    R.build = build_b2
    img, feet, px = R.render_panel(3, 20, True)
    rows[0].append(R.compose(img, feet, True, px))
    rows[1].append(R.compose(img, feet, False, px))
    sheet = np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)
    C.save_rgba(sheet, out)
    C.save_rgba(np.repeat(np.repeat(sheet, 2, 0), 2, 1), out.replace(".png", "_2x.png"))
    print("saved", out, sheet.shape)


if args[0] == "buttresses":
    buttresses_cmd()
if args[0] == "bsheet":
    sheet_cmd()
