"""The bowyer: a green-framed house under thatch, its gable in the middle of the front. Bows on the walls and on two tables, a butt to try them on.

The owner about the refused one: the target faces the room, display tables with bows, no melee weapons, rooms of their own for the beds.

      0 1 2 3 4 5 6 7 8 9 0
  0   S S r F F s . . t t #     S stair  r tools  F fletcher's bench  s shelf  t the butt, faces the room
  1   S . . . . . . . . . #
  2   S . . . . . . . . . #     the shooting lane
  3   . . . . C C C . . q #     C counter  q quivers
  4   c b . . . . . . . w #     c chest  b staves in a barrel  w staves of yew
  5   # # # . . . . . # # #
  6       # T . T . . #         T the two tables of bows
  7       # T . T . a #         a arrows
  8       # # # # D # #
Upstairs: the bowyer's bedroom under the gable, a second one at the east, the landing.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, bow, greens, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 11, 9
OAK, YEW = M.oak.tinted(.86, .64, .46), M.oak.tinted(1.05, .66, .40)


def arrows(x, h, z, n=9, r=.075, tall=.66):
    """A quiver full of arrows."""
    lathe([(r * .8, 0), (r, .04), (r * 1.05, tall * .72), (r * 1.15, tall * .76)], (x, h, z), M.leather.tinted(1.05, .70, .48), 9)
    for i in range(n):
        a, q = math.tau * i / n * 1.7, r * .62 * (i % 3) / 2
        p = (x + q * math.cos(a), h + tall * .5, z + q * math.sin(a))
        e = (p[0] + .02 * math.cos(a), h + tall * (1.12 + .05 * (i % 2)), p[2] + .02 * math.sin(a))
        tube([p, e], .008, OAK, 3)
        obox((e[0], e[1] - .05, e[2]), (.045, .10, .006), M.cloth.tinted(*((.95, .92, .85), (.80, .25, .20), (.30, .50, .35))[i % 3]), 40 * i)


def bow_table(S, cell, x, z, n=4, cloth=(.30, .46, .34)):
    """A long table under a cloth, bows side by side and a sheaf of arrows on it."""
    place('home_dining_table', x, 0, z, 'E', scale=(1.12, 1.0, 1.12)), S.piece('table', cell, (1, 2), 'E')
    flat([(x - .44, .845, z + .98), (x + .44, .845, z + .98), (x + .44, .845, z - .98), (x - .44, .845, z - .98)], M.cloth.tinted(*cloth))
    for e in (-1, 1):
        flat([(x - .44, .62, z + e * .985), (x + .44, .62, z + e * .985), (x + .44, .85, z + e * .985), (x - .44, .85, z + e * .985)][::e], M.cloth.tinted(*cloth))
    for i in range(n):
        u = x - .34 + i * .19
        bow((u, .88, z - .86 + .05 * i), (u, .88, z + .70 + .05 * i), (.15, 0, 0), M.oak.tinted(*((.72, .46, .30), (1.05, .66, .40), (.46, .32, .24), (.92, .74, .50))[i % 4]))


def workshop(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_ropes', 2.95, .80, wear=OAK, tag='tool_rack')
        own(S, 'st_fletcher', 4.55, .86, 'S', scale=1.0)
        own(S, 'sn_seeds', 6.02, .80, wear=OAK, tag='shelf')
        place('archery_target', 8.95, 0, 1.02, 'S', scale=.98), S.piece('target', (8, 0), (2, 1), 'S')
        own(S, 'sn_counter_2', 5.35, 3.48), S.floors[0]['furniture'][-1].update(staff=[5, 2]), own(S, 'sn_counter', 6.85, 3.48, plan=False)
        f.chest(S, (0, 4), 'E', 0, 0, (.35, .1))
        f.barrel(S, (2, 4), at=(2.45, 5.02), s=.9)
        for i in range(8):                                                                  # staves of yew, waiting for the knife
            a = math.tau * i / 8
            staff((2.45 + .13 * math.cos(a), .45, 5.02 + .13 * math.sin(a)), (2.45 + .22 * math.cos(a), 1.72 + .12 * (i % 3), 5.02 + .22 * math.sin(a)), .02, YEW)
        for i in range(3):
            arrows(10.35, 0, 3.25 + i * .30, tall=.70)
        S.piece('quivers', (9, 3), (1, 1), 'W')
        c.logs_pile(9.55, .02, 4.92, 1.05, .55, .5, 'x', .06), S.piece('wood', (9, 4), (1, 1), 'N')
    with part('in_props'):
        place('home_bow_wall', F + .52, .25, 3.55, 'E', scale=.95)
        for i, x in enumerate((6.95, 7.40)):
            bow((x, 1.12, F + .10), (x, 2.42, F + .10), (.17, 0, 0), YEW if i else OAK)
        for i in range(4):                                                                  # arrows that hit
            staff((8.95 + (-.18, .05, .20, -.02)[i], .98 + (.12, .02, .20, -.16)[i], 1.35), (8.95 + (-.20, .05, .24, -.03)[i], 1.02 + (.12, .02, .20, -.16)[i], 1.92), .010, OAK)
        o.wall_lamp(S, 'z', F, 3.62, 2.0, 30), o.wall_lamp(S, 'z', F, 7.85, 2.0, 32), o.wall_lamp(S, 'x', F, 4.6, 1.9, 28)
        c.lantern(S, 5.6, 2.05, 3.55, 320, 1.2, group='A', hang=.55), place('coins', 4.7, 1.02, 3.5, 0)
        fa.litter(4.6, 1.95, 1.6, .7, n=16, mat=YEW)
        beam((7.6, .012, 4.55), (10.1, .012, 4.55), .06, .012, M.cloth.tinted(.9, .85, .7), sag=0)    # the line one shoots from


def shop(S, g):
    with part('in_furniture'):
        bow_table(S, (3, 6), 3.75, 6.95), bow_table(S, (5, 6), 5.55, 6.95, 4, (.52, .28, .22))
        for i in range(3):
            arrows(7.98, 0, 6.72 + i * .32, tall=.72)
        S.piece('quivers', (7, 6), (1, 2), 'W')
    with part('in_props'):
        for i, z in enumerate((5.95, 6.45, 6.95, 7.45, 7.95)):                                # bows on pegs down the west wall
            bow((2.30 + .10, .82 + .05 * (i % 2), z), (2.40, 2.24 + .05 * (i % 2), z), (0, 0, .17), M.oak.tinted(*((.72, .46, .30), (1.05, .66, .40), (.46, .32, .24), (.92, .74, .50), (.62, .40, .26))[i]))
        o.wall_lamp(S, 'x', 2.30, 8.45, 1.95, 28), o.wall_lamp(S, 'x', 2.30, 6.2, 2.3, 24)
        c.rug(6.55, 7.95, 1.4, 1.0, tint=(.42, .54, .40), edge=(.28, .22, .14))


def outside_(S, g):
    with part('base'):
        for x0, x1 in ((-.05, 1.95), (9.05, W)):
            flags(x0, 6.05, x1, 8.0, -.085, M.mortar.tinted(.80, .70, .56), (.66, .54))
    with part('front_wall'):
        place('archery_target', 10.05, -.08, 6.85, 'S', scale=.92)
        f.barrel(S, at=(.55, 6.5), plan=False, h=-.06), c.logs_pile(1.25, -.08, 6.42, 1.2, .70, .42, 'x', .075)
        f.bench(S, (7, D), (1, 1), plan=False), f.crate(S, at=(3.1, D + .42), s=.62, turn=5, plan=False, h=-.06), arrows(3.75, -.06, D + .35)
    greens((W + .28, 1.4), (W + .28, 4.9), (1.8, 8.6), (9.3, 8.4))
    sign(S, 'bowyer', 8.55, D, .35)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 7, 0, 5, 2, (.94, .98, .84)), ('z', 4, 2, 7, 5, (1.06, .94, .78))), looks=(('z', 7.6, 11, (.94, .98, .84)), ('w', 5, 9, (1.06, .94, .78))), tint=(1.04, .96, .82))
    with part('up_in_furniture'):
        bed(S, (3, 5), (2, 2), 3.95, 6.05, tint=(.62, .85, .52), by=(1.16, 1.05, 1.24), fl=fl, floor=1)
        own(S, 'home_nightstand', 2.92, 5.42, h=fl, floor=1), own(S, 'home_wardrobe', 7.05, 5.45, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.90)
        f.chest(S, (7, 7), 'W', fl, 1, (.3, .1)), own(S, 'home_washstand', 3.05, 7.9, 'E', h=fl, floor=1, scale=.76), f.armchair(S, (5, 7), 'W', fl, 1, off=(.3, .3), turn=-20)
        bed(S, (8, 0), (1, 2), 8.62, 1.30, tint=(.90, .75, .45), by=(.90, .95, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 9.55, .62, h=fl, floor=1)
        f.chest(S, (9, 3), 'W', fl, 1, (.2, .1)), f.stool(S, (9, 2), fl, 1, (.2, -.1))
        own(S, 'home_desk', 5.15, .82, h=fl, floor=1), f.chair(S, (5, 1), 'N', fl, 1, off=(-.3, .15)), linen(S, (3, 0), 3.32, .58, fl, 1)
        f.bookshelf(S, (0, 4), 'E', fl, 1), own(S, 'home_potted_tree', 6.75, 1.0, h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((5.0, 7.55, 2.4, 1.3, (.46, .56, .38), (.28, .24, .14)), (4.0, 2.7, 2.8, 1.3, (.76, .50, .32), (.30, .22, .13)), (9.0, 3.0, 1.5, 1.2, (.46, .56, .70), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((4, 7), (3, 2), (8, 3)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 2.92, fl + .6, 5.42, 24), c.candle(S, 9.55, fl + .6, .62, 26), c.candle(S, 5.4, fl + .80, .80, 28), place('books', 4.9, fl + .80, .80, 20)
        o.wall_lamp(S, 'z', F, 4.35, fl + 1.6, 26), o.wall_lamp(S, 'z', 4.72, 5.95, fl + 1.5, 30), o.wall_lamp(S, 'z', F, 10.2, fl + 1.6, 28), o.wall_lamp(S, 'x', F, 3.4, fl + 1.3, 24)
        for x in (3.45, 4.45):
            bow((x, fl + 1.32, 4.82), (x, fl + 2.12, 4.82), (.12, 0, 0), YEW)
        for x, z, power in ((5.0, 7.2, 100), (4.0, 2.8, 85), (9.2, 2.6, 85)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (3, 5, 7, 7), floor=1), S.room('bedroom', (8, 1, 9, 4), floor=1)


def make(plan, preview):
    S = Set('bow_gable', W, D, 2, seed=71, storey=2.6, height=7.4, types=['bowyer'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [5.6, 1.9, 3.55], [5.4, .8, 4.4]
    g = House(S, W, D, ZB=6, wing=(2, 9), roof='thatch', wall='lime', lime=M.plaster.tinted(1.08, 1.02, .84), gable='framed', pitch=1.18, back=4.75, door=(6.5, 'wing'), shutter=(.36, .54, .34))
    g.stair()
    S.room('workshop', [[x, z] for z in range(1, 5) for x in range(1, 10)]), S.room('shop_floor', (3, 5, 7, 7), public=True)
    g.floor('planks', F, F, W - F, 5.72, (.84, .64, .46)), g.floor('planks', 2.3, 5.72, 8.72, D - F, (.84, .64, .46))
    g.inside(tint=(1.04, .98, .82))
    workshop(S, g), shop(S, g)
    g.light((5.2, 7.2, 150), (3.0, 3.6, 90), (8.8, 3.0, 110))
    g.front(windows=(('z', D, 4.2, 1.5, 1.0, .0), ('x', 9, 7.5, 1.0, .9, .1), ('x', W, 3.0, 1.1, .8, .2), ('z', 6, 1.05, .9, .7, .3)), door_wood=(.46, .62, .42))
    outside_(S, g)
    g.roofs(chimneys=((8.2, .9, 9.1, 1.8),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
