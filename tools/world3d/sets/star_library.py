"""The mages' guild: pale stone under violet slates, pointed windows that glow blue, a brass star finder on the lawn. The library fills the middle and the west, a circle of runes in its floor; the laboratory is a room of its own. Upstairs the scriptorium, the archmage's bedroom and a study.

The owner about the refused one: too many repeating assets; a room of its own for the bedroom.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5
  0   S S . b b . j . t . # j e e . c #     library: b books  j jars  t telescope   the laboratory: e enchanter's table  c cauldron
  1   S . . . . . . . . . . . . . . . #
  2   S . . . . . . . . . . # . . . . #
  3   . . . . m m . . . . . . . . . s #     m map table   s flasks and scales
  4   o . . . . . . . . . . # . . . . #     o armchairs
  5   o . . . . . . . . . . # w w . . #     w scribe's desk
  6   # # # # . . . . . . # # # # # # #
  7         b . . r r r . #                 r the circle of runes
  8         g . . r r r . #                 g globe
  9         b . . r r r . #
 10         l . . . . . a #                 l lectern  a an armchair
 11         p . . . . . p #                 p palms
 12         # # # D # # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import linen, House, bed, greens, hung, sign, books  # noqa: E402
from setkit.bring import building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 16, 13
BR, QH = building('brew_gable'), building('quill_house')
STONE, OAK = M.fieldstone.tinted(1.62, 1.54, 1.46), M.oak.tinted(.60, .44, .42)
BLUE, VIOLET, GOLD = (.24, .32, .66), (.40, .28, .60), (.62, .50, .22)
RUNE = (.16, .42, 1.0)


def runes(x, z, r=1.35, h=.02):
    """Two rings of light in the floor with a star between them."""
    m = glow('B', level=.9, tint=RUNE)
    for q in (r, r * .74):
        pts = [(x + math.cos(math.tau * i / 28) * q, z + math.sin(math.tau * i / 28) * q) for i in range(29)]
        for a, b in zip(pts, pts[1:]):
            beam((a[0], h, a[1]), (b[0], h, b[1]), .045, .010, m, sag=0)
    star = [(x + math.cos(math.tau * i / 5 - math.pi / 2) * r * .74, z + math.sin(math.tau * i / 5 - math.pi / 2) * r * .74) for i in range(5)]
    for i in range(5):
        a, b = star[i], star[(i + 2) % 5]
        beam((a[0], h, a[1]), (b[0], h, b[1]), .035, .010, m, sag=0)
    for i in range(10):
        a = math.tau * (i + .5) / 10
        obox((x + math.cos(a) * r * .87, h, z + math.sin(a) * r * .87), (.10, .012, .05), m, -math.degrees(a) + 90 * (i % 2))


def telescope(x, h, z, turn=40, s=1.0):
    """A brass tube on three legs."""
    a = math.radians(turn)
    d = (math.cos(a), -math.sin(a))
    for i in range(3):
        b = a + math.tau * i / 3
        tube([(x, h + 1.0 * s, z), (x + math.cos(b) * .42 * s, h, z + math.sin(b) * .42 * s)], .025 * s, OAK, 5)
    p = lambda t: (x + d[0] * t * s, h + (1.12 + t * .55) * s, z + d[1] * t * s)
    for t0, t1, r in ((-.55, -.10, .055), (-.12, .35, .075), (.33, .80, .10)):
        tube([p(t0), p(t1)], r * s, M.brass.tinted(1.25, 1.0, .62), 9)
    tube([p(.78), p(.84)], .115 * s, M.brass.tinted(.8, .62, .4), 9)


def library(S, g):
    with part('in_furniture'):
        f.bookshelf(S, (3, 0), 'S', 0, 0, along=.36), books(S, (4, 0), 5.12), own(S, 'sn_shelf_jars', 6.45, .80, wear=OAK, tag='shelf'), S.piece('globe', (8, 0), (1, 1), 'S'), own(S, 'home_sideboard', 9.35, .72, 'S', scale=.85)
        own(S, 'home_map_table', 5.05, 3.35, 'S', tag='table', scale=1.0), f.chair(S, (5, 2), 'S', 0, 0, off=(-.1, .15)), f.stool(S, (6, 4), 0, 0, (-.4, .1))
        own(S, 'home_armchair', .85, 4.35, 'E', tint=(.72, .72, 1.2)), own(S, 'home_armchair', .85, 5.75, 'E', tint=(.95, .72, 1.1))
    with part('in_props'):
        telescope(8.45, 0, .95, 60)
        place('books', 4.6, 1.0, 3.3, 15), c.candle(S, 5.55, 1.0, 3.2, 28), QH.scroll(5.1, 1.0, 3.6, 10, open_=True), k.chandelier(S, 5.1, 2.6, 3.4, r=.62, power=110, chain=.4)
        c.rug(5.1, 3.4, 3.4, 2.4, tint=BLUE, edge=GOLD), S.piece('carpet', (3, 4), (3, 1))
        o.wall_lamp(S, 'z', F, 5.72, 2.05, 28), o.wall_lamp(S, 'z', F, 7.55, 2.05, 28), o.wall_lamp(S, 'x', F, 3.6, 2.05, 28), k.banner(F + .06, 2.35, 5.05, .8, 1.5, BLUE, 'E', sign=False)


def rune_hall(S, g):
    """The hall in the wing: the circle of runes, books, a globe."""
    with part('in_furniture'):
        f.bookshelf(S, (4, 7), 'E', 0, 0, along=.1), own(S, 'home_globe', 4.85, 8.85, scale=1.1), books(S, (4, 9), 9.78, 'E'), own(S, 'home_lectern', 4.95, 10.75, 'E', scale=1.05)
        own(S, 'home_potted_tree', 4.85, 11.75, scale=1.0), own(S, 'home_potted_tree', 11.1, 11.75, scale=1.0), own(S, 'home_armchair', 11.05, 9.65, 'W', tint=(.72, .72, 1.2))
    with part('in_props'):
        runes(8.25, 8.75, 1.45), S.piece('carpet', (7, 7), (3, 3))
        lamp('A', (8.25, 1.2, 8.75), 260, RUNE, .5), k.chandelier(S, 8.25, 2.6, 8.75, r=.62, power=110, chain=.4), o.wall_lamp(S, 'x', 4.30, 10.2, 2.05, 28)


def laboratory(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_jars', 11.75 + .55, .80, wear=OAK, tag='shelf'), own(S, 'st_enchanter', 14.05 - .15, .90, 'S', tag='enchanter_table'), own(S, 'st_scribe', 12.15, 4.75, 'E', scale=.92, tag='scribe_table')
        own(S, 'st_cauldron', 14.9, 3.05, 'W', scale=.95), f.stool(S, (13, 4), 0, 0, (0, .1)), f.crate(S, (14, 5), at=(15.1, 5.35), s=.55, turn=9)
    with part('in_props'):
        for i, x in enumerate((13.35, 13.6, 14.4)):
            BR.flask(x, .98, 1.15, i)
        lamp('A', (14.9, 1.5, 3.4), 80, (.45, 1.0, .6), .2, note=False), lamp('B', (13.9, 1.6, 1.5), 60, (.62, .50, 1.0), .2, note=False)
        o.wall_lamp(S, 'z', F, 15.2, 2.05, 28), o.wall_lamp(S, 'x', 11.72, 3.0, 2.0, 28), hung('home_herb_rail', 'E', 11.72, 4.9, .1)
        c.picture('z', F + .03, 13.9, 1.85, 1.0, .62, M.canvas.tinted(.55, .62, 1.05))


def star_finder(S):
    with part('front_wall'):
        lathe([(.62, -.1), (.62, .10), (.42, .16), (.36, .62), (.48, .72), (.48, .80), (0, .80)], (14.1, 0, 9.3), M.mortar.tinted(1.15, 1.10, 1.08), 10)   # the star finder: rings of brass on a stone foot
        gold = M.brass.tinted(1.4, 1.1, .66)
        for tilt, r in ((0, .62), (60, .56), (120, .50)):
            a = math.radians(tilt)
            tube([(14.1 + r * math.cos(q) * math.cos(a), 1.48 + r * math.sin(q), 9.3 + r * math.cos(q) * math.sin(a)) for q in (math.tau * i / 14 for i in range(15))], .032, gold, 5)
        lathe([(0, -.16), (.11, -.11), (.16, 0), (.11, .11), (0, .16)], (14.1, 1.48, 9.3), glow('B', level=.8, tint=RUNE), 9)
        tube([(13.4, .95, 9.6), (14.8, 2.0, 9.0)], .022, gold, 5)
        lamp('B', (14.1, 1.5, 9.5), 45, RUNE, .3, note=False)


def outside_(S, g):
    with part('base'):
        flags(12.05, 7.05, W - .05, D - 1.2, -.085, M.mortar.tinted(.92, .88, .90), (.82, .64))
    star_finder(S)
    with part('front_wall'):
        for u, z in ((5.6, D), (10.4, D)):
            k.lancet('z', D, u, 1.05, 1.45, .66, level=.7)
        for z in (8.6, 10.9):
            k.lancet('x', 12, z, 1.05, 1.45, .66, level=.7)
        k.lancet('z', 7, 14.0, 1.05, 1.35, .62, level=.7), k.lancet('x', W, 2.0, 1.05, 1.35, .62, level=.7), k.lancet('x', W, 4.8, 1.05, 1.35, .62, level=.7), k.lancet('z', 7, 2.0, 1.05, 1.35, .62, level=.7)
        for x in (g.DX - 1.15, g.DX + 1.15):
            c.lantern(S, x, 1.75, D + .30, 60, 1.2, hang=.35)
        f.bench(S, (12, 7), (1, 1), plan=False), o.tub(15.2, 7.7, -.08, 1.05)
    with part('up_front'):
        for x, high in ((g.DX - .74, 1.0), (g.DX, 1.4), (g.DX + .74, 1.0)):
            k.lancet('z', D + .04, x, g.H + .75, high, .50, level=.75)
        k.lancet('x', W + .02, 3.5, g.H + .75, 1.3, .60, level=.7)
    greens((W + .3, 1.8), (W + .3, 5.4), (3.6, 8.4), (12.6, 11.9))
    sign(S, 'mages_guild', 11.2, D, .15)


def archmage(S, fl, up=0):
    """The archmage's bedroom: cells 12-14, 1-5 (up=1: one row less)."""
    with part('up_in_furniture'):
        bed(S, (13, 0), (2, 2), 14.05, 1.32, tint=(.45, .52, 1.15), by=(1.14, 1.05, 1.30), fl=fl, floor=1), own(S, 'home_nightstand', 12.75, .64, h=fl, floor=1), own(S, 'home_wardrobe', 14.95, 3.35, 'W', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (14, 5 - up), 'W', fl, 1, (.1, .1 + up * .1)), own(S, 'home_washstand', 12.45, 5.6 - up * .7, 'E', h=fl, floor=1, scale=.76)
    with part('up_in_props'):
        c.rug(13.6, 3.6 - up * .3, 2.0, 1.3, fl + .015, (.30, .34, .58), GOLD), c.candle(S, 12.75, fl + .6, .64, 26), o.wall_lamp(S, 'z', F, 12.75, fl + 1.65, 28), lamp('B', (13.6, fl + 1.9, 3.2), 115, CANDLE, .8, note=False)


