"""Woods, bushes and a worn road round a set for the pictures of look.py. Never part of a set or of the game."""
import math
from setkit.core import M, PARTS, R, add, build, part, trim_unseen
from setkit.build import beam, flat, lathe, rock
from setkit.outside import foliage


def pine(x, z, s):
    lean = R.uniform(-2, 2)
    tint = R.uniform(.55, .95)
    mat = M.needles.tinted(tint, tint * R.uniform(.92, 1.02), tint * .9)
    n, h = R.choice([6, 7, 8]), 6.2 * s
    lathe([(.17 * s, -.2), (.13 * s, 2 * s)], (x, 0, z), M.bark, 6, cap=False)
    for i in range(n):
        y, r = (.9 + i * (h - 1.0) / n) * 1.0, (1.75 * (1 - i / n) ** .85 + .22) * s
        seg = 11
        v = [(x + lean * .01 * y, y + r * .95 + .35 * s, z)]
        for k in range(seg * 2):  # a ragged skirt: long and short boughs
            a, q = k * math.pi / seg + i * .7, r * (R.uniform(.9, 1.12) if k % 2 else R.uniform(.55, .7))
            v.append((x + math.cos(a) * q, y - (.26 * r if k % 2 else -.05 * r) + R.uniform(-.05, .05), z - math.sin(a) * q))
        f, uv = [], []
        for k in range(seg * 2):
            j = (k + 1) % (seg * 2)
            f.append([0, 1 + k, 1 + j])
            uv += [(k * .13, 1.0), (k * .13 - .06, 0), (k * .13 + .07, 0)]
        add(v, f, uv, mat.pick())


def broadleaf(x, z, s, mat):
    beam((x, -.1, z), (x + .2 * s, 2.6 * s, z), .26 * s, .26 * s, M.bark, sag=.05)
    for i in range(7):
        a = i * .9
        foliage(x + .2 * s + math.cos(a) * .85 * s * (i > 0), (2.9 + .45 * math.sin(i * 2.1)) * s, z + math.sin(a) * .85 * s * (i > 0), .95 * s, 90, mat, .8, .2 * s)


def around(w, d):
    R.seed(77)
    with part('base'):
        road = lambda x, z: abs(z - (d + 2.6 + .5 * math.sin(x * .35))) < 1.7
        for _ in range(900):  # worn ground: patches of earth, leaves and grass with ragged outlines
            x, z = R.uniform(-22, w + 24), R.uniform(-20, d + 26)
            if -1 < x < w + .4 and -1 < z < d + .3:
                continue
            on = road(x, z)
            m = R.choice([M.forest_floor.tinted(.40, .40, .36), M.dirt.tinted(.34, .33, .30), M.turf.tinted(.55, .55, .42), M.grass.tinted(.40, .42, .34)]) if not on else R.choice([M.dirt.tinted(.36, .32, .29), M.mud.tinted(.42, .38, .34), M.gravel.tinted(.30, .28, .26)])
            r, n = R.uniform(.25, .95) * (.45 if on else 1), 9
            flat([(x + math.cos(-k * 6.283 / n) * r * R.uniform(.6, 1.1), -.082 + R.uniform(0, .012), z + math.sin(-k * 6.283 / n) * r * R.uniform(.6, 1.1)) for k in range(n)], m)
        for _ in range(420):  # the road is trodden: mud, leaves and gravel lie over the stones, thickest in the wheel ruts
            x = R.uniform(-22, w + 24)
            z = d + 2.6 + .5 * math.sin(x * .35) + R.choice([-.75, .75, 0]) + R.gauss(0, .35)
            if z < d + .7:
                continue
            m, r = R.choice([M.mud.tinted(.40, .36, .32), M.dirt.tinted(.36, .32, .29), M.gravel.tinted(.32, .30, .28), M.forest_floor.tinted(.42, .38, .32)]), R.uniform(.14, .42)
            flat([(x + math.cos(-k * 6.283 / 8) * r * R.uniform(.7, 1.9), -.070 + R.uniform(0, .008), z + math.sin(-k * 6.283 / 8) * r * R.uniform(.5, .9)) for k in range(8)], m)
        for _ in range(420):
            x, z = R.uniform(-20, w + 22), R.uniform(-18, d + 24)
            if (-1 < x < w + 1 and -1 < z < d + .6) or road(x, z):
                continue
            k = R.random()
            if k < .5:
                foliage(x, .05, z, R.uniform(.14, .34), 12, M.leaves.tinted(*R.choice([(.6, .65, .4), (.8, .55, .3), (.5, .55, .35)])), .8, .13)
            elif k < .8:
                rock((x, -.05, z), R.uniform(.15, .5), M.mortar.tinted(.6, .58, .55))
        for _ in range(520):  # the woods: thick behind, open towards the street
            x, z = R.uniform(-24, w + 26), R.uniform(-22, d + 30)
            behind = min(x, z)
            if (-2.6 < x < w + 2.6 and -2.6 < z < d + 7.5) or road(x, z):
                continue
            if (x > w or z > d) and x - w < 9 and z - d < 13 and not (x < -2 or z < -2):  # nothing tall between us and the house
                continue
            if R.random() < .34:
                (broadleaf(x, z, R.uniform(.8, 1.15), M.leaves.tinted(*R.choice([(.62, .5, .3), (.75, .42, .2), (.4, .46, .28)]))) if R.random() < .13 else pine(x, z, R.uniform(.7, 1.25)))
    trim_unseen()
    for p in list(PARTS.values()):
        build(p)
