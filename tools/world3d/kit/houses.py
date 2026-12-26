"""The kit's houses: every wall, roof, gable, add-on and stair that the generator can ask for, per style (stages/stage_2.md, S2-09).

  bash tools/world3d/kit/make.sh            models, bakes and lists everything that has changed (stop it and start it again as you like)
  blender -b --python tools/world3d/kit/houses.py -- [--only=slate,thatch_eave] [--jobs=4]
        writes build/world3d/kit/houses_<n>.blend with the changed pieces only (one blend per bake), and data/world3d/kit.json

How a piece lies (x along the wall or ridge, h up, z out to the street, one cell is one unit):
  wall    x -0.5 to 0.5, foot at 0, the outer face at z = 0 looks to +z. Its post stands on the left end; the next piece or a corner brings the
          one on the right. A ground storey is 2.40 with its plinth of 0.50, an upper one 2.14.
  roof    one cell of the slope that falls to +z; h = 0 is the height of its lower edge (z = 0.5), so h = pitch x (0.5 - z).
  gable   the wall over a storey, under the slope: h = 0 as the roof beside it, its foot `m` steps lower.
Ends meet because everything that touches x = +-0.5 lies at the same height and depth in every piece of a style, and because pictures run on:
the house adds RUN[layer] x (cells along) to each corner's u when it places a piece (tools/world3d/kit/stand.gd shows how).
"""
import bpy, hashlib, json, math, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit.core import BUILD, M, PARTS, R, add, build, glow, part, span_of
from setkit.build import beam, box, flat, lathe, obox, plaster, rock, stones, tube, window
from setkit import clutter as c, furniture as f
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import old_kit as old

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict((a[2:].split('=', 1) + ['1'])[:2] for a in ARGS)
G, UP, FOOT, RAIL = 2.40, 2.14, .50, 1.42  # heights: ground storey, upper storey, plinth, the rail of a timber wall
EAVE, VERGE = .42, .24  # how far a roof hangs over the wall, and over the gable
PITCH = {'steep': 1.0, 'shallow': .92}
RUN = {26: .5, 27: 1 / 3, 28: .625, 30: .25, 34: .625, 37: .25, 38: .25, 39: .25, 0: 1 / 3, 1: 1 / 3, 2: .5, 3: .5, 4: .5, 5: 1 / 3, 6: .625, 13: 1 / 1.5, 14: .75, 15: 4 / 7, 16: .75, 24: .5}
# (layer -> pictures per cell along the piece: plaster, ochre, fieldstone, castle, sandstone, adobe, logs, bark, slate, clay tile, thatch, rubble)
WOOD = M.beam
OAK = M.oak.tinted(.58, .55, .49)
PALE = M.plaster.tinted(1.04, 1.0, .92)
STONE = M.fieldstone.tinted(1.0, .96, .90)
RUBBLE = M.rough_stone.tinted(1.18, 1.03, .84)  # the stone houses: calmer joints than the plinth's
COPE = M.rough_stone.tinted(.74, .69, .61)
THATCH = M.thatch.tinted(.86, .74, .58)
SLATE = M.slate.tinted(1.12, 1.10, 1.06)
CASTLE = M.castle.tinted(1.0, .93, .80)
SAND = M.sandstone.tinted(1.0, 1.0, .97)
ADOBE = M.adobe.tinted(1.0, 1.0, .98)
LOGS = M.logs.tinted(.94, .86, .76)
CLAY = M.clay_tile.tinted(.98, .90, .84)
IRON = M.iron.tinted(.5, .47, .44)
ZUP = (0, 0, 1)
NOW = ['']
PIECES, HIGH = {}, set()


def piece(name, make, high=False):
    PIECES[name] = make
    if high:  # nothing lies under it when its openness is baked
        HIGH.add(name)


# ---- pictures that run on --------------------------------------------------------------------------------------------------
def now():
    return PARTS['in_' + NOW[0]]


def run_on(make, x, y, sp, base=0.0):
    """plaster() throws dice for its picture; here the picture is fixed: u = x / span, v = height / span, so the next cell goes on."""
    p = now()
    n = len(p.uv)
    make()
    du, dv = x / sp - p.uv[n][0], (y + base) / sp - p.uv[n][1]
    p.uv[n:] = [(u + du, v + dv) for u, v in p.uv[n:]]


def wall_face(mat, h0, h1, hole=None, base=0.0, z=0.0, bumpy=.012, x0=-.5, x1=.5):
    run_on(lambda: plaster('z', z, x0, x1, h0, h1, mat, bumpy=bumpy, holes=[hole] if hole else [], step=.5), x0, h0, mat.span, base)


def face(points, mat, z=0.0, base=0.0):
    """One flat piece of wall by its outline (x, h), anticlockwise from the street, its picture running on."""
    sp = mat.span
    add([(x, h, z) for x, h in points], [list(range(len(points)))], [(x / sp, (h + base) / sp) for x, h in points], mat.pick())


def cobbled(h0, h1, n, hole=None, z=0.0, top=None, mat=None):
    """Single stones that stand out of a stone face, never on the ends of the piece."""
    put = []
    for _ in range(n * 30):
        w, h = R.uniform(.17, .34), R.uniform(.12, .20)
        x, y = R.uniform(-.40 + w / 2, .40 - w / 2), R.uniform(h0 + h / 2, h1 - h / 2)
        if hole and hole[0] - .20 < x + w / 2 and x - w / 2 < hole[1] + .20 and hole[2] - .14 < y + h / 2 and y - h / 2 < hole[3] + .22:
            continue
        if top and max(y + h / 2 - top(x - w / 2), y + h / 2 - top(x + w / 2)) > -.12:
            continue
        if any(abs(x - a) < (w + b) / 2 + .02 and abs(y - d) < (h + e) / 2 + .02 for a, d, b, e in put):
            continue
        put.append((x, y, w, h))
        block(x, y, z, w, h, R.uniform(.022, .045) if mat is None else R.uniform(.014, .030), mat)
        if len(put) == n:
            break


def block(x, y, z, w, h, d, mat=None, lean=.012, spot=None):
    """A stone in the wall's face: a front with four slanting edges."""
    mat = mat or STONE
    i = min(.028, w * .18, h * .2) if mat.name == 'fieldstone' or spot else h * .30  # (rubble is worn: broad soft edges)
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    foot = [(x + a * w / 2 + R.uniform(-lean, lean), y + b * h / 2 + R.uniform(-lean, lean)) for a, b in q]
    top = [(p + -a * i, r + -b * i) for (p, r), (a, b) in zip(foot, q)]
    v = [(p, r, z - .004) for p, r in foot] + [(p, r, z + d) for p, r in top]
    fs = [[4, 5, 6, 7]] + [[k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k] for k in range(4)]
    o, sp = (R.random(), R.random()), mat.span * (1.7 if mat.name == 'fieldstone' else 2.4)
    uv = [(p / sp + o[0], r / sp + o[1]) for p, r in foot + top]
    if spot:
        uv = [((p - x) / mat.span + spot[0], (r - y) / mat.span + spot[1]) for p, r in foot + top]
    add(v, fs, [uv[k] for g in fs for k in g], mat.pick(), True)


def round_x(x0, x1, y, z, r, mat, a0=-90, a1=90, n=4, v0=0.0, v1=None, ends=(0, 0), squash=1.0, grain=None):
    """A log or a rounded edge along x: the part of a cylinder from angle a0 to a1 (0 looks to +z, 90 up), its picture running on along x."""
    sp = mat.span
    v1 = v0 + math.radians(a1 - a0) * r / sp if v1 is None else v1
    t = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    v = [(x, y + r * squash * math.sin(a), z + r * math.cos(a)) for x in (x0, x1) for a in t]
    fs = [[i, n + 1 + i, n + 2 + i, i + 1] for i in range(n)]
    vs = [v0 + (v1 - v0) * i / n for i in range(n + 1)]
    uv = [q for i in range(n) for q in ((x0 / sp, vs[i]), (x1 / sp, vs[i]), (x1 / sp, vs[i + 1]), (x0 / sp, vs[i + 1]))]
    add(v, fs, uv, mat.pick() if grain is None else grain.pick(), True)
    for k, e in enumerate(ends):
        if e:
            c = [v[k * (n + 1) + i] for i in range(n + 1)]
            c = c if k else c[::-1]
            add(c, [list(range(n + 1))], [(q[2] * .5, q[1] * .5) for q in c], END_GRAIN.pick())


