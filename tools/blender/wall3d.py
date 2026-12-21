"""Kit v4 walls, openings, floors and stairs in 3D (docs/art/building_kit_v4.md). Every stone, brick, log, board and
timber is its own bevelled solid (kit4_solid), plaster and stucco are relief sheets, so walls have real depth.

Wall frame: a wall starts at A, runs along the horizontal unit U for `length`, faces outward along N (horizontal), up
is +z. Local (s along, t out, z). The wall is centred on its line: outer face t = +T/2, inner face t = -T/2.

    wall(style, A, U, N, length, z0, z1, openings, ends, seed) -> Part (solids, sheets, glow solids)
    opening dicts: {"kind": "window"|"door"|"door_open", "s0": .., "s1": .., "z0": .., "z1": ..}
    ends: (left, right) corner extensions along U for the courses: +T/2 (this wall covers the corner) or -T/2

Styles (STYLES): timber (today's timber frame over stucco), stone, brick, log, sandstone, plus the Ultima Online
extras marble, fieldstone, plank (wood clapboard) and adobe (whitewashed stucco), and the recolours limestone,
bluestone and greybrick.
"""
import math

import numpy as np

import kit4_mat as KM
from kit4_solid import Solid, Sheet, box, rod, srgb_lin, hsh, frame_of, unit

# Common district heights (kit v3 DIMS "common", units; 1 unit = one tile edge, the hero is 1.79)
PL = 25 / 78.3837            # plinth / ground floor level
TOP = 192 / 78.3837          # ground storey top
STOREY = TOP - PL            # floor to floor
T_WALL = 0.20
DOOR_W = 0.74                # a street door: wide enough to read as a door, not a slot (owner 2026-12-19)
DOOR_H = 1.74

STYLES = {
    "timber": dict(body="timber", plinth="fieldstone", stucco="#d6c29e", timber="#3e2817", T=0.20),
    "stone": dict(body="ashlar", stone="#8e877b", mortar="#5a554d", course=(0.22, 0.04), blen=(0.38, 0.30),
                  chip=0.5, bev=0.026, T=0.24, plinth=None),
    "sandstone": dict(body="ashlar", stone="#c4a46c", mortar="#8d7a5c", course=(0.27, 0.05), blen=(0.48, 0.34),
                      chip=0.55, bev=0.032, T=0.24, plinth=None, tone=0.16),
    "limestone": dict(body="ashlar", stone="#c9c2ad", mortar="#9b9584", course=(0.24, 0.03), blen=(0.44, 0.30),
                      chip=0.35, bev=0.024, T=0.24, plinth=None),
    "bluestone": dict(body="ashlar", stone="#66717a", mortar="#3e4246", course=(0.21, 0.04), blen=(0.36, 0.30),
                      chip=0.45, bev=0.024, T=0.24, plinth=None),
    "marble": dict(body="ashlar", stone="#e4dfd4", mortar="#b9b3a6", course=(0.34, 0.0), blen=(0.62, 0.3),
                   chip=0.0, bev=0.01, T=0.24, plinth=None, kind=KM.K_MARBLE, joint=0.008, recess=0.014, tone=0.05),
    "fieldstone": dict(body="rubble", stone="#867f72", mortar="#625b50", T=0.26, plinth=None),
    # castles (owner 2026-12-19): the fieldstone with stones about twice the size, a cooler grey and a thicker wall
    "castlestone": dict(body="rubble", stone="#7d7a74", mortar="#57534c", T=0.30, plinth=None, rscale=1.9, crenels=True),
    "brick": dict(body="brick", brick="#8b3c27", mortar="#b5a891", T=0.22, plinth="fieldstone"),
    "greybrick": dict(body="brick", brick="#6c6864", mortar="#a9a399", T=0.22, plinth="fieldstone"),
    "log": dict(body="log", log="#7d5636", r=0.16, T=0.24, plinth="fieldstone"),
    "plank": dict(body="plank", wood="#7b5b3d", T=0.20, plinth="fieldstone", timber="#4a3220"),
    "adobe": dict(body="adobe", stucco="#e6ded0", T=0.28, plinth=None, timber="#5a3d25"),
}
WOOD_DOOR = "#6a4428"
IRON = "#2b2826"
GLASS = "#3a4656"
SILL = "#a39b8c"


class Part:
    def __init__(self):
        self.solids, self.sheets, self.glow = [], [], []

    def add(self, other):
        self.solids += other.solids
        self.sheets += other.sheets
        self.glow += other.glow
        return self


class WF:
    """Wall frame: local (s, t, z) -> world."""

    def __init__(self, A, U, N):
        self.A, self.U, self.N = np.asarray(A, float), unit(U), unit(N)
        self.Z = np.array([0, 0, 1.0])

    def p(self, s, t, z):
        return self.A + s * self.U + t * self.N + z * self.Z

    def R(self, u="U"):
        """Frame rows for a slab lying in the wall plane: u along the wall (or up: "Z"), v the other, n outward."""
        if u == "U":
            return np.stack([self.U, self.Z, self.N])
        return np.stack([self.Z, -self.U, self.N])

    def blk(self, s0, s1, z0, z1, t0, t1, rgb, kind, seed=0.0, bev=None, poly=None, up=False):
        """A block of the wall between s0..s1, z0..z1, t0..t1 (poly: an outline in (s, z) relative to the centre)."""
        c = self.p((s0 + s1) / 2, (t0 + t1) / 2, (z0 + z1) / 2)
        if up:
            R = self.R("Z")
            pl = poly or [(-(z1 - z0) / 2, -(s1 - s0) / 2), ((z1 - z0) / 2, -(s1 - s0) / 2), ((z1 - z0) / 2, (s1 - s0) / 2),
                          (-(z1 - z0) / 2, (s1 - s0) / 2)]
        else:
            R = self.R("U")
            pl = poly or [(-(s1 - s0) / 2, -(z1 - z0) / 2), ((s1 - s0) / 2, -(z1 - z0) / 2), ((s1 - s0) / 2, (z1 - z0) / 2),
                          (-(s1 - s0) / 2, (z1 - z0) / 2)]
        return Solid(c, R, pl, (t1 - t0) / 2, rgb, kind, seed, bev=bev)


# ---------------------------------------------------------------------------------------------------------------
# Rectangles in the wall plane (s, z)
# ---------------------------------------------------------------------------------------------------------------
def rsub(r, e):
    s0, s1, z0, z1 = r
    a0, a1, b0, b1 = max(e[0], s0), min(e[1], s1), max(e[2], z0), min(e[3], z1)
    if a0 >= a1 or b0 >= b1:
        return [r]
    out = []
    if b0 > z0:
        out.append((s0, s1, z0, b0))
    if b1 < z1:
        out.append((s0, s1, b1, z1))
    if a0 > s0:
        out.append((s0, a0, b0, b1))
    if a1 < s1:
        out.append((a1, s1, b0, b1))
    return out


def rsubs(rs, holes):
    for h in holes:
        rs = [q for r in rs for q in rsub(r, h)]
    return [r for r in rs if r[1] - r[0] > 1e-4 and r[3] - r[2] > 1e-4]


def holes_of(openings, pad=0.0):
    return [(o["s0"] - pad, o["s1"] + pad, o["z0"] - pad, o["z1"] + pad) for o in openings]


def split_interval(a0, a1, z0, z1, holes):
    """Pieces of the course interval a0..a1 (heights z0..z1) outside the holes."""
    segs = [(a0, a1)]
    for h in holes:
        if h[3] <= z0 + 1e-6 or h[2] >= z1 - 1e-6:
            continue
        nxt = []
        for (p, q) in segs:
            if h[1] <= p or h[0] >= q:
                nxt.append((p, q))
                continue
            if h[0] > p:
                nxt.append((p, h[0]))
            if h[1] < q:
                nxt.append((h[1], q))
        segs = nxt
    return [(p, q) for (p, q) in segs if q - p > 0.015]


