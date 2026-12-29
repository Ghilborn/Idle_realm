"""Furniture that many kinds of building share (the owner, 29 December 2026: "Build out more interior decoration assets that fit across multiple buildings"; "Use swinging doors and
turns" for counters). Life size, the front to -y. Two tiles: 'rooms_a' (halls, studies, parlours) and 'rooms_b' (shops, kitchens, trades)."""
import math
import numpy as np
from shapes import *
import home
from home import V, at, rot, P, lay, poses
import small
from small import sculpt, ell, pill, block, blend, cut, mixc, soft, waxen, BRASS, turned_
import wild
import hall

TAU = math.tau
GILT, DW = (.42, .225, .060, 1), (.10, .05, 0, .6)
IRON = dict(kind='iron', chips=0, split=0, tone=0)


def foot(x, y, r=.05, h=.09):
    with at((x, y, 0)):
        turned_([(r * .6, 0), (r, h * .3), (r * .95, h * .65), (r * .6, h)], 'dark', DW, 8, lo_rows=[0, 1, 3])


def candle(x, y, z, h=.16, seed=1):
    with at((x, y, z)):
        turned_([(.052, 0), (.054, .010), (.022, .022), (.016, .080), (.026, .095), (.016, .110), (.040, .135), (.042, .143), (0, .141)], 'brass', BRASS, 7, dense=.0035, shake=.0004, lo_rows=[0, 1, 2, 4, 6, 7])
        with at((0, 0, .140), np.eye(3) * .26):
            waxen(0, 0, 0, .090, h * 3.4, seed, 24)


def bottle(p, col, r=.040, h=.30, m=None, tris=8):
    """A bottle with its neck and cork; m: laid down, its neck where z points."""
    with at(p, np.eye(3) if m is None else m):
        turned_([(r * .9, 0), (r, .015), (r, h * .52), (r * .75, h * .64), (r * .36, h * .74), (r * .34, h * .92), (r * .46, h * .93), (r * .44, h * .97), (0, h * .97)], 'glaze', col, tris, dense=.004, shake=.0004, lo_rows=[0, 2, 3, 4, 5, 8])
        turned_([(r * .30, h * .96), (r * .32, h * 1.03), (0, h * 1.035)], 'cork', (.36, .22, .11, 1), 5, dense=.004, lo_rows=[0, 1, 2])


GLASS = [(.030, .085, .040, 1), (.150, .012, .020, 1), (.030, .050, .110, 1), (.160, .085, .020, 1), (.060, .020, .080, 1)]


def tome(p, q, thick, high, deep, i):
    """A book that stands: from p along q, its back to the viewer, gold bands on it."""
    col = [(.20, .020, .018, 1), (.035, .075, .045, 1), (.030, .050, .110, 1), (.16, .080, .028, 1), (.11, .030, .070, 1)][i % 5]
    c = V(*p) + V(thick / 2, 0, high / 2)
    f = lambda v: np.maximum(np.maximum(np.abs(v[:, 0] - c[0]) - thick / 2 + .0015, np.abs(v[:, 1] - c[1]) - deep / 2), np.abs(v[:, 2] - c[2]) - high / 2) - .0025 * np.cos((v[:, 0] - c[0]) / thick * 3)
    gold = lambda v: mixc(((np.abs(np.abs(v[:, 2] - c[2]) - high * .32) < .006) | (np.abs(np.abs(v[:, 2] - c[2]) - high * .26) < .003)) * (v[:, 1] < c[1]) * 1.0, col, (.42, .25, .065, 1))
    sculpt(f, c - V(thick, deep, high) * .5 - .015, c + V(thick, deep, high) * .5 + .015, 'gown', gold, 12, .005)


def sideboard():
    """A long carved cupboard with three doors on ball feet: a silver dish on its edge, a pair of candlesticks, a wine jug, a bowl of apples."""
    w, d, h = 1.86, .50, .92
    y0 = .24
    for x in (-w / 2 + .08, -.31, .31, w / 2 - .08):
        for y in (y0 - d / 2 + .06, y0 + d / 2 - .06):
            foot(x, y, .060, .10)
    P((-w / 2, y0, .125), (w / 2, y0, .125), d + .02, .055, up=(0, 0, 1), kind='dark', wear=.8)
    for s in (-1, 1):
        P((s * (w / 2 - .02), y0, .15), (s * (w / 2 - .02), y0, h - .03), d - .03, .035, up=(s, 0, 0), kind='dark')
    P((-w / 2 + .03, y0 + d / 2 - .02, .50), (w / 2 - .03, y0 + d / 2 - .02, .50), .70, .02, kind='dark')
    P((-w / 2 - .02, y0 - .01, h), (w / 2 + .02, y0 - .01, h), d + .07, .050, up=(0, 0, 1), kind='dark', wear=.9, tone=.25, segs=2)
    yf = y0 - d / 2
    for x in (-w / 2 + .05, -.31, .31, w / 2 - .05):  # turned half columns
        with at((x, yf - .004, .150)):
            turned_([(.036, 0), (.040, .02), (.026, .05), (.034, .10), (.030, .30), (.022, .50), (.036, .56), (.040, .60), (.034, .70)], 'dark', DW, 8, lo_rows=[0, 1, 2, 3, 5, 6, 8])
    for i, (a, b) in enumerate(((-w / 2 + .09, -.35), (-.27, .27), (.35, w / 2 - .09))):
        home.panel(a, b, .165, .655, yf + .012, kind='dark', rail=.060)
        home.panel(a, b, .690, .865, yf + .012, kind='dark', rail=.034, knob=((a + b) / 2, .778))
        cx, r = (a + b) / 2, .135

        def rose(q, cx=cx):
            x, z = q[:, 0] - cx, q[:, 2] - .410
            rr, an = np.hypot(x, z), np.arctan2(z, x)
            petal = rr - r * (.62 + .38 * np.abs(np.cos(an * 4)) ** .6)
            f = np.maximum(petal, np.abs(q[:, 1] - yf - .004) - .016 + .05 * rr - .008 * np.abs(np.cos(an * 4)))
            ring = np.hypot(rr - r * 1.12, q[:, 1] - yf + .002) - .009
            return np.min([f, ring, ell(q, (cx, yf - .012, .410), (.032, .020, .032))], axis=0)
        sculpt(rose, (cx - .18, yf - .05, .23), (cx + .18, yf + .03, .59), 'dark', (.35, .05, 0, .8), 70, .0045)
    z = h + .026
    with at((0, y0 + .15, z + .185), rot('x', 78)):  # the dish on its edge
        turned_([(.08, -.012), (.12, -.010), (.175, .012), (.186, .016), (.186, .022), (.172, .020), (.118, 0), (.05, -.003), (0, .012)], 'pewter', (.40, .40, .38, 1), 16, dense=.004, wave=lambda a, zz, *s: .003 * np.sin(a * 20), lo_rows=[0, 2, 3, 5, 6, 8])
    candle(-.34, y0 + .02, z, .17, 3), candle(.34, y0 + .02, z, .13, 8)
    with at((-.68, y0, z)):
        turned_([(.055, 0), (.060, .012), (.040, .025), (.085, .090), (.090, .130), (.060, .200), (.038, .240), (.052, .290), (.046, .290), (.030, .24)], 'pewter', (.36, .35, .33, 1), 12, dense=.004, lo_rows=[0, 2, 3, 4, 5, 6, 7, 9])
        sweep(np.array([(.045, 0, .27), (.105, 0, .26), (.135, 0, .19), (.120, 0, .12), (.080, 0, .09)]), .009, 'pewter', sides=5, dense=10, par=(.36, .35, .33, 1))
    with at((.68, y0 - .02, z)):
        turned_([(.055, 0), (.060, .010), (.035, .025), (.100, .055), (.150, .090), (.155, .098), (.145, .098), (.09, .062), (0, .055)], 'brass', BRASS, 12, dense=.004, lo_rows=[0, 1, 2, 4, 5, 7, 8])
    for x, y, zz, c in ((-.055, -.03, .10, 0), (.050, -.05, .10, 1), (.0, .055, .10, 0), (.005, -.005, .165, 1)):
        small.pome((.68 + x, y0 - .02 + y, z + zz), .048, ((.42, .035, .020), (.45, .30, .050))[c]) if False else sculpt(lambda q, c0=V(.68 + x, y0 - .02 + y, z + zz): np.linalg.norm(q - c0, axis=1) - .046 + .010 * np.exp(-(np.hypot(q[:, 0] - c0[0], q[:, 1] - c0[1]) / .012) ** 2) * (q[:, 2] > c0[2]), V(.68 + x, y0 - .02 + y, z + zz) - .06, V(.68 + x, y0 - .02 + y, z + zz) + .06, 'glaze', lambda v, c=c: mixc(soft(noise(v * 26), -.3, .5), ((.40, .028, .018, 1), (.24, .26, .035, 1))[c], ((.50, .20, .045, 1), (.50, .36, .060, 1))[c]), 24, .005)


