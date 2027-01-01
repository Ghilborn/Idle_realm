"""The warriors' guild with its gable to the street: the fenced ring in a deep hall, the stair hall and the guild's smithy behind it, a fenced practice yard along the east side.
Upstairs the guild master's room, the council and the bunks. After the approved guild (sword_hall.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   S S S . k # F F b M M               S stair  k bookcase   F forge  b bellows  M smelter
  1   S . . . . # . . . M M
  2   . . . . . # q A . . g               q quenching trough  A anvil  g grindstone
  3   w . . . . . . . . . #               w weapon rack   a door from the stair hall
  4   w . T T . # a . . o #  =  =  =  =   T the guild's desk   a suits of armour   o coal   = the yard's fence
  5   s . . . . # a . . . #  .  d  .  =   s a settle   d straw soldiers
  6   # # . # # # # # # # #  .  .  .  =
  7   r . . b b . . r . . #  .  d  .  =   r weapon racks  b bench
  8   . . . f f f f f f . #  .  .  .  =   f the ring's fence
  9   d . . f . . . . f t #  .  a  .  =   d training dummies   t the table of swords   a archery target
 10   . . . f . . . . f t #  .  .  .  =
 11   d . . f . . . . f . #  .  .  .  =
 12   . . . f f / f f f . #  =  =     =   / the ring's gate
 13   s . . . . . . . . s #               s a knight in stone, a bench
 14   # # # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, bunk_row, greens, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402
SH = building('sword_hall', (("        own(S, 'home_t2_sword_table', 13.05, 5.30, 'S', scale=1.0)\n", ''),))
models_.LESS.update(bed=.75, chest=.6, chair=.6)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D, XB = 16, 15, 11
OAK, RAIL = SH.OAK, SH.RAIL


def hall(S):
    SH.ring(S, 3, 8, 8, 12, 5)
    with part('in_furniture'):
        for z in (9.45, 11.75):
            own(S, 'training_dummy', 1.02, z, 'E', scale=.95, tag='training_dummy')
        own(S, 'home_t2_weapon_rack', 1.05, 7.12, 'S', tag='weapon_rack'), own(S, 'fine_bench', 4.75, 7.15, 'S', scale=1.05, tag='bench'), own(S, 'home_t2_weapon_rack', 7.45, 7.12, 'S', tag='weapon_rack')
        place('statue_knight', 1.0, 0, 13.75, 'S', scale=.80), S.piece('statue', (0, 13), (1, 1), 'S'), own(S, 'fine_bench', 9.95, 12.9, 'W', tag='bench'), own(S, 'home_t2_sword_table', 10.10, 9.6, 'W', scale=.95), f.barrel(S, (9, 7), at=(9.95, 7.35))
    with part('in_props'):
        hung('home_t2_shield_wall', 'E', F, 8.10, .25), hung('home_t2_axe_wall', 'E', F, 10.6, .2), hung('home_t2_spear_wall', 'E', F, 12.65, .1), hung('home_t2_blade_wall', 'S', 6.72, 4.75, .35)
        o.wall_lamp(S, 'z', 6.72, 6.1, 2.05, 30), o.wall_lamp(S, 'z', 6.72, 8.75, 2.05, 30), o.wall_lamp(S, 'x', F, 9.0, 2.1, 28), o.wall_lamp(S, 'x', F, 11.9, 2.1, 28)
        k.chandelier(S, 6.0, 2.60, 10.5, r=.75, power=120, chain=.4), lamp('A', (6.0, 2.35, 10.5), 340, CANDLE, .3)


def entry(S):
    """The stair hall: the guild's book, its weapons."""
    with part('in_furniture'):
        f.bookshelf(S, (3, 0), 'S', along=.55), own(S, 'home_t2_weapon_rack', .72, 3.52, 'E', tag='weapon_rack'), f.settle(S, (0, 4), (1, 2), 'E', off=(.22, .25))
        own(S, 'home_desk', 3.95, 5.05, 'S', scale=1.0), f.chair(S, (3, 3), 'S', off=(.45, .70))
    with part('in_props'):
        c.rug(2.7, 3.2, 2.6, 1.8, tint=(.52, .20, .18), edge=(.40, .30, .16)), c.candle(S, 4.25, .80, 5.0, 26), place('books', 3.62, .80, 5.05, 20)
        o.wall_lamp(S, 'x', F, 4.4, 2.05, 28), o.wall_lamp(S, 'z', F, 2.95, 2.1, 28)


