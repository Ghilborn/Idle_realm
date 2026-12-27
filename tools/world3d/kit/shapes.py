"""Shapes on the kit's timber house that it lacked (stages/stage_2.md, S2-34): a bay window, an upper floor that stands out on brackets, a chimney
that climbs an outside wall, rafter ends under the eaves. Approved by the owner on 2026-12-27 as they are (version 5). Their rows stand under
"shapes4_timber/..."; scripts/world3d/house_shapes.gd says which house has which (data/world3d/kit/shapes.json).

houses.py calls dress(). Every model is made twice, _l for a wall that looks south and _r for one that looks east, each with only the faces that
the camera sees. How they lie: x along the wall, z = 0 its plaster, + to the street, heights over the ground (rafters: over the eave line).
In here the old kit's axes (old_kit.py): x along, y = -(out), z up.

  bay      one cell: five courses of field stone, a canted window of leaded lights in timber, a hipped roof of slates with lead
  jetty    one cell of the overhang: the beam that carries the upper wall and the joists under it; z = 0 is the plaster of the UPPER wall
  bracket  the curved arm from a post of the ground floor to those joists, OUT deep
  jetty_corner, jetty_end   the block where two beams meet, with and without the arm that runs to it aslant
  chimney  on the seam of two cells: field stone with broad shoulders up to the first floor, bricks above, past the ridge
  rafters  one cell of an eave: three rafter feet under its board
"""
import math
import numpy as np
import old_kit as old
import old_pieces as OP
import log_house as LH
from setkit import core
from setkit.core import PARTS

W, KS, hsh = OP.W, old.kit4_solid, old.kit4_solid.hsh
X, Y, Z = np.eye(3)
OUT = .35  # how far the upper floor stands out
TOP = W.TOP  # 2.449: the first floor
OAK, STONE, MORTAR = '#3e2817', W.STYLES['fieldstone']['stone'], W.STYLES['fieldstone']['mortar']
BRICK, JOINT = W.STYLES['brick']['brick'], W.STYLES['brick']['mortar']


def tone(k=OP.wall_tone):
    old.TONE[:] = k, old.CALM


def lit(rgb, k):
    return np.asarray(rgb) * k


def put(pts, nor, rgb, kind=0, along=None, clip=()):
    """One flat face that looks along nor."""
    pts = [np.asarray(p, float) for p in pts]
    if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ nor < 0:
        pts = pts[::-1]
    pts = old._clip(pts, clip) if len(clip) else pts
    if len(pts) > 2:
        old.flat(pts, (0, 0), 0, old.surface(rgb, kind), kind, along)


