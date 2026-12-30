"""What lies at the water (S5-06, S4-07): a trunk the sea has bleached, a heap of kelp, a crab, rocks with mussels and weed, and a stand of cattails for ponds. All on the tile
'strand'. The shells and the starfish are the owner's own (owned.py): shell_a, shell_b, starfish, one unit long here and set down small."""
import math
import numpy as np
from shapes import *
import home
import small
import wild
import forage
from home import V, at, lay, poses
from small import sculpt, ell, pill, blend, mixc, soft, TAU
from forage import ring, blade, GOLD, sword, REED

GREY_A, GREY_B, GREY_C = (.150, .118, .090, 1), (.360, .300, .235, 1), (.600, .530, .430, 1)
KELP = ((.050, .040, .012, 1), (.135, .110, .028, 1), (.20, .16, .05, 1))
OLD = ((.045, .026, .012, 1), (.125, .070, .026, 1), (.18, .11, .05, 1))


def driftwood():
    """A trunk without its bark, silver and smooth, long cracks along it, the stumps of its roots at one end, half sunk."""
    pts = [V(-1.00, .05, .15), V(-.45, -.04, .17), V(.15, .02, .16), V(.70, .10, .13), V(1.12, .20, .10)]
    rad = (.150, .135, .120, .095, .060)
    xs, ys, zs = np.array(pts).T
    limbs = [(V(-1.0, .05, .15), V(-1.22, .34, .30), .085, .030), (V(-1.02, .03, .15), V(-1.25, -.26, .17), .090, .034), (V(-1.0, .05, .18), V(-1.20, .02, .46), .075, .026), (V(-.94, 0, .13), V(-1.08, -.38, .05), .06, .025),
             (V(.10, .02, .19), V(.34, -.22, .40), .052, .022), (V(.55, .08, .15), V(.84, .33, .27), .046, .016)]

    def loc(q):
        x = np.clip(q[:, 0], -1.05, 1.15)
        dy, dz = q[:, 1] - np.interp(x, xs, ys), q[:, 2] - np.interp(x, xs, zs)
        return np.hypot(dy, dz), np.arctan2(dz, dy), np.interp(x, xs, rad)

    def crack(q):
        d, a, r = loc(q)
        u = np.stack([np.cos(a + q[:, 0] * .7) * 2.6, np.sin(a + q[:, 0] * .7) * 2.6, q[:, 0] * .55 + 3], 1)
        return np.exp(-(np.abs(noise(u * 2.6)) / .016) ** 2)

    def body(q):
        d, a, r = loc(q)
        s = np.min([pill(q, pts[k], pts[k + 1], rad[k], rad[k + 1]) for k in range(4)], axis=0)
        for p0, p1, r0, r1 in limbs:
            m = (p0 + p1) / 2 + V(0, 0, .03)
            s = blend(s, pill(q, p0, m, r0, (r0 + r1) / 2), k=.07)
            s = blend(s, pill(q, m, p1, (r0 + r1) / 2, r1), k=.03)
        return s + .011 * crack(q) - .010 * noise(q * V(2, 5, 5)) + .0035 * noise(q * V(5, 60, 60))

    def col(v):
        c = mixc(soft(noise(v * V(3, 44, 44)) + .5 * noise(v * 5), -.6, .6), GREY_B, GREY_C)
        c = mixc(np.clip(crack(v) * 1.1, 0, 1), c, (.050, .036, .026, 1))
        return mixc(soft(.07 - v[:, 2] + .04 * noise(v * 6), 0, .07) * .75, c, GREY_A)
    sculpt(body, (-1.36, -.48, -.05), (1.25, .46, .56), 'silver', col, 620, .0095)
    for i in range(9):  # weed that hangs on its roots
        p, w = V(-1.08 + rnd(.10), rnd(.16), .22 + rnd(.06)), ring(2.2 + i * .55)
        blade(p, w + V(0, 0, .15), .34 + rnd(.08), .055, sword, KELP if i % 3 else OLD, kind='slick', droop=1.0, wave=.4, waves=3, tone=rnd(.3), n=22, m=7, lows=(4, 2), both=True)


ribbon = lambda t: (.35 + .65 * soft(t, 0, .2)) * (1 - .75 * soft(t, .78, 1.0))


