"""Small things that show somebody lives here. Fixed ones only: mugs and plates on tables are props at slots (GUIDE.md 5.3)."""
import math
from .core import CANDLE, PANE, M, R, WARM, glow, lamp
from .build import beam, box, flat, lathe, obox, rock, tube
from .models import place

BOTTLE = (((.037, 0), (.039, .115), (.018, .160), (.017, .285)), ((.040, 0), (.056, .045), (.046, .085), (.018, .125), (.018, .235)), ((.031, 0), (.033, .095), (.016, .135), (.015, .265)),
          ((.044, 0), (.062, .05), (.052, .09), (.021, .13), (.025, .20)))  # wine, flask, slim, jug: a clear neck on every one
GLASS = ((.30, .75, .42), (.85, .42, .14), (1.0, .78, .22), (.30, .52, .72), (.80, .18, .14), (.55, .62, .55))


def bottle(x, h, z, s=1.0):
    lathe([(r * s, y * s) for r, y in R.choice(BOTTLE)], (x, h, z), M.glass.tinted(*R.choice(GLASS)), 6)


LIT = [(.95, .60, .10), (1.0, .42, .06), (.75, .38, .06), (.16, .38, .10), (.80, .62, .16)]  # the lamp seen through honey, amber, brown, bottle-green, straw glass


def bottles(x, h, z, width, gap=.165, deep=.05, s=1.4, lit=.45):
    """Bottles in groups of a kind, big and small, with room between the groups and a crock here and there.
    lit: the share of them that the lamp behind shines through."""
    u = x + .05
    while u < x + width - .05:
        k = R.random()
        if k < .16:
            r = R.uniform(.075, .10)
            lathe([(r * .7, 0), (r, .05), (r * .95, .17), (r * .55, .22), (r * .7, .25)], (u + r, h, z), M.clay.tinted(R.uniform(.7, 1), R.uniform(.62, .9), R.uniform(.55, .85)), 8)
            u += r * 2 + .10
            continue
        kind, tint, n, z0 = R.choice(BOTTLE), R.choice(GLASS), R.choice([1, 1, 2, 3]), s * R.uniform(.72, 1.15)
        shine = R.choice(LIT)
        for _ in range(n):
            if u > x + width - .05:
                break
            at = (u, h, z + R.uniform(-deep, deep))
            prof = [(r * z0, y * z0) for r, y in kind]
            lathe(prof, at, glow('B', level=R.choice((.10, .17, .28)), tint=shine) if R.random() < lit else M.glass.tinted(*tint), 5)
            top = prof[-1][1]
            if R.random() < .55:  # a cork
                lathe([(.016 * z0, top - .01), (.014 * z0, top + .03)], at, M.oak.tinted(1.2, 1.0, .75), 4)
            u += gap * R.uniform(.9, 1.15)
        u += R.uniform(.10, .26)


def jars(x, h, z, width, gap=.2):
    u = x + .05
    while u < x + width:
        k = R.random()
        if k < .55:
            r = R.uniform(.05, .075)
            lathe([(r * .7, 0), (r, .04), (r * .95, .13), (r * .6, .17), (r * .75, .19)], (u, h, z + R.uniform(-.03, .03)), M.clay.tinted(R.uniform(.7, 1), R.uniform(.65, .95), R.uniform(.6, .9)), 8)
        elif k < .8:
            obox((u, h + .06, z), (.12, .12, .16), M.planks_old.tinted(.8, .65, .5), R.uniform(-15, 15))
        else:
            bottle(u, h, z)
        u += gap * R.uniform(.7, 1.3)


def flame(x, h, z, s=1.0, group='B'):
    """A small still flame that glows with its fire (the moving one is an effect in the game)."""
    lathe([(.004 * s, 0), (.022 * s, .035 * s), (.014 * s, .085 * s), (.001, .14 * s)], (x, h, z), glow(group), 5, R.uniform(0, 90))


