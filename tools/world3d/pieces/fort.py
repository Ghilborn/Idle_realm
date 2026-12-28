"""City and castle walls (stages/stage_3.md, S3-09) in the masonry of the castle houses: the same hewn blocks, joints, footing, ledge, corbels and
capped merlons (tools/world3d/kit/castle_house.py makes them), on a wall one cell thick with a flagged walk on top.

  bash tools/world3d/pieces/fort.sh [--only=rim,foot]      models, bakes, imports, and writes fw_numbers.res for scripts/world3d/wall_layer.gd

A cell of wall is put together from parts, by what lies round it (WallLayer.pieces): the faces that look south or east, what stands on each edge of
the walk (a crenellated parapet towards the outside, a low kerb towards the inside), its flags, great stones at corners. Every part is made twice:
the full one and "_lo" for older phones, where each stone is one facet without its worn edges. A stone that lies across the border of two cells
is made in two halves in the full ones; in the light ones the left cell has all of it ("_cut": where the wall ends there; "_lead": the halves that
a first cell lacks).
Axes: x along the wall, h up, z out of it; 0, 0, 0 is the middle of the cell on the ground."""
import bpy, hashlib, json, math, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'kit'), os.path.join(HERE, '..')]
import numpy as np
import adobe_house as AH
import castle_house as CH
from adobe_house import mix, moved, smooth, surface
from castle_house import DEEP, DRESSED, FACE, FOOT, GAP, MORTAR, MOSS, OVER, SILL_, SPAN, STONE, THICK, TOPS, mat, shade_of
from setkit import core
from setkit.core import BUILD, PARTS, build, part

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OPT = dict((a[2:].split('=') + [''])[:2] for a in sys.argv[sys.argv.index('--') + 1:] if a.startswith('--'))
hsh = CH.hsh
LONG = 8  # cells until the stones come again
CH.LONG = AH.LONG = LONG
WALK = 3.40  # how high the walk lies: the walls of the game's plan
BEDS = [CH.PL, .875, 1.275, 1.745, 2.005, 2.42, 2.70, 2.975, 3.33]  # up to the corbels, and one course more where a wall has none
CH.JOINTS = (*CH.JOINTS, BEDS, BEDS[:-1])
IN, OUT = 2, 3  # (their numbers in CH.JOINTS)
DOWN = -.50  # the footing goes on under the ground, which dips beside paths
LITE = [False]
MADE = {}


def piece(name, make):
    MADE['fw_' + name] = make


def block(x0, x1, y0, y1, z0, z1, key, tone=None, show='ftlr', e=.022, rough=.010, **more):
    """A squared stone; a light one has no worn edges and shows the joints beside it by standing further from its neighbour."""
    if LITE[0]:
        g = .006
        CH.block(x0 + g, x1 - g, y0 + g, y1 - (g if 't' not in show else 0), z0, z1, key, tone, show, 0, rough * .5, **{k: v for k, v in more.items() if k != 'gone'})
    else:
        CH.block(x0, x1, y0, y1, z0, z1, key, tone, show, e, rough, **more)


def plainly(make, sides='frlkt'):
    """What castle_house.py makes, with every squared stone as a light one."""
    if not LITE[0]:
        return make()
    keep = CH.block

    def lighter(x0, x1, y0, y1, z0, z1, key, tone=None, show='ftlr', e=0, rough=0, age=None, gone='', shift=None, wide=1.0):
        keep(x0, x1, y0 + .003 * (y0 > .1), y1 - .003, z0, z1, key, tone, ''.join(c for c in show if c in sides and c not in gone), 0, rough * .5, age, '', shift, wide)
    CH.block = lighter
    make()
    CH.block = keep


def age(var):
    return lambda x, h, c, joint: CH.weather(np.array(x + .5 + var), np.array(h), 0, np.asarray(c, float), joint)


def facet(s, left, right, lo, hi, key, tone, z, out, shut, old, along):
    """A hewn block as one facet, a little askew and dark along its foot, and the worn edge over it, which catches the light."""
    d = lambda k: hsh(*key, k)
    g, e = GAP + .005, .030
    a, b = g if shut[0] else -.060, g if shut[1] else -.010  # (its halves overlap; to the left by as much as the mortar behind it is seen past its end)
    P = [(left[0] + a, lo[0] + g + .006), (right[0] - b, lo[1] + g + .006), (right[1] - b, hi[1] - g - e), (left[1] + a, hi[0] - g - e)]
    if P[1][0] - P[0][0] < .03 or P[3][1] - P[0][1] < .03:
        return
    lean = ((d(11) - .5) * .07, (d(12) - .5) * .07)
    U = np.array((d(1), d(2))) * 7 + (along / SPAN, 0)
    rows = [((x, h, z + out), (-lean[0], .02 - lean[1] + .10 * (i > 1), 1.0), old(x, h, tone * (1.08 if i > 1 else .84), False), np.array((x, h)) / SPAN + U) for i, (x, h) in enumerate(P)]
    rows += [((x, h + e, z - DEEP * .75), (0, .85, .55), old(x, h + e, tone * .92, True), np.array((x, h + e)) / SPAN + U) for x, h in P[2:]]
    s.add(rows, [[0, 1, 2, 3], [3, 2, 4, 5]])


# ---- the faces of a wall ------------------------------------------------------------------------------------------------------------------
def courses(var, kind, which=''):
    """The blocks of one cell from the footing up. which: '_cut' and '_lead' of the light ones (above)."""
    s = CH.Skin()
    for a, b, lo, hi, key, shut in CH.laid(IN, var % LONG):
        if kind == OUT and lo[0] > BEDS[-2] - .05:  # (there the corbels are)
            continue
        tone, out = shade_of(*key), CH.proud(key)
        if not LITE[0]:
            CH.rock(s, a, b, lo, hi, key, tone, FACE, out, shut, age(var), var)
        elif which == 'lead':
            if not shut[0]:
                facet(s, a, b, lo, hi, key, tone, FACE, out, shut, age(var), var)
        elif not shut[0]:
            continue  # (the cell to the left has it)
        elif not shut[1] and which == '':
            _, b, lo2, hi2, _, _ = next(q for q in CH.laid(IN, (var + 1) % LONG) if q[4] == key and not q[5][0])
            facet(s, a, (b[0] + 1, b[1] + 1), (lo[0], lo2[1]), (hi[0], hi2[1]), key, tone, FACE, out, (True, True), age(var), var)
        else:
            facet(s, a, b, lo, hi, key, tone, FACE, out, shut, age(var), var)
    s.put(mat())
    if which != 'lead':
        CH.mortar([(-.5, .5, BEDS[0], BEDS[-1 if kind == IN else -2])], var, 1 if LITE[0] else 0)


def footing(var):
    """Two courses of great blocks, leaning back, the upper ones weathered to a slope."""
    v = var % LONG
    for r, (h0, h1) in enumerate(((DOWN, .235), (.235, .455))):
        z = FACE + FOOT - .012 * r
        q = .04 + .30 * (hsh(v, r, 401) - .5)
        a = [-.5] + [q] * (hsh(v, r, 402) < .7) + [.5]
        for i, (p, q) in enumerate(zip(a, a[1:])):
            at_l, at_r = p > -.5 or (var + r) % 2 == 0, q < .5 or (var + 1 + r) % 2 == 0
            key = (402 + r, round((v + (0 if p == -.5 and not at_l else 1 if q == .5 and not at_r else .5 + i * .1)) * 10) % (10 * LONG))
            block(p + (.010 if at_l else -.006 * LITE[0]), q - (.010 if at_r else -.006 * LITE[0]), h0, h1 - .014, FACE - .05, z, key,
                  show='f' + 't' * (r or not LITE[0]) + ('l' * at_l + 'r' * at_r) * (not LITE[0]), e=.030 if r == 0 else .038, rough=.012, shift=CH.batter, age=CH.wet(var), gone='' if r else 't')
    c = STONE * MORTAR
    if LITE[0]:
        P = np.array([(x, h, FACE + FOOT - .045 - .055 * max(h, 0) / .42) for h in (DOWN, .43) for x in (-.5, .5)])
        surface(P, [(0, 1, 3, 2)], P[:, :2] / SPAN, mat(), CH.weather(P[:, 0] + var, P[:, 1], 0, np.tile(c, (4, 1)), True), np.tile((0, 0, 1.0), (4, 1)))
    else:
        P = np.array([(x, h, FACE + FOOT - .045 - .055 * max(h, 0) / .42) for h in (DOWN, 0, .43) for x in (-.5, .5)])
        surface(P, [(0, 1, 3, 2), (2, 3, 5, 4)], P[:, :2] / SPAN, mat(), CH.weather(P[:, 0] + var, P[:, 1], 0, np.tile(c, (6, 1)), True), np.tile((0, 0, 1.0), (6, 1)))


