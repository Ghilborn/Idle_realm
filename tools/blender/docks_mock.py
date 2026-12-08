"""Tier-1 mock-up: the harbour pier (one big pier, owner decision 2026-12-08, docs/plans/docks.md) and its boats.

    blender -b --python tools/blender/docks_mock.py -- <out_dir> --shot=<in-game frame 720x1280> [--samples=12]
        [--noshadow] [--only=cells|boats]

Pier pieces are 1x1 cells (deck + edge kinds + dressing) on the kit v3 lattice, rendered with the kit v3 renderer
(real Cycles light, object-index ownership, ground shadow sprites); boats are whole sprites (hull + sail rendered
as each other's neighbour so they stack). The pier runs along +y (up-right on screen) out from the shore; +x is the
side facing the camera. Writes docks_still.png: today's in-game docks | the new pier and boats on today's water,
both 720x1280 phone px.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_render as R  # noqa: E402
import kit3_families as F3  # noqa: E402
import kit3_props as PR  # noqa: E402
import kit3_pieces as P  # noqa: E402
import common as C  # noqa: E402
from kit3_style import Vox, sub, put, box, hsh, GV  # noqa: E402
from kit3_props import lathe, post, beam_between, ring  # noqa: E402
import kit3_fountain_mock as FM  # noqa: E402  (resize, paste, hero_sprite; its main() is guarded below)

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PHONE = FM.PHONE
# Warm sunlit harbour timber (reference_art/docks/docks_boats_reference.jpg), hull a shade deeper, cream sailcloth.
PR.PAL.update({
    "dk": "#a06a3c", "dkl": "#b98149", "dkd": "#6c4325", "pile": "#5c3920", "hull": "#93603a", "hulld": "#5d3a21",
    "hullw": "#4a3222", "sail": "#e6dac0", "saild": "#cdbf9f", "foam": "#e6eff0", "crate": "#a77748",
})
m = PR.m
DZ = 0.36            # deck top above the water (units)
PT = 0.05            # plank thickness
EDGE = 0.43          # pile line inside the cell edge


# --------------------------------------------------------------------------------------------------------------
# Pier cell
# --------------------------------------------------------------------------------------------------------------
SIDES = {"+x": (1, 0), "-x": (-1, 0), "+y": (0, 1), "-y": (0, -1)}


def _at(side, n, u):
    """Point n out from the centre toward side, u along the edge."""
    nx, ny = SIDES[side]
    return (nx * n - ny * u, ny * n + nx * u)


def _band(S, side, n0, n1, u0, u1, z0, z1, name, tone=0.0):
    """Box n0..n1 out toward side, u0..u1 along the edge."""
    a, b = _at(side, n0, u0), _at(side, n1, u1)
    return box(S, min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), z0, z1, m(name), tone)


def _wood_tone(seed):
    return lambda s: (hsh(np.floor((s.X + s.Y) / 0.16), seed) - 0.5) * 0.16 + (hsh(np.floor(s.Z / 0.05), seed + 3) - 0.5) * 0.05


def pile(S, x, y, top, seed=1, r=0.072):
    lathe(S, x, y, 0.0, top, lambda Z: r + 0.004 * np.sin(Z * 23 + seed), "pile",
          lambda s, rad, a: (hsh(np.floor(a * 3.0), seed) - 0.5) * 0.16 - 0.16 * (s.Z < 0.1) + 0.05 * (s.Z > top - 0.03))
    ring(S, x, y, 0.012, r + 0.035, 0.016, "xy", "foam", tone=0.0)


def deck(S, var, gx, gy, axis="y"):
    """Planks across the pier, on two stringers. axis: the pier's run ("y": boards along x, seams between them
    along y; "x": boards along y)."""
    s = sub(S, -0.5, 0.5, -0.5, 0.5, DZ - PT, DZ)
    A, Bc = (s.Y, s.X) if axis == "y" else (s.X, s.Y)     # A: across the boards, Bc: along them
    ga, gb = (gy, gx) if axis == "y" else (gx, gy)
    bw = 1.0 / 7
    b = np.floor((A + 0.5) / bw) + ga * 7
    fr = ((A + 0.5) / bw) % 1.0 * bw
    seam = fr < 1.3 * GV
    piece = np.floor((Bc + 0.5 + gb + hsh(b, 2) * 3.0) / 1.5)
    t = (hsh(b, piece, var) - 0.5) * 0.24 - seam * 0.2 + (hsh(np.floor(Bc / 0.11), b, 9) - 0.5) * 0.07
    nail = (np.abs(((Bc + 0.5) % 0.5) - 0.06) < 1.2 * GV) & (np.abs(fr - bw * 0.3) < 1.0 * GV)
    nm = np.where(nail, m("iron2"), np.where(hsh(b, piece, 4) > 0.82, m("dkl"), m("dk")))
    put(S, s, ~seam | (s.Z < DZ - PT + 2 * GV), nm, t, noise=0.03)
    for o in (-0.3, 0.3):
        if axis == "y":
            box(S, o - 0.045, o + 0.045, -0.5, 0.5, DZ - PT - 0.09, DZ - PT, m("dkd"), _wood_tone(3))
        else:
            box(S, -0.5, 0.5, o - 0.045, o + 0.045, DZ - PT - 0.09, DZ - PT, m("dkd"), _wood_tone(3))


def edge(S, side, kind, var):
    """The pile line of one cell edge and what stands on it: rail, rope (posts with a swag), ladder, open."""
    # fascia board along the edge
    _band(S, side, EDGE + 0.02, 0.5, -0.5, 0.5, DZ - PT - 0.1, DZ - 0.01, "dkd", _wood_tone(5))
    px, py = _at(side, EDGE + 0.0, 0.0)
    if kind in ("rail", "open", "ladder"):
        pile(S, px, py, DZ - PT, seed=var + 2)
    if kind == "rail":
        cx, cy = _at(side, EDGE - 0.01, 0.0)
        post(S, cx, cy, DZ - 0.02, 0.98, 0.045, "dkd", seed=var)
        for z in (0.62, 0.9):
            _band(S, side, EDGE - 0.04, EDGE + 0.02, -0.5, 0.5, z, z + 0.06, "dk", _wood_tone(z * 10 + var))
    if kind == "rope":
        pile(S, px, py, 0.72, seed=var + 4, r=0.08)
        lathe(S, px, py, 0.70, 0.74, lambda Z: 0.088, "dkd", 0.0)
        # swag to the next post each way: lowest half way between posts (at the cell edge)
        top, sag = 0.62, 0.17
        for sgn in (-1, 1):
            pts = []
            for k in range(7):
                u = sgn * 0.5 * k / 6
                z = top - sag * (abs(u) / 0.5) ** 1.6
                pts.append(_at(side, EDGE, u) + (z,))
            for p0, p1 in zip(pts, pts[1:]):
                beam_between(S, p0, p1, 1.3 * GV, "rope", tone=-0.05)
        ring(S, px, py, 0.62, 0.095, 0.014, "xy", "rope", tone=-0.03)
    if kind == "ladder":
        for u in (0.1, 0.32):
            a = _at(side, 0.5 + 0.02, u)
            box(S, a[0] - 0.02, a[0] + 0.02, a[1] - 0.02, a[1] + 0.02, 0.0, DZ + 0.1, m("dkd"), 0.0)
        for z in np.arange(0.06, DZ, 0.09):
            a, b2 = _at(side, 0.5 + 0.0, 0.1), _at(side, 0.5 + 0.04, 0.32)
            box(S, min(a[0], b2[0]), max(a[0], b2[0]), min(a[1], b2[1]), max(a[1], b2[1]), z, z + 0.025, m("dk"), -0.05)


def crate(S, x, y, z, w, seed):
    s = box(S, x - w, x + w, y - w, y + w, z, z + 2 * w * 0.9, m("crate"),
            lambda s: (hsh(np.floor((s.X + s.Y + s.Z * 0.0) / 0.06), seed) - 0.5) * 0.14 + (hsh(np.floor(s.Z / 0.07), seed) - 0.5) * 0.1)
    h = z + 2 * w * 0.9
    for (x0, x1, y0, y1) in ((x - w - GV, x - w + 2 * GV, y - w - GV, y + w + GV), (x + w - 2 * GV, x + w + GV, y - w - GV, y + w + GV),
                             (x - w - GV, x + w + GV, y - w - GV, y - w + 2 * GV), (x - w - GV, x + w + GV, y + w - 2 * GV, y + w + GV)):
        box(S, x0, x1, y0, y1, z, z + 3 * GV, m("dkd"), 0.0)
        box(S, x0, x1, y0, y1, h - 3 * GV, h, m("dkd"), 0.0)
    return s


def barrel(S, x, y, z, seed):
    lathe(S, x, y, z, z + 0.4, lambda Z: 0.13 + 0.025 * np.sin(np.clip((Z - z) / 0.4, 0, 1) * math.pi), "barrel",
          lambda s, r, a: (hsh(np.floor(a * 7), seed) - 0.5) * 0.18)
    for zz in (0.06, 0.33):
        ring(S, x, y, z + zz, 0.145, 0.012, "xy", "iron2", tone=0.0)
    lathe(S, x, y, z + 0.39, z + 0.405, lambda Z: 0.12, "endgrain", -0.1)


def coil(S, x, y, z):
    for k in range(3):
        ring(S, x, y, z + 0.02 + k * 0.026, 0.11 - k * 0.012, 0.02, "xy", "rope", tone=(k - 1) * 0.05)


def lantern(S, x, y, ax, ay):
    """Post with an arm toward (ax, ay) and a hanging iron lantern (glowing core)."""
    post(S, x, y, DZ - 0.02, 1.55, 0.04, "dkd", seed=7)
    hx, hy = x + ax * 0.24, y + ay * 0.24
    beam_between(S, (x, y, 1.47), (hx, hy, 1.47), 0.022, "dkd")
    beam_between(S, (x, y, 1.3), (x + ax * 0.12, y + ay * 0.12, 1.47), 0.014, "iron")
    beam_between(S, (hx, hy, 1.47), (hx, hy, 1.36), 0.007, "iron")
    box(S, hx - 0.05, hx + 0.05, hy - 0.05, hy + 0.05, 1.33, 1.36, m("iron"), 0.0)
    box(S, hx - 0.045, hx + 0.045, hy - 0.045, hy + 0.045, 1.2, 1.33, m("lamp"), 0.0, glow=True)
    for dx in (-0.045, 0.045):
        for dy in (-0.045, 0.045):
            box(S, hx + dx - GV, hx + dx + GV, hy + dy - GV, hy + dy + GV, 1.18, 1.36, m("iron"), 0.0)
    box(S, hx - 0.055, hx + 0.055, hy - 0.055, hy + 0.055, 1.17, 1.2, m("iron"), 0.0)


def cell(sig):
    """sig = (gx, gy, ((side, kind), ...), (extra, ...)) -> Vox."""
    gx, gy, edges, extras = sig
    S = Vox(-0.62, 0.62, -0.62, 0.62, 1.6)
    var = int(hsh(gx, gy, 1) * 7)
    deck(S, var, gx, gy)
    for side, kind in edges:
        edge(S, side, kind, var)
    for ex in extras:
        k, _, a = ex.partition(":")
        if k == "crates":
            crate(S, -0.12, 0.05, DZ, 0.16, 3)
            crate(S, 0.2, -0.12, DZ, 0.13, 5)
            crate(S, -0.1, 0.03, DZ + 0.29, 0.12, 7)
        elif k == "barrels":
            barrel(S, 0.15, 0.1, DZ, 2)
            barrel(S, -0.17, 0.18, DZ, 3)
        elif k == "coil":
            coil(S, 0.12, -0.15, DZ)
        elif k == "lantern":
            sx, sy = SIDES[a]
            lantern(S, sx * 0.3, sy * 0.3, sx, sy)
        elif k == "bollard":
            lathe(S, -0.1, 0.1, DZ, DZ + 0.2, lambda Z: 0.06 + 0.02 * (Z > DZ + 0.16), "iron2", 0.05)
    return S


# --------------------------------------------------------------------------------------------------------------
# Boats (built along y, bow toward +y)
# --------------------------------------------------------------------------------------------------------------
def hull(S, L, B, H, sheer, deckz=None, keel=0.32, seed=1):
    """Double-ended clinker hull from the waterline (z = 0) up. deckz: a planked deck that high, else an open boat."""
    s = sub(S, -B / 2 - 0.05, B / 2 + 0.05, -L / 2 - 0.1, L / 2 + 0.1, 0.0, H + sheer + 0.05)
    t = np.clip(np.abs(s.Y) / (L / 2), 0, 1.2)
    bh = (B / 2) * np.clip(1 - t ** 2.3, 0, 1) ** 0.62
    w = bh * (keel + (1 - keel) * np.clip(s.Z / (0.75 * H), 0, 1) ** 0.55)
    top = H + sheer * t ** 2.4
    ax = np.abs(s.X)
    body = (ax <= w) & (s.Z <= top) & (t < 1.0)
    shell = 3 * GV if deckz is not None else 2.2 * GV
    floor = deckz if deckz is not None else 0.09
    hollow = (ax < w - shell) & (s.Z > floor)
    k = np.floor(s.Z / 0.1)
    lip = ((s.Z / 0.1) % 1.0) < 0.16
    wet = s.Z < 0.07
    tn = (hsh(k, np.floor(s.Y / 0.6), seed) - 0.5) * 0.16 - lip * 0.16 - wet * 0.25 + (hsh(np.floor(s.Y / 0.09), k, 3) - 0.5) * 0.05
    nm = np.where(wet, m("hullw"), np.where(lip, m("hulld"), m("hull")))
    put(S, s, body & ~hollow, nm, tn, noise=0.03)
    # wale (rubbing strake) and cap rail
    wz = H * 0.62
    wl = (np.abs(s.Z - wz) < 0.035) & (ax <= w + 1.8 * GV) & (ax > w - shell) & (t < 0.98)
    put(S, s, wl, m("hulld"), -0.05, noise=0.02)
    cap = (s.Z > top - 2 * GV) & (s.Z <= top) & (ax <= w + GV) & (ax > w - shell - 2 * GV) & (t < 1.0)
    put(S, s, cap, m("dkd"), 0.0, noise=0.02)
    if deckz is not None:
        d = (ax < w - shell) & (s.Z > deckz - 3 * GV) & (s.Z <= deckz)
        bw = 0.1
        pb = np.floor(s.X / bw)
        dseam = ((s.X / bw) % 1.0) < 0.14
        put(S, s, d, m("dk"), (hsh(pb, np.floor(s.Y / 1.3 + hsh(pb, 2)), 5) - 0.5) * 0.2 - dseam * 0.18, noise=0.03)
    return t, w, top


def stem_posts(S, L, H, sheer, ext=0.3):
    for sgn in (-1, 1):
        y = sgn * (L / 2 - 0.04)
        box(S, -0.035, 0.035, y - 0.05, y + 0.05, 0.0, H + sheer + ext, m("hulld"), -0.05)


def rowboat():
    L, B, H, sh = 2.3, 0.95, 0.36, 0.1
    S = Vox(-0.62, 0.62, -1.3, 1.3, 0.75)
    hull(S, L, B, H, sh, deckz=None, keel=0.35, seed=4)
    stem_posts(S, L, H, sh, 0.06)
    for y in (-0.45, 0.35):
        box(S, -0.36, 0.36, y - 0.08, y + 0.08, 0.24, 0.28, m("dk"), -0.02)
    box(S, -0.2, 0.2, -0.85, -0.7, 0.2, 0.3, m("dk"), 0.0)    # stern seat
    box(S, -0.3, 0.3, -0.2, 0.15, 0.09, 0.11, m("dkd"), 0.0)   # bottom boards
    for sgn in (-1, 1):   # oars shipped along the thwarts
        beam_between(S, (sgn * 0.16, -0.95, 0.31), (sgn * 0.22, 0.95, 0.31), 0.022, "dkl")
        box(S, sgn * 0.22 - 0.04, sgn * 0.22 + 0.04, 0.72, 1.02, 0.29, 0.32, m("dkl"), 0.05)
    coil(S, 0.0, 0.82, 0.11)
    return S


def cog():
    L, B, H, sh = 7.4, 2.5, 1.05, 0.5
    deckz = H - 0.32
    S = Vox(-1.75, 1.75, -4.0, 4.0, 6.4)
    hull(S, L, B, H, sh, deckz=deckz, keel=0.3, seed=2)
    stem_posts(S, L, H, sh, 0.32)
    # bulwark stanchions
    for y in np.arange(-3.0, 3.01, 0.45):
        t = abs(y) / (L / 2)
        w = (B / 2) * (1 - t ** 2.3) ** 0.62
        top = H + sh * t ** 2.4
        for sgn in (-1, 1):
            box(S, sgn * (w - 0.07) - 0.03, sgn * (w - 0.07) + 0.03, y - 0.03, y + 0.03, deckz, top + 0.06, m("dkd"), -0.02)
    # hatch, deck cargo
    hz = deckz
    box(S, -0.45, 0.45, -1.6, -0.6, hz, hz + 0.12, m("dkd"), 0.0)
    box(S, -0.4, 0.4, -1.55, -0.65, hz + 0.12, hz + 0.15, m("dk"), 0.05)
    barrel(S, 0.55, 1.35, hz, 5)
    barrel(S, 0.25, 1.62, hz, 6)
    crate(S, -0.55, 1.5, hz, 0.17, 9)
    coil(S, -0.5, -2.4, hz)
    # tiller at the stern
    beam_between(S, (0.0, -3.55, H + sh * 0.9), (0.0, -2.75, hz + 0.55), 0.03, "dkd")
    # mast, yard, sail
    my = 0.35
    lathe(S, 0, my, hz, 6.1, lambda Z: 0.085 - 0.02 * (Z - hz) / (6.1 - hz), "dkd",
          lambda s, r, a: (hsh(np.floor(a * 2.5), 7) - 0.5) * 0.12)
    box(S, -0.11, 0.11, my - 0.11, my + 0.11, 5.75, 5.95, m("hulld"), -0.05)      # masthead block
    for z in (2.0, 2.9, 3.8, 4.7):  # iron bands on the mast
        ring(S, 0, my, z, 0.083, 0.008, "xy", "iron", tone=0.0)
    yz, yh = 5.55, 1.65
    beam_between(S, (-yh, my + 0.12, yz), (yh, my + 0.12, yz), 0.045, "dkd")
    z0, z1, hw = 2.05, 5.5, 1.55
    s = sub(S, -hw - 0.05, hw + 0.05, my, my + 0.75, z0, z1)
    u = np.clip((s.Z - z0) / (z1 - z0), 0, 1)
    xs = s.X / hw
    foot = z0 + 0.12 * xs ** 2                         # the foot curves up toward the clews
    belly = 0.3 * (1 - xs ** 2) * np.clip((s.Z - z0) / 0.35, 0, 1) ** 0.5   # billows as a cylinder: voxel steps run down the seams
    yc = my + 0.16 + belly
    sheet = (np.abs(s.Y - yc) < 1.8 * GV) & (np.abs(xs) <= 1.0) & (s.Z >= foot)
    seam = ((s.X + hw) / 0.26 % 1.0) < 0.07
    band = np.abs(s.Z - (z0 + 0.7)) < 0.02
    tn = (hsh(np.floor((s.X + hw) / 0.26), 3) - 0.5) * 0.06 - seam * 0.1 - band * 0.08 + 0.1 * (belly - 0.2)
    put(S, s, sheet, np.where(seam | band, m("saild"), m("sail")), tn, noise=0.02)
    # rigging
    rp = 1.1 * GV
    top = (0, my, 5.9)
    beam_between(S, top, (0, L / 2 - 0.05, H + sh + 0.25), rp, "rope", -0.1)     # forestay
    beam_between(S, top, (0, -L / 2 + 0.05, H + sh + 0.25), rp, "rope", -0.1)    # backstay
    for sgn in (-1, 1):
        for dy in (-0.35, 0.0, 0.35):
            beam_between(S, (0, my, 5.7), (sgn * 1.12, my - 0.25 + dy, H + 0.02), rp, "rope", -0.12)   # shrouds
        beam_between(S, (sgn * hw, my + 0.16, z0 + 0.12), (sgn * 0.9, -1.6, H + 0.05), rp, "rope", -0.1)  # sheets
        beam_between(S, (sgn * yh, my + 0.12, yz), (sgn * 0.3, my, 6.0), rp, "rope", -0.1)              # lifts
    return S


# --------------------------------------------------------------------------------------------------------------
# The harbour plan of the mock-up (cells; pier along +y, the camera side is +x)
# --------------------------------------------------------------------------------------------------------------
def plan():
    cells = {}
    run = 9        # walkway cells y 0..8, x -1..1; head y 9..11, x -3..3
    for y in range(run):
        for x in (-1, 0, 1):
            e, ex = [], []
            if x == -1:
                e.append(("-x", "ladder" if y == 6 else "rope"))   # the cog's berth (far side)
            if x == 1:
                e.append(("+x", "rail"))
            if (x, y) == (-1, 2) or (x, y) == (1, 7):
                ex.append("lantern:" + ("-x" if x < 0 else "+x"))
            if (x, y) == (-1, 5):
                ex.append("crates")
            if (x, y) == (1, 2):
                ex.append("coil")
            cells[(x, y)] = (tuple(e), tuple(ex))
    for y in range(run, run + 3):
        for x in range(-3, 4):
            e, ex = [], []
            if x == -3:
                e.append(("-x", "rail"))
            if x == 3:
                e.append(("+x", "rail"))
            if y == run and abs(x) > 1:
                e.append(("-y", "rail" if x < 0 else "rope"))
            if y == run + 2:
                e.append(("+y", "rope"))
            if (x, y) == (-3, run + 2):
                ex.append("lantern:-x")
            if (x, y) == (3, run + 2):
                ex.append("lantern:+x")
            if (x, y) == (-2, run + 1):
                ex.append("barrels")
            if (x, y) == (2, run + 1):
                ex.append("crates")
            if (x, y) == (0, run + 2):
                ex.append("bollard")
            cells[(x, y)] = (tuple(e), tuple(ex))
    boats = [("cog", -3.15, 4.4), ("rowboat", 2.05, 3.2), ("rowboat", 0.9, 13.1)]
    return cells, boats


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples = int(opts.get("samples", 12))
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)
    scene = R.setup(samples)
    tmp = os.path.join(work, "_t.png")
    ro = {"noglow": 1}
    if "noshadow" in opts:
        ro["noshadow"] = 1
    cells, boats = plan()
    spr, T = {}, {}
    # cells: unique by (edges, extras); the deck grain is keyed on the cell, but a few variants are enough here
    uniq = {}
    for (x, y), (e, ex) in sorted(cells.items()):
        key = (e, ex, (x * 7 + y * 3) % 3 if not ex else 0)
        uniq.setdefault(key, (x, y))
    print(f"{len(uniq)} cell pieces", flush=True)
    for i, (key, (x, y)) in enumerate(uniq.items()):
        pid = f"dk_{i}"
        t0 = time.time()
        FM.install(pid, cell((x, y, key[0], key[1])))
        r = R.render_piece(scene, "props", pid, {"kind": "cell"}, ro, tmp)
        F3._SCN.pop(("props", pid), None)
        spr[key] = r
        T[pid] = round(time.time() - t0, 1)
        print(f"{pid} {key} {T[pid]}s", flush=True)
    bspr = {}
    for kind in sorted({b[0] for b in boats}):
        t0 = time.time()
        FM.install("bt_" + kind, cog() if kind == "cog" else rowboat())
        bspr[kind] = R.render_piece(scene, "props", "bt_" + kind, {"kind": "cell", "cells": [3, 8]}, ro, tmp)
        F3._SCN.pop(("props", "bt_" + kind), None)
        T["bt_" + kind] = round(time.time() - t0, 1)
        d = bspr[kind]["day"][0]
        C.save_rgba(d, os.path.join(work, f"{kind}.png"))
        print(f"boat {kind} {d.shape[1]}x{d.shape[0]} {T['bt_' + kind]}s", flush=True)
    json.dump(T, open(os.path.join(work, "times.json"), "w"), indent=1)

    # ---- compose on today's water (sheet px, then down to phone px)
    shot = C.load_rgba(opts["shot"])[..., :3]
    wat = shot[200:420, 420:700]                     # open water, top right of the frame (phone px)
    Wp, Hp = 720, 1280
    reps = (Hp // wat.shape[0] + 2, Wp // wat.shape[1] + 2)
    tile = wat
    for ax in (0, 1):   # make the crop periodic: cross-fade with itself rolled half a period
        n = tile.shape[ax]
        w = np.sin(np.pi * (np.arange(n) + 0.5) / n) ** 2
        w = w[:, None, None] if ax == 0 else w[None, :, None]
        tile = tile * w + np.roll(tile, n // 2, axis=ax) * (1 - w)
    plate = np.tile(tile, (reps[0], reps[1], 1))[:Hp, :Wp]
    Ws, Hs = int(round(Wp / PHONE)), int(round(Hp / PHONE))
    cv = np.concatenate([FM.resize(np.concatenate([plate, np.ones(plate.shape[:2] + (1,), np.float32)], axis=2), 1 / PHONE)[:Hs, :Ws, :3],
                         np.ones((Hs, Ws, 1), np.float32)], axis=2)
    ox, oy = Ws * 0.07, Hs * 0.84

    def at(x, y, z=0.0):
        dx, dy = R.proj(x, y, z)
        return ox + dx, oy + dy

    items = []   # (depth, kind, payload)
    for (x, y), (e, ex) in cells.items():
        key = (e, ex, (x * 7 + y * 3) % 3 if not ex else 0)
        items.append((x - y, "cell", (x, y, spr[key])))
    for kind, bx, by in boats:
        items.append((bx - by + (0.6 if kind == "cog" else 0.0), "boat", (bx, by, bspr[kind])))
    hero = (0.0, 3.0)
    items.append((hero[0] - hero[1] + 0.01, "hero", hero))
    for _d, k, p in items:   # ground shadows first
        if k == "hero":
            continue
        sh = (p[2].get("shadow") or {}).get("ground")
        if sh:
            FM.paste(cv, sh[0], *at(p[0], p[1]), sh[1], "multiply")
    for _d, k, p in sorted(items, key=lambda it: it[0]):
        if k == "hero":
            for hl in FM.hero_sprite():
                FM.paste(cv, hl[0], *at(p[0], p[1], DZ), hl[1])
            continue
        sh = (p[2].get("shadow") or {}).get("body")
        if sh:
            FM.paste(cv, sh[0], *at(p[0], p[1]), sh[1], "multiply")
        FM.paste(cv, p[2]["day"][0], *at(p[0], p[1]), p[2]["day"][1])
    new = FM.resize(cv, PHONE)[:Hp, :Wp, :3]
    both = np.concatenate([shot[:Hp, :Wp], np.ones((Hp, 12, 3), np.float32) * 0.1, new], axis=1)
    C.save_rgba(np.concatenate([both, np.ones(both.shape[:2] + (1,), np.float32)], axis=2), os.path.join(out, "docks_still.png"))
    C.save_rgba(np.concatenate([new, np.ones(new.shape[:2] + (1,), np.float32)], axis=2), os.path.join(out, "docks_new.png"))
    print("saved", os.path.join(out, "docks_still.png"), flush=True)


if __name__ == "__main__":
    main()