def candle(S, x, h, z, power=0, tall=.12, group='B'):
    lathe([(.026, 0), (.024, tall), (.010, tall + .004)], (x, h, z), M.wax, 6)
    flame(x, h + tall, z, .75, group)
    if S is not None:
        S.fx('candle', (x, h + tall, z))
    if power:
        lamp(group, (x, h + tall + .16, z), power, CANDLE, .04)


def hearth_fire(S, x, h, z, r=.28, power=300, reach=None, group='A'):
    """Logs, embers and tongues of flame, with the lamp in front of them. reach: way the opening looks, game axes."""
    for i in range(5):
        a = i * 1.26 + R.uniform(-.2, .2)
        beam((x + math.cos(a) * r, h + .05, z + math.sin(a) * r), (x - math.cos(a) * r * .4, h + .16 + .02 * i, z - math.sin(a) * r * .4), .085, .085, M.bark.tinted(.45, .35, .3), sag=0)
    for i in range(7):
        rock((x + R.uniform(-r, r) * .8, h + .03, z + R.uniform(-r, r) * .8), .10, glow(group, level=.22, shown=(.20, .075, .03)))
    d = reach or (1, 0, 0)
    lamp(group, (x + d[0] * .30, h + .45, z + d[2] * .30), power * .26, WARM, .14, always=True)
    lamp(group, (x + d[0] * .55, h + .62, z + d[2] * .55), power * .26, WARM, .6, 'AREA', to=(d[0], .22, d[2]), note=False)
    lamp(group, (x + d[0] * 1.5, h + 1.0, z + d[2] * 1.7), power * .17, WARM, .6, note=False)  # what comes back onto the stones
    lamp(group, (x + d[0] * 3.2, h + 1.7, z + d[2] * 3.2), power * .22, WARM, .8, note=False)  # and into the room
    if S is not None:
        S.fx('flame', (x, h + .1, z), round(r * 1.8, 2))
        S.fx('embers', (x, h + .2, z))


def plane_to_camera(x, h, z, w, high, mat):
    """A standing plane that looks at the camera (for painted flames and smoke)."""
    from .core import add
    k = math.sqrt(.5) * w / 2
    add([(x - k, h, z + k), (x + k, h, z - k), (x + k, h + high, z - k), (x - k, h + high, z + k)], [[0, 1, 2, 3]], [(0, 0), (1, 0), (1, 1), (0, 1)], mat)


def painted_fire(x, h, z, s=1.0):
    """Preview only: what the game's `flame` effect will do. Tongues in three colours, each inside the one before."""
    from .core import add, flat_light
    rand = __import__('random').Random(5)
    tongues = [(q, high * rand.uniform(.9, 1.1), w) for q, high, w in ((-.34, .36, .20), (-.21, .62, .27), (-.03, .84, .34), (.17, .66, .28), (.32, .42, .20))]
    for k, (col, power, size) in enumerate((((1, .12, .0), 1.0, 1.0), ((1, .27, .004), 1.7, .72), ((1, .50, .02), 2.3, .46))):
        v, f, up, n = [], [], [], 9
        for i, (q, high, w) in enumerate(tongues):
            bend, first = (-1) ** i * .11 * high, len(v)
            for side in (-1, 1):
                for j in range(n + 1):
                    t = j / n if side < 0 else 1 - j / n
                    wide = w * size * (1 - t) ** .8 * min(1, (t + .02) * 4.2) ** .6
                    r_ = q * (1 - .12 * k) + bend * math.sin(t * 3.6) * size + side * wide * .5
                    up.append(t)
                    out = .012 * k + .004 * i
                    v.append((x + (r_ * .707 + out * .6) * s, h + (high * size ** .8 * t + out) * s, z + (-r_ * .707 + out * .6) * s))
            f.append([first + m for m in range(2 * n + 2)][::-1])
        add(v, f, [(.5, up[j]) for g in f for j in g], flat_light('look_flame_%d' % k, col, power))


