"""The long fighting pit: a lane for duels with a red corner and a blue one, plank stands along its whole north side, the tap under an awning in the east. After the approved pit (open_pit.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 19, 12
P = building('open_pit', (('W, D = 15, 14', 'W, D = 19, 12'),
    ("        f.barrel(S, (13, 12), at=(13.95, 12.95)), f.barrel(S, (12, 12), at=(13.25, 13.0), s=.9), f.crate(S, (11, 12), at=(12.4, 12.9), s=.7, turn=9)\n", ""),
    ("        own(S, 'training_dummy', 2.0, 12.4, 'E', tag='training_dummy', scale=.95), own(S, 'home_t2_weapon_rack', 1.75, 1.05, 'S', tag='weapon_rack'), BACK or f.crate(S, (3, 1), at=(3.1, .95), s=.62, turn=-8), f.chair(S, (1, 2), 'E', 0, 0, off=(-.1, .15))\n", ""),
    ("        for x, z in ((3.6, 12.6), (9.6, 12.6)):\n            place('fine_brazier', x, -.05, z, 0, scale=1.1), S.piece('brazier', (int(x), int(z)), (1, 1), 'S')\n", ""),
    ("        lamp('A', (7.5, 2.6, 7.2), 420, CANDLE, .4)\n        for x, z, power in ((3.6, 12.4, 150), (9.6, 12.4, 150), (3.0, 2.6, 90), (12.5, 2.2, 90), (12.6, 7.6, 90)):", "        for x, z, power in ((12.5, 2.2, 90), (12.6, 7.6, 90)):")))
OAK, OLD, RED, BLUE, BACK = P.OAK, P.OLD, P.RED, (.24, .36, .62), P.BACK
X0, X1, Z0, Z1 = 3.5, 13.5, 4.5, 8.5             # the lane


def ground(S):
    with part('base'):
        flat([(.1, -.075, D - .1), (W - .1, -.075, D - .1), (W - .1, -.075, .1), (.1, -.075, .1)], M.dirt.tinted(.92, .82, .70))
        flat([(X0, -.05, Z1), (X1, -.05, Z1), (X1, -.05, Z0), (X0, -.05, Z0)], M.dirt.tinted(1.75, 1.48, 1.10))
        for _ in range(26):
            obox((R.uniform(4, 13), -.045, R.uniform(4.9, 8.1)), (R.uniform(.2, .6), .012, .05), M.dirt.tinted(1.3, 1.08, .80), R.uniform(0, 180))
        for x, z, r in ((7.4, 6.2, .28), (9.5, 7.0, .20), (7.8, 6.7, .12)):
            lathe([(0, 0), (r, 0)], (x, -.040, z), M.dirt.tinted(.80, .34, .26), 9, squash=.6)
        for x in (6.0, 11.0):                                                            # where each man starts, in lime
            beam((x, -.040, 5.2), (x, -.040, 7.8), .10, .008, M.canvas.tinted(1.0, .95, .85), sag=0)
        flags(5.0, D - 1.2, 6.0, D + .2, -.06, M.mortar.tinted(.82, .74, .62), (.6, .5))
        for i in range(8):
            rock((5.5 + (-.5, .5)[i % 2] + R.uniform(-.1, .1), -.10, D + .45 + i * .28), (R.uniform(.45, .7), .09, R.uniform(.38, .5)), M.mortar.tinted(.8, .74, .66))


def ring(S):
    with part('base'):
        for i in range(10):
            place('home_ring_rail', X0 + .5 + i, -.08, Z0, 'S', (.95, .80, .68), scale=(.95, 1.0, 1.0))
            if i not in (4, 5):
                place('home_ring_rail', X0 + .5 + i, -.08, Z1, 'S', (.95, .80, .68), scale=(.95, 1.0, 1.0))
        for i in range(4):
            for x in (X0, X1):
                place('home_ring_rail', x, -.08, Z0 + .5 + i, 'E', (.95, .80, .68), scale=(.95, 1.0, 1.0))
        for x in (7.55, 9.45):
            place('home_ring_gate', x, -.08, Z1, 'S', (.95, .80, .68), scale=1.25)
        for x, t in ((X0, RED), (X1, BLUE)):                                             # the red corner and the blue
            for z in (Z0, Z1):
                lathe([(.12, -.1), (.11, 1.32), (0, 1.42)], (x, 0, z), M.logs.tinted(.9, .78, .66), 7), lathe([(.135, .92), (.14, 1.18)], (x, 0, z), M.cloth.tinted(*t), 7, cap=False)
            for z in (5.5, 6.5, 7.5):
                obox((x, .62, z), (.05, .5, .62), M.cloth.tinted(*t))
    S.piece('ring', (4, 5), (9, 3), 'S')


def stands(S):
    """Two steps of planks along the north side, a flag at each end."""
    a, b = 5.05, 13.95
    with part('base'):
        for y, v in ((.44, 2.48), (.92, 1.38)):
            for dv in (-.17, .17):
                beam((a, y, v + dv), (b, y, v + dv), .31, .07, OLD.tinted(*[R.uniform(.88, 1.05)] * 3), sag=0)
            for i in range(6):
                u = a + .15 + (b - a - .3) * i / 5
                beam((u, -.08, v), (u, y - .03, v), .26, .10, OAK, sag=0, up=(1, 0, 0))
        for dv in (1.78, 2.0):
            beam((a, .40, dv), (b, .40, dv), .2, .05, OLD, sag=0)
        for x, z, t, turn in ((6.2, 1.42, RED, 5), (9.6, 1.36, BLUE, -7), (11.4, 2.46, (.72, .58, .30), 4)):
            obox((x, (.99 if z < 2 else .51), z), (.50, .06, .46), M.cloth.tinted(*t), turn)
        for x, t in ((5.0, RED), (14.0, BLUE)):
            tube([(x, -.1, .62), (x, 3.3, .62)], .045, OAK, 6)
            flat([(x + .04, 3.2, .62), (x + .04, 2.3, .62), (x + 1.1, 2.75, .62)], M.cloth.tinted(*t)), flat([(x + 1.1, 2.75, .62), (x + .04, 2.3, .62), (x + .04, 3.2, .62)], M.cloth.tinted(*t))
    for i in range(9):
        S.piece('bench', (5 + i, 1), (1, 2), 'S')


def corner(S):
    with part('base'):
        own(S, 'training_dummy', 1.75, 10.4, 'E', tag='training_dummy', scale=.95), own(S, 'home_t2_weapon_rack', .95, 8.6, 'E', tag='weapon_rack'), f.chair(S, (1, 1), 'S', 0, 0, off=(.1, .1)), f.barrel(S, (1, 4), at=(1.2, 4.5)), f.crate(S, (1, 5), at=(1.25, 5.5), s=.7, turn=9)
        f.barrel(S, (17, 10), at=(17.95, 10.95)), f.barrel(S, (16, 10), at=(17.25, 11.0), s=.9), f.crate(S, (15, 10), at=(16.3, 10.9), s=.7, turn=9)
        for x, z in ((3.6, 10.6), (12.6, 10.6)):
            place('fine_brazier', x, -.05, z, 0, scale=1.1), S.piece('brazier', (int(x), int(z)), (1, 1), 'S')
        lamp('A', (8.5, 2.6, 6.5), 440, CANDLE, .4)
        for x, z, power in ((3.6, 10.4, 150), (12.6, 10.4, 150), (2.4, 2.4, 90)):
            lamp('B', (x, 1.5, z), power, CANDLE, .4, note=False)


def make(plan, preview):
    S = Set('pit_lane', W, D, 1, seed=587, storey=2.6, height=4.2, types=['fighting_pit'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [8.5, 2.2, 6.5], [9.4, .6, 5.8]
    S.solid = [list('#' * W)] + [list('#' + '.' * (W - 2) + '#') for _ in range(D - 2)] + [list('#' * W)]
    for x in range(3, 14):                               # nobody walks through the lane's fence; its gate is south
        for z in range(4, 9):
            if (x in (3, 13) or z in (4, 8)) and (x, z) != (8, 8):
                S.solid[z][x] = '#'
    S.set_door(3, 0, (3, 1)) if BACK else S.set_door(5, 11, (5, 10))
    S.room('taproom', (15, 1, 17, 8)), S.room('guard_room', (1, 9, 2, 10)), S.room('arena', 'auto', public=True)
    for a, b in [((14, z), (15, z)) for z in range(2, 9)] + [((3, 9), (2, 9)), ((3, 10), (2, 10))]:
        S.room_door(a, b)
    with k.moved(S, 4, 0):                               # (first: its cells are counted before they are moved)
        P.tap(S)
    ground(S), P.fences(S), stands(S), ring(S), corner(S)
    sun()
    return S


run(make)
