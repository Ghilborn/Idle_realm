"""The wreck on a beach (S5-06): a small cog that broke her back, half sunk in the sand. Along x, her open side to -y; about 5 cells long."""
import math
import numpy as np
from shapes import *
import shapes
from home import V, at, rot
from small import soft, TAU

L, B, H, M = 2.7, .98, 1.50, 9  # half her length, half her width, her height, strakes a side


def keel(u):
    return .34 * np.abs(u) ** 3.2


def top(u):
    return H + .42 * np.asarray(u, float) ** 2


def pos(u, t, s, out=0.0):
    """A place on her side: u along (-1 stern, 1 bow), t from the keel (0) to the rail (1), s the side."""
    u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float))
    full = np.where(u > 0, 1 - np.abs(u) ** 2.5, 1 - .55 * np.abs(u) ** 3.0).clip(0, 1) ** .72
    w = B * full * np.sin(np.clip(t, 0, 1) ** .62 * 1.62) * (1 + .05 * t)
    z = keel(u) + (top(u) - keel(u)) * t ** 1.18
    n = np.cos(np.clip(t, 0, 1) ** .62 * 1.35)
    return np.stack([L * u, s * (w + .02 + out * np.sqrt(1 - .75 * n * n)), z - out * n * .8], -1)


def strake(j, s, u0, u1, seed):
    """A length of one strake from u0 to u1, its ends snapped to splinters."""
    th, lap, k = .034, .034, 9
    n = max(14, int((u1 - u0) * L / .014))
    v = np.linspace(0, 1, k)
    row = np.concatenate([v, v[::-1]])
    a, b = j / M, (j + 1.12) / M
    q = np.repeat(np.linspace(0, 1, n), 2 * k)
    r = np.tile(row, n)
    side = np.tile(np.concatenate([np.zeros(k), np.ones(k)]), n)
    fibre = noise(np.stack([r * 9 + seed, 0 * r + j, 0 * r + s], 1)) * .5 + noise(np.stack([r * 31 + seed, 0 * r, 0 * r + j], 1)) * .5
    e0, e1 = u0 + .055 * (fibre + .4), u1 - .055 * (noise(np.stack([r * 11 - seed, 0 * r + j, 0 * r], 1)) + .4)
    U = e0 + (e1 - e0) * q
    T = a + (b - a) * r
    g = np.stack([U * L, T * 1.5 + j * 3, side * .04], 1) + seed
    O = lap * (1 - r) - th * side - .006 * np.clip(noise(g * (3, 9, 9)), 0, 1) - .002 * noise(g * (9, 60, 60)) - .012 * np.clip(noise(g * (2.2, 30, 1)) - .30, 0, 1)
    P = pos(U, T, s, O)
    f = grid(n, 2 * k, wrap_v=True, flip=s < 0)
    tone = rnd(.45) - .35 * soft(np.abs(q - .5), .40, .5) + .15 * (P[:, 2] > .9)
    put('hull', P, f, g, np.stack([0 * U + tone, 0 * U + .85, 0 * U, 0 * U + .75], 1))
    m = max(3, int((u1 - u0) / .16))
    ul = np.repeat(np.linspace(u0 + .02, u1 - .02, m), 4)
    tl, ol = np.tile((a, b, b, a), m), np.tile((lap, 0, -th, lap - th), m)
    low(pos(ul, tl, s, ol), grid(m, 4, wrap_v=True, flip=s < 0) + [[0, 1, 2, 3][::-1 if s < 0 else 1], [4 * m - 4 + i for i in ((3, 2, 1, 0) if s > 0 else (0, 1, 2, 3))]])
    for u in np.arange(u0 + .06, u1 - .05, .105):
        p, o = pos(u, a + .015, s, lap), pos(u, a + .015, s, lap + .01)
        nail(p, o - p, .013, 'nail')


