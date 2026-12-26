"""The faces of the 35 shop signs (S2-11): each trade's board, the colour of its field and its symbol as flat pieces; signs.py makes them of wood, paint and iron.
q(outline, colour, tone, lift, thickness): a piece of relief on the field; (0, 0) is the middle, +a to the right, +b up. No letters: a picture says the trade."""
import math
import numpy as np

FINE = [False]  # True: round things get many more corners (for the dense mesh)
_R = np.random.default_rng(5)


def dice(spread=.12):
    return float(_R.uniform(-spread, spread))


def ell(a, b, rx, ry=None, n=10, turn=0.0):
    ry = rx if ry is None else ry
    n = n * 4 if FINE[0] else n
    t = math.radians(turn)
    pts = [(rx * math.cos(k * math.tau / n + math.pi / n), ry * math.sin(k * math.tau / n + math.pi / n)) for k in range(n)]
    return [(a + x * math.cos(t) - y * math.sin(t), b + x * math.sin(t) + y * math.cos(t)) for x, y in pts]


def rect(a, b, w, h, turn=0.0):
    t = math.radians(turn)
    return [(a + x * math.cos(t) - y * math.sin(t), b + x * math.sin(t) + y * math.cos(t)) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def arc(a, b, r0, r1, a0, a1, n):
    """Pieces of a ring, degrees from the right, against the clock."""
    p = lambda r, t: (a + r * math.cos(math.radians(t)), b + r * math.sin(math.radians(t)))
    q = np.linspace(a0, a1, n * (4 if FINE[0] else 1) + 1)
    if FINE[0]:  # in one piece
        return [[p(r1, s) for s in q] + [p(r0, s) for s in q[::-1]]]
    return [[p(r0, s), p(r1, s), p(r1, t), p(r0, t)] for s, t in zip(q, q[1:])]


def star(a, b, r, r1, n, turn=90.0):
    """A star's rays, each a kite from the middle."""
    p = lambda k, q: (a + q * math.cos(math.radians(turn + k * 180 / n)), b + q * math.sin(math.radians(turn + k * 180 / n)))
    return [[(a, b), p(2 * k - 1, r1), p(2 * k, r), p(2 * k + 1, r1)] for k in range(n)]


BOARDS = {
    'rect': [(-.29, -.25), (.29, -.25), (.29, .25), (-.29, .25)],
    'arch': [(-.27, -.12), (-.17, -.23), (0, -.27), (.17, -.23), (.27, -.12), (.27, .25), (-.27, .25)],
    'round': ell(0, 0, .285, n=20),
    'oct': [(-.29, -.15), (-.17, -.26), (.17, -.26), (.29, -.15), (.29, .15), (.17, .26), (-.17, .26), (-.29, .15)],
    'shield': [(-.26, .25), (-.26, -.04), (-.15, -.20), (0, -.29), (.15, -.20), (.26, -.04), (.26, .25)],
}


def sword(q, turn, x=0.0):
    t = math.radians(turn)
    at = lambda u, v: (x + u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t))
    q([at(-.018, -.10), at(.018, -.10), at(.018, .15), at(0, .19), at(-.018, .15)], 'steel', .1)
    q(rect(*at(0, -.11), .11, .022, turn), 'gold', 0, .004), q(rect(*at(0, -.155), .022, .07, turn), 'leather', -.1), q(ell(*at(0, -.20), .020, n=6), 'gold')


def axe(q, turn, s):
    t = math.radians(turn)
    at = lambda u, v: (u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t))
    q(rect(*at(0, -.02), .028, .38, turn), 'leather', -.1)
    blade = [at(s * .01, .06), at(s * .10, .02), at(s * .115, .10), at(s * .10, .18), at(s * .01, .14)]
    q(blade if s > 0 else blade[::-1], 'steel', .1, .006)


# each: its board, the colour of the field, how the symbol is made. q(outline, colour, tone, lift, thickness): flat relief, (0, 0) is the middle
def baker(q):
    q(ell(0, -.01, .19, .115, 12), 'bread', 0, 0, .045)
    for x in (-.09, 0, .09):
        q(ell(x, .005, .020, .075, 6, -25), 'crust', .1, .030, .022)