def log_end(axis, a, b, y, at, r):
    """A whole log from a to b along x (or z), sawn at both ends."""
    n = 7
    t = [2 * math.pi * i / n + .2 for i in range(n)]
    put = (lambda s, h, d: (s, y + h, at + d)) if axis == 'x' else (lambda s, h, d: (at - d, y + h, s))
    v = [put(s, r * math.sin(q), r * math.cos(q)) for s in (a, b) for q in t]
    o = R.random()
    fs = [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
    add(v, fs, [q for i in range(n) for q in ((a / 1.6 + o, .02 + .03 * i), (b / 1.6 + o, .02 + .03 * i), (b / 1.6 + o, .05 + .03 * i), (a / 1.6 + o, .05 + .03 * i))], LOGS.pick(), True)
    for k in (0, 1):
        c = v[k * n:k * n + n]
        c = c if k else c[::-1]
        u = 2 if axis == 'x' else 0
        add(c, [list(range(n))], [(q[u] * .5 + o, q[1] * .5) for q in c], END_GRAIN.pick())


END_GRAIN = M.oak.tinted(1.0, 1.0, .92)


def quoins(h0, h1, reach=(.34, .22), out=.045, x=0.0, z=0.0, n=None, mat=None):
    """The corner stones of a wall, long and short in turn, on both faces."""
    n = n or max(2, round((h1 - h0) / .27))
    s = (h1 - h0) / n
    for i in range(n):
        a, b = reach if i % 2 else reach[::-1]
        obox((x + out - a / 2, h0 + (i + .5) * s, z + out - b / 2), (a + R.uniform(-.02, .02), s - .016, b), mat or M.rough_stone.tinted(1.02, .97, .90), R.uniform(-1.5, 1.5) if not mat else 0, grain='x')


# ---- walls: one class per style ---------------------------------------------------------------------------------------------
class Timber:
    name, wooden, skin_mat, stair, bracket = 'timber', True, PALE, 'wood', 'joists'

    def skin(self, h0, h1, rails=(), hole=None, base=0.0, brace=0, stud=()):
        wall_face(PALE, h0, h1, hole, base)
        beam((-.5, h0, .02), (-.5, h1 - .10, .02), .17, .14, WOOD, sag=0, up=ZUP)
        beam((-.5, h1 - .20, .0), (.5, h1 - .20, .0), .15, .19, WOOD, sag=0, ends=False)
        for y in rails:
            beam((-.5, y, .02), (.5, y, .02), .12, .12, WOOD, sag=0, ends=False)
        for x, a, b in stud:
            beam((x, a, .018), (x + R.uniform(-.012, .012), b, .018), .12, .12, WOOD, sag=0, up=ZUP)
        if brace:
            lo, hi = (rails[-1] if rails else h0) + .04, h1 - .28
            beam((-.41 * brace, lo, .015), (.42 * brace, hi, .015), .10, .12, WOOD, sag=.014, up=ZUP)

    def plain(self, k, h0, h1, base):
        r = RAIL if h0 else 1.02
        if k == 0:
            self.skin(h0, h1, (r,), base=base)
        elif k == 1:
            self.skin(h0, h1, (r,), base=base, stud=((.02, h0, r),))
        elif k == 2:
            self.skin(h0, h1, (r,), base=base, brace=1)
            beam((-.42, h0 + .06, .015), (.12, r - .06, .015), .09, .11, WOOD, sag=.012, up=ZUP)
        else:
            self.skin(h0, h1, (r,), base=base, brace=-1)

    def opening(self, h0, h1, low, w, h, base, curtain):
        """A window as wide as the posts leave room for."""
        self.skin(h0, h1, (), (-w / 2 - .02, w / 2 + .02, low - .02, low + h + .02), base)
        window('z', 0, .0, low, w, h, 'B', WOOD, (3, 4), curtain=curtain)
        for x in (-.18, .20) if low - h0 > .3 else ():
            beam((x, h0, .015), (x, low - .10, .015), .10, .11, WOOD, sag=0, up=ZUP)

    def corner(self, h0, h1):
        beam((0, h0 - (.16 if not h0 else 0), 0), (0, h1 - .15, 0), .22, .22, WOOD, sag=.004)

    def corner_in(self, h0, h1):
        beam((.06, h0, .06), (.06, h1, .06), .14, .14, WOOD, sag=0)

    def door_case(self):
        self.skin(0, G, (), (-.40, .40, 0, 1.92))
        for x in (-.43, .43):
            beam((x, 0, .05), (x, 1.98, .05), .12, .16, WOOD, sag=0, up=ZUP)
        beam((-.54, 1.99, .06), (.54, 1.99, .06), .18, .16, WOOD, sag=.006)

    def gable(self, m, p, shape):
        """shape 'up' is high on the left, 'dn' high on the right, 'pk' has the ridge in its middle, 'flat' ends level."""
        cut, foot = .10, -m * p - .02
        line = {'up': [(.5, 0), (-.5, p)], 'dn': [(.5, p), (-.5, 0)], 'pk': [(.5, 0), (0, p / 2), (-.5, 0)], 'flat': [(.5, 0), (-.5, 0)]}[shape]
        self.gable_face([(-.5, foot), (.5, foot)] + [(x, h - cut) for x, h in line], m, p, shape)

    def gable_face(self, outline, m, p, shape):
        foot = outline[0][1]
        face([q for i, q in enumerate(outline) if m or q[1] > foot + .01 or i < 2], PALE)
        left = {'up': p, 'dn': 0, 'pk': 0, 'flat': 0}[shape]
        if left or m:
            beam((-.5, foot, .02), (-.5, left - .12, .02), .17, .14, WOOD, sag=0, up=ZUP)
        for j in range(m):
            beam((-.5, -j * p - .02, .02), (.5, -j * p - .02, .02), .12, .13, WOOD, sag=0, ends=False)
        if shape == 'pk':
            beam((0, 0, .02), (0, p / 2 - .12, .02), .12, .12, WOOD, sag=0, up=ZUP)
        line = outline[2:]
        for (x0, h0), (x1, h1) in zip(line, line[1:]):
            beam((x0, h0 - .05, .03), (x1, h1 - .05, .03), .12, .14, WOOD, sag=0, up=ZUP, ends=False)
        lit = m >= 1 and shape != 'flat' and (m == 1 or shape == 'pk')
        if lit:
            window('z', 0, .0, -p + .20, .48, .58 * p, 'B', WOOD, (2, 3), curtain=.3)
        for j in range(1 if lit else 0, m):
            s = 1 if (j + (shape == 'dn')) % 2 else -1
            beam((-.40 * s, -(j + 1) * p + .06, .015), (.41 * s, -j * p - .10, .015), .10, .11, WOOD, sag=.014, up=ZUP)

    def inside(self, kind):
        wall_face(M.plaster.tinted(1.0, .93, .82), .10, G, (-.40, .40, .1, 1.92) if kind == 'door' else None)
        for i in range(4):  # boards to the height of a chair
            if kind != 'door':
                beam((-.375 + i * .25, .10, .025), (-.375 + i * .25, .92, .025), .244, .04, M.planks_old.tinted(.72, .58, .46), sag=0, up=ZUP)
        if kind != 'door':
            beam((-.5, .95, .04), (.5, .95, .04), .09, .07, WOOD, sag=0, ends=False)
            beam((-.5, .06, .03), (.5, .06, .03), .09, .13, WOOD, sag=0, ends=False)
        beam((-.5, .10, .04), (-.5, G, .04), .15, .13, WOOD, sag=0, up=ZUP)
        beam((-.5, G - .09, .05), (.5, G - .09, .05), .18, .18, WOOD, sag=0, ends=False)

    def jetty(self, x0, x1):
        beam((x0, G - .02, .10), (x1, G - .02, .10), .22, .18, WOOD, sag=0, ends=x0 > -.5 or x1 < .5)

    def jetty_corner(self):
        beam((-.02, G - .02, .10), (.20, G - .02, .10), .22, .20, WOOD, sag=0)
        beam((.10, G - .02, -.02), (.10, G - .02, .20), .22, .20, WOOD, sag=0)

    def plinth(self, k):
        plinth(k, STONE)

    def plinth_corner(self):
        plinth_corner()

    def plinth_corner_in(self):
        plinth_corner_in()

    def stub(self, kind):
        stub(self, kind)


class Fieldstone(Timber):
    name, wooden, skin_mat, stair, bracket = 'fieldstone', False, RUBBLE, 'stone', ''
    wall, cope, trim = RUBBLE, COPE, None

    def rough(self, h0, h1, n, hole=None, z=0.0, top=None, base=0.0):
        cobbled(h0, h1, n, hole, z, top, self.wall)

    def lintel(self, w, y, h=.18):
        beam((-w, y, .02), (w - .02, y, .02), h - .02, h, OAK, sag=.006)

    def skin(self, h0, h1, hole=None, base=0.0, n=9):
        wall_face(self.wall, h0, h1, hole, base, bumpy=.010)
        self.rough(h0 + .02, h1 - .10, n, hole, base=base)

    def plain(self, k, h0, h1, base):
        self.skin(h0, h1, None, base, 9 + k % 2 * 2)

    def opening(self, h0, h1, low, w, h, base, curtain):
        hole = (-w / 2 - .02, w / 2 + .02, low - .02, low + h + .02)
        self.skin(h0, h1, hole, base, 3)
        window('z', -.06, .0, low, w, h, 'B', WOOD, (3, 4) if w > .6 else (2, 3), curtain=curtain)
        self.jambs(w, low, low + h, max(2, round(h / .34)))
        self.lintel(min(.49, w / 2 + .17), low + h + .12)
        box(-w / 2 - .10, low - .15, -.08, w / 2 + .10, low - .04, .11, self.cope, 'x')

    def jambs(self, w, y0, y1, n):
        for s in (-1, 1):
            for i in range(n):
                a = (.17, .11)[(i + (s > 0)) % 2]
                h = (y1 - y0 + .04) / n
                obox((s * (w / 2 + .03 + a / 2), y0 - .02 + (i + .5) * h, -.02), (a, h - .012, .15), self.trim or M.rough_stone.tinted(1.02, .97, .90), grain='x')

    def corner(self, h0, h1):
        quoins(h0 - (.10 if not h0 else 0), h1 - .10, mat=self.trim)

    def corner_in(self, h0, h1):
        beam((.02, h0, .02), (.02, h1, .02), .06, .06, M.mortar.tinted(.42, .38, .34), sag=0)

    def door_case(self):
        self.skin(0, G, (-.40, .40, 0, 1.92), 0, 0)
        self.jambs(.76, .02, 1.94, 6)
        self.lintel(.50, 2.06, .24)

    def gable_face(self, outline, m, p, shape):
        foot = outline[0][1]
        lit = m >= 1 and shape != 'flat' and (m == 1 or shape == 'pk')
        hole = (-.26, .26, -p + .20, -p + .20 + .58 * p) if lit else None
        q = [v for i, v in enumerate(outline) if m or v[1] > foot + .01 or i < 2]
        face(q, self.wall, base=m * p + G)
        line = sorted(outline[2:])
        top = lambda x: np.interp(x, [a for a, _ in line], [b for _, b in line])
        if m:
            self.rough(foot + .04, max(b for _, b in line), 5 * m + 1, hole, top=top, base=m * p + G)
        if lit:
            window('z', .0, .0, hole[2] + .02, .46, .58 * p - .04, 'B', WOOD, (2, 3), curtain=.3)
            self.lintel(.38, hole[3] + .09, .15)
            box(-.34, hole[2] - .12, -.02, .34, hole[2] - .02, .12, self.cope, 'x')

    def inside(self, kind):
        wall_face(M.plaster.tinted(1.02, .99, .93), .10, G, (-.40, .40, .1, 1.92) if kind == 'door' else None)
        if kind != 'door':
            t = self.wall.tint
            wall_face(self.wall.tinted(t[0] * .73, t[1] * .78, t[2] * .86) if self.name == 'fieldstone' else self.wall, 0, .86, None, z=.04, bumpy=.006)
            self.rough(.06, .84, 4, z=.04)
            box(-.5, .86, .0, .5, .92, .09, OAK, 'x')
        beam((-.5, G - .09, .05), (.5, G - .09, .05), .18, .18, WOOD, sag=0, ends=False)

    def jetty(self, x0, x1):
        box(x0, G - .10, -.02, x1, G + .04, .12, self.cope, 'x')
        for x in (-.25, .25):
            if x0 - .01 < x < x1 + .01:
                obox((x, G - .17, .05), (.14, .15, .14), self.trim or M.rough_stone.tinted(1.0, .95, .88), taper=1.15)

    def jetty_corner(self):
        box(-.02, G - .10, -.02, .125, G + .04, .125, self.cope, 'x')

    def plinth(self, k):
        t = self.wall.tint
        mat = self.wall.tinted(.93, .84, .72) if self.name == 'fieldstone' else self.wall.tinted(t[0] * .88, t[1] * .84, t[2] * .80)
        wall_face(mat, 0, FOOT - .04, z=.08, bumpy=.008)
        self.rough(.02, FOOT - .07, 5 + k, z=.08)
        box(-.5, FOOT - .06, -.06, .5, FOOT + .02, .15, self.cope, 'x')

    def plinth_corner(self):
        quoins(0, FOOT - .05, (.40, .26), .125, n=2, mat=self.trim)
        box(-.17, FOOT - .06, -.17, .165, FOOT + .025, .165, self.cope, 'x')

    def plinth_corner_in(self):
        plinth_corner_in(self.cope)

    # a flat roof's low wall
    deck = (M.flagstone.tinted(.37, .35, .31), 1 / 3)

    def parapet(self, k):
        """A low wall over the storey, its outer face at z = 0 looking to the street."""
        t = self.wall.tint
        wall_face(self.wall, -.04, .46, base=2.4, bumpy=.006)
        self.rough(.0, .42, 4 + k)
        dark = self.wall.tinted(t[0] * .72, t[1] * .74, t[2] * .80)
        box(-.5, .0, -.24, .5, .455, -.02, dark, 'x')
        self.crown(k, -.27, .05)
        box(-.5, -.10, -.02, .5, -.02, .07, self.cope, 'x')
        if k == 1:  # a spout for the rain
            beam((0, .06, -.05), (0, .02, .30), .11, .08, self.trim or M.rough_stone, sag=0)

    def crown(self, k, z0, z1):
        """The top of the low wall, its stones not all at one height, one or two lost."""
        x = -.5
        while x < .5 - 1e-6:
            e = min(x + R.uniform(.20, .34), .5)
            e = .5 if .5 - e < .12 else e
            end = x < -.49 or e > .49
            if end or R.random() > .3:
                h = .53 if end else R.choice((.53, .56, .60))
                box(x + .004, .45, z0 + (0 if end else R.uniform(0, .02)), e - .004, h, z1 - (0 if end else R.uniform(0, .03)), self.cope, 'x')
            x = e

    def parapet_back(self, k):
        """The far wall: its inner face looks to +z, into the roof."""
        t = self.wall.tint
        wall_face(self.wall.tinted(t[0] * .85, t[1] * .87, t[2] * .90), -.02, .46, base=2.4, z=.24, bumpy=.006)
        self.rough(.0, .42, 3 + k, z=.24)
        self.crown(k, -.05, .27)

    def pier(self):
        """The corner of the low wall; it stands on the outline's corner and serves all four."""
        t = self.wall.tint
        quoins(-.06, .60, (.36, .30), .05, n=3, mat=self.trim)
        box(-.30, -.06, -.30, .0, .60, .0, self.wall.tinted(t[0] * .75, t[1] * .78, t[2] * .84))
        box(-.36, .60, -.36, .09, .69, .09, self.cope, 'x')
        lathe([(.10, 0), (.12, .07), (.07, .17), (.01, .21)], (-.135, .69, -.135), self.trim or M.rough_stone, 8)

    def parapet_inner(self):
        box(-.10, -.04, -.10, .06, .53, .06, self.cope, 'h')


class Sandstone(Fieldstone):
    """Cut blocks in courses of 0.4; everything round the openings is of the same stone, cut finer."""
    name, skin_mat = 'sandstone', SAND
    wall, cope, trim = SAND, M.sandstone.tinted(.74, .69, .60), M.sandstone.tinted(1.0, .98, .92)
    spot = (.617, .5)  # the middle of one stone in the picture, so a block shows no joint
    deck = (M.terracotta.tinted(.50, .44, .38), .5)

    def rough(self, h0, h1, n, hole=None, z=0.0, top=None, base=0.0):
        """Blocks that stand out a finger, in the courses of the picture."""
        n = max(1, n // 3)
        rows = [k * .4 - base for k in range(-20, 40) if k * .4 - base >= h0 - .03 and (k + 1) * .4 - base <= h1 + .04]
        put = []
        for _ in range(n * 30):
            if not rows or len(put) == n:
                break
            y, w = R.choice(rows), R.uniform(.34, .56)
            x = R.uniform(-.46 + w / 2, .46 - w / 2)
            if hole and hole[0] - .20 < x + w / 2 and x - w / 2 < hole[1] + .20 and hole[2] - .14 < y + .4 and y < hole[3] + .22:
                continue
            if top and max(y + .4 - top(x - w / 2), y + .4 - top(x + w / 2)) > -.06:
                continue
            if any(y == b and abs(x - a) < (w + c) / 2 + .03 for a, b, c in put):
                continue
            put.append((x, y, w))
            block(x, y + .2, z, w, .372, R.uniform(.014, .028), self.wall, .004, self.spot)

    def lintel(self, w, y, h=.18):
        """A flat arch: two long stones and the one that locks them."""
        for q in (-1, 1):
            obox((q * (w - .02) / 2, y, .02), (w - .06, h, .15), self.trim, grain='x')
        obox((0, y + .02, .035), (.15, h + .07, .17), self.trim, taper=1.25)

    def corner(self, h0, h1):
        n = round((h1 - h0) / .4)
        quoins(h0 - (.10 if not h0 else 0), h1 - .10, (.44, .27), n=n, mat=self.trim)

    def jetty(self, x0, x1):
        """A moulded band."""
        box(x0, G - .02, -.02, x1, G + .06, .13, self.cope, 'x')
        box(x0, G - .10, -.02, x1, G - .02, .075, self.trim, 'x')

    def jetty_corner(self):
        box(-.02, G - .02, -.02, .135, G + .06, .135, self.cope, 'x'), box(-.02, G - .10, -.02, .08, G - .02, .08, self.trim, 'x')


class Castlestone(Sandstone):
    name, skin_mat = 'castlestone', CASTLE
    wall, cope, trim = CASTLE, M.castle.tinted(.88, .81, .70), M.castle.tinted(1.0, .95, .84)
    spot = (.535, .1)
    deck = Fieldstone.deck

    def plain(self, k, h0, h1, base):
        self.skin(h0, h1, None, base, 9 + k % 2 * 4)

    def crown(self, k, z0, z1):
        """Battlements."""
        t = self.wall.tint
        box(-.5, .45, z0, .5, .50, z1, self.cope, 'x')
        box(-.27, .50, z0 + .04, .27, .84, z1 - .05, self.wall.tinted(t[0] * .90, t[1] * .90, t[2] * .90), 'x')
        box(-.30, .84, z0 + .01, .30, .91, z1 - .02, self.cope, 'x')

    def inside(self, kind):
        """Bare stone to the ceiling."""
        wall_face(self.wall, .0, G, (-.40, .40, .0, 1.92) if kind == 'door' else None)
        if kind != 'door':
            self.rough(.06, G - .3, 6, (-.36, .36, 1.0, 2.0) if kind == 'window' else None)
        beam((-.5, G - .09, .05), (.5, G - .09, .05), .18, .18, WOOD, sag=0, ends=False)


class Adobe(Fieldstone):
    """Thick walls of clay, every edge round, windows deep in them, the roof's beams coming through."""
    name, skin_mat, bracket = 'adobe', ADOBE, 'vigas'
    wall, cope, trim = ADOBE, M.adobe.tinted(.90, .86, .80), M.adobe.tinted(.96, .94, .90)
    deck = (M.flat_roof.tinted(.60, .53, .45), 1 / 3)

    def rough(self, h0, h1, n, hole=None, z=0.0, top=None, base=0.0):
        """Where the coat has come off, the bricks of clay show."""
        if n % 4 != 3 or hole or top or h1 - h0 < 1:
            return
        x, y = R.uniform(-.12, .10), R.uniform(h0 + .25, h0 + .55)
        for j in range(3):
            for i in range(2 if j != 1 else 1):
                w = R.uniform(.20, .25)
                block(x + (i - (.5 if j != 1 else .1)) * .27, y + j * .135, z, w, .12, .010, M.adobe.tinted(.74, .62, .50), .008, (.2, .82))

    def skin(self, h0, h1, hole=None, base=0.0, n=9):
        wall_face(self.wall, h0, h1, hole, base, bumpy=.028)
        self.rough(h0 + .02, h1 - .10, n, hole)

    def plain(self, k, h0, h1, base):
        self.skin(h0, h1, None, base, 11 if k == 3 else 0)

    def reveal(self, a, b, lo, hi, d=.14):
        """The four faces of a deep opening."""
        m, dark = self.wall, self.wall.tinted(*[t * .82 for t in self.wall.tint])
        flat([(a, lo, 0), (b, lo, 0), (b, lo, -d), (a, lo, -d)], m), flat([(a, lo, 0), (a, lo, -d), (a, hi, -d), (a, hi, 0)], dark), flat([(b, lo, -d), (b, lo, 0), (b, hi, 0), (b, hi, -d)], dark)

    def lintel(self, w, y, h=.18):
        beam((-w + .03, y, -.03), (w - .03, y, -.03), .15, h - .03, OAK, sag=.008)

    def opening(self, h0, h1, low, w, h, base, curtain):
        self.skin(h0, h1, (-w / 2 - .02, w / 2 + .02, low - .02, low + h + .02), base, 0)
        self.reveal(-w / 2 - .02, w / 2 + .02, low - .02, low + h + .02)
        window('z', -.13, .0, low, w, h, 'B', WOOD, (3, 4) if w > .6 else (2, 3), curtain=curtain)
        self.lintel(min(.52, w / 2 + .19), low + h + .09)
        round_x(-w / 2 - .08, w / 2 + .08, low - .06, -.02, .07, self.cope, -90, 90, 3, ends=(1, 1))

    def jambs(self, w, y0, y1, n):
        for q in (-1, 1):
            beam((q * (w / 2 + .05), y0, .0), (q * (w / 2 + .05), y1, .0), .10, .10, OAK, sag=0, up=ZUP)

    def corner(self, h0, h1):
        lathe([(.16, h0 - (.10 if not h0 else 0)), (.155, h1 - .05)], (-.115, 0, -.115), self.trim, 12, cap=False)

    def corner_in(self, h0, h1):
        lathe([(.05, h0), (.05, h1)], (.01, 0, .01), self.wall.tinted(*[t * .8 for t in self.wall.tint]), 6, cap=False)

    def door_case(self):
        self.skin(0, G, (-.40, .40, 0, 1.92), 0, 0)
        self.jambs(.72, 0, 1.94, 1)
        self.lintel(.58, 2.02, .22)

    def gable_face(self, outline, m, p, shape):
        super().gable_face(outline, m, p, shape)

    def inside(self, kind):
        wall_face(M.plaster.tinted(1.0, .96, .88), .0, G, (-.40, .40, .0, 1.92) if kind == 'door' else None, bumpy=.02)
        for x in (-.25, .25):  # beams of the ceiling
            log_end('z', -.05, .16, G - .12, x, .065)

    def jetty(self, x0, x1):
        round_x(x0, x1, G - .02, .0, .075, self.cope, -80, 90, 3)

    def jetty_corner(self):
        lathe([(.12, G - .09), (.15, G - .02), (.10, G + .05)], (-.06, 0, -.06), self.cope, 10)

    def plinth(self, k):
        """The foot of the wall, thicker, where the rain splashes."""
        mat = self.trim.tinted(.86, .81, .74)
        wall_face(mat, 0, FOOT - .10, z=.09, bumpy=.012)
        sp = mat.span
        add([(-.5, FOOT - .10, .09), (.5, FOOT - .10, .09), (.5, FOOT + .04, .0), (-.5, FOOT + .04, .0)], [[0, 1, 2, 3]], [(x / sp, y / sp) for x, y in ((-.5, .4), (.5, .4), (.5, .56), (-.5, .56))], mat.pick(), True)

    def plinth_corner(self):
        lathe([(.245, 0), (.24, FOOT - .10), (.155, FOOT + .05)], (-.115, 0, -.115), self.trim.tinted(.86, .81, .74), 12, cap=False)

    def plinth_corner_in(self):
        lathe([(.11, 0), (.11, FOOT - .10), (.03, FOOT + .04)], (.02, 0, .02), self.trim.tinted(.80, .75, .68), 8, cap=False)

    def parapet(self, k):
        wall_face(self.wall, -.04, .40, base=2.4, bumpy=.02)
        round_x(-.5, .5, .40, -.12, .12, self.wall, 0, 180, 5)
        box(-.5, .0, -.24, .5, .40, -.03, self.trim, 'x')
        if k == 1:  # a hollowed log lets the rain out
            log_end('z', -.10, .34, .09, 0, .06)

    def parapet_back(self, k):
        wall_face(self.trim, -.02, .40, base=2.4, z=.24, bumpy=.02)
        round_x(-.5, .5, .40, .12, .12, self.wall, 0, 180, 5)

    def pier(self):
        lathe([(.21, -.06), (.20, .42), (.17, .54), (.09, .61), (.0, .63)], (-.12, 0, -.12), self.wall, 12)

    def parapet_inner(self):
        lathe([(.13, -.04), (.13, .42), (.08, .50), (0, .53)], (-.03, 0, -.03), self.wall, 10)


class Log(Timber):
    """Round logs laid tight, seven to a storey; at the corners they cross and show their sawn ends."""
    name, skin_mat = 'log', M.planks_old.tinted(.80, .66, .52)
    STRIP = (.119, .374, .625, .886)  # the logs of the picture, from its foot

    def logs(self, h0, n, d, hole=None, top=None, mat=LOGS, facets=3):
        for j in range(n):
            y = h0 + (j + .5) * d
            a, b = -.5, .5
            if top:  # under a slope: as far as the slope lets it
                xs = [x for x in np.linspace(-.5, .5, 81) if top(x) > y + d * .10]
                if not xs or xs[-1] - xs[0] < .05:
                    continue
                a, b = xs[0], xs[-1]
            parts = [(a, b)]
            if hole and hole[2] < y < hole[3]:
                parts = [(a, min(b, hole[0])), (max(a, hole[1]), b)]
            for x0, x1 in parts:
                if x1 - x0 > .02:
                    v = self.STRIP[j % 4]
                    round_x(x0, x1, y, -.10, d / 2, mat, -90, 90, facets, v - .10, v + .10, (bool(top) and x0 > -.49, bool(top) and x1 < .49))

    def skin(self, h0, h1, rails=(), hole=None, base=0.0, brace=0, stud=()):
        n = round((h1 - h0) / .27)
        self.logs(h0, n, (h1 - h0) / n, hole)

    def plain(self, k, h0, h1, base):
        self.skin(h0, h1)
        n = round((h1 - h0) / .27)
        d = (h1 - h0) / n
        for j in ((), (2, 5), (4,), (1, 6))[k]:  # where two logs of a course meet, or a branch was
            x = R.uniform(-.3, .3)
            if k == 2:
                lathe([(.05, 0), (.035, .07)], (x, h0 + (j + .5) * d, .02), LOGS.tinted(.8, .66, .52), 6, 0, 90)
            else:
                round_x(x, x + .014, h0 + (j + .5) * d, -.10, d / 2 + .002, M.beam.tinted(.3, .26, .22), -88, 88, 4)

    def frame(self, a, b, lo, hi, sill=True):
        for x in (a - .03, b + .03):
            beam((x, lo - .04, .0), (x, hi + .04, .0), .12, .16, WOOD, sag=0, up=ZUP)
        beam((a - .12, hi + .07, .02), (b + .12, hi + .07, .02), .17, .16, WOOD, sag=.004)
        if sill:
            beam((a - .11, lo - .07, .02), (b + .11, lo - .07, .02), .18, .10, WOOD, sag=0)

    def opening(self, h0, h1, low, w, h, base, curtain):
        self.skin(h0, h1, (), (-w / 2 - .02, w / 2 + .02, low - .06, low + h + .06))
        flat([(-w / 2 - .1, low - .1, -.09), (w / 2 + .1, low - .1, -.09), (w / 2 + .1, low + h + .14, -.09), (-w / 2 - .1, low + h + .14, -.09)], M.beam.tinted(.3, .27, .24))
        window('z', -.03, .0, low, w, h, 'B', WOOD, (3, 4), curtain=curtain)
        self.frame(-w / 2, w / 2, low, low + h)

    def corner(self, h0, h1):
        n = round((h1 - h0) / .27)
        d = (h1 - h0) / n
        for j in range(n):
            log_end('x' if j % 2 else 'z', -.30, .27, h0 + (j + .5) * d, -.055 if j % 2 else -.055, d / 2 * 1.01)

    def corner_in(self, h0, h1):
        beam((.0, h0, .0), (.0, h1, .0), .16, .16, WOOD, sag=0)

    def door_case(self):
        self.skin(0, G, (), (-.42, .42, -.1, 1.98))
        self.frame(-.40, .40, .04, 1.90, False)

    def gable_face(self, outline, m, p, shape):
        foot = outline[0][1]
        lit = m >= 1 and shape != 'flat' and (m == 1 or shape == 'pk')
        hole = (-.28, .28, -p + .16, -p + .24 + .58 * p) if lit else None
        q = [v for i, v in enumerate(outline) if m or v[1] > foot + .01 or i < 2]
        face(q, M.beam.tinted(.34, .30, .26), z=-.10)
        line = sorted(outline[2:])
        top = lambda x: np.interp(x, [a for a, _ in line], [b for _, b in line])
        self.logs(-m * p, 4 * (m + 1), p / 4, hole, top)
        if lit:
            window('z', -.02, .0, -p + .20, .48, .58 * p, 'B', WOOD, (2, 3), curtain=.3)
            self.frame(-.24, .24, -p + .20, -p + .20 + .58 * p)

    def inside(self, kind):
        self.logs(.05, 9, (G - .05) / 9, (-.42, .42, -.1, 1.98) if kind == 'door' else (-.34, .34, 1.08, 1.98) if kind == 'window' else None, mat=M.logs.tinted(1.0, .90, .76), facets=3)
        beam((-.5, .06, .0), (.5, .06, .0), .10, .13, WOOD, sag=0, ends=False)
        beam((-.5, G - .09, .03), (.5, G - .09, .03), .18, .18, WOOD, sag=0, ends=False)


STYLES = {s.name: s for s in (Timber(), Fieldstone(), Sandstone(), Castlestone(), Adobe(), Log())}


def leaf(x, turn, z=.02):
    a = math.radians(turn)
    p = lambda u, y, d=0: (x + math.cos(a) * u + math.sin(a) * d, y, z - math.sin(a) * u + math.cos(a) * d)
    for i in range(4):
        beam(p(.10 + i * .197, .12), p(.10 + i * .197, 1.88 - .01 * (i % 2)), .188, .05, M.oak.tinted(.74, .66, .54), sag=0, up=(math.sin(a), 0, math.cos(a)))
    for y in (.40, 1.55):
        beam(p(.02, y, .035), p(.70, y, .035), .02, .06, M.iron, sag=0)
    rock(p(.70, 1.0, .06), .06, M.brass)


def door(st, turn):
    st.door_case()
    if turn:  # the lit room behind the open leaf
        flat([(-.40, .02, -.12), (.40, .02, -.12), (.40, 1.92, -.12), (-.40, 1.92, -.12)], glow('B', level=.16))
    else:
        flat([(-.40, .02, -.02), (.40, .02, -.02), (.40, 1.92, -.02), (-.40, 1.92, -.02)], WOOD.tinted(.4, .4, .4))
    flat([(-.40, .10, .12), (.40, .10, .12), (.40, .10, -.12), (-.40, .10, -.12)], M.rough_stone)
    leaf(-.40, turn)


def plinth(k, mat):
    wall_face(mat, 0, FOOT - .04, z=.08, bumpy=.008)
    cobbled(.02, FOOT - .07, 5 + k, z=.08, mat=mat)
    box(-.5, FOOT - .06, -.06, .5, FOOT + .02, .15, COPE, 'x')


def plinth_corner():
    quoins(0, FOOT - .05, (.40, .26), .125, n=2)
    box(-.17, FOOT - .06, -.17, .165, FOOT + .025, .165, COPE, 'x')


def plinth_corner_in(cope=COPE):
    beam((.10, 0, .10), (.10, FOOT - .05, .10), .08, .08, M.mortar.tinted(.42, .38, .34), sag=0)
    box(.0, FOOT - .06, .0, .16, FOOT + .015, .16, cope, 'x')


def stub(st, kind):
    if kind == 'door':
        flat([(-.5, .03, .30), (.5, .03, .30), (.5, .03, -.12), (-.5, .03, -.12)], M.rough_stone)
        for s in (-1, 1):
            if st.wooden:
                beam((s * .45, 0, 0), (s * .45, .36, 0), .14, .22, WOOD, sag=0)
            else:
                obox((s * .44, .18, 0), (.16, .36, .26), st.trim or M.rough_stone.tinted(1.02, .97, .90))
        return
    own = not st.wooden and st.name != 'fieldstone'
    wall_face(st.wall if own else STONE, 0, .30, z=.10, bumpy=.006)
    if own:
        st.rough(.02, .28, 3 if kind == 'a' else 4, z=.10)
    else:
        cobbled(.02, .28, 3 if kind == 'a' else 4, z=.10)
    box(-.5, .28, -.12, .5, .36, .14, OAK if st.wooden else st.cope, 'x')


def step_end(st, high):
    """In the opened view a low wall that meets a full one goes up to it in steps. high = -1: the full wall is on the left."""
    if st.name == 'log':
        d = (G - FOOT) / 7
        for j in range(8):
            y = FOOT + (j - .5) * d
            e = (.5, .5, .40, .26, .10, -.04, -.18, -.30)[j]
            v = st.STRIP[j % 4]
            x0, x1 = (-.5, e) if high < 0 else (-e, .5)
            round_x(x0, x1, y, -.10, d / 2, LOGS, -90, 200, 6, v - .10, v + .14, (high > 0 and e < .5, high < 0 and e < .5))
        return
    t = st.skin_mat.tint
    cut = st.skin_mat.tinted(t[0] * .80, t[1] * .80, t[2] * .80)
    for k, (a, b, h) in enumerate(((-.5, -.32, 2.02), (-.32, -.12, 1.52), (-.12, .10, 1.10), (.10, .30, .76), (.30, .5, .52))):
        x0, x1 = (a, b) if high < 0 else (-b, -a)
        box(x0, 0, -.20, x1, h, -.004, cut, 'x')
        face([(x0, 0), (x1, 0), (x1, h), (x0, h)], st.skin_mat)
        if st.name != 'adobe':
            box(x0 - .012, h, -.22, x1 + .012, h + (.05 if st.wooden else .09), .03, OAK if st.wooden else st.cope, 'x')


def upper_door(st):
    """The way out to a balcony: a glazed door."""
    st.opening(0, UP, .10, .72, 1.70, G, 0)
    z = {'adobe': -.12, 'timber': .02, 'log': .0}.get(st.name, -.05)
    for i in range(3):
        beam((-.24 + i * .24, .10, z + .04), (-.24 + i * .24, .74, z + .04), .23, .04, OAK, sag=0, up=ZUP)
    beam((-.35, .77, z + .06), (.35, .77, z + .06), .06, .07, WOOD, sag=0)
    beam((0, .74, z + .05), (0, 1.80, z + .05), .06, .08, WOOD, sag=0, up=ZUP)


def buttress(st):
    """A plain wall with a pier leaning against it."""
    st.skin(FOOT, G, None, 0, 0)
    w, m = .24, st.trim or st.wall
    sp = m.span
    pts = [(.40, 0), (.36, .62), (.27, .70), (.24, 1.45), (.03, 1.78)]  # its profile (out, up)
    for (d0, h0), (d1, h1) in zip(pts, pts[1:]):
        lean = (d0 - d1) / (h1 - h0) > .5
        add([(-w, h0, d0), (w, h0, d0), (w, h1, d1), (-w, h1, d1)], [[0, 1, 2, 3]], [(-w / sp, h0 / sp), (w / sp, h0 / sp), (w / sp, h1 / sp), (-w / sp, h1 / sp)], (st.cope if lean else m).pick(), st.name == 'adobe')
        for q in (-1, 1):
            v = [(q * w, h0, d0), (q * w, h0, 0), (q * w, h1, 0), (q * w, h1, d1)]
            add(v if q > 0 else v[::-1], [[0, 1, 2, 3]], [(z / sp, h / sp) for _, h, z in (v if q > 0 else v[::-1])], m.pick())


# ---- shops that stand open (GUIDE.md 1, 2026-12-23) -----------------------------------------------------------------------------
def shop(st, open_):
    """The cell beside a shop's door: a counter to the street under a raised shutter, the lit shop behind it. Closed: the shutter down."""
    a, b, lo, hi = -.41, .41, .92, 2.02
    hole = (a, b, lo, hi)
    if st.wooden:
        st.skin(FOOT, G, (), hole)
        for x in (a - .03, b + .03):
            beam((x, lo - .04, .04), (x, hi + .04, .04), .10, .13, WOOD, sag=0, up=ZUP)
        beam((-.5, hi + .06, .05), (.5, hi + .06, .05), .14, .14, WOOD, sag=.004, ends=False)
        for i in range(4):
            beam((-.31 + i * .207, FOOT + .02, .03), (-.31 + i * .207, lo - .05, .03), .196, .04, M.planks_old.tinted(.70, .56, .42), sag=0, up=ZUP)
    else:
        st.skin(FOOT, G, hole, 0, 0)
        st.rough(FOOT + .02, lo - .08, 3)
        st.jambs(.80, lo, hi, 5)
        st.lintel(.50, hi + .11)
    if not open_:
        for i in range(4):
            beam((-.31 + i * .207, lo + .02, .045), (-.31 + i * .207, hi, .045), .198, .045, OAK.tinted(.62, .50, .36), sag=0, up=ZUP)
        for y in (lo + .2, hi - .22):
            beam((a + .02, y, .075), (b - .02, y, .075), .02, .07, IRON, sag=0)
        box(a - .06, lo - .07, -.02, b + .06, lo, .14, OAK, 'x')
        return
    d = -.46  # the shop behind the counter
    flat([(a, lo, d), (b, lo, d), (b, hi, d), (a, hi, d)], glow('B', level=.30))
    for x, s in ((a, 1), (b, -1)):
        flat([(x, lo, 0), (x, lo, d), (x, hi, d), (x, hi, 0)][::s], M.planks_old.tinted(.62, .46, .32))
    for y in (1.26, 1.62):  # its shelves with goods, dark against the light
        box(a, y, d + .02, b, y + .03, d + .17, OAK.tinted(.5, .38, .26), 'x')
        x = a + .08
        while x < b - .06:
            h = R.uniform(.12, .20)
            lathe([(.055, 0), (.045, h)], (x, y + .03, d + .10), R.choice((M.clay.tinted(.9, .7, .55), M.wax, M.copper)), 5)
            x += R.uniform(.21, .28)
    box(a - .06, lo - .06, d, b + .06, lo, .30, OAK, 'x')  # the counter
    for x in (a + .10, b - .10):
        beam((x, lo - .34, .06), (x, lo - .08, .24), .06, .07, WOOD, sag=0)
    for x, kind in ((-.24, 0), (.03, 1), (.27, 2)):  # a tray of apples, loaves, a basket
        if kind == 2:
            lathe([(.09, 0), (.125, .11)], (x, lo, .12), M.straw.tinted(.85, .68, .45), 7)
        else:
            box(x - .115, lo, .01, x + .115, lo + .045, .25, M.planks_old.tinted(.7, .55, .4), 'x')
        for i in range((4, 3, 3)[kind]):
            q = (x + (i % 3 - 1) * .068 if kind != 1 else x + (i - 1) * .075, lo + (.07 if kind < 2 else .11), .13 + (i // 3 - .3) * .09 * (kind != 1))
            m = M.clay.tinted(*((.95, .30, .18), (1.0, .72, .42), (.75, .78, .30))[kind])
            if kind == 1:
                obox(q, (.066, .07, .19), m, taper=.6)
            else:
                lathe([(.022, -.035), (.042, .005), (.0, .04)], q, m, 5)


def awning(colour):
    """A striped cloth over the open front, sagging between its rods."""
    y0, y1, d = 2.10, 1.74, 1.42
    a, b = -.5, .5
    n, m = 6, 4
    tint = {'red': (.95, .30, .22), 'green': (.42, .62, .34), 'ochre': (1.0, .70, .28)}[colour]
    p = lambda i, j: (a + (b - a) * i / n, y0 + (y1 - y0) * j / m - .05 * math.sin(math.pi * j / m) * (.5 + .5 * abs(math.sin(math.pi * i / n * 2))), .04 + d * j / m)
    for i in range(n):
        mat = M.cloth.tinted(*(tint if i % 2 else (1.15, 1.08, .92))).pick()
        for j in range(m):
            q = [p(i, j), p(i, j + 1), p(i + 1, j + 1), p(i + 1, j)]
            uv = [(x / 1.5, z / 1.5) for x, _, z in q]
            add(q, [[0, 1, 2, 3]], uv, mat, True)
            add([(x, y - .008, z) for x, y, z in q], [[3, 2, 1, 0]], uv[::-1], mat, True)
        q = [p(i, m), None, None, p(i + 1, m)]
        lo = [(q[0][0], q[0][1] - .12, q[0][2]), ((q[0][0] + q[3][0]) / 2, q[0][1] - .17, q[0][2]), (q[3][0], q[3][1] - .12, q[3][2])]
        add([q[0], *lo, q[3]], [[0, 1, 2, 3, 4], [4, 3, 2, 1, 0]], [(0, 0), (0, .1), (.06, .13), (.12, .1), (.12, 0)] + [(.12, 0), (.12, .1), (.06, .13), (0, .1), (0, 0)], mat)
    tube([p(0, m), p(n, m)], .018, WOOD, 4)
    for x in (a + .03, b - .03):
        beam((x, 0, .02 + d), (x, y1 - .01, .02 + d), .055, .055, M.bark.tinted(.95, .80, .66), sag=0, ends=False)  # (on poles, clear of a low eave)


def flower_box():
    from setkit.outside import foliage
    box(-.36, .70, .06, .36, .84, .24, OAK.tinted(.7, .56, .42), 'x')
    foliage(-.17, .90, .16, .15, 13, M.leaves, leaf=.09)
    foliage(.17, .90, .16, .15, 13, M.leaves, leaf=.09)
    foliage(0, .95, .18, .24, 13, M.flowers, .45, .08)


# ---- roofs --------------------------------------------------------------------------------------------------------------------
def clip(p, planes):
    """A flat outline (x, z) cut by half planes a x + b z + c >= 0."""
    for ca, cb, cc in planes:
        q = []
        for (ax, az), (bx, bz) in zip(p, p[1:] + p[:1]):
            da, db = ca * ax + cb * az + cc, ca * bx + cb * bz + cc
            if da >= -1e-9:
                q.append((ax, az))
            if (da > 1e-9 and db < -1e-9) or (da < -1e-9 and db > 1e-9):
                t = da / (da - db)
                q.append((ax + (bx - ax) * t, az + (bz - az) * t))
        p = q
        if len(p) < 3:
            return []
    return p


class Slate:
    """Four rows to a cell, each two courses of the picture high. The groups at a piece's ends keep the plain tint, so no joint of the kit shows."""
    name, rows, thick, pitches = 'slate', 4, .055, ('steep', 'shallow')
    mat, edge, ridge = SLATE, SLATE.tinted(.66, .66, .67), M.rough_stone.tinted(.60, .62, .67)
    lead = M.iron.tinted(.75, .78, .84)

    def lay(self, p, planes=(), x0=-.5, x1=.5, z0=-.5, z1=.5, foot=.5, loose=0):
        """z0 to z1 of the slope that falls to +z; h = p x (foot - z)."""
        step = 1 / self.rows
        sp = 1 / .75
        j = 0
        while z0 + j * step < z1 - 1e-6:
            a, b = z0 + j * step, min(z0 + (j + 1) * step, z1)
            cuts = [x0, R.uniform(-.40, -.08), R.uniform(.08, .40), x1]
            for i in range(3):
                shade = 1.0 if i != 1 else R.choice((.80, .88, .94, 1.06))
                m = self.mat.tinted(*[t * shade for t in self.mat.tint])
                m = self.tint(m)
                over = 0 if i != 1 else R.uniform(-.012, .020)
                q = clip([(cuts[i], a - .035), (cuts[i], b + over), (cuts[i + 1], b + over), (cuts[i + 1], a - .035)], planes)
                if not q:
                    continue
                lift = lambda z: self.thick * min(max((z - a + .035) / (b - a + .035), 0), 1.1)
                v = [(x, p * (foot - z) + lift(z), z) for x, z in q]
                add(v, [list(range(len(v)))], [(x / sp, -(z - z0) - (0 if z0 == -.5 else .5)) for x, z in q], m)
                low = sorted([k for k, (x, z) in enumerate(q) if z > b + over - 1e-6], key=lambda k: q[k][0])
                if len(low) == 2:
                    l, r = v[low[0]], v[low[1]]
                    add([l, (l[0], l[1] - self.thick, l[2]), (r[0], r[1] - self.thick, r[2]), r], [[0, 1, 2, 3]], [(0, 0), (0, .02), (.1, .02), (.1, 0)], self.edge.pick())
            j += 1
        for _ in range(loose):  # one that has slipped, one put in new
            x, z, w = R.uniform(-.28, .28), R.choice((-.28, -.03, .19)), .10
            q = [(x - w, z), (x - w + .02, z + .26), (x + w + .02, z + .26), (x + w, z)]
            if all(a * X + b * Z + d > 0 for X, Z in q for a, b, d in planes):
                v = [(X, p * (foot - Z) + self.thick * .7 + .012 + .012 * (Z > z + .1), Z) for X, Z in q]
                o, dark = R.random(), R.choice((.80, 1.0))
                add(v, [[0, 1, 2, 3]], [(X / sp + o, -Z) for X, Z in q], self.tint(self.mat.tinted(*[t * dark for t in self.mat.tint])))
                add([v[1], (v[1][0], v[1][1] - .05, v[1][2]), (v[2][0], v[2][1] - .05, v[2][2]), v[2]], [[0, 1, 2, 3]], [(0, 0), (0, .02), (.1, .02), (.1, 0)], self.edge.pick())

    @staticmethod
    def tint(m):
        """One fixed tint without pick()'s dice: the ends of two pieces must be equal."""
        from setkit.core import material
        return material('fix_%s%s' % (m.name, m.key), m.layer, m.tint)

    def verge(self, p, s, za, zb, foot=.5):
        """The board under the edge of a slope over a gable, s = 1 right or -1 left, from za up to zb down."""
        x = s * (.5 + VERGE - .05)
        beam((x, p * (foot - za) - .09, za), (x, p * (foot - zb) - .09, zb), .05, .20, WOOD, sag=0, up=(0, 1, 0), ends=False)
        beam((x - s * .10, p * (foot - za) - .05, za), (x - s * .10, p * (foot - zb) - .05, zb), .20, .05, M.planks_old.tinted(.45, .38, .32), sag=0, up=(0, 1, 0), ends=False)

    def eave(self, p, x0, x1):
        """The board and the rafter feet at z = 0.5 + EAVE."""
        z = .5 + EAVE - .03
        y = p * (.5 - z)
        beam((x0, y - .06, z), (x1, y - .06, z), .05, .15, WOOD, sag=0, ends=x0 > -.5 or x1 != .5)
        for x in (-.25, .25):
            beam((x, -.09, .46), (x, y - .10, z - .02), .069, .10, WOOD, sag=0)

    def cap(self, x1, rough=0):
        """Ridge tiles; the line of the ridge is at h = 0."""
        n, w = 3, 1 / 3
        x, i = -.5, 0
        while x < x1 - .02:
            e = min(x + w, x1)
            j = 0 if i % n in (0, n - 1) and x < .5 else R.uniform(-.012, .012)
            lathe([(.118, 0), (.122 + rough * R.uniform(0, .02), e - x + .02)], (x, -.035 + j, 0), self.ridge, 8, 0, 0, -90, cap=e >= x1 - .02 and x1 > .5, squash=1.0)
            x, i = e, i + 1

    def hip_line(self, p, a, b, h):
        n = max(2, round(math.dist(a, b) / .36))
        for i in range(n):
            q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (i / n, (i + 1) / n + .06)]
            tube([(x, h(x, z) + .025 + .012 * k, z) for k, (x, z) in enumerate(q)], .085, self.ridge, 7)

    def valley(self, p):
        q = [(-.5 - .06, -.5 + .06), (.5 - .06, .5 + .06), (.5 + .06, .5 - .06), (-.5 + .06, -.5 - .06)]
        flat([(x, p * (.5 - (x + z) / 2) + .075, z) for x, z in q], self.lead)

    def rim(self, p, s, a, b, back):
        """What shows of the slope behind the ridge: its edge over the gable. The gable looks to +z; s = 1 rises to the right. a to b in x."""
        h = lambda x: p * (.5 + s * x)
        q = sorted((a, b), key=lambda x: h(x))
        lo, hi = q
        if back:
            lo -= s * EAVE
        beam((lo, h(lo) + .02, VERGE / 2 - .02), (hi, h(hi) + .02, VERGE / 2 - .02), VERGE + .06, .065, self.mat, sag=0, up=(0, 1, 0), segs=1, ends=back)
        beam((lo, h(lo) - .10, VERGE - .05), (hi, h(hi) - .10, VERGE - .05), .05, .19, WOOD, sag=0, up=(0, 1, 0), ends=back)


class Thatch(Slate):
    """Two layers to a cell, soft and a foot thick, laid by eye; the edges are cut round."""
    name, rows, thick = 'thatch', 2, .026
    mat, edge = THATCH, THATCH.tinted(.74, .63, .48)
    DEEP = .27  # how thick the straw lies

    def lay(self, p, planes=(), x0=-.5, x1=.5, z0=-.5, z1=.5, foot=.5, loose=0):
        step, sp = 1 / self.rows, 1 / .75
        n = round((z1 - z0) / step + .3)
        for j in range(n):
            a, b = z0 + j * step, min(z0 + (j + 1) * step, z1)
            if b - a < .02:
                continue
            xs = [x0, -.5 / 3 + R.uniform(-.08, .08), .5 / 3 + R.uniform(-.08, .08), x1]
            drop = [0, R.uniform(-.075, .07), R.uniform(-.075, .07), 0]
            swell = [0, R.uniform(-.012, .020), R.uniform(-.012, .020), 0]
            if b > z1 - 1e-6:
                drop = [0, drop[1] * .3, drop[2] * .3, 0]
            o = (R.randrange(3) + .5 * (j % 2)) / 3
            m = self.tint(self.mat)
            for i in range(3):
                q0 = [(xs[i], a - .15, 0), (xs[i], b + drop[i], swell[i]), (xs[i + 1], b + drop[i + 1], swell[i + 1]), (xs[i + 1], a - .15, 0)]
                q = clip([(x, z) for x, z, _ in q0], planes) if planes else [(x, z) for x, z, _ in q0]
                if not q:
                    continue
                up = (lambda k: q0[k][2]) if not planes else (lambda k: 0)
                lift = lambda z: self.thick * min(max((z - a + .15) / (b - a + .15), 0), 1.15)
                v = [(x, p * (foot - z) + lift(z) + up(k), z) for k, (x, z) in enumerate(q)]
                add(v, [list(range(len(v)))], [(x / sp, -(z - z0) / 3 * .9 - o - .04) for x, z in q], m, True)
                low = sorted([k for k, (x, z) in enumerate(q) if z > b - .11], key=lambda k: q[k][0])
                if len(low) == 2 and b < z1 - 1e-6 or (len(low) == 2 and z1 <= .5):
                    l, r = v[low[0]], v[low[1]]
                    add([l, (l[0], l[1] - self.thick - .02, l[2] - .02), (r[0], r[1] - self.thick - .02, r[2] - .02), r], [[0, 1, 2, 3]],
                        [(l[0] / sp, 0), (l[0] / sp, -.05), (r[0] / sp, -.05), (r[0] / sp, 0)], self.edge.pick())

    def lip(self, path, a, b, along):
        """The cut edge: path of (out, h), swept from a to b."""
        sp = 1 / .75
        n = max(1, round(abs(b - a) / .5))
        t = [a + (b - a) * i / n for i in range(n + 1)]
        v = [along(x, o, h) for x in t for o, h in path]
        k = len(path)
        way = np.concatenate([[0], np.cumsum([math.dist(p, q) for p, q in zip(path, path[1:])])])
        fs, uv = [], []
        for i in range(n):
            for j in range(k - 1):
                fs.append([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j])
                uv += [(t[i] / sp, -way[j]), (t[i] / sp, -way[j + 1]), (t[i + 1] / sp, -way[j + 1]), (t[i + 1] / sp, -way[j])]
        q = [np.array(v[x]) for x in fs[0]]
        nrm = np.cross(q[1] - q[0], q[2] - q[0])
        want = np.array(along(0, 1, 0)) - np.array(along(0, 0, 0))
        if nrm @ want < 0:
            uv = [w for i in range(len(fs)) for w in uv[i * 4:i * 4 + 4][::-1]]
            fs = [g[::-1] for g in fs]
        add(v, fs, uv, self.tint(self.mat.tinted(*[x * .80 for x in self.mat.tint])), True)

    def verge(self, p, s, za, zb, foot=.5):
        h = lambda z: p * (foot - z)
        x = .5 + VERGE
        path = [(x, self.thick * .5), (x + .035, -.06), (x + .02, -.17), (x - .05, -self.DEEP), (.44, -self.DEEP - .03)]
        n = 1
        sp = 1 / .75
        v = [(s * o, h(z) + d, z) for z in (za, zb) for o, d in path]
        k = len(path)
        way = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(path, path[1:])])])
        fs = [[j, j + 1, k + j + 1, k + j] for j in range(k - 1)]
        uv = [q for j in range(k - 1) for q in ((way[j], -za), (way[j + 1], -za), (way[j + 1], -zb), (way[j], -zb))]
        if s > 0:
            fs, uv = [g[::-1] for g in fs], [w for i in range(k - 1) for w in uv[i * 4:i * 4 + 4][::-1]]
        add(v, fs, uv, self.tint(self.mat.tinted(*[a * .84 for a in self.mat.tint])), True)

    def eave(self, p, x0, x1):
        z = .5 + EAVE
        y = p * (.5 - z)
        self.lip([(z - .02, y + self.thick * 1.05), (z + .045, y - .05), (z + .035, y - .16), (z - .05, y - .28), (.44, y - .22)], x0, x1, lambda x, o, h: (x, h, o))

    def cap(self, x1, rough=0):
        """A block of straw over the ridge, its lower edge cut in points, held by hazel rods."""
        sp = 1 / .75
        q = .98
        for s in (1, -1):
            n = 4
            xs = [-.5 + i / n for i in range(n + 1)] + ([x1] if x1 > .5 else [])
            low = [.40, .33, .40, .33, .40, .40]
            m = self.tint(self.mat.tinted(*[a * .93 for a in self.mat.tint]))
            for i in range(len(xs) - 1):
                a, b = xs[i], xs[i + 1]
                r0 = [(0, .13), (.10, .085), (low[i], .085 - q * low[i] + .02)]
                r1 = [(0, .13), (.10, .085), (low[i + 1], .085 - q * low[i + 1] + .02)]
                for j in range(2):
                    v = [(a, r0[j][1], s * r0[j][0]), (a, r0[j + 1][1], s * r0[j + 1][0]), (b, r1[j + 1][1], s * r1[j + 1][0]), (b, r1[j][1], s * r1[j][0])]
                    uv = [(x / sp, -abs(z) * 1.2) for x, _, z in v]
                    add(v if s > 0 else v[::-1], [[0, 1, 2, 3]], uv if s > 0 else uv[::-1], m, True)
                v = [(a, r0[2][1], s * r0[2][0]), (a, r0[2][1] - .09, s * (r0[2][0] - .03)), (b, r1[2][1] - .09, s * (r1[2][0] - .03)), (b, r1[2][1], s * r1[2][0])]
                add(v if s > 0 else v[::-1], [[0, 1, 2, 3]], [(0, 0), (0, .05), (.2, .05), (.2, 0)], self.edge.pick())
            if s > 0:
                for z in (.14, .28):
                    tube([(-.5, .115 - q * z, z), (x1, .115 - q * z, z)], .012, M.bark.tinted(1.1, .85, .6), 3)
                for i in range(4):
                    z = (.14, .28) if i % 2 else (.28, .14)
                    tube([(-.5 + i / 4, .118 - q * z[0], z[0]), (-.25 + i / 4, .118 - q * z[1], z[1])], .010, M.bark.tinted(1.1, .85, .6), 3)
        if x1 > .5:
            add([(x1, .13, 0), (x1, .085, .10), (x1, -.30, .40), (x1, -.42, .34), (x1, -.16, 0), (x1, -.42, -.34), (x1, -.30, -.40), (x1, .085, -.10)], [[7, 6, 5, 4, 3, 2, 1, 0]],
                [(0, 0), (.1, 0), (.3, .3), (.3, .35), (0, .2), (-.3, .35), (-.3, .3), (-.1, 0)], self.edge.pick())

    def hip_line(self, p, a, b, h):
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (0, .5, 1)]
        tube([(x, h(x, z) - .02, z) for x, z in pts], .13, self.mat.tinted(*[v * .93 for v in self.mat.tint]), 8)

    def valley(self, p):
        pass  # (the layers of both slopes run into each other)

    def rim(self, p, s, a, b, back):
        h = lambda x: p * (.5 + s * x)
        lo, hi = sorted((a, b), key=lambda x: h(x))
        if back:
            lo -= s * EAVE
        z = VERGE
        path = [(-.04, .03), (z - .02, .025), (z + .035, -.06), (z + .02, -.17), (z - .05, -self.DEEP), (-.02, -self.DEEP - .02)]
        v = [(x, h(x) + d, o) for x in (lo, hi) for o, d in path]
        k = len(path)
        way = np.concatenate([[0], np.cumsum([math.dist(g, w) for g, w in zip(path, path[1:])])])
        fs = [[j, k + j, k + j + 1, j + 1] for j in range(k - 1)]
        uv = [q for j in range(k - 1) for q in ((way[j], -lo), (way[j], -hi), (way[j + 1], -hi), (way[j + 1], -lo))]
        if s > 0:
            fs, uv = [g[::-1] for g in fs], [w for i in range(k - 1) for w in uv[i * 4:i * 4 + 4][::-1]]
        if back:
            fs.append(list(range(k)) if s > 0 else list(range(k))[::-1])
            uv += [(o, d) for o, d in (path if s > 0 else path[::-1])]
        add(v, fs, uv, self.tint(self.mat.tinted(*[a_ * .84 for a_ in self.mat.tint])), True)


