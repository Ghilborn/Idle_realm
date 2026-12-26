"""The second six of the street's things: brazier, standing stone, net rack, ore heap, tub, privy. Units and helpers as in yard.py."""
import math
import numpy as np
import shapes
from shapes import fbm, grid, lathe, low, nail, noise, plank, put, rnd, sweep, unit
from yard import DARK, band, rock, wrap

V = lambda *a: np.array(a, float)
IRON = dict(kind='iron', split=0, chips=.1, wear=.8, bend=(0, 0))


def hewn(p, size, kind='stone', tone=0.0, planes=16, sides=(8, 5), soft=16, seed=None, rough=.05, cut=None, turn=None, down=-1.25, shares=(), dent=None):
    """A block bounded by planes, its edges worn: size = half its width, depth and height. cut(points, out) -> how deep something is carved."""
    s0 = V(rnd(50), rnd(50), rnd(50)) if seed is None else V(*seed)
    size = V(*size)
    n = [unit(V(*[shapes.RNG[0].normal() for _ in range(3)])) for _ in range(planes)]
    o = [shapes.RNG[0].uniform(.80, 1.0) for _ in range(planes)]
    for d, k in shares:
        n.append(unit(V(*d)))
        o.append(k)
    n, o = np.array(n), np.array(o)
    a = rnd(3) if turn is None else turn
    c, s = math.cos(a), math.sin(a)

    def skin(nu, nv, fine):
        u = np.repeat(np.arange(nu) * math.tau / nu, nv)
        b = np.tile(np.linspace(down, math.pi / 2 - .03, nv), nu)
        d = np.stack([np.cos(u) * np.cos(b), np.sin(u) * np.cos(b), np.sin(b)], 1)
        k = (np.clip(d @ n.T / o, 0, None) ** soft).sum(1) ** (-1 / soft)
        q = d * np.minimum(k, 1.25)[:, None]
        q = q * (1 + rough * fbm(q * 2.2 + s0, 3))[:, None] * size
        if dent is not None:
            q = q * (1, 1, .1) * (1 - dent(q))[:, None] + q * (0, 0, .9)
        if fine and cut is not None:
            q = q + cut(q)
        return np.stack([q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c, q[:, 2]], 1) + p
    big = float(max(size))
    m = max(16, int(max(size[0], size[1]) * 6.3 / shapes.STEP[0] / 1.1))
    r = max(10, int(big * 2.6 / shapes.STEP[0] / 1.1))
    v = skin(m, r, True)
    put(kind, v, grid(m, r, wrap_u=True, flip=True), v + s0, (tone + rnd(.35), 0, 0, .7))
    v = skin(*sides, False)
    low(v, grid(*sides, wrap_u=True, flip=True), True)


def brazier():
    """A smith's fire basket: straps riveted to two hoops over a dish, three legs with curled feet and a ring between them, heaped with live coals."""
    for z, r in ((.655, .232), (.875, .312)):  # the hoops
        lathe([(r - .006, z - .022), (r + .007, z - .021), (r + .007, z + .021), (r - .006, z + .022)], 'iron', (0, .4, 0, .9), dense=.005, lo_segs=16, shake=.0012, chips=.08, seed=rnd(40))
    lathe([(.0, .560), (.10, .566), (.175, .592), (.225, .640), (.215, .646), (.16, .606), (.0, .580)], 'iron', (-.1, .4, 0, .6), dense=.006, lo_segs=12, shake=.002, chips=.1, seed=3.0, lo_rows=[0, 3, 4, 6])
    for i in range(12):  # the straps, bent out at the top
        a = i * math.tau / 12
        d, e = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        p, q = d * .222 + V(0, 0, .620), d * .338 + V(0, 0, .945 + rnd(.004))
        plank(p, q, .034, .011, up=d, segs=2, r=.003, curve=lambda t, d=d: d * (.020 * np.sin(math.pi * t) + .012 * t ** 6)[:, None], **IRON)
        for z, r in ((.655, .240), (.875, .3195)):
            nail(d * (r + .004) + V(0, 0, z), d, .0105, 'iron')
    for k in range(3):
        a = k * math.tau / 3 + .5
        d = V(math.cos(a), math.sin(a), 0)
        t = np.linspace(0, 1, 15)
        r = .205 + .02 * t + .115 * t ** 2.4 - .030 * np.sin(math.pi * t)
        sweep(d * r[:, None] + V(0, 0, 1) * (.690 * (1 - t) + .018)[:, None], .0175, 'iron', sides=5, dense=14, low_every=3, par=(0, .4, 0, .8), rough=.0012)
        b = np.linspace(0, math.tau * .80, 12)  # the curled foot
        sweep(d * (.340 + .034 * np.sin(b))[:, None] + V(0, 0, 1) * (.050 - .034 * np.cos(b))[:, None], .0135, 'iron', sides=4, dense=12, low_every=3, par=(0, .4, 0, .8), rough=.0010)
        nail(d * .243 + V(0, 0, .640), d, .013, 'iron')
    c = np.arange(30) * math.tau / 30
    sweep(np.stack([.196 * np.cos(c), .196 * np.sin(c), 0 * c + .300], 1), .0115, 'iron', sides=4, dense=12, low_every=2, closed=True, par=(0, .4, 0, .8), rough=.0008)
    lathe([(.205, .640), (.232, .700), (.292, .868), (.283, .872), (.268, .810)], 'iron', (-.6, .4, 0, .3), dense=.007, lo_segs=16, shake=.004, chips=0, seed=5.0)  # a plate inside the straps holds the coals
    lathe([(.275, .800), (.17, .850), (.0, .868)], 'coal', (0, 0, 0, .5), dense=.008, lo_segs=12, shake=.020, chips=0, worn=0, seed=8.0)
    n = 0
    for ring, m, z in ((.215, 10, .868), (.125, 7, .905), (.03, 2, .940)):
        for i in range(m):
            a = i * math.tau / m + ring * 9 + rnd(.2)
            n += 1
            r = (.074, .046, .058, .038, .066)[n % 5] + rnd(.006)
            hewn((math.cos(a) * ring, math.sin(a) * ring, z + rnd(.010)), (r, r * (.72 + abs(rnd(.25))), r * .72), 'coal', tone=rnd(.4), planes=7, sides=(6, 4), soft=26, down=-.7)


