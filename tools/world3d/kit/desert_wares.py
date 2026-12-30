"""What a trade of the desert puts out before its wall (S5-34): each is two cells wide, stands on the ground with its back to the wall, and shows from
far what is made or sold there. desert_kit.py builds them with the rest; the axes and the ways of making are its own.
Goods that exist already (barrels, crates, sacks, logs) are not made again: data/world3d/desert_shapes.json puts those out as they are."""
import math
import numpy as np
import adobe_house as A
from adobe_house import CLAY, CREAM, EARTH, FACE, INDIGO, OCHRE, RUST, SAND, SPAN, clay, cloth, hsh, mix, pole, wood
from desert_kit import BRASS, WHITE, box, lathe, surface
from setkit.core import M

B = FACE + .05  # the back of what stands at the wall
SAGE, WINE = np.array((.30, .36, .20)), np.array((.33, .07, .09))
YARNS = (RUST, OCHRE, INDIGO * 1.15, WINE, SAGE, CREAM)


def drape(x0, x1, y, z, long, c, dice, back=.30, border=None):
    """A cloth hung over a rail at height y: its folds, a border at its foot, its back end shorter."""
    n, m = 6, 4
    for side, l in ((1, long), (-1, long * back)):
        f = lambda x, t: z + side * (.026 + .050 * t + .022 * t * np.sin(x * 23 + dice * 2.1))
        q = [(x0 + (x1 - x0) * i / n, j / m) for j in range(m + 1) for i in range(n + 1)]
        P = np.array([(x, y + .012 - l * t - .018 * math.sin(x * 9 + dice) * t, float(f(x, t)) if t else z) for x, t in q])
        tone = np.array([np.asarray(c) * (.86 + .20 * math.sin(x * 23 + dice * 2.1 + .8) * min(1, t * 2) + .16 * (t == 0)) for x, t in q])
        faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
        k = np.tile((0, .15, side), (len(P), 1)).astype(float)
        k[:, 0] = -.35 * side * np.cos(P[:, 0] * 23 + dice * 2.1)
        cloth(P, faces, tone, k)
        if border is not None and side == 1:
            for t0, t1, g in ((.80, .84, border), (.88, .97, border)):
                P = np.array([(x0 + (x1 - x0) * i / n, y + .012 - l * t - .018 * math.sin((x0 + (x1 - x0) * i / n) * 9 + dice) * t, float(f(x0 + (x1 - x0) * i / n, t)) + .012) for t in (t0, t1) for i in range(n + 1)])
                cloth(P, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], np.tile(np.asarray(g) * .95, (len(P), 1)), np.tile((0, 0, 1.0), (len(P), 1)))


def frame(w, h, z, dice, feet=.24):
    """Two pairs of crossed poles with a rail on them."""
    for s in (-1, 1):
        pole((s * w, 0, z - feet), (s * w + .02, h + .07, z + .03), .024, dice + s), pole((s * w + .02 * s, 0, z + feet), (s * w, h + .07, z - .03), .024, dice + 3 + s)
    pole((-w - .12, h, z), (w + .12, h + .01, z), .024, dice + 7)


def bolt(x, y, z, r, long, c, dice, turn=0.0):
    """A roll of cloth lying with its end to the street."""
    n = 9
    dx, dz = math.sin(turn), math.cos(turn)
    ring = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n + 1)]
    P = np.array([(x + dx * s + dz * a * r, y + r + b * r, z + dz * s - dx * a * r) for s in (-long / 2, long / 2) for a, b in ring])
    N = np.array([(dz * a, b, -dx * a) for _ in (0, 1) for a, b in ring])
    cloth(P, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], np.array([np.asarray(c) * (.72 + .36 * (N[i][1] + 1) / 2) for i in range(len(P))]), N)
    for k, (q, g) in enumerate(((1.0, .80), (.72, 1.12), (.46, .72), (.24, 1.1))):  # its end, wound
        E = np.array([(x + dx * (long / 2 + .003 * k) + dz * a * r * q, y + r + b * r * q, z + dz * (long / 2 + .003 * k) - dx * a * r * q) for a, b in ring[:-1]])
        cloth(E, [tuple(range(n))], np.tile(np.asarray(c) * g, (n, 1)), np.tile((dx, 0, dz), (n, 1)))


def basket(x, z, r, h, y=0.0, dice=1, f=1.0):
    reed = np.array((.86, .66, .40)) * f
    lathe([(r * .74, 0), (r * .90, h * .35), (r, h * .86), (r * 1.06, h * .92), (r * 1.05, h), (r * .92, h * 1.0), (r * .90, h * .7)], x, z, 11, M.straw.tinted(1, 1, 1), [reed * k for k in (.55, .85, .95, 1.25, 1.35, .8, .35)], y, dice, scale=.35, wobble=.03)


def heap(x, z, r, h, c, y, dice, n=11):
    """Something ground or grained, poured to a cone."""
    lathe([(r, 0), (r * .66, h * .42), (r * .30, h * .80), (.0, h)], x, z, n, clay((1, 1, 1), .5), [np.asarray(c) * k for k in (.72, .95, 1.10, 1.22)], y, dice, scale=.5, wobble=.10)