# ---- the edges of the walk ----------------------------------------------------------------------------------------------------------------
def rim(var, back=False):
    """The parapet, one merlon to a cell: that of the houses, or its light copy. back: at the far edge, its inner face to the camera."""
    if not LITE[0]:
        return CH.rim(var, back)
    zf = -(FACE + OVER - THICK) if back else FACE + OVER
    z0 = zf - THICK
    v = var % LONG
    lo = -.02 if back else -.045
    s = CH.Skin()
    damp = lambda x, h, c, joint: mix(np.asarray(c, float), STONE * CH.DAMP * (.62, .66, .58), .44 * float(1 - smooth(-.02, .16, h)))
    key = (810 + back, (v + 1) % 4)
    facet(s, (-.5, -.5), (.5, .5), (lo, lo), (SILL_, SILL_), key, shade_of(*key), zf, .0, (True, True), damp, var)
    s.put(mat())
    P = np.array([(x, h, zf - DEEP) for h in (lo - .03, SILL_) for x in (-.5, .5)])
    surface(P, [(0, 1, 3, 2)], P[:, :2] / SPAN, mat(), np.tile(STONE * MORTAR, (4, 1)), np.tile((0, 0, 1.0), (4, 1)))
    if not back:
        z = FACE + .018
        P = np.array([(x, y, z) for y in (-.445, -.10) for x in (-.5, .5)])
        surface(P, [(0, 1, 3, 2)], P[:, :2] / SPAN + var, mat(shade=.3), DRESSED * np.array((.78, .78, .20, .20))[:, None], np.tile((0, 0, 1.0), (4, 1)))
        for x in (-.25, .25):  # corbels: a slope and an upright, and the side that is seen
            w, o = .105, .175
            for sg in (-1, 1):
                P = np.array([(x + sg * w, -.415, z), (x + sg * w, -.27, z + o), (x + sg * w, -.10, z + o), (x + sg * w, -.10, z)])
                surface(P, [(0, 1, 2, 3)], P[:, [2, 1]] / SPAN, mat(shade=.35), np.tile(DRESSED * .52, (4, 1)), np.tile((sg, 0, 0.0), (4, 1)))
            P = np.array([(x + sg * w, h, z + d) for h, d in ((-.415, .0), (-.27, o), (-.10, o)) for sg in (-1, 1)])
            surface(P, [(0, 1, 3, 2), (2, 3, 5, 4)], P[:, :2] / SPAN, mat(shade=.35), DRESSED * 1.16 * np.array((.74, .74, .98, .98, 1.12, 1.12))[:, None], np.array([(0, -.55, .83)] * 2 + [(0, -.1, 1)] * 4))
        block(-.5 - .006, .5 + .006, -.116, -.024, FACE - .02, FACE + OVER + .080, (831, 0), DRESSED * 1.10, 'ft', rough=0)
    m = .275
    key = (840, (v + 1) % 4)
    block(-.5 - .004, .5 + .004, SILL_ - .02, SILL_ + .045, z0 - .02, zf + .030, key, DRESSED * (.92 + .16 * hsh(*key, 3)), 'ft', rough=0)
    k = (850 + back, v % 4)
    y1 = SILL_ + .175
    for i, (a, b) in enumerate(((SILL_ - .01, y1 + .02), (y1 - .02, TOPS + .02))):  # (no joint: one would see through)
        CH.block(-m + .003 * i, m - .003 * i, a, b, z0, zf - .004 * i, (*k, i), shade_of(*k, i), 'flr', 0, .0)
    coping(-m - .035, m + .035, TOPS, z0 - .035, zf + .040, (*k, 3))


def coping(*a, **k):
    if not LITE[0]:
        return CH.coping(*a, **k)
    keep, CH.block = CH.block, lambda *b, **c: keep(*b[:9], 0, .0)
    CH.coping(*a, **k)
    CH.block = keep


def kerb(var, back=False):
    """The low edge of the walk towards the inside: long slabs that stand out a little. back: at the far edge."""
    v = var % LONG
    j = lambda i: .30 * (hsh(i % LONG, 861) - .5)
    z0, z1 = (-FACE - .05, -FACE + .20) if back else (FACE - .20, FACE + .055)
    full = not LITE[0]
    for a, b, n in ((-.5, j(v), v), (j(v), .5, v + 1)) if full else ((-.506, .506, v),):
        key = (862, n % LONG)
        block(a + .007 * (a > -.5), b - .007 * (b < .5), -.03 if back else -.09, .105 + .012 * (hsh(*key, 1) - .5), z0, z1, key, DRESSED * (.90 + .20 * hsh(*key, 2)),
              'ft' + ('k' * (not back) + 'l' * (a > -.5) + 'r' * (b < .5)) * full, .024, .0)


FLAGS = ([(-.5, .12, 0, .46), (.12, .5, 0, .58), (-.5, .12, .46, 1), (.12, .5, .58, 1)], [(-.5, -.08, 0, 1), (-.08, .5, 0, .52), (-.08, .5, .52, 1)], [(-.5, .16, 0, .60), (-.5, .16, .60, 1), (.16, .5, 0, 1)],
         [(-.5, .5, 0, .44), (-.5, -.04, .44, 1), (-.04, .5, .44, 1)])


def walk(k, a=-.62, b=.62):
    """The flags of one cell. a, b: from where to where, over the wall."""
    P = np.array([(-.5, -.030, a), (.5, -.030, a), (.5, -.030, b), (-.5, -.030, b)])
    surface(P, [(0, 1, 2, 3)], P[:, [0, 2]] / SPAN, mat(), np.tile(STONE * .36, (4, 1)), np.tile((0, 1.0, 0), (4, 1)))
    for i, (x0, x1, u0, u1) in enumerate(FLAGS[k % 4]):
        g = .013
        z0, z1 = a + (b - a) * u0, a + (b - a) * u1
        key = (870, k, i)
        tone = (shade_of(*key) * .35 + STONE * .74) * (1.02 + .12 * (hsh(*key, 4) - .5))
        lean = np.array(((hsh(*key, 5) - .5) * .06, 1, (hsh(*key, 6) - .5) * .06))
        P = np.array([(x0 + g, 0, z0 + g), (x1 - g, 0, z0 + g), (x1 - g, 0, z1 - g), (x0 + g, 0, z1 - g)])
        C = np.array([mix(tone, STONE * MOSS * .9, .35 * float(smooth(.20, .55, abs(z)))) for _, _, z in P])
        surface(P, [(0, 1, 2, 3)], P[:, [0, 2]] / SPAN + (hsh(*key, 1) * 5, hsh(*key, 2) * 5), mat(), C, np.tile(lean / np.linalg.norm(lean), (4, 1)))


# ---- corners --------------------------------------------------------------------------------------------------------------------------------
def quoins(kind, which):
    """The great stones round a corner, foot and all."""
    moved(lambda: (plainly(lambda: CH.corner(kind, which), 'fr'), plainly(CH.plinth_corner)), (.5, 0, .5))