def scriptorium(S, fl):
    """The scriptorium in the gable: cells 5-10, 6-11."""
    with part('up_in_furniture'):
        own(S, 'home_map_table', 6.05, 6.75, 'S', h=fl, floor=1, scale=.85), f.bookshelf(S, (9, 6), 'S', fl, 1, along=.2), own(S, 'home_desk', 5.05, 9.0, 'E', h=fl, floor=1), f.chair(S, (5, 9), 'W', fl, 1, off=(.5, -.5)), f.round_table(S, (8, 9), chairs='EWN', out=.92, h=fl, floor=1)
    with part('up_in_props'):
        telescope(9.6, fl, 11.4, -50), S.piece('globe', (9, 11), (1, 1), 'S', floor=1), c.rug(8.4, 9.6, 2.7, 2.2, fl + .015, BLUE, GOLD)
        c.candle(S, 5.05, fl + .80, 9.35, 28), c.candle(S, 8.5, fl + .82, 9.5, 28), place('books', 8.85, fl + .82, 9.8, 60), QH.scroll(5.05, fl + .80, 8.75, 80, open_=True), QH.ink(5.0, fl + .80, 9.1), o.wall_lamp(S, 'z', 5.72, 7.45, fl + 1.5, 28), lamp('B', (7.6, fl + 1.9, 9.0), 125, CANDLE, .8, note=False)


