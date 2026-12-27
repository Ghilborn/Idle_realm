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


ATTIC = [None]  # the small window that a column of a gable has: (which, how wide, how high, where its sill lies)


def attic(i, pitch, foot):
    """Every second column of a gable, beside its middle: the one whose slope begins an uneven number of steps up (and the middle one, if that is so high)."""
    m = int(i[-1])
    return (i, .40, .54 * pitch, foot + .30) if '_flat' not in i and m % 2 and (m > 1 or '_pk' not in i) else None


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
    mid = base + U * c
    inside = all(a * mid[0] + b * mid[1] + e_ > -.02 for a, b, _, e_ in (old.rect(own_) if own_ else []))  # (the gable at the other end of the roof comes along)
    attic = ATTIC[0] if below and inside else None
    if attic:
        holes.append((c - attic[1] / 2, c + attic[1] / 2, attic[3], attic[3] + attic[2]))
    P = lambda x, d, z: base + U * x + N * d + Z * z
    m, dark = own('wall', (.95, .94, .92), .55), own('trim', .62, .6)  # (a shade darker than the dressed stones, so that these are seen)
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
                t = e if abs(q - zb + j) < 1e-6 else 0
                uv = lambda x, z: ((x + turn) / LONG, (z - PL) / STOREY - s)
                f = lambda x, z: (P(x, d(x, z), z), uv(x, z))
                low = lambda x, z: (P(x, FACE - DEEP, z), uv(x, z))
                quad = lambda vs, n: out.append(([v[0] for v in vs], m, n, [v[1] for v in vs]))
                quad((f(x0, p), f(x1, p), f(x1, q - t), f(x0, q - t)), N)  # (the upright joints are gaps before the mortar: their sides are half a pixel)
                if t:
                    quad((f(x0, q - t), f(x1, q - t), low(x1, q), low(x0, q)), N + Z)
    emit(out, planes + [(0, 0, 1, -z0), (0, 0, -1, z1)], at, up)
    if below and inside:  # a moulding where the gable stands on the wall: its courses do not run on from there
        run(FOOT, lo, hi, U, N, z0, at=at, up=up, base=base, planes=planes)
    if attic:
        window(*attic[1:], U=U, N=N, base=mid, at=at, up=up, small=True)
    if len(below) > 1:  # the middle of a gable, if it is high enough
        top = [a * mid[0] + b * mid[1] + c_ for a, b, c_ in below]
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
    P = lambda x, y, z: c + np.array((x if x > -a + e + 1e-6 else -a, y if y < b - e - 1e-6 else b, z if z > -h + e + 1e-6 else -h))  # (no worn edge where nobody sees it)
    a0, high = SF.TRIM['plain']
    u0, v0 = dice * 7.31 % 1 * LONG, a0 + .03 + (dice * 3.77 % 1) * max(high - 2 * h - .10, 0)
    s = lambda t, z: ((u0 + t) / LONG, (v0 + z + h) / 2)
    m, top = own('trim', f, .45), own('trim', np.minimum(np.asarray(f) * 1.10, 1), .45)
    q, r = -b, a
    F = [([P(-a + e, q, -h + e), P(a - e, q, -h + e), P(a - e, q, h - e), P(-a + e, q, h - e)], m, -Y, [s(-a + e, -h + e), s(a - e, -h + e), s(a - e, h - e), s(-a + e, h - e)]),
         ([P(r, -b + e, -h + e), P(r, b - e, -h + e), P(r, b - e, h - e), P(r, -b + e, h - e)], m, X, [s(a + e, -h + e), s(a + 2 * b - e, -h + e), s(a + 2 * b - e, h - e), s(a + e, h - e)]),
         ([P(a - e, q, -h + e), P(r, -b + e, -h + e), P(r, -b + e, h - e), P(a - e, q, h - e)], m, X - Y, [s(a - e, -h + e), s(a + e, -h + e), s(a + e, h - e), s(a - e, h - e)]),
         ([P(-a + e, q, h - e), P(a - e, q, h - e), P(a - e, q + e, h), P(-a + e, q + e, h)], top, Z - Y, [s(-a + e, h - e), s(a - e, h - e), s(a - e, h), s(-a + e, h)]),
         ([P(r, -b + e, h - e), P(r, b - e, h - e), P(r - e, b - e, h), P(r - e, -b + e, h)], top, Z + X, [s(a + e, h - e), s(a + 2 * b, h - e), s(a + 2 * b, h), s(a + e, h)]),
         ([P(a - e, q, h - e), P(r, -b + e, h - e), P(a - e, q + e, h)], top, Z + X - Y, [s(a - e, h - e), s(a + e, h - e), s(a, h)]),
         ([P(-a + e, q + e, h), P(a - e, q + e, h), P(a - e, b - e, h), P(-a + e, b - e, h)], top, Z, [s(-a + e, -h + .02), s(a - e, -h + .02), s(a - e, min(h, -h + 2 * b)), s(-a + e, min(h, -h + 2 * b))])]
    emit(F, (), at, up)


