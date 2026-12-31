"""What outlaws build round their fire (S5-16): a lookout on four poles, a piece of palisade, crossed stakes in the way, a pot on three legs, a log
to sit on, a bed on the ground, their banner, and a pole for a skull. Everything else in a camp exists already (tents, fire, chest, crates, sacks,
barrels, cage, weapon rack) and is not made again.

  w3 blender tools/world3d/pieces/camps.py [-- --only=cp_lookout]      writes build/world3d/pieces/camps.blend and its lines in data/world3d/pieces/street.json
  then bake_piece.py on it, out to assets/world3d/pieces

Axes: x to the east, h up, z to the south; each piece stands with its middle at 0, 0. The ways of making are those of the desert's kit."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'kit'), os.path.join(HERE, '..')]
import bpy
import numpy as np
import desert_kit as K
from adobe_house import CREAM, clay, cloth, hsh, wood
from desert_kit import box, lathe, surface
from setkit.core import BUILD, M, PARTS, build, part

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
IRON = lambda f=1.0: M.iron.tinted(.30 * f, .28 * f, .26 * f)
ROPE = lambda: M.rope.tinted(.80, .66, .45)
BLOOD, HIDE, FUR = np.array((.30, .045, .04)), np.array((.50, .33, .19)), np.array((.23, .16, .10))


def log(a, b, r0, r1, dice, f=1.0, n=7, point=0.0, bark=True):
    """A round pole from a to b with its bark on; point: so long a tip is hewn at b, pale."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, (0, 0, 1.0) if abs(d[2]) < .8 else (1.0, 0, 0))
    s /= np.linalg.norm(s)
    t = np.cross(d, s)
    long = np.linalg.norm(b - a)
    bow = (s * (hsh(dice, 1) - .5) + t * (hsh(dice, 2) - .5)) * .06 * min(1, long / 2)
    us = [0, .35, .7, 1] if long > .7 else [0, 1]
    end = 1 - point / long
    P, N, C, uv = [], [], [], []
    for u in us:
        c = a + (b - a) * u * end + bow * math.sin(math.pi * u)
        for i in range(n + 1):
            q = math.tau * i / n + dice
            o = s * math.cos(q) + t * math.sin(q)
            w = 1 + .16 * (hsh(i % n, dice, round(u * 9)) - .5)
            P.append(c + o * (r0 + (r1 - r0) * u) * w), N.append(o), C.append(np.ones(3) * f * (.78 + .34 * hsh(i % n, dice, 5)) * (.62 if u == 0 else 1)), uv.append((u * long / 1.6 + dice * .37, i / n * math.tau * r0 / 1.6))
    k = n + 1
    m = wood('beam', 1.0 if bark else 1.5)
    surface(P, [(j * k + i, j * k + i + 1, j * k + k + i + 1, j * k + k + i) for j in range(len(us) - 1) for i in range(n)], uv, m, C, N)
    top = np.array(P[-k:-1])
    if point:
        tip = b
        Q = np.r_[np.repeat(top, 2, 0), np.tile(tip, (n, 1))]
        for i in range(n):  # hewn with an axe: flat faces
            p, q = top[i], top[(i + 1) % n]
            nn = np.cross(q - p, tip - p)
            nn /= max(np.linalg.norm(nn), 1e-9)
            if nn @ (p - (a + (b - a) * end)) < 0:
                nn = -nn
            surface([p, q, tip], [(0, 1, 2)], [(0, 0), (.05, 0), (.02, .12)], wood('end', 1.25), np.array([.85, .85, 1.25])[:, None] * np.ones(3) * (.85 + .3 * hsh(i, dice, 8)), [nn] * 3)
        return Q
    surface(top, [tuple(range(n))], top[:, :2] / .5, wood('end', 1.1), np.full((n, 3), 1.15), [d] * n)
    return top


