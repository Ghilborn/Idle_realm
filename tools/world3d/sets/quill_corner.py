"""The scribe on a corner: the writing room in a wing at the west end, a long library beside it with a table for readers. After the approved scribe (quill_house.py).
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
from setkit import castle as k, farm as fa, steading as h  # noqa: E402
from setkit.again import Fort, House, bed, bunk_row, greens, hearth, hung, linen, sign, staff  # noqa: E402
from setkit.bring import bring, building, own  # noqa: E402
f, c, o = furniture, clutter, outside
F = .30
W, D = 14, 11
HX = building('quill_house', (("own(S, 'home_jewel_case', 8.65, 6.90, 'S', scale=.85, tag='case'), f.chest(S, (6, 7), 'E', 0, 0, (-.1, .15))", "None"), ("heap_of(6.35, 0, 6.72, 16, 12)", "None"), ("place('books', 9.2, 0, 4.6, 70), place('books', 9.22, .11, 4.62, 30)", "None"), ("o.wall_lamp(S, 'x', 5.72, 6.7, 1.95, 28), ", ""),
                              ("bin_of(9.25, 2.55, 9), bin_of(9.3, 5.6, 7, .16), S.piece('basket', (9, 2), (1, 1), 'W')", "None"), ("own(S, 'fine_chest_shut', .85, 7.85, 'E', scale=.88)", "own(S, 'fine_chest_shut', .85, 8.85, 'E', scale=.88)")))


def upstairs(S, g):
    a = (1.02, 1.0, .92)
    fl = g.attic(walls=(('x', 9, 0, 6, 3, a), ('z', 5, 0, 5, 3, a), ('x', 5, 5, 7, None, a)), looks=(('z', 9.6, 14, a), ('x', 6, 11, a)), tint=(1.06, 1.0, .90))
    with part('up_in_furniture'):
        bed(S, (0, 6), (2, 2), 1.35, 7.35, 'E', tint=(.55, .95, .88), by=(1.05, 1.0, 1.20), fl=fl, floor=1), own(S, 'home_nightstand', .85, 6.42, h=fl, floor=1), own(S, 'home_wardrobe', 4.75, 7.6, 'W', h=fl, floor=1, tint=(1.5, 1.42, 1.34), scale=.84), f.chest(S, (4, 9), 'W', fl, 1, (-.1, -.1)), own(S, 'home_desk', 1.6, 9.2, 'E', h=fl, floor=1, scale=.9), f.stool(S, (2, 9), fl, 1, (.2, -.1))
        bed(S, (11, 0), (1, 2), 11.62, 1.30, tint=(.62, .72, 1.0), by=(.90, .95, 1.16), fl=fl, floor=1), own(S, 'home_nightstand', 12.75, .62, h=fl, floor=1), f.armchair(S, (12, 3), 'W', fl, 1, off=(.0, .0), turn=-10), own(S, 'home_washstand', 10.35, .85, h=fl, floor=1, scale=.76), f.chest(S, (12, 5), 'W', fl, 1, (.1, .05))
        linen(S, (3, 0), 3.32, .58, fl, 1), f.bookshelf(S, (5, 0), 'S', fl, 1, along=.1), f.bookshelf(S, (7, 0), 'S', fl, 1, along=.1), f.settle(S, (0, 4), (1, 1), 'E', fl, 1, off=(.25, -.3)), own(S, 'home_potted_tree', 8.45, 4.6, h=fl, floor=1, scale=.9), f.settle(S, (6, 5), (2, 1), 'N', fl, 1, off=(.0, -.1))
    with part('up_in_props'):
        for x, z, w, d, tint, edge in ((2.9, 7.6, 1.6, 1.6, (.40, .56, .52), (.26, .28, .24)), (5.0, 3.0, 3.2, 1.3, (.76, .56, .36), (.30, .22, .13)), (11.4, 3.6, 1.8, 1.2, (.46, .52, .66), (.24, .24, .28))):
            c.rug(x, z, w, d, fl + .015, tint, edge)
        c.candle(S, 12.75, fl + .6, .62, 26), c.candle(S, .85, fl + .6, 6.42, 24), c.candle(S, 1.6, fl + .80, 9.5, 26)
        o.wall_lamp(S, 'z', F, 5.65, fl + 1.65, 28), o.wall_lamp(S, 'z', 5.72, 2.35, fl + 1.5, 28), o.wall_lamp(S, 'x', 9.72, 1.7, fl + 1.5, 26), o.wall_lamp(S, 'x', F, 3.4, fl + 1.5, 26)
        for x, z, power in ((2.8, 7.8, 100), (4.6, 2.8, 110), (11.6, 3.0, 95)):
            lamp('B', (x, fl + 1.9, z), power, CANDLE, .8, note=False)
    S.room('bedroom', (1, 6, 4, 9), floor=1), S.room('bedroom', (10, 1, 12, 5), floor=1)


def readers(S, g):
    with part('in_furniture'):
        f.bookshelf(S, (11, 0), 'S', 0, 0, along=.10), own(S, 'home_globe', 13.1, .95), own(S, 'home_jewel_case', 12.85, 3.2, 'W', scale=.85, tag='case')
        f.dining_table(S, (11, 4), 'S', 0, 0) if hasattr(f, 'dining_table') else own(S, 'home_wood_table', 11.7, 4.9, 'S', tag='table'), f.chair(S, (11, 5), 'N', 0, 0, off=(.1, .45))
        f.chest(S, (5, 9), 'N', 0, 0, (-.4, .0)), own(S, 'home_potted_tree', 4.9, 7.6, scale=.95)
    with part('in_props'):
        c.rug(3.0, 8.6, 1.7, 1.3, tint=(.30, .38, .56), edge=(.28, .24, .22)), o.wall_lamp(S, 'z', F, 10.65, 2.0, 28), o.wall_lamp(S, 'x', F, 8.0, 1.95, 28)
        c.candle(S, 11.45, .82, 4.85, 26), HX.scroll(11.95, .82, 4.95, 20, .34, open_=True), place('books', 11.7, .82, 4.7, 60)


def make(plan, preview):
    S = Set('quill_corner', W, D, 2, seed=547, storey=2.6, height=8.4, types=['scribe'], plan=plan, res=1536)
    S.info['since'], S.info['waits'], S.info['front_only'], S.skins = 9, False, True, {'plaster': {}}
    S.focal, S.view = [3.0, 1.9, 4.2], [6.4, .8, 4.6]
    g = House(S, W, D, north=2.5, ZB=7, wing=(0, 6), roof='slate', tint=(.70, .76, .92), wall='stone', stone=M.sandstone.tinted(1.36, 1.32, 1.24), gable='framed', lime=M.plaster.tinted(1.95, 2.05, 2.20), pitch=1.06, door=(3.5, 'wing'), shutter=(.28, .38, .52))
    g.wall('x', 6, 0, 7, 3, look='panel', tint=(1.0, .98, .88))
    g.stair()
    S.room('scriptorium', (1, 1, 4, 9), public=True), S.room('library', (7, 1, 12, 5), public=True)
    g.floor('planks', F, F, 6.46, 6.72, (.78, .58, .44)), g.floor('planks', F, 6.72, 5.72, D - F, (.78, .58, .44)), g.floor('planks', 6.72, F, W - F, 6.72, (.70, .52, .40))
    g.inside(tint=(1.02, .98, .86), looks=(('x', 3.0, 11, 'panel', (1.0, .98, .88)), ('z', 6.7, 14, 'panel', (1.0, .98, .88))))
    HX.writing(S, g)
    with k.moved(S, 1, 0):
        HX.library(S, g)
    readers(S, g)
    g.light((2.6, 8.4, 110), (3.6, 2.2, 90), (8.6, 3.2, 110), (11.8, 4.2, 110))
    g.front(windows=(('z', D, 1.6, 1.3, 1.0, .1), ('x', 6, 9.2, 1.0, .9, .1), ('z', 7, 8.2, 1.3, .9, .2), ('z', 7, 11.8, 1.3, .9, .2), ('x', W, 2.0, 1.0, .8, .2), ('x', W, 5.0, 1.0, .8, .2)), door_wood=(.36, .46, .60))
    with part('base'):
        flags(6.05, 7.05, W - .05, 10.4, -.085, M.mortar.tinted(.84, .80, .72), (.70, .56))
    with part('front_wall'):
        o.tub(7.0, 7.6, -.08, 1.0), o.tub(13.2, 7.6, -.08, 1.0), f.bench(S, (9, 7), (2, 1), plan=False), place('statue_scholar', 10.2, -.08, 9.3, 'S', scale=.86)
    greens((W + .28, 1.6), (W + .28, 5.4), (.4, 11.3), (13.4, 10.3))
    sign(S, 'scribe', 4.62, D, .15)
    g.roofs(dormers=((9.8, 'main', 5.7),), chimneys=((12.3, .6, 13.3, 1.5),), win=(1.2, 1.1))
    upstairs(S, g)
    if preview:
        g.preview()
    sun()
    return S


run(make)
