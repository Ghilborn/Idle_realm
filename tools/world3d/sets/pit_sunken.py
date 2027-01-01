"""The sunken fighting pit: a round ring dug into the ground with a wall of logs, three steps of planks round it on the west and the north, the tap under a red awning in the east. After the approved pit (open_pit.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6
  0   # # # # # # # # # # # # # # # # #     the palisade   (a way between two stands)
  1   # r . . s s s s s . . . k k b . #     s stands  r weapon rack  k casks  b barrel
  2   # . . s s s s s s s . . . . . . #
  3   # . s s . . . . . s . . C C . . #     C the counter
  4   # s s . R R R R R . . . . . . . #     R the ring, walled all round, its gate south
  5   # s s . R R R R R . . . . . . . #
  6   # s s . R R R R R . . . . t . . #     t the table of dice
  7   # s s . R R R R R . . . . . . . #
  8   # . s . R R R R R . . . . T . . #     T a table to drink at
  9   # . . . . . G . . . . . . . . . #
 10   # d . f . . . . . f . . . c b b #     d straw soldier  f fires  c crate  b barrels
 11   # # # # # D # # # # # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30

W, D = 17, 12
P = building('open_pit', (('W, D = 15, 14', 'W, D = 17, 12'),
    ("        f.barrel(S, (13, 12), at=(13.95, 12.95)), f.barrel(S, (12, 12), at=(13.25, 13.0), s=.9), f.crate(S, (11, 12), at=(12.4, 12.9), s=.7, turn=9)\n", ""),
    ("        own(S, 'training_dummy', 2.0, 12.4, 'E', tag='training_dummy', scale=.95), own(S, 'home_t2_weapon_rack', 1.75, 1.05, 'S', tag='weapon_rack'), BACK or f.crate(S, (3, 1), at=(3.1, .95), s=.62, turn=-8), f.chair(S, (1, 2), 'E', 0, 0, off=(-.1, .15))\n", ""),
    ("        for x, z in ((3.6, 12.6), (9.6, 12.6)):\n            place('fine_brazier', x, -.05, z, 0, scale=1.1), S.piece('brazier', (int(x), int(z)), (1, 1), 'S')\n", ""),
    ("        lamp('A', (7.5, 2.6, 7.2), 420, CANDLE, .4)\n        for x, z, power in ((3.6, 12.4, 150), (9.6, 12.4, 150), (3.0, 2.6, 90), (12.5, 2.2, 90), (12.6, 7.6, 90)):", "        for x, z, power in ((12.5, 2.2, 90), (12.6, 7.6, 90)):")))
OAK, OLD, RED, BACK = P.OAK, P.OLD, P.RED, P.BACK
CX, CZ, RR = 6.5, 6.5, 2.75                      # the ring


def ground(S):
    earth, sand = M.dirt.tinted(.92, .82, .70), M.dirt.tinted(1.75, 1.48, 1.10)
    with part('base'):
        flat([(.1, -.075, D - .1), (W - .1, -.075, D - .1), (W - .1, -.075, .1), (.1, -.075, .1)], earth)
        lathe([(0, 0), (RR, 0)], (CX, -.05, CZ), sand, 20)
        for _ in range(24):
            a, r = R.uniform(0, math.tau), R.uniform(.2, RR - .5)
            obox((CX + r * math.cos(a), -.045, CZ + r * math.sin(a)), (R.uniform(.2, .55), .012, .05), M.dirt.tinted(1.3, 1.08, .80), R.uniform(0, 180))
        for x, z, r in ((5.9, 5.8, .28), (7.4, 7.0, .20), (6.2, 6.3, .12)):
            lathe([(0, 0), (r, 0)], (x, -.040, z), M.dirt.tinted(.80, .34, .26), 9, squash=.6)
        flags(5.0, D - 1.2, 6.0, D + .2, -.06, M.mortar.tinted(.82, .74, .62), (.6, .5))
        for i in range(8):
            rock((5.5 + (-.5, .5)[i % 2] + R.uniform(-.1, .1), -.10, D + .45 + i * .28), (R.uniform(.45, .7), .09, R.uniform(.38, .5)), M.mortar.tinted(.8, .74, .66))


def ring(S):
    """Short logs side by side in a circle, a rail on them, a gate to the south, red cloths."""
    n = 60
    at = lambda i, r=RR: (CX + r * math.cos(math.tau * i / n), CZ + r * math.sin(math.tau * i / n))
    gate = lambda i: 12 < i % n < 18                                                         # (a quarter turn from the east is south)
    with part('base'):
        for i in range(n):
            if not gate(i):
                x, z = at(i)
                y = .92 + R.uniform(-.04, .05)
                lathe([(.135, -.1), (.13, y), (0, y + .03)], (x, 0, z), M.logs.tinted(*[R.uniform(.82, 1.05) * v for v in (1.0, .86, .72)]), 6)
        for i in range(0, n, 3):
            if not (gate(i) or gate(i + 3) or gate(i + 1)):
                a, b = at(i), at(i + 3)
                beam((a[0], 1.0, a[1]), (b[0], 1.0, b[1]), .26, .08, OLD, sag=0)
        for i in (12, 18):
            x, z = at(i)
            lathe([(.16, -.1), (.14, 1.75), (0, 1.9)], (x, 0, z), M.logs.tinted(.9, .78, .66), 7), lathe([(.165, 1.15), (.17, 1.45)], (x, 0, z), M.cloth.tinted(*RED), 7, cap=False)
        for i in (0, 24, 30, 45, 52):
            x, z = at(i, RR + .16)
            t = math.degrees(math.atan2(math.cos(math.tau * i / n), math.sin(math.tau * i / n)))
            obox((x, .62, z), (.62, .62, .03), M.cloth.tinted(*RED), t)
    S.piece('ring', (4, 4), (5, 5), 'S')


def stands(S):
    """Three steps of planks to sit on, round the west and the north of the ring."""
    with part('base'):
        for y, r in ((.42, 3.75), (.84, 4.55), (1.26, 5.35)):
            for a0, a1 in [(math.radians(u + (v - u) * i / 4), math.radians(u + (v - u) * (i + 1) / 4)) for u, v in ARCS for i in range(4)]:
                p, q = (((CX + r * math.cos(t)), y, (CZ + r * math.sin(t))) for t in (a0, a1))
                if min(p[0], q[0], p[2], q[2]) < .55:
                    continue
                beam(p, q, .60, .07, OLD.tinted(*[R.uniform(.88, 1.05)] * 3), sag=0)
                beam((p[0], -.08, p[2]), (p[0], y - .03, p[2]), .16, .16, OAK, sag=0)
                beam((q[0], -.08, q[2]), (q[0], y - .03, q[2]), .16, .16, OAK, sag=0)
        for x, z in ((1.0, 2.9), (10.2, 1.0)):
            tube([(x, -.1, z), (x, 3.3, z)], .045, OAK, 6)
            flat([(x + .04, 3.2, z), (x + .04, 2.3, z), (x + 1.1, 2.75, z)], M.cloth.tinted(*RED)), flat([(x + 1.1, 2.75, z), (x + .04, 2.3, z), (x + .04, 3.2, z)], M.cloth.tinted(*RED))
    for x, z in SEATS:
        S.piece('bench', (x, z), (1, 1), 'S')


ARCS = ((150, 222), (254, 298))                   # two stands with a way between them
SEATS = [(x, z) for z in range(1, 9) for x in range(1, 11) if 3.35 < math.hypot(x + .5 - CX, z + .5 - CZ) < 5.6 and any(u <= math.degrees(math.atan2(z + .5 - CZ, x + .5 - CX)) % 360 <= v for u, v in ARCS)]


def corner(S):
    """By the gate: a straw soldier and weapons on the left, barrels on the right, two fires."""
    with part('base'):
        own(S, 'training_dummy', 1.75, 10.4, 'E', tag='training_dummy', scale=.95), own(S, 'home_t2_weapon_rack', .95, 9.1, 'E', tag='weapon_rack'), f.chair(S, (1, 1), 'S', 0, 0, off=(.1, .1))
        f.barrel(S, (15, 10), at=(15.95, 10.95)), f.barrel(S, (14, 10), at=(15.25, 11.0), s=.9), f.crate(S, (13, 10), at=(14.3, 10.9), s=.7, turn=9)
        for x, z in ((3.6, 10.6), (9.6, 10.6)):
            place('fine_brazier', x, -.05, z, 0, scale=1.1), S.piece('brazier', (int(x), int(z)), (1, 1), 'S')
        lamp('A', (CX, 2.6, CZ), 420, CANDLE, .4)
        for x, z, power in ((3.6, 10.4, 150), (9.6, 10.4, 150), (2.4, 2.4, 90)):
            lamp('B', (x, 1.5, z), power, CANDLE, .4, note=False)


def make(plan, preview):
    S = Set('pit_sunken', W, D, 1, seed=373, storey=2.6, height=4.2, types=['fighting_pit'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [CX, 2.2, CZ], [8.4, .6, 5.8]
    S.solid = [list('#' * W)] + [list('#' + '.' * (W - 2) + '#') for _ in range(D - 2)] + [list('#' * W)]
    for z in range(4, 9):                                # nobody walks through the ring's wall; its gate is south
        for x in range(4, 9):
            if math.hypot(x + .5 - CX, z + .5 - CZ) > 1.9 and (x, z) != (6, 8):
                S.solid[z][x] = '#'
    S.set_door(3, 0, (3, 1)) if BACK else S.set_door(5, 11, (5, 10))
    S.room('taproom', (11, 1, 15, 8)), S.room('guard_room', (1, 9, 3, 10)), S.room('arena', 'auto', public=True)
    for a, b in [((10, z), (11, z)) for z in range(2, 9)] + [((4, 9), (3, 9)), ((4, 10), (3, 10))]:
        S.room_door(a, b)
    ground(S), P.fences(S), stands(S), ring(S), corner(S)
    with k.moved(S, 2, 0):
        P.tap(S)
    sun()
    return S


run(make)
