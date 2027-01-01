"""The warriors' guild as one broad house with a gabled entrance bay: the fenced ring in the great hall, the smithy and the hall of arms in rooms of their own at the east end.
Upstairs the bunks, the council and the guild master's room in the gable. After the approved guild (sword_hall.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6
  0   S S . r . b b . . r . # F F b M M     S stair  r weapon racks  b bench   F forge  b bellows  M smelter
  1   S . . . . . . . . . . # . . . M M
  2   . . . . . . . . . . . # q A . . g     q quenching trough  A anvil  g grindstone
  3   . . . . f f f f f f . . . . . . #     a door to each room   f the ring's fence
  4   d . . . f . . . . f . # k . . . o     d training dummies   k steel bars   o coal
  5   . . . . f . . . . f . # # # # # #
  6   d . . . f . . . . f . # r . a a #     a suits of armour
  7   . . . . f f / f f f . # . . . c #     / the ring's gate   c chest
  8   s . . . . . . . . . . . . t t . #     s a knight in stone   t plate armour on its table
  9   # # # # . . . . . # # # # # # # #
 10   # # # # . . . . . # # # # # # # #
 11         # b . . . b #      the practice yard
 12         # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, bunk_row, greens, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402
SH = building('sword_hall', (("        own(S, 'home_t2_sword_table', 13.05, 5.30, 'S', scale=1.0)\n", ''), ("(('home_t2_suit_plate', 4.62), ('home_t2_suit_leather', 5.72))", "()"), ("hung('home_t2_blade_wall', 'E', 10.72, 5.20, .35)", "None")))
models_.LESS.update(bed=.75, chest=.6, chair=.6)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB = 17, 13, 10
XA, XB = 3, 10
OAK, RAIL = SH.OAK, SH.RAIL


def hall(S):
    SH.ring(S, 4, 3, 9, 7, 6)
    with part('in_furniture'):
        for z in (4.6, 6.75):
            own(S, 'training_dummy', 1.02, z, 'E', scale=.95, tag='training_dummy')
        own(S, 'home_t2_weapon_rack', 3.55, .72, 'S', tag='weapon_rack'), own(S, 'fine_bench', 6.05, .74, 'S', scale=1.05, tag='bench'), own(S, 'home_t2_weapon_rack', 8.95, .72, 'S', tag='weapon_rack')
        place('statue_knight', 1.0, 0, 8.65, 'S', scale=.80), S.piece('statue', (0, 8), (1, 1), 'S')
        own(S, 'fine_bench', 3.98, 11.35, 'E', tag='bench'), own(S, 'home_potted_tree', 8.75, 11.45, scale=.95)
    with part('in_props'):
        hung('home_t2_shield_wall', 'E', F, 3.45, .25), hung('home_t2_axe_wall', 'E', F, 5.70, .2), hung('home_t2_spear_wall', 'E', F, 7.75, .1), hung('home_t2_blade_wall', 'S', F, 6.05, .35), c.rug(6.5, 11.4, 2.0, 1.6, tint=(.52, .20, .18), edge=(.40, .30, .16))
        o.wall_lamp(S, 'z', F, 4.75, 2.05, 30), o.wall_lamp(S, 'z', F, 7.75, 2.05, 30), o.wall_lamp(S, 'x', F, 4.55, 2.1, 28), o.wall_lamp(S, 'x', F, 6.85, 2.1, 28), o.wall_lamp(S, 'x', XA + F, 11.9, 2.0, 26)
        k.chandelier(S, 7.0, 2.60, 5.5, r=.75, power=120, chain=.4), lamp('A', (7.0, 2.35, 5.5), 340, CANDLE, .3)


def arms(S):
    """The hall of arms: what the guild lends out, on racks, tables and stands."""
    with part('in_furniture'):
        own(S, 'home_t2_weapon_rack', 12.80, 6.12, 'S', tag='weapon_rack'), own(S, 'home_t2_suit_plate', 14.15, 6.20, 'S', scale=.92, tint=SH.STEEL, tag='armour_stand'), own(S, 'home_t2_suit_leather', 15.40, 6.20, 'S', scale=.92, tint=SH.STEEL, tag='armour_stand')
        own(S, 'home_t2_armour_flat', 14.15, 9.05, 'S', scale=.95, tag='table'), f.chest(S, (15, 7), 'W', 0, 0, (.25, .1))
    with part('in_props'):
        c.rug(14.0, 7.6, 2.4, 1.1, tint=(.42, .34, .26), edge=(.26, .20, .14)), hung('home_t2_blade_wall', 'E', 11.72, 6.75, .3)
        o.wall_lamp(S, 'z', 5.72, 13.5, 2.05, 30), o.wall_lamp(S, 'z', 5.72, 16.1, 2.05, 28)


def smithy(S, g):
    with k.moved(S, 1, 0):
        SH.armoury(S, g)
    with part('in_furniture'):
        own(S, 'home_steel_bars', 12.40, 4.75, 'E', scale=1.0)


def yard(S, g):
    x0, x1, z0, z1 = XB + .05, W - .12, ZB + .05, D - .15
    with part('base'):
        flat([(x0, -.085, z1), (x1, -.085, z1), (x1, -.085, z0), (x0, -.085, z0)], M.dirt.tinted(1.15, 1.0, .82)), fa.litter(13.6, 11.6, 2.8, 1.0, h=-.07, n=20)
    with part('front_wall'):
        place('training_dummy', 12.0, -.08, 11.0, 'S', scale=.98), place('archery_target', 15.4, -.08, 10.85, 'S', scale=.95), f.bench(S, (13, 10), (1, 1), plan=False)
        for i in range(5):
            if i != 1:                                      # (open towards the street)
                bring('home_ring_rail', 10.75 + i * 1.22, -.08, z1, 0, (1.10, .82, 1), wear=RAIL)
        for z in (10.75, 11.85):
            bring('home_ring_rail', x1, -.08, z, 90, (1.05, .82, 1), wear=RAIL)
        bring('home_t2_shield_wall', g.DX, 1.15, D + .59, 0, 1.1, wear=M.iron.tinted(1.5, 1.35, 1.2))
        for x in (g.DX - 1.15, g.DX + 1.15):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
        o.tub(.75, ZB + .5, -.08, 1.0), o.tub(2.35, ZB + .5, -.08, 1.0)
    with part('up_front'):
        for x in (g.DX - 1.75, g.DX + 1.75):
            k.banner(x, 4.45, D + .08, .72, 1.5)
    greens((W + .3, 1.8), (W + .3, 7.4), (.2, ZB + .3), (3.1, D + .3))
    sign(S, 'warriors_guild', 9.25, D, .15)


def upstairs(S, g):
    a, b = (1.0, .90, .76), (1.02, .84, .70)
    fl = g.attic(walls=(('x', 10, 0, 9, 4, a), ('z', 6, 0, 9, 7, b)), looks=(('z', 10.6, 17, a), ('x', 6.6, 10, b), ('w', 9, 13, b)), tint=(1.0, .92, .80))
    blue, red = (.52, .62, .92), (1.0, .46, .40)
    with part('up_in_furniture'):
        bunk_row(S, fl, ((11, 11.62, red), (13, 13.55, blue), (15, 15.50, red)), (12.58, 14.52))
        f.chest(S, (11, 7), 'E', fl, 1, (.10, .0)), f.small_table(S, (13, 5), 'EW', fl, 1, off=(.1, .1), out=.76), own(S, 'home_washstand', 15.9, 4.6, 'W', h=fl, floor=1, scale=.76), f.chest(S, (15, 6), 'W', fl, 1, (.10, .10))
        # the council, on the landing
        own(S, 'home_map_table', 6.5, 3.5, 'S', h=fl, floor=1, scale=.95, tag='table'), f.chair(S, (6, 2), 'S', fl, 1, off=(.1, -.05)), f.chair(S, (4, 3), 'E', fl, 1, off=(.45, .05)), f.chair(S, (8, 3), 'W', fl, 1, off=(-.45, .05))
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_potted_tree', .95, 5.2, h=fl, floor=1, scale=.85), f.bookshelf(S, (8, 0), 'S', fl, 1, along=.1), own(S, 'home_sideboard', 6.3, .72, 'S', h=fl, floor=1, tag='shelf', scale=.9)
        # the guild master's room, behind the gable
        bed(S, (3, 7), (2, 2), 4.05, 8.0, tint=(.86, .30, .28), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 5.65, 7.12, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), own(S, 'home_t2_suit_plate', 1.55, 7.15, 'S', h=fl, floor=1, scale=.92, tag='armour_stand')
        own(S, 'home_desk', 4.25, 11.0, 'E', h=fl, floor=1, scale=1.0), f.chair(S, (5, 10), 'W', fl, 1, off=(.05, .45)), f.chest(S, (8, 10), 'W', fl, 1, (-.05, .1)), f.settle(S, (8, 7), (1, 2), 'W', fl, 1, off=(.15, .2))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((6.5, 3.5, 3.4, 2.2, (.52, .20, .18), (.40, .30, .16)), (6.6, 9.4, 2.2, 1.7, (.42, .34, .26), (.26, .20, .14)), (13.6, 7.4, 2.6, 1.2, (.30, .36, .54), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 6.05, fl + 1.0, 3.4, 28), c.candle(S, 4.25, fl + .80, 11.3, 26), place('mug_full', 13.5, fl + .78, 5.7), c.candle(S, 13.75, fl + .78, 5.5, 24), c.candle(S, 5.95, fl + 1.12, .72, 22)
        hung('home_t2_blade_wall', 'E', 10.62, 6.6, fl + .2), hung('home_t2_shield_wall', 'S', 6.62, 2.65, fl + .25, .9)
        o.wall_lamp(S, 'z', F, 4.75, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 12.58, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 14.52, fl + 1.65, 28), o.wall_lamp(S, 'z', 6.62, 4.75, fl + 1.5, 28), o.wall_lamp(S, 'x', 10.62, 5.6, fl + 1.5, 26)
        for x, z, power in ((5.6, 9.2, 130), (6.0, 3.0, 110), (13.4, 3.0, 110), (13.6, 6.6, 80)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('office', (3, 1, 9, 5), floor=1), S.room('bedroom', (1, 7, 8, 11), floor=1), S.room('bunk_room', (11, 1, 15, 8), floor=1)


def make(plan, preview):
    S = Set('sword_tee', W, D, 2, seed=571, storey=2.6, height=9.0, types=['warriors_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [7.0, 2.35, 5.5], [8.4, .8, 5.8]
    g = House(S, W, D, north=4.5, ZB=ZB, wing=(XA, XB), roof='shingle', tint=(.90, .56, .50), wall='stone', stone=M.fieldstone.tinted(1.22, 1.16, 1.08), gable='framed', lime=M.plaster.tinted(1.5, 1.30, 1.0), pitch=.95, wpitch=1.05, door=(6.5, 'wing'), shutter=(.50, .20, .18))
    g.wall('x', 11, 0, 4, 3, look='stone', tint=(1.35, 1.22, 1.05)), g.wall('x', 11, 5, 9, 8, look='panel', tint=(1.0, .84, .68)), g.wall('z', 5, 12, 16, look='panel', tint=(1.0, .84, .68))
    g.stair()
    S.room('forge', (12, 1, 15, 4)), S.room('armoury_hall', (12, 6, 15, 8)), S.room('training_hall', (1, 1, 10, 11), public=True)
    g.floor('planks', F, F, 11.46, ZB - F, (.82, .62, .48)), g.floor('planks', XA + F, ZB - .2, XB - F, D - F, (.82, .62, .48)), g.floor('flags', 11.72, F, W - F, 5.56, (.86, .78, .68)), g.floor('planks', 11.72, 5.66, W - F, ZB - F, (.70, .50, .38))
    g.inside(tint=(1.0, .92, .78), looks=(('x', 3.0, ZB, 'panel', (1.0, .84, .68)), ('z', 11.7, 17, 'stone', (1.35, 1.22, 1.05)), ('w', 9, 13, 'panel', (1.0, .84, .68))))
    hall(S), smithy(S, g), arms(S)
    g.light((2.6, 2.6, 100), (2.2, 7.4, 90), (10.2, 7.8, 80), (14.0, 3.0, 160), (14.2, 7.6, 120), (6.5, 11.2, 70))
    g.front(windows=(('z', D, 4.35, .9, 1.0, .0), ('z', ZB, 1.55, 1.0, 1.0, .0), ('z', ZB, 13.7, 1.3, .9, .0), ('x', W, 2.6, .9, .8, .0), ('x', W, 7.3, 1.0, .8, .0)), door_wood=(.50, .24, .18), hood=False, door_w=1.3)
    yard(S, g)
    g.roofs(dormers=((13.7, 'main', ZB - 1.5),), chimneys=((11.9, .6, 12.9, 1.5),), win=(1.2, 1.1), side=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
