"""The other wild plants to gather (S4-11), beside the three of wild.py: nightshade, cattail root and morel on the tile 'wild_b' with skunk cabbage; desert truffle, ginseng,
blood moss and silk cocoon on 'wild_c'. Modelled about four times life size. (The twelfth, the prickly pear, is the owner's own model: de_prickly_pear.)"""
import math
import numpy as np
from shapes import *
import shapes
import home
import small
import wild
from home import V, at, lay, poses
from small import sculpt, thin, ell, pill, block, blend, mixc, soft, TAU
from wild import frame_

GOLD = 2.39996
SOIL, MUD = (.060, .036, .020, 1), (.050, .036, .026, 1)


def ring(a):
    return V(math.cos(a), math.sin(a), 0)


def blade(p, way, long, wide, form, cols, kind='leafy', droop=.25, fold=.22, vein=(7, 1.1, .030), wave=0.0, waves=5, turn=0.0, tone=0.0, n=26, m=13, lows=(4, 3), both=False, edge=None, face=None, tip=0.0):
    """A leaf or petal. form(t): its width along the way, 0..1; cols: colour at the foot, further out, of the midrib. vein: how many, how steep, how deep. wave: how much its rim
    goes up and down; edge: colour of its rim; tip: how much the last bit hangs. both: the light mesh has an underside too."""
    F = frame_(way) if face is None else face
    if turn:
        c, s = math.cos(turn), math.sin(turn)
        F = np.stack([F[:, 0] * c + F[:, 2] * s, F[:, 1], F[:, 2] * c - F[:, 0] * s], 1)
    twist, ph = rnd(.10), rnd(3)

    def sheet(n, m, fine):
        t, w = np.repeat(np.linspace(0, 1, n), m), np.tile(np.linspace(-1, 1, m), n)
        half = wide / 2 * form(t)
        z = -droop * long * t ** 2 - tip * long * t ** 6 + fold * np.abs(w) * half + twist * long * t * w * .4 + wave * wide * np.abs(w) ** 2 * np.sin(t * waves * TAU + ph + (w > 0) * 1.7) * soft(t, .05, .3)
        if fine:
            many, steep, deep = vein
            q = np.exp(-(((t * many - np.abs(w) * steep) % 1 - .5) / .16) ** 2)
            z = z + deep * wide * (1 - q) * np.abs(w) * (1 - np.abs(w)) * 1.4 - deep * .5 * wide * np.exp(-(w / .09) ** 2)
        return V(*p) + F[:, 0] * (w * half)[:, None] + F[:, 1] * (t * long)[:, None] + F[:, 2] * z[:, None], t, w

    def turned(v, f):
        return f if (normals(v, f) @ F[:, 2]).mean() > 0 else [q[::-1] for q in f]
    v, t, w = sheet(n, m, True)
    f = turned(v, grid(n, m))
    N = normals(v, f)
    a, b, rib = cols
    col = mixc(soft(t * .55 + np.abs(w) * .4 + tone, .0, 1.0), a, b)
    q = np.exp(-(((t * vein[0] - np.abs(w) * vein[1]) % 1 - .5) / .13) ** 2) * (np.abs(w) < .92)
    col = col + (V(*rib) - col) * np.clip(np.exp(-(w / .07) ** 2) * .60 + q * .22, 0, 1)[:, None]
    if edge is not None:
        col = col + (V(*edge) - col) * (soft(np.abs(w), .72, 1.0) * .6)[:, None]
    put(kind, v, f, v, col)
    put(kind, v - N * .006, [g[::-1] for g in f], v, col * V(.74, .82, .74, 1))
    v, _, _ = sheet(*lows, False)
    f = turned(v, grid(*lows))
    low(v, f, True)
    if both:
        low(v - normals(v, f) * .008, [g[::-1] for g in f], True)


oval = lambda t: np.clip(np.sin(np.pi * np.clip(t * .94 + .03, 0, 1) ** .72), 0, 1) ** .80
spear = lambda t: np.clip(np.sin(np.pi * np.clip(t * .95 + .03, 0, 1) ** .60), 0, 1) ** 1.05
sword = lambda t: (.70 + .30 * soft(t, 0, .35)) * np.clip(1 - t, 0, 1) ** .55
petal_ = lambda t: np.clip(np.sin(np.pi * np.clip(t * .80 + .10, 0, 1)), 0, 1) ** .7


def clods(n, r, par, kind, seed):
    """Crumbs of earth round a heap."""
    for i in range(n):
        a, s = i * GOLD + seed, .022 + abs(rnd(.022))
        c = ring(a) * (r + rnd(.09)) + V(0, 0, s * .4 + .035)
        sculpt(lambda q, c=c, s=s: ell(q, c, (s * 1.25, s, s * .8)) + .5 * s * noise(q * 28 + seed), c - s * 1.9, c + s * 1.9, kind, V(*par) * V(1.2, 1.2, 1.2, 1), 12, .007)


def heap(r, h, par, kind='soil', tris=140, seed=0.0, rough=1.0, hole=0.0, at_=(0, 0)):
    even = .84 if kind == 'sandy' else .58
    c = V(*at_, 0)

    def fn(q):
        o = q - c
        d = np.hypot(o[:, 0], o[:, 1]) / (r * (1 + .16 * np.sin(np.arctan2(o[:, 1], o[:, 0]) * 3 + seed) + .10 * noise(o * 5 + seed)))
        top = h * (np.where(d < 1, 1 - d ** 1.6, -(d - 1) * 2.2) - hole * np.exp(-(d / .42) ** 2)) + rough * (.030 * noise(o * 13 + seed) + .016 * np.abs(noise(o * 34 + seed)))
        return (o[:, 2] - top) * .7
    sculpt(fn, (c[0] - r * 1.45, c[1] - r * 1.45, -.03), (c[0] + r * 1.45, c[1] + r * 1.45, h + .10), kind, lambda v: mixc(soft(noise(v * 16 + seed) + .3 * noise(v * 50), -.45, .55), V(*par) * even, V(*par) * (2 - even) ** .7), tris, .0095)


