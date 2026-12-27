"""The sandstone houses: dressed blocks in level courses, long stones at the corners, stone frames round the openings, a moulded band between the
storeys, clay tiles that lie over each other down the slope. Every block and tile is a shape of its own; their surfaces are sculpted for them
(sculpt/sand_faces.py -> kit_sand_*.png, which has its joints where the blocks lie). Called by old_pieces.py; the old scripts still say how large
each piece is and where its openings are. Old axes: x east, y north, z up. A wall's own axes: along it, out of it (from its middle), up."""
import math, os, sys
import numpy as np
import old_kit as old
import log_house as LH
from setkit.core import M, PANE, glow, material
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sculpt'))
import sand_faces as SF

W = old.wall3d
hsh = old.kit4_solid.hsh
VAR = LH.VAR  # which of its variants a piece is: the cell of the sheet that it shows
X, Y, Z = np.eye(3)
SLOT = {'roof': 37, 'trim': 38, 'wall': 42}  # (kit_house.gd: 37, 38 run on along a wall, 42 is the third picture and stays where the model puts it)
STOREY, LONG, TOP, PL = SF.STOREY, SF.LONG, W.TOP, W.PL
FACE = W.STYLES['sandstone']['T'] / 2  # from the middle of a wall to its blocks
BEVEL, DEEP = .013, .020  # the worn edges of a block, and how deep its joints are
G = LH.G


def own(slot, f=1.0, shade=.40):
    t = tuple(float(v) for v in np.round(np.clip(np.ones(3) * f, 0, 1) * 100) / 100)
    m = material('sand_%s_%02x%02x%02x_%d' % (slot, *(int(v * 100) for v in t), round(shade * 100)), SLOT[slot], t)
    m['shade'] = shade
    return m


emit = LH.emit


def strip_uv(name, U, V, du=0.0, dv=0.0):
    """Where a point lies in a strip of the sheet of trim; wrapped so that no face runs over its border."""
    a, h = SF.TRIM[name]
    return lambda p: ((p @ U + du) / LONG, (a + .02 + np.clip(p @ V + dv, 0, h - .04)) / 2)


class Blocks:
    """A wall of dressed stone, kept as numbers until a piece asks for its part of it."""
    def __init__(self, wf, length, z0, z1, holes, ends):
        self.wf, self.length, self.z0, self.z1, self.holes, self.ends = wf, length, z0, z1, holes, ends


def courses(z0, z1):
    """[(its number in the sheet, from, to, which storey)] between two heights. The first storey starts on the footing."""
    out = []
    for n in range(-8, 40):
        k, s = n % len(SF.COURSES), n // len(SF.COURSES)
        a = PL + s * STOREY + SF.JOINTS[k]
        b = a + SF.COURSES[k]
        if b > z0 + .01 and a < z1 - .01:
            out.append((k, a, b, s))
    return out


def draw(w, own_, at, up, below=()):
    """The blocks of one cell. Each is a face with worn edges above and beside it (the camera looks from above) before the mortar; what an opening or a roof takes away is cut off."""
    U, N = w.wf.U, w.wf.N
    k_ = int(np.argmax(np.abs(U)))
    c = np.array((*at, 0.0)) @ np.abs(U) * U[k_]  # the middle of the cell, along the wall
    base = w.wf.A - U * (w.wf.A @ U)
    org = w.wf.A @ U
    lo, hi = c - .5, c + .5
    if own_:  # (the last column of a gable runs on over the corner of the house)
        lo, hi = sorted((own_[2 * k_] * U[k_], own_[2 * k_ + 1] * U[k_]))
        lo, hi = max(lo, org - max(w.ends[0], 0)), min(hi, org + w.length + max(w.ends[1], 0))
    holes = [(org + q[0], org + q[1], q[2], q[3]) for q in w.holes]
    planes = (old.rect(own_) if own_ else []) + [(a, b, -1, c_) for a, b, c_ in below]
    P = lambda x, d, z: base + U * x + N * d + Z * z
    m, dark = own('wall', 1.0, .55), own('trim', .62, .6)
    out, bed = [], strip_uv('mortar', U, Z)
    z0, z1 = w.z0, w.z1
    # the mortar behind them
    cells = [(lo, hi, z0, z1)]
    for h in holes:
        cells = [q for r in cells for q in W.rsub(r, h)]
    for a, b, p, q in cells:
        out.append(([P(a, FACE - DEEP, p), P(b, FACE - DEEP, p), P(b, FACE - DEEP, q), P(a, FACE - DEEP, q)], dark, N, bed))
    for k, za, zb, s in courses(z0, z1):
        turn = (VAR[0] + 2 * s) % 4 - (c - .5)  # (each storey starts elsewhere in the sheet)
        cuts = sorted(q + e - turn for q in SF.CUTS[k] for e in (-LONG, 0, LONG))
        for a, b in zip(cuts, cuts[1:]):
            if b < lo + 1e-3 or a > hi - 1e-3:
                continue
            i = round((a + turn) * 100) % 400
            j, e = SF.JOINT, BEVEL
            out_ = FACE + (hsh(i, k, 3) - .5) * .013
            lx, lz = (hsh(i, k, 5) - .5) * .012, (hsh(i, k, 6) - .5) * .010
            mx, mz = (a + b) / 2, (za + zb) / 2
            d = lambda x, z: out_ + lx * (x - mx) / (b - a) + lz * (z - mz) / (zb - za)
            pieces = [(max(a + j, lo), min(b - j, hi), za + j, zb - j)]
            for h in holes:
                pieces = [q for r in pieces for q in W.rsub(r, h)]
            for x0, x1, p, q in pieces:
                if x1 - x0 < .012 or q - p < .012:
                    continue
                l, r_, g, t = (e if abs(x0 - a - j) < 1e-6 else 0), (e if abs(x1 - b + j) < 1e-6 else 0), 0, (e if abs(q - zb + j) < 1e-6 else 0)
                uv = lambda x, z: ((x + turn) / LONG, (z - PL) / STOREY - s)
                f = lambda x, z: (P(x, d(x, z), z), uv(x, z))
                low = lambda x, z: (P(x, FACE - DEEP, z), uv(x, z))
                A, B, C, D = (x0 + l, p + g), (x1 - r_, p + g), (x1 - r_, q - t), (x0 + l, q - t)
                a_, b_, c_, d_ = (x0, p), (x1, p), (x1, q), (x0, q)
                quad = lambda vs, n: out.append(([v[0] for v in vs], m, n, [v[1] for v in vs]))
                quad((f(*A), f(*B), f(*C), f(*D)), N)
                if t:
                    quad((f(*D), f(*C), low(*c_), low(*d_)), N + Z)
                if l:
                    quad((f(*A), f(*D), low(*d_), low(*a_)), N - U)
                if r_:
                    quad((f(*B), f(*C), low(*c_), low(*b_)), N + U)
    emit(out, planes + [(0, 0, 1, -z0), (0, 0, -1, z1)], at, up)
    if len(below) > 1:  # the middle of a gable, if it is high enough
        mid = base + U * c
        top = [a * mid[0] + b * mid[1] + c_ for a, b, c_ in below]
        inside = all(a * mid[0] + b * mid[1] + e_ > -.02 for a, b, _, e_ in (old.rect(own_) if own_ else []))
        if inside and max(top) - min(top) < .3 and min(top) - z0 > 1.75:
            oculus(U, N, mid, min(top) - 1.0, up, at)