def yard(S, g):
    x0, x1, z0, z1 = XB + .05, W - .12, 4.0, D - .35
    with part('base'):
        flat([(x0, -.085, z1), (x1, -.085, z1), (x1, -.085, z0), (x0, -.085, z0)], M.dirt.tinted(1.15, 1.0, .82)), fa.litter(13.6, 7.4, 2.6, 2.6, h=-.07, n=22), fa.litter(13.2, 11.8, 2.2, 1.6, h=-.07, n=14)
    with part('front_wall'):
        place('training_dummy', 12.75, -.08, 5.6, 'S', scale=.98), place('training_dummy', 14.6, -.08, 7.1, 'S', scale=.98), place('archery_target', 12.7, -.08, 9.3, 'S', scale=.95)
        for i in range(4):
            bring('home_ring_rail', 11.75 + i * 1.12, -.08, z0, 0, (1.02, .82, 1), wear=RAIL)
            if i != 1:                                      # (open towards the street)
                bring('home_ring_rail', 11.75 + i * 1.12, -.08, z1, 0, (1.02, .82, 1), wear=RAIL)
        for i in range(9):
            bring('home_ring_rail', x1, -.08, z0 + .62 + i * 1.17, 90, (1.05, .82, 1), wear=RAIL)
        f.bench(S, (XB, 11), (1, 2), 'E', plan=False)
        bring('home_t2_shield_wall', g.DX, 1.15, D + .59, 0, 1.1, wear=M.iron.tinted(1.5, 1.35, 1.2))
        for x in (g.DX - 1.15, g.DX + 1.15):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
    with part('up_front'):
        for x in (g.DX - 1.75, g.DX + 1.75):
            k.banner(x, 4.75, D + .08, .80, 1.7)
    greens((XB + .28, 1.6), (XB + .3, 3.4), (.2, D + .3), (W + .25, 9.0))
    sign(S, 'warriors_guild', 9.4, D, .15)


