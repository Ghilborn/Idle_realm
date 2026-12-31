"""The brothel: a den where the law looks away. Rose plaster gone dark under plum slates, red lanterns at the door. A dancing stage behind red curtains, a long bar, card tables, a corner to smoke in;
behind its wall the gang's counting room. Three private rooms with doors upstairs. No dancers are shown.

The owner about the first two: "Doesn't feel like a brothel. Should be a shady, criminal establishment with exotic dancers (don't need to show dancers now). Gambling tables as well. Smoking
paraphernalia. Bar area."

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S . . k b b b b # w $ x #     S stair  b shelves of bottles, casks   the counting room: $ strongbox  x smuggled crates  w blades on the wall
  1   S . . . . . . . . # . . . #
  2   S . . . . B B B B # . t . #     B the bar, stools before it     t the desk with the takings
  3   s s . . . o o o o # . . . #     s the stage with red curtains, on the west wall where the street side sees it
  4   s s . . . . . . . . . . . #     the door to the counting room, a stool for the man who watches it
  5   s s . . G G . . o # x . x #     G gambling tables
  6   s . . . G G . . . # # # # #
  7   c . . . . . . . #               c couch, cushions on the floor, water pipes on a low table
  8   c l . . . G G . #
  9   c . . . . G G . #
 10   # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, greens, hung, linen, sign  # noqa: E402
from setkit.bring import building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 11
TR = building('trader_yard')
OAK, ROSE, GOLD = M.oak.tinted(.70, .46, .38), (.62, .18, .22), (.62, .48, .22)


def cushion(x, h, z, tint, turn=0):
    obox((x, h + .07, z), (.38, .13, .30), M.cloth.tinted(*tint), turn)


def couch(S, cell, size, x, z, way, tint=ROSE, fl=0.0, floor=0):
    """The catalogue's long bench under a red cover with cushions."""
    own(S, 'fine_bench', x, z, way, h=fl, floor=floor, scale=(1.12, 1.0, 1.05), tag='couch', tint=(.85, .62, .55))
    a = {'S': (1, 0), 'N': (1, 0), 'E': (0, 1), 'W': (0, 1)}[way]
    q = (1.30, .10, .46) if a[0] else (.46, .10, 1.30)
    obox((x, fl + .47, z), q, M.cloth.tinted(*tint))
    for s, t in ((-1, (.86, .62, .26)), (1, (.36, .42, .56))):
        cushion(x + a[0] * .42 * s, fl + .50, z + a[1] * .42 * s, t, 12 * s + (90 if a[1] else 0))


def water_pipe(x, h, z, tint=(1.0, .22, .24), s=1.0, turn=0):
    """A water pipe: a glass bowl, a brass stem with its dish of embers, a long hose with a mouthpiece."""
    lathe([(0, 0), (.10, 0), (.125, .05), (.12, .12), (.05, .20), (.035, .24)], (x, h, z), M.glass.tinted(*tint), 12)
    lathe([(.040, .22), (.045, .25), (.018, .28), (.018, .38), (.040, .41), (.018, .44), (.016, .56), (.070, .59), (.075, .61), (.030, .615), (.045, .66), (.050, .70), (0, .70)], (x, h, z), M.brass, 10)
    lathe([(0, 0), (.036, .004), (0, .02)], (x, h + .70, z), glow('A', level=.5), 6)
    a = math.radians(turn)
    at = lambda u, y, v: (x + s * (u * math.cos(a) - v * math.sin(a)), h + y, z + s * (u * math.sin(a) + v * math.cos(a)))
    hose = [at(.03, .27, 0), at(.16, .30, .03), at(.27, .12, .08), at(.30, .012, .18), at(.20, .012, .30), at(.04, .012, .30), at(-.06, .012, .22)]
    tube(hose, .013, M.cloth.tinted(.75, .18, .20), 5), tube([hose[-1], at(-.15, .02, .17)], .017, M.brass, 5)


def long_pipe(x, h, z, turn):
    """A long clay pipe laid down."""
    a = math.radians(turn)
    p = lambda u: (x + u * math.cos(a), h + .012, z + u * math.sin(a))
    tube([p(-.17), p(.13)], .008, M.oak.tinted(.6, .4, .3), 4), lathe([(0, 0), (.022, .004), (.026, .045), (.018, .047), (.016, .02)], (p(.14)[0], h, p(.14)[2]), M.clay.tinted(1.1, .9, .75), 7)


def pillow(x, z, tint, turn=0, s=1.0):
    """A cushion to sit on, on the floor."""
    obox((x, .085, z), (.56 * s, .17, .56 * s), M.cloth.tinted(*tint), turn, taper=.84), lathe([(0, 0), (.03, .004), (0, .014)], (x, .168, z), M.brass, 6)


