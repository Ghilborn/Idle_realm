"""The rangers' guild: logs under green shingles, antlers and bows on the walls. The archery range takes the whole front hall, targets on its west wall; behind a half wall lie the workshop with its bow tables and the ranger captain's office.

The owner about the refused one: too many repeating assets, chests opening toward the wall; wants display tables with ranged weapons.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6
  0   S S . b b . w w . q q . # k d d g #   the workshop: b bow maker's bench  w wood  q quivers  | the office: k books  d desk  g globe
  1   S . . . . . . . . . . . # . . . . #
  2   S . . . T T . . T T . . . . . . . #   T tables of bows and arrows
  3   . . . . T T . . T T . . # . . . c #
  4   . . . . . . . . . . . . # . . . . #
  5   . . . . . . . . . . . . # . . . . #
  6   = = = = = = = = = . = = # # # # # #   = a half wall of boards
  7   t . . . . . . . r . . . #             t targets  r the line, racks
  8   . . . . . . . . . . . . #
  9   t . . . . . . . . . . b #             b bench
 10   . . . . . . . . . . . b #
 11   t . . . . . . . . . . . #
 12   # # # # # # # # # # D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, bow, greens, hung, linen, sign  # noqa: E402
from setkit.bring import building, own  # noqa: E402
from setkit import models as models_  # noqa: E402

models_.LESS.update(lantern_wall=.3, fine_crates=.35, bed=.6, chest=.6, chair=.6, bookshelf=.6, home_t2_bow_table=.7, home_t2_weapon_rack=.75, home_wood_table=.6, stool=.6)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D = 17, 13
BG = building('bow_gable')
OAK, LOG, GREEN = M.oak.tinted(.78, .56, .40), (1.0, .84, .68), (.28, .42, .28)


def antlers(x, h, z, way='S', s=1.0):
    """A pair of antlers on a board."""
    dx, dz = {'S': (1, 0), 'E': (0, 1)}[way]
    out = lambda u, y, v: (x + dx * u * s + dz * v * s, h + y * s, z + dz * u * s + dx * v * s)
    lathe([(0, -.05), (.12 * s, -.02), (.12 * s, .02), (0, .05)], out(0, 0, .02), OAK, 8)
    bone = M.canvas.tinted(1.0, .84, .62)
    for q in (-1, 1):
        tube([out(q * .04, .03, .06), out(q * .22, .18, .12), out(q * .36, .42, .10), out(q * .30, .66, .06)], .022 * s, bone, 5)
        for a, b in (((.22, .18, .12), (.42, .20, .2)), ((.33, .34, .11), (.52, .46, .16)), ((.35, .50, .09), (.50, .66, .10))):
            tube([out(q * a[0], a[1], a[2]), out(q * b[0], b[1], b[2])], .015 * s, bone, 4)


def archery(S, g):
    with part('in_furniture'):
        for z in (7.95, 9.45, 10.95):
            place('archery_target', 1.05, 0, z, 'E', scale=.92)
            S.piece('target', (0, int(z)), (1, 1), 'E')
        own(S, 'home_t2_weapon_rack', 8.55, 7.42, 'S', tag='weapon_rack'), own(S, 'fine_bench', 11.25, 9.75, 'W', tag='bench', scale=1.05), own(S, 'home_potted_tree', 11.3, 7.55, scale=1.0), own(S, 'fine_bench', 5.55, 7.42, 'S', tag='bench'), f.barrel(S, (7, 7), at=(7.25, 7.35)), f.barrel(S, (3, 7), at=(3.15, 7.35), s=.9)
        own(S, 'out_hay_bale', 2.1, 11.5, 'E', scale=.75)
        for z in (8.55, 10.45):                                                         # a post with a quiver at each stand
            beam((8.1, 0, z), (8.1, .72, z), .11, .11, OAK, sag=0), beam((7.85, .74, z), (8.35, .74, z), .34, .05, OAK, sag=0)
            S.piece('table', (8, int(z)), (1, 1), 'W')
    with part('in_props'):
        for z in (7.95, 9.45, 10.95):
            fa.litter(1.5, z, .8, .5, n=12)
        BG.arrows(7.25, .42, 7.35, 11, .10, .62), BG.arrows(3.15, .36, 7.35, 9, .09, .60)
        place('home_hide_rug', 9.9, .01, 9.4, 80, scale=1.05)
        for z in (8.55, 10.45):
            place('home_t2_quiver', 8.1, .0, z + .30, 'W')
        for z in (8.7, 10.2):                                                           # two lanes and the line to shoot from, in lime on the boards
            beam((1.9, .012, z), (7.4, .012, z), .05, .008, M.canvas.tinted(1.0, .95, .85), sag=0)
        beam((7.4, .014, 7.1), (7.4, .014, 11.6), .08, .008, M.canvas.tinted(1.0, .95, .85), sag=0)
        o.wall_lamp(S, 'x', F, 8.7, 2.05, 34), o.wall_lamp(S, 'x', F, 10.2, 2.05, 34)
        c.lantern(S, 5.2, 2.10, 9.4, 330, 1.25, group='A', hang=.5), c.lantern(S, 9.6, 2.10, 9.4, 90, 1.15, hang=.5)


def workshop(S, g):
    with part('in_furniture'):
        own(S, 'st_workbench', 4.0, .84, 'S', tag='tool_rack'), own(S, 'home_wood_table', 6.9, .82, 'S', tag='table'), own(S, 'sn_shelf_ropes', 9.35, .80, wear=OAK, tag='shelf'), own(S, 'fine_crates', 10.85, .95, 'S', scale=.85)
        own(S, 'home_t2_bow_table', 4.9, 3.0, 'S', tag='table', scale=1.1), own(S, 'home_t2_bow_table', 8.55, 3.0, 'S', tag='table', scale=1.1)
        f.chest(S, (1, 5), 'E', 0, 0, (-.4, -.2))
    with part('in_props'):
        S.north is None and hung('home_t2_bow_wall', 'S', F, 5.40, .25), hung('home_t2_bow_wall', 'S', F, 8.25, .45)
        for x in (10.35, 10.75):
            BG.arrows(x, .64, .95, 7, .06, .5)
        antlers(6.9, 1.75, F + .05), o.wall_lamp(S, 'z', F, 5.9 if S.north is None else 4.6, 2.05, 30), o.wall_lamp(S, 'z', F, 10.05, 2.05, 30), hung('home_t2_spear_wall', 'E', F, 4.6, .1), o.wall_lamp(S, 'x', F, 5.75, 2.0, 26)
        c.rug(6.75, 3.1, 1.7, 1.9, tint=(.36, .42, .28), edge=(.26, .22, .14))


def office(S, g):
    with part('in_furniture'):
        f.bookshelf(S, (13, 0), 'S', 0, 0, along=.1), own(S, 'home_desk', 15.05, 2.55, 'S', scale=1.05), own(S, 'home_armchair', 15.05, 1.45, 'S', tint=(.72, .86, .66)), f.chest(S, (15, 4), 'W', 0, 0, (.1, .1)), own(S, 'home_globe', 13.2, 5.35), f.stool(S, (14, 3), 0, 0, (.2, -.1))
    with part('in_props'):
        place('books', 14.75, .80, 2.5, 12), c.candle(S, 15.4, .80, 2.5, 28), antlers(15.0, 1.75, F + .05, s=.9), o.wall_lamp(S, 'z', F, 14.25, 2.05, 28), o.wall_lamp(S, 'x', 12.72, 4.9, 2.0, 28)
        place('home_hide_rug', 14.4, .01, 3.9, 20, scale=.95), S.piece('carpet', (13, 3), (2, 1))


def outside_(S, g):
    with part('front_wall'):
        for x in (13.3, 14.9):
            f.bench(S, (int(x), 7), (1, 1), plan=False)
        place('archery_target', 15.75, -.08, 7.9, 'S', scale=.95)
        o.tub(12.75, 7.65, -.08, 1.05)
        for x in (9.35, 11.65):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
    with part('up_front'):
        antlers(6.5, 5.15, D + .10, s=1.5)
    greens((W + .3, 1.8), (W + .3, 5.4), (12.5, 11.9), (15.9, 7.6), (1.5, D + .3), (5.4, D + .3))
    sign(S, 'rangers_guild', 8.1, D, .15)


def bunks(S, fl):
    """Bunks for the rangers in the gable, board walls between: cells 1-10, 6-11."""
    green, brown = (.50, .82, .46), (.92, .66, .42)
    with part('up_in_furniture'):
        # bunks for the rangers in the gable, board walls between
        for cell, x, tint in (((1, 6), 1.62, green), ((3, 6), 3.62, brown), ((5, 6), 5.62, green)):
            bed(S, cell, (1, 2), x, 7.02, tint=tint, by=(.96, .95, 1.10), fl=fl, floor=1)
            S.floors[1]['furniture'][-1]['tag'] = 'bunk'
        for x in (2.62, 4.62):
            for i in range(5):
                beam((x, fl, 5.95 + i * .38), (x, fl + 1.35, 5.95 + i * .38), .05, .36, OAK, sag=0, up=(0, 0, 1))
            beam((x, fl + 1.37, 5.74), (x, fl + 1.37, 7.85), .10, .08, OAK.tinted(.8, .8, .8), sag=0)
        f.chest(S, (1, 8), 'S', fl, 1, (.12, -.20)), f.chest(S, (3, 8), 'S', fl, 1, (.10, -.20)), f.round_table(S, (5, 9), chairs='EWS', out=.92, h=fl, floor=1), own(S, 'home_t2_weapon_rack', 9.85, 6.42, 'S', h=fl, floor=1, tag='weapon_rack'), own(S, 'home_washstand', .85, 9.3, 'E', h=fl, floor=1, scale=.76), own(S, 'home_stove', 6.95, 6.55, 'S', h=fl, floor=1), own(S, 'home_t2_bow_table', 11.55, 8.6, 'W', h=fl, floor=1, tag='table'), f.settle(S, (8, 9), (1, 2), 'W', fl, 1, off=(.1, .0)), own(S, 'fine_crates', 1.35, 11.1, 'E', h=fl, floor=1, scale=.8)
    with part('up_in_props'):
        c.rug(5.5, 9.6, 2.6, 2.0, fl + .015, (.34, .42, .28), (.26, .22, .14)), c.candle(S, 5.5, fl + .82, 9.5, 28), place('mug_full', 5.8, fl + .82, 9.7), antlers(3.62, fl + 1.75, 5.77, s=.7), o.wall_lamp(S, 'z', 5.72, 7.2, fl + 1.5, 28)
        lamp('B', (5.4, fl + 1.9, 9.0), 125, CANDLE, .8, note=False), lamp('B', (9.4, fl + 1.9, 8.4), 70, CANDLE, .8, note=False)


def captain(S, fl, up=0):
    """The captain's room: cells 12-15, 1-5 (up=1: one row less)."""
    with part('up_in_furniture'):
        bed(S, (14, 0), (2, 2), 15.05, 1.32, tint=(.42, .66, .42), by=(1.14, 1.05, 1.24), fl=fl, floor=1), own(S, 'home_nightstand', 13.75, .64, h=fl, floor=1), own(S, 'home_wardrobe', 12.65, .66, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (15, 4), 'W', fl, 1, (.1, .1 - up * .2)), f.armchair(S, (13, 5 - up), 'N', fl, 1, off=(.1, -.2), turn=-12)
    with part('up_in_props'):
        c.rug(14.4, 3.4 - up * .3, 2.0, 1.2, fl + .015, (.36, .44, .32), (.26, .22, .14)), c.candle(S, 13.75, fl + .6, .64, 26), o.wall_lamp(S, 'z', F, 13.75, fl + 1.65, 28), lamp('B', (14.2, fl + 1.9, 3.0), 115, CANDLE, .8, note=False)