def study(S, fl):
    """The study on the landing."""
    with part('up_in_furniture'):
        linen(S, (3, 0), 3.32, .58, fl, 1), own(S, 'home_desk', 5.8, .82, 'S', h=fl, floor=1, tag='desk'), f.stool(S, (5, 1), fl, 1, (.3, .1)), own(S, 'home_sideboard', 8.05, .72, 'S', h=fl, floor=1, tag='shelf'), f.settle(S, (0, 4), (1, 1), 'E', fl, 1, off=(.25, -.3)), own(S, 'home_globe', 9.75, .95, h=fl, floor=1), f.armchair(S, (3, 4), 'N', fl, 1, off=(.0, .3), turn=20)
    with part('up_in_props'):
        c.rug(7.6, 3.0, 3.2, 1.4, fl + .015, VIOLET, GOLD), c.candle(S, 6.2, fl + .80, .8, 28), place('books', 5.5, fl + .80, .8, 12)
        for i, x in enumerate((7.5, 7.75, 8.6)):
            BR.flask(x, fl + 1.24, .72, i + 1)
        o.wall_lamp(S, 'z', F, 6.55, fl + 1.65, 28), o.wall_lamp(S, 'x', F, 3.3, fl + 1.5, 26), lamp('B', (6.2, fl + 1.9, 2.8), 115, CANDLE, .8, note=False)