def pier():
    """The post where two parapets meet at a corner, on three steps."""
    moved(lambda: plainly(CH.pier), (.5, 0, .5))


def post():
    """The same without its steps, where the parapets meet on the inner side of a bend."""
    r0, r1 = FACE + OVER - THICK - .06, FACE + OVER + .032
    def make():
        for i, (a, b) in enumerate(((-.03, .24), (.24, .52), (.52, .80))):
            k = (904, i)
            block(r0, r1, a + .004, b - .004, r0, r1, k, shade_of(*k) * .8 + DRESSED * .22, 'frlk', .030, .006)
        block(r0 + .02, r1 - .02, -.03, .79, r0 + .02, r1 - .02, (905, 0), STONE * MORTAR, 'fr', .0, .0)
        coping(r0 - .04, r1 + .045, .80, r0 - .04, r1 + .045, (906, 0), .13, .055, True)
    moved(make, (.5, 0, .5))


# ---- what hangs on it --------------------------------------------------------------------------------------------------------------------------
def loop():
    """An arrow loop: four dressed stones that leave a cross between them, a lintel, a sill."""
    f, z = FACE + .058, FACE - .10
    w, s, y0, y1, c0, c1 = .235, .030, 1.56, 2.34, 1.920, 1.975
    P = np.array([(x, y, FACE + .030) for y in (y0, y1) for x in (-w + .02, w - .02)])
    surface(P, [(0, 1, 3, 2)], P[:, :2], mat(), np.tile((.012, .012, .014), (4, 1)), np.tile((0, 0, 1.0), (4, 1)))
    for i, (a, b) in enumerate(((y0, c0), (c1, y1))):
        for sg in (-1, 1):
            x0, x1 = sorted((sg * s, sg * (w + .04 * hsh(i, sg, 911))))
            k = (912, i, sg + 1)
            block(x0, x1, a, b, z, f, k, DRESSED * (.92 + .18 * hsh(*k, 1)), 'flr' + 't' * (i == 0), .014, .0)
    for sg in (-1, 1):  # (the arms of the cross end here)
        x0, x1 = sorted((sg * .088, sg * w))
        block(x0, x1, c0 - .008, c1 + .008, z, f - .004, (913, sg + 1), DRESSED * .95, 'flr', .0, .0)
    block(-w - .06, w + .06, y1 + .002, y1 + .145, z, f + .022, (914, 0), DRESSED * 1.04, 'ftlr', .020, .0)
    slope = lambda p: np.array((p[0], p[1] - (.020 if p[2] > FACE and p[1] > y0 - .05 else 0), p[2]))
    block(-w - .05, w + .05, y0 - .10, y0 + .002, z, f + .05, (915, 0), DRESSED * 1.06, 'ftlr', .016, .0, shift=slope)


def torch():
    """The owner's wall torch, a third larger than in a doorway; the light one with a third of its triangles."""
    from setkit import models
    real = models._load
    if LITE[0]:
        one = thinned(real('torch_wall'), .30)
        models._load = lambda i: one
    moved(lambda: larger(lambda: CH.torch(0, 0, 0), 1.35), (0, 1.62, FACE + .03))
    models._load = real


def owned(name, share):
    """One of the owner's models in its own picture: a piece for the mesh of things that hang on gates."""
    from setkit import models
    real = models._load
    one = thinned(real(name), share) if LITE[0] else real(name)
    models._load = lambda i: one
    models.place(name, 0, 0, 0)
    models._load = real


def thinned(model, share):
    """One of the owner's models with fewer triangles."""
    me = bpy.data.meshes.new('thin')
    me.from_pydata(model[1].tolist(), [], model[2])
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(model[3], np.float32).ravel())
    o = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(o)
    o.modifiers.new('w', 'WELD').merge_threshold = .0005
    o.modifiers.new('d', 'DECIMATE').ratio = share
    m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    uv = np.empty(len(m.loops) * 2, np.float32)
    m.uv_layers[0].data.foreach_get('uv', uv)
    bpy.data.objects.remove(o)
    return (model[0], np.array([v.co[:] for v in m.vertices], float), [list(p.vertices) for p in m.polygons], [tuple(q) for q in uv.reshape(-1, 2).tolist()], *model[4:])


def larger(make, k):
    own = PARTS[core._now[-1]]
    n = len(own.v)
    make()
    for i in range(n, len(own.v)):
        own.v[i] = np.asarray(own.v[i], float) * k


# ---- towers -------------------------------------------------------------------------------------------------------------------------------------
# A tower is one piece and never turned, so only what the camera sees of it is made. ring(r, a, y): a = 0 to the south, a quarter further to the east.
ring = CH.ring
CAMERA = math.radians(45)
SEEN = math.radians(108)  # so far to both sides of the camera's way something round is made


def seen(a, room=0.0):
    return abs((a - CAMERA + math.pi) % math.tau - math.pi) < SEEN + room


def drum(r0, r1, y0, y1, n, k, turn=0.0, tone=None, proud=1.0, show_top=False):
    """A course of blocks round a tower, r0 wide at its foot and r1 at its top."""
    s, lite = CH.Skin(), LITE[0]
    e, g = (.030, .013) if lite else (.026, GAP)
    for i in range(n):
        a0, a1 = math.tau * (i + turn) / n, math.tau * (i + 1 + turn) / n
        if not seen((a0 + a1) / 2, math.pi / n * .5):
            continue
        key = (1100 + k, i)
        c = shade_of(*key) if tone is None else DRESSED * tone * (.92 + .16 * hsh(*key, 5))
        o = CH.proud(key) * proud
        U = np.array((hsh(*key, 2), hsh(*key, 3))) * 7
        rows = []

        def corner_(r, a, y, up_, side, light):
            nor = ring(1, a, 0) + np.array((0, up_, 0)) + np.array((math.cos(a), 0, -math.sin(a))) * side
            rows.append((ring(r, a, y), nor, CH.weather(np.array(a * 3.1), np.array(y), 0, c * light), np.array((a * r, y)) / SPAN + U))
        w = g / r1
        if lite:
            for a, side in ((a0 + w, -.2), (a1 - w, .2)):
                corner_(r0 + o, a, y0 + g + .004, -.05, side, .84), corner_(r1 + o, a, y1 - g - e, .12, side, 1.08), corner_(r1 - DEEP * .75, a, y1 - g, .9, side, .92)
            s.add(rows, [[0, 3, 4, 1], [1, 4, 5, 2]])
            continue
        m, b = (a0 + a1) / 2, e / r1
        for a, side in ((a0 + w + b, -.25), (m, 0), (a1 - w - b, .25)):
            corner_(r0 + o, a, y0 + g + e * .4, -.1, side, .88), corner_(r1 + o, a, y1 - g - e, .15, side, 1.08)
        for a, side in ((a0 + w, -.8), (m, 0), (a1 - w, .8)):
            corner_(r1 - DEEP, a, y1 - g, .9, side, .80)
        corner_(r0 - DEEP, a0 + w, y0 + g, 0, -.9, .5), corner_(r0 - DEEP, a1 - w, y0 + g, 0, .9, .5)
        s.add(rows, [[0, 2, 3, 1], [2, 4, 5, 3], [1, 3, 7, 6], [3, 5, 8, 7], [9, 0, 1, 6], [4, 10, 8, 5]])
    s.put(mat())


