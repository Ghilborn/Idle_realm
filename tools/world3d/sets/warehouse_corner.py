"""The corner warehouse: dark boards on a stone foot under slates, the great doors in a wing at the east end with the hoist over them, the clerk's room at the west end.
After the approved warehouse (warehouse_hoist.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3
  0   # d d j # . L L L L . C C #     d the clerk's desk  j ledgers   L the loft with bales and carpets, crates under it   C casks
  1   # . . . # . . . . . . . . #
  2   # . . . # . . . . . . . b #     b barrels
  3   # . . . . . . . . . . . b #
  4   # . . . # . . . . . . . s #     s sacks
  5   # s . . # t t . . . . . k #     s strongbox  t planks, steel   k crates
  6   # # # # # # # # . . . . . #
  7                 # s . . . g #     s the scales  g grain
  8                 # w . . . c #     w chests from over the sea   c cloth bales
  9                 # w . . . c #
 10                 # # D D D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D, ZB, XA = 14, 11, 7, 8
DX = 11.0
OAK = M.oak.tinted(.90, .70, .52)
WH = building('warehouse_hoist')


def store(S):
    with k.moved(S, 3, 0):
        WH.loft(S)
    with part('in_furniture'):
        own(S, 'home_cask_rack', 12.45, .82, 'S', scale=1.18)
        for x, z, y, s in ((13.28, 2.35, 0, 1.0), (13.26, 3.12, 0, 1.05), (13.28, 2.74, .84, .95)):
            f.barrel(S, at=(x, z), h=y, s=s, plan=False)
        S.piece('barrel', (13, 2), (1, 2), 'W')
        own(S, 'fine_sacks', 13.12, 4.30, 'W', scale=1.08), own(S, 'fine_crates', 13.05, 5.65, 'W', scale=.95), own(S, 'home_barrel_grain', 13.25, 7.05, 'W', scale=1.1)
        WH.scales(S, 9.0, 7.5), own(S, 'fine_chest_shut', 8.85, 8.75, 'E', scale=1.0, tint=(1.15, .95, .8)), own(S, 'fine_chest_open', 8.85, 9.75, 'E', scale=.9)
        WH.bale(13.15, 0, 8.30, (.95, .62, .76), (.92, .84, .70), 88), WH.bale(13.18, 0, 9.28, (.80, .54, .74), (1.0, .72, .52), 94), WH.bale(13.15, .62, 8.75, (.90, .46, .68), (.62, .70, .74), 86)
        S.piece('crate', (13, 8), (1, 2), 'W')
        own(S, 'home_plank_stack', 6.05, 6.15, 'N', scale=.92), own(S, 'home_steel_bars', 7.65, 6.25, 'N', scale=1.05)
    with part('in_props'):
        for i in range(5):                                # what the open chest holds: silk
            t = ((.76, .20, .26), (.24, .40, .64), (.92, .74, .34), (.40, .56, .40), (.88, .84, .78))[i]
            WH.roll((8.75 + .02 * i, .36 + .02 * (i % 2), 9.50 + i * .10), (9.02 + .02 * i, .40, 9.52 + i * .10), .055, t)
        c.lantern(S, DX, 2.05, 5.2, 330, 1.45, group='A', hang=.75)
        o.wall_lamp(S, 'z', F, 11.35, 2.25, 32), o.wall_lamp(S, 'x', 4.72, 1.7, 2.1, 30), o.wall_lamp(S, 'x', 4.72, 5.0, 2.1, 30), o.wall_lamp(S, 'x', XA + F, 8.25, 2.05, 34)
        bring('out_rope_bundle', 5.15, 0, 4.9, 20, .85), fa.litter(8.6, 3.6, 2.2, 1.2, n=14)


def clerk(S):
    with part('in_furniture'):
        own(S, 'home_desk', 1.65, .88, 'S', scale=1.05), f.chair(S, (1, 1), 'N', off=(.18, .15)), own(S, 'sn_shelf_jars', 3.55, .80, wear=OAK), own(S, 'fine_chest_shut', .95, 5.25, 'E', scale=1.0)
        own(S, 'home_hutch', .75, 3.45, 'E'), f.stool(S, (3, 5), 0, 0, (.1, .1))
    with part('in_props'):
        c.candle(S, 1.95, .80, .82, 34), place('books', 1.30, .80, .86, 20), place('coins', 1.65, .80, 1.02, 0), hung('home_key_board', 'E', F, 2.35)
        c.rug(2.45, 3.35, 1.7, 2.0, tint=(.36, .46, .52), edge=(.22, .20, .18)), o.wall_lamp(S, 'z', F, 2.72, 1.95, 28), o.wall_lamp(S, 'x', F, 4.5, 1.95, 28)


def make(plan, preview):
    S = Set('warehouse_corner', W, D, 1, seed=347, storey=3.2, height=8.8, types=['warehouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [DX, 1.9, 5.2], [7.2, .8, 5.0]
    g = House(S, W, D, north=5.5, ZB=ZB, wing=(XA, W), H=3.2, roof='slate', tint=(.80, .84, .92), wall='board', wood=M.oak.tinted(.62, .48, .40), gable='boards', pitch=1.02, wpitch=1.05, door=(DX, 'wing'), shutter=(.34, .42, .50))
    g.wall('x', 4, 0, 5, 3, tint=(1.02, .94, .80))
    S.room('office', (1, 1, 3, 5)), S.room('warehouse_floor', 'auto', public=True)
    warm = M.mortar.tinted(.76, .64, .51)
    with part('in_floor'):
        flags(4.6, F, W - F, ZB - F, 0, warm, (.80, .64)), flags(XA + F, ZB - F, W - F, D, 0, warm, (.80, .64)), planks(F, F, 4.62, ZB - F, .015, M.oak.tinted(.66, .50, .38), .27)
        for x in (DX - .62, DX + .62):               # iron tracks worn by the carts
            planks(x - .17, 4.2, x + .17, D, .018, M.planks_old.tinted(.72, .60, .50), .34, along='z', under=False)
    g.inside(look='stone', tint=(1.30, 1.18, 1.0), looks=(('z', 0, 4.5, 'plaster', (1.02, .94, .80)), ('x', 0, 7, 'plaster', (1.02, .94, .80))))
    store(S), clerk(S)
    g.light((8.0, 3.8, 140), (11.4, 3.4, 110), (11.0, 8.4, 130), (2.4, 3.4, 130))
    g.front(windows=(('z', ZB, 2.2, 1.1, .9, .2), ('z', ZB, 6.0, 1.2, .8, .2), ('x', W, 3.0, 1.2, .8, .2), ('x', W, 8.0, 1.1, .8, .2)), door_wood=(.50, .36, .26), hood=False, door_w=3.2)
    with part('base'):
        flags(.1, ZB + .05, XA - .05, D - .4, -.085, M.mortar.tinted(.70, .64, .57), (.72, .60)), flags(DX - 2.2, D + .05, DX + 2.2, D + 1.4, -.085, M.mortar.tinted(.70, .64, .57), (.72, .60))
    with part('front_wall'):
        f.crate(S, None, at=(7.25, ZB + .65), h=-.08, s=.86, turn=4, plan=False), f.crate(S, None, at=(7.22, ZB + .62), h=.72, s=.62, turn=-12, plan=False), f.crate(S, None, at=(6.25, ZB + .55), h=-.08, s=.66, turn=14, plan=False)
        f.barrel(S, None, at=(4.4, ZB + .5), h=-.08, plan=False), f.barrel(S, None, at=(3.75, ZB + .5), h=-.08, s=.9, plan=False), WH.bale(.95, -.08, ZB + .6, (.95, .6, .75), (.92, .84, .70), -4), place('barrow', 3.0, -.08, 9.2, 70, scale=1.0)
    with part('up_front'):
        dark = OAK.tinted(.7, .7, .7)
        beam((DX, 5.35, D - .2), (DX, 5.35, D + 1.35), .20, .22, dark, sag=0), beam((DX, 4.65, D + .02), (DX, 5.24, D + .85), .11, .12, dark, sag=0)
        tube([(DX, 5.25, D + 1.15), (DX, 4.0, D + 1.15)], .02, M.rope, 5), obox((DX, 3.92, D + 1.15), (.10, .16, .06), M.iron)
    greens((W + .28, 1.4), (W + .28, 6.4), (.3, 10.2), (5.6, 10.3))
    g.roofs(dormers=((3.6, 'main', ZB - 1.0),), win=(1.1, 1.0), side=(1.0, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