# ---- mouldings: an outline (how far out, how high) drawn along a wall -----------------------------------------------------------------------
BAND = [(0, -.085), (.022, -.080), (.030, -.045), (.058, -.020), (.066, -.008), (.066, .052), (.056, .066), (0, .088)]  # round the foot of an upper floor
FOOT = [(0, -.03), (.052, .035), (.052, .115), (0, .180)]  # under a gable
WATER = [(.055, .345), (.082, .352), (.090, .368), (.090, .408), (.076, .424), (0, .500)]  # over the footing: it throws the rain off


def run(outline, x0, x1, U, N, lift=0.0, ends=(0, 0), f=1.0, at=(0, 0), up=0.0, base=(0, 0, 0), planes=()):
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
    emit(faces, planes, at, up)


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
WINDOW = (.60, .90, .92, .50)  # wide, high, where its sill lies on the ground floor and on the one above (low, or the eaves would hide it)
REVEAL, PROUD = .12, .060  # how deep an opening is behind the wall's face, and how far its stones stand before it


def brick(o, x0, x1, z0, z1, d0, d1, dice=0.0, f=1.0, e=.012, lean=0.0, sides='ltr'):
    """A stone in the plane of a wall that shows its face, its worn upper edge, its top and its ends; nobody sees one from below. o: opening()'s place.
    lean: how much wider it is above, on both sides."""
    P, u0, v0 = o[0], dice * 7.31 % 1 * LONG, SF.TRIM['plain'][0] + .03 + dice * 3.77 % 1 * .7
    uv = lambda x, z: ((u0 + x - x0) / LONG, (v0 + min(z - z0, .5)) / 2)
    e = e if 't' in sides else 0
    f = np.asarray(f, float)
    m, top, side = own('trim', f, .45), own('trim', np.minimum(f * 1.10, 1), .45), own('trim', f * .88, .45)
    a, b, U, N = x0 - lean, x1 + lean, o[1], o[2]
    F = [([P(x0, d1, z0), P(x1, d1, z0), P(b, d1, z1 - e), P(a, d1, z1 - e)], m, N, [uv(x0, z0), uv(x1, z0), uv(b, z1 - e), uv(a, z1 - e)])]
    if 't' in sides:
        F.append(([P(a, d1, z1 - e), P(b, d1, z1 - e), P(b, d1 - e, z1), P(a, d1 - e, z1)], top, N + Z, [uv(a, z1 - e), uv(b, z1 - e), uv(b, z1), uv(a, z1)]))
        F.append(([P(a, d1 - e, z1), P(b, d1 - e, z1), P(b, d0, z1), P(a, d0, z1)], top, Z, [uv(a, z0), uv(b, z0), uv(b, z0 + d1 - d0), uv(a, z0 + d1 - d0)]))
    for on, p, q, s in (('l' in sides, x0, a, -1), ('r' in sides, x1, b, 1)):
        if on:
            F.append(([P(p, d1, z0), P(q, d1, z1 - e), P(q, d1 - e, z1), P(q, d0, z1), P(p, d0, z0)], side, U * s, [uv(x0, z0), uv(x0, z1 - e), uv(x0 + e, z1), uv(x0 + d1 - d0, z1), uv(x0 + d1 - d0, z0)]))
    emit(F, (), o[3], o[4])


def place(U=X, N=-Y, base=(0, 0, 0), at=(0, 0), up=0.0):
    """The way along a wall, out of its face, up."""
    base = np.asarray(base, float)
    return (lambda x, d, z: base + U * x + N * (FACE + d) + Z * z), U, N, at, up


