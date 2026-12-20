"""Kit v4 floors with real depth (owner 2026-12-19: keep the planks and the terracotta tiles, "far more 3d").

Built straight on the kit's voxel lattice (kit3_pieces: GV = 1/66 unit across, VZ = 1 sheet px high) as height fields,
not as solids sampled down: the depth here is a few px, and sampling thin solids onto the lattice flattened it (the
old floors' gaps and nail heads were thinner than one voxel). Every pattern repeats every cell (66 x 66 voxels), so
cells meet without a seam.

    planks      boards 10 voxels wide on 1-voxel gaps down to a dark subfloor, one or two butt joints per board row,
                each board length at its own height (a step of 1-3 px at a joint), rounded and worn edges, a slight
                warp, wood grain and knots, nail heads at the board ends
    flagstone   grey flags of many sizes (a random ashlar, edges warped), each at its own height and tilt
                with a rough face and chipped rims, on mortar joints sunk 4 px; the cell's edges run through stones,
                so its piece reaches a voxel past them on every side (sprites overlap: no seam line across a stone);
                three variants (flagstone, flagstone2, flagstone3) share the slabs along the cell's edges, so cells
                can mix them in any order
    tiles       handmade terracotta, four by four a cell, each tile a flat face at its own height with
                rounded, chipped edges on grout joints sunk 3 px; a pitted face, burnt and pale tiles among the rest

    field(kind, own_rects, offset)             a field kit3_render.make_objects and kit4_voxel.cut_object can draw:
                                                label 1 over the piece's own rects, label 2 (context) round it
"""
import math

import numpy as np

import kit3_pieces as P

GV, VZ = P.GV, P.VZ
N = 66                      # voxels per cell (one pattern period)
AREA = 1.5                  # the field covers -AREA..AREA in x and y (the piece's cell and a ring of context)


def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float64) / 255.0


def _noise(shape_n, seed, freqs=((1, 2), (2, 3), (3, 5)), amp=(1.0, 0.6, 0.35)):
    """Smooth periodic noise on the N x N torus (a sum of waves with whole periods), about -1..1."""
    rng = np.random.default_rng(seed)
    u = np.arange(shape_n)[:, None] / shape_n * 2 * np.pi
    v = np.arange(shape_n)[None, :] / shape_n * 2 * np.pi
    out = np.zeros((shape_n, shape_n))
    tot = 0.0
    for (f0, f1), a in zip(freqs, amp):
        for _ in range(2):
            fx, fy = rng.integers(-f1, f1 + 1, 2)
            if fx == 0 and fy == 0:
                fx = f0
            out += a * np.sin(fx * u + fy * v + rng.uniform(0, 2 * np.pi))
            tot += a
    return out / tot * 1.6


def _hash2(shape_n, seed):
    rng = np.random.default_rng(seed)
    return rng.random((shape_n, shape_n))


