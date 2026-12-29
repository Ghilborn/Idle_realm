"""What the owner has no model of and the rooms of trades and halls want (S3-20 to S3-29), sculpted: a fishmonger's table, sawn planks on their bearers, a standing mirror, a tailor's figure, the altar
of the temple, the throne. Life size, one cell = 1; the front to -y; what stands at a wall has its back at y = .5. On one tile, 'hall'."""
import math
import numpy as np
from shapes import *
import shapes
import home
from home import V, at, rot, P, T, lay, poses
import small
from small import sculpt, ell, pill, block, blend, cut, mixc, soft, cloth, waxen, BRASS, turned_

TAU = math.tau


def fish(p, turn, L=.40, kind=0, roll=8):
    """A fish on its side: belly, gill cover, eye, fins with rays, a forked tail."""
    with at(p, rot('z', turn) @ rot('x', roll)):
        s = L / .40
        with at((0, 0, 0), np.eye(3) * s):
            deep = (.062, .078, .050)[kind]

            def f(q):
                x, y, z = q.T
                t = np.clip((x + .20) / .33, 0, 1)
                h = deep * np.sin(np.pi * np.clip(t * .90 + .07, 0, 1)) ** .72 + .004
                y = y + .010 * np.sin((x + .1) * 9)
                d = (np.sqrt((y / h) ** 2 + ((z - .030) / (h * .50 + .003)) ** 2) - 1) * h * .45
                d = np.maximum(np.maximum(d, x - .135), -x - .197)
                tail = np.maximum(np.abs(y) - np.clip((x - .105) * .95, .012, .075), np.maximum(np.abs(z - .028) - .0060, np.maximum(.10 - x, x - .200 - .35 * np.abs(y) + .030)))
                fins = np.minimum(np.maximum(np.abs(z - .030) - .0045, np.maximum(np.abs(x + .005) - .060, np.abs(y - deep * .95) - .024 + .20 * np.abs(x + .03))), np.maximum(np.abs(z - .030) - .0045, np.maximum(np.abs(x - .045) - .030, np.abs(y + deep * .80) - .020)))
                d = blend(d, tail + .0012 * np.sin(np.arctan2(y, x - .06) * 60), fins + .0012 * np.sin((x + y) * 420), k=.008)
                d = d + .0022 * np.exp(-((np.hypot((x + .205) * .8, y) - .078) / .004) ** 2) * (z > .03)
                side = np.maximum(np.hypot((x + .095) / 1.6, y - .010 + .2 * (x + .095)) - .016, np.abs(z - .030 - deep * .5) - .006)
                return blend(d, side, k=.004) - .0012 * np.sin(x * 330) * np.sin(y * 330) * (x > -.12) * (x < .11)

            back = ((.10, .14, .15, 1), (.16, .11, .055, 1), (.26, .055, .030, 1))[kind]
            belly = ((.52, .54, .50, 1), (.50, .43, .30, 1), (.60, .36, .27, 1))[kind]

            def col(v):
                x, y, z = v.T
                c = mixc(soft(-(y - .012 + .010 * noise(v * 25)), -.030, .035), back, belly)
                c = mixc((np.sin(x * 120 + 3 * noise(v * 14)) > .45) * soft(y, .0, .03) * .5, c, tuple(q * .5 for q in back[:3]) + (1,))
                e = np.hypot(x + .165, y - .012)
                c = mixc((e < .0125) * 1.0, c, (.62, .52, .24, 1))
                return mixc((e < .0070) * 1.0, c, (.006, .006, .008, 1))
            sculpt(f, (-.21, -.11, -.02), (.21, .11, .09), 'scales', col, 34, .0042)