# ---- meadow ----------------------------------------------------------------------------------------------------------------------
NIGHT = ((.030, .095, .040, 1), (.085, .230, .085, 1), (.300, .150, .300, 1))


def star(p, out, r, cols, n=5, back=.55, kind='petal', wide=.62, lows=(3, 3)):
    """An open flower of n petals that looks along `out`, its petals bent back."""
    M = frame_(out, (0, 0, 1) if abs(unit(V(*out))[2]) < .9 else (1, 0, 0))
    for i in range(n):
        a = i * TAU / n + .2
        way = M[:, 0] * math.cos(a) + M[:, 2] * math.sin(a)
        face = np.stack([np.cross(way, M[:, 1]), way, M[:, 1]], 1)
        blade(p, way, r, r * wide, petal_, cols, kind=kind, droop=back, fold=.30, vein=(3, .8, .02), n=14, m=9, lows=lows, face=face)


def nightshade():
    """A dark bushy herb: violet stems, broad pointed leaves, hanging violet stars with a yellow beak, black berries on green stars."""
    k_ = 0
    for i in range(7):
        a = i * TAU / 7 + rnd(.2)
        e = ring(a)
        far, high = ((.46, .50), (.28, .74), (.38, .62))[i % 3]
        t = np.linspace(0, 1, 13)[:, None]
        stem = e * .05 + e * (far * t ** 1.3) + V(0, 0, 1) * (high * (1.35 * t - .35 * t * t)) + V(-e[1], e[0], 0) * (.045 * np.sin(t * 5 + i))
        sweep(stem, np.linspace(.022, .010, 13), 'cane', sides=4, dense=8, low_every=4, par=(.115, .050, .105, 1), rough=.002)
        for j, tt in enumerate((.30, .46, .62, .78, .92, 1.0)):
            p = np.array([np.interp(tt, t[:, 0], stem[:, d]) for d in range(3)])
            b = a + (-1 if j % 2 else 1) * (.95 - .30 * tt) * (tt < 1) + rnd(.2)
            size = 1.12 - .38 * tt
            blade(p, ring(b) + V(0, 0, .30 + rnd(.15)), .36 * size, .225 * size, spear, NIGHT, droop=.38 + rnd(.1), wave=.05, waves=2, vein=(6, 1.2, .035), tone=rnd(.25), turn=rnd(.3), edge=(.085, .050, .095, 1))
            if j in (2, 4, 5) or (j == 3 and i % 2):  # what hangs from the axil: flowers high up, berries below them
                q = p + ring(b + .9) * .085 + V(0, 0, .055)
                sweep(np.stack([p, (p + q) / 2 + V(0, 0, .030), q]), .0065, 'cane', sides=3, dense=6, par=(.10, .07, .09, 1), rough=0)
                k_ += 1
                if j == 5 or k_ % 5 < 2:
                    star(q, ring(b + .9) + V(0, 0, .45), .158, ((.250, .040, .420, 1), (.520, .140, .800, 1), (.78, .45, .92, 1)), back=.30)
                    sculpt(lambda x, q=q, o=unit(ring(b + .9) + V(0, 0, .30)): pill(x, q, q + o * .085, .029, .011), q - .11, q + .12, 'petal', (.95, .62, .040, 1), 12, .007)
                else:
                    for s in range(2 + k_ % 2):
                        c = q + ring(b + .9 + s * 2.1) * .046 + V(0, 0, .012 - .034 * s)
                        star(c - V(0, 0, .028), ring(b) * .2 + V(0, 0, 1), .084, ((.09, .20, .06, 1), (.17, .33, .09, 1), (.25, .36, .13, 1)), back=-.25, wide=.55, lows=(2, 2))
                        sculpt(lambda x, c=c: ell(x, c, (.062, .062, .058)), c - .078, c + .078, 'berry', lambda v, c=c: mixc(soft(v[:, 2] - c[2], -.03, .06), (.012, .006, .022, 1), (.060, .022, .110, 1)), 32, .0065)
    for i in range(9):
        a = i * GOLD
        blade(V(.05 * math.cos(a), .05 * math.sin(a), .60 - .018 * i), ring(a) + V(0, 0, .55 - .05 * i), .27, .17, spear, NIGHT, droop=.30, wave=.05, waves=2, vein=(6, 1.2, .035), tone=.1 + rnd(.2), edge=(.085, .050, .095, 1))


# ---- swamp -----------------------------------------------------------------------------------------------------------------------
REED = ((.115, .135, .040, 1), (.090, .150, .045, 1), (.200, .230, .080, 1))