# ---------------------------------------------------------------------------------------------------------------
# Planks
# ---------------------------------------------------------------------------------------------------------------
def planks_cell(seed=11):
    """(top px, colour rgb 0..1 per column, floor px) of one cell: arrays N x N indexed [x, y]."""
    rng = np.random.default_rng(seed)
    top = np.zeros((N, N), np.int32)
    col = np.zeros((N, N, 3))
    # (the gap is the first voxel row of each board row: the cell's front and back edges run along a gap, where the
    # seam between two cells' sprites hides; the board walls hanging under the front edge are covered by the cell in
    # front)
    base = _rgb("#7a5536")
    sub = _rgb("#1a120c")
    gap_top = -6
    rows = 6
    w = N // rows            # 11: a 1-voxel gap and a 10-voxel board
    wear = _noise(N, seed + 1, freqs=((2, 5), (4, 7), (6, 9)))
    pit = _hash2(N, seed + 2)
    for r in range(rows):
        y0 = r * w
        nj = 1 if r % 3 != 1 else 2
        js = sorted(int(x) for x in rng.choice(np.arange(N), nj, replace=False)) if nj == 1 else None
        if nj == 2:
            a = int(rng.integers(0, N))
            js = sorted([a, (a + int(rng.integers(26, 40))) % N])
        # segments between joints (on the torus)
        segs = []
        for k, j in enumerate(js):
            j1 = js[(k + 1) % len(js)] + (N if k + 1 >= len(js) else 0)
            segs.append((j + 1, j1))          # x from j+1 to j1-1 is board; j1 is the next joint
        for (a, b) in segs:
            off = int(rng.choice([-1, -1, 0, 0, 0, 1]))
            tilt = rng.uniform(-1.1, 1.1)      # px over the length (a warped board)
            bright = 1.0 + rng.uniform(-0.16, 0.14)        # (drawn before the tint: the previews' boards)
            tone = base * bright * np.array([1.0, 1.0 + rng.uniform(-0.05, 0.04), 1.0 + rng.uniform(-0.08, 0.06)])
            ph = rng.uniform(0, 2 * np.pi)
            knot = (rng.uniform(a + 6, b - 6), rng.uniform(2.5, 7.5)) if (b - a > 20 and rng.random() < 0.6) else None
            L = b - a
            for xx in range(a, b):
                x = xx % N
                t = (xx - a) / max(1, L - 1)
                for k in range(1, w):
                    y = y0 + k
                    h = off + int(round(tilt * (t - 0.5)))
                    # rounded long edges (the board's two outer voxels), worn deeper in places
                    if k in (1, w - 1):
                        h -= 1 + (1 if wear[x, y] > 0.8 else 0)
                    # rounded ends at the joints
                    if xx in (a, b - 1):
                        h -= 1 + (1 if wear[x, y] > 0.7 else 0)
                    if pit[x, y] > 0.985:
                        h -= 1
                    # grain: streaks along the board, wavering; darker late wood lines
                    g = math.sin(k * 1.9 + ph + 0.35 * math.sin(xx * 0.21 + ph * 2))
                    c = tone * (1.0 + 0.07 * g)
                    if abs(math.sin(k * 0.95 + ph * 3 + 0.5 * math.sin(xx * 0.13 + ph))) < 0.12:
                        c = c * 0.86
                    if knot is not None:
                        d = math.hypot((xx - knot[0]) / 1.8, (k - knot[1]) / 1.1)
                        if d < 1.0:
                            c = tone * 0.66
                            if d < 0.6:
                                h -= 1
                        elif d < 2.2:
                            c = c * (0.82 + 0.08 * d)
                    top[x, y] = h
                    col[x, y] = c
            # nail heads: two at each end, over the joist line under the joint
            for xx in (a + 2, b - 3):
                for k in (3, w - 3):
                    x, y = xx % N, y0 + k
                    top[x, y] = off + int(round(tilt * (((xx - a) / max(1, L - 1)) - 0.5)))
                    col[x, y] = _rgb("#2c2725")
        # the gap row and the joints: subfloor
        top[:, y0] = gap_top
        col[:, y0] = sub
        for j in js:
            top[j, y0:y0 + w] = gap_top
            col[j, y0:y0 + w] = sub
    floor = np.full((N, N), gap_top - 1, np.int32)
    return top, col, floor


# ---------------------------------------------------------------------------------------------------------------
# Terracotta tiles
# ---------------------------------------------------------------------------------------------------------------
TILE_EDGES = (0, 16, 33, 49)     # four tiles a cell (66 voxels: 16, 17, 16, 17)