def cloths():
    """Tailor and weaver: three lengths of dyed cloth over a rail, rolls of it on a low bench before them."""
    z = B + .26
    frame(.86, 1.36, z, 3)
    for i, (c, b, l) in enumerate(((RUST, CREAM, .98), (INDIGO * 1.25, OCHRE, 1.10), (OCHRE, WINE, .90))):
        drape(-.78 + .53 * i, -.29 + .53 * i, 1.36, z, l, c, i + 1, border=b)
    y, z = .20, B + .74
    box(-.70, .70, y - .05, y, z - .20, z + .20, wood('beam', 1.2), 1.0, sides='xXYZ')
    for s in (-.58, .58):
        box(s - .05, s + .05, 0, y - .05, z - .16, z + .16, wood('beam', .9), 1.0, sides='xXZ')
    for i, c in enumerate((INDIGO * 1.2, CREAM, RUST, SAGE, OCHRE)):
        bolt(-.50 + .235 * i, y, z, .105, .46, c, i, .10 * (hsh(i, 3) - .5))
    for i, c in enumerate((WINE, OCHRE)):
        bolt(-.30 + .40 * i, y + .185, z, .10, .44, c, 7 + i, .2 * (hsh(i, 5) - .5))


def vats():
    """The dyer: three vats of clay, each full of another colour, and skeins of yarn that drip on the rail behind."""
    z = B + .14
    frame(.84, 1.42, z, 23, .12)
    for i in range(9):
        c, x = YARNS[(i * 5 + 1) % 6], -.72 + .18 * i
        l = .50 + .10 * hsh(i, 4)
        for s in (-1, 1):
            P = np.array([(x - .030, 1.44, z), (x + .030, 1.44, z), (x + .062, 1.44 - l * .7, z + s * .055), (x + .036, 1.44 - l, z + s * .045), (x - .036, 1.44 - l, z + s * .045), (x - .062, 1.44 - l * .7, z + s * .055)])
            surface(P, [(0, 1, 2, 5), (5, 2, 3, 4)], P[:, [1, 0]] / .12, M.canvas.tinted(1, 1, 1), np.array([1.25, 1.25, 1.0, .72, .72, 1.0])[:, None] * np.asarray(c) * 1.25, np.tile((0, .1, s), (6, 1)))
    for i, (x, c) in enumerate(((-.60, INDIGO * np.array((.7, .9, 1.7))), (.0, RUST * np.array((1.25, .75, .7))), (.60, OCHRE * np.array((1.25, 1.1, .6))))):
        zz = B + .60 + .05 * (i == 1)
        lathe([(.20, 0), (.27, .10), (.285, .34), (.262, .42), (.292, .455), (.288, .49), (.250, .485), (.236, .40)], x, zz, 14, clay((.72, .52, .38), .55), [np.asarray(v) for v in (.55, .8, 1.0, .75, 1.2, 1.3, .9, .4)], 0, i, scale=SPAN, wobble=.02)
        lathe([(.240, .432), (.12, .436), (0, .437)], x, zz, 14, clay((1, 1, 1), .35), [np.asarray(c) * k for k in (.65, .95, 1.1)], 0, i, scale=.5)
        lathe([(.258, .300), (.292, .335), (.294, .36), (.268, .415)], x, zz + .004, 14, clay((1, 1, 1), .5), [np.asarray(c) * .75] * 4, 0, i, scale=.5)  # (what ran over its side)
    pole((.18, .40, B + .66), (-.10, 1.02, B + .84), .017, 4)


def pottery():
    """The potter: two worn steps of clay with bowls, jugs and jars on them, the largest on the ground."""
    for y, z1, w in ((.62, B + .30, .82), (.32, B + .60, .84)):
        x = np.array((-w, -w * .33, w * .33, w))
        top = np.array([(a, y - .008 * (i % 2), z) for z in (B - .02, z1 - .02) for i, a in enumerate(x)])
        surface(top, [(i, i + 1, 5 + i, 4 + i) for i in range(3)], top[:, [0, 2]] / SPAN, clay(), np.tile(WHITE * 1.02, (8, 1)) * SAND, np.tile((0, 1.0, 0), (8, 1)))
        for h0, h1, d0, d1, t0, t1 in ((y - .03, y, .02, 0, 1.0, 1.1), (0, y - .03, .04, .02, .62, 1.0)):
            q = np.array([(a, h, z1 + d - .02) for h, d in ((h0, d0), (h1, d1)) for a in x])
            surface(q, [(i, i + 1, 5 + i, 4 + i) for i in range(3)], q[:, :2] / SPAN, clay(), np.r_[np.tile(mix(np.ones(3), EARTH, .6 * (h0 == 0)) * t0, (4, 1)), np.full((4, 3), t1)], np.tile((0, .2, 1.0), (8, 1)))
        for s in (-1, 1):
            q = np.array([(s * w, h, z) for h in (0, y) for z in (B - .02, z1 + (.02 if h == 0 else -.02))])
            surface(q, [(0, 1, 3, 2)], q[:, [2, 1]] / SPAN, clay(), np.array([.6, .6, .95, .95])[:, None] * np.ones(3), np.tile((s, 0, 0.0), (4, 1)))
    red, pale, dark = (.62, .30, .17), (.76, .60, .42), (.42, .21, .13)
    for i, (x, h, r, t) in enumerate(((-.66, .40, .13, red), (-.36, .30, .115, pale), (-.05, .44, .125, dark), (.28, .32, .12, red), (.60, .42, .13, pale))):
        A.jar(x, B + .13, h, r, i + 1.3, .62, t)
    bowl = [(.05, 0), (.06, .02), (.12, .075), (.128, .09), (.112, .085), (.05, .035), (0, .03)]
    for i, (x, t, k) in enumerate(((-.70, pale, 3), (-.42, red, 2), (-.15, (.25, .42, .48), 3), (.12, red, 1), (.38, pale, 2), (.66, (.25, .42, .48), 3))):
        for j in range(k):
            lathe(bowl, x + .012 * (hsh(i, j) - .5), B + .44, 10, clay(t, .5), (.7, .8, 1.0, 1.35, 1.0, .7, .6), .32 + .042 * j, i + j, scale=.6)
    A.jar(-.52, B + .82, .58, .20, 2.2, 0, red), A.jar(.02, B + .80, .42, .165, .7, 0, dark), A.jar(.54, B + .82, .52, .19, 4.1, 0, pale)


