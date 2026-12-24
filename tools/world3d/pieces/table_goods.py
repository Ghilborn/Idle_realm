"""Loose things for tables, bars, shelves and floors (stages/stage_1.md, S1-14; GUIDE.md 5.3).

  blender -b --python tools/world3d/pieces/table_goods.py -- [--sheet]

Writes build/world3d/pieces/table_goods.blend with one collection piece_<id> each, and data/world3d/pieces/table_goods.json.
Then: blender -b build/world3d/pieces/table_goods.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces
Every piece stands on height 0 round the origin, front to the south, at most 400 triangles
(the owner's chicken 930 and pig 700, as MODELS.md has them: there are only a few of each in a room).
"""
import bpy, json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit import core
from setkit.core import BUILD, M, PARTS, R, add, build, glow, part
from setkit.build import beam, box, flat, lathe, obox, rock, tube
from setkit.models import place
from setkit import clutter as c

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
MODELS = ('mug_empty', 'mug_full', 'plate', 'plate_pork', 'plate_chicken', 'platter_pig', 'bottle_wicker')  # the owner's
WOOD, DARK, IRON = M.table.tinted(1.0, .85, .68), M.oak.tinted(.7, .6, .5), M.iron.tinted(.5, .47, .44)


def ring(r, h, tubes, mat, seg=14, wob=0.0):
    tube([(math.cos(i * math.tau / seg) * r, h + math.sin(i * 1.7) * wob, math.sin(i * math.tau / seg) * r) for i in range(seg + 1)], tubes, mat, 5)


def bowl():
    lathe([(.055, 0), (.10, .035), (.125, .075), (.112, .075), (.09, .045), (.001, .03)], (0, 0, 0), WOOD, 14)


def bowl_stew():
    bowl()
    lathe([(.108, .062), (.001, .066)], (0, 0, 0), M.clay.tinted(.95, .55, .25), 12)
    for i in range(5):
        rock((math.cos(i * 1.3) * .055, .068, math.sin(i * 1.3) * .05), .035, M.clay.tinted(*((1.1, .45, .2), (.9, .8, .45), (.45, .6, .25))[i % 3]))
    beam((.03, .07, .02), (.17, .13, -.06), .014, .010, WOOD, sag=0)


def bread():
    lathe([(.001, 0), (.10, .012), (.128, .045), (.105, .085), (.045, .105), (.001, .108)], (0, 0, 0), M.clay.tinted(1.15, .78, .42), 12, squash=.78)
    for k in (-.045, .0, .045):
        beam((k - .02, .098, -.045), (k + .02, .098, .045), .016, .012, M.wax.tinted(1.0, .85, .6), sag=0)


def cheese():
    pts = [(math.cos(a) * .13, math.sin(a) * .13) for a in (math.radians(20 + 40 * i) for i in range(8))]
    top, low = [(0, .085, 0)] + [(x, .085, z) for x, z in pts], [(0, 0, 0)] + [(x, 0, z) for x, z in pts]
    rind, soft = M.wax.tinted(1.0, .62, .18), M.wax.tinted(1.1, .86, .42)
    flat(top[::-1], rind)
    for a in range(len(top)):
        b = (a + 1) % len(top)
        flat([top[a], top[b], low[b], low[a]], soft if a in (0, len(top) - 1) else rind)
    lathe([(.155, -.012), (.155, .0)], (0, .012, 0), WOOD, 12)


def candle_stub():
    lathe([(.07, 0), (.082, .012), (.055, .016)], (0, 0, 0), M.brass, 10)
    lathe([(.026, .012), (.030, .05), (.024, .085), (.010, .09)], (0, 0, 0), M.wax, 7)
    for a in (.4, 2.2, 4.4):
        lathe([(.012, .012), (.008, .05)], (math.cos(a) * .028, 0, math.sin(a) * .028), M.wax, 5)
    c.flame(0, .088, 0, .75)


