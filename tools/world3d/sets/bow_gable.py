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
from setkit.again import House, bed, counter_l, greens, hung, linen, sign, staff  # noqa: E402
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


def horse(x, z):
    """The shaving horse: a bench one sits astride, the foot-clamp, a bow in the making held in it."""
    obox((x, .48, z), (1.55, .07, .26), OAK, grain='x')
    for u in (-.62, .62):
        for s in (-1, 1):
            beam((x + u, .46, z + s * .06), (x + u * 1.12, 0, z + s * .24), .055, .055, OAK, sag=0)
    obox((x + .28, .66, z), (.62, .05, .20), OAK.tinted(.9, .85, .8), rz=14, grain='x')
    beam((x + .34, .10, z), (x + .20, .90, z), .06, .07, OAK.tinted(.7, .6, .5), sag=0), obox((x + .19, .90, z), (.13, .11, .24), OAK.tinted(.7, .6, .5))
    staff((x - .35, .72, z - .02), (x + 1.12, .92, z + .02), .024, YEW)


def workshop(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_ropes', 3.92, .80, wear=OAK, tag='tool_rack')
        own(S, 'st_fletcher', 5.55, .86, 'S', scale=1.0)
        own(S, 'sn_seeds', 7.02, .80, scale=(.85, 1, 1), wear=OAK, tag='shelf')
        place('archery_target', 9.35, 0, 1.02, 'S', scale=.98), S.piece('target', (8, 0), (2, 1), 'S')
        own(S, 'sn_counter_2', 1.36, 4.32), S.floors[0]['furniture'][-1].update(staff=[1, 3])     # closed at the west wall, the clerk behind it: the middle belongs to the bowyer
        horse(4.95, 3.55), S.piece('sawhorse', (4, 3), (2, 1), 'S'), f.stool(S, (6, 3), 0, 0, (-.1, -.05))
        own(S, 'home_wood_table', 7.42, 4.42, 'N', tag='table', scale=(1.05, 1, .9))              # arrows, half made: shafts, heads, feathers
        for i in range(9):
            obox((7.05 + (i % 5) * .035, .84 + .02 * (i // 5), 4.42), (.016, .016, .74), OAK, ry=R.uniform(-3, 3))
        for i in range(7):
            obox((7.62 + R.uniform(-.18, .18), .835, 4.42 + R.uniform(-.2, .2)), (.05, .008, .17), M.cloth.tinted(*((.95, .92, .85), (.80, .25, .20), (.30, .50, .35))[i % 3]), ry=R.uniform(0, 180))
        f.barrel(S, (0, 3), at=(.72, 3.28), s=.9)
        for i in range(8):                                                                  # staves of yew, waiting for the knife
            a = math.tau * i / 8
            staff((.72 + .13 * math.cos(a), .45, 3.28 + .13 * math.sin(a)), (.74 + .16 * math.cos(a), 1.72 + .12 * (i % 3), 3.28 + .22 * math.sin(a)), .02, YEW)
        for i in range(3):
            place('home_t2_quiver', 10.42, 0, 3.25 + i * .32, 'W')
        S.piece('quivers', (9, 3), (1, 1), 'W')
        c.logs_pile(9.55, .02, 4.92, 1.05, .55, .5, 'x', .06), S.piece('wood', (9, 4), (1, 1), 'N')
    with part('in_props'):
        hung('home_t2_bow_wall', 'E', F, 3.45, .1)
        hung('home_t2_bow_wall', 'S', F, 8.05, .1, .80)
        for i in range(4):                                                                  # arrows that hit
            staff((9.35 + (-.18, .05, .20, -.02)[i], .98 + (.12, .02, .20, -.16)[i], 1.35), (9.35 + (-.20, .05, .24, -.03)[i], 1.02 + (.12, .02, .20, -.16)[i], 1.92), .010, OAK)
        o.wall_lamp(S, 'z', F, 3.62, 2.0, 30), o.wall_lamp(S, 'z', F, 7.85, 2.0, 32), o.wall_lamp(S, 'x', F, 4.6, 1.9, 28)
        c.lantern(S, 5.6, 2.05, 3.05, 320, 1.2, group='A', hang=.55), place('coins', 1.2, 1.02, 4.32, 0), c.rug(5.3, 3.55, 2.6, 1.5, tint=(.46, .40, .30), edge=(.30, .24, .15))
        fa.litter(4.9, 3.75, 1.7, .6, n=22, mat=YEW), fa.litter(5.6, 1.85, 1.3, .5, n=12, mat=YEW)
        beam((8.45, .012, 4.75), (10.1, .012, 4.75), .06, .012, M.cloth.tinted(.9, .85, .7), sag=0)    # the line one shoots from


def shop(S, g):
    with part('in_furniture'):
        own(S, 'home_t2_bow_table', 3.75, 6.95, 'E', tag='table', scale=1.12), own(S, 'home_t2_bow_table', 5.45, 6.75, 'E', tag='table', scale=1.0)
        for i in range(3):
            place('home_t2_quiver', 8.10, 0, 6.72 + i * .32, 'W')
        S.piece('quivers', (7, 6), (1, 2), 'W')
    with part('in_props'):
        hung('home_t2_bow_wall', 'E', 2.30, 6.05, .1), hung('home_t2_bow_wall', 'E', 2.30, 7.55, .1)
        o.wall_lamp(S, 'x', 2.30, 8.45, 1.95, 28), o.wall_lamp(S, 'x', 2.30, 6.2, 2.3, 24)
        c.rug(6.55, 7.95, 1.4, 1.0, tint=(.42, .54, .40), edge=(.28, .22, .14))


def outside_(S, g):
    with part('base'):
        for x0, x1 in ((-.05, 1.95), (9.05, W)):
            flags(x0, 6.05, x1, 8.0, -.085, M.mortar.tinted(.80, .70, .56), (.66, .54))
    with part('front_wall'):
        place('archery_target', 10.05, -.08, 6.85, 'S', scale=.92)
        f.barrel(S, at=(.55, 6.5), plan=False, h=-.06), c.logs_pile(1.25, -.08, 6.42, 1.2, .70, .42, 'x', .075)
        f.bench(S, (7, D), (1, 1), plan=False), f.crate(S, at=(3.1, D + .42), s=.62, turn=5, plan=False, h=-.06)
        bring('home_t2_quiver', 3.75, -.06, D + .35, wear=M.leather.tinted(1.1, .8, .6))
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
        for x, z, power in ((5.0, 7.2, 100), (4.0, 2.8, 85), (9.2, 2.6, 85)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (3, 5, 7, 7), floor=1), S.room('bedroom', (8, 1, 9, 4), floor=1)


def make(plan, preview):
    S = Set('bow_gable', W, D, 2, seed=71, storey=2.6, height=7.4, types=['bowyer'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [5.6, 1.9, 3.05], [5.4, .8, 4.4]
    g = House(S, W, D, north=2.5, ZB=6, wing=(2, 9), roof='thatch', wall='lime', lime=M.plaster.tinted(1.08, 1.02, .84), gable='framed', pitch=1.18, back=4.75, door=(6.5, 'wing'), shutter=(.36, .54, .34))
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
