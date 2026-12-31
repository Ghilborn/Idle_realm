"""The temple, one floor: a cross of pale stone under blue slates, pointed windows, a small bell in its own little tower. Altar on steps, six pews, a shrine of candles; the sacristy in the east arm, the priest's room in the west.

The owner about the refused one: one floor; too many repeating assets, rooms of their own.

      0 1 2 3 4 5 6 7 8 9 0 1 2
  0   b b n # b A A A b # j w #     b the priest's bed   A altar   b banners, candles   j shelf  w robes
  1   b b . # l . . . l # . . #     l tall lights
  2   . . . # . . . . . # . . #
  3   d . . . . . . . . . . c #     d desk   c chest   two doors into the nave
  4   s . . # r . . . . # . . #     r the lectern
  5   # # # # . . . . . # # # #
  7         h . . . . . #           h the shrine of candles
  8         . p p . p p #           p pews, a way between them
 10         g p p . p p #           g a saint in stone
 12         . p p . p p #
 14         f . . . . . #           f the font
 15         . . . . . o #           o offerings
 17         # # # D # # #
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, sign  # noqa: E402
from setkit.bring import own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 13, 18
STONE, PALE = M.fieldstone.tinted(1.72, 1.62, 1.44), M.mortar.tinted(1.12, 1.04, .92)
OAK, BLUE = M.oak.tinted(.72, .52, .40), (.26, .36, .62)


def nave(S, g):
    with part('in_floor'):
        k.dais(4.45, 8.55, F, 1.62, steps=2)
    with part('in_furniture'):
        place('home_altar', 6.5, .34, .98, 'S', scale=1.15), S.piece('altar', (5, 1), (3, 1), 'S')
        for x in (4.55, 8.42)[S.north is not None:]:
            own(S, 'floor_light', x, 1.45, h=.34, tag='candle_stand', scale=1.0)
        for i, z in enumerate((8.6, 10.5, 12.4)):
            for x in (4.85, 7.95):
                own(S, 'fine_bench', x, z, 'N', scale=(1.06, 1.0, 1.0), tag='pew', tint=(1.15, .95, .85))
        own(S, 'home_lectern', *((4.62, 2.62, 'E') if S.north is None else (8.38, 2.62, 'W')), scale=1.1), place('statue_scholar', 3.95, 0, 10.45, 'E', scale=.74), S.piece('statue', (3, 10), (1, 1), 'E')
        # the shrine: three steps of candles under a blue hanging
        for i in range(3):
            box(3.32, 0, 6.62 - .25 + .12 * i, 4.28 - i * .28, .30 + i * .24, 7.58 - .12 * i, OAK)
        S.piece('candle_stand', (3, 6), (1, 2), 'E')
        # the font
        lathe([(0, 0), (.34, 0), (.36, .08), (.18, .16), (.15, .52), (.38, .72), (.44, .92), (.36, .92), (.32, .80), (0, .76)], (4.35, 0, 14.35), PALE, 10)
        lathe([(0, 0), (.33, 0)], (4.35, .85, 14.35), M.glass.tinted(.5, .8, 1.0), 10)
        S.piece('font', (4, 14), (1, 1), 'E')
        own(S, 'home_sideboard', 9.1, 15.0, 'W', scale=.9, tag='table'), own(S, 'home_potted_tree', 8.75, 16.3, scale=1.0), own(S, 'home_potted_tree', 4.35, 16.3, scale=1.0)
    with part('in_props'):
        for i in range(3):
            for j in range(4 - i):
                c.candle(S, 4.14 - i * .28, .30 + i * .24, 6.62 + .16 * i + j * .22, 26 if j == 1 else 0, tall=.10 + .04 * (j % 2))
        c.picture('x', 3.32, 7.05, 1.95, .95, 1.35, M.cloth.tinted(*BLUE))
        for x in (4.55, 8.45)[S.north is not None:]:
            k.banner(x, 2.95, F + .06, .80, 1.9, BLUE, sign=False)
        for x in (6.1, 6.9):
            c.candle(S, x, 1.42, .95, 40, tall=.2)
        c.rug(6.42, 9.4, 1.05, 14.2, tint=(.24, .32, .56), edge=(.62, .50, .22))
        S.piece('carpet', (6, 3), (1, 13))
        for z in (5.6, 11.4):
            k.chandelier(S, 6.45, 2.95, z, r=.70, power=100, chain=.4)
        lamp('A', (6.5, 2.2, 1.9), 340, CANDLE, .3)
        for z in (8.75, 12.6, 15.4):
            o.wall_lamp(S, 'x', 3.30, z, 2.05, 28)


def sacristy(S, g):
    with part('in_furniture'):
        own(S, 'sn_shelf_cloth', 10.42, .80, wear=OAK, tag='shelf'), own(S, 'home_wardrobe', 11.85, .66, scale=.95), own(S, 'cr_chest', 12.05, 3.25, 'W', tag='chest'), own(S, 'home_washstand', 11.95, 2.25, 'W', scale=.78), f.crate(S, (11, 4), at=(11.95, 4.4), s=.55, turn=7)
    with part('in_props'):
        o.wall_lamp(S, 'x', 9.72, 2.0, 2.0, 28), c.rug(10.9, 2.9, 1.3, 1.6, tint=(.46, .30, .30), edge=(.34, .26, .14)), c.coat(9.78, 1.75, 4.45, (.85, .80, .66))


def priest(S, g):
    with part('in_furniture'):
        bed(S, (0, 0), (2, 2), 1.10, 1.32, tint=(.62, .72, 1.0), by=(.98, .95, 1.16)), own(S, 'home_nightstand', 2.32, .64), own(S, 'home_desk', .72, 3.55, 'E', scale=.95), f.stool(S, (1, 3), 0, 0, (-.05, .1)), f.chest(S, (1, 4), 'E', 0, 0, (-.35, .1))
    with part('in_props'):
        c.candle(S, 2.32, .60, .64, 26), c.candle(S, .72, .80, 3.85, 26), place('books', .72, .80, 3.35, 95), o.wall_lamp(S, 'x', F, 2.6, 1.95, 26)


def outside_(S, g):
    with part('front_wall'):
        for z in (7.7, 10.0, 12.3, 14.6):
            k.lancet('x', 10, z, 1.15, 1.75, .72, level=.8)
        for z in (8.85, 11.15, 13.45, 16.6):
            k.buttress('x', 10, z, 2.75, mat=STONE)
        k.lancet('x', W, 2.95, 1.2, 1.55, .66, level=.7), k.lancet('z', 6, 11.6, 1.2, 1.45, .62, level=.7), k.lancet('z', 6, 1.4, 1.2, 1.45, .62, level=.7)
        for x in (4.35, 8.65):
            k.lancet('z', D, x, 1.15, 1.6, .62, level=.7)
        m = g.DX                                                                    # the portal: pale jambs and a pointed arch
        for s in (-1, 1):
            for i in range(6):
                obox((m + s * .86, .18 + i * .38, D + .06), (.36 + .08 * (i % 2), .365, .36), PALE)
        k.arch('z', D + .14, m, 2.22, .72, mat=PALE, n=11, w=.32, d=.36)
        flat([(m - .7, 2.2, D + .03), (m + .7, 2.2, D + .03), (m + .5, 2.75, D + .03), (m, 3.05, D + .03), (m - .5, 2.75, D + .03)], M.beam)
        for x in (m - 1.55, m + 1.55):
            c.lantern(S, x, 1.65, D + .32, 70, 1.2, hang=.35)
    with part('up_front'):
        for x, high in ((m - .72, 1.0), (m, 1.45), (m + .72, 1.0)):
            k.lancet('z', D + .04, x, g.H + .55, high, .50, level=.8)
        k.lancet('x', W + .02, 3.0, g.H + .75, 1.35, .60, level=.6)
    with part('base'):
        flags(4.4, D + .1, 8.6, D + 2.6, -.055, M.mortar.tinted(1.0, .92, .80), (.80, .62))
        o.steps(m - 1.3, m + 1.3, D + .45, .05, 1, .55, PALE)
        for x, z in ((2.6, 7.0), (2.6, 10.2), (10.9, 8.3), (10.9, 11.8), (10.9, 15.2), (12.6, 7.0)):
            o.foliage(x, .16, z, .34, 26, M.leaves)
        for x in (4.0, 9.0):
            o.tub(x, D + .55, -.06, 1.1)
        f.bench(S, (11, 9), (1, 1), plan=False)
    sign(S, 'temple', 9.35, D, .25)


def bell(S, g):
    """A little open tower on the ridge, over the door's end of the nave."""
    x, z, y = g.RX, D - 1.6, g.WTOP
    with part('roof_0'):
        stone_block(x - .72, y - 1.15, z - .72, x + .72, y + .35, z + .72, STONE, (.36, .22), .04)
        for sx in (-1, 1):
            for sz in (-1, 1):
                beam((x + sx * .52, y + .35, z + sz * .52), (x + sx * .52, y + 1.55, z + sz * .52), .17, .17, OAK, sag=0)
        for a, b in (((-1, 1), (1, 1)), ((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1))):
            beam((x + a[0] * .62, y + 1.58, z + a[1] * .62), (x + b[0] * .62, y + 1.58, z + b[1] * .62), .16, .14, OAK, sag=0)
        beam((x - .5, y + 1.42, z), (x + .5, y + 1.42, z), .10, .10, OAK, sag=0)
        lathe([(0, 0), (.05, 0), (.13, -.06), (.17, -.30), (.27, -.46), (.24, -.46), (0, -.30)], (x, y + 1.36, z), M.brass.tinted(1.1, .9, .6), 10)
        top, e = (x, y + 2.95, z), .92
        c4 = [(x - e, y + 1.60, z + e), (x + e, y + 1.60, z + e), (x + e, y + 1.60, z - e), (x - e, y + 1.60, z - e)]
        for i in range(4):
            p, q = c4[i], c4[(i + 1) % 4]
            for j in range(5):                                                     # five courses of slates a side
                u, v = j / 5, (j + 1) / 5 + .03
                at = lambda c_, t, up=0: tuple(a + (b - a) * min(t, 1) for a, b in zip(c_, (top[0], top[1] + up, top[2])))
                flat([at(p, u, .0), at(q, u, .0), at(q, v), at(p, v)], g.sheet.tinted(*[w * R.uniform(.85, 1.1) for w in g.sheet.tint]))
        lathe([(0, 0), (.09, 0), (.05, .12), (.03, .5), (0, .55)], top, M.brass.tinted(1.4, 1.1, .6), 8)


