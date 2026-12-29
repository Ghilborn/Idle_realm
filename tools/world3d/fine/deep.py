"""What stands at the ways below and at a waystone (the owner's answers of 29 December 2026). Tile 'deep_a': the gibbet before the swamp grotto and what fire left of the
oasis round the Sunken Maw (two palms, a fallen trunk, a well, a corner of a house) with one step of its winding stairs; tile 'gate_a': the gate of a waystone, a slim pointed
arch with two gilt serpents that climb it to a crystal."""
import math
import numpy as np
from shapes import *
import shapes
import home, hall
from home import V, at, rot, P, lay, poses
from small import sculpt, ell, pill, turned_, soft, mixc, TAU
from hall import blend, cut


def near(q, line):
    """How far each point is from a line of points, and which of them is nearest."""
    d = np.full(len(q), 9.0)
    k = np.zeros(len(q), int)
    for a in range(0, len(line), 24):
        m = np.linalg.norm(q[:, None] - line[None, a:a + 24], axis=2)
        i = m.argmin(1)
        v = m[np.arange(len(q)), i]
        b = v < d
        d[b], k[b] = v[b], i[b] + a
    return d, k


def box(q, c, h, r):
    o = np.abs(q - V(*c)) - (V(*h) - r)
    return np.linalg.norm(np.maximum(o, 0), axis=1) + np.minimum(o.max(1), 0) - r


def rough(v, a=1.0):
    return a * (.5 * noise(v * 5 + 3) + .3 * noise(v * 14) + .2 * noise(v * 40))


def rock(dark, light, dip=0.0):
    """Colours of stone: pale where it stands out, dark in the hollows."""
    def col(v):
        t = np.clip(.5 + rough(v, .9), 0, 1)
        c = mixc(t, (*dark, 1), (*light, 1))
        c[:, 3] = .9
        return c
    return col


# ---- the gate -----------------------------------------------------------------------------------------------------------------------
def _arch(n=140):
    t = np.linspace(0, 1, n)
    z = .16 + 2.86 * np.sin(t * math.pi / 2) ** .94
    x = .80 + .10 * np.sin(np.clip(t / .55, 0, 1) * math.pi) - .72 * np.clip((t - .42) / .58, 0, 1) ** 2.1
    return np.stack([x, 0 * t, z], 1)