def painted_smoke(x, h, z, high=5.0):
    from .core import painted
    for i in range(3):
        plane_to_camera(x + .1 * i, h - .1, z + .15 * i, high * .55, high * (1 - .12 * i), painted('look_smoke', 'smoke'))


def rug(x, z, w, d, h=.012, tint=(.62, .5, .48), edge=(.40, .30, .16)):
    """A woven rug with a border, a fringe on its short ends and a few folds."""
    from .core import add
    n, k = max(4, round(w / .3)), max(4, round(d / .3))
    fold = [R.uniform(0, .016) for _ in range(n + 1)]
    for part_, (x0, x1, z0, z1), m in (('in', (x - w / 2 + .13, x + w / 2 - .13, z - d / 2 + .13, z + d / 2 - .13), M.carpet.tinted(*tint)),):
        v = [(x0 + (x1 - x0) * i / n, h + .006 + fold[i] * (1 + math.sin(j * 1.3)) * .5, z0 + (z1 - z0) * j / k) for j in range(k + 1) for i in range(n + 1)]
        f = [[j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1] for j in range(k) for i in range(n)]
        add(v, f, [(v[q][0] / 2, v[q][2] / 2) for g in f for q in g], m.pick(), True)
    e = M.cloth.tinted(*edge)
    for a, b, c, g in ((x - w / 2, x + w / 2, z - d / 2, z - d / 2 + .14), (x - w / 2, x + w / 2, z + d / 2 - .14, z + d / 2), (x - w / 2, x - w / 2 + .14, z - d / 2 + .14, z + d / 2 - .14), (x + w / 2 - .14, x + w / 2, z - d / 2 + .14, z + d / 2 - .14)):
        flat([(a, h + .013, g), (b, h + .013, g), (b, h + .013, c), (a, h + .013, c)], e)
    n = int(d / .07)
    for s in (-1, 1):
        for i in range(n):
            q, zz = x + s * w / 2, z - d / 2 + (i + .5) * d / n
            flat([(min(q, q + s * .09), h, zz + .012), (max(q, q + s * .09), h, zz + .02), (max(q, q + s * .09), h, zz - .008), (min(q, q + s * .09), h, zz - .012)], M.canvas.tinted(.8, .7, .5))


def candle_ring(S, x, h, z, r=.55, n=8, power=60, top=.8):
    """An iron hoop with candles, hung from the ceiling."""
    iron = M.iron.tinted(.4, .38, .36)
    pts = [(x + math.cos(i * math.tau / 16) * r, h, z + math.sin(i * math.tau / 16) * r) for i in range(17)]
    tube(pts, .022, iron, 5)
    for i in range(4):
        a = i * math.pi / 2 + .4
        tube([(x + math.cos(a) * r, h, z + math.sin(a) * r), (x, h + top, z)], .008, iron, 3)
    for i in range(n):
        a = i * math.tau / n
        candle(None, x + math.cos(a) * r, h + .02, z + math.sin(a) * r, 0, .10)
    lamp('B', (x, h - .25, z), power, CANDLE, .4)


def mug_row(x0, x1, h, z, n):
    """Tankards hanging from hooks under a beam."""
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .5) / n + R.uniform(-.03, .03)
        lathe([(.045, 0), (.05, .05), (.043, .11)], (x, h - .15, z), M.copper if i % 3 == 0 else M.oak.tinted(.7, .6, .5), 7, 0, R.uniform(-14, 14))
        tube([(x, h, z), (x, h - .05, z)], .006, M.iron, 3)