def course_cuts(p, q, k, seed, lmin, lspread, offset=None):
    """Block boundaries of course k over p..q: a joint pattern repeating every unit (so pieces cut on cell edges
    meet), plus p and q; slivers under 0.07 are merged into their neighbour."""
    kk = k % 16
    fr = []
    a = hsh(kk, seed, 7) if offset is None else offset
    i = 0
    while a < 1.0 + 1e-9 and i < 40:
        fr.append(a % 1.0)
        a += lmin + hsh(kk, i, seed, 2) * lspread
        i += 1
    if len(fr) > 1 and (1.0 + fr[0] - a + (lmin + 0) ) < 0:
        pass
    fr = sorted(set(round(f, 5) for f in fr))
    # the last block of the unit must not be a sliver
    if len(fr) > 1 and (fr[0] + 1.0 - fr[-1]) < lmin * 0.6:
        fr.pop()
    cuts = [p]
    for n in range(int(math.floor(p)) - 1, int(math.ceil(q)) + 1):
        for f in fr:
            x = n + f
            if p + 0.07 < x < q - 0.07:
                cuts.append(x)
    cuts.append(q)
    cuts = sorted(cuts)
    out = [cuts[0]]
    for x in cuts[1:]:
        if x - out[-1] < 0.07 and x != q:
            continue
        out.append(x)
    if len(out) > 2 and out[-1] - out[-2] < 0.07:
        out.pop(-2)
    return out


def pkey(s, e, k):
    """A per-block random key that repeats every unit along the wall."""
    return (round(((s + e) / 2) % 1.0, 2) * 100, k % 16)


def chipped(w, h, c_tl, c_tr, c_br, c_bl):
    """A centred w x h outline with its corners cut (amounts per corner; 0 = square)."""
    hw, hh = w / 2, h / 2
    pts = []
    for (x, y, c, dx, dy) in ((-hw, -hh, c_bl, 1, 1), (hw, -hh, c_br, -1, 1), (hw, hh, c_tr, -1, -1), (-hw, hh, c_tl, 1, -1)):
        if c > 1e-4:
            if (x < 0) == (y < 0):
                pts += [(x, y + dy * c), (x + dx * c, y)] if x < 0 else [(x + dx * c, y), (x, y + dy * c)]
            else:
                pts += [(x + dx * c, y), (x, y + dy * c)] if x > 0 else [(x, y + dy * c), (x + dx * c, y)]
        else:
            pts.append((x, y))
    # order counter-clockwise round the centre
    pts.sort(key=lambda p: math.atan2(p[1], p[0]))
    return pts


# ---------------------------------------------------------------------------------------------------------------
# Surfaces
# ---------------------------------------------------------------------------------------------------------------
def fbm(x, y, seed, octaves=4):
    out = np.zeros_like(x)
    amp, f = 1.0, 1.0
    for o in range(octaves):
        out += amp * _vnoise(x * f, y * f, seed + o * 17)
        amp *= 0.5
        f *= 2.03
    return out


def _vnoise(x, y, seed):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi

    def h(a, b):
        return np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233 + seed * 37.719) * 43758.5453))[0]
    u = xf * xf * (3 - 2 * xf)
    v = yf * yf * (3 - 2 * yf)
    return (h(xi, yi) * (1 - u) * (1 - v) + h(xi + 1, yi) * u * (1 - v) + h(xi, yi + 1) * (1 - u) * v
            + h(xi + 1, yi + 1) * u * v) - 0.5


def stucco(wf, rect, t, rgb, holes, seed, amp=0.006, res=0.014, kind=KM.K_PLASTER, round_edges=0.0, frame=(),
           segs=(), swell=0.0):
    """A stucco / plaster relief sheet on the wall plane t over rect (s0, s1, z0, z1) minus holes."""
    s0, s1, z0, z1 = rect
    ns = max(2, int(math.ceil((s1 - s0) / res)) + 1)
    nz = max(2, int(math.ceil((z1 - z0) / res)) + 1)
    S = np.linspace(s0, s1, ns)[None, :]
    Zg = np.linspace(z0, z1, nz)[:, None]
    gs = S + 0 * Zg
    gz = Zg + 0 * S
    # world-anchored noise so neighbouring pieces meet seamlessly
    wx = wf.A[0] + gs * wf.U[0]
    wy = wf.A[1] + gs * wf.U[1]
    key = wx + wy
    d = amp * (fbm(key * 9.0, gz * 9.0, seed) * 1.2 + 0.35 * fbm(key * 40.0, gz * 40.0, seed + 5))
    if round_edges > 0:      # adobe: the relief swells away from openings and ends (soft, hand-made edges)
        dist = np.minimum(np.minimum(gs - s0, s1 - gs), np.minimum(gz - z0, z1 - gz))
        for hh in holes:
            dx = np.maximum(np.maximum(hh[0] - gs, gs - hh[1]), 0)
            dz = np.maximum(np.maximum(hh[2] - gz, gz - hh[3]), 0)
            dist = np.minimum(dist, np.hypot(dx, dz))
        d = d + round_edges * np.clip(dist / 0.06, 0, 1) ** 0.5
    if swell > 0 and (frame or segs):    # daub panels: each infill bulges gently between the timbers round it
        dist = np.full(gs.shape, 1.0)
        for (a, b, c, e) in frame:
            dx = np.maximum(np.maximum(a - gs, gs - b), 0)
            dz = np.maximum(np.maximum(c - gz, gz - e), 0)
            dist = np.minimum(dist, np.hypot(dx, dz))
        for (pa, pb, hw) in segs:
            ux, uz = pb[0] - pa[0], pb[1] - pa[1]
            ll = max(ux * ux + uz * uz, 1e-9)
            tt = np.clip(((gs - pa[0]) * ux + (gz - pa[1]) * uz) / ll, 0, 1)
            dist = np.minimum(dist, np.maximum(np.hypot(gs - pa[0] - tt * ux, gz - pa[1] - tt * uz) - hw, 0))
        d = d + swell * np.clip(dist / 0.12, 0, 1) ** 0.6
    pts = wf.A[None, None, :] + gs[..., None] * wf.U + (t + d)[..., None] * wf.N + gz[..., None] * wf.Z
    for hh in holes:
        m = (gs > hh[0] + 1e-6) & (gs < hh[1] - 1e-6) & (gz > hh[2] + 1e-6) & (gz < hh[3] - 1e-6)
        pts[m] = np.nan
    # tone mottling
    tone = 1.0 + (0.1 if swell > 0 else 0.06) * fbm(key * 3.0, gz * 3.0, seed + 9)
    cols = np.clip(rgb[None, None, :] * tone[..., None], 0, 1)
    return Sheet(pts, rgb, kind, seed=seed * 0.01, u=wf.U, v=wf.Z, cols=cols[:-1, :-1])


def core(wf, length, z0, z1, T, holes, rgb_in, depth_out, part, seed, ends=(0.0, 0.0)):
    """The wall's backing: plaster inside, filling to depth_out (t) outside, with the openings' reveals; it runs on
    past an end that covers a corner (ends > 0) so the corner is solid."""
    # At a corner the backing stops behind the other wall's facing (its end set back by that facing's depth), so the
    # quoins, whose ends sit half a joint short of the corner, are what shows there; an end < 0 (this wall butts into
    # the other one, which owns the corner) starts the backing past the other wall.
    back = T / 2 - depth_out + 0.01

    def ext(e):
        return max(e - back, 0.0) if e > 0 else e

    for r in rsubs([(-ext(ends[0]), length + ext(ends[1]), z0, z1)], holes):
        part.solids.append(wf.blk(r[0], r[1], r[2], r[3], -T / 2, depth_out, rgb_in, KM.K_PLASTER, seed, bev=0.0))


# ---------------------------------------------------------------------------------------------------------------
# Wall bodies
# ---------------------------------------------------------------------------------------------------------------
def _bed(e, depth):
    """How far a mortar bed runs past a wall end: behind the alternating quoins at a corner, short of the other
    face (where it would show flush with the stones), none at a free end."""
    return max(abs(e) - depth - 0.012, 0.0) if e != 0 else 0.0


