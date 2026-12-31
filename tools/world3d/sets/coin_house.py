"""The bank: pale cut stone under dark slates, barred windows, two columns at the door. One great counter across the hall; behind it the stair to the office and the vault's iron gate.

The owner about the refused one: a room of its own for the chests, like a vault, reached behind one large counter.

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S . b b d . . # c c j j     b ledgers  d writing desk   the vault: c chests  j case of jewels
  1   S . . . . o . . # . . . #
  2   S . . . . . . . = . . c #     = the vault's gate
  3   . . . . . . . . # . . c #
  4   C C C C C C C / # g . s #     C the great counter   / the flap for the clerks   g gold  s open chest
  5   . . . . . . . . # . . . #
  6   a . . . . . . . # # # # #     a a guard's armour
  7   l . . . . . . o #             l long case with scales  o column
  8   . . . . . . . . #
  9   p . . . . . . p #             p palms, benches
 10   # # # # D # # # #
Upstairs: the banker's office under the gable, the guards' room at the east.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, linen, sign  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 11
STONE = M.sandstone.tinted(1.06, 1.02, .98)
OAK, GOLD = M.oak.tinted(.62, .44, .34), M.brass.tinted(1.5, 1.2, .62)


def bars(x, h, z, nx=4, nz=2, ny=3):
    """Gold bars, stacked."""
    for y in range(ny):
        for i in range(nx - y):
            for j in range(nz):
                obox((x + (i - (nx - y - 1) / 2) * .17, h + .045 + y * .085, z + (j - (nz - 1) / 2) * .32), (.13, .075, .28), GOLD)


def heap(x, h, z, r=.3, n=40):
    lathe([(0, 0), (r, 0), (r * .7, r * .28), (r * .3, r * .48), (0, r * .52)], (x, h, z), GOLD, 9)
    for _ in range(n):
        a, q = R.uniform(0, math.tau), r * R.uniform(.2, 1.25)
        obox((x + q * math.cos(a), h + max(.012, r * .5 * (1 - q / r)) + .01, z + q * math.sin(a)), (.05, .014, .05), GOLD, R.uniform(0, 90))


def hall(S, g):
    with part('in_furniture'):
        own(S, 'sn_bar_4', 2.45, 4.58, 'S', tag='counter', tint=(.80, .68, .62)), own(S, 'sn_bar_2', 5.52, 4.58, 'S', tag='counter', tint=(.80, .68, .62))
        S.floors[0]['furniture'][-2].update(staff=[2, 3], use=[2, 5]), S.floors[0]['furniture'][-1].update(staff=[5, 3], use=[5, 5])
        for x in (1.0, 2.8, 4.65, 6.5):                                                      # brass bars on the counter, a window for every clerk
            beam((x, 1.05, 4.55), (x, 1.95, 4.55), .07, .07, OAK, sag=0)
        beam((.95, 1.97, 4.55), (6.55, 1.97, 4.55), .09, .09, OAK, sag=0)
        for x0 in (1.0, 2.8, 4.65):
            for i in range(1, 9):
                if not 3 <= i <= 5:
                    tube([(x0 + i * .21, 1.05, 4.55), (x0 + i * .21, 1.94, 4.55)], .013, GOLD, 5)
        f.bookshelf(S, (3, 0), 'S', 0, 0, along=.38), own(S, 'home_desk', 5.55, .82, 'S', scale=1.0), f.chair(S, (5, 1), 'N', 0, 0, off=(.05, .15)), own(S, 'cr_chest', 7.35, .85, 'S', tag='strongbox')
        own(S, 'home_t2_suit_plate', .85, 6.35, 'E', scale=.98), own(S, 'home_sideboard', .72, 7.85, 'E', scale=1.0)
        own(S, 'home_potted_tree', .85, 9.75, scale=1.1), own(S, 'home_potted_tree', 7.75, 9.75, scale=1.1), own(S, 'fine_bench', 7.85, 8.35, 'W', scale=.98, tint=(.8, .72, .68))
    with part('in_props'):
        heap(3.1, 1.06, 4.7, .09, 12), place('coins', 5.6, 1.06, 4.75), place('books', 1.7, 1.06, 4.75, 10), place('books', 5.35, .80, .80, 10), c.candle(S, 5.9, .80, .8, 26), c.candle(S, 6.35, 1.06, 4.75, 20)
        o.wall_lamp(S, 'x', F, 5.45, 2.0, 30), o.wall_lamp(S, 'x', F, 8.95, 2.0, 30), o.wall_lamp(S, 'z', F, 4.85, 2.05, 28), place('portrait_man', F + .06, 1.45, 7.85, 'E', scale=1.0), place('clock', 6.5, 1.35, F + .12)
        k.chandelier(S, 4.5, 2.55, 7.3, r=.62, power=110, chain=.5), lamp('A', (4.5, 2.3, 7.3), 330, CANDLE, .3), c.rug(4.5, 7.6, 2.4, 3.4, tint=(.50, .20, .20), edge=(.40, .30, .14)), S.piece('carpet', (3, 6), (3, 3))


def vault(S, g):
    vault_gate(8.60, 2.07, 2.93)
    with part('in_furniture'):
        own(S, 'cr_chest', 9.35, .80, 'S', tag='strongbox'), own(S, 'home_jewel_case', 10.95, .80, 'S', scale=.98, tag='case')
        own(S, 'fine_chest_open', 12.0, 2.35, 'W', scale=.95), own(S, 'cr_chest', 12.05, 3.55, 'W', tag='strongbox'), own(S, 'fine_chest_shut', 12.05, 4.75, 'W', scale=.95), own(S, 'fine_chest_open', 9.45, 5.35, 'E', scale=.9)
        box(9.05, 0, 4.0, 9.95, .10, 4.72, OAK), bars(9.5, .10, 4.36, 4, 2, 4), S.piece('gold', (9, 4), (1, 1), 'E')
    with part('in_props'):
        heap(11.95, .42, 2.35, .24, 30), heap(9.45, .38, 5.35, .22, 24), heap(11.1, .0, 1.55, .20, 20), place('sacks', 11.2, 0, 5.45, 20, scale=.7), place('coins', 10.6, .98, .85)
        o.wall_lamp(S, 'z', F, 10.0, 2.05, 34), o.wall_lamp(S, 'x', 8.72, 4.3, 2.0, 30)


def outside_(S, g):
    with part('base'):
        flags(9.05, 7.05, W - .05, D - .3, -.085, M.mortar.tinted(.96, .86, .72), (.86, .66))
    with part('front_wall'):
        for x in (3.35, 5.65):
            place('home_column', x, -.05, D + .55, 'S', (1.5, 1.42, 1.3), scale=(1.0, 1.14, 1.0))
        beam((3.0, 2.50, D + .52), (6.0, 2.50, D + .52), .62, .22, M.mortar.tinted(1.05, .97, .86), sag=0), beam((2.9, 2.66, D + .52), (6.1, 2.66, D + .52), .78, .10, M.mortar.tinted(1.15, 1.06, .94), sag=0)
        place('statue_scholar', 11.0, -.08, 8.9, 'S', scale=.92), f.bench(S, (11, 7), (1, 1), plan=False)
        for x in (9.55, 12.4):
            o.tub(x, 7.62, -.08, 1.0)
        c.lantern(S, 2.72, 1.75, D + .30, 60, 1.2, hang=.35), c.lantern(S, 6.28, 1.75, D + .30, 60, 1.2, hang=.35)
    greens((W + .28, 1.6), (W + .28, 5.4), (9.4, 10.6))
    sign(S, 'bank', 7.3, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 8, 0, 6, 3, (1.0, .92, .80)), ('z', 5, 0, 8, 4, (.92, .98, .88))), looks=(('z', 8.6, 13, (1.0, .92, .80)), ('x', 5.6, 11, (.92, .98, .88))), tint=(1.02, .96, .84))
    with part('up_in_furniture'):
        own(S, 'home_map_table', 2.95, 8.0, 'S', h=fl, floor=1, scale=1.0, tag='table'), own(S, 'home_armchair', 2.95, 6.85, 'S', h=fl, floor=1), f.bookshelf(S, (1, 6), 'S', fl, 1, along=.1), own(S, 'home_sideboard', 6.95, 6.42, 'S', h=fl, floor=1, tag='shelf'), own(S, 'home_globe', 6.95, 8.75, h=fl, floor=1)
        f.chair(S, (4, 8), 'W', fl, 1, off=(-.1, -.1)), own(S, 'home_potted_tree', 5.2, 9.6, h=fl, floor=1)
        bed(S, (9, 0), (1, 2), 9.62, 1.30, tint=(.62, .60, .78), by=(.90, .95, 1.16), fl=fl, floor=1), bed(S, (11, 0), (1, 2), 11.62, 1.30, tint=(.62, .60, .78), by=(.90, .95, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 10.62, .62, h=fl, floor=1)
        f.small_table(S, (10, 4), 'EW', fl, 1, off=(0, .1), out=.76), own(S, 'home_t2_weapon_rack', 12.0, 3.2, 'W', h=fl, floor=1, tag='weapon_rack', scale=.9)
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_desk', 5.35, .82, h=fl, floor=1), f.stool(S, (5, 1), fl, 1), own(S, 'cr_chest', 7.05, .85, 'S', h=fl, floor=1, tag='strongbox')
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.1, 7.9, 3.4, 2.2, (.50, .22, .20), (.36, .27, .14)), (4.6, 3.0, 3.2, 1.3, (.40, .46, .38), (.28, .24, .16)), (10.6, 4.3, 2.6, 1.4, (.36, .36, .52), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((2, 7), (4, 2)):
            S.piece('carpet', cell, (2, 1), floor=1)
        heap(3.5, fl + 1.02, 7.9, .08, 10), c.candle(S, 2.3, fl + 1.02, 7.85, 28), c.candle(S, 10.62, fl + .6, .62, 26), c.candle(S, 5.6, fl + .80, .8, 28), place('books', 5.1, fl + .80, .8, 10), place('cards', 10.6, fl + .78, 4.6, 10)
        place('portrait_man', 3.6, fl + 1.05, 5.80, 'S'), o.wall_lamp(S, 'z', 5.72, 2.75, fl + 1.5, 28), o.wall_lamp(S, 'z', 5.72, 5.5, fl + 1.5, 28), o.wall_lamp(S, 'z', F, 6.2, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 10.62, fl + 1.65, 28)
        for x, z, power in ((3.8, 7.6, 120), (5.0, 2.9, 95), (10.6, 3.0, 105)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('office', (1, 6, 7, 9), floor=1), S.room('guard_room', (9, 1, 11, 5), floor=1)


def vault_gate(x, z0, z1, high=1.98):
    """The vault's gate, shut in its doorway: iron bars in a frame, two bands, a lock with a brass plate. A part of its own like every inner door, so that the game opens it."""
    dark = M.iron.tinted(.9, .9, .95)
    with part('in_store_door'):
        for p, q in (((.04, z0 + .04), (high, z0 + .04)), ((.04, z1 - .04), (high, z1 - .04)), ((.07, z0 + .02), (.07, z1 - .02)), ((high - .03, z0 + .02), (high - .03, z1 - .02)), ((1.02, z0 + .02), (1.02, z1 - .02)), ((1.30, z0 + .02), (1.30, z1 - .02))):
            beam((x, *p), (x, *q), .05, .06, dark, sag=0)
        for i in range(1, 6):
            u = z0 + (z1 - z0) * i / 6
            tube([(x, .06, u), (x, high - .04, u)], .016, dark, 6)
        obox((x + .02, 1.16, z1 - .17), (.07, .26, .20), dark), obox((x + .062, 1.16, z1 - .17), (.012, .14, .10), M.brass)