def standing_stone():
    """An old upright stone, taller than a man, split from the bed and dressed by the weather, a spiral pecked into its face; smaller stones wedge its foot."""
    def carved(q):
        out = np.zeros_like(q)
        front = q[:, 1] < -.02
        for cx, cz, turns, wide in ((.01, .36, 3.0, .200), (.035, -.09, 2.0, .120)):
            x, z = q[:, 0] - cx, q[:, 2] - cz
            r, a = np.hypot(x, z), np.arctan2(z, x)
            k = r / wide * turns - (a / math.tau)
            line = np.abs((k + .5) % 1 - .5) * wide / turns
            worn = np.clip(1.25 - .9 * np.clip(noise(q * 6 + 20) + .1, 0, 1) * 1.6, .15, 1.2)
            out[:, 1] += np.where(front & (r < wide) & (r > .008), worn * .034 * np.clip(1 - line / .0150, 0, 1) ** .6, 0)
        return out

    def frost(q):  # what has broken off it
        return .42 * np.clip(noise(q * (3.2, 3.2, 1.7) + 7) - .15, 0, 1)
    hewn((.0, .0, .98), (.40, .235, 1.22), tone=.05, planes=9, sides=(16, 16), soft=12, turn=0.0, rough=.13, cut=carved, dent=frost, down=-1.1,
         shares=(((0, -1, .02), .86), ((.10, 1, .06), .88), ((1, .05, .22), .84), ((-1, 0, .10), .88), ((.55, 0, .85), .90), ((-.35, .1, 1), .97), ((.7, -.7, .1), .95), ((-.7, -.6, .15), .93)))
    for k in range(10):
        a = k * math.tau / 10 + rnd(.2)
        rock((math.cos(a) * .365, math.sin(a) * .245, -.01), .085 + rnd(.032), flat=.70, sides=6)


def pole(p, q, r, **more):
    plank(p, q, r * 2, r * 2, r=r * .72, up=(0, -1, .01) if abs(np.asarray(q, float)[2] - np.asarray(p, float)[2]) > .4 else (0, 0, 1), **{**dict(kind='pole', tone=rnd(.3), age=.8, wear=.8, chips=.2, split=.6, segs=3, soft=1.0), **more})