def gate():
    line = _arch()
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    t = along / along[-1]
    tan = np.gradient(line, axis=0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    side = np.stack([tan[:, 2], 0 * t, -tan[:, 0]], 1)
    fat = .185 - .075 * t
    # the shaft: eight-sided drums, a groove at every joint, a sunk panel in front for the runes
    m = lambda q: np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1)

    def shaft(q):
        q = m(q)
        d, k = near(q, line)
        o = q - line[k]
        a, b = (o * side[k]).sum(1), o[:, 1]
        e = np.maximum(np.maximum(np.abs(a), np.abs(b)), (np.abs(a) + np.abs(b)) * .74) - fat[k]
        s = along[k]
        e = e + .012 * np.exp(-(((s + .19) % .38 - .19) / .011) ** 2) + .010 * rough(q) * (1 + 1.5 * soft(np.abs(a) + np.abs(b), 1.2 * fat[k], 1.5 * fat[k]))
        e = e + .020 * soft(-b, .55 * fat[k], .8 * fat[k]) * (np.abs(a) < fat[k] * .42)
        e = np.maximum(e, -(q[:, 2] - .14))
        return np.maximum(e, q[:, 2] - 2.98)
    stone_ = rock((.020, .021, .030), (.115, .118, .150))
    sculpt(shaft, (-1.18, -.24, .12), (1.18, .24, 3.02), 'paper', stone_, 2300, .011)
    # its feet: three steps with a rolled edge, and a claw of rock
    def feet(q):
        q = m(q)
        d = box(q, (.80, 0, .09), (.34, .33, .10), .022)
        d = blend(d, box(q, (.80, 0, .23), (.275, .265, .060), .020), k=.010)
        d = blend(d, box(q, (.80, 0, .345), (.225, .215, .060), .030), k=.012)
        return d + .010 * rough(q) + .006 * np.exp(-(((q[:, 0] - .80) / .010) ** 2)) * (q[:, 2] < .19)
    sculpt(feet, (-1.18, -.37, -.02), (1.18, .37, .44), 'paper', stone_, 520, .012)
    # the serpents
    turns, n = 2.35, 330
    u = np.linspace(0, 1, n)
    k = np.clip(np.interp(u * .93, t, np.arange(len(t))), 0, len(t) - 1).round().astype(int)
    r = .088 * soft(u, -.02, .16) ** .7 * (1 - .30 * soft(u, .80, 1.0)) + .004
    w = u * turns * TAU + .6
    out = fat[k] * 1.06 + r * .62
    path = line[k] + side[k] * (np.cos(w) * out)[:, None]
    path[:, 1] += -np.sin(w) * out
    path[:, 2] += .20 * (1 - soft(u, 0, .3)) * .4
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    end = V(.215, -.13, 3.02)  # the neck leaves the stone and bends over to the crystal
    s = np.linspace(0, 1, 60)[:, None]
    a, b = path[-1], path[-1] + unit(path[-1] - path[-9]) * .30 + V(0, -.05, .10)
    neck = (1 - s) ** 2 * a + 2 * s * (1 - s) * b + s ** 2 * end
    body = np.concatenate([path, neck[1:]])
    rad = np.concatenate([r, np.linspace(r[-1], .050, 59)])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(body, axis=0), axis=1))])
    fwd = np.gradient(body, axis=0)
    fwd /= np.linalg.norm(fwd, axis=1)[:, None]

    def skin(q):
        """The scales at a place of the body: how near to the rim of its scale (0 middle, 1 rim), along the body, round it (0 = its back)."""
        d, k = near(q, body)
        o = q - body[k]
        e1 = np.cross(fwd[k], V(0, 1, 0))
        e1 /= np.linalg.norm(e1, axis=1)[:, None] + 1e-6
        ang = np.arctan2((o * np.cross(fwd[k], e1)).sum(1), (o * e1).sum(1))
        s_ = run[k] + (o * fwd[k]).sum(1)
        g = np.maximum(np.abs(((s_ / .115 + ang / TAU * 5) % 1) - .5), np.abs(((s_ / .115 - ang / TAU * 5) % 1) - .5)) * 2
        return d, k, g, s_, ang

    def snake(q):
        q = m(q)
        d, k, g, _, _ = skin(q)
        d = d - rad[k] - .013 * (1 - soft(g, .45, 1.0)) * soft(rad[k], .02, .05)
        h = end
        face = unit(V(-.72, -.30, -.42))
        R = np.stack([face, unit(np.cross(V(0, 0, 1), face)), np.cross(face, unit(np.cross(V(0, 0, 1), face)))], 1)
        p = (q - h) @ R  # x: ahead, y: aside, z: up
        y = np.abs(p[:, 1])
        s2 = np.stack([p[:, 0], y, p[:, 2]], 1)
        head = blend(ell(p, (.010, 0, .010), (.090, .072, .058)), ell(p, (.105, 0, .000), (.085, .044, .034)), ell(s2, (.045, .040, .040), (.045, .018, .016)), k=.022)
        jaw = ell(p, (.080, 0, -.052), (.090, .038, .016))
        head = np.minimum(cut(head, ell(p, (.12, 0, -.026), (.09, .06, .011)), .006), jaw)
        horn = np.minimum(pill(s2, (-.03, .040, .045), (-.13, .075, .10), .017, .011), pill(s2, (-.13, .075, .10), (-.21, .070, .19), .011, .003))
        frill = pill(s2, (-.02, .060, -.01), (-.10, .125, .00), .014, .004)
        fang = np.minimum(pill(s2, (.150, .022, -.014), (.150, .022, -.050), .006, .002), pill(s2, (.150, .022, -.055), (.150, .022, -.030), .005, .002))
        return np.min([blend(d, head, k=.020), horn, frill, fang], axis=0)

    def gold(v):
        q = m(v)
        t_ = np.clip(.5 + .9 * noise(v * 9) + .5 * noise(v * 33), 0, 1)
        c = mixc(t_, (.30, .165, .045, 1), (.66, .43, .14, 1))
        d, k, g, s_, _ = skin(q)
        on = (d < rad[k] * 1.6)[:, None]
        band = soft(np.abs((s_ / .46) % 1 - .5) * 2, .62, .74)[:, None]
        body_ = c * (1 - band) + np.array((.030, .034, .040, 1.0)) * band
        rim = soft(g, .66, .94)[:, None]
        body_ = body_ * (1 - rim) + np.array((.010, .008, .007, 1.0)) * rim
        c = np.where(on, body_, c)
        eye = np.linalg.norm((q - end) - unit(V(-.72, -.30, -.42)) * .062 - V(0, 0, .034), axis=1) < .0
        c[eye] = (.02, .3, .9, 1)
        return c
    sculpt(snake, (-1.24, -.40, .12), (1.24, .40, 3.30), 'gilt', gold, 3900, .0088)
    # the crystal between their jaws, and two that grow from the feet
    def gem(c, h, w_, lean, turn):
        R = rot('z', turn) @ rot('y', lean)

        def fn(q):
            p = (q - V(*c)) @ R
            a = np.max([p[:, 0] * math.cos(i * TAU / 6) + p[:, 1] * math.sin(i * TAU / 6) for i in range(6)], axis=0)
            return np.maximum(a - w_, np.max([(a * 1.0 + (p[:, 2] - h * .5)) * .62, (a * 1.3 - (p[:, 2] + h * .5)) * .62], axis=0))
        e = h * .62 + .05
        blue = lambda v: mixc(np.clip(.5 + (v[:, 2] - c[2]) / h + .4 * noise(v * 12), 0, 1), (.012, .10, .42, .12), (.25, .66, 1.0, .12))
        sculpt(fn, V(*c) - e, V(*c) + e, 'paper', blue, 60, .009)
    gem((0, -.02, 3.03), .46, .080, 0, 15)
    for s_ in (-1, 1):
        gem((s_ * 1.03, -.16, .30), .40, .050, s_ * 16, 10), gem((s_ * 1.10, -.05, .22), .26, .040, s_ * 34, 40), gem((s_ * .93, -.27, .22), .24, .036, s_ * 8, 80)