def wine_rack():
    """A rack as high as a man, its shelves crossed to diamonds, bottles lying in them neck outward; a small cask with a tap below."""
    w, h, y0, d = .96, 1.66, .28, .42
    for s in (-1, 1):
        P((s * (w / 2 - .02), y0, 0), (s * (w / 2 - .02), y0, h), d, .040, up=(s, 0, 0), kind='dark')
    P((-w / 2 - .02, y0 - .01, h + .015), (w / 2 + .02, y0 - .01, h + .015), d + .06, .045, up=(0, 0, 1), kind='dark', tone=.2, wear=.8)
    for z in (.08, .52):
        P((-w / 2 + .03, y0, z), (w / 2 - .03, y0, z), d - .02, .032, up=(0, 0, 1), kind='dark')
    P((-w / 2 + .03, y0 + d / 2 - .015, .85), (w / 2 - .03, y0 + d / 2 - .015, .85), 1.60, .014, kind='dark', tone=-.5)
    x0, x1, z0, z1 = -w / 2 + .04, w / 2 - .04, .54, h - .01
    s = .29
    for k in (-1, 1):  # the crossed boards, cut where they meet the frame
        for n in range(-6, 8):
            # line: z = z0 + k * (x - x0) + n * s
            pts = [(x, z0 + k * (x - x0) + n * s) for x in (x0, x1)] + [(x0 + k * (z - z0 - n * s), z) for z in (z0, z1)]
            pts = sorted({(round(x, 4), round(z, 4)) for x, z in pts if x0 - 1e-6 <= x <= x1 + 1e-6 and z0 - 1e-6 <= z <= z1 + 1e-6})
            if len(pts) >= 2 and abs(pts[-1][0] - pts[0][0]) > .05:
                (xa, za), (xb, zb) = pts[0], pts[-1]
                P((xa, y0 + .004 * k, za), (xb, y0 + .004 * k, zb), d - .05, .018, up=(-k * .707, 0, .707), kind='dark', tone=.1, chips=0)
    lie = rot('x', 90)
    i = 0
    for n in range(0, 8):
        for m in range(-4, 8):
            u, v = n * s / 2, m * s
            x, z = x0 + u, z0 + v + (n % 2) * s / 2 + s * .5 - s * .5 + s * .245 - .10
            z = z0 + v + (n % 2) * s / 2 + .068
            if x0 + .05 < x < x1 - .05 and z0 + .03 < z < z1 - .16:
                i += 1
                if i % 6 != 4:
                    bottle((x, y0 + .14, z), GLASS[(i * 3) % 5 if i % 3 else 0], .043, .34, lie, 7)
    with at((0, y0 - .03, .305), rot('x', 90)):
        with at((0, 0, -.16)):
            home.cask_up((0, 0), 0, .165, .34, 'cask', 11)
        turned_([(.145, .165), (.142, .170), (0, .172)], 'cask', DW, 11, lo_rows=[0, 2])
    P((0, y0 - .20, .20), (0, y0 - .28, .20), .030, .030, up=(0, 0, 1), kind='pole'), P((0, y0 - .262, .175), (0, y0 - .262, .245), .022, .022, kind='pole')
    for x in (-.20, .20):
        P((x, y0 - .14, .115), (x, y0 + .14, .115), .07, .05, up=(0, 0, 1), kind='oak')
    candle(-.28, y0, h + .037, .10, 5)
    for x, c in ((.05, 1), (.16, 0), (.30, 3)):
        bottle((x, y0 + .02, h + .037), GLASS[c], .044, .32)