def body_ashlar(wf, st, length, z0, z1, holes, ends, part, seed, rubble=False):
    T = st["T"]
    stone = st["stone"]
    kind = st.get("kind", KM.K_STONE)
    joint = st.get("joint", 0.02)
    recess = st.get("recess", 0.034)     # how far the mortar sits back from the stone faces
    tone_k = st.get("tone", 0.12)
    face = T / 2
    depth = 0.07
    core(wf, length, z0, z1, T, holes, srgb_lin("#cdb893"), face - depth - 0.002, part, seed, ends)
    # mortar bed behind the stones
    for r in rsubs([(-_bed(ends[0], depth), length + _bed(ends[1], depth), z0, z1)], holes):
        part.solids.append(wf.blk(r[0], r[1], r[2], r[3], face - depth - 0.004, face - recess,
                                  srgb_lin(st["mortar"]), KM.K_STONE, seed + 3, bev=0.0))
    z = z0
    k = int(hsh(seed, 3) * 7)
    while z < z1 - 0.02:
        rs = st.get("rscale", 1.0)       # (rubble stone size: castlestone's are bigger)
        if rubble:
            ch = (0.11 + hsh(k, seed, 1) * 0.13) * rs
        else:
            ch = st["course"][0] + (hsh(k, seed, 1) - 0.5) * st["course"][1]
        zt = min(z1, z + ch)
        if z1 - zt < 0.06:
            zt = z1
        ext0 = ends[0] if k % 2 == 0 else -ends[0]
        ext1 = ends[1] if k % 2 == 0 else -ends[1]
        a0, a1 = -ext0, length + ext1
        for (p, q) in split_interval(a0, a1, z, zt, holes):
            # blocks along the course: a joint pattern that repeats every unit, cut by the openings and ends
            if rubble:
                cuts = course_cuts(p, q, k, seed, 0.14 * rs, 0.28 * rs)
            else:
                cuts = course_cuts(p, q, k, seed, st["blen"][0] - st["blen"][1] / 2, st["blen"][1])
            for i in range(len(cuts) - 1):
                s, e = cuts[i], cuts[i + 1]
                pk = pkey(s, e, k)
                w = e - s - joint
                h = zt - z - joint
                rr = hsh(pk[0], pk[1], seed, 4)
                if rubble:
                    cs = [0.015 * rs + hsh(pk[0], pk[1], j, seed) * min(w, h) * 0.32 for j in range(4)]
                elif st.get("chip", 0) > 0 and rr < st["chip"]:
                    cs = [(0.004 + hsh(pk[0], pk[1], j, seed) * 0.016) if hsh(pk[0], pk[1], j, 9) < 0.45 else 0.0 for j in range(4)]
                else:
                    cs = [0, 0, 0, 0]
                pl = chipped(w, h, *cs)
                if rubble:       # irregular: nudge each corner
                    pl = [(x + (hsh(pk[0], pk[1], x, 3) - 0.5) * 0.02 * rs, y + (hsh(pk[0], pk[1], y, 5) - 0.5) * 0.02 * rs) for (x, y) in pl]
                proud = (hsh(pk[0], pk[1], seed, 6) - 0.5) * (0.018 * rs if rubble else 0.012)
                tone = (hsh(pk[0], pk[1], seed, 8) - 0.5) * tone_k * (1.8 if rubble else 1.0)
                col = srgb_lin(stone, tone)
                if rubble:
                    col = col * np.array([1.0 + (hsh(pk[0], pk[1], 1) - 0.5) * 0.12, 1.0, 1.0 + (hsh(pk[0], pk[1], 2) - 0.5) * 0.12], np.float32)
                dd = depth
                if (abs(s - a0) < 1e-6 and ext0 > 0) or (abs(e - a1) < 1e-6 and ext1 > 0):
                    dd = T - 0.004             # a quoin: the corner block runs through the wall, its end is the other face
                c = wf.p((s + e) / 2, face - dd / 2 + proud, (z + zt) / 2)
                part.solids.append(Solid(c, wf.R("U"), pl, dd / 2, col, kind, hsh(pk[0], pk[1], 11),
                                         bev=st.get("bev", 0.02) if not rubble else 0.024))
        z = zt
        k += 1


def body_brick(wf, st, length, z0, z1, holes, ends, part, seed):
    T = st["T"]
    face = T / 2
    depth = 0.06
    recess = 0.022                        # raked-back mortar: each brick stands proud of its joints
    core(wf, length, z0, z1, T, holes, srgb_lin("#cdb893"), face - depth - 0.002, part, seed, ends)
    for r in rsubs([(-_bed(abs(ends[0]), depth), length + _bed(abs(ends[1]), depth), z0, z1)], holes):
        part.solids.append(wf.blk(r[0], r[1], r[2], r[3], face - depth - 0.004, face - recess,
                                  srgb_lin(st["mortar"]), KM.K_STONE, seed + 3, bev=0.0))
    BH, BL, J = 0.068, 0.25, 0.016
    k = 0
    z = z0
    while z < z1 - 0.02:
        zt = min(z1, z + BH + J)
        ext0 = abs(ends[0]) * (1 if (k % 2 == 0) == (ends[0] > 0) else -1)
        ext1 = abs(ends[1]) * (1 if (k % 2 == 0) == (ends[1] > 0) else -1)
        a0, a1 = -ext0, length + ext1
        lintel = [h for h in holes if abs(h[3] - z) < BH * 3.5 and z >= h[3] - 1e-6]
        for (p, q) in split_interval(a0, a1, z, zt, holes):
            cuts = course_cuts(p, q, k, seed, BL, 0.0, offset=(0.0 if k % 2 == 0 else BL / 2))
            for i in range(len(cuts) - 1):
                s, e = cuts[i], cuts[i + 1]
                pk = pkey(s, e, k)
                w, h = e - s - J, zt - z - J
                cs = [(0.003 + hsh(pk[0], pk[1], j, seed) * 0.008) if hsh(pk[0], pk[1], j, 7) < 0.3 else 0.0 for j in range(4)]
                pl = chipped(w, h, *cs)
                tone = (hsh(pk[0], pk[1], seed) - 0.5) * 0.24 - (0.18 if hsh(pk[0], pk[1], 13) > 0.9 else 0.0)
                proud = (hsh(pk[0], pk[1], 5) - 0.5) * 0.007
                dd = depth
                if (abs(s - a0) < 1e-6 and ext0 > 0) or (abs(e - a1) < 1e-6 and ext1 > 0):
                    dd = T - 0.004
                c = wf.p((s + e) / 2, face - dd / 2 + proud, (z + zt) / 2)
                part.solids.append(Solid(c, wf.R("U"), pl, dd / 2, srgb_lin(st["brick"], tone), KM.K_BRICK,
                                         hsh(pk[0], pk[1], 3), bev=0.011))
        z = zt
        k += 1
    # soldier courses over the openings (bricks on end), resting on the opening head
    for hh in holes:
        n = max(1, int(round((hh[1] - hh[0] + 0.1) / (BH + J))))
        wcell = (hh[1] - hh[0] + 0.1) / n
        for i in range(n):
            s = hh[0] - 0.05 + i * wcell
            c = wf.p(s + wcell / 2, face - depth / 2 + 0.004, hh[3] + BL / 2)
            part.solids.append(Solid(c, wf.R("U"), chipped(wcell - J, BL - J, 0.004, 0.004, 0, 0), depth / 2 + 0.004,
                                     srgb_lin(st["brick"], (hsh(i, 17) - 0.5) * 0.2 - 0.06), KM.K_BRICK, hsh(i, 2),
                                     bev=0.007))