def make(plan, preview):
    S = Set('light_temple', W, D, 1, seed=109, storey=3.1, height=10.2, types=['temple'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.skins = 9, False, {'plaster': {}}
    S.focal, S.view = [6.5, 2.2, 1.9], [6.3, .8, 8.0]
    g = House(S, W, D, north=4.5, ZB=6, wing=(3, 10), H=3.1, roof='slate', tint=(.80, .88, 1.04), wall='stone', stone=STONE, gable='stone', pitch=1.10, wpitch=1.12, door=(6.5, 'wing'), shutter=None)
    g.wall('x', 3, 0, 5, 3, look='stone', tint=(1.5, 1.42, 1.28)), g.wall('x', 9, 0, 5, 3, look='stone', tint=(1.5, 1.42, 1.28))
    S.room('bedroom', (1, 1, 2, 4)), S.room('sacristy', (10, 1, 11, 4)), S.room('nave', (4, 1, 8, 16), public=True)
    g.floor('planks', F, F, 3.46, 5.72, (.80, .62, .48)), g.floor('marble', 3.72, F, 9.46, 5.72, (.95, .88, .76)), g.floor('marble', 3.30, 5.82, 9.72, D - F, (.95, .88, .76)), g.floor('planks', 9.72, F, W - F, 5.72, (.80, .62, .48))
    g.inside(look='stone', tint=(1.5, 1.42, 1.28), looks=(('x', 0, 6, 'plaster', (1.0, .96, .88)), ('z', 0, 3.4, 'plaster', (1.0, .96, .88)), ('z', 9.7, 13, 'plaster', (1.0, .96, .88))), posts=False)
    nave(S, g), sacristy(S, g), priest(S, g)
    g.light((6.4, 4.2, 110), (6.4, 9.0, 120), (6.4, 13.6, 130), (11.0, 2.8, 110), (1.7, 3.0, 90))
    g.front(windows=(), door_wood=(.40, .34, .34), hood=False, door_w=1.4)
    outside_(S, g)
    g.roofs(win=None, side=None)
    bell(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
