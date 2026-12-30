"""The scribe: a white house with dark timbers and grey-blue slates, its long side to the street, two dormers. The writing room at the west, the library behind an inner wall.

The owner about the refused one: too many repeating assets, a room of its own for the bed.

      0 1 2 3 4 5 6 7 8 9
  0   S S q q p # b b g #     q the scribe's bench  p parcels    b books  g globe
  1   S . . . . # . . . #
  2   S . . . . # a . . #     a armchair by the lamp
  3   d . . . . # . . m #     d a copying desk   m the map table
  4   d . . . . . . . m #
  5   b . . . . # t . . #     b books, bound to be sold   t the great book on its stand
  6   . . C C . # . . . #     C counter
  7   . . . . . # c . . #     c chest of deeds
  8   # # # D # # # # # #
Upstairs: the scribe's bedroom at the west, the reading room under the other dormer, the landing.
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa  # noqa: E402
from setkit.again import House, bed, counter_l, greens, linen, sign, books  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 10, 9
OAK, INK = M.oak.tinted(.66, .48, .38), M.cloth.tinted(.24, .32, .46)


def scroll(x, h, z, turn=0, long=.34, r=.03, open_=False):
    a = math.radians(turn)
    u = (math.cos(a) * long / 2, -math.sin(a) * long / 2)
    if open_:
        n = (math.sin(a) * .22, math.cos(a) * .22)
        flat([(x - u[0] + n[0], h + .008, z - u[1] + n[1]), (x + u[0] + n[0], h + .008, z + u[1] + n[1]), (x + u[0] - n[0], h + .008, z + u[1] - n[1]), (x - u[0] - n[0], h + .008, z - u[1] - n[1])], M.canvas.tinted(1.45, 1.35, 1.1))
    else:
        tube([(x - u[0], h + r, z - u[1]), (x, h + r, z), (x + u[0], h + r, z + u[1])], r, M.canvas.tinted(1.4, 1.25, .98), 7)


def ink(x, h, z):
    lathe([(0, 0), (.04, 0), (.045, .05), (.02, .07), (0, .07)], (x, h, z), INK, 8), tube([(x, h + .05, z), (x + .05, h + .18, z - .02), (x + .12, h + .30, z - .03)], .008, M.canvas.tinted(1.6, 1.55, 1.4), 4)


PAPER = M.canvas.tinted(1.62, 1.50, 1.18)


def page(x, h, z, turn=0, a=.21, b=.29, written=True):
    """A sheet lying down, a few lines of writing on it."""
    t = math.radians(turn)
    p = lambda u, v, y=.004: (x + u * math.cos(t) - v * math.sin(t), h + y, z + u * math.sin(t) + v * math.cos(t))
    flat([p(-a / 2, b / 2), p(a / 2, b / 2), p(a / 2, -b / 2), p(-a / 2, -b / 2)], PAPER)
    if written:
        for i in range(4):
            v, e = -b * .32 + i * b * .19, a * (.38, .30, .38, .12)[i]
            flat([p(-a * .38, v + .008, .007), p(e, v + .008, .007), p(e, v - .008, .007), p(-a * .38, v - .008, .007)], INK)


def heap_of(x, h, z, n=5, turn=0):
    """A stack of sheets, none of them quite straight."""
    for i in range(3):
        obox((x, h + .012 * n * (i + .5) / 3, z), (.22, .012 * n / 3, .30), PAPER.tinted(*((1.0, .97, .92), (.93, .90, .84), (1.02, 1.0, .96))[i]), turn + R.uniform(-9, 9))
    page(x, h + .012 * n, z, turn + 6)


def bin_of(x, z, n=9, r=.19):
    """A tall basket of rolled parchments."""
    lathe([(r * .8, 0), (r, .05), (r * 1.06, .44), (r * .98, .47), (r * .9, .44), (r * .7, .10), (0, .10)], (x, 0, z), M.rope.tinted(.9, .72, .5), 10)
    for i in range(n):
        a, q = math.tau * i / n * 2.4, r * (.25, .55, .68)[i % 3]
        b = (x + q * math.cos(a), .10, z + q * math.sin(a))
        tube([b, (b[0] + .10 * math.cos(a), .66 + .07 * (i % 4), b[2] + .10 * math.sin(a))], .032, PAPER.tinted(*((1, 1, 1), (.88, .84, .74), (.95, .90, .80))[i % 3]), 7)


def pigeonholes(x, z0, z1, h0=.95, cols=5, rows=4):
    """A case of pigeonholes on the west wall, a roll or two in every hole."""
    w, q = (z1 - z0) / cols, .245
    for i in range(cols + 1):
        beam((x + .15, h0, z0 + i * w), (x + .15, h0 + rows * q, z0 + i * w), .30, .025, OAK, sag=0, up=(1, 0, 0))
    for i in range(rows + 1):
        beam((x + .15, h0 + i * q, z0 - .02), (x + .15, h0 + i * q, z1 + .02), .30, .028, OAK, sag=0)
    flat([(x + .01, h0, z1), (x + .01, h0, z0), (x + .01, h0 + rows * q, z0), (x + .01, h0 + rows * q, z1)], OAK.tinted(.5, .45, .42))
    for i in range(cols):
        for j in range(rows):
            for m in range((2, 3, 1, 2, 3, 2, 1)[(i * 3 + j * 5) % 7]):
                zz, y = z0 + (i + .5) * w + (-.055, .055, 0)[m], h0 + j * q + (.05, .05, .125)[m]
                tube([(x + .04, y, zz), (x + .33, y, zz)], .036, PAPER.tinted(*((1, 1, 1), (.85, .80, .70), (.95, .90, .82))[(i + j + m) % 3]), 6)


def writing(S, g):
    """The scribe's own corner lies along the west wall, where one sees it: bench, pigeonholes, pages hung up to dry."""
    with part('in_furniture'):
        own(S, 'st_scribe', .92, 3.95, 'E', scale=1.0), f.chair(S, (2, 3), 'W', 0, 0, off=(-.60, .40))
        own(S, 'home_desk', 4.55, .82, scale=1.0), f.stool(S, (4, 1), 0, 0, (-.05, .05)), own(S, 'home_parcels', 4.95, 2.55, 'W', scale=.9)
        own(S, 'sn_counter_2', 2.25, 6.55), S.floors[0]['furniture'][-1].update(staff=[2, 5])
        pigeonholes(F, 5.02, 6.35, .62, 5, 5), S.piece('shelf', (0, 5), (1, 1), 'E')
        own(S, 'fine_chest_shut', .85, 7.85, 'E', scale=.88)
        bin_of(.62, 2.78), bin_of(1.75, 5.28, 7, .16), bin_of(4.95, 3.55, 8), S.piece('basket', (0, 2), (1, 1), 'E'), S.piece('basket', (4, 3), (1, 1), 'W')
    with part('in_props'):
        for i in range(5):
            scroll(1.6 + i * .09, 1.02 + .055 * (i % 2), 6.55, 82 + 4 * i)
        scroll(2.65, 1.02, 6.58, 8, .4, open_=True), ink(3.0, 1.02, 6.5), heap_of(2.22, 1.02, 6.5, 6, 12)
        heap_of(4.3, .80, .80, 8, 80), scroll(4.75, .80, .85, 20, .34, open_=True), ink(4.95, .80, .72)
        tube([(F + .10, 2.18, 2.75), (F + .14, 2.08, 3.85), (F + .10, 2.18, 4.92)], .008, M.rope, 4)                              # a line with written pages, drying
        for i, z in enumerate((2.98, 3.34, 3.70, 4.06, 4.42, 4.74)):
            y, e = 2.15 - .06 * (1 - abs(z - 3.85)), .03 * (-1) ** i
            flat([(F + .13, y - .40, z + .13), (F + .13 + e, y - .40, z - .13), (F + .13, y, z - .13), (F + .13, y, z + .13)], PAPER.tinted(*((1, 1, 1), (.90, .86, .76))[i % 2]))
            for j in range(4):
                flat([(F + .145 + max(e, 0), y - .08 - j * .07, z + .09), (F + .145 + max(e, 0), y - .08 - j * .07, z - (.09, .05, .09, 0)[j]), (F + .145 + max(e, 0), y - .065 - j * .07, z - (.09, .05, .09, 0)[j]), (F + .145 + max(e, 0), y - .065 - j * .07, z + .09)], INK)
        for x, z, t in ((1.72, 3.05, 25), (2.15, 4.75, -40), (1.55, 4.72, 70), (2.62, 3.35, 10), (2.35, 5.42, 120)):                # pages fallen to the floor, one that would not do
            page(x, .024, z, t)
        for x, z in ((1.95, 4.35), (2.42, 2.75), (1.42, 2.6)):
            rock((x, .02, z), (.10, .09, .10), PAPER)
        heap_of(1.32, .0, 5.05, 14, 30), place('books', 1.25, 0, 2.95, 40), place('books', 1.27, .11, 2.94, 10)
        o.wall_lamp(S, 'x', F, 2.52, 1.95, 28), o.wall_lamp(S, 'x', F, 6.95, 1.95, 30), o.wall_lamp(S, 'z', F, 4.05, 2.05, 26)
        c.lantern(S, 3.0, 2.05, 4.2, 320, 1.2, group='A', hang=.55), c.rug(3.2, 4.15, 2.0, 1.7, tint=(.30, .38, .56), edge=(.28, .24, .22)), S.piece('carpet', (2, 3), (2, 2))


