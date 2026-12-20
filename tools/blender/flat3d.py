"""Kit v4 flat roofs (owner 2026-12-19, docs/art/building_kit_v4.md): a paved stone deck on the top storey, a low parapet
wall round its edge with a coping on top and a cornice below, and taller square piers at the corners, all in the
wall style's own stone (stone and sandstone first).

Built as one calibration roof (cells x, y in -N/2 .. N/2, the deck at TOP) split into parts, so kit4_walls.py can
cut each piece out of it with the rest as invisible, shadow-casting context:

    flat_roof(style, n) -> dict  deck, par_ny, par_px, par_py, par_nx (the four parapet runs, each with its
                                 cornice and coping), piers
Facing: every parapet is built with its camera-facing side as the dressed face (the front runs, at -y and +x,
show their outer face; the back runs, at +y and -x, their inner face over the deck).
"""
import numpy as np

import kit4_mat as KM
import wall3d as W
from kit4_solid import Solid, box, srgb_lin, hsh

PH = 0.46            # parapet height above the deck, coping included
COPE_H = 0.07        # coping stones on the parapet
COPE_OUT = 0.035     # how far the coping stands out past each face
CORN_H = 0.10        # cornice course at the parapet's foot (outer face)
CORN_OUT = 0.045
PIER_W = 0.42        # corner piers
PIER_UP = 0.36       # how far a pier rises above the parapet's coping
PIER_CAP = 0.08
SLAB_T = 0.06        # deck paving
MERLON_W = 0.27      # castle battlements (a style with crenels): merlon length, height above the coping
MERLON_H = 0.28


def _st(style):
    """The wall style's palette for a flat roof. Adobe has no stone: its parapets, piers and deck are mud plaster, in
    long soft-edged runs with no joints and no chips (a plastered earth roof, as pueblo houses have)."""
    st = W.STYLES[style]
    if "stone" in st:
        return st
    return dict(st, stone="#ddd0ba", mortar="#c2b398", tone=0.05, bev=0.045, fjoint=0.0, fchip=0.0, fbev=0.04)


def _tone(st, *k):
    return (hsh(*k) - 0.5) * st.get("tone", 0.12) * 1.1


def _rect_minus(r, holes):
    out = [r]
    for hx0, hx1, hy0, hy1 in holes:
        nxt = []
        for (a0, a1, b0, b1) in out:
            ix0, ix1, iy0, iy1 = max(a0, hx0), min(a1, hx1), max(b0, hy0), min(b1, hy1)
            if ix0 >= ix1 or iy0 >= iy1:
                nxt.append((a0, a1, b0, b1))
                continue
            if iy0 > b0:
                nxt.append((a0, a1, b0, iy0))
            if iy1 < b1:
                nxt.append((a0, a1, iy1, b1))
            if ix0 > a0:
                nxt.append((a0, ix0, iy0, iy1))
            if ix1 < a1:
                nxt.append((ix1, a1, iy0, iy1))
        out = nxt
    return out


def deck(style, x0, x1, y0, y1, z, part, seed=2.0, holes=()):
    """Paving in running bond, rows along x (0.25 deep, slabs 0.5 long, every other row shifted half a slab), periodic
    per cell so any two deck pieces meet; a mortar bed under it."""
    st = _st(style)
    stone, joint = st["stone"], st.get("fjoint", 0.014)
    chip = st.get("fchip", 1.0)
    rows = int(round((y1 - y0) / 0.25))
    for j in range(rows):
        ya = y0 + j * 0.25
        jj = int(round(ya * 4)) % 4
        off = 0.25 if jj % 2 else 0.0
        xs = np.arange(np.floor(x0) - 1 + off, x1 + 0.5, 0.5)
        for xa in xs:
            a, b = max(xa, x0), min(xa + 0.5, x1)
            if b - a < 0.02:
                continue
            ii = int(round((xa % 1.0) * 2)) % 2
            col = srgb_lin(stone, _tone(st, ii, jj, seed))
            zt = z + (hsh(ii, jj, 5) - 0.5) * 0.004
            whole = (a + joint / 2, b - joint / 2, ya + joint / 2, ya + 0.25 - joint / 2)
            for (p0, p1, q0, q1) in _rect_minus(whole, holes):      # (slabs cut square round an opening)
                if p1 - p0 < 0.01 or q1 - q0 < 0.01:
                    continue
                if (p0, p1, q0, q1) == whole:
                    cs = [(0.003 + hsh(ii, jj, q, 3) * 0.014) if hsh(ii, jj, q, 7) < 0.4 * chip else 0.0 for q in range(4)]
                else:
                    cs = [0.0] * 4
                pl = W.chipped(p1 - p0, q1 - q0, *cs)
                part.solids.append(Solid(((p0 + p1) / 2, (q0 + q1) / 2, zt - SLAB_T / 2), np.eye(3), pl, SLAB_T / 2, col,
                                         KM.K_STONE, hsh(ii, jj, 11), bev=min(st.get("bev", 0.02), st.get("fbev", 0.018))))
    for (p0, p1, q0, q1) in _rect_minus((x0, x1, y0, y1), holes):
        part.solids.append(box(((p0 + p1) / 2, (q0 + q1) / 2, z - SLAB_T - 0.01), (p1 - p0, q1 - q0, 0.02),
                               srgb_lin(st["mortar"]), KM.K_STONE, bev=0.0))