def folding_screen():
    """Three leaves of painted linen in oak frames, set in a zigzag: a tree in flower over water, birds."""
    x, w, h = -.50, .36, 1.62
    ang = (24, -24, 24)
    p = V(-.50, .30, 0)
    for i, a in enumerate(ang):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        with at(p, rot('z', a)):
            for u in (.018, w - .018):
                P((u, 0, .02), (u, 0, h - (.02 if (u > .1) == (i < 1) or i == 1 else .10)), .036, .030, kind='dark')
            for z in (.13, .52, h - .14):
                P((.03, 0, z), (w - .03, 0, z), .050, .024, kind='dark')
            P((.03, 0, h - .06), (w - .03, 0, h - .06), .050, .024, kind='dark', curve=lambda t: np.stack([0 * t, 0 * t, .055 * np.sin(t * math.pi)], 1))
            base = i * w

            def leaf_(q):
                return np.maximum(np.maximum(np.abs(q[:, 0] - w / 2) - w / 2 + .03, np.abs(q[:, 2] - .83) - .72), np.abs(q[:, 1] + .002 * np.sin(q[:, 0] * 60 + 2 * np.sin(q[:, 2] * 5))) - .0045)

            def paint_(v, base=base):
                X, z = v[:, 0] + base, v[:, 2]
                n = noise(np.stack([X * 6, z * 6, 0 * X], 1))
                k = mixc(soft(z + .06 * n, .3, 1.5), (.33, .36, .27, 1), (.60, .50, .31, 1))
                k = mixc(((z < .52) & (np.sin(z * 90 + 3 * np.sin(X * 14)) > .55)) * .6, k, (.16, .24, .25, 1))
                trunk = np.abs(X - .52 - .10 * np.sin(z * 4.2)) - (.050 - .026 * (z - .3))
                bough = np.minimum(np.abs(z - 1.02 - .42 * np.abs(X - .55) - .02 * np.sin(X * 30)) - .013, np.abs(z - 1.24 - .20 * (X - .5) - .02 * np.sin(X * 24)) - .010)
                wood = (((trunk < 0) & (z < 1.36)) | (bough < 0)) & (z > .40)
                k = mixc(wood * .92, k, (.075, .042, .024, 1))
                cell = np.stack([X * 17 + .5 * np.sin(z * 40), z * 17], 1)
                f = np.hypot(*(cell - np.floor(cell) - .5).T)
                h_ = np.modf(np.abs(np.sin(np.floor(cell[:, 0]) * 12.9 + np.floor(cell[:, 1]) * 78.2) * 437.5))[0]
                near = (np.abs(bough) < .11) & (z > .86)
                an = np.arctan2(*(cell - np.floor(cell) - .5).T)
                k = mixc((near & (h_ > .25) & (f < .30 + .10 * np.cos(an * 5))) * .95, k, (.48, .060, .050, 1))
                k = mixc((near & (h_ > .25) & (f < .10)) * 1.0, k, (.70, .55, .20, 1))
                bird = np.minimum(np.hypot((X - .16) / 1.7, z - 1.30) - .018, np.abs(z - 1.315 - .5 * np.abs(X - .16)) + np.maximum(np.abs(X - .16) - .06, 0) - .007)
                k = mixc((bird < 0) * .9, k, (.06, .07, .10, 1))
                rim = np.minimum(w / 2 - .03 - np.abs(v[:, 0] - w / 2), .70 - np.abs(z - .83))
                return mixc((np.abs(rim - .012) < .004) * 1.0, k, (.40, .24, .07, 1))
            sculpt(leaf_, (.02, -.02, .09), (w - .02, .02, 1.57), 'gown', paint_, 14, .0048)
        p = p + V(c, s, 0) * (w - .004)


def potted_tree():
    """A small bay tree with a round head in a glazed pot with a garland; earth, two fallen leaves."""
    turned_([(.125, 0), (.135, .015), (.120, .035), (.165, .150), (.190, .250), (.180, .300), (.205, .320), (.205, .350), (.180, .350), (.170, .310), (0, .312)], 'glaze', (.050, .105, .125, 1), 14, dense=.005, wave=lambda a, z, *s: .005 * np.sin(a * 12) * (z > .06) * (z < .27),
            lo_rows=[0, 2, 3, 4, 5, 6, 7, 8, 10])
    turned_([(.176, .318), (.06, .330), (0, .334)], 'mossy', (.050, .032, .020, 1), 9, shake=.008, lo_rows=[0, 2])
    t = np.linspace(0, 1, 16)
    sweep(np.stack([.018 * np.sin(t * 7), .012 * np.sin(t * 5 + 1), .32 + .52 * t], 1), .021, 'cane', sides=6, dense=12, low_every=4, par=(.115, .070, .038, 1), rough=.003)
    c = V(0, 0, 1.06)
    dark = lambda v: mixc(soft(noise(v * 24), -.4, .5), (.006, .018, .009, 1), (.020, .055, .022, 1))
    sculpt(lambda q: np.linalg.norm(q - c, axis=1) - .215 + .040 * noise(q * 13), c - .27, c + .27, 'leafy', dark, 90, .010)
    n = 118
    k = np.arange(n) + .5
    z, a = 1 - 2 * k / n, k * 2.39996
    s = np.sqrt(1 - z * z)
    g = np.random.default_rng(4)
    for x_, y_, z_ in np.stack([s * np.cos(a), s * np.sin(a), z], 1):
        o = V(x_, y_, z_)
        t_ = g.normal(0, 1, 3)
        t_ = unit(t_ - o * (t_ @ o))  # (leaves lie over the head like tiles, their tips a little out)
        way = unit(t_ + o * .42)
        F = wild.frame_(way)
        wild.leaf(c + o * .222 - t_ * .05, way, .130 + g.uniform(-.02, .02), .088, g.uniform(-.1, .5), .22, 1, 14, 7, math.atan2(-(o @ F[:, 0]), o @ F[:, 2]), 3)


def globe():
    """The known world on a turned stand with a brass ring: seas, coasts, a sea snake."""
    for i in range(3):
        a = i * TAU / 3 + .5
        d = V(math.cos(a), math.sin(a), 0)
        t = np.linspace(0, 1, 14)[:, None]
        sweep(d * (.03 + .22 * t) + V(0, 0, 1) * (.20 - .175 * t ** .7 + .03 * np.sin(t * 3)), .026, 'dark', sides=5, dense=10, low_every=4, par=DW)
    turned_([(.036, .12), (.046, .17), (.028, .22), (.024, .36), (.040, .42), (.046, .46), (.026, .51), (.030, .56)], 'dark', DW, 8, lo_rows=[0, 1, 2, 3, 5, 6, 7])
    c, r = V(0, 0, .86), .250
    M = rot('x', 0) @ rot('y', 22)

    def world(v):
        q = (v - c) @ M / r
        n = fbm(q * 1.7 + 4.2, 4)
        lon, lat = np.arctan2(q[:, 1], q[:, 0]), np.arcsin(np.clip(q[:, 2], -1, 1))
        k = mixc(soft(noise(q * 5), -.5, .5), (.070, .150, .165, 1), (.125, .225, .225, 1))
        k = mixc(((n > -.02) & (n < .06)) * .55, k, (.05, .09, .10, 1))
        land = mixc(soft(n + .12 * noise(q * 9), .1, .5), (.44, .33, .15, 1), (.24, .25, .085, 1))
        k = mixc((n > .055) * 1.0, k, land)
        k = mixc((np.abs(n - .060) < .010) * 1.0, k, (.10, .055, .025, 1))
        lines = (np.abs(((lon / TAU * 12) % 1) - .5) < .012) | (np.abs(((lat / math.pi * 8) % 1) - .5) < .014)
        return mixc(lines * .55, k, (.10, .060, .030, 1))
    sculpt(lambda q: np.linalg.norm(q - c, axis=1) - r, c - .27, c + .27, 'paper', world, 190, .0058)
    a = np.arange(48) * TAU / 48
    sweep(c + np.stack([(r + .028) * np.cos(a), 0 * a, (r + .028) * np.sin(a)], 1) @ M.T, .012, 'brass', sides=4, dense=8, closed=True, low_every=3, par=BRASS)
    turned_([(r + .022, .835), (r + .060, .835), (r + .060, .862), (r + .022, .862)], 'dark', DW, 18, lo_rows=[0, 1, 2, 3])
    for s in (-1, 1):
        sweep(np.array([(s * .02, 0, .53), (s * .16, 0, .56), (s * .27, 0, .68), (s * .295, 0, .84)]), .016, 'dark', sides=5, dense=10, par=DW)
        q = c + V(0, 0, s * (r + .028)) @ M.T
        sculpt(lambda v: np.linalg.norm(v - q, axis=1) - .018, q - .03, q + .03, 'brass', BRASS, 10, .005)