def spices():
    """The shops: baskets full to the brim on a slanting bench, red, yellow, brown and green, and more of them on the ground."""
    y0, y1, z0, z1 = .66, .40, B + .02, B + .58
    line = lambda z: y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    box(-.88, .88, y1 - .10, y1 - .02, z1 - .02, z1 + .02, wood('beam', 1.1), 1.0, sides='xXYyZ')
    for i in range(4):
        a, b = z0 + (z1 - z0) * i / 4 + .005, z0 + (z1 - z0) * (i + 1) / 4 - .005
        P = np.array([(-.86, line(b) - .03, b), (.86, line(b) - .03, b), (.86, line(a) - .03, a), (-.86, line(a) - .03, a)])
        surface(P, [(0, 1, 2, 3)], P[:, [0, 2]] / 1.6 + i * .31, wood('beam', 1.35), np.full((4, 3), .95 + .2 * hsh(i, 9)), np.tile((0, .9, .4), (4, 1)))
    for x in (-.80, .80):
        box(x - .035, x + .035, 0, y1 - .02, z1 - .05, z1 + .01, wood('beam', .95), 1.0, sides='xXZ'), box(x - .035, x + .035, 0, y0 - .04, z0, z0 + .06, wood('beam', .8), 1.0, sides='xXZ')
    hues = ((.70, .13, .045), (.90, .56, .07), (.30, .145, .065), (.42, .44, .15), (.88, .74, .46), (.55, .075, .05), (.80, .40, .09), (.20, .10, .06))
    for r, (z, n) in enumerate(((B + .16, 4), (B + .43, 4))):
        for i in range(n):
            x = -.63 + .42 * i
            y = line(z) - .05
            basket(x, z, .175, .15, y, i + r * 3.1, .9 + .25 * hsh(i, r))
            heap(x, z, .160, .15, hues[(i * 3 + r * 5) % 8], y + .13, i + r * 2.3)
    for i, (x, r) in enumerate(((-.52, .24), (.04, .21), (.55, .24))):
        basket(x, B + .84, r, .30, 0, i * 2.7, 1.05)
        heap(x, B + .84, r * .90, .17, ((.86, .64, .30), (.62, .10, .06), (.45, .27, .13))[i], .27, i * 1.9, 13)


def bread():
    """The baker: round flat loaves on a board and stacked in baskets."""
    crust = lambda i: np.array((.80, .50, .24)) * (.85 + .4 * hsh(i, 17))

    def loaf(x, z, y, r, i):
        lathe([(r, .012), (r * .90, .046), (r * .42, .057), (0, .048)], x, z, 8, clay((1, 1, 1), .5), [crust(i) * k for k in (.62, 1.1, 1.25, 1.0)], y, i, scale=.4, wobble=.06)
    y, z = .62, B + .30
    box(-.88, .88, y - .05, y, z - .27, z + .27, wood('end', 1.1), 1.0, sides='xXYZ')
    for x in (-.74, .74):
        box(x - .04, x + .04, 0, y - .05, z + .14, z + .22, wood('beam', 1.0), 1.0, sides='xXZ'), box(x - .04, x + .04, 0, y - .05, z - .22, z - .14, wood('beam', .8), 1.0, sides='xXZ')
    drape(-.62, .62, y + .012, z + .265, .20, CREAM, 5, back=.05, border=RUST)
    for i in range(5):
        for j in range(2):
            for k in range(1 + int(hsh(i, j, 8) * 3.2)):
                loaf(-.66 + .33 * i + .02 * (hsh(i, j, k) - .5), z - .13 + .27 * j, y + .052 * k, .135, i * 7 + j * 3 + k)
    for i, (x, r) in enumerate(((-.50, .25), (.16, .22), (.66, .20))):
        basket(x, B + .82, r, .30, 0, i * 2.7)
        for k in range(5):
            a = math.tau * k / 5 + i
            loaf(x + r * .42 * math.cos(a) * (k < 4), B + .82 + r * .42 * math.sin(a) * (k < 4), .22 + .035 * k, .115, 50 + i * 7 + k)