def fish_table():
    """A slab of wood on trestles, wet, with a rim; ice-pale straw, five sorts of fish in rows, a crab, a knife, a pan of scales under it."""
    for x in (-.72, .72):
        for s in (-1, 1):
            P((x + .05 * s, -.30 * s, 0), (x - .02 * s, .20 * s, .70), .070, .055, up=(1, 0, 0), kind='oak', wear=.9)
        P((x, -.40, .70), (x, .40, .70), .075, .065, up=(0, 0, 1), kind='oak')
    P((-.72, 0, .33), (.72, 0, .33), .085, .045, up=(0, 0, 1), kind='oak', bend=(0, -.01))
    home.top(1.84, .84, .755, 4, 'dark', .050)
    for y in (-.425, .425):
        P((-.93, y, .775), (.93, y, .775), .080, .030, kind='oak', tone=.1)
    for x in (-.925, .925):
        P((x, -.42, .775), (x, .42, .775), .080, .030, up=(1, 0, 0), kind='oak', tone=.1)
    sculpt(lambda q: np.maximum(np.abs(q[:, 0]) - .89, np.maximum(np.abs(q[:, 1]) - .39, q[:, 2] - .806 - .010 * noise(q * 6) - .008 * noise(q * V(60, 14, 1)))), (-.92, -.42, .765), (.92, .42, .85), 'straw', (.1, 0, 0, 1), 60, .009)
    Z = .800
    for i in range(6):
        fish((-.72 + .125 * i, .16 + rnd(.012), Z + .012 * (i % 2)), 84 + rnd(5), .40, 0)
    for i in range(5):
        fish((-.70 + .150 * i, -.215 + rnd(.012), Z + .010 * (i % 2)), 96 + rnd(6), .34, 1)
    for i, (x, y, t) in enumerate(((.33, .24, 6), (.36, .12, -4), (.32, .0, 8))):
        fish((x, y, Z + .008), t, .56, 2)
    for i in range(4):
        fish((.24 + .10 * i, -.24 + rnd(.01), Z + .010), 78 + rnd(8), .27, 0)
    c = V(.76, -.20, Z + .045)

    def crab(q):
        o = q - c
        a = np.abs(o[:, 0])
        m = np.stack([a, o[:, 1], o[:, 2]], 1)
        d = ell(o, (0, 0, 0), (.085, .060, .034)) + .003 * noise(o * 60)
        d = blend(d, pill(m, (.070, -.030, 0), (.105, -.085, .005), .014, .017), k=.012)
        d = blend(d, ell(m, (.090, -.115, .010), (.024, .038, .017)), k=.010)
        d = np.maximum(d, -block(m, (.084, -.145, .010), (.004, .022, .03), .002))
        for i in range(4):
            y = .030 * i - .020
            d = np.minimum(d, np.minimum(pill(m, (.070, y, 0), (.125, y + .015, .022), .0085, .007), pill(m, (.125, y + .015, .022), (.150, y + .030, -.030), .007, .004)))
        return d
    sculpt(crab, c - V(.17, .17, .05), c + V(.17, .12, .06), 'glaze', lambda v: mixc(soft(noise(v * 30), -.2, .5), (.42, .075, .022, 1), (.55, .19, .060, 1)), 150, .0050)
    sculpt(lambda q: np.maximum(np.abs(q[:, 2] - Z - .012) - .0035, np.maximum(np.abs(q[:, 1] + .02 - .1 * (q[:, 0] - .66) ** 2) - .022, np.abs(q[:, 0] - .72) - .13)), (.55, -.08, Z - .01), (.89, .04, Z + .04), 'steel', (0, 0, 0, .5), 14, .0045)
    P((.585, -.018, Z + .014), (.480, -.016, Z + .016), .030, .022, up=(0, 0, 1), kind='dark')
    home.basket((-.22, -.05), 0, .19, .20)
    sculpt(lambda q: ell(q, (-.22, -.05, .19), (.165, .165, .045)) + .012 * noise(q * 22), (-.42, -.25, .12), (-.02, .15, .27), 'shells', lambda v: mixc(soft(noise(v * 38), -.2, .3), (.045, .050, .065, 1), (.28, .27, .25, 1)), 40, .006)


def plank_stack():
    """Sawn planks laid up to dry: four courses with laths between, their ends unequal, two leaning over, wedges against rolling."""
    for x in (-.62, 0, .62):
        P((x, -.36, .045), (x, .36, .045), .095, .085, up=(0, 0, 1), kind='log_oak', wear=.9)
    z = .105
    g = np.random.default_rng(6)
    for row, n in enumerate((4, 4, 3, 3)):
        for i in range(n):
            y = -.27 + .18 * i + (.09 if n == 3 else 0) + g.normal(0, .008)
            a, b = -.90 + g.uniform(-.06, .10), .90 + g.uniform(-.12, .06)
            P((a, y, z), (b, y + g.normal(0, .010), z), .166, .042, up=(0, 0, 1), kind=('plank_a', 'plank_b')[int(g.integers(2))], bend=(g.normal(0, .003), g.normal(0, .004)), tone=g.uniform(-.4, .4), wear=.35, age=.1, split=.25, cuts=(g.normal(0, .03), g.normal(0, .03)))
        z += .042
        if row < 3:
            for x in (-.55, .02, .58):
                P((x + g.normal(0, .02), -.33, z - .006), (x, .33, z - .006), .036, .026, up=(0, 0, 1), kind='plank_a', make_low=row > 1 and False)
            z += .026
    with at((.05, .02, z + .010), rot('z', 9)):
        P((-.80, 0, 0), (.84, .0, .012), .19, .045, up=(0, 0, 1), kind='plank_b', tone=.3, split=.3)
    with at((-.36, -.05, z + .044), rot('z', -24)):  # his saw and a chalk line left on top
        sculpt(lambda q: np.maximum(np.abs(q[:, 2]) - .003, np.maximum(np.abs(q[:, 1]) - .050 + .055 * np.clip(q[:, 0] + .15, 0, 1), np.abs(q[:, 0] - .10) - .27)) + .004 * (np.abs(q[:, 1] + .040) < .012) * (np.sin(q[:, 0] * 300) > 0), (-.20, -.09, -.02), (.40, .09, .02), 'steel', (0, 0, 0, .5), 14, .0045)
        sculpt(lambda q: np.maximum(ell(q, (-.235, 0, 0), (.075, .065, .5)), np.maximum(np.abs(q[:, 2]) - .014, -ell(q, (-.235, 0, 0), (.040, .032, .5)))) - .002, (-.33, -.09, -.03), (-.14, .09, .03), 'dark', (.1, .05, 0, .6), 40, .0055)


