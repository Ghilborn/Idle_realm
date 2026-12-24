"""Small things that show somebody lives here. Fixed ones only: mugs and plates on tables are props at slots (GUIDE.md 5.3)."""
import math
from .core import CANDLE, M, R, WARM, glow, lamp
from .build import beam, box, flat, lathe, obox, rock, tube
from .models import place

BOTTLE = (((.036, 0), (.038, .15), (.014, .21), (.014, .28)), ((.05, 0), (.055, .08), (.018, .15), (.018, .2)), ((.03, 0), (.03, .19), (.012, .23), (.012, .29)))
GLASS = ((.30, .75, .42), (.85, .42, .14), (1.0, .78, .22), (.30, .52, .72), (.80, .18, .14), (.55, .62, .55))


def bottle(x, h, z, s=1.0):
    lathe([(r * s, y * s) for r, y in R.choice(BOTTLE)], (x, h, z), M.glass.tinted(*R.choice(GLASS)), 6)


def bottles(x, h, z, width, gap=.13, deep=.05, s=1.25):
    """Bottles in groups of a kind, big and small, with room between the groups and a crock here and there."""
    u = x + .04
    while u < x + width - .05:
        k = R.random()
        if k < .16:
            r = R.uniform(.075, .10)
            lathe([(r * .7, 0), (r, .05), (r * .95, .17), (r * .55, .22), (r * .7, .25)], (u + r, h, z), M.clay.tinted(R.uniform(.7, 1), R.uniform(.62, .9), R.uniform(.55, .85)), 8)
            u += r * 2 + .06
            continue
        kind, glass, n, z0 = R.choice(BOTTLE), M.glass.tinted(*R.choice(GLASS)), R.choice([2, 2, 3, 4]), s * R.uniform(.85, 1.15)
        for _ in range(n):
            if u > x + width - .05:
                break
            lathe([(r * z0, y * z0) for r, y in kind], (u, h, z + R.uniform(-deep, deep)), glass, 6)
            u += gap * R.uniform(.85, 1.1)
        u += R.uniform(.05, .17)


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
        rock((x + R.uniform(-r, r) * .8, h + .03, z + R.uniform(-r, r) * .8), .10, glow(group, level=.22))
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
    """Preview only: what the game's `flame` effect will do."""
    from .core import painted
    for i, (a, b, k) in enumerate(((0, 0, 1.0), (.10, .12, .72), (-.12, -.06, .78), (.02, -.14, .6), (.05, .05, .9))):
        plane_to_camera(x + a * s, h + .02 * i, z + b * s, .50 * s * k, .80 * s * k, painted('look_flame', 'flame'))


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
    obox((x, h + .125 * s, z), (k * 1.5, .19 * s, k * 1.5), glow(group))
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
        tube(c, .007, M.rope, 3)
        for x, h, z in c[1:-1:2]:
            lathe([(.008, -.07), (.026, -.045), (.02, -.01)], (x, h, z), glow(group), 5)


def dog(x, h, z, turn=0):
    """A dog asleep on its blanket, curled up."""
    from .build import turned
    import numpy as np
    T = turned(turn)
    p = lambda a, b, c: tuple(np.array((x, h, z)) + T @ np.array((a, b, c)))
    fur = M.dirt.tinted(.62, .42, .26)
    for i in range(6):  # a patched blanket
        obox(p(-.36 + .36 * (i % 3), .012, -.19 + .38 * (i // 3)), (.36, .022, .38), M.cloth.tinted(*((.50, .20, .16), (.34, .30, .24), (.42, .26, .14))[(i * 2 + i // 3) % 3]), turn)
    def ball(a, b, c_, rx, ry, rz_, m=None, yaw=0):  # an egg shape lying along its x
        n = 5
        pr = [(math.sin(math.pi * i / n) * 1.0, -math.cos(math.pi * i / n)) for i in range(n + 1)]
        from .core import add, solid
        seg = 9
        v, f, uv = [], [], []
        for r_, y_ in pr:
            for k in range(seg):
                t = k * math.tau / seg
                q = np.array((y_ * rx, math.cos(t) * r_ * ry, math.sin(t) * r_ * rz_)) @ turned(yaw).T
                v.append(p(*(q + np.array((a, b, c_)))))
        for i in range(n):
            for k in range(seg):
                j = (k + 1) % seg
                f.append([i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j, i * seg + j][::-1])
                uv += [(k * .05, i * .05), (k * .05, i * .05 + .05), (k * .05 + .05, i * .05 + .05), (k * .05 + .05, i * .05)]
        add(v, f, uv, solid(m or fur), True)
    dark = M.dirt.tinted(.27, .18, .12)
    ball(0, .12, 0, .31, .12, .20)            # body
    ball(-.20, .13, .06, .15, .13, .15)       # haunch
    ball(.24, .12, .13, .12, .085, .09, yaw=-35)   # head
    ball(.33, .085, .20, .07, .045, .05, dark, -35)  # muzzle
    ball(.21, .16, .20, .06, .03, .05, dark, -80)    # ears
    ball(.27, .17, .07, .06, .03, .05, dark, 10)
    tube([p(-.32, .06, .10), p(-.26, .05, .24), p(-.08, .045, .30), p(.06, .04, .28)], (.035, .032, .025, .010), fur, 5)
    ball(.10, .05, .22, .12, .035, .035, yaw=-15)   # a paw