def beam(p, q, w, h, rgb, seed, up=Z, bev=.012):
    """A squared timber from p to q, w wide and h high."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    a = (q - p) / np.linalg.norm(q - p)
    s = np.cross(up, a)
    s /= np.linalg.norm(s)
    n = np.linalg.norm(q - p) / 2
    return KS.Solid((p + q) / 2, np.stack([a, s, np.cross(a, s)]), [(-n, -w / 2), (n, -w / 2), (n, w / 2), (-n, w / 2)], h / 2, rgb, old.K_WOOD, seed, bev=bev)


def oak(seed, k=0.0):
    return W.srgb_lin(OAK, k + (hsh(seed, 5) - .5) * .16)


# ---- laid by hand -----------------------------------------------------------------------------------------------------------------
def stones(o, U, N, length, z0, z1, rows, long_, seed, clip=(), left=0.0, right=0.0):
    """Field stones in courses on one flat side: each its face, the worn edge along its top and at its ends, before a sheet of mortar.
    clip: half spaces that keep the outline. left, right: what the ends of odd courses run on or fall short, so that a corner is bonded."""
    o, V = np.asarray(o, float), Z
    P = lambda s, z, t=0.0: o + U * s + V * (z - o[2]) + N * t
    m = .014
    put([P(0, z0, -m), P(length, z0, -m), P(length, z1, -m), P(0, z1, -m)], N, W.srgb_lin(MORTAR) * OP.JOINT * 1.1, old.K_STONE, U, clip)
    zs = [z0]
    for r in range(rows):
        zs.append(zs[-1] + (1 + (hsh(r, seed, 1) - .5) * .5))
    zs = [z0 + (z - z0) * (z1 - z0) / (zs[-1] - z0) for z in zs]
    j, c = .006, .013
    for r, (a, b) in enumerate(zip(zs, zs[1:])):
        n = max(1, round(length / long_ + (hsh(r, seed, 2) - .5) * .9))
        cut = [0.0]
        for i in range(1, n):
            cut.append((i + (hsh(r, i, seed, 3) - .5) * .5 + (.18 if r % 2 else -.18)) / n * length)
        cut.append(length)
        for i, (s, e) in enumerate(zip(cut, cut[1:])):
            t = (hsh(r, i, seed, 6) - .5) * .014
            rgb = W.srgb_lin(STONE, (hsh(r, i, seed, 4) - .5) * .40)
            s_, e_, a_, b_ = s + j * (i > 0), e - j * (i < n - 1), a + j, b - j
            put([P(s_ + c * .8, a_ + c * .4, t), P(e_ - c * .8, a_ + c * .4, t), P(e_ - c * .8, b_ - c * 1.4, t), P(s_ + c * .8, b_ - c * 1.4, t)], N, rgb, old.K_STONE, U, clip)
            put([P(s_, b_, t - .016), P(e_, b_, t - .016), P(e_ - c * .8, b_ - c * 1.4, t), P(s_ + c * .8, b_ - c * 1.4, t)], N + V, lit(rgb, 1.45), old.K_STONE, U, clip)
            for q, i_, way in ((e_, -c * .8, 1), (s_, c * .8, -1)):  # (the camera sees one of them: cull)
                put([P(q, a_, t - .016), P(q, b_, t - .016), P(q + i_, b_ - c * 1.4, t), P(q + i_, a_ + c * .4, t)], N + U * way, lit(rgb, .95), old.K_STONE, U, clip)


def worn(o, U, N, P0, P1, rgb, t0, edge=.011, left=True, right=True, clip=()):
    """One dressed stone in a wall: its face between P0 = (along, up) and P1, the light edge along its top, the edge at its end that shows."""
    P = lambda s, z, t=0.0: o + U * s + Z * z + N * t
    (s, a), (e, b), c, h = P0, P1, edge * .55, edge * 1.3
    put([P(s + c * left, a), P(e - c * right, a), P(e - c * right, b - h), P(s + c * left, b - h)], N, rgb, old.K_STONE, U, clip)
    put([P(s, b, -t0), P(e, b, -t0), P(e - c * right, b - h), P(s + c * left, b - h)], N + Z, lit(rgb, 1.45), old.K_STONE, U, clip)
    for on, q, i, way in ((right, e, -c, 1), (left, s, c, -1)):
        if on:
            put([P(q, a, -t0), P(q, b, -t0), P(q + i, b - h), P(q + i, a)], N + U * way, lit(rgb, .95), old.K_STONE, U, clip)


def sides(k):
    """The three sides of a chimney k = (half its width, how far out): start, along, outwards, length. Each begins or ends at a front corner."""
    w, d = k
    return ((np.array((-w, -d, 0.0)), X, -Y, 2 * w, True, True), (np.array((w, -d, 0.0)), Y, X, d, True, False), (np.array((-w, 0.0, 0.0)), -Y, -X, d, False, True))


def ashlar(k, z0, z1, rows, long_, seed):
    """Dressed stones in courses that run on round both front corners: the corner stone shows its long side on one face and its end on the other,
    in turn from course to course."""
    zs = [0.0]
    for r in range(rows):
        zs.append(zs[-1] + 1 + (hsh(r, seed, 1) - .5) * .45)
    zs = [z0 + z * (z1 - z0) / zs[-1] for z in zs]
    j = .006
    for n_, (o, U, N, L, at0, at1) in enumerate(sides(k)):
        put([o + Z * z0 - N * .013, o + U * L + Z * z0 - N * .013, o + U * L + Z * z1 - N * .013, o + Z * z1 - N * .013], N, W.srgb_lin(MORTAR) * OP.JOINT * .8, old.K_STONE, U)
        for r, (a, b) in enumerate(zip(zs, zs[1:])):
            cut = [0.0, L]
            end = lambda which: (.30 if (r + (n_ == 0)) % 2 else .17) + (hsh(r, seed, which) - .5) * .04
            lo, hi = end(1) if at0 else 0.0, L - end(2) if at1 else L
            many = max(1, round((hi - lo) / long_ + (hsh(r, n_, seed, 2) - .5) * .5))
            cut = sorted({0.0, L} | {lo + (hi - lo) * (i + (hsh(r, i, n_, seed, 3) - .5) * .30 * (0 < i < many)) / many for i in range(many + 1)})
            for i, (s, e) in enumerate(zip(cut, cut[1:])):
                corner = 1 if at0 and i == 0 else 2 if at1 and i == len(cut) - 2 else 0
                corner = {0: 0, 1: 3 if n_ == 1 else 4, 2: 4 if n_ == 2 else 3}[corner]  # (3: the corner of the front and the side to its right)
                dice = hsh(r, corner, seed, 8) if corner else hsh(r, i, n_, seed, 4)
                rgb = W.srgb_lin(STONE, (dice - .5) * .40)
                worn(o, U, N, (s + j * (i > 0), a + j), (e - j * (i < len(cut) - 2), b - j), rgb, .013)


def weathering(k0, k1, z, nose, rise, long_, seed):
    """A course of sloping cap stones where a chimney draws in from k0 to k1: a nosing that throws the rain off, over it the slope, both turned round the
    corners on one stone, joints between them, and the course above stands on their upper ends."""
    r_ = .034  # how far the nosing stands out
    S0, S1, SN = sides((k0[0] + r_, k0[1] + r_)), sides((k1[0] - .004, k1[1] - .004)), sides((k0[0] + r_ - .012, k0[1] + r_ - .012))
    for n_ in range(3):
        o, U, N, L, at0, at1 = S0[n_]
        q, _, _, M, _, _ = S1[n_]
        p, _, _, K, _, _ = SN[n_]
        bed = [o + Z * (z + .010) - N * .014, o + U * L + Z * (z + .010) - N * .014]
        up = [q + U * M + Z * (z + nose + rise - .012), q + Z * (z + nose + rise - .012)]
        mid = [p + U * K + Z * (z + nose - .012) - N * .004, p + Z * (z + nose - .012) - N * .004]
        dark = W.srgb_lin(MORTAR) * OP.JOINT * .8
        put(bed + mid, N, dark, old.K_STONE, U)
        put(mid[::-1] + up, N + Z, dark, old.K_STONE, U)
        many = max(1, round((L - .2 * at0 - .2 * at1) / long_))
        lo, hi = (.22 + .05 * (hsh(seed, n_) - .5)) * at0, 1.0
        cut = [0.0] * bool(at0) + [(.20 * at0 + (L - .20 * at0 - .20 * at1) * i / many) / L for i in range(many + 1)] + [1.0] * bool(at1)
        for i, (a, b) in enumerate(zip(cut, cut[1:])):
            corner = (3 if n_ == 1 else 4) if at0 and i == 0 else (4 if n_ == 2 else 3) if at1 and i == len(cut) - 2 else 0
            dice = hsh(corner, seed, 5) if corner else hsh(i, n_, seed, 6)
            rgb = W.srgb_lin('#968f83', (dice - .5) * .30)
            t = (dice - .5) * .012
            ga, gb = (.0 if a == 0 and at0 else .005), (.0 if b == 1 and at1 else .005)
            F = lambda o_, L_, f, h, g=0.0: o_ + U * (L_ * f + g) + Z * (h + t)
            put([F(o, L, a, z, ga), F(o, L, b, z, -gb), F(o, L, b, z + nose - .014, -gb), F(o, L, a, z + nose - .014, ga)], N, lit(rgb, .92), old.K_STONE, U)
            put([F(o, L, a, z + nose - .014, ga), F(o, L, b, z + nose - .014, -gb), F(p, K, b, z + nose, -gb), F(p, K, a, z + nose, ga)], N + Z, lit(rgb, 1.35), old.K_STONE, U)
            put([F(p, K, a, z + nose, ga), F(p, K, b, z + nose, -gb), F(q, M, b, z + nose + rise, -gb), F(q, M, a, z + nose + rise, ga)], N + Z, lit(rgb, 1.10), old.K_STONE, U)


BH, BL = .072 + .012, .205 + .012  # a course and a brick with their joints
DIRT = [.42, .16]  # how much darker the baked shade makes bricks and joints at most: with the kit's .75 the joints came out black here and pale there


def plain(rgb, shade):
    m = old.surface(rgb)
    q = core.material('%s_%d' % (m.name, shade * 100), m['layer'], tuple(m['tint']))
    q['shade'] = shade
    return q


def bricks(k, back, z0, z1, seed, soot=9e9, out=0.0, first=0):
    """The bricks of a stack, one bond round its corners: courses at one height on every side, a corner brick shows its side on one face and its end on the
    other. k: half its width, how far out it stands; back: where it ends towards the house."""
    w, d = k[0] + out, k[1] + out
    n = round((z1 - z0) / BH)
    N3 = ((np.array((-w, -d, 0.0)), X, -Y, 2 * w, 0), (np.array((w, -d, 0.0)), Y, X, d - back + out, 1), (np.array((-w, -back + out, 0.0)), -Y, -X, d - back + out, 2))
    for n_, (o, U, N, L, side) in enumerate(N3):
        P = lambda s, z, t=0.0: o + U * s + Z * z + N * t
        face_([P(0, z0, -.008), P(L, z0, -.008), P(L, z1, -.008), P(0, z1, -.008)], N, plain(W.srgb_lin(JOINT) * .34, DIRT[1]))
        many = max(1, round(L / BL))
        bl = L / many
        for r in range(n):
            a, b = z0 + (z1 - z0) * r / n, z0 + (z1 - z0) * (r + 1) / n
            odd = (r + first + (side > 0)) % 2
            cut = [0.0] + [bl * (i + (.5 if odd else 0)) for i in range(0 if odd else 1, many)] + [L]
            for i, (s, e) in enumerate(zip(cut, cut[1:])):
                corner = {(0, True): 4, (1, True): 3, (2, True): 9}.get((side, i == 0), 0) or {(0, True): 3, (2, True): 4}.get((side, i == len(cut) - 2), 0)
                q = (r, corner, seed) if corner else (r, i, side, seed)
                tone_ = (hsh(*q, 1) - .5) * .26 - (.16 if hsh(*q, 3) > .9 else 0) - .30 * max(0, 1 - (soot - b) / .45)
                g0, g1 = .006 * (i > 0), .006 * (i < len(cut) - 2)
                face_([P(s + g0, a + .006), P(e - g1, a + .006), P(e - g1, b - .006), P(s + g0, b - .006)], N, plain(W.srgb_lin(BRICK, tone_), DIRT[0]))
    if out:  # a course that stands out shows its upper side
        for (o, U, N, L, side) in N3:
            face_([o + Z * z1, o + U * L + Z * z1, o + U * L + Z * z1 - N * (out + .01), o + Z * z1 - N * (out + .01)], Z, plain(W.srgb_lin(BRICK, .1), DIRT[0]))


def face_(pts, nor, m):
    if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ nor < 0:
        pts = pts[::-1]
    old.flat(pts, (0, 0), 0, m)


def slates(a, b, c, d, rows, wide, seed):
    """Slates on the slope a b (its eave, from left to right) c d (its upper edge, from right to left): each lies on the course below it."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
    U = (b - a) / np.linalg.norm(b - a)
    N = np.cross(U, (c + d) / 2 - a)
    N /= np.linalg.norm(N)
    V = np.cross(N, U)
    high = (c - a) @ V
    edge = []  # the slanting ends as half spaces
    for p, q in ((b, c), (d, a)):
        n = np.cross(q - p, N)
        edge.append((*-n, n @ p))
    put([a - N * .004, b - N * .004, c - N * .004, d - N * .004], N, (.03, .04, .07))
    lo, hi = min((p - a) @ U for p in (a, b, c, d)), max((p - a) @ U for p in (a, b, c, d))
    P = lambda u, v, t: a + U * u + V * v + N * t
    e = high / rows
    mat = OP.importlib.import_module('roof3d')
    for r in range(rows):
        u, i = lo - wide * hsh(r, seed, 1), 0
        while u < hi:
            w = wide * (.75 + .5 * hsh(r, i, seed, 2))
            rgb = mat.albedo((mat.D, 'slate'), (hsh(r, i, seed, 3) - .5) * .5)
            put([P(u + .004, r * e - .012, .026), P(u + w - .004, r * e - .012, .026), P(u + w - .004, (r + 1) * e, .006), P(u + .004, (r + 1) * e, .006)], N, rgb, 0, U, edge)
            u, i = u + w, i + 1
        put([P(lo, r * e - .012, .002), P(hi, r * e - .012, .002), P(hi, r * e - .012, .026), P(lo, r * e - .012, .026)], -V, mat.albedo((mat.D, 'slate'), .5), 0, U, edge)