def upstairs(S, g):
    a, b = (.98, .94, 1.0), (.92, .96, 1.02)
    fl = g.attic(walls=(('x', 11, 0, 6, 3, a), ('z', 5, 4, 11, 8, b), ('x', 4, 0, 4, 3, a)), looks=(('z', 11.6, 16, a), ('w', 6, 13, b)), tint=(1.0, .95, .92))
    archmage(S, fl), scriptorium(S, fl), study(S, fl)
    S.room('scriptorium', (5, 6, 10, 11), floor=1), S.room('office', (5, 1, 10, 4), floor=1), S.room('bedroom', (12, 1, 14, 5), floor=1)


def make(plan, preview):
    S = Set('star_library', W, D, 2, seed=139, storey=2.6, height=9.0, types=['mages_guild'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [8.25, 1.6, 8.75], [7.8, .8, 5.6]
    g = House(S, W, D, north=7.5, ZB=7, wing=(4, 12), roof='slate', tint=(.86, .78, 1.12), wall='stone', stone=STONE, gable='stone', pitch=1.08, wpitch=1.12, back=4.75, door=(8.5, 'wing'), shutter=None)
    g.wall('x', 11, 0, 6, 3, look='stone', tint=(1.40, 1.34, 1.30))
    g.stair()
    S.room('laboratory', (12, 1, 14, 5)), S.room('library', (1, 1, 10, 11), public=True)
    g.floor('planks', F, F, 11.46, 6.72, (.72, .54, .46)), g.floor('flags', 4.30, 6.82, 12 - F, D - F, (1.05, 1.0, 1.02)), g.floor('flags', 11.72, F, W - F, 6.72, (.92, .88, .90))
    g.inside(tint=(.98, .92, .92), looks=(('x', 3.0, 7, 'panel', (.86, .72, .70)), ('w', 6, 13, 'panel', (.86, .72, .70)), ('z', 11.7, 16, 'stone', (1.40, 1.34, 1.30))))
    library(S, g), rune_hall(S, g), laboratory(S, g)
    g.light((2.4, 3.6, 90), (8.6, 3.4, 110), (6.0, 10.6, 90), (13.6, 3.2, 150))
    g.front(windows=(), door_wood=(.36, .34, .60), hood=False, door_w=1.3)
    outside_(S, g)
    g.roofs(chimneys=((12.0, .6, 13.0, 1.5),), win=None, side=None)
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