def terracotta_cell(seed=23):
    """Handmade clay tiles, four by four a cell: each a flat face with rounded edges at its own height, on
    sunk grout joints 2 voxels wide; chipped edges, pitted face, burnt and pale tiles among the rest."""
    from scipy import ndimage
    rng = np.random.default_rng(seed)
    clay = _rgb("#a24f30")
    grout = _rgb("#7d7264")
    ii, jj = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    ti = np.searchsorted(TILE_EDGES, ii, side="right") - 1
    tj = np.searchsorted(TILE_EDGES, jj, side="right") - 1
    lab = ti * 4 + tj
    big = np.tile(lab, (3, 3))
    edge = np.zeros(big.shape, bool)
    for ax in (0, 1):
        for s in (-1, 1):
            edge |= np.roll(big, s, ax) != big
    # (both sides: a joint is the last voxel of one tile and the first of the next)
    d = ndimage.distance_transform_edt(~edge)[N:2 * N, N:2 * N]
    top = np.zeros((N, N), np.int32)
    col = np.zeros((N, N, 3))
    rough = _noise(N, seed + 3, freqs=((3, 6), (5, 9), (8, 12)))
    pit = _hash2(N, seed + 4)
    chip = _noise(N, seed + 5, freqs=((4, 7), (6, 10), (9, 13)))
    mottle = _noise(N, seed + 7, freqs=((3, 5), (4, 8), (7, 11)))
    fine = _hash2(N, seed + 8)
    for s in range(16):
        m = lab == s
        off = int(rng.choice([-1, 0, 0, 0, 0, 1]))     # (owner 2026-12-20: "slightly less 3d")
        ax_, ay_ = rng.uniform(-0.035, 0.035, 2)
        cx, cy = ii[m].mean(), jj[m].mean()
        kind = rng.random()
        k = 1.0 + rng.uniform(-0.10, 0.10)
        tint = np.array([1.0, 1.0 + rng.uniform(-0.06, 0.06), 1.0 + rng.uniform(-0.08, 0.08)])
        if kind < 0.18:
            k *= 0.78                     # burnt (fired hotter)
            tint = tint * np.array([0.95, 0.88, 0.9])
        elif kind > 0.86:
            k *= 1.12                     # pale (fired cooler)
            tint = tint * np.array([1.0, 1.08, 1.1])
        tone_s = clay * k * tint
        # a flat face at its own height (a hair of tilt), its rim rounded down into the joint
        h = off + 0.3 + ax_ * (ii - cx) + ay_ * (jj - cy)
        dd = d - np.clip(chip - 0.6, 0, None) * 3.0
        h = h - np.where(dd < 1.5, 1.0, np.where(dd < 2.5, 0.6, 0.0))
        h = h - (pit > 0.98) * 1.0
        t = np.round(h).astype(np.int32)
        c = tone_s[None, None, :] * (1.0 + 0.04 * mottle + 0.04 * (fine - 0.5))[..., None]
        c = c * np.where(dd < 2.5, 0.92, 1.0)[..., None]                 # darker rim
        c = c * np.where((pit > 0.98), 0.75, 1.0)[..., None]
        top[m] = t[m]
        col[m] = c[m]
    joint = d < 1.0          # (2 voxels: the last voxel of one tile and the first of the next)
    top[joint] = (-3 + np.round(0.4 * rough)).astype(np.int32)[joint]
    col[joint] = (grout[None, None, :] * (1.0 + 0.08 * mottle)[..., None])[joint]
    floor = np.full((N, N), -5, np.int32)
    # (a cell's edges run down the middle of joints: the seam between two cells' sprites hides in the joint, and the
    # tile walls hanging under the front edges are covered by the cells in front)
    return top, col, floor


# ---------------------------------------------------------------------------------------------------------------
# Flagstones
# ---------------------------------------------------------------------------------------------------------------
def _ashlar(rng, units=6, taken=None):
    """A random ashlar on the units x units torus: big slabs (2 x 2 to 3 x 2 units) placed wherever they fit, in a
    random order, then the holes filled with 2 x 1 and 1 x 1 slabs, so joints stagger and no joint line runs far.
    taken: units already covered (left as they are). Returns [(ux, uy, w, h)] in units (they may wrap round)."""
    occ = np.zeros((units, units), bool) if taken is None else taken.copy()
    out = []

    def fits(i, j, w, h):
        return not any(occ[(i + a) % units, (j + b) % units] for a in range(w) for b in range(h))

    def put(i, j, w, h):
        for a in range(w):
            for b in range(h):
                occ[(i + a) % units, (j + b) % units] = True
        out.append((i, j, w, h))

    cells = [(i, j) for i in range(units) for j in range(units)]
    for shapes in (((3, 2), (2, 3), (2, 2)), ((2, 1), (1, 2)), ((1, 1),)):
        for k in rng.permutation(len(cells)):
            i, j = cells[k]
            for (w, h) in [shapes[q] for q in rng.permutation(len(shapes))]:
                if fits(i, j, w, h):
                    put(i, j, w, h)
                    break
    return out


FLAG_VARIANTS = 3