def surround(o, w, h, z, dice=0.0, foot=0.0, n=3, sill=True, hood=True, broad=(.115, .17)):
    """The frame of an opening: jambs of long and short stones, a lintel in three with a great keystone, a ledge over it, a sill on two brackets: all
    of it stands well before the wall, so that it throws a shadow that is seen from afar. z: how high the opening begins."""
    a = w / 2
    for s in (-1, 1):
        for i in range(n):
            y0, y1 = z + foot + (h - foot) * i / n, z + foot + (h - foot) * (i + 1) / n
            b = broad[1 - i % 2]
            x0, x1 = sorted((s * a, s * (a + b)))
            brick(o, x0, x1, y0 + (.005 if i else 0), y1 - .005, -REVEAL, PROUD - .012 * (i % 2), hsh(i, s + 3, dice, 1), .95 + .05 * hsh(i, s, 2), sides='lr' + ('' if i % 2 else 't'))
    high, c, wide = (.13, .058, a + .085) if not hood else (.185, .085, a + .125)
    for s in (-1, 1):
        x0, x1 = sorted((s * (c + .012), s * wide))
        brick(o, x0, x1, z + h, z + h + high, -REVEAL, PROUD + .006, .3 + dice + s * .1, .97, sides='lt' if s < 0 else 'tr')
    brick(o, -c, c, z + h - .018, z + h + high + (.075 if hood else .03), -.02, PROUD + (.105 if hood else .040), .7 + dice, 1.0, .014, .022)
    if hood:
        for s in (-1, 1):
            x0, x1 = sorted((s * (c + .02), s * (wide + .055)))
            brick(o, x0, x1, z + h + high, z + h + high + .055, -.02, PROUD + .080, .5 + dice + s * .1, 1.0, .014, sides='lt' if s < 0 else 'tr')
    if sill:
        k = 1.0 if hood else .7
        brick(o, -a - .15 * k, a + .15 * k, z - .085 * k, z, -REVEAL, PROUD + .085 * k, .4 + dice, 1.0, .014)
        for s in (-1, 1) if hood else ():
            brick(o, s * (a + .06) - .05, s * (a + .06) + .05, z - .180, z - .085, -.02, PROUD + .035, .6 + s * .1, .90, sides='lr')


def window(w, h, z, U=X, N=-Y, base=(0, 0, 0), at=(0, 0), up=0.0, small=False, dice=0.0, frame=True):
    """A window with its frame of stone: four lights of leaded glass behind a cross of oak, deep in the wall. (one in a gable has two lights and no ledge)"""
    o = place(U, N, base, at, up)
    if frame:
        surround(o, w, h, z, dice, n=2 if small else 3, hood=not small, broad=(.075, .11) if small else (.115, .17))
    glazed(o, w, h, z, -REVEAL + .02, 1 if small else 2)