class Clay(Slate):
    """Round tiles in columns, four to a cell and three rows deep; each row lies on the one below it."""
    name, rows, thick = 'clay', 3, .034
    mat, edge, ridge = CLAY, CLAY.tinted(.60, .50, .43), M.clay.tinted(1.0, .78, .62)
    lead = M.clay.tinted(.62, .46, .36)
    WAVE = ((0, 0), (.27, .060), (.58, .060), (1, 0))

    def lay(self, p, planes=(), x0=-.5, x1=.5, z0=-.5, z1=.5, foot=.5, loose=0):
        step, n = 1 / self.rows, 4
        cols = []
        k = math.floor((x0 + .5) * n + 1e-6)
        while -.5 + k / n < x1 - 1e-6:
            for (a, ha), (b, hb) in zip(self.WAVE, self.WAVE[1:]):
                xa, xb = -.5 + (k + a) / n, -.5 + (k + b) / n
                if xb > x0 + 1e-6 and xa < x1 - 1e-6:
                    cols.append((max(xa, x0), min(xb, x1), xa, xb, ha, hb, k))
            k += 1
        shade = {}
        j = 0
        while z0 + j * step < z1 - 1e-6:
            a, b = z0 + j * step, min(z0 + (j + 1) * step, z1)
            for l, r, xa, xb, ha, hb, k in cols:
                if (j, k) not in shade:
                    t = R.choice((.84, .92, 1.0, 1.0, 1.06)) if 0 < k < n - 1 else 1.0
                    shade[j, k] = self.tint(self.mat.tinted(*[v * t for v in self.mat.tint]))
                q = clip([(l, a - .03), (l, b), (r, b), (r, a - .03)], planes)
                if not q:
                    continue
                high = lambda x: ha + (hb - ha) * (x - xa) / (xb - xa)
                lift = lambda z: self.thick * min(max((z - a + .03) / (b - a + .03), 0), 1)
                v = [(x, p * (foot - z) + lift(z) + high(x), z) for x, z in q]
                add(v, [list(range(len(v)))], [((x + .5) * n / 7, -(z - a) / step / 5 * .96 - (j + 2) / 5 - .015) for x, z in q], shade[j, k], True)
                low = sorted([i for i, (x, z) in enumerate(q) if z > b - 1e-6], key=lambda i: q[i][0])
                if len(low) == 2 and ha >= hb - 1e-6 or (len(low) == 2 and b > z1 - 1e-6 and z1 > .5):  # the open end of the tile
                    l_, r_ = v[low[0]], v[low[1]]
                    dl, dr = self.thick + high(l_[0]) * .75, self.thick + high(r_[0]) * .75
                    add([l_, (l_[0], l_[1] - dl, l_[2]), (r_[0], r_[1] - dr, r_[2]), r_], [[0, 1, 2, 3]], [(0, 0), (0, .02), (.05, .02), (.05, 0)], self.edge.pick())
            j += 1

    def verge(self, p, s, za, zb, foot=.5):
        """Tiles bedded in mortar along the gable's edge."""
        x = s * (.5 + VERGE - .05)
        h = lambda z: p * (foot - z)
        beam((x, h(za) - .07, za), (x, h(zb) - .07, zb), .07, .17, M.mortar.tinted(.86, .72, .56), sag=0, up=(0, 1, 0), ends=False)
        tube([(x, h(za) + .045, za), (x, h(zb) + .045, zb)], .075, self.ridge, 6)
        beam((x - s * .11, h(za) - .05, za), (x - s * .11, h(zb) - .05, zb), .18, .05, M.planks_old.tinted(.45, .38, .32), sag=0, up=(0, 1, 0), ends=False)

    def rim(self, p, s, a, b, back):
        h = lambda x: p * (.5 + s * x)
        lo, hi = sorted((a, b), key=lambda x: h(x))
        if back:
            lo -= s * EAVE
        beam((lo, h(lo) - .07, VERGE - .05), (hi, h(hi) - .07, VERGE - .05), .07, .17, M.mortar.tinted(.86, .72, .56), sag=0, up=(0, 1, 0), ends=back)
        beam((lo, h(lo) + .0, VERGE / 2 - .04), (hi, h(hi) + .0, VERGE / 2 - .04), VERGE, .05, self.mat, sag=0, up=(0, 1, 0), segs=1, ends=back)
        tube([(lo, h(lo) + .045, VERGE - .05), (hi, h(hi) + .045, VERGE - .05)], .075, self.ridge, 6)