def _flag_labels(seed, variant):
    """Slab labels of a flagstone variant (N x N), owner 2026-12-20: "try combining 3 different ones" (against the
    repeat of one pattern). The slabs lie on a 6 x 6 grid of units (10 to 14 voxels), turned so the cell's edges run
    down the middle of unit row 0 and unit column 0: whatever lies near an edge is in those units. Variant 0
    is a random ashlar. The others keep, from it, the slab over the corner unit whole and every other slab that
    reaches row 0 or column 0 either whole or cut down to its units there (the same label, so the same height, tilt
    and colour), and lay the rest anew; so every variant has the same stones along the cell's edges and any variant
    meets any other there."""
    rng = np.random.default_rng(seed)
    ue = (0, 14, 24, 35, 45, 56, 66)     # unit edges: unit 0 a little wider, so the cell's edge, down its middle, is 7
    roll = (N - 7, N - 7)               # voxels from any slab cut there (a cut's rounded rim stays off the edge)
    wx = _noise(N, seed + 1, freqs=((2, 4), (3, 6), (5, 8))) * 1.1
    wy = _noise(N, seed + 2, freqs=((2, 4), (3, 6), (5, 8))) * 1.1
    ii, jj = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    src = (np.round(ii + wx).astype(int) % N, np.round(jj + wy).astype(int) % N)

    def units_of(r):
        ux, uy, w, h = r
        return {((ux + a) % 6, (uy + b) % 6) for a in range(w) for b in range(h)}

    def draw(stones):
        lab = np.zeros((N, N), np.int32)
        for k, us in stones:
            for (x, y) in us:
                lab[ue[x]:ue[x + 1], ue[y]:ue[y + 1]] = k
        return np.roll(lab, roll, (0, 1))[src]

    base = [(k, units_of(r)) for k, r in enumerate(_ashlar(rng))]
    if variant == 0:
        return draw(base)
    rv = np.random.default_rng((seed, variant))
    kept = []
    for k, us in base:
        edge = {c for c in us if c[0] == 0 or c[1] == 0}
        if not edge:
            continue
        if (0, 0) in us or rv.random() < 0.35:
            kept.append((k, us))
        else:
            kept.append((k, edge))
    taken = np.zeros((6, 6), bool)
    for _k, us in kept:
        for c in us:
            taken[c] = True
    new = [(100 * variant + q, units_of(r)) for q, r in enumerate(_ashlar(rv, taken=taken))]
    return draw(kept + new)


def flagstone_cell(seed=31, variant=0):
    """Flagstones of many sizes (owner 2026-12-20: "the individual stones different sizes though and 3d"): a random
    ashlar of slabs one to three units (10 to 14 voxels) a side, turned round the cell (so the cell's edges are no joint lines) and
    drawn through a wavy warp, each slab at its own height and tilt with a rough face, rounded chipped
    rims, on mortar joints sunk 4 px. Three variants (_flag_labels) that fit each other at every edge."""
    from scipy import ndimage
    stone, mortar = _rgb("#9a9284"), _rgb("#57514a")
    lab = _flag_labels(seed, variant)
    ii, jj = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    big = np.tile(lab, (3, 3))
    # the warp leaves a few crumbs of one slab inside its neighbour: they become mortar
    crumb = np.zeros(big.shape, bool)
    for s in np.unique(lab):
        cc, n = ndimage.label(big == s)
        sizes = ndimage.sum(np.ones(big.shape), cc, np.arange(1, n + 1))
        crumb |= np.isin(cc, np.arange(1, n + 1)[sizes < 30])
    edge = crumb.copy()
    for ax in (0, 1):
        for s in (-1, 1):
            edge |= np.roll(big, s, ax) != big
    d = ndimage.distance_transform_edt(~edge)[N:2 * N, N:2 * N]
    top = np.zeros((N, N), np.int32)
    col = np.zeros((N, N, 3))
    rough = _noise(N, seed + 3, freqs=((3, 6), (5, 9), (8, 12)))
    pit = _hash2(N, seed + 4)
    chip = _noise(N, seed + 5, freqs=((4, 7), (6, 10), (9, 13)))
    mottle = _noise(N, seed + 7, freqs=((3, 5), (4, 8), (7, 11)))
    fine = _hash2(N, seed + 8)
    for s in np.unique(lab):
        m = lab == s
        rng = np.random.default_rng((seed, 7, int(s)))      # (by the slab's label: a kept slab looks the same)
        off = int(rng.choice([-1, 0, 0, 0, 1, 1]))
        ax_, ay_ = rng.uniform(-0.05, 0.05, 2)
        cx, cy = rng.uniform(0, N, 2)                       # (the tilt's pivot, not the slab's middle: a cut-down
        dx = (ii - cx + N / 2) % N - N / 2                  # slab keeps its tilt; measured round the torus)
        dy = (jj - cy + N / 2) % N - N / 2
        warm = rng.uniform(-1.0, 1.0)                    # warmer (brown) or cooler (blue-grey), never purple
        tint = np.array([1.0 + 0.05 * warm, 1.0 + 0.015 * warm, 1.0 - 0.08 * warm])
        tone_s = stone * (1.0 + rng.uniform(-0.17, 0.15)) * tint
        h = off + 0.3 + np.clip(ax_ * dx + ay_ * dy, -1.2, 1.2) + 0.2 * rough
        dd = d - np.clip(chip - 0.7, 0, None) * 3.0
        h = h - np.where(dd < 1.6, 1.3, np.where(dd < 2.6, 0.6, 0.0))
        h = h - (pit > 0.975) * 1.0
        t = np.round(h).astype(np.int32)
        c = tone_s[None, None, :] * (1.0 + 0.06 * mottle + 0.05 * (fine - 0.5))[..., None]
        c = c * np.where(dd < 2.6, 0.9, 1.0)[..., None]
        c = c * np.where(pit > 0.975, 0.75, 1.0)[..., None]
        top[m] = t[m]
        col[m] = c[m]
    joint = d < 1.0          # (2 to 3 voxels wide)
    top[joint] = (-4 + np.round(0.5 * rough)).astype(np.int32)[joint]
    col[joint] = (mortar[None, None, :] * (1.0 + 0.08 * mottle)[..., None])[joint]
    floor = np.full((N, N), -6, np.int32)
    return top, col, floor