def net_rack():
    """Two pairs of crossed poles lashed with rope, a long pole across them, a net hung over it to dry with its corks along the foot."""
    for x in (-.80, .80):
        for s in (-1, 1):
            pole((x + s * .030, s * .385, 0), (x + s * .030 + rnd(.01), -s * .075, 1.62 + rnd(.03)), .036)
        wrap((x - .055, 0, 1.345), (x + .055, 0, 1.365), .068, 4, thick=.0165)
    pole((-1.02, .0, 1.43), (1.02, .004, 1.445), .036, tone=.25, bend=(0, -.018), segs=5)

    def at(u, w):  # the net: over the pole and down its front, blown out a little
        u, w = np.asarray(u, float), np.asarray(w, float)
        x = -.70 + 1.40 * u + .020 * np.sin(w * 5 + u * 3)
        droop = .055 * np.sin(u * math.pi * 4) ** 2
        f = np.clip(w * 1.28 - .28, 0, 1)  # the fall in front
        b = np.clip(1 - w / .22, 0, 1)  # what hangs over behind
        x = x * (1 - .16 * np.sin(math.pi * f) ** 1.3) + .030 * np.sin(f * 9 + u * 8) * f
        y = np.where(w < .22, .05 * (2 * b - 1) + .10 * b, -.05 - f * .30 - (.085 * np.sin(u * 11 + 1) + .02 * np.sin(u * 23)) * np.sqrt(f))
        z = np.where(w < .22, 1.492 - .30 * b - .006 * np.sin(u * 20), 1.492 - f * (1.10 - droop) - .10 * np.sin(math.pi * u) * f)
        return np.stack([x, y, z], -1)
    nu, nw, k = 12, 9, 5
    for way in (1, -1):
        for s in range(-nw + 1, nu):
            j = np.arange(nw * k + 1) / k
            u = (s + j) / nu
            ok = (u >= -1e-9) & (u <= 1 + 1e-9)
            if ok.sum() < k + 1:
                continue
            u, w = u[ok], (j / nw)[ok]
            whole = ((u if way > 0 else 1 - u) - 1.02) ** 2 * 2.2 + (w - 1.02) ** 2 > .075 + rnd(.02)  # a corner is torn
            if whole.sum() < k + 1:
                continue
            u, w = u[whole], w[whole]
            sweep(at(u if way > 0 else 1 - u, w), .0062, 'net', sides=3, dense=8, low_every=k, par=(rnd(.4), .5, 0, .5), rough=.0006)
    g = np.linspace(0, 1, 41)
    for w, r, end in ((.0, .010, 1.0), (1.0, .0105, .80)):
        sweep(at(g * end, 0 * g + w), r, 'rope', sides=4, dense=14, strands=3, twist=140, low_every=5)
    for e in (0.0, 1.0):
        sweep(at(0 * g[::2] + e, g[::2] * (1 if e == 0 else .74)), .009, 'net', sides=3, dense=9, low_every=4, par=(0, .5, 0, .5), rough=.0006)
    for i in range(7):  # corks
        p = at((i + .4) / 8.6, 1.0)
        with shapes.at(tuple(p + V(0, 0, -.004)), np.array([(0, 0, 1.), (0, 1, 0), (-1, 0, 0)])):
            lathe([(.0, -.048), (.030, -.046), (.041, -.030), (.043, 0), (.041, .030), (.030, .046), (.0, .048)], 'cork', (rnd(.5), .3, 0, .6), dense=.005, lo_segs=7, lo_rows=[0, 2, 4, 6], shake=.002, chips=.1, seed=rnd(40))
    for x in (-.52, .02, .50):  # bast ties hold it to the pole
        wrap((x - .016, .0, 1.437), (x + .016, .0, 1.437), .043, 3, thick=.0095)


def ore_heap():
    """Broken ore thrown on a heap: angular lumps with rusty faces and veins that shine, finer stuff between them."""
    n = 40

    def mound(nu, nv, fine):
        a, t = np.repeat(np.arange(nu) * math.tau / nu, nv), np.tile(np.linspace(0, 1, nv), nu)
        r = .56 * (1 - t) * (1 + .12 * np.sin(a * 3 + 1) + .09 * np.sin(a * 7))
        v = np.stack([np.cos(a) * r, np.sin(a) * r, .33 * (1 - (1 - t) ** 1.7) - .01], 1)
        return v + (V(0, 0, 1) * (.022 * fbm(v * 13, 3))[:, None] if fine else 0)
    v = mound(150, 60, True)
    put('ore', v, grid(150, 60, wrap_u=True, flip=True), v, (-.35, 0, 0, .4))
    low(mound(12, 4, False), grid(12, 4, wrap_u=True, flip=True), True)
    for i in range(n):
        a, k = i * 2.39996, math.sqrt((i + .4) / n)
        r = .66 * k
        s = (.150 - .045 * k) * (1 + rnd(.30)) * (1.65 if i in (3, 9, 16, 22) else 1.0)
        z = .30 * (1 - min(1, r / .66) ** 1.7) + s * .22
        hewn((math.cos(a) * r, math.sin(a) * r, z), (s, s * (.8 + rnd(.12)), s * (.72 + rnd(.12))), 'ore', tone=rnd(.5), planes=10, sides=(6, 4), soft=22, rough=.09, down=-.55)
    for i in range(16):  # crumbs
        a, r, s = rnd(math.pi), .60 + abs(rnd(.17)), .022 + abs(rnd(.022))
        hewn((math.cos(a) * r, math.sin(a) * r, s * .3), (s, s * .8, s * .7), 'ore', tone=rnd(.5), planes=8, sides=(4, 3), soft=22, down=-.4)