def lead(k=0.0):
    mat = OP.importlib.import_module('roof3d')
    return mat.albedo(('shared', 'lead'), k)


# ---- the bay window ----------------------------------------------------------------------------------------------------------------
BAY = dict(wall=.455, front=.305, out=.40, sill=.82, head=1.80)


def bay():
    D = OP._doors()
    m, B = D.Set('faces'), BAY
    c = [np.array((-B['wall'], 0, 0)), np.array((-B['front'], -B['out'], 0)), np.array((B['front'], -B['out'], 0)), np.array((B['wall'], 0, 0))]
    for k in range(3):
        p, q = c[k], c[k + 1]
        U, L = (q - p) / np.linalg.norm(q - p), np.linalg.norm(q - p)
        N = np.array((U[1], -U[0], 0))
        tone()
        stones(p + N * .035 - U * .0245, U, N, L + .049, 0, .22, 1, .30, 3.0 + k)  # its foot stands out as the plinth does, its corners closed
        put([p + N * .035 - U * .0245 + Z * .22, q + N * .035 + U * .0245 + Z * .22, q + Z * .25 - N * .03, p + Z * .25 - N * .03], N + Z, lit(W.srgb_lin(STONE), 1.3), old.K_STONE, U)
        stones(p, U, N, L, .25, B['sill'] - .06, 3, .24, 5.0 + k)
        mid, turn = (p + q) / 2, math.degrees(math.atan2(N[0], -N[1]))

        def facet(L=L, k=k):
            low, top, a = B['sill'], B['head'], L / 2
            D.bar(-a - .035, low - .065, a + .035, low + .005, -.10, .060, m.stone, .97, c=.010, edge=1.14, side=1.2)  # the sill, one long stone
            fw = .038
            for s in (-1, 1):  # posts at the angles
                x0, x1 = sorted((s * (a + .012), s * (a - fw)))
                D.bar(x0, low, x1, top, -.07, .026, m.timber, 1.0 + .04 * s, c=.007)
            D.bar(-a - .010, top - .036, a + .010, top + .05, -.07, .034, m.timber, 1.03, c=.008)
            D.bar(-a + fw, low, a - fw, low + .034, -.07, .020, m.timber, 1.05, c=.006, up=1.3)
            x0, x1, y0, y1 = -a + fw, a - fw, low + .034, top - .036
            across = 4 if k == 1 else 3
            lo_, D.LOW[0] = D.LOW[0], True
            D.panes(x0, y0, x1, y1, across, 4, -.045, 1, m.glass, D.toned(m.timber, 1.12), .016, .020)
            D.LOW[0] = lo_
            if k == 1:  # two casements
                D.bar(-.021, y0, .021, y1, -.06, .014, m.timber, .96, c=.006)
        OP.shifted(facet, (mid[0], 0, -mid[1]), turn)
    # its roof
    tone(OP.roof_tone)
    old.TONE[1] = old.MATTE
    lo, hi, f, w, d, t = B['head'] + .075, B['head'] + .37, B['front'] + .055, B['wall'] + .055, B['out'] + .090, .15
    e = [np.array(v) for v in ((-w, 0, lo), (-f, -d, lo), (f, -d, lo), (w, 0, lo), (t, 0, hi), (-t, 0, hi))]
    slates(e[1], e[2], e[4], e[5], 4, .15, 1.0)
    slates(e[0], e[1], e[5], (e[5] + e[0] * .001) / 1.001, 4, .14, 2.0)
    slates(e[2], e[3], (e[4] + e[3] * .001) / 1.001, e[4], 4, .14, 3.0)
    for p, q in ((e[0], e[1]), (e[1], e[2]), (e[2], e[3])):  # the board under its edge
        N = np.cross(q - p, Z)
        N /= np.linalg.norm(N)
        put([p - Z * .062 - N * .006, q - Z * .062 - N * .006, q + Z * .006 - N * .006, p + Z * .006 - N * .006], N, oak(3) * 1.6, old.K_WOOD, q - p)
    out = [beam(p + Z * .022, q + Z * .022, .050, .030, lead(), 1.0) for p, q in ((e[1], e[5]), (e[2], e[4]))]  # lead on the hips
    out += [beam(e[5] + Z * .012 - X * .03 - Y * .012, e[4] + Z * .012 + X * .03 - Y * .012, .050, .060, lead(), 1.0)]
    out += [beam(p + Z * .026 - Y * .010, q + Z * .026 - Y * .010, .030, .050, lead(.06), 1.0) for p, q in ((e[0], e[5]), (e[3], e[4]))]  # and along the wall
    for s in out:
        s.kind = 0
    old.solids(out)


