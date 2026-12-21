"""Kit v4 fortifications (owner 2026-12-20: "redesign city walls, towers, gatehouses and forts using fieldstone as
much as possible"): the 52 pieces of kit v3's fort sheet (kit3_style.fort_*), same ids, sizes and anchors, rebuilt in
3D in wall3d's rubble: the town set in fieldstone, the castle set in castlestone (the bigger stones). Voxelised by
kit4_voxel like the rest of kit v4 (kit4_walls.py --fort).

Frame as kit v3: an L piece is built along x with its outer face toward -y (the camera side); R is the same turned a
quarter counter-clockwise, (x, y) -> (-y, x).

    piece(pid) -> a part (.solids, .sheets, .glow, .carve)
    PIECES      every id
"""
import math

import numpy as np

import kit4_mat as KM
import kit4_solid as KS
import wall3d as W
from wall3d import hsh, srgb_lin

TOWN_H, CASTLE_H = 104 / 39.19, 168 / 39.19      # wall heights (kit v3)
STOREY = 84 / 39.19                               # a tower storey
T_WALL = 0.6                                      # wall thickness (kit v3: 2 x 0.3)
MER_W, MER_H, MER_T = 0.27, 0.36, 0.16            # merlons: length, height, depth; two a cell
WOOD = "#5a3b24"
IRON = "#2a2724"
DARK = "#17120f"
FLAG = ("#8e2a26", "#2c4a7c")                     # castle red, town blue


class Part:
    def __init__(self):
        self.solids, self.sheets, self.glow, self.carve = [], [], [], []

    def add(self, o):
        self.solids += list(o.solids)
        self.sheets += list(getattr(o, "sheets", []))
        self.glow += list(getattr(o, "glow", []))
        self.carve += list(getattr(o, "carve", []) or [])
        return self


def _style(castle):
    base = dict(W.STYLES["castlestone" if castle else "fieldstone"])
    base["T"] = T_WALL
    base["plinth"] = None
    return base


def _stone(castle):
    return W.STYLES["castlestone" if castle else "fieldstone"]["stone"]


def _mortar(castle):
    return W.STYLES["castlestone" if castle else "fieldstone"]["mortar"]


def face(castle, A, U, N, length, z0, z1, holes=(), seed=3.0, T=T_WALL):
    """Rubble on one face of a wall whose centre line runs from A along U (the face T/2 out along N): wall3d's rubble
    without its plaster backing."""
    st = _style(castle)
    st["T"] = T
    p = W.Part()
    W.body_ashlar(W.WF(np.asarray(A, float), U, N), st, length, z0, z1, list(holes), (0.0, 0.0), p, seed,
                  rubble=(st["body"] == "rubble"))
    p.solids = [s for s in p.solids if s.kind != KM.K_PLASTER]
    return p


def core(castle, A, U, N, length, z0, z1, T, holes=()):
    """The mortar fill between two faces (cut by the holes, as rects (s0, s1, z0, z1))."""
    wf = W.WF(np.asarray(A, float), U, N)
    out = Part()
    for r in W.rsubs([(0.0, length, z0, z1)], list(holes)):
        out.solids.append(wf.blk(r[0], r[1], r[2], r[3], -T / 2 + 0.06, T / 2 - 0.06, srgb_lin(_mortar(castle), -0.1),
                                 KM.K_STONE, 1.0, bev=0.0))
    return out


def wall_run(castle, A, U, N, length, z0, z1, holes=(), seed=3.0, T=T_WALL, faces=(True, True)):
    """A stone wall with rubble on both faces (outer toward N, inner toward -N)."""
    A = np.asarray(A, float)
    U = np.asarray(U, float)
    N = np.asarray(N, float)
    part = Part().add(core(castle, A, U, N, length, z0, z1, T, holes))
    if faces[0]:
        part.add(face(castle, A, U, N, length, z0, z1, holes, seed, T))
    if faces[1]:
        inner_holes = [(length - h[1], length - h[0], h[2], h[3]) for h in holes]
        part.add(face(castle, A + U * length, -U, -N, length, z0, z1, inner_holes, seed + 11, T))
    return part