def tub():
    """Half a cask cut down for flowers: staves under two hoops, a rope ear on either side, dark earth to a hand under the rim."""
    m = 15
    for i in range(m):
        a = i * math.tau / m
        d, e = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0)
        w = 2 * math.pi * .258 / m
        plank(d * .222 + V(0, 0, .004), d * .272 + V(0, 0, .343 + rnd(.012)), w * 1.035, .030, up=d, tone=rnd(.45), age=.35 + rnd(.3), wear=.9, chips=.35, split=.5, segs=2, r=.004, taper=1.10, bend=(0, 0), cuts=(0, rnd(.05)), curve=lambda t, d=d: d * (.010 * np.sin(math.pi * t))[:, None])
    for z, r in ((.075, .2640), (.262, .2935)):
        lathe([(r - .012, z - .021), (r + .003, z - .021), (r + .007, z + .021), (r - .012, z + .021)], 'iron', (0, .4, 0, .9), dense=.005, lo_segs=15, shake=.0010, chips=.06, seed=rnd(40))
        nail((0, -r - .006, z), (0, -1, 0), .011, 'iron')
        nail((.035, -r - .005, z), (0, -1, 0), .011, 'iron')
    lathe([(.262, .268), (.19, .305), (.10, .326), (.0, .332)], 'earth', (-.1, 0, 0, .4), dense=.006, lo_segs=12, shake=.022, chips=0, worn=0, seed=4.0)
    for i in range(22):
        a, r = rnd(3.1), .22 * math.sqrt(abs(rnd(1)))
        rock((math.cos(a) * r, math.sin(a) * r, .326 - .9 * r * r), .016 + abs(rnd(.018)), kind='earth', sides=3)
    for s in (-1, 1):
        x = np.linspace(-1, 1, 17)
        sweep(np.stack([s * (.290 + .040 * (1 - x ** 4)), x * .062, .300 - .085 * (1 - np.abs(x) ** 2.4)], 1), .0125, 'rope', sides=5, dense=13, strands=3, twist=150, low_every=2)
        for y in (-.062, .062):
            nail((s * .292, y, .302), (s, 0, 0), .020, 'rope')