def bed_ribbon(p, a, L, wide, cols, seed, lift=.03):
    """A strap of kelp lying on the sand, waved at its rim, with bladders along its middle."""
    n, m = 40, 9
    s = np.linspace(0, 1, n)
    turn = a + 1.5 * np.sin(s * 4.2 + seed) * s
    way = np.stack([np.cos(turn), np.sin(turn), 0 * s], 1)
    line = V(*p) + np.concatenate([[V(0, 0, 0)], np.cumsum((way[1:] + way[:-1]) / 2 * L / (n - 1), axis=0)])
    line[:, 2] += lift * (1 + .8 * np.sin(s * 9 + seed * 2)) * (1 - s * .6)
    side = np.stack([-way[:, 1], way[:, 0], 0 * s], 1)

    def sheet(rows, m):
        t, w = np.repeat(rows, m), np.tile(np.linspace(-1, 1, m), len(rows))
        at_ = lambda A: np.stack([np.interp(t, s, A[:, k]) for k in range(3)], 1)
        half = wide / 2 * ribbon(t)
        v = at_(line) + at_(side) * (w * half)[:, None]
        v[:, 2] += .018 * np.abs(w) ** 2 * (1.2 + np.sin(t * 34 + (w > 0) * 2 + seed)) + .003
        return v, t, w
    v, t, w = sheet(s, m)
    f = grid(n, m)
    f = f if normals(v, f)[:, 2].mean() > 0 else [q[::-1] for q in f]
    col = mixc(soft(np.abs(w) * .7 + .4 * noise(v * 14), 0, 1), cols[0], cols[1])
    col = mixc(np.exp(-(w / .16) ** 2) * .6, col, cols[2])
    put('slick', v, f, v, col)
    v, _, _ = sheet(np.linspace(0, 1, 7), 3)
    f = grid(7, 3)
    low(v, f if normals(v, f)[:, 2].mean() > 0 else [q[::-1] for q in f], True)


def kelp():
    """A tangle the tide has left: brown and olive straps over one another, a stalk with its holdfast."""
    for i in range(17):
        r = .05 + .22 * ((i * .618) % 1)
        bed_ribbon(ring(i * GOLD) * r + V(0, 0, .010 + .006 * (17 - i)), i * GOLD + rnd(.6), .52 + .40 * ((i * .37) % 1), .075 + .04 * ((i * .73) % 1), KELP if i % 4 else OLD, i * 1.7, .018 + .022 * ((i * .29) % 1))
    t = np.linspace(0, 1, 12)
    line = np.stack([V(-.42 + .85 * s, .10 * math.sin(s * 5), .075 + .035 * math.sin(s * 8)) for s in t])
    sweep(line, np.linspace(.026, .014, 12), 'slick', sides=5, dense=10, par=(.20, .125, .040, 1), low_every=3)
    for i in range(10):
        p = line[1 + i] + ring(i * GOLD) * .055 + V(0, 0, .02)
        sculpt(lambda q, p=p, i=i: ell(q, p, (.030, .024 + .004 * (i % 3), .024)), p - .04, p + .04, 'slick', (.25, .185, .060, 1), 14, .006)
    for k in range(6):
        w = ring(math.pi + (k - 2.5) * .5)
        sweep(np.stack([line[0], line[0] + w * .07 + V(0, 0, .012), line[0] + w * .15 + V(0, 0, -.05)]), (.014, .010, .005), 'slick', sides=3, dense=6, par=(.15, .095, .040, 1))