def rib(u, s, t1, tone):
    t = np.linspace(.0, t1, 26)
    p = pos(np.full(26, u), t, s, -.075)
    r = .046 * (1 - .35 * soft(t, t1 - .10, t1)) * (1 - .12 * t)
    sweep(p, r, 'wood_dark', sides=5, dense=14, low_every=6, flat=.86, par=(tone, .9, 0, .9), rough=.005)
    if t1 < .97:  # splinters where it broke
        d = unit(p[-1] - p[-2])
        for i in range(5):
            a = i * TAU / 5 + rnd(.4)
            o = V(math.cos(a), math.sin(a) * .5, 0) * .022
            sweep(np.array([p[-1] + o - d * .05, p[-1] + o * 1.3 + d * (.05 + abs(rnd(.07)))]), [.013, .002], 'wood_dark', sides=3, dense=5, par=(.5, .4, 0, 0), make_low=False)


def beam(p, q, r, tone=0.0, kind='wood_dark'):
    plank(p, q, r * 2, r * 1.7, tone=tone, age=.9, wear=1.2, chips=.9, split=.9, segs=2, kind=kind, r=r * .35)


def wreck():
    g = np.random.default_rng(3)
    # --- the after part, heeled away from the sea wind, whole on her far side
    with at((-.62, .10, -.40), rot('x', -17) @ rot('y', 4)):
        for j in range(M):
            u1 = (.14, .16, .02, .20, .08, .18, -.10, .06, -.22)[j]
            strake(j, 1, -1.0, u1, 11 + j)
        for j, (a, b) in enumerate(((-1.0, .12), (-1.0, .05), (-1.0, .15), (-.98, -.30), (-1.0, -.52))):
            strake(j, -1, a, b, 31 + j)
        strake(6, -1, -1.0, -.66, 40), strake(5, -1, -.18, .10, 41)
        for i, u in enumerate((-.90, -.72, -.54, -.36, -.18, .0, .14)):
            rib(u, 1, (1.0, 1.02, 1.02, 1.0, .98, .80, .55)[i], rnd(.3))
            rib(u, -1, (1.0, .98, 1.02, .90, .74, 1.0, .46)[i], rnd(.3))
        for u in (-.72, -.36, 0):  # the beams that carried her deck
            a, b = pos(u, .70, 1, -.09), pos(u, .70, -1, -.09)
            beam(a, b if u != -.36 else a + (b - a) * .55 - V(0, 0, .16), .055, rnd(.3))
        for i, x in enumerate(np.arange(-2.42, -1.62, .165)):  # what is left of the deck aft
            u = x / L
            a, b = pos(u, .755, 1, -.10), pos(u, .755, -1, -.10)
            c = (.0, .02, .0, .30, .55)[i]
            plank(b + (a - b) * c, a, .150, .030, tone=rnd(.4), age=1.0, wear=1.0, chips=.8, split=.8, segs=2, kind='hull', cuts=(rnd(.3), 0))
        a = np.linspace(-1, 1, 7)  # her flat stern
        for k in range(8):
            t0 = .16 + k * .105
            w = float(pos(-1.0, t0 + .05, 1)[1])
            z = float(pos(-1.0, t0 + .05, 1)[2])
            if k != 5:
                plank((-L - .02, -w - .02, z), (-L - .02, w + .02 - (.5 * w if k == 6 else 0), z), .036, .150, up=(0, 0, 1), tone=rnd(.4) - .1, age=.9, wear=.9, chips=.6, split=.7, segs=1, kind='sheer', cuts=(0, .2))
        beam((-L - .06, 0, .20), (-L - .10, 0, 2.05), .060, -.2)
        beam((-L * .98, 0, .26), (-L * .55, 0, .02), .060, -.2), beam((-L * .55, 0, .02), (.34, 0, -.02), .060, -.1)
        sweep(pos(np.linspace(-.99, -.24, 24), 1.02, 1, -.03), .040, 'wood_dark', sides=5, dense=14, low_every=6, par=(.3, .8, 0, 1), rough=.004)
        sweep(pos(np.linspace(-.99, -.68, 14), 1.02, -1, -.03), .040, 'wood_dark', sides=5, dense=14, low_every=6, par=(.3, .8, 0, 1), rough=.004)
    # --- the bow, broken off, rolled towards us and deeper in the sand
    with at((.78, -.34, -.52), rot('z', -21) @ rot('x', 24) @ rot('y', -9)):
        for j in range(M):
            strake(j, 1, (.30, .27, .36, .30, .44, .40, .52, .46, .60)[j], .985, 51 + j)
        for j in range(5):
            strake(j, -1, (.34, .40, .32, .58, .70)[j], .985, 71 + j)
        for i, u in enumerate((.38, .54, .70, .85)):
            rib(u, 1, (.62, .92, 1.0, 1.02)[i], rnd(.3)), rib(u, -1, (.40, .86, .70, 1.0)[i], rnd(.3))
        t = np.linspace(0, 1, 20)
        stem = np.stack([L * (.88 + .13 * np.sin(t * 1.5)) + .05, 0 * t, .10 + 2.05 * t], 1)
        sweep(stem, .062, 'wood_dark', sides=6, dense=18, low_every=5, par=(-.1, .8, 0, 1), rough=.006)
        beam((.80, 0, -.02), (L * .90, 0, .14), .055, -.1)
        a, b = pos(.70, .72, 1, -.09), pos(.70, .72, -1, -.09)
        beam(a, b, .05, .2)
    # --- her mast, snapped, over her side; the yard and what the wind left of the sail
    a, b = V(-.30, .55, 1.12), V(1.06, -1.42, .07)
    t = np.linspace(0, 1, 44)[:, None]
    mast = a + (b - a) * t
    sweep(mast, np.linspace(.092, .062, 44), 'pole', sides=7, dense=30, low_every=15, par=(.1, .6, 0, 1), rough=.004)
    d = unit(b - a)
    for i in range(9):
        c = i * TAU / 9
        o = V(math.cos(c) * .7, math.sin(c) * .45, math.sin(c) * .6) * .062
        sweep(np.array([a + o + d * .05, a + o * 1.1 - d * (.06 + abs(rnd(.16)))]), [.026, .003], 'pole', sides=3, dense=5, par=(.7, .2, 0, 0), low_every=1, make_low=i % 2 == 0)
    p, q = V(-.42, -1.18, .62), V(1.62, -.92, .34)
    yard = p + (q - p) * t + V(0, 0, .03) * np.sin(t * 3)
    sweep(yard, .040 - .010 * np.abs(2 * t[:, 0] - 1) ** 2, 'pole', sides=5, dense=16, low_every=15, par=(.2, .5, 0, 1), rough=.003)
    wrap_ = np.linspace(0, TAU * 4, 60)
    m = (yard[21] + mast[36]) / 2
    sweep(m + np.stack([.10 * np.cos(wrap_), .02 * wrap_ / TAU - .03, .10 * np.sin(wrap_)], 1), .012, 'rope', sides=3, dense=8, strands=3, twist=110, low_every=8)

    def sail(n, k, fine):
        """Torn canvas from the yard down on the sand, a rent up its middle."""
        out = []
        for lo, hi, seed, far in ((.05, .43, 1., 1.05), (.47, .93, 5., .80)):
            u, w = np.repeat(np.linspace(0, 1, n), k), np.tile(np.linspace(0, 1, k), n)
            x = lo + (hi - lo) * (u - .5 + .5) + .035 * np.sin(w * 7 + seed) * w
            head = p + (q - p) * x[:, None]
            down = w * far * (1 - .22 * np.abs(np.sin(u * 7 + seed)) * (1 if fine else .8)) + .0
            drop = head[:, 2] - .035
            hang = np.minimum(down, drop)
            lie = np.maximum(down - drop, 0)
            fold = .050 * np.sin(u * 17 + seed + w * 1.5) * soft(w, 0, .35) + .020 * np.sin(u * 37 + seed * 3)
            y = head[:, 1] - .05 - lie * .92 - .16 * hang - fold * .8
            z = head[:, 2] - .035 - hang + .055 * soft(lie, 0, .1) * (1 + np.sin(u * 17 + seed + lie * 5)) * .6 + fold * .25 * soft(w, .1, .3)
            v = np.stack([head[:, 0] + lie * .10, y, np.maximum(z, .012)], 1)
            if fine:
                h = np.stack([u * 1.4 + seed, w * 1.3, 0 * u], 1)
                torn = soft(w, .90, 1.0) * .10 * noise(h * (22, 3, 1))
                v[:, 1] -= torn
                out.append((v, u, w, h))
            else:
                out.append((v, u, w, None))
        return out
    for v, u, w, h in sail(150, 110, True):
        f = grid(150, 110)
        N = normals(v, f)
        if N[:, 2].mean() < 0:
            f = [x[::-1] for x in f]
            N = -N
        tone = .15 - .5 * soft(w, .7, 1) + .25 * noise(h * 3)
        par = np.stack([tone, 0 * w + .5, 0 * w, 0 * w + .5], 1)
        v = v + N * (.004 * noise(h * (40, 40, 1)))[:, None]
        put('sail', v, f, h, par), put('sail', v - N * .008, [x[::-1] for x in f], h, par)
    for v, u, w, _ in sail(12, 9, False):
        f = grid(12, 9)
        if normals(v, f)[:, 2].mean() < 0:
            f = [x[::-1] for x in f]
        low(v, f, True), low(v - V(0, 0, .004), [x[::-1] for x in f], True)
    # --- boards that came ashore with her
    for x, y, a, n, k in ((-1.75, -1.10, .5, .95, 'hull'), (-1.25, -1.35, 2.7, .70, 'hull'), (.15, -1.72, .2, .55, 'sheer'), (2.15, .62, 1.9, .90, 'hull'), (1.75, -1.35, 1.0, .65, 'hull'), (-2.35, 1.05, .9, .75, 'sheer')):
        e = V(math.cos(a), math.sin(a), 0) * n / 2
        c = V(x, y, .012)
        plank(c - e - V(0, 0, .03), c + e + V(0, 0, .035 + abs(rnd(.03))), .15, .034, tone=.2 + rnd(.3), age=1.0, wear=1.1, chips=1.0, split=1.0, segs=2, kind=k, cuts=(rnd(.5), rnd(.5)))