def outhouse():
    """A privy: grey boards on a frame, a door on strap hinges with a moon cut in it, a roof of mossy shakes, a flat stone to step on."""
    H, Hb = 2.06, 1.86  # its front stands higher than its back
    for x in (-.47, .47):
        plank((x, -.47, 0), (x + rnd(.006), -.47, H), .100, .100, up=(0, -1, 0), segs=2, split=.5, **DARK)
        plank((x, .47, 0), (x + rnd(.006), .47, Hb), .100, .100, up=(0, -1, 0), segs=2, split=.5, **DARK)
    for s in (-1, 1):
        for i in range(6):
            y = -.40 + .80 * (i + .5) / 6
            h = H + (Hb - H) * (y + .47) / .94
            plank((s * .492, y, .055 + rnd(.012)), (s * .492, y + rnd(.004), h - .01), .128, .026, up=(s, 0, 0), tone=rnd(.5), age=.80 + rnd(.3), wear=.7, chips=.2, segs=2, split=.8, cuts=(rnd(.05), 0), kind='board')
        for z in (.42, 1.45):
            plank((s * .508, -.42, z), (s * .508, .42, z + rnd(.006)), .085, .026, up=(s, 0, 0), tone=.1, age=.7, wear=.7, chips=.2, segs=1, split=.4, kind='board')
            for i in range(6):
                nail((s * .5215, -.40 + .80 * (i + .5) / 6, z + rnd(.012)), (s, 0, 0), .010)
    for i in range(6):
        x = -.40 + .80 * (i + .5) / 6
        plank((x, .492, .055 + rnd(.012)), (x + rnd(.004), .492, Hb - .02), .128, .026, up=(0, 1, 0), tone=rnd(.5), age=.80 + rnd(.3), wear=.7, chips=.2, segs=2, split=.8, kind='board')
    plank((-.42, -.480, H - .085), (.42, -.480, H - .080), .150, .050, up=(0, -1, 0), segs=2, split=.4, **DARK)
    for s in (-1, 1):
        plank((s * .385, -.482, .02), (s * .385, -.482, H - .16), .070, .045, up=(0, -1, 0), segs=2, split=.4, **DARK)
    w = .690 / 4
    for i in range(4):  # the door
        x = -.345 + w * (i + .5)

        def moon(t, a, x=x):
            # (t: up from the foot of the board; a: across it)
            X, Z = x + a * MOON[0], t - 1.42
            return ((np.hypot(X + .03, Z) < .150) & (np.hypot(X - .055, Z - .015) > .135)).astype(float)
        plank((x, -.497, .070 + rnd(.004)), (x, -.497, H - .185), w - .008, .030, up=(0, -1, 0), tone=.15 + rnd(.4), age=.55 + rnd(.3), wear=.8, chips=.12, segs=2, split=.5, bend=(0, 0), carve=moon, kind='board')
    t = np.linspace(.0, 1.0, 40)  # the moon is cut through: black inside
    a0, a1 = np.radians(48 + 264 * t), np.radians(72 + 216 * t)
    p, q = np.stack([-.03 + .150 * np.cos(a0), .150 * np.sin(a0)], 1), np.stack([.055 + .135 * np.cos(a1), .015 + .135 * np.sin(a1)], 1)
    g = np.concatenate([p, q])
    v = np.stack([g[:, 0], 0 * g[:, 0] - .5165, g[:, 1] + 1.49], 1)
    put('hole', v, [[i, i + 1, i + 41, i + 40] for i in range(39)], v, (.006, .005, .004, .5))
    for z in (.42, 1.22):
        plank((-.335, -.522, z), (.335, -.522, z + rnd(.004)), .095, .024, up=(0, -1, 0), tone=-.05, age=.5, wear=.8, chips=.2, segs=1, split=.4, kind='board')
        plank((-.395, -.5375, z), (.120, -.5375, z), .042, .008, up=(0, -1, 0), segs=1, r=.002, taper=.70, ends=(False, True), **IRON)
        for x in (-.36, -.30, -.17, -.04, .08):
            nail((x, -.5415, z), (0, -1, 0), .012, 'iron')
        sweep(np.stack([np.full(4, -.392), np.full(4, -.532), np.linspace(z - .042, z + .042, 4)], 1), .0145, 'iron', sides=5, dense=10, low_every=3, par=(0, .4, 0, .8))
    a = np.arange(20) * math.tau / 20
    sweep(np.stack([.285 + .034 * np.cos(a), 0 * a - .528, .965 + .040 * np.sin(a)], 1), .0078, 'iron', sides=4, dense=10, low_every=3, closed=True, par=(0, .4, 0, .9))
    nail((.285, -.514, 1.005), (0, -1, 0), .022, 'iron')
    slope = unit(V(0, 1.24, Hb - H))
    up = unit(V(0, H - Hb, 1.24))
    for x in (-.40, .40):
        plank(V(x, -.68, H + .075), V(x, -.68, H + .075) + slope * 1.38, .075, .070, up=up, segs=1, split=.4, **DARK)
    for r in range(5):  # shakes, each row over the one below it
        for i in range(8):
            x = -.595 + .170 * i + rnd(.010) + (.05 if r % 2 else 0) * (1 if i < 7 else -.4)
            e = V(x, .735 - .295 * r, 0)
            e[2] = H + .075 + (e[1] + .68) * slope[2] / slope[1] + .052 + .004 * r
            b = e - slope * (.400 + rnd(.02))
            lift = up * .034
            plank(b, e + lift * .9 + slope * rnd(.020), .160 + rnd(.016), .036, up=up, tone=rnd(.20), age=.90 + rnd(.12), wear=.8, chips=.6, segs=1, split=.6, kind='shake', cuts=(rnd(.05), rnd(.20)), bend=(rnd(.010), rnd(.008)))
    for s in (-1, 1):  # boards along its edges
        plank(V(s * .672, -.735, H + .108), V(s * .672, -.735, H + .108) + slope * 1.50, .115, .030, up=(s, 0, 0), segs=2, split=.5, **DARK)
    hewn((.0, -.715, -.01), (.46, .20, .115), tone=.05, planes=0, sides=(12, 4), soft=9, turn=.0, rough=.07, down=-.3, shares=(((0, 0, 1), .70), ((1, .1, .1), .85), ((-1, .05, .1), .86), ((.05, 1, .1), .84), ((-.08, -1, .1), .86), ((.8, -.7, .1), .95), ((-.7, .8, 0), .97)))


MOON = [1.0]  # which way a board's own "across" runs, seen from the street