def brass():
    """The jeweler: ewers, bowls and trays of beaten brass on a cloth over a low stand."""
    y, z = .52, B + .30
    drape(-.84, .84, y + .02, z + .26, .46, WINE * 1.1, 3, back=.02, border=OCHRE)
    P = np.array([(-.84, y + .016, z - .28), (.84, y + .016, z - .28), (.84, y + .03, z + .26), (-.84, y + .03, z + .26)])
    cloth(P, [(0, 1, 2, 3)], np.tile(WINE * 1.15, (4, 1)), np.tile((0, 1.0, .1), (4, 1)))
    box(-.80, .80, 0, y, z - .27, z + .22, wood('beam', .9), 1.0, sides='xXZ')
    for i, (x, r) in enumerate(((-.58, .23), (.0, .27), (.58, .23))):  # trays that lean at the wall
        n = 16
        q = [np.array((math.cos(math.tau * k / n), math.sin(math.tau * k / n))) for k in range(n)]
        at = lambda v, u, d: (x + v[0] * u, y + .04 + r + v[1] * u * .97, B + .10 - (v[1] * u) * .20 + d)
        for u0, u1, d0, d1, k0, k1 in ((r, r * .86, .0, -.02, 1.35, .85), (r * .86, r * .55, -.02, -.02, .95, 1.10), (r * .55, r * .48, -.02, -.008, .70, 1.3), (r * .48, .001, -.008, -.012, 1.15, .95)):
            P = np.array([at(v, u, d) for u, d in ((u0, d0), (u1, d1)) for v in q])
            surface(P, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], P[:, :2] / .4, BRASS(1.1), np.repeat([k0, k1], n)[:, None] * np.ones(3), np.array([(v[0] * .25 * (1 if k0 > k1 else -1), .25 + .2 * v[1], 1.0) for _ in (0, 1) for v in q]))
    ewer = [(.052, 0), (.040, .02), (.030, .045), (.085, .11), (.098, .16), (.070, .215), (.030, .26), (.026, .31), (.045, .345), (.038, .35), (.012, .38), (0, .41)]
    bowl = [(.05, 0), (.06, .02), (.12, .075), (.128, .09), (.112, .085), (.05, .035), (0, .03)]
    for i, (x, f) in enumerate(((-.62, 1.0), (-.24, .8), (.30, 1.05), (.68, .85))):
        lathe([(a * f, b * f) for a, b in ewer], x, z + .06, 12, BRASS(1.0 + .2 * (i % 2)), (.6, .9, .8, .95, 1.15, 1.2, .9, 1.0, 1.3, 1.1, 1.0, 1.2), y + .024, i, scale=.4)
        pole((x + .030 * f, y + .32 * f, z + .06), (x + .125 * f, y + .24 * f, z + .06), .008, i, 1.6, 4), pole((x + .125 * f, y + .24 * f, z + .06), (x + .080 * f, y + .13 * f, z + .06), .008, i, 1.6, 4)
    for i, x in enumerate((-.42, .04, .50)):
        lathe([(a * 1.05, b) for a, b in bowl], x, z + .15, 12, BRASS(1.15), (.7, .8, 1.0, 1.35, 1.0, .7, .6), y + .026, i, scale=.4)
        for k in range(5):  # stones and beads in it
            a = k * 2.4 + i
            lathe([(.022, 0), (.030, .02), (0, .045)], x + .05 * math.cos(a), z + .15 + .05 * math.sin(a), 5, clay((1, 1, 1), .25), [np.array(((.75, .06, .05), (.06, .30, .42), (.10, .38, .16))[(k + i) % 3]) * v for v in (.8, 1.1, 1.5)], y + .065, k)


def flasks():
    """The alchemist: a case of shelves with bottles of many colours, herbs that dry over it, a mortar before it."""
    w, z0, z1 = .80, B, B + .30
    for x in (-w, w):
        box(x - .025, x + .025, 0, 1.42, z0, z1, wood('beam', 1.0), 1.0, sides='xXYZ')
    ys = (.10, .52, .94, 1.38)
    for y in ys:
        box(-w, w, y - .03, y, z0, z1 - .005, wood('beam', 1.2), 1.0, sides='YyZ', dice=y)
    P = np.array([(-w, .06, z0 + .01), (w, .06, z0 + .01), (w, 1.36, z0 + .01), (-w, 1.36, z0 + .01)])
    surface(P, [(0, 1, 2, 3)], P[:, :2] / 1.6, wood('beam', .55), np.full((4, 3), .7), np.tile((0, 0, 1.0), (4, 1)))
    hues = ((.05, .30, .40), (.45, .06, .05), (.62, .36, .04), (.08, .30, .11), (.24, .07, .32), (.55, .50, .36))
    for r, y in enumerate(ys[:3]):
        x, i = -w + .11, 0
        while x < w - .08:
            d = hsh(i, r, 41)
            c, f = np.array(hues[int(hsh(i, r, 42) * 5.99)]), .8 + .45 * hsh(i, r, 43)
            prof = ([(.045, 0), (.060, .02), (.062, .13), (.022, .175), (.020, .22), (.028, .225), (0, .23)] if d < .45 else [(.030, 0), (.075, .04), (.078, .085), (.026, .14), (.020, .21), (.030, .215), (0, .22)] if d < .8 else [(.055, 0), (.068, .03), (.066, .14), (.050, .16), (.056, .165), (.052, .20), (0, .205)])
            lathe([(a * f, b * f * 1.15) for a, b in prof], x, z0 + .17 + .03 * d, 8, clay((1, 1, 1), .12), [c * k for k in (.55, .8, 1.15, 1.5, 1.1)] + [np.array((.42, .30, .18)) * k for k in (1.0, 1.2)], y, i, scale=.5)
            x += .145 + .05 * hsh(i, r, 44)
            i += 1
    for i in range(7):  # bunches of herbs from the top shelf
        x = -.66 + .22 * i
        lathe([(.012, 0), (.040, -.10), (.062, -.20), (.020, -.27)][::-1], x, z1 + .02, 6, clay((1, 1, 1), .8), [np.asarray(c) * (.8 + .5 * hsh(i, 5)) for c in ((.20, .24, .08), (.34, .36, .15), (.24, .26, .10), (.45, .36, .2))], 1.36, i, scale=.3, wobble=.35)
    lathe([(.11, 0), (.09, .05), (.13, .12), (.155, .22), (.150, .235), (.125, .23), (.10, .12), (0, .10)], -.30, B + .62, 12, clay((.6, .58, .55), .5), (.6, .7, .9, 1.1, 1.25, .8, .5, .4), 0, 1, scale=.5)
    pole((-.30, .12, B + .62), (-.20, .40, B + .70), .022, 3)
    A.jar(.26, B + .60, .46, .165, 1.7, 0, (.25, .42, .48)), A.jar(.60, B + .58, .34, .13, .4)