def mirror():
    """A tall mirror that swings between two turned posts on scrolled feet; a carved crest; glass a little cloudy at its edge."""
    y0 = .26
    for s in (-1, 1):
        with at((s * .335, y0, 0)):
            turned_([(.026, .10), (.040, .12), (.030, .17), (.024, .24), (.036, .30), (.046, .36), (.034, .42), (.022, .55), (.020, .80), (.036, .85), (.036, .93), (.020, .98), (.017, 1.12), (.030, 1.16), (.036, 1.20), (.020, 1.235), (.026, 1.265), (.018, 1.30), (0, 1.31)], 'dark', (.15, .05, 0, .6), 6,
                    dense=.0045, lo_rows=[0, 1, 2, 3, 5, 6, 8, 9, 10, 12, 14, 16, 18])
        c = np.radians(np.linspace(-20, 200, 20))
        for k in (-1, 1):
            foot = np.stack([0 * c + s * .335, y0 + k * (.02 + .20 * np.linspace(0, 1, 20)), .125 - .095 * np.linspace(0, 1, 20) ** .8 + .030 * np.sin(np.linspace(0, math.pi, 20))], 1)
            sweep(np.concatenate([foot, [foot[-1] + (0, k * .030, .012), foot[-1] + (0, k * .030, .040), foot[-1] + (0, k * .004, .042)]]), .026, 'dark', sides=5, dense=10, low_every=4, par=(.1, .05, 0, .6))
    P((-.335, y0, .175), (.335, y0, .175), .055, .032, up=(0, 0, 1), kind='dark')
    M = rot('x', -7)
    with at((0, y0 - .005, .90), M):
        def frame_(q):
            x, z = np.abs(q[:, 0]), q[:, 2]
            arch = np.where(z > .36, np.hypot(x / .245, (z - .36) / .20) - 1, x / .245 - 1) * .22
            arch = np.maximum(arch, -z - .56)
            r = arch
            d = np.hypot(np.maximum(np.abs(r - .026) - .020, 0), q[:, 1] * 1.0) - .017
            d = d - .006 * np.exp(-((r - .010) / .004) ** 2) + .005 * np.exp(-((r - .030) / .005) ** 2)
            a = np.arctan2(z - .1, x)
            d = d - .0035 * np.sin(a * 46) * np.exp(-((r - .040) / .007) ** 2)
            cr = q - V(0, -.004, .615)
            crest = blend(ell(cr, (0, 0, .015), (.055, .024, .050)), ell(np.stack([np.abs(cr[:, 0]), cr[:, 1], cr[:, 2]], 1), (.082, 0, -.010), (.052, .020, .028), rot('y', 24)), ell(np.stack([np.abs(cr[:, 0]), cr[:, 1], cr[:, 2]], 1), (.150, 0, -.045), (.040, .018, .022), rot('y', 34)), k=.012)
            crest = crest + .006 * np.sin(np.arctan2(cr[:, 0], cr[:, 2] + .06) * 21)
            return blend(d, crest, k=.010)
        sculpt(frame_, (-.32, -.05, -.62), (.32, .05, .72), 'gilt', (.40, .215, .055, 1), 330, .0052)
        n = 24
        z = np.concatenate([np.linspace(-.56, .36, 60), .36 + .20 * np.sin(np.linspace(0, math.pi / 2, 24)[1:])])
        w = np.where(z > .36, .245 * np.sqrt(np.clip(1 - ((z - .36) / .20) ** 2, 0, 1)), .245)
        v = np.concatenate([np.stack([np.linspace(-1, 1, n) * w_, np.full(n, -.004), np.full(n, z_)], 1) for z_, w_ in zip(z, w)])
        f = grid(len(z), n)
        f = f if normals(v, f)[30 * n + 9][1] < 0 else [q[::-1] for q in f]
        e = np.minimum(np.repeat(w, n) - np.abs(v[:, 0]), v[:, 2] + .56)
        slant = np.sin((v[:, 0] * .8 + v[:, 2]) * 5.5 + 1) * .5 + .5  # the room it shows, a broad light across it
        c = mixc(soft(slant, .45, .95), (.10, .125, .145, 1), (.44, .49, .50, 1))
        c = mixc(soft(-e - .02 * noise(v * 16), -.050, .0) * .7, c, (.12, .10, .065, 1))
        put('glass', v, f, v, c)
        low(np.array([(-.245, -.004, -.56), (.245, -.004, -.56), (.245, -.004, .36), (.15, -.004, .52), (0, -.004, .56), (-.15, -.004, .52), (-.245, -.004, .36)]), [[0, 1, 2, 3, 4, 5, 6]], False)
        P((-.24, .022, -.10), (.24, .022, -.10), 1.0, .012, up=(0, 1, 0), kind='dark', make_low=False)
        low(np.array([(-.27, .02, -.58), (.27, .02, -.58), (.27, .02, .36), (.15, .02, .55), (-.15, .02, .55), (-.27, .02, .36)]), [[5, 4, 3, 2, 1, 0]], False)
    for s in (-1, 1):
        with at((s * .30, y0, .895), rot('y', 90 * s)):
            lathe([(.012, -.02), (.012, .03), (.024, .035), (.026, .050), (0, .058)], 'brass', BRASS, dense=.004, lo_segs=5, shake=0, chips=0, worn=0, lo_rows=[0, 1, 3, 4])