def provisioner(q):
    q([(-.19, -.09), (.18, -.09), (.18, .04), (-.19, -.02)], 'yellow', -.12, 0, .036), q([(-.19, -.02), (.18, .04), (.03, .12), (-.17, .04)], 'yellow', .15, 0, .030)
    for x, y, r in ((-.09, -.05, .020), (.03, -.045, .027), (.12, -.02, .018)):
        q(ell(x, y, r, n=7), 'bread', -.2, .034, .004)


def butcher(q):
    q([(-.17, -.05), (.07, -.05), (.07, .12), (-.17, .12)], 'steel', .12), q([(-.17, -.075), (.07, -.075), (.07, -.05), (-.17, -.05)], 'white', .1, 0, .018)
    q(rect(.145, .085, .15, .045), 'leather', -.1, 0, .036), q(ell(-.12, .075, .018, n=6), 'dark', 0, .028, .004)


def jeweler(q):
    for p in arc(0, -.05, .080, .115, 0, 360, 12):
        q(p, 'gold', .08)
    q([(-.075, .10), (0, .045), (.075, .10), (.045, .16), (-.045, .16)], 'blue', .35, .004, .036), q([(-.030, .10), (0, .06), (.030, .10), (.018, .14), (-.018, .14)], 'spray', .1, .036, .008)


def bowyer(q):
    for p in arc(-.13, 0, .175, .20, -72, 72, 8):
        q(p, 'leather', .05, 0, .034)
    q(rect(-.072, 0, .008, .36), 'cream', 0, 0, .014), q(rect(.01, 0, .32, .016), 'cream', -.1, .004)
    q([(.16, -.032), (.215, 0), (.16, .032)], 'steel', .15, .004), q([(-.18, .03), (-.14, 0), (-.10, 0), (-.13, .03)], 'red', .1, .004), q([(-.18, -.03), (-.13, -.03), (-.10, 0), (-.14, 0)], 'red', 0, .004)


def weaver(q):
    for y in (-.155, .155):
        q(rect(0, y, .24, .045), 'crust', -.1, 0, .044)
    for i in range(7):
        q(rect(0, -.108 + i * .036, .17 - .008 * (i % 2), .032, 5), 'red', .12 if i % 2 else -.05, 0, .034)
    q(rect(.10, -.06, .16, .012, -38), 'red', .1, .010, .016)


def cooper(q):
    rows = ((-.17, .100), (-.10, .135), (0, .150), (.10, .135), (.17, .100))
    for (y0, a), (y1, b) in zip(rows, rows[1:]):
        for k in range(4):
            x = lambda w, i: w * (-1 + i / 2)
            q([(x(a, k), y0), (x(a, k + 1), y0), (x(b, k + 1), y1), (x(b, k), y1)], 'crust', (-.12, .05, .10, -.08)[k], 0, .034)
    for y, w in ((-.105, .275), (.105, .275)):
        q(rect(0, y, w, .034), 'ink', 0, 0, .046)


def mason(q):
    for x, y in ((-.10, -.12), (.10, -.12), (0, -.015)):
        q(rect(x, y, .185, .095), 'stonel', dice(.10), 0, .040)
    q(rect(.02, .115, .26, .030, 20), 'leather', 0, 0, .030), q(rect(-.10, .075, .075, .125, 20), 'steel', -.08, .004, .040)


def scribe(q):
    q([(-.17, -.15), (.10, -.15), (.10, .12), (-.17, .12)], 'cream', .05, 0, .022), q(rect(-.035, .125, .31, .045), 'cream', -.15, 0, .042), q(rect(-.035, -.155, .31, .045), 'cream', -.15, 0, .042)
    for y, w in ((.06, .19), (.015, .15), (-.03, .18), (-.075, .11)):
        q(rect(-.035 - (.19 - w) / 2, y, w, .012), 'ink', .1, .022, .004)
    q([(.055, -.09), (.075, -.095), (.17, .10), (.20, .20), (.115, .12)], 'white', .12, .022, .012), q(rect(.055, -.10, .010, .05, -25), 'ink', 0, .022, .008)