def cattail():
    """A tall stand of it as it grows: broad blades of a light green, seven fat velvet heads, two of them gone to white fluff, pale young shoots about its foot."""
    fresh = ((.170, .240, .050, 1), (.235, .390, .085, 1), (.480, .580, .200, 1))
    straw = ((.30, .22, .085, 1), (.50, .37, .150, 1), (.62, .48, .22, 1))
    for i in range(24):
        a = i * GOLD
        r = .030 + .0085 * i
        lean = .06 + .021 * i + rnd(.05)
        blade(ring(a) * r + V(0, 0, -.02), ring(a + rnd(.4)) * lean + V(0, 0, 1), 1.62 - .032 * i + rnd(.12), .088, sword, fresh if i % 6 else straw, droop=.05 + .016 * i, fold=.35, vein=(1, 0, .02), tone=rnd(.3), n=46, m=9, lows=(6, 3), turn=rnd(.7), tip=.12 if i % 3 == 0 else 0, both=True)
    for i, (a, h, lean) in enumerate(((.5, 1.86, .06), (2.7, 1.68, .13), (4.6, 1.50, .19), (1.6, 1.56, .16), (3.7, 1.36, .24), (5.6, 1.72, .10), (.0, 1.24, .28))):
        e = ring(a)
        p0, p1 = e * .05, e * (.05 + lean * h) + V(0, 0, h)
        t = np.linspace(0, 1, 9)[:, None]
        line = p0 + (p1 - p0) * t + e * (.03 * np.sin(t * 3))
        sweep(line, np.linspace(.019, .010, 9), 'cane', sides=4, dense=8, low_every=4, par=(.260, .290, .080, 1), rough=.001)
        d = unit(line[-1] - line[-2])
        c0, c1 = line[-1] - d * .43, line[-1] - d * .13
        burst = i in (2, 5)

        def head(q, c0=c0, c1=c1, burst=burst, i=i):
            o = pill(q, c0, c1, .062, .058) + .0022 * noise(q * 85) - .0015
            if burst:  # its upper half has come open
                s = np.clip((q - c0) @ unit(c1 - c0) / np.linalg.norm(c1 - c0), 0, 1)
                o = o - soft(s, .35, .75) * (.026 + .022 * noise(q * 17 + i) + .010 * noise(q * 46))
            return o

        def velvet(v, c0=c0, c1=c1, burst=burst):
            c = mixc(soft(noise(v * 26), -.3, .5), (.190, .072, .024, 1), (.330, .135, .042, 1))
            if burst:
                s = np.clip((v - c0) @ unit(c1 - c0) / np.linalg.norm(c1 - c0), 0, 1)
                c = mixc(soft(s + .16 * noise(v * 20), .38, .62), c, (.86, .77, .58, 1))
            return c
        sculpt(head, np.minimum(c0, c1) - .13, np.maximum(c0, c1) + .13, 'plush', velvet, 64, .007)
        sweep(np.stack([line[-1] - d * .08, line[-1] + d * .03]), (.017, .005), 'plush', sides=4, dense=8, par=(.62, .47, .18, 1))
    for i in range(9):  # the young shoots, white where the mud has kept them
        a = i * GOLD + .7
        blade(ring(a) * .20 + V(0, 0, -.02), ring(a) * .35 + V(0, 0, 1), .46 + rnd(.08), .070, sword, ((.82, .80, .55, 1), (.42, .60, .16, 1), (.75, .78, .42, 1)), droop=.10, fold=.40, vein=(1, 0, .02), n=20, m=7, lows=(3, 2), both=True)


def morel_(p, r, h, lean, seed):
    """One morel: a pale furrowed stalk and a cone of honeycomb, its ribs lighter than its pits."""
    ax = unit(V(lean[0], lean[1], 1))
    F = frame_(ax, (0, 1, .01))
    M = np.stack([F[:, 0], np.cross(F[:, 1], F[:, 0]), F[:, 1]], 1)
    z0, N, row = h * .36, 11, h * .080

    def pits(o):
        a, z = np.arctan2(o[:, 1], o[:, 0]) / TAU * N, (o[:, 2] - z0) / row
        best = np.full(len(o), 9.0)
        for dj in (-1, 0, 1):
            j = np.floor(z) + dj
            off = (j % 2) * .5 + .22 * np.sin(j * 12.9 + seed)
            i = np.round(a - off)
            ii = i % N
            jx, jy = .22 * np.sin(ii * 78.2 + j * 37.7 + seed), .22 * np.sin(ii * 39.3 + j * 11.1 + seed * 2)
            best = np.minimum(best, np.hypot((a - off - i - jx) * 1.05, (z - j - .5 - jy) * .80))
        return soft(-best, -.50, -.22)

    def body(q):
        o = (q - V(*p)) @ M
        d, z = np.hypot(o[:, 0], o[:, 1]), o[:, 2]
        s = np.clip((z - z0) / (h - z0), 0, 1)
        out = r * np.clip(np.sin(np.pi * (.30 + .70 * s) ** 1.0), 0, 1) ** .62 * (1 + .05 * np.sin(np.arctan2(o[:, 1], o[:, 0]) * 2 + seed))
        cone = np.maximum(np.maximum((d - (out - r * .26 * pits(o) * soft(s, -.05, .10))) * .50, (z0 - z) * .8), (z - h) * .8)
        a = np.arctan2(o[:, 1], o[:, 0])
        stalk = np.maximum((d - r * (.47 + .20 * np.clip(1 - z / z0, 0, 1) ** 2 + .035 * np.sin(a * 6 + z * 9))) * .7, np.maximum(-z - .01, z - z0 - r * .3))
        return blend(cone, stalk, k=.018) + .003 * noise(q * 32)

    def colour(v):
        o = (v - V(*p)) @ M
        rib = 1 - pits(o)
        out = np.hypot(o[:, 0], o[:, 1])
        c = mixc(soft(rib, .15, .95), (.360, .170, .040, 1), (1.0, .720, .270, 1))
        st = mixc(soft(noise(v * 15), -.4, .4), (.76, .62, .40, 1), (.92, .82, .60, 1))
        return mixc(soft(o[:, 2], z0 - .012, z0 + .008) * soft(out, r * .4, r * .62), st, c)
    e = r * 1.5
    lx, ly = abs(ax[0]) * h, abs(ax[1]) * h
    sculpt(body, (p[0] - e - lx, p[1] - e - ly, -.01), (p[0] + e + lx, p[1] + e + ly, p[2] + h * 1.05), 'mushroom', colour, int(90 + 800 * r), .0075)


