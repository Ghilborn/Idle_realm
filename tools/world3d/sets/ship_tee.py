"""The shipwright round a high middle hall: a ship in her ribs on the slip, great doors to the water; the shipwright's bedroom in the west wing, the drawing office in the east wing.
The finished boat stands on trestles in the yard. After the approved shipwright (ship_slip.py) and the long boathouse (ship_long.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6
  0   B B n . w # p p r W W # j s D . #     B bed  n nightstand  w wardrobe   p planks on a rack  r ropes  W workbench   j s shelves  D desk
  1   B B . . . # . . . . . # . . . g #     g globe
  2   . . . . . # . . . . . # . d d o #     d the drawing table: her lines   o stools
  3   s . . . . # . h h h . # . . . o #     s settle   h a strake on two trestles
  4   s . . . . . . . . . . . . . . . #     (a door to each side)
  5   c . . . t # . S S S . # x . . b #     c chest  t washstand   x chest   b crates
  6   # # # # # # . S S S . # # # # # #     S the ship in her ribs
  7             o . S S S . #                  o oars on the wall
  8             o . S S S . #    k k k         k the finished boat, outside
  9             b . S S S l #    k k k         b casks of pitch   l logs
 10             b . . . . l #
 11             t . . . . . #                  t a crate
 12             # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402
L = building('ship_long')
models_.LESS.update(lantern_wall=.4, chest=.7, chair=.7)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D = 17, 13
OAK, PINE, DARK = L.OAK, L.PINE, L.DARK
MX = 8.5


def hall(S):
    with part('in_furniture'):
        L.ways(MX, 5.2, D), L.hull(MX, 8.0, 4.5, 2.05, 1.15, .06), S.piece('boat', (7, 5), (3, 5), 'S')
        L.rack(S, 5.60, 7.90, F, ((6, 0), (2, 1)))
        own(S, 'sn_shelf_ropes', 8.62, .80, wear=OAK, tag='tool_rack'), own(S, 'st_workbench', 10.10, .84, 'S', scale=.95)
        f.barrel(S, (5, 9), at=(5.78, 9.55)), f.barrel(S, at=(5.76, 10.25), s=.92, plan=False), f.crate(S, (5, 11), at=(5.80, 11.75), s=.72, turn=4), f.barrel(S, at=(5.75, 11.0), s=.85, plan=False)
        own(S, 'fine_log_stack', 11.12, 9.9, 'W', scale=.80), bring('out_rope_bundle', 11.1, 0, 11.9, 30, .95)
    with part('in_props'):
        place('home_tool_wall', 10.05, .50, F + .52, 'S', scale=1.0), L.oars(7.15, 4, 5 + F)
        o.wall_lamp(S, 'z', F, 7.98, 2.15, 32), o.wall_lamp(S, 'z', F, 9.22, 2.2, 30), o.wall_lamp(S, 'x', 5 + F, 9.45, 2.0, 32), o.wall_lamp(S, 'x', 5 + F, 3.1, 2.0, 30)
        fa.litter(8.5, 9.2, 2.0, 2.2, n=26, mat=PINE), fa.litter(8.9, 3.0, 1.4, .9, n=16, mat=PINE)
        beam((5 + F + .05, 0, 6.72), (5 + F + .05, 2.8, 6.72), .19, .20, M.beam, sag=0)      # (over the joint of the two walls)
        L.trestles(S, 8.4, 3.05)


def drawing(S):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 12.40, .80, wear=OAK), own(S, 'sn_seeds', 13.47, .80, wear=OAK, tag='shelf'), own(S, 'home_desk', 14.72, .80, 'S', scale=1.08), own(S, 'home_globe', 15.85, 1.0, scale=1.0)
        own(S, 'home_map_table', 14.15, 3.0, 'S', scale=.98), f.stool(S, (15, 2), 0, 0, (.10, .10)), f.stool(S, (15, 3), 0, 0, (-.05, .30))
        own(S, 'fine_chest_shut', 12.32, 5.75, 'E', scale=.95), own(S, 'fine_crates', 15.70, 5.35, 'W', scale=.90)
    with part('in_props'):
        c.rug(14.15, 3.05, 3.0, 2.3, tint=(.36, .48, .62), edge=(.24, .24, .26))
        c.lantern(S, 13.42, .99, 2.85, 340, 1.05, group='A'), place('home_tool_wall', 14.72, .52, F + .52, 'S', scale=.90)
        o.wall_lamp(S, 'z', F, 12.98, 2.15, 26), o.wall_lamp(S, 'z', F, 15.75, 2.15, 28), o.wall_lamp(S, 'x', 11.72, 2.7, 2.0, 28), o.wall_lamp(S, 'x', 11.72, 6.1, 2.0, 26)


def bedroom(S):
    with part('in_furniture'):
        bed(S, (0, 0), (2, 2), 1.42, 1.30, tint=(.96, .50, .40), by=(1.10, 1.02, 1.20)), own(S, 'home_nightstand', 2.52, .66), own(S, 'home_wardrobe', 4.30, .72, tint=(1.5, 1.42, 1.34), scale=.86)
        f.settle(S, (0, 3), (1, 2), 'E', off=(.25, -.1)), f.chest(S, (0, 5), 'E', 0, 0, (.28, .15)), own(S, 'home_washstand', 4.68, 5.90, 'W', scale=.85)
    with part('in_props'):
        c.rug(2.7, 3.7, 2.1, 1.7, tint=(.36, .46, .58), edge=(.56, .46, .28)), c.candle(S, 2.52, .60, .66, 26)
        o.wall_lamp(S, 'z', F, 3.0, 2.1, 28), o.wall_lamp(S, 'x', F, 2.9, 2.0, 28), c.picture('x', F + .02, 4.1, 1.62, .72, .52, M.canvas.tinted(.8, 1.0, 1.15))


def yard(S, g):
    with part('base'):
        flat([(12.05, -.085, D - .1), (W - .05, -.085, D - .1), (W - .05, -.085, 7.05), (12.05, -.085, 7.05)], M.pebbles.tinted(.92, .82, .68)), fa.litter(14.4, 10.3, 2.4, 1.2, h=-.07, n=22, mat=PINE), L.ways_out(MX, D)
        flat([(.05, -.085, D - 2.4), (4.95, -.085, D - 2.4), (4.95, -.085, 7.05), (.05, -.085, 7.05)], M.pebbles.tinted(.92, .82, .68))
    with part('front_wall'):
        for x in (13.35, 15.75):                                # the finished boat on her trestles
            beam((x, .34, 8.75), (x, .34, 10.15), .16, .16, DARK, sag=0)
            for z in (8.95, 9.95):
                beam((x - .16, -.1, z), (x, .32, z), .08, .08, DARK, sag=0), beam((x + .16, -.1, z), (x, .32, z), .08, .08, DARK, sag=0)
        place('row_boat', 14.5, .38, 9.45, 4, (1.9, 1.35, .95), 1.42)
        for y, n in ((.10, 4), (.40, 3), (.69, 2)):
            for i in range(n):
                z = 7.95 + (i - (n - 1) / 2) * .34
                tube([(.45, y, z), (2.3, y + .01, z), (4.2, y, z)], .165, M.logs.tinted(.95, .86, .72), 7)
                lathe([(0, 0), (.155, 0), (.155, .008), (0, .008)], (4.21, y, z), M.oak.tinted(1.4, 1.12, .8), 7, rz=-90)
        place('home_plank_stack', 14.9, -.08, 12.1, 3), f.barrel(S, at=(12.6, 7.55), plan=False, h=-.06), f.barrel(S, at=(13.25, 7.5), s=.9, plan=False, h=-.06), f.crate(S, at=(11.75, D + .45), s=.66, turn=5, plan=False, h=-.06)
        for x in (6.6, 10.4):
            c.lantern(S, x, 1.75, D + .34, 60, 1.2, hang=.35)
    greens((W + .28, 1.6), (W + .28, 5.6), (12.3, 12.6), (16.7, 12.4), (.3, 10.2), (5.3, D + .3))
    sign(S, 'shipwright', 11.1, D, .20)


def make(plan, preview):
    S = Set('ship_tee', W, D, 1, seed=563, storey=2.8, height=8.4, types=['shipwright'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [13.42, 1.2, 2.85], [8.6, .8, 5.6]
    g = House(S, W, D, north=8.5, ZB=7, wing=(5, 12), H=2.8, roof='tile', tint=(.80, .84, .86), wall='board', wood=M.planks_old.tinted(.86, .66, .52), gable='boards', pitch=1.04, door=(MX, 'wing'), shutter=(.44, .58, .66))
    tint = (1.02, .96, .84)
    g.wall('x', 5, 0, 6, 4, look='panel', tint=tint, flush=True), g.wall('x', 11, 0, 6, 4, look='panel', tint=tint)
    S.room('bedroom', (1, 1, 4, 5)), S.room('workshop', (12, 1, 15, 5)), S.room('slipway', (6, 1, 10, 11), public=True)
    g.floor('planks', F, F, 5.1, 6.72, (.88, .68, .50)), g.floor('planks', 11.72, F, W - F, 6.72, (.80, .62, .46)), g.floor('boards', 5.30, F, 11.46, 6.74, (.74, .60, .48)), g.floor('boards', 5 + F, 6.82, 12 - F, D - F, (.74, .60, .48))
    g.inside(tint=(1.0, .94, .82), looks=(('w', 6, 13, 'panel', tint), ('z', 5.6, 17, 'panel', tint), ('z', 0, 5.6, 'plaster', (.94, .98, 1.02)), ('x', 0, 7, 'plaster', (.94, .98, 1.02))))
    bedroom(S), drawing(S), hall(S)
    g.light((8.2, 3.0, 140), (8.5, 9.4, 140), (14.4, 3.6, 120), (2.6, 3.4, 110))
    g.front(windows=(('z', D, 6.0, .9, .9, .1), ('z', 7, 14.5, 1.3, .9, .1), ('z', 7, 2.5, 1.1, .9, .1), ('x', 12, 9.6, 1.1, .9, .1), ('x', W, 3.5, 1.2, .8, .2)), door_w=2.7, hood=False)
    yard(S, g)
    g.roofs(dormers=((14.6, 'main', 5.6), (2.4, 'main', 5.6)), win=(1.4, 1.1))
    if preview:
        g.preview()
    sun()
    return S


run(make)
