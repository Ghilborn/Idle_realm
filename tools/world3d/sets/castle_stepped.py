"""The stepped castle (the owner, 29 December 2026: "work only the castle shapes and interior decorations ... a similar level of quality as my approved taverns").

The throne hall lies in the middle, its door, its carpet and the throne in one line; every other room opens off it. The outline steps back
from the south-west to the north-east, so no wing hides another: a low gate house in front, the keep behind it, a strong tower at the back.
328 cells of ground in 26 x 18 (the refused castle filled 520).

      0     6       14    20   25
  0   +stair+ THRONE +council+gold+      stair hall, throne hall, council room, treasury (the tower)
  5   +-----+   |    +------+-----+
      |kitch|   |    |armoury|           kitchen, armoury
 11   +-----+--arch--+-------+
      |guard| gate   |                   guard room, gate hall
 17   +-----+--door--+
Upstairs, over all but the gate house: library landing, the family's dining hall, study, chapel (the tower), the heir's room, the ruler's
bedchamber, dressing room with a bath.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k  # noqa: E402
from setkit.bring import bring  # noqa: E402
import numpy as np  # noqa: E402
f, c, o = furniture, clutter, outside

W, D, H, F = 26, 18, 3.2, .30
HI = 2.42                                           # the inner walls, both floors
A1, A2, A3 = 6.72, 14.72, 20.72                     # faces of the inner walls that look east
B1, B2, B3 = 5.72, 6.72, 11.72                      # and of those that look south
MX = 10.5                                           # the middle: door, carpet, throne
TOP, TOWER, GATE = 6.05, 7.4, 3.42                  # the flat roofs
RUNS = [('z', 18, 0, 15), ('x', 15, 12, 18), ('z', 12, 15, 21), ('x', 21, 7, 12), ('z', 7, 21, 26), ('x', 26, 0, 7)]
WARMER = (1.35, 1.27, 1.18)
from setkit import models as models_, core as core_  # noqa: E402
models_.LESS.update(lantern_wall=.26, fine_bench=.45, chair=.6, bookshelf=.55, fine_chest_open=.32, fine_chest_shut=.26, bed=.6, goblet=.35, fireplace=.65, floor_light=.6, statue_knight=.6, statue_scholar=.6, shelf_bottles=.5,
                    home_wine_rack=.4, home_throne=.7, home_kitchen_table=.5, home_hutch=.7, st_scribe=.6, home_map_table=.6, table_gambling=.6, home_cask_rack=.5, home_four_poster=.8, home_armchair=.65, apples=.5, home_herb_rail=.6,
                    plate_chicken=.5, platter_pig=.6, home_altar=.7, home_dress_form=.6, arms_figure=.6, brazier=.6, home_axe_wall=.4, home_globe=.7, home_column_banner=.4, tapestry=.6, fine_tub=.6, jug=.6,
                    home_nightstand=.6, home_wardrobe=.7, home_desk=.5, home_sideboard=.32, home_suit_plate=.32, home_suit_steel=.32, home_suit_leather=.32, home_jewel_case=.42, home_dining_table=.6, home_stove=.6, chest=.6,
                    home_potted_tree=.4, cat=.6, flowers=.6, coins=.5, bread=.6)
_wall_lamp, _chandelier = o.wall_lamp, k.chandelier
o.wall_lamp = lambda S, ax, at, u, y, power=30, **q: _wall_lamp(S, ax, at, u, y, power * 1.7, **q)
k.chandelier = lambda S, x, h, z, r=.85, power=90, **q: _chandelier(S, x, h, z, r, power * 2.1, **q)


OUT = k.ASH.tinted(1.55, 1.46, 1.34)


def fill(x, y, z, power, wide=.9):
    """Light that comes back from the walls of a room full of candles."""
    lamp('B', (x, y, z), power, CANDLE, wide, note=False)


def coins(x, h, z, n, r, up=.0):
    """Gold coins, scattered or heaped."""
    gold = M.brass.tinted(1.6, 1.18, .50)
    if up:
        rock((x, h + up * .25, z), (r * 1.5, up * 1.2, r * 1.3), gold)
    for i in range(n // (3 if up else 1)):
        a, q = R.uniform(0, 6.28), R.uniform(r * .4, r * 1.25) if up else R.uniform(0, r)
        lathe([(.055, 0), (.055, .02)], (x + math.cos(a) * q, h + .008 + up * max(0, 1 - q / r) * .9, z + math.sin(a) * q), gold, 5)




def stair_kit():
    """tavern_hearth's stair, its steps in stone."""
    import types
    m = types.ModuleType('hearth_tavern')
    m.__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tavern_hearth.py')
    s = open(m.__file__, encoding='utf-8').read()
    for a, b in (("\nrun(make)", "\n"), ("tread, board = M.oak.tinted(.85, .75, .65), M.planks_old.tinted(.86, .70, .56)", "tread, board = M.mortar.tinted(1.0, .93, .83), M.castle.tinted(.86, .80, .72)")):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    exec(compile(s, m.__file__, 'exec'), m.__dict__)
    return m


T = stair_kit()


def put_(S, i, x, z, way='S', cell=None, size=(1, 1), tag=None, h=0.0, floor=0, scale=1.0, tint=None, role='', part_=None):
    """A piece of the asset list, and its cells."""
    place(i, x, h, z, way, tint, scale)
    if cell:
        S.piece(tag or i.split('_', 1)[-1], cell, size, way, role, floor=floor, at=(x, z))