# ---- the gibbet ---------------------------------------------------------------------------------------------------------------------
def gibbet():
    rust = dict(kind='iron', sides=4, dense=9, par=(-.5, .10, 0, .2), rough=.003)
    P((-.62, .10, -.25), (-.56, .10, 2.95), .17, .16, kind='log_oak', wear=1.3, chips=.8, split=.9, segs=3, bend=(.03, .02))
    P((-.74, .10, 2.72), (.38, .10, 2.80), .13, .13, up=(0, 0, 1), kind='log_oak', wear=1.2, chips=.8, split=.9, segs=2)
    P((-.58, .10, 1.98), (.02, .10, 2.72), .085, .085, up=(0, -1, 0), kind='log_oak', wear=1.0, chips=.6, segs=1)
    for z in (.05, .52, 2.38):
        sweep(V((-.71, 0, z), (-.50, 0, z), (-.50, .20, z), (-.71, .20, z)), .016, closed=True, **rust)
    for a in range(5):  # rocks round its foot
        w = a * TAU / 5 + .3
        c = V(-.60 + .20 * math.cos(w), .10 + .20 * math.sin(w), .02)
        sculpt(lambda q: ell(q, c, (.13, .11, .10)) + .03 * rough(q), c - .17, c + .17, 'paper', rock((.03, .03, .03), (.15, .15, .14)), 40, .014)
    top = 2.72
    for i in range(7):  # the chain
        z = top - .020 - i * .062
        a = np.arange(12) * TAU / 12
        o = V(np.cos(a) * .018, 0 * a, np.sin(a) * .042).T if False else np.stack([np.cos(a) * .018, 0 * a, np.sin(a) * .042], 1)
        sweep((o @ rot('z', 90 * (i % 2)).T) + V(.25, .10, z), .0085, closed=True, kind='iron', sides=3, dense=6, low_every=3, par=(-.4, .10, 0, .2))
    # the cage: ribs that swell and close, five hoops, a floor of bars
    with at((.25, .10, 0), rot('z', 12) @ rot('y', 4)):
        R = lambda z: np.interp(z, (.78, .84, 1.10, 1.55, 1.92, 2.08, 2.22), (.20, .255, .300, .310, .245, .13, .02))
        zs = np.linspace(.80, 2.22, 22)
        for i in range(12):
            a = i * TAU / 12
            b = .03 * math.sin(i * 7.3) * (i % 5 == 2)
            sweep(np.stack([(R(zs) + b * np.sin((zs - .8) / 1.42 * math.pi)) * math.cos(a), R(zs) * math.sin(a), zs], 1), .0115, low_every=4, **rust)
        for z in (.80, 1.10, 1.50, 1.86, 2.07):
            a = np.arange(36) * TAU / 36
            sweep(np.stack([(R(z) + .008) * np.cos(a), (R(z) + .008) * np.sin(a), 0 * a + z], 1), .019, closed=True, low_every=3, flat=.55, **rust)
            for i in range(12):
                nail(V((R(z) + .020) * math.cos(i * TAU / 12), (R(z) + .020) * math.sin(i * TAU / 12), z), V(math.cos(i * TAU / 12), math.sin(i * TAU / 12), 0), .012, 'iron')
        for x in (-.16, -.08, 0, .08, .16):
            h = math.sqrt(.255 ** 2 - x * x)
            sweep(V((x, -h, .815), (x, h, .815)), .013, low_every=1, **rust)
        a = np.arange(12) * TAU / 12
        sweep(np.stack([np.cos(a) * .045, 0 * a, 2.255 + np.sin(a) * .045], 1), .011, closed=True, low_every=2, **rust)
        # who was left in it
        bone = lambda v: mixc(np.clip(.55 + .8 * noise(v * 14) + .4 * noise(v * 50), 0, 1), (.13, .095, .055, .8), (.50, .43, .31, .8))

        def skull(q):
            p = (q - V(.03, -.15, 1.36)) @ (rot('x', 24) @ rot('z', -14))
            s = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
            d = blend(ell(p, (0, .02, .03), (.072, .088, .075)), ell(p, (0, -.050, -.035), (.044, .036, .045)), ell(s, (.046, -.045, -.012), (.022, .022, .014)), k=.018)
            d = cut(d, ell(s, (.028, -.078, .000), (.020, .026, .018)), .005)
            d = cut(d, ell(p, (0, -.090, -.036), (.009, .020, .013)), .004)
            return np.minimum(d, ell(p, (0, -.040, -.095), (.040, .036, .012)))
        sculpt(skull, (-.12, -.30, 1.20), (.18, .02, 1.50), 'paper', bone, 260, .0048)
        spine = V((.02, .13, .86), (.02, .15, 1.0), (.02, .10, 1.16), (.03, -.04, 1.28))

        def ribs(q):
            d = np.min([pill(q, spine[i], spine[i + 1], .022) for i in range(3)], axis=0)
            for i in range(6):
                c = V(.02, .015 + .012 * i, .97 + .044 * i)
                p = (q - c) @ rot('x', -18)
                e = np.abs(np.hypot(p[:, 0] / 1.0, p[:, 1] / .92) - (.115 + .010 * math.sin(i)))
                d = np.minimum(d, np.where(p[:, 1] < -.075, 1.0, np.hypot(e, p[:, 2]) - .0085))
            for a_, b_ in (((-.10, .06, 1.17), (-.19, -.04, 1.00)), ((-.19, -.04, 1.00), (-.12, -.20, .90)), ((.13, .05, 1.17), (.21, -.02, .98)), ((.21, -.02, .98), (.19, -.21, 1.12)),
                           ((-.06, .10, .86), (-.17, -.13, 1.00)), ((-.17, -.13, 1.00), (-.10, -.20, .85)), ((.08, .10, .86), (.15, -.14, .92)), ((.15, -.14, .92), (.05, -.20, .84))):
                d = np.minimum(d, np.min([pill(q, a_, b_, .013), np.linalg.norm(q - V(*a_), axis=1) - .021, np.linalg.norm(q - V(*b_), axis=1) - .020], axis=0))
            return np.minimum(d, ell(q, (.02, .10, .87), (.10, .055, .040)))
        sculpt(ribs, (-.24, -.26, .80), (.26, .20, 1.36), 'paper', bone, 620, .0062)