def crab():
    """A shore crab, a unit across here: a broad ridged shell, two claws raised, eight jointed legs."""
    top, dark_, pale = (.46, .130, .035, 1), (.19, .045, .018, 1), (.72, .47, .24, 1)

    def shell(q):
        o = q - V(0, 0, .20)
        d = ell(o, (0, 0, 0), (.30, .215, .105))
        teeth = .022 * np.maximum(0, np.sin(np.arctan2(o[:, 1], o[:, 0]) * 14)) * soft(o[:, 1], .02, .12) * soft(np.abs(o[:, 0]), .10, .2) * soft(.05 - np.abs(o[:, 2]), 0, .04)
        groove = .010 * np.exp(-((np.abs(o[:, 0]) - .10 - .30 * np.abs(o[:, 1])) / .012) ** 2) * (o[:, 2] > 0)
        return d - teeth + groove - .005 * np.maximum(0, noise(q * 32)) - .002 * noise(q * 80)
    sculpt(shell, (-.40, -.32, .05), (.40, .32, .36), 'chitin', lambda v: mixc(soft(.16 - v[:, 2], 0, .05), mixc(soft(noise(v * 16) + .5 * noise(v * 50), -.4, .5), dark_, top), pale), 150, .0085)
    for s in (-1, 1):
        for x in (.065,):  # eyes on stalks
            p = V(s * x, .20, .245)
            sweep(np.stack([p, p + V(s * .012, .035, .055)]), (.014, .011), 'chitin', sides=4, dense=8, par=top)
            e = p + V(s * .012, .038, .072)
            sculpt(lambda q, e=e: ell(q, e, (.021, .021, .024)), e - .035, e + .035, 'berry', (.010, .009, .010, 1), 16, .005)
        a, b, c = V(s * .20, .14, .19), V(s * .40, .22, .22), V(s * .34, .40, .26)  # claw arm
        for p0, p1, r0, r1 in ((a, b, .045, .050), (b, c, .050, .045)):
            sculpt(lambda q, p0=p0, p1=p1, r0=r0, r1=r1: pill(q, p0, p1, r0, r1) - .003 * noise(q * 60), np.minimum(p0, p1) - .08, np.maximum(p0, p1) + .08, 'chitin', lambda v: mixc(soft(noise(v * 30), -.4, .4), dark_, top), 30, .008)
        w, up = unit(V(-s * .55, .75, .10)), V(0, 0, 1)
        side = np.cross(w, up)
        h = c + w * .09

        def claw(q, h=h, w=w, side=side, s=s, c=c):
            palm = ell((q - h) @ np.stack([w, side, up], 1), (0, 0, 0), (.115, .075, .058))
            f0 = blend(pill(q, h + w * .07 + side * s * .035, h + w * .17 + side * s * .055, .034, .024), pill(q, h + w * .17 + side * s * .055, h + w * .245 + side * s * .020, .024, .008), k=.02)
            f1 = blend(pill(q, h + w * .07 - side * s * .035, h + w * .16 - side * s * .050, .030, .020), pill(q, h + w * .16 - side * s * .050, h + w * .235 - side * s * .012, .020, .007), k=.02)
            return blend(palm, f0, f1, k=.022) - .003 * noise(q * 50)
        sculpt(claw, h - .32, h + .32, 'chitin', lambda v, h=h, w=w: mixc(soft((v - h) @ w, .13, .22), mixc(soft(noise(v * 24), -.4, .5), top, (.60, .22, .07, 1)), (.10, .040, .025, 1)), 110, .0085)
        for k in range(4):
            y, a_ = .10 - .085 * k, (.30, .02, -.28, -.62)[k]
            d = V(s * math.cos(a_), math.sin(a_), 0)
            p = [V(s * .22, y, .17), V(s * .22, y, .17) + d * .17 + V(0, 0, .10), V(s * .22, y, .17) + d * .33 + V(0, 0, -.02), V(s * .22, y, .17) + d * .42 + V(0, 0, -.165)]
            sweep(np.stack([p[0], p[1] * .5 + p[0] * .5 + V(0, 0, .02), p[1], (p[1] + p[2]) / 2, p[2], p[3]]), (.024, .029, .024, .024, .018, .004), 'chitin', sides=4, dense=9, par=(.40, .115, .035, 1), rough=.002)


def tide_rocks():
    """Three rocks the sea has worn, black and wet at the foot, mussels in their cracks, barnacles in a pale belt, green weed on top of the low one."""
    rocks = [(V(-.18, .05, .10), (.52, .40, .48), .4), (V(.50, -.20, .04), (.36, .30, .27), 2.1), (V(.20, .46, .02), (.30, .26, .20), 4.0)]

    def body(q):
        d = []
        for c, r, k in rocks:
            o = q - c
            a = .5 * k
            o = np.stack([o[:, 0] * math.cos(a) - o[:, 1] * math.sin(a), o[:, 0] * math.sin(a) + o[:, 1] * math.cos(a), o[:, 2]], 1)
            s = ell(o, (0, 0, 0), r)
            for j in range(9):  # broken faces
                w = unit(V(math.cos(j * GOLD + k), math.sin(j * GOLD + k), .25 + .6 * ((j * .37) % 1)))
                e = np.linalg.norm(w * V(*r)) * (.80 + .10 * math.sin(j * 5 + k))
                s = np.maximum(s, o @ w - e)
            d.append(s + .030 * np.abs(noise(o * 5 + k)) + .010 * noise(o * 17) + .004 * noise(o * 50))
        return np.minimum(np.minimum(d[0], d[1]), d[2])

    def col(v):
        c = mixc(soft(noise(v * 5) + .5 * noise(v * 22), -.5, .6), (.062, .058, .055, 1), (.215, .200, .180, 1))
        belt = np.exp(-((v[:, 2] - .20 - .05 * noise(v * 4)) / .07) ** 2) * soft(noise(v * 60), .05, .30)
        c = mixc(belt * .75, c, (.55, .51, .44, 1))
        return mixc(soft(.13 - v[:, 2] + .04 * noise(v * 6), 0, .06) * .8, c, (.022, .024, .018, 1))
    sculpt(body, (-.80, -.62, -.05), (.95, .84, .64), 'rock', col, 620, .0115)
    grown = lambda q: .55 * soft(.34 - q[:, 2], 0, .16) + .75 * noise(q * 3.4 + 5) + .12 - 1.2 * soft(.08 - q[:, 2], 0, .05)

    def weed(q):
        c = grown(q)
        return body(q) - .030 * (soft(c, .40, .75) - .35) * (1 + .5 * noise(q * V(30, 30, 9))) - .008 * noise(q * 45)
    sculpt(weed, (-.80, -.62, .02), (.95, .84, .50), 'slick', lambda v: mixc(soft(noise(v * 14), -.5, .5), (.045, .070, .012, 1), (.130, .165, .032, 1)), 320, .0125)
    pick, k = 0, 0
    while pick < 34 and k < 900:  # mussels, only where the rock is low
        k += 1
        a = k * GOLD
        c, r, _ = rocks[k % 3]
        q0 = c + ring(a) * V(r[0], r[1], 0) * 1.25 + V(0, 0, .05 + .16 * ((k * .618) % 1))
        w = unit(c + V(0, 0, .02) - q0)
        for _ in range(26):
            e = float(body(q0[None])[0])
            if e < .004:
                break
            q0 = q0 + w * e * .8
        else:
            continue
        pick += 1
        u = unit(V(rnd(1), rnd(1), 1.2))
        n = -w
        F = np.stack([u, unit(np.cross(n, u)), n], 1)
        sculpt(lambda q, q0=q0, F=F: ell((q - q0 - F[:, 2] * .012) @ F, (0, 0, 0), (.052, .026, .021)) + .0015 * np.sin(((q - q0) @ F[:, 0]) * 380), q0 - .075, q0 + .075, 'shiny', lambda v, q0=q0, F=F: mixc(soft((v - q0) @ F[:, 0], -.03, .045), (.020, .024, .046, 1), (.090, .095, .130, 1)), 9, .007)