def hides():
    """The tanner: two hides laced into frames of poles that lean at the wall, more in a pile."""
    for i, (x, w, h, c) in enumerate(((-.46, .37, 1.42, (.50, .29, .145)), (.44, .36, 1.34, (.74, .58, .38)))):
        at = lambda a, y, d=0.0: (x + a, y, B + .42 - y * .25 + d)
        for s in (-1, 1):
            pole(at(s * w, 0), at(s * w * .97, h + .08), .026, i * 5 + s)
        for y in (.16, h):
            pole(at(-w - .09, y, .02), at(w + .09, y, .02), .024, i * 7 + y)
        o = [(-.16, .30), (0, .25), (.16, .30), (.27, .24), (.24, .46), (.20, .62), (.23, .86), (.29, 1.05), (.15, 1.02), (.07, 1.16), (0, 1.20), (-.08, 1.15), (-.16, 1.03), (-.28, 1.07), (-.23, .86), (-.19, .62), (-.25, .44), (-.27, .25)]
        o = [(a * 1.05, b * h / 1.42 + .02) for a, b in o]
        P = np.array([at(0, .70, .055)] + [at(a, b, .03) for a, b in o] + [at(a * .6, .70 + (b - .70) * .6, .052) for a, b in o])
        n, c = len(o), np.array(c)
        tone = np.array([c * 1.08] + [c * (.62 + .25 * hsh(k, i)) for k in range(n)] + [c * (.95 + .22 * hsh(k, i, 3)) for k in range(n)])
        surface(P, [(1 + k, 1 + (k + 1) % n, 1 + n + (k + 1) % n, 1 + n + k) for k in range(n)] + [(0, 1 + n + k, 1 + n + (k + 1) % n) for k in range(n)], P[:, :2] / .8, clay((1, 1, 1), .6), tone, np.tile((0, .24, .97), (len(P), 1)))
        for k in range(0, n):  # laced to the frame
            a, b = o[k]
            to = (math.copysign(w, a), b + .04 * (hsh(k, 6) - .5)) if abs(a) > .17 else (a * 1.2, h if b > .7 else .16)
            p, q = np.array(at(a, b, .03)), np.array(at(*to, .02))
            d = np.array((q - p)[[1, 0]]) * (1, -1)
            d = np.array((d[0], d[1], 0)) / max(np.hypot(*d), 1e-6) * .006
            surface(np.array([p - d, q - d, q + d, p + d]), [(0, 1, 2, 3)], np.zeros((4, 2)), M.rope.tinted(.85, .72, .5), np.full((4, 3), 1.0), np.tile((0, 0, 1.0), (4, 1)))
    for i, c in enumerate(((.44, .25, .13), (.66, .50, .32), (.36, .20, .11), (.58, .36, .19))):  # the pile
        r, y = .30 - .012 * i, .055 * i
        lathe([(r, 0), (r * 1.05, .02), (r, .05), (r * .5, .066), (0, .062)], .02, B + .78, 11, clay((1, 1, 1), .6), [np.array(c) * k for k in (.5, .85, 1.1, 1.0, 1.0)], y, i * 1.7, scale=.6, wobble=.24)