# ---- the burnt oasis ----------------------------------------------------------------------------------------------------------------
def char(v):
    """Burnt wood: black, silver ash on what stands out, a little brown left low down."""
    n = .5 * noise(v * 9) + .5 * noise(v * (40, 40, 12))
    c = mixc(np.clip(.45 + n, 0, 1), (.006, .005, .005, .95), (.050, .042, .038, .95))
    ash = soft(noise(v * 6 + 9) + .5 * noise(v * 30), .22, .5)[:, None]
    return c * (1 - ash) + np.array((.17, .155, .145, .95)) * ash


def trunk(line, r0, r1, rings, tris, snap=True, seed=0.0):
    line = np.asarray(line, float)
    n = len(line)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    fwd = np.gradient(line, axis=0)
    fwd /= np.linalg.norm(fwd, axis=1)[:, None]

    def fn(q):
        d, k = near(q, line)
        o = q - line[k]
        along = s[k] + (o * fwd[k]).sum(1)
        t = along / s[-1]
        r = r0 + (r1 - r0) * t + .10 * np.exp(-along * 5.0) * r0 * 6
        ang = np.arctan2(o @ V(0, 1, 0), o @ V(1, 0, 0) + o[:, 2] * .3)
        saw = (along * rings + .35 * noise(np.stack([ang * 1.4, along * 2, 0 * ang + seed], 1)) + ang / TAU) % 1
        e = np.hypot(np.maximum(d, 0), 0) - r * (1 + .20 * (saw - .5)) + .012 * rough(q * 2 + seed)
        jag = s[-1] - .10 - .22 * (noise(np.stack([ang * 3.0, 0 * ang + seed, 0 * ang], 1)) + .5) if snap else s[-1]
        return np.maximum(e, (along - jag) * .7)
    lo, hi = line.min(0) - r0 * 2.0, line.max(0) + r0 * 1.7
    sculpt(fn, lo, hi, 'paper', char, tris, .0125)