# ---- the overhang ------------------------------------------------------------------------------------------------------------------
LOW, HIGH, FACE = 2.30, 2.47, .095  # the beam under the upper wall: its foot and top, how far it stands out from that wall's plaster
JOIST = .105


def jetty(x0=-.5, x1=.5):
    tone()
    s = [KS.box(((x0 + x1) / 2, -(FACE - .02) / 2, (LOW + HIGH) / 2), (x1 - x0, FACE + .02, HIGH - LOW), oak(1, .06), old.K_WOOD, 1.0, bev=.014)]
    s += [KS.box(((x0 + x1) / 2, -(FACE + .005) / 2, HIGH + .018), (x1 - x0, FACE + .035, .036), oak(2, -.06), old.K_WOOD, 2.0, bev=.010)]
    old.solids(s, want=lambda s_, n: abs(n[0]) < .5 and n[1] < .5)
    s = [KS.box((x + (hsh(i, 3) - .5) * .03, .10, LOW - JOIST / 2), (.105, .34 + .02 * hsh(i, 9), JOIST), oak(i + 4, .10), old.K_WOOD, i + .3, bev=.012) for i, x in enumerate((-.33, 0, .33))]
    old.solids(s, want=lambda s_, n: n[2] < .9 and n[1] < .5)


CARVED = ((.02, .0, .50), (.13, .10, .86), (.22, .30, 1.0), (.30, .47, .92), (.42, .60, .66), (.43, .66, .66), (.52, .72, 1.02), (.74, .88, 1.06), (1.0, 1.0, 1.0))  # out, up and how wide the console is: two swells with a neck between