def glazed(o, w, h, z, d, rows_):
    """Leaded lights, two beside each other in one row or two, behind a cross of oak. d: how far the glass lies before the wall's face."""
    P, U, N, at, up = o
    a, deep, small = w / 2, .035, rows_ == 1
    oak = __import__('doors_kit3').Set('faces').timber.pick()
    glass_ = glow('B', level=1.0, shown=PANE)
    fw, mid = .035 if small else .045, z + h * .60
    F = []
    box = lambda x0, x1, z0, z1, d1, k=1.0: F.append(([P(x0, d1, z0), P(x1, d1, z0), P(x1, d1, z1), P(x0, d1, z1)], oak, N, lambda v: ((v @ U) * .8, (v @ Z) * .8)))
    for x0, x1, z0, z1 in ((-a, a, z, z + fw), (-a, a, z + h - fw, z + h), (-a, -a + fw, z + fw, z + h - fw), (a - fw, a, z + fw, z + h - fw)):
        box(x0, x1, z0, z1, d + deep)
    F.append(([P(-a, d + deep, z + fw), P(a, d + deep, z + fw), P(a, d, z + fw), P(-a, d, z + fw)], oak, Z, lambda v: ((v @ U) * .8, .3)))
    for s in (-1, 1):
        x = s * (a - fw)
        F.append(([P(x, d + deep, z + fw), P(x, d + deep, z + h - fw), P(x, d, z + h - fw), P(x, d, z + fw)], oak, -U * s, lambda v: (.3, (v @ Z) * .8)))
    rows = ((z + fw, mid), (mid, z + h - fw)) if not small else ((z + fw, z + h - fw),)
    for x0, x1 in ((-a + fw, 0), (0, a - fw)):
        for z0, z1 in rows:
            F.append(([P(x0, d, z0), P(x1, d, z0), P(x1, d, z1), P(x0, d, z1)], glass_, N, [(0, 0), (1, 0), (1, 1), (0, 1)]))
            xs = [(x0 + x1) / 2 + (.006 if x0 < 0 else -.006)] if not small else []
            for x in xs:
                F.append(([P(x - .005, d + .004, z0), P(x + .005, d + .004, z0), P(x + .005, d + .004, z1), P(x - .005, d + .004, z1)], IRON, N, lambda v: (.3, .3)))
            k = max(2, round((z1 - z0) / .15))
            for q in (z0 + (z1 - z0) * j / k for j in range(1, k)):
                F.append(([P(x0, d + .004, q - .005), P(x1, d + .004, q - .005), P(x1, d + .004, q + .005), P(x0, d + .004, q + .005)], IRON, N, lambda v: (.3, .3)))
    t = .015
    box(-t, t, z + fw, z + h - fw, d + deep)
    for s in (-1, 1):
        F.append(([P(s * t, d + deep, z + fw), P(s * t, d + deep, z + h - fw), P(s * t, d, z + h - fw), P(s * t, d, z + fw)], oak, U * s, lambda v: (.3, (v @ Z) * .8)))
    if not small:
        box(-a + fw, a - fw, mid - t, mid + t, d + deep - .003)
        F.append(([P(-a + fw, d + deep - .003, mid + t), P(a - fw, d + deep - .003, mid + t), P(a - fw, d, mid + t), P(-a + fw, d, mid + t)], oak, Z, lambda v: ((v @ U) * .8, .6)))
    emit(F, (), at, up)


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


def oculus(U, N, base, z, up, at=(0, 0), r=.185):
    """A round window in the peak of a gable: a ring of stones round leaded glass. z: how high its middle lies."""
    n, lead = 10, .007
    dot = lambda a, k: (math.cos(a) * k, math.sin(a) * k)
    for i in range(n):
        a, b = math.tau * (i + .015) / n, math.tau * (i + .985) / n
        prism([dot(a, r), dot(a, r + .125), dot(b, r + .125), dot(b, r)], FACE - .03, FACE + .066, z + up, hsh(i, 77), .94 + .06 * hsh(i, 78), .010, U, N, base, at)
    P = lambda p, d: np.asarray(base, float) + U * p[0] + N * (FACE + d) + Z * (z + p[1])
    faces = [([P(q, .006) for q in ((-r, -r), (r, -r), (r, r), (-r, r))], glow('B', level=1.0, shown=PANE), N, [(0, 0), (1, 0), (1, 1), (0, 1)])]  # (its corners lie behind the ring: the shader wants four of them)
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
            at_verge = (0 if sp['ridge'] == 'x' else 1) == k and x0 - 1e-4 < verge < x1 + 1e-4 and not sp.get('hips')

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
                lo = a - (.055 if c == 0 else 0)  # the pans of a course, in one: the covers hide where they meet
                pans.append(([place(x0, lo, PANS[0]), place(x1, lo, PANS[0]), place(x1, b + .02, PANS[1]), place(x0, b + .02, PANS[1])], m, nor, [uv(x0, a, c), uv(x1, a, c), uv(x1, b, c), uv(x0, b, c)]))
                if c == 0:
                    pans.append(([place(x0, lo, PANS[0] - .024), place(x1, lo, PANS[0] - .024), place(x1, lo, PANS[0]), place(x0, lo, PANS[0])], butt, down, [uv(x0, a, c), uv(x1, a, c), uv(x1, a + .02, c), uv(x0, a + .02, c)]))
                for i in range(math.floor((x0 - left) / W_ - .5 + 1e-6), math.ceil((x1 - left) / W_ + .5 - 1e-6)):
                    die = lambda s: hsh(i % 20 + 20 * (VAR[0] % 4), c, s, 41)
                    mid = left + (i + .5) * W_
                    over = .055 if c == 0 else 0
                    slip = (die(1) - .5) * .016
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