def timber():
    """The carpenter: boards and poles that lean at the wall, a stool half made on the trestle before them."""
    for i in range(7):
        x, h = -.80 + .155 * i, 1.30 + .55 * hsh(i, 3)
        w, t = .062 + .012 * hsh(i, 5), wood('end' if i % 3 else 'beam', 1.0 + .45 * hsh(i, 4))
        lean_ = .10 * (hsh(i, 6) - .5)
        f = lambda a, y, d: (x + a + lean_ * y, y, B + .34 - y * .20 + d + .015 * (i % 2))
        for P, n in (([f(-w, 0, .02), f(w, 0, .02), f(w, h, .02), f(-w, h, .02)], (0, .2, 1)), ([f(w, 0, .02), f(w, 0, -.02), f(w, h, -.02), f(w, h, .02)], (1, 0, 0)), ([f(-w, 0, -.02), f(-w, 0, .02), f(-w, h, .02), f(-w, h, -.02)], (-1, 0, 0)), ([f(-w, h, .02), f(w, h, .02), f(w, h, -.02), f(-w, h, -.02)], (0, 1, 0))):
            P = np.array(P)
            surface(P, [(0, 1, 2, 3)], np.c_[P[:, 1] + P[:, 2], P[:, 0]] / 1.6 + i * .23, t, np.array([.75, .75, 1.1, 1.1])[:, None] * np.ones(3), np.tile(np.array(n, float), (4, 1)))
    y, z = .56, B + .66
    box(-.62, .72, y - .055, y, z - .15, z + .15, wood('end', 1.15), 1.0, sides='xXYyZ')
    for x in (-.46, .56):
        for s in (-1, 1):
            pole((x + s * .13, 0, z + s * .13), (x, y - .04, z + s * .04), .028, 11 + x + s)
    lathe([(.17, 0), (.18, .02), (.175, .04), (0, .045)], -.24, z, 12, wood('end', 1.3), (.6, 1.0, 1.15, 1.1), y + .24, 2, scale=1.6)
    for k in range(3):
        a = math.tau * k / 3 + .4
        pole((-.24 + .17 * math.cos(a), y, z + .13 * math.sin(a)), (-.24 + .09 * math.cos(a), y + .25, z + .09 * math.sin(a)), .018, k, 1.2)
    box(.14, .52, y, y + .035, z - .05, z + .05, wood('beam', 1.4), 1.0, sides='xXYZ')
    for i in range(16):  # shavings
        x, zz, r = -.55 + 1.2 * hsh(i, 1, 9), B + .60 + .34 * hsh(i, 2, 9), .035 + .02 * hsh(i, 3, 9)
        a = hsh(i, 4, 9) * 6.3
        P = np.array([(x + r * math.cos(a + q) * k, u, zz + r * math.sin(a + q) * k) for q, u, k in ((0, .006, 1), (1.6, .012, 1.1), (3.0, .035, .9), (4.4, .010, 1.0))])
        surface(P, [(0, 1, 2, 3)], P[:, [0, 2]] / .5, wood('end', 1.7), np.full((4, 3), 1.15), np.tile((0, 1.0, 0), (4, 1)))


def hewn():
    """The mason: blocks of sandstone squared for a wall, a capital half cut on the banker, chips round it."""
    m = clay((.86, .66, .42), .5)  # (sandstone's picture is a wall with joints)

    def block(x, y, z, a, h, d, i, turn=0.0):
        e = .018
        c, s = math.cos(turn), math.sin(turn)
        prof = [((a, d), 0), ((a, d), h - e), ((a - e, d - e), h)]
        P, N, C = [], [], []
        for k, (u, v) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
            for (q, w), up in prof:
                for nn in ((u, 0, 0), (0, 0, v)):
                    px, pz = q * u, w * v
                    P.append((x + px * c + pz * s, y + up, z - px * s + pz * c)), N.append((nn[0] * c + nn[2] * s, .1 + .6 * (up == h), -nn[0] * s + nn[2] * c)), C.append(np.ones(3) * (.72 if up == 0 else 1.0 if up < h else 1.18) * (.92 + .16 * hsh(i, 2)))
        ix = lambda k, r, n: (k % 4) * 6 + r * 2 + n
        F = []
        for k, n in ((0, 0), (1, 1), (2, 0), (3, 1)):
            F += [(ix(k, r, n), ix(k + 1, r, n), ix(k + 1, r + 1, n), ix(k, r + 1, n)) for r in (0, 1)]
        P = np.array(P)
        surface(P, F, np.c_[P[:, 0] + P[:, 2], P[:, 1]] / 1.4 + i * .37, m, C, np.array(N))
        T = P[[ix(k, 2, 0) for k in range(4)]]
        surface(T, [(0, 1, 2, 3)], T[:, [0, 2]] / 1.4 + i * .37, m, np.full((4, 3), 1.22), np.tile((0, 1.0, 0), (4, 1)))
    k = 0
    for y, row in ((0, ((-.62, .22), (-.16, .20), (.28, .21))), (.29, ((-.42, .22), (.06, .21))), (.58, ((-.22, .20),))):
        for x, a in row:
            block(x, y, B + .24 + .02 * hsh(k, 7), a, .28, .19 + .02 * hsh(k, 8), k, .05 * (hsh(k, 9) - .5))
            k += 1
    block(.55, 0, B + .66, .20, .40, .20, 9, .5)
    cap = [(.12, 0), (.135, .02), (.12, .045), (.125, .06), (.155, .16), (.215, .24), (.225, .27), (.225, .32)]
    lathe(cap, .55, B + .66, 14, m, (.7, 1.0, .75, .8, 1.0, .95, 1.15, 1.2), .40, .3, scale=1.4)
    lathe([(.225, .32), (0, .322)], .55, B + .66, 14, m, (1.2, 1.25), .40, .3, scale=1.4)
    for i in range(12):
        a, r = hsh(i, 1, 7) * 6.3, .26 + .30 * hsh(i, 2, 7)
        q = .02 + .03 * hsh(i, 3, 7)
        lathe([(q, 0), (q * .8, q * .7), (0, q * .9)], .30 + r * math.cos(a) * 1.4, B + .66 + r * math.sin(a) * .7, 4, m, (.7, 1.1, 1.25), 0, i, scale=1.4, wobble=.4)
    pole((.42, .42 + .32, B + .64), (.66, .44 + .33, B + .60), .014, 5)
    box(.63, .71, .725, .785, B + .555, B + .645, M.iron.tinted(.35, .33, .31), 1.0, .5)


