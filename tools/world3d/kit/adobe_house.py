"""The adobe houses: thick walls laid up by hand and washed white, every edge worn round, openings deep in them under hewn lintels, the roof's poles
in one line under a capped parapet, a plastered flat roof with its hatch. Called by old_pieces.py for --style=adobe.
All surfaces are the library's sculpted faces (face_adobe, face_timber, face_timber_end); what weather and hands did to the wash is in the corners'
colours (setkit.core.dress), so the style needs no picture of its own.
Axes: the game's, as a piece lies in the kit: x along the wall, h up, z out of it; z = 0 is the border of the cell, FACE the wall's face."""
import math
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import old_kit as old
import log_house as LH
from setkit import core
from setkit.core import LAYERS, M, PARTS, add, dress as colours, glow, material

W = old.wall3d
hsh = old.kit4_solid.hsh
INSET = W.STYLES['timber']['T'] / 2 - .012  # the kit's border lies this far before the middle of a wall
FACE = W.STYLES['adobe']['T'] / 2 - INSET
THICK = .30  # a parapet
PL, G, UP = W.PL, 2.3984, W.STOREY  # footing, ground storey (94 pixels: where the generator puts the next one), upper storey
LOW = .07  # so much lower than the generator's storeys the pieces meet, that no wall looks out through the tiles over its eaves
LONG = 4  # cells until the swell of the walls comes again: the models a, b, c, d of a row with "walk"
SPAN = LAYERS['face_adobe']['span']
WASH = (.86, .845, .815)  # the lime wash
EARTH, SAND, STRAW, DAMP = (np.array(c) for c in ((.60, .40, .235), (.90, .775, .60), (.70, .50, .315), (.70, .63, .54)))  # what the wash turns to, times WASH


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, h, seed, step=.5, rows=5, high=G):
    """-1 to 1, the same again after LONG cells; 0 at the foot and the top of a storey and there even, so that whatever comes next fits."""
    x, h = np.asarray(x, float), np.asarray(h, float)
    n = round(LONG / step)
    a, b = x / step, np.clip(h / high, 0, 1) * rows
    i, j = np.floor(a).astype(int), np.minimum(np.floor(b).astype(int), rows - 1)
    s, t = a - i, b - j
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    table = np.array([[0 if r in (0, rows) else hsh(k, r, seed, 71) * 2 - 1 for k in range(n)] for r in range(rows + 1)])
    v = lambda p, q: table[q, p % n]
    return (v(i, j) * (1 - s) + v(i + 1, j) * s) * (1 - t) + (v(i, j + 1) * (1 - s) + v(i + 1, j + 1) * s) * t


def line(x, seed, step=.5):
    """The same along a line alone."""
    n = round(LONG / step)
    a = np.asarray(x, float) / step
    i = np.floor(a).astype(int)
    s = a - i
    s = s * s * (3 - 2 * s)
    table = np.array([hsh(k, seed, 73) * 2 - 1 for k in range(n)])
    return table[i % n] * (1 - s) + table[(i + 1) % n] * s


class Wall:
    """One storey: how far its face lies out at a point, which way it looks there and what colour the wash has. var: which cell of LONG it is."""
    def __init__(self, var, floor):
        self.var, self.floor, self.high = var, floor, (UP if floor else G) - LOW  # (even where storeys meet)
        self.run = ()  # where dirty water runs down: (x, from, how much)

    def out(self, x, h):
        X = np.asarray(x) + self.var
        d = .026 * noise(X, h, 11 + self.floor, .5, 5, self.high) + .007 * noise(X, h, 21 + self.floor, .25, 9, self.high)
        if not self.floor:  # the foot is thicker, where the rain splashes and mud was put on year after year
            d = d + foot(h) * (1 + .18 * line(X, 5))
        return FACE + d

    def normal(self, x, h, e=.03):
        x, h = np.asarray(x, float), np.asarray(h, float)
        dx, dh = (self.out(x + e, h) - self.out(x - e, h)) / (2 * e), (self.out(x, h + e) - self.out(x, h - e)) / (2 * e)
        n = np.stack([-dx, -dh, np.ones_like(dx)], -1)
        return n / np.linalg.norm(n, axis=-1, keepdims=True)

    def tone(self, x, h):
        X, h = np.asarray(x, float) + self.var, np.asarray(h, float)
        c = np.ones(X.shape + (3,))
        m = np.clip(.15 + noise(X, h, 31 + self.floor, .5, 4, self.high), 0, 1) * np.minimum(1, 4 * np.clip(h / self.high, 0, 1) * (1 - np.clip(h / self.high, 0, 1)) * 2)
        c = mix(c, SAND, .55 * m)
        low = np.clip((FACE - (self.out(x, h) - (0 if self.floor else foot(h) * (1 + .18 * line(X, 5))))) / .026, -1, 1)
        c = c * (1 - .10 * np.maximum(low, 0) + .05 * np.maximum(-low, 0))[..., None]  # (dust stays in the hollows, hands polish what stands out)
        c = c * (1 + .045 * noise(X, h, 41 + self.floor, .25, 9, self.high))[..., None]
        for at, top, k in self.run:
            c = mix(c, DAMP * .86, k * np.exp(-((np.asarray(x) - at) / .075) ** 2) * smooth(top + .06, top - .04, h) * smooth(top - .95, top - .1, h))
        if not self.floor:
            c = mix(c, EARTH, splash(X, h))
        return c


def foot(h):
    return .060 * (1 - smooth(-.10, .62, h))


def splash(X, h):
    return .92 * (1 - smooth(.0, .58 + .26 * line(X, 6, .25) + .14 * line(X, 7), h)) ** 1.25


def mix(c, to, k):
    k = np.asarray(k)[..., None]
    return c * (1 - k) + np.asarray(to) * k


_mats = {}


def clay(tint=WASH, shade=.45):
    key = (tuple(round(float(v), 3) for v in tint), shade)
    if key not in _mats:
        _mats[key] = m = material('adobe_%02x%02x%02x_%d' % (*(int(v * 255) for v in key[0]), round(shade * 100)), LAYERS['face_adobe']['layer'], key[0])
        m['shade'] = shade
    return _mats[key]


def uv_wall(P, base=0.0):
    return np.c_[P[:, 0], P[:, 1] + base] / SPAN


def surface(P, faces, uv, m, tone=None, normal=None):
    """Corners (n, 3), faces by their numbers, a place in the picture for each corner."""
    P, uv = np.asarray(P, float), np.asarray(uv, float)
    fs = []
    for f in faces:  # which way round: as the corners look
        if normal is not None:
            c = np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])
            if len(f) > 3:
                c = c + np.cross(P[f[2]] - P[f[0]], P[f[3]] - P[f[0]])
            if c @ np.asarray(normal)[list(f)].sum(0) < 0:
                f = f[::-1]
        fs.append([int(i) for i in f])
    add(P.tolist(), fs, [tuple(uv[i]) for f in fs for i in f], m, True)
    colours(tone, normal)


# ---- the wall's skin ------------------------------------------------------------------------------------------------------------------
def ring(hole, r, dice=0.0):
    """The outline of an opening with worn corners -> its points and which way is out of it."""
    x0, x1, y0, y1 = hole
    out = []
    for (cx, cy, sx, sy) in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x1, y1, 1, 1), (x0, y1, -1, 1)):
        turn = [(sx, 0), (0, sy)] if sx * sy > 0 else [(0, sy), (sx, 0)]
        if sx * sy > 0:
            turn = [(0, sy), (sx, 0)] if sy < 0 else [(sx, 0), (0, sy)]
        a, b = (np.array(t, float) for t in turn)
        c = np.array((cx, cy)) - np.array((sx, sy)) * r
        ps = [(c + d / np.linalg.norm(d) * r, d / np.linalg.norm(d)) for d in (a, a + b, b)]
        out.append(ps)
    order = []
    for k, ps in enumerate(out):  # anticlockwise from the lower left
        lead = {0: np.array((-1., 0)), 1: np.array((0, -1.)), 2: np.array((1., 0)), 3: np.array((0, 1.))}[k]
        if ps[0][1] @ lead < .9:
            ps = ps[::-1]
        order += ps
        nxt = {0: ((x0 + x1) / 2, y0, 0, -1), 1: (x1, (y0 + y1) / 2, 1, 0), 2: ((x0 + x1) / 2, y1, 0, 1), 3: (x0, (y0 + y1) / 2, -1, 0)}[k]
        order.append((np.array(nxt[:2]), np.array(nxt[2:], float)))
    return np.array([p for p, _ in order]), np.array([d for _, d in order])


def inside(p, poly):
    x, y = p
    c = False
    for (x0, y0), (x1, y1) in zip(poly, np.roll(poly, -1, 0)):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def skin(w, h0, h1, holes=(), lines=(), xs=(-.5, -.25, 0, .25, .5), more=()):
    """The face of one cell between two heights, less the outlines `holes`."""
    base = G if w.floor else 0
    ys = [h0] + [y for y in lines if h0 + .03 < y < h1 - .03] + [h1]
    pts = [(x, y) for y in ys for x in xs]
    pts = [p for p in pts if not any(inside(p, q) or np.min(np.hypot(*(q - p).T)) < .05 and abs(p[0]) < .49 and h0 < p[1] < h1 for q in holes)]
    if len(more):  # (corners of their own right round a lintel, so that its shade stays there)
        pts = [p for p in pts if abs(p[0]) > .49 or np.min(np.hypot(*(np.asarray(more) - p).T)) > .10] + [tuple(p) for p in more]
    edges, at = [], len(pts)
    for q in holes:
        n = len(q)
        pts += [tuple(p) for p in q]
        edges += [(at + i, at + (i + 1) % n) for i in range(n)]
        at += n
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5)
    v = np.array([tuple(p) for p in v])
    f = [q for q in f if not any(inside(v[list(q)].mean(0), h) for h in holes)]
    x, h = v[:, 0], v[:, 1]
    P = np.c_[x, h, w.out(x, h)]
    surface(P, f, uv_wall(P, base), clay(), w.tone(x, h), w.normal(x, h))
    return w


OPEN_ROWS = [-.01, .05, .12, .21, PL, .55, 1.10, 1.45]  # up the side of a door