def _course(wf, st, s0, s1, z0, z1, t0, t1, blen, seed, part, tone_k=1.0):
    """A run of dressed blocks between s0..s1 (lengths ~blen, joints repeating every unit), z0..z1, t0..t1."""
    joint = st.get("fjoint", 0.014)
    chip = st.get("fchip", 1.0)
    n = max(1, int(round(1.0 / blen)))
    step = 1.0 / n
    a = np.floor(s0)
    cuts = [s0]
    while a < s1:
        for i in range(n):
            c = a + i * step
            if s0 + 0.03 < c < s1 - 0.03:
                cuts.append(c)
        a += 1.0
    cuts.append(s1)
    cuts = sorted(set(round(c, 6) for c in cuts))
    for i in range(len(cuts) - 1):
        s, e = cuts[i], cuts[i + 1]
        k = int(round((s % 1.0) * n))
        col = srgb_lin(st["stone"], _tone(st, k, seed, 3) * tone_k)
        cs = [(0.003 + hsh(k, q, seed) * 0.01) if hsh(k, q, 5, seed) < 0.35 * chip else 0.0 for q in range(4)]
        pl = W.chipped(e - s - joint, z1 - z0, *cs)
        c = wf.p((s + e) / 2, (t0 + t1) / 2, (z0 + z1) / 2)
        part.solids.append(Solid(c, wf.R("U"), pl, (t1 - t0) / 2, col, KM.K_STONE, hsh(k, seed, 9),
                                 bev=min(st.get("bev", 0.02), st.get("fbev", 0.016))))


def parapet(style, A, U, N, length, z, part, seed=7.0, cornice=True, inner_start=False):
    """A parapet run from A along U (its dressed face toward N), its ends running through the corner piers.
    inner_start: A is an inside corner where another run (along N) stands: this one starts at that run's face, its
    coping and cornice past the other's (overlapping stone there lit black: each face shadowed the other)."""
    st = _st(style)
    T = st["T"]
    zt = z + PH - COPE_H
    e = T / 2 + 0.02
    wf = W.WF(np.asarray(A, float) - W.unit(U) * e, U, N)
    s_wall = e + T / 2 if inner_start else 0.0
    s_cope = e + T / 2 + COPE_OUT + 0.002 if inner_start else 0.0
    s_corn = e + T / 2 + CORN_OUT + 0.002 if inner_start else 0.0
    w2 = W.WF(wf.p(s_wall, 0, 0) * np.array([1, 1, 0]), U, N)
    wp = W.wall(style, w2.A, U, N, length + 2 * e - s_wall, z, zt, [], (0.0, 0.0), seed=seed)
    if W.STYLES[style]["body"] == "adobe":     # (no roof beams through a parapet: the vigas stay under the roof)
        wp.solids = [s for s in wp.solids if s.kind != KM.K_WOOD]
    part.add(wp)
    # the coping: long flat stones over the top, standing out past both faces
    _course(wf, st, s_cope, length + 2 * e, zt, zt + COPE_H, -T / 2 - COPE_OUT, T / 2 + COPE_OUT, 0.5, seed + 1, part, 0.8)
    if st.get("crenels"):     # (castles, owner 2026-12-19: battlements) merlons on the coping, two a cell, the same
        # places on every run (world cell quarters), each two courses of the wall's stone under a cap
        zb = zt + COPE_H
        for k in range(-2, int(length + 2 * e) + 3):
            for c in (k + 0.25, k + 0.75):
                m0, m1 = max(e + c - MERLON_W / 2, s_cope + 0.01), min(e + c + MERLON_W / 2, length + 2 * e)
                if m1 - m0 < 0.08:
                    continue
                _course(wf, st, m0, m1, zb, zb + MERLON_H * 0.5, -T / 2 + 0.01, T / 2 - 0.01, 1.0, seed + 3 + k, part)
                _course(wf, st, m0, m1, zb + MERLON_H * 0.5, zb + MERLON_H, -T / 2 + 0.01, T / 2 - 0.01, 1.0, seed + 5 + k,
                        part)
                _course(wf, st, m0 - 0.015, m1 + 0.015, zb + MERLON_H, zb + MERLON_H + 0.05, -T / 2 - 0.015, T / 2 + 0.015,
                        1.0, seed + 7 + k, part, 0.8)
    if cornice:   # a course standing out at the parapet's foot, over the wall below (the outer face only)
        _course(wf, st, s_corn, length + 2 * e, z - CORN_H * 0.4, z + CORN_H * 0.6, T / 2 - 0.02, T / 2 + CORN_OUT,
                0.5, seed + 2, part, 0.8)


