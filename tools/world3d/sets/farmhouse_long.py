"""The longhouse: the approved farmhouse (farmhouse_yard.py) as one straight house, broad side to the lane. The door opens into the hall with the great fire; the kitchen with the stair lies
west of it, the parents' room east. Upstairs a passage runs along the back, three closed rooms open from it. Field stone, thatch, boarded gables, a kitchen garden before the front.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   S S . b . # . d d w . # n B B #     S stair  b barrels     d sideboard  w spinning wheel    B bed  n nightstand
  1   S . . . . # . . . . . # . B B #
  2   . . . . . # H T T . . # . . . #     H hearth on the inner wall, looks east   T long table, benches
  3   o . . . . # H T T . . # . . w #     o stove    w wardrobe
  4   h . K . . # . T T . . # . . . #     h dresser with the plates   K kitchen table
  5   f . . . . # . . . . . . . . c #     f flour    c chest
  6   s . . . . . . . . . . # t . . #     s sacks under the tools     t washstand
  7   # # # # # # # # D # # # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung, linen  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 16, 8


def kitchen(S):
    with part('in_furniture'):
        own(S, 'home_stove', .92, 3.35, 'E', scale=.98, tag='stove'), own(S, 'home_hutch', F + .32, 4.62, 'E', scale=(1.1, 1, 1), tag='shelf'), own(S, 'home_barrel_flour', .70, 5.62, 'E', scale=1.05)
        own(S, 'home_kitchen_table', 2.72, 4.95, 'S', scale=.98, tag='table'), f.stool(S, (3, 5), off=(.1, .25)), own(S, 'fine_sacks', .84, 6.62, 'E', scale=.86)
        f.barrel(S, (3, 0), at=(3.62, .75)), S.north is not None or f.barrel(S, at=(4.45, .78), s=.9, plan=False)
        place('home_tool_wall', F + .56, .28, 6.62, 'E', scale=1.0)
    with part('in_props'):
        h.hanging(F, 5.4, 3.95, n=5), fa.churn(1.15, 0, 5.78, 1.05), place('home_basket_greens', 2.05, 0, 6.75, 70), place('home_basket_roots', 2.62, 0, 6.82, 30), place('fine_bucket', 1.55, 0, 3.05, 60, scale=.9)
        c.candle(S, 2.45, .90, 4.95, 26), place('bread', 2.95, .90, 5.0, 20), o.wall_lamp(S, 'x', F, 4.0, 1.85, 28), o.wall_lamp(S, 'x', F, 5.95, 1.95, 28), o.wall_lamp(S, 'z', F, 4.05, 1.95, 26)


def hall(S, preview):
    hearth(S, 6.36, 2.95, 'E', 1.06, preview, power=540), craft.mark(S, 'cooking', 'fireplace', 'cooking_pot')
    with part('in_furniture'):
        f.long_table(S, (8, 2), (1, 3), off=(.10, .05))
        own(S, 'home_sideboard', 7.55, .72, 'S', tag='shelf'), own(S, 'st_spinning', 9.55, .98, 'S', scale=.96), craft.seat(S, (9, 1), 'N', off=(.22, .30))
        f.armchair(S, (6, 5), 'N', off=(.15, -.35), turn=-20)
    with part('in_props'):
        f.cooking_pot(S, None, h=.62, at=(6.54, 2.95), plan=False), c.logs_pile(6.02, .02, 4.45, .44, .50, .40, 'z'), fa.cradle(S, 7.15, .02, 5.75, 38)
        c.rug(8.6, 3.5, 2.9, 3.6, tint=(.62, .40, .30), edge=(.30, .24, .15)), S.piece('carpet', (7, 2), (3, 3)), fa.mat(8.5, 6.72, 1.5, 1.0), h.boots(9.35, 7.3)
        for z in (2.6, 4.3):
            c.candle(S, 8.6, .79, z, 28)
        c.picture('z', F + .02, 6.45, 1.62, .62, .5, M.canvas.tinted(1.3, 1.15, .85)), o.wall_lamp(S, 'z', F, 8.55, 1.75, 28), o.wall_lamp(S, 'x', 5.72, 5.05, 1.85, 28), o.wall_lamp(S, 'z', F, 10.55, 1.75, 26)
        place('fine_one_sack', 10.45, 0, 7.35, 40)


def bedroom(S):
    with part('in_furniture'):
        bed(S, (13, 0), (2, 2), 14.45, 1.30, tint=(1.0, .74, .60), by=(1.16, 1.05, 1.26)), own(S, 'home_nightstand', 13.05, .62)
        own(S, 'home_wardrobe', 12.35, 2.35, 'E', tint=h.QUIET, scale=.92), own(S, 'home_washstand', 12.2, 6.55, 'E', scale=.80), f.chest(S, (14, 5), 'W', 0, 0, (.15, .1)), own(S, 'home_armchair', 15.0, 3.75, 'W', tint=(.80, .95, 1.1))
    with part('in_props'):
        c.rug(13.75, 3.75, 2.2, 1.7, tint=(.40, .50, .62), edge=(.56, .44, .24)), S.piece('carpet', (13, 3), (1, 2)), c.candle(S, 13.05, .60, .62, 28)
        o.wall_lamp(S, 'z', F, 15.25, 1.95, 28), o.wall_lamp(S, 'x', 11.72, 3.7, 1.95, 30), c.picture('z', F + .02, 14.45, 1.75, .72, .46, M.canvas.tinted(1.2, 1.05, .8))


def yard(S):
    h.garden(10.6, D + .75, 15.6, D + 2.15), h.coop(5.15, D + 1.05, 20)
    with part('base'):
        c.logs_pile(W + .08, -.08, 2.25, 1.75, .85, .42, 'z', .085), o.tub(9.95, D + .42, -.09)
    with part('front_wall'):
        f.barrel(S, at=(.95, D + .45), plan=False, h=-.09), f.barrel(S, at=(1.62, D + .42), s=.85, plan=False, h=-.09)
    greens((W + .28, .8), (W + .30, 6.4), (.2, D + .35), (3.2, D + .3))


def upstairs(S, g):
    fl = g.attic(walls=(('z', 3, 0, 5, 3, h.BLUE), ('z', 3, 5, 10, 8, h.WARM), ('z', 3, 10, 15, 13, h.LIME), ('x', 5, 3, 7, None, h.BLUE), ('x', 10, 3, 7, None, h.WARM)), looks=(('x', 3.6, 8, h.BLUE),), tint=h.LIME)
    with part('up_in_furniture'):
        bed(S, (0, 4), (1, 2), .98, 5.12, tint=(.55, .62, 1.7), by=(.92, .95, 1.16), fl=fl, floor=1), bed(S, (4, 4), (1, 2), 4.55, 5.12, tint=(1.0, .92, .55), by=(.92, .95, 1.16), fl=fl, floor=1)          # the children
        f.chest(S, (2, 6), 'N', fl, 1, (.0, .2)), own(S, 'home_nightstand', 1.98, 4.42, h=fl, floor=1, scale=.9)
        bed(S, (6, 4), (2, 2), 7.05, 5.05, tint=(.75, .95, .62), by=(1.10, 1.02, 1.20), fl=fl, floor=1), own(S, 'home_wardrobe', 9.65, 4.42, h=fl, floor=1, tint=h.QUIET, scale=.84), f.chest(S, (9, 6), 'W', fl, 1, (.1, .1))       # the grandparents
        own(S, 'st_loom', 12.1, 4.95, 'S', h=fl, floor=1, scale=.92), craft.seat(S, (11, 6), 'N', fl, 1, (.55, -.12)), own(S, 'home_basket_grain', 14.9, 4.6, h=fl, floor=1), own(S, 'st_workbench', 15.0, 5.9, 'W', h=fl, floor=1, scale=.82, tag='table')
        linen(S, (3, 0), 3.42, .58, fl, 1), f.chest(S, (6, 0), 'S', fl, 1, (.0, .2)), own(S, 'home_sideboard', 9.35, .66, h=fl, floor=1, scale=.85, tag='shelf'), own(S, 'fine_crates', 14.7, .95, 'W', h=fl, floor=1, scale=.72), own(S, 'home_potted_tree', 12.2, .75, h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((2.75, 6.0, 1.7, 1.3, (.62, .40, .30), (.30, .24, .15)), (8.4, 6.5, 2.0, 1.2, (.66, .74, .48), (.30, .28, .16)), (13.4, 6.4, 1.8, 1.2, (.40, .50, .62), (.56, .44, .24)), (8.2, 2.35, 4.6, 1.0, (.80, .46, .38), (.34, .22, .13))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for x, z, t in ((11.1, 5.4, (.80, .30, .22)), (11.3, 5.75, (.92, .86, .70)), (13.4, 5.2, (.36, .44, .60))):
            lathe([(0, 0), (.09, .03), (.12, .11), (.09, .19), (0, .22)], (x, fl, z), M.cloth.tinted(*t), 8)
        c.candle(S, 1.98, fl + .55, 4.42, 26), c.candle(S, 9.35, fl + .95, .66, 26), place('flowers', 9.7, fl + .95, .66), c.picture('z', 3.74, 7.05, fl + 1.60, .72, .46, M.canvas.tinted(1.2, 1.05, .8))
        o.wall_lamp(S, 'z', 3.72, 2.35, fl + 1.5, 28), o.wall_lamp(S, 'z', 3.72, 6.0, fl + 1.5, 28), o.wall_lamp(S, 'z', 3.72, 11.6, fl + 1.5, 28), o.wall_lamp(S, 'z', F, 7.9, fl + 1.6, 26), o.wall_lamp(S, 'z', F, 13.4, fl + 1.6, 26)
        for x, z, power in ((2.7, 6.1, 95), (8.0, 6.1, 95), (13.2, 6.0, 95), (6.0, 1.9, 80), (12.0, 1.9, 80)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 4, 4, 6), floor=1), S.room('bedroom', (6, 4, 9, 6), floor=1), S.room('weaving_room', (11, 4, 14, 6), floor=1)


def make(plan, preview):
    S = Set('farmhouse_long', W, D, 2, seed=239, storey=2.6, height=8.0, types=['farmhouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.6, 1.0, 2.95], [7.8, .8, 4.0]
    g = House(S, W, D, north=4.5, roof='thatch', wall='stone', gable='boards', pitch=1.02, door=(8.5, 'main'), shutter=(.50, .60, .42))
    g.wall('x', 5, 0, 7, 6, tint=h.WARM), g.wall('x', 11, 0, 7, 5, tint=h.LIME)
    g.stair()
    S.room('kitchen', (1, 2, 4, 6)), S.room('living_room', (6, 1, 10, 6), public=True), S.room('bedroom', (12, 1, 14, 6))
    g.floor('tiles', F, F, 5.46, D - F, (.96, .84, .72)), g.floor('planks', 5.72, F, 11.46, D - F, (.90, .70, .52)), g.floor('planks', 11.72, F, W - F, D - F, (.96, .76, .58))
    g.inside(tint=h.WARM, looks=(('x', 0, 8, 'plaster', h.LIME), ('z', 0, 5.7, 'plaster', h.LIME), ('z', 11.7, 16, 'plaster', h.BLUE)))
    kitchen(S), hall(S, preview), bedroom(S)
    g.light((2.5, 4.9, 170), (9.2, 5.6, 170), (8.0, 1.6, 90), (13.8, 3.6, 150))
    g.front(windows=(('z', D, 2.1, 1.1, 1.0, .1), ('z', D, 5.4, 1.1, 1.0, .1), ('z', D, 11.2, 1.1, 1.0, .1), ('z', D, 14.2, 1.1, 1.0, .3), ('x', W, 2.3, 1.0, .9, .3), ('x', W, 5.7, 1.0, .9, .3)), door_wood=(.66, .56, .42))
    yard(S)
    g.roofs(dormers=((3.2, 'main', 6.5), (12.8, 'main', 6.5)), chimneys=((5.75, 2.4, 6.85, 3.4),), side=(1.1, 1.0))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