def reveal(w, hole, deep, r=.045, open_=False, dice=0.0):
    """The worn edge round an opening and its four sides, as deep as `deep`. -> its outline on the face. open_: down to the ground."""
    base = G if w.floor else 0
    p, d = ring(hole, .055, dice)
    if open_:  # up one side, over it and down the other, with a corner wherever the rows of the wall beside it have one
        up = [(y, 1) for y in (OPEN_ROWS if not w.floor else [0] + H1[:4])]
        p, d = (np.array(q, float) for q in ([(hole[1], y) for y, _ in up] + p[8:12].tolist() + p[12:15].tolist() + [(hole[0], y) for y, _ in up[::-1]],
                                             [(1, 0)] * len(up) + d[8:12].tolist() + d[12:15].tolist() + [(-1, 0)] * len(up)))
    out = p + d * r * (1 + .35 * np.array([0 if open_ and abs(d[i][0]) > .9 else hsh(i, dice, 3) - .5 for i in range(len(p))]))[:, None]
    z = w.out(out[:, 0], out[:, 1])
    n0 = w.normal(out[:, 0], out[:, 1])
    D = np.c_[d, np.zeros(len(d))]
    rows, nor = [np.c_[out, z]], [n0]
    for a in (.5, 1.0):
        q = out + (p - out) * math.sin(a * math.pi / 2)
        rows.append(np.c_[q, z - r * (1 - math.cos(a * math.pi / 2))])
        t = n0 * math.cos(a * math.pi / 2) - D * math.sin(a * math.pi / 2)
        nor.append(t / np.linalg.norm(t, axis=1, keepdims=True))
    rows.append(np.c_[p, np.full(len(p), FACE - deep)]), nor.append(-D)
    k, m = len(p), len(rows)
    P, N = np.concatenate(rows), np.concatenate(nor)
    faces = []
    for j in range(m - 1):
        for i in range(k):
            i2 = (i + 1) % k
            if open_ and i2 == 0:
                continue
            faces.append((j * k + i, j * k + i2, (j + 1) * k + i2, (j + 1) * k + i))
    s = np.concatenate([[0], np.cumsum(np.hypot(*(np.roll(p, -1, 0) - p).T))])[:-1]
    uv = np.concatenate([uv_wall(np.c_[out, z], base)] * 1 + [np.c_[(out + (p - out) * g)[:, 0], (out + (p - out) * g)[:, 1] + base] / SPAN + (0, 0) for g in (.7, 1.6, 4.0)])
    c = w.tone(P[:, 0], P[:, 1])
    c[2 * k:] = mix(c[2 * k:], SAND, .25)
    surface(P, faces, uv, clay(), c, N)
    return out


def patch(w, cx, cy, a, b, dice):
    """A place where the coat has come off: its broken edge, and the bricks of straw and clay behind it. -> its outline."""
    n = 17
    t = np.arange(n) / n * math.tau
    k = np.array([1 + .46 * (hsh(i, dice, 1) - .5) + .13 * math.sin(3 * q + dice * 9) for i, q in enumerate(t)])
    mid = np.array((cx, cy))
    out = mid + np.c_[a * np.cos(t), b * np.sin(t)] * k[:, None]
    d = np.c_[np.cos(t), np.sin(t)]
    inner, z = mid + (out - mid) * .90, w.out(out[:, 0], out[:, 1])
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    at = np.concatenate([out, inner])
    lip = np.concatenate([z, z - .008])
    c = w.tone(at[:, 0], at[:, 1]) * 1.04
    surface(np.c_[at, lip], f, uv_wall(at), clay(), c, np.concatenate([w.normal(out[:, 0], out[:, 1]), np.c_[-d * .45, np.ones(n)] / 1.1]))
    back = mid + (out - mid) * .87
    P = np.concatenate([np.c_[inner, z - .008], np.c_[back, z - .100]])
    surface(P, f, uv_wall(P), clay(shade=.7), np.concatenate([np.tile(STRAW * 1.15, (n, 1)), np.tile(STRAW * .45, (n, 1))]), np.tile(np.c_[-d, np.full(n, .25)] / 1.03, (2, 1)))
    zb = float(z.min()) - .072
    q = [(cx - a * 1.4, cy - b * 1.4, zb), (cx + a * 1.4, cy - b * 1.4, zb), (cx + a * 1.4, cy + b * 1.4, zb), (cx - a * 1.4, cy + b * 1.4, zb)]
    surface(q, [(0, 1, 2, 3)], uv_wall(np.array(q)), clay(shade=.7), np.tile(STRAW * .34, (4, 1)), np.tile((0, 0, 1.0), (4, 1)))
    hb, lb = .098, .235
    for j in range(math.floor((cy - b * 1.2) / hb), math.ceil((cy + b * 1.2) / hb)):
        for i in range(-6, 7):
            x, y = i * lb + (j % 2) * lb / 2 + dice * .1, j * hb
            if any(inside(p, inner) for p in ((x + lb * u, y + hb * v) for u in (.05, .35, .65, .95) for v in (.1, .5, .9))):
                brick(x + .009, x + lb - .009, y + .009, y + hb - .009, zb, .018 + .016 * hsh(i, j, dice), STRAW * (.70 + .42 * hsh(i, j, 5)), i + 7 * j)
    return out


def brick(x0, x1, y0, y1, z, out, tone, dice):
    e = .012
    lo, hi = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], [(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)]
    P = np.array([(x, y, z) for x, y in lo] + [(x, y, z + out * (.8 + .4 * hsh(dice, k))) for k, (x, y) in enumerate(hi)])
    N = np.array([(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)] + [(-.3, -.3, 1), (.3, -.3, 1), (.3, .3, 1), (-.3, .3, 1)], float)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    surface(P, [(4, 5, 6, 7)] + [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)], uv_wall(P * 1.6) + hsh(dice, 9), clay(shade=.6), np.r_[np.tile(tone * .7, (4, 1)), np.tile(tone, (4, 1))], N)


# ---- timber ---------------------------------------------------------------------------------------------------------------------------
def wood(kind='beam', f=1.0):
    old.TONE[:] = f, old.CALM
    return old.surface(W.srgb_lin({'beam': '#5f4128', 'end': '#8a6641'}[kind]), 'end' if kind == 'end' else old.K_WOOD)


def slab(f=1.0):
    old.TONE[:] = f, old.CALM
    return old.surface(W.srgb_lin('#cbbd9f'), old.K_STONE)


def hewn(x0, x1, y0, y1, z0, z1, dice, f=.95, sag=.006, stone=False, n=3):
    """A squared timber along the wall, cut with an axe: no two of its edges run quite true. Only what is seen of it."""
    L = x1 - x0
    e = min(.022, (y1 - y0) * .2)
    P, N, C = [], [], []
    for i in range(n + 1):
        d = lambda k: (hsh(i, k, dice) - .5)
        x = x0 + L * i / n + (d(1) * .05 if 0 < i < n else 0)
        a, b, o = y0 + d(2) * .016, y1 + d(3) * .018 + sag * (1 - (2 * i / n - 1) ** 2), z1 + d(4) * .014
        P += [(x, a, z0), (x, a, o - e), (x, a + e, o), (x, b - e, o), (x, b, o - e), (x, b, z0)]
        C += [(.75,) * 3, (.8,) * 3, (.96,) * 3, (1.06,) * 3, (1.16,) * 3, (1.0,) * 3]
    s = LAYERS['face_stone' if stone else 'face_timber']['span']
    v = [0, .1, .13, .13 + (y1 - y0), .16 + (y1 - y0), .26 + (y1 - y0)]
    uv = np.array([((p[0] + dice * 1.7) / s, (v[k % 6] + dice * .9) / s) for k, p in enumerate(P)])
    P = np.array(P, float)
    m = wood('beam', f) if not stone else slab()
    fs = [(6 * i + k, 6 * i + 6 + k, 6 * i + 7 + k, 6 * i + 1 + k) for i in range(n) for k in range(5)]
    add(P.tolist(), fs, [tuple(uv[i]) for g in fs for i in g], m, True)
    colours(C)
    for i, sg in ((0, -1), (n, 1)):  # its ends
        q = P[6 * i:6 * i + 6]
        g = list(range(6))[::-1] if sg > 0 else list(range(6))
        add(q.tolist(), [g], [(.47 + (q[k][2] - z1) / .5, .48 + (q[k][1] - (y0 + y1) / 2) / .5) for k in g], wood('end', f * .9) if not stone else slab(.85), False)


def viga(x, y, z0, z1, r, dice, f=.9):
    """A round pole that comes out of the wall, its sawn end worn."""
    n = 6
    lean, side = (hsh(dice, 1) - .55) * .05, (hsh(dice, 2) - .5) * .05
    cols = [(z0, r * 1.02, .85), (z1 - .018, r * .97, 1.05), (z1, r * .80, 1.25)]
    P, C, N, uv = [], [], [], []
    for z, q, c in cols:
        t = z - z0
        for i in range(n + 1):
            a = math.tau * i / n + .2
            w = 1 + .06 * (hsh(i % n, dice, 7) - .5)
            P.append((x + side * t + q * w * math.cos(a), y + lean * t + q * w * math.sin(a), z)), N.append((math.cos(a), math.sin(a), .5 if z == z1 else .0)), C.append((c,) * 3)
            uv.append(((z + dice * 1.3) / 1.6, (i / n * math.tau * r + dice) / 1.6))
    N = np.array(N)
    fs = [((n + 1) * j + i, (n + 1) * j + i + 1, (n + 1) * (j + 1) + i + 1, (n + 1) * (j + 1) + i) for j in range(2) for i in range(n)]
    surface(P, fs, uv, wood('beam', f), C, N / np.linalg.norm(N, axis=1, keepdims=True))
    e = np.array(P[2 * (n + 1):2 * (n + 1) + n])
    c = e.mean(0)
    add(e.tolist(), [list(range(n))], [(.47 + (p[0] - c[0]) / .34, .48 + (p[1] - c[1]) / .34) for p in e], wood('end', f), False)


# ---- openings --------------------------------------------------------------------------------------------------------------------------
def doors():
    import doors_kit3
    return doors_kit3


def moved(make, by, turn=0.0):
    import old_pieces
    old_pieces.shifted(make, by, turn)


CLOTH = ((.86, .80, .68), (.34, .105, .065), (.62, .45, .23))


def curtains(w, h, x, y, z, dice, kind):
    """Homespun behind the lead, drawn to the sides or half across."""
    c0 = np.array(CLOTH[kind % 3])
    for s in (-1, 1):
        reach = (.42, .36) if (kind + (s > 0)) % 3 else (.60, .50)
        rows, folds = 2, 3
        P, C = [], []
        for j in range(rows + 1):
            t = j / rows
            wide = w * (reach[0] + (reach[1] - reach[0]) * t) * (1 - .25 * math.sin(math.pi * t) * (kind % 2))
            for i in range(folds + 1):
                q = i / folds
                P.append((x + s * (w / 2 - wide * q), y + h * t, z)), C.append(c0 * (.58 + .42 * (i % 2)) * (.80 + .2 * (1 - t)))
        fs = [(j * (folds + 1) + i, j * (folds + 1) + i + 1, (j + 1) * (folds + 1) + i + 1, (j + 1) * (folds + 1) + i) for j in range(rows) for i in range(folds)]
        P = np.array(P)
        surface(P, fs, P[:, :2] * .8, clay((1, 1, 1), .3), C, np.tile((0, 0, 1.0), (len(P), 1)))


WIN = .070  # how much deeper than in the other walls a window stands