def lash(c, r, axis, dice=0, turns=3):
    """Rope wound round a joint. axis 0, 1, 2: along x, h or z."""
    for k in range(turns):
        o = (k - (turns - 1) / 2) * .026
        ring = [(math.cos(math.tau * i / 8), math.sin(math.tau * i / 8)) for i in range(9)]
        P, N = [], []
        for h, q in ((-.014, .94), (0, 1.12), (.014, .94)):
            for x, y in ring:
                v = {0: (h + o, x * r * q, y * r * q), 1: (x * r * q, h + o, y * r * q), 2: (x * r * q, y * r * q, h + o)}[axis]
                P.append(np.array(c) + v)
                N.append({0: (0, x, y), 1: (x, 0, y), 2: (x, y, 0)}[axis])
        surface(P, [(j * 9 + i, j * 9 + i + 1, j * 9 + 10 + i, j * 9 + 9 + i) for j in (0, 1) for i in range(8)], np.array([(i / 8, j * .1) for j in range(3) for i in range(9)]), ROPE(), np.repeat([.7, 1.15, .7], 9)[:, None] * np.ones(3), N)


def sheet(f, us, vs, tone, holes=0.0, mat=None, back=True):
    """A skin or a cloth: f(u, v) -> place, seen from both sides; holes: how ragged the lower edge is."""
    n, m = len(us), len(vs)
    P = np.array([f(u, v) for v in vs for u in us])
    F = [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(m - 1) for i in range(n - 1)]
    N = np.zeros_like(P)
    for q in F:
        w = np.cross(P[q[1]] - P[q[0]], P[q[3]] - P[q[0]])
        for i in q:
            N[i] += w
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    C = np.array([np.asarray(tone(u, v)) for v in vs for u in us])
    if back:
        N2 = -N
        surface(P + N2 * .006, [q[::-1] for q in F], np.array([(u, v) for v in vs for u in us]) * .9, mat or clay((1, 1, 1), .6), C * .55, N2)
    surface(P, F, np.array([(u, v) for v in vs for u in us]) * .9, mat or clay((1, 1, 1), .6), C, N)


def palisade():
    """Two cells of it: trunks rammed into the ground side by side, sharpened, a rail lashed behind them."""
    for i in range(12):
        x = -.98 + .178 * i
        h, r = 1.72 + .42 * hsh(i, 1, 3), .078 + .018 * hsh(i, 2, 3)
        lean = .10 * (hsh(i, 4) - .5)
        log((x, -.05, .04 * (hsh(i, 5) - .5)), (x + lean, h, .06 * (hsh(i, 6) - .5)), r * 1.05, r * .9, i * 1.7, .92 + .25 * hsh(i, 7), 7, .24)
    for h in (.52, 1.28):
        log((-1.06, h, -.12), (1.06, h + .03, -.12), .045, .04, h * 9, 1.0, 6)
        for i in (1, 5, 9):
            lash((-.98 + .178 * i, h + .01, -.05), .125, 0, i, 2)


def barrier():
    """Stakes crossed on a beam: nobody rides in here."""
    log((-.95, .52, 0), (.95, .55, 0), .07, .062, 3, 1.0)
    for i in range(7):
        x = -.78 + .26 * i
        for s in (-1, 1):
            q = .06 * (hsh(i, s) - .5)
            log((x + q + s * .02, -.02, -s * .52), (x - q + s * .02, 1.02 + .12 * hsh(i, s, 4), s * .50), .036, .030, i * 3 + s, 1.05 + .25 * hsh(i, s, 5), 6, .16)
        if i % 2 == 0:
            lash((x, .54, 0), .092, 0, i)


