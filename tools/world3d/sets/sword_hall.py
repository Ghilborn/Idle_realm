"""The warriors' guild: field stone and dark timbers under red shingles, shields over the door. A fenced ring stands in the hall with the dummies along its west wall; the armoury has a room of its own, the guild master and the bunks are upstairs.

The owner about the refused one: too much clutter in the middle, the fighting area not closed off, needs training dummies and a training area.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   S S . r . b b . . r # F F b M M #   the guild's smithy and armoury: F forge  b bellows  M smelter
  1   S . . . . . . . . . # . . . M M #
  2   S . . . . . . . . . # q A . . g #   q quenching trough  A anvil  g grindstone
  3   . . . . . . . . . . . . . . . . #   a door from the hall
  4   d . . f f f f f f . # a . . . o #   d dummies  f the ring's fence   a suits of armour  t a table of swords  o coal
  5   d . . f . . . . f . # a t t . . #
  6   . . . f . . . . f . # # # # # # #
  7   d . . f . . . . f . #
  8   d . . f . . . . f . #
  9   . . . f f / f f f . #               / the ring's gate
 10   s . . . . . . . . s #               s a knight in stone, a bench
 12   # # # # # D # # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, own  # noqa: E402
from setkit import models as models_  # noqa: E402

RAIL = M.oak.tinted(.86, .62, .44)  # (the yard's fence in the library's oak: one part less outside)
models_.LESS.update(lantern_wall=.3, chest=.7, chair=.7)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D = 16, 13
STONE, OAK = M.fieldstone.tinted(1.30, 1.16, 1.0), M.oak.tinted(.70, .52, .40)
RED, STEEL = (.66, .18, .15), (1.9, 1.85, 1.8)


def ring(S, x0, z0, x1, z1, gate):
    """A ring behind a fence: its cells x0..x1, z0..z1 are the fence, inside it sand; the gate is a cell of the south side."""
    with part('in_floor'):
        flat([(x0 + .5, .022, z1 + .5), (x1 + .5, .022, z1 + .5), (x1 + .5, .022, z0 + .5), (x0 + .5, .022, z0 + .5)], M.dirt.tinted(1.75, 1.48, 1.10))
        for _ in range(16):
            obox((R.uniform(x0 + .9, x1 + .1), .028, R.uniform(z0 + .9, z1 + .1)), (R.uniform(.2, .55), .010, .05), M.dirt.tinted(1.3, 1.08, .80), R.uniform(0, 180))
    with part('in_furniture'):
        for i in range(x0, x1):
            place('home_ring_rail', i + 1.0, 0, z0 + .5, 'S', (.95, .72, .58), scale=(.95, .92, 1))
            place('home_ring_rail', i + 1.0, 0, z1 + .5, 'S', (.95, .72, .58), scale=(.95, .92, 1))
        for i in range(z0, z1):
            for x in (x0, x1):
                place('home_ring_rail', x + .5, 0, i + 1.0, 'E', (.95, .72, .58), scale=(.95, .92, 1))
        for x in (gate - .45, gate + 1.45):
            place('home_ring_gate', x, 0, z1 + .5, 'S', (.95, .72, .58), scale=1.2)
        # the gate is shut: a leaf with a cross brace, hinges and a latch (the owner, 30 December: "Close off fighting ring")
        a, b, z = gate - .38, gate + 1.38, z1 + .56
        for y in (.30, .62, .94):
            beam((a, y, z), (b, y, z), .06, .11, OAK.tinted(.86, .72, .60), sag=0)
        beam((a + .06, .28, z + .04), (b - .06, .96, z + .04), .05, .10, OAK.tinted(.70, .56, .46), sag=0)
        for y in (.30, .94):
            beam((a - .04, y, z + .06), (a + .34, y, z + .06), .02, .06, M.iron, sag=0)
        obox((b - .02, .66, z + .06), (.16, .07, .04), M.iron)
        for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            lathe([(.11, 0), (.10, 1.30), (0, 1.38)], (x + .5, 0, z + .5), OAK, 7), lathe([(.125, .92), (.13, 1.16)], (x + .5, 0, z + .5), M.cloth.tinted(*RED), 7, cap=False)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                S.solid[z][x] = '#'
    S.piece('ring', (x0 + 1, z0 + 1), (x1 - x0 - 1, z1 - z0 - 1), 'S')


def hall(S, g):
    ring(S, 3, 4, 8, 9, 5)
    with part('in_furniture'):
        for z in (4.95, 7.95):
            own(S, 'training_dummy', 1.02, z, 'E', scale=.95, tag='training_dummy')
        own(S, 'home_t2_weapon_rack', 3.55, .72, 'S', tag='weapon_rack'), own(S, 'fine_bench', 5.95, .74, 'S', scale=1.05, tag='bench'), own(S, 'home_t2_weapon_rack', 8.55, .72, 'S', tag='weapon_rack')
        place('statue_knight', 1.0, 0, 10.85, 'S', scale=.80), S.piece('statue', (0, 10), (1, 1), 'S'), own(S, 'fine_bench', 9.25, 10.55, 'W', tag='bench')
    with part('in_props'):
        hung('home_t2_shield_wall', 'E', F, 3.65, .25), hung('home_t2_axe_wall', 'E', F, 6.35, .2), hung('home_t2_spear_wall', 'E', F, 9.35, .1), hung('home_t2_blade_wall', 'S', F, 5.95, .35)
        o.wall_lamp(S, 'z', F, 4.65, 2.05, 30), o.wall_lamp(S, 'z', F, 7.45, 2.05, 30), o.wall_lamp(S, 'x', F, 5.2, 2.1, 28), o.wall_lamp(S, 'x', F, 8.0, 2.1, 28)
        k.chandelier(S, 6.0, 2.60, 7.0, r=.75, power=120, chain=.4), lamp('A', (6.0, 2.35, 7.0), 340, CANDLE, .3)


def armoury(S, g):
    with part('in_furniture'):
        # the guild's own smithy (the owner, 30 December: "blacksmithing stations can also go into the Warriors Guild"), as in smithy_hatch
        place('st_forge', 11.75, 0, .86, 'S', scale=1.06), S.piece('forge', (11, 0), (2, 1), 'S', 'workstation', use=(11, 1), craft='smithing')
        own(S, 'sn_bellows', 13.10, .80, 'S', tag='bellows', scale=.88)
        place('st_smelter', 14.72, 0, 1.16, 'S', scale=.94), S.piece('smelter', (14, 0), (2, 2), 'S', 'workstation', use=(13, 1), craft='smelting')
        own(S, 'st_anvil', 12.70, 2.35, 'W', use=(13, 2), scale=1.05), own(S, 'st_quench', 11.12, 2.05, 'E', scale=.92)
        own(S, 'home_grindstone', 14.98, 2.95, 'W', scale=1.0), own(S, 'home_coal_bin', 15.05, 4.05, 'W', tag='ore_bin', scale=.95)
        for i, z in (('home_t2_suit_plate', 4.62), ('home_t2_suit_leather', 5.72)):
            own(S, i, 11.28, z, 'E', scale=.92, tint=STEEL, tag='armour_stand')
        own(S, 'home_t2_sword_table', 13.05, 5.30, 'S', scale=1.0)
    with part('in_props'):
        c.hearth_fire(S, 11.75, .87, 1.01, .25, 560, (0, 0, 1)), lamp('A', (14.72, .72, 2.10), 130, WARM, .25, note=False)
        bring('sn_tongs', 13.62, .10, F + .51, 0, 1.0), hung('home_t2_blade_wall', 'E', 10.72, 5.20, .35)
        o.wall_lamp(S, 'x', 10.72, 1.30, 2.05, 24), o.wall_lamp(S, 'x', 10.72, 6.25, 2.0, 28)


def outside_(S, g):
    with part('base'):
        flat([(11.05, -.085, D - .4), (W - .05, -.085, D - .4), (W - .05, -.085, 7.05), (11.05, -.085, 7.05)], M.dirt.tinted(1.15, 1.0, .82))
        fa.litter(13.5, 9.6, 2.2, 1.4, h=-.07, n=18)
    with part('front_wall'):
        place('training_dummy', 12.6, -.08, 8.0, 'S', scale=.98), place('archery_target', 14.75, -.08, 7.85, 'S', scale=.95)
        for i in range(4):
            bring('home_ring_rail', 11.75 + i * 1.12, -.08, D - .9, 0, (1.02, .82, 1), wear=RAIL)
        for z in (8.4, 9.5, 10.6):
            bring('home_ring_rail', W - .1, -.08, z, 90, (1.0, .82, 1), wear=RAIL)
        bring('home_t2_shield_wall', g.DX, 1.15, D + .59, 0, 1.1, wear=M.iron.tinted(1.5, 1.35, 1.2))
        for x in (g.DX - 1.15, g.DX + 1.15):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
    with part('up_front'):
        for x in (g.DX - 1.75, g.DX + 1.75):
            k.banner(x, 4.45, D + .08, .72, 1.5)
    greens((W + .3, 1.8), (W + .3, 5.4), (-.2, 8.4))
    sign(S, 'warriors_guild', 9.3, D, .15)


def upstairs(S, g):
    a, b = (1.0, .90, .76), (1.02, .84, .70)
    fl = g.attic(walls=(('x', 9, 0, 6, 3, a), ('z', 5, 0, 9, 5, b)), looks=(('z', 9.6, 16, a), ('x', 5.6, 13, b)), tint=(1.0, .92, .80))
    blue, red = (.52, .62, .92), (1.0, .46, .40)
    with part('up_in_furniture'):
        for cell, x, tint in (((10, 0), 10.60, red), ((12, 0), 12.60, blue), ((14, 0), 14.60, red)):
            bed(S, cell, (1, 2), x, 1.30, tint=tint, by=(.88, .95, 1.16), fl=fl, floor=1)
            S.floors[1]['furniture'][-1]['tag'] = 'bunk'
        for x in (11.62, 13.62):
            for i in range(5):
                beam((x, fl, F + .22 + i * .38), (x, fl + 1.50, F + .22 + i * .38), .05, .36, OAK, sag=0, up=(0, 0, 1))
            beam((x, fl + 1.52, F), (x, fl + 1.52, 2.15), .10, .08, OAK.tinted(.8, .8, .8), sag=0)
        f.chest(S, (10, 2), 'S', fl, 1, (.12, .15)), f.chest(S, (12, 2), 'S', fl, 1, (.10, .15)), f.small_table(S, (12, 4), 'EW', fl, 1, off=(.1, .1), out=.76), own(S, 'home_washstand', 14.85, 3.8, 'W', h=fl, floor=1, scale=.76)
        # the guild master's room in the gable
        bed(S, (1, 6), (2, 2), 2.05, 7.05, tint=(.86, .30, .28), by=(1.16, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_wardrobe', 3.75, 6.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), own(S, 'home_t2_suit_plate', 7.10, 6.42, 'S', h=fl, floor=1, scale=.92, tag='armour_stand'), f.bookshelf(S, (8, 6), 'S', fl, 1, along=.1)
        own(S, 'home_map_table', 6.6, 9.25, 'S', h=fl, floor=1, scale=.95, tag='table'), f.chair(S, (6, 8), 'S', fl, 1, off=(.1, .1)), f.chair(S, (5, 9), 'E', fl, 1, off=(.15, .1)), f.chest(S, (1, 9), 'E', fl, 1, (-.1, .1))
        linen(S, (3, 0), 3.32, .58, fl, 1), f.settle(S, (0, 4), (1, 2), 'E', fl, 1, off=(.25, -.4)), own(S, 'home_sideboard', 6.55, .72, 'S', h=fl, floor=1, tag='shelf'), own(S, 'home_t2_sword_table', 5.6, 3.1, 'S', h=fl, floor=1, scale=.95), own(S, 'home_potted_tree', 8.45, .95, h=fl, floor=1, scale=.9)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((6.4, 9.3, 3.4, 2.2, (.52, .20, .18), (.40, .30, .16)), (2.3, 8.85, 1.9, 1.0, (.42, .34, .26), (.26, .20, .14)), (5.4, 3.1, 3.4, 1.4, (.44, .38, .28), (.28, .22, .16))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 6.1, fl + 1.0, 9.15, 28), place('mug_full', 12.6, fl + .78, 4.6), c.candle(S, 12.9, fl + .78, 4.75, 24), c.candle(S, 6.2, fl + 1.24, .72, 22)
        place('skull_mounted', 6.35, fl + 1.65, 5.80, 'S', scale=.9)
        hung('home_t2_blade_wall', 'S', F, 6.55, fl + .2), hung('home_axe_wall', 'E', 9.62, 1.6, fl)
        o.wall_lamp(S, 'z', F, 4.65, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 12.6, fl + 1.65, 28), o.wall_lamp(S, 'z', 5.72, 4.65, fl + 1.5, 28), o.wall_lamp(S, 'x', 9.62, 5.0, fl + 1.5, 26)
        for x, z, power in ((6.0, 8.6, 130), (2.4, 8.4, 80), (5.4, 2.8, 110), (12.8, 3.0, 120)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('office', (1, 6, 8, 11), floor=1), S.room('bunk_room', (10, 1, 14, 5), floor=1)


def make(plan, preview):
    S = Set('sword_hall', W, D, 2, seed=131, storey=2.6, height=8.6, types=['warriors_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [6.0, 2.35, 7.0], [7.4, .8, 5.6]
    g = House(S, W, D, north=4.5, ZB=7, wing=(0, 11), roof='shingle', tint=(1.10, .60, .48), wall='stone', stone=STONE, gable='framed', lime=M.plaster.tinted(1.5, 1.30, 1.0), pitch=1.0, back=4.75, door=(5.5, 'wing'), shutter=(.52, .20, .18))
    g.wall('x', 10, 0, 6, 3, look='stone', tint=(1.35, 1.22, 1.05))
    g.stair()
    S.room('forge', (11, 1, 14, 3)), S.room('armoury_hall', (11, 4, 14, 5)), S.room('training_hall', (1, 1, 9, 11), public=True)
    g.floor('planks', F, F, 10.46, 6.72, (.82, .62, .48)), g.floor('planks', F, 6.82, 11 - F, D - F, (.82, .62, .48)), g.floor('flags', 10.72, F, W - F, 6.72, (.86, .78, .68))
    g.inside(tint=(1.0, .92, .78), looks=(('x', 3.0, 13, 'panel', (1.0, .84, .68)), ('z', 10.7, 16, 'stone', (1.35, 1.22, 1.05))))
    hall(S, g), armoury(S, g)
    g.light((2.6, 2.6, 100), (2.2, 9.4, 110), (9.0, 9.8, 90), (13.0, 3.0, 160))
    g.front(windows=(('z', D, 1.9, 1.1, 1.0, .0), ('z', D, 8.2, 1.1, 1.0, .0), ('x', 11, 9.8, 1.2, .9, .0), ('z', 7, 13.4, 1.2, .9, .0), ('x', W, 2.1, .9, .8, .0), ('x', W, 4.9, .9, .8, .0)), door_wood=(.50, .24, .18), hood=False, door_w=1.3)
    outside_(S, g)
    g.roofs(chimneys=((10.9, .6, 11.9, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