def frond(p, turn, long, drop, burnt=.5):
    t = np.linspace(0, 1, 16)
    way = V(math.cos(turn), math.sin(turn), 0)
    line = V(*p) + way * (long * (t - .25 * t ** 3))[:, None] + V(0, 0, 1) * (.30 * t - drop * t ** 2)[:, None]
    sweep(line, list(.026 * (1 - .85 * t)), 'coal', sides=4, dense=8, low_every=5, par=(.2, .6, 0, 0))
    side = unit(np.cross(way, V(0, 0, 1)))
    for i in range(3, 15):
        for s_ in (-1, 1):
            if abs(rnd(1.0)) < burnt:
                continue
            l = .30 * math.sin(t[i] * 2.7 + .3) * (.6 + abs(rnd(.4)))
            a, b = line[i], line[i] + side * s_ * l * .75 + way * l * .45 - V(0, 0, 1) * l * .75
            w = way * .020
            v = np.array([a - w, a + w, (a + b) / 2 + w * .9, b, (a + b) / 2 - w * .9])
            n = V(0, 0, .004)
            put('paper', np.concatenate([v + n, v - n]), [[0, 1, 2, 4], [4, 2, 3], [9, 7, 6, 5], [8, 7, 9]], np.concatenate([v, v]), char(np.concatenate([v, v])), False)
            low(np.concatenate([v + n, v - n]), [[0, 1, 2, 4], [4, 2, 3], [9, 7, 6, 5], [8, 7, 9]])


def burnt_palm_a():
    t = np.linspace(0, 1, 40)
    line = np.stack([.42 * t ** 2 - .15 * t, .10 * np.sin(t * 2.4), 3.3 * t - .10], 1)
    trunk(line, .155, .115, 7.5, 760, False, 3.0)
    top = line[-1]
    sculpt(lambda q: ell(q, top + V(0, 0, .02), (.17, .17, .20)) + .05 * noise(q * 13), top - .30, top + .32, 'paper', char, 120, .014)
    for i in range(11):
        frond(top + V(0, 0, .06), i * TAU / 11 + rnd(.2), 1.05 + rnd(.25), 1.15 + rnd(.35), .42)