def candles_brass():
    lathe([(.08, 0), (.06, .02), (.014, .035), (.018, .12), (.012, .20)], (0, 0, 0), M.brass, 10)
    tube([(-.11, .19, 0), (-.08, .15, 0), (0, .135, 0), (.08, .15, 0), (.11, .19, 0)], .010, M.brass, 5)
    for x, h in ((-.11, .19), (0, .20), (.11, .19)):
        lathe([(.026, 0), (.020, .010)], (x, h, 0), M.brass, 7)
        lathe([(.015, .008), (.014, .09)], (x, h, 0), M.wax, 6)
        c.flame(x, h + .088, 0, .65)


def jug():
    lathe([(.055, 0), (.095, .05), (.10, .12), (.062, .19), (.052, .22), (.066, .25), (.05, .25), (.04, .20)], (0, 0, 0), M.clay.tinted(.95, .72, .5), 12)
    tube([(.06, .23, 0), (.125, .22, 0), (.145, .16, 0), (.095, .09, 0)], .012, M.clay.tinted(.85, .62, .42), 5)


def goblet():
    lathe([(.045, 0), (.04, .008), (.010, .02), (.010, .07), (.035, .09), (.045, .15), (.038, .15), (.028, .10), (.001, .095)], (0, 0, 0), M.brass, 10)


def wine():
    lathe([(.042, 0), (.044, .15), (.020, .205), (.018, .29)], (0, 0, 0), M.glass.tinted(.30, .62, .36), 10)
    lathe([(.015, .285), (.014, .31)], (0, 0, 0), WOOD, 6)
    lathe([(.0455, .05), (.0455, .11)], (0, 0, 0), M.canvas.tinted(1.0, .9, .7), 10, cap=False)


def books():
    h = 0
    for (w, d, t, turn), col in zip(((.24, .17, .045, 8), (.21, .16, .035, -14), (.17, .13, .04, 22)), ((.65, .20, .14), (.22, .40, .28), (.30, .32, .55))):
        obox((0, h + t / 2, 0), (w, t, d), M.leather.tinted(*col), turn)
        a = math.radians(turn)
        obox((math.sin(a) * .006, h + t / 2, math.cos(a) * .006), (w - .02, t * .72, d), M.canvas.tinted(1.1, 1.0, .8), turn)
        h += t


def dice():
    for x, z, a, col in ((-.03, .01, 20, (1.1, 1.0, .85)), (.035, -.02, 55, (1.1, 1.0, .85)), (.01, .05, 80, (.75, .15, .10))):
        obox((x, .014, z), (.028, .028, .028), M.wax.tinted(*col), a)
    lathe([(.040, 0), (.034, .075), (.028, .075), (.034, .01)], (-.09, 0, -.05), M.leather.tinted(.7, .45, .3), 10)


def coins():
    for x, z, n in ((0, 0, 5), (.045, .02, 3), (-.02, .05, 2), (.07, -.04, 1), (-.06, -.02, 1), (.02, -.06, 1)):
        for i in range(n):
            lathe([(.017, 0), (.017, .006)], (x + R.uniform(-.003, .003), i * .0065, z + R.uniform(-.003, .003)), M.brass.tinted(1.2, 1.0, .5), 7)


def cards():
    for i, (x, z, a) in enumerate(((-.09, .03, -30), (-.05, .01, -12), (-.01, .0, 6), (.03, .015, 24), (.11, -.05, 70), (.02, -.10, 100))):
        obox((x, .003 + i * .002, z), (.055, .002, .085), M.canvas.tinted(1.15, 1.05, .9) if i % 3 else M.cloth.tinted(.75, .2, .15), a)
    obox((-.12, .012, -.08), (.055, .024, .085), M.cloth.tinted(.75, .2, .15), 12)


def basket(full=True):
    lathe([(.11, 0), (.145, .06), (.155, .12), (.14, .12), (.125, .05)], (0, 0, 0), M.straw.tinted(.85, .65, .42), 12)
    for h, r in ((.03, .13), (.075, .15), (.122, .152)):
        ring(r, h, .010, M.rope.tinted(.9, .7, .45), 12, .003)
    if full:
        for i in range(4):
            a = i * 1.6
            lathe([(.001, 0), (.052, .012), (.055, .05), (.001, .075)], (math.cos(a) * .065, .085, math.sin(a) * .065), M.clay.tinted(1.15, .78, .42), 7, i * 40, squash=.7)