def landing(S, fl):
    with part('up_in_furniture'):
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_map_table', 7.0, 2.65, 'S', h=fl, floor=1, scale=.92, tag='table'), f.stool(S, (7, 1), fl, 1), f.settle(S, (0, 4), (1, 1), 'E', fl, 1, off=(.25, -.3)), f.bookshelf(S, (9, 0), 'S', fl, 1, along=.1)
    with part('up_in_props'):
        c.rug(7.0, 2.8, 3.2, 2.0, fl + .015, (.48, .34, .24), (.28, .22, .14)), c.candle(S, 6.5, fl + .95, 2.55, 28), antlers(7.2, fl + 1.55, F + .05, s=.9), o.wall_lamp(S, 'z', F, 5.6, fl + 1.65, 28), o.wall_lamp(S, 'x', F, 3.3, fl + 1.5, 26), lamp('B', (6.6, fl + 1.9, 2.9), 115, CANDLE, .8, note=False)


def upstairs(S, g):
    a, b = (1.0, .92, .76), (.94, .96, .78)
    fl = g.attic(walls=(('x', 11, 0, 6, 3, a), ('z', 5, 0, 11, 8, b)), looks=(('z', 11.6, 17, a), ('x', 5.6, 13, b)), tint=(1.0, .94, .80))
    bunks(S, fl), captain(S, fl), landing(S, fl)
    S.room('bunk_room', (1, 6, 10, 11), floor=1), S.room('bedroom', (12, 1, 15, 5), floor=1)