def moss_bed(r, seed, par, n, h=.05, spots=(), kind='tuft', at_=(0, 0), heap_h=.05):
    """Short moss over the ground: the light mesh is a flat cushion; its little stars are baked, a few stand out at its rim."""
    c = V(*at_, 0)
    wob = lambda a: 1 + .15 * np.sin(a * 3 + seed) + .09 * np.sin(a * 5 + seed * 2)

    def top(x, y):
        d = np.hypot(x, y) / (r * wob(np.arctan2(y, x)))
        z = heap_h * np.clip(1 - d ** 2.4, 0, 1) ** .6 * (1 + .35 * noise(np.stack([x * 6, y * 6, 0 * x + seed], 1)))
        for sx, sy, sr, sh in spots:
            z = np.maximum(z, sh * np.sqrt(np.clip(1 - ((x - sx) ** 2 + (y - sy) ** 2) / sr ** 2, 0, 1)))
        return z
    k = 34
    g = np.linspace(-1.2 * r, 1.2 * r, k)

    def fn(q):  # (nothing beyond its rim: over water one would see a square)
        x, y = q[:, 0] - c[0], q[:, 1] - c[1]
        return np.maximum((q[:, 2] - top(x, y) + .004) * .6, (np.hypot(x, y) - r * wob(np.arctan2(y, x)) * 1.01) * .8)
    sculpt(fn, (c[0] - 1.25 * r, c[1] - 1.25 * r, -.012), (c[0] + 1.25 * r, c[1] + 1.25 * r, max([heap_h * 1.5] + [s[3] for s in spots]) + .03), kind, lambda v: np.tile(V(*par) * V(.42, .42, .42, 1), (len(v), 1)), 150 + 120 * len(spots), .012)
    i = np.arange(n) + .5
    d, a = np.sqrt(i / n) * 1.0, i * GOLD
    x, y = d * r * wob(a) * np.cos(a), d * r * wob(a) * np.sin(a)
    x, y = x + RNG[0].uniform(-.01, .01, n), y + RNG[0].uniform(-.01, .01, n)
    z = top(x, y)
    keep = z > .004
    x, y, z = x[keep], y[keep], z[keep]
    e = .01
    nx, ny = -(top(x + e, y) - top(x - e, y)) / (2 * e), -(top(x, y + e) - top(x, y - e)) / (2 * e)
    up = unit(np.stack([np.clip(nx, -2, 2), np.clip(ny, -2, 2), np.ones(len(x))], 1))
    B = np.stack([x, y, z], 1) + c
    T1 = unit(np.cross(up, V(.3, .8, .1)))
    T2 = np.cross(up, T1)
    size = h * (.65 + .7 * RNG[0].random(len(x)))
    tone = 1 + .45 * noise(B * 7 + seed) + RNG[0].uniform(-.18, .18, len(x))
    if len(spots) > 3:  # (a cushion over stones: dark between them, bright on their tops)
        tone *= .34 + .95 * soft(z, .06, .27)
    vs, fs, ps = [], [], []
    for b in range(6):
        w = b * TAU / 6 + RNG[0].uniform(0, 1, len(x))
        o = T1 * np.cos(w)[:, None] + T2 * np.sin(w)[:, None]
        s = np.cross(up, o)
        foot, mid, end = B, B + (o * .42 + up * .60) * size[:, None], B + (o * 1.0 + up * .78) * size[:, None]
        half = (size * .17)[:, None]
        q = np.stack([foot - s * half * .6, foot + s * half * .6, mid + s * half, mid - s * half, end], 1).reshape(-1, 3)
        base = len(np.concatenate(vs)) if vs else 0
        m = np.arange(len(x)) * 5 + base
        fs += [[int(j), int(j + 1), int(j + 2), int(j + 3)] for j in m] + [[int(j + 3), int(j + 2), int(j + 4)] for j in m]
        vs.append(q)
        col = np.repeat(np.tile(V(*par), (len(x), 1)) * np.concatenate([np.repeat(np.clip(tone, .22, 1.9)[:, None], 3, 1), np.ones((len(x), 1))], 1), 5, 0)
        col[:, :3] *= np.tile((.40, .40, .95, .95, 1.75), len(x))[:, None]
        ps.append(col)
    v = np.concatenate(vs)
    put(kind, v, fs, v, np.concatenate(ps))
    return top


