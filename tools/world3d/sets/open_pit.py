"""The fighting pit: no house, an open ring under the sky. A palisade behind, a low fence to the street, a gate with a horned skull. Sand in the ring, plank stands on two sides, the beer stall in the corner.

The owner about the refused one: an open air pit with fences, no house.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   # # # # # # # # # # # # # # #     # palisade north and west, low fence south and east
  1   # w w . t t t t t t t . k k #     t w stands of planks, two steps high   k kegs under an awning
  2   # . . . t t t t t t t . . . #
  3   # . . . . . . . . . . B B B #     B the bar
  4   # t t . r r r r r r r . . . #     r the ring's fence
  5   # t t . r . . . . . r . . . #
  6   # t t . r . . . . . r . G . #     G gambling table
  7   # t t . r . . . . . r . . . #
  8   # t t . r . . . . . r . . . #
  9   # t t . r . . . . . r . T . #     T round table
 10   # t t . r r r / r r r . . . #     / the ring's gate
 11   # . . . . . . . . . . . . . #
 12   # d d . . . . . . . . . b b #     d dummy  b barrels, crates
 13   # # # # # D # # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import greens, sign  # noqa: E402
from setkit.bring import building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 15, 14
OAK, OLD, RED = M.oak.tinted(.80, .62, .48), M.planks_old.tinted(1.05, .78, .56), (.66, .16, .14)
TR = building('trader_yard')


def ground(S):
    with part('base'):
        flat([(.1, -.075, D - .1), (W - .1, -.075, D - .1), (W - .1, -.075, .1), (.1, -.075, .1)], M.dirt.tinted(.92, .82, .70))
        flat([(4.4, -.05, 10.6), (10.6, -.05, 10.6), (10.6, -.05, 4.4), (4.4, -.05, 4.4)], M.dirt.tinted(1.75, 1.48, 1.10))         # the ring: raked sand
        for _ in range(26):
            x, z = R.uniform(4.9, 10.1), R.uniform(4.9, 10.1)
            obox((x, -.045, z), (R.uniform(.2, .6), .012, .05), M.dirt.tinted(1.3, 1.08, .80), R.uniform(0, 180))
        for x, z, r in ((6.6, 6.4, .30), (8.6, 8.2, .22), (6.9, 6.8, .13)):                                                        # old stains
            lathe([(0, 0), (r, 0)], (x, -.040, z), M.dirt.tinted(.80, .34, .26), 9, squash=.6)
        flags(5.0, D - 1.4, 6.0, D + .2, -.06, M.mortar.tinted(.82, .74, .62), (.6, .5))
        for i in range(8):
            rock((5.5 + (-.5, .5)[i % 2] + R.uniform(-.1, .1), -.10, D + .45 + i * .28), (R.uniform(.45, .7), .09, R.uniform(.38, .5)), M.mortar.tinted(.8, .74, .66))


def palisade(a, b, high=2.15):
    """Pointed logs in a row, tied with two rails."""
    n = max(2, round(math.dist(a, b) / .27))
    for i in range(n + 1):
        x, z = (p + (q - p) * i / n for p, q in zip(a, b))
        r, y = R.uniform(.125, .15), high * R.uniform(.94, 1.05)
        lathe([(r, -.1), (r * .94, y), (0, y + .26)], (x, 0, z), M.logs.tinted(*[R.uniform(.82, 1.05) * v for v in (1.0, .86, .72)]), 6)


def rail(ax, at, a, b, high=1.0):
    """A low fence of two rails and boards towards the street."""
    n = max(2, round((b - a) / 1.55))
    p = lambda u, y: (u, y, at) if ax == 'z' else (at, y, u)
    for i in range(n + 1):
        u = a + (b - a) * i / n
        beam(p(u, -.1), p(u, high + .12), .15, .15, OAK, sag=0)
    for y in (.30, .72):
        beam(p(a, y), p(b, y), .06, .17, OLD, sag=0)
    m = round((b - a) / .30)
    for i in range(m):
        u = a + (b - a) * (i + .5) / m
        beam(p(u, .06), p(u, high * R.uniform(.90, 1.04)), .20, .035, OLD.tinted(*[R.uniform(.8, 1.05)] * 3), sag=0, up=(0, 0, 1) if ax == 'z' else (1, 0, 0))


BACK = '--plan=back' in sys.argv            # the street lies to the north: the gate is in the palisade there, the low fence runs through


def fences(S):
    with part('base'):
        palisade((.18, D - .3), (.18, .18))
        for a, b in ((.18, 3.0), (4.0, W - .2)) if BACK else ((.18, W - .2),):
            palisade((a, .18), (b, .18))
            for y in (.7, 1.6):
                beam((a + .12, y, .36), (b - .1, y, .36), .12, .08, OAK, sag=0)
        for y in (.7, 1.6):
            beam((.36, y, .3), (.36, y, D - .3), .08, .12, OAK, sag=0)
        if BACK:
            for x in (2.95, 4.05):
                lathe([(.17, -.1), (.15, 2.75), (0, 2.95)], (x, 0, .22), M.logs.tinted(.9, .78, .66), 8)
            beam((2.6, 2.45, .22), (4.4, 2.45, .22), .20, .22, M.logs.tinted(.9, .78, .66), sag=0), place('skull_mounted', 3.5, 2.28, .36, 'S', scale=.9)
    with part('front_wall'):
        rail('x', W - .2, .4, D - .5)
        if BACK:
            rail('z', D - .2, .4, W - .2)
            return
        rail('z', D - .2, .4, 4.55), rail('z', D - .2, 6.45, W - .2)
        for x in (4.55, 6.45):                                                          # the gate: two trunks, a beam, a horned skull
            lathe([(.20, -.1), (.17, 2.95), (0, 3.15)], (x, 0, D - .2), M.logs.tinted(.9, .78, .66), 8)
        beam((4.1, 2.62, D - .2), (6.9, 2.62, D - .2), .22, .24, M.logs.tinted(.9, .78, .66), sag=0)
        place('skull_mounted', 5.5, 2.42, D - .04, 'S', scale=1.15)
        for x in (4.95, 6.05):
            flat([(x - .2, 1.62, D - .05), (x + .2, 1.62, D - .05), (x + .2, 2.5, D - .05), (x - .2, 2.5, D - .05)], M.cloth.tinted(*RED)), flat([(x - .2, 1.62, D - .05), (x, 1.42, D - .05), (x + .2, 1.62, D - .05)], M.cloth.tinted(*RED))
        c.lantern(S, 4.1, 1.85, D - .12, 80, 1.2, hang=.6), c.lantern(S, 6.9, 1.85, D - .12, 80, 1.2, hang=.6)
    greens((W + .2, 2.4), (W + .2, 7.4), (1.2, D + .2), (9.6, D + .2), (12.8, D + .2))
    sign(S, 'fighting_pit', 8.2, D - .2, .0)


def stands(S):
    """Two steps of planks to sit on, along the west and the north."""
    with part('base'):
        for ax, a, b in (('x', 4.05, 10.9), ('z', 4.05, 10.9)):
            p = (lambda u, y, v: (v, y, u)) if ax == 'x' else (lambda u, y, v: (u, y, v))
            up = (1, 0, 0) if ax == 'x' else (0, 0, 1)
            for y, v in ((.44, 2.48), (.92, 1.38)):
                for dv in (-.17, .17):
                    beam(p(a, y, v + dv), p(b, y, v + dv), .31, .07, OLD.tinted(*[R.uniform(.88, 1.05)] * 3), sag=0)
                for i in range(5):
                    u = a + .15 + (b - a - .3) * i / 4
                    beam(p(u, -.08, v), p(u, y - .03, v), .26, .10, OAK, sag=0, up=(0, 0, 1) if ax == 'x' else (1, 0, 0))
            for dv in (1.78, 2.0):                                                     # the board for the feet of the upper row
                beam(p(a, .40, dv), p(b, .40, dv), .2, .05, OLD, sag=0)
        for x, z, t, turn in ((1.42, 5.2, RED, 5), (1.36, 8.6, (.30, .40, .58), -7), (2.46, 7.1, (.72, .58, .30), 4)):
            obox((x, (.99 if x < 2 else .51), z), (.50, .06, .46), M.cloth.tinted(*t), turn)
        for z, t in ((4.0, RED), (10.95, RED)):
            tube([(.62, -.1, z), (.62, 3.3, z)], .045, OAK, 6)
            flat([(.66, 3.2, z), (.66, 2.3, z), (1.75, 2.75, z)], M.cloth.tinted(*t)), flat([(1.75, 2.75, z), (.66, 2.3, z), (.66, 3.2, z)], M.cloth.tinted(*t))
    for i in range(7):
        S.piece('bench', (1, 4 + i), (2, 1), 'E'), S.piece('bench', (4 + i, 1), (1, 2), 'S')


def ring(S):
    with part('base'):
        for i in range(6):
            for x, z, way in ((5.0 + i, 4.5, 'S'), (4.5, 5.0 + i, 'E'), (10.5, 5.0 + i, 'E')) + (((5.0 + i, 10.5, 'S'),) if i not in (2, 3) else ()):
                place('home_ring_rail', x, -.08, z, way, (.95, .80, .68), scale=(.95, 1.0, 1.0))
        for x in (6.55, 8.45):
            place('home_ring_gate', x, -.08, 10.5, 'S', (.95, .80, .68), scale=1.25)
        for x, z in ((4.5, 4.5), (10.5, 4.5), (4.5, 10.5), (10.5, 10.5)):              # corner posts with a cloth
            lathe([(.12, -.1), (.11, 1.32), (0, 1.42)], (x, 0, z), M.logs.tinted(.9, .78, .66), 7), lathe([(.135, .92), (.14, 1.18)], (x, 0, z), M.cloth.tinted(*RED), 7, cap=False)
    S.piece('ring', (5, 5), (5, 5), 'S')


def tap(S):
    TR.awning(11.05, 14.25, .45, 2.0, 2.55, 2.15, RED, name='base')
    with part('base'):
        own(S, 'home_cask_rack', 12.0, 1.02, 'S', scale=.95, tag='keg'), f.barrel(S, (13, 1), at=(13.45, 1.05))
        own(S, 'sn_bar_2', 13.05, 3.35, 'S', tag='bar_counter', tint=(.92, .74, .62)), S.floors[0]['furniture'][-1].update(staff=[12, 2], use=[12, 4])
        place('mug_empty', 12.4, 1.06, 3.45), place('mug_full', 13.1, 1.06, 3.3), place('bread', 13.55, 1.06, 3.4)
        place('table_gambling', 12.6, -.05, 6.45, 0), S.piece('table', (12, 6), (1, 1), 'S'), f.stool(S, (11, 6), 0, 0, (.15, .0)), f.stool(S, (13, 6), 0, 0, (.05, .05)), f.stool(S, (12, 5), 0, 0, (.05, .1))
        f.round_table(S, (12, 9), chairs='NWE', out=.88), place('mug_full', 12.3, .80, 9.4), place('mug_empty', 12.75, .80, 9.7)
        f.barrel(S, (13, 12), at=(13.95, 12.95)), f.barrel(S, (12, 12), at=(13.25, 13.0), s=.9), f.crate(S, (11, 12), at=(12.4, 12.9), s=.7, turn=9)
        own(S, 'training_dummy', 2.0, 12.4, 'E', tag='training_dummy', scale=.95), own(S, 'home_t2_weapon_rack', 1.75, 1.05, 'S', tag='weapon_rack'), BACK or f.crate(S, (3, 1), at=(3.1, .95), s=.62, turn=-8), f.chair(S, (1, 2), 'E', 0, 0, off=(-.1, .15))
        for x, z in ((3.6, 12.6), (9.6, 12.6)):
            place('fine_brazier', x, -.05, z, 0, scale=1.1), S.piece('brazier', (int(x), int(z)), (1, 1), 'S')
        lamp('A', (7.5, 2.6, 7.2), 420, CANDLE, .4)
        for x, z, power in ((3.6, 12.4, 150), (9.6, 12.4, 150), (3.0, 2.6, 90), (12.5, 2.2, 90), (12.6, 7.6, 90)):
            lamp('B', (x, 1.5, z), power, CANDLE, .4, note=False)
        for x in (11.6, 13.7):
            c.lantern(S, x, 1.62, 2.0, 50, 1.0, hang=.35)


def make(plan, preview):
    S = Set('open_pit', W, D, 1, seed=127, storey=2.6, height=4.2, types=['fighting_pit'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [7.5, 2.2, 7.2], [7.4, .6, 6.8]
    S.solid = [list('#' * W)] + [list('#' + '.' * (W - 2) + '#') for _ in range(D - 2)] + [list('#' * W)]
    for i in range(4, 11):                              # nobody walks through the ring's fence; its gate is south
        for x, z in ((i, 4), (i, 10), (4, i), (10, i)):
            S.solid[z][x] = '.' if (x, z) == (7, 10) else '#'
    S.set_door(3, 0, (3, 1)) if BACK else S.set_door(5, 13, (5, 12))
    S.room('taproom', (11, 1, 13, 10)), S.room('guard_room', (1, 1, 3, 3)), S.room('arena', 'auto', public=True)
    for a, b in [((10, 3), (11, 3))] + [((x, 11), (x, 10)) for x in (11, 12, 13)] + [((x, 4), (x, 3)) for x in (1, 2, 3)] + [((4, 3), (3, 3))]:
        S.room_door(a, b)                               # one open yard: the corners only have names
    ground(S), fences(S), stands(S), ring(S), tap(S)
    sun()
    return S


run(make)