def opening(w, var):
    """A cell with a window: (its approved model, set deep) a hewn lintel, a sill worn hollow."""
    D = doors()
    a, h, y = D.WIN_W / 2, D.WIN_H, .71 if w.floor else .98
    d = var + 4 * w.floor + 10
    hole = (-a, a, y, y + h)
    out = reveal(w, hole, .16, dice=d)
    moved(lambda: D.STYLES['adobe']['_window'](D.Set('faces')), (0, y, FACE - WIN))
    curtains(D.WIN_W - .08, h - .08, 0, y + .04, FACE - WIN - .062, d, d)
    j = lambda k: (hsh(d, k) - .5) * .07
    hewn(-a - .165 + j(1), a + .165 + j(2), y + h - .012, y + h + .145, FACE - .10, FACE + .046, d)
    sill(-a - .095, a + .095, y, d)
    if (var // 2 + w.floor) % 2:  # (every other window of either wall, moved on by one a storey higher)
        pot((.13, -.14)[var % 2], y, FACE + .012, d)
    return out


def pot(x, y, z, dice):
    """A flower in an old pot."""
    n, P, N, C = 7, [], [], []
    for i in range(n + 1):
        a = math.tau * i / n
        for r, u, c in ((.040, 0, .8), (.056, .085, 1.0), (.064, .088, 1.3), (.062, .108, 1.4)):
            P.append((x + r * math.sin(a), y + u, z + r * math.cos(a))), N.append((math.sin(a), .25, math.cos(a))), C.append((c,) * 3)
    surface(P, [(4 * i + j, 4 * i + 4 + j, 4 * i + 5 + j, 4 * i + 1 + j) for i in range(n) for j in range(3)], np.array(P)[:, :2] * .5, clay((.56, .25, .14), .5), C, N)
    for i in range(24):
        d = lambda k: hsh(i, k, dice, 3)
        bloom = i > 14
        a, up = d(1) * math.tau, (.55 + .45 * d(2)) if bloom else d(2)
        out = np.array((math.sin(a) * (1 - .5 * up), .25 + up, abs(math.cos(a)) * (1 - .5 * up) - .25 * (math.cos(a) < 0)))
        out /= np.linalg.norm(out)
        c = np.array((x, y + .115, z)) + out * ((.095 + .03 * d(3)) if bloom else (.035 + .055 * d(3))) * (1.0, 1.15, .9)
        s_ = np.cross(out, (d(4) - .5, .3, d(5) - .5))
        s_ /= np.linalg.norm(s_)
        t = np.cross(out, s_)
        r = .026 if bloom else .040
        Q = np.array([c - s_ * r, c - t * r * .7, c + s_ * r, c + t * r * .7])
        tone = np.array((.62, .060, .040) if bloom else (.085, .165, .035)) * (.65 + .7 * d(6)) * (1 if bloom else .6 + .6 * up)
        surface(Q, [(0, 1, 2, 3)], np.tile((.3, .3), (4, 1)), clay((1, 1, 1), .4), np.tile(tone, (4, 1)) * np.array((.8, 1, 1.2, 1))[:, None], np.tile((out + (0, .4, .3)) / np.linalg.norm(out + (0, .4, .3)), (4, 1)))


def sill(x0, x1, y, dice):
    """A slab of pale stone, its edges worn."""
    hewn(x0, x1, y - .072, y + .002, FACE - .19, FACE + .070, dice + 40, 1.0, -.004, True, 2)


def normals(prof):
    """Out of an outline (out, up) that runs from the wall over its top and down, or up a face: to the left of its way... turned outwards."""
    p = np.array(prof, float)
    t = np.gradient(p, axis=0)
    n = np.c_[t[:, 1], -t[:, 0]]
    n = -n if (n[:, 0].sum() < 0) else n
    return n / np.linalg.norm(n, axis=1, keepdims=True)


H0 = [.42, .55, .80, 1.10, 1.45, 1.80, 2.10]
H1 = [.30, .62, .95, 1.28, 1.62, 1.92]
PATCH = {(0, 2): (.02, .82, .35, .25), (1, 1): (-.04, 1.02, .33, .22), (1, 3): (.02, .60, .34, .19)}  # floor, cell -> where the bricks show


def over(q, lo):
    """What stands over a height of the outline of a door, which begins right of it."""
    q = np.array([p for p in q if p[1] > lo + .01])
    return np.r_[[(q[0][0], lo)], q, [(q[-1][0], lo)]]


def cell(var, floor, hole=None):
    """A piece of wall. hole: 'window', 'bare' (its bricks show) or an opening (x0, x1, y0, y1)."""
    w = Wall(var, floor)
    lo, hi = (-LOW, UP - LOW) if floor else (PL, G - LOW)
    holes = []
    if hole == 'window':
        holes = [opening(w, var)]
    elif hole == 'bare' and (floor, var) in PATCH:
        holes = [patch(w, *PATCH[floor, var], var + floor * 3)]
    elif isinstance(hole, tuple):
        holes = [reveal(w, hole, .13, open_=hole[2] < lo + .1, dice=3)]
    if holes and isinstance(hole, tuple) and hole[2] < lo + .1:  # an opening that begins at the foot: two sides and what is over it
        holes = [over(holes[0], lo)]
    more = ()
    if hole == 'window':
        y = (.71 if floor else .98) + doors().WIN_H
        more = [(-.46, y - .06), (-.46, y + .18), (-.16, y + .20), (.16, y + .20), (.46, y + .18), (.46, y - .06), (-.40, y - .96), (0, y - .97), (.40, y - .96)]
        w.run = ((-.36, y - .86, .30), (.36, y - .86, .42), (0, y - .86, .12))
    elif floor and var == 2:
        w.run = ((.0, 1.92, .40),)  # (under a spout)
        more = [(0, 1.80), (-.09, 1.86), (.09, 1.86), (0, 1.1), (-.12, 1.3), (.12, 1.3)]
    if hole == 'window':
        more += [(-.36, y - 1.12), (.36, y - 1.12), (-.36, y - 1.42), (.36, y - 1.42)] if not floor or y > 1.45 else [(-.36, y - 1.12), (.36, y - 1.12)]
        more = [p for p in more if p[1] > lo + .06]
    skin(w, lo, hi, holes, H1 if floor else H0, more=more)
    top = np.array([(x, y, float(w.out(x, hi)) - o) for y, o in ((hi, 0), (hi + .05 + LOW, .16)) for x in (-.5, .5)])  # (it runs on a little behind what stands on it, and under a roof)
    surface(top, [(0, 1, 3, 2)], uv_wall(top, G if floor else 0), clay(), None, np.tile((0, 0, 1.0), (4, 1)))
    return w


def plinth(var, x0=-.5, x1=.5):
    """The foot of a wall."""
    w = Wall(var, 0)
    n = max(1, round((x1 - x0) / .25))
    skin(w, -.01, PL, (), [.05, .12, .21], [x0 + (x1 - x0) * i / n for i in range(n + 1)])


def corner(floor, which=''):
    """The end of a wall goes round to the next one: thick and worn, never sharp. which: '' both walls are seen, _sw only the southern one, _ne only the eastern one."""
    lo, hi = (-LOW, UP - LOW) if floor else (-.01, G - LOW)
    out, r = .034, .150
    c = FACE + out - r
    plan = [(-.27, FACE - .032, 0, 1), (-.17, FACE + .006, -.02, 1), (-.10, FACE + out - .005, -.04, 1), (c - .01, FACE + out, .0, 1)]
    for a in (22.5, 45, 67.5):
        s, k = math.sin(math.radians(a)), math.cos(math.radians(a))
        plan.append((c + r * s, c + r * k, s, k))
    plan += [(z, x, nz, nx) for x, z, nx, nz in plan[:4][::-1]]
    sx, sz = {'': (1, 1), '_sw': (-1, 1), '_ne': (1, -1)}[which]
    hs = [lo] + [y for y in ([.35, .8, 1.25, 1.7] if floor else [.08, .20, PL, .55, .95, 1.4, 1.85]) if y < hi] + [hi]
    P, N, C, uv, s, k = [], [], [], [], 0, len(plan)
    high = (UP if floor else G) - LOW
    for i, (x, z, nx, nz) in enumerate(plan):
        if i:
            s += math.hypot(x - plan[i - 1][0], z - plan[i - 1][1])
        mid = 1 if 3 <= i <= k - 4 else .5 if i in (2, k - 3) else 0
        for h in hs:
            y = min(max(h, 0), high)
            d = mid * (.020 * float(noise(i * .35 + .1, y, 51 + floor, .5, 4, high)) + .004) + (foot(h) if not floor else 0)
            l = math.hypot(nx, nz)
            P.append(((x + nx / l * d) * sx, h, (z + nz / l * d) * sz))
            N.append((nx / l * sx, .0 if floor else .10 * (h < .6), nz / l * sz))
            t = np.ones(3)
            t = mix(t, SAND, .30 * max(0, float(noise(i * .3, y, 53 + floor, .5, 5, high))) + .10)
            C.append(mix(t, EARTH, float(splash(i * .2, h))) if not floor else t)
            uv.append(((x if i < k / 2 else s - .27) / SPAN, (h + (G if floor else 0)) / SPAN))
    m = len(hs)
    fs = [(m * i + j, m * i + m + j, m * i + m + j + 1, m * i + j + 1) for i in range(k - 1) for j in range(m - 1)]
    N = np.array(N) / np.linalg.norm(N, axis=1, keepdims=True)
    surface(P, fs, uv, clay(), C, N)
    lid = np.array([(x * sx, hi - .004, z * sz) for x, z, _, _ in plan] + [(-.27 * sx, hi - .004, -.27 * sz)])  # (seen when the roof is off)
    surface(lid, [tuple(range(len(lid)))], lid[:, [0, 2]] / SPAN, clay(), np.tile(SAND, (len(lid), 1)), np.tile((0, 1.0, 0), (len(lid), 1)))


# ---- the edge of the roof -----------------------------------------------------------------------------------------------------------------
RIM = [(-.034, -.36), (.012, -.25), (.020, -.075), (.050, -.050), (.066, -.022), (.060, .008), (.024, .040), (.006, .085), (.002, .30), (.018, .335), (.040, .365), (.046, .405), (.028, .445),
       (-.030, .470), (-.150, .478), (-.262, .468), (-.318, .440), (-.332, .400), (-.324, .362), (-.302, .335), (-.292, .30), (-.290, .10), (-.272, .050), (-.235, .018), (-.150, -.030)]


def rim(var, back=False):
    """A cell of parapet: a soft ledge at its foot over the poles, a cap worn round, a hollow at the inside where the roof runs up to it. back: seen from inside."""
    k0 = 8 if back else 0
    prof = RIM[k0:] if back else RIM[:16]
    p = np.array(RIM)
    t = np.gradient(p, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]]
    nn = nn / np.linalg.norm(nn, axis=1, keepdims=True)
    xs = [-.5, 0, .5]  # (its swell has a node every half cell)
    P, N, C, uv, k = [], [], [], [], len(prof)
    s = 0
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for x in xs:
        X = x + var
        for j in range(k0, k0 + k):
            o, u = RIM[j]
            cap = 9 <= j <= 19
            d = .011 * float(line(X, 60 + j // 5)) * (0 if j in (0, len(RIM) - 1) else 1)
            lift = (.016 * float(line(X, 66)) + .008 * float(line(X, 67, .25))) * smooth(.1, .4, u)
            P.append((x, u + lift, (FACE + o + d) * (1 if not back else 1)))
            N.append((0, nn[j][1], nn[j][0]))
            c = np.ones(3)
            c = mix(c, SAND, .30 * max(0, float(line(X, 68 + j // 4))) + (.12 + .55 * max(0, float(line(X, 75, .5))) if cap else 0))
            if j <= 3:
                c = mix(c, DAMP, (.0, .10, .42, .42)[j])  # under the ledge
            if 7 <= j <= 9:
                c = mix(c, DAMP, .15)
            if j >= 21:
                c = mix(c, SAND * .92, .6 * (j - 20) / 4)
            C.append(c)
            uv.append((x / SPAN, arc[j] / SPAN))
    P, N = np.array(P), np.array(N)
    if back:  # the far side: its inner face looks at the camera. (the same outline, turned about)
        P[:, 2] = -P[:, 2]
        N[:, 2] = -N[:, 2]
    fs = [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(len(xs) - 1) for j in range(k - 1)]
    surface(P, fs, uv, clay(), C, N)
    if not back:
        for x in (-.25, .25):
            d = var * 2 + (x > 0)
            viga(x, -.155 + .012 * (hsh(d, 5) - .5), FACE - .05, FACE + .265 + .05 * hsh(d, 3), .061 + .008 * hsh(d, 4), d)
        if var == 2:
            spout()


def spout():
    """A split log, hollowed out, that throws the rain clear of the wall."""
    n, z0, z1 = 6, FACE - .02, FACE + .42
    P, N, C, uv = [], [], [], []
    for r, sg in ((.066, 1), (.046, -1)):
        for z in (z0, z1):
            for i in range(n + 1):
                a = math.pi + math.pi * i / n
                P.append((r * math.cos(a), .125 + r * math.sin(a) * 1.05 - .05 * (z - z0), z)), N.append((sg * math.cos(a), sg * math.sin(a), 0)), C.append((1.0,) * 3 if sg > 0 else (.55,) * 3)
                uv.append((z / 1.6, (i * .035 + (sg > 0) * .4) / 1.6))
    m = n + 1
    fs = [(b + i, b + i + 1, b + m + i + 1, b + m + i) for b in (0, 2 * m) for i in range(n)]
    surface(P, fs, uv, wood('beam', 1.05), C, N)
    P = np.array(P)
    for a, b, c, d, nor in ((m, m + 1, 3 * m + 1, 3 * m, (0, 0, 1)),):
        for i in range(n):
            q = P[[m + i, m + i + 1, 3 * m + i + 1, 3 * m + i]]
            surface(q, [(0, 1, 2, 3)], q[:, :2] / .5 + (.47, .3), wood('end', 1.0), None, np.tile((0, 0, 1.0), (4, 1)))
    for i in (0, n):
        q = P[[i, m + i, 3 * m + i, 2 * m + i]]
        surface(q, [(0, 1, 2, 3)], np.c_[q[:, 2] / 1.6, q[:, 0] / 1.6], wood('beam', 1.3), None, np.tile((0, 1.0, 0), (4, 1)))


def pier():
    """A corner of the parapet: thicker and higher, with a cap like it."""
    c = FACE - .15
    prof = [(.128, -.36), (.170, -.080), (.212, -.040), (.218, .005), (.176, .055), (.170, .46), (.208, .525), (.206, .585), (.120, .634), (0, .642)]
    p = np.array(prof)
    t = np.gradient(p, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    n = 12
    P, N, C, uv, k = [], [], [], [], len(prof)
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for i in range(n + 1):
        a = math.tau * (i + .5) / n
        s, q = math.sin(a), math.cos(a)
        e = 5.0  # between a square and a circle
        f = (abs(s) ** e + abs(q) ** e) ** (-1 / e)
        g = np.array((np.sign(s) * abs(s * f) ** (e - 1), np.sign(q) * abs(q * f) ** (e - 1)))
        g /= np.linalg.norm(g)
        for j, (r, u) in enumerate(prof):
            w = 1 + .035 * (hsh(i % n, j // 4, 81) - .5)
            P.append((c + r * f * s * w, u, c + r * f * q * w)), N.append((g[0] * nn[j][0], nn[j][1], g[1] * nn[j][0]))
            t_ = mix(np.ones(3), SAND, .16 * (j >= 6) + .35 * max(0, hsh(i % n // 3, j // 3, 83) - .5))
            C.append(mix(t_, DAMP, .25) if j <= 1 or j == 5 else t_)
            uv.append((i / n * 1.4 / SPAN, arc[j] / SPAN) if j < 8 else ((c + r * f * s) / SPAN, (c + r * f * q) / SPAN))
    fs = [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(n) for j in range(k - 1)]
    surface(P, fs, uv, clay(), C, N)


ROOF = (.70, .585, .445)  # the roof's own wash: swept, trodden, a little dusty


def deck(var, hole=None, sides=''):
    """A cell of the roof, plastered: nearly even, with the soft hollows and rises that feet and rain leave."""
    def out(x, z):
        b = lambda t: 1 - smooth(.18, .5, np.abs(t))
        return b(x) * b(z)
    e = (hsh(var, 91) * 2 - 1)
    xs = (-.5, .24 * (hsh(var, 1) - .5), .5)
    zs = (-.5, .24 * (hsh(var, 3) - .5), .5)
    pts, edges = [(x, z) for z in zs for x in xs], []
    if hole:
        pts = [p for p in pts if not (hole[0] - .02 < p[0] < hole[1] + .02 and hole[2] - .02 < p[1] < hole[3] + .02)]
        n = len(pts)
        pts += [(hole[0], hole[2]), (hole[1], hole[2]), (hole[1], hole[3]), (hole[0], hole[3])]
        edges = [(n + i, n + (i + 1) % 4) for i in range(4)]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5)
    v = np.array([tuple(p) for p in v])
    if hole:
        f = [q for q in f if not (hole[0] < v[list(q), 0].mean() < hole[1] and hole[2] < v[list(q), 1].mean() < hole[3])]
    P = np.c_[v[:, 0], np.zeros(len(v)), v[:, 1]]
    lump = out(v[:, 0], v[:, 1])
    N = np.array([(.05 * e * (abs(x) < .49) * (abs(z) < .49) * np.sign(x), 1, .05 * e * (abs(x) < .49) * (abs(z) < .49) * np.sign(z)) for x, z in v])
    C = np.ones((len(v), 3)) * (1 + .10 * e * lump)[:, None]
    C = mix(C, SAND, np.clip(.70 * (hsh(var, 95) - .35), 0, 1) * lump)
    wet = np.zeros(len(v))  # where the rain gathers before it finds the spout
    for name, far in (('nx', v[:, 0] + .5), ('px', .5 - v[:, 0]), ('py', v[:, 1] + .5), ('ny', .5 - v[:, 1])):
        if name in sides:
            wet = np.maximum(wet, 1 - smooth(.16, .98, far))
    C = mix(C, DAMP * (.80, .78, .74), .62 * wet)
    surface(P, f, np.c_[v[:, 0], -v[:, 1]] / SPAN, clay(ROOF, .6), C, N / np.linalg.norm(N, axis=1, keepdims=True))


def hatch_deck():
    """The cell with the way up: a kerb, the dark of the stair, a lid of boards leaning on the parapet."""
    x0, x1, z0, z1 = -.10, .40, -.02, .46
    deck(1, (x0, x1, z0, z1), 'py_nx')
    m = clay(ROOF, .6)
    add([(x0, -.30, z0), (x1, -.30, z0), (x1, -.30, z1), (x0, -.30, z1)], [[0, 3, 2, 1]], [(0, 0)] * 4, wood('beam', .10), False)
    ins = [((x0, z0), (x1, z0), (0, 0, 1)), ((x0, z0), (x0, z1), (1, 0, 0))]
    for a, b, n in ins:
        P = np.array([(a[0], .05, a[1]), (b[0], .05, b[1]), (b[0], -.32, b[1]), (a[0], -.32, a[1])])
        surface(P, [(0, 1, 2, 3)], np.c_[P[:, 0] + P[:, 2], P[:, 1]] / SPAN, m, np.array([(.75,) * 3, (.75,) * 3, (.12,) * 3, (.12,) * 3]), np.tile(np.array(n, float), (4, 1)))
    for i in range(2):  # the top of the ladder
        hewn_z = z0 + .12 + .20 * i
        add([(x0 + .02, -.10 - .10 * i, hewn_z), (x1 - .02, -.10 - .10 * i, hewn_z), (x1 - .02, -.10 - .10 * i, hewn_z + .09), (x0 + .02, -.10 - .10 * i, hewn_z + .09)], [[0, 3, 2, 1]], [(0, 0), (0, .05), (.3, .05), (.3, 0)], wood('beam', .7), False)
    k = .065
    for a, b, c, d in ((x0 - k, x1 + k, z0 - k, z0), (x0 - k, x1 + k, z1, z1 + k), (x0 - k, x0, z0, z1), (x1, x1 + k, z0, z1)):
        kerb(a, b, c, d, .075)
    for i in range(4):  # the lid
        a, b = -.125 + i * .1375, -.125 + (i + 1) * .1375 - .006
        t = .85 + .3 * hsh(i, 97)
        lean = lambda u, o: (0, u * .97 + .0, z0 - .075 + .0 - u * .24 + o)
        P = [(x, lean(u, o)[1], lean(u, o)[2]) for o in (.030, 0) for u in (.0, .53 + .01 * hsh(i, 98)) for x in (a, b)]
        fs = [[0, 1, 3, 2], [2, 3, 7, 6], [1, 5, 7, 3]]
        uv = {0: (0, a), 1: (0, b), 2: (.53, a), 3: (.53, b), 5: (0, b + .03), 6: (.56, a), 7: (.56, b)}
        add(P, fs, [(uv[j][0] / 1.6 + i * .3, uv[j][1] / 1.6 + i * .21) for f in fs for j in f], wood('beam', 1.25 * t), False)
    for u in (.12, .42):
        P = [(x, u * .97 + v, z0 - .075 - u * .24 + .055) for v in (-.028, .028) for x in (-.115, .415)]
        P += [(x, y, z - .03) for x, y, z in P[2:]]
        add(P, [[0, 1, 3, 2], [2, 3, 5, 4]], [(q[0] / 1.6, q[1] / 1.6) for q in (P[0], P[1], P[3], P[2], P[2], P[3], P[5], P[4])], wood('beam', .85), False)


def kerb(x0, x1, z0, z1, h):
    e = .016
    lo, hi = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [(x0 + e, z0 + e), (x1 - e, z0 + e), (x1 - e, z1 - e), (x0 + e, z1 - e)]
    P = np.array([(x, -.01, z) for x, z in lo] + [(x, h - e, z) for x, z in lo] + [(x, h, z) for x, z in hi])
    fs = [[4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i][::-1] for j in (0, 1) for i in range(4)] + [[11, 10, 9, 8]]
    uv = np.c_[P[:, 0] + P[:, 1] * .7, P[:, 2] + P[:, 1] * .7] / SPAN
    add(P.tolist(), fs, [tuple(uv[i]) for f in fs for i in f], clay(WASH, .6), True)


# ---- by the door --------------------------------------------------------------------------------------------------------------------------
def jar(x, z, h, r, dice, y=0.0, tint=(.62, .30, .17)):
    """A water jar, turned and fired, with two painted bands."""
    prof = [(.45, 0), (.84, .20), (1.0, .44), (.90, .62), (.66, .76), (.50, .86), (.62, 1.0), (.47, .985), (.40, .80)]
    n = 8
    p = np.array([(a * r, b * h) for a, b in prof])
    t = np.gradient(p, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    P, N, C, uv, k = [], [], [], [], len(prof)
    for i in range(n + 1):
        a = math.tau * i / n + dice
        for j, (q, u) in enumerate(p):
            P.append((x + q * math.sin(a), y + u, z + q * math.cos(a))), N.append((nn[j][0] * math.sin(a), nn[j][1], nn[j][0] * math.cos(a)))
            C.append(np.ones(3) * (.10 if j == 8 else .5 if j == 7 else .38 if j == 3 else 1.5 if j == 4 else .8 if j == 0 else 1.0)), uv.append((i * .06 + dice, j * .05))
    fs = [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(n) for j in range(k - 1)]
    surface(P, fs, uv, clay(tint, .6), C, N)


def door(opened, var=0):
    """The way in. (the approved leaf, frame and steps)"""
    D = doors()
    x0, x1, _, top = D.STONE_HOLES['door']
    w = Wall(var, 0)
    q = reveal(w, (x0, x1, 0, top), .15, open_=True, dice=5)
    hole = over(q, PL)
    xl, xr = float(hole[-1][0]), float(hole[0][0])
    skin(w, PL, G - LOW, [hole], H0, more=[(-.48, top + .22), (-.16, top + .23), (.16, top + .23), (.48, top + .22)])
    for a, b in ((-.5, xl), (xr, .5)):
        plinth(var, a, b)
    top_ = np.array([(x, y, FACE - o) for y, o in ((G - LOW, 0), (G + .05, .16)) for x in (-.5, .5)])
    surface(top_, [(0, 1, 3, 2)], uv_wall(top_), clay(), None, np.tile((0, 0, 1.0), (4, 1)))
    def hung():
        D.STYLES['adobe']['_frame'](D.Set('faces'))
        moved(lambda: D.plank(D.Set('faces')), D.ABOUT['adobe']['door']['hinge'], -90 if opened else 0)
        z, m = (-.40, glow('B', level=.16)) if opened else (-.24, old.surface((.03, .02, .012)))
        add([(x0, D.SILL, z), (x1, D.SILL, z), (x1, top, z), (x0, top, z)], [[0, 1, 2, 3]], [(.5, .5)] * 4, m, False)
    moved(hung, (0, 0, FACE))
    hewn(x0 - .20, x1 + .175, top - .02, top + .185, FACE - .10, FACE + .058, 7)
    jar(x1 + .20, FACE + .25, .46, .165, 1.0)
    jar(x1 + .43, FACE + .16, .30, .110, 2.2, tint=(.50, .27, .17))


def shop(opened, var=0):
    D = doors()
    hole = (-.46, .46, .398, 2.075)
    w = Wall(var, 0)
    skin(w, hole[3], G - LOW, (), [])
    skin(w, PL, hole[2], (), [])
    for a, b in ((-.5, hole[0]), (hole[1], .5)):
        n = w
        P = np.array([(x, y, float(n.out(x, y))) for y in (hole[2], .9, 1.5, hole[3]) for x in (a, b)])
        surface(P, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], uv_wall(P), clay(), n.tone(P[:, 0], P[:, 1]), n.normal(P[:, 0], P[:, 1]))
    import old_pieces as OP
    moved(lambda: (D.shop if opened else D.shop_shut)(D.Set('faces')), (0, 0, OP.FACE['adobe'] - INSET))


def upper_door(var=0):
    D = doors()
    a, h = .38, 1.75
    w = cell(var, 1, (-a, a, .0, h))
    def hung():
        D.balcony_frame(D.Set('faces'))
        moved(lambda: D.balcony(D.Set('faces')), (D.HINGE[0], 0, D.HINGE[2]))
    moved(hung, (0, 0, FACE - .012))


def stub(kind, high=.36, x0=-.5, x1=.5):
    """What is left of a front wall while one looks into the rooms."""
    prof = [(.05, 0), (.03, .20), (.018, high - .05), (0, high - .012), (-.04, high), (-.24, high), (-.28, high - .012), (-.30, high - .05), (-.30, 0)]
    p, t = np.array(prof), np.gradient(np.array(prof), axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    P, N, C, k = [], [], [], len(prof)
    for x in (x0, x1):
        for (o, u), n in zip(prof, nn):
            P.append((x, u, FACE + o)), N.append((0, n[1], n[0])), C.append(mix(np.ones(3), EARTH, .7 * (1 - min(1, u / .3))))
    P = np.array(P)
    surface(P, [(j, k + j, k + j + 1, j + 1) for j in range(k - 1)], np.c_[P[:, 0], P[:, 1] + P[:, 2]] / SPAN, clay(), C, N)
    for i, sg in ((0, -1), (k, 1)):
        q = P[i:i + k]
        surface(q, [tuple(range(k))], q[:, 1:] / SPAN, clay(), np.tile(STRAW, (k, 1)), np.tile((sg, 0, 0.), (k, 1)))


def stub_door():
    P = [(-.5, .03, FACE + .05), (.5, .03, FACE + .05), (.5, .03, -.25), (-.5, .03, -.25)]
    surface(P, [(0, 1, 2, 3)], np.array(P)[:, [0, 2]] / SPAN, clay(), np.tile(SAND * .8, (4, 1)), np.tile((0, 1.0, 0), (4, 1)))
    for a, b in ((-.5, -.38), (.38, .5)):
        stub('door', .36, a, b)


def step(sg):
    """A low wall that goes up to a full one. sg -1: the full one is on the left."""
    for a, b, h in ((-.5, -.30, 2.02), (-.30, -.08, 1.52), (-.08, .14, 1.05), (.14, .32, .68), (.32, .5, .36)):
        stub('step', h, *((a, b) if sg < 0 else (-b, -a)))


def gable(own, at, up, planes):
    """The wall between two storeys and the slopes of a roof, one cell wide. planes: z = a x + b y + c of the roof, in the old axes, seen from the south."""
    y = at[1] - .14
    top = lambda x: min(a * (x + at[0]) + b * y + c for a, b, c in planes) + up - .26  # (well under the tiles: their thickness hangs over it)
    x0, x1 = own[0] - at[0], own[1] - at[0]
    foot_ = G - LOW + up  # (right on the wall below)
    xs = sorted({x0, x1, *(x for x in (-.5, -.25, 0, .25, .5) if x0 < x < x1)})
    n = 2000
    fine = np.linspace(x0, x1, n)
    hs = np.array([top(x) for x in fine])
    for i in range(1, n - 1):  # where one slope meets the other
        if hs[i] >= hs[i - 1] and hs[i] > hs[i + 1] and min(abs(fine[i] - x) for x in xs) > .01:
            xs = sorted(xs + [fine[i]])
    P, k = [], 4
    for x in xs:
        t = max(top(x), foot_)
        P += [(x, foot_ + (t - foot_) * j / (k - 1), FACE) for j in range(k)]
    P = np.array(P)
    if np.ptp(P[:, 1]) < .01:
        return
    inner = np.clip(1 - np.abs(P[:, 0]) / .5, 0, 1) * np.clip((P[:, 1] - foot_) / .6, 0, 1)
    c = mix(np.ones((len(P), 3)), SAND, .35 * inner * hsh(round(own[0] * 3), round(foot_ * 9), 5))
    fs = [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(len(xs) - 1) for j in range(k - 1)]
    surface(P, fs, uv_wall(P, G), clay(), c, np.tile((0, 0, 1.0), (len(P), 1)))


# ---- what people keep on their roof (scripts/world3d/roof_life.gd lays it out, data/world3d/roofs.json) --------------------------------------------
# Only what no approved model gives: cloth, clay and plaster. x along the scene, z out of it, 0 = the plaster of the roof.
CLAY, SOIL = (.60, .30, .175), (.17, .115, .075)
CREAM, RUST, INDIGO, OCHRE = (np.array(c) for c in ((.90, .83, .69), (.56, .185, .095), (.135, .20, .30), (.74, .50, .19)))


def cloth(P, faces, tone, normal, scale=1.0):
    """Linen: the soft creases of the plaster's face, closer together."""
    P = np.asarray(P, float)
    surface(P, faces, np.c_[P[:, 0] + P[:, 1] * .3, P[:, 2] + P[:, 1]] / (1.5 * scale), clay((1, 1, 1), .5), tone, normal)


def slope_normals(f, x, z, e=.02):
    n = np.stack([-(f(x + e, z) - f(x - e, z)) / (2 * e), np.ones_like(x), -(f(x, z + e) - f(x, z - e)) / (2 * e)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def pole(a, b, r, dice, f=1.0, n=5):
    """A peeled pole from one point to another."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, (0, 0, 1.0) if abs(d[2]) < .8 else (1.0, 0, 0))
    s /= np.linalg.norm(s)
    t = np.cross(d, s)
    P, N, C, uv = [], [], [], []
    long = np.linalg.norm(b - a)
    for k, u in enumerate((0, .5, 1)):
        c = a + (b - a) * u + (s * (hsh(dice, 1) - .5) + t * (hsh(dice, 2) - .5)) * .05 * (k == 1) * min(1, long / 2)
        for i in range(n + 1):
            q = math.tau * i / n + dice
            o = s * math.cos(q) + t * math.sin(q)
            P.append(c + o * r * (1.05 - .15 * u)), N.append(o), C.append((.80 + .25 * u,) * 3)
            uv.append(((u * long + dice * 1.3) / 1.6, (i / n * math.tau * r + dice) / 1.6))
    m = n + 1
    surface(P, [(m * k + i, m * k + i + 1, m * k + m + i + 1, m * k + m + i) for k in range(2) for i in range(n)], uv, wood('beam', 1.5 * f), C, N)
    e = np.array(P[2 * m:2 * m + n])
    surface(e, [tuple(range(n))], (e[:, [0, 2]] - e[:, [0, 2]].mean(0)) / .34 + (.47, .48), wood('end', 1.2 * f), None, np.tile(d, (n, 1)))


def awning(stripe):
    """A shade of striped linen, laced to four poles and hanging a little between them."""
    w, zb, zf, hb, hf, n, m = 1.16, -.80, .84, 2.06, 1.66, 9, 5
    def h(x, z):
        u, t = (np.asarray(x) / w + 1) / 2, (np.asarray(z) - zb) / (zf - zb)
        belly = np.sin(np.pi * np.clip(u, 0, 1)) * np.sin(np.pi * np.clip(t, 0, 1))
        edge = np.sin(np.pi * np.clip(u, 0, 1)) * .055
        return hb + (hf - hb) * t - .13 * belly - edge + .012 * np.sin(u * 21 + t * 3)
    for i in range(n):
        x0, x1 = -w + 2 * w * i / n, -w + 2 * w * (i + 1) / n
        x, z = np.array([(x, zb + (zf - zb) * j / m) for j in range(m + 1) for x in (x0, x1)]).T
        c = np.array(CREAM if i % 2 == 0 else stripe) * (.94 + .10 * hsh(i, 3))
        tone = np.outer(.90 + .10 * np.sin(np.pi * (z - zb) / (zf - zb)), c)
        cloth(np.c_[x, h(x, z), z], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(m)], tone, slope_normals(h, x, z))
        y0, y1, long = float(h(x0, zf)), float(h(x1, zf)), .13  # what hangs over the front rod
        P = [(x0, y0, zf), (x1, y1, zf), (x1, y1 - long, zf + .03), ((x0 + x1) / 2, (y0 + y1) / 2 - long - .045, zf + .035), (x0, y0 - long, zf + .03)]
        cloth(P, [(0, 1, 2, 3, 4)], np.array([1, 1, .8, .78, .8])[:, None] * c * .95, np.tile((0, .25, .97), (5, 1)))
    pole((-w - .07, hb + .0, zb), (w + .07, hb + .0, zb), .028, 3), pole((-w - .07, hf - .02, zf), (w + .07, hf - .02, zf), .028, 5)
    for k, (x, z, y) in enumerate(((-w, zb, hb + .10), (w, zb, hb + .12), (-w, zf, hf + .09), (w, zf, hf + .08))):
        pole((x + .02 * (k % 2), -.02, z), (x, y, z), .042, 7 + k)


def ramada():
    """A roof of brush: forked posts, two beams, a layer of thin poles and reed over them."""
    w, d, h = 1.06, .80, 1.86
    for k, (x, z) in enumerate(((-w, -d), (w, -d), (-w, d), (w, d))):
        pole((x, -.02, z), (x + .03 * (k - 1.5), h, z), .058, 11 + k)
    for k, z in enumerate((-d, d)):
        pole((-w - .20, h + .03, z), (w + .22, h + .05, z), .052, 17 + k)
    for i in range(11):
        x = -w - .05 + (2 * w + .1) * i / 10 + .05 * (hsh(i, 5) - .5)
        pole((x, h + .11, -d - .12 - .14 * hsh(i, 6)), (x + .08 * (hsh(i, 7) - .5), h + .10, d + .14 + .16 * hsh(i, 8)), .026, 23 + i, .9 + .3 * hsh(i, 9), 4)
    n = 12  # the reed, ragged where it ends
    m = M.straw
    for k, (z0, z1, y) in enumerate(((-.12, .80, .150), (-.86, -.04, .175))):
        x = np.linspace(-w - .04, w + .02, n + 1)
        P = [(a, h + y + .02 * hsh(i, k, 31), z0 - .10 * hsh(i, k, 32)) for i, a in enumerate(x)] + [(a, h + y - .02 + .02 * hsh(i, k, 33), z1 + .13 * hsh(i, k, 34)) for i, a in enumerate(x)]
        P += [(a, y_ - .05, z + .01) for a, y_, z in P[n + 1:]]
        q = n + 1
        fs = [(i, i + 1, q + i + 1, q + i) for i in range(n)] + [(q + i, q + i + 1, 2 * q + i + 1, 2 * q + i) for i in range(n)]
        P = np.array(P)
        c = np.array([(.95, .85, .66) for _ in range(q)] + [(.80, .70, .52)] * q + [(.42, .35, .25)] * q) * (.85 + .3 * np.array([hsh(i % q, k, 35) for i in range(3 * q)]))[:, None]
        surface(P, fs, np.c_[P[:, 0], P[:, 2] + P[:, 1]] / .9, material('adobe_reed', m.layer, (1, 1, 1)), c, np.r_[np.tile((0, 1.0, .1), (2 * q, 1)), np.tile((0, .3, .95), (q, 1))])


def turned_clay(prof, x, z, n, tint, dice, tones, y=0.0, wobble=.03):
    """Something turned on the wheel. prof: radius and height, from the foot; tones: how light each of its rings is."""
    p, k = np.array(prof, float), len(prof)
    t = np.gradient(p, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    P, N, C, uv = [], [], [], []
    for i in range(n + 1):
        a = math.tau * i / n + dice
        g = 1 + wobble * (hsh(i % n, dice, 21) - .5)
        for j, (r, u) in enumerate(p):
            P.append((x + r * g * math.sin(a), y + u, z + r * g * math.cos(a))), N.append((nn[j][0] * math.sin(a), nn[j][1], nn[j][0] * math.cos(a)))
            C.append(np.ones(3) * tones[j]), uv.append((i / n * 1.1 + dice, u + r * .5))
    surface(P, [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(n) for j in range(k - 1)], uv, clay(tint, .6), C, N)


def flower_pot(x=0, z=0, r=.20, h=.36, dice=1.0, tint=CLAY):
    turned_clay([(r * .66, 0), (r * .86, h * .55), (r * .97, h * .82), (r * 1.10, h * .84), (r * 1.10, h), (r * .92, h), (r * .88, h * .86)], x, z, 10, tint, dice, (.75, 1.0, .95, 1.15, 1.3, 1.2, .5))
    a = np.arange(8) / 8 * math.tau
    surface(np.c_[x + r * .9 * np.sin(a), np.full(8, h * .88), z + r * .9 * np.cos(a)], [tuple(range(8))], np.c_[np.sin(a), np.cos(a)] * .1, clay((1, 1, 1), .5), np.tile(SOIL, (8, 1)), np.tile((0, 1.0, 0), (8, 1)))


def planter():
    """A trough of clay for herbs and flowers."""
    ring_ = lambda w, d, y, r=.05: [(sx * (w - r * (c == 0)), y, sz * (d - r * (c == 1))) for sx, sz, order in ((1, 1, (0, 1)), (1, -1, (1, 0)), (-1, -1, (0, 1)), (-1, 1, (1, 0))) for c in order]
    w, d = .72, .185
    rows = [ring_(w - .03, d - .03, 0), ring_(w - .005, d - .005, .20), ring_(w + .022, d + .022, .205), ring_(w + .022, d + .022, .265), ring_(w - .025, d - .025, .27), ring_(w - .04, d - .04, .22)]
    P = np.array([p for r in rows for p in r])
    out = P * (1 / w, 0, 1 / d)
    N = out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6) + np.repeat(np.array([0, .1, -.4, .7, 1.2, 0])[:, None] * (0, 1, 0), 8, 0)
    N[40:] *= (-1, 1, -1)
    C = np.repeat(np.array([.72, 1.0, .95, 1.2, 1.35, .5])[:, None], 8, 0) * np.ones(3) * (.92 + .16 * np.array([hsh(i, 41) for i in range(48)]))[:, None]
    surface(P, [(8 * j + i, 8 * j + (i + 1) % 8, 8 * j + 8 + (i + 1) % 8, 8 * j + 8 + i) for j in range(5) for i in range(8)], np.c_[P[:, 0] + P[:, 2], P[:, 1]] / 1.2, clay(CLAY, .6), C, N / np.linalg.norm(N, axis=1, keepdims=True))
    s = np.array(ring_(w - .03, d - .03, .235))
    surface(s, [tuple(range(8))], s[:, [0, 2]], clay((1, 1, 1), .5), np.tile(SOIL, (8, 1)), np.tile((0, 1.0, 0), (8, 1)))


def oven():
    """A bread oven of clay: a dome on a low round step, its mouth to the front, black with soot."""
    def tone(k, a):
        return 1.0
    ring_ = [(.62, 0), (.635, .10), (.60, .145), (.50, .15)]
    turned_clay(ring_, 0, 0, 14, WASH, .3, (.72, .95, 1.03, .85), wobble=.05)
    prof = np.array([(.515, .13), (.52, .28), (.485, .47), (.395, .64), (.25, .765), (.085, .82), (.0, .825)])
    n, k = 14, len(prof)
    t = np.gradient(prof, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    P, N, C, uv = [], [], [], []
    for i in range(n + 1):
        a = math.tau * i / n
        for j, (r, u) in enumerate(prof):
            g = 1 + .03 * (hsh(i % n, j, 45) - .5)
            P.append((r * g * math.sin(a), u, r * g * math.cos(a))), N.append((nn[j][0] * math.sin(a), nn[j][1], nn[j][0] * math.cos(a)))
            c = mix(np.ones(3), SAND, .25 + .5 * hsh(i % n, j, 46))
            soot = max(0, math.cos(a)) ** 6 * float(smooth(.40, .62, u)) * (1 - .5 * float(smooth(.7, .83, u)))
            c = mix(c, (.16, .13, .11), .80 * soot)
            C.append(mix(c, EARTH, .5 * (1 - float(smooth(.13, .3, u))))), uv.append((i / n * 1.1, u))
    surface(P, [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(n) for j in range(k - 1)], uv, clay(), C, N)
    m = 9  # the mouth: a worn arch before the dome and the dark behind it
    a = np.linspace(0, math.pi, m)
    arch = lambda r, up: np.r_[[(r, .14)], np.c_[r * np.cos(a), .27 + up * np.sin(a)], [(-r, .14)]]
    A, B, O = arch(.165, .175), arch(.185, .195), arch(.255, .265)
    q = m + 2
    zz = lambda p, o: .52 * np.sqrt(np.clip(1 - (p[:, 0] / .52) ** 2, 0, 1)) - .34 * np.clip(p[:, 1] - .30, 0, 1) ** 1.3 + o
    P = np.r_[np.c_[O, zz(O, -.01)], np.c_[B, zz(B, .055)], np.c_[A, zz(A, .045)], np.c_[A, zz(A, .030)]]
    way = (np.r_[[(1, 0)], np.c_[np.cos(a), np.sin(a)], [(-1, 0)]])
    N = np.r_[np.c_[way * .8, np.full(q, .6)], np.c_[way * .2, np.ones(q)], np.c_[-way * .5, np.full(q, .8)], np.c_[-way, np.full(q, .1)]]
    C = np.r_[np.tile((.92, .88, .80), (q, 1)), np.tile((.80, .72, .62), (q, 1)), np.tile((.34, .28, .24), (q, 1)), np.tile((.05, .04, .035), (q, 1))]
    surface(P, [(q * j + i, q * j + i + 1, q * j + q + i + 1, q * j + q + i) for j in range(3) for i in range(q - 1)], P[:, :2], clay(), C, N / np.linalg.norm(N, axis=1, keepdims=True))
    D = np.c_[A, zz(A, .032)]  # (the dome runs on behind it)
    surface(D, [tuple(range(q))], D[:, :2], clay((1, 1, 1), .4), np.tile((.022, .017, .014), (q, 1)), np.tile((0, 0, 1.0), (q, 1)))


def puff(x, z, w, d, h, turn, c, y=0.0, band=None):
    """A cushion or a mattress, plump in the middle and drawn in at its corners."""
    m = 5
    a = math.radians(turn)
    g = np.array((-1, -.80, 0, .80, 1))
    f = lambda u, v: h * (1 - np.abs(u) ** 3.2) ** .55 * (1 - np.abs(v) ** 3.2) ** .55
    pull = lambda u, v: 1 - .10 * (1 - np.abs(v) ** 2) * np.abs(u) ** 3
    P, C, N = [], [], []
    for v in g:
        for u in g:
            px, pz, py = u * w / 2 * pull(v, u), v * d / 2 * pull(u, v), .03 + float(f(u, v))
            nx, nz = np.sign(u) * abs(u) ** 2.2 * h / w * 5, np.sign(v) * abs(v) ** 2.2 * h / d * 5
            q = np.array((nx, 1, nz)) / math.sqrt(nx * nx + 1 + nz * nz)
            P.append((x + px * math.cos(a) + pz * math.sin(a), y + py, z - px * math.sin(a) + pz * math.cos(a))), N.append((q[0] * math.cos(a) + q[2] * math.sin(a), q[1], -q[0] * math.sin(a) + q[2] * math.cos(a)))
            tone = np.array(c if band is None or abs(u) > .3 else band)
            C.append(tone * (.62 if max(abs(u), abs(v)) > .9 else 1.0))
    k = len(P)
    rim_ = [i for i in range(m)] + [m * i + m - 1 for i in range(1, m)] + [m * (m - 1) + i for i in range(m - 2, -1, -1)] + [m * i for i in range(m - 2, 0, -1)]
    P += [(P[i][0], y - .002, P[i][2]) for i in rim_]
    N += [(N[i][0] * 2, .1, N[i][2] * 2) for i in rim_]
    C += [np.array(c) * .40] * len(rim_)
    fs = [(m * j + i, m * j + i + 1, m * j + m + i + 1, m * j + m + i) for j in range(m - 1) for i in range(m - 1)] + [(rim_[i], rim_[(i + 1) % len(rim_)], k + (i + 1) % len(rim_), k + i) for i in range(len(rim_))]
    N = np.array(N) / np.linalg.norm(N, axis=1, keepdims=True)
    cloth(P, fs, C, N, .5)


def cushions():
    puff(-.52, .02, .50, .46, .13, 12, RUST), puff(.10, .10, .46, .44, .13, -9, OCHRE), puff(.62, -.08, .48, .46, .13, 31, INDIGO, 0, CREAM * .9)


def rug(bands, w=1.85, d=1.20, middle=True):
    """A woven rug: a patterned field between striped ends, with its fringe."""
    x = np.cumsum([0] + [b[0] for b in bands])
    x = -w / 2 + x / x[-1] * w
    zs = np.array([-d / 2, 0, d / 2])
    lift = lambda a, b: .014 + .008 * math.sin(a * 5 + b * 4) ** 2
    for i, (_, c, field) in enumerate(bands):
        P = [(a, lift(a, b), b + .012 * math.sin(a * 9)) for b in zs for a in (x[i], x[i + 1])]
        P = np.array(P)
        if field:
            m, uv = material('adobe_kilim', M.carpet.layer, (1, 1, 1)), P[:, [0, 2]] / 1.5
        else:
            m, uv = material('adobe_weave', M.canvas.layer, (1, 1, 1)), P[:, [0, 2]] / .45
        surface(P, [(0, 1, 3, 2), (2, 3, 5, 4)], uv, m, np.tile(c, (6, 1)) * (1 if field else 1.5), np.tile((0, 1.0, 0), (6, 1)))
    n = 9
    for s in (-1, 1):  # the fringe
        P, fs = [], []
        for i in range(n):
            z = -d / 2 + d * (i + .5) / n
            P += [(s * w / 2, .012, z - .045), (s * w / 2, .012, z + .045), (s * (w / 2 + .10), .006, z + .02 * (hsh(i, s) - .5))]
            fs.append((3 * i, 3 * i + 1, 3 * i + 2))
        P = np.array(P)
        surface(P, fs, P[:, [0, 2]], clay((1, 1, 1), .5), np.tile(CREAM * .85, (len(P), 1)), np.tile((0, 1.0, 0), (len(P), 1)))


RUGS = {'a': [(.10, RUST, 0), (.07, CREAM, 0), (.10, INDIGO, 0), (.05, OCHRE, 0), (1.1, (.95, .80, .72), 1), (.05, OCHRE, 0), (.10, INDIGO, 0), (.07, CREAM, 0), (.10, RUST, 0)],
        'b': [(.14, INDIGO, 0), (.08, CREAM, 0), (.16, OCHRE, 0), (.05, RUST, 0), (.20, CREAM, 0), (.06, INDIGO, 0), (.24, RUST, 0), (.06, INDIGO, 0), (.20, CREAM, 0), (.05, RUST, 0), (.16, OCHRE, 0), (.08, CREAM, 0), (.14, INDIGO, 0)]}


def soft_block(x0, x1, z0, z1, h, r=.05, tint=WASH):
    """A block of plastered clay with worn edges: what is seen of it from above and before."""
    def ring_(o, y):
        return [(x0 - o, y, z0 - o), (x1 + o, y, z0 - o), (x1 + o, y, z1 + o), (x0 - o, y, z1 + o)]
    rows = [ring_(.045, 0), ring_(.01, .07), ring_(0, h - r), ring_(-r * .3, h - r * .3), ring_(-r, h)]
    P = np.array([p for q in rows for p in q])
    c = np.array(((x0 + x1) / 2, 0, (z0 + z1) / 2))
    out = np.sign(P - c) * (1, 0, 1)
    up = np.repeat([.2, .1, .15, .9, 6.0], 4)
    N = out + np.c_[np.zeros(20), up, np.zeros(20)]
    C = np.repeat([.70, .90, 1.0, 1.08, 1.02], 4)[:, None] * mix(np.ones((20, 3)), EARTH, np.repeat([.5, .2, 0, 0, 0], 4))
    fs = [(4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i) for j in range(4) for i in range(4)] + [(16, 17, 18, 19)]
    surface(P, fs, np.c_[P[:, 0] + P[:, 1] * .7, P[:, 2] + P[:, 1] * .7] / SPAN, clay(tint), C, N / np.linalg.norm(N, axis=1, keepdims=True))


def bed():
    """A sleeping bench: plastered clay, a straw mattress, a striped blanket thrown back."""
    soft_block(-1.12, 1.12, -.56, .50, .24)
    puff(-.02, -.03, 1.98, .86, .10, 0, CREAM * .92, .235)
    puff(-.74, -.04, .36, .66, .09, 4, RUST, .325, CREAM)
    f = lambda x, z: .352 - .19 * np.clip((np.abs(np.asarray(z) + .03) - .40) / .14, 0, 1) ** 1.4 + .010 * np.sin(np.asarray(x) * 17 + np.asarray(z) * 6)
    x = np.linspace(-.30, .99, 10)
    z = np.array([-.50, -.36, -.03, .30, .42, .52])
    for i in range(9):
        X, Z = np.array([(a, b) for b in z for a in (x[i], x[i + 1])]).T
        c = (INDIGO, CREAM, INDIGO, OCHRE, INDIGO, CREAM, INDIGO, OCHRE, INDIGO)[i] * 1.15
        cloth(np.c_[X, f(X, Z), Z], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(5)], np.tile(c, (12, 1)) * np.repeat([.6, 1, 1, 1, .85, .6], 2)[:, None], slope_normals(f, X, Z), .5)
    puff(-.32, -.03, .16, .96, .05, 0, CREAM * .95, .33)  # (its turned edge)


def flue():
    """The kitchen's smoke comes out here."""
    soft_block(-.17, .17, -.17, .17, .52, .04)
    turned_clay([(.135, .50), (.125, .62), (.105, .74), (.135, .78), (.130, .83), (.09, .82), (.075, .70)], 0, 0, 9, CLAY, .4, (.8, 1.0, .85, .8, .62, .3, .06))


def stage():
    """A cell of the raised part of a roof."""
    g = (-.5, 0, .5)
    P = np.array([(x, .20, z) for z in g for x in g])
    c = np.ones((9, 3)) * 1.10
    c[4] *= 1.05
    k = [0, 2, 8, 6]
    surface(P[k] * (1, RISE / .20, 1), [(0, 1, 2, 3)], np.c_[P[k, 0], -P[k, 2]] / SPAN, clay(ROOF, .6), c[k], np.tile((0, 1.0, 0), (4, 1)))


RISE = .26  # (roofs.json: "stage_up")
STEP_EDGE = [(-.17, RISE - .004), (-.155, RISE + .022), (.01, RISE + .026), (.042, RISE + .012), (.058, RISE - .025), (.060, .06), (.10, .0)]  # its lip, whitewashed like the walls


def stage_edge(turn=False):
    """The step up to it, along the southern border of its cell. turn: the corner where two of them meet."""
    p = np.array(STEP_EDGE)
    t = np.gradient(p, axis=0)
    nn = np.c_[-t[:, 1], t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    ways = [(0, math.radians(a)) for a in (0, 30, 60, 90)] if turn else [(x, 0) for x in (-.5, -.17, .17, .5)]
    P, N, C, k = [], [], [], len(p)
    for i, (x, a) in enumerate(ways):
        for j, (o, h) in enumerate(p):
            o_ = o + (0 if turn or i in (0, 3) or j <= 1 else .012 * (hsh(i, j, 47) - .5))
            P.append((.5 + max(o_, 0) * math.sin(a), h, .5 + max(o_, 0) * math.cos(a)) if turn else (x, h, .5 + o_))
            N.append((nn[j][0] * math.sin(a), nn[j][1], nn[j][0] * math.cos(a))), C.append(mix(np.ones(3) * (.94, 1.0, 1.0, 1.0, .96, .90, .70)[j], EARTH, (0, 0, 0, 0, 0, .15, .5)[j]))
    P = np.array(P)
    surface(P, [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(3) for j in range(k - 1)], np.c_[P[:, 0] + (P[:, 2] - .5 if turn else 0), P[:, 1] + P[:, 2]] / SPAN, clay(), C, N)


def divide(end=False):
    """A low wall across the roof, a cell long. end: it stops there (at -x), worn round."""
    prof = [(.165, 0), (.135, .07), (.125, .30), (.135, .335), (.115, .385), (.055, .415), (-.055, .415), (-.115, .385), (-.135, .335), (-.125, .30), (-.135, .07), (-.165, 0)]
    p = np.array(prof)
    t = np.gradient(p, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    nn = nn * np.sign(nn[0][0])
    k = len(p)
    xs = [.5, .17, -.17, -.5] if not end else [.5, .05, -.26, -.36, -.42]
    P, N, C = [], [], []
    for i, x in enumerate(xs):
        s = (1, 1, 1, .80, .42)[i] if end else 1
        for j, (o, h) in enumerate(p):
            w = 0 if i in (0, 3) and not end or i == 0 else .014 * (hsh(i, j // 3, 49) - .5)
            P.append((x, h * (1 - (1 - s) * .12) + w * (h > .2), (o + w) * s)), N.append((-(1 - s) * 1.6, nn[j][1], nn[j][0]))
            c = mix(np.ones(3) * (.72 if h == 0 else .92 if h < .1 else 1.0 if h < .32 else 1.08), EARTH, .45 * (h == 0) + .2 * (h == .07))
            C.append(c)
    P, N = np.array(P), np.array(N)
    fs = [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(len(xs) - 1) for j in range(k - 1)]
    if end:
        fs.append(tuple(k * (len(xs) - 1) + j for j in range(k)))
    surface(P, fs, np.c_[P[:, 0], P[:, 1] + P[:, 2]] / SPAN, clay(), C, N / np.linalg.norm(N, axis=1, keepdims=True))


def mended(dice, tint):
    """A patch where the roof was plastered again, by hand."""
    n = 15
    a = np.arange(n) / n * math.tau
    r = np.array([(.50 + .10 * math.sin(2 * t + dice) + .07 * math.sin(3 * t + dice * 3) + .08 * (hsh(i, dice, 51) - .5)) for i, t in enumerate(a)])
    way = np.c_[np.sin(a) * 1.25, np.cos(a) * .85]
    P = np.r_[[(0, .010, 0)], np.c_[way[:, 0] * r * .90, np.full(n, .010), way[:, 1] * r * .90], np.c_[way[:, 0] * r * 1.12, np.full(n, .003), way[:, 1] * r * 1.12]]
    fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + (i + 1) % n, 1 + n + (i + 1) % n, 1 + n + i) for i in range(n)]
    N = np.r_[np.tile((0, 1.0, 0), (1 + n, 1)), np.c_[way[:, 0] * .2, np.full(n, 1.0), way[:, 1] * .2]]
    c = np.r_[np.tile(tint, (1 + n, 1)), np.ones((n, 3))] * np.r_[.96 + .08 * np.array([hsh(i, dice, 52) for i in range(1 + n)]), np.ones(n)][:, None]
    surface(P, fs, np.c_[P[:, 0], -P[:, 2]] / SPAN + dice, clay(ROOF, .6), c, N / np.linalg.norm(N, axis=1, keepdims=True))


def drain():
    """Where the rain runs to a spout: a shallow worn channel between two soft lips, dark with damp."""
    across = [(-.20, 0, 1.0), (-.12, .022, 1.06), (-.055, .008, .58), (.055, .008, .55), (.12, .022, 1.06), (.20, 0, 1.0)]
    along = [(-.30, 1.0), (-.75, 1.0), (-1.20, .85), (-1.62, .35)]
    P = np.array([(x * s + .05 * math.sin(z * 3), y * s + .003, z) for z, s in along for x, y, _ in across])
    C = np.array([mix(np.ones(3), DAMP * .9, .6 * (1 - smooth(-.3, -1.6, z)) if False else .35) * (c if s > .5 else .5 + c / 2) for z, s in along for _, _, c in across])
    N = np.array([((-.5, 0, .4, -.4, 0, .5)[i % 6], 1, 0) for i in range(24)], float)
    surface(P, [(6 * j + i, 6 * j + i + 1, 6 * j + 7 + i, 6 * j + 6 + i) for j in range(3) for i in range(5)], np.c_[P[:, 0], -P[:, 2]] / SPAN, clay(ROOF, .6), C, N / np.linalg.norm(N, axis=1, keepdims=True))


ROOFTOP = {
    'adobe_awning_a': lambda: awning(RUST), 'adobe_awning_b': lambda: awning(INDIGO), 'adobe_awning_c': lambda: awning(OCHRE), 'adobe_ramada': ramada,
    'adobe_rug_a': lambda: rug(RUGS['a']), 'adobe_rug_b': lambda: rug(RUGS['b']), 'adobe_cushions': cushions, 'adobe_bed': bed,
    'adobe_oven': oven, 'adobe_planter': planter, 'adobe_pot': flower_pot, 'chimneyroof_adobe': flue,
    'adobe_jar': lambda: jar(0, 0, .46, .165, 1.0),
    'adobe_jars': lambda: (jar(-.42, -.04, .50, .175, .4), jar(.02, -.08, .40, .150, 1.9, tint=(.50, .27, .17)), jar(.40, .02, .30, .118, 2.8, tint=(.70, .42, .26))),
    'adobe_stage': stage, 'adobe_stage_edge': stage_edge, 'adobe_stage_corner': lambda: stage_edge(True), 'adobe_divide': divide, 'adobe_divide_end': lambda: divide(True),
    'adobe_patch_a': lambda: mended(1.3, (1.20, 1.18, 1.14)), 'adobe_patch_b': lambda: mended(4.1, (.80, .77, .73)), 'adobe_drain': drain}


# ---- which model stands for which piece of the kit ---------------------------------------------------------------------------------------------
def dress(pieces, high, kit, done):
    four = lambda n: ['adobe_%s_%s' % (n, c) for c in 'abcd']
    w, a, f = 'walls4_adobe/', 'addons4_adobe/', 'roofs_flat_adobe/'

    def put(name, make, low=False, turns=(0, 1)):
        def made():
            make()
            if turns:
                LH.cull(PARTS[core._now[-1]], turns)
        pieces[name] = made
        done[name] = 'adobe'
        (high.discard if low else high.add)(name)

    def both(i, mesh, **more):
        for s in 'LR':
            kit[i + '_' + s].update(mesh=mesh, **more)

    for k, c in enumerate('abcd'):
        put('adobe_plinth_' + c, lambda k=k: plinth(k))
        put('adobe_wall_' + c, lambda k=k: cell(k, 0))
        put('adobe_upper_' + c, lambda k=k: cell(k, 1))
        put('adobe_window_' + c, lambda k=k: cell(k, 0, 'window'))
        put('adobe_upper_window_' + c, lambda k=k: cell(k, 1, 'window'))
        put('adobe_parapet_' + c, lambda k=k: rim(k))
        put('adobe_parapet_back_' + c, lambda k=k: rim(k, True))
    for (fl, k) in PATCH:
        put('adobe_%s_%s_bare' % ('upper' if fl else 'wall', 'abcd'[k]), lambda fl=fl, k=k: cell(k, fl, 'bare'))
    bare = lambda n, k: [m + '_bare' if i == k else m for i, m in enumerate(four(n))]
    both(w + 'plinth', four('plinth'), walk=True)
    both(w + 'wall_plain', four('wall'), walk=True), both(w + 'wall_plain2', four('wall'), walk=True), both(w + 'wall_plain3', four('wall'), walk=True)
    both(w + 'wall_window', four('window'), walk=True), both(w + 'upper_window', four('upper_window'), walk=True)
    kit[w + 'wall_plain2_R']['mesh'] = bare('wall', 2)  # (few: one kind of wall in one direction)
    for s, k in (('L', 1), ('R', 3)):
        kit[w + 'upper_plain_' + s].update(mesh=bare('upper', k), walk=True)
    both(f + 'parapet', four('parapet'), walk=True), both(f + 'parapet_back', four('parapet_back'), walk=True)
    for i in [i for i in kit if i.startswith(f + 'flat_deck')]:
        at = i.partition('flat_deck')[2]  # (which sides have a parapet)
        kit[i]['mesh'] = ['flat_deck_adobe%s_%s' % (at, c) for c in ('abcd' if not at else 'ab')]
        for k, n in enumerate(kit[i]['mesh']):
            put(n, lambda k=k, at=at: deck(k, sides=at), turns=())
    kit[f + 'flat_deck_py_nx']['mesh'] = 'flat_deck_adobe_hatch'
    kit[f + 'flat_deck_py_nx_plain'] = dict(kit[f + 'flat_deck_py_nx'], mesh='flat_deck_adobe_py_nx_a')  # (KitHouse: a second corner of that kind)
    put('flat_deck_adobe_py_nx_a', lambda: deck(0, sides='py_nx'), turns=())
    put('flat_deck_adobe_hatch', hatch_deck, turns=())
    for n, make in ROOFTOP.items():
        put(n, make, True, ())
    for i, n, fl in (('post_outer', 'corner', 0), ('post_outer_upper', 'corner_up', 1)):
        put('adobe_' + n, lambda fl=fl: corner(fl), turns=(0,))
        for c in ('_sw', '_ne'):  # (KitHouse.of_style)
            kit[w + i + c] = dict(kit[w + i], mesh='adobe_' + n + c)
            put('adobe_' + n + c, lambda fl=fl, c=c: corner(fl, c), turns=(0,))
    put('adobe_plinth_corner', lambda: kerb(-.08, .03, -.08, .03, PL - .03), True, (0,))
    put('adobe_pier', pier, turns=())
    put('adobe_parapet_in', pier, turns=())
    for k, c in enumerate('abcd'):
        put('adobe_door_' + c, lambda k=k: door(False, k), turns=()), put('adobe_door_open_' + c, lambda k=k: door(True, k), turns=())
        put('adobe_shop_' + c, lambda k=k: shop(True, k), turns=()), put('adobe_shop_shut_' + c, lambda k=k: shop(False, k), turns=())
        put('adobe_upper_door_' + c, lambda k=k: upper_door(k), turns=())
    both(w + 'wall_door_closed', four('door'), walk=True), both(w + 'wall_door_open', four('door_open'), walk=True), both(w + 'upper_door', four('upper_door'), walk=True)
    both(w + 'shop_open', four('shop'), walk=True), both(w + 'shop_bay', four('shop'), walk=True), both(w + 'shop_closed', four('shop_shut'), walk=True)
    put('adobe_stub_a', lambda: stub('a'), True), put('adobe_stub_b', lambda: stub('b', .345), True), put('adobe_stub_door', stub_door, True)
    put('adobe_step_l', lambda: step(-1), True), put('adobe_step_r', lambda: step(1), True)
