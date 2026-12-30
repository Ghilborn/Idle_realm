"""The jail, one floor: the castles' cut stone and flat roof. Guard room at the street, behind it three cells with bars one looks through, the warden's room.

The owner about the refused one: one floor; cells, cages, chains.

      0 1 2 3 4 5 6 7 8 9 0 1
  0   # # # # # # # # j j b #     cells 1, 2, 3   j shelves  b cupboard
  1   # . | . . | . # . . . #
  2   # . | . . | . # . k . #     k the warden's desk
  3   # . = = . = . # . . . #     = bars, the gates stand ajar
  4   . . . . . . . . . . s #     s strongbox
  5   . . . . s . c # . . s #     s stocks  c an iron cage
  6   # # # . # # # # # # # #
  7   w . . . . #                 w weapons, shields on the wall
  8   w . T . b #                 T the guards' table  b brazier
  9   . . . . . #
 10   # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import Fort, hung, sign  # noqa: E402
from setkit.bring import bring, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 12, 11
ASH = k.ASH.tinted(1.34, 1.32, 1.30)
OAK = M.oak.tinted(.66, .50, .40)


def straw(x, z, turn=0):
    fa.mat(x, z, *((1.2, 1.9) if turn else (1.9, 1.2)))


def cells(S, g):
    with part('in_furniture'):
        for i, x in enumerate((.88, 1.98, 3.08, 4.18, 5.28, 6.38)):
            if i % 2:
                place('home_cell_gate', x, 0, 3.32, 'S', (1.5, 1.4, 1.3), scale=(1.02, 1.0, 1.0))
            else:
                place('home_cell_grille', x, 0, 3.32, 'S', (1.5, 1.4, 1.3), scale=(1.02, 1.0, 1.0))
        for x in (2.54, 4.76):
            for z in (.86, 1.96, 2.80):
                place('home_cell_grille', x, 0, z, 'E', (1.5, 1.4, 1.3), scale=(1.02 if z < 2.5 else .72, 1.0, 1.0))
        for cell in ((2, 1), (2, 2), (2, 3), (3, 3), (5, 1), (5, 2), (5, 3)):
            S.piece('cell_bars', cell, (1, 1), 'S')
        straw(1.0, .95, 90), straw(3.4, .92, 90), straw(5.95, .92, 90)
        for i in (0, 3, 6):
            S.piece('straw_bed', (i, 0), (1, 1), 'S')
        own(S, 'fine_bucket', 1.95, .72, plan=False), S.piece('bucket', (4, 0), (1, 1), 'S'), place('fine_bucket', 4.35, 0, .75, 30), place('stool', 5.35, 0, 1.85, 0)
        place('cage', 6.38, 0, 5.30, 20, scale=1.0), S.piece('cage', (6, 5), (1, 1), 'S'), own(S, 'home_stocks', 4.35, 5.42, 'S', scale=.98)
    with part('in_props'):
        hung('home_chains', 'S', F, 1.75, tint=(1.5, 1.4, 1.3)), hung('home_chains', 'S', F, 3.95, tint=(1.5, 1.4, 1.3)), place('shackles', F + .10, 1.1, 2.2, 'E')
        for i in range(5):                                                                 # what was left of supper
            tube([(3.2 + i * .11, .03, 2.45 + .06 * (i % 2)), (3.34 + i * .11, .035, 2.62 - .07 * (i % 3))], .016, M.canvas.tinted(1.4, 1.3, 1.05), 5)
        for i in range(7):                                                                 # an iron grate in the floor
            beam((3.1 + i * .13, .016, 4.35), (3.1 + i * .13, .016, 5.15), .05, .03, M.iron, sag=0)
        place('bowl', 1.75, 0, 2.35), place('jug', 3.0, 0, 2.3)
        o.wall_lamp(S, 'z', F, 3.62, 2.02, 34), o.wall_lamp(S, 'x', F, 4.75, 1.95, 34), o.wall_lamp(S, 'z', F, 6.30, 2.02, 26)
        fa.litter(1.5, 1.6, .8, .6, n=12), fa.litter(3.7, 2.1, .9, .5, n=12)
        c.lantern(S, 2.4, 2.05, 4.9, 250, 1.2, group='A', hang=.55)


def warden(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_ropes', 8.35, .80, wear=OAK), f.bookshelf(S, (9, 0), 'S', 0, 0, along=.05), own(S, 'home_wardrobe', 10.95, .66, tint=(1.4, 1.3, 1.2), scale=.9)
        own(S, 'home_desk', 9.55, 2.55, 'S', scale=1.05), f.chair(S, (9, 3), 'N', 0, 0, off=(.05, -.05)), own(S, 'cr_chest', 11.05, 4.25, 'W', tag='strongbox'), f.barrel(S, (8, 5), at=(8.35, 5.45)), own(S, 'fine_chest_open', 10.1, 5.25, 'N', scale=.80)
    with part('in_props'):
        c.rug(9.55, 3.55, 2.4, 1.6, tint=(.42, .22, .20), edge=(.28, .22, .16)), S.piece('carpet', (8, 3), (2, 1))
        o.wall_lamp(S, 'x', 7.72, 3.3, 1.95, 30), o.wall_lamp(S, 'z', F, 10.25, 2.12, 26), c.candle(S, 9.85, .80, 2.5, 26), place('books', 9.25, .80, 2.5, 15), place('clock', 7.76, 1.35, 1.6, 'E')


def guards(S, g):
    with part('in_furniture'):
        f.small_table(S, (2, 8), 'NE', 0, 0, off=(.10, -.05), out=.72), own(S, 'sn_blades', .72, 8.45, 'E', tag='weapon_rack', wear=OAK), own(S, 'fine_brazier', 4.72, 7.35, 'S', scale=1.0)
        own(S, 'fine_bench', 4.95, 9.05, 'W', scale=.95), f.chest(S, (0, 9), 'E', 0, 0, (.25, .1)), own(S, 'home_suit_steel', 1.0, 7.25, 'E', scale=.92, tint=(1.9, 1.85, 1.8))
    with part('in_props'):
        hung('home_key_board', 'S', 6.72, 1.95, tint=(1.4, 1.3, 1.2)), hung('home_shield_wall', 'S', 6.72, 4.75, .2)
        hung('home_axe_wall', 'E', F, 8.45, .35), place('mug_full', 2.45, .78, 8.35, 0), place('cards', 2.75, .78, 8.55, 20), c.candle(S, 2.85, .78, 8.25, 28)
        c.painted_fire(4.72, .92, 7.35, .5) if S.preview_ else None
        lamp('A', (4.72, 1.35, 7.4), 90, WARM, .15, note=False), o.wall_lamp(S, 'x', F, 9.65, 1.95, 28), o.wall_lamp(S, 'z', 6.72, 3.0 + 1.15, 2.05, 24)


def yard(S, g):
    with part('base'):
        flags(6.05, 7.05, W - .05, D - .3, -.085, M.mortar.tinted(.62, .58, .54), (.86, .66))
        for x, z in ((W + .3, 2.2), (W + .3, 6.4), (11.7, 10.6)):
            o.foliage(x, .05, z, .28, 24, M.leaves)
    with part('front_wall'):
        place('gallows', 9.1, -.08, 8.95, 'S', (1.2, 1.1, 1.0), .95)
        f.barrel(S, at=(6.55, 7.6), plan=False, h=-.06), place('home_gibbet', 11.1, .15, 7.75, 'S', (1.4, 1.3, 1.2), .9)
        k.banner(4.45, 2.72, D + .05, .62, 1.5, sign=False)
    sign(S, 'jail', 1.35, D, .0)


def make(plan, preview):
    S = Set('jail_block', W, D, 1, seed=97, storey=2.6, height=4.6, types=['jail'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.preview_ = preview
    S.focal, S.view = [2.4, 1.9, 4.9], [5.2, .8, 4.8]
    g = Fort(S, W, D, ASH, tops=(3.35, 3.0), ZB=7, wing=(0, 6), door=(2.5, 'wing'))
    g.wall('z', 6, 0, 5, 3, look='stone', tint=(1.25, 1.18, 1.08)), g.wall('x', 7, 0, 6, 4, look='stone', tint=(1.25, 1.18, 1.08))
    S.room('dungeon_cells', (1, 1, 6, 5)), S.room('office', (8, 1, 10, 5)), S.room('guard_room', (1, 7, 4, 9), public=True)
    g.floor('flags', F, F, 7.46, 6.46, (.62, .57, .52)), g.floor('planks', 7.72, F, W - F, 6.72, (.66, .50, .40)), g.floor('flags', F, 6.72, 5.72, D - F, (.74, .66, .58))
    g.inside(look='stone', tint=(1.25, 1.18, 1.08), looks=(('z', 7.7, 12, 'panel', (1.0, .92, .80)),), posts=False)
    cells(S, g), warden(S, g), guards(S, g)
    g.light((1.3, 1.7, 75), (3.6, 1.7, 85), (6.0, 1.7, 75), (3.4, 4.6, 110), (9.6, 3.2, 130), (2.9, 8.2, 120))
    g.outside(slits=(('z', 11, 4.6), ('x', 6, 9.2), ('z', 7, 8.1), ('z', 7, 10.3), ('x', 12, 2.4), ('x', 12, 4.8)), piers=(('z', 11, .35), ('z', 11, 5.6), ('x', 12, .35), ('x', 12, 6.6), ('z', 7, 11.6)))
    yard(S, g)
    g.roofs(chimneys=((9.4, .55, 10.4, 1.35),))
    if preview:
        g.preview()
    sun()
    return S


run(make)