def pier(style, x, y, z, part, seed=11.0):
    """A square corner pier of stacked blocks, from the cornice to above the parapet, with a cap stone."""
    st = _st(style)
    top = z + PH + PIER_UP
    zc = z          # (from the deck up: a foot below it showed as a dark rim inside the back corner)
    hw = PIER_W / 2
    # mortar core
    part.solids.append(box((x, y, (zc + top - PIER_CAP) / 2), (PIER_W - 0.03, PIER_W - 0.03, top - PIER_CAP - zc - 0.01),
                           srgb_lin(st["mortar"]),
                           KM.K_STONE, bev=0.0))
    k = 0
    zz = zc
    courses = [CORN_H, 0.19, 0.19, PH - CORN_H - 0.38 + PIER_UP - PIER_CAP]
    for h in courses:
        z1 = zz + h
        col = srgb_lin(st["stone"], _tone(st, k, seed, x, y))
        out = 0.012 if k == 0 else 0.0
        cs = [(0.004 + hsh(k, q, seed) * 0.012) if hsh(k, q, 3) < 0.5 * st.get("fchip", 1.0) else 0.0 for q in range(4)]
        pl = W.chipped(PIER_W + 2 * out, z1 - zz - 0.014, *cs)
        # two crossing slabs make the block (chips on its vertical edges show from both faces)
        part.solids.append(Solid((x, y, (zz + z1) / 2), np.stack([np.array([1.0, 0, 0]), np.array([0, 0, 1.0]),
                                                                  np.array([0, -1.0, 0])]),
                                 pl, hw + out, col, KM.K_STONE, hsh(k, seed, 7), bev=min(st.get("bev", 0.02), st.get("fbev", 0.018))))
        zz = z1
        k += 1
    cw = PIER_W + 0.08
    part.solids.append(Solid((x, y, top - PIER_CAP / 2), np.eye(3),
                             W.chipped(cw, cw, 0.01, 0.01, 0.01, 0.01), PIER_CAP / 2,
                             srgb_lin(st["stone"], _tone(st, 9, seed, x, y) * 0.8), KM.K_STONE, hsh(seed, 3),
                             bev=0.02))


HATCH_W = 0.52       # the roof hatch opening: across the stair
HATCH_L = 0.64       # along it
HATCH_DEEP = 1.15    # how far down the shaft is drawn (a dark floor closes it)
KERB_W, KERB_H = 0.075, 0.065
WOOD = "#6e4c30"


def hatch_hole(cx, cy, axis):
    """The opening's plan rect for a hatch in the cell centred at (cx, cy); axis 'y': the stair runs along y (top at
    the far, +y end, so its treads show through the opening), 'x': along x (top at the far, -x end). Set over a little
    toward the camera, leaving room for the lid on the side away from it."""
    a0, a1 = -HATCH_L / 2, HATCH_L / 2
    sh = 0.05
    if axis == "y":
        return (cx - HATCH_W / 2 + sh, cx + HATCH_W / 2 + sh, cy + a0, cy + a1)
    return (cx - a1, cx - a0, cy - HATCH_W / 2 - sh, cy + HATCH_W / 2 - sh)


