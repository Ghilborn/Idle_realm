"""The corner farmhouse: the approved farmhouse (farmhouse_yard.py) with its wing at the other end, so that the garden and the hens lie west of the door. One great hall fills the L;
the kitchen with the stair lies in its west end. Upstairs a passage, the parents' room at the back, the children's under the front gable, both closed.

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S . b b # . d d . w . #     S stair  b barrels    d sideboard  w spinning wheel
  1   S . . . . # H . . . . . #     H hearth on the inner wall, looks east
  2   . . . . . # H . T T . . #     T long table, benches
  3   o . . . . # . . T T . c #     o stove    c chest
  4   h . K . . . . . T T . . #     h dresser   K kitchen table
  5   f . . . s # . . . . . . #     f flour   s sacks
  6   # # # # # # a . . . . . #     a armchairs by the window
  7   garden      a . . . . p #     p produce table
  8   hens        . . . . . p #
  9               t . . . . . #     t tools and boots by the door
 10               # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, greens, hearth, hung, linen  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 13, 11, 7, 6


def kitchen(S):
    with part('in_furniture'):
        own(S, 'home_stove', .92, 3.25, 'E', scale=.98, tag='stove'), own(S, 'home_hutch', F + .32, 4.50, 'E', scale=(1.1, 1, 1), tag='shelf'), own(S, 'home_barrel_flour', .70, 5.55, 'E', scale=1.05)
        own(S, 'home_kitchen_table', 2.95, 3.95, 'S', scale=.98, tag='table'), f.stool(S, (2, 5), off=(.1, -.25)), f.barrel(S, (3, 0), at=(3.62, .75)), S.north is not None or f.barrel(S, at=(4.45, .78), s=.9, plan=False), own(S, 'fine_sacks', 4.75, 5.95, 'N', scale=.80)
    with part('in_props'):
        h.hanging(F, 5.4, 3.85, n=5), fa.churn(1.45, 0, 5.98, 1.05), place('home_basket_greens', 2.15, 0, 6.15, 70), place('home_basket_roots', 2.75, 0, 6.25, 30), place('fine_bucket', 1.62, 0, 2.95, 60, scale=.9)
        c.candle(S, 2.68, .90, 3.95, 26), place('bread', 3.18, .90, 4.0, 20), o.wall_lamp(S, 'x', F, 3.9, 1.95, 28), o.wall_lamp(S, 'x', F, 5.6, 1.95, 28), o.wall_lamp(S, 'z', F, 4.05, 1.95, 26)


def hall(S, preview):
    hearth(S, 6.94, 2.10, 'E', 1.06, preview, power=540), craft.mark(S, 'cooking', 'fireplace', 'cooking_pot')
    with part('in_furniture'):
        f.long_table(S, (9, 2), (1, 3), off=(.10, .05))
        own(S, 'home_sideboard', 8.15, .70, 'S', tag='shelf'), own(S, 'st_spinning', 10.95, .98, 'S', scale=.96), craft.seat(S, (10, 1), 'N', off=(.42, .42)), f.chest(S, (11, 3), 'W', 0, 0, (.35, .1))
        f.armchair(S, (6, 7), 'E', off=(.25, .15), turn=12), own(S, 'home_produce_table', 12.05, 8.15, 'W', tag='table'), f.low_table(S, (6, 8), off=(.25, .25), size=(.60, .75))
        own(S, 'fine_crates', 11.95, 9.95, 'N', scale=.72)
    with part('in_props'):
        f.cooking_pot(S, None, h=.62, at=(7.12, 2.10), plan=False), c.logs_pile(6.60, .02, 3.55, .44, .50, .40, 'z'), fa.cradle(S, 7.65, .02, 6.35, 38)
        c.rug(9.6, 3.5, 2.9, 3.6, tint=(.62, .40, .30), edge=(.30, .24, .15)), S.piece('carpet', (8, 2), (3, 3)), fa.mat(9.5, 9.55, 1.5, 1.0), h.boots(7.75, 10.25), c.rug(7.6, 7.75, 1.7, 1.5, tint=(.66, .74, .48), edge=(.30, .28, .16))
        for z in (2.6, 4.3):
            c.candle(S, 9.6, .79, z, 28)
        place('home_tool_wall', XA + F + .56, .28, 9.45, 'E', scale=.92), c.candle(S, 6.75, .46, 8.75, 24), place('books', 6.75, .46, 8.5, 20)
        c.picture('z', F + .02, 9.65, 1.62, .62, .5, M.canvas.tinted(1.3, 1.15, .85)), o.wall_lamp(S, 'z', F, 6.85, 1.85, 26), o.wall_lamp(S, 'z', F, 12.15, 1.85, 28), o.wall_lamp(S, 'x', XA + F, 7.45, 1.95, 30), o.wall_lamp(S, 'x', XA + F, 5.75, 1.95, 28)
        place('fine_one_sack', 6.85, 0, 10.35, 40), f.sack(S, at=(12.25, 6.85), s=.95, plan=False), place('home_basket_fruit', 11.75, 0, 6.55, 20, scale=1.1)


def yard(S):
    h.garden(1.0, 8.55, 5.1, 10.35), h.coop(4.65, 7.75, -20)
    with part('base'):
        c.logs_pile(W + .08, -.08, 2.25, 1.75, .85, .42, 'z', .085), o.tub(7.95, D + .42, -.09), flags(XA - 1.35, ZB + .05, XA - .02, ZB + 1.3, -.085, M.mortar.tinted(.74, .67, .57), (.66, .54))
    with part('front_wall'):
        f.barrel(S, at=(.65, ZB + .45), plan=False, h=-.09), f.barrel(S, at=(1.32, ZB + .42), s=.85, plan=False, h=-.09), f.bench(S, (11, D), (2, 1), plan=False)
    greens((W + .28, .8), (W + .30, 6.4), (6.2, D + .3), (2.6, ZB + .3))


def upstairs(S, g):
    fl = g.attic(walls=(('x', 5, 0, 3, 2, h.WARM), ('z', 3, 5, 12, None, h.WARM), ('z', 6, 6, 12, 8, h.BLUE)), looks=(('z', 5.6, 13, h.WARM), ('w', 6.6, 11, h.BLUE)), tint=h.LIME)
    with part('up_in_furniture'):
        bed(S, (9, 0), (2, 2), 10.15, 1.22, tint=(1.0, .74, .60), by=(1.16, 1.05, 1.26), fl=fl, floor=1), own(S, 'home_nightstand', 8.75, .62, h=fl, floor=1), own(S, 'home_wardrobe', 7.45, .64, h=fl, floor=1, tint=h.QUIET, scale=.90), own(S, 'home_washstand', 11.75, .64, h=fl, floor=1, scale=.76), f.chest(S, (6, 0), 'S', fl, 1, (.0, .1))
        bed(S, (6, 7), (1, 2), 7.05, 8.15, tint=(.55, .62, 1.7), by=(.92, .95, 1.16), fl=fl, floor=1), bed(S, (10, 7), (2, 1), 11.55, 7.72, 'W', tint=(1.0, .92, .55), by=(.92, .92, 1.16), fl=fl, floor=1), f.chest(S, (11, 9), 'W', fl, 1, (.2, .0)), f.low_table(S, (9, 9), fl, 1, off=(-.1, -.1), size=(.60, .85)), f.stool(S, (8, 9), fl, 1, (.1, .1))
        linen(S, (3, 0), 3.42, .58, fl, 1), own(S, 'st_loom', 1.55, 5.55, 'E', h=fl, floor=1, scale=.88), craft.seat(S, (2, 5), 'W', fl, 1, (.32, .05)), own(S, 'home_basket_grain', .75, 4.1, h=fl, floor=1), own(S, 'home_potted_tree', 12.3, 4.4, h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((8.6, 2.6, 2.6, 1.1, (.80, .46, .38), (.34, .22, .13)), (9.2, 8.9, 1.8, 1.4, (.62, .40, .30), (.30, .24, .15)), (8.4, 5.2, 4.8, 1.0, (.66, .74, .48), (.30, .28, .16)), (3.9, 3.0, 1.4, 1.6, (.40, .50, .62), (.56, .44, .24))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for x, z, t in ((.7, 4.75, (.80, .30, .22)), (3.3, 5.9, (.92, .86, .70)), (3.6, 5.7, (.36, .44, .60))):
            lathe([(0, 0), (.09, .03), (.12, .11), (.09, .19), (0, .22)], (x, fl, z), M.cloth.tinted(*t), 8)
        c.candle(S, 8.75, fl + .6, .62, 26), c.candle(S, 9.4, fl + .46, 9.4, 24), place('books', 9.4, fl + .46, 9.7, 40)
        o.wall_lamp(S, 'z', F, 6.55, fl + 1.6, 26), o.wall_lamp(S, 'z', F, 9.45, fl + 1.65, 28), o.wall_lamp(S, 'z', 3.72, 7.2, fl + 1.5, 28), o.wall_lamp(S, 'z', 3.72, 10.8, fl + 1.5, 28), o.wall_lamp(S, 'z', 6.72, 9.8, fl + 1.5, 28), o.wall_lamp(S, 'x', F, 4.0, fl + 1.5, 26)
        c.picture('z', 6.74, 11.5, fl + 1.60, .72, .46, M.canvas.tinted(1.2, 1.05, .8))
        for x, z, power in ((9.0, 2.3, 100), (9.5, 8.9, 100), (8.4, 5.0, 70), (2.8, 4.4, 90)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (6, 1, 11, 2), floor=1), S.room('bedroom', (7, 7, 11, 9), floor=1)


def make(plan, preview):
    S = Set('farmhouse_corner', W, D, 2, seed=241, storey=2.6, height=8.0, types=['farmhouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.6, 1.0, 2.1], [6.6, .8, 5.2]
    g = House(S, W, D, north=4.5, ZB=ZB, wing=(XA, W), roof='thatch', wall='stone', gable='boards', pitch=1.06, door=(9.5, 'wing'), shutter=(.62, .42, .32))
    g.wall('x', XA, 0, 6, 4, tint=h.WARM, flush=True)
    g.stair()
    S.room('kitchen', (1, 2, 5, 5)), S.room('living_room', (7, 1, 11, 9), public=True)
    g.floor('tiles', F, F, XA + .04, ZB - F, (.96, .84, .72)), g.floor('planks', XA + F, F, W - F, ZB - F, (.90, .70, .52)), g.floor('planks', XA + F, ZB - F, W - F, D - F, (.90, .70, .52))
    g.inside(tint=h.WARM, looks=(('x', 0, 7, 'plaster', h.LIME), ('z', 0, 5.7, 'plaster', h.LIME)))
    kitchen(S), hall(S, preview)
    g.light((2.5, 4.7, 160), (10.2, 5.8, 170), (8.6, 8.4, 130), (8.0, 1.4, 80))
    g.front(windows=(('z', ZB, 3.2, 1.1, 1.0, .1), ('z', D, 7.45, 1.0, 1.0, .1), ('z', D, 11.7, 1.1, 1.0, .1), ('x', W, 2.3, 1.0, .9, .3), ('x', W, 5.4, 1.0, .9, .3), ('x', W, 8.7, 1.0, .9, .3)), door_wood=(.70, .46, .36))
    yard(S)
    g.roofs(dormers=((2.9, 'main', 5.7),), chimneys=((6.33, 1.55, 7.43, 2.55),), win=(1.3, 1.1), side=(1.0, .9))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
