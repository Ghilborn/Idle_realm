"""Kit v4 harbour (owner 2026-12-20: docks "brought up to the new kit's quality"): the approved pier and boats
(docks_mock.py, sheet `harbour`, same piece ids and anchors, so DockView draws it unchanged) with the kit v4 floors' depth:

    deck     boards with open gaps (water and stringers show through), each board length at its own height, rounded
             worn edges, butt joints, wood grain and knots, a few silver-weathered boards, nail heads with rust stains
    piles    a dark wet band and green weed at the waterline, barnacles, a pale sawn top
    edges    fascia and rails with rounded edges and grain, rope swags as before
    barrels  staves with dark joints, crates with board grooves

    ~/bpyenv/bin/python tools/blender/docks4.py -- <out_dir> [--samples=32] [--only=id,id] [--nofx]
Writes <out_dir>/harbour.png/.json (+ _glow, _shadow) exactly as docks_render.py does.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import docks_mock as D  # noqa: E402
import kit3_props as PR  # noqa: E402
from kit3_style import sub, put, box, hsh, GV  # noqa: E402
from kit3_props import lathe, ring  # noqa: E402

PR.PAL.update({
    "dk": "#a26b3d", "dkl": "#b98149", "dkd": "#6c4325", "dkg": "#8d7865", "dkgl": "#a08b74",
    "pile": "#5c3920", "wet": "#2f2a22", "weed": "#3d4b26", "weedl": "#566a30", "barn": "#b9b3a6",
    "rust": "#7a5236", "staves": "#6a4630",
})
m = PR.m
DZ, PT = D.DZ, D.PT


def deck(S, var, gx, gy, axis="y"):
    """Boards across the pier on two stringers, kit v4 depth: open gaps, per-board heights, rounded edges, grain."""
    s = sub(S, -0.5, 0.5, -0.5, 0.5, DZ - PT, DZ)
    A, Bc = (s.Y, s.X) if axis == "y" else (s.X, s.Y)     # A: across the boards, Bc: along them
    ga, gb = (gy, gx) if axis == "y" else (gx, gy)
    bw = 1.0 / 7
    b = np.floor((A + 0.5) / bw) + ga * 7
    fr = ((A + 0.5) / bw) % 1.0 * bw                        # position across the board from its gap side
    gap = fr < 1.4 * GV                                     # open gap (the cell edges fall on gaps)
    off = np.floor((Bc + 0.5 + gb + hsh(b, 2) * 3.0) / 1.5)  # board length index (butt joints every 1.5 cells)
    pos = (Bc + 0.5 + gb + hsh(b, 2) * 3.0) % 1.5           # along the board length
    joint = pos < 1.2 * GV
    drop = np.floor(hsh(b, off, var, 5) * 3.0 - 0.6).clip(0, 2) * GV    # boards sit 0-2 voxels low
    edge_d = np.minimum(fr - 1.4 * GV, bw - fr)             # distance in from the board's long edges
    end_d = np.minimum(pos - 1.2 * GV, 1.5 - pos)
    worn = hsh(np.floor(Bc / 0.07), b, 11) > 0.55
    rnd = (edge_d < 1.1 * GV) | (end_d < 1.1 * GV) | ((edge_d < 2.1 * GV) & worn)
    ztop = DZ - drop - np.where(rnd, GV, 0.0)
    keep = ~gap & ~joint & (s.Z < ztop)
    grey = hsh(b, off, 7) > 0.93           # (a few darker, older boards)
    knotc = (hsh(b, off, 13) > 0.6)
    kx = (hsh(b, off, 14) * 1.2 + 0.15)
    kd = np.hypot((pos - kx) / 0.022, (fr - bw * 0.5) / 0.014)
    grain = np.sin((fr / bw) * 11.0 + hsh(b, off, 3) * 6.0 + 1.3 * np.sin(pos * 9.0 + hsh(b, 4) * 6))
    t = (hsh(b, off, var) - 0.5) * 0.16 + 0.05 * grain - np.where(rnd, 0.06, 0.0) \
        - np.where(knotc & (kd < 2.2), 0.18 * (2.2 - np.clip(kd, 0, 2.2)) / 2.2, 0.0)
    nail = (np.abs(pos - 0.07) < 1.1 * GV) | (np.abs(pos - 1.43) < 1.1 * GV)
    nail &= (np.abs(fr - bw * 0.32) < 1.0 * GV) | (np.abs(fr - bw * 0.78) < 1.0 * GV)
    stain = ((np.abs(pos - 0.07) < 1.8 * GV) | (np.abs(pos - 1.43) < 1.8 * GV)) & ~nail & (np.abs(fr - bw * 0.55) < bw * 0.32) & (hsh(b, off, 19) > 0.7)
    mm = np.where(nail, m("iron2"), np.where(grey, m("dkd"), np.where(hsh(b, off, 4) > 0.8, m("dkl"), m("dk"))))
    put(S, s, keep, mm, t, noise=0.025)
    for o in (-0.3, 0.3):     # stringers under the boards (seen through the gaps)
        if axis == "y":
            box(S, o - 0.045, o + 0.045, -0.5, 0.5, DZ - PT - 0.09, DZ - PT, m("dkd"), D._wood_tone(3))
        else:
            box(S, -0.5, 0.5, o - 0.045, o + 0.045, DZ - PT - 0.09, DZ - PT, m("dkd"), D._wood_tone(3))


def pile(S, x, y, top, seed=1, r=0.072):
    """A round pile: weathered timber, dark and weedy at the waterline with barnacles, a pale sawn top."""
    def name(s, rad, a):
        wet = s.Z < 0.11 + 0.025 * np.sin(a * 3 + seed)
        weed = s.Z < 0.05 + 0.03 * (hsh(np.floor(a * 9), seed) > 0.5)
        barn = wet & (hsh(np.floor(a * 14), np.floor(s.Z / 0.02), seed) > 0.86)
        topc = s.Z > top - 1.5 * GV
        return np.where(topc, m("endgrain"), np.where(barn, m("barn"), np.where(weed, np.where(hsh(np.floor(a * 7), seed) > 0.5, m("weedl"), m("weed")), np.where(wet, m("wet"), m("pile")))))

    def tone(s, rad, a):
        split = (np.abs(((a * 5.0 / math.pi + hsh(seed, 1)) % 1.0) - 0.5) < 0.05)
        return (hsh(np.floor(a * 3.0), seed) - 0.5) * 0.14 + 0.05 * np.sin(a * 17 + s.Z * 9) - split * 0.22

    lathe(S, x, y, 0.0, top, lambda Z: r + 0.004 * np.sin(Z * 23 + seed) - (Z > top - GV) * GV * 0.8, name, tone, noise=0.03)
    ring(S, x, y, 0.012, r + 0.035, 0.016, "xy", "foam", tone=0.0)


def barrel(S, x, y, z, seed):
    def tone(s, r, a):
        st = (a * 8.0 / math.pi + hsh(seed, 3)) % 1.0
        return (hsh(np.floor(a * 8.0 / math.pi), seed) - 0.5) * 0.18 - (st < 0.1) * 0.3 \
            + 0.04 * np.sin(s.Z * 60 + np.floor(a * 8.0 / math.pi) * 2)

    lathe(S, x, y, z, z + 0.4, lambda Z: 0.13 + 0.025 * np.sin(np.clip((Z - z) / 0.4, 0, 1) * math.pi), "staves", tone)
    for zz in (0.06, 0.33):
        ring(S, x, y, z + zz, 0.147, 0.013, "xy", "iron2", tone=0.0)
    lathe(S, x, y, z + 0.385, z + 0.4, lambda Z: 0.118, "endgrain", lambda s, r, a: -0.12 + 0.08 * np.sin(r * 90))


def crate(S, x, y, z, w, seed):
    def tone(s):
        u = np.where(np.abs(s.X - x) > np.abs(s.Y - y), s.Y, s.X)
        groove = (np.abs(((s.Z - z) / (w * 0.6)) % 1.0 - 0.5) > 0.44)
        return (hsh(np.floor((s.X + s.Y) / 0.06), seed) - 0.5) * 0.14 + 0.05 * np.sin(u * 70 + s.Z * 8) - groove * 0.25
    s = box(S, x - w, x + w, y - w, y + w, z, z + 2 * w * 0.9, m("crate"), tone)
    h = z + 2 * w * 0.9
    for (x0, x1, y0, y1) in ((x - w - GV, x - w + 2 * GV, y - w - GV, y + w + GV), (x + w - 2 * GV, x + w + GV, y - w - GV, y + w + GV),
                             (x - w - GV, x + w + GV, y - w - GV, y - w + 2 * GV), (x - w - GV, x + w + GV, y + w - 2 * GV, y + w + GV)):
        box(S, x0, x1, y0, y1, z, z + 3 * GV, m("dkd"), D._wood_tone(seed))
        box(S, x0, x1, y0, y1, h - 3 * GV, h, m("dkd"), D._wood_tone(seed + 1))
    return s


D.deck, D.pile, D.barrel, D.crate = deck, pile, barrel, crate

if __name__ == "__main__":
    import docks_render as DR
    DR.main()