def lookout():
    """Four poles, a floor of split logs, a rail and a steep roof of shakes; a ladder at its south side."""
    top, w = 2.36, .74
    for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        log((sx * (w + .24), -.05, sz * (w + .24)), (sx * (w - .10), 3.98, sz * (w - .10)), .082, .058, i * 4 + 1, 1.0)
    at = lambda h: w + .24 - .34 * h / 4.1  # how far out the poles stand at a height
    for h in (1.10,):  # braces, crossed
        for k in range(4):
            a, b = [((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))][k]
            log((a[0] * at(.25), .25, a[1] * at(.25)), (b[0] * at(2.0), 2.0, b[1] * at(2.0)), .036, .032, k * 5 + 2, .95, 5)
    for s in (-1, 1):
        log((-w - .22, top - .10, s * at(top)), (w + .22, top - .08, s * at(top)), .058, .05, 21 + s, 1.0)
        for sx in (-1, 1):
            lash((sx * at(top), top - .09, s * at(top)), .10, 1, s + sx)
    for i in range(11):
        x = -.78 + .156 * i
        log((x, top + .01, -w - .16 - .06 * hsh(i, 3)), (x + .02 * (hsh(i, 5) - .5), top + .015, w + .14 + .08 * hsh(i, 4)), .066, .062, 30 + i, 1.05 + .3 * hsh(i, 6), 6)
    r = at(top + .75)
    for k, (a, b) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((-1, -1), (-1, 1)))):
        for h in (.42, .84):
            log((a[0] * r * 1.10, top + h, a[1] * r * 1.10), (b[0] * r * 1.10, top + h + .02, b[1] * r * 1.10), .034, .032, 50 + k * 3 + h, 1.0, 5)
    log((-r * 1.10, top + .84, r * 1.06), (-.22, top + .84, r * 1.06), .034, .03, 71, 1.0, 5), log((.42, top + .84, r * 1.06), (r * 1.10, top + .84, r * 1.06), .034, .03, 73, 1.0, 5)
    # hides hung on the rail, as shields against arrows
    for k, (x, c) in enumerate(((-.40, HIDE), (.30, FUR * 1.5))):
        sheet(lambda u, v, x=x: (x + (u - .5) * .62 + .03 * math.sin(v * 5), top + .90 - v * .70 - .05 * math.sin(u * 9 + x * 5) * v, r * 1.10 + .05 + .035 * math.sin(u * 8 + x)), np.linspace(0, 1, 6), np.linspace(0, 1, 4),
              lambda u, v, c=c: c * (.80 + .4 * hsh(round(u * 5), round(v * 3), k)))
    # the roof: steep, four sides of split shakes on rafters that cross at the top (the owner, 30 December: not a flat one)
    e, y0, high, rows = 1.20, 3.72, 1.42, 6
    for k in range(4):
        sx, sz = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k]
        log((sx * (e + .03), y0 - .06, sz * (e + .03)), (-sx * .16, y0 + high + .17, -sz * .16), .046, .034, 80 + k, 1.0, 6)
    for k in range(4):  # the plates that it lies on
        c, q = math.cos(math.pi / 2 * k), math.sin(math.pi / 2 * k)
        at_ = lambda x, h, z: (c * x + q * z, h, -q * x + c * z)
        log(at_(-.92, y0 + .13, .84), at_(.92, y0 + .14, .84), .046, .042, 86 + k, 1.0, 6)
        out = np.array(at_(0, e, high)) / math.hypot(e, high)
        surface([at_(-e, y0, e), at_(e, y0, e), at_(0, y0 + high, 0)], [(0, 2, 1)], [(0, 0), (1.4, 0), (.7, 1)], wood('beam', 1.0), np.full((3, 3), .35), [-out] * 3)  # seen from below
        for r in range(rows):
            t0, t1 = r / rows - (.03 if r == 0 else 0), min((r + 1.30) / rows, 1.0)
            half, up = e * (1 - t0), e * (1 - t1)
            n = max(1, round(half * 2 / .27))
            cuts = [-half + 2 * half * (i + (.34 * (hsh(i, r, k) - .5) if 0 < i < n else 0)) / n for i in range(n + 1)]
            for i in range(n):
                a, b = cuts[i] + .008, cuts[i + 1] - .008
                drop = .030 * hsh(i, r, k, 3) + (.05 if hsh(i, r, k, 9) > .86 else 0)
                lift = .034 + .016 * hsh(i, r, k, 4)
                put = lambda x, t, d: np.array(at_(x, y0 + high * t, e * (1 - t))) + out * d
                P = [put(a, t0 - drop, lift), put(b, t0 - drop, lift), put(np.clip(b, -up, up), t1, .012), put(np.clip(a, -up, up), t1, .012), put(a, t0 - drop, 0), put(b, t0 - drop, 0)]
                g = (.80 + .55 * hsh(i, r, k, 5)) * (1.15 if hsh(i, r, k, 6) > .8 else 1)
                shade = np.array([1.12, 1.12, .62, .62])[:, None] * g * np.array((1.0, .97, .92))
                long = math.hypot(e, high) * (t1 - t0) / 1.6
                spin = hsh(i, r, k, 7) * 3
                surface(P[:4], [(0, 1, 2, 3)], [(spin, a / 1.6), (spin, b / 1.6), (spin + long, b / 1.6), (spin + long, a / 1.6)], wood('beam', 1.35), shade, [out] * 4)
                down = np.array(at_(0, -high, e)) / math.hypot(e, high)
                surface([P[4], P[5], P[1], P[0]], [(0, 1, 2, 3)], [(0, 0), (.2, 0), (.2, .04), (0, .04)], wood('end', 1.1), np.full((4, 3), .9 * g), [down] * 4)
    lash((0, y0 + high + .02, 0), .085, 1, 3, 4)
    # the ladder
    for s in (-1, 1):
        log((.10 + s * .20, -.02, 1.52), (.10 + s * .17, top + .52, .92), .034, .028, 90 + s, 1.1, 6)
    for i in range(8):
        t = (i + .7) / 8.8
        log((.10 - .25, -.02 + (top + .54) * t, 1.52 - .60 * t), (.10 + .25, -.02 + (top + .54) * t + .01, 1.52 - .60 * t), .021, .020, 95 + i, 1.25, 5)


