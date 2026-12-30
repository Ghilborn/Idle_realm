"""The fishmonger: grey-blue boards on a stone foot, a hatch open to the street with fish on ice under a sail cloth; a boat and nets in the corner beside it.

      0 1 2 3 4 5 6 7 8 9 0
  0   s s r . # t t . F F #     s salt barrels  r ropes  t tubs of live fish  F fish on ice
  1   . . . . # . . . . . #
  2   n . . . # f . . . . #     n nets   f fish hung to smoke
  3   . . . . . . . . . . #
  4   k k . b # w C C C . #     C counter
  5   # # # # # . . . . . #
  6    boat   # b . . . . #
  7           # b . I I I .     I the ice table behind the hatch
  8           # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 9
OAK = M.oak.tinted(.86, .72, .58)
BLUE = M.planks_old.tinted(.66, .86, 1.04)


def fish(x, h, z, long=.42, turn=0.0, hang=False, tint=(.92, .98, 1.05)):
    """A fish: round body, a tail. hang: head down from (x, h, z)."""
    m, n = M.iron.tinted(*[v * 2.1 for v in tint]), 6
    a = math.radians(turn)
    at = (lambda u: (x, h - u, z)) if hang else (lambda u: (x + (u - long / 2) * math.cos(a), h, z - (u - long / 2) * math.sin(a)))
    for u0, u1, r in ((0, .22, .5), (.22, .55, 1.0), (.55, .82, .62)):
        tube([at(u0 * long), at((u0 + u1) / 2 * long), at(u1 * long)], long * .13 * r, m, n)
    p, q = at(.80 * long), at(long)
    d = (0, 0, long * .13) if hang else (long * .13 * math.sin(a), 0, long * .13 * math.cos(a))
    flat([p, tuple(v + w for v, w in zip(q, d)), tuple(v - w for v, w in zip(q, d))], m), flat([p, tuple(v - w for v, w in zip(q, d)), tuple(v + w for v, w in zip(q, d))], m)


def smoke_rail(x, z0, z1, h=2.02):
    beam((x, h, z0), (x, h, z1), .05, .06, M.iron, sag=0)
    n = round((z1 - z0) / .19)
    for i in range(n + 1):
        fish(x + .02, h - .02, z0 + (z1 - z0) * i / n, R.uniform(.38, .50), hang=True, tint=R.choice(((1.0, .72, .42), (.92, .62, .36), (1.05, .82, .52))))


def tub(S, cell, x, z, n=5):
    own(S, 'fine_tub', x, z, tag='fish_tub', scale=1.25)
    with part('in_props'):
        lathe([(0, 0), (.33, 0), (.33, .01), (0, .01)], (x, .30, z), M.glass.tinted(.45, .75, .85), 10)
        for i in range(n):
            fish(x + R.uniform(-.16, .16), .325, z + R.uniform(-.14, .14), .30, R.uniform(0, 360))


def shop(S, g):
    with part('in_furniture'):
        tub(S, (5, 0), 5.35, .95), tub(S, (6, 0), 6.42, .92)
        own(S, 'home_fish_table', 9.0, .82, 'S', scale=1.12)
        own(S, 'sn_counter_2', 7.55, 4.35, tint=(.9, 1.0, 1.05)), S.floors[0]['furniture'][-1].update(staff=[7, 3])
        own(S, 'sn_counter', 6.02, 4.35, plan=False), S.piece('counter', (5, 4), (1, 1), 'S')
        own(S, 'home_fish_table', 8.55, 7.35, 'S', scale=(1.35, 1.0, 1.10))
        f.barrel(S, (4, 6), at=(4.72, 6.30)), f.barrel(S, at=(4.70, 6.98), s=.95, plan=False), f.barrel(S, at=(4.72, 6.62), h=.84, s=.82, plan=False)
        tub(S, (9, 6), 10.25, 6.45), f.barrel(S, at=(10.32, 7.35), s=.98, plan=False)
        own(S, 'fine_bucket', 5.15, 7.65, plan=False), f.crate(S, (9, 2), at=(10.32, 2.62), s=.68, turn=5), f.crate(S, at=(10.35, 3.35), s=.6, turn=-9, plan=False)
        own(S, 'home_workbench', 5.15, 2.05, 'E', scale=.8)
    with part('in_props'):
        for x, z, a in ((5.12, 1.72, 80), (5.22, 2.05, 95), (5.10, 2.38, 70)):
            fish(x, .92, z, .46, a)
        beam((6.92, 2.12, F + .14), (10.35, 2.12, F + .14), .05, .06, M.iron, sag=0)
        for i in range(15):
            fish(7.02 + i * .235, 2.09, F + .16, R.uniform(.38, .52), hang=True, tint=R.choice(((1.0, .72, .42), (.92, .98, 1.05), (1.05, .82, .52))))
        o.wall_lamp(S, 'z', F, 5.95, 2.0, 30), o.wall_lamp(S, 'x', 4.30, 7.6, 1.95, 28), o.wall_lamp(S, 'x', 4.72, 1.2, 1.95, 26)
        c.lantern(S, 7.6, 2.05, 4.4, 300, 1.2, group='A', hang=.55)
        place('coins', 6.9, 1.02, 4.4, 0), place('cat', 9.9, .02, 5.6, 140)


def store(S, g):
    with part('in_furniture'):
        f.barrel(S, (0, 0), at=(.75, .80)), f.barrel(S, at=(1.40, .78), s=.94, plan=False), f.barrel(S, at=(1.1, .80), h=.84, s=.85, plan=False)
        own(S, 'sn_shelf_ropes', 2.60, .80, wear=OAK), own(S, 'home_barrel_grain', 3.42, .72, scale=1.1)
        bring('out_net_pile', 1.02, 0, 2.55, 70, .92), S.piece('nets', (0, 2), (1, 1), 'E')
        own(S, 'fine_crates', 1.32, 4.95, 'N', scale=.95), f.chest(S, (3, 4), 'W', 0, 0, (.25, .0))
    with part('in_props'):
        smoke_rail(F + .16, 2.0, 4.3)
        o.wall_lamp(S, 'x', F, 1.35, 1.95, 28)
        bring('out_rope_bundle', 2.55, 0, 4.95, 30, .8)


def outside_(S, g):
    TR = building('trader_yard')
    TR.awning(6.85, 10.35, D + .02, D + 1.35, 2.62, 2.12, (.36, .52, .66))
    with part('base'):
        flat([(-.05, -.08, 9.2), (3.95, -.08, 9.2), (3.95, -.08, 6.05), (-.05, -.08, 6.05)], M.pebbles.tinted(.86, .80, .70))
    with part('front_wall'):
        place('row_boat', 1.95, -.08, 7.55, 14, scale=1.0)
        f.barrel(S, at=(3.55, 6.52), plan=False, h=-.06), f.crate(S, at=(3.5, 8.55), s=.62, turn=10, plan=False, h=-.06)
        beam((6.8, .98, D + .06), (10.4, .98, D + .06), .34, .08, OAK, sag=0)                     # the hatch's sill, fish laid out on it
        for i in range(9):
            fish(7.05 + i * .39, 1.07, D + .08, .40, 78 + R.uniform(-10, 10))
        f.barrel(S, at=(10.75, D + .45), s=.9, plan=False, h=-.06), f.crate(S, at=(6.35, D + .45), s=.56, turn=8, plan=False, h=-.06)
    greens((W + .28, 1.6), (W + .28, 6.6), (.1, 6.2))
    sign(S, 'fishmonger', 6.35, D, .60)


def make(plan, preview):
    S = Set('fish_hatch', W, D, 1, seed=57, storey=2.6, height=7.0, types=['fishmonger'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [7.6, 1.9, 4.4], [6.2, .8, 4.6]
    g = House(S, W, D, ZB=6, wing=(4, 11), roof='shingle', tint=(.78, .80, .82), wall='board', wood=BLUE, gable='boards', pitch=.98, door=(5.5, 'wing'), shutter=(.90, .88, .80))
    g.wall('x', 4, 0, 5, 3, look='panel', tint=(.94, 1.0, 1.0))
    S.room('storeroom', (1, 1, 3, 4)), S.room('fish_stall', (5, 1, 9, 7), public=True)
    g.floor('flags', F, F, W - F, 5.72, (.72, .74, .74)), g.floor('flags', 4.3, 5.72, W - F, D - F, (.72, .74, .74))
    g.inside(tint=(.94, 1.0, 1.0))
    shop(S, g), store(S, g)
    g.light((7.6, 6.6, 150), (7.4, 1.6, 110), (2.4, 2.8, 130))
    g.front(windows=(('x', W, 3.0, 1.1, .8, .1), ('x', W, 7.3, 1.0, .9, .1), ('z', 6, 2.0, 1.1, .7, .2)), door_wood=(.50, .66, .74), open_=(('z', D, 6.8, 10.4, .96, 2.24),))
    outside_(S, g)
    g.roofs(win=(1.1, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