def pipe(prof, tones, n, m=None, inward=False, light=None):
    """Something smooth round the tower's axis: prof [(r, y)], a colour for each."""
    a = [CAMERA + SEEN * 1.02 * (2 * i / n - 1) for i in range(n + 1)] if not inward else [CAMERA + math.pi + SEEN * (2 * i / n - 1) for i in range(n + 1)]
    q = np.array(prof, float)
    t = np.diff(q, axis=0)
    P, N, C, fs, uv = [], [], [], [], []
    for j in range(len(q) - 1):
        d = np.array((t[j][1], -t[j][0])) / max(np.hypot(*t[j]), 1e-9) * (-1 if inward else 1)
        for i in range(n + 1):
            for h in (0, 1):
                P.append(ring(q[j + h][0], a[i], q[j + h][1])), N.append(ring(d[0], a[i], d[1])), C.append(tones[j + h]), uv.append((a[i] * q[0][0] / SPAN, q[j + h][1] / SPAN + j * .3))
        b = 2 * (n + 1) * j
        fs += [(b + 2 * i, b + 2 * i + 2, b + 2 * i + 3, b + 2 * i + 1) for i in range(n)]
    surface(P, fs, uv, m or mat(), np.array(C), np.array(N))


def INSIDE():
    """How far behind the blocks of a round wall the dark of its joints lies: a flat block's middle lies behind its ends."""
    return .085 if LITE[0] else DEEP + .012


def bent(r, a0, a1):
    """For block(): x from 0 to 1 is from angle a0 to a1, z = 0 lies at r."""
    return lambda p: ring(r + p[2], a0 + (a1 - a0) * p[0], p[1])