def drop(q, x, y, r, col):
    q(ell(x, y, r, n=10), col, 0, 0, .034), q([(x - r * .92, y + r * .38), (x + r * .92, y + r * .38), (x, y + r * 2.5)], col, 0, 0, .034), q(ell(x - r * .35, y, r * .18, r * .34, 6, -20), 'white', 0, .034, .004)


def dyer(q):
    drop(q, -.115, -.09, .072, 'red'), drop(q, .115, -.09, .072, 'yellow'), drop(q, 0, .035, .072, 'blue')


def tanner(q):
    q([(-.09, -.11), (.09, -.11), (.115, 0), (.08, .10), (-.08, .10), (-.115, 0)], 'leather', 0, 0, .026)
    for s in (-1, 1):
        for p in ([(.05, .06), (.10, .03), (.185, .14), (.14, .175)], [(.07, -.10), (.10, -.03), (.185, -.13), (.15, -.18)]):
            q([(s * a, b) for a, b in p][::1 if p[0][1] < 0 and s > 0 or p[0][1] > 0 and s > 0 else -1], 'leather', -.05, 0, .024)
    q([(-.035, .09), (.035, .09), (.045, .15), (0, .185), (-.045, .15)], 'leather', -.05, 0, .024), q([(-.02, -.18), (.02, -.18), (.03, -.10), (-.03, -.10)], 'leather', -.08, 0, .024)
    q(ell(0, 0, .055, .070, 8), 'crust', -.1, .026, .006)


def stables(q):
    for p in arc(0, .02, .095, .155, -50, 230, 10):
        q(p, 'steel', .05, 0, .034)
    for s in (-1, 1):
        q(rect(s * .092, -.125, .075, .045), 'steel', .05, 0, .040)
    for t in (-30, 5, 40, 140, 175, 210):
        q(ell(.125 * math.cos(math.radians(t)), .02 + .125 * math.sin(math.radians(t)), .012, n=4), 'dark', 0, .034, .004)


def jail(q):
    q(rect(0, 0, .34, .32), 'dark', 0, 0, .006)
    for y in (-.155, .155):
        q(rect(0, y, .38, .045), 'stone', 0, 0, .040)
    for x in (-.17, .17):
        q(rect(x, 0, .045, .27), 'stone', .1, 0, .040)
    for x in (-.09, 0, .09):
        q(rect(x, 0, .028, .27), 'steel', .05, 0, .030)
    q(rect(0, .02, .30, .022), 'steel', -.05, .004, .032)


def barracks(q):
    q([(-.12, -.16), (-.04, -.13), (-.04, .03), (-.14, .03)], 'steel', 0, 0, .038), q([(.04, -.13), (.12, -.16), (.14, .03), (.04, .03)], 'steel', -.05, 0, .038)
    q([(-.14, .055), (.14, .055), (.115, .125), (.05, .16), (-.05, .16), (-.115, .125)], 'steel', .12, 0, .044), q(rect(0, -.05, .08, .16), 'dark', 0, 0, .008)
    q(rect(0, .042, .30, .030), 'gold', 0, 0, .050), q(rect(0, .00, .026, .10), 'gold', 0, 0, .046)
    q([(-.028, .14), (.028, .14), (.035, .22), (-.035, .22)], 'red', .1, 0, .046)


def armoury(q):
    out = [(-.13, .15), (-.13, 0), (-.08, -.11), (0, -.18), (.08, -.11), (.13, 0), (.13, .15)]
    q(out, 'steel', .05, 0, .024), q([(a * .82, b * .84) for a, b in out], 'red', 0, .024, .010)
    q(rect(0, 0, .028, .28), 'gold', 0, .034, .008), q(rect(0, .04, .20, .028), 'gold', 0, .034, .008), q(ell(0, .04, .040, n=8), 'gold', .15, .040, .014)


