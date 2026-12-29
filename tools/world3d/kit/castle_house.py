"""The castle stone houses: big hewn blocks in rough courses, each with its own worn edges before the mortar; great stones round the corners and
the openings, a battered footing, corbels under a crenellated parapet; behind it a roof laid with stone bricks, a chimney stack and what the
watch keeps there (scripts/world3d/roof_life.gd lays it out). Called by old_pieces.py for
--style=castlestone. All surfaces are the library's sculpted faces; what tells the blocks apart and what weather did is in the corners' colours
(setkit.core.dress), so the style needs no picture of its own.
A wall repeats after four cells: each cell is the next of four models ("walk"), and a stone that lies across the border of two cells is made in
two halves that meet exactly.
Axes: the game's, as a piece lies in the kit: x along the wall, h up, z out of it; z = 0 is the border of the cell, FACE the wall's face."""
import math, os
import numpy as np
import old_kit as old
import log_house as LH
import adobe_house as AH
from adobe_house import mix, moved, over, smooth, surface
from setkit import core
from setkit.core import LAYERS, PARTS, add, glow, material

W = old.wall3d
hsh = old.kit4_solid.hsh
INSET = W.STYLES['timber']['T'] / 2 - .012  # the kit's border lies this far before the middle of a wall
FACE = W.STYLES['castlestone']['T'] / 2 - INSET
PL, G, UP = W.PL, 2.3984, 2.182  # footing, ground storey, upper storey: where the generator puts the next one (94 and 85.5 pixels)
LOW = .07  # so much lower than that the pieces meet, that no wall looks out through the slates over its eaves
LONG = 4  # cells until the stones come again
JOINTS = ([PL, .875, 1.275, 1.745, 2.005, G - LOW], [-LOW, .27, .605, 1.05, 1.48, 1.73, UP - LOW])  # the beds of the courses, both storeys (openings end at them)
DEEP = .034  # how far behind the stones' faces the mortar lies
GAP = .010  # half a joint
SPAN = LAYERS['face_castle']['span']
STONE = np.array((.385, .430, .505))  # the grey of the blocks, times the picture
MORTAR = np.array((.34, .325, .30))
MOSS = np.array((.52, .62, .26))
DAMP = np.array((.60, .60, .56))
WARM, COLD = np.array((1.12, 1.0, .84)), np.array((.95, 1.0, 1.05))


# ---- colours --------------------------------------------------------------------------------------------------------------------------------
_mats, EAST = {}, [False]  # (EAST: the piece that is made looks to the east)


def mat(layer='face_castle', shade=.6):
    if (layer, shade) not in _mats:
        _mats[layer, shade] = m = material('castle_%s_%d' % (layer, round(shade * 100)), LAYERS[layer]['layer'], (1, 1, 1))
        m['shade'] = shade
    return _mats[layer, shade]


def shade_of(*key):
    """The colour of one block."""
    a, b = hsh(*key, 201), hsh(*key, 202)
    c = STONE * (.82 + .34 * a)
    if b < .11:
        c = c * WARM
    elif b < .22:
        c = c * .68
    elif b < .30:
        c = c * 1.24
    else:
        c = c * (1 + (COLD - 1) * hsh(*key, 203))
    return c


def weather(X, h, floor, c, joint=False):
    """Damp and moss at the foot, and what the rain has washed out of the parapet."""
    X, h = np.asarray(X, float), np.asarray(h, float)
    wave = AH.line(X, 301, .5)
    if not floor:
        c = mix(c, c * DAMP, .55 * (1 - smooth(.05, .80 + .25 * wave, h)))
        k = (1 - smooth(.0, .50 + .45 * wave, h)) * (.80 if joint else .22)
        c = mix(c, STONE * MOSS, k)
    return c


# ---- one block in the face of a wall ---------------------------------------------------------------------------------------------------------
class Skin:
    """Faces with a place, a normal, a colour and a place in the picture for each corner; put() cuts them where a roof lies."""
    def __init__(self):
        self.v, self.f = [], []

    def add(self, rows, faces):
        n = len(self.v)
        self.v += [np.concatenate([np.asarray(q, float) for q in r]) for r in rows]
        self.f += [[n + i for i in f] for f in faces]

    def put(self, m, under=()):
        """under: lines (a, b): only what is below h = a x + b stays."""
        if not self.f:
            return
        v, fs = list(self.v), self.f
        for a, b in under:
            out = []
            for f in fs:
                new = []
                for i, j in zip(f, f[1:] + f[:1]):
                    di, dj = a * v[i][0] + b - v[i][1], a * v[j][0] + b - v[j][1]
                    if di >= -1e-7:
                        new.append(i)
                    if di * dj < -1e-12:
                        t = di / (di - dj)
                        v.append(v[i] + (v[j] - v[i]) * t)
                        new.append(len(v) - 1)
                if len(new) > 2:
                    out.append(new)
            fs = out
        if not fs:
            return
        q = np.array(v)
        N = q[:, 3:6] / np.linalg.norm(q[:, 3:6], axis=1, keepdims=True)
        surface(q[:, :3], fs, q[:, 9:11], m, q[:, 6:9], N)


def rock(s, left, right, lo, hi, key, tone, z=FACE, out=0.0, shut=(True, True), age=lambda x, h, c, joint: c, along=0):
    """A hewn block: its face, a little askew, and the worn edges round it down into the joints. left, right: (x below, x above); lo, hi: (h left, h right);
    shut: False where it goes on in the next cell; along: which cell this is."""
    e, et = .026, .032
    d = lambda k: hsh(*key, k)
    g = [GAP if q else 0 for q in shut]
    P = [np.array((left[0] + g[0], lo[0] + GAP)), np.array((right[0] - g[1], lo[1] + GAP)), np.array((right[1] - g[1], hi[1] - GAP)), np.array((left[1] + g[0], hi[0] - GAP))]
    w, h = (P[1] - P[0])[0], (P[3] - P[0])[1]
    if w < .03 or h < .03:
        return
    e = min(e, w * .3)
    et = min(et, h * .3)
    lean = np.array(((d(11) - .5) * .05, (d(12) - .5) * .05))  # how its face is turned
    ring = []  # (outer, inner, way out)
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        side = shut[0] if sx < 0 else shut[1]
        p = P[i]
        cut = d(20 + i) < (.32 if sy > 0 else .20) and side and min(w, h) > .16
        if not side:
            ring.append((p, p - (0, et if sy > 0 else 0), (0, sy), True))
        elif not cut:
            ring.append((p, p - (sx * e, et if sy > 0 else 0), (sx, sy), False))
        else:
            a, b = min(.030 + .055 * d(30 + i), w * .3), min(.030 + .055 * d(40 + i), h * .3)
            one, two = p - (sx * a, 0), p - (0, sy * b)
            t = [(one, one - (sx * e * .35, et if sy > 0 else 0), (sx * .4, sy), False), (two, two - (sx * e, (sy * et if sy > 0 else 0) * .45), (sx, sy * .4), False)]
            ring += t
    c = np.mean([r[0] for r in ring], 0)
    ring.sort(key=lambda r: math.atan2(r[0][1] - c[1], r[0][0] - c[0]))
    n, U = len(ring), np.array((d(1), d(2))) * 7 + (along / SPAN, 0)
    rows = []
    for o, i_, way, cutoff in ring:
        w3 = np.array((*way, 0.0))
        w3 /= max(np.linalg.norm(w3), 1e-6)
        down = way[1] < -.5
        t = (1.10 if way[1] > .5 else .82 if down else .95) * (1 if cutoff else .95 + .10 * d(50 + len(rows)))
        off = 0 if cutoff else (i_ - c) @ lean + (d(60 + len(rows)) - .5) * .012
        inn = np.array((i_[0], i_[1], z + out + (off - (.010 if down else 0))))
        nor = np.array((0, 0, 1.0)) + w3 * (.45 if down else .16) - (0, 0, 0)
        nor[:2] -= lean * (0 if cutoff else 1)
        rows.append((inn, nor, age(i_[0], i_[1], tone * t, False), i_ / SPAN + U))
        dark = .78 if way[1] > .5 else .40 if down else .55
        rows.append(((o[0], o[1], z - DEEP + .004), w3 * .85 + (0, 0, .55), age(o[0], o[1], tone * dark, True), o / SPAN + U))
    fs = [[2 * i for i in range(n)]]
    for i in range(n):
        j = (i + 1) % n
        a, b = ring[i][0], ring[j][0]
        if ring[i][3] and ring[j][3] and abs(a[0] - b[0]) < 1e-6:
            continue  # (where the other half goes on)
        if ring[i][2][1] < -.5 and ring[j][2][1] < -.5:
            continue  # (under it: nobody sees more than the dark of the joint)
        fs.append([2 * i, 2 * i + 1, 2 * j + 1, 2 * j])
    s.add(rows, fs)