def battlement(r, y, n, turn=.5):
    """What crowns a tower: corbels, a ledge, the parapet and its merlons, the flags within. r: the tower's; y: how high its deck lies."""
    lite, R_ = LITE[0], r + OVER
    k = 14 if lite else 24
    c = STONE * MORTAR
    pipe([(r + .012, y - .46), (r + .018, y - .10)], [DRESSED * .74, DRESSED * .20], k)
    m = round(math.tau * r / .50)
    for i in range(m):  # corbels
        a = math.tau * (i + .5) / m
        if not seen(a):
            continue
        w = .100 / r
        for sg in (-1, 1):
            if lite and sg * math.sin(CAMERA - a) < 0:  # (the side that looks away)
                continue
            q = a + sg * w
            P = np.array([ring(r + d, q, y + h) for d, h in ((0, -.42), (.175, -.27), (.175, -.10), (0, -.10))])
            surface(P, [(0, 1, 2, 3)], P[:, :2] / SPAN, mat(shade=.35), np.tile(DRESSED * .52, (4, 1)), np.tile(np.array((math.cos(q), 0, -math.sin(q))) * sg, (4, 1)))
        P = np.array([ring(r + d, a + sg * w, y + h) for h, d in ((-.42, 0), (-.27, .175), (-.10, .175)) for sg in (-1, 1)])
        N = [ring(.83, a, -.55)] * 2 + [ring(1, a, -.1)] * 4
        surface(P, [(0, 1, 3, 2), (2, 3, 5, 4)], P[:, :2] / SPAN, mat(shade=.35), DRESSED * 1.16 * np.array((.74, .74, .98, .98, 1.12, 1.12))[:, None], np.array(N))
    pipe([(R_ + .085, y - .115), (R_ + .085, y - .03), (R_ - .02, y - .02)], [DRESSED * .86, DRESSED * 1.05, DRESSED * 1.2], k)
    drum(R_, R_, y - .045, y + SILL_, n, 40, 0, None, .4)
    pipe([(R_ - INSIDE(), y - .05), (R_ - INSIDE(), y + SILL_)], [c, c], k)
    pipe([(R_ + .025, y + SILL_ - .02), (R_ + .025, y + SILL_ + .03), (R_ - THICK - .02, y + SILL_ + .03)], [DRESSED * .85, DRESSED * 1.0, DRESSED * 1.12], k)
    # the far half shows its inner side
    pipe([(R_ - THICK, y), (R_ - THICK, y + SILL_), (R_ + .02, y + SILL_ + .03)], [STONE * .55, STONE * .95, DRESSED * 1.1], max(8, k // 2), None, True)
    for i in range(n):
        a = math.tau * (i + turn) / n
        w = math.tau / n * .5 * .56
        b = bent(R_, a - w, a + w)
        key = (1180, i)
        if lite:
            CH.block(0, 1, y + SILL_, y + TOPS, -THICK, .003, key, shade_of(*key), 'flrk', 0, 0, shift=b, wide=2 * w * R_)
        else:
            y1 = y + SILL_ + .175
            for j, (p, q) in enumerate(((y + SILL_, y1 - .005), (y1 + .005, y + TOPS))):
                CH.block(0, 1, p, q, -THICK, .004 * j, (*key, j), shade_of(*key, j), 'flrk', .024, .0, shift=b, wide=2 * w * R_)
            CH.block(.04, .96, y + SILL_, y + TOPS, -THICK + .02, -.02, (9, 9), c, 'flrk', 0, 0, shift=b, wide=2 * w * R_)
        o, t = .035 / R_, DRESSED * (.98 + .14 * hsh(*key, 1))
        P = [ring(q, a + sg * (w + o), y + TOPS + h) for h in (0, .05) for q, sg in ((R_ + .04, -1), (R_ + .04, 1), (R_ - THICK - .035, 1), (R_ - THICK - .035, -1))]
        top = [ring(R_ - THICK / 2, a + sg * w * .25, y + TOPS + .135) for sg in (-1, 1)]
        P = np.array(P + top)
        for f, sh in (((0, 1, 5, 4), .92), ((1, 2, 6, 5), .7), ((2, 3, 7, 6), .7), ((3, 0, 4, 7), .7), ((4, 5, 9, 8), 1.05), ((5, 6, 9), 1.0), ((6, 7, 8, 9), 1.12), ((7, 4, 8), 1.1)):
            q = P[list(f)]
            nor = np.cross(q[1] - q[0], q[2] - q[0])
            nor = nor / np.linalg.norm(nor)
            mid = q.mean(0) - np.array((*ring(R_ - THICK / 2, a, 0)[:1], y + TOPS + .02, ring(R_ - THICK / 2, a, 0)[2]))
            nor = nor if nor @ mid > 0 else -nor
            surface(q, [tuple(range(len(f)))], q[:, [0, 2]] / SPAN + hsh(*key, 6) * 5, mat(), np.tile(t * sh, (len(f), 1)), np.tile(nor, (len(f), 1)))
    q = np.array([ring(R_ - THICK + .01, math.tau * i / 16, y) for i in range(16)])  # the deck
    surface(q, [tuple(range(16))], q[:, [0, 2]] / SPAN, mat(), np.tile(STONE * .80, (16, 1)), np.tile((0, 1.0, 0), (16, 1)))


def slit(r, a, y0, y1, lit=.5):
    """An arrow loop in a round wall: dressed stones round a cross that glows at night."""
    f, w = .062, .26 / r
    b = bent(r, a - w, a + w)
    c = .5 * (y0 + y1) - .02
    CH.block(.10, .90, y0, y1, -.05, .030, (0, 0), (.012, .012, .014), 'f', 0, 0, shift=b)
    core.add([ring(r + .034, a + sg * (.022 if not wide else .080) / r, y) for ys, wide in (((y0 + .03, y1 - .03), False), ((c - .019, c + .019), True)) for y in ys for sg in (-1, 1)],
             [[0, 1, 3, 2], [4, 5, 7, 6]], [(.5, .5)] * 8, core.glow('B', level=lit), False)
    for i, (p, q) in enumerate(((y0, c - .024), (c + .024, y1))):
        for lo, hi in ((0, .458), (.542, 1)):
            k = (1190, i, lo > 0)
            block_(lo, hi, p, q, -.05, f, k, DRESSED * (.92 + .18 * hsh(*k, 1)), 'flr' + 't' * (i == 0), .012, b, 2 * w * r)
    for lo, hi in ((0, .345), (.655, 1)):
        block_(lo, hi, c - .025, c + .025, -.05, f - .004, (1191, lo > 0), DRESSED * .95, 'f', .0, b, 2 * w * r)
    block_(-.10, 1.10, y1, y1 + .14, -.05, f + .02, (1192, 0), DRESSED * 1.04, 'ftlr', .020, b, 2 * w * r)
    block_(-.08, 1.08, y0 - .10, y0, -.05, f + .05, (1193, 0), DRESSED * 1.08, 'ftlr', .016, b, 2 * w * r)


def block_(x0, x1, y0, y1, z0, z1, key, tone, show, e, shift, wide):
    CH.block(x0, x1, y0, y1, z0, z1, key, tone, show, 0 if LITE[0] else min(e, .010 if wide < .6 else e), .0, shift=shift, wide=wide)


TILES = CH.TILES


def cone(r, y, high, rows):
    """The red roof of the castle houses' turret; the light one with four tiles in one."""
    if not LITE[0]:
        return CH.cone(r, y, high, rows)
    prof = lambda t: (r * (1 - t) ** 1.12, y + high * t)
    m, U = mat('face_slate', .45), core.LAYERS['face_slate']['span']
    s = CH.Skin()
    for j in range(rows):
        (r0, y0), (r1, y1) = prof(j / rows), prof(min(1.0, (j + 1.12) / rows))
        n = max(8, round(math.tau * r0 / .40))
        for i in range(n):
            a0, a1 = math.tau * (i + .5 * (j % 2)) / n, math.tau * (i + 1 + .5 * (j % 2)) / n
            if not seen((a0 + a1) / 2, .05):
                continue
            k = (991, i, j)
            c = TILES * (.76 + .45 * hsh(*k, 1)) * ((.62, .70, .78) if hsh(*k, 3) < .10 else (1, 1, 1))
            nor = ring(.75, (a0 + a1) / 2, .6) + ring(.06 * (hsh(*k, 5) - .5), (a0 + a1) / 2 + 1.57, 0)
            uv = [np.array(u) / U + np.array((hsh(*k, 6), hsh(*k, 7))) * 5 for u in ((0, 0), (.38, 0), (.38, .36), (0, .36))]
            P = [ring(r0 + .035, a0, y0 + .012), ring(r0 + .035, a1, y0 + .012), ring(max(r1, .004), a1, y1), ring(max(r1, .004), a0, y1)]
            s.add([(p, nor, c * q, u) for p, q, u in zip(P, (1.08, 1.08, .70, .70), uv)] + [(ring(r0, a, y0 - .035), ring(.9, a, -.3), c * .32, uv[0]) for a in (a0, a1)], [[0, 1, 2, 3], [4, 5, 1, 0]])
    s.put(m)
    top = y + high
    P = [ring(q, math.tau * i / 4, top + h) for i in range(4) for q, h in ((.05, -.10), (.006, .52))]
    surface(P, [(2 * i, (2 * i + 2) % 8, (2 * i + 3) % 8, 2 * i + 1) for i in range(4)], np.tile((.3, .3), (8, 1)), mat('face_adobe', .4), np.tile((.085, .080, .078), (8, 1)), [ring(1, math.tau * i / 4, .3) for i in range(4) for _ in (0, 1)])


def pennant(y):
    """A swallow-tailed streamer on the spike, red cloth with a pale band; it blows to the north-west, as the owner's flag does on the castle houses."""
    d = np.array((-math.cos(math.radians(38)), 0, math.sin(math.radians(38)) * .55))
    d = d / np.linalg.norm(d)
    side = np.cross((0, 1.0, 0), d)
    n = 3 if LITE[0] else 6
    m = mat('face_plaster', .3)
    pts, tone, uv = [], [], []
    for i in range(n + 1):
        t = i / n
        sway = side * .055 * math.sin(t * 5.2) + np.array((0, -.10 * t * t, 0))
        h0, h1 = .02 + .06 * t, .36 - .05 * t
        for h, c in ((h0, (.30, .030, .022)), (h0 + (h1 - h0) * .36, (.34, .035, .025)), (h0 + (h1 - h0) * .37, (.62, .44, .16)), (h0 + (h1 - h0) * .63, (.66, .47, .18)), (h0 + (h1 - h0) * .64, (.34, .035, .025)), (h1, (.38, .040, .028))):
            pts.append(d * .82 * t + sway + np.array((0, y + h, 0)))
            tone.append(np.array(c) * (1.6 + .25 * math.cos(t * 5.2))), uv.append((t, h))
    fs = [(6 * i + a, 6 * i + 6 + a, 6 * i + 7 + a, 6 * i + 1 + a) for i in range(n) for a in (0, 2, 4)]
    cam = np.array((.61, .5, .61))
    nor = side if side @ cam > 0 else -side
    surface(pts, fs, uv, m, np.array(tone), np.tile(nor * .8 + np.array((0, .5, 0)), (len(pts), 1)))


def tower(r, high, roof, n, beside=False):
    """r: its radius; high: its deck; roof: a red one on a drum of its own over the deck; n: blocks to a course; beside: a gate, whose jamb covers its side."""
    foot = [(DOWN, .235, r + FOOT + .03, r + FOOT + .012), (.235, .455, r + FOOT, r + FOOT - .035)]
    for i, (a, b, r0, r1) in enumerate(foot):
        drum(r0, r1, a, b, max(8, n - 3), i, .5 * i + .13, None, .5)
    back = .115 if LITE[0] else .045  # (a flat block's middle lies behind its ends)
    pipe([(r + FOOT - back + .015, DOWN), (r + FOOT - back, .44), (r - .03, .455)], [STONE * MORTAR, STONE * MORTAR, STONE * .95], 12 if LITE[0] else 20)
    ys = list(BEDS[:-1]) + [3.26]
    ys[0] = .44
    k = 2
    for a, b in zip(ys, ys[1:]):
        drum(r, r, a, b, n, k, .5 * (k % 2) + .3 * (hsh(k, 1101) - .5))
        k += 1
    drum(r + .055, r + .070, 3.26, 3.42, n, k, .2, 1.05, .1)  # a string course at the height of the walk
    m = round((high - .44 - 3.42) / .37)
    for i in range(m):
        a, b = (3.42 + (high - .44 - 3.42) * (i + q) / m for q in (0, 1))
        k += 1
        drum(r, r, a, b, n, k, .5 * (k % 2) + .3 * (hsh(k, 1101) - .5))
    c = STONE * MORTAR
    pipe([(r - INSIDE(), .3), (r - INSIDE(), 1.1), (r - INSIDE(), high - .3)], [CH.weather(0, .3, 0, c, True), c, c], 14 if LITE[0] else 24)
    for a, y in ((45, 1.60), (45, 4.02 if r > 1.2 else 3.72)):  # (nearer to a side they would be half in the wall)
        slit(r, math.radians(a), y, y + .74, .26)
    battlement(r, high, 10 if r > 1.2 else 8)
    if roof:
        q = r - .42
        for i, (a, b) in enumerate(((0, .36), (.36, .70), (.70, 1.0))):
            drum(q, q, high + a, high + b, 7 if r > 1.2 else 6, 60 + i, .5 * (i % 2))
        pipe([(q - INSIDE() - .02, high), (q - INSIDE() - .02, high + 1.0)], [c, c], 10)
        for a in (12, 78):
            slit_small(q, math.radians(a), high + .42, high + .84)
        cone(q + .30, high + .92, 1.25 + .62 * q, 5)
        pennant(high + .92 + 1.25 + .62 * q + .10)


def slit_small(r, a, y0, y1):
    """A little window under the eaves, lit at night."""
    w = .13 / r
    b = bent(r, a - w, a + w)
    core.add([ring(r + .030, a + sg * .055 / r, y) for y in (y0, y1) for sg in (-1, 1)], [[0, 1, 3, 2]], [(.5, .5)] * 4, core.glow('B', level=.36), False)
    for lo, hi in ((0, .27), (.73, 1)):
        block_(lo, hi, y0, y1, -.03, .050, (1195, lo > 0), DRESSED, 'flr', .010, b, 2 * w * r)
    block_(-.10, 1.10, y1, y1 + .10, -.03, .062, (1196, 0), DRESSED * 1.05, 'ftlr', .012, b, 2 * w * r)
    block_(-.10, 1.10, y0 - .08, y0, -.03, .070, (1197, 0), DRESSED * 1.08, 'ftlr', .012, b, 2 * w * r)


def walk_door(r):
    """The door from a wall's walk into a tower, to the south."""
    w = .33 / r
    b = bent(r, -w, w)
    m = mat('face_timber', .5)
    for i in range(3):
        x0, x1 = .20 + .20 * i + .006, .20 + .20 * (i + 1) - .006
        P = np.array([b((x, y, .034)) for y in (WALK, WALK + 1.12) for x in (x0, x1)])
        surface(P, [(0, 1, 3, 2)], np.array([(y / 1.6 + i * .3, x * .4 + i * .2) for y in (0, 1.12) for x in (x0, x1)]), m, np.tile(np.array((.42, .235, .125)) * (.8 + .4 * hsh(i, 988)), (4, 1)) * np.array((.75, .75, 1, 1))[:, None], np.tile((0, 0, 1.0), (4, 1)))
    CH.block(.16, .84, WALK, WALK + 1.16, -.03, .028, (0, 0), (.02, .02, .02), 'f', 0, 0, shift=b)
    for lo, hi in ((0, .20), (.80, 1)):
        block_(lo, hi, WALK - .02, WALK + 1.12, -.03, .072, (1198, lo > 0), DRESSED * 1.02, 'flr', .014, b, 2 * w * r)
    block_(-.06, 1.06, WALK + 1.12, WALK + 1.32, -.03, .088, (1199, 0), DRESSED * 1.08, 'ftlr', .018, b, 2 * w * r)


# ---- the gate -----------------------------------------------------------------------------------------------------------------------------------------
# The arch between two gatehouses, seven cells wide; the game's walkers pass under all of it, so nothing but its two jambs stands on the ground,
# and those stand where the gatehouses do. Its middle is the middle of the middle cell.
SPAN_, SPRING, CROWN, DECK = 3.5, 2.05, 3.72, 4.90  # half its opening, where the curve begins, how high it is, the walk over it
BOW = (SPAN_ ** 2 + (CROWN - SPRING) ** 2) / (2 * (CROWN - SPRING))  # the radius of the curve
RINGS = .46  # how high its wedge stones are
GATE_Z = .62  # its face, from its middle
IRON = np.array((.070, .068, .070))
OAK_ = np.array((.40, .225, .120))


def on_bow(x, r):
    """The height of a curve round the arch's middle point."""
    return CROWN - BOW + math.sqrt(max(r * r - x * x, 0))


def across_bow(y, r):
    return math.sqrt(max(r * r - (y - CROWN + BOW) ** 2, 0))


def quad(P, tone, m, nor, uv=None):
    P = np.array(P, float)
    k = [i for i in range(3) if i != int(np.argmax(np.abs(nor)))]
    surface(P, [tuple(range(len(P)))], P[:, k] / SPAN if uv is None else uv, m, np.asarray(tone) if np.ndim(tone) > 1 else np.tile(tone, (len(P), 1)), np.tile(nor, (len(P), 1)))


def gate(outer, leaf):
    """outer: its outer side is the one that the camera sees: portcullis and battlements. leaf: from where to where its open leaves stand, along the way through."""
    lite, z = LITE[0], GATE_Z
    foot = lambda P, C: CH.weather(P[:, 0], P[:, 1], 0, C)
    far = SPAN_ + .52
    # the jambs: great stones, long and short in turn
    ys = [DOWN, .455, .875, 1.275, 1.745, SPRING]
    for sg in (-1, 1):
        quad([(sg * (SPAN_ + .03), y, u) for y, u in ((DOWN, -z), (DOWN, z), (SPRING, z), (SPRING, -z))], STONE * MORTAR, mat(), (-sg, 0, 0))
        quad([(sg * x, y, z - DEEP) for x, y in ((SPAN_ + .02, DOWN), (far, DOWN), (far, SPRING + .05), (SPAN_ + .02, SPRING + .05))], STONE * MORTAR, mat(), (0, 0, 1))
        for i, (a, b) in enumerate(zip(ys, ys[1:])):
            o = .045 if i == 0 else 0
            for q, (u0, u1) in enumerate(((-z, -.12), (-.12, z)) if i % 2 else ((-z, z),)):
                k = (1201, i, q, sg + 1)
                x0, x1 = sorted((sg * (SPAN_ - o), sg * far))
                block(x0, x1, a, b - .008, u0 + .006 * q, u1 + (o if u1 > 0 else 0), k, shade_of(*k) * .55 + DRESSED * .5, ('f' if u1 > 0 else '') + 'rl'[sg > 0] + 't' * (i == 0), .026, .008, age=foot)
        x0, x1 = sorted((sg * (SPAN_ - .07), sg * far))
        block(x0, x1, SPRING - .15, SPRING + .02, -z, z + .11, (1205, sg + 1), DRESSED * 1.06, 'ft' + 'rl'[sg > 0], .030, .0)  # the impost
        block(sg * (SPAN_ + .02) if sg > 0 else -far, far if sg > 0 else -(SPAN_ + .02), SPRING + .02, SPRING + .44, -.10, z + .012, (1206, sg + 1), None, 'f' + 'rl'[sg > 0], .0, .0)
        q, r = (sg * (SPAN_ + .10), z + .10), .19  # a stone that keeps the wheels off
        prof = [(r, DOWN), (r * .94, .34), (r * .62, .52), (.01, .58)]
        k = 6 if lite else 9
        for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
            P = [np.array((q[0], 0, q[1])) + ring(u, math.tau * i / k, y) for i in range(k + 1) for u, y in ((r0, y0), (r1, y1))]
            up_ = (r0 - r1) / max(y1 - y0, .01)
            surface(P, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(k)], np.array(P)[:, :2] / SPAN, mat(), CH.weather(np.zeros(len(P)), np.array(P)[:, 1], 0, np.tile(DRESSED * (.80 + .28 * min(up_, 1)), (len(P), 1))), [ring(1, math.tau * i / k, min(up_, 3)) for i in range(k + 1) for _ in (0, 1)])
    # its wedge stones
    reach = math.asin(SPAN_ / BOW) + .035
    n = 13 if lite else 17
    pts = [(math.sin(t) * r, CROWN - BOW + math.cos(t) * r, z - .02) for t in np.linspace(-reach, reach, 9) for r in (BOW + .01, BOW + RINGS - .02)]
    surface(pts, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(8)], np.array(pts)[:, :2] / SPAN, mat(), np.tile(STONE * MORTAR, (18, 1)), np.tile((0, 0, 1.0), (18, 1)))
    for i in range(n):
        t0, t1 = -reach + 2 * reach * i / n, -reach + 2 * reach * (i + 1) / n
        k, mid = (1210, i), i == n // 2
        def bend(p, t0=t0, t1=t1):
            t, r = t0 + (t1 - t0) * p[0], BOW + p[1]
            return np.array((math.sin(t) * r, CROWN - BOW + math.cos(t) * r, p[2]))
        g = .010 / (BOW * (t1 - t0))
        CH.block(g, 1 - g, 0 if not mid else -.05, RINGS + (.10 if mid else .02 * (hsh(*k, 1) - .5)), z - .20, z + (.13 if mid else .062 + .012 * hsh(*k, 2)), k, shade_of(*k) * .45 + DRESSED * (.74 if mid else .60), 'f' + 'tr' * mid + ('' if lite else 'tlr'), 0 if lite else .022, .0, shift=bend, wide=BOW * (t1 - t0))
    m = 10 if lite else 18  # a label over them that throws the rain off
    prof = [(BOW + RINGS - .01, z + .05), (BOW + RINGS + .01, z + .125), (BOW + RINGS + .055, z + .125), (BOW + RINGS + .105, z - .02)]
    for (r0, z0), (r1, z1), sh in zip(prof, prof[1:], (.45, .98, 1.18)):
        for side in ((-reach + .085, -.075), (.075, reach - .085)):
            ts = np.linspace(*side, m // 2 + 1)
            P = [(math.sin(t) * r, CROWN - BOW + math.cos(t) * r, u) for t in ts for r, u in ((r0, z0), (r1, z1))]
            N = [np.array((math.sin(t) * w, math.cos(t) * w, 1 - abs(w))) for t in ts for w in ((-.7,) * 2 if sh < .5 else (.15,) * 2 if sh < 1 else (.85,) * 2)]
            surface(P, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(ts) - 1)], np.array(P)[:, :2] / SPAN, mat(shade=.35), np.tile(DRESSED * sh, (len(P), 1)), N)
    # the wall over it, each course cut to the curve
    top = DECK - (.44 if outer else .07)
    beds = [SPRING, 2.42, 2.70, 2.975, 3.33, 3.70, 4.08, 4.46] + ([] if outer else [top])
    s = CH.Skin()
    old = lambda x, h, c, joint: c
    for j, (a, b) in enumerate(zip(beds, beds[1:])):
        e0, e1 = across_bow(a, BOW + RINGS - .05), across_bow(b, BOW + RINGS - .05)
        if a > CROWN + RINGS - .15:
            xs = [-far, -2.75, -2.05, -1.35, -.55, .30, .95, 1.80, 2.60, far] if j % 2 else [-far, -3.0, -2.30, -1.75, -.90, -.15, .70, 1.45, 2.15, 2.95, far]
            spans = [((p, p), (q, q)) for p, q in zip(xs, xs[1:])]
        else:
            spans = []
            for sg in (-1, 1):
                xs = [far]
                while xs[-1] - .62 - .30 * hsh(j, len(xs), sg, 1221) > max(e0, e1) + .30:
                    xs.append(xs[-1] - .62 - .30 * hsh(j, len(xs), sg, 1221))
                p = [((q, q), (r, r)) for r, q in zip(xs, xs[1:])] + ([((e0, e1), (xs[-1], xs[-1]))] if xs[-1] - min(e0, e1) > .12 else [])
                spans += p if sg > 0 else [((-r[0], -r[1]), (-q[0], -q[1])) for q, r in p]
        for i, (l, r) in enumerate(spans):
            key = (1222, j, i)
            if lite:
                facet(s, l, r, (a, a), (b, b), key, shade_of(*key), z, CH.proud(key), (True, True), old, 0)
            else:
                CH.rock(s, l, r, (a, a), (b, b), key, shade_of(*key), z, CH.proud(key), (True, True), old, 0)
    s.put(mat())
    arc = [(x, on_bow(x, BOW + .05), z - DEEP) for x in np.linspace(-SPAN_, SPAN_, 9)]
    pts = arc + [(p[0], top + .03, z - DEEP) for p in arc]
    surface(pts, [(i, i + 1, i + 10, i + 9) for i in range(8)], np.array(pts)[:, :2] / SPAN, mat(), np.tile(STONE * MORTAR, (18, 1)), np.tile((0, 0, 1.0), (18, 1)))
    for sg in (-1, 1):
        quad([(sg * SPAN_, SPRING, z - DEEP), (sg * far, SPRING, z - DEEP), (sg * far, top + .03, z - DEEP), (sg * SPAN_, top + .03, z - DEEP)], STONE * MORTAR, mat(), (0, 0, 1))
    # what stands on it
    for i in range(7):
        x = i - 3
        if outer:
            moved(lambda: rim(i % 4), (x, DECK, z - FACE)), moved(lambda: kerb(i, True), (x, DECK, FACE - z))
        else:
            moved(lambda: kerb(i), (x, DECK, z - FACE)), moved(lambda: rim(i % 4, True), (x, DECK, FACE - z))
        moved(lambda: walk(i % 4, -.70, .70), (x, DECK, 0))
    if outer:
        portcullis(.30)
    leaves(*leaf)