class Boards(Slate):
    """A log cabin's roof: long split boards down the slope, more of them over the gaps, held down by poles."""
    name, rows, thick, pitches = 'log', 2, .035, ('shallow',)
    mat, edge, ridge = M.planks_old.tinted(.92, .80, .66), M.planks_old.tinted(.50, .42, .34), LOGS
    lead = M.planks_old.tinted(.52, .45, .37)

    def lay(self, p, planes=(), x0=-.5, x1=.5, z0=-.5, z1=.5, foot=.5, loose=0):
        step, sp = 1 / self.rows, self.mat.span
        j = 0
        def slab(xa, xb, a, b, up, shade, o, sides):
            q = clip([(xa, a - .05), (xa, b), (xb, b), (xb, a - .05)], planes)
            if not q:
                return
            lift = lambda z: self.thick * min(max((z - a + .05) / (b - a + .05), 0), 1.1)
            v = [(x, p * (foot - z) + lift(z) + up, z) for x, z in q]
            m = self.tint(self.mat.tinted(*[t * shade for t in self.mat.tint]))
            add(v, [list(range(len(v)))], [(-z / sp + o, x / sp) if not sides else (-z / sp + o, .0625 + (x - (xa + xb) / 2) * .30) for x, z in q], m)
            for i in range(len(q)):  # its thickness, at the foot and at the sides
                (ax, az), (bx, bz) = q[i], q[(i + 1) % len(q)]
                end = az > b - 1e-6 and bz > b - 1e-6
                if end or (sides and abs(ax - bx) < 1e-6 and abs(ax) < .5):
                    c, d = v[i], v[(i + 1) % len(q)]
                    t = .045 if end else .03
                    add([c, (c[0], c[1] - t, c[2]), (d[0], d[1] - t, d[2]), d], [[0, 1, 2, 3]], [(0, 0), (0, .02), (.1, .02), (.1, 0)], self.edge.pick())
        while z0 + j * step < z1 - 1e-6:
            a, b = z0 + j * step, min(z0 + (j + 1) * step, z1)
            slab(x0, x1, a, b, .02, .80, .37 * j, False)
            k = math.floor((x0 + .5) * 4 + 1e-6)
            while -.5 + k / 4 < x1 - .05:
                mid, w = -.5 + (k + .5) / 4, R.uniform(.155, .20)
                if mid + w / 2 < x1 + .03:
                    slab(mid - w / 2, min(mid + w / 2, x1), a, b + R.uniform(-.02, .025) * (b < .5), .052, R.choice((.90, .96, 1.0, 1.06)), R.random(), True)
                k += 1
            j += 1
        if not planes and z1 - z0 > .9:
            z = -.02
            tube([(x0 if x0 == -.5 else x0 - .05, p * (foot - z) + .125, z), (x1 if x1 == .5 else x1 + .05, p * (foot - z) + .125, z)], .046, M.bark.tinted(1.0, .84, .68), 6)

    def verge(self, p, s, za, zb, foot=.5):
        super().verge(p, s, za, zb, foot)
        if zb - za > .9:  # a purlin comes through
            log_end('x', *sorted((s * .40, s * (.5 + VERGE + .07))), p * (foot - 0) - .16, 0, .085)

    def eave(self, p, x0, x1):
        z = .5 + EAVE - .10
        y = p * (.5 - z)
        for x in (-.25, .25):
            log_end('z', .44, z + .05, y - .02, x, .055)

    def cap(self, x1, rough=0):
        """A split log over the ridge."""
        round_x(-.5, x1, -.03, 0, .15, LOGS, -25, 205, 6, .28, .47, (0, x1 > .5))