def herbs(x, h, z, s=1.0):
    """A bunch drying upside down."""
    tint = R.choice([(.75, .85, .5), (.9, .8, .5), (.65, .7, .45), (.8, .6, .7)])
    for i in range(6):
        a = i * 1.05
        flat([(x + math.cos(a) * .015, h, z + math.sin(a) * .015), (x + math.cos(a - .5) * .07 * s, h - .30 * s, z + math.sin(a - .5) * .07 * s),
              (x + math.cos(a) * .10 * s, h - .36 * s, z + math.sin(a) * .10 * s), (x + math.cos(a + .5) * .07 * s, h - .28 * s, z + math.sin(a + .5) * .07 * s)][::-1], M.leaves.tinted(*tint))
    lathe([(.022, 0), (.022, .05)], (x, h - .07, z), M.rope, 5)


def logs_pile(x, h, z, wide, high, deep=.42, along='x', r=.062):
    """Split logs stacked with their ends to the viewer. along 'x': the ends look south; 'z': they look east."""
    rows = int(high / (r * 1.75))
    for j in range(rows):
        n = int(wide / (r * 2.05)) - (j % 2)
        for i in range(n):
            u = (i + .5 + (j % 2) * .5) * r * 2.05 + R.uniform(-.006, .006)
            y, k = h + r + j * r * 1.75, R.uniform(.82, 1.05)
            if along == 'x':
                q = (x + u, y, z)
                lathe([(r * k, 0), (r * k, deep + R.uniform(-.05, .02))], q, M.bark, 6, 0, 90, cap=False)
                e = (x + u, y, z + deep)
            else:
                q = (x, y, z + u)
                lathe([(r * k, 0), (r * k, deep + R.uniform(-.05, .02))], q, M.bark, 6, 90, 90, cap=False)
                e = (x + deep, y, z + u)
            lathe([(r * k * .97, -.03), (r * k * .97, -.02)], e, M.table.tinted(1.0, .85, .65), 6, 0 if along == 'x' else 90, 90)


def coat(x, h, z, colour=(.45, .3, .2), ax='x', long=.85):
    """A cloak on a peg. ax 'x': on the west wall (looks east); 'z': on the north wall."""
    n = 5
    row = []
    for y, w, d in ((0, .05, .07), (-.12, .13, .11), (-long * .6, .19, .12), (-long, .23, .14)):
        row.append([((i / (n - 1) - .5) * 2 * w, y + R.uniform(-.015, .015), d * (.55 + .45 * (i % 2)) + R.uniform(-.01, .01)) for i in range(n)])
    from .core import add
    v = [((x + c, h + b, z - a) if ax == 'x' else (x + a, h + b, z + c)) for r in row for a, b, c in r]
    f, uv = [], []
    for j in range(3):
        for i in range(n - 1):
            q = [(j + 1) * n + i, (j + 1) * n + i + 1, j * n + i + 1, j * n + i]
            f.append(q)
            uv += [(i * .1, -(j + 1) * .3), (i * .1 + .1, -(j + 1) * .3), (i * .1 + .1, -j * .3), (i * .1, -j * .3)]
    add(v, f, uv, M.cloth.tinted(*colour).pick(), True)


def picture(ax, at, u, h, w, hi, mat, frame=None):
    """A framed map or notice on a wall: ax 'z' north wall (looks south), 'x' west wall (looks east)."""
    put = (lambda a, b, d: (a, b, at + d)) if ax == 'z' else (lambda a, b, d: (at + d, b, a))
    q = [put(u - w / 2, h, .03), put(u + w / 2, h, .03), put(u + w / 2, h + hi, .03), put(u - w / 2, h + hi, .03)]
    flat(q if ax == 'z' else q[::-1], mat)
    for a, b in ((h, 0), (h + hi, 0)):
        beam(put(u - w / 2 - .03, a, .035), put(u + w / 2 + .03, a, .035), .04, .06, frame or M.oak, sag=0)
    for a in (u - w / 2, u + w / 2):
        beam(put(a, h, .035), put(a, h + hi, .035), .06, .04, frame or M.oak, sag=0)