def hall(S, g):
    with part('in_furniture'):
        own(S, 'home_stage', 1.42, 4.95, 'E', scale=1.32, tag='stage')
        own(S, 'sn_bar_4', 6.92, 2.42, 'S', tag='bar_counter', tint=(.72, .50, .48)), S.floors[0]['furniture'][-1].update(staff=[6, 1], use=[6, 3])
        for x in (5.35, 6.25, 7.15, 8.05):
            place('stool', x, 0, 3.22)
        S.piece('stool', (5, 3), (1, 1), 'N'), S.piece('stool', (7, 3), (1, 1), 'N')
        own(S, 'home_cask_rack', 7.95, .72, 'S', scale=.92, tag='barrel')
        f.round_table(S, (4, 5), kind='table_gambling', chairs='ENS', out=.92), f.round_table(S, (5, 8), kind='table_gambling', chairs='ENW', out=.92, off=(.25, .1))
        couch(S, None, None, .78, 8.35, 'E', tint=(.40, .12, .22)), f.low_table(S, (1, 8), off=(.28, -.15))
        own(S, 'home_potted_tree', .85, 9.85, scale=1.0)
        place('stool', 8.42, 0, 5.55), S.piece('stool', (8, 5), (1, 1), 'W')                 # the man at the back door sits here, his mace against the wall
    with part('in_props'):
        for x in (4.95, 6.05):
            place('shelf_bottles', x, 1.18, F + .24, 'S', scale=1.05)
        place('keg', 6.9, 1.40, F + .2, 0), place('mug_full', 5.6, 1.11, 2.42), place('mug_empty', 6.5, 1.11, 2.5), place('wine', 6.05, 1.11, 2.35), place('mug_full', 7.4, 1.11, 2.5), place('coins', 5.25, 1.11, 2.5)
        water_pipe(1.72, .47, 8.18, turn=20), long_pipe(1.98, .47, 8.55, 35), long_pipe(1.72, .47, 8.66, 8), water_pipe(2.75, 0, 9.15, (.25, .55, .85), 1.0, 200)
        for x, z, tint, t in ((2.55, 7.62, (.62, .16, .22), 15), (2.72, 8.42, (.80, .56, .20), -10), (1.62, 9.45, (.34, .22, .50), 25)):
            pillow(x, z, tint, t)
        lathe([(0, 0), (.09, 0), (.10, .03), (.08, .03), (.07, .012), (0, .012)], (1.45, .47, 8.52), M.brass, 9)                                    # the ash bowl
        place('mug_full', 4.2, .80, 5.85)
        for i, x in enumerate((2.6, 3.5, 5.6, 7.2)):                                         # red paper lanterns, low over the tables
            z = (8.6, 3.2, 6.9, 4.6)[i]
            lathe([(0, 0), (.09, .02), (.17, .14), (.17, .26), (.09, .38), (0, .40)], (x, 1.98, z), M.cloth.tinted(1.0, .20, .16), 9), tube([(x, 2.38, z), (x, 2.75, z)], .008, M.iron, 3)
            lamp('B', (x, 1.9, z), 75, (1.0, .26, .16), .16, note=False)
        lamp('A', (2.45, 2.15, 4.95), 260, (1.0, .44, .28), .3)
        for z in (3.95, 4.6, 5.3, 5.95):                                                      # the footlights
            c.candle(S, 2.70, .02, z, 14, tall=.12)
        c.rug(4.5, 5.5, 2.8, 2.4, tint=(.34, .10, .16), edge=GOLD), c.rug(5.75, 8.6, 2.6, 2.3, tint=(.24, .16, .30), edge=GOLD), c.rug(1.9, 8.5, 2.6, 2.4, tint=(.46, .14, .20), edge=GOLD), S.piece('carpet', (3, 7), (2, 1))
        for z in (7.35, 9.25):                                                                # red hangings round the smokers' corner
            for i in range(7):
                tube([(F + .10 + i * .115, .04, z + .03 * (-1) ** i), (F + .10 + i * .108, 1.2, z + .02 * (-1) ** i), (F + .10 + i * .105, 2.18, z)], .062, M.cloth.tinted(*((.52, .10, .14), (.42, .08, .12))[i % 2]), 6)
            tube([(F, 2.18, z), (F + .95, 2.18, z)], .022, M.brass, 6)
        hung('home_t2_blade_wall', 'S', F, 3.42, .05, .72)
        o.wall_lamp(S, 'x', F, 3.15, 1.9, 22), o.wall_lamp(S, 'x', F, 8.35, 2.0, 22), o.wall_lamp(S, 'z', F, 5.5, 2.12, 24), o.wall_lamp(S, 'z', F, 7.45, 2.05, 22), place('lute', 1.2, .45, 6.0, 30, rx=70)
        with_mace = [(8.80, .03, 5.98), (8.86, .92, 5.94)]
        tube(with_mace, .022, OAK, 5), lathe([(0, -.08), (.07, -.05), (.085, 0), (.07, .05), (0, .08)], with_mace[1], M.iron, 7)