def blocks(castle, wf, s0, s1, z0, z1, t0, t1, seed, tone_k=1.0, blen=0.24, chip=True):
    """Dressed stones in one course along wf (cuts repeating every unit), for merlons, copings, corbels."""
    out = []
    n = max(1, int(round(1.0 / blen)))
    cuts = sorted(set([s0, s1] + [math.floor(s0) + i / n + k for k in range(-1, int(s1 - s0) + 3) for i in range(n)
                                  if s0 + 0.03 < math.floor(s0) + i / n + k < s1 - 0.03]))
    for i in range(len(cuts) - 1):
        a, b = cuts[i], cuts[i + 1]
        if b - a < 0.02:
            continue
        kk = int(round((a % 1.0) * 100))
        cs = [(0.004 + hsh(kk, q, seed) * 0.012) if chip and hsh(kk, q, 5, seed) < 0.4 else 0.0 for q in range(4)]
        pl = W.chipped(b - a - 0.016, z1 - z0 - 0.012, *cs)
        col = srgb_lin(_stone(castle), (hsh(kk, seed, 3) - 0.5) * 0.2 * tone_k)
        out.append(KS.Solid(wf.p((a + b) / 2, (t0 + t1) / 2, (z0 + z1) / 2), wf.R("U"), pl, (t1 - t0) / 2, col,
                            KM.K_STONE, hsh(kk, seed, 9), bev=0.016))
    return out


def merlons(castle, wf, s0, s1, z, t0, t1, seed=5.0, h=MER_H):
    """Battlements on top of a wall along wf from s0 to s1, t0..t1 deep: two merlons a cell, at the cell quarters."""
    out = Part()
    out.solids += blocks(castle, wf, s0, s1, z, z + 0.07, t0 - 0.02, t1 + 0.02, seed, 0.8, blen=0.5)   # coping
    for k in range(int(math.floor(s0)) - 1, int(math.ceil(s1)) + 1):
        for c in (k + 0.25, k + 0.75):
            a, b = max(c - MER_W / 2, s0), min(c + MER_W / 2, s1)
            if b - a < 0.08:
                continue
            zb = z + 0.07
            for j, (za, zz) in enumerate(((zb, zb + h * 0.55), (zb + h * 0.55, zb + h))):
                out.solids += blocks(castle, wf, a, b, za, zz, t0, t1, seed + 7 * k + j, blen=1.0)
            out.solids += blocks(castle, wf, a - 0.015, b + 0.015, zb + h, zb + h + 0.05, t0 - 0.015, t1 + 0.015,
                                 seed + 3 * k, 0.7, blen=1.0)
    return out


def walk(castle, wf, s0, s1, z, t0, t1, seed=9.0):
    """The wall walk: flagstones on the top."""
    out = Part()
    out.solids += blocks(castle, wf, s0, s1, z - 0.06, z, t0, t1, seed, 0.9, blen=0.34)
    return out


def arch_mask(cx, w, h, y0, y1, axis="x"):
    """A carve function for a round-headed opening (centre cx along the axis, width w, height h), through y0..y1."""
    r = w / 2
    zs = h - r

    def f(X, Y, Z):
        U, D = (X, Y) if axis == "x" else (Y, X)
        du = U - cx
        return (np.abs(du) <= r) & (Z >= -0.05) & ((Z <= zs) | (np.hypot(du, Z - zs) <= r)) & (D >= y0) & (D <= y1)
    return f


def voussoirs(castle, cx, w, h, y0, y1, ring=0.17, n=11, seed=13.0):
    """The arch's ring of wedge stones over the opening (L frame: in the x-z plane, from y0 to y1)."""
    out = Part()
    r = w / 2
    zs = h - r
    R = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])   # poly in (x, z), extruded along y
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        g = 0.006
        pts = [(cx + (r + 0.002) * math.cos(a0 + g), zs + (r + 0.002) * math.sin(a0 + g)),
               (cx + (r + ring) * math.cos(a0 + g), zs + (r + ring) * math.sin(a0 + g)),
               (cx + (r + ring) * math.cos(a1 - g), zs + (r + ring) * math.sin(a1 - g)),
               (cx + (r + 0.002) * math.cos(a1 - g), zs + (r + 0.002) * math.sin(a1 - g))]
        pts = W.chipped(1, 1, 0, 0, 0, 0) and pts
        poly = pts[::-1] if _area(pts) < 0 else pts
        col = srgb_lin(_stone(castle), 0.1 + (hsh(i, seed) - 0.5) * 0.16)
        out.solids.append(KS.Solid((0.0, (y0 + y1) / 2, 0.0), R, poly, (y1 - y0) / 2, col, KM.K_STONE, hsh(i, 3),
                                   bev=0.01))
    # the jambs: dressed stones up the sides
    for side in (-1, 1):
        x = cx + side * (r + ring / 2)
        z = 0.0
        k = 0
        while z < zs - 0.02:
            hh = min(0.26 if k % 2 == 0 else 0.18, zs - z)
            pl = W.chipped(ring - 0.014, hh - 0.014, 0.006, 0.006, 0.006, 0.006)
            out.solids.append(KS.Solid((x, (y0 + y1) / 2, z + hh / 2), R, pl, (y1 - y0) / 2,
                                       srgb_lin(_stone(castle), 0.08 + (hsh(k, side, seed) - 0.5) * 0.14),
                                       KM.K_STONE, 2.0, bev=0.01))
            z += hh
            k += 1
    return out


