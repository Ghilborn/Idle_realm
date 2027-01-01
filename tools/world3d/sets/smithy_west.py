"""The smithy on a corner: the shop in a wing at the west end, the forge along the back with a wide hatch into the open angle, where the ore lies. After the approved smithy (smithy_hatch.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S j . # c F F b M M . #     F forge  b bellows  M smelter  c coal   S stair  j shelf
  1   S . . . # q . . . M M . #     q quenching trough
  2   S . . . # . . A . . g . #     A anvil  g grindstone
  3   c . . . . . . . . . i . #     i bars of steel   c chest
  4   # # # # # . . . C C C C #     C counter at the hatch
  5   a . . . . . . # h h h # #     h the hatch   a suits of armour on their stands
  6   a . T T . . . #
  7   a . T T . U U #   ore, coal, a mine cart     T swords on red cloth  U armour
  8   . . . . . U U #
  9   # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB = 13, 10, 6
SM = building('smithy_hatch', (("own(S, 'fine_crates', 1.25, 4.98, 'N', scale=.90)", "None"), ("f.barrel(S, (2, 4), at=(2.62, 5.05)), f.barrel(S, at=(3.30, 5.08), s=.92, plan=False)", "None"), ("o.wall_lamp(S, 'x', F, 3.42, 1.85, 30), c.coat(F + .06, 1.85, 4.75, (.40, .30, .22))", "o.wall_lamp(S, 'x', F, 3.0, 1.95, 30)")))
UP = building('timber_yard', (("own(S, 'home_desk', 11.95, 2.65, 'W', h=fl, floor=1, scale=1.05)", "own(S, 'home_t2_suit_plate', 11.95, 2.65, 'W', h=fl, floor=1, scale=.92)"), ("tint=(.95, .78, .42), by", "tint=(1.05, .50, .40), by"), ("(3.3, 7.45, 2.8, 1.5, (.50, .60, .40)", "(3.3, 7.45, 2.8, 1.5, (.66, .32, .26)")))
TINT = (1.22, 1.14, 1.04)


def shop(S, g):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 9.1, 4.45, tint=(.9, .84, .8)), own(S, 'sn_goods_2', 11.1, 4.45, tint=(.9, .84, .8))
        S.floors[0]['furniture'][-1]['staff'] = [9, 3]
        own(S, 'home_t2_sword_table', 2.75, 6.75, 'S', scale=1.0), own(S, 'home_t2_armour_flat', 5.75, 7.55, 'S', scale=.96)
        own(S, 'home_t2_suit_plate', .92, 5.75, 'E', scale=.96), own(S, 'home_suit_plate', .92, 6.8, 'E', scale=.96, tint=(1.9, 1.85, 1.8)), own(S, 'home_t2_suit_leather', .92, 7.85, 'E', scale=.96)
    with part('in_props'):
        hung('home_t2_shield_wall', 'S', 4.72, 1.6, .35, .9), o.wall_lamp(S, 'x', F, 6.3, 2.12, 30), o.wall_lamp(S, 'x', F, 8.4, 2.0, 28), o.wall_lamp(S, 'z', 4.72, 3.3, 2.0, 28)
        c.lantern(S, 9.9, 2.05, 4.2, 120, 1.2, hang=.55), place('coins', 9.0, 1.02, 4.45, 0), c.rug(3.8, 8.3, 1.4, .9, tint=(.55, .30, .26), edge=(.24, .20, .16))


def make(plan, preview):
    S = Set('smithy_west', W, D, 2, seed=467, storey=2.6, height=8.0, types=['blacksmith'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [6.75, 1.0, 1.2], [6.4, .8, 4.4]
    g = House(S, W, D, north=2.5, ZB=ZB, wing=(0, 8), roof='slate', tint=(.62, .66, .72), wall='stone', stone=M.fieldstone.tinted(1.30, 1.24, 1.16), gable='framed', lime=M.plaster.tinted(1.7, 1.5, 1.2), pitch=1.12, door=(3.5, 'wing'), shutter=(.30, .34, .40))
    g.wall('x', 4, 0, 4, 3, look='fieldstone', tint=TINT), g.wall('z', 4, 0, 4, None, look='fieldstone', tint=TINT)
    g.stair()
    S.room('storeroom', (1, 1, 3, 3)), S.room('forge', (5, 1, 11, 4)), S.room('shop_floor', (1, 5, 6, 8), public=True)
    g.floor('flags', F, F, W - F, 5.72, (.70, .62, .54)), g.floor('flags', F, 5.72, 8 - F, D - F, (.80, .70, .60))
    g.inside(look='fieldstone', tint=TINT)
    SM.forge(S, g), SM.store(S, g), shop(S, g)
    g.light((2.6, 7.4, 90), (5.8, 6.4, 100), (8.8, 2.8, 100), (2.6, 2.4, 100))
    g.front(windows=(('z', D, 1.7, 1.2, 1.0, .1), ('z', D, 6.0, 1.2, 1.0, .1), ('x', 8, 8.0, 1.0, .9, .1), ('x', W, 2.8, 1.0, .9, .1)), door_wood=(.46, .44, .44), open_=(('z', ZB, 8.5, 12.3, .96, 2.28),))
    with part('base'):
        flags(8.05, 6.05, W - .05, 9.7, -.085, M.mortar.tinted(.62, .57, .52), (.70, .58))
    with part('front_wall'):
        beam((8.5, .98, ZB + .10), (12.3, .98, ZB + .10), .36, .09, SM.OAK, sag=0)
        for i in range(13):
            x = 8.62 + i * .30
            beam((x, 2.36, ZB + .06), (x, 2.72, ZB + .98), .28, .04, SM.OAK.tinted(.66, .50, .38), sag=0, up=(0, 1, 0))
        for x in (8.7, 12.1):
            beam((x, 1.62, ZB + .08), (x, 2.62, ZB + .86), .05, .05, M.iron, sag=0)
        place('mine_cart', 10.6, -.08, 8.85, 200, scale=.88), place('ore_heap', 12.1, -.10, 8.6, 40, scale=.72), f.barrel(S, at=(8.6, 8.9), plan=False, h=-.06), f.crate(S, at=(6.9, D + .45), s=.62, turn=5, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 5.2), (12.6, 9.6))
    sign(S, 'blacksmith', 4.65, D, .10)
    g.roofs(dormers=((10.6, 'main', ZB - 1.1),), chimneys=((6.1, .15, 7.4, 1.35),), win=(1.3, 1.1), side=(1.0, .9))
    UP.upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