def lantern(S, x, h, z, power=20, s=1.0, group='B', hang=0.0, note=True):
    """A standing or hanging iron lantern with a lit core."""
    k = .075 * s
    for y in (0, .24 * s):
        obox((x, h + y + .012, z), (k * 2.3, .024, k * 2.3), M.iron.tinted(.4, .38, .36))
    lathe([(k * 1.25, 0), (.02 * s, .09 * s), (.012, .12 * s)], (x, h + .264 * s, z), M.iron.tinted(.4, .38, .36), 4, 45, smooth=False)
    for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        beam((x + a * k, h, z + b * k), (x + a * k, h + .25 * s, z + b * k), .016, .016, M.iron.tinted(.4, .38, .36))
    obox((x, h + .125 * s, z), (k * 1.5, .19 * s, k * 1.5), glow(group, shown=PANE))
    if hang:
        tube([(x, h + .37 * s, z), (x, h + .37 * s + hang, z)], .008, M.iron, 3)
    if power:
        lamp(group, (x, h - .12 if hang else h + .45 * s, z), power, CANDLE, .07, note=note)


def string_lights(points, n=14, sag=.22, group='B'):
    """Small lamps on a cord from point to point."""
    for p, q in zip(points, points[1:]):
        c = []
        for i in range(n + 1):
            t = i / n
            c.append(tuple(a + (b - a) * t - (sag * 4 * t * (1 - t) if k == 1 else 0) for k, (a, b) in enumerate(zip(p, q))))
        tube(c, .011, M.beam.tinted(.4, .34, .3), 3)
        for x, h, z in c[1::2]:
            lathe([(.012, -.10), (.040, -.065), (.030, -.015)], (x, h, z), glow(group), 4)


def dog(x, h, z, turn=0):
    """A dog sitting up, begging: its nose looks along +x before the turn."""
    from .build import turned
    import numpy as np
    T = turned(turn)
    p = lambda a, b, c: tuple(np.array((x, h, z)) + T @ np.array((a, b, c)))
    fur, pale, dark = M.dirt.tinted(1.05, .72, .42), M.dirt.tinted(1.5, 1.32, 1.05), M.dirt.tinted(.30, .20, .14)
    tube([p(-.24, .13, 0), p(-.20, .15, 0), p(-.10, .22, 0), p(.02, .34, 0), p(.08, .46, 0), p(.10, .54, 0)], (.06, .17, .185, .15, .115, .08), fur, 9)   # back and chest
    tube([p(.09, .20, 0), p(.135, .32, 0), p(.15, .45, 0)], (.05, .085, .05), pale, 7)
    for c_ in (-1, 1):
        tube([p(-.06, .16, c_ * .12), p(.05, .07, c_ * .15), p(.17, .035, c_ * .14)], (.10, .075, .035), fur, 6)   # haunch and hind paw
        tube([p(.11, .32, c_ * .075), p(.15, .15, c_ * .075), p(.16, .03, c_ * .075), p(.22, .025, c_ * .075)], (.055, .040, .036, .028), pale, 6)   # forelegs
        tube([p(.07, .70, c_ * .065), p(.045, .73, c_ * .12), p(.05, .66, c_ * .165), p(.06, .57, c_ * .165)], (.035, .045, .045, .012), dark, 5)   # ears that hang
        rock(p(.215, .665, c_ * .048), .026, dark)
    tube([p(.0, .60, 0), p(.05, .63, 0), p(.12, .645, 0), p(.19, .63, 0), p(.23, .60, 0)], (.05, .105, .115, .085, .05), fur, 9)   # head
    tube([p(.18, .605, 0), p(.27, .59, 0), p(.33, .585, 0)], (.062, .050, .034), pale, 7)
    rock(p(.345, .60, 0), .042, dark)
    tube([p(-.22, .07, 0), p(-.36, .06, .06), p(-.44, .10, .16), p(-.43, .16, .22)], (.05, .042, .035, .012), fur, 6)