def upstairs(S, g):
    a, b = (1.0, .90, .76), (1.02, .84, .70)
    fl = g.attic(walls=(('x', 5, 0, 6, 3, a), ('z', 6, 0, 10, 3, b), ('x', 5, 7, 14, 9, b)), looks=(('z', 5.6, 11, a), ('x', 6.6, 15, b)), tint=(1.0, .92, .80))
    blue, red = (.52, .62, .92), (1.0, .46, .40)
    with part('up_in_furniture'):
        bunk_row(S, fl, ((6, 6.62, red), (8, 8.55, blue)), (7.60,))
        f.chest(S, (9, 3), 'W', fl, 1, (-.15, -.1)), f.small_table(S, (7, 4), 'EW', fl, 1, off=(.1, .1), out=.76), own(S, 'home_washstand', 9.15, 5.6, 'W', h=fl, floor=1, scale=.76)
        # the landing
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_potted_tree', 1.55, 3.5, h=fl, floor=1, scale=.8), f.settle(S, (1, 4), (1, 2), 'E', fl, 1, off=(.1, -.1))
        # the council, in the west of the gable
        own(S, 'home_map_table', 3.2, 10.3, 'E', h=fl, floor=1, scale=.95, tag='table'), f.chair(S, (1, 10), 'E', fl, 1, off=(.35, -.15)), f.chair(S, (3, 11), 'N', fl, 1, off=(-.15, .45)), f.chair(S, (2, 8), 'S', fl, 1, off=(.6, .15))
        own(S, 'home_t2_suit_plate', 4.60, 13.2, 'W', h=fl, floor=1, scale=.92, tag='armour_stand'), f.bookshelf(S, (1, 7), 'S', fl, 1, along=.35), f.chest(S, (1, 13), 'E', fl, 1, (-.05, .0))
        # the guild master's room, in the east
        bed(S, (6, 7), (2, 2), 6.95, 8.00, tint=(.86, .30, .28), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 8.55, 7.12, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84)
        own(S, 'home_desk', 6.35, 13.0, 'E', h=fl, floor=1, scale=1.0), f.chest(S, (9, 10), 'W', fl, 1, (-.25, .0)), f.chair(S, (7, 12), 'W', fl, 1, off=(.0, .45))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.1, 10.4, 3.0, 2.8, (.52, .20, .18), (.40, .30, .16)), (7.7, 10.3, 2.3, 1.5, (.42, .34, .26), (.26, .20, .14)), (3.0, 4.3, 1.8, 2.0, (.44, .38, .28), (.28, .22, .16))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.05, fl + 1.0, 9.9, 28), c.candle(S, 6.35, fl + .80, 13.3, 26), place('mug_full', 7.5, fl + .78, 4.7), c.candle(S, 7.75, fl + .78, 4.5, 24)
        hung('home_t2_blade_wall', 'S', 6.62, 9.6, fl + .1, .85), hung('home_t2_axe_wall', 'E', 5.62, 11.6, fl + .1)
        o.wall_lamp(S, 'z', F, 7.6, fl + 1.65, 28), o.wall_lamp(S, 'z', 6.62, 4.6, fl + 1.6, 28), o.wall_lamp(S, 'z', 6.62, 7.85, fl + 1.65, 28), o.wall_lamp(S, 'x', 5.62, 4.7, fl + 1.6, 26), o.wall_lamp(S, 'x', 5.62, 13.4, fl + 1.6, 26), o.wall_lamp(S, 'z', F, 4.65, fl + 1.65, 26)
        for x, z, power in ((2.9, 10.4, 130), (7.8, 10.2, 110), (2.8, 3.6, 95), (7.8, 3.2, 105)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('office', (1, 7, 4, 13), floor=1), S.room('bedroom', (6, 7, 9, 13), floor=1), S.room('bunk_room', (6, 1, 9, 5), floor=1)


def make(plan, preview):
    S = Set('sword_long', W, D, 2, seed=569, storey=2.6, height=9.2, types=['warriors_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.0, 2.35, 10.5], [6.2, .8, 7.4]
    g = House(S, W, D, north=3.5, ZB=0, wing=(0, XB), roof='shingle', tint=(1.10, .60, .48), wall='stone', stone=SH.STONE, gable='framed', lime=M.plaster.tinted(1.5, 1.30, 1.0), pitch=.95, door=(5.5, 'wing'), shutter=(.52, .20, .18))
    g.wall('x', 5, 0, 5, 3, look='stone', tint=(1.35, 1.22, 1.05)), g.wall('z', 6, 0, 10, 2, look='panel', tint=(1.0, .84, .68))
    g.stair()
    S.room('forge', (6, 1, 9, 3)), S.room('armoury_hall', (6, 4, 9, 5)), S.room('guard_room', (1, 1, 4, 5)), S.room('training_hall', (1, 7, 9, 13), public=True)
    g.floor('planks', F, F, 5.46, 6.56, (.78, .58, .44)), g.floor('flags', 5.72, F, XB - F, 6.56, (.86, .78, .68)), g.floor('planks', F, 6.66, XB - F, D - F, (.82, .62, .48))
    g.inside(tint=(1.0, .92, .78), looks=(('x', 6.6, 15, 'panel', (1.0, .84, .68)), ('z', 5.7, 11, 'stone', (1.35, 1.22, 1.05))))
    hall(S), entry(S)
    with k.moved(S, -5, 0):
        SH.armoury(S, g)
    g.light((2.8, 3.6, 100), (2.2, 12.0, 110), (9.2, 11.8, 90), (8.0, 3.0, 160))
    g.front(windows=(('z', D, 2.2, 1.1, 1.0, .0), ('z', D, 8.8, 1.0, 1.0, .0), ('x', XB, 2.3, .9, .8, .0), ('x', XB, 7.4, 1.1, .9, .0), ('x', XB, 11.6, 1.1, .9, .0)), door_wood=(.50, .24, .18), hood=False, door_w=1.3)
    yard(S, g)
    g.roofs(dormers=((4.2, 'wing', XB - 1.6), (10.6, 'wing', XB - 1.6)), chimneys=((5.9, .6, 6.9, 1.5),), win=(1.5, 1.2))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