# ---- the ground floor ----------------------------------------------------------------------------------------------------------
def floors(S):
    pale, slate_, warm = M.mortar.tinted(.86, .80, .72), M.mortar.tinted(.50, .47, .45), M.mortar.tinted(.72, .62, .52)
    with part('in_floor'):
        # the hall and the gate hall: great slabs, light and dark in turn, as far as the walls
        for i in range(8):
            for j in range(18):
                x0, z0 = A1 - .02 + i * .985, F + j * .985
                x1, z1 = min(x0 + .985, 14.5 if z0 < 11.4 else 14.72), min(z0 + .985, D - F)
                if x1 - x0 > .1 and z1 - z0 > .1:
                    m = (pale if (i + j) % 2 else slate_).tinted(*(v * R.uniform(.92, 1.07) for v in (pale if (i + j) % 2 else slate_).tint))
                    stones((x0, -.03, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, m, (3, 3), .03, .018, back=False, skew=.01)
        flat([(A1 - .3, -.02, D - .1), (15 - F, -.02, D - .1), (15 - F, -.02, F), (A1 - .3, -.02, F)], k.DARK)
        flags(MX - .55, D - F - .02, MX + .55, D + .02, .012, pale, (.6, .4))
        planks(F, F, 6.5, 5.5, 0, M.oak.tinted(.58, .46, .37), .30)                 # the stair hall
        flags(F, B1 - .2, 6.5, 11.5, 0, warm, (.66, .52))                           # the kitchen
        flags(F, B3 - .2, 6.5, D - F, 0, slate_.tinted(.60, .55, .50), (.74, .58))  # the guard room
        planks(A2 - .2, F, 20.5, 6.5, 0, M.oak.tinted(.62, .47, .36), .22, along='z')   # the council room
        flags(A2 - .2, B2 - .2, 21 - F, 12 - F, 0, slate_.tinted(.62, .58, .54), (.74, .58))   # the armoury
        flags(A3 - .2, F, W - F, 7 - F, 0, slate_.tinted(.56, .50, .44), (.50, .50))  # the treasury


def walls(S):
    door = 2.08
    with part('in_walls'):
        # the two outer walls that stay: hewn stone in hall, tower and guard room, lime over stone or oak in the rooms people live in
        k.wall('z', F, 0, 6.5, 0, H, look='panel', thick=.28)
        k.wall('z', F, 6.44, A2 - .26, 0, H, look='stone', thick=.28)
        k.wall('z', F, A2 - .26, 20.46, 0, H, look='panel', thick=.28)
        k.wall('z', F, 20.46, W, 0, H, look='stone', thick=.28)
        k.wall('x', F, 0, 5.5, 0, H, look='panel', thick=.28)
        k.wall('x', F, 5.46, 11.5, 0, H, look='plaster', thick=.28, tint=(1.0, .92, .80))
        k.wall('x', F, 11.46, D, 0, H, look='stone', thick=.28)
        # inside: whole walls, each room in its own dress
        k.wall('z', B1, F, A1, 0, HI, look='plaster', tint=(1.0, .92, .80))
        k.wall('z', B3, F, A1, 0, HI, look='stone')
        k.wall('z', B2, A2, 21, 0, HI, look='stone')
        k.wall('x', A1, F, 11.46, 0, HI, gaps=((3.0, 3.96, door), (8.0, 8.96, door)))
        k.wall('x', A1, B3, D, 0, HI, gaps=((14.0, 14.96, door),))
        k.wall('x', A2, F, B2 - .26, 0, HI, gaps=((3.0, 3.96, door),), look='panel')
        k.wall('x', A2, B2 - .26, 12, 0, HI, gaps=((8.0, 8.96, door),))
        k.wall('x', A3, F, B2, 0, HI, gaps=((3.0, 3.96, door),))
        k.wall('z', B3, A1, 14.46, 0, HI + .75, gaps=((MX - 1.35, MX + 1.35, 3.0),))
        for ax, at, p in (('x', A1, 3.0), ('x', A1, 8.0), ('x', A1, 14.0), ('x', A2, 3.0), ('x', A2, 8.0), ('x', A3, 3.0)):
            k.doorway(ax, at, p, p + .96, door)
        for s in (-1, 1):                          # the great arch between gate hall and throne hall
            for i in range(5):
                y0, y1 = 1.72 * i / 5, 1.72 * (i + 1) / 5 - .012
                obox((MX + s * 1.36, (y0 + y1) / 2, B3 - .11), (.36 + .07 * (i % 2), y1 - y0, .46), k.PALE)
            obox((MX + s * 1.33, 1.79, B3 - .11), (.52, .12, .54), k.PALE)
        k.arch('z', B3, MX, 1.86, 1.12, n=11, w=.30, d=.46)
    f.plank_door(S, A3 - .06, 3.06, 3.90, high=2.0, part_name='in_store_door')


def throne_hall(S):
    with part('in_furniture'):
        k.dais(9.0, 12.0, F, 2.35, 3, .14, .36)
        k.canopy(MX, .42, F + .04, 2.5, 2.42, 1.05)
        put_(S, 'home_throne', MX, 1.36, 'S', (8, 0), (5, 3), 'throne', h=.42, scale=1.10)
        for s in (-1, 1):
            place('floor_light', MX + s * 1.28, .42, 2.0, 'S')
        for x, cell in ((7.42, (7, 0)), (13.62, (13, 0))):
            put_(S, 'home_suit_plate', x, .84, 'S', cell, scale=1.02)
        for z in (5.35, 7.45, 10.15):              # a row of columns on either side of the carpet
            for x, cx in ((7.92, 7), (13.12, 13)):
                put_(S, 'home_column_banner', x, z, 'S' if x > 10 else 'S', (cx, int(z)), scale=1.22, tag='column')
        for z in (6.40,):                          # benches for those who wait, along the walls
            put_(S, 'fine_bench', 7.12, z, 'E', (7, 6), (1, 1), 'bench', scale=.92)
            put_(S, 'fine_bench', 13.95, z, 'W', (13, 6), (1, 1), 'bench', scale=.92)
        for z in (9.75,):
            for x, cx, w in ((13.95, 13, 'W'),):
                put_(S, 'fine_bench', x, z, w, (cx, 9), (1, 1), 'bench', scale=.92)
        for x, cx in ((8.55, 8), (12.45, 12)):
            put_(S, 'brazier', x, 10.55, 'S', (cx, 10), scale=1.0)
        put_(S, 'home_lectern', 8.10, 3.35, 'S', (8, 3), scale=1.0)       # the herald's
        put_(S, 'home_sideboard', 7.06, 9.30, 'E', None, scale=.80, tint=WARMER)
        S.piece('sideboard', (7, 9), (1, 1), 'E', at=(7.06, 9.3))
        S.piece('carpet', (10, 3), (1, 8))
    with part('in_props'):
        for a, b in ((3.06, 17.3),):
            c.rug(MX, (a + b) / 2, 1.62, b - a, .030, (.90, .16, .12), (.95, .66, .26))
        for y, z0, z1 in ((.145, 2.36, 3.06), ):
            pass
        for i, z in enumerate((3.05, 2.70, 2.34)):   # the carpet goes up the steps
            flat([(MX - .72, .14 * (i + 1) + .035, z), (MX + .72, .14 * (i + 1) + .035, z), (MX + .72, .14 * (i + 1) + .035, z - .40), (MX - .72, .14 * (i + 1) + .035, z - .40)], M.carpet.tinted(1.0, .24, .18))
            flat([(MX - .72, .14 * i + .03, z + .035), (MX + .72, .14 * i + .03, z + .035), (MX + .72, .14 * (i + 1) + .035, z + .035), (MX - .72, .14 * (i + 1) + .035, z + .035)], M.carpet.tinted(.8, .18, .14))
        for x in (8.35, 12.65):
            k.banner(x, 2.95, F + .05, .84, 1.75)
        for z in (6.40,):
            k.banner(A1 + .05, 2.28, z, .92, 1.25, turn='E')
        place('candles_brass' if False else 'goblet', 7.08, 1.02, 9.0, 20)
        place('jug', 7.05, 1.02, 9.55, 60)
        place('apples', 7.10, 1.02, 9.28, 0)
        k.chandelier(S, MX, 2.75, 5.2, .82, 150)
        k.chandelier(S, MX, 2.75, 9.0, .82, 130)
        for z, p in ((1.7, 26), (4.55, 30), (10.95, 26)):
            o.wall_lamp(S, 'x', A1 + .03, z, 1.62, p)
        for s in (-1, 1):
            lamp('B', (MX + s * 1.28, 2.25, 2.15), 34, CANDLE, .12, note=s < 0)
        for x in (8.55, 12.45):
            lamp('A', (x, 1.45, 10.55), 85, WARM, .2, note=x < 10)
            S.fx('flame', (x, .98, 10.55), .5)
        fill(MX, 2.3, 2.9, 170)
        fill(MX, 2.4, 7.2, 190)


def gate_hall(S):
    with part('in_furniture'):
        for x, cell in ((7.62, (7, 12)), (13.48, (13, 12))):
            put_(S, 'statue_knight', x, 12.55, 'S', cell, scale=.80, tag='statue')
        put_(S, 'home_spear_wall', A1 + .10, 13.05, 'E', None, h=.25, scale=.95)
        put_(S, 'fine_bench', 7.16, 16.35, 'E', (7, 15), (1, 2), 'bench', scale=1.0)
        put_(S, 'home_potted_tree', 7.35, 17.35, 'S', (7, 17) if False else None, scale=.9)
        put_(S, 'fine_bench', 13.95, 14.6, 'W', (13, 14), (1, 1), 'bench', scale=.95)
        put_(S, 'home_desk', 13.35, 16.25, 'W', (13, 16), (1, 1), scale=.92)         # the porter's, with the day's list
        put_(S, 'home_potted_tree', 14.2, 15.6, 'S', None, scale=.8)
    with part('in_props'):
        for x in (8.55, 12.55):
            place('shield_swords', x, 1.35, B3 + .10, 'S', scale=1.12)
        for x in (8.55, 12.55):
            o.wall_lamp(S, 'z', B3 + .03, x + (.55 if x > 10 else -.55), 1.95, 26)
        o.wall_lamp(S, 'x', A1 + .03, 15.55, 1.62, 30)
        k.chandelier(S, MX, 2.80, 14.7, .72, 120)
        for z, col in ((16.1, (.55, .16, .12)), (16.55, (.25, .28, .36))):
            c.coat(A1 + .08, 1.95, z, col)
        beam((A1 + .07, 1.98, 15.85), (A1 + .07, 1.98, 16.8), .05, .1, M.oak)
        fill(MX, 2.4, 14.6, 170)
        S.prop_slot('floor', (9.0, 0, 16.4))


def stair_hall(S):
    """Where the ruler's stair comes down; the steward keeps the castle's books here."""
    with part('in_furniture'):
        put_(S, 'st_scribe', 4.55, 1.42, 'S', (4, 0), (2, 2), 'scribe_desk', scale=1.0)
        put_(S, 'bookshelf', 3.20, .72, 'S', (3, 0), scale=1.0)
        f.chair(S, (4, 2), 'N', off=(.05, -.05))
        f.bookshelf(S, (0, 4), 'E', along=.10)
        put_(S, 'home_potted_tree', 5.95, 4.75, 'S', (5, 4), scale=.95)
    with part('in_props'):
        c.rug(3.95, 3.45, 3.4, 1.9, .012, (.34, .20, .30), (.70, .52, .26))
        S.piece('carpet', (3, 3), (3, 1))
        place('portrait_man', 4.55, 1.72, F + .06, 'S', scale=1.05)
        place('clock', 5.75, 1.62, F + .10, 'S')
        o.wall_lamp(S, 'z', F, 5.35 + .75, 1.70, 24)
        o.wall_lamp(S, 'x', F, 3.45, 1.66, 26)
        c.candle(S, 5.20, .98, 1.25, 26)
        fill(3.9, 2.3, 3.0, 140)


HZ = 8.35


def kitchen(S):
    soot = M.mortar.tinted(.60, .53, .46)
    with part('in_walls'):
        stone_block(F, 0, HZ - 1.25, .46, H, HZ + 1.25, soot, (.40, .24), .04, top=False, skew=.06)
        stone_block(.46, 2.45, HZ - .42, .92, H, HZ + .42, soot.tinted(.50, .44, .39), (.30, .20), .04, top=False, skew=.06)
    with part('in_furniture'):
        place('fireplace', .90, 0, HZ, 'E', scale=1.14)
        S.piece('cooking_pot', (0, 7), (2, 2), 'E', 'workstation', use=(2, 8), craft='cooking')
        put_(S, 'home_hutch', .98, 6.12, 'S', (0, 6), (1, 1), scale=1.0)
        f.shelf(S, (2, 6), (2, 1), high=1.65, boards=4, fill=lambda x, h, z, w: c.jars(x, h, z, w))
        put_(S, 'home_kitchen_table', 3.65, 8.55, 'S', (3, 8), (2, 1), scale=1.05)
        put_(S, 'home_barrel_flour', 4.65, 6.20, 'S', (4, 6))
        put_(S, 'home_barrel_grain', 5.35, 6.15, 'S', (5, 6), scale=1.1)
        put_(S, 'home_cask_rack', .92, 10.70, 'E', (0, 10), (1, 1), scale=.92)
    with part('in_props'):
        c.hearth_fire(S, 1.12, .11, HZ, .28, 620, (1, 0, 0))
        f.cooking_pot(S, None, h=.74, at=(1.06, HZ), plan=False)
        tube([(1.06, 1.20, HZ), (1.04, 1.5, HZ)], .012, M.iron, 4)
        place('home_herb_rail', 3.05, 1.92, B1 + .10, 'S', scale=1.0)
        place('shelf_bottles', 4.95, 1.35, B1 + .24, 'S')
        c.logs_pile(.34, .02, 9.70, .60, .52, .36, 'z')
        place('home_basket_roots', 2.35, 0, 10.15, 30)
        place('home_basket_fruit', 2.55, 0, 7.0, 80)
        place('bread', 3.35, .90, 8.75, 20)
        o.wall_lamp(S, 'z', B1 + .02, 5.75, 1.66, 26)
        c.lantern(S, 3.65, 2.05, 8.4, 60, 1.15, hang=.55)
        fill(3.6, 2.3, 8.8, 120)
        S.prop_slot('table', (4.1, .92, 8.5))


def guard_room(S):
    with part('in_furniture'):
        for x, cell in ((1.05, (0, 12)), (2.55, (2, 12))):
            place('bed', x, 0, 13.10, 'S', (.80, .42, .36) if x < 2 else (.55, .60, .75), np.array((.80, .92, 1.05)))
            S.piece('bed', cell, (1, 2), 'S', 'bed', at=(x, 13.1))
        put_(S, 'home_nightstand', 1.80, 12.12, 'S', (1, 12), scale=.92)
        put_(S, 'home_wardrobe', 3.92, 12.12, 'S', (3, 12), scale=.98)
        bring('sn_blades', 5.12, 0, 12.18, 0, 1.0)
        S.piece('weapon_rack', (5, 12))
        f.round_table(S, (3, 15), kind='table_gambling', off=(.2, .1), out=.92, scale=.92)
        put_(S, 'home_stove', .95, 15.55, 'E', (0, 15), scale=.95)
        f.barrel(S, (1, 17) if False else None, at=(.85, 16.85), plan=False)
        f.barrel(S, at=(1.45, 17.15), s=.85, plan=False)
        S.piece('barrel', (0, 16))
    with part('in_props'):
        place('shield_swords', 1.80, 1.35, B3 + .09, 'S', scale=1.0)
        place('home_coat_hooks', F + .12, 1.35, 14.55, 'E', scale=.9)
        o.wall_lamp(S, 'z', B3 + .03, 4.55, 1.90, 28)
        o.wall_lamp(S, 'x', F, 16.45, 1.75, 26)
        lamp('A', (1.55, .55, 15.6), 34, WARM, .15)
        c.candle(S, 3.72, .87, 15.55, 34)
        for i, a in enumerate((.4, 2.4, 4.3)):
            place(('mug_full', 'mug_empty', 'dice')[i], 3.7 + math.cos(a) * .36, .86, 15.6 + math.sin(a) * .36, a * 50)
        fill(3.3, 2.3, 14.7, 190)
        c.lantern(S, 3.3, 2.05, 14.9, 80, 1.15, hang=.55)
        place('home_hide_rug', 4.6, .012, 13.95, 'E', scale=.75)


def council(S):
    with part('in_furniture'):
        put_(S, 'home_map_table', 17.55, 3.35, 'S', (16, 3), (3, 1), 'map_table', scale=1.28)
        for x, z, way, cell in ((16.85, 2.38, 'S', (16, 2)), (18.15, 2.34, 'S', (18, 2)), (16.95, 4.55, 'N', (16, 4)), (18.25, 4.60, 'N', (18, 4))):
            place('home_armchair', x, 0, z, way, (1.2, .55, .45))
            S.piece('armchair', cell, (1, 1), way, 'seat', at=(x, z))
        put_(S, 'bookshelf', 15.62, .74, 'S', (15, 0))
        put_(S, 'home_sideboard', 17.55, .80, 'S', (16, 0), (2, 1), scale=.98, tint=WARMER)
        put_(S, 'home_globe', 19.35, .98, 'S', (19, 0), scale=1.05)
        put_(S, 'home_potted_tree', 15.25, 5.55, 'S', (15, 5), scale=.95)
        S.piece('carpet', (16, 2), (3, 3))
    with part('in_props'):
        c.rug(17.55, 3.45, 3.9, 3.0, .012, (.22, .30, .50), (.80, .62, .30))
        c.picture('z', F, 17.55, 1.55, 1.75, 1.05, M.canvas.tinted(1.35, 1.2, .9))
        for x, tint in ((16.25, None), (18.85, None)):
            k.banner(x, 2.72, F + .05, .60, 1.35, (.16, .28, .62))
        k.banner(A2 + .06, 2.26, 1.75, .74, 1.30, (.16, .28, .62), turn='E')
        place('goblet', 17.05, 1.28, .85, 0)
        place('wine', 17.35, 1.28, .80, 0)
        place('goblet', 17.75, 1.28, .88, 40)
        k.chandelier(S, 17.55, 2.62, 3.3, .60, 130)
        o.wall_lamp(S, 'x', A2 + .03, 5.0, 1.62, 26)
        o.wall_lamp(S, 'z', F, 20.05, 1.70, 26)
        fill(17.5, 2.3, 3.4, 130)


def armoury(S):
    with part('in_furniture'):
        put_(S, 'home_suit_steel', 15.42, 7.22, 'S', (15, 7))
        put_(S, 'home_suit_plate', 19.55, 7.22, 'S', (19, 7))
        bring('sn_blades', 18.35, 0, 7.18, 0, 1.0)
        S.piece('weapon_rack', (18, 7))
        put_(S, 'arms_armour', 16.95, 9.95, 'S', (16, 9), (2, 1), 'display_armour', scale=.98)
        put_(S, 'arms_figure', 19.15, 10.05, 'S', (19, 9), scale=1.0, tag='armour_stand')
        put_(S, 'home_suit_leather', 15.45, 10.55, 'E', (15, 10))
        f.crate(S, (19, 10), at=(20.05, 10.9), s=.62)
    with part('in_props'):
        place('home_blade_wall', 16.42, 1.28, B2 + .07, 'S', scale=1.15)
        place('home_axe_wall', 17.72, 1.45, B2 + .07, 'S', scale=.92)
        place('home_shield_wall', A2 + .12, 1.35, 7.35, 'E', scale=.95)
        place('home_spear_wall', A2 + .08, .30, 9.55, 'E', scale=.95)
        o.wall_lamp(S, 'z', B2 + .03, 18.75, 1.75, 30)
        o.wall_lamp(S, 'x', A2 + .03, 10.75, 1.62, 26)
        k.chandelier(S, 17.6, 2.62, 9.2, .55, 110)
        fill(17.6, 2.3, 9.3, 170)
        c.rug(17.6, 9.15, 3.6, 2.4, .012, (.34, .36, .42), (.70, .55, .30))
        S.piece('carpet', (17, 8), (2, 1))


def treasury(S):
    with part('in_furniture'):
        put_(S, 'home_jewel_case', 22.05, .82, 'S', (21, 0), (2, 1), scale=1.0)
        put_(S, 'fine_chest_open', 23.35, .95, 'S', (23, 0), scale=1.05, tag='open_chest')
        put_(S, 'home_jewel_case', 24.75, .82, 'S', (24, 0), (1, 1), scale=.95)
        put_(S, 'fine_chest_open', 21.35, 4.95, 'E', (21, 4), scale=1.0, tag='open_chest')
        put_(S, 'fine_chest_shut', 21.45, 5.80, 'E', (21, 5), scale=.72, tag='strongbox')
        put_(S, 'home_desk', 23.85, 3.55, 'S', (23, 3), (2, 1), scale=1.05)
        f.chair(S, (23, 2), 'S', off=(.40, .28))
        put_(S, 'fine_chest_shut', 24.7, 5.75, 'W', (24, 5), scale=1.0, tag='strongbox')
        S.piece('carpet', (22, 4), (2, 1))
    with part('in_props'):
        c.rug(23.2, 3.65, 2.8, 2.5, .012, (.42, .14, .34), (.90, .68, .26))
        for x, z, n, r, u in ((22.75, 1.95, 60, .46, .24), (21.98, 4.75, 44, .36, .18), (24.55, 4.75, 50, .42, .22), (23.0, 5.55, 16, .5, 0), (25.2, 2.3, 34, .32, .16)):
            coins(x, .02, z, n, r, u)
        coins(23.35, .42, .98, 26, .30, .10)
        coins(21.38, .42, 4.95, 24, .26, .10)
        for x, z, s_ in ((25.25, 3.05, .9), (25.3, 1.75, 1.0)):
            place('sack', x, 0, z, 40 * s_, scale=1.5 * s_)
        k.chandelier(S, 23.4, 2.62, 3.4, .55, 120)
        for x, z in ((23.55, 3.45), (24.15, 3.60)):
            place('coins', x, .80, z, R.uniform(0, 360), scale=1.1)
        place('shelf_plain', 23.35, 1.62, F + .22, 'S', scale=1.15)
        for i in range(4):
            place('goblet', 23.02 + i * .22, 1.98, F + .24, i * 40, scale=1.15)
        place('tapestry', A3 + .08, .95, 1.75, 'E', scale=.92)
        o.wall_lamp(S, 'z', F, 22.05, 1.75, 30)
        o.wall_lamp(S, 'z', F, 24.75, 1.75, 26)
        o.wall_lamp(S, 'x', A3 + .03, 4.85, 1.75, 26)
        c.candle(S, 23.95, .82, 3.35, 30)
        fill(23.4, 2.3, 3.6, 210)


# ---- the outside --------------------------------------------------------------------------------------------------------------
PIERS = (('x', 15, (17.55, 14.9)), ('z', 12, (17.9, 20.55)), ('x', 21, (11.55, 8.2)), ('z', 7, (23.5, 25.55)), ('x', 26, (6.55, 3.5, .5)))


def outside_(S):
    put, big = k.spots, (.78, .40)
    ash = OUT
    with part('stub'):
        for ax, at, a, b in RUNS:
            for p, q in (((0, MX - .55), (MX + .55, 15)) if at == 18 else ((a, b),)):
                k.face(ax, at, p, q, -.1, .30, ash, big, .05)
                m = [put(ax, at)(p, .30, .05), put(ax, at)(q, .30, .05), put(ax, at)(q, .30, -.34), put(ax, at)(p, .30, -.34)]
                stones(m[0], (1, 0, 0) if ax == 'z' else (0, 0, -1), (0, 0, -1) if ax == 'z' else (-1, 0, 0), q - p, .39, k.PALE, (.7, .5), .03, mortar=k.DARK) if ax == 'z' else \
                    stones((at - .34, .30, q), (1, 0, 0), (0, 0, -1), .39, q - p, k.PALE, (.5, .7), .03, mortar=k.DARK)
    with part('front_wall'):
        for ax, at, a, b in RUNS:
            for p, q in (((0, MX - .75), (MX + .75, 15)) if at == 18 else ((a, b),)):
                k.face(ax, at - .02, p, q, .30, H, ash, big, .05)
                k.face(ax, at + .05, p, q, .30, .62, ash, (.9, .34), .05)       # a footing
        # the gate bay stands out and up: a round arch of dressed stone, a boarded door with iron, two torches, two banners
        G, P = 1.95, D + .30
        for p, q in ((MX - G, MX - .70), (MX + .70, MX + G)):
            k.face('z', P, p, q, -.1, 2.9, ash, big, .05)
        k.face('z', P, MX - G, MX + G, 2.9, 4.35, ash, big, .05)
        k.face('x', MX + G, D - .1, P, -.1, 4.35, ash, big, .05)
        for s in (-1, 1):
            for i in range(5):
                obox((MX + s * .78, .19 + i * .36, P + .02), (.34 + .08 * (i % 2), .345, .30), k.PALE)
            for i in range(11):
                obox((MX + s * (G - .13), .1 + i * .39, P - .04), (.36 + .14 * (i % 2), .375, .26), k.PALE)
            flat([(MX + s * .62, 0, D - .1), (MX + s * .62, 0, P), (MX + s * .62, 2.6, P), (MX + s * .62, 2.6, D - .1)][::s], k.PALE)
        k.arch('z', P + .10, MX, 1.98, .62, n=9, w=.30, d=.30)
        flat([(MX - .62, 1.95, P - .16), (MX + .62, 1.95, P - .16), (MX + .55, 2.45, P - .16), (MX, 2.75, P - .16), (MX - .55, 2.45, P - .16)], M.beam)
        flat([(MX - .72, 2.0, P - .02), (MX - .5, 2.55, P - .02), (MX, 2.9, P - .02), (MX - .72, 2.9, P - .02)][::-1], k.PALE)
        flat([(MX + .72, 2.0, P - .02), (MX + .5, 2.55, P - .02), (MX, 2.9, P - .02), (MX + .72, 2.9, P - .02)], k.PALE)
        k.crown(lambda u, y, d: (u, y, P + .08 + d), MX, 3.35, .62)
        for s in (-1, 1):
            k.banner(MX + s * 2.62, 2.98, D + .06, .86, 1.85)
            place('torch_wall', MX + s * 1.28, 1.45, P + .10, 'S', scale=1.15)
            lamp('B', (MX + s * 1.28, 2.15, P + .42), 80, WARM, .12, note=s < 0)
        for m, y in ((.45, 2.75), (3.75, 2.75), (6.25, 2.75), (14.55, 2.75)):
            k.buttress('z', 18, m, y, mat=ash)
        for ax, at, ms in PIERS:
            for m in ms:
                k.buttress(ax, at, m, 2.75, mat=ash)
        for ax, at, mids in (('z', 18, (2.1, 5.0, 13.7)), ('x', 15, (13.6, 16.2)), ('z', 12, (16.6, 19.2)), ('x', 21, (9.9,)), ('z', 7, (22.4, 24.6)), ('x', 26, (2.0, 5.0))):
            for m in mids:
                k.slit(ax, at, m, 1.15, level=.75)
        for x, z in ((0.05, 18), (14.95, 18), (20.95, 12), (25.95, 7)):       # great stones round the corners
            for i in range(8):
                obox((x + (-.12 if x > 1 else .2), .18 + i * .39, z - .12), (.42 + .16 * (i % 2), .375, .42 + .16 * ((i + 1) % 2)), k.PALE)
    with part('front_door'):
        door_leaf(MX - .60, .03, D + .12, 1.2, 1.98, M.oak.tinted(.86, .64, .48))
    with part('front_roof'):                       # over the gate house: stone flags behind battlements
        flags(0, 12, 15, 18, GATE, M.mortar.tinted(.62, .60, .57), (1.5, 1.1))
        k.battlements('z', 18, 0, MX - 1.95, GATE - .1, ash)
        k.battlements('z', 18, MX + 1.95, 15, GATE - .1, ash)
        k.battlements('z', D + .30, MX - 1.95, MX + 1.95, 4.35, ash)
        k.battlements('x', MX + 1.95, 17.1, D + .30, 4.35, ash)
        k.face('x', MX + 1.95, 17.1, D, GATE, 4.35, ash, big, .05)
        flat([(MX - 1.95, 4.4, D + .3), (MX + 1.95, 4.4, D + .3), (MX + 1.95, 4.4, 17.1), (MX - 1.95, 4.4, 17.1)], M.mortar.tinted(.62, .60, .57))
        flat([(MX + 1.95, GATE, 17.1), (MX - 1.95, GATE, 17.1), (MX - 1.95, 4.8, 17.1), (MX + 1.95, 4.8, 17.1)], k.DARK)
        k.battlements('x', 15, 12, 18, GATE - .1, ash)
    with part('base'):
        flags(15, 12, 21.6, 18.6, -.055, M.mortar.tinted(.80, .74, .66), (1.0, .8))        # paved corners
        flags(21, 7, 26.6, 12.6, -.055, M.mortar.tinted(.80, .74, .66), (1.0, .8))
        o.steps(MX - .95, MX + .95, D + .3, .06, 1, .50, k.PALE)
        for x, z in ((15.75, 12.7), (20.3, 12.75), (21.75, 7.7), (25.2, 7.75)):
            o.tub(x, z, -.09)
        for x, z in ((26.35, 3.2), (2.6, 18.4), (6.2, 18.35)):
            o.foliage(x, .12, z, .36, 34, M.leaves)
        for s in (-1, 1):
            o.tub(MX + s * 1.55, D + .72, -.09)


def above(S):
    ash, big = OUT, (.80, .42)
    with part('up_front'):
        for ax, at, a, b, y in (('z', 12, 0, 15, TOP), ('z', 12, 15, 21, TOP), ('x', 21, 7, 12, TOP), ('z', 7, 21, 26, TOWER), ('x', 26, 0, 7, TOWER)):
            k.face(ax, at - .02, a, b, H - .02, y, ash, big, .05)
            beam(k.spots(ax, at)(a, H + .02, .02), k.spots(ax, at)(b, H + .02, .02), .16, .14, k.PALE, sag=0)
        for ax, at, mids in (('z', 12, (2.2, 4.4, 8.6, 10.5, 12.4, 16.6, 19.2)), ('x', 21, (9.9,)), ('z', 7, (22.4, 24.55)), ('x', 26, (2.0, 5.0))):
            for m in mids:
                k.lancet(ax, at, m, 3.95, 1.25, .60, level=.6)
        for ax, at, ms in PIERS[1:]:
            for m in ms:
                k.buttress(ax, at, m, 5.9 if at in (7, 26) else 4.9, d=.24, mat=ash, low=H + .1)
        for m in (6.6, 14.4):
            k.banner(m, 5.55, 12.06, .80, 1.7)
        for x, z, y in ((20.95, 12, TOP), (25.95, 7, TOWER)):
            for i in range(int((y - H) / .39)):
                obox((x - .12, H + .2 + i * .39, z - .12), (.42 + .16 * (i % 2), .375, .42 + .16 * ((i + 1) % 2)), k.PALE)
    with part('roof_0'):
        flags(0, 0, 21, 12, TOP, M.mortar.tinted(.62, .60, .57), (1.5, 1.1))
        k.battlements('z', 12, 0, 21, TOP - .1, ash)
        k.battlements('x', 21, 7, 12, TOP - .1, ash)
        for z in (.15,):                           # the far edges, seen from behind over the roof
            k.battlements('z', z, 0, 20.6, TOP - .1, ash)
        k.battlements('x', .15, 0, 12, TOP - .1, ash)
        stone_block(.2, TOP, HZ - .5, 1.0, TOP + 1.3, HZ + .5, ash, (.36, .24), .04)
        o.chimney(.2, HZ - .5, 1.0, HZ + .5, TOP + 1.2, TOP + 1.45)
        stone_block(9.9, TOP, .55, 11.1, TOP + 1.0, 1.25, ash, (.36, .24), .04)
    with part('roof_1'):
        flags(21, 0, 26, 7, TOWER, M.mortar.tinted(.62, .60, .57), (1.5, 1.1))
        k.battlements('z', 7, 21, 26, TOWER - .1, ash)
        k.battlements('x', 26, 0, 7, TOWER - .1, ash)
        k.battlements('z', .15, 21, 26, TOWER - .1, ash)
        k.battlements('x', 21.15, 0, 7, TOWER - .1, ash)
        flat([(21, TOP, 0), (21, TOP, 7), (21, TOWER, 7), (21, TOWER, 0)], k.DARK)
    S.fx('chimney_smoke', (.6, TOP + 1.7, HZ))


# ---- upstairs -----------------------------------------------------------------------------------------------------------------
def upstairs(S):
    U = H
    fl, door = U + .02, 2.06
    boards, dark = M.planks_old.tinted(1.05, .84, .66), M.oak.tinted(.60, .46, .35)
    x9, z9 = T.SX + T.GO * 6, T.SZ + T.GO * 5 + .06
    hole = lambda x, z: x < x9 and z < T.SZ or x < T.SX and z < T.SZ + T.GO * 5
    lime = lambda t: dict(look='plaster', tint=t)
    with part('up_in_room'):
        planks(F, F, 6.5, 5.5, fl, boards, .34, under=False, skip=hole)
        planks(A1 - .2, F, 14.5, 5.5, fl, dark, .26, under=False)
        planks(F, B1 - .2, 6.5, 12 - .12, fl, boards, .34, under=False)
        planks(A1 - .2, B1 - .2, 14.5, 12 - .12, fl, dark.tinted(.72, .50, .36), .26, under=False)
        planks(A2 - .2, F, 20.5, 6.5, fl, boards.tinted(.92, .74, .58), .28, under=False)
        flags(A2 - .2, B2 - .2, 21 - .12, 12 - .12, fl + .015, M.mortar.tinted(.80, .76, .70), (.56, .56))
        flags(A3 - .2, F, 26 - .12, 7 - .12, fl + .015, M.mortar.tinted(.74, .68, .60), (.70, .56))
        dirt = M.planks_old.tinted(.24, .20, .16)
        for x0, z0, x1, z1 in ((x9, F, 21, T.SZ), (T.SX, T.SZ, 21, z9), (F, z9, 21, 12), (21, F, 26, 7)):
            flat([(x0, U - .06, z1), (x1, U - .06, z1), (x1, U - .06, z0), (x0, U - .06, z0)], dirt)
        # the outer walls
        k.wall('z', F, 0, 6.46, U, U + HI, look='panel', thick=.28)
        k.wall('z', F, 6.46, 14.46, U, U + HI, look='panel', thick=.28)
        k.wall('z', F, 14.46, 20.46, U, U + HI, look='panel', thick=.28)
        k.wall('z', F, 20.46, W, U, U + HI, look='stone', thick=.28)
        k.wall('x', F, 0, 5.46, U, U + HI, look='panel', thick=.28)
        k.wall('x', F, 5.46, 12, U, U + HI, thick=.28, **lime((.80, .92, 1.0)))
        # the inner ones, whole
        k.wall('z', B1, F, A1, U, U + HI, gaps=((4.0, 4.94, door),), **lime((.80, .92, 1.0)))
        k.wall('z', B1, A1, A2 - .26, U, U + HI, gaps=((12.0, 12.94, door),), **lime((1.0, .80, .66)))
        k.wall('z', B2, A2, 21, U, U + HI, **lime((.86, .98, .92)))
        k.wall('x', A1, F, B1 - .26, U, U + HI, gaps=((3.0, 3.96, door),), look='panel')
        k.wall('x', A1, B1, 12, U, U + HI, **lime((1.0, .80, .66)))
        k.wall('x', A2, F, B2 - .26, U, U + HI, gaps=((3.0, 3.96, door),), look='panel')
        k.wall('x', A2, B2 - .26, 12, U, U + HI, gaps=((8.0, 8.96, door),), **lime((.86, .98, .92)))
        k.wall('x', A3, F, B2, U, U + HI, gaps=((3.0, 3.96, door),))
        wood = M.oak.tinted(.74, .56, .42)
        for ax, at, p in (('x', A1, 3.0), ('x', A2, 3.0), ('x', A2, 8.0), ('z', B1, 4.0), ('z', B1, 12.0)):
            k.doorway(ax, at, p, p + .95, door, U, wood)
        k.doorway('x', A3, 3.0, 3.96, door, U)
        for ax, at, a, b in (('z', 12, 0, 21), ('x', 21, 7, 12), ('z', 7, 21, 26), ('x', 26, 0, 7)):   # the cut outer walls
            k.face(ax, at - .02, a, b, U - .05, U + .30, OUT, (.78, .34), .04)
            if ax == 'z':
                stones((a, U + .30, at + .02), (1, 0, 0), (0, 0, -1), b - a, .34, k.PALE, (.7, .5), .03, mortar=k.DARK)
            else:
                stones((at - .32, U + .30, b), (1, 0, 0), (0, 0, -1), .34, b - a, k.PALE, (.5, .7), .03, mortar=k.DARK)
        # the stairhead
        y0 = U - 2.2
        for q in ([(F, y0, z9), (x9, y0, z9), (x9, y0, F), (F, y0, F)], [(F, y0, F), (x9, y0, F), (x9, U - .02, F), (F, U - .02, F)], [(F, y0, z9), (F, y0, F), (F, U - .02, F), (F, U - .02, z9)]):
            flat(q, M.castle.tinted(.34, .30, .27))
        T.steps(6)
        way = [(x9, T.SZ + .06), (T.SX + .06, T.SZ + .06), (T.SX + .06, z9), (F + .05, z9)]
        for a, b in zip(way, way[1:]):
            beam((a[0], U + .98, a[1]), (b[0], U + .98, b[1]), .09, .08, M.table, sag=0)
            beam((a[0], U + .06, a[1]), (b[0], U + .06, b[1]), .10, .12, dark, sag=0)
            m = max(2, round(math.dist(a, b) / .24))
            for i in range(m + 1):
                x, z = a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m
                beam((x, U + .05, z), (x, U + (1.10 if i in (0, m) else .96), z), *((.11, .11) if i in (0, m) else (.045, .045)), wood, sag=0)

    def own(i, x, z, way='S', cell=None, size=(1, 1), tag=None, scale=1.0, tint=None, role=''):
        put_(S, i, x, z, way, cell, size, tag, fl, 1, scale, tint, role)

    def bed(cell, size, x, z, tint, by):
        place('bed', x, fl, z, 'S', tint, np.array(by))
        S.piece('bed', cell, size, 'S', 'bed', floor=1, at=(x, z))
    with part('up_in_furniture'):
        # the landing: the castle's library
        for i in (3, 5):
            own('bookshelf', i + .25 if i == 3 else 5.0, .73, 'S', (i, 0), (1, 1))
        S.piece('bookshelf', (4, 0), floor=1)
        f.armchair(S, (1, 4), 'E', fl, 1, off=(-.05, .02), turn=-15)
        f.low_table(S, (2, 4), fl, 1, off=(.10, .15))
        own('home_lectern', 5.55, 1.75, 'W', (5, 1), scale=.95)
        own('home_potted_tree', 5.95, 4.9, 'S', (5, 4), scale=.9)
        # the family's hall: a long table before the fire
        place('fireplace', MX, fl, .92, 'S', scale=1.12)
        S.piece('fireplace', (9, 0), (3, 1), floor=1)
        for x in (9.55, 11.75):
            own('home_dining_table', x, 3.45, 'S', None, scale=1.18)
        S.piece('table', (8, 3), (5, 1), floor=1)
        for i, x in enumerate((8.95, 9.95, 11.05, 12.05)):
            for way, z, cz in (('S', 2.70, 2), ('N', 4.28, 4)):
                place('chair', x, fl, z, {'S': 0, 'N': 180}[way] + R.uniform(-9, 9), (1.05, .82, .66))
                S.piece('chair', (int(x), cz), (1, 1), way, 'seat', floor=1, at=(x, z))
        own('home_armchair', 8.10, 3.45, 'E', (7, 3) if False else None, tint=(1.2, .55, .45), scale=1.05)
        own('home_sideboard', 8.05, .80, 'S', (7, 0), (2, 1), tint=WARMER, scale=.92)
        own('home_hutch', 12.75, .72, 'S', (12, 0), scale=1.0)
        own('home_wine_rack', 13.85, .72, 'S', (13, 0), scale=.9)
        # the study
        own('bookshelf', 15.62, .74, 'S', (15, 0))
        own('bookshelf', 17.25, .74, 'S', (16, 0), (2, 1))
        own('home_globe', 18.75, .95, 'S', (18, 0), scale=1.05)
        own('home_desk', 17.55, 3.05, 'S', (17, 2), (2, 2), scale=1.22)
        place('home_armchair', 17.6, fl, 2.10, 'S', (1.2, .55, .45))
        own('home_potted_tree', 19.85, .85, 'S', (19, 0), scale=.95)
        own('home_armchair', 15.55, 5.15, 'E', (15, 5), tint=(.75, .95, .7), role='seat')
        own('home_lectern', 19.6, 5.1, 'W', (19, 5), scale=.9)
        f.chest(S, (16, 5), 'S', fl, 1, (.2, .1))
        # the chapel in the tower
        own('home_altar', 23.45, .98, 'S', (22, 0), (3, 1), scale=1.10)
        own('floor_light', 21.65, .95, 'S', (21, 0), tag='candelabra')
        own('floor_light', 25.15, .95, 'S', None)
        for z, cz in ((3.05, 3), (4.55, 4)):
            for x, cx in ((22.25, 22), (24.65, 24)):
                own('fine_bench', x, z, 'N', (cx, cz), (1, 1), 'bench', scale=.88)
        # the heir's room
        bed((1, 6), (2, 2), 1.95, 6.95, (.70, .85, 1.25), (1.08, 1.02, 1.22))
        own('home_nightstand', .85, 6.12, 'S', (0, 6))
        own('home_wardrobe', 3.20, 6.14, 'S', (3, 6), tint=WARMER, scale=.96)
        own('home_desk', .80, 9.35, 'E', (0, 9), scale=1.0)
        f.chair(S, (1, 9), 'W', fl, 1, off=(.10, -.1))
        own('bookshelf', .74, 10.95, 'E', (0, 10), (1, 1), scale=.92)
        f.chest(S, (2, 8), 'S', fl, 1, (-.45, .12))
        # the ruler's bedchamber
        own('home_four_poster', 9.72, 6.98, 'S', None, scale=1.14)
        bed((8, 6), (3, 2), 9.72, 6.98, (1.15, .35, .30), (1.36, 1.14, 1.42))
        for x, cx in ((8.28, 7), (11.15, 11)):
            own('home_nightstand', x, 6.12, 'S', (cx, 6))
        f.chest(S, (9, 8), 'S', fl, 1, (.22, .20))
        place('fireplace', A1 + .62, fl, 9.55, 'E', scale=.98)
        S.piece('fireplace', (7, 9), (1, 1), 'E', floor=1)
        own('home_armchair', 8.95, 10.45, 'N', (8, 10), tint=(1.2, .55, .45), role='seat')
        own('home_wardrobe', 13.65, 6.16, 'S', (13, 6), tint=WARMER, scale=.98)
        f.small_table(S, (12, 10), 'W', fl, 1, off=(.1, -.1), out=.72)
        # the dressing room and the bath
        place('fine_tub', 17.75, fl, 9.75, 'E', (2.6, 2.1, 1.7), np.array((2.3, 1.75, 2.0)))
        lathe([(.0, .555), (.64, .555)], (17.75, fl, 9.75), M.cloth.tinted(.55, .78, .88), 16)
        S.piece('tub', (17, 9), (2, 1), floor=1, at=(17.75, 9.75))
        own('home_dress_form', 15.55, 7.28, 'S', (15, 7), scale=1.0)
        own('home_wardrobe', 16.75, 7.14, 'S', (16, 7), tint=WARMER, scale=.96)
        own('home_mirror', 17.95, 7.35, 'S', (17, 7), scale=1.0)
        own('home_washstand', 19.15, 7.25, 'S', (19, 7), scale=.95)
        own('home_folding_screen', 15.45, 10.0, 60, (15, 9), scale=1.0)
        f.chest(S, (19, 10), 'W', fl, 1, (.1, 0))
        own('home_potted_tree', 20.1, 9.0, 'S', None, scale=.9)
        own('home_clothes_table', 15.6, 11.0, 'E', None, scale=.8)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((4.1, 3.0, 3.6, 1.9, (.30, .42, .30), (.72, .56, .28)), (MX, 3.45, 6.1, 3.0, (.85, .20, .15), (.92, .66, .28)), (17.5, 3.6, 3.6, 2.6, (.22, .30, .50), (.80, .62, .30)),
                                       (23.45, 3.35, 1.1, 4.2, (.85, .16, .12), (.92, .66, .28)), (2.6, 9.1, 2.6, 2.0, (.30, .44, .66), (.86, .80, .66)), (10.2, 9.55, 3.6, 2.5, (.80, .16, .14), (.92, .66, .28)), (17.8, 8.55, 2.6, 1.0, (.70, .86, .80), (.92, .88, .76))):
            c.rug(x, z, w, d, U + .038, tint, edge)
        for cell, size in (((3, 2), (3, 2)), ((23, 3), (1, 3)), ((2, 9), (2, 1)), ((10, 9), (2, 2))):
            S.piece('carpet', cell, size, floor=1)
        for x in (8.05, 12.85):
            k.banner(x, U + 2.30, F + .05, .72, .95) if x < 9 else None
        c.picture('x', F, 4.45, U + 1.42, .95, .62, M.canvas.tinted(1.3, 1.15, .85))
        k.banner(A1 + .06, U + 2.28, 1.75, .74, 1.2, turn='E')
        place('tapestry', A1 + .08, U + .95, 7.15, 'E', scale=.95)
        place('portrait_man', 2.0, U + 1.45, B1 + .05, 'S', scale=.70)
        k.banner(23.45, U + 2.30, F + .06, .9, .85)
        place('tapestry', A3 + .08, U + .92, 5.25, 'E', scale=.92)
        # what lies on the tables
        for x, i in ((9.0, 'plate_chicken'), (9.75, 'candles'), (10.35, 'bread'), (10.75, 'platter_pig'), (11.35, 'candles'), (11.95, 'apples'), (12.45, 'cheese'), (8.75, 'goblet'), (12.6, 'jug')):
            if i == 'candles':
                c.candle(S, x, fl + .94, 3.45, 34)
                for s in (-.14, .14):
                    c.candle(None, x + s, fl + .94, 3.45, 0, .09)
            else:
                place(i, x, fl + .94, 3.45 + R.uniform(-.06, .06), R.uniform(0, 360))
        for i, x in enumerate((8.95, 9.95, 11.05, 12.05)):
            for z in (3.14, 3.78):
                place('goblet', x + .22, fl + .94, z, i * 50)
        place('books', 17.95, fl + .92, 3.05, 25)
        place('flowers', 8.05, fl + 1.20, .82, 0)
        place('cat', 8.35, fl + .03, 9.1, 40)
        c.hearth_fire(S, MX, fl + .10, 1.10, .26, 520, (0, 0, 1))
        c.hearth_fire(S, A1 + .80, fl + .09, 9.55, .24, 460, (1, 0, 0))
        k.chandelier(S, MX, U + 2.62, 3.45, .75, 110, chain=.5)
        for x, z, y, power in ((.85, 6.12, .60, 26), (8.28, 6.12, .60, 30), (11.15, 6.12, .60, 30), (2.6, 4.65, .44, 22), (17.05, 2.95, .92, 32), (.80, 9.05, .78, 24), (12.6, 10.4, .775, 24)):
            c.candle(S, x, fl + y, z, power)
        for ax, at, u, power in (('z', F, 4.15, 26), ('x', A2 + .03, 4.75, 26), ('z', F, 19.35, 24), ('z', B2 + .03, 18.55, 30), ('z', B1 + .03, 5.6, 24), ('x', A3 + .03, 2.15, 24), ('z', B1 + .03, 11.55, 22), ('x', A2 + .03, 7.35, 24)):
            o.wall_lamp(S, ax, at, u, U + 1.55, power)
        for x in (21.65, 25.15):
            lamp('B', (x, U + 1.95, 1.1), 26, CANDLE, .12, note=False)
        for x, z, power in ((3.9, 3.0, 130), (3.4, 8.8, 150), (10.4, 9.2, 160), (17.5, 3.4, 150), (17.8, 9.3, 160), (23.4, 3.6, 170), (10.5, 3.6, 110)):
            fill(x, U + 2.2, z, power)
    rooms = (('library', (1, 1, 5, 4)), ('dining_room', (7, 1, 13, 4)), ('study', (15, 1, 19, 5)), ('chapel', (21, 1, 24, 5)), ('bedroom', (1, 6, 5, 10)), ('royal_chambers', (7, 6, 13, 10)), ('bedroom', (15, 7, 19, 10)))
    for kind, cells in rooms:
        S.room(kind, cells, floor=1)
    for a, b in (((6, 3), (5, 3)), ((14, 3), (13, 3)), ((20, 3), (19, 3)), ((4, 5), (4, 4)), ((12, 5), (12, 4)), ((14, 8), (13, 8))):
        S.room_door(a, b, floor=1)
    up = [list('######' + '#' * 20)] + [list('#.....#.......#.....#....#') for _ in range(4)]
    up.append(list('#######.......#.....#....#'.replace('.......', '#######', 1)))
    up.append(list('#.....#.......############'))
    up += [list('#.....#.......#.....#     ') for _ in range(4)] + [list('#' * 21 + ' ' * 5)] + [list(' ' * 26) for _ in range(6)]
    for x, z in ((6, 3), (14, 3), (20, 3), (4, 5), (12, 5), (14, 8)):
        up[z][x] = '.'
    S.floors[1]['solid'] = [''.join(r) for r in up]


def make(plan, preview):
    S = Set('castle_stepped', W, D, 2, seed=29, storey=H, height=8.0, types=['castle'], plan=plan, res=2048)
    S.info['since'] = 9
    S.info['waits'] = True                          # until the owner says yes
    S.focal = [MX, 1.2, 1.4]
    S.view = [12.0, .8, 8.0]
    rows = (['#' * 26] + ['#.....#.......#.....#....#'] * 4 + ['#######.......#.....#....#', '#.....#.......############'] + ['#.....#.......#.....#     '] * 4
            + ['#' * 21 + ' ' * 5] + ['#.....#.......#           '] * 5 + ['#' * 15 + ' ' * 11])
    S.solid = [list(r) for r in rows]
    for x, z in ((6, 3), (6, 8), (6, 14), (14, 3), (14, 8), (20, 3), (9, 11), (10, 11), (11, 11)):
        S.solid[z][x] = '.'
    S.set_door(10, 17, (10, 16))
    for kind, cells in (('throne_room', (7, 1, 13, 10)), ('gatehouse', (7, 12, 13, 16)), ('entrance', (1, 1, 5, 4)), ('kitchen', (1, 6, 5, 10)), ('barracks_room', (1, 12, 5, 16)), ('meeting_room', (15, 1, 19, 5)),
                        ('armoury', (15, 7, 19, 10)), ('treasury', (21, 1, 24, 5))):
        S.room(kind, cells)
    for a, b in (((10, 11), (10, 10)), ((6, 3), (7, 3)), ((6, 8), (7, 8)), ((6, 14), (7, 14)), ((14, 3), (13, 3)), ((14, 8), (13, 8)), ((20, 3), (19, 3))):
        S.room_door(a, b)
    S.stairs([(0, 1), (0, 0), (1, 0)], (0, 2), (2, 0), 'N', 'E')
    S.floors[0]['stairs'].update({'foot_in': [1, 2], 'landing_in': [2, 1]})
    T.stair(S)
    for step in (floors, walls, throne_hall, gate_hall, stair_hall, kitchen, guard_room, council, armoury, treasury, outside_, above, upstairs):
        step(S)
    if preview:
        with part('in_preview'):
            c.painted_fire(1.28, .10, HZ + .02, .95)
            for x in (8.55, 12.45):
                c.painted_fire(x, .92, 10.55, .62)
        with part('up_in_preview'):
            c.painted_fire(MX, H + .11, 1.28, .85)
            c.painted_fire(A1 + .98, H + .10, 9.57, .8)
        with part('roof_preview'):
            c.painted_smoke(.6, TOP + 1.6, HZ, 4.0)
    S.spill((MX, .5, 17.5), 6.0)
    sun()
    return S


run(make)
