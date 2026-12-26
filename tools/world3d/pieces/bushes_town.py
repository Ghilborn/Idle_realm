"""Bushes and beds with leaves you can see and blossoms that are modelled (stages/stage_2.md, S2-37 for S2-29).

  python3 -I tools/world3d/pieces/bushes_town.py

Needs numpy only; run trees_town.py and leaves_town.py first: this one takes their maker and their picture of twigs. Writes
assets/world3d/pieces/<id>.glb, two levels each, and data/world3d/pieces/bushes_town.json: tr_bush_bloom, tr_bush_green (about 1.2 units wide) and tr_bush_group (three grown together), tr_bed_rose, tr_bed_white and
tr_bed_tall (about 0.6, for beds along a kerb; the tall one stands behind). A blossom is petals, about 24 triangles, with their colour in their corners (layer 54 for leaf.gdshader).
"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import trees_town as T

PETAL = 54
ROSES = ((.80, .17, .28), (.90, .34, .42), (.62, .055, .12), (.93, .52, .56))
WHITES = ((.90, .89, .82), (.92, .86, .76))


def blossom(s, c, way, r, colour, q, near, heart=(.80, .55, .12), simple=False):
    """An open rose: two rings of petals that rise to their tips, a heart. colour: linear."""
    way = T.unit(way)
    x = T.unit(np.cross(way, [.3, .1, .9]))
    y = np.cross(way, x)
    turn = q.uniform(0, math.tau)
    colour = np.array(colour) * q.uniform(.90, 1.06)
    rings = ((5, 1.0, .10, .34, 1.0), (5, .62, .16, .52, .80)) if near and not simple else ((5, 1.0, .12, .30, .94),)
    for ring, (many, wide, low, high, dark) in enumerate(rings):
        for i in range(many):
            a = turn + (i + ring * .5) * math.tau / many
            d, e = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
            foot = c + way * r * low * .3
            tip = c + d * r * wide + way * r * high * q.uniform(.8, 1.1)
            mid = c + d * r * wide * .66 + way * r * low * 1.3
            half = r * wide * .56
            p = [foot, mid - e * half, tip - e * half * .45, tip + e * half * .45, mid + e * half]
            tone = np.array([[.42], [.86], [1.10], [1.10], [.86]]) * dark
            n = T.unit(way * .9 + d * .35)
            if not near:  # (from afar a petal is a kite, two triangles)
                side = c + d * r * wide * .80 + way * r * high * .8
                s.add([foot, side - e * half * 1.05, c + d * r * wide * 1.08 + way * r * high, side + e * half * 1.05], np.tile(n, (4, 1)), np.tile([.5, .5], (4, 1)), np.tile([.012, q.random()], (4, 1)), np.c_[np.minimum(colour * tone[[0, 1, 2, 4]], 1), np.full(4, PETAL)], [(0, 1, 2), (0, 2, 3)])
                continue
            if ring:  # (the inner petals: one triangle each)
                s.add([foot, mid - e * half, mid + e * half], np.tile(n, (3, 1)), np.tile([.5, .5], (3, 1)), np.tile([.012, q.random()], (3, 1)), np.c_[np.minimum(colour * tone[[0, 2, 2]], 1), np.full(3, PETAL)], [(0, 1, 2)])
                continue
            s.add(p, np.tile(n, (5, 1)), np.tile([.5, .5], (5, 1)), np.tile([.012, q.random()], (5, 1)), np.c_[np.minimum(colour * tone, 1), np.full(5, PETAL)], [(0, 1, 2), (0, 2, 3), (0, 3, 4)])
    p = [c + way * r * .42] + [c + (x * math.cos(a) + y * math.sin(a)) * r * .20 + way * r * .22 for a in np.arange(4) * math.tau / 4]
    s.add(p, np.tile(way, (5, 1)), np.tile([.5, .5], (5, 1)), np.tile([.012, .5], (5, 1)), np.tile(np.r_[np.array(heart), PETAL], (5, 1)), [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)] if near else [(1, 2, 3), (1, 3, 4)])


def bush(seed, level, wide, high, heaps, twigs, twig, blossoms=0, bloom=.055, colours=ROSES, hue=.26, bright=.74, simple=False):
    """Heaps of twigs of unequal size, long shoots here and there, blossoms where the sun reaches."""
    s, q, near = T.Shape(), random.Random(seed), level == 0
    tips = []  # where a blossom can sit: on the end of a twig
    clouds = []
    for i in range(heaps):
        a = i * math.tau / heaps + q.uniform(-.35, .35)
        r = wide * q.uniform(.24, .34)
        clouds.append((np.array([math.cos(a) * wide * .27, high * q.uniform(.30, .46), math.sin(a) * wide * .27]), r))
    clouds.append((np.array([q.gauss(0, .05) * wide, high * .66, q.gauss(0, .05) * wide]), wide * .29))
    open_ = T.openness([(c, r * .8) for c, r in clouds], 1.6 / wide)
    for c, r in clouds if near else ():  # (the leaves hide them from afar)
        T.tube(s, [np.array([c[0] * .15, -.04, c[2] * .15]), c * [.6, .55, .6], c], wide * .016, wide * .006, 3, .4, (.62, .52, .44), layer=T.BARK)
    if not near:
        twigs, twig, blossoms = int(twigs * .36), twig * 1.52, int(blossoms * .7)

    def light(p, c, r, v):
        side = np.clip(((p - c) / r @ T.LIGHTER + .75) / 1.65, 0, 1)
        whole = np.clip((p / [wide * .5, high, wide * .5]) @ T.LIGHTER * .5 + .35, 0, 1)
        return float(np.clip((.55 * (float(open_(p + v * .03)[0]) * 1.5 - .42) + .45 * whole) * (.10 + 1.15 * side ** 1.4) * 1.5, .03, 1))
    weight = sum(r ** 2 for _, r in clouds)
    for ci, (c, r) in enumerate(clouds):
        many = round(twigs * r ** 2 / weight)
        for i in range(many):
            h = 1 - 1.55 * (i + .5) / many
            a = i * 2.39996 + ci * 1.7
            v = np.array([math.cos(a) * math.sqrt(max(0, 1 - h * h)), h, math.sin(a) * math.sqrt(max(0, 1 - h * h))])
            deep = q.choices((q.uniform(.80, 1.02), q.uniform(1.06, 1.26), q.uniform(.45, .75)), (.62, .16, .22))[0]
            p = c + v * r * deep * [1, .92, 1] - v * twig * .28
            p[1] = max(p[1], twig * .28)
            grow = T.unit(v + [q.gauss(0, .35), .35 + q.gauss(0, .3), q.gauss(0, .35)])
            face = T.unit(v * .6 + [q.gauss(0, .5), .5 + q.gauss(0, .3), q.gauss(0, .5)] + T.CAM * (.6 if h > .4 else 0))
            l = light(p + v * .05, c, r, v) * (.25 + .75 * np.clip((deep - .45) / .5, 0, 1)) * q.uniform(.92, 1.06)
            tint = np.array([min(1, l * 1.1 + .03), np.clip(hue + (ci * .618 % 1 - .5) * .16 + q.gauss(0, .07) + .42 * (l - .5), 0, 1), bright * q.uniform(.9, 1.08)])
            if deep > .9 and h > .05:
                tips.append((p + grow * twig * .30, T.unit(grow * .8 + v * .6 + T.CAM * .55), l))
            T.sprig(s, p, twig * q.uniform(.86, 1.16), face, grow, tint, q.choice((0, 1, 2, 4, 5)) if near else q.choice((7, 8)), q)
    if blossoms and tips:
        places = T.far_apart([t[0] for t in tips], blossoms, q)
        for p in places:
            _, way, l = min(tips, key=lambda t: np.linalg.norm(t[0] - p))
            size = bloom * q.choice((.62, .80, .95, 1.05, 1.22)) * (1 if near else 1.08)
            way = T.unit(way + [q.gauss(0, .28), q.gauss(0, .15), q.gauss(0, .28)] + T.CAM * (0 if near else .55))
            blossom(s, p, way, size, np.array(q.choice(colours)) * (.62 + .38 * min(1, l * 1.6)), q, near, simple=simple)
    return s


def spires(seed, level, wide, many, high, colours=((.30, .20, .62), (.44, .30, .74), (.62, .34, .66))):
    """Tall flowers for the back of a bed: leaves at the foot, spires of small bells, the lowest open widest."""
    q, near = random.Random(seed), level == 0
    s = bush(seed, level, wide, high * .42, 3, 46, .24, hue=.30, bright=.78)
    for i in range(many):
        a, r = i * 2.39996, wide * .30 * math.sqrt((i + .5) / many)
        foot = np.array([math.cos(a) * r, high * .12, math.sin(a) * r])
        tip = foot * [1.5, 1, 1.5] + [0, high * q.uniform(.66, .92), 0]
        T.tube(s, [foot, (foot + tip) / 2 + [q.gauss(0, .01), 0, q.gauss(0, .01)], tip][::1 if near else 2], .009, .004, 3, .7, (.22, .40, .12), layer=PETAL)
        colour, rows = np.array(q.choice(colours)), 7 if near else 5
        for j in range(rows):
            t = (j + .5) / rows
            c = foot + (tip - foot) * (.40 + .60 * t)
            for k in range(3 if near else 2):
                b = j * 1.1 + k * math.tau / 3 if near else j * .7 + k * math.pi
                d = np.array([math.cos(b), -.15 + t * .5, math.sin(b)])
                e = T.unit(np.cross(d, [0, 1, 0]))
                size = (.052 - .034 * t) * (1 if near else 1.45)
                p = [c, c + d * size - e * size * .62, c + d * size * 1.25 + [0, -size * .3, 0], c + d * size + e * size * .62]
                s.add(p, np.tile(T.unit(d + [0, .6, 0]), (4, 1)), np.tile([.5, .5], (4, 1)), np.tile([.03, q.random()], (4, 1)), np.c_[np.outer([.55, 1, 1.12, 1], colour) * q.uniform(.85, 1.1), np.full(4, PETAL)], [(0, 1, 2), (0, 2, 3)])
    return s


def group(seed, level):
    """Three bushes grown into each other, a few blossoms at their feet: no ball on a lawn."""
    out = T.Shape()
    for i, (x, z, d) in enumerate(((-.16, -.18, dict(wide=1.05, high=1.02, heaps=5, twigs=190, twig=.38, hue=.24, bright=.74)),
                                   (.46, .10, dict(wide=.78, high=.66, heaps=4, twigs=110, twig=.33, hue=.36, bright=.84)),
                                   (-.30, .48, dict(wide=.66, high=.50, heaps=3, twigs=84, twig=.27, blossoms=12, bloom=.058)))):
        p, n, uv, w, c, f = bush(seed + i, level, **d).done()
        out.add(p + [x, 0, z], n, uv, w, c, f)
    return out


PIECES = {
    'tr_bush_bloom': dict(seed=11, wide=1.25, high=.95, heaps=4, twigs=230, twig=.36, blossoms=30, bloom=.070),
    'tr_bush_green': dict(seed=12, wide=1.25, high=1.05, heaps=4, twigs=260, twig=.40, hue=.30, bright=.80),
    'tr_bed_rose': dict(seed=13, wide=.62, high=.46, heaps=3, twigs=74, twig=.24, blossoms=15, bloom=.055),
    'tr_bed_white': dict(seed=14, wide=.56, high=.40, heaps=3, twigs=64, twig=.22, blossoms=16, bloom=.045, colours=WHITES, hue=.34, bright=.80, simple=True),
    'tr_bush_group': dict(make=group, seed=21),
    'tr_bed_tall': dict(make=spires, seed=15, wide=.60, many=7, high=.98),
}


def main():
    about = {}
    for i, d in PIECES.items():
        make = d.pop('make', bush)
        made = [make(level=level, **d).done() for level in (0, 1)]
        T.glb(os.path.join(T.OUT, i + '.glb'), {i: made[0], i + '_l1': made[1]})
        about[i] = {'size': [round(float(v), 2) for v in made[0][0].max(0) - made[0][0].min(0)], 'array': 'leaf', 'lod': [len(m[5]) for m in made], 'kind': i.split('_')[1]}
        print('PIECE', i, about[i]['size'], about[i]['lod'])
    with open(os.path.join(T.REPO, 'data', 'world3d', 'pieces', 'bushes_town.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(i), json.dumps(a)) for i, a in about.items()) + '\n}\n')


if __name__ == '__main__':
    main()