def make(plan, preview):
    S = Set('coin_house', W, D, 2, seed=107, storey=2.6, height=8.2, types=['bank'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [4.5, 2.4, 7.3], [6.0, .8, 4.8]
    g = House(S, W, D, north=2.5, ZB=7, wing=(0, 9), roof='slate', tint=(.74, .74, .80), wall='stone', stone=STONE, gable='stone', pitch=1.0, back=4.75, door=(4.5, 'wing'), shutter=None)
    g.wall('x', 8, 0, 6, 2, look='stone', tint=(1.3, 1.22, 1.1))
    g.stair()
    S.room('vault', (9, 1, 11, 5)), S.room('counting_room', (1, 1, 7, 9), public=True)
    g.floor('marble', F, F, 8.46, 6.72), g.floor('marble', F, 6.82, 9 - F, D - F), g.floor('flags', 8.72, F, W - F, 6.72, (.72, .68, .64))
    g.inside(tint=(1.02, .96, .84), looks=(('x', 3.0, 11, 'panel', (1.0, .94, .82)), ('z', 8.7, 13, 'stone', (1.3, 1.22, 1.1))))
    hall(S, g), vault(S, g)
    g.light((3.6, 2.6, 110), (2.2, 7.6, 100), (6.6, 6.4, 80), (10.6, 3.2, 230))
    g.front(windows=(('z', D, 1.6, 1.1, .9, .0, dict(bars=(5, 2))), ('z', D, 7.6, .9, .9, .0, dict(bars=(5, 2))), ('x', 9, 8.9, 1.0, .9, .0, dict(bars=(5, 2))), ('x', W, 2.0, .7, .7, .0, dict(low=1.35, high=.6, bars=(5, 2))), ('x', W, 4.9, .7, .7, .0, dict(low=1.35, high=.6, bars=(5, 2))), ('z', 7, 11.0, .8, .7, .0, dict(low=1.35, high=.6, bars=(5, 2)))),
            door_wood=(.42, .30, .26), hood=False, door_w=1.2)
    outside_(S, g)
    g.roofs(chimneys=((9.8, .6, 10.8, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