def _area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def dark_back(cx, w, h, y, castle=False):
    """A dark plane at the back of an opening (the gate passage seen from the street)."""
    out = Part()
    r = w / 2
    zs = h - r
    R = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])
    pts = [(cx - r, 0.0), (cx + r, 0.0)] + [(cx + r * math.cos(a), zs + r * math.sin(a)) for a in np.linspace(0, math.pi, 13)][1:-1][::-1]
    pts = [(cx - r, 0.0), (cx + r, 0.0)] + [(cx + r * math.cos(a), zs + r * math.sin(a)) for a in np.linspace(0, math.pi, 13)]
    poly = [pts[0], pts[1]] + pts[2:]
    poly = poly if _area(poly) > 0 else poly[::-1]
    out.solids.append(KS.Solid((0.0, y, 0.0), R, poly, 0.02, srgb_lin(DARK), KM.K_PLAIN, 1.0, bev=0.0))
    return out


def loop_holes(s, zc):
    """An arrow loop's holes in a face (s along the face): a tall slit and the cross slot."""
    return [(s - 0.03, s + 0.03, zc, zc + 0.58), (s - 0.1, s + 0.1, zc + 0.27, zc + 0.33)]


def loop_dress(castle, wf, s, zc, T):
    """The loop's dressed surround and the dark splay behind it (t: the face is at T/2)."""
    out = Part()
    st = srgb_lin(_stone(castle), 0.1)
    f = T / 2
    for (a, b, c, d) in ((s - 0.1, s - 0.03, zc - 0.05, zc + 0.27), (s + 0.03, s + 0.1, zc - 0.05, zc + 0.27),
                         (s - 0.1, s - 0.03, zc + 0.33, zc + 0.63), (s + 0.03, s + 0.1, zc + 0.33, zc + 0.63),
                         (s - 0.1, s + 0.1, zc - 0.09, zc - 0.03), (s - 0.1, s + 0.1, zc + 0.6, zc + 0.66),
                         (s - 0.16, s - 0.1, zc + 0.24, zc + 0.36), (s + 0.1, s + 0.16, zc + 0.24, zc + 0.36)):
        out.solids.append(wf.blk(a, b, c, d, f - 0.08, f + 0.008, st, KM.K_STONE, hsh(a, c), bev=0.008))
    out.solids.append(wf.blk(s - 0.11, s + 0.11, zc - 0.03, zc + 0.62, -f + 0.1, f - 0.09, srgb_lin(DARK), KM.K_PLAIN,
                             1.0, bev=0.0))
    return out


