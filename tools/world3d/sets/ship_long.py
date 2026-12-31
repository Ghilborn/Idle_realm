"""The long boathouse: one deep hall with its gable and great doors to the water, the boat in the middle of the slip, the drawing corner behind it, the shipwright's bedroom in the back corner.
A timber shed leans on the east wall, a ship in its ribs stands in the yard beside it. After the approved shipwright (ship_slip.py).

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   B B n . w # j s p . #               B bed  n nightstand  w wardrobe   j s shelves  p desk
  1   B B . . . # . . . . #  =            =  the timber shed
  2   . . . . . # . d d o #  =            d the drawing table: her lines   o stools
  3   c . . t h # . . . o #  =            c chest  t h a small table and its chair
  4   . . . . . . . . . . #  =
  5   # # # # # # . . . x #               x a chest
  6   p p p . . . . . . . #    s s        p planks on a rack
  7   . . . . B B . . h r #    s s        B the boat on the slip   s the ship in her ribs
  8   w . . . B B . . h . #    s s        w workbench  l logs, r ropes  h a strake on two trestles
  9   w . . . B B . . h l #    s s
 10   o . . . B B . . . l #    s s        o oars on the wall
 11   o . . . B B . . . . #
 12   b . . . . . . . . b #               b casks of pitch
 13   # # # # D D D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
from setkit import models as models_  # noqa: E402
models_.LESS.update(lantern_wall=.4, chest=.7, chair=.7)  # (seen small)
f, c, o = furniture, clutter, outside
F = .30
W, D, XB = 16, 14, 11
SHIP = building('ship_slip')
OAK, PINE, TAR, hull = SHIP.OAK, SHIP.PINE, SHIP.TAR, SHIP.hull
DARK = OAK.tinted(.7, .54, .42)


def ways(x, z0, D, high=(.32, 90)):
    """The slip: two greased beams on sleepers, out through the great doors."""
    for s in (-.55, .55):
        beam((x + s, .07, z0), (x + s, .07, D + .1), .18, .14, OAK.tinted(.72, .54, .40), sag=0)
    n = round((D - z0 - .6) / 1.4)
    for i in range(n + 1):
        z = z0 + .4 + i * (D - z0 - .9) / n
        beam((x - .95, .03, z), (x + .95, .03, z), .16, .07, OAK.tinted(.6, .46, .36), sag=0)


def ways_out(x, D):
    for s in (-.55, .55):
        beam((x + s, -.02, D + .1), (x + s, -.06, D + 2.6), .18, .14, OAK.tinted(.72, .54, .40), sag=0)


def row_boat(S, x, z, cells):
    for v in (z - 1.10, z + 1.10):
        box(x - .5, .14, v - .09, x + .5, .34, v + .09, DARK)
    place('row_boat', x, .32, z, 90, (1.9, 1.35, .95), 1.42), S.piece('boat', *cells, 'S')


def rack(S, x0, x1, z, cells, rows=(.42, .98, 1.54)):
    """Planks for the strakes, on arms along a wall that looks south (z: its face)."""
    a, b = x0 + .40, x1 - .40
    for y in rows:
        for x in (a, b):
            beam((x, y, z + .05), (x, y, z + .72), .07, .07, OAK.tinted(.7, .52, .4), sag=0)
        for i in range(3):
            beam((x0 + R.uniform(0, .12), y + .06, z + .16 + i * .19), (x1 - R.uniform(0, .2), y + .06, z + .16 + i * .19), .17, .05, R.choice((PINE, OAK, PINE.tinted(.9, .7, .5))), sag=0)
    for x in (a, b):
        beam((x, 0, z + .08), (x, 1.95, z + .08), .10, .10, OAK.tinted(.7, .52, .4), sag=0)
    S.piece('timber_stack', *cells, 'S')


def oars(z0, n=4, x=F):
    """Oars on a wall that looks east."""
    for i in range(n):
        z = z0 + .2 + i * .5
        staff((x + .09, .62, z), (x + .09, 2.05, z), .026, PINE), obox((x + .09, 2.22, z), (.03, .46, .16), PINE, 0)
    for y in (.95, 1.75):
        beam((x + .06, y, z0), (x + .06, y, z0 + .4 + (n - 1) * .5), .05, .06, OAK.tinted(.6, .46, .36), sag=0)


def trestles(S, x, z, turned=False):
    """A strake on two trestles, being planed: east and west, or (turned) north and south."""
    at = lambda u, y, v: (x + v, y, z + u) if turned else (x + u, y, z + v)
    for u in (-1.05, 1.05):
        for v in (-.24, .24):
            beam(at(u, 0, v), at(u, .66, v * .3), .07, .07, DARK, sag=0)
        beam(at(u, .68, -.33), at(u, .68, .33), .10, .09, DARK, sag=0)
    for v in (-.12, .10):
        beam(at(-1.65, .76, v), at(1.65, .76, v + .02), .19, .06, PINE, sag=0)
    S.piece('sawhorse', (int(x), int(z - 1)) if turned else (int(x - 1), int(z)), (1, 3) if turned else (3, 1), 'S')


def hall(S):
    with part('in_furniture'):
        ways(5.5, 5.95, D), row_boat(S, 5.5, 9.45, ((4, 7), (2, 5)))
        rack(S, .42, 3.45, 5.72, ((1, 6), (2, 1)))
        own(S, 'sn_shelf_ropes', 4.35, 6.16, wear=OAK, tag='tool_rack')
        own(S, 'st_workbench', .82, 8.55, 'E'), f.barrel(S, (0, 12), at=(.78, 12.85)), f.barrel(S, at=(.76, 12.15), s=.92, plan=False), f.barrel(S, at=(1.45, 13.0), s=.86, plan=False)
        own(S, 'fine_log_stack', 10.10, 10.0, 'W', scale=.85), bring('out_rope_bundle', 10.1, 0, 7.25, 30, .9), S.piece('rope', (10, 7), (1, 1), 'W')
        f.crate(S, (9, 12), at=(10.05, 12.75), s=.72, turn=4), f.barrel(S, at=(10.12, 11.95), s=.9, plan=False)
    with part('in_props'):
        place('home_tool_wall', F + .52, .42, 8.55, 'E', scale=1.12), oars(10.15)
        o.wall_lamp(S, 'x', F, 7.25, 1.95, 32), o.wall_lamp(S, 'x', F, 12.35, 1.95, 32), o.wall_lamp(S, 'z', 5.72, 3.78, 2.15, 30)
        fa.litter(8.3, 8.7, 1.4, 2.0, n=20, mat=PINE), trestles(S, 8.2, 8.55, True), place('fine_bucket', 2.35, 0, 9.75, 40), bring('out_net_pile', 8.35, 0, 12.75, 8, .85)


def drawing(S):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 6.38, .80, wear=OAK), own(S, 'sn_seeds', 7.45, .80, wear=OAK, tag='shelf'), own(S, 'home_desk', 8.68, .80, 'S', scale=1.08)
        own(S, 'home_map_table', 8.15, 3.05, 'S', scale=.98)
        f.stool(S, (9, 2), 0, 0, (.10, .05)), f.stool(S, (9, 3), 0, 0, (-.1, .45)), own(S, 'fine_chest_shut', 10.12, 5.35, 'W', scale=.95), own(S, 'home_globe', 10.05, .92, scale=.95)
    with part('in_props'):
        c.rug(8.15, 3.1, 3.0, 2.3, tint=(.36, .48, .62), edge=(.24, .24, .26))
        c.lantern(S, 7.42, .99, 2.88, 340, 1.05, group='A')
        place('home_tool_wall', 8.68, .52, F + .52, 'S', scale=.90)
        o.wall_lamp(S, 'z', F, 6.95, 2.15, 26), o.wall_lamp(S, 'z', F, 9.75, 2.15, 28), o.wall_lamp(S, 'x', 5.72, 2.6, 2.0, 28)


def bedroom(S):
    """The shipwright's own room."""
    with part('in_furniture'):
        bed(S, (0, 0), (2, 2), 1.40, 1.30, tint=(.46, .62, .92), by=(1.10, 1.02, 1.20)), own(S, 'home_nightstand', 2.52, .66), own(S, 'home_wardrobe', 4.15, .72, tint=(1.5, 1.42, 1.34), scale=.90)
        f.chest(S, (0, 3), 'E', 0, 0, (.28, .0)), f.small_table(S, (3, 2), 'S', off=(.30, .25), out=.74)
    with part('in_props'):
        c.rug(2.35, 3.2, 1.9, 1.3, tint=(.60, .34, .26), edge=(.34, .26, .16)), c.candle(S, 2.52, .60, .66, 26), c.candle(S, 3.75, .78, 2.7, 24)
        o.wall_lamp(S, 'z', F, 3.05, 2.05, 28), o.wall_lamp(S, 'x', F, 3.6, 2.0, 28)