def half_round(P, u, d0, d1, r0, r1, h0, h1, ways, tint, turn, uv):
    """One hollow tile that lies along a slope: its back in three strips and its open end. P: (along the eaves, up the slope, over it) -> a point; u: its
    middle; ways: along the eaves, over the slope, down it."""
    A, nor, down = ways
    ring = lambda r, d, h, sh: [P(u + sh + r * math.cos(t), d, h + RISE * r / .068 * math.sin(t) ** .85 if 0 < t < math.pi else h) for t in (math.pi, math.pi * .69, math.pi * .31, 0)]
    C, D = ring(r0, d0, h0, -turn), ring(r1, d1, h1, turn)
    us = [uv(j / 3) for j in range(4)]
    backs = [([C[j], C[j + 1], D[j + 1], D[j]], tint, A * math.cos(t) + nor * math.sin(t), [us[j][0], us[j + 1][0], us[j + 1][1], us[j][1]]) for j, t in enumerate((math.pi * .85, math.pi * .5, math.pi * .15))]
    return backs, (C, own('trim', .60, .5), down, strip_uv('terra', A, Z))


def dormer(main, x, y, z, wall, half, slope, big, at, up):
    """A gabled window on a slope that falls to the south. main: the slope (z = a x + b y + c); x, y, z: the foot of its front, in the middle; wall: how high its
    sides are; half: half its width; slope: of its own roof. Its roof runs on into the slope, where all of it is cut off below the tiles: no gap is left behind it."""
    w, h, sill = (.54, .52, .26) if big else (.42, .37, .24)  # (the tiles before it stand a hand high)
    E, front, deep = half + .09, y - .10, 1.0 / max(main[1], .5)
    peak = wall + (half + .08) * slope  # the ridge over the foot
    line = lambda t, cut=0.0: wall + (half + .08 - abs(t)) * slope - cut  # its roof's plane over the foot
    stays = [(-main[0], -main[1], 1, -main[2] + .015)]  # (what lies above the slope)
    here = np.array((x, y, z))
    # the front: dressed stone round the window
    P = lambda t, d, v: here + X * t - Y * d + Z * v
    plain, side = own('trim', 1.0, .45), own('trim', .90, .45)
    uv = lambda p: ((p[0] - x + p[1] - y + 1.3) / LONG, (.18 + (p[2] - z) * .8) / 2)
    a, zt = w / 2, sill + h
    F = []
    for s in (-1, 1):
        F.append(([P(s * half, 0, -.12), P(s * a, 0, -.12), P(s * a, 0, line(a, .03)), P(s * half, 0, line(half, .03))], plain, -Y, uv))
        F.append(([P(s * a, 0, sill), P(s * a, 0, zt), P(s * a, -.05, zt), P(s * a, -.05, sill)], side, -X * s, uv))
        F.append(([P(s * half, 0, -.12), P(s * half, 0, line(half, .03)), P(s * half, -2, line(half, .03)), P(s * half, -2, -.12)], side, X * s, uv))
    F.append(([P(-a, 0, -.12), P(a, 0, -.12), P(a, 0, sill), P(-a, 0, sill)], plain, -Y, uv))
    F.append(([P(-a, 0, zt), P(a, 0, zt), P(a, 0, line(a, .03)), P(0, 0, line(0, .03)), P(-a, 0, line(a, .03))], plain, -Y, uv))
    emit(F, stays, at, up)
    o = (lambda t, d, v: P(t, d, v)), X, -Y, at, up
    brick(o, -a - .075, a + .075, sill - .055, sill, -.05, .075, .2, 1.0, .010)
    brick(o, -a - .07, a + .07, zt, zt + .075, -.02, .034, .5, .97, .010)
    glazed(o, w, h, sill, -.05, 2 if big else 1)
    # its roof: one solid slope on each side, half-round tiles over it, a board along the gable
    back = -(peak + .30) * deep - .1
    run, rows = math.hypot(E, E * slope), 3 if big else 2
    for s in (-1, 1):
        nor = np.array((s * slope, 0, 1.0)) / math.hypot(slope, 1)
        down = np.array((s, 0, -slope)) / math.hypot(slope, 1)
        R_ = lambda u, d, v: np.array((x + s * E * (1 - d), u, z + line(E * (1 - d)))) + nor * v  # u along the ridge, d from the eaves (0) to it (1)
        yb = y - back
        tuv = lambda u, d: ((u - y) / LONG, (d * rows + 1) / (2 * SF.ROWS))
        G_ = [([R_(front, 0, .030), R_(yb, 0, .030), R_(yb, 1, .030), R_(front, 1, .030)], own('roof', .80, .55), nor, [tuv(front, .02), tuv(yb, .02), tuv(yb, .98), tuv(front, .98)]),
              ([R_(front, 0, -.030), R_(yb, 0, -.030), R_(yb, 0, .030), R_(front, 0, .030)], own('trim', .55, .5), down, strip_uv('terra', Y, Z)),
              ([R_(front, 0, -.075), R_(front, 1, -.075), R_(front, 1, .050), R_(front, 0, .050)], own('trim', (.40, .25, .16), .5), -Y, strip_uv('plain', X, Z))]
        emit(G_, stays, at, up)
        backs, ends = [], []
        gap, u, i = .17, front + .055, 0
        while u < yb:
            for c in range(rows):
                die = lambda q: hsh(i, c, q, 57 + s)
                b, e = half_round(R_, u, c / rows - .03 + .02 * die(1), (c + 1) / rows + .05, .062, .050, .030 + .010 * (rows - c > 1), .020, (Y, nor, down), own('roof', .92 + .08 * die(2), .55), (die(3) - .5) * .010,
                                  lambda t: [((i * .2 + .042 + .116 * t) / LONG, (c + 1 + q_) / (2 * SF.ROWS)) for q_ in (.03, .97)])
                backs += b
                ends.append(e)
            u, i = u + gap, i + 1
        emit(backs, stays, at, up, True)
        emit(ends, stays, at, up)
    caps, arc = [], [math.pi * t for t in (-.04, .3, .7, 1.04)]
    u, i = front - .03, 0
    while u < y - back:
        ring = lambda v, r, h: [np.array((x + r * math.cos(t), v, z + peak + h + r * .8 * math.sin(t))) for t in arc]
        C, D = ring(u, .100 + .004 * hsh(i, 91), .045), ring(u + .27, .086, .036)
        v0 = SF.TRIM['terra'][0] / 2 + .01
        for j in range(3):
            t = (arc[j] + arc[j + 1]) / 2
            caps.append(([C[j], C[j + 1], D[j + 1], D[j]], own('trim', .84 + .16 * hsh(i, 92), .45), X * math.cos(t) + Z * math.sin(t), [(i * .3, v0 + .05 * j), (i * .3, v0 + .05 * (j + 1)), (i * .3 + .07, v0 + .05 * (j + 1)), (i * .3 + .07, v0 + .05 * j)]))
        caps.append((C, own('trim', .62 if i else .80, .5), -Y, strip_uv('terra', X, Z)))
        u, i = u + .25, i + 1
    emit(caps, stays, at, up)


def valley(p, r, q, at, up):
    """The gutter where two slopes meet, between the cut ends of their tiles. p, r: the slopes that fall to the south and to the east."""
    c = np.array((p[0] - r[0], p[1] - r[1], p[2] - r[2]))
    n = c[:2] / np.linalg.norm(c[:2])
    mid = np.array(((q[0] + q[1]) / 2, (q[2] + q[3]) / 2))
    mid = mid - n * (c[:2] @ mid + c[2]) / np.linalg.norm(c[:2])
    way = np.array((-n[1], n[0]))
    z = lambda v, h: np.array((*v, max(p[0] * v[0] + p[1] * v[1] + p[2], r[0] * v[0] + r[1] * v[1] + r[2]) + h))
    faces = []
    for s in (-1, 1):
        a, b = mid - way * 1.5, mid + way * 1.5
        faces.append(([z(a, .066), z(b, .066), z(b + n * s * .13, .084), z(a + n * s * .13, .084)], own('trim', .95, .15), Z, strip_uv('terra', np.array((*way, 0.0)), np.array((*n * s, 0.0)), .5, .3)))
    emit(faces, old.rect(q), at, up)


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