def dress_form():
    """A tailor's figure on a turned stand, in a half-made gown pinned at the waist: laced bodice, one sleeve, a skirt in folds, a measuring tape round its neck."""
    for i in range(3):
        a = i * TAU / 3 + .5
        d = V(math.cos(a), math.sin(a), 0)
        t = np.linspace(0, 1, 14)[:, None]
        sweep(d * (.03 + .20 * t) + V(0, 0, 1) * (.15 - .125 * t ** .7 + .02 * np.sin(t * 3)), .022, 'dark', sides=5, dense=10, low_every=4, par=(.1, .05, 0, .6))
    turned_([(.034, .10), (.040, .14), (.026, .18), (.022, .34), (.034, .38), (.020, .42), (.020, .60)], 'dark', (.15, .05, 0, .6), 6, lo_rows=[0, 1, 2, 3, 4, 5, 6])

    def body(q):
        x, y, z = q.T
        t = z - .92
        rx = np.interp(t, [0, .10, .22, .34, .42, .47, .51, .56, .60], [.135, .112, .098, .128, .140, .120, .065, .046, .044])
        ry = np.interp(t, [0, .10, .22, .34, .42, .47, .51, .56, .60], [.105, .086, .074, .092, .082, .070, .054, .044, .042])
        d = (np.hypot(x / rx, y / ry) - 1) * np.minimum(rx, ry)
        for s in (-1, 1):
            d = blend(d, ell(q, (.052 * s, -.062, 1.262), (.052, .046, .050)), ell(q, (.128 * s, 0, 1.345), (.034, .048, .044)), k=.030)
        d = np.maximum(d, np.maximum(.90 - z, z - 1.52))
        lace = np.exp(-(np.abs(np.abs(x) - (.016 + .010 * np.sin((z) * 118))) / .0040) ** 2) * (y < 0) * (z > 1.05) * (z < 1.26)
        seam = np.exp(-((np.abs(x) - .070 - .10 * np.clip(z - 1.14, 0, 1)) / .004) ** 2) * (z < 1.31)
        return d - .004 * lace + .003 * seam - .0045 * (z < 1.325 + .10 * np.abs(x)) + .0012 * noise(q * 60)

    def col(v):
        x, y, z = v.T
        worn = z < 1.325 + .10 * np.abs(x)
        c = mixc(worn * 1.0, (.50, .40, .26, 1), (.20, .022, .030, 1))
        e = np.abs(z - 1.325 - .10 * np.abs(x))
        c = mixc((e < .010) * 1.0, c, (.42, .26, .070, 1))
        lace = np.exp(-(np.abs(np.abs(x) - (.016 + .010 * np.sin(z * 118))) / .0045) ** 2) * (y < 0) * (z > 1.05) * (z < 1.26)
        c = mixc(soft(lace, .3, .6), c, (.62, .54, .38, 1))
        return mixc(((np.abs(x) < .012) & (y < 0) & (z < 1.27) & (z > 1.04)) * .8, c, (.55, .48, .36, 1))
    sculpt(body, (-.22, -.16, .88), (.22, .16, 1.55), 'gown', col, 330, .0058)
    turned_([(.044, 1.515), (.050, 1.525), (.030, 1.545), (.016, 1.56), (.022, 1.58), (.012, 1.60), (0, 1.602)], 'dark', (.1, .05, 0, .6), 7, lo_rows=[0, 1, 2, 4, 6])

    def skirt(t, a):
        k = np.sin(a * 13 + .8 * np.sin(a * 3) + 1.1 * t) * .55 + .30 * np.sin(a * 25 + 2 * t)
        r = .102 + .215 * t ** .80 + k * (.006 + .034 * t)
        return np.stack([r * np.cos(a) * 1.10, r * np.sin(a) * .92, 1.065 - .90 * t + .010 * np.sin(a * 6) * t], 1)
    cloth(skirt, 'velvet', 150, 420, 7, 34, par=(0, .5, 0, .5), thick=.010, out=lambda p: p * (1, 1, 0) + (0, 0, .02), scale=(.3, .9))
    a = np.arange(90) * TAU / 90
    sweep(np.stack([.108 * np.cos(a) * 1.10, .108 * np.sin(a) * .92 - .002, 1.060 + .010 * np.cos(a)], 1), .015, 'gilt', dense=8, closed=True, strands=3, twist=40, make_low=False, par=(.42, .25, .065, 1))

    def tape(t, w):  # round the neck, both ends hanging before
        u = (t - .5) * 2
        s = np.sign(u)
        k = np.abs(u)
        x = np.where(k < .35, .062 * np.sin(k / .35 * math.pi / 2), .062 + .020 * np.sin((k - .35) * 3)) * s
        y = np.where(k < .35, .058 * np.cos(k / .35 * math.pi / 2) + .004, -.010 - .125 * np.sin(np.clip((k - .35) / .25, 0, 1) * math.pi / 2))
        z = np.where(k < .35, 1.440, 1.440 - .11 * (np.clip((k - .35) / .25, 0, 1)) - .42 * np.clip(k - .60, 0, 1))
        return np.stack([x + w * .012, y - .010 * np.abs(w), z + .004 * w], 1)
    cloth(tape, 'tape', 240, 8, 13, 2, -1, 1, par=(.2, .5, 0, .5), thick=.004, out=lambda p: p * (1, 1, 0) + (0, 0, .3))