# --- the pieces (L frame) -------------------------------------------------------------------------------------------
def fort_wall(castle, kind):
    H = CASTLE_H if castle else TOWN_H
    t = T_WALL / 2
    outer = kind != "inner_plain"
    holes = []
    zc = H * 0.45
    if kind == "outer_loop":
        holes = [(h[0] + 0.5, h[1] + 0.5, h[2], h[3]) for h in loop_holes(0.0, zc)]
    # the outer face toward -y: from A = (-0.5, 0) along +x, N = -y
    part = wall_run(castle, (-0.5, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 1.0, 0.0, H - 0.06, holes, seed=3 if castle else 7)
    wf_out = W.WF(np.array((-0.5, 0.0, 0.0)), (1, 0, 0), (0, -1, 0))
    if kind == "outer_loop":
        part.add(loop_dress(castle, wf_out, 0.5, zc, T_WALL))
    # battlements on the outer edge (the face toward -y, or toward +y for the inner piece: the walk is seen)
    if outer:
        part.add(merlons(castle, wf_out, 0.0, 1.0, H - 0.06, t - MER_T, t + 0.01, seed=5))
        part.add(walk(castle, wf_out, 0.0, 1.0, H - 0.06 + 0.06, -t, t - MER_T))
        # a batter course at the foot of the outer face
        part.solids += blocks(castle, wf_out, 0.0, 1.0, 0.0, 0.42, t - 0.02, t + 0.08, 17, 0.9, blen=0.33)
    else:
        part.add(merlons(castle, wf_out, 0.0, 1.0, H - 0.06, -t - 0.01, -t + MER_T, seed=5))
        part.add(walk(castle, wf_out, 0.0, 1.0, H, -t + MER_T, t))
    return part


def fort_corner(castle):
    H = CASTLE_H if castle else TOWN_H
    t = T_WALL / 2
    part = Part()
    part.solids.append(KS.box((0.0, 0.0, (H - 0.06) / 2), (T_WALL - 0.12, T_WALL - 0.12, H - 0.06),
                              srgb_lin(_mortar(castle), -0.1), KM.K_STONE, bev=0.0))
    part.add(face(castle, (-t, 0.0, 0.0), (1, 0, 0), (0, -1, 0), T_WALL, 0.0, H - 0.06, seed=5, T=T_WALL))
    part.add(face(castle, (0.0, -t, 0.0), (0, 1, 0), (1, 0, 0), T_WALL, 0.0, H - 0.06, seed=6, T=T_WALL))
    wf = W.WF(np.array((-t, 0.0, 0.0)), (1, 0, 0), (0, -1, 0))
    part.add(merlons(castle, wf, 0.0, T_WALL, H - 0.06, t - MER_T, t + 0.01, seed=5))
    wf2 = W.WF(np.array((0.0, -t, 0.0)), (0, 1, 0), (1, 0, 0))
    part.add(merlons(castle, wf2, 0.0, T_WALL - MER_T, H - 0.06, t - MER_T, t + 0.01, seed=6))
    part.add(walk(castle, wf, 0.0, T_WALL - MER_T, H, -t, t - MER_T))
    return part


def fort_stairs(castle):
    """Steps up the inside of the wall, rising along +x, against the wall's inner face (y from -0.45 to -0.05)."""
    H = CASTLE_H if castle else TOWN_H
    part = Part()
    n = 8
    wf = W.WF(np.array((-0.5, -0.25, 0.0)), (1, 0, 0), (0, -1, 0))
    for i in range(n):
        z1 = (i + 1) * H / n
        # the step's tread stone and the rubble under it
        part.solids += blocks(castle, wf, i / n, (i + 1) / n, z1 - 0.1, z1, -0.2, 0.2, 21 + i, 1.0, blen=1.0)
        if z1 - 0.1 > 0.01:
            part.solids.append(wf.blk(i / n + 0.01, (i + 1) / n - 0.01, 0.0, z1 - 0.1, -0.19, 0.19,
                                      srgb_lin(_stone(castle), -0.12 + (hsh(i, 2) - 0.5) * 0.1), KM.K_STONE, 3.0,
                                      bev=0.012))
    return part


def octagon(r):
    return [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8]


def oct_faces(r):
    """(A, U, N, length) of an octagon of apothem r's eight faces, counter-clockwise."""
    out = []
    pts = octagon(r / math.cos(math.pi / 8))
    for i in range(8):
        a = np.array([*pts[i], 0.0])
        b = np.array([*pts[(i + 1) % 8], 0.0])
        U = (b - a) / np.linalg.norm(b - a)
        N = np.array([U[1], -U[0], 0.0])
        out.append((a, U, N, float(np.linalg.norm(b - a))))
    return out


def tower_body(castle, r, z0, z1, loops=True, seed=4.0):
    part = Part()
    part.solids.append(KS.Solid((0.0, 0.0, (z0 + z1) / 2), np.eye(3), octagon((r - 0.08) / math.cos(math.pi / 8)),
                                (z1 - z0) / 2, srgb_lin(_mortar(castle), -0.1), KM.K_STONE, 1.0, bev=0.0))
    for i, (a, U, N, L) in enumerate(oct_faces(r)):
        # the face's centre line T/2 in from the face (T: the depth of the rubble shell)
        T = 0.24
        A = a - N * (T / 2)
        holes = []
        visible = N[0] > 0.3 or N[1] < -0.3        # (the camera sees the +x and -y faces)
        if loops and visible and i % 2 == 0:
            holes = loop_holes(L / 2, z0 + (z1 - z0) * 0.35)
        part.add(face(castle, A, U, N, L + 0.02, z0, z1, holes, seed + i, T=T))
        if holes:
            part.add(loop_dress(castle, W.WF(A, U, N), L / 2, z0 + (z1 - z0) * 0.35, T))
    return part


def fort_tower(castle, part_name):
    r = 1.3 if castle else 0.85
    St = STOREY
    if part_name == "cap":
        return tower_cap(castle, r)
    part = tower_body(castle, r, 0.0, St, loops=True, seed=4.0 + {"base": 0, "mid": 10, "top": 20}[part_name])
    if part_name == "base":    # a battered plinth
        part.solids.append(KS.Solid((0.0, 0.0, 0.22), np.eye(3), octagon((r + 0.1) / math.cos(math.pi / 8)), 0.22,
                                    srgb_lin(_stone(castle), -0.06), KM.K_STONE, 2.0, bev=0.04))
        for i, (a, U, N, L) in enumerate(oct_faces(r + 0.1)):
            part.solids += blocks(castle, W.WF(a, U, N), 0.0, L, 0.0, 0.44, -0.12, 0.0, 30 + i, 1.0, blen=0.3)
    if part_name == "top":
        # corbels, then a parapet standing out on them, merlons, the platform
        zc = St - 0.3
        for i, (a, U, N, L) in enumerate(oct_faces(r)):
            wf = W.WF(a, U, N)
            for k in range(3):
                s = L * (k + 0.5) / 3
                part.solids.append(wf.blk(s - 0.06, s + 0.06, zc, zc + 0.2, -0.02, 0.12,
                                          srgb_lin(_stone(castle), 0.06), KM.K_STONE, 4.0, bev=0.01))
        part.solids.append(KS.Solid((0.0, 0.0, St + 0.04), np.eye(3), octagon((r + 0.14) / math.cos(math.pi / 8)), 0.1,
                                    srgb_lin(_stone(castle), 0.04), KM.K_STONE, 3.0, bev=0.02))
        for i, (a, U, N, L) in enumerate(oct_faces(r + 0.14)):
            wf = W.WF(a, U, N)
            for c in (L * 0.25, L * 0.75):
                for j, (za, zz) in enumerate(((St + 0.14, St + 0.34), (St + 0.34, St + 0.52))):
                    part.solids += blocks(castle, wf, c - 0.13, c + 0.13, za, zz, -0.18, 0.0, 40 + i * 3 + j, blen=1.0)
                part.solids += blocks(castle, wf, c - 0.145, c + 0.145, St + 0.52, St + 0.57, -0.195, 0.015, 50 + i,
                                      0.7, blen=1.0)
        part.solids.append(KS.Solid((0.0, 0.0, St + 0.15), np.eye(3), octagon((r - 0.05) / math.cos(math.pi / 8)), 0.02,
                                    srgb_lin(_stone(castle), -0.18), KM.K_STONE, 5.0, bev=0.0))
        if castle:    # the flag
            part.solids.append(KS.box((0.0, 0.0, St + 0.95), (0.05, 0.05, 1.6), srgb_lin(WOOD), KM.K_WOOD, bev=0.0))
            part.add(banner(0.025, St + 1.1, 0.72, 0.44, FLAG[0]))
    return part


def banner(x0, z0, L, h, col):
    """A pennant flying along +x from a pole (a thin sheet with a wave)."""
    out = Part()
    R = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])
    n = 8
    for i in range(n):
        a, b = x0 + L * i / n, x0 + L * (i + 1) / n
        hh = h * (1 - 0.35 * (i + 0.5) / n)
        zc = z0 + h / 2 + 0.03 * math.sin(i * 1.3)
        out.solids.append(KS.Solid(((a + b) / 2, 0.02 * math.sin(i * 0.9), zc), R,
                                   [(-(b - a) / 2, -hh / 2), ((b - a) / 2, -hh / 2), ((b - a) / 2, hh / 2), (-(b - a) / 2, hh / 2)],
                                   0.012, srgb_lin(col, (hsh(i, 4) - 0.5) * 0.1), KM.K_CLOTH, 1.0, bev=0.0))
    return out