def brothel(q):
    q(rect(.005, -.12, .018, .16, 5), 'green', 0, 0, .022), q(ell(.065, -.10, .058, .024, 6, 32), 'leaf', 0, 0, .024), q(ell(-.055, -.13, .052, .022, 6, 150), 'leaf', -.1, 0, .024)
    for k in range(5):
        t = math.radians(90 + 72 * k)
        q(ell(.062 * math.cos(t), .065 + .062 * math.sin(t), .066, n=8), 'pink', dice(.10) - .05, 0, .028)
    q(ell(0, .065, .062, n=7), 'pink', .18, .020, .020), q(ell(.004, .068, .030, n=6), 'red', 0, .038, .008)


def trader_yard(q):
    q(rect(0, .0, .026, .32), 'gold', 0, 0, .034), q(rect(0, .125, .36, .024), 'gold', .1, .004, .034), q(ell(0, .165, .024, n=6), 'gold', .1), q(rect(0, -.165, .16, .034), 'gold', -.1, 0, .040)
    for s in (-1, 1):
        for d in (-1, 1):
            q(rect(s * .15 + d * .034, .045, .010, .15, d * 25), 'steel', 0, 0, .012)
        q([(s * .15 - .078, -.03), (s * .15 - .045, -.075), (s * .15 + .045, -.075), (s * .15 + .078, -.03)], 'gold', .05, 0, .038)


def shipwright(q):
    q(rect(0, -.01, .034, .27), 'steel', .1, 0, .034), q(rect(0, .075, .19, .030), 'leather', .05, .004, .038)
    for p in arc(0, .155, .020, .042, 0, 360, 7):
        q(p, 'steel', .1, 0, .030)
    for p in arc(0, -.02, .135, .170, 205, 335, 7):
        q(p, 'steel', .05, 0, .034)
    q([(-.205, -.10), (-.115, -.075), (-.165, -.01)], 'steel', .1, 0, .036), q([(.115, -.075), (.205, -.10), (.165, -.01)], 'steel', .1, 0, .036)


def fire(q, x, y, s, lift=0.0):
    p = lambda pts: [(x + a * s, y + b * s) for a, b in pts]
    q(p([(-.09, 0), (.09, 0), (.12, .08), (.03, .16), (-.02, .27), (-.09, .15), (-.12, .07)]), 'flame', -.1, lift, .026)
    q(p([(-.05, 0), (.05, 0), (.065, .05), (.005, .15), (-.065, .06)]), 'yellow', .1, lift + .026, .010)


def smelter(q):
    for x, y, t in ((-.095, -.13, 0), (.095, -.13, -.1), (0, -.055, .12)):
        q([(x - .088, y - .032), (x + .088, y - .032), (x + .062, y + .032), (x - .062, y + .032)], 'gold', t, 0, .040)
    fire(q, 0, .0, .72)


def fish(q, x, y, s, col='steel'):
    p = lambda pts: [(x + a * s, y + b * s) for a, b in pts]
    q(p(ell(.03, 0, .15, .075, 10)), col, .08, 0, .034), q(p([(-.20, -.08), (-.09, 0), (-.20, .08), (-.17, 0)][:3]), col, -.1, 0, .028)
    q(p([(-.02, .062), (.08, .062), (-.04, .115)]), col, -.12, 0, .024), q(p(ell(.12, .018, .014, n=5)), 'dark', 0, .034, .006), q(p(rect(.065, 0, .010, .10, 12)), col, -.2, .034, .005)


def fishmonger(q):
    fish(q, 0, 0, 1.12)


def smokehouse(q):
    fish(q, 0, .045, .92, 'bread'), fire(q, -.10, -.18, .42), fire(q, .10, -.18, .42), fire(q, 0, -.18, .50)


def fighting_pit(q):
    axe(q, 38, -1), axe(q, -38, 1)