def library(S, g):
    with part('in_furniture'):
        f.bookshelf(S, (6, 0), 'S', 0, 0, along=.10), books(S, (7, 0), 7.99), own(S, 'home_globe', 8.95, .95, scale=1.05)
        own(S, 'home_armchair', 6.40, 2.55, 'E', scale=1.05), own(S, 'home_map_table', 8.35, 3.52, 'S', scale=.86), own(S, 'home_lectern', 6.35, 5.75, 'E', scale=1.05)
        own(S, 'home_jewel_case', 8.65, 6.90, 'S', scale=.85, tag='case'), f.chest(S, (6, 7), 'E', 0, 0, (-.1, .15))
    with part('in_props'):
        for i in range(4):
            scroll(7.8 + i * .16, .90, 3.72, 70 + 9 * i)
        bin_of(9.25, 2.55, 9), bin_of(9.3, 5.6, 7, .16), S.piece('basket', (9, 2), (1, 1), 'W'), heap_of(6.35, 0, 6.72, 16, 12), page(7.35, .024, 4.35, 35), page(8.05, .024, 4.75, -20), place('books', 9.2, 0, 4.6, 70), place('books', 9.22, .11, 4.62, 30)
        place('floor_light', 6.42, 0, 1.72, 0, scale=.95), lamp('B', (6.45, 1.75, 1.75), 60, CANDLE, .12, note=False)
        o.wall_lamp(S, 'x', 5.72, 3.55, 1.95, 28), o.wall_lamp(S, 'x', 5.72, 6.7, 1.95, 28), c.picture('x', 5.74, 5.85, 1.62, .62, .72, M.canvas.tinted(.9, 1.0, 1.05))
        c.rug(7.7, 5.55, 2.2, 1.2, tint=(.56, .28, .26), edge=(.30, .22, .15)), S.piece('carpet', (7, 5), (2, 1)), c.rug(7.6, 2.2, 1.7, 1.1, tint=(.34, .46, .40), edge=(.26, .24, .18))