def portcullis(z):
    """Raised: only its lower part hangs out of the arch."""
    m = mat('face_timber', .4)
    lite = LITE[0]
    xs = np.arange(-9, 10) * .335
    for i, x in enumerate(xs):
        up_ = on_bow(x, BOW) + .15
        if up_ < 2.86:
            continue
        w, t = .040, OAK_ * (.50 + .25 * hsh(i, 1231))
        quad([(x - w, 2.72, z), (x + w, 2.72, z), (x + w, up_, z), (x - w, up_, z)], t, m, (0, 0, 1), [(y / 1.6, u / 1.6 + i * .3) for y, u in ((0, 0), (0, .08), (1, .08), (1, 0))])
        quad([(x + w, 2.72, z), (x + w, 2.72, z - .07), (x + w, up_, z - .07), (x + w, up_, z)], t * .6, m, (1, 0, 0), [(0, 0), (0, .05), (.7, .05), (.7, 0)])
        quad([(x - w, 2.735, z + .002), (x, 2.58, z), (x + w, 2.735, z + .002)], IRON, mat('face_adobe', .3), (0, 0, 1), [(.3, .3)] * 3)
    for j, y in enumerate((2.92, 3.24, 3.56)):
        x = across_bow(y, BOW) - .02
        for h0, h1, o, c, f in ((-.036, .036, .030, IRON * 1.25, (0, 0, 1)),) + (() if lite else ((-.036, -.036, 0, IRON * .5, (0, -1, 0)),)):
            if h0 != h1:
                quad([(-x, y + h0, z + o), (x, y + h0, z + o), (x, y + h1, z + o), (-x, y + h1, z + o)], c, mat('face_adobe', .3), f, [(.3, .3)] * 4)
                quad([(-x, y + h1, z + o), (x, y + h1, z + o), (x, y + h1, z), (-x, y + h1, z)], c * 1.6, mat('face_adobe', .3), (0, 1, 0), [(.3, .3)] * 4)