# ---- how the blocks lie -----------------------------------------------------------------------------------------------------------------------
_ends = {}


def ends(floor, k, X):
    """The block across the border at X: how far it reaches to both sides. (0, 0): there is a joint."""
    X = X % LONG
    if (floor, k, X) not in _ends:
        if hsh(floor, k, X, 9) < .16 and k and ends(floor, k - 1, X) != (0, 0):
            q = (0, 0)
        else:
            under = ends(floor, k - 1, X) if k else (9, 9)
            for t in range(30):
                q = (.18 + .32 * hsh(floor, k, X, t, 1), .18 + .32 * hsh(floor, k, X, t, 2))
                if abs(q[0] - under[0]) > .09 and abs(q[1] - under[1]) > .09:
                    break
        _ends[floor, k, X] = q
    return _ends[floor, k, X]


def bed(floor, k, X):
    """The height of the bed under course k: a little uneven inside a cell, level where cells meet."""
    J = JOINTS[floor]
    if k in (0, len(J) - 1):
        return J[k]
    i = math.floor(X + 1e-9)
    return J[k] + (hsh(floor, k, i % LONG, 5) - .5) * .040 * math.sin(math.pi * (X - i)) ** 2


def proud(key):
    d = hsh(*key, 91)
    return -.012 + .026 * d + (.020 if hsh(*key, 92) < .16 else 0)


def laid(floor, var, alt=0, hole=None, x=(-.5, .5)):
    """The blocks of one cell: (left, right, lo, hi, key, shut). hole: (x0, x1, h0, h1) that stays free of them."""
    out = []
    for k in range(len(JOINTS[floor]) - 1):
        a, b = ends(floor, k, var)[1], 1 - ends(floor, k, var + 1)[0]
        if b - a < .20 and a > 0 and b < 1:
            a = b
        spans = []
        if a > 0:
            spans.append((0, a, (floor, k, var % LONG), (False, True)))
        if b > a:
            n = 2 if b - a > .66 else 1
            m = a + (b - a) * (.40 + .20 * hsh(floor, k, var, alt, 7))
            for i, (p, q) in enumerate(((a, m), (m, b)) if n == 2 else ((a, b),)):
                spans.append((p, q, (floor, k, var, 10 + i, alt), (True, True)))
        if b < 1:
            spans.append((b, 1, (floor, k, (var + 1) % LONG), (True, False)))
        for p, q, key, shut in spans:
            rows = [(0, 1, key)]
            high = JOINTS[floor][k + 1] - JOINTS[floor][k]
            if all(shut) and high > .38 and hsh(*key, 71) < .45:  # two flat ones instead of a tall one
                t = .42 + .16 * hsh(*key, 72)
                rows = [(0, t, key + (1,)), (t, 1, key + (2,))]
            for r0, r1, key_ in rows:
                H = lambda u, r: bed(floor, k, var + u) * (1 - r) + bed(floor, k + 1, var + u) * r
                tilt = lambda u: (hsh(floor, k, (var % LONG + round(u, 3)) * 1.0, 6) - .5) * .030 if 0 < u < 1 else 0
                parts = [(p, q, None, None, shut)]
                if hole:  # beside it first: where cells meet, nothing may change
                    x0, x1, h0, h1 = hole[0] + .5, hole[1] + .5, hole[2], hole[3]
                    lo, hi = min(H(p, r0), H(q, r0)), max(H(p, r1), H(q, r1))
                    if hi > h0 + .02 and lo < h1 - .02 and q > x0 and p < x1:
                        parts = []
                        if p < x0:
                            parts.append((p, x0, None, None, (shut[0], True)))
                        if q > x1:
                            parts.append((x1, q, None, None, (True, shut[1])))
                        m0, m1 = max(p, x0), min(q, x1)
                        if lo < h0 - .05:
                            parts.append((m0, m1, None, h0, (True, True)))
                        if hi > h1 + .05:
                            parts.append((m0, m1, h1, None, (True, True)))
                for u0, u1, h0, h1, sh in parts:
                    if u1 - u0 < .045:
                        continue
                    t0, t1 = tilt(u0) if sh[0] else 0, tilt(u1) if sh[1] else 0
                    lo = tuple(H(u, r0) if h0 is None else h0 for u in (u0, u1))
                    hi = tuple(H(u, r1) if h1 is None else h1 for u in (u0, u1))
                    out.append(((u0 - .5 - t0, u0 - .5 + t0), (u1 - .5 - t1, u1 - .5 + t1), lo, hi, key_, sh))
    return out


def ager(var, floor):
    def age(x, h, c, joint):
        return weather(np.array(x + .5 + var), np.array(h), floor, np.asarray(c, float), joint)
    return age


def mortar(rects, var, floor, z=FACE - DEEP, m=None):
    for x0, x1, h0, h1 in rects:
        hs = [h0, .75, h1] if h0 < .5 and h1 > 1.2 and not floor else [h0, h1]
        P = np.array([(x, h, z) for h in hs for x in (x0, x1)])
        C = weather(P[:, 0] + .5 + var, P[:, 1], floor, np.tile(STONE * MORTAR, (len(P), 1)), True)
        surface(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(hs) - 1)], P[:, :2] / SPAN, m or mat(), C, np.tile((0, 0, 1.0), (len(P), 1)))


def wall(var, floor, alt=0, hole=None):
    s = Skin()
    lo, hi = JOINTS[floor][0], JOINTS[floor][-1]
    for a, b, l, h, key, shut in laid(floor, var, alt, hole):
        rock(s, a, b, l, h, key, shade_of(*key), FACE, proud(key), shut, ager(var, floor), var)
    s.put(mat())
    cells = [(-.5, .5, lo, hi)]
    if hole:
        cells = [q for q in ((-.5, hole[0], lo, hi), (hole[1], .5, lo, hi), (hole[0], hole[1], lo, hole[2]), (hole[0], hole[1], hole[3], hi)) if q[1] - q[0] > .01 and q[3] - q[2] > .01]
    mortar(cells, var, floor)
    top = np.array([(x, h, FACE - .02 - o) for h, o in ((hi, 0), (hi + .05 + LOW, .16)) for x in (-.5, .5)])  # (it runs on a little behind what stands on it, and under a roof)
    surface(top, [(0, 1, 3, 2)], top[:, :2] / SPAN, mat(), np.tile(STONE * MORTAR, (4, 1)), np.tile((0, 0, 1.0), (4, 1)))


# ---- blocks that stand by themselves ------------------------------------------------------------------------------------------------------------
DIRS = {'r': (0, 1), 'l': (0, -1), 't': (1, 1), 'b': (1, -1), 'f': (2, 1), 'k': (2, -1)}