# ---------------------------------------------------------------------------------------------------------------
# The field
# ---------------------------------------------------------------------------------------------------------------
class HField:
    """The attributes kit3_pieces.faces, Field.bounds and kit4_voxel.cut_object read: lab, col, cls, o, vs, n."""

    bounds = P.Field.bounds

    def __init__(self, lab, col, o, i0):
        self.i0 = np.asarray(i0, int)
        self.lab = lab
        self.col = col
        self.cls = np.where(lab > 0, P.CLS_SOLID, 0).astype(np.uint8)
        self.o = np.asarray(o, float)
        self.vs = np.array([GV, GV, VZ])
        self.n = lab.shape


def cell(kind):
    if kind == "planks":
        return planks_cell()
    if kind.startswith("flagstone"):
        return flagstone_cell(variant=int(kind[9:] or 1) - 1)        # flagstone, flagstone2, flagstone3
    return terracotta_cell()


def field(kind, own_rects, offset=(0.0, 0.0, 0.0)):
    top, col, floor = cell(kind)
    i0 = int(round((-AREA + offset[0]) / GV))
    j0 = int(round((-AREA + offset[1]) / GV))
    nx = int(round(2 * AREA / GV))
    # lattice index i covers x in [i*GV, (i+1)*GV): the cell -0.5..0.5 is i = -33..32; pattern index (i + 33) mod N
    I = (np.arange(nx) + i0 + N // 2) % N
    J = (np.arange(nx) + j0 + N // 2) % N
    T = top[np.ix_(I, J)]
    B = floor[np.ix_(I, J)]
    C = col[np.ix_(I, J)]
    zs = int(round(offset[2] / VZ))
    k0, k1 = int(B.min()) + zs, int(T.max()) + zs + 1
    nz = k1 - k0
    kk = np.arange(k0, k1)[None, None, :]
    occ = (kk >= (B + zs)[..., None]) & (kk < (T + zs)[..., None] + 1)
    # piece (label 1) over the own rects, context (label 2) round it
    X = (np.arange(nx) + i0 + 0.5) * GV
    Y = (np.arange(nx) + j0 + 0.5) * GV
    XX, YY = np.meshgrid(X, Y, indexing="ij")
    own = np.zeros(XX.shape, bool)
    for (x0, x1, y0, y1) in own_rects:
        own |= (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    lab = np.where(occ, np.where(own[..., None], 1, 2), 0).astype(np.uint8)
    c8 = np.round(np.clip(C, 0, 1) * 255).astype(np.uint8)          # (sRGB, as kit3_pieces.Field keeps it)
    col8 = np.broadcast_to(c8[:, :, None, :], (nx, nx, nz, 3)).copy()
    o = (i0 * GV, j0 * GV, k0 * VZ)
    return HField(lab, col8, o, (i0, j0, k0))


class FloorPart:
    """A builder's result for kit4_walls.render_piece: no solids, a voxel field of its own."""

    def __init__(self, kind):
        self.kind = kind
        self.solids, self.sheets, self.glow = [], [], []

    def field(self, own_rects, offset):
        return field(self.kind, own_rects, offset)