def shed(S, g):
    """A lean-to for timber on the east wall: three posts and a roof of the same tiles."""
    x1, z0, z1, low = XB + 2.15, .55, 5.35, 2.02
    with part('front_wall'):
        for z in (z0 + .10, (z0 + z1) / 2, z1 - .10):
            beam((x1, -.1, z), (x1, low, z), .16, .16, DARK, sag=0), beam((x1 - .02, low - .55, z), (x1 - .60, low + .12, z), .09, .10, DARK, sag=0), beam((XB, 2.62, z), (x1 + .1, low + .04, z), .11, .13, DARK, sag=0)
        beam((x1, low + .02, z0 - .2), (x1, low + .02, z1 + .2), .16, .15, DARK, sag=0)
        for y, n in ((.10, 4), (.40, 3), (.69, 2)):
            for i in range(n):
                x = XB + 1.0 + (i - (n - 1) / 2) * .34
                tube([(x, y, .8), (x, y + .01, 2.6), (x, y, 4.75)], .165, M.logs.tinted(.95, .86, .72), 7)
                lathe([(0, 0), (.155, 0), (.155, .008), (0, .008)], (x, y, 4.76), M.oak.tinted(1.4, 1.12, .8), 7, rx=90)
    with part('up_front'):
        flat([(XB, 2.70, z0 - .2), (XB, 2.70, z1 + .2), (x1 + .3, low, z1 + .2), (x1 + .3, low, z0 - .2)][::-1], M.beam)
        for z in (z0 - .24, z1 + .24):
            beam((XB, 2.76, z), (x1 + .36, low + .03, z), .08, .17, DARK, sag=0)
    g.lay(z0 - .25, z1 + .25, (2.84, XB - .02), (low + .10, x1 + .40), 'roof_0', axis='z', sag=0)