COVERS = {'slate': Slate(), 'thatch': Thatch(), 'clay': Clay(), 'log': Boards()}
END = .5 + VERGE


def turned_x(make):
    """Made for the slope that falls to +z, put on the one that falls to +x: (x, z) -> (z, -x)."""
    p = now()
    n = len(p.v)
    make()
    for i in range(n, len(p.v)):
        v = p.v[i]
        p.v[i] = np.stack([v[:, 2], v[:, 1], -v[:, 0]], axis=1)


def slope(cv, p, kind, loose=0, hand=0):
    low = .5 + EAVE if 'eave' in kind else .5
    x0, x1 = (-END if hand < 0 else -.5), (END if hand > 0 else .5)
    if 'peak' in kind:
        cv.lay(p, (), x0, x1, -.25, .25, .25)
        za, zb, foot = -.25, .25, .25
    else:
        cv.lay(p, (), x0, x1, -.5, low, loose=loose)
        za, zb, foot = -.5, low, .5
    if hand:
        cv.verge(p, hand, za, zb, foot)
    if 'eave' in kind:
        cv.eave(p, x0, x1)
        if hand and cv.name == 'thatch':  # close the corner
            z, x = .5 + EAVE, hand * END
            y = p * (.5 - z)


def hip(cv, p, eave):
    o = .5 + EAVE if eave else .5
    cv.lay(p, [(-1, 1, 0)], -.5, o, -.5, o)
    turned_x(lambda: cv.lay(p, [(1, 1, 0)], -o, .5, -.5, o))
    cv.hip_line(p, (-.5, -.5), (o, o), lambda x, z: p * (.5 - max(x, z)))
    if eave:
        cv.eave(p, -.5, o - .02)
        turned_x(lambda: cv.eave(p, -o + .02, .5))


def hip_far(cv, p, eave, x_way):
    o = .5 + EAVE if eave else .5
    if x_way:  # the slope that falls to +x, its far half cut off by the hip
        turned_x(lambda: cv.lay(p, [(-1, 1, 0)] + ([(-1, 0, .74)] if eave else []), -.5, o, -.5, o))
        cv.hip_line(p, (-.5, .5), ((o, -o) if not eave else (.74, -.74)), lambda x, z: p * (.5 - max(x, -z)))
        if eave:
            turned_x(lambda: cv.eave(p, -.5, .74))
    else:
        cv.lay(p, [(1, 1, 0)] + ([(1, 0, .74)] if eave else []), -o, .5, -.5, o)
        cv.hip_line(p, (.5, -.5), ((-o, o) if not eave else (-.74, .74)), lambda x, z: p * (.5 - max(z, -x)))
        if eave:
            cv.eave(p, -.74, .5)


def valley(cv, p):
    cv.lay(p, [(1, -1, 0)])
    turned_x(lambda: cv.lay(p, [(-1, -1, 0)]))
    cv.valley(p)


def valley_corner(cv, p):
    """Where two eaves meet over an inside corner: the lead goes on to the tip. h = 0 and x = z = 0 are the walls' corner."""
    soft = cv.name == 'thatch'
    w = .10 if soft else .06
    up = .11 if soft else .075
    q = [(-w - .02, w - .02), (EAVE - w, EAVE + w), (EAVE + w, EAVE - w), (w - .02, -w - .02)]
    flat([(x, -p * (x + z) / 2 + up, z) for x, z in q], cv.tint(cv.mat.tinted(*[v * .78 for v in cv.mat.tint])) if soft else cv.lead)


def deck(cv, p):
    flat([(-.5, .02, .5), (.5, .02, .5), (.5, .02, -.5), (-.5, .02, -.5)], M.iron.tinted(.75, .78, .84))
    beam((-.5, .04, 0), (.5, .04, 0), .06, .05, M.iron.tinted(.8, .82, .88), sag=0, ends=False)


def dormer(cv, st, p, s):
    """A small gabled window on the slope; its front stands at z = 0.26, its roof runs back until the slope swallows it."""
    zf, w, eave, top = .26, .40 * s, .20 * p + .86 * s, .20 * p + .86 * s + .40 * s
    foot = p * (.5 - zf) - .06
    back = lambda y: .5 - y / p  # where the slope has this height
    skin, soft = st.skin_mat, cv.name == 'thatch'
    add([(-w, foot, zf), (w, foot, zf), (w, eave, zf), (0, top - .03, zf), (-w, eave, zf)], [[0, 1, 2, 3, 4]], [(-w / 3, 0), (w / 3, 0), (w / 3, .2), (0, .35), (-w / 3, .2)], skin.pick())
    for q in (1, -1):  # cheeks
        v = [(q * w, foot, zf), (q * w, back(foot) and foot, back(foot)), (q * w, eave, back(eave)), (q * w, eave, zf)]
        g = [0, 1, 2, 3] if q > 0 else [3, 2, 1, 0]
        uv = [(z / 3, y / 3) for _, y, z in v]
        add(v, [g], [uv[i] for i in g], skin.tinted(.86, .84, .8).pick())
        beam((q * w, foot, zf + .01), (q * w, eave, zf + .01), .09, .10, WOOD, sag=0, up=ZUP)
    window('z', zf - .01, 0, foot + .13 * s, .52 * s, .56 * s, 'B', WOOD, (2, 3))
    o, f0 = .11, zf + .13  # its roof hangs over
    k = (top - eave) / w
    m, th = cv.tint(cv.mat), .15 if soft else .055
    for q in (1, -1):
        hi, lo = top + th * .6, eave - k * o + th * .6
        rows = 3
        for j in range(rows):
            y0, y1 = hi + (lo - hi) * j / rows, hi + (lo - hi) * (j + 1) / rows
            x0, x1 = (w + o) * j / rows, (w + o) * (j + 1) / rows
            v = [(q * x0, y0, f0), (q * x1, y1 + .03, f0), (q * x1, y1 + .03, back(y1) - .10), (q * x0, y0, back(y0) - .10)]
            uv = [(z / 1.333, -x * .75) if cv.name != 'log' else (-x / 2, z / 2) for x, z in ((x0, f0), (x1, f0), (x1, v[2][2]), (x0, v[3][2]))]
            g = [0, 1, 2, 3] if q > 0 else [3, 2, 1, 0]
            add(v, [g], [uv[i] for i in g], m, cv.name == 'thatch')
        add([(0, hi, f0), (0, hi - th * 1.6, f0), (q * (w + o), lo + .03 - th * 1.6, f0), (q * (w + o), lo + .03, f0)][::1 if q > 0 else -1], [[0, 1, 2, 3]], [(0, 0), (0, .1), (.4, .1), (.4, 0)],
            (cv.edge.tinted(.70, .58, .42) if soft else WOOD).pick())
        b1 = back(lo) - .10
        add([(q * (w + o), lo + .03, f0), (q * (w + o), lo + .03 - th * 1.5, f0), (q * (w + o), lo + .03 - th * 1.5, b1), (q * (w + o), lo + .03, b1)][::1 if q > 0 else -1], [[0, 1, 2, 3]],
            [(0, 0), (0, .1), (.4, .1), (.4, 0)], cv.edge.pick())
    tube([(0, top + th * .6 + .01, f0 + .01), (0, top + th * .6 + .01, back(top) - .16)], .09 if soft else .055, m if soft else cv.ridge, 6)