def leaves(z0, z1):
    """The two leaves, open against the sides of the way through: broad oak boards on iron straps."""
    m, iron = mat('face_timber', .5), mat('face_adobe', .35)
    long_ = abs(z1 - z0)
    way = 1 if z1 > z0 else -1  # from its hinge to its free end
    h = lambda u: on_bow(SPAN_ - .15 - 1.5 * u, BOW) - .16  # its upper edge follows the arch
    n = 4 if LITE[0] else 5
    for sg in (-1, 1):
        x = sg * (SPAN_ - .13)  # its face, which looks into the way
        o = lambda d: x - sg * d
        nor = (-sg, 0, 0)
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            a, b = z0 + way * long_ * u0 + way * .006, z0 + way * long_ * u1 - way * .006
            t = OAK_ * (.78 + .50 * hsh(i, sg, 1241))
            P = [(x, .06, a), (x, .06, b), (x, h(u1), b), (x, h(u0), a)]
            quad(P, np.array([t * .62, t * .62, t, t]), m, nor, [(p[1] / 1.6 + i * .37, p[2] / 1.6 + i * .21) for p in P])
            quad([(x, h(u0), a), (x, h(u1), b), (o(-.09), h(u1), b), (o(-.09), h(u0), a)], t * 1.1, m, (0, 1, 0))
        for i in range(2 if LITE[0] else n):  # its back, to the side
            q = 2 if LITE[0] else n
            a, b = z0 + way * long_ * i / q + way * .004, z0 + way * long_ * (i + 1) / q - way * .004
            t = OAK_ * (.62 + .34 * hsh(i, sg, 1242))
            P = [(o(-.09), .06, a), (o(-.09), .06, b), (o(-.09), h((i + 1) / q), b), (o(-.09), h(i / q), a)]
            quad(P, np.array([t * .62, t * .62, t, t]), m, (sg, 0, 0), [(p[1] / 1.6 + i * .37, p[2] / 1.6 + i * .21) for p in P])
        quad([(o(-.082), .06, z0), (o(-.082), .06, z1), (o(-.082), h(1) - .02, z1), (o(-.082), h(0) - .02, z0)], (.02, .014, .01), m, (sg, 0, 0))
        for y in (.62, 1.72):  # and its ledges
            quad([(o(-.13), y + v, z) for v, z in ((-.07, z0), (-.07, z1), (.07, z1), (.07, z0))], OAK_ * .95, m, (sg, 0, 0), [(z / 1.6, v) for v, z in ((0, z0), (0, z1), (.09, z1), (.09, z0))])
        quad([(o(-.006), .06, z0), (o(-.006), .06, z1), (o(-.006), h(1) - .02, z1), (o(-.006), h(0) - .02, z0)], (.02, .014, .01), m, nor)
        for y in (.42, 1.22, 1.92):  # its straps, with a spear's point
            e = z0 + way * long_ * .90
            quad([(o(.022), y - .050, z0), (o(.022), y - .050, e), (o(.022), y, e + way * .09), (o(.022), y + .050, e), (o(.022), y + .050, z0)], IRON, iron, nor, [(.3, .3)] * 5)
            for u in () if LITE[0] else (.10, .30, .50, .70):
                q = z0 + way * long_ * u
                C = np.array([(o(.024), y - .02, q - .02), (o(.024), y - .02, q + .02), (o(.024), y + .02, q + .02), (o(.024), y + .02, q - .02), (o(.045), y, q)])
                surface(C, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], np.tile((.3, .3), (5, 1)), iron, np.tile(IRON * 2.2, (5, 1)), np.tile(nor, (5, 1)))
        u = 1 if way > 0 else 0
        a, b = sorted((x, o(-.09)))
        quad([(a, .06, max(z0, z1)), (b, .06, max(z0, z1)), (b, h(u), max(z0, z1)), (a, h(u), max(z0, z1))], OAK_ * .85, m, (0, 0, 1), [(0, 0), (0, .06), (1.6, .06), (1.6, 0)])