def rim(top, r, seed, spots, n, cols, long=.085, wide=.050):
    """Tufts that stand out of the moss, so that its outline is not a line."""
    for i in range(n):
        a = i * GOLD + rnd(.1)
        s = spots[(i // 3) % len(spots)] if i % 3 else None
        R = r * (1 + .15 * math.sin(a * 3 + seed) + .09 * math.sin(a * 5 + seed * 2)) * (1.0 - abs(rnd(.12))) if s is None else s[2] * (.98 - abs(rnd(.4)))
        x, y = (0 if s is None else s[0]) + R * math.cos(a), (0 if s is None else s[1]) + R * math.sin(a)
        z = float(top(np.array([x]), np.array([y]))[0])
        blade(V(x, y, max(0, z - .012)), ring(a + rnd(.6)) + V(0, 0, .55 + abs(rnd(.5))), long + rnd(.02), wide, spear, cols, kind='tuft', droop=.25, vein=(1, 0, .01), n=6, m=5, lows=(2, 2), tone=rnd(.3))


def morel():
    """Seven honey-coloured ones, large and small, out of last year's leaves and a little moss at the foot of a tree."""
    top = moss_bed(.40, 2.0, (.140, .230, .030, 1), 1300, h=.050, heap_h=.070, spots=((.26, .20, .14, .095), (-.26, -.12, .15, .105), (-.20, .26, .12, .085)))
    rim(top, .40, 2.0, ((-.20, .26, .12), (.26, .20, .14), (-.26, -.12, .15)), 70, ((.060, .110, .018, 1), (.160, .270, .040, 1), (.19, .30, .06, 1)))
    for i, (x, y, r, h, lx, ly) in enumerate(((-.05, .10, .200, .84, -.06, .04), (.27, -.04, .160, .62, .16, -.05), (-.14, -.24, .140, .50, -.12, -.16), (-.38, .08, .115, .40, -.22, .02), (.20, .36, .125, .46, .10, .16), (.14, -.33, .085, .27, .10, -.20), (-.33, -.22, .070, .22, -.20, -.14))):
        morel_((x, y, .015), r, h, (lx, ly), i * 1.9 + .7)
    for i in range(16):  # leaves that have lain there since autumn
        a, r = i * GOLD, .36 + .17 * ((i * .618) % 1)
        b = a + 2.4 + rnd(.9)
        wild.leaf(V(r * math.cos(a), r * math.sin(a), .030 + .020 * (i % 3)), V(math.cos(b), math.sin(b), .10 + rnd(.12)), .25 + rnd(.04), .18, tone=(.9, 1.5, 1.2, .7)[i % 4], droop=.12, turn=rnd(.4))


LYSI = ((.100, .260, .035, 1), (.180, .440, .060, 1), (.560, .700, .240, 1))


def lantern_(p, a, high, wide, lean=.10):
    """One flower of the western skunk cabbage: a smooth, bright yellow boat of a leaf that sheathes the stalk at its foot, stands open to one side and ends in a point that nods a little
    forward; in it, clear of the leaf, the greenish club with its hundreds of small flowers."""
    e, x = ring(a), ring(a + math.pi / 2)
    P = V(*p)

    def sheet(n, m):
        t, w = np.repeat(np.linspace(0, 1, n), m), np.tile(np.linspace(-1, 1, m), n)
        half = wide / 2 * np.interp(t, (0, .10, .22, .40, .58, .76, .90, 1.0), (.20, .20, .42, .86, 1.0, .74, .32, .012))
        round_ = np.interp(t, (0, .16, .32, .55, 1.0), (2.85, 2.55, 1.50, .92, .70))  # how far it goes about the club: a sheath below, a shallow boat above
        R = half / np.sin(np.minimum(round_, math.pi / 2))
        c = w * round_
        back = -np.cos(c) * R + R * np.cos(round_) * soft(t, .22, .50) * .55
        tilt = -.16 * wide * soft(t, .15, .6) + lean * soft(t, .60, 1.0) ** 1.5 * 1.6
        return P + e * (back + tilt)[:, None] + x * (np.sin(c) * R)[:, None] + V(0, 0, 1) * (high * (t - .055 * t ** 5))[:, None], t, w
    for n, m, fine in ((64, 40, True), (13, 9, False)):
        v, t, w = sheet(n, m)
        f = grid(n, m)
        N = normals(v, f)
        mid = P + V(0, 0, 1) * (high * t)[:, None] + e * (.10 * wide)
        if (N * (v - mid)).sum() < 0:
            f = [q[::-1] for q in f]
            N = -N
        if fine:
            rib = np.exp(-(((w * 6 + 10.5) % 1 - .5) / .10) ** 2) * soft(t, .05, .3)
            v = v + N * (.0030 * rib)[:, None]
            col = mixc(soft(t, .02, .24), (.62, .78, .14, 1), (1.0, .900, .085, 1))
            col = mixc(.30 * soft(np.abs(w), .70, 1.0), col, (1.0, .97, .42, 1))
            col = col * (1 - .10 * rib[:, None] * V(1, 1, 1, 0))
            put('petal', v, f, v, col)
            put('petal', v - N * .010, [q[::-1] for q in f], v, np.clip(col * V(1.25, 1.30, 1.5, 1), 0, 1))  # (what one looks into)
        else:
            low(v, f, True)
            low(v - N * .010, [q[::-1] for q in f], True)
    c0, c1 = P + V(0, 0, high * .20) + e * (.10 * wide), P + V(0, 0, high * .60) + e * (.16 * wide + .02)
    foot = P + e * (.03 * wide)
    sweep(np.stack([foot, (foot + c0) / 2, c0]), (.034, .032, .030), 'cane', sides=5, dense=10, par=(.46, .58, .16, 1), rough=.001)
    k = np.arange(230) + .5
    ph, s = k * GOLD, k / 230
    d = unit(c1 - c0)
    u = unit(np.cross(d, V(0, 1, .1)))
    fat = .056 * (wide / .34)
    knobs = c0 + d * (np.linalg.norm(c1 - c0) * s)[:, None] + (u * np.cos(ph)[:, None] + np.cross(d, u) * np.sin(ph)[:, None]) * (fat * (1 - .18 * s))[:, None]
    sculpt(lambda q: np.minimum(pill(q, c0, c1, fat, fat * .80), np.min(np.linalg.norm(q[:, None] - knobs[None], axis=2), axis=1) - .0125), np.minimum(c0, c1) - .09, np.maximum(c0, c1) + .09, 'petal', lambda v: mixc(soft(noise(v * 40), -.3, .4), (.50, .62, .100, 1), (.80, .84, .26, 1)), 70, .0070)


def skunk_cabbage():
    """The western skunk cabbage of the coast of British Columbia (Lysichiton americanus): four yellow lanterns in front, and behind and beside them the great smooth leaves, upright and
    shining, a thick pale rib in each; they are the largest of any plant there."""
    broad = lambda t: np.interp(t, (0, .10, .22, .45, .66, .84, .95, 1.0), (.16, .20, .46, .92, 1.0, .74, .36, .03))
    front = -.785  # (towards the viewer)
    for i, (turn, lean, L, w) in enumerate(((3.14, .20, 1.24, .44), (2.45, .36, 1.18, .42), (-2.45, .36, 1.16, .42), (1.80, .58, 1.06, .40), (-1.80, .58, 1.08, .40), (2.85, .52, 1.00, .38), (-2.90, .06, .96, .34), (1.12, .95, .86, .34), (-1.12, .95, .84, .34), (.55, 1.55, .62, .27), (-.60, 1.60, .60, .27))):
        a = front + turn + rnd(.12)
        blade(ring(a) * .16 + V(0, 0, -.02), ring(a) * lean + V(0, 0, 1), L * .92, w * .92, broad, LYSI, droop=.10 + .20 * lean, wave=.045, waves=1.6, fold=.26, vein=(7, 1.7, .030), tone=rnd(.22), n=46, m=21, lows=(7, 5), edge=(.42, .62, .16, 1), kind='juicy', both=True, tip=.05)
    lantern_((.00, .02, -.02), front + .10, 1.16, .47)
    lantern_((-.34, -.14, -.02), front - .45, .94, .41)
    lantern_((.34, -.20, -.02), front + .55, .84, .38)
    lantern_((-.02, -.44, -.02), front - .10, .62, .30)


# ---- desert ----------------------------------------------------------------------------------------------------------------------
SAND = (.60, .395, .125, 1)


def truffle(p, r, seed, cut_=None):
    """A knobbly truffle; cut_: the way its sliced face looks, marbled inside."""
    p = V(*p)

    def fn(q):
        o = (q - p) / V(1.0, .94, .84)
        d = np.linalg.norm(o, axis=1) - r * (1 + .17 * noise(o / r * 1.5 + seed) + .05 * noise(o / r * 4 + seed)) + .0055 * np.abs(noise(q * 44 + seed)) * 1.6
        if cut_ is not None:
            d = np.maximum(d, (q - p) @ unit(V(*cut_)) - r * .34)
        return d * .8

    def colour(v):
        c = mixc(soft(noise(v * 40 + seed) + .5 * noise(v * 11 + seed), -.35, .45), (.050, .026, .016, 1), (.175, .092, .048, 1))
        if cut_ is not None:
            on = soft((v - p) @ unit(V(*cut_)), r * .30, r * .335)
            vein = np.abs(noise(v * 17 + 9 + .5 * noise(v * 9)[:, None]))
            c = mixc(on, c, mixc(soft(vein, .02, .13), (.96, .88, .68, 1), (.42, .230, .120, 1)))
        return c
    sculpt(fn, p - r * 1.4, p + r * 1.4, 'truffle', colour, 110, .008)


def desert_truffle():
    """A cushion of rock rose in full yellow flower, and under its rim the cracked sand with five dark truffles, one cut open, white as marble."""
    heap(.50, .105, SAND, 'sandy', 200, 5.0, rough=.75, hole=.30)
    truffle((.10, -.30, .120), .165, 1.0)
    truffle((-.19, -.26, .105), .125, 6.0)
    truffle((.36, -.10, .095), .110, 11.0)
    truffle((.40, -.38, .100), .125, 17.0, (.35, -.70, .72))
    truffle((-.42, -.08, .075), .085, 23.0)
    for i in range(10):  # clods of crust
        a = i * TAU / 10 + rnd(.2)
        r, s = .50 + rnd(.08), .045 + abs(rnd(.030))
        c = ring(a) * r + V(0, 0, .045)
        m = home.rot('z', rnd(180)) @ home.rot('x', 18 + rnd(25))
        sculpt(lambda q, c=c, s=s, m=m: block(q, c, (s * 1.4, s, s * .40), .012, m) + .010 * noise(q * 20), c - s * 2.1, c + s * 2.1, 'sandy', lambda v: mixc(soft(noise(v * 22), -.4, .4), V(*SAND) * V(.70, .68, .64, 1), V(*SAND) * V(1.12, 1.12, 1.12, 1)), 16, .008)
    c = V(.0, .16, .05)
    leaf_ = ((.130, .210, .100, 1), (.270, .370, .200, 1), (.46, .53, .34, 1))
    for i in range(30):
        a = i * GOLD
        k = i / 29
        e = ring(a)
        t = np.linspace(0, 1, 7)[:, None]
        stem = c + e * ((.44 - .30 * k) * t) + V(0, 0, 1) * ((.24 + .36 * k) * (1.4 * t - .4 * t * t))
        sweep(stem, np.linspace(.011, .006, 7), 'cane', sides=3, dense=6, low_every=3, par=(.24, .145, .075, 1), rough=.001)
        for tt in (.45, .72, .95):
            p = np.array([np.interp(tt, t[:, 0], stem[:, d]) for d in range(3)])
            for s in (-1, 1):
                blade(p, ring(a + s * 1.0) + V(0, 0, .45), .145, .055, spear, leaf_, droop=.15, vein=(1, 0, .01), n=12, m=7, lows=(3, 2), tone=rnd(.2))
        if i % 5 != 1:
            star(stem[-1] + V(0, 0, .02), e * .5 + V(0, 0, 1), .108, ((1.0, .56, .02, 1), (1.0, .82, .08, 1), (1.0, .66, .05, 1)), back=-.10, wide=.95)


# ---- caves -----------------------------------------------------------------------------------------------------------------------
def ginseng():
    """Only what stands above the ground: three stalks, each with its whorl of four long-stalked leaves of five toothed fingers, and over them the round head of scarlet berries."""
    green = ((.050, .170, .040, 1), (.130, .390, .075, 1), (.420, .580, .190, 1))
    moss_bed(.24, 6.0, (.120, .200, .040, 1), 700, h=.040, heap_h=.035)
    for i, (a, h, lean) in enumerate(((2.4, .74, .20), (.3, .98, .10), (4.4, .60, .30))):
        e = ring(a)
        foot = V(.05 * math.cos(a), .05 * math.sin(a), 0)
        t = np.linspace(0, 1, 9)[:, None]
        stem = foot + e * (lean * t ** 1.4) + V(0, 0, 1) * (h * t)
        sweep(stem, np.linspace(.021, .014, 9), 'cane', sides=4, dense=8, low_every=4, par=(.300, .230, .080, 1), rough=.001)
        head = stem[-1]
        for j in range(4):
            b = a + j * TAU / 4 + .4
            q = head + ring(b) * .165 + V(0, 0, .055)
            sweep(np.stack([head, (head + q) / 2 + V(0, 0, .026), q]), .009, 'cane', sides=3, dense=6, par=(.30, .30, .090, 1), rough=0)
            for turn, size in ((0, 1.0), (.62, .88), (-.62, .88), (1.30, .56), (-1.30, .56)):
                fing = lambda t: np.interp(t, (0, .10, .32, .58, .80, .93, 1.0), (.05, .20, .70, 1.0, .66, .26, .02)) * (1 + .055 * np.sign(np.sin(t * 75)) * soft(t, .15, .3))
                blade(q, ring(b + turn) + V(0, 0, .12), .310 * size, .150 * size, fing, green, droop=.36, fold=.20, vein=(8, 1.1, .045), tone=rnd(.25), n=52, m=13, lows=(5, 3), edge=(.30, .52, .15, 1))
        top = head + V(0, 0, .20) + e * .02
        sweep(np.stack([head, (head + top) / 2, top]), .010, 'cane', sides=3, dense=6, par=(.34, .32, .10, 1), rough=0)
        many = (18, 22, 14)[i]
        for j in range(many):
            z = 1 - 2 * (j + .5) / (many + 2)
            s = math.sqrt(1 - z * z)
            c = top + V(s * math.cos(j * GOLD), s * math.sin(j * GOLD), z) * .088 + V(0, 0, .012)
            sculpt(lambda x, c=c: ell(x, c, (.041, .041, .036)), c - .054, c + .054, 'berry', lambda v, c=c: mixc(soft(v[:, 2] - c[2], -.03, .035), (.62, .012, .010, 1), (1.0, .060, .025, 1)), 18, .0065)


def blood_moss():
    """Round crimson cushions piled over stones to knee height, with a wood of thin stalks on them, each with a glowing amber cap, and beads of red dew."""
    spots = ((-.10, .10, .34, .52), (.27, -.10, .25, .36), (.10, .40, .22, .27), (-.38, -.16, .21, .24), (-.02, -.33, .19, .19), (.45, .22, .15, .16), (-.42, .27, .15, .15))
    top = moss_bed(.56, 4.0, (.62, .022, .030, 1), 5200, h=.056, spots=spots, kind='tuft', heap_h=.085)
    g = np.random.default_rng(3)
    for i in range(62):  # the stalks
        s = spots[(0, 0, 1, 0, 2, 1, 3, 0, 4, 5, 6)[i % 11]]
        a, r = i * GOLD, s[2] * .85 * math.sqrt(g.random())
        x, y = s[0] + r * math.cos(a), s[1] + r * math.sin(a)
        z = float(top(np.array([x]), np.array([y]))[0])
        h = .17 + .13 * g.random()
        e = ring(a + 1)
        line = np.stack([V(x, y, z) + e * (.06 * t * t) + V(0, 0, h * (t - .10 * t ** 4)) for t in np.linspace(0, 1, 6)])
        sweep(line, .0068, 'cane', sides=3, dense=6, low_every=5, par=(.80, .110, .045, 1), rough=0)
        d = unit(line[-1] - line[-2]) + e * .6
        sculpt(lambda q, p=line[-1], d=unit(d): pill(q, p, p + d * .046, .0185, .0110), line[-1] - .06, line[-1] + .08, 'petal', lambda v: np.tile(V(1.0, .50, .090, 1), (len(v), 1)), 10, .006)
    rim(top, .56, 4.0, spots, 170, ((.50, .020, .026, 1), (.98, .070, .055, 1), (.90, .10, .07, 1)), .100, .072)
    for i in range(16):
        s = spots[i % 5]
        a, r = i * GOLD + .5, s[2] * .72
        x, y = s[0] + r * math.cos(a), s[1] + r * math.sin(a)
        c = V(x, y, float(top(np.array([x]), np.array([y]))[0]) + .044)
        sculpt(lambda q, c=c: ell(q, c, (.029, .029, .027)), c - .045, c + .045, 'dew', (1.0, .050, .030, 1), 14, .006)


def cocoon(c, d, L, r, seed):
    """One cocoon: wound silk in crossing layers, loose floss round it."""
    c, d = V(*c), unit(V(*d))
    F = frame_(d, (0, 1, .01))

    def loc(q):
        o = q - c
        return o @ F[:, 0], o @ d, o @ F[:, 2]

    o_ = lambda q: q - c

    def wound(q):
        x, y, z = loc(q)
        a = np.arctan2(z, x)
        return np.maximum(np.abs(np.sin(a * 2 + y * 90 + seed + 2 * noise(o_(q) * 6))) ** 3, np.abs(np.sin(a * 3 - y * 70 + seed * 2 + 2 * noise(o_(q) * 5 + 7))) ** 3)

    def fn(q):
        x, y, z = loc(q)
        k = y / (L / 2)
        rr = r * np.clip(1 - np.abs(k) ** 2.6, 0, 1) ** .5 * (1 - .10 * np.exp(-(k / .30) ** 2))
        return np.maximum(np.hypot(x, z) - rr, np.abs(y) - L / 2) * .75 - .0050 * wound(q) + .003 * noise(q * 9 + seed)
    e = np.abs(d) * L / 2 + r * 1.25
    sculpt(fn, c - e, c + e, 'silk', lambda v: mixc(soft(wound(v) + .4 * noise(v * 6 + seed), -.05, .80), (.66, .57, .40, 1), (1.0, .95, .82, 1)), 150, .0060)


def silk_cocoon():
    """A dead branch wedged between two stones, four cocoons spun to it, threads from fork to fork."""
    for x, y, s, k in ((-.13, .10, .21, 3.0), (.16, .02, .17, 8.0), (.02, -.17, .11, 13.0)):
        sculpt(lambda q, x=x, y=y, s=s, k=k: (ell(q, (x, y, s * .30), (s, s * .88, s * .72)) + .10 * s * noise(q / s * 1.6 + k) + .012 * np.abs(noise(q * 17 + k))), (x - s * 1.35, y - s * 1.35, -.02), (x + s * 1.35, y + s * 1.35, s * 1.3), 'rock', lambda v: mixc(soft(noise(v * 9) + .5 * noise(v * 34), -.4, .5), (.075, .072, .072, 1), (.200, .190, .180, 1)), 84, .010)
    bark = (.165, .110, .070, 1)
    limbs = [(((0, .02, .05), (.03, 0, .34), (-.02, -.01, .66), (.05, .02, .96), (.02, .05, 1.16)), .046, .012), (((.01, 0, .40), (.17, -.07, .60), (.36, -.10, .74), (.52, -.18, .80)), .030, .008), (((-.01, 0, .56), (-.17, .06, .74), (-.33, .05, .95), (-.42, .10, 1.10)), .028, .007), (((.18, -.07, .61), (.26, .06, .80), (.27, .10, .98)), .018, .006), (((-.18, .06, .75), (-.33, -.05, .80), (-.46, -.08, .78)), .017, .005)]
    for pts, r0, r1 in limbs:
        P_ = np.array(pts, float)
        n = 6 * (len(P_) - 1) + 1
        u = np.linspace(0, len(P_) - 1, n)
        line = np.stack([np.interp(u, np.arange(len(P_)), P_[:, d]) for d in range(3)], 1)
        for _ in range(3):
            line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
        line[1:-1] += .012 * np.stack([noise(line[1:-1] * 9 + 3 * d) for d in range(3)], 1)
        sweep(line, np.linspace(r0, r1, n), 'twig', sides=5, dense=14, low_every=4, par=bark, rough=.006)
    hung = [((.30, -.115, .490), (.10, .02, 1), .42, .150, 1.0), ((-.245, .05, .615), (-.15, .05, 1), .38, .135, 5.0), ((.06, -.035, .80), (.30, -.10, 1), .34, .120, 9.0), ((-.41, -.075, .630), (.05, .05, 1), .31, .108, 14.0)]
    for c in hung:
        cocoon(*c)
    white = (.95, .91, .80, 1)
    hub, spokes = V(.02, .02, .86), [V(.50, -.17, .80), V(.36, -.10, .74), V(.27, .10, .98), V(.02, .05, 1.14), V(-.42, .10, 1.08), V(-.45, -.08, .78), V(-.17, .06, .74), V(.17, -.07, .60)]
    for q in spokes:  # a web from fork to fork
        sweep(np.stack([hub, (hub + q) / 2 - V(0, 0, .012), q]), .0042, 'silk', sides=3, dense=5, par=white, rough=0)
    for k in (.30, .46, .62, .78):
        for a, b in zip(spokes, spokes[1:] + spokes[:1]):
            p, q = hub + (a - hub) * k, hub + (b - hub) * k
            sweep(np.stack([p, (p + q) / 2 + (hub - (p + q) / 2) * .10, q]), .0032, 'silk', sides=3, dense=5, par=white, rough=0)
    ties = [((.30, -.115, .70), (.34, -.10, .745)), ((.31, -.115, .70), (.27, -.085, .69)), ((-.26, .055, .80), (-.24, .06, .85)), ((-.27, .055, .80), (-.31, .05, .92)), ((-.405, -.07, .75), (-.44, -.078, .785)), ((-.40, -.07, .75), (-.37, -.06, .795)),
            ((.27, .09, .95), (.04, .02, 1.02)), ((.50, -.17, .80), (.27, .08, .90)), ((-.40, .09, 1.06), (.03, .02, 1.00)), ((-.36, .06, 1.00), (.0, .0, .72)), ((.42, -.13, .765), (.22, -.10, .42)), ((-.45, -.08, .78), (-.20, .06, .77)), ((.27, .08, .92), (.40, -.12, .76)), ((.02, .04, 1.12), (-.38, .08, 1.02)), ((.10, -.04, .92), (.04, .02, .98)), ((.02, -.03, .68), (-.03, .0, .62))]
    for i, (a, b) in enumerate(ties):
        a, b = V(*a), V(*b)
        t = np.linspace(0, 1, 7)[:, None]
        sag = np.linalg.norm(b - a) * .10
        sweep(a + (b - a) * t - V(0, 0, 1) * (sag * np.sin(np.pi * t)), .0052 if i > 5 else .0085, 'silk', sides=3, dense=6, low_every=3, par=white, rough=0)


WILD_B = ['nightshade', 'cattail', 'morel', 'skunk_cabbage']
WILD_C = ['desert_truffle', 'ginseng', 'blood_moss', 'silk_cocoon']
home.OTHER.update({n: globals()[n] for n in WILD_B + WILD_C})
_t = small._t
PAINT = {**wild.PAINT, 'berry': _t(rough=.14, mottle=.18, bump=.0002, rub=.10, soil=.35), 'soil': _t(rough=.95, mottle=.7, grain=(60, 60, 60), bump=.006, dark='#120b06', soil=.7), 'mud': _t(rough=.45, mottle=.55, grain=(34, 34, 34), bump=.003, dark='#0e0a07', soil=.6),
         'plush': _t(rough=.95, mottle=.45, grain=(120, 120, 120), bump=.003, rub=.10, soil=.25), 'root': _t(rough=.60, mottle=.35, grain=(30, 30, 30), bump=.0018, dark='#2a1508', soil=.8), 'sandy': _t(rough=.95, mottle=.35, grain=(110, 110, 110), bump=.003, dark='#4a2f16', soil=.6),
         'truffle': _t(rough=.80, mottle=.45, grain=(48, 48, 48), bump=.004, dark='#180b05', soil=.7), 'tuft': _t(rough=.80, mottle=.20, bump=.0004, dark='#120304', rub=.05, soil=.45), 'dew': _t(rough=.06, mottle=.05, bump=0.0, rub=.0, soil=.1),
         'silk': _t(rough=.42, mottle=.16, grain=(18, 90, 18), bump=.0008, dark='#4a3a24', rub=.10, soil=.55), 'rock': _t(rough=.88, mottle=.55, grain=(40, 40, 40), bump=.005, dark='#0f0d0c', rub=.35, soil=.8), 'twig': _t(rough=.90, mottle=.6, grain=(60, 60, 14), bump=.004, dark='#160d07', rub=.35, soil=.7)}
_all = {**wild._all, 'paint': PAINT, 'tile': 2048, 'half': True}
THINGS = {'wild_b': {'make': lambda: lay(WILD_B), 'poses': poses(WILD_B), 'seed': 111, **_all}, 'wild_c': {'make': lambda: lay(WILD_C), 'poses': poses(WILD_C), 'seed': 113, **_all}}