def chimney(k):
    """h = 0 is the ridge. The stack goes far down into the roof, and lead lies where the slates meet it."""
    w, d, top = ((.31, .26, .95), (.40, .27, 1.10), (.34, .34, 1.25))[k]
    if k == 1:
        mat, size = M.brick.tinted(.66, .62, .56), (.21, .085)
        for o, r, l in (((-w, -1.3, d), (1, 0, 0), w * 2), ((w, -1.3, d), (0, 0, -1), d * 2), ((w, -1.3, -d), (-1, 0, 0), w * 2), ((-w, -1.3, -d), (0, 0, 1), d * 2)):
            sp = mat.span
            q = [np.array(o) + np.array(r) * a + np.array((0, b, 0)) for a, b in ((0, 0), (l, 0), (l, top + 1.3), (0, top + 1.3))]
            add(q, [[0, 1, 2, 3]], [(a / sp, b / sp) for a, b in ((0, 0), (l, 0), (l, top + 1.3), (0, top + 1.3))], mat.pick())
        box(-w - .04, top - .22, -d - .04, w + .04, top - .10, d + .04, mat, 'x')
        box(-w - .07, top - .10, -d - .07, w + .07, top, d + .07, mat, 'x')
    else:
        for o, r, l in (((-w, -.7, d), (1, 0, 0), w * 2), ((w, -.7, d), (0, 0, -1), d * 2)):
            stones(o, r, (0, 1, 0), l, top + .7, M.rough_stone.tinted(1.0, .95, .88), (.48, .31), .035, .02, skew=.01)
        for o, r, l in (((-w, -1.4, d - .01), (1, 0, 0), w * 2), ((w - .01, -1.4, d), (0, 0, -1), d * 2), ((w, -1.4, -d), (-1, 0, 0), w * 2), ((-w, -1.4, -d), (0, 0, 1), d * 2)):
            q = [np.array(o) + np.array(r) * a + np.array((0, b, 0)) for a, b in ((0, 0), (l, 0), (l, top + 1.4), (0, top + 1.4))]
            add(q, [[0, 1, 2, 3]], [(a / 2, b / 2) for a, b in ((0, 0), (l, 0), (l, top + 1.4), (0, top + 1.4))], STONE.pick())
    box(-w - .09, top, -d - .09, w + .09, top + .09, d + .09, COPE, 'x')
    if k == 2:  # a slab on four little feet
        for x in (-1, 1):
            for z in (-1, 1):
                box(x * (w - .05) - .05, top + .09, z * (d - .05) - .05, x * (w - .05) + .05, top + .25, z * (d - .05) + .05, COPE)
        box(-w - .06, top + .25, -d - .06, w + .06, top + .33, d + .06, M.rough_stone.tinted(.8, .77, .72), 'x')
        box(-w + .08, top + .08, -d + .08, w - .08, top + .12, d - .08, M.beam.tinted(.12, .11, .10))
    else:
        for x in ((0,) if k == 0 else (-.19, .19)):
            lathe([(.115, 0), (.095, .28), (.12, .31), (.092, .31), (.08, .1)], (x, top + .09, 0), M.clay.tinted(1.0, .75, .6), 10, cap=False)
    for s in (1,):  # lead round its foot, on the slope the street sees
        z = d + .012
        flat([(-w - .07, -d * .95 + .10 - .16, z + .10), (w + .07, -d * .95 + .10 - .16, z + .10), (w + .07, -d * .95 + .22, z), (-w - .07, -d * .95 + .22, z)], M.mortar.tinted(.62, .58, .52))


# ---- flat roofs -------------------------------------------------------------------------------------------------------------------
def flat_deck(st):
    mat, shift = st.deck
    add([(-.5, 0, .5), (.5, 0, .5), (.5, 0, -.5), (-.5, 0, -.5)], [[0, 1, 2, 3]], [(x * shift, -z * shift) for x, z in ((-.5, .5), (.5, .5), (.5, -.5), (-.5, -.5))], mat.pick())


# ---- what hangs on walls ----------------------------------------------------------------------------------------------------------
def joists():
    for x in (-.25, .25):
        beam((x, G - .14, -.05), (x, G - .14, .30), .12, .13, WOOD, sag=0)


def vigas():
    for x in (-.25, .25):
        log_end('z', -.05, .30, G - .16, x, .065)


def shed_roof(a, b, y, d, drop, k=0):
    """Shingles from the wall at height y down to y - drop at z = d, from a to b."""
    k = drop / d
    n = max(3, round(d / .24))
    sp = M.shingle.span
    mat = M.shingle.tinted(.85, .78, .72)
    for j in range(n):
        z0, z1 = .02 + j * d / n, .02 + (j + 1) * d / n + .04
        x = a - (j % 2) * .12
        while x < b:
            w = R.uniform(.36, .62)
            p0, p1 = max(x, a), min(x + w - .008, b)
            x += w
            if p1 - p0 < .03:
                continue
            t, o = R.uniform(0, .012), R.random()
            v = [(p0, y - k * z0 + t, z0), (p0, y + .03 - k * z1 + t, z1), (p1, y + .03 - k * z1 + t, z1), (p1, y - k * z0 + t, z0)]
            add(v, [[0, 1, 2, 3]], [(q / sp + o, -z / sp) for q, _, z in v], mat.pick())
            add([v[1], (p0, v[1][1] - .03, z1), (p1, v[2][1] - .03, z1), v[2]], [[0, 1, 2, 3]], [(0, 0), (0, .02), (.1, .02), (.1, 0)], mat.tinted(.4, .34, .3).pick())
    flat([(a, y - .03 - drop, d), (b, y - .03 - drop, d), (b, y - .03, .02), (a, y - .03, .02)], M.planks_old.tinted(.5, .42, .36))
    beam((a, y - drop - .03, d + .02), (b, y - drop - .03, d + .02), .03, .09, WOOD, sag=0)
    for x in (a + .02, b - .02):
        beam((x, y - .05, .04), (x, y - drop - .05, d), .05, .10, WOOD, sag=0, ends=False)


def porch(n):
    """A shed roof on posts over n cells of the wall, from the first cell's left end."""
    a, b, d, y = -.5, n - .5, 1.05, 2.05
    posts = [a + .10, b - .10] if n < 4 else [a + .10, (a + b) / 2, b - .10]
    for x in posts:
        beam((x, 0, d), (x, y - .10, d), .13, .13, WOOD, sag=.004)
        obox((x, .05, d), (.22, .10, .22), M.rough_stone, taper=.85)
        s = 1 if x < (a + b) / 2 + .1 else -1
        beam((x + s * .03, y - .55, d), (x + s * .32, y - .16, d), .069, .09, WOOD, sag=0, ends=False)
    beam((a, y - .06, d), (b, y - .06, d), .15, .15, WOOD, sag=.01)
    shed_roof(a - .06, b + .06, y + .60, 1.26, .56)


def porch_roof():
    """A little roof on two brackets over the door."""
    for x in (-.52, .52):
        beam((x, 1.72, .03), (x, 2.20, .56), .08, .09, WOOD, sag=.01)
        beam((x, 2.22, .0), (x, 2.22, .66), .08, .10, WOOD, sag=0)
    shed_roof(-.66, .66, 2.56, .78, .34)


def porch_steps():
    """The paved landing before a door, and the two steps up to its sill."""
    import addon3d
    p = addon3d.porch_steps('timber')
    old.solids(p.solids, at=(0, -.10))


def lean_to(n):
    a, b, d, y = -.5, n - .5, 1.0, 1.62
    for x in ((a + .08, b - .08) if n > 1 else (a + .08,)):  # (one cell: the generator brings the other post)
        beam((x, 0, d), (x + R.uniform(-.02, .02), y, d), .12, .12, M.bark.tinted(1.0, .85, .7), sag=.01)
    beam((a, y - .04, d), (b, y - .04, d), .12, .12, WOOD, sag=.012)
    beam((a, 2.13, .05), (b, 2.13, .05), .08, .12, WOOD, sag=0)
    shed_roof(a - .05, b + .05, 2.24, 1.18, .50)


def lean_post():
    beam((0, 0, 0), (.01, 1.62, 0), .12, .12, M.bark.tinted(1.0, .85, .7), sag=.01)


def balcony():
    y, t = G + .02, .069
    for i in range(4):
        beam((-.80, y, .13 + i * .195), (.80, y, .13 + i * .195), .186, .05, M.planks_old, sag=0)
    for x in (-.74, 0, .74):
        beam((x, y - .07, .0), (x, y - .07, .88), t, .13, WOOD, sag=0)
        beam((x, y - .62, .06), (x, y - .10, .70), t, .10, WOOD, sag=0, ends=False)
        beam((x, y, .82), (x, y + .90, .82), t, .09, WOOD, sag=0)
    for x in (-.77, .77):
        beam((x, y + .84, .04), (x, y + .84, .82), t, .08, WOOD, sag=0, ends=False)
        for z in (.20, .50):
            beam((x, y + .02, z), (x, y + .82, z), .05, .05, WOOD, sag=0, ends=False)
    beam((-.82, y + .84, .82), (.82, y + .84, .82), .10, t, WOOD, sag=0)
    for x in (-.56, -.37, -.18, .18, .37, .56):
        beam((x, y + .02, .82), (x, y + .82, .82), .05, .05, WOOD, sag=0, ends=False)


# ---- signs -----------------------------------------------------------------------------------------------------------------------
def sign(trade):
    """A board on an iron arm, its picture in low relief on both faces. z runs along the arm."""
    beam((0, 2.12, .02), (0, 2.12, .86), .07, .07, IRON, sag=0)
    beam((0, 1.80, .04), (0, 2.08, .40), .04, .04, IRON, sag=0)
    for z in (.28, .72):
        tube([(0, 2.10, z), (0, 1.99, z)], .010, M.iron, 3)
    board = {'healer': (.95, .90, .80), 'bank': (.42, .52, .40), 'mages_guild': (.42, .42, .62), 'warriors_guild': (.62, .34, .28), 'alchemist': (.48, .60, .46)}.get(trade, (.95, .72, .50))
    obox((0, 1.70, .50), (.05, .56, .60), M.oak.tinted(*board))
    for y in (1.425, 1.975):
        beam((0, y, .19), (0, y, .81), .075, .035, WOOD, sag=0)
    gold, steel, bone, red = M.brass.tinted(1.1, .88, .5), M.iron.tinted(1.7, 1.7, 1.75), M.wax, M.cloth.tinted(.9, .25, .2)
    for s in (-1, 1):
        q = lambda y, z, h, w, m, t=0: obox((s * .036, 1.70 + y, .50 + z), (.026, h, w), m, rx=t)
        disc = lambda y, z, r, m, n=10: lathe([(r, 0), (r * .92, .022)], (s * .024, 1.70 + y, .50 + z), m, n, 0, 0, -90 * s)
        if trade == 'inn_tavern':
            q(-.01, -.02, .30, .22, gold), q(.16, -.02, .07, .26, bone), q(0, .13, .16, .05, gold)
        elif trade == 'bank':
            for i, (y, z) in enumerate(((-.12, -.10), (-.12, .10), (.04, 0))):
                disc(y, z, .095, gold)
        elif trade == 'blacksmith':
            q(.05, 0, .10, .36, steel), q(-.05, 0, .12, .14, steel), q(-.14, 0, .06, .26, steel), q(.05, -.20, .06, .10, steel)
        elif trade == 'carpenter':
            q(.0, 0, .34, .05, M.oak.tinted(.6, .42, .28), 40), q(.10, -.08, .10, .22, steel, 40), q(-.13, .06, .04, .30, steel)
        elif trade == 'tailor':
            q(0, .02, .34, .03, steel, 28), q(0, -.02, .34, .03, steel, -28), disc(-.17, -.09, .05, red, 8), disc(-.17, .09, .05, red, 8)
        elif trade == 'alchemist':
            disc(-.07, 0, .13, M.glass.tinted(.5, 1.1, .6)), q(.11, 0, .14, .07, M.glass.tinted(.6, 1.0, .7)), q(.19, 0, .04, .10, bone)
        elif trade == 'general_store':
            q(-.05, 0, .22, .30, M.planks.tinted(.8, .55, .35)), q(.12, 0, .05, .34, WOOD), q(-.05, 0, .05, .31, steel)
        elif trade == 'fishmonger':
            disc(0, -.04, .10, steel, 12), q(0, -.04, .10, .24, steel), q(.05, .15, .13, .05, steel, 35), q(-.05, .15, .13, .05, steel, -35)
        elif trade == 'healer':
            q(0, 0, .34, .10, red), q(0, 0, .10, .34, red)
        elif trade == 'warriors_guild':
            q(0, 0, .44, .05, steel, 40), q(0, 0, .44, .05, steel, -40), q(-.10, .09, .04, .14, gold, 40), q(-.10, -.09, .04, .14, gold, -40)
        elif trade == 'mages_guild':
            q(0, 0, .30, .07, gold), q(0, 0, .30, .07, gold, 60), q(0, 0, .30, .07, gold, -60)
        else:  # rangers' guild: a bow with its arrow
            q(.12, .06, .18, .04, M.oak.tinted(.6, .42, .28), 30), q(-.12, .06, .18, .04, M.oak.tinted(.6, .42, .28), -30), q(0, .10, .12, .04, M.oak.tinted(.6, .42, .28)), q(0, -.02, .03, .36, bone), q(0, -.20, .08, .06, steel, 45)


# ---- floors and stairs ----------------------------------------------------------------------------------------------------------------
def flags(mat=M.flagstone.tinted(.62, .57, .50), sp=3.0):
    """One cell of flagstones; the house moves the picture by the cell's place (kit.json "floors": span)."""
    flat([(-.5, .006, .5), (.5, .006, .5), (.5, .006, -.5), (-.5, .006, -.5)], mat)
    p = now()
    p.uv[-4:] = [(x / sp, -z / sp) for x, z in ((-.5, .5), (.5, .5), (.5, -.5), (-.5, -.5))]


def stair(kind, hand, what):
    """The turning stair of the kit before, a cell a piece. The foot climbs to +x; hand 1 turns left (to -z), hand -1 right."""
    w3, p = old.wall3d, old.wall3d.Part()
    hw, rh, s = .42, G / 12, hand
    w3.stair_l((1, 0), (0, s), 0.0, G, p, kind=kind, width=2 * hw)
    own, at = {'foot': ((-1.0, .48, -.5, .5), (0, 0)), 'turn': ((.48, 1.5, *sorted((-.5 * s, .48 * s))), (1, 0)), 'head': ((.5, 1.5, *sorted((.48 * s, 2.0 * s))), (1, s))}[what]
    if kind == 'stone':  # its sides are laid from blocks too
        y = lambda a, b: tuple(sorted((a * s, b * s)))
        e = hw - .012
        rects = {'foot': [(j, -.5 + .25 * j, .5, *y(-e, e)) for j in range(4)], 'turn': [(j, .5, 1 + e, *y(-e, .5)) for j in range(4)],
                 'head': [(j, 1 - e, 1 + e, *y(.5 + .25 * max(0, j - 8), 1.5)) for j in range(12)]}[what]
        low = [q for q in p.solids if q.kind == old.K_STONE and q.ht > .03]  # the plain bodies under the treads
        p.solids = [q for q in p.solids if not any(q is b for b in low)]
        for q in p.solids:
            if q.kind == old.K_STONE:  # the treads lie on the blocks
                q.o = q.o + np.array((0, 0, .012))
        if what == 'turn':
            for q in low[4:8]:
                top = q.o[2] + q.ht + .012
                p.solids.append(old.kit4_solid.Solid((0, 0, (4 * rh + top) / 2), q.R, q.poly, (top - 4 * rh) / 2, q.rgb, q.kind, q.seed, bev=0.0))
        old.blocks(p.solids, rects, rh, '#8d867a', '#6a645b', seed=1 + hand)
    old.solids(p.solids, own=own, at=at)


def flight(kind, cells, n):
    """A straight stair over two or three cells, cell n of it, climbing to +x."""
    p = old.wall3d.Part()
    old.wall3d.stair(-.5, 0, (1, 0), 0.0, G, float(cells), p, kind=kind, width=.84)
    x0, x1 = n - .52 - (.5 if n == 0 else 0), n + .48 + (.5 if n == cells - 1 else 0)
    old.solids(p.solids, own=(x0, x1, -1, 1), at=(n, 0), under=n > 0)


# ---- the yard: what the generator puts beside a house, until the owner's own models are here ------------------------------------------------
def many(*things):
    for make, x, z, h, s in things:
        make(None, at=(x, z), h=h, s=s, plan=False)