# ---- the list -----------------------------------------------------------------------------------------------------------------------------------
def at(y, z, make):
    """castle_house.py keeps the border of the cell at z = 0."""
    return lambda: moved(make, (0, y, z))


for k in range(LONG):
    for kind, n in ((OUT, 'out'), (IN, 'in')):
        piece('%s_%d' % (n, k), at(0, .5, lambda k=k, kind=kind: courses(k, kind)))
        piece('%s_%d_cut' % (n, k), at(0, .5, lambda k=k, kind=kind: courses(k, kind, '_cut')))
        piece('%s_%d_lead' % (n, k), at(0, .5, lambda k=k, kind=kind: courses(k, kind, 'lead')))
    piece('foot_%d' % k, at(0, .5, lambda k=k: footing(k)))
    piece('kerb_%d' % k, at(WALK, .5, lambda k=k: kerb(k)))
    piece('kerbback_%d' % k, at(WALK, -.5, lambda k=k: kerb(k, True)))
    if k < 4:
        piece('rim_%d' % k, at(WALK, .5, lambda k=k: rim(k)))
        piece('rimback_%d' % k, at(WALK, -.5, lambda k=k: rim(k, True)))
        piece('walk_%d' % k, at(WALK, 0, lambda k=k: walk(k)))
for w in ('se', 'sw', 'ne'):
    piece('quoin_out_' + w, lambda w=w: quoins(OUT, '_' + w))
    piece('quoin_in_' + w, lambda w=w: quoins(IN, '_' + w))
piece('pier', at(WALK, 0, pier))
piece('post', at(WALK, 0, post))
piece('loop', at(0, .5, loop))
piece('torch', at(0, .5, torch))
NARROW, WIDE = .97, 1.42  # the radius of a tower on 2 x 2 cells and on 3 x 3
piece('tower2', lambda: tower(NARROW, 5.0, False, 10))
piece('tower3', lambda: tower(WIDE, 5.5, True, 13))
piece('tower2gate', lambda: tower(NARROW, 5.6, True, 10, True))
piece('tower3gate', lambda: tower(WIDE, 6.0, True, 13, True))
piece('gate_out', lambda: gate(True, (-.50, -1.45)))
piece('gate_in', lambda: gate(False, (.50, 1.45)))
piece('gate_out_castle', lambda: gate(True, (-.50, .42)))
piece('gate_in_castle', lambda: gate(False, (.42, -.50)))
piece('tapestry', lambda: owned('tapestry', .30))
piece('shield', lambda: owned('shield_swords', .30))
piece('walkdoor2', lambda: walk_door(NARROW))
piece('walkdoor3', lambda: walk_door(WIDE))


def only_light(name):
    return name.endswith(('_cut', '_lead'))


def main():
    only = OPT['only'].split(',') if OPT.get('only') else None
    folder = os.path.join(BUILD, 'pieces', 'fort')
    os.makedirs(folder, exist_ok=True)
    book = os.path.join(folder, 'baked.json')
    baked = json.load(open(book)) if os.path.isfile(book) else {}
    todo, count = [], {}
    for name, make in MADE.items():
        for lo in (False, True):
            if not lo and only_light(name) or only and not any(name[3:].startswith(o) for o in only):
                continue
            i = name + ('_lo' if lo else '')
            LITE[0] = lo
            with part('in_' + i):
                make()
            p = PARTS.get('in_' + i)
            if (p is None or not p.f) and 'in_' + i + '_m' in PARTS:  # (a model of the owner)
                p = PARTS['in_' + i] = PARTS.pop('in_' + i + '_m')
            if not p.f:
                raise ValueError('nothing in ' + i)
            count[i] = sum(len(f) - 2 for f in p.f)
            mark = hashlib.md5(pickle.dumps(([np.asarray(v, float).round(5).tobytes() for v in p.v], p.f, [tuple(np.round(q, 5)) for q in p.uv], [(m['layer'], tuple(m['tint']), m.get('shade', 0)) for m in p.m], p.s,
                                             sorted((k, t.round(4).tobytes()) for d in (p.tone, p.nor) for k, t in d.items())))).hexdigest()
            if baked.get(i) != mark or not os.path.isfile(os.path.join(REPO, 'assets', 'world3d', 'pieces', i + '.glb')):
                todo.append((i, mark))
    objs = {}
    for i, _ in todo:
        objs[i] = build(PARTS['in_' + i]).users_collection[0]
        objs[i]['high'] = True  # (what darkens a foot is in its colours)
    order = sorted((i for i, _ in todo), key=lambda i: -count[i])
    for n in range(4):
        mine = set(order[n::4])
        for i, c in objs.items():  # (bake_piece.py takes what is called piece_...; the others would darken it)
            c.name = ('piece_' if i in mine else 'other_') + i
            for o in c.objects:
                o.hide_render = i not in mine
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, 'fort_%d.blend' % n), copy=True)
    json.dump({**baked, **dict(todo)}, open(book, 'w'), indent=0, sort_keys=True)
    path = os.path.join(REPO, 'data', 'world3d', 'pieces', 'fort.json')
    about = json.load(open(path)) if os.path.isfile(path) else {}
    about['triangles'] = {**about.get('triangles', {}), **count}
    with open(path, 'w', newline='\n') as f:
        f.write(json.dumps(about, indent='\t') + '\n')
    print('FORT', len(count), 'pieces,', len(todo), 'to bake', {i[3:]: t for i, t in count.items() if '_0' in i or not any(c.isdigit() for c in i)}, flush=True)


if __name__ == '__main__':
    main()