def body_log(wf, st, length, z0, z1, holes, ends, part, seed, phase=0.0):
    """Round logs laid tight on each other (scribed, no chinking), crossing past the corners."""
    r = st.get("r", 0.16)
    pitch = 2 * r * 0.86                 # each log sits a little into the one below: no gap, no light line
    # the backing between and behind the logs is only seen as shadow
    core(wf, length, z0, z1, st["T"], holes, srgb_lin("#2e2117"), 0.0, part, seed)
    # logs on one grid for the whole height (from the plinth top), each owned by the storey its centre is in, so
    # storeys stacked from separate pieces meet without a doubled or missing log
    zb = PL + r * 0.92 + phase * pitch
    # on the plinth, a wall whose courses sit half a log higher (the crossing walls alternate) starts with a half-sunk
    # sill log, so no strip of plinth shows under it
    lo = z0 - 0.3 * r if z0 <= PL + 1e-3 else z0
    k = int(math.ceil((lo - zb) / pitch - 1e-6))
    zc = zb + k * pitch
    over = r + 0.07                      # how far a log runs past the corner
    while zc < z1 - 1e-6:
        ext0 = over if ends[0] != 0 else 0.0
        ext1 = over if ends[1] != 0 else 0.0
        a0, a1 = -ext0, length + ext1
        zlo, zhi = zc - r, min(zc + r, z1 + r * 0.3)
        for (p, q) in split_interval(a0, a1, zlo + 0.02, zhi - 0.02, holes):
            rad = r * (0.94 + 0.08 * hsh(k, seed, 1))
            P0 = wf.p(p, 0.0, zc)
            P1 = wf.p(q, 0.0, zc)
            col = srgb_lin(st["log"], (hsh(k, p, seed) - 0.5) * 0.18)
            part.solids.append(rod(P0, P1, rad, col, KM.K_WOOD, hsh(k, p, 3), n=18, up=(0, 0, 1)))
            # cut ends show the end grain and a darker sawn face: a thin disc at each free end
            for (P, sg) in ((P0, -1), (P1, 1)):
                part.solids.append(rod(P - sg * wf.U * 0.004, P + sg * wf.U * 0.004, rad * 0.97,
                                       col * 1.25, KM.K_WOOD, hsh(k, p, 5), n=18, up=(0, 0, 1)))
        zc += pitch
        k += 1


def body_plank(wf, st, length, z0, z1, holes, ends, part, seed):
    T = st["T"]
    face = T / 2
    core(wf, length, z0, z1, T, holes, srgb_lin("#cdb893"), face - 0.03, part, seed)
    BH = 0.16
    EXP = 0.13
    z = z0
    k = 0
    while z < z1 - 0.01:
        zt = min(z1, z + EXP)
        for (p, q) in split_interval(0.0, length, z, zt, holes):
            h = min(BH, z1 - z + 0.001)
            tilt = math.atan2(0.018, BH)
            c = wf.p((p + q) / 2, face - 0.012, z + h / 2)
            U, Z, N = wf.U, wf.Z, wf.N
            Zt = Z * math.cos(tilt) - N * math.sin(tilt)
            Nt = N * math.cos(tilt) + Z * math.sin(tilt)
            R = np.stack([U, Zt, Nt])
            col = srgb_lin(st["wood"], (hsh(k, p, seed) - 0.5) * 0.22)
            part.solids.append(Solid(c, R, [(-(q - p) / 2, -h / 2), ((q - p) / 2, -h / 2), ((q - p) / 2, h / 2),
                                            (-(q - p) / 2, h / 2)], 0.011, col, KM.K_WOOD, hsh(k, p, 2), bev=0.003))
        z = zt
        k += 1
    # corner boards: one on the face at the corner, one closing the wall's end (the other face's corner board)
    for s, e in ((0.0, ends[0]), (length, ends[1])):
        if e == 0:
            continue
        sg = -1 if s == 0 else 1
        a, b = (s, s + 0.1) if sg < 0 else (s - 0.1, s)
        part.solids.append(wf.blk(a, b, z0, z1, face - 0.004, face + 0.024, srgb_lin(st["timber"]), KM.K_WOOD, 7.0,
                                  bev=0.004, up=True))
        a, b = (s - 0.024, s) if sg < 0 else (s, s + 0.024)
        part.solids.append(wf.blk(a, b, z0, z1, -T / 2 - 0.004, face + 0.024, srgb_lin(st["timber"], 0.04), KM.K_WOOD, 8.0,
                                  bev=0.004, up=True))