def outside_(S, g):
    with part('front_wall'):
        o.tub(1.0, D + .42, -.06, 1.0), o.tub(9.0, D + .42, -.06, 1.0), f.bench(S, (6, D), (2, 1), plan=False)
    greens((W + .28, 1.4), (W + .28, 6.9), (-.2, 9.2))
    sign(S, 'scribe', 4.6, D, .15)


def upstairs(S, g):
    fl = g.attic(walls=(('z', 4, 0, 5, 3, (1.02, .98, .86)), ('x', 5, 0, 8, 3, (.90, .96, 1.0))), looks=(('z', 5.6, 10, (.90, .96, 1.0)), ('x', 4.6, 9, (1.02, .98, .86))), tint=(1.04, .98, .86), eaves=False)
    with part('up_in_furniture'):
        bed(S, (1, 5), (2, 2), 1.92, 6.05, tint=(.55, .68, 1.0), by=(1.14, 1.05, 1.24), fl=fl, floor=1)
        own(S, 'home_wardrobe', 4.45, 5.42, h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (3, 7), 'N', fl, 1, (.3, -.1)), f.chair(S, (4, 6), 'W', fl, 1, off=(.1, .2))
        linen(S, (3, 0), 3.02, .58, fl, 1), own(S, 'home_washstand', 4.45, .85, h=fl, floor=1, scale=.76), own(S, 'home_potted_tree', 4.5, 2.5, h=fl, floor=1, scale=.85)
        f.bookshelf(S, (6, 0), 'S', fl, 1, along=.2), own(S, 'home_desk', 8.35, .82, h=fl, floor=1), f.stool(S, (8, 1), fl, 1, (-.1, .1)), f.settle(S, (6, 5), (1, 2), 'E', fl, 1, off=(-.05, .0)), f.low_table(S, (7, 5), fl, 1, off=(.15, .35)), f.armchair(S, (8, 5), 'W', fl, 1, off=(.2, .4), turn=-12)
        own(S, 'fine_crates', 8.7, 3.2, 'W', h=fl, floor=1, scale=.72)
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((3.0, 6.75, 2.0, 1.1, (.36, .44, .64), (.24, .24, .28)), (2.9, 2.8, 2.2, 1.2, (.76, .56, .36), (.30, .22, .13)), (7.5, 5.8, 2.6, 1.8, (.58, .30, .28), (.30, .22, .15))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        for cell in ((2, 6), (2, 2), (7, 6)):
            S.piece('carpet', cell, (2, 1), floor=1)
        c.candle(S, 8.6, fl + .80, .80, 28), scroll(8.15, fl + .80, .85, 10, open_=True), ink(8.0, fl + .80, .65), c.candle(S, 7.65, fl + .45, 5.8, 24), place('books', 7.6, fl + .45, 6.15, 30, scale=.9)
        o.wall_lamp(S, 'z', F, 3.75, fl + 1.6, 26), o.wall_lamp(S, 'z', 4.72, 3.72, fl + 1.5, 28), o.wall_lamp(S, 'z', F, 7.55, fl + 1.6, 28), o.wall_lamp(S, 'x', 5.72, 2.2, fl + 1.6, 24)
        c.picture('z', 4.74, 1.92, fl + 1.60, .72, .46, M.canvas.tinted(.9, 1.0, 1.1))
        for x, z, power in ((2.9, 6.6, 90), (3.0, 2.8, 80), (7.6, 2.6, 85), (7.6, 5.9, 90)):
            lamp('B', (x, fl + 1.8, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 5, 4, 7), floor=1)


def make(plan, preview):
    S = Set('quill_house', W, D, 2, seed=89, storey=2.6, height=9.3, types=['scribe'], plan=plan, res=1536)
    S.info['since'], S.info['waits'] = 9, True
    S.focal, S.view = [3.0, 1.9, 4.2], [4.8, .8, 4.4]
    g = House(S, W, D, north=2.5, roof='slate', tint=(.86, .92, 1.0), wall='lime', lime=M.plaster.tinted(1.95, 2.05, 2.20), gable='framed', pitch=.72, upper=2.28, back=4.75, door=(3.5, 'main'), shutter=(.28, .38, .52))
    g.wall('x', 5, 0, 8, 4, look='panel', tint=(1.0, .98, .88))
    g.stair()
    S.room('scriptorium', (1, 1, 4, 7), public=True), S.room('library', (6, 1, 8, 7), public=True)
    g.floor('planks', F, F, 5.46, D - F, (.78, .58, .44)), g.floor('planks', 5.72, F, W - F, D - F, (.70, .52, .40))
    g.inside(tint=(1.02, .98, .86), looks=(('x', 3.0, 9, 'panel', (1.0, .98, .88)), ('z', 5.7, 10, 'panel', (1.0, .98, .88))))
    writing(S, g), library(S, g)
    g.light((2.6, 7.2, 95), (3.2, 2.2, 85), (7.6, 2.9, 110), (7.6, 6.4, 110))
    g.front(windows=(('z', D, 1.7, 1.4, 1.0, .1), ('z', D, 7.6, 1.5, 1.0, .1), ('x', W, 2.6, 1.1, .8, .2), ('x', W, 6.2, 1.1, .8, .2)), door_wood=(.36, .46, .60))
    outside_(S, g)
    g.roofs(chimneys=((8.3, .9, 9.2, 1.8),), side=(.8, .8), up_windows=(('z', D, 1.7, 1.2, 1.0), ('z', D, 4.6, 1.0, 1.0), ('z', D, 7.6, 1.3, 1.0), ('x', W, 2.6, 1.0, 1.0), ('x', W, 6.2, 1.0, 1.0)))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