def fish():
    """The fishmonger: rows of split fish that dry on two rails, a basket of fresh ones on wet reed."""
    z = B + .24
    frame(.86, 1.40, z, 43, .20)
    pole((-.92, .82, z + .08), (.92, .83, z + .08), .022, 51)

    def one(x, y, z, l, side, c, flat=False, a=0.0):
        o = [(0, 0), (.16, .13), (.34, .19), (.56, .15), (.78, .05), (.90, .11), (1.0, .14), (.96, 0)]
        o = o + [(u, -v) for u, v in o[1:-1][::-1]]
        ca, sa = math.cos(a), math.sin(a)
        P = [(.45, 0)] + o
        if flat:
            q = np.array([(x + l * ((u - .5) * ca - v * sa), y + .055 * (k == 0), z + l * ((u - .5) * sa + v * ca)) for k, (u, v) in enumerate(P)])
            nn = (0, 1.0, .2)
        else:
            q = np.array([(x + l * v, y - l * u, z + side * (.028 if k == 0 else .008)) for k, (u, v) in enumerate(P)])
            nn = (0, .1, side)
        n = len(o)
        tone = np.array([np.array(c) * (1.35 if k == 0 else .55 if o[k - 1][0] > .85 else .75 + .4 * (o[k - 1][1] < 0)) for k in range(n + 1)])
        surface(q, [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)], q[:, :2] / .5, clay((1, 1, 1), .35), tone, np.tile(np.array(nn), (n + 1, 1)))
    for r, (y, zz, n) in enumerate(((1.40, z, 9), (.82, z + .08, 9))):
        for i in range(n):
            x = -.74 + .185 * i + .02 * (hsh(i, r) - .5)
            c = ((.50, .47, .42), (.62, .46, .33), (.42, .45, .47))[int(hsh(i, r, 2) * 2.99)]
            for s in (-1, 1):
                one(x, y + .015, zz + s * .012, .40 + .07 * hsh(i, r, 3), s, c)
    for i, x in enumerate((-.42, .40)):
        basket(x, B + .80, .27, .22, 0, i * 3.3)
        lathe([(.24, 0), (0, .04)], x, B + .80, 10, M.straw.tinted(1, 1, 1), (np.array((.35, .42, .16)), np.array((.45, .52, .22))), .18, i, scale=.4)
        for k in range(6):
            one(x + .05 * (hsh(k, i, 5) - .5), .205 + .018 * k, B + .80 + .20 * (k / 5 - .5), .44, 1, (.52, .60, .66), True, .5 * (hsh(k, i, 6) - .5) + math.pi * (k % 2))


def meat():
    """The butcher: hams, strings of sausage and a side of bacon on a rail under the shade, a block with its knife."""
    z = B + .22
    frame(.84, 1.44, z, 63, .18)
    ham = [(0, 0), (.055, -.0), (.085, .05), (.095, .12), (.075, .20), (.035, .27), (.022, .32), (.030, .34), (0, .35)]
    for i, (x, f) in enumerate(((-.68, 1.15), (-.20, 1.3), (.42, 1.1), (.70, 1.25))):
        c = np.array(((.50, .19, .10), (.40, .15, .08), (.56, .24, .13), (.45, .17, .09))[i])
        lathe([(a * f, b * f) for a, b in ham], x, z, 9, clay((1, 1, 1), .4), [c * k for k in (.6, .7, .95, 1.15, 1.2, 1.1)] + [CREAM * k for k in (.7, .9, 1.0)], 1.38 - .35 * f, i, scale=.5, wobble=.08)
        pole((x, 1.36, z), (x, 1.45, z), .008, i, 1.4, 4)
    for g, x0 in enumerate((-.45, .10)):  # sausages, three loops
        for l in range(3):
            n = 6
            for k in range(n):
                t0, t1 = k / n, (k + 1) / n
                p = lambda t: np.array((x0 + (.05 + .035 * l) * math.cos(math.pi * (1 - t)) + .02 * l, 1.42 - (.34 + .07 * l) * math.sin(math.pi * t), z + .03 + .025 * l))
                a, b = p(t0), p(t1)
                m = (a + b) / 2
                for q0, q1, r0, r1 in ((a, m, .008, .024), (m, b, .024, .008)):
                    d = (q1 - q0) / np.linalg.norm(q1 - q0)
                    s = np.cross(d, (0, 0, 1.0))
                    s /= np.linalg.norm(s)
                    ring = [(s * math.cos(v) + np.array((0, 0, 1.0)) * math.sin(v)) for v in np.linspace(0, math.tau, 6)]
                    P = np.array([q0 + r * r0 for r in ring] + [q1 + r * r1 for r in ring])
                    N = np.array(ring * 2)
                    surface(P, [(j, j + 1, 7 + j, 6 + j) for j in range(5)], P[:, :2] / .3, clay((1, 1, 1), .35), np.array([(.50, .155, .09)]) * (.75 + .45 * np.clip(N[:, 1:2] + N[:, 2:3] * .5, 0, 1)), N)
    lathe([(.24, 0), (.225, .10), (.23, .50), (.245, .56), (.235, .60), (0, .605)], -.10, B + .74, 13, wood('beam', 1.5), (.5, .8, 1.0, .9, 1.3, 1.35), 0, 3, scale=1.0, wobble=.06)
    lathe([(.10, 0), (.13, .03), (.11, .075), (0, .09)], -.16, B + .72, 9, clay((1, 1, 1), .4), [np.array((.52, .16, .12)) * k for k in (.6, 1.0, 1.15, 1.25)], .605, 2, scale=.5, wobble=.2)
    box(-.004, .02, .60, .74, B + .70, B + .79, M.iron.tinted(.75, .75, .78), 1.0, .5), box(-.006, .022, .74, .86, B + .73, B + .76, wood('beam', .8), 1.0)
    basket(.52, B + .72, .23, .26, 0, 4)
    heap(.52, B + .72, .205, .06, (.86, .84, .80), .22, 1.0)  # (salt)


