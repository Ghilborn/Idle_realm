"""Kit v4 harbour (owner 2026-12-20: docks "brought up to the new kit's quality"): the approved pier and boats
(docks_mock.py, sheet `harbour`, same piece ids and anchors, so DockView draws it unchanged) with the kit v4 floors' depth:

    deck     boards with open gaps (water and stringers show through), each board length at its own height, rounded
             worn edges, butt joints, one timber with grain and small knots, nail heads (round 2: built like the kit v4 planks)
    piles    a dark wet band and green weed at the waterline, barnacles, a pale sawn top
    edges    fascia and rails with rounded edges and grain, rope swags as before
    barrels  staves with dark joints, crates with board grooves
    boats    clinker strakes that really lap (a voxel proud each), rivets, the cog's deck planked like the pier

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


def grain(seed, along="z"):
    """One wood grain for every timber of the harbour (consistent look): fine streaks running along the piece's long axis,
    a gentle per-piece tone, darker late-wood lines."""
    def f(s):
        A = {"x": s.X, "y": s.Y, "z": s.Z}[along]
        Bv = (s.Y if along == "x" else s.X) + (s.Z if along != "z" else 0.0)
        w = np.sin(Bv * 160.0 + 1.5 * np.sin(A * 11.0 + seed) + seed)
        late = (np.abs(np.sin(Bv * 83.0 + 0.8 * np.sin(A * 7.0 + seed * 2))) < 0.1)
        return (hsh(seed, 41) - 0.5) * 0.08 + 0.045 * w - 0.09 * late
    return f


def deck(S, var, gx, gy, axis="y"):
    """Boards across the pier on two stringers, built like the kit v4 plank floors (owner 2026-12-20: "more 3d like the new
    plank floors", "a more consistent look"): one timber, each board length at its own height (a step of 1-2 voxels at a butt
    joint), a slight warp, rounded worn edges, open gaps (water and stringers show through), grain and small knots, nail heads."""
    s = sub(S, -0.5, 0.5, -0.5, 0.5, DZ - PT, DZ + 2.5 * GV)
    A, Bc = (s.Y, s.X) if axis == "y" else (s.X, s.Y)     # A: across the boards, Bc: along them
    ga, gb = (gy, gx) if axis == "y" else (gx, gy)
    bw = 1.0 / 7
    b = np.floor((A + 0.5) / bw) + ga * 7
    fr = ((A + 0.5) / bw) % 1.0 * bw                        # across the board from its gap side
    L = 1.5
    sh = hsh(b, 2) * 3.0
    off = np.floor((Bc + 0.5 + gb + sh) / L)                # board length index (butt joints every 1.5 cells, staggered)
    pos = (Bc + 0.5 + gb + sh) % L                          # along the board length
    gap = fr < 1.2 * GV
    joint = pos < 1.0 * GV
    lift = np.floor(hsh(b, off, 5) * 3.0)                   # 0, 1 or 2 voxels proud (the floors' 1-3 px steps)
    warp = (hsh(b, off, 6) - 0.5) * 2.4 * ((pos / L) - 0.5)  # a warped board: +-1 voxel along its length
    edge_d = np.minimum(fr - 1.2 * GV, bw - fr)
    end_d = np.minimum(pos - 1.0 * GV, L - pos)
    worn = hsh(np.floor(Bc / 0.09), b, 11) > 0.78
    rnd = np.maximum(np.where(edge_d < 1.0 * GV, 1, 0), np.where(end_d < 1.0 * GV, 1, 0)) + np.where((edge_d < 2.0 * GV) & worn, 1, 0)
    ztop = DZ + (lift + np.round(warp) - np.minimum(rnd, 2)) * GV
    keep = ~gap & ~joint & (s.Z < ztop)
    kx = hsh(b, off, 14) * (L - 0.3) + 0.15
    kd = np.hypot((pos - kx) / 0.02, (fr - bw * 0.5) / 0.013)
    knot = (hsh(b, off, 13) > 0.8) & (kd < 1.0)
    gl = np.sin((fr / bw) * 12.0 + hsh(b, off, 3) * 6.0 + 1.2 * np.sin(pos * 8.0 + hsh(b, 4) * 6))
    late = np.abs(np.sin((fr / bw) * 6.0 + hsh(b, off, 8) * 9.0 + 0.6 * np.sin(pos * 5.0))) < 0.1
    t = (hsh(b, off, var) - 0.5) * 0.1 + 0.05 * gl - 0.08 * late - 0.05 * np.minimum(rnd, 2) - 0.22 * knot
    nail = ((np.abs(pos - 0.07) < 1.0 * GV) | (np.abs(pos - (L - 0.07)) < 1.0 * GV)) \
        & (np.abs(fr - bw * 0.56) < 0.9 * GV)
    put(S, s, keep, np.where(nail, m("iron2"), m("dk")), t, noise=0.02)
    for o in (-0.3, 0.3):     # stringers under the boards (seen through the gaps)
        if axis == "y":
            box(S, o - 0.045, o + 0.045, -0.5, 0.5, DZ - PT - 0.09, DZ - PT, m("dkd"), grain(3, "y"))
        else:
            box(S, -0.5, 0.5, o - 0.045, o + 0.045, DZ - PT - 0.09, DZ - PT, m("dkd"), grain(3, "x"))


def hull(S, L, B, H, sheer, deckz=None, keel=0.32, seed=1):
    """Clinker hull with real lands (each strake's lower edge stands a voxel proud of the one below, so every strake throws a
    line of shadow), copper rivets along the lands, grain along the strakes, a dark wet band; the cog's deck planked like the pier."""
    s = sub(S, -B / 2 - 0.06, B / 2 + 0.06, -L / 2 - 0.1, L / 2 + 0.1, 0.0, H + sheer + 0.05)
    t = np.clip(np.abs(s.Y) / (L / 2), 0, 1.2)
    bh = (B / 2) * np.clip(1 - t ** 2.3, 0, 1) ** 0.62
    w0 = bh * (keel + (1 - keel) * np.clip(s.Z / (0.75 * H), 0, 1) ** 0.55)
    sk = 0.1                                                # strake height
    fz = (s.Z / sk) % 1.0
    land = fz < 0.22                                        # the lower edge of each strake laps over the one below
    w = w0 + np.where(land, 1.0 * GV, 0.0)
    top = H + sheer * t ** 2.4
    ax = np.abs(s.X)
    body = (ax <= w) & (s.Z <= top) & (t < 1.0)
    shell = 3 * GV if deckz is not None else 2.2 * GV
    floor = deckz if deckz is not None else 0.09
    hollow = (ax < w0 - shell) & (s.Z > floor)
    k = np.floor(s.Z / sk)
    wet = s.Z < 0.07
    rivet = land & (fz < 0.12) & (((s.Y + hsh(k, 3) * 0.3) / 0.34) % 1.0 < 0.045) & (ax > w0 - GV)
    gl = np.sin(fz * 9.0 + hsh(k, seed) * 6 + 1.2 * np.sin(s.Y * 6.0 + k)) * 0.04
    tn = (hsh(k, np.floor(s.Y / 0.9), seed) - 0.5) * 0.08 + gl + land * 0.04 - (fz > 0.86) * 0.12 - wet * 0.25
    nm = np.where(wet, m("hullw"), np.where(rivet, m("rust"), m("hull")))
    put(S, s, body & ~hollow, nm, tn, noise=0.025)
    wz = H * 0.62
    wl = (np.abs(s.Z - wz) < 0.035) & (ax <= w + 1.8 * GV) & (ax > w0 - shell) & (t < 0.98)
    put(S, s, wl, m("hulld"), -0.05 + gl, noise=0.02)
    cap = (s.Z > top - 2 * GV) & (s.Z <= top) & (ax <= w + GV) & (ax > w0 - shell - 2 * GV) & (t < 1.0)
    put(S, s, cap, m("dkd"), gl, noise=0.02)
    if deckz is not None:
        bw = 0.1
        pb = np.floor(s.X / bw)
        fr = ((s.X / bw) % 1.0) * bw
        po = s.Y / 1.3 + hsh(pb, 2)
        lift = np.floor(hsh(pb, np.floor(po), 5) * 2.0) * GV
        rnd = (fr < 1.9 * GV) | (fr > bw - 0.9 * GV)
        dtop = deckz - np.where(rnd, GV, 0.0) + lift
        d = (ax < w0 - shell) & (s.Z > deckz - 3 * GV) & (s.Z <= dtop) & (fr >= 0.9 * GV)
        gd = np.sin((fr / bw) * 12.0 + hsh(pb, 3) * 6 + np.sin(s.Y * 7)) * 0.05
        put(S, s, d, m("dk"), (hsh(pb, np.floor(po), 5) - 0.5) * 0.1 + gd - rnd * 0.05, noise=0.02)
    return t, w0, top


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


D.deck, D.pile, D.barrel, D.crate, D.hull = deck, pile, barrel, crate, hull
D._wood_tone = lambda seed: grain(seed, "x")   # fascia, rails, stringers, crate rims: the same grain everywhere

if __name__ == "__main__":
    import docks_render as DR
    DR.main()