import copy


def things_(old):
    """Her colours: the fishing boat's, bleached by salt and sun."""
    P = copy.deepcopy(old)
    P['hull'] = ('wood', {'fresh': ('#3a2e22', '#6b5742', '#957d62'), 'old': ('#4d463d', '#877c6e', '#b5ab9b'), 'moss': .10, 'mud': .5})
    P['sheer'] = ('wood', {'fresh': ('#3b5254', '#5f7c7e', '#8ea3a0'), 'old': ('#565f5c', '#85908a', '#b0b5ab'), 'moss': 0, 'mud': .3})
    P['wood_dark'] = ('wood', {'fresh': ('#2a2019', '#4f3f31', '#766049'), 'old': ('#3b352e', '#6b6256', '#968b7c'), 'moss': .15, 'mud': .5})
    P['nail'] = ('iron', {'rust': .8, 'tones': ('#1f1712', '#3f2a1e', '#5f402c'), 'bright': .1})
    P['sail'] = ('cloth', {'tones': ('#8a7e68', '#bdb096', '#e2d9c3'), 'stained': .45, 'soil': .55})
    P['rope'] = P.get('rope', ('cloth', {'tones': ('#6b5a3c', '#a08c62', '#cdbb8e'), 'stained': .2, 'soil': .4}))
    return {'make': wreck, 'tile': 1024, 'step': .012, 'seed': 41, 'floor': True, 'paint': P, 'cage': .022, 'reach': .060, 'smooth': 48, 'shade': .40}