def body_timber(wf, st, length, z0, z1, holes, ends, part, seed, storey_top=None, braces=False):
    """Today's look: dark oak frame standing proud of a warm daub infill. Large panels (owner 2026-12-19): a post on
    every cell edge, a sill and head beam, one rail across a storey, openings framed by rails from post to post; a
    gable (braces=True) adds one long brace in alternate bays. Every infill panel bulges a little between its timbers."""
    T = st["T"]
    face = T / 2
    tim = st["timber"]
    tw = 0.085
    proud = 0.045
    core(wf, length, z0, z1, T, holes, srgb_lin("#cdb893"), face - 0.012, part, seed)
    tcol = lambda i: srgb_lin(tim, (hsh(i, 2) - 0.5) * 0.16)   # noqa: E731
    beams = []
    beams.append(("h", 0.0, length, z0, z0 + tw))
    beams.append(("h", 0.0, length, z1 - tw, z1))
    # posts on the cell edges (a whole number along the wall, so every piece matches its neighbours)
    xs = sorted(set(round(min(max(float(n), tw / 2), length - tw / 2), 4) for n in range(0, int(math.floor(length + 1e-6)) + 1)))
    for x in xs:
        if any(hh[0] - tw / 2 < x < hh[1] + tw / 2 for hh in holes):
            continue
        beams.append(("v", x - tw / 2, x + tw / 2, z0 + tw, z1 - tw))
    # rails: about one every 1.1 of height, broken where an opening's bay is
    h = z1 - z0
    nr = max(0, int(round(h / 1.1)) - 1)
    bays_open = set()
    for hh in holes:
        for n in range(int(math.floor(hh[0])), int(math.ceil(hh[1]))):
            bays_open.add(n)
    rails = [z0 + h * (i + 1) / (nr + 1) for i in range(nr)]
    for zr in rails:
        n = 0
        while n < length - 1e-6:
            if n not in bays_open:
                beams.append(("h", max(n, 0.0), min(n + 1, length), zr - tw * 0.45, zr + tw * 0.45))
            n += 1
    for hh in holes:                       # an opening's bay: head and sill rails from post to post
        b0, b1 = max(math.floor(hh[0]), 0.0), min(math.ceil(hh[1]), length)
        beams.append(("h", b0, b1, hh[3], hh[3] + tw))
        if hh[2] > z0 + 0.1:
            beams.append(("h", b0, b1, hh[2] - tw, hh[2]))
    segs = []
    if braces:
        for n in range(0, int(math.floor(length + 1e-6))):
            if n in bays_open or n % 2:
                continue
            a, b = n + tw / 2, n + 1 - tw / 2
            za = z0 + tw if not rails else rails[0]
            zb = (rails[1] if len(rails) > 1 else z1 - tw)
            if (n // 2) % 2:
                za, zb = zb, za
            segs.append(((a, za), (b, zb), tw * 0.45))
    frame = [(a, b, c, d) for (_o, a, b, c, d) in beams]
    part.sheets.append(stucco(wf, (0.0, length, z0, z1), face - 0.012, srgb_lin(st["stucco"]), holes, seed, amp=0.007,
                              frame=frame, segs=segs, swell=0.014))
    for i, (o, a, b, c, d) in enumerate(beams):
        if b - a < 0.01 or d - c < 0.01:
            continue
        part.solids.append(wf.blk(a, b, c, d, face - 0.01, face + proud, tcol(i + int(a * 7) + int(c * 13)), KM.K_WOOD,
                                  hsh(i, seed), bev=0.008, up=(o == "v")))
    for i, ((sa, za), (sb, zb), hw) in enumerate(segs):
        L = math.hypot(sb - sa, zb - za)
        ang = math.atan2(zb - za, sb - sa)
        u = wf.U * math.cos(ang) + wf.Z * math.sin(ang)
        v = np.cross(wf.N, u)
        R = np.stack([u, v, wf.N])
        c = wf.p((sa + sb) / 2, face + proud / 2 - 0.005, (za + zb) / 2)
        part.solids.append(Solid(c, R, [(-L / 2, -hw), (L / 2, -hw), (L / 2, hw), (-L / 2, hw)],
                                 (proud + 0.005) / 2 + 0.005, tcol(100 + i), KM.K_WOOD, hsh(i, 99), bev=0.006))


def body_adobe(wf, st, length, z0, z1, holes, ends, part, seed):
    T = st["T"]
    face = T / 2
    core(wf, length, z0, z1, T, holes, srgb_lin("#d8cfbf"), face - 0.02, part, seed)
    # (wall() has already run this wall on past a corner it covers: ends here are only flags)
    part.sheets.append(stucco(wf, (0.0, length, z0, z1), face - 0.018, srgb_lin(st["stucco"]), holes, seed,
                              amp=0.009, round_edges=0.012))
    for (s_, e) in ((0.0, ends[0]), (length, ends[1])):
        if e > 0:      # the end face of a wall that covers a corner: whitewash round the corner
            sg = -1.0 if s_ == 0.0 else 1.0
            part.solids.append(wf.blk(s_ - (0.012 if sg < 0 else 0.0), s_ + (0.012 if sg > 0 else 0.0), z0, z1,
                                      -T / 2, face - 0.004, srgb_lin(st["stucco"], -0.03), KM.K_PLASTER, seed, bev=0.01,
                                      up=True))
    # protruding roof beams (vigas) under the top
    n = max(1, int(round(length / 0.55)))
    for i in range(n):
        s = (i + 0.5) * length / n
        part.solids.append(rod(wf.p(s, face - 0.05, z1 - 0.12), wf.p(s, face + 0.2, z1 - 0.12), 0.045,
                               srgb_lin(st["timber"], (hsh(i, 3) - 0.5) * 0.15), KM.K_WOOD, hsh(i, 5), n=10))


def plinth(wf, kind, length, z0, z1, T, ends, part, seed):
    st = dict(STYLES["fieldstone"])
    st["T"] = T + 0.06
    body_ashlar(wf, st, length, z0, z1, [], ends, part, seed + 50, rubble=True)


# ---------------------------------------------------------------------------------------------------------------
# Openings: windows and doors
# ---------------------------------------------------------------------------------------------------------------
def window(wf, o, T, style, part, seed, lit=True):
    s0, s1, z0, z1 = o["s0"], o["s1"], o["z0"], o["z1"]
    face = T / 2
    st = STYLES[style]
    wood = srgb_lin(st.get("timber", "#4a3220"), -0.05)
    fw = 0.04
    rec = 0.07                                   # the frame sits this far behind the face
    tf = face - rec
    # frame
    for (a, b, c, d, up) in ((s0, s1, z0, z0 + fw, False), (s0, s1, z1 - fw, z1, False), (s0, s0 + fw, z0, z1, True),
                             (s1 - fw, s1, z0, z1, True)):
        part.solids.append(wf.blk(a, b, c, d, tf - 0.03, tf + 0.02, wood, KM.K_WOOD, hsh(a, c, seed), bev=0.004, up=up))
    # mullion and transom, leaded lights
    sm = (s0 + s1) / 2
    zt = z0 + (z1 - z0) * 0.62
    part.solids.append(wf.blk(sm - 0.014, sm + 0.014, z0 + fw, z1 - fw, tf - 0.02, tf + 0.015, wood, KM.K_WOOD, 3.0,
                              bev=0.003, up=True))
    part.solids.append(wf.blk(s0 + fw, s1 - fw, zt - 0.012, zt + 0.012, tf - 0.02, tf + 0.015, wood, KM.K_WOOD, 4.0,
                              bev=0.003))
    lead = srgb_lin("#3d4247")
    for (a, b, c, d) in ((s0 + fw, sm - 0.014, z0 + fw, zt - 0.012), (sm + 0.014, s1 - fw, z0 + fw, zt - 0.012),
                         (s0 + fw, sm - 0.014, zt + 0.012, z1 - fw), (sm + 0.014, s1 - fw, zt + 0.012, z1 - fw)):
        g = wf.blk(a, b, c, d, tf - 0.012, tf - 0.004, srgb_lin(GLASS, (hsh(a, c) - 0.5) * 0.2), KM.K_GLASS, 1.0, bev=0.0)
        if lit:
            g.em = tuple(np.power(np.array([0.97, 0.62, 0.26]) * (0.8 + 0.2 * hsh(a, c, 7)), 2.2))
            part.glow.append(g)
        else:
            part.solids.append(g)
        # diamond leading: thin cames
        nx = 3
        for i in range(1, nx):
            x = a + (b - a) * i / nx
            part.solids.append(wf.blk(x - 0.003, x + 0.003, c, d, tf - 0.004, tf + 0.0, lead, KM.K_METAL, 1.0, bev=0.0,
                                      up=True))
        nz = max(1, int(round((d - c) / 0.09)))
        for i in range(1, nz):
            y = c + (d - c) * i / nz
            part.solids.append(wf.blk(a, b, y - 0.003, y + 0.003, tf - 0.004, tf + 0.0, lead, KM.K_METAL, 1.0, bev=0.0))
    # sill and head: stone (or wood on timber, log and plank walls)
    wooden = st["body"] in ("timber", "log", "plank")
    scol = wood if wooden else srgb_lin(st.get("stone", SILL), 0.08)
    skind = KM.K_WOOD if wooden else st.get("kind", KM.K_STONE)
    part.solids.append(wf.blk(s0 - 0.05, s1 + 0.05, z0 - 0.045, z0 + 0.005, face - rec - 0.03, face + 0.045, scol, skind,
                              hsh(s0, 1), bev=0.008))
    if st["body"] in ("ashlar", "rubble", "adobe"):
        hcol = scol if st["body"] != "adobe" else srgb_lin(st["timber"])
        hk = skind if st["body"] != "adobe" else KM.K_WOOD
        part.solids.append(wf.blk(s0 - 0.07, s1 + 0.07, z1, z1 + (0.12 if st["body"] != "adobe" else 0.09),
                                  face - 0.065, face + 0.012, hcol, hk, hsh(s0, 2), bev=0.01))
    if st["body"] == "log":
        for (a, b, c, d, up) in ((s0 - 0.05, s0, z0, z1, True), (s1, s1 + 0.05, z0, z1, True),
                                 (s0 - 0.05, s1 + 0.05, z1, z1 + 0.05, False)):
            part.solids.append(wf.blk(a, b, c, d, -T / 2 + 0.02, face + 0.02, wood, KM.K_WOOD, hsh(a, c, 3),
                                      bev=0.005, up=up))


def door(wf, o, T, style, part, seed, open_=False, steps=True):
    s0, s1, z0, z1 = o["s0"], o["s1"], o["z0"], o["z1"]
    face = T / 2
    st = STYLES[style]
    oak = srgb_lin(st.get("timber", "#3e2817"), -0.02)
    leaf = srgb_lin(WOOD_DOOR)
    iron = srgb_lin(IRON)
    fw = 0.055
    rec = 0.06
    tf = face - rec
    # frame (jambs and head) standing in the opening
    for (a, b, c, d, up) in ((s0, s0 + fw, z0, z1, True), (s1 - fw, s1, z0, z1, True), (s0, s1, z1 - fw, z1, False)):
        part.solids.append(wf.blk(a, b, c, d, tf - 0.06, tf + 0.035, oak, KM.K_WOOD, hsh(a, c, seed), bev=0.006, up=up))
    # threshold and steps: from the ground up to the door sill (owner 2026-12-19), each step a little wider and
    # further out than the one above; the top one is the threshold under the frame
    stone = srgb_lin(st.get("stone", SILL), 0.05) if st["body"] in ("ashlar", "rubble") else srgb_lin(SILL)
    if steps and z0 > 0.12:
        ns = max(1, int(round(z0 / 0.16)))
        rise = z0 / ns
        for i in range(ns):
            zt = z0 - i * rise
            out = 0.16 + 0.17 * i
            wide = 0.06 + 0.05 * i
            part.solids.append(wf.blk(s0 - wide, s1 + wide, zt - rise - (0.0 if i < ns - 1 else 0.02), zt, face - 0.1,
                                      face + out, srgb_lin(st.get("stone", SILL), 0.05 - 0.04 * i)
                                      if st["body"] in ("ashlar", "rubble") else srgb_lin(SILL, -0.03 * i),
                                      KM.K_STONE, 2.0 + i, bev=0.012))
    else:
        part.solids.append(wf.blk(s0 - 0.06, s1 + 0.06, z0 - 0.09, z0, face - 0.1, face + 0.16, stone, KM.K_STONE, 2.0,
                                  bev=0.012))
    # the leaf: vertical planks with a hairline gap, ledges behind, strap hinges, studs, a ring
    a0, a1 = s0 + fw, s1 - fw
    b0, b1 = z0 + 0.005, z1 - fw - 0.004
    thick = 0.045
    if open_:
        # swung 95 degrees inward on the left jamb
        ang = math.radians(95)
        hinge = wf.p(a0, tf - thick, 0.0)
        du = wf.U * math.cos(ang) - wf.N * math.sin(ang)
        dn = wf.N * math.cos(ang) + wf.U * math.sin(ang)
        Rl = np.stack([du, wf.Z, dn])
        W = a1 - a0
        n = 4
        for i in range(n):
            u0 = W * i / n + 0.002
            u1 = W * (i + 1) / n - 0.002
            c = hinge + du * ((u0 + u1) / 2) + wf.Z * ((b0 + b1) / 2) - dn * (thick / 2)
            part.solids.append(Solid(c, np.stack([wf.Z, -du, dn]), [(-(b1 - b0) / 2, -(u1 - u0) / 2),
                                                                    ((b1 - b0) / 2, -(u1 - u0) / 2),
                                                                    ((b1 - b0) / 2, (u1 - u0) / 2),
                                                                    (-(b1 - b0) / 2, (u1 - u0) / 2)],
                                     thick / 2, leaf * (0.9 + 0.2 * hsh(i, 3)), KM.K_WOOD, hsh(i, 9), bev=0.004))
        # dark room behind
        part.solids.append(wf.blk(a0, a1, b0, b1, -T / 2 - 0.3, -T / 2 - 0.28, srgb_lin("#1b1612"), KM.K_PLAIN, 0.0,
                                  bev=0.0))
        return
    n = 4 if (a1 - a0) < 0.7 else 6
    for i in range(n):
        u0 = a0 + (a1 - a0) * i / n + 0.0025
        u1 = a0 + (a1 - a0) * (i + 1) / n - 0.0025
        part.solids.append(wf.blk(u0, u1, b0, b1, tf - thick, tf, leaf * (0.86 + 0.28 * hsh(i, seed, 3)), KM.K_WOOD,
                                  hsh(i, 9, seed), bev=0.005, up=True))
    for zz in (b0 + 0.22, b1 - 0.28, (b0 + b1) / 2):
        # strap hinge: an iron band most of the way across, with round studs
        part.solids.append(wf.blk(a0 + 0.01, a1 - 0.07, zz - 0.022, zz + 0.022, tf, tf + 0.006, iron, KM.K_METAL, 1.0,
                                  bev=0.003))
        for k in range(5):
            x = a0 + 0.04 + k * (a1 - a0 - 0.14) / 4
            part.solids.append(rod(wf.p(x, tf + 0.004, zz), wf.p(x, tf + 0.014, zz), 0.008, iron, KM.K_METAL, 1.0,
                                   n=8, up=(0, 0, 1)))
    # ring pull and its plate
    hx, hz = a1 - 0.085, (b0 + b1) / 2 - 0.05
    part.solids.append(wf.blk(hx - 0.03, hx + 0.03, hz + 0.01, hz + 0.075, tf, tf + 0.005, iron, KM.K_METAL, 2.0, bev=0.002))
    for q in range(10):
        a = 2 * math.pi * q / 10
        b = 2 * math.pi * (q + 1) / 10
        r = 0.032
        P0 = wf.p(hx + r * math.sin(a), tf + 0.016, hz - r * math.cos(a) + 0.01)
        P1 = wf.p(hx + r * math.sin(b), tf + 0.016, hz - r * math.cos(b) + 0.01)
        part.solids.append(rod(P0, P1, 0.0055, iron, KM.K_METAL, 2.0, n=6, up=wf.N))


# ---------------------------------------------------------------------------------------------------------------
# One wall
# ---------------------------------------------------------------------------------------------------------------
def wall(style, A, U, N, length, z0, z1, openings=(), ends=(0.0, 0.0), seed=1.0, lit=True, log_phase=0.0, gable=False,
         steps=True):
    st = STYLES[style]
    T = st["T"]
    body = st["body"]
    if body in ("timber", "plank", "adobe"):
        # one-piece faces: the wall that covers the corner runs on past it, the other stops at its inner side
        e0 = T / 2 if ends[0] > 0 else (-T / 2 if ends[0] < 0 else 0.0)
        e1 = T / 2 if ends[1] > 0 else (-T / 2 if ends[1] < 0 else 0.0)
        A = np.asarray(A, float) - unit(U) * e0
        length = length + e0 + e1
        openings = [dict(o, s0=o["s0"] + e0, s1=o["s1"] + e0) for o in openings]
        ends = (1.0 if ends[0] > 0 else 0.0, 1.0 if ends[1] > 0 else 0.0)
    wf = WF(A, U, N)
    part = Part()
    holes = holes_of(openings)
    if body in ("ashlar", "rubble"):
        body_ashlar(wf, st, length, z0, z1, holes, ends, part, seed, rubble=(body == "rubble"))
    elif body == "brick":
        body_brick(wf, st, length, z0, z1, holes, ends, part, seed)
    elif body == "log":
        body_log(wf, st, length, z0, z1, holes, ends, part, seed, phase=log_phase)
    elif body == "plank":
        body_plank(wf, st, length, z0, z1, holes, ends, part, seed)
    elif body == "adobe":
        body_adobe(wf, st, length, z0, z1, holes, ends, part, seed)
    else:
        body_timber(wf, st, length, z0, z1, holes, ends, part, seed, braces=gable)
    for o in openings:
        if o["kind"] == "window":
            window(wf, o, T, style, part, seed, lit)
        else:
            door(wf, o, T, style, part, seed, open_=(o["kind"] == "door_open"), steps=steps)
    return part


# ---------------------------------------------------------------------------------------------------------------
# Floors and stairs
# ---------------------------------------------------------------------------------------------------------------
FLOORS = ("planks", "flagstone", "tiles", "marble", "cobble")


def floor(kind, x0, y0, nx, ny, z, part, seed=1.0):
    """Floor over the cells x0..x0+nx, y0..y0+ny at height z (top of the floor); periodic per cell."""
    if kind == "planks":
        # boards 1/8 wide, one butt joint per board row per unit (a pattern that repeats every cell), nail heads
        bw = 0.125
        col = "#7a5536"
        for j in range(int(round(ny / bw))):
            y = y0 + j * bw
            jj = j % 8
            f = hsh(jj, 3)
            cuts = [x0] + [n + f for n in range(int(math.floor(x0)) - 1, int(math.ceil(x0 + nx)) + 1)
                           if x0 + 0.02 < n + f < x0 + nx - 0.02] + [x0 + nx]
            cuts = sorted(cuts)
            for i in range(len(cuts) - 1):
                a, b = cuts[i], cuts[i + 1]
                key = round(((a + b) / 2) % 1.0, 2) * 100
                part.solids.append(box(((a + b) / 2, y + bw / 2, z - 0.015), (b - a - 0.004, bw - 0.004, 0.03),
                                       srgb_lin(col, (hsh(jj, key) - 0.5) * 0.3), KM.K_WOOD, hsh(jj, key, 5),
                                       bev=0.004))
                for xn in (a + 0.04, b - 0.04):
                    if b - a > 0.1:
                        for yn in (y + bw * 0.3, y + bw * 0.7):
                            part.solids.append(box((xn, yn, z + 0.0005), (0.008, 0.008, 0.002), srgb_lin("#2a2522"),
                                                   KM.K_METAL, 1.0, bev=0.0))
        part.solids.append(box((x0 + nx / 2, y0 + ny / 2, z - 0.035), (nx, ny, 0.01), srgb_lin("#1d1510"), 0, bev=0.0))
    elif kind in ("tiles", "marble"):
        t = 0.25 if kind == "tiles" else 0.5
        for i in range(int(round(nx / t))):
            for j in range(int(round(ny / t))):
                x, y = x0 + i * t, y0 + j * t
                if kind == "tiles":
                    col = srgb_lin("#a24f30", (hsh(i % 4, j % 4) - 0.5) * 0.22)
                    k = KM.K_BRICK
                else:
                    col = srgb_lin("#e6e1d6" if (i + j) % 2 == 0 else "#4a4c50", (hsh(i % 2, j % 2) - 0.5) * 0.06)
                    k = KM.K_MARBLE
                part.solids.append(box((x + t / 2, y + t / 2, z - 0.015), (t - 0.008, t - 0.008, 0.03), col, k,
                                       hsh(i, j, 3), bev=0.005 if kind == "tiles" else 0.003))
        part.solids.append(box((x0 + nx / 2, y0 + ny / 2, z - 0.025), (nx, ny, 0.02),
                               srgb_lin("#8a8072" if kind == "tiles" else "#9a958a"), KM.K_STONE, bev=0.0))
    elif kind in ("flagstone", "cobble"):
        # irregular flags: a jittered grid of chipped slabs, periodic per cell (period 1 in plan)
        n = 3 if kind == "flagstone" else 6
        t = 1.0 / n
        for i in range(int(round(nx * n))):
            for j in range(int(round(ny * n))):
                ii, jj = i % n, j % n
                x, y = x0 + i * t, y0 + j * t
                w = t - 0.012 - hsh(ii, jj, 1) * 0.02
                h = t - 0.012 - hsh(ii, jj, 2) * 0.02
                cs = [0.01 + hsh(ii, jj, q) * (0.05 if kind == "flagstone" else 0.03) for q in range(4)]
                pl = chipped(w, h, *cs)
                col = srgb_lin("#8f877a" if kind == "flagstone" else "#8a8478", (hsh(ii, jj, 5) - 0.5) * 0.26)
                hz = 0.03 if kind == "flagstone" else 0.04
                part.solids.append(Solid((x + t / 2, y + t / 2, z - hz / 2 + (hsh(ii, jj, 6) - 0.5) * 0.004),
                                         np.eye(3), pl, hz / 2, col, KM.K_STONE, hsh(ii, jj, 7),
                                         bev=0.008 if kind == "flagstone" else 0.012))
        part.solids.append(box((x0 + nx / 2, y0 + ny / 2, z - 0.03), (nx, ny, 0.02), srgb_lin("#4e4840"), KM.K_STONE,
                               bev=0.0))


def stair(x0, y0, direction, z0, rise, cells, part, kind="wood", width=0.9, seed=1.0):
    """A straight stair: foot at (x0, y0) going `direction` (unit plan vector along x or y) over `cells` cells,
    climbing `rise`. Treads with a rounded nosing, risers, two stringers, newel posts and a handrail with balusters
    on the open side. Real proportions: risers about 0.18, treads about 0.25 (a storey of 2.14 in 12 steps)."""
    d = np.array([direction[0], direction[1], 0.0])
    side = np.array([-d[1], d[0], 0.0])
    n = max(3, int(round(rise / 0.178)))
    run = cells / n
    rh = rise / n
    wood = "#6e4a2c"
    stone = "#8d867a"
    col = wood if kind == "wood" else stone
    k = KM.K_WOOD if kind == "wood" else KM.K_STONE
    base = np.array([x0, y0, z0])
    for i in range(n):
        p = base + d * (run * (i + 0.5)) + np.array([0, 0, rh * (i + 1)])
        R = frame_of(side, d)
        tcol = srgb_lin(col, (hsh(i, seed) - 0.5) * 0.14 + (0.08 if kind != "wood" else 0.0))
        # tread (with nosing overhang)
        part.solids.append(Solid(p + np.array([0, 0, -0.02]) - d * 0.015, R,
                                 [(-width / 2, -(run + 0.03) / 2), (width / 2, -(run + 0.03) / 2), (width / 2, (run + 0.03) / 2),
                                  (-width / 2, (run + 0.03) / 2)], 0.02, tcol, k, hsh(i, 2), bev=0.008))
        # riser (wood) or the solid block under the tread (stone)
        if kind == "wood":
            rc = base + d * (run * i) + np.array([0, 0, rh * i + rh / 2])
            part.solids.append(Solid(rc + d * 0.008, frame_of(side, (0, 0, 1)),
                                     [(-width / 2 + 0.01, -rh / 2), (width / 2 - 0.01, -rh / 2), (width / 2 - 0.01, rh / 2 - 0.02),
                                      (-width / 2 + 0.01, rh / 2 - 0.02)], 0.008, srgb_lin(col, -0.12), k, hsh(i, 4),
                                     bev=0.002))
        else:
            # (owner 2026-12-20: a stone flight read as one grey block) the step stands on coursed blocks, a course
            # a riser high, two stones a course staggered, chipped, each its own tone, deep joints between them,
            # the risers a shade darker than the worn treads
            # a thick slab under the steps, open below it (a flight seen from its high end shows the sloping
            # underside, not a wall): the step's stones reach down to the slab's soffit only
            soffit = max(0.0, rh * (i + 1) - 0.36)
            for j in range(i + 1):
                za, zb = z0 + max(rh * j, soffit), min(z0 + rh * (j + 1), z0 + rh * (i + 1) - 0.04)
                if zb - za < 0.02:
                    continue
                cuts = [-width / 2, (0.12 if (i + j) % 2 else -0.14) * width / 0.9, width / 2]
                for q in range(2):
                    a, b = cuts[q] + 0.008, cuts[q + 1] - 0.008
                    pk = (i, j, q)
                    cs = [(0.004 + hsh(*pk, c, seed) * 0.016) if hsh(*pk, c, 9) < 0.5 else 0.0 for c in range(4)]
                    pl = chipped(b - a, run - 0.014, *cs)
                    pl = [(x + (a + b) / 2, y) for (x, y) in pl]
                    bc = base + d * (run * (i + 0.5)) + np.array([0, 0, (za + zb) / 2 - z0 + 0.003])
                    tone = (hsh(*pk, 6) - 0.5) * 0.26 - 0.08 - (0.1 if hsh(*pk, 13) > 0.85 else 0.0)
                    part.solids.append(Solid(bc, R, pl, (zb - za) / 2 - 0.006, srgb_lin(stone, tone), KM.K_STONE,
                                             hsh(*pk, 7), bev=0.012))
            # the mortar behind the joints
            hgt = rh * (i + 1) - 0.04 - soffit
            mc = base + d * (run * (i + 0.5)) + np.array([0, 0, soffit + hgt / 2])
            part.solids.append(Solid(mc, R, [(-width / 2 + 0.02, -run / 2 + 0.02), (width / 2 - 0.02, -run / 2 + 0.02),
                                             (width / 2 - 0.02, run / 2 - 0.02), (-width / 2 + 0.02, run / 2 - 0.02)],
                                     hgt / 2, srgb_lin("#4e4a44"), KM.K_STONE, 1.0, bev=0.0))
    if kind == "wood":
        # stringers along both sides
        L = math.hypot(cells, rise)
        ang = math.atan2(rise, cells)
        u = d * math.cos(ang) + np.array([0, 0, 1.0]) * math.sin(ang)
        for sg in (-1, 1):
            c = base + d * (cells / 2) + np.array([0, 0, rise / 2 - 0.05]) + side * sg * (width / 2 + 0.025)
            R = frame_of(u, np.cross(side, u) * -1)
            R = np.stack([u, np.cross(u, side * 1.0) * -1, side])
            part.solids.append(Solid(c, R, [(-L / 2, -0.11), (L / 2, -0.11), (L / 2, 0.11), (-L / 2, 0.11)], 0.025,
                                     srgb_lin(wood, -0.08), KM.K_WOOD, 3.0 + sg, bev=0.006))
    # handrail on the open side (the right hand going up): newels, rail, balusters
    rail_h = 0.86
    s_off = -side * (width / 2 + 0.03)
    foot = base + s_off
    head = base + d * cells + np.array([0, 0, rise]) + s_off
    for P, extra in ((foot, 0.15), (head, 0.15)):
        part.solids.append(box(P + np.array([0, 0, (rail_h + extra) / 2]), (0.07, 0.07, rail_h + extra),
                               srgb_lin(wood, -0.15), KM.K_WOOD, 5.0, bev=0.008))
    r0 = foot + np.array([0, 0, rail_h])
    r1 = head + np.array([0, 0, rail_h])
    part.solids.append(rod(r0, r1, 0.028, srgb_lin(wood, -0.05), KM.K_WOOD, 6.0, n=10))
    for i in range(n):
        p = base + d * (run * (i + 0.5)) + np.array([0, 0, rh * (i + 1)]) + s_off
        top = foot + (head - foot) * ((i + 0.5) / n) + np.array([0, 0, rail_h])
        part.solids.append(rod(p, top, 0.012, srgb_lin(wood, -0.1), KM.K_WOOD, 7.0 + i, n=6))


def stair_l(direction, turn, z0, rise, part, kind="wood", width=0.84, seed=1.0):
    """An L stair over three cells (owner 2026-12-19): 4 straight steps in the foot cell (centred on the origin,
    climbing `direction`), 4 winders turning in the next cell about the inner corner, 4 straight steps in the cell
    beside it in `turn` (the head cell). Same riser and tread as the straight flight (12 x 0.178 a storey, 0.25
    treads on the straight parts). It sits against walls on its outer sides; the open inner side has the handrail."""
    d = np.array([direction[0], direction[1], 0.0])
    t = np.array([turn[0], turn[1], 0.0])
    n = 12
    rh = rise / n
    hw = width / 2

    def w(u, v, z=0.0):
        return d * u + t * v + np.array([0, 0, z])

    def poly_w(pl):
        return [tuple(w(u, v)[:2]) for (u, v) in pl]

    wood_body, wood_tread = "#5b3d25", "#6e4a2c"
    stone = "#8d867a"
    body_col = wood_body if kind == "wood" else stone
    tread_col = wood_tread if kind == "wood" else stone
    k = KM.K_WOOD if kind == "wood" else KM.K_STONE
    # tread outlines in (u, v): u along the first arm, v along the second
    outl = []
    for i in range(4):
        u0 = -0.5 + 0.25 * i
        outl.append(([(u0, -hw), (u0 + 0.25, -hw), (u0 + 0.25, hw), (u0, hw)], (1, 0)))
    P = (0.5 + (1.0 - 2 * hw) / 2 + 0.0, hw)        # the inner corner the winders turn about
    P = (1.0 - hw, hw)
    path = [(0.5, hw), (0.5, -hw), (1.0 + hw, -hw), (1.0 + hw, 0.5), (1.0 - hw, 0.5)]
    seg = [math.dist(path[j], path[j + 1]) for j in range(len(path) - 1)]
    tot = sum(seg)

    def at(sv):
        for j, L in enumerate(seg):
            if sv <= L + 1e-9:
                f = sv / L
                return (path[j][0] + (path[j + 1][0] - path[j][0]) * f, path[j][1] + (path[j + 1][1] - path[j][1]) * f), j
            sv -= L
        return path[-1], len(seg) - 1

    for q in range(4):
        a, b = tot * q / 4, tot * (q + 1) / 4
        pa, ja = at(a)
        pb, jb = at(b)
        pts = [P, pa] + [path[j] for j in range(ja + 1, jb + 1)] + [pb]
        clean = []
        for p_ in pts:
            if not clean or math.dist(clean[-1], p_) > 1e-6:
                clean.append(p_)
        outl.append((clean, None))
    for i in range(4):
        v0 = 0.5 + 0.25 * i
        outl.append(([(1.0 - hw, v0), (1.0 + hw, v0), (1.0 + hw, v0 + 0.25), (1.0 - hw, v0 + 0.25)], (0, 1)))
    for i, (pl, nose) in enumerate(outl):
        top = z0 + rh * (i + 1)
        tone = (hsh(i, seed, 3) - 0.5) * 0.12
        # the step's body, from the floor up to under its tread
        hb = top - 0.035 - z0
        part.solids.append(Solid(np.array([0.0, 0.0, z0 + hb / 2]), np.eye(3), poly_w(pl), hb / 2,
                                 srgb_lin(body_col, tone - (0.06 if kind == "wood" else 0.0)), k, hsh(i, seed, 5),
                                 bev=0.006 if kind == "wood" else 0.012))
        # the tread, with a nosing over the riser on the straight steps
        tp = list(pl)
        # (0.025: not 0.02, where a cell's cut lies, so no face sits on the cut)
        if nose == (1, 0):
            tp = [(tp[0][0] - 0.025, tp[0][1]), tp[1], tp[2], (tp[3][0] - 0.025, tp[3][1])]
        elif nose == (0, 1):
            tp = [(tp[0][0], tp[0][1] - 0.025), (tp[1][0], tp[1][1] - 0.025), tp[2], tp[3]]
        part.solids.append(Solid(np.array([0.0, 0.0, top - 0.0175]), np.eye(3), poly_w(tp), 0.0175,
                                 srgb_lin(tread_col, tone + 0.04), k, hsh(i, seed, 7), bev=0.008))
    # handrail on the open inner side: newels at the foot, at the turn and at the head, balusters on every step
    wood = "#6e4a2c"
    rail_h = 0.86
    off = 0.035
    foot = w(-0.5 + 0.04, hw + off, z0 + rh)
    turn_p = w(P[0] - off, P[1] + off)
    head = w(1.0 - hw - off, 1.5 - 0.04, z0 + rise)
    z_turn_lo, z_turn_hi = z0 + rh * 4, z0 + rh * 8
    for (Q, zb, zt) in ((foot, z0, foot[2] + rail_h + 0.12), (np.array([turn_p[0], turn_p[1], 0.0]), z0,
                                                                z_turn_hi + rail_h + 0.12),
                        (head, z0 + rise - rh, z0 + rise + rail_h + 0.12)):
        part.solids.append(box(np.array([Q[0], Q[1], (zb + zt) / 2]), (0.075, 0.075, zt - zb), srgb_lin(wood, -0.15),
                               KM.K_WOOD, 5.0, bev=0.008))
    r1a = np.array([foot[0], foot[1], foot[2] + rail_h])
    r1b = np.array([turn_p[0], turn_p[1], z_turn_lo + rail_h])
    r2a = np.array([turn_p[0], turn_p[1], z_turn_hi + rail_h])
    r2b = np.array([head[0], head[1], head[2] + rail_h])
    part.solids.append(rod(r1a, r1b, 0.028, srgb_lin(wood, -0.05), KM.K_WOOD, 6.0, n=10))
    part.solids.append(rod(r2a, r2b, 0.028, srgb_lin(wood, -0.05), KM.K_WOOD, 6.5, n=10))
    for i in range(4):
        f = (i + 0.5) / 4
        b0 = w(-0.5 + 0.25 * (i + 0.5), hw + off, z0 + rh * (i + 1))
        part.solids.append(rod(b0, r1a + (r1b - r1a) * f, 0.012, srgb_lin(wood, -0.1), KM.K_WOOD, 7.0 + i, n=6))
        b1 = w(1.0 - hw - off, 0.5 + 0.25 * (i + 0.5), z0 + rh * (9 + i))
        part.solids.append(rod(b1, r2a + (r2b - r2a) * f, 0.012, srgb_lin(wood, -0.1), KM.K_WOOD, 11.0 + i, n=6))
