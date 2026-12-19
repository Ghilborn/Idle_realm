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


def _tone(st, *k):
    return (hsh(*k) - 0.5) * st.get("tone", 0.12) * 1.1


def deck(style, x0, x1, y0, y1, z, part, seed=2.0):
    """Paving in running bond, rows along x (0.25 deep, slabs 0.5 long, every other row shifted half a slab), periodic
    per cell so any two deck pieces meet; a mortar bed under it."""
    st = W.STYLES[style]
    stone, joint = st["stone"], 0.014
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
            w, h = b - a - joint, 0.25 - joint
            cs = [(0.003 + hsh(ii, jj, q, 3) * 0.014) if hsh(ii, jj, q, 7) < 0.4 else 0.0 for q in range(4)]
            pl = W.chipped(w, h, *cs)
            col = srgb_lin(stone, _tone(st, ii, jj, seed))
            zt = z + (hsh(ii, jj, 5) - 0.5) * 0.004
            part.solids.append(Solid(((a + b) / 2, ya + 0.125, zt - SLAB_T / 2), np.eye(3), pl, SLAB_T / 2, col,
                                     KM.K_STONE, hsh(ii, jj, 11), bev=min(st.get("bev", 0.02), 0.018)))
    part.solids.append(box(((x0 + x1) / 2, (y0 + y1) / 2, z - SLAB_T - 0.01), (x1 - x0, y1 - y0, 0.02),
                           srgb_lin(st["mortar"]), KM.K_STONE, bev=0.0))


def _course(wf, st, s0, s1, z0, z1, t0, t1, blen, seed, part, tone_k=1.0):
    """A run of dressed blocks between s0..s1 (lengths ~blen, joints repeating every unit), z0..z1, t0..t1."""
    joint = 0.014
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
        cs = [(0.003 + hsh(k, q, seed) * 0.01) if hsh(k, q, 5, seed) < 0.35 else 0.0 for q in range(4)]
        pl = W.chipped(e - s - joint, z1 - z0, *cs)
        c = wf.p((s + e) / 2, (t0 + t1) / 2, (z0 + z1) / 2)
        part.solids.append(Solid(c, wf.R("U"), pl, (t1 - t0) / 2, col, KM.K_STONE, hsh(k, seed, 9),
                                 bev=min(st.get("bev", 0.02), 0.016)))


def parapet(style, A, U, N, length, z, part, seed=7.0, cornice=True):
    """A parapet run from A along U (its dressed face toward N), its ends running through the corner piers."""
    st = W.STYLES[style]
    T = st["T"]
    zt = z + PH - COPE_H
    e = T / 2 + 0.02
    wf = W.WF(np.asarray(A, float) - W.unit(U) * e, U, N)
    part.add(W.wall(style, wf.A, U, N, length + 2 * e, z, zt, [], (0.0, 0.0), seed=seed))
    # the coping: long flat stones over the top, standing out past both faces
    _course(wf, st, 0.0, length + 2 * e, zt, zt + COPE_H, -T / 2 - COPE_OUT, T / 2 + COPE_OUT, 0.5, seed + 1, part, 0.8)
    if cornice:   # a course standing out at the parapet's foot, over the wall below (the outer face only)
        _course(wf, st, 0.0, length + 2 * e, z - CORN_H * 0.4, z + CORN_H * 0.6, T / 2 - 0.02, T / 2 + CORN_OUT,
                0.5, seed + 2, part, 0.8)


def pier(style, x, y, z, part, seed=11.0):
    """A square corner pier of stacked blocks, from the cornice to above the parapet, with a cap stone."""
    st = W.STYLES[style]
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
        cs = [(0.004 + hsh(k, q, seed) * 0.012) if hsh(k, q, 3) < 0.5 else 0.0 for q in range(4)]
        pl = W.chipped(PIER_W + 2 * out, z1 - zz - 0.014, *cs)
        # two crossing slabs make the block (chips on its vertical edges show from both faces)
        part.solids.append(Solid((x, y, (zz + z1) / 2), np.stack([np.array([1.0, 0, 0]), np.array([0, 0, 1.0]),
                                                                  np.array([0, -1.0, 0])]),
                                 pl, hw + out, col, KM.K_STONE, hsh(k, seed, 7), bev=min(st.get("bev", 0.02), 0.018)))
        zz = z1
        k += 1
    cw = PIER_W + 0.08
    part.solids.append(Solid((x, y, top - PIER_CAP / 2), np.eye(3),
                             W.chipped(cw, cw, 0.01, 0.01, 0.01, 0.01), PIER_CAP / 2,
                             srgb_lin(st["stone"], _tone(st, 9, seed, x, y) * 0.8), KM.K_STONE, hsh(seed, 3),
                             bev=0.02))


def flat_roof(style, n=5):
    z = W.TOP
    h = n / 2.0
    parts = {k: W.Part() for k in ("deck", "par_ny", "par_px", "par_py", "par_nx", "piers")}
    deck(style, -h, h, -h, h, z, parts["deck"])
    # front runs: outer face to camera; back runs: inner face (built facing -y / +x, the camera's side, at the far line)
    parapet(style, (-h, -h, 0), (1, 0, 0), (0, -1, 0), n, z, parts["par_ny"], seed=7.0)
    parapet(style, (h, -h, 0), (0, 1, 0), (1, 0, 0), n, z, parts["par_px"], seed=8.0)
    parapet(style, (-h, h, 0), (1, 0, 0), (0, -1, 0), n, z, parts["par_py"], seed=7.0, cornice=False)
    parapet(style, (-h, -h, 0), (0, 1, 0), (1, 0, 0), n, z, parts["par_nx"], seed=8.0, cornice=False)
    for (x, y) in ((h, -h), (-h, -h), (h, h), (-h, h)):
        pier(style, x, y, z, parts["piers"])
    return parts