def altar():
    """The altar of the temple: a slab on a carved block with a sun and pointed panels, a white cloth with a gold hem and fringe, three candles each side, an open book on its stand."""
    import tomb
    with at((0, .06, 0)):
        S = tomb.Stones(12)
        for x in (-.47, .47):
            S.add((x, 0, .045), (.468, .400, .045), r=.014)
        sculpt(S.far, (-1.0, -.45, -.01), (1.0, .45, .11), 'pale', S.par, 0, .008)
        S.light()

        def body(q):
            x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
            pr = np.interp(z, [.085, .125, .145, .165, .18, .66, .68, .70, .73, .76], [.055, .055, .036, .030, .0, .0, .016, .026, .046, .046])
            d = np.maximum(np.maximum(x - .74 - pr, np.abs(y) - .285 - pr), np.abs(z - .422) - .340) * .8
            u = q[:, 0]
            p = ((u + .125) % .25) - .125
            on = (np.abs(u) > .27) & (np.abs(u) < .73)
            h = z - .22
            arch = np.maximum(np.where(h > .25, np.hypot(np.abs(p) + .05, h - .25) - .145, np.abs(p) - .095), -h)
            face_ = soft(-(y + .20), 0, .05)
            d = d + (.030 * soft(-arch, 0, .012) - .010 * np.exp(-((arch - .012) / .007) ** 2)) * on * face_
            r, a = np.hypot(u, z - .43), np.arctan2(z - .43, u)
            ray = (r - .085) - .115 * np.abs(((a / TAU * 16) % 1) - .5) * 1.2
            d = d - (.022 * soft(-(r - .075), 0, .02) + .016 * soft(-ray, 0, .014) + .012 * np.exp(-((r - .200) / .010) ** 2)) * face_ * (np.abs(u) < .26)
            slab = np.maximum(np.maximum(x - .86, np.abs(y) - .385), np.abs(z - .800) - .040 - .006 * np.sin(np.clip((z - .76) / .08, 0, 1) * 9)) - .006
            return np.minimum(d, slab) + .003 * noise(q * 14) + .020 * np.clip(noise(q * 9 + 5) - .45, 0, 1)
        sculpt(body, (-.92, -.44, .08), (.92, .44, .86), 'pale', (.0, 0, 0, .5), 420, .0070)

        def runner(t, w):  # over the slab and down before it
            u = t * 1.42
            y = np.where(u < .80, .395 - u, -.405 - .010 * np.sin(np.clip(u - .80, 0, 1) * 9))
            z = np.where(u < .80, .853, .853 - (u - .80))
            y = np.where((u > .74) & (u < .86), -.345 - .060 * np.sin((u - .74) / .12 * math.pi / 2), y)
            z = np.where((u > .74) & (u < .86), .793 + .060 * np.cos((u - .74) / .12 * math.pi / 2), z)
            return np.stack([w * .33 + .006 * np.sin(z * 30), y - .012 * np.sin(w * 9 + 1) * np.clip(u - .86, 0, 1) * 2, z], 1)
        t_, w_ = np.repeat(np.linspace(0, 1, 260), 150), np.tile(np.linspace(-1, 1, 150), 260)
        v = runner(t_, w_)
        e = np.minimum((1 - np.abs(w_)) * .33, (1 - t_) * 1.42)
        c = np.tile((.66, .60, .48, 1.), (len(v), 1))
        c = mixc(((np.abs(e - .035) < .012) | (np.abs(e - .060) < .004)) * 1.0, c, (.46, .27, .065, 1))
        r, a = np.hypot(w_ * .33, (t_ - .80) * 1.42), np.arctan2((t_ - .80) * 1.42, w_ * .33)
        c = mixc(((np.abs(r - .070) < .008) | (r < .030) | ((r < .150) & (r > .085) & (np.abs(((a / TAU * 12) % 1) - .5) < .16))) * 1.0, c, (.44, .055, .035, 1))
        f = grid(260, 150)
        f = f if normals(v, f)[30 * 150 + 70][2] > 0 else [q[::-1] for q in f]
        put('gown', v + normals(v, f) * .006, f, v, c), put('gown', v, [q[::-1] for q in f], v, c * V(.6, .6, .6, 1))
        ti = np.array([0, .54, .565, .60, .64, 1.])
        T1, W1 = np.repeat(ti, 4), np.tile(np.linspace(-1, 1, 4), 6)
        lv = runner(T1, W1) + V(0, -.004, .006)
        lf = grid(6, 4)
        low(lv, lf if normals(lv, lf)[1][2] > 0 else [q[::-1] for q in lf], True)
        for i in range(34):
            x = -.325 + .65 * i / 33
            P((x, -.412, .235), (x + rnd(.004), -.412, .195), .012, .007, kind='gilt_wood', make_low=False)
        for s in (-1, 1):
            for i, (x, y, h) in enumerate(((.62, .12, .34), (.74, -.02, .26), (.57, -.08, .19))):
                with at((s * x, y, .846)):
                    turned_([(.050, 0), (.052, .010), (.030, .020), (.018, .045), (.026, .060), (.044, .070), (.046, .078), (0, .076)], 'brass', BRASS, 7, dense=.0035, shake=.0004, lo_rows=[0, 1, 3, 5, 6, 7])
                    with at((0, 0, .076), np.eye(3) * .25):
                        waxen(0, 0, 0, .100, h * 3.2, 60 + i + 5 * (s > 0), 36)
        with at((0, .10, .858), rot('x', -24)):
            def book(q):
                x, y, z = q.T
                a = np.abs(x)
                page = np.maximum(np.maximum(a - .165, np.abs(y) - .120), np.abs(z - .030 - .018 * np.sin(np.clip(a / .165, 0, 1) * math.pi * .85)) - .020)
                cover = np.maximum(np.maximum(a - .180, np.abs(y) - .132), np.abs(z - .006) - .006)
                return np.minimum(page + .0010 * np.sin(z * 900), cover) - .001
            def ink(v):
                x, y, z = v.T
                up = z > .030
                line = (np.abs(((y + .1) / .018) % 1 - .5) < .20) & (np.abs(np.abs(x) - .085) < .055) & (np.abs(y) < .090) & (noise(v * V(90, 30, 0)) > -.35)
                c = mixc((z > .013) * 1.0, (.16, .040, .020, 1), (.66, .55, .35, 1))
                c = mixc((line & up) * .85, c, (.045, .025, .015, 1))
                return mixc((up & (np.abs(x + .130) < .018) & (np.abs(y - .075) < .022)) * 1.0, c, (.42, .050, .025, 1))
            sculpt(book, (-.20, -.15, -.01), (.20, .15, .08), 'paper', ink, 60, .0050)
        P((-.16, .15, .855), (.16, .15, .855), .17, .025, up=(0, 1, .4), kind='dark')