def lectern():
    """A reading stand: an eagle's column of oak on a stepped foot, a slope with a rail, a great open book with a red ribbon; three books below."""
    for s_, z in ((.50, .035), (.38, .095)):
        P((-s_ / 2, 0, z), (s_ / 2, 0, z), s_, .062, up=(0, 0, 1), kind='dark', wear=.9)
    with at((0, 0, .125)):
        turned_([(.075, 0), (.085, .03), (.050, .07), (.062, .14), (.070, .22), (.046, .42), (.040, .58), (.066, .66), (.075, .70), (.050, .75), (.060, .80)], 'dark', DW, 10, wave=lambda a, z, *s: .005 * np.sin(a * 8 + z * 14) * (z > .1) * (z < .62), lo_rows=[0, 1, 2, 4, 5, 6, 7, 8, 9, 10])
    with at((0, 0, 1.00), rot('x', 32)):
        P((-.33, 0, 0), (.33, 0, 0), .46, .035, up=(0, 0, 1), kind='dark', tone=.1)
        P((-.34, -.225, .030), (.34, -.225, .030), .030, .050, up=(0, 0, 1), kind='dark', tone=.3)
        for s in (-1, 1):
            P((s * .325, -.21, .022), (s * .325, .21, .022), .022, .018, up=(0, 0, 1), kind='gilt_wood', make_low=False)

        def book(q):
            x, y, z = q[:, 0], q[:, 1], q[:, 2] - .020
            a = np.abs(x)
            page = np.maximum(np.maximum(a - .270, np.abs(y) - .175), np.abs(z - .030 - .024 * np.sin(np.clip(a / .27, 0, 1) * math.pi * .85)) - .024)
            cover = np.maximum(np.maximum(a - .290, np.abs(y) - .192), np.abs(z - .006) - .007)
            return np.minimum(page + .0010 * np.sin(z * 800), cover) - .001

        def ink(v):
            x, y, z = v[:, 0], v[:, 1], v[:, 2] - .020
            up = z > .034
            line = (np.abs(((y + .1) / .020) % 1 - .5) < .20) & (np.abs(np.abs(x) - .140) < .092) & (np.abs(y) < .135) & (noise(v * V(80, 30, 0)) > -.35)
            c = mixc((z > .015) * 1.0, (.17, .045, .020, 1), (.68, .57, .37, 1))
            c = mixc((line & up) * .85, c, (.045, .025, .015, 1))
            c = mixc((up & (np.abs(x + .205) < .028) & (np.abs(y - .105) < .032)) * 1.0, c, (.42, .050, .025, 1))
            r, a = np.hypot(x - .14, y + .04), np.arctan2(y + .04, x - .14)
            return mixc((up & (r < .058) & (r > .024 + .018 * np.cos(a * 7))) * .9, c, (.06, .13, .24, 1))
        sculpt(book, (-.31, -.21, .005), (.31, .21, .10), 'paper', ink, 60, .0055)
        sweep(np.array([(.02, .16, .062), (.03, .02, .080), (.02, -.16, .066), (.04, -.24, .045), (.05, -.27, -.03), (.045, -.28, -.10)]), .011, 'gown', sides=3, dense=8, flat=.25, par=(.40, .025, .025, 1))
    for i, (x, t) in enumerate(((-.12, .055), (-.05, .045), (.01, .065))):
        pass


# ---- shops, kitchens, trades --------------------------------------------------------------------------------------------------------
def gate():
    """The swinging half door in a counter: a post to hang on and one to shut against, a panelled leaf with an arched top and strap hinges, ajar by a hand."""
    for s in (-1, 1):
        P((s * .465, 0, 0), (s * .465, 0, .96), .070, .070, kind='dark')
        with at((s * .465, 0, .96)):
            turned_([(.042, 0), (.044, .012), (.026, .024), (.038, .048), (.030, .072), (0, .080)], 'dark', DW, 8, lo_rows=[0, 1, 2, 3, 4, 5])
    with at((-.425, 0, 0), rot('z', -13)):
        w = .84
        up_ = lambda t: np.stack([0 * t, 0 * t, .070 * np.sin(t * math.pi)], 1)
        for u in (.035, w - .035):
            P((u, 0, .13), (u, 0, .84), .070, .036, kind='dark')
        P((.07, 0, .165), (w - .07, 0, .165), .075, .034, kind='dark'), P((0, 0, .850), (w, 0, .850), .060, .050, kind='dark', tone=.3, wear=.9, curve=up_)
        for i in range(5):
            x = .07 + (w - .14) * (i + .5) / 5
            P((x, .003, .19), (x, .003, .83 + .055 * math.sin((x / w) * math.pi)), (w - .14) / 5 - .004, .020, kind='dark', tone=.15 + .1 * (i % 2))
        P((.09, -.012, .20), (w - .09, -.012, .78), .058, .020, kind='dark', tone=.2)
        for z in (.225, .765):
            P((-.03, -.026, z), (.30, -.026, z), .036, .008, up=(0, -1, 0), **IRON, shape=lambda t: 1.0 - .55 * t)
            for u in (.04, .14, .24):
                nail((u, -.032, z), (0, -1, 0), .010, 'iron')
        with at((w - .06, -.02, .56), rot('x', 90)):
            turned_([(.010, 0), (.011, .014), (.026, .026), (.022, .046), (0, .052)], 'brass', BRASS, 7, dense=.003, lo_rows=[0, 2, 3, 4])


