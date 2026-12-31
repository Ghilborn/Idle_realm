"""The long warehouse: one stone hall under clay tiles, broadside to the street, great doors in the middle and a loading dormer with a hoist over them. Goods along the walls, sorted; the middle is free for the cart.
After the approved warehouse (warehouse_hoist.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   # C C L L L L r . j . # d d #     C casks  L the loft with bales and carpets, crates under it  r j shelves  d the clerk's desk, ledgers
  1   # . . . . . . . . . . # . . #
  2   # b . . . . . . . . . . . . #     b barrels
  3   # b . . . . . . . . . # . s #     s strongbox
  4   # s . . . . . . . . . # # # #     s sacks
  5   # g . . . . . . . . . . c c #     g grain  c cloth bales
  6   # . . . . . . . . . . . . w #     w chests from over the sea
  7   # k . p s . . . . . . t . w #     k crates  p parcels  s the scales  t planks
  8   # # # # # # # D D D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import House, bed, counter_l, greens, hung, linen, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 15, 9
DX = 8.5
OAK = M.oak.tinted(.90, .70, .52)
WH = building('warehouse_hoist')


def store(S):
    WH.loft(S)
    with part('in_furniture'):
        own(S, 'home_cask_rack', 1.42, .82, 'S', scale=1.22)
        if S.north is None:
            bring('sn_shelf_ropes', 8.35, 0, .86, 0, (1.05, .96, 1.1), wear=OAK), S.piece('shelf', (8, 0), (1, 1), 'S'), own(S, 'sn_shelf_jars', 9.85, .82, wear=OAK)
        for x, z, y, s in ((.72, 2.45, 0, 1.0), (.74, 3.22, 0, 1.05), (.72, 2.84, .84, .95)):
            f.barrel(S, at=(x, z), h=y, s=s, plan=False)
        S.piece('barrel', (0, 2), (1, 2), 'E')
        own(S, 'fine_sacks', .86, 4.30, 'E', scale=1.12), own(S, 'home_barrel_grain', .72, 5.35, 'E', scale=1.12), own(S, 'fine_crates', .98, 7.55, 'E', scale=1.0)
        WH.scales(S, 3.55, 7.45), own(S, 'home_parcels', 5.35, 7.85, 'N', scale=1.1), own(S, 'home_steel_bars', 2.35, 8.1, 'N', scale=1.0, plan=False)
        WH.bale(12.35, 0, 5.28, (1.0, .62, .80), (.92, .84, .70), -3), WH.bale(13.38, 0, 5.24, (.86, .54, .76), (1.0, .72, .52), 5), WH.bale(12.80, .62, 5.24, (.92, .46, .70), (.62, .70, .74), 3)
        S.piece('crate', (12, 5), (2, 1), 'S')
        own(S, 'fine_chest_shut', 14.18, 6.62, 'W', scale=1.06, tint=(1.15, .95, .8)), own(S, 'fine_chest_open', 14.10, 7.72, 'W', scale=.92), own(S, 'home_plank_stack', 11.15, 8.05, 'N', scale=.92)
    with part('in_props'):
        for i in range(5):                                # what the open chest holds: silk
            t = ((.76, .20, .26), (.24, .40, .64), (.92, .74, .34), (.40, .56, .40), (.88, .84, .78))[i]
            WH.roll((14.02 + .05 * i, .36 + .02 * (i % 2), 7.46 + i * .10), (14.30 + .02 * i, .40, 7.48 + i * .10), .055, t)
        c.lantern(S, DX, 2.05, 4.0, 330, 1.45, group='A', hang=.75)
        o.wall_lamp(S, 'z', F, 7.72, 2.2, 30), o.wall_lamp(S, 'x', F, 3.82, 2.15, 32), o.wall_lamp(S, 'x', F, 6.4, 2.15, 32), o.wall_lamp(S, 'z', 4.72, 13.9, 1.9, 34), o.wall_lamp(S, 'z', F, 10.95, 2.2, 28)
        bring('out_rope_bundle', 2.62, 0, .95, 20, .85), c.coat(F + .06, 1.92, 1.82, (.40, .34, .26), ax='x'), fa.litter(5.6, 5.2, 2.0, 1.2, n=14)


def make(plan, preview):
    S = Set('warehouse_long', W, D, 1, seed=337, storey=3.2, height=9.0, types=['warehouse'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [DX, 1.9, 4.0], [7.3, .8, 4.4]
    g = House(S, W, D, north=9.5, H=3.2, roof='tile', tint=(.92, .80, .72), wall='stone', gable='framed', lime=M.plaster.tinted(1.7, 1.5, 1.2), pitch=.98, door=(DX, 'main'), shutter=(.50, .34, .28))
    g.wall('x', 11, 0, 4, 2, tint=(1.02, .94, .80)), g.wall('z', 4, 12, 14, None, tint=(1.02, .94, .80))
    S.room('office', (12, 1, 13, 3)), S.room('warehouse_floor', 'auto', public=True)
    warm = M.mortar.tinted(.76, .64, .51)
    with part('in_floor'):
        flags(F, F, 11.5, D - F, 0, warm, (.80, .64)), flags(11.5, 4.7, W - F, D - F, 0, warm, (.80, .64)), planks(11.72, F, W - F, 4.75, .015, M.oak.tinted(.66, .50, .38), .27)
        for x in (DX - .62, DX + .62):               # iron tracks worn by the carts
            planks(x - .17, 3.6, x + .17, D, .018, M.planks_old.tinted(.72, .60, .50), .34, along='z', under=False)
    g.inside(look='stone', tint=(1.30, 1.18, 1.0), looks=(('z', 11.6, 15, 'plaster', (1.02, .94, .80)),))
    store(S)
    with k.moved(S, 2, 0):
        WH.clerk(S)
    g.light((2.8, 4.0, 140), (6.4, 6.4, 120), (10.6, 6.6, 130), (13.2, 2.6, 120))
    g.front(windows=(('z', D, 2.4, 1.2, .8, .2), ('z', D, 5.1, 1.2, .8, .2), ('z', D, 12.4, 1.2, .8, .2), ('x', W, 2.4, 1.0, .9, .3), ('x', W, 6.6, 1.2, .8, .2)), door_wood=(.50, .36, .26), hood=False, door_w=3.2)
    with part('base'):
        flags(DX - 2.4, D + .05, DX + 2.4, D + 1.7, -.085, M.mortar.tinted(.70, .64, .57), (.72, .60))
    with part('front_wall'):
        f.crate(S, None, at=(5.95, D + .62), h=-.08, s=.86, turn=4, plan=False), f.crate(S, None, at=(5.92, D + .60), h=.72, s=.6, turn=-12, plan=False), f.barrel(S, None, at=(11.35, D + .5), h=-.08, plan=False), f.barrel(S, None, at=(12.05, D + .45), h=-.08, s=.9, plan=False), f.crate(S, None, at=(12.95, D + .55), h=-.08, s=.7, turn=12, plan=False)
        WH.bale(1.2, -.08, D + .55, (.95, .6, .75), (.92, .84, .70), 4)
    with part('up_front'):
        dark = OAK.tinted(.7, .7, .7)                # the hoist over the great doors
        beam((DX, 5.62, D - 1.4), (DX, 5.62, D + 1.25), .20, .22, dark, sag=0), beam((DX, 4.95, D - .55), (DX, 5.5, D + .55), .11, .12, dark, sag=0)
        tube([(DX, 5.52, D + 1.05), (DX, 4.3, D + 1.05)], .02, M.rope, 5), obox((DX, 4.22, D + 1.05), (.10, .16, .06), M.iron)
    greens((W + .28, 1.4), (W + .28, 7.4), (.4, D + .3))
    g.roofs(dormers=((DX, 'main', D - 1.0), (3.4, 'main', D - 1.0), (13.0, 'main', D - 1.0)), win=None, side=(1.1, 1.0))
    if preview:
        g.preview()
    sun()
    return S


run(make)