def hatch(style, cx, cy, axis, z, part, seed=4.0):
    """A roof hatch: a stone kerb round the opening, the shaft lined in the wall stone, a wooden stair coming up to
    the far edge, and the plank lid standing open on its hinges along the side away from the camera."""
    st = _st(style)
    x0, x1, y0, y1 = hatch_hole(cx, cy, axis)
    Z = np.array([0, 0, 1.0])
    # local frame: a along the stair (0 at the near edge, growing away from the camera), b across; Ub x Z = -Ua
    if axis == "y":
        A0, Ua, Ub = np.array([cx, y0, 0.0]), np.array([0, 1.0, 0]), np.array([1.0, 0, 0])
    else:
        A0, Ua, Ub = np.array([x1, cy, 0.0]), np.array([-1.0, 0, 0]), np.array([0, 1.0, 0])
    L, Wd, K = HATCH_L, HATCH_W, KERB_W

    def w(a, b, zz=0.0):
        return A0 + a * Ua + b * Ub + zz * Z

    # (every wall frame below has U x Z = N, N pointing out of the stone's dressed face)
    kerb = [(w(-K / 2, -Wd / 2 - K), Ub, Wd + 2 * K),          # near side, facing the camera (-Ua)
            (w(L + K / 2, Wd / 2 + K), -Ub, Wd + 2 * K),       # far side (+Ua)
            (w(L, -Wd / 2 - K / 2), -Ua, L),                   # side -b (faces -Ub)
            (w(0, Wd / 2 + K / 2), Ua, L)]                     # side +b (faces +Ub)
    for j, (A, U, ln) in enumerate(kerb):
        _course(W.WF(A, U, np.cross(U, Z)), st, 0.0, ln, z - 0.01, z + KERB_H, -K / 2, K / 2, 0.34, seed + j, part, 0.8)
    lining = [(w(0, Wd / 2), -Ub, Wd), (w(L, -Wd / 2), Ub, Wd), (w(0, -Wd / 2), Ua, L), (w(L, Wd / 2), -Ua, L)]
    zz = z - SLAB_T
    k = 0
    while zz > z - HATCH_DEEP + 0.01:
        zb = max(z - HATCH_DEEP, zz - 0.2)
        for j, (A, U, ln) in enumerate(lining):
            _course(W.WF(A, U, np.cross(U, Z)), st, -0.06, ln + 0.06, zb, zz - 0.012, -0.12, 0.0, 0.42,
                    seed + k * 5 + j, part, 0.7)
        zz = zb
        k += 1
    # the building under the roof round the shaft, held out: it hides the shaft's outside (which no wall piece
    # would cover) and leaves the walls drawn under this piece showing
    zt_h, zb_h = z - SLAB_T - 0.025, z - HATCH_DEEP - 0.3
    g = 0.115      # (over the lining's back by a little: a gap showed its edges)
    show = bool(__import__("os").environ.get("K4_SHOWHOLD"))
    for (p0, p1, q0, q1) in _rect_minus((cx - 0.495, cx + 0.495, cy - 0.495, cy + 0.495), [(x0 - g, x1 + g, y0 - g, y1 + g)]):
        part.solids.append(box(((p0 + p1) / 2, (q0 + q1) / 2, (zt_h + zb_h) / 2), (p1 - p0, q1 - q0, zt_h - zb_h),
                               srgb_lin("#c02020"), 0, 0.0, bev=0.0))
        part.solids[-1].hold = not show
    fl = w(L / 2, 0, z - HATCH_DEEP - 0.03)
    part.solids.append(box(tuple(fl), (L + 0.24, Wd + 0.24, 0.06) if axis == "x" else (Wd + 0.24, L + 0.24, 0.06),
                           srgb_lin("#2a221c"), KM.K_WOOD, bev=0.0))
    # (and under the shaft's floor, held out too: the stair's feet and the floor's edges showed below it)
    zf = z - HATCH_DEEP - 0.07
    part.solids.append(box(((x0 + x1) / 2, (y0 + y1) / 2, (zf + zb_h) / 2), (x1 - x0 + 2 * g + 0.01, y1 - y0 + 2 * g + 0.01,
                                                                          zf - zb_h), srgb_lin("#c02020"), 0, 0.0, bev=0.0))
    part.solids[-1].hold = not show
    # the stair: treads and risers coming up to the far edge (risers facing the camera), between two stringers
    rise, tread = 0.178, 0.25
    tw = Wd - 0.08
    for i in range(int(HATCH_DEEP / rise) + 1):
        zt = z - (i + 1) * rise
        if zt < z - HATCH_DEEP:
            break
        a_1 = L - i * tread + 0.03
        a_0 = a_1 - tread - 0.03
        if a_1 < 0.02:
            break
        a_0 = max(a_0, -0.1)        # (the flight runs on under the roof, out of sight: it stops behind the lining)
        part.solids.append(Solid(tuple(w((a_0 + a_1) / 2, 0, zt - 0.02)), np.stack([Ub, Ua, Z]),
                                 W.chipped(tw, a_1 - a_0, 0, 0, 0, 0), 0.02, srgb_lin(WOOD, (hsh(i, seed) - 0.5) * 0.25),
                                 KM.K_WOOD, hsh(i, 3), bev=0.006))
        part.solids.append(Solid(tuple(w(a_1 - 0.044, 0, zt + rise / 2 - 0.02)), np.stack([Ub, Z, -Ua]),
                                 W.chipped(tw - 0.02, rise - 0.04, 0, 0, 0, 0), 0.012, srgb_lin(WOOD, -0.25), KM.K_WOOD,
                                 hsh(i, 5), bev=0.004))
    sd = -Ua * tread - Z * rise
    su = W.unit(sd)
    ln = (L + 0.13) / tread * np.linalg.norm(sd)
    for sb in (-1, 1):
        p0 = w(L + 0.03, sb * (Wd / 2 - 0.035), z - 0.05)
        sv = np.cross(Ub, su)
        part.solids.append(Solid(tuple(p0 + su * ln / 2), np.stack([su, sv, Ub]), W.chipped(ln, 0.16, 0, 0, 0, 0), 0.024,
                                 srgb_lin(WOOD, -0.12), KM.K_WOOD, hsh(sb, seed), bev=0.008))
    # the lid, standing open on its hinges along the kerb away from the camera: four planks, two iron straps on the side facing the camera
    nc = Ub if np.dot(Ub, (1.0, -1.0, 0.0)) > 0 else -Ub      # (the side of the lid facing the camera)
    lb = -float(np.dot(nc, Ub)) * (Wd / 2 + K + 0.035)
    lw, lh = L + 0.06, Wd + 0.06
    for q in range(4):
        aq = -0.03 + (q + 0.5) * lw / 4
        part.solids.append(Solid(tuple(w(aq, lb, z + KERB_H + lh / 2)), np.stack([Ua, Z, Ub]),
                                 W.chipped(lw / 4 - 0.008, lh, 0, 0, 0, 0), 0.022,
                                 srgb_lin(WOOD, (hsh(q, seed, 2) - 0.5) * 0.3), KM.K_WOOD, hsh(q, 7), bev=0.006))
    for zs in (0.14, lh - 0.14):
        c = w(L / 2, lb, z + KERB_H + zs) + nc * 0.025
        part.solids.append(Solid(tuple(c), np.stack([Ua, Z, Ub]), W.chipped(lw - 0.05, 0.05, 0, 0, 0, 0), 0.004,
                                 srgb_lin("#2b2826"), KM.K_METAL, 1.0, bev=0.0))
    return (x0, x1, y0, y1)