def scrolls():
    """The scribe: a low table with an open sheet, ink and reeds, rolls in a jar and in a rack beside it."""
    y, z = .40, B + .52
    box(-.62, .30, y - .05, y, z - .24, z + .24, wood('beam', 1.25), 1.0, sides='xXYZ')
    for x in (-.54, .22):
        for s in (-1, 1):
            box(x - .03, x + .03, 0, y - .05, z + s * .18 - .03, z + s * .18 + .03, wood('beam', .95), 1.0, sides='xXZ')
    paper = np.array((.93, .84, .64))
    xs = np.linspace(-.46, .02, 7)
    P = np.array([(x, y + .008 + .03 * (abs(x + .22) / .24) ** 4, zz) for zz in (z - .15, z + .15) for x in xs])
    cloth(P, [(i, i + 1, 8 + i, 7 + i) for i in range(6)], np.tile(paper, (14, 1)), np.tile((0, 1.0, 0), (14, 1)))
    for r in range(6):  # its lines
        zz, l = z - .11 + .042 * r, .12 + .09 * hsh(r, 3)
        for a, b in ((-.40, -.40 + l), (-.18, -.18 + l * .8)):
            P = np.array([(a, y + .013, zz), (b, y + .013, zz), (b, y + .013, zz + .012), (a, y + .013, zz + .012)])
            cloth(P, [(0, 1, 2, 3)], np.tile(np.array((.12, .085, .06)) if r else RUST, (4, 1)), np.tile((0, 1.0, 0), (4, 1)))
    for x in (-.48, .04):
        bolt(x, y, z, .030, .33, paper * 1.05, 1)
    lathe([(.035, 0), (.045, .02), (.040, .055), (.022, .065), (.024, .075), (0, .06)], .16, z - .10, 9, clay((.25, .42, .48), .4), (.7, 1, 1.1, .8, 1.3, .1), y, 1, scale=.5)
    pole((.16, y + .05, z - .10), (.24, y + .27, z - .16), .006, 2, 1.8, 4), pole((.15, y + .05, z - .10), (.10, y + .25, z - .15), .006, 5, 1.8, 4)
    for i in range(3):  # a rack of rolls at the wall
        for j in range(4):
            c = paper * (.82 + .3 * hsh(i, j, 5))
            bolt(.50 + .125 * j - .0625 * (i % 2) + .03, .10 + .115 * i, B + .22, .055, .36 + .05 * hsh(i, j), c, i * 5 + j)
    for x in (.40, .98):
        box(x - .022, x + .022, 0, .52, B + .06, B + .38, wood('beam', 1.0), 1.0, sides='xXYZ')
    box(.40, .98, .06, .10, B + .06, B + .37, wood('beam', 1.0), 1.0, sides='YZ')
    A.jar(.68, B + .66, .44, .17, 1.3, 0, (.50, .27, .17))
    for i in range(6):
        a = math.tau * i / 6
        lathe([(.028, 0), (.030, .30 + .1 * hsh(i, 8)), (.012, .302 + .1 * hsh(i, 8)), (.014, .28)], .68 + .062 * math.cos(a), B + .66 + .062 * math.sin(a), 7, clay((1, 1, 1), .5), [paper * k for k in (.8, 1.1, .6, .4)], .32, i, scale=.5)
    for i, c in enumerate((RUST, INDIGO * 1.2)):  # a cushion to sit on
        lathe([(.17, 0), (.215, .035), (.20, .085), (.10, .11), (0, .10)], -.40 + .03 * i, B + .96 - .02 * i, 4, clay((1, 1, 1), .5), [np.asarray(c) * k for k in (.5, .85, 1.1, 1.0, .85)], .09 * i, .7, square=3.0, scale=.6)


WARES = {'ds_ware_cloth': cloths, 'ds_ware_vats': vats, 'ds_ware_pots': pottery, 'ds_ware_spice': spices, 'ds_ware_bread': bread, 'ds_ware_brass': brass, 'ds_ware_flasks': flasks,
         'ds_ware_hides': hides, 'ds_ware_timber': timber, 'ds_ware_stone': hewn, 'ds_ware_fish': fish, 'ds_ware_meat': meat, 'ds_ware_scrolls': scrolls}