def block(x0, x1, y0, y1, z0, z1, key, tone=None, show='ftlr', e=.022, rough=.010, age=None, gone='', shift=None, wide=1.0):
    """A squared stone with worn edges. show: the sides that are made; gone: sides of which only the worn edges are;
    shift: bends it; wide: how much of a unit one of x is after that."""
    d = lambda *k: hsh(*key, *k) - .5
    tone = shade_of(*key) if tone is None else np.asarray(tone, float)
    lim = np.array(((x0, x1), (y0, y1), (z0, z1)), float)
    ds = [DIRS[c] for c in show]
    ee = np.minimum(e, (lim[:, 1] - lim[:, 0]) * .35)
    span, off = SPAN, np.array((d(1), d(2))) * 7
    V, at = [], {}
    for (ax, sg) in ds:
        u, v = [i for i in range(3) if i != ax]
        for su in (-1, 1):
            for sv in (-1, 1):
                s = np.zeros(3, int)
                s[ax], s[u], s[v] = sg, su, sv
                p = np.array([lim[i][(s[i] + 1) // 2] for i in range(3)])
                j = np.array([d(*(int(q) + 2 for q in s), 7 + i) for i in range(3)]) * 2 * rough
                j[[i for i in range(3) if (i, int(s[i])) not in ds]] = 0  # (what goes on in the next piece stays where it is)
                p = p + j
                n = np.zeros(3)
                n[ax] = sg
                for i in (u, v):
                    if (i, int(s[i])) in ds:
                        p[i] -= s[i] * ee[i]
                        n[i] += .28 * s[i]
                c = tone * (1.16 if ax == 1 and sg > 0 else .6 if ax == 1 else 1.03 if s[1] > 0 else .84) * (1 + .10 * d(int(s[0]) + 2, int(s[1]) + 2, int(s[2]) + 2, 5))
                q = shift(p) if shift else p
                uv = {0: (p[2], p[1]), 1: (p[0] * wide, p[2]), 2: (p[0] * wide, p[1])}[ax]
                at[(ax, sg), int(s[0]), int(s[1]), int(s[2])] = len(V)
                V.append((q, n / np.linalg.norm(n), c, np.array(uv) / span + off + ax * .37))
    fs = []
    for (ax, sg) in ds:
        if any(DIRS[c] == (ax, sg) for c in gone):
            continue
        u, v = [i for i in range(3) if i != ax]
        q = []
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            s = [0, 0, 0]
            s[ax], s[u], s[v] = sg, su, sv
            q.append(at[((ax, sg), *s)])
        fs.append(q)
    for i, a in enumerate(ds if e else []):
        for b in ds[i + 1:]:
            if a[0] == b[0]:
                continue
            w = 3 - a[0] - b[0]
            q = []
            for who, sw in ((a, -1), (a, 1), (b, 1), (b, -1)):
                s = [0, 0, 0]
                s[a[0]], s[b[0]], s[w] = a[1], b[1], sw
                q.append(at[(who, *s)])
            fs.append(q)
            for c in ds[i + 1:]:
                if c[0] == w and ds.index(c) > ds.index(b):
                    s = [0, 0, 0]
                    for t in (a, b, c):
                        s[t[0]] = t[1]
                    fs.append([at[(t, *s)] for t in (a, b, c)])
    C = np.array([v[2] for v in V])
    P = np.array([v[0] for v in V])
    if age:
        C = age(P, C)
    surface(P, fs, [v[3] for v in V], mat(), C, [v[1] for v in V])


def extruded(prof, x0, x1, key, tone, shut='lr', side=.92):
    """An outline (out, up), drawn along x. Smooth. shut: which ends are closed."""
    p = np.array(prof, float)
    t = np.gradient(p, axis=0)
    n = np.c_[-t[:, 1], t[:, 0]]
    n = n if n[len(n) // 2, 0] > 0 else -n
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    k, off = len(p), hsh(*key, 3) * 7
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    P = np.array([(x, b, a) for x in (x0, x1) for a, b in p])
    N = np.array([(0, m[1], m[0]) for _ in (0, 1) for m in n])
    C = np.array([tone * (.80 + .35 * j / (k - 1)) for _ in (0, 1) for j in range(k)])
    surface(P, [(j, k + j, k + j + 1, j + 1) for j in range(k - 1)], np.c_[P[:, 0], np.tile(arc, 2)] / SPAN + off, mat(shade=.35), C, N)
    back = [(p[0][0] - .06, p[-1][1])]
    for x, sg, c in ((x0, -1, 'l'), (x1, 1, 'r')):
        if c in shut:
            q = np.array([(x, b, a) for a, b in list(map(tuple, p)) + back])
            surface(q, [tuple(range(len(q)))], q[:, [2, 1]] / SPAN + off, mat(shade=.35), np.r_[C[:k] * side, [tone * side * .54]], np.tile((sg, 0, 0.0), (len(q), 1)))


# ---- the foot ------------------------------------------------------------------------------------------------------------------------------------
FOOT = .115  # how far the footing stands out below


def batter(p):
    """The footing leans back as it goes up."""
    q = np.array(p, float)
    q[2] -= .055 * min(max(p[1], 0) / .42, 1.3) if p[2] > FACE else 0
    return q


def wet(var):
    def age(P, C):
        C = weather(P[:, 0] + .5 + var, P[:, 1], 0, C)
        top = smooth(.38, .47, P[:, 1]) * .60 * np.clip(AH.line(P[:, 0] + var, 305, .25) * 1.6 + .1, 0, 1)
        return mix(C, STONE * MOSS * 1.15, top)
    return age


def plinth(var, x0=-.5, x1=.5):
    """Two courses of great blocks, leaning back, the upper ones weathered to a slope."""
    for r, (h0, h1, off) in enumerate(((-.02, .235, 0), (.235, .455, .5))):
        z = FACE + FOOT - .012 * r
        q = .04 + .30 * (hsh(var % 4, r, 401) - .5)
        a = [x0] + [q] * (x0 + .15 < q < x1 - .15 and hsh(var % 4, r, 402) < .8) + [x1]
        # (a joint at the border of every other cell, or the blocks would be endless)
        for i, (p, q) in enumerate(zip(a, a[1:])):
            at_l = p > x0 or x0 > -.5 or (var + r) % 2 == 0
            at_r = q < x1 or x1 < .5 or (var + 1 + r) % 2 == 0
            key = (402 + r, round((var + (0 if p == x0 and not at_l else 1 if q == x1 and not at_r else .5 + i * .1)) * 10) % 40)
            block(p + (.010 if at_l else 0), q - (.010 if at_r else 0), h0, h1 - .014, FACE - .05, z, key, show='ft' + 'l' * at_l + 'r' * at_r, e=.030 if r == 0 else .038, rough=.012, shift=batter, age=wet(var), gone='' if r else 't')
    P = np.array([(x, h, FACE + FOOT - .045 - .055 * h / .42) for h in (-.02, .43) for x in (x0, x1)])
    surface(P, [(0, 1, 3, 2)], P[:, :2] / SPAN, mat(), weather(P[:, 0] + var, P[:, 1], 0, np.tile(STONE * MORTAR, (4, 1)), True), np.tile((0, 0, 1.0), (4, 1)))


QUOIN = .056  # how far the stones of a corner stand before the walls


def corner(floor, which=''):
    """Great stones, long and short in turn, round the corner of a house. which: _se both walls are seen, _sw only the southern one, _ne only the eastern
    one, '' no wall at all (the opened house: a post)."""
    J = JOINTS[floor]
    r = FACE + QUOIN
    for k in range(len(J) - 1):
        key = (500 + floor, k)
        l, m = (.62, .36)[:: 1 if (k + floor) % 2 else -1]
        l, m = l + .10 * (hsh(*key, 1) - .5), m + .08 * (hsh(*key, 2) - .5)
        x0, x1, z0, z1 = {'_se': (-l, r, -m, r), '': (-r, r, -r, r), '_sw': (-r, l, -r, r), '_ne': (-r, r, -r, m)}[which]
        o = .010 * (hsh(*key, 3) - .5)
        def age(P, C):
            return weather(np.full(len(P), k * .37), P[:, 1], floor, C)
        block(x0, x1 + (o if which != '_sw' else 0), J[k] + .009, J[k + 1] - .009, z0, z1 + (o if which != '_ne' else 0), key, shade_of(*key) * 1.06, 'frlkt', .034, .011, age, 't')
    c = r - .035
    x0, x1, z0, z1 = {'_se': (-.30, c, -.30, c), '': (-c, c, -c, c), '_sw': (-c, .30, -c, c), '_ne': (-c, c, -c, .30)}[which]
    block(x0, x1, J[0], J[-1], z0, z1, (9, 9), STONE * MORTAR, 'fr', .0, .0)


def plinth_corner():
    r = FACE + FOOT + .030
    def lean(p):
        q = np.array(p, float)
        k = .060 * min(max(p[1], 0) / .42, 1.3)
        for i in (0, 2):
            q[i] -= k * (1 if p[i] > 0 else 0)
        return q
    for i, (h0, h1) in enumerate(((-.02, .235), (.235, .475))):
        l, m = ((.52, .34), (.34, .52))[i]
        block(-l, r, h0, h1 - .012, -m, r, (520, i), shade_of(520, i) * 1.04, 'frlkt', .040, .010, lambda P, C: wet(0)(P * (1, 1, 0), C), '' if i else 't', shift=lean)


# ---- openings ------------------------------------------------------------------------------------------------------------------------------------
def doors():
    import doors_kit3
    return doors_kit3


def without_stone(make, half):
    """What make() adds, less its stone (the wall's own blocks take its place) and what stands behind the jambs, further than `half` from the middle."""
    p = PARTS[core._now[-1]]
    n, u = len(p.f), len(p.uv)
    make()
    v = np.concatenate([np.asarray(q, float).reshape(-1, 3) for q in p.v])
    f, m, s, uv, k = [], [], [], [], u
    for i in range(n, len(p.f)):
        q = len(p.f[i])
        x = np.array([v[j][0] for j in p.f[i]])
        if p.m[i]['layer'] != LAYERS['face_stone']['layer'] and np.abs(x).min() < half - .001:
            f.append(p.f[i]), m.append(p.m[i]), s.append(p.s[i]), uv.extend(p.uv[k:k + q])
        k += q
    p.f[n:], p.m[n:], p.s[n:], p.uv[u:] = f, m, s, uv


DRESSED = STONE * 1.10  # the stones round an opening were chosen and cut with more care


def jambs(a, h0, h1, n, deep, key, wide=(.168, .205), proud_=.046, age=None):
    """The sides of an opening: long and short stones in turn."""
    for sg in (-1, 1):
        x, w = sg * (a + .018), sg * (a + wide[0] - .02)
        P = np.array([(x, h, z) for h in (h0, h1) for z in (FACE - deep, FACE + proud_ - .022)] + [(q, h, FACE + proud_ - .022) for h in (h0, h1) for q in (x, w)])
        surface(P, [(0, 1, 3, 2), (4, 5, 7, 6)], (P[:, :2] + P[:, 2:]) / SPAN, mat(), np.tile(STONE * MORTAR, (8, 1)), [(-sg, 0, 0)] * 4 + [(0, 0, 1)] * 4)  # what the joints let see
        for i in range(n):
            y0, y1 = h0 + (h1 - h0) * (i + .10 * (hsh(*key, i, sg, 1) - .5) * (0 < i)) / n, h0 + (h1 - h0) * (i + 1 + .10 * (hsh(*key, i + 1, sg, 1) - .5) * (i + 1 < n)) / n
            w = wide[(i + (sg > 0)) % 2] + .02 * (hsh(*key, i, sg, 2) - .5)
            x0, x1 = sorted((sg * a, sg * (a + w)))
            k = (*key, i, sg + 3)
            block(x0, x1, y0 + .006, y1 - .006, FACE - deep, FACE + proud_ + .008 * (hsh(*k, 4) - .5), k, shade_of(*k) * .55 + DRESSED * .5, 'flr', .020, .006, age)
            if i < n - 1:  # (a joint must not let see into the stone below it)
                Q = np.array([(x0 + .01, y1 - .008, FACE - .05), (x0 + .01, y1 - .008, FACE + proud_ - .018), (x1 - .01, y1 - .008, FACE + proud_ - .018), (x1 - .01, y1 - .008, FACE - .05)])
                surface(Q, [(0, 1, 2, 3)], Q[:, [0, 2]] / SPAN, mat(), np.tile(STONE * MORTAR, (4, 1)), np.tile((0, 1.0, 0), (4, 1)))


WIN = .085  # how much deeper than in other walls a window stands


def window(var, floor):
    """A window, deep in the wall between dressed stones, one great lintel over it, a sloped sill."""
    D = doors()
    a, h, y = D.WIN_W / 2, D.WIN_H, .71 if floor else .98
    key = (600 + floor, var)
    head = JOINTS[floor][-2]
    wall(var, floor, hole=(-a - .15, a + .15, y - .105, head))
    D.LOW[0] = True  # (its bars stand so deep that nobody sees their worn edges)
    moved(lambda: without_stone(lambda: D.STYLES['castlestone']['_window'](D.Set('faces')), a), (0, y, FACE - WIN))
    D.LOW[0] = False
    x1, y0, y1, z = a - .04, y + .04, y + h - .04, FACE - WIN - .072
    for u0, u1, v0, v1 in [(x1 * t - .004, x1 * t + .004, y0, y1) for t in (-2 / 3, -1 / 3, 1 / 3, 2 / 3)] + [(-x1, x1, y0 + (y1 - y0) * t - .004, y0 + (y1 - y0) * t + .004) for t in (.19, .40, .81)]:
        D.flat([(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)], D.toned(D.Set('faces').iron, .9))  # the leads of its panes
    P = np.array([(x, q, FACE - .27) for q in (y - .1, head) for x in (-a - .1, a + .1)])
    surface(P, [(0, 1, 3, 2)], P[:, :2], mat(), np.tile((.02, .02, .02), (4, 1)), np.tile((0, 0, 1.0), (4, 1)))
    jambs(a - .012, y - .01, y + h, 3, .20, key)
    block(-a - .205, a + .205, y + h - .014, head - .008, FACE - .20, FACE + .052, (*key, 1), DRESSED * (.94 + .16 * hsh(*key, 7)), 'ftlr', .026, .009)
    slope = lambda p: np.array((p[0], p[1] - (.022 if p[2] > FACE and p[1] > y - .06 else 0), p[2]))
    block(-a - .215, a + .215, y - .105, y + .004, FACE - .20, FACE + .105, (*key, 2), DRESSED * 1.08, 'ftlr', .018, .006, shift=slope)


def arch(a, y, high, z0, z1, n, key):
    """A flat curve of wedge stones over an opening from -a to a; y: how high its middle lies."""
    R_, c = 1.30, y - 1.30  # its middle point
    reach = math.asin((a + .10) / R_)
    for i in range(n):
        t0, t1 = -reach + 2 * reach * i / n, -reach + 2 * reach * (i + 1) / n
        k = (*key, i)
        mid = i == n // 2
        up = high + (.030 if mid else .012 * (hsh(*k, 1) - .5))
        def bend(p, t0=t0, t1=t1):
            t = t0 + (t1 - t0) * p[0]
            r = R_ + p[1]
            return np.array((math.sin(t) * r, c + math.cos(t) * r, p[2]))
        g = .008 / (R_ * (t1 - t0))
        block(g, 1 - g, 0, up, z0, z1 + (.022 if mid else 0), k, shade_of(*k) * .5 + DRESSED * .55, 'ftlr', .016, .0, shift=bend, wide=R_ * (t1 - t0))


def door(opened, var=0):
    """The way in: the approved leaf, frame and steps between great stones, under an arch."""
    D = doors()
    x0, x1, _, top = D.STONE_HOLES['door']
    s = Skin()
    for a, b, l, h, key, shut in laid(0, var, 0, (-.5, .5, -1, top + .02)):
        rock(s, a, b, l, h, key, shade_of(*key), FACE, proud(key), shut, ager(var, 0), var)
    s.put(mat())
    mortar([(-.5, x0, 0, top), (x1, .5, 0, top), (-.5, .5, top, G - LOW)], var, 0)
    P = np.array([(x, y, FACE - o) for y, o in ((G - LOW, .02), (G + .05, .16)) for x in (-.5, .5)])
    surface(P, [(0, 1, 3, 2)], P[:, :2] / SPAN, mat(), np.tile(STONE * MORTAR, (4, 1)), np.tile((0, 0, 1.0), (4, 1)))
    foot = lambda P, C: weather(P[:, 0] + var, P[:, 1], 0, C)
    for sg in (-1, 1):  # great feet
        a, b = sorted((sg * (x1 - .012), sg * (.5 + .035)))
        block(a, b, -.02, .47, FACE - .22, FACE + FOOT + .018, (700, sg + 3), DRESSED * .95, 'fltr', .034, .010, lambda P, C: wet(var)(P, C))
    jambs(x1 - .012, .47, 1.985, 4, .22, (701,), (.145, .195), .050, foot)
    arch(x1, top - .012, .225, FACE - .22, FACE + .055, 7, (702,))
    def hung():
        D.STYLES['castlestone']['_frame'](D.Set('faces'))
        moved(lambda: D.plank(D.Set('faces')), D.ABOUT['castlestone']['door']['hinge'], -90 if opened else 0)
        z, m = (-.40, glow('B', level=.16)) if opened else (-.24, old.surface((.03, .02, .012)))
        add([(x0, D.SILL, z), (x1, D.SILL, z), (x1, top, z), (x0, top, z)], [[0, 1, 2, 3]], [(.5, .5)] * 4, m, False)
    moved(hung, (0, 0, FACE - .02))
    torch(.47 if EAST[0] else .58, 1.34, FACE + .045)  # (what stands out looks further left on a wall to the south, further right on one to the east)


def shop(opened, var=0):
    D = doors()
    import old_pieces as OP
    lo, hi = .398, 2.075
    for a, b in ((-.5, -.455), (.455, .5)):
        block(a, b, PL, hi, FACE - .2, FACE + .02, (720, var, a > 0), DRESSED * .95, 'f' + ('r' if a < 0 else 'l'), .012, .0)
    block(-.5, .5, hi - .01, G - LOW, FACE - .2, FACE + .04, (721, 0), DRESSED, 'ft', .028, .0)
    plinth(var)
    P = np.array([(x, y, FACE - .05) for y in (PL, lo) for x in (-.5, .5)])
    surface(P, [(0, 1, 3, 2)], P[:, :2] / SPAN, mat(), np.tile(STONE * .5, (4, 1)), np.tile((0, 0, 1.0), (4, 1)))
    moved(lambda: (D.shop if opened else D.shop_shut)(D.Set('faces')), (0, 0, OP.FACE['castlestone'] - INSET))


def upper_door(var=0):
    D = doors()
    a, h = .38, 1.75
    wall(var, 1, hole=(-.5, .5, -LOW, h + .23))
    mortar([(-.5, -a, -LOW, h), (a, .5, -LOW, h), (-.5, .5, h, h + .23)], var, 1)
    jambs(a, -LOW + .01, h, 5, .2, (740,), (.118, .118))
    block(-.5, .5, h - .01, h + .22, FACE - .2, FACE + .05, (741, 0), DRESSED, 'ftlr', .026, .008)
    def hung():
        D.balcony_frame(D.Set('faces'))
        moved(lambda: D.balcony(D.Set('faces')), (D.HINGE[0], 0, D.HINGE[2]))
    moved(hung, (0, 0, FACE - .012))


# ---- the parapet ---------------------------------------------------------------------------------------------------------------------------------
OVER, THICK = .115, .30  # how far it stands before the wall, how thick it is
SILL_, TOPS = .30, .68  # how high the gaps and the merlons are, over the roof


def rim(var, back=False):
    """The edge of the roof, one merlon to a cell. back: at the far side, where its inner face looks at the camera."""
    zf = -(FACE + OVER - THICK) if back else FACE + OVER
    z0 = zf - THICK
    s = Skin()
    lo = -.02 if back else -.045
    q = .5 + .22 * (hsh(var, 801, back) - .5) - .5  # the joint in the course under the gaps
    def age(x, h, c, joint):
        return mix(np.asarray(c, float), STONE * DAMP * (.62, .66, .58), .55 * float(1 - smooth(-.02, .16, h)) * (.35 + .65 * (abs(x) > .25)))  # (rain comes through the gaps and stands on the ledge)
    for a, b, shut, key in ((-.5, q, (False, True), (810 + back, var % 4)), (q, .5, (True, False), (810 + back, (var + 1) % 4))):
        rock(s, (a, a), (b, b), (lo, lo), (SILL_, SILL_), key, shade_of(*key), zf, .0, shut, age, var)
    s.put(mat())
    mortar([(-.5, .5, lo - .03, SILL_)], var, 1, zf - DEEP)
    if not back:
        z = FACE + .018  # a smooth band behind the corbels: they must be read from far off, and end over the lintels of the top windows (JOINTS[1][-2])
        P = np.array([(x, y, z + (.012 if y > -.42 else 0)) for y in (-.445, -.415, -.10) for x in (-.5, .5)])
        surface(P, [(0, 1, 3, 2), (2, 3, 5, 4)], P[:, :2] / SPAN + var, mat(shade=.3), DRESSED * np.array((.80, .80, .62, .62, .20, .20))[:, None], np.tile((0, 0, 1.0), (6, 1)))
        for x in (-.25, .25):
            extruded([(z, -.415), (z + .105, -.390), (z + .175, -.285), (z + .175, -.10)], x - .105, x + .105, (820, 0, 0), DRESSED * 1.16, side=.50)
        j = (.0, None)[var % 2]  # (long stones: a joint in every other cell)
        for a, b, sh in (((-.5, j, 'r'), (j, .5, 'l')) if j is not None else ((-.5, .5, ''),)):
            block(a + (.006 if 'l' in sh else 0), b - (.006 if 'r' in sh else 0), -.110, -.030, FACE - .02, FACE + OVER + .085, (831, 0), DRESSED * 1.10, 'ft' + sh, .022, .0)
    m = .275  # half a merlon
    for a, b, sh, key in ((-.5, -m, 'f', (840, var % 4)), (m, .5, 'f', (840, (var + 1) % 4))):  # the gaps have a sill of their own
        block(a - .04 * (a > 0), b + .04 * (b < 0), SILL_ - .02, SILL_ + .045, z0 - .02, zf + .030, key, DRESSED * (.92 + .16 * hsh(*key, 3)), 'ft', .016, .0)
    k = (850 + back, var)
    y1, y2 = SILL_ + .175, TOPS
    block(-m, m, SILL_ - .01, y1 - .006, z0, zf, (*k, 0), shade_of(*k, 0), 'flr', .026, .007)
    c = (.09, -.10, .06, -.05)[var % 4]
    if var % 2:
        block(-m, m, y1 + .004, y2, z0, zf + .003, (*k, 1), shade_of(*k, 1), 'flr', .024, .007)
    else:
        block(-m, c - .006, y1 + .004, y2, z0, zf + .004, (*k, 1), shade_of(*k, 1), 'fl', .024, .007)
        block(c + .006, m, y1 + .004, y2, z0, zf - .004, (*k, 2), shade_of(*k, 2), 'fr', .024, .007)
    block(-m + .02, m - .02, SILL_, y2 + .01, z0 + .02, zf - .022, (9, 9), STONE * MORTAR * 1.7, 'flr', 0, 0)
    coping(-m - .035, m + .035, y2, z0 - .035, zf + .040, (*k, 3))


def coping(x0, x1, y, z0, z1, key, high=.085, lip=.050, all_=False):
    """A weathered cap: a slab with a slope to each side."""
    tone = DRESSED * (.98 + .14 * hsh(*key, 1))
    block(x0, x1, y, y + lip, z0, z1, key, tone, 'flr' + 'k' * all_, .014, .0)
    e = .0
    g = min(x1 - x0, z1 - z0) / 2 * .86
    long_ = x1 - x0 >= z1 - z0
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    ridge = [(x0 + g, cz), (x1 - g, cz)] if long_ else [(cx, z1 - g), (cx, z0 + g)]
    P = [(x0 + e, y + lip - .002, z1 - e), (x1 - e, y + lip - .002, z1 - e), (x1 - e, y + lip - .002, z0 + e), (x0 + e, y + lip - .002, z0 + e)] + [(a, y + lip + high, b) for a, b in ridge]
    fs = [((0, 1, 5, 4), (0, .87, .5)), ((1, 2, 5), (.5, .87, 0)), ((2, 3, 4, 5), (0, .87, -.5)), ((3, 0, 4), (-.5, .87, 0))]
    for f, n in fs:
        q = np.array([P[i] for i in f])
        t = np.array([tone * (1.12 if i > 3 else .92) for i in f])
        t = mix(t, STONE * MOSS * 1.2, [(.0 if i > 3 else .45 * (hsh(*key, i, 9) > .55)) for i in f])
        surface(q, [tuple(range(len(f)))], q[:, [0, 2]] / SPAN + hsh(*key, 5) * 5, mat(), t, np.tile(np.array(n) / np.linalg.norm(n), (len(f), 1)))


def pier():
    """The corner of the parapet: a stout post on three steps, higher than the merlons."""
    o = FACE + OVER
    for i, (y0, y1, r) in enumerate(((-.43, -.30, FACE + .085), (-.30, -.155, FACE + .150), (-.155, -.040, o + .085))):
        block(-.24, r, y0 + .004, y1 - .004, -.24, r, (900, i), shade_of(900, i) * .5 + DRESSED * .55, 'fr' + 't' * (i == 2), .024, .006)
    r, d = o + .032, .46
    ys = [-.04, .20, .45, .67, .88]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        k = (901, i)
        block(r - d, r, a + .005, b - .005, r - d, r, k, shade_of(*k) * .8 + DRESSED * .22, 'frlk', .030, .008)
    c = STONE * MORTAR
    block(r - d + .03, r - .03, -.03, .87, r - d + .03, r - .03, (902, 0), c, 'frlk', .0, .0)
    coping(r - d - .045, r + .045, .88, r - d - .045, r + .045, (903, 0), .17, .065, True)


# ---- the roof -------------------------------------------------------------------------------------------------------------------------------------
EDGE = .25  # from the border of a roof to where its paving begins
TILES = np.array((.62, .195, .105))
BOND = ((-.5, 0, .5), (-.5, -.25, .25, .5), (-.5, 0, .5), (-.5, -.25, .25, .5))  # where the bricks of a cell's four rows end


def bricks(k, sides='', tone=None, name='face_castle'):
    """A cell of a flat roof, laid with squared stone bricks (owner, 2026-12-27: "all stone", "bricks"), half a cell long, each row over the joints
    of the one before; it runs on into any cell beside it. sides: where a parapet stands; tone: brick -> its colour."""
    tone = tone or (lambda *key: shade_of(*key) * .40 + STONE * .68)
    span = LAYERS[name]['span']
    x0, x1, z0, z1 = (-.5 + EDGE * ('nx' in sides), .5 - EDGE * ('px' in sides), -.5 + EDGE * ('py' in sides), .5 - EDGE * ('ny' in sides))
    P = np.array([(-.5, -.030, -.5), (.5, -.030, -.5), (.5, -.030, .5), (-.5, -.030, .5)])
    surface(P, [(0, 1, 2, 3)], P[:, [0, 2]] / span, mat(name), np.tile(tone(940) * .62, (4, 1)), np.tile((0, 1.0, 0), (4, 1)))  # (a dark joint thinner than a pixel is drawn as dots)
    for j, ends_ in enumerate(BOND):
        for i, (a, b) in enumerate(zip(ends_, ends_[1:])):
            c, d = -.5 + j * .25, -.25 + j * .25
            across = len(ends_) == 4 and i in (0, 2)  # half a brick: its other half lies in the next cell, and looks the same in every cell
            key = (940, j) if across else (941, k, j, i)
            g, h = (0 if across and i == 0 else .009), (0 if across and i == 2 else .009)
            a, b, c, d = max(a, x0) + g, min(b, x1) - h, max(c, z0) + .009, min(d, z1) - .009
            if b - a < .04 or d - c < .04:
                continue
            lean = np.array(((hsh(*key, 5) - .5) * .09, 1, (hsh(*key, 6) - .5) * .09))
            y = .006 * (hsh(*key, 7) - .5)
            P = np.array([(a, y, c), (b, y, c), (b, y, d), (a, y, d)])
            own = mix(np.mean([tone(941, 0, n, n % 3) for n in range(9)], 0), tone(*key), .25) if across else tone(*key)  # (a brick that comes back in every cell must not stand out)
            C = np.tile(own * (.94 + .16 * hsh(*key, 4)), (4, 1))
            for q, (x, _, z) in enumerate(P):  # damp and moss towards the parapet
                far = min([9] + [w for n, w in (('nx', x - x0), ('px', x1 - x), ('py', z - z0), ('ny', z1 - z)) if n in sides])
                C[q] = mix(C[q], tone(940) * MOSS * 1.5, .22 * float(1 - smooth(.0, .30, far)))
            uv = P[:, [0, 2]] + ((1.0, 0) if across and i == 0 else (0, 0))  # (the picture runs on over the border)
            surface(P, [(0, 1, 2, 3)], uv / span + (hsh(*key, 1) * 5, hsh(*key, 2) * 5), mat(name), C, np.tile(lean / np.linalg.norm(lean), (4, 1)))


FIELD = np.array((.560, .520, .455))  # the warm grey of a fieldstone house, times the picture


def field_roof(pieces, kit, done):
    """The flat roofs of the fieldstone houses, laid with the same bricks in their own grey."""
    tone = lambda *key: FIELD * (.82 + .32 * hsh(*key, 201)) * (WARM if hsh(*key, 202) < .15 else 1.0)
    for i in [i for i in kit if i.startswith('roofs_flat_fieldstone/flat_deck')]:
        kit[i].update(mesh=['flat_deck_field_' + c for c in 'abcd'], walk=True)
    for k, c in enumerate('abcd'):
        pieces['flat_deck_field_' + c] = lambda k=k: bricks(k, '', tone)
        done['flat_deck_field_' + c] = 'fieldstone'


# ---- the chimney (and the pointed roof of the city wall's towers) ------------------------------------------------------------------------------------------------------------------
def ring(r, a, y):
    return np.array((r * math.sin(a), y, r * math.cos(a)))


def cone(r, y, high, rows):
    """A pointed roof of plain red tiles: each row laps over the one below, its eaves a little flatter."""
    prof = lambda t: (r * (1 - t) ** 1.12, y + high * t)  # share of the way up
    s = Skin()
    U = LAYERS['face_slate']['span']
    m = mat('face_slate', .45)
    arc = [math.radians(45 + a) for a in range(-120, 121, 20)]
    under = np.array([ring(max(prof(t)[0] - .008, .002), a, prof(t)[1] + .004) for t in (.0, .32, .66, .97) for a in arc])  # (the dark between the tiles)
    n = len(arc)
    surface(under, [(q * n + i, q * n + i + 1, q * n + n + i + 1, q * n + n + i) for q in range(3) for i in range(n - 1)], under[:, :2], m, np.tile(TILES * .30, (len(under), 1)), [ring(.8, a, .6) for _ in range(4) for a in arc])
    for j in range(rows):
        t0, t1 = j / rows, min(1.0, (j + 1.28) / rows)
        (r0, y0), (r1, y1) = prof(t0), prof(t1)
        n = max(9, round(math.tau * r0 / .255))
        for i in range(n):
            a0, a1 = math.tau * (i + .5 * (j % 2)) / n, math.tau * (i + 1 + .5 * (j % 2)) / n
            if math.cos((a0 + a1) / 2 - math.radians(45)) < -.45:
                continue  # (behind)
            k = (991, i, j)
            b = hsh(*k, 1)
            c = TILES * (.70 + .55 * b) * (1 + np.array((.0, .10, .16)) * (hsh(*k, 2) - .3)) * ((.55, .62, .70) if hsh(*k, 3) < .10 else (1, 1, 1))
            drop = .022 * (hsh(*k, 4) - .5) + (.020 if j == 0 else 0)
            lift, g = .040, .012 / max(r0, .1)
            up = math.atan2(r0 - r1, y1 - y0)
            nor = lambda a: ring(math.cos(up), a, math.sin(up)) + ring(.05 * (hsh(*k, 5) - .5), a + 1.57, 0)
            pts = [ring(r0 + lift * .9, a, y0 - drop + lift * .4) for a in (a0 + g, a1 - g)] + [ring(max(r1, .004), a, y1) for a in (a1 - g, a0 + g)]
            uv = [np.array((a, b_)) / U + np.array((hsh(*k, 6), hsh(*k, 7))) * 5 for a, b_ in ((0, 0), (.23, 0), (.23, .33), (0, .33))]
            low = [ring(r0 - .02, a, y0 - drop + .0) for a in (a0 + g, a1 - g)]
            s.add([(p, nor((a0 + a1) / 2), c * q, u) for p, q, u in zip(pts, (1.08, 1.08, .62, .62), uv)] + [(p, ring(.9, (a0 + a1) / 2, -.3), c * .30, uv[0]) for p in low], [[0, 1, 2, 3], [4, 5, 1, 0]])
    s.put(m)
    top = y + high  # its spike
    iron = mat('face_adobe', .4)
    for (r0, y0), (r1, y1) in zip([(.075, -.10), (.05, .03), (.075, .09), (.022, .16)], [(.05, .03), (.075, .09), (.022, .16), (.006, .52)]):
        P = [ring(q, math.tau * i / 6, top + h) for i in range(6) for q, h in ((r0, y0), (r1, y1))]
        N = [ring(1, math.tau * i / 6, .3) for i in range(6) for _ in (0, 1)]
        surface(P, [(2 * i, (2 * i + 2) % 12, (2 * i + 3) % 12, 2 * i + 1) for i in range(6)], np.tile((.3, .3), (12, 1)), iron, np.tile((.085, .080, .078), (12, 1)), np.array(N) / 1.044)


def stack():
    """A chimney of the same stone, with two clay pots."""
    w, d = .36, .25
    for i, (a, b, o) in enumerate(((-.03, .26, .045), (.26, .55, 0), (.55, .84, 0), (.84, 1.12, 0))):
        j = (.06, -.10, .12, -.04)[i]
        for p, q, sh in ((-w - o, j, 'l'), (j, w + o, 'r')):
            block(p + (.006 if sh == 'r' else 0), q - (.006 if sh == 'l' else 0), a + .006, b - .006, -d - o, d + o, (995, i, sh == 'r'), shade_of(995, i, sh == 'r') * .8 + DRESSED * .22, 'f' + sh, .024, .006)
    block(-w + .02, w - .02, 0, 1.12, -d + .02, d - .02, (996, 0), STONE * MORTAR, 'fr', .0, .0)
    block(-w - .045, w + .045, 1.12, 1.22, -d - .045, d + .045, (997, 0), DRESSED * .92, 'ftrl', .020, .0)
    block(-w - .005, w + .005, 1.22, 1.30, -d - .005, d + .005, (998, 0), DRESSED * 1.02, 'ftrl', .026, .0)
    for x in (-.17, .17):
        AH.turned_clay([(.115, 1.29), (.100, 1.36), (.092, 1.56), (.118, 1.585), (.112, 1.63), (.078, 1.62), (.068, 1.50)], x, 0, 8, AH.CLAY, x + 1, (.7, .95, .85, .75, .55, .22, .05))


# ---- the owner's models -----------------------------------------------------------------------------------------------------------------------------------
_pic = {}


def picture(array, layer, per, fine):
    if (array, layer, fine) not in _pic:
        import bpy  # (not Pillow: Blender's own Python has none on every machine)
        t = 4096 // per
        im = bpy.data.images.load(os.path.join(core.ROOT, 'assets', 'world3d', 'library', array + '_albedo.png'))
        im.colorspace_settings.name = 'Non-Color'
        whole = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
        im.pixels.foreach_get(whole)
        whole = whole.reshape(im.size[1], im.size[0], im.channels)[::-1, :, :3]
        bpy.data.images.remove(im)
        part = whole[layer // per * t:layer // per * t + t, layer % per * t:layer % per * t + t].astype(float)
        n = t // fine
        _pic[array, layer, fine] = part[:n * fine, :n * fine].reshape(n, fine, n, fine, 3).mean((1, 3)) ** 2.2
    return _pic[array, layer, fine]


def painted(P, N, uv, F, array, layer, at, turn, scale, split=0.0, bright=1.0, fire=False, flat=.3, fine=4):
    """A model whose picture is in another array: a house can't have a third one, so its colours go into its corners. split: faces over which the picture
    changes by more than this are halved, down to a finger's breadth. fire: what glows in it shines with the lamps."""
    pic = picture(array, layer, 4 if array in ('models_big', 'models_fine') else 8, fine)
    n = pic.shape[0]
    get = lambda t: pic[min(int(t[1] % 1 * n), n - 1), min(int(t[0] % 1 * n), n - 1)]
    tris = [[(P[i], N[i], uv[i]) for i in f] for f in F]
    out = []
    while tris:
        t = tris.pop()
        c = [get(q[2]) for q in t]
        L = [np.linalg.norm(t[i][0] - t[(i + 1) % 3][0]) for i in range(3)]
        i = int(np.argmax(L))
        if split and L[i] > .10 and max(np.abs(c[a] - c[b]).max() for a, b in ((0, 1), (1, 2), (2, 0))) > split:
            a, b, d = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            m = tuple((p + q) / 2 for p, q in zip(a, b))
            tris += [[a, m, d], [m, b, d]]
            continue
        out.append(t)
    a = math.radians(turn)
    M = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    V, NN, C, fs, shine = [], [], [], [], []
    for t in out:
        mid = sum(q[2] for q in t) / 3
        c = [get(q[2] * .72 + mid * .28) * (1 - flat) + get(mid) * flat for q in t]
        k = len(V)
        V += [q[0] @ M * scale + at for q in t]
        NN += [q[1] @ M for q in t]
        hot = np.mean(c, 0)
        lit = fire and hot[0] > .22 and hot[0] > 3 * hot[2]
        (shine if lit and hsh(k, 3) < .36 else fs).append((k, k + 1, k + 2))
        C += [q * bright for q in c]
    ground = np.array((.60, .57, .53))  # (the mean of face_adobe)
    if fs:
        surface(V, fs, np.tile((.3, .3), (len(V), 1)), mat('face_adobe', .35), np.array(C) / ground, NN)
    if shine:
        add(V, [list(f) for f in shine], [(.5, .5)] * (3 * len(shine)), glow('B', level=1.0), False)


CUP = .425  # where the cup of the wall torch ends and its painted flame begins


def torch(x, y, z):
    """The owner's wall torch without its flame: a living one burns in it (KitHouse, WallLayer)."""
    from setkit.models import _load
    _, v, f, uv, layer, array = _load('torch_wall')
    P, T, F, k, N, c = [], [], [], 0, {}, 0
    key = lambda i: tuple(np.round(v[i], 3))
    for q in f:
        at, c = c, c + len(q)
        if np.mean([v[i][1] for i in q]) > CUP:
            continue
        n = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
        F += [(k, k + i, k + i + 1) for i in range(1, len(q) - 1)]
        for j, i in enumerate(q):
            P.append(i), T.append((uv[at + j][0], 1 - uv[at + j][1]))
            N[key(i)] = N.get(key(i), 0) + n  # (its light runs round it)
            k += 1
    N = np.array([N[key(i)] / max(np.linalg.norm(N[key(i)]), 1e-9) for i in P])
    painted(v[P], N, np.array(T), F, array, layer, np.array((x, y, z + .075)), 0, 1.0, bright=1.1, fire=True, fine=16, flat=.0)




# ---- the opened view, gables ----------------------------------------------------------------------------------------------------------------------------
def stub(kind, high=.36, x0=-.5, x1=.5):
    """What is left of a front wall while one looks into the rooms: its lowest blocks, broken off."""
    m = (x0 + x1) / 2 + .1 * (hsh(ord(kind[0]), 1) - .5) if x1 - x0 > .5 else x1
    for i, (a, b) in enumerate(((x0, m), (m, x1)) if m < x1 else ((x0, x1),)):
        k = (950, ord(kind[0]), i)
        block(a + .006, b - .006, 0, high - .02 * hsh(*k, 2), -.28, FACE + .02, k, None, 'ftlrk', .024, .006, lambda P, C: weather(P[:, 0], P[:, 1], 0, C))


def stub_door():
    P = [(-.5, .03, FACE + .05), (.5, .03, FACE + .05), (.5, .03, -.25), (-.5, .03, -.25)]
    surface(P, [(0, 1, 2, 3)], np.array(P)[:, [0, 2]] / SPAN, mat(), np.tile(DRESSED * .9, (4, 1)), np.tile((0, 1.0, 0), (4, 1)))
    for a, b in ((-.5, -.38), (.38, .5)):
        stub('door', .36, a, b)


def step(sg):
    """A low wall that goes up to a full one. sg -1: the full one is on the left."""
    for a, b, h in ((-.5, -.24, 1.70), (-.24, .02, 1.22), (.02, .28, .74), (.28, .5, .36)):
        stub('step', h, *((a, b) if sg < 0 else (-b, -a)))


def gable(own, at, up, planes):
    """The wall between two storeys and the slopes of a roof, one cell wide, its courses those of an upper storey. planes: z = a x + b y + c of the roof, in the old axes, seen from the south."""
    y = at[1] - .14
    under = [(a, a * at[0] + b * y + c + up) for a, b, c in planes]
    x0, x1 = own[0] - at[0], own[1] - at[0]
    foot = G - LOW + up
    var, s, high = round(at[0] - .5) % LONG, Skin(), JOINTS[1][-1] + LOW
    top = max(min(a * x + b for a, b in under) for x in np.linspace(x0, x1, 41))
    if top < foot + .02:
        return
    for n in range(math.ceil((top - foot) / high)):
        for d in (-1, 0, 1):  # (its last column runs on over the corner of the house)
            if d + .5 < x0 + .01 or d - .5 > x1 - .01:
                continue
            for a, b, l, h, key, shut in laid(1, (var + d) % LONG, 1 + n):
                a, b = (np.array(a) + d, np.array(b) + d)
                q = foot + n * high + LOW
                rock(s, tuple(a), tuple(b), tuple(np.array(l) + q), tuple(np.array(h) + q), key, shade_of(*key), FACE, proud(key), shut)
    s.put(mat(), under)
    t = Skin()
    xs = sorted({x0, x1, *(x for x in np.linspace(-1.5, 1.5, 7) if x0 < x < x1)})
    for a, b in zip(xs, xs[1:]):
        c = STONE * MORTAR
        t.add([((x, h, FACE - DEEP), (0, 0, 1.0), c, (x / SPAN, h / SPAN)) for x, h in ((a, foot), (b, foot), (b, top + .1), (a, top + .1))], [[0, 1, 2, 3]])
    t.put(mat(), under)


ROOFTOP = [*(('castle_bricks_' + c, lambda k=k: bricks(k), (0,)) for k, c in enumerate('abcd')), ('chimneyroof_castle', stack, (0, 1)),
           ('mi_target', lambda: owned('archery_target'), None), ('mi_dummy', lambda: owned('training_dummy'), None)]


def owned(name):
    """One of the owner's indoor models as it is, in its own picture: houses.py makes it a piece of its own (kit.json, "own")."""
    from setkit.models import place
    place(name, 0, 0, 0)


# ---- which model stands for which piece of the kit ------------------------------------------------------------------------------------------------------
def dress(pieces, high, kit, done):
    st = 'castlestone_'
    four = lambda n: [st + '%s_%s' % (n, c) for c in 'abcd']
    w, f = 'walls4_castlestone/', 'roofs_flat_castlestone/'

    def put(name, make, low=False, turns=None):
        """turns None: on a wall, one model for each way that it looks (_r: to the east), without what faces away from the camera."""
        if turns is None:
            put(name, make, low, (0,)), put(name + '_r', make, low, (1,))
            return
        def made():
            EAST[0] = turns == (1,)
            make()
            if turns:
                LH.cull(PARTS[core._now[-1]], turns)
        pieces[name] = made
        done[name] = 'castlestone'
        (high.discard if low else high.add)(name)

    def both(i, mesh, **more):
        for s in 'LR':
            kit[i + '_' + s].update(mesh=mesh if s == 'L' else [n + '_r' for n in mesh], **more)

    for k, c in enumerate('abcd'):
        put(st + 'plinth_' + c, lambda k=k: plinth(k))
        for n, alt in (('', 0), ('2', 1)):
            put(st + 'wall%s_%s' % (n, c), lambda k=k, alt=alt: wall(k, 0, alt))
            put(st + 'upper%s_%s' % (n, c), lambda k=k, alt=alt: wall(k, 1, alt))
        put(st + 'window_' + c, lambda k=k: window(k, 0))
        put(st + 'upper_window_' + c, lambda k=k: window(k, 1))
        put(st + 'parapet_' + c, lambda k=k: rim(k))
        put(st + 'parapet_back_' + c, lambda k=k: rim(k, True))
        put(st + 'door_' + c, lambda k=k: door(False, k)), put(st + 'door_open_' + c, lambda k=k: door(True, k))
        put(st + 'shop_' + c, lambda k=k: shop(True, k)), put(st + 'shop_shut_' + c, lambda k=k: shop(False, k))
        put(st + 'upper_door_' + c, lambda k=k: upper_door(k))
    both(w + 'plinth', four('plinth'), walk=True)
    both(w + 'wall_plain', four('wall'), walk=True), both(w + 'wall_plain2', four('wall2'), walk=True), both(w + 'wall_plain3', four('wall'), walk=True)
    both(w + 'wall_window', four('window'), walk=True), both(w + 'upper_window', four('upper_window'), walk=True)
    kit[w + 'upper_plain_L'].update(mesh=four('upper'), walk=True), kit[w + 'upper_plain_R'].update(mesh=[n + '_r' for n in four('upper2')], walk=True)
    for i in ('upper_plain', 'upper_window', 'upper_door'):
        for c in 'LR':
            kit[w + i + '_' + c]['rise'] = True  # (no storey has the same stones over the same ones: KitHouse.walked)
    both(w + 'wall_door_closed', four('door'), walk=True), both(w + 'wall_door_open', four('door_open'), walk=True), both(w + 'upper_door', four('upper_door'), walk=True)
    both(w + 'shop_open', four('shop'), walk=True), both(w + 'shop_bay', four('shop'), walk=True), both(w + 'shop_closed', four('shop_shut'), walk=True)
    both(f + 'parapet', four('parapet'), walk=True), both(f + 'parapet_back', four('parapet_back'), walk=True)
    for i in [i for i in kit if i.startswith(f + 'flat_deck')]:
        at = i.partition('flat_deck')[2]  # (which sides have a parapet)
        if not at:
            kit[i]['mesh'] = ''  # (RoofLife fills the middle)
            kit[i].pop('walk', None)
            continue
        kit[i].update(mesh=['flat_deck_castle%s_%s' % (at, c) for c in 'abcd'], walk=True)
        for k, n in enumerate(kit[i]['mesh']):
            put(n, lambda k=k, at=at: bricks(k, at), True, (0,))
    for n, make, turns in ROOFTOP:
        put(n, make, False, turns or ())
    for i, n, fl in (('post_outer', 'corner', 0), ('post_outer_upper', 'corner_up', 1)):
        put(st + n, lambda fl=fl: corner(fl), turns=(0,))
        for c in ('_se', '_sw', '_ne'):  # (KitHouse.corner_of)
            kit[w + i + c] = dict(kit[w + i], mesh=st + n + c)
            put(st + n + c, lambda fl=fl, c=c: corner(fl, c), turns=(0,))
    put(st + 'plinth_corner', plinth_corner, True, (0,))
    put(st + 'pier', pier, turns=()), put(st + 'parapet_in', pier, turns=())
    for n, make in (('stub_a', lambda: stub('a')), ('stub_b', lambda: stub('b', .345)), ('stub_door', stub_door), ('step_l', lambda: step(-1)), ('step_r', lambda: step(1))):
        put(st + n, make, True, (0, 1))