def tower_cap(castle, r):
    """An octagonal slate spire over the tower: on each of its eight faces courses of slates, staggered, every tile a
    little proud of the one above it, over a solid core; an iron finial."""
    out = Part()
    R0 = r + 0.25                       # (apothem of the eaves)
    h = R0 * 1.9
    slate = "#4a5363" if castle else "#3f4654"
    n = int(h / 0.06)
    for i in range(n):                  # the core, inside the faces
        z0, z1 = h * i / n, h * (i + 1) / n
        rr = R0 * (1 - z1 / h) - 0.035
        if rr <= 0.01:
            break
        out.solids.append(KS.Solid((0.0, 0.0, (z0 + z1) / 2), np.eye(3), octagon(rr / math.cos(math.pi / 8)), (z1 - z0) / 2,
                                   srgb_lin(slate, -0.25), KM.K_STONE, 1.0, bev=0.0))
    apex = np.array([0.0, 0.0, h])
    for fi, (a, U, N, L) in enumerate(oct_faces(R0)):
        mid = a + U * (L / 2)
        V = apex - mid
        slen = float(np.linalg.norm(V))
        V = V / slen
        Nn = np.cross(U, V)
        if np.dot(Nn, N) < 0:
            Nn = -Nn
        R = np.stack([U, V, Nn])
        rows = int(slen / 0.085)
        for k in range(rows):
            v0, v1 = slen * k / rows, slen * (k + 1) / rows + 0.025   # (overlapping the course above)
            half0 = L / 2 * (1 - v0 / slen) + 0.03
            half1 = L / 2 * (1 - v1 / slen) + 0.03
            ntile = max(1, int(round(2 * half0 / 0.13)))
            off = 0.5 if k % 2 else 0.0
            for j in range(ntile + 1):
                ua = -half0 + (j - off) * 2 * half0 / ntile
                ub = ua + 2 * half0 / ntile
                ua, ub = max(ua, -half0), min(ub, half0)
                if ub - ua < 0.03:
                    continue
                g = 0.006
                sc1 = half1 / half0
                poly = [(ua + g, v0), (ub - g, v0), ((ub - g) * sc1, v1), ((ua + g) * sc1, v1)]
                tone = (hsh(fi, k, j) - 0.5) * 0.22 + (0.05 if hsh(fi, k, j, 3) > 0.9 else 0.0)
                c = mid + Nn * (0.012 + 0.006 * (1 - (k % 2)))
                out.solids.append(KS.Solid(c, R, poly, 0.013, srgb_lin(slate, tone), KM.K_STONE, hsh(fi, k), bev=0.0))
    # hip ridges: lead rolls down the eight edges
    for (a, U, N, L) in oct_faces(R0):
        e = a.copy()
        for t in np.linspace(0, 1, 18)[:-1]:
            p = e * (1 - t) + apex * t
            out.solids.append(KS.box(p + np.array([0, 0, 0.02]), (0.05, 0.05, 0.05), srgb_lin("#5b5f66", -0.05),
                                     KM.K_METAL, bev=0.0))
    out.solids.append(KS.box((0.0, 0.0, h + 0.15), (0.05, 0.05, 0.45), srgb_lin(IRON), KM.K_METAL, bev=0.0))
    out.solids.append(KS.Solid((0.0, 0.0, h + 0.03), np.eye(3), octagon(0.07), 0.04, srgb_lin("#5b5f66"), KM.K_METAL, 1.0,
                               bev=0.0))
    return out


