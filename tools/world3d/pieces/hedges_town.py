"""The hedges of the towns: twigs of the bushes' own leaves, clipped by hand, with wood showing at the foot (stages/stage_2.md, S2-29).

  python3 -I tools/world3d/pieces/hedges_town.py

Needs numpy only; run trees_town.py and leaves_town.py first, it takes their maker and their picture of twigs. Writes assets/world3d/pieces/<id>.glb,
two levels each, and data/world3d/pieces/hedges_town.json. Every piece is one cell long and meets its neighbours at the edge of its cell, where all
have the same section: tr_bush_hedge and tr_bush_hedge_b along x, tr_bush_hedge_corner from the west (-x) to the south (+z), tr_bush_hedge_end from
the west to a round end. Hedges3D lays them.
"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import trees_town as T

HIGH, FOOT, TOP, ROUND = .96, .275, .235, .11  # units: how high, half how deep at the foot and at the top, how round its edges are
FORMS = {'straight': [((-2, 2), None)], 'corner': [((-2, 0), None), (None, (0, 2))], 'end': [((-2, .06), None)]}  # the middle lines: along x, along z


def bumps(q):
    """Where the shears went a little deep or not deep enough; nothing at the cell's edges."""
    waves = [(np.array([q.uniform(3, 8) * q.choice((-1, 1)), q.uniform(2, 6), q.uniform(3, 7)]), q.uniform(0, math.tau), q.uniform(.5, 1)) for _ in range(5)]

    def f(p):
        v = sum(a * np.sin(p @ k + o) for k, o, a in waves) / 2.4
        edge = np.clip((.5 - np.abs(p[:, [0, 2]]).max(1)) / .22, 0, 1)
        return v * edge ** 1.5 * .074
    return f


def solid(form, wavy):
    """How far outside the hedge a place lies (below 0: inside)."""
    def f(p):
        half = FOOT + (TOP - FOOT) * np.clip(p[:, 1] / HIGH, 0, 1)
        d = np.full(len(p), 9.)
        for xs, zs in FORMS[form]:
            along, across = (p[:, 0], p[:, 2]) if xs else (p[:, 2], p[:, 0])
            a, b = xs or zs
            over = np.maximum(np.maximum(a - along, along - b), 0)
            side = np.hypot(over, across)  # (a round end)
            u, v = side - half + ROUND, p[:, 1] - HIGH + ROUND
            d = np.minimum(d, np.hypot(np.maximum(u, 0), np.maximum(v, 0)) + np.minimum(np.maximum(u, v), 0) - ROUND)
        return d - wavy(p)
    return f


def skin(f, q, many):
    """Points spread evenly over the clipped faces, and which way each looks. They keep half their distance from the cell's edges, where
    the next piece begins with its own: else two twigs would stand side by side at every joint."""
    r = np.random.default_rng(q.randrange(1 << 30))
    p = r.uniform([-.5, .03, -.5], [.5, HIGH + .08, .5], (26000, 3))
    p = p[np.abs(f(p)) < .06]
    e = np.eye(3) * .01
    for _ in range(3):
        n = T.unit(np.stack([f(p + e[i]) - f(p - e[i]) for i in range(3)], 1))
        p = p - n * f(p)[:, None]
    edge = .5 - .5 * math.sqrt(2.4 / many)
    ok = (p[:, 1] > .06) & (np.abs(p[:, 0]) <= edge) & (np.abs(p[:, 2]) <= edge)
    p, n = p[ok], n[ok]
    pick = r.permutation(len(p))[:5000]
    p, n = p[pick], n[pick]
    take = T.far_apart(p, many, q)
    near = np.array([np.linalg.norm(p - t, axis=1).argmin() for t in take])
    return p[near], n[near]