def knee(U, N, deep, foot, tip, wide, nose=.10, flare=1.0, k=.10):
    """A carved console of oak in the upright plane of N; U is its side: it grows out of the post and swells in two steps up to the joists it carries.
    flare: how much wider it is at its tip."""
    rgb = oak(7, k)
    P = lambda s, q: U * s + N * q[0] + Z * q[1]
    low = [(deep * d, foot + (tip - nose - foot) * h) for d, h, _ in CARVED]
    half = [wide / 2 * w * (1 + (flare - 1) * d ** 1.3) for d, _, w in CARVED]
    for i in range(len(low) - 1):
        along = N * (low[i + 1][0] - low[i][0]) + Z * (low[i + 1][1] - low[i][1])
        along = along / np.linalg.norm(along)
        nor = N * along[2] - Z * (along @ N)
        put([P(-half[i], low[i]), P(half[i], low[i]), P(half[i + 1], low[i + 1]), P(-half[i + 1], low[i + 1])], nor, rgb * (1.75, 1.6, 1.5, 1.15, .8, .9, 1.7, 1.5)[i], old.K_WOOD, along)
        for s in (-1, 1):
            put([P(s * half[i], (0, low[i][1])), P(s * half[i], low[i]), P(s * half[i + 1], low[i + 1]), P(s * half[i + 1], (0, low[i + 1][1]))], U * s, rgb, old.K_WOOD, along)
    h = half[-1]
    put([P(-h, low[-1]), P(h, low[-1]), P(h, (deep, tip)), P(-h, (deep, tip))], N, rgb * 1.35, old.K_WOOD, U)
    for s in (-1, 1):
        put([P(s * h, (0, tip - nose)), P(s * h, (deep, tip - nose)), P(s * h, (deep, tip)), P(s * h, (0, tip))], U * s, rgb, old.K_WOOD, N)


