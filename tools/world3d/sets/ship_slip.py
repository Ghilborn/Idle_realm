"""The shipwright: tarred boards and a clay roof, one long slip hall whose great doors open to the water. A new boat on the slip, a bigger one in its ribs in the yard.

The owner about the refused one: too much in the middle of the room and not against the walls. So the boat lies along the slip, everything else on the walls.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4
  0   # p p p r . # j s . t . c k . #    p planks on a rack  r ropes  j s shelves  t tools   c casks of pitch, k crates
  1   # . . . . . # . . . . . . . . #    (one large room: the owner had the wall to the store taken out)
  2   a . B B . . # . . o . . . . . #    B the boat on the slip  a anchors, blocks  o stools
  3   o . B B . . # . . d d o . . n #    o oars on the wall   d the drawing table: her lines   n nets
  4   o . B B . . . . . . . . . . . #
  5   . . B B . . # x . . . . . b . #    x a chest
  6   . . . . . . # # # # # # # # # #
  7   s . | | . y #      the yard: ribs of a ship, tree trunks, the steam box
 ...
 11   # D D D D # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 15, 12
OAK, PINE = M.oak.tinted(.90, .68, .48), M.planks.tinted(1.12, .92, .68)
TAR = M.planks_old.tinted(.58, .48, .42)


def hull(x, z, long, wide, high, h=0.0, ribs=9, strakes=3):
    """A ship in its ribs: keel, stem and stern, ribs, the first planks. Her bow looks south."""
    z0, z1 = z - long / 2, z + long / 2
    beam((x, h + .30, z0), (x, h + .30, z1), .16, .20, OAK, sag=0)
    tube([(x, h + .32, z1 - .1), (x, h + .62, z1 + .32), (x, h + high + .35, z1 + .50)], .085, OAK, 6), beam((x, h + .30, z0 + .05), (x, h + high + .25, z0 - .18), .13, .15, OAK, sag=0)
    fat = lambda t: wide / 2 * (1 - abs(2 * t - .95) ** 2.6) ** .75 if 0 < t < 1 else 0
    rows = []
    for i in range(ribs):
        t = (i + .8) / (ribs + .5)
        w, zz = max(.10, fat(t)), z0 + long * t
        up = high * (1 + .16 * (2 * t - 1) ** 2)
        for s in (-1, 1):
            tube([(x, h + .36, zz), (x + s * w * .62, h + .44, zz), (x + s * w * .95, h + .36 + up * .45, zz), (x + s * w * 1.04, h + .30 + up, zz)], .045, R.choice((OAK, PINE)), 5)
        rows.append((zz, w, up))
    for j in range(strakes):
        v = .12 + j * .20
        for s in (-1, 1):
            pts = [(x, h + .36 + high * v * .8, z0 - .02)] + [(x + s * (w * (.62 + v * .75) + .05), h + .38 + up * v, zz) for zz, w, up in rows] + [(x, h + .42 + high * v, z1 + .18)]
            for p, q in zip(pts, pts[1:]):
                beam(p, q, .045, .15, PINE, sag=0, ends=False)
    for zz, w, up in rows[1::3]:                             # stays from the floor
        for s in (-1, 1):
            beam((x + s * (w + .02), h + .30 + up * .8, zz), (x + s * (w + .62), h, zz), .06, .06, OAK.tinted(.7, .55, .42), sag=0)
    for zz in (z0 + .35, z, z1 - .35):
        box(x - .30, h, zz - .12, x + .30, h + .20, zz + .12, OAK.tinted(.7, .55, .42))


def slip(S, g):
    with part('in_furniture'):
        for x in (2.95, 4.05):                                 # the ways: greased beams that run out through the doors
            beam((x, .07, 1.7), (x, .07, D + .1), .18, .14, OAK.tinted(.72, .54, .40), sag=0)
        for z in (2.2, 3.6, 5.0, 6.4, 7.8, 9.2, 10.6):
            beam((2.55, .03, z), (4.45, .03, z), .16, .07, OAK.tinted(.6, .46, .36), sag=0)
        for z in (2.75, 4.95):
            box(3.0, .14, z - .09, 4.0, .34, z + .09, OAK.tinted(.7, .55, .42))
        place('row_boat', 3.5, .32, 3.85, 90, (1.9, 1.35, .95), 1.42), S.piece('boat', (2, 1), (2, 5), 'S')
        for y in (.42, .98, 1.54):
            for x in (.85, 2.85):
                beam((x, y, F + .05), (x, y, F + .72), .07, .07, OAK.tinted(.7, .52, .4), sag=0)
            for i in range(3):
                beam((.45 + R.uniform(0, .12), y + .06, F + .16 + i * .19), (3.25 - R.uniform(0, .2), y + .06, F + .16 + i * .19), .17, .05, R.choice((PINE, OAK, PINE.tinted(.9, .7, .5))), sag=0)
        for x in (.85, 2.85):
            beam((x, 0, F + .08), (x, 1.95, F + .08), .10, .10, OAK.tinted(.7, .52, .4), sag=0)
        S.piece('timber_stack', (1, 0), (2, 1), 'S')
        own(S, 'sn_shelf_ropes', 4.45, .80, wear=OAK, tag='tool_rack')
        own(S, 'st_workbench', .82, 7.35, 'E', scale=1.0), f.barrel(S, (0, 5), at=(.72, 5.85)), f.barrel(S, at=(.72, 5.18), s=.92, plan=False)
        own(S, 'home_steel_bars', .82, 9.02, 'N', scale=1.0), f.crate(S, (0, 10), at=(.78, 10.35), s=.72, turn=4), bring('out_rope_bundle', 6.25, 0, 7.75, 30, 1.0), S.piece('rope', (5, 7), (1, 1), 'W')
        own(S, 'fine_log_stack', 6.42, 9.25, 'W', scale=.85), f.barrel(S, (5, 10), at=(6.35, 10.6))
    with part('in_props'):
        for i, z in enumerate((1.75, 2.25, 2.75, 3.25)):       # oars on the west wall
            staff((F + .09, .62, z), (F + .09, 2.05, z), .026, PINE), obox((F + .09, 2.22, z), (.03, .46, .16), PINE, 0)
        for y in (.95, 1.75):
            beam((F + .06, y, 1.55), (F + .06, y, 3.45), .05, .06, OAK.tinted(.6, .46, .36), sag=0)
        place('home_tool_wall', F + .52, .42, 7.35, 'E', scale=1.12)
        o.wall_lamp(S, 'x', F, 4.35, 1.95, 32), o.wall_lamp(S, 'x', F, 9.0, 1.95, 32), o.wall_lamp(S, 'z', F, 5.42, 2.0, 30)
        c.lantern(S, 5.05, 2.05, 4.6, 340, 1.25, group='A', hang=.55), fa.litter(4.7, 6.6, 1.4, 1.0, n=18, mat=PINE)


def rooms(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 7.35, .80, wear=OAK), own(S, 'sn_seeds', 8.42, .80, wear=OAK, tag='shelf'), own(S, 'home_desk', 9.70, .78, 'S', scale=1.1)
        own(S, 'home_map_table', 10.35, 3.55, 'S', scale=1.0)
        f.stool(S, (10, 2), 0, 0, (-.1, .1)), f.stool(S, (11, 3), 0, 0, (.35, .2)), f.chest(S, (7, 2), 'E', 0, 0, (-.25, .0))
        f.barrel(S, (11, 0), at=(11.55, .82)), f.barrel(S, at=(12.28, .80), s=.95, plan=False), f.barrel(S, at=(11.92, .82), h=.84, s=.85, plan=False), own(S, 'sn_shelf_ropes', 13.55, .80, wear=OAK.tinted(.8, .62, .46), tag='shelf')
        own(S, 'fine_crates', 13.85, 2.65, 'W', scale=.95), own(S, 'fine_chest_shut', 7.35, 5.75, 'E', scale=.95)
        f.barrel(S, (13, 4), at=(13.80, 4.85)), f.barrel(S, at=(13.78, 5.55), s=.94, plan=False)
    with part('in_props'):
        place('home_tool_wall', 9.70, .45, F + .52, 'S', scale=.92), bring('out_rope_bundle', 12.4, 0, 5.75, 30, .8)
        o.wall_lamp(S, 'z', F, 8.95, 2.15, 28), o.wall_lamp(S, 'x', 6.72, 2.2, 1.9, 28), o.wall_lamp(S, 'z', F, 11.05, 2.15, 28)
        c.rug(10.35, 3.6, 3.3, 2.4, tint=(.36, .48, .62), edge=(.24, .24, .26))


def yard(S, g):
    with part('base'):
        flat([(7.05, -.085, 11.8), (W - .05, -.085, 11.8), (W - .05, -.085, 7.05), (7.05, -.085, 7.05)], M.pebbles.tinted(.92, .82, .68))
        fa.litter(10.6, 9.4, 3.0, 1.8, h=-.07, n=26, mat=PINE)
        for x in (2.95, 4.05):
            beam((x, -.02, D + .1), (x, -.06, D + 2.6), .18, .14, OAK.tinted(.72, .54, .40), sag=0)
    with part('front_wall'):
        hull(10.9, 9.55, 3.7, 1.75, .95, -.08)
        for y, n in ((.10, 3), (.40, 2)):
            for i in range(n):
                z = 7.62 + (i - (n - 1) / 2) * .34
                tube([(12.3, y, z), (13.3, y + .01, z), (14.4, y, z)], .165, M.logs.tinted(.95, .86, .72), 8)
                lathe([(0, 0), (.155, 0), (.155, .008), (0, .008)], (14.41, y, z), M.oak.tinted(1.4, 1.12, .8), 8, rz=-90)
        f.barrel(S, at=(7.55, 7.55), plan=False, h=-.06), f.barrel(S, at=(8.2, 7.5), s=.9, plan=False, h=-.06), place('home_plank_stack', 13.4, -.08, 10.6, 80, scale=1.0)
        f.crate(S, at=(6.45, D + .45), s=.66, turn=5, plan=False, h=-.06)
    greens((W + .28, 1.6), (W + .28, 5.6), (7.3, 11.7), (14.8, 11.6))
    sign(S, 'shipwright', 6.55, D, .20)


def make(plan, preview):
    S = Set('ship_slip', W, D, 1, seed=73, storey=2.8, height=8.0, types=['shipwright'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [5.05, 1.9, 4.6], [6.6, .8, 5.6]
    g = House(S, W, D, north=5.5, ZB=7, wing=(0, 7), H=2.8, roof='tile', tint=(.92, .80, .74), wall='board', wood=TAR, gable='boards', pitch=.98, door=(3.5, 'wing'), shutter=(.86, .82, .70))
    g.wall('x', 6, 0, 6, 4, look='panel', tint=(1.02, .96, .84))
    S.room('workshop', (7, 1, 13, 5)), S.room('slipway', (1, 1, 5, 10), public=True)
    g.floor('boards', F, F, 6.46, D - F, (.78, .62, .48)), g.floor('planks', 6.72, F, W - F, 6.72, (.80, .62, .46))
    g.inside(tint=(1.0, .94, .82), looks=(('x', 0, 12, 'panel', (1.02, .96, .84)), ('z', 0, 6.4, 'panel', (1.02, .96, .84))))
    slip(S, g), rooms(S, g)
    g.light((2.2, 8.6, 160), (2.0, 2.6, 100), (8.8, 3.0, 130), (12.5, 3.2, 120))
    g.front(windows=(('x', 7, 9.6, 1.1, .9, .1), ('x', W, 3.5, 1.1, .8, .2), ('z', 7, 9.0, 1.1, .9, .1), ('z', 7, 12.6, 1.1, .8, .2)), door_w=3.0, hood=False)
    yard(S, g)
    with part('front_wall'):
        c.lantern(S, 1.45, 1.75, D + .34, 60, 1.2, hang=.35), c.lantern(S, 5.55, 1.75, D + .34, 60, 1.2, hang=.35)
    g.roofs(dormers=((11.5, 'main', 5.7),), win=(1.4, 1.1))
    if preview:
        g.preview()
    sun()
    return S


run(make)
