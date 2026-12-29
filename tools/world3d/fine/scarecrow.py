"""The scarecrow (S3-13), second version (the owner of the first: "need work"): two crooked branches lashed together, a torn coat that hangs open from
them in deep folds over an old shirt, a sack stuffed with straw for a head, gathered at the neck, with dark sewn eyes, a crumpled straw hat, wisps of
straw wherever the cloth ends. Nothing is even, nothing is smooth. As tall as a man on a box (2.1). It looks to -y."""
import math
import numpy as np
import farm
from farm import blades
from last import ball, melt
from shapes import RNG, at, fbm, grid, low, noise, normals, put, rnd, sweep, unit
from yard import rock

V = lambda *a: np.array(a, float)
FRONT = -math.pi / 2
arm = lambda s, t: V(s * (.05 + .74 * t), -.030 - .035 * t ** 2, 1.455 + (.075 * t - .02 * math.sin(3 * t) if s < 0 else -.11 * t - .045 * t ** 2))


def cloth(fn, kind, nt, na, lt, la, a0=0.0, a1=math.tau, par=(0, .5, 0, .5), out=None, seed=0.0, thick=.012, scale=(1., 1.)):
    """A sheet fn(t, a) -> points, t down it and a round it from a0 to a1: dense with creases, worn threads and a frayed end, light from the same shape.
    out(points) -> which way it looks."""
    full = abs(a1 - a0 - math.tau) < 1e-6

    def one(n, m):
        t, a = np.repeat(np.linspace(0, 1, n), m), np.tile(np.linspace(a0, a1, m, endpoint=not full), n)
        return fn(t, a), t, a

    def faced(v, f):
        k = np.array([q[:3] for q in f])
        n = np.cross(v[k[:, 1]] - v[k[:, 0]], v[k[:, 2]] - v[k[:, 0]])
        return f if (n * out(v[k[:, 0]])).sum() > 0 else [q[::-1] for q in f]
    v, t, a = one(nt, na)
    f = faced(v, grid(nt, na, wrap_v=full))
    n = normals(v, f)
    g = np.stack([a * scale[0], t * scale[1], 0 * t], 1)
    d = .0075 * fbm(g * (7, 5, 1) + seed, 4) + .0030 * noise(g * (30, 12, 1) + seed)
    d += .0040 * np.exp(-((t - .975) / .010) ** 2)
    tone = par[0] + .30 * noise(v * 5 + seed) - .5 * np.clip((t - .82) / .18, 0, 1) ** 2
    put(kind, v + n * d[:, None], f, g, np.stack([tone, 0 * t + par[1], 0 * t, 0 * t + par[3]], 1))
    put(kind, v - n * thick, [q[::-1] for q in f], g, (par[0] - .7, .5, 0, .5))
    v, _, _ = one(lt, la)
    low(v, faced(v, grid(lt, la, wrap_v=full)), True)


def fold(a, many, seed, sharp=.7):
    """Folds round a cloth, of uneven width, their tops round and their valleys narrow; -1 to 1."""
    w = np.sin(a * many + 1.1 * np.sin(a * 2 + seed) + seed * 3) + .45 * np.sin(a * (many * 2 - 3) + seed * 5)
    return np.sign(w) * np.abs(w / 1.45) ** sharp


def torn(a, seed, deep=.10):
    """How much is gone from the end of a cloth: a wavering edge and a few long tears."""
    c = np.stack([np.cos(a) * 2.2, np.sin(a) * 2.2, 0 * a + seed], 1)
    return deep * (.45 + .55 * noise(c * 1.6)) + deep * 1.6 * np.clip(noise(c * 3.7 + 5) - .18, 0, 1)