def burnt_palm_b():
    t = np.linspace(0, 1, 30)
    trunk(np.stack([-.22 * t ** 1.6, .06 * t, 1.75 * t - .10], 1), .165, .130, 7.5, 620, True, 8.0)
    for i in range(3):
        frond((-.20 + rnd(.05), rnd(.08), 1.05 + .15 * i), rnd(3.1), .50, 1.0, .5)


def burnt_log():
    t = np.linspace(0, 1, 34)
    trunk(np.stack([-1.12 + 2.24 * t, .10 * np.sin(t * 3), .13 + .05 * np.sin(t * 5)], 1), .150, .115, 7.5, 640, True, 5.0)
    for i in range(6):
        a = i * TAU / 6
        c = V(-1.12, 0, .13)
        d = V(-.12 - abs(rnd(.10)), math.cos(a) * .20, math.sin(a) * .20)
        sweep(np.array([c + d * .2, c + d * .8, c + d * 1.3 + V(0, 0, rnd(.05))]), [.045, .028, .006], 'coal', sides=4, dense=8, low_every=1, par=(.2, .6, 0, 0))


def scorched(base_dark, base_light, h):
    """Mud brick, black with soot from above."""
    def col(v):
        t = np.clip(.5 + rough(v, .8), 0, 1)
        c = mixc(t, (*base_dark, .95), (*base_light, .95))
        soot = np.clip(soft(v[:, 2] + .45 * noise(v * 3.0) + .2 * noise(v * 11), h * .25, h * .95), 0, .93)[:, None]
        return c * (1 - soot) + np.array((.016, .013, .013, .95)) * soot
    return col


def burnt_well():
    ang = lambda q: np.arctan2(q[:, 1], q[:, 0])

    def ring(q):
        r, a, z = np.hypot(q[:, 0], q[:, 1]), ang(q), q[:, 2]
        row = np.floor(z / .155)
        n = 13
        g = ((a / TAU * n + .5 * (row % 2) + .13 * np.sin(row * 5)) % 1 - .5) / n * TAU * .62
        joint = .026 * np.exp(-(g / .013) ** 2) + .026 * np.exp(-(((z + .0775) % .155 - .0775) / .012) ** 2)
        wall = np.abs(r - .60) - .125
        gone = z - (.70 - .34 * soft(np.cos(a - 5.3), .55, .85) - .10 * (noise(np.stack([a * 2.2, row, 0 * a], 1)) + .3))
        return np.maximum(np.maximum(wall + joint * (r > .55) + .020 * rough(q), gone), -z - .06)
    sculpt(ring, (-.82, -.82, -.06), (.82, .82, .76), 'paper', scorched((.13, .075, .038), (.42, .27, .150), .95), 900, .0135)
    P((-.64, .10, .30), (-.60, .10, 1.62), .11, .10, kind='coal', wear=1.3, chips=.9, split=.9, segs=2)
    P((.62, .10, .30), (.66, .12, 1.12), .11, .10, kind='coal', wear=1.3, chips=.9, split=.9, segs=2)
    P((-.72, .10, 1.52), (.52, -.16, .74), .10, .09, up=(0, 0, 1), kind='coal', wear=1.3, chips=.9, split=.9, segs=2)
    for i in range(6):
        a = (4.6 + .33 * i)
        c = V(math.cos(a) * (.92 + abs(rnd(.12))), math.sin(a) * (.92 + abs(rnd(.12))), .06)
        R = rot('z', rnd(90)) @ rot('x', rnd(25))
        sculpt(lambda q: box((q - c) @ R, (0, 0, 0), (.115, .085, .070), .024) + .02 * rough(q), c - .17, c + .17, 'paper', scorched((.12, .070, .036), (.36, .23, .13), .5), 34, .014)