def den(S, g):
    """The counting room: the takings on the desk, the strongbox, goods that never saw a customs house."""
    with part('in_furniture'):
        own(S, 'home_desk', 11.35, 2.55, 'S', scale=1.05, tint=(.75, .60, .55)), f.chair(S, (11, 1), 'S', 0, 0, off=(-.1, .2))
        own(S, 'cr_chest', 11.25, .80, 'S', tag='strongbox'), own(S, 'home_wine_rack', 12.2, .78, 'S', tag='shelf', scale=.85), own(S, 'home_t2_weapon_rack', 10.28, .68, 'S', tag='weapon_rack', scale=.85)
        own(S, 'fine_crates', 12.05, 5.35, 'N', scale=.95), f.barrel(S, (9, 5), at=(10.05, 5.55)), own(S, 'fine_chest_open', 12.1, 3.95, 'W', scale=.95)
        for i in range(2):                                                                    # bales sewn up in sackcloth
            obox((10.85 + .02 * i, .17 + .285 * i, 5.62), (.62, .28, .42), M.canvas.tinted(.86, .68, .46), 6 * i, taper=.94)
    with part('in_props'):
        for dx, dz, n in ((-.32, .02, 5), (-.22, .10, 8), (-.36, .13, 3), (.30, .04, 6)):          # towers of coins
            lathe([(0, 0), (.030, 0), (.030, .012 * n), (0, .012 * n)], (11.35 + dx, .82, 2.55 + dz), M.brass.tinted(1.5, 1.2, .62), 8)
        place('coins', 11.45, .82, 2.62), c.candle(S, 11.78, .82, 2.45, 30), place('books', 11.1, .82, 2.42, 12), place('coins', 12.0, .42, 3.95)
        o.wall_lamp(S, 'z', F, 11.6, 2.05, 28), o.wall_lamp(S, 'x', 9.72, 2.3, 2.0, 26)
        c.rug(11.2, 3.1, 2.0, 1.5, tint=(.30, .16, .16), edge=(.26, .20, .14))


def outside_(S, g):
    with part('base'):
        flags(8.05, 7.05, W - .05, D - .4, -.085, M.mortar.tinted(.82, .68, .60), (.72, .56))
    with part('front_wall'):
        for x in (2.35, 4.65):
            y = 1.72
            lathe([(0, 0), (.10, .02), (.19, .16), (.19, .30), (.10, .44), (0, .46)], (x, y, D + .42), M.cloth.tinted(1.2, .26, .20), 9), beam((x, y + .52, D), (x, y + .52, D + .48), .05, .05, M.iron, sag=0)
            lamp('B', (x, y + .1, D + .55), 55, (1.0, .30, .18), .16, note=False)
        TR.awning(5.3, 7.5, D + .05, D + 1.1, 2.42, 2.02, (.66, .18, .22), posts=False)
        for x in (8.6, 12.3):
            o.tub(x, 7.65, -.08, 1.05)
        f.bench(S, (10, 7), (2, 1), plan=False)
    greens((W + .28, 1.6), (W + .28, 5.4), (8.4, 10.3))
    sign(S, 'brothel', 7.35, D, .15)