def flask(p, r, h, col, neck=.35, stand=False):
    """A round flask, its neck, what is in it."""
    with at(p):
        turned_([(r * .4, 0), (r * .85, r * .35), (r, r * .9), (r * .8, r * 1.5), (r * neck, r * 2.0), (r * neck * .9, h * .93), (r * neck * 1.4, h), (r * neck * .9, h), (r * neck * .7, h * .8)], 'glass_', col, 10, dense=.004, lo_rows=[0, 1, 2, 3, 4, 5, 6, 8])


def brew_table():
    """Where potions are mixed: an oak table with a still of copper over a small flame, a rack of phials, flasks of colour, a mortar, scales, bundles of herbs, a book; jars on the board below."""
    w, d, h = 1.80, .78, .84
    home.legs(w - .14, d - .14, h - .03, .080, 'dark', turned=True)
    home.top(w, d, h, 3, 'dark', .055)
    for s in (-1, 1):
        P((-w / 2 + .1, s * (d / 2 - .07), h - .085), (w / 2 - .1, s * (d / 2 - .07), h - .085), .10, .025, kind='dark')
    home.top(w - .16, d - .16, .20, 3, 'dark', .032)
    z = h + .028
    with at((-.58, .10, z)):  # the still: copper on three legs, its beak to a flask
        for i in range(3):
            a = i * TAU / 3 + .4
            P((.13 * math.cos(a), .13 * math.sin(a), 0), (.10 * math.cos(a), .10 * math.sin(a), .13), .018, .012, **IRON)
        turned_([(.105, .120), (.112, .132), (.100, .136)], 'iron', (0, .3, 0, .8), 10, lo_rows=[0, 1, 2])
        turned_([(.02, .110), (.095, .130), (.125, .190), (.110, .260), (.050, .305), (.045, .330), (.075, .360), (.080, .400), (.040, .440), (0, .447)], 'brass', (.42, .150, .070, 1), 14, dense=.004, lo_rows=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
        sweep(np.array([(.055, 0, .405), (.14, -.02, .42), (.24, -.05, .36), (.31, -.08, .24)]), [.026, .020, .013, .010], 'brass', sides=6, dense=12, par=(.42, .150, .070, 1))
        with at((0, 0, .0), np.eye(3) * .30):
            waxen(0, 0, 0, .13, .22, 3, 20)
    flask((-.255, .02, z), .062, .235, (.055, .28, .085, 1))
    flask((-.33, .27, z), .070, .270, (.32, .035, .050, 1)), flask((-.17, .22, z), .050, .20, (.06, .11, .36, 1)), flask((-.80, .28, z), .055, .22, (.42, .26, .04, 1))
    P((-.02, .27, z + .012), (.40, .27, z + .012), .09, .022, up=(0, 0, 1), kind='oak'), P((-.02, .27, z + .10), (.40, .27, z + .10), .07, .014, up=(0, 0, 1), kind='oak')  # phials in their rack
    for x in (-.01, .39):
        P((x, .27, z), (x, .27, z + .16), .08, .018, up=(1, 0, 0), kind='oak')
    for i, c in enumerate(((.30, .05, .06), (.10, .30, .09), (.42, .28, .05), (.08, .13, .38), (.26, .07, .30))):
        with at((.035 + .078 * i, .27, z + .022)):
            turned_([(.015, 0), (.021, .010), (.021, .130), (.026, .138), (.017, .138)], 'glass_', (*c, 1), 7, dense=.004, lo_rows=[0, 1, 2, 3])
            turned_([(.017, .128), (.018, .158), (0, .160)], 'cork', (.36, .22, .11, 1), 5, dense=.004)
    with at((.10, -.17, z)):  # the mortar
        turned_([(.062, 0), (.068, .014), (.046, .030), (.080, .080), (.098, .130), (.104, .136), (.088, .136), (.060, .070), (0, .055)], 'brass', BRASS, 12, dense=.004, lo_rows=[0, 1, 2, 3, 5, 6, 7, 8])
        P((.01, .0, .06), (.095, .05, .235), .030, .030, kind='oak', shape=lambda t: 1.25 - .6 * t)
    with at((.62, .16, z)):  # the scales
        turned_([(.070, 0), (.074, .012), (.022, .026), (.012, .05), (.011, .36), (.020, .375), (0, .395)], 'brass', BRASS, 9, dense=.004, lo_rows=[0, 1, 2, 3, 4, 5, 6])
        t = np.linspace(-1, 1, 15)
        sweep(np.stack([.19 * t, 0 * t, .345 + .020 * np.cos(t * 3) - .014 * t], 1), .0085, 'brass', sides=4, dense=8, low_every=7, par=BRASS)
        for s in (-1, 1):
            zz = .325 - .014 * s
            for a in (0, TAU / 3, 2 * TAU / 3):
                sweep(np.array([(s * .19, 0, zz), (s * .19 + .066 * math.cos(a), .066 * math.sin(a), zz - .205)]), .0028, 'brass', sides=3, dense=5, par=BRASS)
            with at((s * .19, 0, zz - .232)):
                turned_([(.02, 0), (.055, .010), (.074, .028), (.066, .026), (0, .010)], 'brass', BRASS, 10, dense=.0035, lo_rows=[0, 2, 3, 4])
        sculpt(lambda q: ell(q, (-.19, 0, .125), (.045, .045, .022)) + .006 * noise(q * 60), (-.26, -.07, .09), (-.12, .07, .16), 'leafy', (.10, .16, .035, 1), 16, .005)
    with at((.46, -.20, z), rot('z', 16)):  # an open book
        def book(q):
            x, y, z = q.T
            a = np.abs(x)
            page = np.maximum(np.maximum(a - .165, np.abs(y) - .115), np.abs(z - .024 - .016 * np.sin(np.clip(a / .165, 0, 1) * math.pi * .85)) - .016)
            return np.minimum(page + .0008 * np.sin(z * 900), np.maximum(np.maximum(a - .178, np.abs(y) - .126), np.abs(z - .005) - .005)) - .001

        def ink(v):
            x, y, z = v.T
            line = (np.abs(((y + .1) / .018) % 1 - .5) < .20) & (np.abs(np.abs(x) - .085) < .055) & (np.abs(y) < .085) & (noise(v * V(90, 30, 0)) > -.35)
            c = mixc((z > .011) * 1.0, (.06, .10, .06, 1), (.66, .55, .35, 1))
            c = mixc((line & (z > .025)) * .85, c, (.045, .025, .015, 1))
            st = np.hypot((x + .085) * 1.0, y) - .040 * np.abs(np.cos(3 * np.arctan2(y, x + .085)))
            return mixc(((st < 0) & (z > .025)) * .9, c, (.08, .20, .07, 1))
        sculpt(book, (-.19, -.14, -.01), (.19, .14, .07), 'paper', ink, 48, .0050)
    for x, y, a in ((-.42, -.24, 20), (-.22, -.27, -14), (.78, -.22, 70)):  # herbs in bundles
        with at((x, y, z + .02), rot('z', a)):
            for i in range(7):
                wild.leaf((rnd(.02), rnd(.015), rnd(.012)), (1, rnd(.35), .10 + rnd(.12)), .17, .050, rnd(.3), .1, 3, 14, 7, rnd(.8), 3)
            sweep(np.array([(-.12, 0, 0), (0, 0, .004), (.05, 0, .004)]), .013, 'cane', sides=4, dense=8, par=(.15, .13, .05, 1))
    zb = .217
    for i, x in enumerate((-.70, -.48, -.28, .02, .26, .52, .74)):
        k = i % 3
        r, hh = (.085, .070, .095)[k], (.20, .26, .15)[k]
        with at((x, rnd(.08), zb)):
            turned_([(r * .8, 0), (r, .02), (r, hh * .70), (r * .72, hh * .86), (r * .78, hh * .92), (r * .74, hh), (0, hh * 1.02)], 'glaze', ((.30, .17, .085, 1), (.10, .16, .15, 1), (.42, .33, .20, 1))[k], 10, dense=.005, lo_rows=[0, 1, 2, 3, 5, 6])


def kitchen_table():
    """The cook's table: a thick block scarred by knives; a goose half plucked, a cabbage, carrots, onions, bread and a bowl of flour; copper pans hang at its end, a cauldron and sacks below."""
    w, d, h = 1.70, .80, .84
    home.legs(w - .16, d - .16, h - .05, .100, 'oak')
    home.top(w, d, h - .01, 4, 'bench', .095)
    home.top(w - .20, d - .20, .19, 3, 'oak', .035)
    z = h + .040
    P((-.62, -.06, z + .018), (-.12, -.06, z + .018), .36, .034, up=(0, 0, 1), kind='oak', tone=.5, wear=1.0)
    c = V(-.36, -.04, z + .115)

    def bird(q):
        o = q - c
        m = np.stack([o[:, 0], np.abs(o[:, 1]), o[:, 2]], 1)
        b = blend(ell(o, (0, 0, 0), (.150, .095, .080)), ell(m, (.085, .060, -.010), (.075, .040, .045), rot('z', -25)), ell(m, (-.02, .090, .010), (.085, .026, .040), rot('z', 12)), k=.03)
        b = blend(b, pill(m, (.135, .055, -.015), (.215, .040, .010), .022, .012), k=.02)
        return blend(b, pill(o, (-.13, 0, .01), (-.20, .03, -.055), .028, .020), k=.03) + .0016 * np.sin(q[:, 0] * 260) * np.sin(q[:, 1] * 260)
    sculpt(bird, c - V(.26, .16, .11), c + V(.25, .16, .11), 'meat', lambda v: mixc(soft(noise(v * 11), -.4, .5), (.50, .27, .17, 1), (.62, .42, .27, 1)), 150, .0060)
    P((-.14, -.30, z + .010), (.17, -.24, z + .010), .050, .006, up=(0, 0, 1), kind='steel', chips=0, split=0, tone=0, shape=lambda t: np.clip((1 - t) * 3 + .1, 0, 1)), P((-.27, -.325, z + .014), (-.14, -.30, z + .014), .030, .024, up=(0, 0, 1), kind='dark')
    k = V(.08, .13, z + .105)
    sculpt(lambda q: np.linalg.norm(q - k, axis=1) - .105 + .010 * np.abs(np.sin(4 * np.arctan2(q[:, 1] - k[1], q[:, 0] - k[0]) + 9 * (q[:, 2] - k[2]))) + .006 * noise(q * 22), k - .13, k + .13, 'leafy', lambda v: mixc(soft(noise(v * 18), -.4, .4), (.11, .20, .055, 1), (.30, .38, .14, 1)), 60, .006)
    for i in range(6):
        a = k + V(.20 + .045 * i, -.05 - .008 * i, -.082)
        sculpt(lambda q: pill(q, a, a + V(.02, .20, -.004), .024, .008) + .0014 * np.sin(q[:, 1] * 190), a - V(.05, .04, .04), a + V(.07, .24, .04), 'glaze', (.52, .17, .035, 1), 12, .006)
        for g in range(2):
            wild.leaf(a + V(0, -.01, .004), (rnd(.4), -1, .25 + rnd(.2)), .10, .026, rnd(.3), .2, 4, 10, 5, 0, 3)
    for x, y, r in ((.66, -.27, .055), (.55, -.31, .048), (.74, -.17, .050)):
        o = V(x, y, z + r * .85)
        sculpt(lambda q: np.hypot(np.hypot(q[:, 0] - o[0], q[:, 1] - o[1]), (q[:, 2] - o[2]) * 1.12) - r * (1 - .0 * r) + .0 - .030 * np.exp(-(np.hypot(q[:, 0] - o[0], q[:, 1] - o[1]) / .014) ** 2) * (q[:, 2] > o[2]), o - r * 1.4, o + r * 1.8, 'glaze', lambda v: mixc((np.sin(22 * np.arctan2(v[:, 1] - o[1], v[:, 0] - o[0])) > .5) * .4, (.40, .20, .070, 1), (.22, .085, .030, 1)), 24, .005)
    with at((.32, -.16, z)):
        turned_([(.075, 0), (.080, .012), (.125, .070), (.140, .105), (.146, .112), (.134, .112), (.120, .085)], 'glaze', (.50, .42, .28, 1), 14, dense=.004, lo_rows=[0, 1, 3, 4, 5, 6])
        sculpt(lambda q: np.maximum(np.hypot(q[:, 0], q[:, 1]) - .124, q[:, 2] - .125 + 2.2 * np.hypot(q[:, 0], q[:, 1]) ** 2 + .006 * noise(q * 20)), (-.14, -.14, .07), (.14, .14, .15), 'paper', (.72, .66, .55, 1), 24, .006)
    b = V(-.68, .22, z + .06)
    for i in range(2):
        e = b + V(.10 * i, -.02 * i, .0)
        sculpt(lambda q: ell(q, e, (.068, .150, .066), rot('z', 12)) + .008 * np.exp(-(((q[:, 1] - e[1]) % .07 - .035) / .008) ** 2) * (q[:, 2] > e[2]), e - V(.13, .20, .08), e + V(.13, .20, .09), 'crust', lambda v: mixc(soft(noise(v * 12) + (v[:, 2] - z) * 5, -.1, .8), (.52, .33, .14, 1), (.34, .150, .045, 1)), 34, .006)
    for i, (y, r) in enumerate(((-.22, .105), (.02, .090), (.24, .075))):  # pans on hooks at the end toward the viewer
        x = w / 2 + .052
        with at((x, y, h - .36), rot('y', 90)):
            turned_([(0, -.022), (r * .9, -.020), (r, -.012), (r * 1.06, .036), (r * .98, .036), (r * .92, -.006), (0, -.008)], 'brass', (.44, .165, .080, 1), 14, dense=.004, lo_rows=[0, 1, 3, 4, 5, 6])
        P((x, y, h - .36 + r), (x + .012, y, h - .09), .022, .010, up=(1, 0, 0), **IRON), nail((x - .02, y, h - .085), (1, 0, 0), .013, 'iron')
    with at((-.42, .02, .208)):
        turned_([(.05, .02), (.14, .03), (.185, .10), (.190, .17), (.155, .26), (.170, .285), (.155, .285), (.140, .255), (0, .23)], 'iron', (0, .3, 0, .6), 14, lo_rows=[0, 1, 2, 3, 4, 5, 6, 8])
    small_sack = lambda c, r: sculpt(lambda q: blend(ell(q, c, (r, r * .85, r * .95)), ell(q, V(*c) + V(0, 0, r * 1.05), (r * .45, r * .42, r * .25)), k=.05) + .010 * noise(q * 14), V(*c) - r * 1.2, V(*c) + r * 1.5, 'sackcloth_', lambda v: mixc(soft(noise(v * 9), -.4, .5), (.33, .25, .14, 1), (.47, .37, .22, 1)), 60, .009)
    small_sack((.10, .06, .36), .165), small_sack((.46, -.02, .35), .150)


def jewel_case():
    """A shop's show table: velvet in a raised tray under a gilt rail, necklaces, rings on a cone, cut stones, a crown on its cushion."""
    w, d, h = 1.50, .72, .86
    home.legs(w - .12, d - .12, h - .06, .070, 'dark', turned=True)
    for s in (-1, 1):
        P((-w / 2 + .06, s * (d / 2 - .06), h - .10), (w / 2 - .06, s * (d / 2 - .06), h - .10), .14, .028, kind='dark'), P((s * (w / 2 - .06), -d / 2 + .06, h - .10), (s * (w / 2 - .06), d / 2 - .06, h - .10), .14, .028, up=(s, 0, 0), kind='dark')
        P((-w / 2, s * (d / 2 - .02), h), (w / 2, s * (d / 2 - .02), h), .075, .040, up=(0, s, 0), kind='dark', tone=.2), P((s * (w / 2 - .02), -d / 2, h), (s * (w / 2 - .02), d / 2, h), .075, .040, up=(s, 0, 0), kind='dark', tone=.2)
    red = lambda v: mixc(soft(noise(v * 7) + .4 * noise(v * 30), -.3, .5), (.13, .008, .020, 1), (.28, .018, .040, 1))
    sculpt(lambda q: np.maximum(np.maximum(np.abs(q[:, 0]) - w / 2 + .04, np.abs(q[:, 1]) - d / 2 + .04), np.abs(q[:, 2] - h + .02) - .020 - .006 * noise(q * 6)), (-w / 2, -d / 2, h - .06), (w / 2, d / 2, h + .03), 'gown', red, 24, .0075)
    z = h + .002
    k = V(0, .10, z + .055)
    sculpt(lambda q: (lambda o: (np.maximum(np.abs(o[:, 0]) / .17, np.abs(o[:, 1]) / .14) ** 4 + (np.abs(o[:, 2]) / .055) ** 2) ** .5 * .05 - .05)(q - k), k - V(.19, .16, .07), k + V(.19, .16, .07), 'gown', lambda v: mixc((np.abs(v[:, 2] - k[2]) < .006) * 1.0, (.045, .050, .15, 1), (.42, .25, .07, 1)), 40, .006)

    def crown(q):
        o = q - k - V(0, 0, .055)
        r, a = np.hypot(o[:, 0], o[:, 1]), np.arctan2(o[:, 1], o[:, 0])
        top_ = .052 + .055 * np.abs(np.cos(a * 4)) ** 2.5
        d = np.maximum(np.maximum(np.abs(r - .098 - .12 * o[:, 2]) - .0065, o[:, 2] - top_), -o[:, 2])
        for zz in (.008, .042):
            d = np.minimum(d, np.hypot(r - .100 - .12 * zz, o[:, 2] - zz) - .0095)
        for i in range(8):
            b = i * TAU / 8
            d = np.minimum(d, np.linalg.norm(o - V(.112 * math.cos(b), .112 * math.sin(b), .112), axis=1) - .013)
        return d
    sculpt(crown, k + V(-.14, -.14, .03), k + V(.14, .14, .20), 'gilt', (.50, .29, .075, 1), 210, .0050)
    gem = lambda c, r, col: sculpt(lambda q: np.max(np.abs((q - V(*c)) @ rot('z', 45 * i)[:, 0] if i < 4 else (q - V(*c))[:, 2] * 1.3)[None] if False else np.stack([np.abs((q - V(*c)) @ rot('z', 45 * i)[:, 0]) + .6 * np.abs(q[:, 2] - c[2]) for i in range(4)] + [np.abs(q[:, 2] - c[2]) * 1.6]), axis=0) - r, V(*c) - r * 1.3, V(*c) + r * 1.3, 'glass_', col, 16, r / 6)
    for i in range(8):
        b = i * TAU / 8 + .39
        gem(k + V(.112 * math.cos(b), .112 * math.sin(b), .080), .0135, ((.40, .015, .025, 1), (.02, .06, .36, 1))[i % 2])
    for x, s_ in ((-.45, 1), (.45, -1)):  # necklaces laid out in loops
        a = np.linspace(-2.7, 2.7, 23)
        for j, b in enumerate(a):
            p = V(x + .125 * math.sin(b), .06 - .165 * math.cos(b), z + .012)
            sculpt(lambda q: np.linalg.norm(q - p, axis=1) - .0125, p - .02, p + .02, 'gilt' if s_ > 0 or j % 3 else 'glaze', (.50, .29, .075, 1) if s_ > 0 else (.72, .68, .60, 1), 8, .004)
        gem((x, -.135, z + .018), .026, (.02, .25, .10, 1) if s_ > 0 else (.38, .012, .03, 1))
    for x in (-.20, .20):
        with at((x, -.20, z)):
            turned_([(.040, 0), (.036, .012), (.012, .105), (0, .112)], 'gown', (.055, .050, .055, 1), 8, dense=.004, lo_rows=[0, 1, 2, 3])
            for zz in (.022, .048, .074):
                r = .036 - .24 * (zz - .012) + .004
                a = np.arange(20) * TAU / 20
                sweep(np.stack([r * np.cos(a), r * np.sin(a), zz + 0 * a], 1), .0055, 'brass', sides=3, dense=6, closed=True, low_every=4, par=BRASS)
    for i, c in enumerate(((.42, .02, .03, 1), (.02, .08, .40, 1), (.03, .28, .10, 1), (.45, .30, .03, 1), (.26, .03, .32, 1))):
        gem((-.10 + .05 * i, -.255, z + .016), .019, c)
    P((-.68, .24, z + .05), (-.42, .24, z + .05), .17, .095, up=(0, 0, 1), kind='dark', tone=.3)
    for x in (-.64, -.46):
        P((x, .150, z), (x, .150, z + .10), .022, .008, kind='gilt_wood', chips=0, split=0)


def map_table():
    """The captain's table: a great map with borders and mountains under daggers and weights, little towers and horsemen of wood, a lamp, rolls in a basket at its end."""
    w, d, h = 1.90, 1.00, .80
    for x in (-.68, .68):  # two trestles and a beam between them
        P((x, -.40, .045), (x, .40, .045), .12, .090, up=(0, 0, 1), kind='dark', wear=.9), P((x, -.42, h - .07), (x, .42, h - .07), .11, .080, up=(0, 0, 1), kind='dark')
        P((x, 0, .08), (x, 0, h - .10), .34, .075, up=(1, 0, 0), kind='dark', shape=lambda t: .72 + .28 * np.cos(t * TAU) ** 2)
    P((-.80, 0, .34), (.80, 0, .34), .13, .060, kind='dark')
    home.top(w, d, h, 4, 'dark', .060)
    z = h + .031

    def land(v):
        x, y = v[:, 0], v[:, 1]
        q = np.stack([x * 2.1, y * 2.1, 0 * x + 3.3], 1)
        n = fbm(q, 4) + .10 - .55 * soft(np.hypot(x / .85, y / .44), .75, 1.05)
        c = mixc(soft(noise(v * 4), -.5, .5), (.50, .38, .20, 1), (.62, .50, .29, 1))
        c = mixc((n < 0) * .45, c, (.22, .33, .32, 1))
        c = mixc(((n < 0) & (np.sin(n * 160) > .75) & (n > -.12)) * .5, c, (.10, .16, .17, 1))
        c = mixc((np.abs(n) < .011) * 1.0, c, (.08, .045, .022, 1))
        cell = np.stack([x * 22, y * 26], 1)
        i = np.floor(cell)
        u = cell - i - .5
        rock = np.modf(np.abs(np.sin(i[:, 0] * 12.9 + i[:, 1] * 78.2) * 437.5))[0]
        hill = (fbm(q + 9, 2) > .18) & (n > .08) & (rock > .3)
        c = mixc((hill & (np.abs(u[:, 1] + .8 * np.abs(u[:, 0]) - .15) < .10) & (np.abs(u[:, 0]) < .42)) * .9, c, (.13, .070, .032, 1))
        wood = (fbm(q - 9, 2) > .16) & (n > .08) & ~hill
        c = mixc((wood & (np.hypot(u[:, 0], u[:, 1]) < .30)) * .8, c, (.12, .19, .07, 1))
        c = mixc(((np.abs(y - .12 * np.sin(x * 5) + .03) < .006) & (n > 0) & (np.sin(x * 120) > -.2)) * 1.0, c, (.45, .040, .025, 1))
        rim = np.minimum(.80 - np.abs(x), .40 - np.abs(y))
        c = mixc((((rim > .012) & (rim < .020)) | ((rim > .028) & (rim < .032))) * 1.0, c, (.10, .050, .025, 1))
        r, a = np.hypot(x - .62, y + .25), np.arctan2(y + .25, x - .62)
        return mixc((r < .022 + .055 * np.abs(np.cos(a * 2)) ** 5) * 1.0, c, (.38, .045, .030, 1))

    def sheet(q):
        curl = .030 * soft(np.abs(q[:, 0]), .74, .81) + .003 * noise(q * 5)
        ragged = .006 * noise(q * 22)
        return np.maximum(np.maximum(np.abs(q[:, 0]) - .80 + ragged, np.abs(q[:, 1]) - .40 + ragged), np.abs(q[:, 2] - z - .006 - curl) - .004) * .7
    sculpt(sheet, (-.83, -.43, z - .01), (.83, .43, z + .05), 'paper', land, 60, .0055)
    for x, y, a in ((-.70, .33, 40), (.70, .33, -30)):
        with at((x, y, z + .006), rot('z', a)):
            home.tool((0, 0, .004), 0, 'knife')
    for x, y, c in ((-.42, .10, 0), (-.30, .17, 0), (-.36, -.02, 0), (.12, .16, 1), (.24, .08, 1), (.18, -.05, 1)):
        with at((x, y, z + .010)):
            col = ((.32, .035, .025, 1), (.035, .070, .20, 1))[c]
            turned_([(.030, 0), (.032, .010), (.018, .020), (.020, .050), (.030, .058), (.030, .080), (.021, .080), (0, .066)] if (x * 100) % 2 < 1 else [(.028, 0), (.030, .010), (.012, .030), (.010, .050), (.020, .068), (.012, .088), (0, .092)], 'glaze', col, 8, dense=.004, lo_rows=[0, 1, 2, 3, 4, 5, 7] if (x * 100) % 2 < 1 else [0, 1, 2, 4, 5, 6])
    candle(-.02, .38, z, .15, 4), candle(-.80, -.30, z, .11, 9)
    with at((.86, -.02, z)):
        for i, (y, L) in enumerate(((-.10, .30), (-.02, .26), (.06, .32))):
            sweep(np.array([(-.03, y - L / 2, .030 + .0 * i), (-.03, y + L / 2, .030)]) if i < 2 else np.array([(-.035, -.20, .078), (-.02, .10, .078)]), .027, 'paper', sides=7, dense=14, par=(.55, .43, .25, 1))


ROOMS_A = ['sideboard', 'wine_rack', 'folding_screen', 'potted_tree', 'globe', 'lectern']
ROOMS_B = ['gate', 'brew_table', 'kitchen_table', 'jewel_case', 'map_table']
home.OTHER.update({n: globals()[n] for n in ROOMS_A + ROOMS_B})
_t = small._t
PAINT = {**wild.PAINT, **hall.PAINT, 'glass_': _t(rough=.08, mottle=.18, bump=.0001, dark='#050805', rub=.45), 'sackcloth_': _t(rough=.9, mottle=.4, grain=(70, 70, 70), bump=.0014)}
_all = {**hall._all, 'paint': PAINT}
THINGS = {'rooms_a': {'make': lambda: lay(ROOMS_A), 'poses': poses(ROOMS_A), 'seed': 111, **_all}, 'rooms_b': {'make': lambda: lay(ROOMS_B), 'poses': poses(ROOMS_B), 'seed': 112, **_all}}