def wisp(p, d, out, long=.17, wide=.040, kind='hay', blades_=4):
    """A lock of straw: a few narrow pointed blades that spread and cross in the light mesh, each a bunch of straws in the dense one."""
    d, out = unit(d), unit(out)
    side = unit(np.cross(d, out))
    for b in range(blades_):
        x = (b / max(1, blades_ - 1) - .5) * 2
        L = long * (1 - .22 * abs(x) + rnd(.16))
        e = unit(d + side * (x * .30 + rnd(.14)) + out * rnd(.12))
        m = np.stack([p + side * x * wide * .45, p + side * x * wide * .5 + e * L * .5 + out * (.05 * L), p + side * x * wide * .5 + e * L + V(0, 0, -.10 * L)])
        w = wide * np.array([.34, .27, .03])
        s2 = unit(np.cross(e, out))
        v = np.stack([m - s2 * w[:, None], m + s2 * w[:, None]], 1).reshape(-1, 3)[:5]
        v[4] = m[2]
        f = [[0, 1, 3, 2], [2, 3, 4]]
        if np.cross(v[1] - v[0], v[2] - v[0]) @ out < 0:
            f = [q[::-1] for q in f]
        low(v, [*f, *[q[::-1] for q in f]], True)
        put(kind, np.concatenate([v - out * .005, v - out * .007]), [*f, *[[k + 5 for k in q[::-1]] for q in f]], np.concatenate([v, v]), (-1.0, .5, 0, .4), False)
        t = np.linspace(0, 1.05, 7)
        for k in range(6):
            o = -.42 + .84 * k / 5
            c = np.stack([np.interp(t, (0, .5, 1), m[:, i]) for i in range(3)], 1) + s2 * (2 * o * np.interp(t, (0, .5, 1), w))[:, None]
            tone = rnd(.75)
            for g in (1, -1):
                sweep(c + out * (.002 if g > 0 else -.009), np.linspace(.0034, .0018, 7), kind, sides=3, dense=5, make_low=False, par=(tone, .5, 0, .5))