def upstairs(S, g):
    a, b = (1.12, .80, .74), (.84, .88, 1.0)
    fl = g.attic(walls=(('x', 7, 0, 2, 2, b), ('x', 7, 2, 6, 4, a), ('z', 3, 7, 12, None, a), ('z', 5, 0, 7, 4, a)), looks=(('z', 7.6, 13, b), ('x', 5.6, 11, a)), tint=(1.04, .92, .80))

    def room(cell, x, z, tint):
        bed(S, cell, (2, 2), x, z, tint=tint, by=(1.18, 1.05, 1.24), fl=fl, floor=1)
    with part('up_in_furniture'):
        room((1, 6), 2.02, 7.05, (1.15, .40, .45)), own(S, 'home_nightstand', 3.12, 6.42, h=fl, floor=1), own(S, 'home_mirror', 6.35, 6.55, 'S', h=fl, floor=1), f.chest(S, (2, 9), 'N', fl, 1, (.2, -.1)), own(S, 'home_armchair', 5.4, 8.7, 'W', h=fl, floor=1, tint=(1.25, .75, .72)), own(S, 'home_folding_screen', .95, 8.75, 'E', h=fl, floor=1, plan=False)
        bed(S, (10, 1), (2, 1), 11.4, 1.22, 'W', tint=(.55, .62, 1.0), by=(1.0, 1.0, 1.2), fl=fl, floor=1), own(S, 'home_mirror', 8.65, .72, 'S', h=fl, floor=1, scale=.95), f.chest(S, (9, 0), 'S', fl, 1, (.15, .3))
        bed(S, (10, 5), (2, 1), 11.4, 5.05, 'W', tint=(.95, .72, .35), by=(1.0, 1.0, 1.2), fl=fl, floor=1), own(S, 'home_mirror', 10.35, 4.42, 'S', h=fl, floor=1, scale=.95), f.chest(S, (8, 5), 'E', fl, 1, (-.1, .2))
        linen(S, (3, 0), 3.32, .58, fl, 1), couch(S, None, None, 5.35, .85, 'S', fl=fl, floor=1), own(S, 'home_potted_tree', 6.6, 3.5, h=fl, floor=1, scale=.9), own(S, 'home_sideboard', .75, 4.0, 'E', h=fl, floor=1, scale=.85)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.6, 8.4, 2.6, 1.5, ROSE, GOLD), (4.4, 3.1, 3.2, 1.3, (.42, .24, .36), GOLD), (9.3, 2.5, 1.7, .8, (.30, .36, .56), GOLD), (9.6, 5.6, 1.2, .8, (.62, .44, .24), (.30, .22, .14))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 3.12, fl + .6, 6.42, 28), c.candle(S, .75, fl + 1.12, 4.0, 24), place('flowers', .75, fl + 1.12, 3.6), place('tapestry', 2.3, fl + .85, 5.76, 'S', (1.1, .85, .85), .85), place('portrait_woman', 9.2, fl + 1.15, 3.76, 'S')
        o.wall_lamp(S, 'z', F, 4.35, fl + 1.65, 28), o.wall_lamp(S, 'z', F, 10.35, fl + 1.65, 28), o.wall_lamp(S, 'z', 3.72, 11.45, fl + 1.5, 28), o.wall_lamp(S, 'z', 5.72, 2.75, fl + 1.5, 26)
        for x, z, power in ((3.6, 8.2, 115), (4.4, 2.9, 95), (9.8, 2.2, 80), (10.0, 5.2, 85)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('boudoir', (1, 6, 6, 9), floor=1), S.room('boudoir', (8, 1, 11, 2), floor=1), S.room('boudoir', (8, 4, 11, 5), floor=1)


def make(plan, preview):
    S = Set('dance_hall', W, D, 2, seed=113, storey=2.6, height=8.2, types=['brothel'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [2.45, 2.0, 4.95], [6.0, .8, 4.8]
    g = House(S, W, D, north=2.5, ZB=7, wing=(0, 8), roof='slate', tint=(1.10, .74, .86), wall='lime', lime=M.plaster.tinted(1.95, 1.12, 1.02), gable='framed', pitch=1.04, back=4.75, door=(3.5, 'wing'), shutter=(.52, .20, .24))
    g.wall('x', 9, 0, 6, 4, look='panel', tint=(.74, .46, .46))
    g.stair()
    S.room('counting_room', (10, 1, 11, 5)), S.room('parlour', (1, 1, 6, 9), public=True)
    g.floor('planks', F, F, 9.46, 6.72, (.62, .42, .35)), g.floor('planks', F, 6.82, 7.72, D - F, (.62, .42, .35)), g.floor('planks', 9.72, F, W - F, 6.72, (.58, .46, .38))
    g.inside(tint=(.56, .30, .40), looks=(('x', 3.0, 11, 'panel', (.74, .46, .46)), ('z', 9.7, 13, 'plaster', (.86, .74, .62))))
    hall(S, g), den(S, g)
    g.light((3.4, 2.6, 70), (3.4, 8.4, 75), (6.6, 6.6, 60), (11.2, 3.2, 100))
    g.front(windows=(('z', D, 1.35, 1.1, 1.0, .2), ('z', D, 6.2, 1.5, 1.0, .2), ('x', 8, 9.0, 1.0, .9, .2), ('z', 7, 10.4, 1.3, .9, .2), ('x', W, 2.2, 1.0, .8, .3), ('x', W, 4.9, 1.0, .8, .3)), door_wood=(.56, .22, .22))
    outside_(S, g)
    g.roofs(dormers=((10.6, 'main', 5.7),), chimneys=((7.95, .6, 8.95, 1.5),), win=(1.3, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