def gate_dims(castle):
    return (1.3, 2.3) if castle else (1.15, 1.95)


def fort_gate(castle):
    H = (CASTLE_H if castle else TOWN_H) + 0.6
    w, h = gate_dims(castle)
    T = 0.9
    part = wall_run(castle, (-0.5, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 2.0, 0.0, H - 0.06, (), seed=8, T=T)
    part.carve.append(arch_mask(0.5, w, h, -0.6, 0.6))
    part.add(voussoirs(castle, 0.5, w, h, -0.46, -0.3))
    part.add(voussoirs(castle, 0.5, w, h, 0.3, 0.46, seed=17.0))
    part.add(dark_back(0.5, w, h, 0.38, castle))
    # the passage's floor
    wf = W.WF(np.array((-0.5, 0.0, 0.0)), (1, 0, 0), (0, -1, 0))
    part.solids += blocks(castle, wf, 0.5 - w / 2, 0.5 + w / 2, -0.03, 0.0, -0.45, 0.45, 61, 0.7, blen=0.25)
    part.add(merlons(castle, wf, 0.0, 2.0, H - 0.06, T / 2 - MER_T, T / 2 + 0.01, seed=9))
    part.add(walk(castle, wf, 0.0, 2.0, H, -T / 2, T / 2 - MER_T))
    # a banner over the arch
    zb = H - 1.15
    R = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])
    col = FLAG[0] if castle else FLAG[1]
    part.solids.append(KS.Solid((0.5, -T / 2 - 0.02, zb + 0.5), R, [(-0.25, -0.5), (0.25, -0.5), (0.25, 0.42), (0.0, 0.5), (-0.25, 0.42)][::-1][::-1],
                                0.012, srgb_lin(col), KM.K_CLOTH, 1.0, bev=0.0))
    part.solids.append(KS.Solid((0.5, -T / 2 - 0.035, zb + 0.55), R, octagon(0.08), 0.008, srgb_lin("#c9a43a"),
                                KM.K_METAL, 2.0, bev=0.0))
    part.solids.append(KS.box((0.5, -T / 2 - 0.04, zb + 1.03), (0.62, 0.03, 0.03), srgb_lin(IRON), KM.K_METAL, bev=0.0))
    return part