def pot():
    """Three legs over the fire, a chain, and an iron pot with something in it."""
    apex = np.array((0, 1.62, 0))
    for i in range(3):
        a = math.tau * i / 3 + .52
        foot = np.array((.78 * math.cos(a), -.02, .78 * math.sin(a)))
        log(foot, apex + (foot - apex) * -.10, .034, .026, i * 7 + 2, 1.05, 6)
    lash((0, 1.62, 0), .075, 1, 1, 4)
    for i in range(11):  # links
        y = 1.55 - .045 * i
        q = i % 2 == 0
        box(-.014 if q else -.004, .014 if q else .004, y - .026, y + .026, -.004 if q else -.014, .004 if q else .014, IRON(1.2), 1.0, .5)
    prof = [(.0, .62), (.10, .625), (.19, .68), (.235, .78), (.225, .88), (.190, .935), (.205, .965), (.200, .985), (.172, .975), (.165, .91)]
    lathe(prof, 0, 0, 16, IRON(.8), (.45, .5, .7, 1.0, .9, .75, 1.3, 1.4, .9, .4), scale=.5)
    lathe([(.170, .915), (.09, .925), (0, .92)], 0, 0, 12, clay((1, 1, 1), .4), [np.array((.36, .17, .06)) * k for k in (.6, 1.0, 1.15)], scale=.5)
    for i in range(9):  # what swims in it
        a, r = hsh(i, 1) * 6.3, .13 * hsh(i, 2) ** .5
        lathe([(.026, .915), (.024, .935), (0, .945)], r * math.cos(a), r * math.sin(a), 5, clay((1, 1, 1), .4), [np.array(((.62, .28, .05), (.50, .42, .22), (.24, .30, .08))[i % 3]) * k for k in (.7, 1.0, 1.2)], scale=.3)
    n = 10  # its handle
    pts = [(.205 * math.cos(math.pi * k / n), .93 + .19 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        P = np.array([(x0, y0, -.008), (x1, y1, -.008), (x1, y1, .008), (x0, y0, .008)])
        for up in (1, -1):
            surface(P + (0, up * .007, 0), [(0, 1, 2, 3)[::up]], np.zeros((4, 2)), IRON(1.2), np.ones((4, 3)), np.tile((0, up, 0.0), (4, 1)))


def seat():
    """A log with its upper side hewn flat, two stones under it."""
    n, long, r = 11, 1.50, .175
    ring = [(min(max(-math.cos(math.tau * i / n), -1), .62) * r, math.sin(math.tau * i / n) * r) for i in range(n)]
    P, N, C, uv, F = [], [], [], [], []
    xs = np.linspace(-long / 2, long / 2, 5)
    for j, x in enumerate(xs):
        for i in range(n + 1):
            y, z = ring[i % n]
            w = 1 + .07 * (hsh(i % n, j, 3) - .5)
            flat = y > .60 * r
            P.append((x, .20 + y * w, z * w)), N.append((0, 1.0, 0) if flat else (0, y / r, z / r)), uv.append((x / 1.6, i / n * .7))
            C.append(np.ones(3) * ((1.55 if flat else .85) * (.88 + .24 * hsh(i % n, j, 4))))
    k = n + 1
    F = [(j * k + i, j * k + i + 1, j * k + k + i + 1, j * k + k + i) for j in range(4) for i in range(n)]
    surface(P, F, uv, wood('beam', 1.05), C, N)
    for s, j in ((-1, 0), (1, 4)):  # its ends, with rings
        c = np.array((xs[j] + s * .002, .185, 0))
        for q0, q1, g in ((1.0, .66, .95), (.66, .60, .60), (.60, .32, 1.1), (.32, .27, .65), (.27, 0, 1.2)):
            a = [np.array((xs[j], .20 + y, z)) for y, z in ring]
            A, B = [c + (p - c) * q0 for p in a], [c + (p - c) * q1 for p in a]
            surface(A + B, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], np.array([(p[2], p[1]) for p in A + B]) / .8, wood('end', 1.1), np.full((2 * n, 3), g), np.tile((s, 0, 0.0), (2 * n, 1)))
    for x in (-.52, .50):
        lathe([(.15, 0), (.16, .05), (.12, .095), (0, .105)], x, .02, 7, clay((.55, .53, .50), .5), (.6, .9, 1.1, 1.15), 0, x * 9, scale=.6, wobble=.25)


def bed():
    """Somebody sleeps here: a hide on the ground, a blanket thrown back, a rolled pack for a pillow."""
    f = lambda u, v: ((u - .5) * (1.78 + .10 * math.sin(v * 7)), .018 + .012 * math.sin(u * 13 + v * 6) + .012 * math.sin(v * 17), (v - .5) * (.88 + .12 * math.sin(u * 6 + 1)))
    sheet(f, np.linspace(0, 1, 11), np.linspace(0, 1, 7)[::-1], lambda u, v: FUR * (1.5 if .15 < v < .85 else 1.0) * (.75 + .5 * hsh(round(u * 10), round(v * 6))), back=False)
    red = lambda u: np.array((.13, .17, .20)) if (int(u * 9.99) % 3) else np.array((.42, .13, .08))
    g = lambda u, v: (-.12 + u * .96, .045 + .10 * math.sin(math.pi * v) ** .5 * (.75 + .25 * math.sin(u * 9)) + .10 * math.exp(-((u - .04) / .07) ** 2) * math.sin(math.pi * v), (v - .5) * .90 + .05 * math.sin(u * 7))
    sheet(g, np.linspace(0, 1, 11), np.linspace(0, 1, 8)[::-1], lambda u, v: red(u) * (.78 + .30 * math.sin(math.pi * v) + .12 * math.sin(u * 19)), back=False)
    P, N, C = [], [], []  # the pack
    for j, z in enumerate((-.34, -.30, .30, .34)):
        for i in range(10):
            a = math.tau * i / 9
            r = .125 * (.72 if j in (0, 3) else 1) * (1 + .06 * math.sin(3 * a))
            P.append((-.66 + r * math.cos(a), .13 + r * .92 * math.sin(a), z)), N.append((math.cos(a), math.sin(a), -.8 if j == 0 else .8 if j == 3 else 0)), C.append(HIDE * (.7 + .5 * max(math.sin(a), 0)) * (1.0 if j in (1, 2) else .7))
    surface(P, [(j * 10 + i, j * 10 + i + 1, j * 10 + 11 + i, j * 10 + 10 + i) for j in range(3) for i in range(9)], np.array(P)[:, [2, 1]], clay((1, 1, 1), .6), C, N)
    for z in (-.36, .36):
        q = np.array([p for p in P if abs(p[2] - math.copysign(.34, z)) < .001][:9])
        surface(q, [tuple(range(9))], q[:, :2], clay((1, 1, 1), .6), np.tile(HIDE * .55, (9, 1)), np.tile((0, 0, math.copysign(1.0, z)), (9, 1)))
    for z in (-.18, .18):
        lash((-.66, .13, z), .128, 2, 0, 2)


def inked(shape, wide, step=.085):
    """A flat shape [outer ring, hole, ...] as triangles that can follow a waving cloth: (places, triples), in units, `wide` for its 1."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    rings = [np.array(r) * wide for r in shape]

    def within(p):
        n = 0
        for r in rings:
            a, b = r, np.roll(r, -1, 0)
            cut = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
            n += int((cut & (p[0] < (b[:, 0] - a[:, 0]) * (p[1] - a[:, 1]) / np.where(cut, b[:, 1] - a[:, 1], 1) + a[:, 0])).sum())
        return n % 2 == 1
    pts, edges = [], []
    for r in rings:
        k = len(pts)
        pts += [Vector(p) for p in r]
        edges += [(k + q, k + (q + 1) % len(r)) for q in range(len(r))]
    lo, hi = rings[0].min(0), rings[0].max(0)
    pts += [Vector((x, y)) for x in np.arange(lo[0] + step / 2, hi[0], step) for y in np.arange(lo[1] + step / 2, hi[1], step) if within((x, y))]
    v, _, faces, *_ = delaunay_2d_cdt(pts, edges, [], 0, 1e-5)
    v = np.array([tuple(p) for p in v])
    out = []
    for t in faces:
        if within(v[list(t)].mean(0)):
            a, b, c = v[list(t)]
            out.append(tuple(t) if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0 else tuple(t)[::-1])
    return v, out


def banner():
    """Their sign: a torn red cloth from a crossbar, on it the skunk of the owner's own splash screen (skunk_outline.py)."""
    log((0, -.05, 0), (.03, 3.20, 0), .048, .036, 4, 1.0, 7, .20)
    log((-.76, 2.86, .05), (.78, 2.89, .05), .030, .027, 9, 1.05, 6)
    lash((.03, 2.875, .025), .066, 0, 2, 3)
    w, top, long = 1.36, 2.84, 1.16
    tear = lambda u: .07 * hsh(round(u * 16), 5) + .11 * (round(u * 16) % 3 == 1)
    f = lambda u, v: ((u - .5) * w * (1 - .04 * v) + .015, top - v * (long - tear(u) * (v == 1)), .085 + .055 * math.sin(u * 8.0 + v * 1.8) * v + .05 * v)
    sheet(f, np.linspace(0, 1, 17), np.linspace(0, 1, 8)[::-1], lambda u, v: BLOOD * (1.25 + .45 * math.sin(u * 8.0 + v * 1.8 + 1.2) * v) * (.85 + .3 * hsh(round(u * 16), round(v * 7))))
    for x in (-.60, -.32, .34, .62):  # tied to the bar
        lash((x, 2.87, .055), .042, 0, x * 7, 2)
    with open(os.path.join(HERE, 'skunk.json')) as file:
        skunk = json.load(file)
    middle = top - .56
    for what, tone, off in (('body', CREAM * 1.0, .012), ('black', np.array((.022, .019, .018)), .022)):
        for shape in skunk[what]:
            v, tri = inked(shape, 1.16)
            P = np.array([(x + .015, middle + y, f(x / w + .5, (top - middle - y) / long)[2] + off) for x, y in v])
            surface(P, tri, v / .9, clay((1, 1, 1), .6), np.array([(.82 + .30 * hsh(round(x * 9), round(y * 9), 6)) * tone for x, y in v]), np.tile((0, 0, 1.0), (len(P), 1)))


def skull_pole():
    """A pole with a crosspiece, the skull of an ox on it, feathers and small bones on cords."""
    log((0, -.05, 0), (.02, 2.12, 0), .042, .034, 6, .95, 7, .14)
    log((-.40, 1.62, .03), (.42, 1.66, .03), .024, .021, 11, 1.0, 6)
    lash((.015, 1.64, .02), .056, 0, 3, 3)
    for i, x in enumerate((-.34, -.22, .22, .35)):
        l = .24 + .14 * hsh(i, 3)
        box(x - .004, x + .004, 1.62 - l, 1.64, .028, .036, ROPE(), .9, .3)
        P = np.array([(x - .030, 1.62 - l, .034), (x, 1.64 - l, .036), (x + .030, 1.62 - l, .034), (x + .018, 1.43 - l, .05), (x, 1.36 - l, .05), (x - .018, 1.43 - l, .05)])
        c = (np.array((.12, .10, .09)), CREAM * .9, BLOOD * 1.3, np.array((.16, .13, .11)))[i]
        for s in (1, -1):
            surface(P, [tuple(range(6))[::s]], P[:, :2], clay((1, 1, 1), .5), np.array([.8, 1.1, .8, 1.0, 1.3, 1.0])[:, None] * c, np.tile((0, 0, float(s)), (6, 1)))
    ox()


def ox():
    """The skull on the pole, its brow to the south."""
    bone = lambda k: np.array((.90, .84, .70)) * k
    m = clay((1, 1, 1), .5)
    y0, rows = 1.98, ((0, .062, .05), (-.05, .098, .075), (-.13, .092, .085), (-.20, .066, .080), (-.30, .046, .070), (-.39, .050, .060), (-.43, .034, .042))
    P, N, C = [], [], []
    k = 13
    for j, (y, w, d) in enumerate(rows):
        for i in range(k):
            a = math.tau * i / (k - 1)
            P.append((.02 + w * math.cos(a), y0 + y, .085 + d * math.sin(a) * (1 if math.sin(a) > 0 else .4)))
            N.append((math.cos(a), .5 if j == 0 else -.5 if j == len(rows) - 1 else .1, math.sin(a)))
            C.append(bone((.8, 1.05, 1.0, .85, 1.0, 1.05, .6)[j] * (.92 + .16 * hsh(i % (k - 1), j, 7))))
    surface(P, [(j * k + i, j * k + i + 1, j * k + k + i + 1, j * k + k + i) for j in range(len(rows) - 1) for i in range(k - 1)], np.array(P)[:, :2] / .5, m, C, N)
    surface(P[:k - 1], [tuple(range(k - 1))], np.zeros((k - 1, 2)), m, np.tile(bone(1.0), (k - 1, 1)), np.tile((0, 1.0, 0), (k - 1, 1)))
    for s in (-1, 1):  # eyes, nose, horns
        q = np.array([(.02 + s * (.060 + .026 * math.cos(a)), y0 - .135 + .030 * math.sin(a), .163 - .020 * math.cos(a)) for a in np.linspace(0, math.tau, 8)[:-1]])
        surface(q + (0, 0, .004), [tuple(range(7))], q[:, :2], m, np.tile(bone(.10), (7, 1)), np.tile((0, 0, 1.0), (7, 1)))
        q = np.array([(.02 + s * .012, y0 - .37, .152), (.02 + s * .030, y0 - .36, .148), (.02 + s * .022, y0 - .31, .158)])
        surface(q, [(0, 1, 2)], q[:, :2], m, np.tile(bone(.12), (3, 1)), np.tile((0, 0, 1.0), (3, 1)))
        pts = [(.09, -.06, .06, .030), (.19, -.045, .07, .027), (.285, .01, .09, .021), (.335, .10, .11, .013), (.33, .19, .12, .004)]
        P, N, C = [], [], []
        for j, (x, y, z, r) in enumerate(pts):
            for i in range(7):
                a = math.tau * i / 6
                P.append((.02 + s * (x - .5 * r * math.cos(a) * (j > 2)), y0 + y + r * math.cos(a), z + r * math.sin(a))), N.append((0, math.cos(a), math.sin(a)))
                C.append(np.array(((.62, .52, .38), (.55, .45, .32), (.40, .32, .23), (.22, .17, .13), (.12, .09, .07))[j]))
        surface(P, [(j * 7 + i, j * 7 + i + 1, j * 7 + 8 + i, j * 7 + 7 + i) for j in range(4) for i in range(6)], np.array(P)[:, :2] / .4, m, C, N)


PIECES = {'cp_palisade': palisade, 'cp_barrier': barrier, 'cp_lookout': lookout, 'cp_pot': pot, 'cp_log_seat': seat, 'cp_bedroll': bed, 'cp_banner': banner, 'cp_skull_pole': skull_pole}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = [n for a in argv if a.startswith('--only=') for n in a[7:].split(',')]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    book = os.path.join(REPO, 'data', 'world3d', 'pieces', 'street.json')
    with open(book) as f:
        lines = f.read()
    for name, make in PIECES.items():
        if only and name not in only:
            continue
        with part('in_' + name):
            make()
        o = build(PARTS['in_' + name])
        o.users_collection[0].name = 'piece_' + name
        size = [round(max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box), 2) for k in (0, 2, 1)]
        print('PIECE_', name, size, sum(len(f) - 2 for f in PARTS['in_' + name].f), flush=True)
        new = '"%s": %s' % (name, json.dumps({'size': size, 'array': 'library'}))
        i = lines.find('"%s":' % name)
        if i >= 0:
            lines = lines[:i] + new + lines[lines.index('}', i) + 1:]
        else:
            j = lines.rindex('}')
            lines = lines[:j].rstrip() + ',\n\t' + new + '\n}\n'
    json.loads(lines)
    if not only:
        with open(book, 'w') as f:
            f.write(lines)
    out = os.path.join(BUILD, 'pieces', 'camps.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == '__main__':
    main()