def body(wf, st, length, z0, z1, holes, ends, part, seed, rubble=False):
    part.solids.append(Blocks(wf, length, z0, z1, holes, ends))


_ashlar = W.body_ashlar
W.body_ashlar = lambda wf, st, *a, **k: (body if st is W.STYLES['sandstone'] else _ashlar)(wf, st, *a, **k)


# ---- dressed stones that stand by themselves -----------------------------------------------------------------------------------------
def stone(c, A, B, N, a, b, t, dice=0.0, f=1.0, e=.012, sides='tbse', strip='plain', planes=(), at=(0, 0), up=0.0, taper=0.0, shade=.45):
    """A squared stone with worn edges: c its middle, A along, B up, N out; half its length, height and thickness. taper: how much wider it is
    above than below (a stone of an arch)."""
    c, A, B, N = (np.asarray(v, float) for v in (c, A, B, N))
    P = lambda s, q, h: c + A * s * (1 + taper * q / b) + B * q + N * h
    a0, high = SF.TRIM[strip]
    u0, v0 = dice * 7.31 % 1 * LONG, a0 + .03 + (dice * 3.77 % 1) * max(high - 2 * b - .08, 0)
    uv = lambda s, q: ((u0 + s) / LONG, (v0 + min(q + b, high - .05)) / 2)
    m, top, dark = own('trim', f, shade), own('trim', np.minimum(np.asarray(f) * 1.10, 1), shade), own('trim', np.asarray(f) * .86, shade)
    e = min(e, a * .5, b * .5, t)
    faces = [([P(-a + e, -b + e, t), P(a - e, -b + e, t), P(a - e, b - e, t), P(-a + e, b - e, t)], m, N, [uv(-a + e, -b + e), uv(a - e, -b + e), uv(a - e, b - e), uv(-a + e, b - e)])]
    for on, sg in (('t' in sides, 1), ('b' in sides, -1)):
        if on:
            mm = top if sg > 0 else dark
            faces.append(([P(-a + e, sg * (b - e), t), P(a - e, sg * (b - e), t), P(a, sg * b, t - e), P(-a, sg * b, t - e)], mm, N + B * sg, [uv(-a + e, sg * (b - e)), uv(a - e, sg * (b - e)), uv(a, sg * b), uv(-a, sg * b)]))
            faces.append(([P(-a, sg * b, t - e), P(a, sg * b, t - e), P(a, sg * b, -t), P(-a, sg * b, -t)], mm, B * sg, [uv(-a, 0), uv(a, 0), uv(a, min(2 * t, high / 2)), uv(-a, min(2 * t, high / 2))]))
    for on, sg in (('s' in sides, -1), ('e' in sides, 1)):
        if on:
            faces.append(([P(sg * (a - e), -b + e, t), P(sg * (a - e), b - e, t), P(sg * a, b, t - e), P(sg * a, -b, t - e)], m, N + A * sg, [uv(sg * (a - e), -b + e), uv(sg * (a - e), b - e), uv(sg * a, b), uv(sg * a, -b)]))
            faces.append(([P(sg * a, -b, t - e), P(sg * a, b, t - e), P(sg * a, b, -t), P(sg * a, -b, -t)], dark, A * sg, [uv(0, -b), uv(0, b), uv(2 * t, b), uv(2 * t, -b)]))
    emit(faces, planes, at, up)