def warehouse(q):
    q(rect(0, 0, .33, .33), 'crust', -.18, 0, .018)
    q(rect(0, 0, .40, .045, 45), 'crust', .08, .016, .018)
    for x, y, w, h in ((0, -.15, .34, .050), (0, .15, .34, .050), (-.145, 0, .050, .25), (.145, 0, .050, .25)):
        q(rect(x, y, w, h), 'crust', dice(.08), 0, .044)


def temple(q):
    for p in star(0, 0, .215, .075, 8):
        q(p, 'gold', dice(.08), 0, .024)
    q(ell(0, 0, .098, n=12), 'yellow', .15, 0, .042)


def inn_tavern(q):
    for p in arc(.085, -.03, .055, .085, -90, 90, 6):
        q(p, 'gold', -.05, 0, .030)
    q([(-.13, -.17), (.09, -.17), (.075, .08), (-.115, .08)], 'gold', .05, 0, .040)
    for y in (-.125, .03):
        q(rect(-.02, y, .222, .026), 'gold', -.25, 0, .046)
    for x, y, r in ((-.10, .095, .050), (-.02, .115, .062), (.065, .095, .048)):
        q(ell(x, y, r, n=8), 'white', .1, 0, .048)


def bank(q):
    for x, y in ((-.095, -.075), (.095, -.075), (0, .080)):
        q(ell(x, y, .092, n=12), 'gold', 0, 0, .030), q(ell(x, y, .064, n=10), 'gold', .22, .030, .006)


def blacksmith(q):
    q(rect(.03, .075, .26, .085), 'steel', .05, 0, .044), q([(-.215, .118), (-.10, .035), (-.10, .118)], 'steel', .1, 0, .036)
    q([(-.05, -.09), (.09, -.09), (.065, .035), (-.025, .035)], 'steel', -.12, 0, .036), q([(-.13, -.17), (.17, -.17), (.09, -.09), (-.05, -.09)], 'steel', -.05, 0, .042)


def carpenter(q):
    q([(-.20, -.02), (.09, -.09), (.09, .03), (-.20, .035)], 'steel', .12, 0, .020)
    for k in range(6):
        x = -.175 + k * .045
        q([(x - .02, -.018 - k * .0109), (x + .003, -.052 - k * .0109), (x + .025, -.029 - k * .0109)], 'steel', .1, 0, .018)
    q([(.09, -.10), (.19, -.12), (.205, .02), (.09, .045)], 'leather', 0, 0, .036), q(ell(.145, -.035, .022, .035, 7), 'dark', 0, .036, .004)
    q(rect(-.02, .125, .24, .026, 0), 'leather', .1, 0, .026), q(rect(-.13, .125, .055, .115), 'steel', -.05, 0, .038)


def tailor(q):
    for s in (-1, 1):
        t = 24 * s
        at = lambda u, v: (u * math.cos(math.radians(t)) - v * math.sin(math.radians(t)), u * math.sin(math.radians(t)) + v * math.cos(math.radians(t)))
        blade = [at(-.016, -.05), at(.016, -.05), at(.014, .14), at(0, .205), at(-.014, .14)]
        q(blade, 'steel', .12 if s > 0 else 0, .0 if s > 0 else .010, .022)
        x, y = at(0, -.115)
        for p in arc(x, y, .034, .062, 0, 360, 8):
            q(p, 'red', .05, 0, .034)
    q(ell(0, 0, .016, n=6), 'gold', .1, .032, .010)


def alchemist(q):
    q(ell(0, -.065, .125, n=12), 'glass', -.05, 0, .034), q([(-.036, .03), (.036, .03), (.036, .135), (-.036, .135)], 'glass', .15, 0, .030), q(rect(0, .145, .10, .026), 'glass', .2, 0, .038), q(rect(0, .178, .055, .042), 'leather', 0, 0, .032)
    q([(-.105, -.075), (.105, -.075), (.075, -.140), (0, -.165), (-.075, -.140)], 'purple', .1, .034, .008)
    for x, y, r in ((-.03, -.035, .016), (.035, -.02, .020), (.005, .02, .012)):
        q(ell(x, y, r, n=6), 'white', 0, .034, .006)


