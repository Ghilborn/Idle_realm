"""The carpenter: round logs under shingles, the workshop in the wing, the shop beside the timber yard. Benches along the walls, the middle free.

The owner about the refused one: stations along the wall, too many repeating assets, a display table with wooden weapons.

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S . r p p . # j s . w #     S stair  r ropes and tools  p planks on a rack   j s shelves  w staves
  1   S . . . . . . # . . . . #
  2   S . . . . . . # C C C . #     C counter, closed at the inner wall
  3   . . . . . . . . . . . . #     door between workshop and shop
  4   B . . h h . . # T T . . #     B benches under the tools  h a wheel on the sawhorses   T wooden weapons
  5   B . . . . . . # # D # # #
  6   B . . . . . p #   the timber yard
  7   B . . . . . p #
  8   . c c . b b . #     c chairs that wait for their seats
  9   # # # # # # # #
Upstairs: the carpenter's bedroom under the gable, the apprentice's room, the landing.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, round_shield, sign  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 10
OAK, PINE = M.oak.tinted(.95, .74, .54), M.planks.tinted(1.15, .95, .70)


def staff(x0, h, z0, x1, z1, r=.022, mat=None):
    tube([(x0, h, z0), ((x0 + x1) / 2, h + .004, (z0 + z1) / 2), (x1, h, z1)], r, mat or PINE, 6)


def wooden_sword(x, h, z, turn):
    a = math.radians(turn)
    d, e = (math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))
    q = lambda u, v: (x + d[0] * u + e[0] * v, h, z + d[1] * u + e[1] * v)
    beam(q(-.38, 0), q(.30, 0), .065, .022, PINE, sag=0), beam(q(.30, -.10), q(.30, .10), .045, .035, OAK, sag=0), beam(q(.30, 0), q(.50, 0), .04, .035, OAK.tinted(.6, .45, .32), sag=0)


def wheel(x, h, z, r=.42):
    """A cart wheel lying on the sawhorses."""
    pts = [(x + r * math.cos(math.tau * i / 14), h, z + r * math.sin(math.tau * i / 14)) for i in range(15)]
    for p, q in zip(pts, pts[1:]):
        beam(p, q, .075, .07, OAK, sag=0)
    for i in range(8):
        a = math.tau * i / 8
        beam((x, h, z), (x + r * .95 * math.cos(a), h, z + r * .95 * math.sin(a)), .035, .035, PINE, sag=0)
    lathe([(0, -.07), (.09, -.07), (.10, 0), (.09, .08), (0, .09)], (x, h, z), OAK.tinted(.7, .52, .38), 9)


def workshop(S, g):
    with part('in_furniture'):
        own(S, 'st_workbench', .78, 4.95, 'E', scale=1.05), craft.mark(S, 'carpentry', 'table', 'workbench'), own(S, 'st_fletcher', .86, 7.30, 'E', tag='table', scale=.95)
        own(S, 'sn_shelf_ropes', .80, 3.38, 'E', scale=(.66, 1, 1), wear=OAK, tag='tool_rack')
        for y in (.42, .98, 1.54):                                                            # planks sorted on a rack along the north wall
            for x in (4.0, 6.05):
                beam((x, y, F + .05), (x, y, F + .72), .07, .07, OAK.tinted(.7, .52, .4), sag=0)
            for i in range(3):
                beam((3.88 + R.uniform(0, .12), y + .06, F + .16 + i * .19), (6.35 - R.uniform(0, .2), y + .06, F + .16 + i * .19), .17, .05, R.choice((PINE, OAK, PINE.tinted(.9, .7, .5))), sag=0)
        for x in (4.0, 6.05):
            beam((x, 0, F + .08), (x, 1.95, F + .08), .10, .10, OAK.tinted(.7, .52, .4), sag=0)
        S.piece('timber_stack', (4, 0), (2, 1), 'S')
        for z in (4.05, 4.92):                                                                 # the wheel on two sawhorses
            beam((3.0, .62, z), (4.15, .62, z), .09, .09, OAK, sag=0)
            for x in (3.08, 4.05):
                for s in (-1, 1):
                    beam((x, .62, z), (x, 0, z + s * .20), .055, .055, OAK, sag=0)
        wheel(3.58, .70, 4.48)
        S.piece('sawhorse', (3, 4), (1, 1), 'S')
        own(S, 'home_plank_stack', 6.42, 7.25, 'W', scale=.96)
        for x, z, a in ((1.55, 8.75, 160), (2.35, 8.82, 185)):                                 # chairs to be finished
            place('chair', x, 0, z, a, (1.35, 1.15, .9))
        S.piece('chairs', (1, 8), (2, 1), 'N')
        f.barrel(S, (4, 8), at=(4.55, 9.05)), own(S, 'fine_log_stack', 5.72, 8.98, 'N', scale=.82)
        own(S, 'home_grindstone', 6.48, 5.30, 'W')
        f.crate(S, (6, 1), at=(6.38, 1.62), s=.72, turn=4), f.crate(S, at=(6.40, 1.60), h=.72, s=.5, turn=-14, plan=False)
    with part('in_props'):
        place('home_tool_wall', F + .52, .42, 4.95, 'E', scale=1.12), bring('sn_tongs', F + .51, .10, 6.32, 90, 1.0)
        for x, z, r in ((2.1, 5.6, .5), (3.7, 5.9, .6), (1.75, 7.2, .5)):                       # shavings
            fa.litter(x, z, r * 1.6, r, n=16, mat=PINE)
        o.wall_lamp(S, 'x', F, 6.02, 2.25, 30), o.wall_lamp(S, 'x', F, 8.35, 1.95, 30), o.wall_lamp(S, 'z', F, 6.52, 2.12, 28)
        c.lantern(S, 3.58, 2.05, 4.3, 330, 1.2, group='A', hang=.55), place('fine_broom', 6.90, 0, .60, 0)


def shop(S, g):
    with part('in_furniture'):
        own(S, 'sn_counter_2', 8.72, 2.42), S.floors[0]['furniture'][-1].update(staff=[8, 1])
        own(S, 'sn_seeds', 8.32, .80, wear=OAK), own(S, 'home_hutch', 9.42, .66)
        # the table of wooden weapons: practice swords, staves, bows, a shield
        # it stands along the east side: before the inner door or the street door it hid them (the owner, 30 December)
        x, z = 11.72, 2.45
        place('home_dining_table', x, 0, z, 'W', scale=(1.12, 1.0, 1.0)), S.piece('table', (11, 1), (1, 2), 'W')
        flat([(x - .40, .845, z + .92), (x + .40, .845, z + .92), (x + .40, .845, z - .92), (x - .40, .845, z - .92)], M.cloth.tinted(.34, .50, .36))
        for i in range(4):
            wooden_sword(x + .02, .875, z - .62 + i * .30, R.uniform(-5, 5))
        for i in range(3):
            staff(x - .55, .88, z + .42 + i * .13, x + .55, z + .46 + i * .13)
        round_shield(x - .10, .86, z + .04, .24)
    with part('in_props'):
        for i in range(6):                                                                      # staves and spear shafts in a stand by the wall
            tube([(11.0 + i * .13, .02, F + .42), (11.02 + i * .135, 2.05 - .1 * (i % 3), F + .12)], .022, R.choice((PINE, OAK)), 5)
        beam((10.9, .42, F + .34), (11.85, .42, F + .34), .06, .07, OAK, sag=0), beam((10.9, 1.2, F + .24), (11.85, 1.2, F + .24), .06, .07, OAK, sag=0)
        S.piece('weapon_rack', (11, 0), (1, 1), 'S')
        o.wall_lamp(S, 'z', F, 10.42, 1.95, 30), o.wall_lamp(S, 'x', 7.72, 1.55, 1.95, 28), place('coins', 9.0, 1.02, 2.45, 0)
        c.rug(11.5, 4.65, 1.2, 1.3, tint=(.42, .54, .40), edge=(.28, .22, .14))


def yard(S, g):
    with part('base'):
        flat([(8.05, -.085, 9.9), (W - .05, -.085, 9.9), (W - .05, -.085, 6.05), (8.05, -.085, 6.05)], M.dirt.tinted(1.05, .92, .74))
        fa.litter(10.2, 8.2, 2.4, 1.6, h=-.07, n=26, mat=PINE)
    with part('front_wall'):
        for y, n in ((.10, 4), (.40, 3), (.70, 2)):                                             # tree trunks, barked, between stakes
            for i in range(n):
                z = 9.02 + (i - (n - 1) / 2) * .34
                tube([(8.0, y, z), (9.2, y + .01, z), (10.45, y, z)], .165, M.logs.tinted(.95, .86, .72), 9)
                for x in (7.99, 10.46):
                    lathe([(0, 0), (.155, 0), (.155, .008), (0, .008)], (x, y, z), M.oak.tinted(1.4, 1.12, .8), 9, rz=90 if x < 9 else -90)
        for x in (8.4, 10.05):
            for z in (8.22, 9.82):
                beam((x, -.08, z), (x, .95, z), .09, .09, OAK, sag=0)
        place('home_plank_stack', 9.35, -.08, 6.72, 'S', scale=1.05)
        f.barrel(S, at=(8.45, 6.5), plan=False, h=-.06)
        f.bench(S, (1, D), (2, 1), plan=False), f.crate(S, at=(6.9, D + .45), s=.62, turn=5, plan=False, h=-.06)
    greens((W + .28, 1.4), (W + .28, 4.9), (12.8, 9.9), (-.2, 10.2))
    sign(S, 'carpenter', 10.32, 6, .05)


def upstairs(S, g):
    fl = g.attic(walls=(('x', 7, 0, 5, 3, (1.0, .96, .84)), ('z', 4, 0, 7, 4, (1.08, .94, .76))), looks=(('z', 7.6, 13, (1.0, .96, .84)), ('x', 4.6, 10, (1.08, .94, .76))), tint=(1.04, .96, .82))
    with part('up_in_furniture'):
        bed(S, (1, 5), (2, 2), 2.02, 6.05, tint=(.95, .78, .42), by=(1.20, 1.05, 1.24), fl=fl, floor=1)
        for i, x, z, w, kw in (('home_nightstand', 3.20, 5.42, 'S', {}), ('home_wardrobe', 5.95, 5.42, 'S', dict(tint=(1.5, 1.42, 1.34), scale=.92)), ('home_washstand', 6.35, 7.6, 'W', dict(scale=.76))):
            own(S, i, x, z, w, h=fl, floor=1, **kw)
        f.chest(S, (4, 8), 'N', fl, 1, (.1, .2)), f.armchair(S, (2, 8), 'E', fl, 1, off=(-.2, .1), turn=25)
        bed(S, (9, 0), (1, 2), 9.62, 1.30, tint=(.55, .70, .95), by=(.90, .95, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 10.62, .62, h=fl, floor=1)
        own(S, 'home_desk', 11.95, 2.65, 'W', h=fl, floor=1, scale=1.05), f.stool(S, (10, 2), fl, 1, (.1, .1)), f.chest(S, (8, 4), 'E', fl, 1, (.0, .1))
        own(S, 'home_desk', 5.42, .82, h=fl, floor=1), f.chair(S, (5, 1), 'N', fl, 1, off=(-.1, .15)), linen(S, (3, 0), 3.62, .58, fl, 1)
        own(S, 'home_potted_tree', 6.35, 2.05, h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.3, 7.45, 2.8, 1.5, (.50, .60, .40), (.28, .24, .14)), (4.2, 2.6, 2.8, 1.3, (.76, .50, .32), (.30, .22, .13)), (9.9, 3.2, 2.2, 1.3, (.46, .56, .70), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((2, 7), (3, 2), (9, 3)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 3.20, fl + .6, 5.42, 26), c.candle(S, 10.62, fl + .6, .62, 26), c.candle(S, 5.7, fl + .80, .80, 28), place('books', 5.15, fl + .80, .80, 20)
        o.wall_lamp(S, 'z', F, 4.62, fl + 1.6, 26), o.wall_lamp(S, 'z', 4.72, 4.95, fl + 1.5, 30), o.wall_lamp(S, 'z', F, 11.6, fl + 1.6, 28), o.wall_lamp(S, 'x', F, 3.9, fl + 1.2, 24)
        c.picture('z', 4.74, 2.02, fl + 1.60, .72, .46, M.canvas.tinted(1.2, 1.05, .8))
        for x, z, power in ((3.4, 7.2, 110), (4.2, 2.8, 85), (10.2, 2.8, 95)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 5, 6, 8), floor=1), S.room('bedroom', (8, 1, 11, 4), floor=1)


def make(plan, preview):
    S = Set('timber_yard', W, D, 2, seed=67, storey=2.6, height=7.6, types=['carpenter', 'workshop'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [3.58, 1.9, 4.3], [5.6, .8, 4.6]
    g = House(S, W, D, north=10.5, ZB=6, wing=(0, 8), roof='shingle', tint=(1.12, .92, .72), wall='log', gable='boards', pitch=1.16, back=4.75, door=(11.5, 'main'), shutter=(.80, .56, .30))
    g.wall('x', 7, 0, 5, 3, tint=(1.06, .98, .82))
    g.stair()
    S.room('shop_floor', (8, 1, 11, 4), public=True), S.room('storeroom', (4, 1, 6, 2)), S.room('workshop', [[x, z] for z in range(1, 9) for x in range(1, 7) if not (x > 3 and z < 3)])
    g.floor('planks', F, F, 7.46, D - F, (.80, .62, .46)), g.floor('planks', 7.72, F, W - F, 5.72, (.88, .70, .52))
    g.inside(tint=(1.06, .98, .82))
    workshop(S, g), shop(S, g)
    g.light((3.6, 7.2, 150), (3.6, 2.4, 110), (10.2, 3.0, 150))
    g.front(windows=(('z', D, 2.2, 1.5, 1.0, .0), ('z', D, 5.6, 1.5, 1.0, .0), ('x', 8, 8.2, 1.1, .9, .1), ('x', W, 3.0, 1.1, .8, .2), ('z', 6, 9.35, 1.5, .9, .1)), door_wood=(.95, .70, .46))
    yard(S, g)
    g.roofs(dormers=((10.6, 'main', 4.9),), chimneys=((6.9, 1.5, 7.75, 2.4),), win=(1.4, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