def arch_top(U, w, h):
    r = w / 2
    zs = h - r
    return zs + math.sqrt(max(r * r - U * U, 0.0)) if abs(U) <= r else -1.0


def fort_leaves(castle, opened):
    """The gate's two oak leaves: shut in the arch, or swung back against the passage sides."""
    w, h = gate_dims(castle)
    part = Part()
    oak = WOOD
    R = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])
    nb = 10
    bw = w / nb
    for i in range(nb):
        u = -w / 2 + bw * (i + 0.5)
        top = arch_top(u + (bw / 2 if u < 0 else -bw / 2), w, h) - 0.01
        col = srgb_lin(oak, (hsh(i, 3) - 0.5) * 0.2)
        if not opened:
            part.solids.append(KS.Solid((0.5 + u, 0.0, top / 2), R, [(-bw / 2 + 0.006, -top / 2), (bw / 2 - 0.006, -top / 2),
                                                                     (bw / 2 - 0.006, top / 2), (-bw / 2 + 0.006, top / 2)],
                                        0.04, col, KM.K_WOOD, 1.0, bev=0.004))
        else:
            # swung open: each leaf stands along the passage (y), at its jamb
            side = -1 if u < 0 else 1
            j = abs(u) / (w / 2)                      # 0 at the middle (the leaf's free edge) .. 1 at the jamb
            x = 0.5 + side * (w / 2 - 0.09)
            y = -0.02 + (1 - j) * (w / 2) * 0.95
            part.solids.append(KS.box((x, y, top / 2), (0.08, bw - 0.012, top), col, KM.K_WOOD, bev=0.004))
    for zf in (h * 0.25, h * 0.7):         # iron straps
        if not opened:
            part.solids.append(KS.box((0.5, -0.045, zf), (w - 0.06, 0.012, 0.05), srgb_lin(IRON), KM.K_METAL, bev=0.0))
        else:
            for side in (-1, 1):
                part.solids.append(KS.box((0.5 + side * (w / 2 - 0.135), -0.02 + w * 0.24, zf), (0.012, w * 0.46, 0.05),
                                          srgb_lin(IRON), KM.K_METAL, bev=0.0))
    return part


def fort_portcullis(castle, up):
    w, h = gate_dims(castle)
    part = Part()
    lo = h - 0.42 if up else 0.0
    nb = int(w / 0.14)
    for i in range(nb + 1):
        u = -w / 2 + 0.04 + (w - 0.08) * i / nb
        top = arch_top(u, w, h) - 0.02
        if top <= lo:
            continue
        part.solids.append(KS.box((0.5 + u, 0.0, (lo + top) / 2), (0.03, 0.03, top - lo), srgb_lin(IRON), KM.K_METAL,
                                  bev=0.0))
        if not up:
            part.solids.append(KS.box((0.5 + u, 0.0, 0.04), (0.04, 0.04, 0.08), srgb_lin(IRON, 0.1), KM.K_METAL, bev=0.0))
    z = lo + 0.1
    while z < h - 0.05:
        half = math.sqrt(max((w / 2) ** 2 - max(z - (h - w / 2), 0.0) ** 2, 0.0)) - 0.03
        if half > 0.05:
            part.solids.append(KS.box((0.5, 0.0, z), (2 * half, 0.025, 0.025), srgb_lin(IRON, -0.05), KM.K_METAL, bev=0.0))
        z += 0.2
    return part


def fort_machicolation(castle):
    """Stone brackets carrying a parapet out over the gate (z from the piece's foot), merlons on top."""
    part = Part()
    for k in range(5):
        u = -0.4 + k * 0.45
        for j in range(3):            # three stepped stones per bracket
            part.solids.append(KS.box((u, -0.06 - j * 0.11, 0.06 + j * 0.11), (0.14, 0.12 + j * 0.0, 0.12),
                                      srgb_lin(_stone(castle), 0.05 + (hsh(k, j) - 0.5) * 0.1), KM.K_STONE, 1.0, bev=0.012))
    wf = W.WF(np.array((-0.5, 0.0, 0.0)), (1, 0, 0), (0, -1, 0))
    part.solids += blocks(castle, wf, 0.0, 2.0, 0.35, 0.55, 0.25, 0.45, 71, 1.0, blen=0.33)
    part.add(merlons(castle, wf, 0.0, 2.0, 0.55, 0.3, 0.45, seed=73, h=0.3))
    return part