def throne():
    """The king's chair: oak with gilt carving, a high back with a pointed crest and a sun, lions' heads on the arms, red velvet buttoned down, on a low step with a carpet of its own."""
    P((-.60, -.02, .045), (.60, -.02, .045), .98, .088, up=(0, 0, 1), kind='dark', wear=.6)
    for x in (-.35, .35):
        P((x, -.26, .09), (x, -.26, .66), .085, .085, kind='dark'), P((x, .33, .09), (x, .36, 1.62), .085, .085, kind='dark')
        for y0 in (-.26, .33):
            sculpt(lambda q: ell(q, (x, y0 - .015, .115), (.060, .068, .034)) + .012 * np.exp(-((((q[:, 0] - x + .5 * .036) % .036 - .018) / .005) ** 2)) * (q[:, 1] < y0 - .02), (x - .09, y0 - .11, .08), (x + .09, y0 + .08, .17), 'gilt', (.42, .225, .060, 1), 26, .0055)
        with at((x, .355, 1.62)):
            turned_([(.040, 0), (.052, .012), (.030, .035), (.046, .070), (.050, .095), (.030, .125), (.012, .150), (.016, .170), (0, .185)], 'gilt', (.42, .225, .060, 1), 8, dense=.004, lo_rows=[0, 1, 2, 4, 5, 6, 8])
        P((x, .33, .70), (x, -.33, .70), .095, .060, up=(0, 0, 1), kind='dark', curve=lambda t: np.stack([0 * t, 0 * t, .025 * np.sin(t * math.pi)], 1))
        c = V(x, -.355, .70)

        def lion(q):
            o = q - c
            m = np.stack([np.abs(o[:, 0]), o[:, 1], o[:, 2]], 1)
            a = np.arctan2(o[:, 2], o[:, 0])
            mane = ell(o, (0, .020, 0), (.078, .048, .080)) + .009 * np.sin(a * 14 + 40 * o[:, 1])
            d = blend(mane, ell(o, (0, -.022, .004), (.050, .040, .052)), ell(o, (0, -.058, -.014), (.028, .028, .022)), k=.014)
            d = blend(d, ell(m, (.056, -.005, .056), (.018, .012, .018)), k=.008)
            d = cut(d, ell(m, (.020, -.056, .016), (.009, .010, .006)), .004)
            return cut(d, ell(o, (0, -.078, -.026), (.016, .014, .005)), .003)
        sculpt(lion, c - V(.10, .10, .10), c + V(.10, .08, .10), 'gilt', (.42, .225, .060, 1), 90, .0052)
    P((-.35, -.27, .42), (.35, -.27, .42), .13, .050, kind='dark'), P((-.35, .33, .42), (.35, .33, .42), .13, .050, kind='dark')
    for x in (-.35, .35):
        P((x, -.26, .42), (x, .33, .42), .13, .050, up=(1, 0, 0), kind='dark')

    def swags(q):
        x, z = q[:, 0], q[:, 2]
        d = np.min([pill(q, (a_ * .29, -.300, .400), (a_ * .29 * .5, -.302, .425), .013, .009) for a_ in (-1, 1)] + [np.hypot(np.hypot(x, z - .42) - .036, q[:, 1] + .300) - .010, np.linalg.norm(q - V(0, -.304, .42), axis=1) - .020], axis=0)
        wave = np.hypot(z - .42 - .022 * np.sin(np.abs(x) * 34 + .5), q[:, 1] + .300) - .009
        return np.minimum(d, np.maximum(wave, np.maximum(np.abs(x) - .29, .05 - np.abs(x))))
    sculpt(swags, (-.33, -.33, .36), (.33, -.27, .48), 'gilt', (.42, .225, .060, 1), 90, .0050)

    def seat(q):
        o = q - V(0, .02, .505)
        d = (np.maximum(np.abs(o[:, 0]) / .315, np.abs(o[:, 1]) / .285) - 1) * .29
        d = np.hypot(np.maximum(d + .035, 0), np.maximum(np.abs(o[:, 2]) - .024 - .022 * np.clip(-d / .29, 0, 1), 0)) - .035
        for x in (-.15, 0, .15):
            for y in (-.13, .06):
                r = np.hypot(o[:, 0] - x - (.075 if y > 0 and x < .1 else 0), o[:, 1] - y)
                d = d + .024 * np.exp(-(r / .020) ** 2) + .006 * np.exp(-(r / .06) ** 2)
        return d
    red = lambda v: mixc(soft(noise(v * 7) + .4 * noise(v * 30), -.3, .5), (.20, .008, .012, 1), (.36, .020, .020, 1))
    sculpt(seat, (-.38, -.33, .44), (.38, .37, .60), 'gown', red, 190, .0065)

    def back_(q, cushion):
        o = q - V(0, .345 + .02 * (q[:, 2:3][:, 0:1].mean() * 0), 0)
        x, z = np.abs(o[:, 0]), o[:, 2]
        top_ = 1.70 - x * .95 + .06 * np.cos(x * 17)
        inside = np.maximum(np.maximum(x - .245, .60 - z), z - 1.42 + x * .75)
        if cushion:
            d = np.hypot(np.maximum(inside + .030, 0), np.maximum(np.abs(o[:, 1] + .030) - .020, 0)) - .026
            for i, zz in enumerate((.74, .90, 1.06, 1.22)):
                for xx in ((-.13, 0, .13) if i % 2 == 0 else (-.065, .065)):
                    if zz < 1.2 or abs(xx) < .1:
                        r = np.hypot(o[:, 0] - xx, z - zz)
                        d = d + .024 * np.exp(-(r / .018) ** 2)
            dia = np.minimum(np.abs(((o[:, 0] / .13 + (z - .74) / .32) + .5) % 1 - .5), np.abs(((o[:, 0] / .13 - (z - .74) / .32) + .5) % 1 - .5))
            return d + .008 * np.exp(-(dia / .045) ** 2)
        d = np.maximum(np.maximum(x - .345, .47 - z), z - top_)
        d = np.maximum(d, np.abs(o[:, 1]) - .030)
        d = np.maximum(d, -np.maximum(inside - .006, -(o[:, 1] + .008)))
        return d - .006
    sculpt(lambda q: back_(q, False), (-.38, .29, .45), (.38, .40, 1.80), 'dark', (.05, .05, 0, .6), 110, .0070)
    sculpt(lambda q: back_(q, True), (-.29, .26, .56), (.29, .36, 1.46), 'gown', red, 330, .0060)

    def gold(q):
        o = q - V(0, .300, 0)
        x, z = np.abs(o[:, 0]), o[:, 2]
        inside = np.maximum(np.maximum(x - .245, .60 - z), z - 1.42 + x * .75)
        rim = np.hypot(inside - .020, o[:, 1]) - .013 - .004 * np.sin((x + z) * 150)
        edge = np.maximum(np.hypot(z - 1.705 + x * .95 - .06 * np.cos(x * 17), o[:, 1] - .01) - .018, x - .33)
        r, a = np.hypot(o[:, 0], z - 1.535), np.arctan2(z - 1.535, o[:, 0])
        sun = np.maximum(np.minimum(r - .034, r - .048 - .040 * np.abs(np.cos(a * 6))), np.abs(o[:, 1]) - .014) - .002
        leaf = np.minimum(ell(np.stack([x, o[:, 1], z], 1), (.130, 0, 1.445), (.075, .013, .020), rot('y', 38)), ell(np.stack([x, o[:, 1], z], 1), (.205, 0, 1.385), (.060, .013, .017), rot('y', 30)))
        return np.min([rim, edge, sun, leaf], axis=0)
    sculpt(gold, (-.37, .26, .55), (.37, .36, 1.82), 'gilt', (.42, .225, .060, 1), 420, .0056)