def cattails():
    """Cattails as they stand in a pond: sword leaves and seven brown heads of different height, no roots to see."""
    for i in range(24):
        a = i * GOLD
        r = .05 + .30 * ((i * .618) % 1) ** .7
        lean = .06 + .20 * ((i * .37) % 1)
        blade(ring(a) * r, ring(a + rnd(.7)) * lean + V(0, 0, 1), 1.35 + .55 * ((i * .73) % 1), .056, sword, REED if i % 6 else ((.17, .125, .05, 1), (.30, .21, .085, 1), (.38, .29, .13, 1)), droop=.05 + .16 * ((i * .29) % 1), fold=.35, vein=(1, 0, .02), tone=rnd(.3), n=44, m=7, lows=(5, 2), turn=rnd(.8), tip=.14 if i % 4 == 0 else 0, both=True)
    for i in range(7):
        e, h, lean = ring(i * GOLD + .9), 1.95 - .13 * i + rnd(.05), .03 + .10 * ((i * .618) % 1)
        p0 = e * (.04 + .035 * i)
        t = np.linspace(0, 1, 9)[:, None]
        line = p0 + (e * lean * h + V(0, 0, h)) * t + e * (.05 * t ** 2)
        sweep(line, np.linspace(.015, .008, 9), 'cane', sides=3, dense=8, low_every=4, par=(.165, .165, .055, 1), rough=.001)
        d = unit(line[-1] - line[-2])
        c0, c1 = line[-1] - d * .37, line[-1] - d * .13
        sculpt(lambda q, c0=c0, c1=c1: pill(q, c0, c1, .042, .039) + .0022 * noise(q * 85) - .0015, np.minimum(c0, c1) - .07, np.maximum(c0, c1) + .07, 'plush', lambda v: mixc(soft(noise(v * 26), -.3, .5), (.105, .042, .016, 1), (.185, .078, .028, 1)), 40, .007)
        sweep(np.stack([line[-1] - d * .08, line[-1] + d * .02]), (.012, .004), 'plush', sides=3, dense=8, par=(.46, .34, .13, 1))


STRAND = ['driftwood', 'kelp', 'crab', 'tide_rocks', 'cattails']
home.OTHER.update({n: globals()[n] for n in STRAND})
_t = small._t
PAINT = {**forage.PAINT, 'silver': _t(rough=.86, mottle=.40, grain=(18, 80, 80), bump=.003, dark='#1d1610', rub=.35, soil=.65), 'slick': _t(rough=.34, mottle=.45, grain=(24, 24, 24), bump=.0014, dark='#0b0904', rub=.10, soil=.5),
         'chitin': _t(rough=.32, mottle=.35, grain=(60, 60, 60), bump=.0012, dark='#200a05', rub=.25, soil=.55), 'shiny': _t(rough=.22, mottle=.25, bump=.0006, dark='#05060a', rub=.30, soil=.4)}
THINGS = {'strand': {'make': lambda: lay(STRAND), 'poses': poses(STRAND), 'seed': 151, **{**wild._all, 'paint': PAINT, 'tile': 2048, 'half': True}}}