def yard(kind):
    wood, dark = M.planks_old.tinted(.85, .68, .50), M.beam
    b, k, q = f.barrel, f.crate, f.sack
    if kind.startswith('barrels'):
        many(*[(b, -.20, -.12, 0, .92), (b, .26, .16, 0, .84), (b, .22, -.30, 0, .70)][:int(kind[-1])])
    elif kind.startswith('crates'):
        many(*[(k, -.14, -.10, 0, .62), (k, .28, .26, 0, .42), (k, -.10, -.12, .62, .44)][:int(kind[-1])])
    elif kind.startswith('sacks'):
        many(*[(q, -.20, -.06, 0, 1.0), (q, .18, .12, 0, .92), (q, .10, -.26, 0, .85)][:int(kind[-1])])
    elif kind == 'keg_stack':
        for x, y, z in ((-.24, .24, 0), (.24, .24, 0), (0, .62, 0)):
            lathe([(.17, 0), (.225, .16), (.235, .30), (.225, .44), (.17, .60)], (x, y, -.30), M.oak.tinted(.85, .62, .42), 10, rx=90)
            for d in (.12, .46):
                lathe([(.218, d), (.226, d + .04)], (x, y, -.30), M.iron, 10, rx=90, cap=False)
    elif kind == 'tavern_bench':
        beam((-.45, .44, 0), (.45, .44, 0), .32, .06, wood)
        for x in (-.34, .34):
            obox((x, .21, 0), (.06, .42, .28), dark)
        lathe([(.055, 0), (.055, .13), (.045, .13)], (.18, .47, .03), M.brass, 8)
    elif kind == 'log_pile':
        c.logs_pile(0, 0, 0, .92, .62, .55, r=.075)
        for x in (-.47, .47):
            beam((x, 0, .10), (x, .74, .10), .06, .06, dark, sag=0)
    elif kind == 'sawhorse':
        for z in (-.24, .24):
            beam((-.36, 0, z - .06), (-.02, .62, z), .06, .06, dark, sag=0), beam((.36, 0, z - .06), (.02, .62, z), .06, .06, dark, sag=0)
        beam((0, .62, -.36), (0, .62, .36), .10, .10, dark, sag=0)
        beam((-.46, .72, .06), (.44, .70, -.04), .18, .16, M.bark)
        rock((.2, .02, .25), (.3, .05, .24), M.oak)
    elif kind == 'chopping_block_out':
        lathe([(.24, 0), (.21, .10), (.21, .46)], (0, 0, 0), M.bark, 10)
        flat([(math.cos(a) * .20, .465, -math.sin(a) * .20) for a in np.arange(10) * .6283], M.oak)
        beam((.02, .50, 0), (.36, .84, .10), .035, .04, M.oak.tinted(.7, .5, .35), sag=0)
        obox((.03, .54, .0), (.16, .13, .04), M.iron, 0, 0, 40)
        for i in range(4):
            beam((R.uniform(-.42, .1), .05, R.uniform(.22, .42)), (R.uniform(.12, .42), .06, R.uniform(.22, .42)), .10, .09, M.bark, sag=0)
    elif kind == 'cloth_bolts':
        obox((0, .32, 0), (.86, .05, .46), wood)
        for x in (-.36, .36):
            obox((x, .15, 0), (.06, .30, .40), dark)
        for i, t in enumerate(((.85, .28, .22), (.34, .42, .66), (.88, .66, .30), (.42, .56, .38))):
            lathe([(.075, 0), (.075, .44)], (-.27 + i * .18, .42 if i != 1 else .42, -.22), M.cloth.tinted(*t), 8, rx=90)
    elif kind == 'dye_vats':
        for x, z, t in ((-.24, -.08, (.30, .38, .72)), (.24, .12, (.80, .26, .24))):
            lathe([(.20, 0), (.24, .40), (.215, .40), (.205, .34)], (x, 0, z), M.oak.tinted(.7, .52, .36), 10, cap=False)
            flat([(x + math.cos(a) * .21, .35, z - math.sin(a) * .21) for a in np.arange(10) * .6283], M.glass.tinted(*t))
            lathe([(.236, .28), (.243, .33)], (x, 0, z), M.iron, 10, cap=False)
    elif kind == 'glow_bottles':
        many((k, 0, 0, 0, .52))
        for x, z, t in ((-.12, .06, (.5, 1.1, .6)), (.06, -.08, (.5, .7, 1.2)), (.14, .10, (1.2, .6, 1.0))):
            lathe([(.055, 0), (.065, .09), (.022, .15), (.024, .20)], (x, .53, z), glow('C', level=.35, tint=t), 7)
    elif kind == 'hay_bales':
        for x, y, z, t in ((-.12, .20, -.16, 4), (.04, .20, .26, -7), (-.02, .58, .02, 12)):
            obox((x, y, z), (.78, .38, .38), M.hay, t)
            for s in (-.2, .2):
                obox((x + s, y, z), (.025, .39, .39), M.rope, t)
    elif kind == 'coal_heap':
        lathe([(.46, 0), (.34, .16), (.16, .30), (0, .34)], (0, 0, 0), M.scree.tinted(.22, .22, .24), 10)
        for i in range(14):
            a, r = R.uniform(0, 6.28), R.uniform(.05, .44)
            rock((math.cos(a) * r, .34 * (1 - r / .5) + .02, math.sin(a) * r), R.uniform(.08, .15), M.scree.tinted(.20, .20, .22))
    elif kind == 'quench_barrel':
        lathe([(.24, 0), (.29, .30), (.26, .62), (.235, .62), (.23, .54)], (0, 0, 0), M.oak.tinted(.6, .46, .34), 12, cap=False)
        flat([(math.cos(a) * .24, .55, -math.sin(a) * .24) for a in np.arange(12) * .5236], M.glass.tinted(.4, .5, .55))
        for y in (.14, .48):
            lathe([(.283, y), (.288, y + .05)], (0, 0, 0), M.iron, 12, cap=False)
        beam((.02, .50, .02), (.20, .96, .12), .03, .03, M.iron, sag=0)
    elif kind == 'anvil_out':
        lathe([(.24, 0), (.22, .42)], (0, 0, 0), M.bark, 10)
        steel = M.iron.tinted(1.2, 1.2, 1.25)
        obox((0, .47, 0), (.26, .09, .20), steel), obox((0, .55, 0), (.15, .10, .12), steel), obox((-.02, .65, 0), (.42, .12, .17), steel)
        lathe([(.075, 0), (.05, .12), (.0, .24)], (.18, .66, 0), steel, 8, rz=-90)
        beam((-.10, .73, .03), (.12, .73, -.10), .03, .03, M.oak, sag=0), obox((-.12, .745, .04), (.07, .07, .13), M.iron, 30)
    elif kind == 'trough_out':
        obox((0, .16, 0), (.92, .05, .40), wood)
        for z in (-.21, .21):
            obox((0, .30, z), (.96, .28, .05), wood, 0, 8 if z > 0 else -8)
        for x in (-.46, .46):
            obox((x, .28, 0), (.05, .30, .42), dark), obox((x * .8, .07, 0), (.08, .14, .44), dark)
        flat([(-.44, .36, .20), (.44, .36, .20), (.44, .36, -.20), (-.44, .36, -.20)], M.glass.tinted(.45, .60, .66))
    elif kind == 'drying_hides':  # against the wall: z = 0 is its face
        for x in (-.44, .44):
            beam((x, 0, .16), (x, 1.62, .10), .06, .06, dark, sag=0)
        beam((-.48, 1.55, .11), (.48, 1.55, .11), .05, .05, dark, sag=.02)
        for x, w, t in ((-.20, .36, (.95, .72, .50)), (.21, .34, (.72, .50, .34))):
            v = [(x + a * w / 2, 1.0 + b * .52, .14 + .02 * (i % 2)) for i, (a, b) in enumerate(((-.5, -1), (.5, -.94), (1, -.72), (.72, 0), (1, .62), (.55, 1), (-.55, 1), (-1, .64), (-.74, .05), (-1, -.74)))]
            add(v, [list(range(10)), list(range(10))[::-1]], [(a[0], a[1]) for a in v] + [(a[0], a[1]) for a in v][::-1], M.leather.tinted(*t).pick())
    elif kind == 'herbs_hanging':
        beam((-.42, 1.80, .10), (.42, 1.80, .10), .04, .04, dark, sag=0)
        for x in (-.40, .40):
            beam((x, 1.80, 0), (x, 1.80, .12), .04, .05, dark, sag=0)
        for i in range(4):
            c.herbs(-.29 + i * .195, 1.78, .10, 1.0)
    elif kind == 'tool_rack_out':
        for y in (.95, 1.45):
            beam((-.44, y, .04), (.44, y, .04), .04, .09, dark, sag=0)
        for i, x in enumerate((-.32, -.08, .16, .34)):
            beam((x, .30 + i * .07, .09), (x + .02, 1.56, .08), .035, .035, M.oak, sag=0)
            obox((x + .02, 1.60 - (i == 2) * .04, .09), ((.20, .05, .16, .10)[i], (.07, .24, .10, .20)[i], .03), M.iron.tinted(1.1, 1.1, 1.15))
    else:
        raise KeyError(kind)


def lantern():
    c.lantern(None, 0, 1.52, .26, 0, 1.0, 'B')
    beam((0, 1.95, .0), (0, 1.95, .30), .05, .05, IRON, sag=0)
    tube([(0, 1.93, .26), (0, 1.86, .26)], .008, M.iron, 3)


# ---- the list ----------------------------------------------------------------------------------------------------------------------
YARD = ('anvil_out barrels_1 barrels_2 barrels_3 chopping_block_out cloth_bolts coal_heap crates_1 crates_2 crates_3 drying_hides dye_vats glow_bottles hay_bales '
        'herbs_hanging keg_stack log_pile quench_barrel sacks_1 sacks_2 sacks_3 sawhorse tavern_bench tool_rack_out trough_out').split()
SIGNS = 'alchemist bank blacksmith carpenter fishmonger general_store healer inn_tavern mages_guild rangers_guild tailor warriors_guild'.split()
KIT = {}  # id or sheet/id -> its row in kit.json


def row(key, mesh, part_, turn=0, **more):
    KIT[key] = {'mesh': mesh, 'part': part_, 'turn': turn, **more}


def sides(sheet, i, mesh, part_, **more):
    """A wall piece: _L looks south, _R east, the same model turned by its wall's direction."""
    for s in 'LR':
        row('%s%s_%s' % (sheet and sheet + '/', i, s), mesh, part_, 'wall', **more)


def walls(st):
    s, w = st.name + '_', 'walls4_' + st.name
    n = lambda i: s + i
    P = lambda i, make, high=True: piece(n(i), make, high)  # (no ground under them in the bake: the shader and stand.gd know it)
    P('plinth_a', lambda: st.plinth(0)), P('plinth_b', lambda: st.plinth(1))
    P('plinth_corner', st.plinth_corner), P('plinth_corner_in', st.plinth_corner_in)
    P('corner', lambda: st.corner(FOOT, G)), P('corner_up', lambda: st.corner(0, UP), True)
    P('corner_in', lambda: st.corner_in(FOOT, G)), P('corner_in_up', lambda: st.corner_in(0, UP), True)
    for k, a in enumerate('abcd'):
        P('wall_' + a, lambda k=k: st.plain(k, FOOT, G, 0))
        P('upper_' + a, lambda k=k: st.plain((0, 1, 2, 3)[k], 0, UP, G), True)
    P('window_a', lambda: st.opening(FOOT, G, .98, .72, 1.02, 0, 0)), P('window_b', lambda: st.opening(FOOT, G, .98, .72, 1.02, 0, .26))
    P('upper_window_a', lambda: st.opening(0, UP, .62, .72, .98, G, .24), True), P('upper_window_b', lambda: st.opening(0, UP, .62, .72, .98, G, 0), True)
    P('door', lambda: door(st, 0)), P('door_open', lambda: door(st, 82))
    P('shop', lambda: shop(st, True)), P('shop_shut', lambda: shop(st, False))
    P('in_wall', lambda: st.inside(''), False), P('in_door', lambda: st.inside('door'), False)
    def in_window():
        st.inside('' if st.name in ('timber', 'fieldstone', 'sandstone', 'adobe') else 'window')
        window('z', .01, .02, 1.12, .60, .82, None, WOOD, (3, 3))
    P('in_window', in_window, False)
    P('stub_a', lambda: stub(st, 'a')), P('stub_b', lambda: stub(st, 'b')), P('stub_door', lambda: stub(st, 'door')), P('step_l', lambda: step_end(st, -1)), P('step_r', lambda: step_end(st, 1))
    P('upper_door', lambda: upper_door(st))
    if not st.wooden:
        P('window_c', lambda: st.opening(FOOT, G, 1.22, .46, .70, 0, 0)), P('upper_window_c', lambda: st.opening(0, UP, .78, .46, .70, G, .2)), P('buttress', lambda: buttress(st))
    P('jetty', lambda: st.jetty(-.5, .5), True), P('jetty_lo', lambda: st.jetty(-.38, .5), True), P('jetty_hi', lambda: st.jetty(-.5, .38), True)
    P('jetty_lohi', lambda: st.jetty(-.38, .38), True), P('jetty_corner', st.jetty_corner, True)
    two = lambda i: [n(i + '_a'), n(i + '_b')]
    sides(w, 'plinth', two('plinth'), 'base')
    row(w + '/plinth_corner', n('plinth_corner'), 'base'), row(w + '/plinth_corner_inner', n('plinth_corner_in'), 'base')
    row(w + '/post_outer', n('corner'), 'front_wall'), row(w + '/post_outer_upper', n('corner_up'), 'up_front')
    row(w + '/post_inner', n('corner_in'), 'front_wall'), row(w + '/post_inner_upper', n('corner_in_up'), 'up_front')
    sides(w, 'wall_plain', two('wall') + ([] if st.wooden else [n('wall_a'), n('buttress')]), 'front_wall'), sides(w, 'wall_plain2', [n('wall_c'), n('wall_d')] + ([] if st.wooden else [n('buttress')]), 'front_wall'), sides(w, 'wall_plain3', n('wall_d'), 'front_wall')
    more = lambda i: two(i) + ([] if st.wooden else [n(i + '_c')])
    sides(w, 'wall_window', more('window'), 'front_wall'), sides(w, 'upper_window', more('upper_window'), 'up_front'), sides(w, 'upper_door', n('upper_door'), 'up_front')
    sides(w, 'stub_step_l', n('step_l'), 'stub'), sides(w, 'stub_step_r', n('step_r'), 'stub')
    sides(w, 'upper_plain', [n('upper_' + a) for a in 'abcd'], 'up_front')
    sides(w, 'wall_door_closed', n('door'), 'front_door'), sides(w, 'wall_door_open', n('door_open'), 'front_door_open')
    sides(w, 'shop_open', n('shop'), 'front_wall'), sides(w, 'shop_bay', n('shop'), 'front_wall'), sides(w, 'shop_closed', n('shop_shut'), 'front_wall')
    sides(w, 'interior_plain', n('in_wall'), 'in_walls'), sides(w, 'interior_window', n('in_window'), 'in_walls'), sides(w, 'interior_door', n('in_door'), 'in_walls')
    sides(w, 'stub_plain', two('stub'), 'stub'), sides(w, 'stub_window', n('stub_a'), 'stub'), sides(w, 'stub_door', n('stub_door'), 'stub')
    a = 'addons4_' + st.name
    sides(a, 'jetty', n('jetty'), 'up_front'), sides(a, 'jetty_joists', st.bracket, 'up_front')
    row(a + '/jetty_corner', n('jetty_corner'), 'up_front')
    for e in ('lo', 'hi', 'lohi'):  # (low and high end along the run: for a wall that looks east the run goes against the model's x)
        row('%s/jetty_%s_L' % (a, e), n('jetty_' + e), 'up_front', 'wall')
        row('%s/jetty_%s_R' % (a, e), n('jetty_' + {'lo': 'hi', 'hi': 'lo'}.get(e, e)), 'up_front', 'wall')
    for i in range(6):
        for shape in ('up', 'dn', 'pk'):
            for pn, p in PITCH.items():
                if i > (2 if pn == 'steep' else 5):
                    continue
                g = '%sgable_%s_%s%d' % (s, pn, shape, i)
                piece(g, lambda m=i, p=p, shape=shape: st.gable(m, p, shape), True)
                sh = 'roofs_%s_gables_%s/' % (pn, st.name)
                other = {'up': 'dn', 'dn': 'up', 'pk': 'pk'}[shape]  # (turned to look east, left and right change places)
                row('%sgy_%s%d' % (sh, shape, i), g, 'roof', up=2.41)
                row('%sgx_%s%d' % (sh, other, i), g, 'roof', 90, up=2.41)
    for i in (1, 2, 3):
        g = '%sgable_steep_flat%d' % (s, i)
        piece(g, lambda m=i: st.gable(m, 1.0, 'flat'), True)
        for ax, t in (('gy', 0), ('gx', 90)):
            row('roofs_steep_gables_%s/%s_flat%d' % (st.name, ax, i), g, 'roof', t, up=2.41)