def bracket():
    tone()
    arm_at(-Y * .050, lambda: knee(X, -Y, OUT + .040 - .050, 1.08, LOW - .012, .150))


def jetty_corner(armed=True):
    """The block at (OUT, OUT) and the arm that runs to it from the corner post; its place is the corner of the ground floor."""
    tone()
    r = FACE + .012
    c = np.array((OUT, -OUT, 0))
    old.solids([KS.box(c + Z * (LOW + HIGH + .03 - .02) / 2, (2 * r, 2 * r, HIGH - LOW + .05), oak(5, .04), old.K_WOOD, .5, bev=.016)])
    if not armed:
        return
    N = np.array((1, -1, 0)) / math.sqrt(2)
    U = np.array((1, 1, 0)) / math.sqrt(2)
    n0 = N * .062
    arm_at(n0, lambda: knee(U, N, OUT * math.sqrt(2) + .115 - .062, .98, LOW - .010, .150, .11, 1.45))


def arm_at(o, make):
    OP.shifted(make, (o[0], o[2], -o[1]))


# ---- the outside chimney -----------------------------------------------------------------------------------------------------------
FOOT, BREAST, STACK, BACK_ = (.60, .84), (.56, .80), (.325, .76), .33  # half its width, how far out; the stack's back lies behind the wall of the ground floor


def chimney():
    """Outwards from the wall: the foot .84 (the kerb lies at .9), the stack .76, before the barge boards of a roof that stands on the overhang (.73).
    Field stone up to the first floor, where it draws in three times, each time under a course of sloping cap stones; bricks from there to the pots."""
    tone()
    ashlar(FOOT, 0, .30, 1, .42, 11.0)
    weathering((FOOT[0] - .030, FOOT[1] - .030), BREAST, .30, .012, .034, .40, 12.0)
    steps = [(.560, .800), (.480, .786), (.400, .772), STACK]
    z = 1.70
    ashlar(BREAST, .34, z, 6, .40, 14.0)
    for i in range(3):
        weathering(steps[i], steps[i + 1], z, .062, .150, .34, 20.0 + i)
        z += .205
        if i < 2:
            ashlar(steps[i + 1], z - .02, z + .115, 1, .36, 30.0 + i)
            z += .115
    top = 7.26
    low = top - .20 - BH * round((top - .20 - z + .01) / BH)
    neck = top - .20 - BH * 7
    bricks(STACK, BACK_, low, neck, 21.0, top)
    first = round((neck - low) / BH)
    bricks(STACK, BACK_, neck, neck + BH, 22.0, top, .020, first)  # one course stands out under the head
    bricks(STACK, BACK_, neck + BH, top - .20, 23.0, top, 0.0, first + 1)
    # its head: two courses that stand out, a stone, two pots
    for i, o in enumerate((.022, .044)):
        bricks(STACK, BACK_, top - .20 + BH * i, top - .20 + BH * (i + 1), 31.0 + i, top, o, first + 7 + i)
    cy, d = -(STACK[1] + BACK_) / 2, STACK[1] - BACK_
    old.solids([KS.box((0, cy, top - .003), (2 * STACK[0] + .16, d + .16, .075), W.srgb_lin('#a29c90'), old.K_STONE, 4.0, bev=.014)])
    pots(cy, top + .034)


def pots(cy, z):
    clay = '#a65a3a'
    for i, x in enumerate((-.135, .135)):
        high, n = (.31, .25)[i], 8
        ring = lambda r, h: [np.array((x + r * math.cos(math.tau * (j + .5) / n), cy + r * math.sin(math.tau * (j + .5) / n), z + h)) for j in range(n)]
        rings = [ring(.098, 0), ring(.076, high * .75), ring(.098, high * .80), ring(.098, high)]
        for k, (lo, hi) in enumerate(zip(rings, rings[1:])):
            for j in range(n):
                q = (j + 1) % n
                put([lo[j], lo[q], hi[q], hi[j]], (lo[j] + lo[q]) / 2 - (x, cy, 0) - Z * ((lo[j][2])), W.srgb_lin(clay, .06 * (k == 2) + .05 * i))
        put(ring(.098, high), Z, W.srgb_lin(clay, .1))
        put(ring(.066, high + .003), Z, W.srgb_lin('#161210'))


# ---- rafter ends ------------------------------------------------------------------------------------------------------------------
def rafters(at=(-.335, 0, .335)):
    """Under the board of an eave cell: heights over the eave line (up 2.41 in the row, as the roofs), z = 0 the plaster of the wall."""
    tone()
    side = [(.16, .015), (.16, -.095), (.42, -.215), (.515, -.225), (.525, -.205), (.525, -.10)]  # (out, up): cut upright, its foot a little rounded
    for i, x in enumerate(at):
        old.solids([KS.Solid((x, 0, 0), np.stack([-Y, Z, np.cross(-Y, Z)]), side, .041, oak(i + 11, .20), old.K_WOOD, i * .3, bev=.0)], want=lambda s_, n: n[2] < .6)