def yard(S, g):
    shed(S, g)
    with part('base'):
        flat([(XB + .05, -.085, D - .1), (W - .05, -.085, D - .1), (W - .05, -.085, .3), (XB + .05, -.085, .3)], M.pebbles.tinted(.92, .82, .68))
        fa.litter(13.4, 9.4, 3.0, 2.4, h=-.07, n=26, mat=PINE), ways_out(5.5, D)
    with part('front_wall'):
        hull(13.55, 9.15, 4.3, 1.95, 1.05, -.08)
        place('home_plank_stack', 12.2, -.08, 12.95, 4), bring('st_net_rack', 14.7, -.08, 3.2, 90, .95)
        f.barrel(S, at=(XB + .55, 6.2), plan=False, h=-.06), f.barrel(S, at=(XB + .5, 6.85), s=.9, plan=False, h=-.06)
        f.crate(S, at=(9.5, D + .45), s=.66, turn=5, plan=False, h=-.06), f.barrel(S, at=(1.05, D + .45), plan=False, h=-.06)
        for x in (3.55, 7.45):
            c.lantern(S, x, 1.75, D + .34, 60, 1.2, hang=.35)
    greens((XB + .3, 12.6), (15.7, 7.2), (15.6, 12.2), (.2, D + .3), (15.7, 1.2))
    sign(S, 'shipwright', 8.45, D, .20)


def make(plan, preview):
    S = Set('ship_long', W, D, 1, seed=557, storey=2.8, height=9.4, types=['shipwright'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [7.42, 1.2, 2.88], [6.2, .8, 6.4]
    g = House(S, W, D, north=8.5, ZB=0, wing=(0, XB), H=2.8, roof='tile', tint=(.92, .80, .74), wall='board', wood=TAR, gable='boards', pitch=.92, door=(5.5, 'wing'), shutter=(.86, .82, .70))
    g.wall('x', 5, 0, 4, 4, look='panel', tint=(1.02, .96, .84)), g.wall('z', 5, 0, 4, look='panel', tint=(1.02, .96, .84))
    S.room('bedroom', (1, 1, 4, 4)), S.room('workshop', (6, 1, 9, 5)), S.room('slipway', (1, 6, 9, 12), public=True)
    g.floor('planks', F, F, 5.46, 5.46, (.88, .68, .50)), g.floor('boards', 5.72, F, XB - F, 5.72, (.80, .62, .46)), g.floor('boards', F, 5.72, XB - F, D - F, (.78, .62, .48))
    g.inside(tint=(1.0, .94, .82), looks=(('x', 5.6, 14, 'panel', (1.02, .96, .84)), ('z', 5.6, 11, 'panel', (1.02, .96, .84)), ('z', 0, 5.6, 'plaster', (.94, .98, 1.02)), ('x', 0, 5.6, 'plaster', (.94, .98, 1.02))))
    bedroom(S), drawing(S), hall(S)
    g.light((2.4, 8.6, 140), (8.2, 10.2, 120), (8.0, 3.4, 110), (2.6, 2.8, 110))
    g.front(windows=(('z', D, 1.9, 1.1, .9, .1), ('z', D, 9.1, 1.1, .9, .1), ('x', XB, 7.6, 1.1, .9, .2), ('x', XB, 11.2, 1.1, .8, .2)), door_w=3.0, hood=False)
    yard(S, g)
    g.roofs(dormers=((4.3, 'wing', XB - 1.9), (10.3, 'wing', XB - 1.9)), win=(1.5, 1.2))
    if preview:
        g.preview()
    sun()
    return S


run(make)