def flat_roof(style, n=5, hatches=()):
    z = W.TOP
    h = n / 2.0
    parts = {k: W.Part() for k in ("deck", "par_ny", "par_px", "par_py", "par_nx", "piers")}
    holes = [hatch_hole(cx, cy, ax) for (cx, cy, ax) in hatches]
    deck(style, -h, h, -h, h, z, parts["deck"], holes=holes)
    for (cx, cy, ax) in hatches:
        hatch(style, cx, cy, ax, z, parts["deck"])
    # front runs: outer face to camera; back runs: inner face (built facing -y / +x, the camera's side, at the far line)
    parapet(style, (-h, -h, 0), (1, 0, 0), (0, -1, 0), n, z, parts["par_ny"], seed=7.0)
    parapet(style, (h, -h, 0), (0, 1, 0), (1, 0, 0), n, z, parts["par_px"], seed=8.0)
    parapet(style, (-h, h, 0), (1, 0, 0), (0, -1, 0), n, z, parts["par_py"], seed=7.0, cornice=False)
    parapet(style, (-h, -h, 0), (0, 1, 0), (1, 0, 0), n, z, parts["par_nx"], seed=8.0, cornice=False)
    for (x, y) in ((h, -h), (-h, -h), (h, h), (-h, h)):
        pier(style, x, y, z, parts["piers"])
    return parts