# ---- the door and its steps ---------------------------------------------------------------------------------------------------------
def door():
    """The kit's own door and frame; for its block of four cubes two worn steps with a nosing, and a landing of flags as wide as the cell."""
    D = OP._doors()
    real = D.slab
    D.slab = lambda poly, z0, z1, *a, **k: None if z0 == .002 and z1 > .15 else real(poly, z0, z1, *a, **k)
    try:
        OP.make('walls4_timber', 'wall_door_closed_L', 'timber', 0)
    finally:
        D.slab = real
    tone()
    grey = lambda k: W.srgb_lin('#a59c8c', k)
    high = D.SILL
    for (wide, deep, z0, z1, cuts, seed) in ((.98, .545, 0, high * .52, (-.16, .19), 3.0), (.86, .275, high * .5, high + .002, (.07,), 5.0)):
        cut = [-wide / 2, *cuts, wide / 2]
        bed = W.srgb_lin(MORTAR) * OP.JOINT * .5
        put([(cut[0] + .02, -deep + .034, z1 - .024), (cut[-1] - .02, -deep + .034, z1 - .024), (cut[-1] - .02, 0, z1 - .024), (cut[0] + .02, 0, z1 - .024)], Z, bed, old.K_STONE, X)  # (nothing grows through the joints)
        put([(cut[0] + .02, -deep + .034, z0), (cut[-1] - .02, -deep + .034, z0), (cut[-1] - .02, -deep + .034, z1 - .024), (cut[0] + .02, -deep + .034, z1 - .024)], -Y, bed, old.K_STONE, X)
        for i, (a, b) in enumerate(zip(cut, cut[1:])):
            step(a, b, deep, z0, z1, grey((hsh(i, seed) - .5) * .24), i == 0, i == len(cut) - 2, wide / 2)
    # the landing: a bed that no blade of grass comes through, six flags on it
    x, far, z = .49, .855, .060
    put([(-x, -far, z - .020), (x, -far, z - .020), (x, -.50, z - .020), (-x, -.50, z - .020)], Z, W.srgb_lin(MORTAR) * OP.JOINT * .5, old.K_STONE, X)
    for r, (a, b, cuts) in enumerate(((-far, -.695, (-.20, .14)), (-.695, -.50, (-.03, .29)))):
        cut = [-x, *cuts, x]
        for i, (s, e) in enumerate(zip(cut, cut[1:])):
            t = (hsh(r, i, 4) - .5) * .008
            old.solids([KS.box(((s + e) / 2, (a + b) / 2, (z + t) / 2), (e - s - .010, b - a - .010, z + t), grey(-.10 + (hsh(r, i, 7) - .5) * .22), old.K_STONE, r * 3 + i, bev=.010)], want=lambda s_, n: n[2] > -.1 and n[1] < .5)


def step(a, b, deep, z0, z1, rgb, left, right, half):
    """One stone of a step: its riser set back under a rounded nosing, its tread hollowed by feet towards the middle of the door."""
    nose, j = .026, .003
    a, b = a + j * (not left), b - j * (not right)
    dip = lambda x: -.014 * max(0, 1 - (x / (half * .75)) ** 2)
    xs = sorted({a, b} | {x for x in (-.22, 0.0, .22) if a + .05 < x < b - .05})
    y = -deep
    for p, q in zip(xs, xs[1:]):
        h = lambda x, v: z1 + dip(x) + v
        put([(p, y + nose, z0), (q, y + nose, z0), (q, y + nose, h(q, -.058)), (p, y + nose, h(p, -.058))], -Y, lit(rgb, .92), old.K_STONE, X)
        put([(p, y, h(p, -.050)), (q, y, h(q, -.050)), (q, y, h(q, -.018)), (p, y, h(p, -.018))], -Y, rgb, old.K_STONE, X)
        put([(p, y, h(p, -.018)), (q, y, h(q, -.018)), (q, y + .020, h(q, 0)), (p, y + .020, h(p, 0))], -Y + Z, lit(rgb, 1.35), old.K_STONE, X)
        put([(p, y + .020, h(p, 0)), (q, y + .020, h(q, 0)), (q, .0, h(q, .004)), (p, .0, h(p, .004))], Z, lit(rgb, 1.08), old.K_STONE, X)
    for on, x, way in ((left, a, -1), (right, b, 1)):
        if on:
            put([(x, .03, z0), (x, y + nose, z0), (x, y + nose, z1 - .054), (x, y, z1 - .050), (x, y, z1 - .018), (x, y + .020, z1), (x, .03, z1)], X * way, lit(rgb, .95), old.K_STONE, Y)