def apples():
    lathe([(.07, 0), (.14, .03), (.155, .055), (.145, .055), (.12, .03), (.001, .02)], (0, 0, 0), M.clay.tinted(.9, .75, .6), 14)
    for i, (x, h, z) in enumerate(((-.06, .06, .02), (.055, .06, .045), (.02, .06, -.06), (0, .115, 0))):
        lathe([(.012, -.036), (.034, -.022), (.041, .004), (.030, .032), (.006, .028)], (x, h, z), M.wax.tinted(*((.95, .16, .08), (.62, .75, .18), (.95, .30, .10), (.85, .12, .07))[i]), 8)


def sack():
    lathe([(.16, 0), (.215, .10), (.20, .26), (.11, .38), (.05, .42), (.085, .48), (.07, .49)], (0, 0, 0), M.canvas.tinted(.85, .70, .50), 12, squash=.85)
    ring(.058, .425, .014, M.rope, 8)


def keg():
    lathe([(.10, 0), (.13, .08), (.135, .15), (.13, .22), (.10, .30), (.085, .30), (.085, .285), (.001, .285)], (0, 0, 0), WOOD, 12)
    for h, r in ((.05, .121), (.25, .121)):
        lathe([(r + .004, h - .014), (r + .004, h + .014)], (0, 0, 0), IRON, 12, cap=False)
    tube([(0, .06, .125), (0, .06, .19)], .014, DARK, 5)


def lute():
    # lies on its back, the neck to the east
    lathe([(.001, -.10), (.10, -.06), (.135, .02), (.11, .10), (.03, .17), (.018, .19)], (-.06, .055, 0), WOOD, 12, 0, 0, -90, squash=.42)
    flat([(-.12, .114, .10), (.02, .114, .11), (.10, .110, .02), (.10, .110, -.02), (.02, .114, -.11), (-.12, .114, -.10)], M.table.tinted(1.4, 1.15, .8))
    lathe([(.028, 0), (.028, .003)], (-.02, .115, 0), DARK, 9)
    beam((.09, .10, 0), (.38, .11, 0), .034, .026, DARK, sag=0)
    obox((.42, .10, 0), (.09, .02, .05), DARK, 0, 0, 25)
    for s in (-1, 1):
        for i in range(2):
            beam((.40 + i * .035, .10, s * .02), (.40 + i * .035, .10, s * .055), .010, .010, WOOD, sag=0)
        beam((-.10, .118, s * .008), (.40, .128, s * .006), .003, .003, M.wax, sag=0)


def cloak():
    c.coat(0, 0, 0, (.35, .42, .30), 'z')
    beam((0, .02, -.02), (0, .05, .09), .03, .03, DARK, sag=0)


def flowers():
    lathe([(.04, 0), (.062, .04), (.055, .10), (.035, .125), (.045, .14)], (0, 0, 0), M.clay.tinted(.55, .68, .85), 10)
    for i in range(9):
        a, r = i * 2.4, .035 + (i % 3) * .035
        x, z, h = math.cos(a) * r, math.sin(a) * r, .24 + (i % 4) * .03
        tube([(x * .2, .13, z * .2), (x, h, z)], .004, M.leaves.tinted(.8, 1.0, .5), 3)
        lathe([(.004, -.012), (.026, .0), (.020, .014), (.001, .016)], (x, h, z), M.wax.tinted(*((1.1, .92, .3), (.95, .25, .22), (1.1, 1.05, 1.0))[i % 3]), 6)
    for i in range(4):
        a = i * 1.6 + .5
        flat([(0, .13, 0), (math.cos(a - .3) * .07, .20, math.sin(a - .3) * .07), (math.cos(a) * .12, .19, math.sin(a) * .12), (math.cos(a + .3) * .07, .18, math.sin(a + .3) * .07)][::-1], M.leaves.tinted(.8, 1.0, .5))