def block(x0, x1, y0, y1, z0, z1, dice=0.0, f=1.0, e=.014, at=(0, 0), up=0.0):
    """A stone in plan: only the sides that the camera sees (south, east) and its upper edges."""
    c = np.array(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    a, b, h = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    P = lambda x, y, z: c + np.array((x, y, z))
    a0, high = SF.TRIM['plain']
    u0, v0 = dice * 7.31 % 1 * LONG, a0 + .03 + (dice * 3.77 % 1) * max(high - 2 * h - .10, 0)
    s = lambda t, z: ((u0 + t) / LONG, (v0 + z + h) / 2)
    m, top, dark = own('trim', f, .45), own('trim', np.minimum(np.asarray(f) * 1.10, 1), .45), own('trim', np.asarray(f) * .8, .45)
    q, r = -b, a
    F = [([P(-a + e, q, -h + e), P(a - e, q, -h + e), P(a - e, q, h - e), P(-a + e, q, h - e)], m, -Y, [s(-a + e, -h + e), s(a - e, -h + e), s(a - e, h - e), s(-a + e, h - e)]),
         ([P(r, -b + e, -h + e), P(r, b - e, -h + e), P(r, b - e, h - e), P(r, -b + e, h - e)], m, X, [s(a + e, -h + e), s(a + 2 * b - e, -h + e), s(a + 2 * b - e, h - e), s(a + e, h - e)]),
         ([P(a - e, q, -h + e), P(r, -b + e, -h + e), P(r, -b + e, h - e), P(a - e, q, h - e)], m, X - Y, [s(a - e, -h + e), s(a + e, -h + e), s(a + e, h - e), s(a - e, h - e)]),
         ([P(-a + e, q, h - e), P(a - e, q, h - e), P(a - e, q + e, h), P(-a + e, q + e, h)], top, Z - Y, [s(-a + e, h - e), s(a - e, h - e), s(a - e, h), s(-a + e, h)]),
         ([P(r, -b + e, h - e), P(r, b - e, h - e), P(r - e, b - e, h), P(r - e, -b + e, h)], top, Z + X, [s(a + e, h - e), s(a + 2 * b, h - e), s(a + 2 * b, h), s(a + e, h)]),
         ([P(a - e, q, h - e), P(r, -b + e, h - e), P(a - e, q + e, h)], top, Z + X - Y, [s(a - e, h - e), s(a + e, h - e), s(a, h)]),
         ([P(-a + e, q + e, h), P(a - e, q + e, h), P(a - e, b - e, h), P(-a + e, b - e, h)], top, Z, [s(-a + e, -h + .02), s(a - e, -h + .02), s(a - e, min(h, -h + 2 * b)), s(-a + e, min(h, -h + 2 * b))]),
         ([P(-a + e, q, -h + e), P(a - e, q, -h + e), P(a - e, q + e, -h), P(-a + e, q + e, -h)], dark, -Y - Z, [s(-a + e, -h + e), s(a - e, -h + e), s(a - e, -h), s(-a + e, -h)]),
         ([P(r, -b + e, -h + e), P(r, b - e, -h + e), P(r - e, b - e, -h), P(r - e, -b + e, -h)], dark, X - Z, [s(a + e, -h + e), s(a + 2 * b, -h + e), s(a + 2 * b, -h), s(a + e, -h)]),
         ([P(-a, q + e, -h + e), P(-a + e, q, -h + e), P(-a + e, q, h - e), P(-a, q + e, h - e)], m, -X - Y, [s(-a, -h + e), s(-a + e, -h + e), s(-a + e, h - e), s(-a, h - e)]),
         ([P(r, b - e, -h + e), P(r - e, b, -h + e), P(r - e, b, h - e), P(r, b - e, h - e)], m, X + Y, [s(a + 2 * b - e, -h + e), s(a + 2 * b, -h + e), s(a + 2 * b, h - e), s(a + 2 * b - e, h - e)])]
    emit(F, (), at, up)


# ---- mouldings: an outline (how far out, how high) drawn along a wall -----------------------------------------------------------------------
BAND = [(0, -.085), (.022, -.080), (.030, -.045), (.058, -.020), (.066, -.008), (.066, .052), (.056, .066), (0, .088)]  # round the foot of an upper floor
WATER = [(.055, .345), (.082, .352), (.090, .368), (.090, .408), (.076, .424), (0, .500)]  # over the footing: it throws the rain off


def run(outline, x0, x1, U, N, lift=0.0, ends=(0, 0), f=1.0, at=(0, 0), up=0.0, base=(0, 0, 0)):
    """ends: 1 where it turns a corner (it reaches as far past its end as it stands out)."""
    base = np.asarray(base, float)
    P = lambda x, d, z: base + U * x + N * (FACE + d) + Z * (z + lift)
    faces, along = [], 0.0
    for (d0, h0), (d1, h1) in zip(outline, outline[1:]):
        n = N * (h1 - h0) - Z * (d1 - d0)
        n = n if h1 > h0 or d1 < d0 else N - Z
        q = [(x0 - ends[0] * (d0 + 0), d0, h0), (x1 + ends[1] * (d0 + 0), d0, h0), (x1 + ends[1] * d1, d1, h1), (x0 - ends[0] * d1, d1, h1)]
        L = math.hypot(d1 - d0, h1 - h0)
        k = f * (1.0 if n[2] > -.01 else .82)
        uv = [((x + .5) / LONG, (.40 + along + t) / 2) for (x, _, _), t in zip(q, (0, 0, L, L))]
        faces.append(([P(*v) for v in q], own('trim', k, .45), n, uv))
        along += L
    emit(faces, (), at, up)


DULL = (.86, .86, .86)


def band():
    run(BAND, -.5, .5, X, -Y, TOP, up=-TOP)


def plinth(var, gap=None):
    """Great blocks under a moulded ledge. gap: where a door stands."""
    cut = (-.5, (-.06, .13, -.17, .05)[var % 4], .5)
    parts = list(zip(cut, cut[1:])) if gap is None else [(-.5, gap[0]), (gap[1], .5)]
    for i, (a, b) in enumerate(parts):
        j = .007
        stone(((a + b) / 2, -(FACE - .035), .180), X, Z, -Y, (b - a) / 2 - j, .170, .090 + .010 * (hsh(var, i, 3) - .5), hsh(var, i, 1), np.array(DULL) * (.86 + .14 * hsh(var, i, 2)), .028, 'tse')
    m, y = own('trim', .55, .6), -(FACE + .022)
    for a, b in parts if gap else ((-.5, .5),):
        emit([([np.array(p) for p in ((a, y, 0), (b, y, 0), (b, y, .36), (a, y, .36))], m, -Y, strip_uv('mortar', X, Z))])
        run(WATER, a, b, X, -Y, f=.98)


IRON = M.iron.tinted(.30, .29, .30).pick()
INSET = W.STYLES['timber']['T'] / 2 - .012  # the kit's corners stand on the plaster line of its timber houses, this far before the middle of a wall
R0 = FACE - INSET


def plinth_corner():
    r = R0 + .066
    for z0, z1, d in ((.004, .176, .2), (.184, .350, .7)):
        block(-r, r, -r, r, z0, z1, d, np.array(DULL) * .97, .026)
    for U, N in ((X, -Y), (Y, X)):
        run(WATER, -R0, R0, U, N, ends=(1, 1), f=.98, base=-N * INSET)


LONG_, SHORT_ = .43, .25


def corner(floor, which):
    """Long and short stones in turn, a little before the walls. which: '' both walls are in sight, _sw only the southern one, _ne only the eastern one."""
    z0, z1, up = (PL, TOP, 0) if not floor else (TOP, TOP + STOREY, -TOP)
    r = R0 + .042
    for k, a, b, s in courses(z0, z1):
        g = (k + s) % 2
        l, m = (LONG_, SHORT_)[::1 if g else -1]
        l, m = l + .05 * (hsh(k, s, 2) - .5), m + .04 * (hsh(k, s, 4) - .5)
        x0, x1, y0, y1 = {'': (-l, r, -r, m), '_sw': (-r, l, -r, r), '_ne': (-r, r, -l, r)}[which]
        if a < PL + .03 and not floor:
            a = PL - .03
        block(x0, x1, y0, y1, a + .006, b - .006, hsh(k, s, floor, 7), .94 + .06 * hsh(k, s, 5), .022, up=up)
    if floor:
        for U, N in ((X, -Y), (Y, X)):
            grown = [(d + .034 if d else 0, h) for d, h in BAND]
            run(grown, -R0, R0, U, N, TOP, (1, 1), up=up, base=-N * INSET)


# ---- openings ---------------------------------------------------------------------------------------------------------------------------
def surround(w, h, z, up_, sill=True, hood=True, dice=0.0, foot=0.0):
    """The frame of an opening: jambs of long and short stones, a flat arch with its keystone, a sill on two consoles, a ledge over all.
    z: where the wall's blocks end; up_: how high the opening begins. (the game's axes: x, up, out)"""
    A, B, N = X, Z, -Y
    at = lambda x, y, o: np.array((x, -(z + o), y + up_))
    a, wide = w / 2, .100
    n = 4 if h < 1.2 else 6
    for s in (-1, 1):
        for i in range(n):
            y0, y1 = foot + (h - foot) * i / n, foot + (h - foot) * (i + 1) / n
            b = wide + (.060 if i % 2 else 0) + .012 * (hsh(i, s, dice) - .5)
            stone(at(s * (a + b / 2), (y0 + y1) / 2, -.055), A, B, N, b / 2, (y1 - y0) / 2 - .003, .090, hsh(i, s + 3, dice, 1), .94 + .06 * hsh(i, s, 2), .014, 't' + 'se'[s > 0] + 'se'[s < 0])
    high, five = .150 if h < 1.7 else .115, 5
    for i in range(five):  # the stones of the flat arch lean to the middle one
        t0, t1 = (i / five - .5) * 2, ((i + 1) / five - .5) * 2
        reach, lean = a + .075, .040
        key = i == five // 2
        x0, x1 = t0 * reach, t1 * reach
        y0, y1 = h, h + high + (.045 if key else 0)
        o = .056 if key else .034
        c0, c1 = x0 + t0 * lean, x1 + t1 * lean
        q = [(x0 + .003, y0 - (.010 if key else 0)), (x1 - .003, y0 - (.010 if key else 0)), (c1 - .003, y1), (c0 + .003, y1)]
        prism(q, z - .05, z + o, up_, hsh(i, 9, dice), 1.0 if key else .95 + .04 * hsh(i, 5, dice))
    if hood:
        for (hh, d, e) in ((.022, .070, .012), (.024, .100, .036)):
            stone(at(0, h + high + e + .004, d / 2 - .02), A, B, N, a + .145 + d * .6 - .02, hh / 2 + .002, d / 2 + .02, .3 + d, 1.0, .008, 'tbse')
    if sill:
        stone(at(0, -.040, .010), A, B, N, a + .130, .040, .110, .4 + dice, 1.0, .012)
        for s in (-1, 1):
            stone(at(s * (a + .045), -.125, .010), A, B, N, .045, .045, .068, .6 + s * .1, .95, .012, 'bse')


def prism(q, d0, d1, up_, dice, f, e=.010, U=X, N=-Y, base=(0, 0, 0), at=(0, 0)):
    """A flat stone of any outline in the plane of a wall, between two depths (from the middle of the wall)."""
    P = lambda p, d: np.asarray(base, float) + U * p[0] + N * d + Z * (p[1] + up_)
    c = np.mean(q, 0)
    inner = [tuple(np.asarray(p) + (c - p) * min(1, e * 1.4 / max(np.linalg.norm(c - p), 1e-6)) ) for p in q]
    u0, v0 = dice * 7.3 % 1 * LONG, .1 + dice * 3.1 % 1 * .8
    uv = lambda p, k=0: ((u0 + p[0]) / LONG, (v0 + p[1] - c[1] + .1 + k) / 2)
    m = own('trim', f, .45)
    faces = [([P(p, d1) for p in inner], m, N, [uv(p) for p in inner])]
    for i in range(len(q)):
        j = (i + 1) % len(q)
        n = U * (q[i][0] + q[j][0] - 2 * c[0]) + Z * (q[i][1] + q[j][1] - 2 * c[1])
        if n[2] < -.7 * np.linalg.norm(n):  # (nobody sees it from below)
            continue
        faces.append(([P(inner[i], d1), P(inner[j], d1), P(q[j], d1 - e), P(q[i], d1 - e)], m, n + N * .1, [uv(inner[i]), uv(inner[j]), uv(q[j]), uv(q[i])]))
        faces.append(([P(q[i], d1 - e), P(q[j], d1 - e), P(q[j], d0), P(q[i], d0)], own('trim', f * .92, .45), n, [uv(q[i]), uv(q[j]), uv(q[j], .05), uv(q[i], .05)]))
    emit(faces, (), at)


def oculus(U, N, base, z, up, at=(0, 0), r=.155):
    """A round window in the peak of a gable: a ring of stones round leaded glass. z: how high its middle lies."""
    n, lead = 10, .006
    dot = lambda a, k: (math.cos(a) * k, math.sin(a) * k)
    for i in range(n):
        a, b = math.tau * (i + .015) / n, math.tau * (i + .985) / n
        prism([dot(a, r), dot(a, r + .115), dot(b, r + .115), dot(b, r)], FACE - .03, FACE + .042, z + up, hsh(i, 77), .94 + .06 * hsh(i, 78), .010, U, N, base, at)
    P = lambda p, d: np.asarray(base, float) + U * p[0] + N * (FACE + d) + Z * (z + p[1])
    faces = [([P(dot(math.tau * i / n, r + .01), .006) for i in range(n)], glow('B', level=1.0, shown=PANE), N, lambda p: (.5, .5))]
    for x in (-.052, .052):
        h = math.sqrt(r * r - x * x)
        faces.append(([P(v, .009) for v in ((x - lead, -h), (x + lead, -h), (x + lead, h), (x - lead, h))], IRON, N, lambda p: (.3, .3)))
        faces.append(([P(v, .009) for v in ((-h, x - lead), (h, x - lead), (h, x + lead), (-h, x + lead))], IRON, N, lambda p: (.3, .3)))
    emit(faces, (), at, up)


# ---- roof ----------------------------------------------------------------------------------------------------------------------------------
PANS = (.046, .020)  # how high a pan lies over the roof's plane at its lower and its upper end
RISE = .078  # how high the back of a cover stands over the pans


def tiles(r, specs, only, q, at, up, above, small=False, rim=False, capped=False):
    """Clay tiles, each laid by itself: pans side by side, covers over their joints, every course over the one below."""
    R3, n, W_ = r.R3, SF.ROWS, SF.COLUMN
    clip0 = old.rect(q) + [(-a, -b, 1, -c) for a, b, c in above]
    for si, sp in enumerate(specs):
        if si not in only:
            continue
        for _, p, poly in R3.refine(specs, si, R3.facets(sp, (q[0] - .6, q[1] + .6, q[2] - .6, q[3] + .6))):
            if math.hypot(p[0], p[1]) < 1e-6:
                continue
            k = 0 if abs(p[0]) < 1e-6 else 1  # the plan axis along the eaves
            sg = np.sign(p[1 - k])  # up the slope
            e0 = (sp['zeave'] - p[2]) / p[1 - k]
            seen = small or (sg > 0) == (k == 0)
            nor = np.array((-p[0], -p[1], 1.0)) / math.sqrt(p[0] ** 2 + p[1] ** 2 + 1)
            down = np.zeros(3)
            down[1 - k], down[2] = -sg, -abs(p[1 - k])
            down /= np.linalg.norm(down)
            A = np.eye(3)[k]
            hp = [(-a, -b, 0, -c) for a, b, c, _ in R3.poly_halfplanes(poly)]
            hang = [pl for pl in hp if abs(pl[k]) > 1e-4 or pl[1 - k] * sg < 0]  # (the lowest hang over)
            xs, ds = [v[0][k] for v in poly], [(v[0][1 - k] - e0) * sg for v in poly]
            x0, x1 = max(min(xs), q[2 * k]), min(max(xs), q[2 * k + 1])
            d0, d1 = min(ds), max(ds)
            near, far = sorted(((q[2 - 2 * k] - e0) * sg, (q[3 - 2 * k] - e0) * sg))
            d0, d1 = max(d0, near), min(d1, far)
            if x1 - x0 < 1e-4 or d1 - d0 < 1e-4:
                continue
            c0 = at[k]
            left = c0 - .5
            verge = sp['x1'] if sp['ridge'] == 'x' else sp['y0']  # the gable in sight
            at_verge = (0 if sp['ridge'] == 'x' else 1) == k and x0 - 1e-4 < verge < x1 + 1e-4

            def place(u, d, h):
                w = e0 + d * sg
                v = (u, w) if k == 0 else (w, u)
                return np.array((v[0], v[1], p[0] * v[0] + p[1] * v[1] + p[2])) + nor * h
            uv = lambda u, d, c: ((u - left - .5) / LONG,  # (a cell's middle lies at half a unit, and the picture runs on from there)
                                  ((c % (2 * n)) + min(max((d - c / n) * n, .01), .99)) / (2 * n))
            m, butt, lip = own('roof', 1.0, .55), own('roof', .72, .55), own('trim', .9, .5)
            pans, covers, ends = [], [], []
            for c in range(math.floor(d0 * n + 1e-6), math.ceil(d1 * n - 1e-6)):
                if not seen or capped:
                    break
                a, b = c / n, (c + 1) / n
                if c < 0:
                    continue
                for i in range(math.floor((x0 - left) / W_ - .5 + 1e-6), math.ceil((x1 - left) / W_ + .5 - 1e-6)):
                    die = lambda s: hsh(i % 20 + 20 * (VAR[0] % 4), c, s, 41)
                    mid = left + (i + .5) * W_
                    over = .055 if c == 0 else 0
                    slip = (die(1) - .5) * .016
                    # the pan between this cover and the next one
                    u0, u1 = mid + SF.COVER * .8, mid + W_ - SF.COVER * .8
                    if u1 > x0 and u0 < x1:
                        lo = a - over + (die(2) - .5) * .010
                        h0, h1 = PANS[0] + (die(3) - .5) * .008, PANS[1]
                        g = lambda u, d, h: place(u, d, h)
                        pans.append(([g(u0, lo, h0), g(u1, lo, h0), g(u1, b + .02, h1), g(u0, b + .02, h1)], m, nor, [uv(u0, a, c), uv(u1, a, c), uv(u1, b, c), uv(u0, b, c)]))
                        if c == 0:
                            pans.append(([g(u0, lo, h0 - .024), g(u1, lo, h0 - .024), g(u1, lo, h0), g(u0, lo, h0)], butt, down, [uv(u0, a, c), uv(u1, a, c), uv(u1, a + .02, c), uv(u0, a + .02, c)]))
                    if mid - .08 > x1 or mid + .08 < x0:
                        continue
                    # the cover: a half round, wider at its lower end
                    lo = a - over - .012 + slip
                    yaw = (die(4) - .5) * .014
                    r0, r1 = .066 + .003 * (die(5) - .5), .053
                    base0, base1 = PANS[0] - .018 + .012 * die(6), PANS[1] - .012
                    ring = lambda R_, d, hh, sh: [place(mid + sh + R_ * math.cos(t), d, hh + RISE * R_ / .068 * math.sin(t) ** .85 if 0 < t < math.pi else hh) for t in (math.pi, math.pi * .69, math.pi * .31, 0)]
                    A_, B_ = ring(r0, lo, base0, -yaw), ring(r1, b + .02, base1, yaw)
                    us = [mid + t * SF.COVER * .97 for t in (-1, -.52, .52, 1)]
                    for j in range(3):
                        t = (math.pi * .85, math.pi * .5, math.pi * .15)[j]
                        covers.append(([A_[j], A_[j + 1], B_[j + 1], B_[j]], m, A * math.cos(t) + nor * math.sin(t), [uv(us[j], a, c), uv(us[j + 1], a, c), uv(us[j + 1], b, c), uv(us[j], b, c)]))
                    ends.append((A_, own('trim', .60, .5) if c else own('trim', .85, .5), down, strip_uv('mortar' if c == 0 else 'terra', A, Z, 0, 9 * die(8) % .2)))
            planes = clip0 + (hang if d0 < .02 else hp)
            wide = (q[0] - .012 * (k == 0), q[1] + .012 * (k == 0), q[2] - .012 * (k == 1), q[3] + .012 * (k == 1))
            emit(pans, planes[4:] + old.rect(wide), at, up)  # (no light through the seams of the cells)
            emit(covers, planes, at, up, True)
            emit(ends, planes, at, up)
            if at_verge and (seen or rim):  # covers laid down along the gable's edge
                v0, w = verge, .044 if small else .066
                high = .7 if small else 1.0
                stop = [pl for pl in hp if abs(pl[k]) < 1e-4 and pl[1 - k] * sg < 0]  # (the ridge)
                side = 1 if k == 0 else -1
                hood = []
                for c in range(math.floor(d0 * n + 1e-6), math.ceil(d1 * n - 1e-6)):
                    a, b = max(c / n, -.02), (c + 1) / n
                    lo = a - (.06 if c == 0 else .012)
                    die = lambda s: hsh(c, s, 43 + k)
                    C, D = ([place(v0 + side * (-.012 + R_ * math.cos(t)), d, hh + .070 * high * max(math.sin(t), 0) - (.050 * high if t < .01 else 0)) for t in (math.pi, math.pi * .68, math.pi * .34, 0)] for R_, d, hh in ((w + .004, lo, .066), (w - .010, b + .02, .040)))
                    f = own('trim', .80 + .20 * die(1), .5)
                    tuv = lambda q_: ((q_ @ A + die(2) * 3) / LONG, 0)
                    vs = [SF.TRIM['terra'][0] / 2 + .02 + .10 * die(3) + .03 * j for j in range(4)]
                    us_ = (die(2), die(2) + .07)
                    for j in range(3):
                        t = (math.pi * .84, math.pi * .5, math.pi * .1)[j]
                        hood.append(([C[j], C[j + 1], D[j + 1], D[j]], f, A * side * math.cos(t) + nor * math.sin(t), [(us_[0], vs[j]), (us_[0], vs[j + 1]), (us_[1], vs[j + 1]), (us_[1], vs[j])]))
                    emit([(C, own('trim', .55, .5), down, [(us_[0], v) for v in vs])], ([pl for pl in clip0 if abs(pl[k]) < .5] if not small else clip0) + stop, at, up)
                emit(hood, ([pl for pl in clip0 if abs(pl[k]) < .5] if not small else clip0) + stop, at, up, True)


def ridge(sp, q, at, up, tone, end, above=(), big=1.0):
    """Broad half-round tiles over the crest, each over the end of the next, bedded in mortar of their own colour (the owner, 2026-12-20)."""
    k = 0 if sp['ridge'] == 'x' else 1
    g, top = sp['slope'], sp['zeave'] + sp['hw'] * sp['slope']
    U, side = np.eye(3)[k], np.eye(3)[1 - k]
    out = U if k == 0 else -U
    a, b = q[2 * k], q[2 * k + 1]
    verge = sp['x1'] if k == 0 else sp['y0']
    if k == 0:
        b = min(b, verge + .02) if end else b
    else:
        a = max(a, verge - .02) if end else a
    P = lambda u, s, h: U * u + side * (sp['rc'] + s) + Z * (top + h)
    n = max(1, round((b - a) * 3))
    faces, bed = [], []
    for sg in (-1, 1):
        bed.append(([P(a, sg * .02, .10), P(b, sg * .02, .10), P(b, sg * .165 * big, .112 - .165 * big * g), P(a, sg * .165 * big, .112 - .165 * big * g)], own('trim', .72, .4), Z + side * sg * g, strip_uv('terra', U, side * sg, 0, 0)))
        bed.append(([P(a, sg * .165 * big, .112 - .165 * big * g), P(b, sg * .165 * big, .112 - .165 * big * g), P(b, sg * .172 * big, .05 - .172 * big * g), P(a, sg * .172 * big, .05 - .172 * big * g)], own('trim', .55, .4), side * sg, strip_uv('terra', U, Z, 0, -top + .2)))
    arc = [math.pi * t for t in (0, .22, .5, .78, 1)]
    for i in range(n):
        die = lambda s: hsh(i, tone, s, 17 + k)
        u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        wide, narrow = (u1, u0) if k == 0 else (u0, u1)  # (the open end looks towards the viewer)
        way = 1 if k == 0 else -1
        ring = lambda u, r_, lift: [P(u, big * r_ * math.cos(t), .02 * (big < 1) + big * (lift + r_ * .86 * math.sin(t) - (.155 * g * .62 if t in (0, math.pi) else 0))) for t in arc]
        C, D = ring(wide + way * .018, .150 + .004 * die(1), .050 + .008 * die(2)), ring(narrow - way * .01, .130, .042)
        f = .84 + .16 * die(3)
        v0, du = SF.TRIM['terra'][0] / 2 + .01, die(4)
        for j in range(4):
            t = (arc[j] + arc[j + 1]) / 2
            faces.append(([C[j], C[j + 1], D[j + 1], D[j]], own('trim', f, .45), side * math.cos(t) + Z * math.sin(t), [(du, v0 + .05 * j), (du, v0 + .05 * (j + 1)), (du + .09, v0 + .05 * (j + 1)), (du + .09, v0 + .05 * j)]))
        last = end and i == (n - 1 if k == 0 else 0)
        bed.append((C, own('trim', .80 if last else .55, .5), out, strip_uv('terra', side, Z, 0, -top + .2)))
    planes = old.rect(q) if not end else [pl for pl in old.rect(q) if not (abs(pl[k]) > .5 and pl[k] * (1 if k == 0 else -1) < 0)]
    over = [(-a_, -b_, 1, -c_) for a_, b_, c_ in above]
    emit(bed, planes + over, at, up)
    emit(faces, over, at, up, True)


# ---- chimney, balcony -----------------------------------------------------------------------------------------------------------------------
def chimney(k):
    """Laid from the same blocks, broad where it leaves the roof, a moulded head and clay pots."""
    ZE, SL = __import__('chimney3d')._dims()
    top = (ZE + 1.9 * SL * .60, ZE + 1.9 * SL * .72, ZE + 1.9 * SL * .54)[k]
    a, b = (.25, .27, .24)[k], (.22, .23, .21)[k]
    foot, at, up = 2.51 - .62, (-.28, .28), .27
    n = max(4, round((top - foot) / .215))
    h = (top - foot) / n
    broad = 2 if n > 5 else 1
    for i in range(n):
        g = .035 if i < broad + 1 else 0
        x, y, z0, z1 = a + g, b + g, foot + i * h + .005, foot + (i + 1) * h - .005
        c = (.10 if i % 2 else -.06) + .05 * (hsh(i, k) - .5)
        f = lambda s: np.array((1, 1, 1)) * (.86 + .14 * hsh(i, s, k))
        block(-x, c - .005, -y, y, z0, z1, hsh(i, 1, k), f(1), .013, at, up)
        block(c + .005, x, -y, y, z0, z1, hsh(i, 2, k), f(2), .013, at, up)
        if i == broad:  # a ledge where it grows slender
            block(-x - .02, x + .02, -y - .02, y + .02, z1 - .02, z1 + .022, .3, 1.0, .014, at, up)
    emit([([np.array(v) for v in ((-a, -b + .012, foot), (a, -b + .012, foot), (a, -b + .012, top), (-a, -b + .012, top))], own('trim', .5, .5), -Y, strip_uv('mortar', X, Z)),
          ([np.array(v) for v in ((a - .012, -b, foot), (a - .012, b, foot), (a - .012, b, top), (a - .012, -b, top))], own('trim', .5, .5), X, strip_uv('mortar', Y, Z))], (), at, up)
    z = top
    for d, t in ((.030, .045), (.062, .055), (.030, .035)):
        block(-a - d, a + d, -b - d, b + d, z, z + t, .2 + d * 9, 1.0, .012, at, up)
        z += t
    pots = ((-.115, 0), (.115, 0)) if k != 2 else ((0, 0),)
    for x, y in pots:
        rings = [(.098, 0), (.088, .03), (.070, .15), (.074, .24), (.094, .25), (.094, .285), (.066, .285)]
        m, faces, N_ = 8, [], lambda i: np.array((math.cos(math.tau * i / 8), math.sin(math.tau * i / 8), 0))
        for j, ((r0, h0), (r1, h1)) in enumerate(zip(rings, rings[1:])):
            for i in range(m):
                p, q = N_(i), N_(i + 1)
                o = np.array((x, y, z - .005))
                quad = [o + p * r0 + Z * h0, o + q * r0 + Z * h0, o + q * r1 + Z * h1, o + p * r1 + Z * h1]
                faces.append((quad, own('trim', .95 if j != 3 else .8, .4), (p + q) * (h1 - h0 + .001) + Z * (r0 - r1) * 2, [(i * .02, .68 + h0 / 2), (i * .02 + .02, .68 + h0 / 2), (i * .02 + .02, .68 + h1 / 2), (i * .02, .68 + h1 / 2)]))
        emit(faces, (), at, up, True)
        emit([([o + N_(i) * .068 + Z * .27 for i in range(m)], own('trim', .05, .5), Z, strip_uv('mortar', X, Y, 1, .1))], (), at, up)


def iron(p, q, t=.010):
    """A square bar of wrought iron."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    A = (q - p) / np.linalg.norm(q - p)
    B = np.cross(A, (0, 0, 1.0)) if abs(A[2]) < .9 else X.copy()
    B /= np.linalg.norm(B)
    C = np.cross(A, B)
    faces = []
    for s in (B, -B, C, -C):
        w = np.cross(A, s)
        faces.append(([p + s * t - w * t, p + s * t + w * t, q + s * t + w * t, q + s * t - w * t], IRON, s, lambda v: ((v @ A) % 1, (v @ w) * 4)))
    emit(faces)


def balcony():
    """A slab of stone on two scrolled brackets, a wrought-iron rail that swells outwards."""
    x, out, z = .56, .60, TOP + .012
    y = -FACE - out
    for d, a, b in ((0, -.085, -.004), (.040, -.004, .045)):  # two steps, the upper one reaching further
        block(-x - d, x + d, y - d, -FACE + .02, z + a - .025, z + b - .025, .2 + d, 1.0, .013)
    for s in (-1, 1):
        prof = [(0, -.40), (.05, -.40), (.085, -.34), (.095, -.27), (.16, -.20), (.27, -.155), (.38, -.145), (.42, -.12), (.42, -.08), (0, -.08)]
        c = s * (x - .13)
        m = own('trim', 1.0, .5)
        P = lambda q, w: np.array((c + w, -FACE - q[0], z + q[1]))
        uv = lambda p: ((p[1] + 2) / LONG, (.5 + p[2] - z) / 2)
        faces = []
        for w in (.055, -.055):
            for i in range(1, len(prof) - 2):
                faces.append(([P(prof[0], w), P(prof[i], w), P(prof[i + 1], w)], m, X * np.sign(w), uv))
            faces.append(([P(prof[0], w), P(prof[-2], w), P(prof[-1], w)], m, X * np.sign(w), uv))
        for p, q in zip(prof[1:], prof[2:-1]):
            faces.append(([P(p, -.055), P(q, -.055), P(q, .055), P(p, .055)], own('trim', .92, .5), -Y * (q[1] - p[1] + .02) - Z * (q[0] - p[0]), lambda v: ((v[0] + 2) / LONG, (.5 + v[2] - z) / 2)))
        emit(faces)
    top, foot, e = z + .80, z + .05, .035
    X0, Y0, Y1 = x - e + .02, y + e - .02, -FACE + .01
    posts = [(-X0, Y0), (X0, Y0)]
    for px, py in posts:
        iron((px, py, z), (px, py, top + .06), .014)
        block(px - .024, px + .024, py - .024, py + .024, top + .055, top + .10, .1, .30, .012)
    for zz, t in ((foot, .009), (top, .017), (top - .10, .008)):
        for p, q in (((-X0, Y0), (X0, Y0)), ((X0, Y0), (X0, Y1)), ((-X0, Y0), (-X0, Y1))):
            iron((*p, zz), (*q, zz), t)
    for p, q, n in (((-X0, Y0), (X0, Y0), 9), ((X0, Y0), (X0, Y1), 5), ((-X0, Y0), (-X0, Y1), 5)):
        o = np.array((q[1] - p[1], -(q[0] - p[0]), 0.0))
        o = o / np.linalg.norm(o)
        o = o if o @ np.array(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + .4, 0)) > 0 else -o
        for i in range(1, n):
            b = np.array((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n, 0))
            bow = [b + Z * foot, b + o * .055 + Z * (foot + .18), b + o * .035 + Z * (foot + .38), b + Z * (top - .10)]
            for u, v in zip(bow, bow[1:]):
                iron(u, v, .0065)