def roofs(cv, st):
    for pn, p in PITCH.items():
        if pn not in cv.pitches:
            continue
        s = '%s_%s_' % (cv.name, pn)
        sh = 'roofs_' + pn + ('' if cv.name == 'slate' else '_' + cv.name) + '/'
        P = lambda i, make: piece(s + i, make, True)
        for k, a in enumerate('abc'):
            P('mid_' + a, lambda k=k, p=p: slope(cv, p, 'mid', k == 2))
            P('eave_' + a, lambda k=k, p=p: slope(cv, p, 'eave', k == 1))
        P('peak_a', lambda p=p: slope(cv, p, 'peak')), P('peak_b', lambda p=p: slope(cv, p, 'peak'))
        for h, a in ((1, 'r'), (-1, 'l')):
            for kind in ('end', 'eave_end', 'peak_end'):
                P('%s_%s' % (kind, a), lambda h=h, kind=kind, p=p: slope(cv, p, kind.replace('end', ''), 0, h))
            P('rim_' + a, lambda h=h, p=p: cv.rim(p, -h, -.5, .5, False))
            P('rim_foot_' + a, lambda h=h, p=p: cv.rim(p, -h, -.5, .5, True))
            P('rim_peak_' + a, lambda h=h, p=p: cv.rim(p, -h, h * .5, 0, False))
        P('hip', lambda p=p: hip(cv, p, False)), P('hip_eave', lambda p=p: hip(cv, p, True))
        for x_way, a in ((True, 'x'), (False, 'y')):
            P('hip_far_' + a, lambda x_way=x_way, p=p: hip_far(cv, p, False, x_way)), P('hip_far_eave_' + a, lambda x_way=x_way, p=p: hip_far(cv, p, True, x_way))
        P('valley', lambda p=p: valley(cv, p)), P('valley_tip', lambda p=p: valley_corner(cv, p))
        P('dormer', lambda p=p: dormer(cv, st, p, 1.0)), P('dormer_small', lambda p=p: dormer(cv, st, p, .78))
        three = lambda i: [s + i + '_' + a for a in 'abc']
        for ax, t, hand in (('rx', 0, 'r'), ('ry', 90, 'l')):
            put = lambda i, mesh, turn=t, **m: row(sh + ax + '_' + i, mesh, 'roof', turn, **{'up': 2.41, **m})
            put('mid', three('mid')), put('mid2', three('mid')[::-1]), put('eave', three('eave')), put('peak', [s + 'peak_a', s + 'peak_b'])
            put('end', s + 'end_' + hand), put('eave_end', s + 'eave_end_' + hand), put('peak_end', s + 'peak_end_' + hand)
            put('cap', [cv.name + '_cap_a', cv.name + '_cap_b'], up=2.474, once=True), put('cap_end', cv.name + '_cap_end', 0 if ax == 'rx' else 270, up=2.474, once=True)
            put('deck', 'deck')
        g = {'gy': (0, 'l'), 'gx': (90, 'r')}
        for ax, (t, hand) in g.items():
            for i in range(6 if pn == 'shallow' else 3):
                row('%s%s_dn%d_rim' % (sh, ax, i), s + ('rim_' if i else 'rim_foot_') + hand, 'roof', t, up=2.41)
                row('%s%s_pk%d_rim' % (sh, ax, i), s + 'rim_peak_' + hand, 'roof', t, up=2.41)
                row('%s%s_up%d_rim' % (sh, ax, i), '', 'roof')  # (the slope's own end piece has this edge)
            for i in (1, 2, 3):
                row('%s%s_flat%d_rim' % (sh, ax, i), '', 'roof')
        for i, mesh in (('hip_mid', 'hip'), ('hip_eave', 'hip_eave'), ('hip_far_x_mid', 'hip_far_x'), ('hip_far_x_eave', 'hip_far_eave_x'), ('hip_far_y_mid', 'hip_far_y'),
                        ('hip_far_y_eave', 'hip_far_eave_y'), ('val_mid', 'valley'), ('val_top', 'valley'), ('val_corner', 'valley_tip')):
            row(sh + i, s + mesh, 'roof', 0, up=2.41)
        for i, mesh in (('dormer', 'dormer'), ('dormer2', 'dormer_small')):
            row(sh + i + '_x', s + mesh, 'roof', 0, up=2.41), row(sh + i + '_y', s + mesh, 'roof', 90, up=2.41)
    piece(cv.name + '_cap_a', lambda: cv.cap(.5), True), piece(cv.name + '_cap_b', lambda: cv.cap(.5, 1), True), piece(cv.name + '_cap_end', lambda: cv.cap(END), True)


def shared():
    for k, a in enumerate(('chimney_rough', 'chimney_rough2', 'chimney_rough3')):  # of field stones, on the log houses (put_right)
        piece(a, lambda: None, True)
        row('chimneys4/' + a, a, 'roof', 0, up=2.41 + .37)
    for k, a in enumerate(('chimney', 'chimney2', 'chimney3')):
        piece(a, lambda k=k: chimney(k), True)
        row('chimneys4/' + a, a, 'roof', 0, up=2.41 + .37)  # (the 2D kit sets its anchor 0.4 steps under the ridge)
    piece('deck', lambda: deck(None, 0), True)
    piece('joists', joists, True), piece('vigas', vigas, True), piece('balcony', balcony, True), piece('porch_steps', porch_steps), piece('porch_roof', porch_roof, True), piece('lean_post', lean_post)
    for n in (2, 3, 4):
        piece('porch_%d' % n, lambda n=n: porch(n))
    for n in (1, 2, 3):
        piece('lean_%d' % n, lambda n=n: lean_to(n))
    for st in STYLES:
        a = 'addons4_' + st
        sides(a, 'balcony', 'balcony', 'up_front'), sides(a, 'porch_steps', 'porch_steps', 'base'), sides(a, 'porch_roof', 'porch_roof', 'front_wall'), row(a + '/lean_post', 'lean_post', 'front_wall')
        for i, n, mesh in (('porch_long2', 2, 'porch_2'), ('porch_long3', 3, 'porch_3'), ('porch_long4', 4, 'porch_4'), ('lean_roof', 1, 'lean_1'), ('lean_to2', 2, 'lean_2'), ('lean_to3', 3, 'lean_3')):
            # (a run starts at its first cell; the model turned to look east runs to -z, so it is put at the run's other end)
            row('%s/%s_L' % (a, i), mesh, 'front_wall', 'wall'), row('%s/%s_R' % (a, i), mesh, 'front_wall', 'wall', **({'along': n - 1} if n > 1 else {}))
    for t in SIGNS:
        piece('sign_' + t, lambda t=t: sign(t), True)
        sides('signs4', 'sign_' + t, 'sign_' + t, 'front_wall')
    piece('lantern', lantern, True), sides('props', 'lantern_wall', 'lantern', 'front_wall')
    for t in ('red', 'green', 'ochre'):
        piece('awning_' + t, lambda t=t: awning(t), True)
        sides('props', 'awning1_' + t, 'awning_' + t, 'front_wall')
    sides('props', 'awning', 'awning_red', 'front_wall')
    piece('flower_box', flower_box, True), sides('greenery', 'flower_box', 'flower_box', 'front_wall')
    for t in YARD:
        piece('yard_' + t, lambda t=t: yard(t))
        if t in ('drying_hides', 'herbs_hanging', 'tool_rack_out'):
            sides('dressing', t, 'yard_' + t, 'front_wall')
        else:
            row('dressing/' + t, 'yard_' + t, 'base')
    for st in STYLES.values():
        if st.wooden:
            continue
        n, sh = st.name + '_', 'roofs_flat_%s/' % st.name
        for k, a in enumerate('ab'):
            piece(n + 'parapet_' + a, lambda k=k, st=st: st.parapet(k), True), piece(n + 'parapet_back_' + a, lambda k=k, st=st: st.parapet_back(k), True)
        piece(n + 'pier', st.pier, True), piece(n + 'parapet_in', st.parapet_inner, True)
        deck_ = {'fieldstone': 'flat_deck', 'castlestone': 'flat_deck'}.get(st.name, 'flat_deck_' + st.name)
        piece(deck_, lambda st=st: flat_deck(st), True)
        for e in ('', '_nx', '_ny', '_ny_nx', '_ny_px', '_px', '_py', '_py_nx', '_py_px'):
            row(sh + 'flat_deck' + e, deck_, 'roof', 0, up=-.05, shift=round(st.deck[1], 4))
        sides(sh[:-1], 'parapet', [n + 'parapet_a', n + 'parapet_b'], 'roof', up=-.05), sides(sh[:-1], 'parapet_back', [n + 'parapet_back_a', n + 'parapet_back_b'], 'roof', up=-.05)
        row(sh + 'parapet_inner', n + 'parapet_in', 'roof', 0, up=-.05)
        for i, t in (('front', 0), ('right', 90), ('back', 180), ('left', 270)):
            row(sh + 'pier_' + i, n + 'pier', 'roof', t, up=-.05)
    piece('floor_flags', flags), piece('floor_boards', lambda: flags(M.planks_old.tinted(.86, .66, .47), 3.0)), piece('floor_tiles', lambda: flags(M.terracotta.tinted(.66, .58, .50), 2.0))
    for kind in ('wood', 'stone'):
        for hand, h in ((1, 'l'), (-1, 'r')):
            for what in ('foot', 'turn', 'head'):
                n = 'stair_%s_%s_%s' % (kind, h, what)
                piece(n, lambda kind=kind, hand=hand, what=what: stair(kind, hand, what), True)
                for d, t in (('px', 0), ('py', 90), ('nx', 180), ('ny', 270)):
                    row('stairs4_l/stairL_%s_%s_%s_%s' % (kind, d, h, what), n, 'in_furniture', t)
        for cells, names in ((3, ('bottom', 'mid', 'top')), (2, ('2bottom', '2top'))):
            for k, what in enumerate(names):
                n = 'flight_%s_%s' % (kind, what)
                piece(n, lambda kind=kind, cells=cells, k=k: flight(kind, cells, k), True)
                for d, t in (('px', 0), ('py', 90), ('nx', 180), ('ny', 270)):
                    row('stairs4/stair_%s_%s_%s' % (kind, d, what), n, 'in_furniture', t)


def write_kit():
    """kit.json keeps the tavern's rows of stage 1 (the short ids and the furniture); the rows of sheets are written anew."""
    path = os.path.join(REPO, 'data', 'world3d', 'kit.json')
    d = json.load(open(path, encoding='utf-8'))
    mine = tuple(sorted({k.split('/')[0] + '/' for k in KIT}))
    keep = {k: v for k, v in d['pieces'].items() if not k.startswith(mine)}
    keep['chimney2']['up'] = 2.23  # (the new chimney is shorter above the ridge than the tavern's was)
    d['about'] = ('Made by tools/world3d/kit/houses.py, except the ids without a sheet (the tavern of stage 1) and "furniture". "<sheet>/<id>" of a piece of BuildingKit.assemble (sheet without '
                  '"kit4/") -> mesh (a list: one of them by the dice of its place; "": nothing to put), part (GUIDE.md 3.5), turn ("wall" = by its direction, or degrees), up (units above the piece\'s z), '
                  'once (the 2D kit draws it twice, the first counts), along (cells further along the wall). run: layer -> pictures added to u for each cell along the piece. '
                  'own: how a model\'s name begins -> the picture array sculpted for it (its layers from 37). walk: its models follow each other along the wall. '
                  'shift = pictures added to u for each cell along x, and taken from v along z. How they are put together, the roof that sags and the tints: tools/world3d/kit/stand.gd.')
    d['run'] = {str(k): round(v, 4) for k, v in RUN.items()}
    d['own'] = {'log_': 'kit_log', 'chimney_rough': 'kit_log'}
    d['floors'] = {'planks': {'mesh': ['floor_boards'], 'span': 3.0, 'shift': 0.3333}, 'flagstone': {'mesh': ['floor_flags'], 'span': 3.0, 'shift': 0.3333}, 'tiles': {'mesh': ['floor_tiles'], 'span': 2.0, 'shift': 0.5}}
    d['pieces'] = {**keep, **dict(sorted(KIT.items()))}
    order = ('about', 'run', 'own', 'floors', 'pieces', 'furniture')
    out = ['{']
    for k in order:
        v = d[k]
        if k in ('pieces', 'furniture', 'floors'):
            out.append('"%s": {' % k)
            out += ['\t%s: %s%s' % (json.dumps(i), json.dumps(r), ',' if n < len(v) - 1 else '') for n, (i, r) in enumerate(v.items())]
            out.append('}' + (',' if k != order[-1] else ''))
        else:
            out.append('%s: %s,' % (json.dumps(k), json.dumps(v)))
    out.append('}')
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for st in STYLES.values():
        walls(st)
    for cv, st in (('slate', 'timber'), ('thatch', 'fieldstone'), ('clay', 'adobe'), ('log', 'log')):
        roofs(COVERS[cv], STYLES[st])  # (the style lends its walls to the dormers)
    shared()
    import old_pieces
    global OLD
    OLD = old_pieces.dress(PIECES, HIGH, KIT)
    import insides
    OLD.update(insides.dress(PIECES))
    write_kit()
    only = OPT.get('only', '').split(',') if OPT.get('only') else []
    folder = os.path.join(BUILD, 'kit')
    os.makedirs(folder, exist_ok=True)
    marks = os.path.join(folder, 'baked.json')
    baked = json.load(open(marks)) if os.path.isfile(marks) else {}
    todo, count = [], {}
    for n, (i, make) in enumerate(PIECES.items()):
        if only and not any(w in i for w in only):
            continue
        R.seed(int(hashlib.md5(i.encode()).hexdigest()[:8], 16))
        NOW[0] = i
        with part('in_' + i):
            make()
        own = PARTS['in_' + i]
        for m in own.m:  # (a tint over 1 is cut off when its openness is baked: another hue in the open than in the shade)
            t = tuple(m['tint'])
            if max(t) > 1 and m['layer'] < 61:
                m['tint'] = tuple(v / max(t) for v in t)
        twin = [k for k in PARTS if k.startswith('in_' + i + '_') and k[-2:] in ('_m', '_o', '_b') and k[3:-2] == i]
        if twin:
            raise ValueError('%s uses a model of the owner: give it a piece of its own' % i)
        count[i] = sum(len(q) - 2 for q in own.f)
        mark = hashlib.md5(pickle.dumps(([v.round(5).tobytes() for v in own.v], own.f, [tuple(np.round(q, 5)) for q in own.uv], [(m['layer'], tuple(m['tint'])) for m in own.m], own.s, i in HIGH, i in OLD))).hexdigest()
        if baked.get(i) != mark or not os.path.isfile(os.path.join(REPO, 'assets', 'world3d', 'kit', i + '.glb')):
            todo.append((i, mark))
        else:
            del PARTS['in_' + i]
    jobs = int(OPT.get('jobs', '4'))
    for n in range(jobs):
        for q in ('blend', 'json'):
            path = os.path.join(folder, 'houses_%d.%s' % (n, q))
            if os.path.isfile(path):
                os.remove(path)
    objs = {}
    for i, _ in todo:
        o = build(PARTS['in_' + i])
        o.users_collection[0].name = 'piece_' + i
        o.users_collection[0]['high'] = 1 if i in HIGH else 0
        o.users_collection[0]['inset'] = 1 if i in OLD else 0
        objs[i] = o.users_collection[0]
    for n in range(jobs):
        mine = sorted(todo, key=lambda q: -count[q[0]])[n::jobs]
        if mine:
            names = {i for i, _ in mine}
            for i, col in objs.items():  # (bake_piece.py takes what is called piece_...)
                col.name = ('piece_' if i in names else 'other_') + i
                for o in col.objects:  # (all stand at one place: the others would darken it)
                    o.hide_render = i not in names
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, 'houses_%d.blend' % n), copy=True)
            json.dump(dict(mine), open(os.path.join(folder, 'houses_%d.json' % n), 'w'))
    over = {i: t for i, t in count.items() if t > (300 if 'wall' in i or 'window' in i or 'door' in i or 'shop' in i or 'gable' in i or 'corner' in i else 250 if 'dormer' in i or 'yard' in i or 'sign' in i else 200)}
    print('HOUSES', len(count), 'pieces,', len(todo), 'to bake;', sum(count.values()), 'triangles; many triangles:', over, flush=True)


main()