def branch(p, r, seed):
    """A crooked branch with its bark half gone and stubs of twigs."""
    p = np.asarray(p, float)
    sweep(p, r, 'wood_dark', sides=6, dense=22, low_every=max(1, len(p) // 4), par=(.1, .8, 0, .9), rough=.006)


def scarecrow():
    t = np.linspace(0, 1, 17)
    branch(np.stack([.05 * np.sin(t * 5) * t + .02, .035 + .02 * np.sin(t * 7), -.06 + 1.72 * t], 1), np.linspace(.056, .038, 17), 1)
    x = np.linspace(-1, 1, 25)
    q = np.array([arm(1 if u >= 0 else -1, abs(u) * 1.10) for u in x])
    q[:, 2] += .012 * np.sin(x * 9)
    q[:, 1] += .010 * np.sin(x * 6 + 1)
    branch(q, np.linspace(.029, .036, 25), 2)
    for s, u in ((-1, 1.05), (1, .99)):  # a twig left on each end
        p = arm(s, u)
        k = np.linspace(0, 1, 5)
        sweep(p + np.outer(k, V(s * .05, -.03, .10 * s + .02)) + np.outer(k * k, V(s * .03, 0, .02)), np.linspace(.013, .005, 5), 'wood_dark', sides=4, dense=8, low_every=2, par=(.1, .8, 0, .8))
    shirt(), coat(), head()
    for s in (-1, 1):
        sleeve(s)
    for i in range(7):
        a = i * math.tau / 7 + rnd(.3)
        rock((.02 + math.cos(a) * .115, .035 + math.sin(a) * .110, -.012), .050 + rnd(.018), sides=5)


zc = lambda t, L: 1.485 - L * t  # from the shoulders down
belt = .50


def trunk(t, a, L, grow, seed, many, deep):
    """The round of a garment that hangs from the shoulders and is tied by a rope."""
    wide = np.interp(t, (0, .06, .20, .40, belt * .96, belt * 1.06, 1), (.10, .205, .225, .215, .165, .172, .285)) * grow
    thin = np.interp(t, (0, .06, .20, .40, belt * .96, belt * 1.06, 1), (.06, .095, .130, .150, .112, .118, .190)) * grow
    f = fold(a, many, seed) * deep * np.interp(t, (0, .15, .40, belt, .62, 1), (.1, .25, .75, .55, .8, 1.35))
    c, s = np.cos(a), np.sin(a)
    r = np.stack([(wide + f) * np.sign(c) * np.abs(c) ** .9, (thin + f * .9) * s], 1)
    sway = .030 * np.sin(t * 3.2 + .5) * t
    return r, sway


def shirt():
    def fn(t, a):
        r, sway = trunk(t, a, 1.04, .90, 2.0, 7, .014)
        z = zc(t * (1 - .8 * torn(a, 3.0, .09)), 1.06)
        return np.stack([r[:, 0] + sway, r[:, 1] + .012, z - .012 * fold(a, 5, 1.0) * t], 1)
    cloth(fn, 'linen', 130, 220, 8, 22, out=lambda v: v * (1, 1, 0), seed=3.0, par=(-.15, .5, 0, .6), scale=(.22, 1.05))
    for i in range(24):  # straw under it
        a = i * math.tau / 24 + rnd(.12)
        o = V(math.cos(a), math.sin(a), .15)
        wisp(V(.225 * math.cos(a) + .02, .012 + .145 * math.sin(a), .56 + rnd(.02)), V(.30 * math.cos(a) + rnd(.12), .30 * math.sin(a), -1), o, .19 + rnd(.05), .058)


def coat():
    gap = lambda t: np.interp(t, (0, .10, .32, belt, .70, 1), (.62, .44, .24, .10, .30, .62))  # how far it stands open, to each side of the front

    def fn(t, a):
        u = (a - FRONT) / math.tau  # 0 to 1 round it
        g = gap(t) * (1 + .25 * np.sin(t * 9 + 2 * (u > .5)))
        q = FRONT + g + (math.tau - 2 * g) * u
        r, sway = trunk(t, q, 1.0, 1.10, 5.0, 8, .024)
        edge = np.clip(1 - np.minimum(u, 1 - u) / .06, 0, 1) ** 2  # its fronts turn out
        z = zc(t * (1 - torn(q, 8.0, .15)), .90)
        blouse = .022 * np.exp(-((t - belt * .84) / .07) ** 2)
        k = 1 + (blouse + .030 * edge * np.interp(t, (0, .3, .5, 1), (1.4, 1.0, .1, 1.0))) / .16
        return np.stack([r[:, 0] * k + sway, r[:, 1] * k + .010, z + .014 * fold(q, 6, 4.0) * np.clip(t - .5, 0, 1) - .02 * edge * (t > .6) * t], 1)
    cloth(fn, 'coat', 150, 320, 11, 34, FRONT, FRONT + math.tau, out=lambda v: v * (1, 1, 0), seed=9.0, scale=(.25, .90))
    for s, a_, t_, w, h, kind, turn in ((-1, 1.05, .235, .110, .125, 'madder', .12),):
        sewn(fn, (s * a_) % math.tau, t_, w, h, kind, turn)
    # the rope that ties it
    a = np.linspace(0, math.tau, 60, endpoint=False)
    r, sway = trunk(np.full(60, belt), a, 1.0, 1.12, 5.0, 8, .024)
    z = zc(belt * .97, .90)
    for h, o in ((.012, .0), (-.014, 1.0)):
        sweep(np.stack([r[:, 0] * 1.03 + sway, r[:, 1] * 1.05 + .010, z + h + .010 * np.sin(a * 2 + o)], 1), .0135, 'rope', sides=4, dense=10, strands=3, twist=120, closed=True, low_every=4)
    y = -.158
    k = np.linspace(0, 1, 16)
    for s, long in ((-1, .27), (1, .19)):
        sweep(np.stack([.045 + s * (.012 + .022 * k) + .012 * np.sin(k * 6 + s), y - .030 * np.sin(k * 2.2), z - long * k], 1), .0115, 'rope', sides=4, dense=10, strands=3, twist=120, low_every=5)
    q = np.linspace(0, math.tau, 20, endpoint=False)
    sweep(np.stack([.045 + .028 * np.cos(q), y - .012 + .012 * np.sin(q * 2), z + .020 * np.sin(q)], 1), .013, 'rope', sides=4, dense=10, strands=3, twist=120, closed=True, low_every=4)
    # and straw that works its way out at the breast
    for i in range(7):
        wisp(V(-.05 + .10 * (i % 3) / 2 + rnd(.02), -.125, 1.36 - .045 * i), V(rnd(.7), -.6, -.75), V(0, -1, .2), .115 + rnd(.03), .034)


def sewn(fn, a, t, w, h, kind, turn):
    """A patch that lies on the cloth, with its thread."""
    A = FRONT + a
    e = 1e-3
    p = lambda t_, a_: fn(np.array([t_]), np.array([a_]))[0]
    du, dv = p(t, A + e) - p(t, A - e), p(t + e, A) - p(t - e, A)
    lu, lv = 2 * e / np.linalg.norm(du), 2 * e / np.linalg.norm(dv)
    c, s = math.cos(turn), math.sin(turn)

    def skin(n, lift):
        x, y = np.repeat(np.linspace(-.5, .5, n), n), np.tile(np.linspace(-.5, .5, n), n)
        q, r = x * w * c - y * h * s, x * w * s + y * h * c
        v = fn(t + r * lv, A + q * lu)
        m = np.cross(du, dv)
        m = unit(m if m @ (v.mean(0) * (1, 1, 0)) > 0 else -m)
        return v + m * lift, x, y, m
    v, x, y, m = skin(40, .010)
    f = grid(40, 40)
    k = f[0]
    f = f if np.cross(v[k[1]] - v[k[0]], v[k[2]] - v[k[0]]) @ m > 0 else [q[::-1] for q in f]
    rim = np.maximum(np.abs(x), np.abs(y)) * 2
    put(kind, v + m * (.004 * noise(np.stack([x, y, 0 * x], 1) * 9 + t * 9) - .010 * np.clip((rim - .93) / .07, 0, 1))[:, None], f, np.stack([x * w, y * h, 0 * x], 1), (rnd(.2), .5, 0, .6))
    for i in range(24):
        b = (i % 6 - 2.5) / 6
        o = ((b, .5), (b, -.5), (.5, b), (-.5, b))[i // 6]
        i0, i1 = int((o[0] * .84 + .5) * 39), int((o[1] * .84 + .5) * 39)
        j0, j1 = int((min(.5, max(-.5, o[0] * 1.0)) + .5) * 39), int((o[1] + .5) * 39)
        p0, p1 = v[i0 * 40 + i1] + m * .004, v[j0 * 40 + j1] + m * .004
        sweep(np.array([p0, p1, p1 + (p1 - p0) * .5 - m * .006]), .0042, 'twine', sides=3, dense=6, make_low=False, rough=0)


def sleeve(s):
    """It rides on the branch and hangs from it; folds run from the shoulder, the cuff is torn."""
    def fn(t, a):
        u = .02 + (.86 if s > 0 else .80) * t * (1 - .9 * torn(a, 11.0 + s, .07))
        c = np.array([arm(s, q) for q in u])
        down = np.clip(-np.sin(a), 0, 1)
        r = np.interp(t, (0, .15, .55, 1), (.105, .088, .066, .072))
        hang = np.interp(t, (0, .15, .45, .8, 1), (.12, .085, .075, .135, .175)) * down ** .7
        w = .016 * np.sin(u * 30 - 5 * down + s) * (.4 + down) + .008 * np.sin(u * 55 + a * 2) + .010 * np.sin(a * 5 + u * 8) * t
        y, z = (r * (1 - .25 * down * t) + w) * np.cos(a), r * .85 * np.sin(a) + w * .5 - hang + .010
        return c + np.stack([s * .020 * np.sin(u * 20) * down, y, z], 1)
    cloth(fn, 'coat', 110, 110, 9, 11, out=lambda v: v - V(0, -.03, 1.40), seed=20.0 + s, scale=(.09, .62))
    e = arm(s, .84 if s > 0 else .78)
    for i in range(14):
        b = math.pi * (1.04 + .92 * (i % 7) / 6) + rnd(.15)
        lay = i // 7
        o = V(s * .2, math.cos(b), math.sin(b) + .5 * (math.cos(b) < 0))
        wisp(e + V(-s * .05 + s * .03 * lay, .045 * math.cos(b), -.045 + (.10 - .03 * lay) * math.sin(b)), V(s * (1.0 - .35 * lay), .40 * math.cos(b), .55 * math.sin(b) - .15), V(s * .3, -.75 if math.cos(b) < .3 else .6, .55), .20 + rnd(.05), .050)


def head():
    c = V(-.010, -.050, 1.735)
    tilt = math.radians(9)
    M = np.array([(math.cos(tilt), 0, math.sin(tilt)), (0, 1, 0), (-math.sin(tilt), 0, math.cos(tilt))])  # it hangs to one side
    with at(c, M):
        own = rnd(9)
        a = lambda v: np.arctan2(v[:, 1] + .01, v[:, 0])
        R_ = V(.150, .138, .168)
        eyes = ((-.058, .004, .031, .036), (.060, -.004, .035, .032))

        def push(v, n, fine):
            under = np.clip((-.050 - v[:, 2]) / .11, 0, 1)
            d = .013 * noise(v * 9 + own) + .017 * under * np.sin(a(v) * 9 + .8 * np.sin(a(v) * 2)) + .010 * np.exp(-((v[:, 0] - .010) / .005) ** 2) * (v[:, 1] > 0)
            if fine:
                d = d + .0040 * fbm(v * 26 + own, 3) + .0014 * noise(v * 90)
            for x, z, w, h in eyes:  # sunk in
                d = d - .014 * np.exp(-(((v[:, 0] - x) / w) ** 2 + ((v[:, 2] - z) / h) ** 2)) * (v[:, 1] < 0)
            return n * d[:, None]
        tone = lambda v, n: np.stack([-.10 + .35 * noise(v * 7 + own) - .55 * np.clip((-.02 - v[:, 2]) / .13, 0, 1), 0 * v[:, 0] + .5, 0 * v[:, 0], 0 * v[:, 0] + .8], 1)
        melt('sack', [ball(0, 0, 0, *R_), ball(.01, .01, -.150, .080, .076, .08)], .0065, 300, tone, soft=3, push=push)
        y = lambda x, z: -R_[1] * np.sqrt(np.clip(1 - (x / R_[0]) ** 2 - (z / R_[2]) ** 2, .03, 1))
        for x0, z0, w, h in eyes:  # rags of black cloth sewn on for eyes
            n = 26
            r, q = np.repeat(np.linspace(0, 1, n), n), np.tile(np.arange(n) * math.tau / n, n)
            k = r * (1 + .10 * np.sin(q * 3 + x0 * 90) + .06 * np.sin(q * 7))
            x, z = x0 + w * k * np.cos(q), z0 + h * k * np.sin(q)
            v = np.stack([x, y(x, z) - .004 + .006 * (1 - r), z], 1)
            f = grid(n, n, wrap_v=True)[n:]
            m = f[40]
            put('thread', v, f if np.cross(v[m[1]] - v[m[0]], v[m[2]] - v[m[0]])[1] < 0 else [i[::-1] for i in f], v, (-.4, .5, 0, .5))
            for i in range(7):
                b = i * math.tau / 7 + .3
                e = [np.array([x0 + w * g * math.cos(b), 0, z0 + h * g * math.sin(b)]) for g in (.72, 1.0, 1.34)]
                sweep(np.array([(p[0], y(p[0], p[2]) - o, p[2]) for p, o in zip(e, (.006, .009, .003))]), .0045, 'twine', sides=3, dense=6, make_low=False, rough=0)
        t = np.linspace(-1, 1, 30)  # a crooked seam for a mouth
        x, z = .086 * t + .004, -.082 + .030 * t * t + .012 * np.sin(t * 5)
        m = np.stack([x, y(x, z) - .003, z], 1)
        sweep(m, .0095, 'thread', sides=5, dense=8, make_low=False)
        for i in range(2, 29, 4):
            h = .023 + rnd(.006)
            z1 = np.array([m[i, 2] - h, m[i, 2], m[i, 2] + h])
            x1 = np.array([m[i, 0] - rnd(.006), m[i, 0], m[i, 0] + rnd(.006)])
            sweep(np.stack([x1, y(x1, z1) - .008, z1], 1), .0070, 'thread', sides=4, dense=7, make_low=False)
        # the sack's mouth below the string, spread over the collar
        ruff = lambda t, a: np.stack([(.078 + .085 * t ** .8 + .020 * t * fold(a, 7, 2.0)) * np.cos(a) + .008, (.072 + .072 * t ** .8 + .020 * t * fold(a, 7, 2.0)) * np.sin(a) + .010, -.165 - (.115 * t ** 1.3) * (1 - 2.5 * torn(a, 30.0, .08))], 1)
        cloth(ruff, 'sack', 60, 200, 4, 20, out=lambda v: v * (1, 1, 0) + (0, 0, .05), seed=31.0, par=(-.2, .5, 0, .8), scale=(.12, .14))
        q = np.linspace(0, math.tau, 36, endpoint=False)
        for h in (0, .020):
            sweep(np.stack([.008 + .092 * np.cos(q), .010 + .086 * np.sin(q), -.170 + h + .006 * np.sin(q * 3 + h * 99)], 1), .0115, 'rope', sides=4, dense=10, strands=3, twist=130, closed=True, low_every=4)
        for h, w_ in ((-.196, .112), (-.216, .128)):
            sweep(np.stack([.008 + w_ * np.cos(q), .006 + w_ * .95 * np.sin(q), h + .014 * np.sin(q) + .007 * np.sin(q * 4 + h * 70)], 1), .023 + .005 * np.sin(q * 5 + h * 40), 'madder', sides=6, dense=20, closed=True, low_every=3, flat=.8)
        for g, long in ((-1, .20), (1, .14)):
            tail = lambda t, a, g=g, long=long: np.stack([-.040 + g * (.012 + .035 * t) + (.020 + .026 * t) * np.cos(a) + .010 * np.sin(t * 8 + g), -.142 - .030 * np.sin(t * 2.4) + .010 * np.sin(a) + .012 * np.cos(a * 2) * t, -.215 - long * t * (1 - .8 * torn(a, 40.0 + g, .09))], 1)
            cloth(tail, 'madder', 50, 60, 4, 6, out=lambda v, g=g: v - V(-.040 + g * .03, -.150, 0) * (1, 1, 0) - v * (0, 0, 1), seed=41.0 + g, scale=(.03, .2), thick=.003)
        for i in range(9):
            b = i * math.tau / 9 + .2
            wisp(V(.10 * math.cos(b), .09 * math.sin(b), -.250), V(math.cos(b) + rnd(.3), math.sin(b), -.7), V(math.cos(b), math.sin(b), .8), .105 + rnd(.02), .032)
        k = math.radians(-34)
        with at(V(.004, .060, .070), np.array([(1, 0, 0), (0, math.cos(k), -math.sin(k)), (0, math.sin(k), math.cos(k))])):
            hat()


def hat():
    """Plaited straw, sewn round and round; its brim wavers, is torn at one side and has lost its shape, the crown is dented."""
    rows = np.array([(.232, -.040), (.212, -.018), (.185, -.002), (.155, .006), (.140, .020), (.130, .075), (.112, .130), (.080, .152), (.030, .140), (.0, .136)])
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(rows, axis=0), axis=1))])

    def fn(s, a, fine):
        r, h = np.interp(s, way, rows[:, 0]), np.interp(s, way, rows[:, 1])
        brim = np.clip((r - .15) / .08, 0, 1)
        r = r * (1 - brim * (.11 * np.clip(noise(np.stack([np.cos(a) * 1.7, np.sin(a) * 1.7, 0 * a + 4], 1)), -.4, 1) + .26 * np.exp(-((np.angle(np.exp(1j * (a - .15)))) / .16) ** 2)))
        h = h + brim * (.030 * np.sin(a * 2 + .6) + .014 * np.sin(a * 5 + 1) - .010) - (1 - brim) * .030 * np.exp(-((a % math.tau - 4.4) / .7) ** 2) * np.clip(h / .1, 0, 1)
        if fine:
            k = s / .0175
            h = h + .0065 * np.abs(np.sin(k * math.pi)) + .0035 * np.sin(a * r * 260 + math.pi * np.floor(k)) * np.abs(np.sin(k * math.pi))
            r = r + .005 * np.sin(a * 70) * (s < .02)
        return np.stack([r * np.cos(a), r * np.sin(a), h], 1)
    s, a = np.repeat(np.linspace(0, way[-1], 170), 380), np.tile(np.arange(380) * math.tau / 380, 170)
    v = fn(s, a, True)
    f = grid(170, 380, wrap_v=True)
    tone = -.15 + .30 * np.sin(np.floor(s / .0175) * 5.1) + .45 * noise(v * 7)
    g = np.stack([a * .2, s * .25, 0 * a], 1)
    put('hay', v, f, g, np.stack([tone, 0 * a + .5, 0 * a, 0 * a + .5], 1))
    put('hay', v - (0, 0, .010), [q[::-1] for q in f], g, (-.9, .5, 0, .5))
    n = 24
    s, a = np.repeat(way[[0, 1, 3, 4, 6, 7, 8]], n), np.tile(np.arange(n) * math.tau / n, 7)
    v = fn(s, a, False) + (0, 0, .003)
    low(v, [*grid(7, n, wrap_v=True), [6 * n + i for i in range(n)]], True)
    low(v[:3 * n] - (0, 0, .012), [q[::-1] for q in grid(3, n, wrap_v=True)], True)
    q = np.linspace(0, math.tau, 48, endpoint=False)
    for h in (.026, .044):
        sweep(np.stack([.143 * np.cos(q), .143 * np.sin(q), h + .006 * np.sin(q * 3 + h * 50)], 1), .013, 'madder', sides=4, dense=10, closed=True, low_every=4)
    for i in range(12):
        b = i * math.tau / 12 + rnd(.2)
        p = fn(np.array([.02]), np.array([b]), False)[0]
        wisp(p, V(math.cos(b), math.sin(b), -.25) + V(rnd(.4), rnd(.4), 0), V(0, 0, 1), .070 + rnd(.03), .020)