def make(plan, preview):
    S = Set('arrow_lodge', W, D, 2, seed=137, storey=2.6, height=8.8, types=['rangers_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [5.2, 2.0, 9.4], [7.8, .8, 5.8]
    g = House(S, W, D, north=5.5, ZB=7, wing=(0, 13), roof='shingle', tint=(.96, .84, .66), wall='log', gable='boards', pitch=1.0, back=4.75, door=(10.5, 'wing'), shutter=(.30, .44, .28))
    g.wall('x', 12, 0, 6, 3, tint=(1.0, .92, .78)), g.wall('z', 6, 0, 12, 9, look='panel', tint=(1.0, .82, .64))
    g.stair()
    S.room('office', (13, 1, 15, 5)), S.room('workshop', (1, 1, 11, 5)), S.room('archery_range', (1, 7, 11, 11), public=True)
    g.floor('planks', F, F, W - F, 6.72, (.90, .70, .52)), g.floor('planks', F, 6.72, 13 - F, D - F, (.90, .70, .52))
    g.inside(look='panel', tint=(1.0, .82, .64), looks=(('z', 12.7, 17, 'plaster', (1.0, .92, .78)),))
    archery(S, g), workshop(S, g), office(S, g)
    g.light((3.0, 3.0, 120), (6.8, 3.0, 170), (2.6, 9.4, 100), (14.6, 3.4, 130))
    g.front(windows=(('z', D, 2.2, 1.3, .9, .0), ('z', D, 5.6, 1.3, .9, .0), ('x', 13, 9.8, 1.3, .9, .0), ('z', 7, 14.9, 1.1, .9, .0), ('x', W, 2.1, .9, .8, .0), ('x', W, 4.9, .9, .8, .0)), door_wood=(.40, .44, .26), hood=False, door_w=1.2)
    outside_(S, g)
    g.roofs(chimneys=((13.2, .6, 14.2, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