def pad():
    """The stone that a post of the porch stands on: round the small one of the kit's own post."""
    tone()
    old.solids([KS.box((0, -.482, .050), (.270, .270, .100), W.srgb_lin('#a59c8c', -.08), old.K_STONE, 1.0, bev=.016), KS.box((0, -.482, .120), (.200, .200, .050), W.srgb_lin('#a59c8c', .06), old.K_STONE, 2.0, bev=.014)])


# ---- the roof -----------------------------------------------------------------------------------------------------------------------
UP = 2.41  # heights of these are over the eave line, as for all roofs


def gable_window():
    """An attic window from the kit's dormer, between two rails of a gable; z = 0 the plaster, h over the eave line."""
    D = OP._doors()
    OP.shifted(lambda: D.pane(D.Set('faces'), .44, .40, 2, 2, True, .035, .030), (0, 1.24, .046))  # (as the kit's dormer, but its panes lie before the plaster)
    tone()
    for s in (-1, 1):  # short studs carry its sill
        old.solids([KS.box((s * .20, -.026, 1.10), (.070, .050, .14), oak(3 + s, .02), old.K_WOOD, s * .3, bev=.0)])


def brace(way):
    """A curved brace in a bay of the upper wall, from the sill beside one post up to the rail at the other. way: 1 rises to the right."""
    def make():
        tone()
        rgb, n, w, t = oak(4, .04), 5, .052, .046
        pts = [(-.44 + .88 * f, 0.13 + .86 * math.sin(math.pi / 2 * f) ** .9) for f in (i / n for i in range(n + 1))]
        pts = [np.array((way * x, z)) for x, z in pts]
        e = []
        for i, p in enumerate(pts):
            d = pts[min(i + 1, n)] - pts[max(i - 1, 0)]
            d = d / np.linalg.norm(d)
            m = np.array((-d[1], d[0])) * (1 if d[0] > 0 else -1)
            e.append((p + m * w, p - m * w))
        V = lambda q, y: np.array((q[0], -y, q[1]))
        for (a, b), (c, d) in zip(e, e[1:]):
            along = V(c, 0) - V(a, 0)
            along = along / np.linalg.norm(along)
            put([V(b, t), V(d, t), V(c, t), V(a, t)], -Y, rgb, old.K_WOOD, along)
            put([V(a, t), V(c, t), V(c, 0), V(a, 0)], np.cross(along, Y) * np.sign(np.cross(along, Y)[2]), lit(rgb, 1.3), old.K_WOOD, along)
            put([V(b, t), V(d, t), V(d, 0), V(b, 0)], -np.cross(along, Y) * np.sign(np.cross(along, Y)[2]), lit(rgb, .7), old.K_WOOD, along)
    return make


NAMES = {'bay': bay, 'jetty': jetty, 'bracket': bracket, 'chimney': chimney, 'rafters': rafters, 'rafters_in': lambda: rafters((0, .335)), 'pad': pad, 'brace_a': brace(1), 'brace_b': brace(-1),
         'wall_door': door, 'gable_window': gable_window}
UPPER = ('jetty', 'bracket', 'chimney', 'brace_a', 'brace_b')  # goes with the upper floor when the house opens (a chimney as a whole: its stack would stand before the rooms upstairs)
FIRST = ('wall_door', 'gable_window')  # (made for a south wall alone at first: that model has no _l)


def seen(part, turn):
    """As log_house.cull, and without what the camera sees exactly from its edge."""
    LH.cull(part, (turn,))
    eye = np.array(((.612, .5, .612), (-.612, .5, .612))[turn])
    V, k, keep = np.concatenate([np.asarray(v, float).reshape(-1, 3) for v in part.v]), 0, []
    for j, f in enumerate(part.f):
        p = V[f]
        n = sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(f) - 1))
        if n @ eye > .012 * max(np.linalg.norm(n), 1e-12):
            keep.append((f, part.m[j], part.s[j], part.uv[k:k + len(f)]))
        k += len(f)
    part.f[:], part.m[:], part.s[:] = ([q[i] for q in keep] for i in range(3))
    part.uv[:] = [u for q in keep for u in q[3]]


def dress(pieces, high, kit):
    """Adds the models and their rows. -> their names"""
    done = {}

    def piece(name, make, turn):
        def both():
            make()
            seen(PARTS[core._now[-1]], turn)
        pieces[name] = both
        high.add(name)
        done[name] = name
    for i, make in NAMES.items():
        for turn, s in enumerate('LR'):
            n = 'shape_timber_' + i + ('' if i in FIRST and s == 'L' else '_' + s.lower())
            piece(n, make, turn)
            on_roof = i.startswith('rafters') or i == 'gable_window'
            kit['shapes4_timber/%s_%s' % (i, s)] = {'mesh': n, 'part': 'roof' if on_roof else 'up_front' if i in UPPER else 'front_wall', 'turn': 'wall', **({'up': UP} if i == 'gable_window' else {})}
    for i, armed in (('jetty_corner', True), ('jetty_end', False)):
        piece('shape_timber_' + i, lambda armed=armed: jetty_corner(armed), 0)
        kit['shapes4_timber/' + i] = {'mesh': 'shape_timber_' + i, 'part': 'up_front', 'turn': 0}
    return done