HALL = ['fish_table', 'plank_stack', 'mirror', 'dress_form', 'altar', 'throne']
home.OTHER.update({n: globals()[n] for n in HALL})
_t = small._t
PAINT = {**small.PAINT, 'scales': _t(rough=.24, mottle=.35, grain=(60, 60, 60), bump=.0008), 'shells': _t(rough=.35, mottle=.4), 'gown': _t(rough=.78, mottle=.42, grain=(40, 40, 40), bump=.0010, dark='#120406', rub=.16), 'gilt': _t(rough=.36, mottle=.50, dark='#241004', rub=.30, bump=.0008),
         'gilt_wood': ('enamel', {'metal': True, 'worn': 0}), 'velvet': ('cloth', {'tones': ('#350a12', '#6a1a24', '#93333a'), 'stained': 0, 'soil': .55, 'weave': 240.0}), 'tape': ('cloth', {'tones': ('#a98d45', '#d5bd6c', '#efe0a2'), 'stained': 0, 'soil': .2}),
         'plank_a': home._w('#6d4c2c', '#a97f50', '#d3ab78'), 'plank_b': home._w('#7a5632', '#bb9160', '#ddb98a'), 'log_oak': home._w('#33251a', '#5e4833', '#8b6f52'), 'straw': ('straw', {}),
         'pale': ('stone', {'moss': -3, 'tones': ('#77716a', '#aaa398', '#d2ccc0')})}
_all = {**home._all, 'half': False, 'tile': 1536, 'paint': PAINT, 'reach': .050, 'cage': .024, 'shade': .22, 'step': .008, 'floor': True}
THINGS = {'hall': {'make': lambda: lay(HALL), 'poses': poses(HALL), 'seed': 91, **_all}}