def hedge(form, seed, level, twig=.265, hue=.27, bright=.80):
    s, q, near = T.Shape(), random.Random(seed), level == 0
    f = solid(form, bumps(random.Random(seed)))  # (both levels are clipped alike)
    size = {'straight': 1.0, 'corner': .96, 'end': .80}[form]
    heave = bumps(random.Random(seed))

    def light(p, n, deep):
        lump = float(heave(p[None])[0])  # (what stands out is lighter than what lies back; all four sides alike, for Hedges3D turns the pieces: the game's own sun tells them apart)
        up = np.clip(p[1] / HIGH, 0, 1)
        return float(np.clip((.31 + .41 * up ** 1.3) * (.83 + .42 * max(0, n[1])) + .15 * max(0, n[1]) ** 2 + 2.4 * lump, 0, 1) * (1 - deep))

    lines = [(np.array([x, 0, z]), way) for x, z, way in {
        'straight': [(-.34, .03, 0), (.02, -.04, 0), (.33, .02, 0)], 'corner': [(-.36, .02, 0), (.0, .0, 0), (.02, .36, 0)], 'end': [(-.33, .03, 0), (.04, -.02, 0)]}[form]]
    if near:
        for foot, _ in lines:  # stems, as thick as a wrist, that fork low
            foot = foot + [q.gauss(0, .025), 0, q.gauss(0, .025)]
            fork = foot + [q.gauss(0, .03), q.uniform(.17, .25), q.gauss(0, .03)]
            T.tube(s, [foot + [0, -.04, 0], (foot + fork) / 2 + [q.gauss(0, .012), 0, q.gauss(0, .012)], fork], .034, .024, 4, .8, (.80, .74, .66), layer=T.OAK_BARK)
            for k in range(4):
                a = k * math.tau / 4 + q.uniform(-.5, .5)
                end = fork + [math.cos(a) * q.uniform(.12, .20), q.uniform(.16, .40), math.sin(a) * q.uniform(.12, .20)]
                T.tube(s, [fork, (fork + end) / 2 + [0, -.02, 0], end], .015, .006, 3, .7, (.76, .70, .62), layer=T.OAK_BARK)
    thin = [np.array([q.uniform(-.4, .4), q.uniform(.22, .80), z]) for z in (FOOT, FOOT, -FOOT)] if form != 'corner' else [np.array([q.uniform(-.4, .1), q.uniform(.25, .8), -FOOT]), np.array([FOOT, q.uniform(.25, .8), q.uniform(-.1, .4)])]
    #  the dark inside: larger twigs deep in, so that nobody sees through
    p, n = skin(lambda v: f(v) + .115, q, round((46 if near else 16) * size))
    for a, b in zip(p, n):
        if a[1] < .24:
            continue
        face = T.unit(b + [q.gauss(0, .3), .25, q.gauss(0, .3)])
        l = light(a, b, .72)
        T.sprig(s, a, .33 * (1 if near else 1.45), face, T.unit(b + [q.gauss(0, .6), .6, q.gauss(0, .6)]), np.array([l, np.clip(hue - .10 + q.gauss(0, .04), 0, 1), bright * .8]), q.choice((0, 1, 4)) if near else q.choice((7, 8)), q)
    #  the clipped face
    p, n = skin(f, q, round((190 if near else 112) * size))
    for a, b in zip(p, n):
        hole = min(np.linalg.norm(a - t) for t in thin)
        if near and hole < .125 or a[1] < .30 and q.random() < 1.25 - a[1] * 3.6:  # (thin places: a twig and the dark show; the foot is bare)
            continue
        deep = q.uniform(.02, .075)
        loose = .30 if near else .20
        face = T.unit(b * .95 + [q.gauss(0, loose), .22 + q.gauss(0, .22), q.gauss(0, loose)])
        grow = T.unit(b * .45 + [q.gauss(0, .55), .55 + q.gauss(0, .35), q.gauss(0, .55)])
        l = light(a, b, 0) * q.uniform(.86, 1.10) * (1 - 2.2 * (deep - .02))
        l = l if near else np.clip(.5 + (l - .5) * 1.30 - .04, .04, 1)  # (from afar the top and the side must tell the clipped shape)
        tint = np.array([min(1, l * 1.12 + .02), np.clip(hue + q.gauss(0, .075) + .40 * (l - .5), 0, 1), bright * q.uniform(.88, 1.10)])
        T.sprig(s, a - b * deep * (1 if near else .7), twig * q.uniform(.84, 1.18) * (1 if near else 1.22), face, grow, tint, q.choice((0, 1, 2, 4, 5)) if near else q.choice((7, 8)), q)
    if near:
        for t in thin:  # what shows in the thin places
            a, b = skin_at(f, t)
            for k in range(3):  # bare twigs that run up the face and are lost among the leaves
                lean = T.unit(np.cross(b, [0, 1, 0])) * q.uniform(-.09, .09) + (k - 1) * .035 * T.unit(np.cross(b, [0, 1, 0]))
                low, end = a - b * .10 - lean - [0, .13, 0], a + b * .005 + lean + [0, q.uniform(.10, .17), 0]
                T.tube(s, [low, (low + end) / 2 + b * .015, end], .010, .004, 3, .8, (.80, .74, .66), layer=T.OAK_BARK)
        up = [i for i in range(len(p)) if n[i][1] > .75]
        for i in q.sample(up, min(5, len(up))):  # shoots since the last clipping
            a = p[i] + [0, q.uniform(.03, .07), 0]
            T.sprig(s, a, twig * q.uniform(.55, .75), T.unit(T.CAM + [q.gauss(0, .2), .2, q.gauss(0, .2)]), T.unit([q.gauss(0, .25), 1, q.gauss(0, .25)]), np.array([.95, min(1, hue + .28), bright * 1.12]), q.choice((0, 2, 5)), q)
    return s


def skin_at(f, p):
    p = np.array([p], float)
    e = np.eye(3) * .01
    for _ in range(4):
        n = T.unit(np.stack([f(p + e[i]) - f(p - e[i]) for i in range(3)], 1))
        p = p - n * f(p)[:, None]
    return p[0], n[0]


PIECES = {'tr_bush_hedge': ('straight', 31), 'tr_bush_hedge_b': ('straight', 47), 'tr_bush_hedge_corner': ('corner', 33), 'tr_bush_hedge_end': ('end', 34)}


def main():
    about = {}
    for i, (form, seed) in PIECES.items():
        made = [hedge(form, seed, level).done() for level in (0, 1)]
        T.glb(os.path.join(T.OUT, i + '.glb'), {i: made[0], i + '_l1': made[1]})
        about[i] = {'size': [round(float(v), 2) for v in made[0][0].max(0) - made[0][0].min(0)], 'array': 'leaf', 'lod': [len(m[5]) for m in made], 'kind': 'hedge'}
        print('PIECE', i, about[i]['size'], about[i]['lod'])
    with open(os.path.join(T.REPO, 'data', 'world3d', 'pieces', 'hedges_town.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(i), json.dumps(a)) for i, a in about.items()) + '\n}\n')


if __name__ == '__main__':
    main()