def general_store(q):
    for p in arc(0, -.01, .125, .148, 12, 168, 7):
        q(p, 'crust', -.1, 0, .024)
    for x, y, col in ((-.085, .035, 'red'), (0, .050, 'yellow'), (.085, .035, 'leaf')):
        q(ell(x, y, .052, n=9), col, 0, 0, .032)
    for i in range(3):
        for k in range(5):
            w = .165 - .014 * (2 - i)
            q(rect(-w + (k + .5) * w * .4, -.14 + i * .056, w * .39, .052), 'crust', .1 if (i + k) % 2 else -.15, 0, .040)


def healer(q):
    q(ell(0, 0, .185, n=12), 'white', .05, 0, .016), q(rect(0, 0, .085, .27), 'red', .08, .016, .024), q(rect(0, 0, .27, .085), 'red', .08, .016, .024)


def warriors_guild(q):
    sword(q, 40), sword(lambda p, col, tone=0, lift=0.0, thick=.030: q(p, col, tone, lift + .012, thick), -40)


def mages_guild(q):
    for p in star(0, 0, .205, .082, 5):
        q(p, 'gold', .1, 0, .036)
    q(ell(0, 0, .040, n=8), 'blue', .4, .030, .016)


def rangers_guild(q):
    q([(-.10, -.10), (0, -.15), (.10, -.06), (.115, .06), (.10, .18)][:], 'green', .1, 0, .026), q([(-.10, -.10), (.10, .18), (-.03, .15), (-.115, .03)], 'leaf', 0, 0, .026)
    q(rect(-.02, .0, .012, .36, -36), 'cream', 0, .026, .008), q([(-.155, -.13), (-.10, -.165), (-.115, -.10)], 'cream', -.1, .010, .020)


SIGNS = {  # the board's outline, the colour of its field, how light
    'baker': ('oct', 'field', -.55), 'provisioner': ('rect', 'green', -.1), 'butcher': ('rect', 'red', -.15), 'jeweler': ('round', 'purple', -.25), 'bowyer': ('arch', 'green', -.2), 'weaver': ('arch', 'blue', -.2),
    'cooper': ('round', 'field', -.6), 'mason': ('rect', 'ink', .15), 'scribe': ('arch', 'red', -.25), 'dyer': ('rect', 'cream', -.05), 'tanner': ('oct', 'cream', -.05), 'stables': ('shield', 'field', -.1),
    'jail': ('rect', 'ink', 0), 'barracks': ('shield', 'blue', -.25), 'armoury': ('shield', 'field', -.25), 'brothel': ('round', 'cream', -.15), 'trader_yard': ('arch', 'red', -.3), 'shipwright': ('oct', 'blue', -.15),
    'smelter': ('rect', 'ink', -.1), 'smokehouse': ('oct', 'ink', .1), 'fighting_pit': ('shield', 'red', -.3), 'warehouse': ('oct', 'blue', -.3), 'temple': ('round', 'blue', -.05),
    'inn_tavern': ('arch', 'green', -.3), 'bank': ('round', 'green', -.25), 'blacksmith': ('oct', 'red', -.35), 'carpenter': ('rect', 'cream', -.15), 'tailor': ('round', 'cream', -.08), 'alchemist': ('arch', 'ink', .1),
    'general_store': ('rect', 'cream', -.02), 'fishmonger': ('oct', 'blue', .0), 'healer': ('arch', 'green', .1), 'warriors_guild': ('shield', 'red', -.2), 'mages_guild': ('round', 'ink', .15), 'rangers_guild': ('shield', 'crust', -.1)}

def parts(trade):
    """The pieces of a trade's symbol, each against the clock: [(points, colour, tone, lift, thickness)]."""
    global _R
    _R = np.random.default_rng(sum(map(ord, trade)))
    out = []

    def q(points, col, tone=0.0, lift=0.0, thick=.030):
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
        out.append(([(a * .98, b * .98) for a, b in (points if area > 0 else points[::-1])], col, tone, lift, thick))
    globals()[trade](q)
    return out