_cloth = lambda a, b, c, **k: ('cloth', {'tones': (a, b, c), **{'stained': .45, 'soil': 1.0, 'weave': 420.0, **k}})
PAINT = {**farm._paint, 'coat': _cloth('#23282a', '#475052', '#7b827c'), 'linen': _cloth('#6d6350', '#a39880', '#cfc6b0'), 'sack': _cloth('#6b5638', '#a48a60', '#cfb78b', weave=230.0),
         'woad': _cloth('#28323f', '#485a6c', '#71828f'), 'madder': _cloth('#4a1c15', '#7c3428', '#a85f4e'), 'thread': ('cloth', {'tones': ('#0b0908', '#171310', '#2a231d')}),
         'wood_dark': ('wood', {'fresh': ('#2b2018', '#574230', '#87705a'), 'old': ('#3d372f', '#6f6658', '#a09584'), 'moss': .1, 'mud': .9}), 'stone': ('stone', {'moss': .15}), 'rope': ('rope', {}), 'twine': ('rope', {'pale': True})}
THINGS = {'scarecrow': {'make': scarecrow, 'half': True, 'tile': 1024, 'step': .006, 'seed': 91, 'paint': PAINT, 'cage': .022, 'reach': .055, 'smooth': 60, 'angle': 70, 'shade': .22}}