def burnt_wall():
    def brick(q, u, z):
        row = np.floor(z / .125)
        g = (u / .27 + .5 * (row % 2)) % 1 - .5
        return .018 * np.exp(-(g * .27 / .011) ** 2) + .018 * np.exp(-(((z + .0625) % .125 - .0625) / .010) ** 2)

    def fn(q):
        x, y, z = q.T
        plaster = soft(noise(q * (1.6, 1.6, 1.9) + 4) + .3 * noise(q * 7), .02, .10)
        top_a = 1.30 - .95 * np.clip((x + .95) / 1.9, 0, 1) ** 1.2 + .22 * noise(np.stack([x * 3.1, 0 * x, 0 * x + 2], 1)) + .06 * np.floor(3 * noise(np.stack([x * 9, 0 * x, 0 * x], 1)))
        a = np.maximum(np.maximum(np.abs(y - .70) - .135, np.abs(x) - .95), z - top_a) + brick(q, x, z) * (1 - plaster) - .012 * plaster
        top_b = 1.25 - .85 * np.clip((.8 - y) / 1.6, 0, 1) + .2 * noise(np.stack([y * 3.4, 0 * x + 5, 0 * x], 1))
        b = np.maximum(np.maximum(np.abs(x + .82) - .135, np.abs(y - .02) - .80), z - top_b) + brick(q, y, z) * (1 - plaster) - .012 * plaster
        d = blend(a, b, k=.012) + .016 * rough(q)
        d = np.maximum(d, -np.maximum(np.abs(x - .02) - .17, np.maximum(np.abs(z - .68) - .20, np.abs(y - .70) - .4)))
        return np.maximum(d, -z - .05)
    sculpt(fn, (-1.02, -.86, -.05), (1.02, .92, 1.62), 'paper', scorched((.17, .095, .048), (.50, .33, .185), 1.35), 1100, .0150)
    P((-.95, .20, 1.10), (.62, .42, .10), .13, .12, up=(0, 0, 1), kind='coal', wear=1.3, chips=.9, split=.9, segs=3)
    P((-.60, -.55, .06), (.45, .05, .10), .11, .10, up=(0, 0, 1), kind='coal', wear=1.3, chips=.9, split=.9, segs=2)
    for i in range(5):
        c = V(-.30 + .28 * i + rnd(.1), .10 + rnd(.35), .05)
        R = rot('z', rnd(90)) @ rot('x', rnd(20))
        sculpt(lambda q: box((q - c) @ R, (0, 0, 0), (.13, .075, .058), .020) + .02 * rough(q), c - .18, c + .18, 'paper', scorched((.13, .075, .04), (.40, .26, .15), .4), 34, .014)


def maw_step():
    """One worn step, its long side (x) from the rock outward, its tread at height 0."""
    def fn(q):
        d = box(q, (0, 0, -.17), (.86, .40, .17), .030)
        dip = .030 * np.exp(-((q[:, 0] - .05) / .42) ** 2) * soft(q[:, 2], -.10, 0)
        edge = .035 * np.clip(noise(q * (5, 7, 7)) - .12, 0, 1) * 2
        crack = .024 * np.exp(-((q[:, 0] - .30 - .10 * np.sin(q[:, 1] * 9) - .05 * noise(q * 12)) / .010) ** 2)
        return d + dip + edge + crack + .012 * rough(q)
    sculpt(fn, (-.90, -.44, -.36), (.90, .44, .03), 'paper', rock((.10, .055, .034), (.36, .225, .135)), 150, .0095)


DEEP, GATE = ['gibbet', 'burnt_palm_a', 'burnt_palm_b', 'burnt_log', 'burnt_well', 'burnt_wall', 'maw_step'], ['gate']
home.OTHER.update({n: globals()[n] for n in DEEP + GATE})
_a = {**hall._all, 'floor': False, 'cage': .030, 'reach': .070, 'tile': 2048}
THINGS = {'deep_a': {'make': lambda: lay(DEEP), 'poses': poses(DEEP), 'seed': 131, **_a}, 'gate_a': {'make': lambda: lay(GATE), 'poses': poses(GATE), 'seed': 132, **_a}}