def cat():
    # asleep, rolled up
    fur, pale = M.dirt.tinted(1.35, .72, .32), M.dirt.tinted(1.7, 1.25, .8)
    pts = [(math.cos(a) * .125, .07, math.sin(a) * .11) for a in (math.radians(20 + k * 32) for k in range(8))]
    tube(pts, (.045, .075, .085, .09, .09, .085, .075, .05), fur, 8)
    tube([(math.cos(a) * .165, .035, math.sin(a) * .155) for a in (math.radians(-110 + k * 30) for k in range(6))], (.030, .030, .028, .026, .022, .010), fur, 6)
    x, z = .10, .115
    tube([(x - .06, .10, z - .02), (x - .02, .115, z), (x + .04, .105, z + .015), (x + .075, .09, z + .02)], (.035, .056, .050, .022), fur, 8)
    for s in (-1, 1):
        lathe([(.024, 0), (.002, .045)], (x - .01, .15, z + s * .032), pale, 4)


def map_():
    n = 5
    v = [((i / (n - 1) - .5) * .46, .006 + (.05 * abs(i / (n - 1) - .5) ** 3 * 8), (j - .5) * .32) for j in range(2) for i in range(n)]
    add(v, [[i, n + i, n + i + 1, i + 1] for i in range(n - 1)], [(v[q][0], v[q][2]) for i in range(n - 1) for q in (i, n + i, n + i + 1, i + 1)], M.canvas.tinted(1.05, .88, .6).pick())
    for x in (-.24, .24):
        tube([(x, .052, -.16), (x, .052, .16)], .016, M.canvas.tinted(.95, .8, .55), 6)
    line = M.leather.tinted(.45, .28, .18)
    p = [(-.15, -.06), (-.08, -.02), (-.02, -.07), (.05, .0), (.04, .06), (.12, .08)]
    for a, b in zip(p, p[1:]):
        beam((a[0], .014, a[1]), (b[0], .014, b[1]), .008, .003, line, sag=0)
    obox((.12, .017, .08), (.03, .003, .008), M.cloth.tinted(.8, .15, .1), 45)
    obox((.12, .017, .08), (.03, .003, .008), M.cloth.tinted(.8, .15, .1), -45)


def rag():
    n = 4
    v = [((i / n - .5) * .22, .008 + .018 * math.sin(i * 2.1 + j * 1.4) ** 2, (j / n - .5) * .18) for j in range(n + 1) for i in range(n + 1)]
    f = [[j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1] for j in range(n) for i in range(n)]
    add(v, f, [(v[q][0], v[q][2]) for g in f for q in g], M.cloth.tinted(.9, .85, .75).pick(), True)


MADE = {'bowl': bowl, 'bowl_stew': bowl_stew, 'bread': bread, 'cheese': cheese, 'candle_stub': candle_stub, 'candles_brass': candles_brass, 'jug': jug,
        'goblet': goblet, 'wine': wine, 'books': books, 'dice': dice, 'coins': coins, 'cards': cards, 'basket': basket, 'apples': apples, 'sack': sack,
        'keg': keg, 'lute': lute, 'cloak': cloak, 'flowers': flowers, 'cat': cat, 'map': map_, 'rag': rag}
GLOWS = ('candle_stub', 'candles_brass')


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    about = {}
    for i, make in MADE.items():
        R.seed(i)
        with part('in_' + i):
            make()
    for i in MODELS:
        with part('in_' + i):
            place(i, 0, 0, 0)
    for name, p in list(PARTS.items()):
        o = build(p)
        if o is None:
            continue
        i = name[3:-2] if name.endswith('_m') and name[3:-2] in MODELS else name[3:]
        o.users_collection[0].name = 'piece_' + i
        size = [max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box) for k in (0, 2, 1)]
        about[i] = {'size': [round(s, 2) for s in size], 'array': 'models_in' if i in MODELS else 'library'}
        if i in GLOWS:
            about[i]['fire'] = 'B'
    os.makedirs(os.path.join(REPO, 'data', 'world3d', 'pieces'), exist_ok=True)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'table_goods.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in about.items()) + '\n}\n')
    out = os.path.join(BUILD, 'pieces', 'table_goods.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('PIECES OK', len(about), flush=True)


main()