def water_gate():
    """A town wall over a water channel: a low arch with a grate down to the water."""
    castle = False
    H = TOWN_H
    T = 0.8
    part = wall_run(castle, (-0.5, 0.0, 0.0), (1, 0, 0), (0, -1, 0), 2.0, 0.0, H - 0.06, (), seed=7, T=T)
    w, h = 1.4, 1.2
    part.carve.append(lambda X, Y, Z: arch_mask(0.5, w, h + 0.4, -0.6, 0.6)(X, Y, Z + 0.4))
    part.add(voussoirs(castle, 0.5, w, h, -0.41, -0.26))
    wf = W.WF(np.array((-0.5, 0.0, 0.0)), (1, 0, 0), (0, -1, 0))
    part.add(merlons(castle, wf, 0.0, 2.0, H - 0.06, T / 2 - MER_T, T / 2 + 0.01, seed=9))
    part.add(walk(castle, wf, 0.0, 2.0, H, -T / 2, T / 2 - MER_T))
    # the grate and the water's dark surface under it
    nb = 10
    for i in range(nb + 1):
        u = -w / 2 + 0.05 + (w - 0.1) * i / nb
        top = arch_top(u, w, h + 0.4) - 0.4 - 0.02
        if top > 0.02:
            part.solids.append(KS.box((0.5 + u, -0.1, top / 2), (0.03, 0.03, top), srgb_lin(IRON), KM.K_METAL, bev=0.0))
    for z in (0.25, 0.5, 0.75):
        part.solids.append(KS.box((0.5, -0.1, z), (w - 0.12, 0.025, 0.025), srgb_lin(IRON), KM.K_METAL, bev=0.0))
    part.solids.append(KS.box((0.5, 0.0, 0.01), (w, T, 0.02), srgb_lin("#20303a"), KM.K_PLAIN, bev=0.0))
    return part


# --- ids ----------------------------------------------------------------------------------------------------------------
FORT_PARTS = ("wall_outer_plain", "wall_outer_loop", "wall_inner_plain", "wall_corner", "wall_stairs", "gate",
              "gate_leaves_closed", "gate_leaves_open", "portcullis_down", "portcullis_up", "machicolation")
FACED = ("wall_outer_plain", "wall_outer_loop", "wall_inner_plain", "wall_stairs", "gate", "gate_leaves_closed",
         "gate_leaves_open", "portcullis_down", "portcullis_up", "machicolation")
EDGE = ("gate_leaves_closed", "gate_leaves_open", "portcullis_down", "portcullis_up", "machicolation")


def _ids():
    out = []
    for pre in ("castle", "town"):
        for p in FORT_PARTS:
            if p in FACED:
                out += [f"{pre}_{p}_L", f"{pre}_{p}_R"]
            else:
                out.append(f"{pre}_{p}")
        out += [f"{pre}_tower_{t}" for t in ("base", "mid", "top", "cap")]
    return out + ["water_gate_L", "water_gate_R"]


PIECES = _ids()


def kind_of(pid):
    base = pid[:-2] if pid.endswith(("_L", "_R")) else pid
    return "edge" if base.split("_", 1)[1] in EDGE else "cell"


def build(pid):
    f = pid[-1] if pid.endswith(("_L", "_R")) else None
    base = pid[:-2] if f else pid
    if base == "water_gate":
        part = water_gate()
    else:
        pre, rest = base.split("_", 1)
        c = pre == "castle"
        if rest.startswith("tower_"):
            part = fort_tower(c, rest[6:])
        else:
            part = {"wall_outer_plain": lambda: fort_wall(c, "outer_plain"), "wall_outer_loop": lambda: fort_wall(c, "outer_loop"),
                    "wall_inner_plain": lambda: fort_wall(c, "inner_plain"), "wall_corner": lambda: fort_corner(c),
                    "wall_stairs": lambda: fort_stairs(c), "gate": lambda: fort_gate(c),
                    "gate_leaves_closed": lambda: fort_leaves(c, False), "gate_leaves_open": lambda: fort_leaves(c, True),
                    "portcullis_down": lambda: fort_portcullis(c, False), "portcullis_up": lambda: fort_portcullis(c, True),
                    "machicolation": lambda: fort_machicolation(c)}[rest]()
    return rot(part) if f == "R" else part


def rot(part):
    """A quarter turn counter-clockwise about z, (x, y) -> (-y, x), as kit v3's R pieces."""
    Rz = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    out = Part()
    for lst, dst in ((part.solids, out.solids), (part.glow, out.glow)):
        for s in lst:
            dst.append(KS.Solid(Rz @ s.o, s.R @ Rz.T, s.poly, s.ht, s.rgb, s.kind, s.seed, s.em, s.bev, s.hold))
    out.sheets = part.sheets
    out.carve = [(lambda f: (lambda X, Y, Z: f(Y, -X, Z)))(f) for f in part.carve]
    return out
