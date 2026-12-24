"""The kit tavern's pieces: one model per id that today's generator puts together (stages/stage_1.md, S1-20).

  blender -b --python tools/world3d/kit/tavern_kit.py -- [--sheet]

Writes build/world3d/kit/tavern_kit.blend (a collection piece_<name> each) and data/world3d/kit.json. Then:
  blender -b build/world3d/kit/tavern_kit.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit

A wall piece is one cell wide: x from -0.5 to 0.5, its foot at 0, its outer face looks to +z (south); a wall that looks east is the
same model turned by 90 degrees. A storey is 2.40 (the ground floor with its plinth) and 2.14. Both ends of a piece have the same
profile whatever the piece: rails, sills, courses and slates lie at the same heights, so any two fit beside each other.
"""
import bpy, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from setkit.core import BUILD, M, PARTS, R, add, build, glow, material, part, span_of
from setkit.build import beam, box, flat, lathe, obox, plaster, rock, stones, tube, window
from setkit.models import place, size as model_size
from setkit import clutter as c, furniture as f

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
G, UP, FOOT = 2.40, 2.14, .50  # heights: ground storey, upper storey, plinth
SLOPE = .92
WOOD, FACE = M.beam, .0
IN = M.plaster.tinted(1.0, .93, .82)


class Nobody:
    """Stands in for a Set where a word of the set kit wants to note its plan."""
    def piece(self, *_, **__):
        pass

    fx = prop_slot = piece


# ---- walls ---------------------------------------------------------------------------------------------------------------
def frame(h0, h1, rails=(), brace=0, hole=None, wall=None, post=.17):
    """Plaster between its timbers. The post stands on the left end; the next piece (or a corner post) brings the one on the right."""
    holes = [hole] if hole else []
    plaster('z', FACE, -.5, .5, h0, h1, wall, bumpy=.014, holes=holes, step=.5)
    up = (0, 0, 1)
    beam((-.5, h0, .02), (-.5, h1, .02), post, .14, WOOD, sag=0, up=up)
    beam((-.5, h1 - .10, .03), (.5, h1 - .10, .03), .16, .20, WOOD, sag=0, ends=False)
    for y in rails:
        for a, b in (((-.5, .5),) if not hole or not hole[2] - .1 < y < hole[3] + .1 else ((-.5, hole[0]), (hole[1], .5))):
            beam((a, y, .02), (b, y, .02), .12, .12, WOOD, sag=0, ends=False)
    if brace:
        lo, hi = (rails[-1] if rails else h0) + .04, h1 - .22
        beam((-.42 * brace, lo, .015), (.42 * brace, hi, .015), .10, .12, WOOD, sag=.012, up=up)


def plinth():
    stones((-.5, 0, .05), (1, 0, 0), (0, 1, 0), 1.0, FOOT - .04, M.fieldstone, (.30, .16), .06, .02, skew=.0)
    box(-.5, FOOT - .06, -.06, .5, FOOT + .02, .13, M.rough_stone.tinted(.92, .88, .82), 'x')


def plinth_corner():
    for i in range(3):
        w = .30 if i % 2 else .24
        obox((-.02, .08 + i * .155, -.02), (w, .15, .54 - w), M.fieldstone.tinted(1.0, .97, .92), R.uniform(-3, 3))
    box(-.17, FOOT - .06, -.17, .14, FOOT + .02, .14, M.rough_stone.tinted(.92, .88, .82), 'x')


def post_outer():
    beam((0, FOOT, 0), (0, G, 0), .21, .21, WOOD, sag=.004)
    beam((-.02, G - .10, .03), (.12, G - .10, .03), .18, .20, WOOD, sag=0)


def post_outer_upper():
    beam((0, 0, 0), (0, UP + .05, 0), .20, .20, WOOD, sag=.004)


RAIL = 1.42


def wall_plain():
    frame(FOOT, G, (RAIL,))


def wall_plain2():
    frame(FOOT, G, (RAIL,), 1)
    beam((-.42, FOOT + .06, .015), (.10, RAIL - .06, .015), .09, .11, WOOD, sag=.01, up=(0, 0, 1))


def wall_plain3():
    frame(FOOT, G, (RAIL,))
    beam((.02, FOOT, .02), (.02, RAIL, .02), .12, .12, WOOD, sag=0, up=(0, 0, 1))


def wall_window():
    frame(FOOT, G, (), 0, (-.32, .36, 1.02, 1.92))
    window('z', .0, .02, 1.06, .62, .80, 'B', WOOD, (2, 3))


def upper_plain():
    frame(0, UP, (1.02,), 0)


def upper_plain2():
    frame(0, UP, (1.02,), -1)
    beam((.42, .08, .015), (-.36, .98, .015), .09, .11, WOOD, sag=.01, up=(0, 0, 1))


def upper_window():
    frame(0, UP, (), 0, (-.32, .36, .62, 1.52))
    window('z', .0, .02, .66, .62, .80, 'B', WOOD, (2, 3), shutters=False, curtain=.28)


def door_frame(inner=False):
    frame(0, G, (), 0, (-.40, .40, 0, 1.92))
    for x in (-.43, .43):
        beam((x, 0, .05), (x, 1.98, .05), .12, .16, WOOD, sag=0, up=(0, 0, 1))
    beam((-.54, 1.99, .06), (.54, 1.99, .06), .18, .16, WOOD, sag=.006)
    flat([(-.40, .02, -.10), (.40, .02, -.10), (.40, 1.92, -.10), (-.40, 1.92, -.10)], glow('B', level=.10))
    flat([(-.40, .10, .12), (.40, .10, .12), (.40, .10, -.10), (-.40, .10, -.10)], M.rough_stone)


def leaf(x, turn):
    a = math.radians(turn)
    p = lambda u, y, d=0: (x + math.cos(a) * u + math.sin(a) * d, y, .02 - math.sin(a) * u + math.cos(a) * d)
    for i in range(4):
        beam(p(.10 + i * .197, .12), p(.10 + i * .197, 1.88), .190, .05, M.oak.tinted(1.0, .78, .55), sag=0, up=(math.sin(a), 0, math.cos(a)))
    for y in (.40, 1.55):
        beam(p(.02, y, .035), p(.70, y, .035), .02, .06, M.iron, sag=0)
    rock(p(.70, 1.0, .06), .06, M.brass)


def wall_door_closed():
    door_frame()
    leaf(-.40, 0)


def wall_door_open():
    door_frame()
    leaf(-.40, 82)


def interior_plain():
    plaster('z', FACE, -.5, .5, .10, G, IN, bumpy=.014, step=.6)
    for i in range(4):  # boards to the height of a chair
        beam((-.375 + i * .25, .10, .025), (-.375 + i * .25, .92, .025), .244, .04, M.planks_old.tinted(.72, .58, .46), sag=0, up=(0, 0, 1))
    beam((-.5, .95, .04), (.5, .95, .04), .09, .07, WOOD, sag=0, ends=False)
    beam((-.5, .06, .03), (.5, .06, .03), .09, .13, WOOD, sag=0, ends=False)
    beam((-.5, .10, .04), (-.5, G, .04), .15, .13, WOOD, sag=0, up=(0, 0, 1))
    beam((-.5, G - .09, .05), (.5, G - .09, .05), .18, .18, WOOD, sag=0, ends=False)


def interior_window():
    interior_plain()
    window('z', .01, .02, 1.12, .56, .74, None, WOOD, (2, 3), curtain=.0)


def stub_plain():
    stones((-.5, 0, .04), (1, 0, 0), (0, 1, 0), 1.0, .30, M.fieldstone, (.30, .15), .05, .02, skew=.0)
    box(-.5, .28, -.12, .5, .36, .12, M.oak.tinted(.75, .62, .5), 'x')


def stub_door():
    flat([(-.5, .03, .30), (.5, .03, .30), (.5, .03, -.12), (-.5, .03, -.12)], M.rough_stone)
    for s in (-1, 1):
        beam((s * .45, 0, 0), (s * .45, .36, 0), .14, .22, WOOD, sag=0)


def room_wall():
    """The thin wall between two rooms, cut low as in the finished tavern."""
    box(-.5, 0, -.05, .5, .92, .05, M.planks_old.tinted(.72, .58, .46), 'z')
    beam((-.5, .96, 0), (.5, .96, 0), .20, .08, WOOD, sag=0, ends=False)
    beam((-.5, 0, 0), (-.5, 1.12, 0), .13, .13, WOOD, sag=0)


def room_door():
    for x in (-.5, .5):
        beam((x, 0, 0), (x, 2.05, 0), .13, .13, WOOD, sag=0)
    for i in range(4):
        beam((-.36 + i * .24, .08, .0), (-.36 + i * .24, 1.30, .0), .232, .05, M.oak.tinted(1.0, .78, .55), sag=0, up=(0, 0, 1))
    beam((-.45, .35, .035), (.45, .35, .035), .03, .10, WOOD, sag=0)
    beam((-.45, 1.05, .035), (.45, 1.05, .035), .03, .10, WOOD, sag=0)


def corner_in():
    beam((.03, 0, .03), (.03, G + .02, .03), .19, .19, WOOD, sag=.004)


# ---- what hangs on walls -------------------------------------------------------------------------------------------------
def jetty():
    beam((-.5, G - .02, .10), (.5, G - .02, .10), .22, .18, WOOD, sag=0, ends=False)
    for x in (-.25, .25):
        beam((x, G - .12, -.05), (x, G - .12, .27), .13, .13, WOOD, sag=0)


def jetty_corner():
    beam((0, G - .02, -.02), (.0, G - .02, .22), .24, .20, WOOD, sag=0)
    beam((-.02, G - .02, 0), (.22, G - .02, 0), .20, .20, WOOD, sag=0)


def balcony():
    y = G + .02
    for i in range(5):
        beam((-.98 + 0, y, .12 + i * .155), (.98, y, .12 + i * .155), .148, .05, M.planks_old, sag=0)
    for x in (-.9, 0, .9):
        beam((x, y - .07, .0), (x, y - .07, .86), .11, .12, WOOD, sag=0)
        beam((x, y - .62, .06), (x, y - .10, .70), .10, .10, WOOD, sag=.01)
        beam((x, y, .82), (x, y + .86, .82), .09, .09, WOOD, sag=0)
    for x in (-.96, .96):
        beam((x, y + .84, .08), (x, y + .84, .82), .08, .07, WOOD, sag=0)
    beam((-1.0, y + .84, .82), (1.0, y + .84, .82), .10, .08, WOOD, sag=0)
    for i in range(11):
        x = -.82 + i * .164
        if abs(x) > .06:
            beam((x, y + .05, .82), (x, y + .80, .82), .045, .045, WOOD, sag=0)


def porch_steps():
    for i, (d, h) in enumerate(((.62, .07), (.32, .14))):
        box(-.62 + i * .08, 0, .05, .62 - i * .08, h, .05 + d, M.rough_stone.tinted(1.0, .96, .9), 'x')
        for k in range(2):
            rock((R.uniform(-.5, .5), .03, .05 + d), (.24, .08, .10), M.rough_stone)


def slates(poly, top, pitch, mat=None, cap=None, wide=1 / 3, rows=4, half=.5):
    """Slates over a square of roof. poly: keep(x, z) polygon clip as list of half planes (a, b, c): a x + b z + c >= 0.
    The slope falls to +z: height = top - pitch * z. Courses and joints lie on a grid, so the next cell's go on."""
    mat = mat or M.slate
    sp = span_of(mat)
    k = math.hypot(1, pitch)
    for j in range(rows):
        z0, z1 = -half + j / rows, -half + (j + 1) / rows + .05
        shift = (j % 2) * wide / 2
        x = -half - shift
        while x < half - 1e-6:
            a, b = max(x, -half), min(x + wide, half)
            x += wide
            if b - a < 1e-3:
                continue
            p = [(a, z0), (a, z1), (b, z1), (b, z0)]
            for ca, cb, cc in poly:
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
                    break
            if len(p) < 3:
                continue
            m = mat.pick()
            lift = lambda z: .012 + .045 * (z - z0) / (z1 - z0)  # the foot of a slate lies on the row below
            wob = 0 if a <= -half + 1e-6 or b >= half - 1e-6 else R.uniform(-.004, .010)
            v = [(X, top - pitch * Z + lift(Z) + wob, Z) for X, Z in p]
            add(v, [list(range(len(v)))], [(X / sp, Z * k / sp) for X, Z in p], m)
            foot = [i for i, (X, Z) in enumerate(p) if Z > z1 - 1e-6]
            if len(foot) == 2:  # its edge
                i, j2 = sorted(foot, key=lambda i: p[i][0])
                l, r = v[i], v[j2]
                add([l, (l[0], l[1] - .045, l[2]), (r[0], r[1] - .045, r[2]), r], [[0, 1, 2, 3]], [(0, 0), (0, .02), (.1, .02), (.1, 0)], M.slate.tinted(.6, .6, .62).pick())


def roof_mid():
    slates([], 0, SLOPE)


def roof_mid2():
    slates([], 0, SLOPE)
    for i in range(2):
        z = R.uniform(-.3, .3)
        obox((R.uniform(-.25, .25), -SLOPE * z + .055, z), (.30, .02, .22), M.slate.tinted(1.1, 1.08, 1.0), R.uniform(-6, 6), math.degrees(math.atan(SLOPE)))


def eave_board(x0=-.5, x1=.5):
    y = -SLOPE * .92
    beam((x0, y - .08, .90), (x1, y - .08, .90), .05, .15, WOOD, sag=0, ends=False)
    for x in (-.25, .25):
        beam((x, -SLOPE * .30 - .10, .30), (x, y - .12, .88), .09, .10, WOOD, sag=0)


def roof_eave():
    """The lowest cell, with the eave hanging over the wall."""
    slates([], 0, SLOPE, rows=4)
    row_down([])
    eave_board()


def row_down(poly):
    """Two courses more, below the cell: what hangs over."""
    sp = span_of(M.slate)
    k = math.hypot(1, SLOPE)
    for j in range(2):
        z0, z1 = .5 + j * .2, .5 + (j + 1) * .2 + (.05 if j == 0 else .03)
        x = -.5 - (j % 2) / 6
        while x < .5 - 1e-6:
            a, b = max(x, -.5), min(x + 1 / 3, .5)
            x += 1 / 3
            if b - a < 1e-3:
                continue
            v = [(X, -SLOPE * Z + .012 + .045 * (Z - z0) / (z1 - z0), Z) for X, Z in ((a, z0), (a, z1), (b, z1), (b, z0))]
            add(v, [[0, 1, 2, 3]], [(p[0] / sp, p[2] * k / sp) for p in v], M.slate.pick())
            add([v[1], (a, v[1][1] - .045, z1), (b, v[2][1] - .045, z1), v[2]], [[0, 1, 2, 3]], [(0, 0), (0, .02), (.1, .02), (.1, 0)], M.slate.tinted(.6, .6, .62).pick())


def roof_cap():
    for i in range(3):
        x = -.5 + i / 3
        lathe([(.115, 0), (.115, 1 / 3 + .02)], (x, -.03, 0), M.rough_stone.tinted(.62, .64, .68), 8, 0, 0, -90, cap=False)


def ridge_tiles(ax, az, bx, bz, h):
    """Half-round tiles down a hip."""
    n = 4
    for i in range(n):
        a, b = i / n, (i + 1) / n + .06
        p = lambda t: (ax + (bx - ax) * t, h(ax + (bx - ax) * t, az + (bz - az) * t) + .02, az + (bz - az) * t)
        tube([p(a), p(b)], .085, M.rough_stone.tinted(.62, .64, .68), 7)


def turned_slates(poly):
    """The same slates on the slope that falls to +x."""
    mark = {k: (len(p.v), len(p.f), len(p.uv), p.n) for k, p in PARTS.items()}
    slates(poly, 0, SLOPE)
    p = PARTS[NOW[0]]
    n0 = mark.get(NOW[0], (0, 0, 0, 0))
    for i in range(n0[0], len(p.v)):
        v = p.v[i].copy()
        p.v[i] = np.stack([v[:, 2], v[:, 1], -v[:, 0]], axis=1)


def hip(eave=False):
    h = lambda x, z: -SLOPE * max(x, z)
    slates([(-1, 1, 0)], 0, SLOPE)  # z >= x: falls to the south
    turned_slates([(1, 1, 0)])  # after the turn x' = z, z' = -x: keep x' >= z'
    ridge_tiles(-.5, -.5, .5 + (.42 if eave else 0), .5 + (.42 if eave else 0), h)
    if eave:
        for s in (0, 1):  # the corner that hangs over
            put = (lambda a, b: (a, -SLOPE * b, b)) if s == 0 else (lambda a, b: (b, -SLOPE * b, a))
            for j in range(2):
                z0, z1 = .5 + j * .2, .5 + (j + 1) * .2 + .03
                q = [put(-.5, z0), put(-.5, z1), put(z1, z1), put(z0, z0)]
                q = [(a, b + .012 + (.045 if i in (1, 2) else 0), c_) for i, (a, b, c_) in enumerate(q)]
                add(q if s == 0 else q[::-1], [[0, 1, 2, 3]], [(a, c_) for a, b, c_ in (q if s == 0 else q[::-1])], M.slate.pick())
        y = -SLOPE * .92 - .08
        beam((-.5, y, .90), (.93, y, .90), .05, .15, WOOD, sag=0)
        beam((.90, y, -.5), (.90, y, .93), .05, .15, WOOD, sag=0)


def hip_mid():
    hip()


def hip_eave():
    hip(True)


def hip_far(eave=False):
    turned_slates([(-1, 1, 0)])  # x' >= -z'
    ridge_tiles(-.5, .5, .5 + (.42 if eave else 0), -.5 - (.42 if eave else 0), lambda x, z: -SLOPE * max(x, -z))
    if eave:
        for j in range(2):
            z0, z1 = .5 + j * .2, .5 + (j + 1) * .2 + .03
            q = [(z0, -SLOPE * z0 + .012, .5), (z1, -SLOPE * z1 + .057, .5), (z1, -SLOPE * z1 + .057, -z1), (z0, -SLOPE * z0 + .012, -z0)]
            add(q, [[0, 1, 2, 3]], [(a, c_) for a, b, c_ in q], M.slate.pick())
        beam((.90, -SLOPE * .92 - .08, .5), (.90, -SLOPE * .92 - .08, -.93), .05, .15, WOOD, sag=0)


def hip_far_mid():
    hip_far()


def hip_far_eave():
    hip_far(True)


def chimney():
    for y0, y1, w in ((-.6, 1.05, .36), (1.05, 1.18, .42)):
        for s in range(2):
            o = ((-w, y0, w), (1, 0, 0)) if s == 0 else ((w, y0, w), (0, 0, -1))
            stones(o[0], o[1], (0, 1, 0), w * 2, y1 - y0, M.fieldstone.tinted(.92, .9, .88), (.26, .17), .04, .02, skew=.02)
    box(-.44, 1.18, -.44, .44, 1.26, .44, M.rough_stone, 'x')
    for x in (-.18, .18):
        lathe([(.11, 0), (.095, .30), (.115, .32), (.09, .32), (.08, .1)], (x, 1.26, 0), M.clay.tinted(1.0, .75, .6), 10)


def porch_long():
    """A shed roof on posts over four cells of the wall, from x = -0.5 to 3.5."""
    a, b, d, y = -.5, 3.5, 1.05, 2.05
    for x in (a + .10, (a + b) / 2, b - .10):
        beam((x, 0, d), (x, y - .10, d), .13, .13, WOOD, sag=.004)
        beam((x, y + .52, .02), (x, y - .06, d + .22), .10, .10, WOOD, sag=0)
        beam((x + .03, y - .55, d), (x + .32 if x < b - 1 else x - .32, y - .16, d), .08, .08, WOOD, sag=.01)
    beam((a, y - .06, d), (b, y - .06, d), .15, .15, WOOD, sag=.01)
    k = .56 / 1.25
    sp = span_of(M.shingle)
    for j in range(5):
        z0, z1 = .02 + j * .25, .02 + (j + 1) * .25 + .05
        x = a - .06 - (j % 2) * .12
        while x < b + .06:
            w = R.uniform(.20, .28)
            p0, p1 = max(x, a - .06), min(x + w - .008, b + .06)
            x += w
            if p1 - p0 < .03:
                continue
            t = R.uniform(0, .01)
            add([(p0, y + .60 - k * z0 + t, z0), (p0, y + .625 - k * z1 + t, z1), (p1, y + .625 - k * z1 + t, z1), (p1, y + .60 - k * z0 + t, z0)], [[0, 1, 2, 3]],
                [(q / sp, z / sp) for q, z in ((p0, z0), (p0, z1), (p1, z1), (p1, z0))], M.shingle.tinted(.85, .78, .72).pick())
    flat([(a - .05, y + .585 - k * 1.26, 1.26), (b + .05, y + .585 - k * 1.26, 1.26), (b + .05, y + .585, .02), (a - .05, y + .585, .02)], M.planks_old.tinted(.5, .42, .36))
    beam((a - .06, y + .02, 1.28), (b + .06, y + .02, 1.28), .03, .09, WOOD, sag=0)


def lantern():
    c.lantern(None, 0, 1.52, .26, 0, 1.0, 'B')
    beam((0, 1.95, .0), (0, 1.95, .30), .05, .05, M.iron.tinted(.5, .47, .44), sag=0)
    tube([(0, 1.93, .26), (0, 1.86, .26)], .008, M.iron, 3)


def sign():
    beam((0, 2.12, .02), (0, 2.12, .86), .07, .07, M.iron.tinted(.5, .47, .44), sag=0)
    beam((0, 1.80, .04), (0, 2.08, .40), .04, .04, M.iron.tinted(.5, .47, .44), sag=0)
    for z in (.28, .72):
        tube([(0, 2.10, z), (0, 1.98, z)], .010, M.iron, 3)
    obox((0, 1.70, .50), (.06, .56, .60), M.oak.tinted(.95, .72, .5))
    for s in (-1, 1):  # a tankard on both faces
        obox((s * .035, 1.69, .48), (.02, .30, .22), M.brass.tinted(1.0, .85, .5))
        obox((s * .035, 1.86, .48), (.022, .07, .26), M.wax)
        obox((s * .035, 1.70, .63), (.02, .16, .05), M.brass.tinted(1.0, .85, .5))


# ---- inside --------------------------------------------------------------------------------------------------------------
def Same(surface, tint):
    """One tint without the dice of pick(): boards that go on in the next cell must not change there."""
    return material('floor_%02x%02x%02x' % tuple(int(v * 127) for v in tint), surface.layer, tint)


def floor(n):
    """One cell of boards along x; the joints between the boards lie at the same places in every cell."""
    cut = (-.18, .22, .0, .36)[n]
    for i in range(4):
        z = -.375 + i * .25
        ends = [-.5, cut, .5] if i == n else [-.5, .5]
        for a, b in zip(ends, ends[1:]):
            y = R.uniform(.003, .009)  # above the ground that bake_piece lays under a piece
            q = (1.0, .93, 1.05, .97)[i] * (1 + .02 * (n - 1.5)) * (.94 if a > -.5 and i == n else 1)
            m = Same(M.oak, (q * .50, q * .40, q * .33))  # (as the finished tavern's)
            flat([(a + (.004 if a > -.5 else 0), y, z + .119), (b - (.004 if b < .5 else 0), y, z + .119), (b - (.004 if b < .5 else 0), y, z - .119), (a + (.004 if a > -.5 else 0), y, z - .119)], m, (i * .27, i * .11))
    flat([(-.5, -.03, .5), (.5, -.03, .5), (.5, -.03, -.5), (-.5, -.03, -.5)], M.beam.tinted(.3, .28, .26))


def stairs():
    """Three cells in an L, as the generator turns them: the foot at the origin going west, the turn, then south along the west wall."""
    n, rise = 12, G / 12
    wood, side = M.oak.tinted(.92, .78, .62), M.beam
    k = 0
    for i in range(4):  # foot: from x = .5 to -.5
        k += 1
        x = .5 - i * .25
        box(x - .25, 0, -.46, x, k * rise, .44, wood, 'z')
    for i in range(4):  # four winders in the corner cell
        k += 1
        a, b = math.radians(90 * i / 4), math.radians(90 * (i + 1) / 4)
        o = (-.5, .5)
        edge = lambda t: (o[0] - math.tan(t) if t <= math.pi / 4 + 1e-6 else o[0] - 1.0, o[1] - 1.0 if t <= math.pi / 4 + 1e-6 else o[1] - math.tan(math.pi / 2 - t))
        p, q = edge(a), edge(b)
        pts = [o, p] + ([(o[0] - 1.0, o[1] - 1.0)] if a < math.pi / 4 - 1e-6 < b - 1e-3 and b > math.pi / 4 + 1e-3 else []) + [q]
        y = k * rise
        add([(x, y, z) for x, z in pts], [list(range(len(pts)))[::-1]], [(x, z) for x, z in pts][::-1], wood.pick())
        for (x0, z0), (x1, z1) in ((o, p), (q, o)):
            add([(x0, 0, z0), (x1, 0, z1), (x1, y, z1), (x0, y, z0)], [[0, 1, 2, 3], [3, 2, 1, 0]], [(0, 0), (1, 0), (1, y), (0, y)] * 2, wood.pick())
    for i in range(4):  # head: down the west wall to the south
        k += 1
        z = .5 + i * .25
        box(-1.46, 0, z, -.54, k * rise, z + .25, wood, 'x')
    for (x, y, z) in ((.42, rise, .44), (-.52, 4.5 * rise, .46), (-.52, 12 * rise, 1.46)):
        beam((x, y - .1, z), (x, y + .92, z), .10, .10, side, sag=0)
    beam((.42, rise + .86, .44), (-.52, 4.5 * rise + .82, .46), .07, .08, side, sag=0)
    beam((-.52, 8 * rise + .5, .5), (-.52, 12 * rise + .86, 1.46), .07, .08, side, sag=0)


def hearth():
    """The cook's fire against the west wall, turned so that its opening looks along +z."""
    W2, D = .98, .92
    for s in (-1, 1):
        stones((s * W2 - (.30 if s > 0 else 0), 0, .42), (1, 0, 0), (0, 1, 0), .30, 1.30, M.fieldstone, (.26, .17), .05, .02, skew=.02)
    stones((-W2, 0, -.50), (0, 0, 1), (0, 1, 0), D, 1.32, M.fieldstone, (.28, .18), .05, .02, skew=.02)
    stones((-W2 + .30, 0, -.36), (1, 0, 0), (0, 1, 0), W2 * 2 - .6, 1.30, M.brick.tinted(.38, .32, .30), (.24, .11), .03, .015)
    for s, x in ((1, -W2 + .30), (-1, W2 - .30)):
        flat([(x, 0, .42), (x, 0, -.36), (x, 1.30, -.36), (x, 1.30, .42)][::1 if s > 0 else -1][::-1], M.brick.tinted(.38, .32, .30))
    beam((-W2 - .08, 1.36, .38), (W2 + .08, 1.36, .38), .30, .20, M.beam, sag=.01)
    box(-W2 - .10, 1.46, -.50, W2 + .10, 1.53, .58, M.oak.tinted(.8, .66, .52), 'x')
    stones((-.62, 1.53, .16), (1, 0, 0), (0, 1, 0), 1.24, .86, M.fieldstone, (.26, .17), .04, .02, skew=.02)
    stones((-.62, 1.53, -.50), (0, 0, 1), (0, 1, 0), .66, .86, M.fieldstone, (.26, .17), .04, .02, skew=.02)
    box(-W2, -.0, -.40, W2, .06, .86, M.flagstone, 'x')
    for i in range(5):
        a = i * 1.26
        beam((math.cos(a) * .26, .11, math.sin(a) * .16 - .02), (-math.cos(a) * .10, .20 + .02 * i, -math.sin(a) * .08 - .02), .08, .08, M.bark.tinted(.45, .35, .3), sag=0)
    for i in range(6):
        rock((R.uniform(-.24, .24), .09, R.uniform(-.18, .14)), .09, glow('A', level=.22))


def shelf():
    """Bottles and jars, two cells along x, its back to -z."""
    S = Nobody()
    f.shelf(S, (-1, 0), (2, 1), high=1.9, boards=4, fill=lambda x, h, z, w: (c.jars if h > 1.0 else c.bottles)(x, h, z, w))
    p = PARTS[NOW[0]]
    p.v = [v - np.array((0, 0, .5)) for v in p.v]


def cask():
    S = Nobody()
    f.keg(S, (0, 0))
    p = PARTS[NOW[0]]
    p.v = [v - np.array((.5, 0, .5)) for v in p.v]


def barrel():
    f.barrel(None, at=(0, 0), s=1.0, plan=False)


def crate():
    f.crate(None, at=(0, 0), s=.62, plan=False, turn=6)
    f.sack(None, at=(.02, .0), h=.58, s=.9, plan=False)


def bar_gate():
    for i in range(6):
        beam((-.40 + i * .16, .18, 0), (-.40 + i * .16, 1.08 - .08 * math.sin(math.pi * (i + .5) / 6), 0), .148, .045, M.oak.tinted(1.0, .8, .6), sag=0, up=(0, 0, 1))
    for y in (.32, .84):
        beam((-.46, y, .035), (.46, y, .035), .04, .10, M.beam, sag=0)
    beam((-.40, .38, .035), (.40, .78, .035), .035, .09, M.beam, sag=0)


def candles():
    for x, z, t in ((-.05, .02, .13), (.06, -.03, .10), (.02, .08, .07)):
        c.candle(None, x, 0, z, 0, t)


def model(name, turn=0, h=0.0, x=0.0, z=0.0):
    return lambda: place(name, x, h, z, turn)


def carpet():
    c.rug(0, 0, 2.6, 1.9)


def at_middle(make, x=.5, z=.5):
    """A word of furniture.py that places by cell, moved so that its middle stands at 0, 0."""
    def run():
        make(Nobody())
        for q in PARTS.values():
            if q is PARTS.get(NOW[0]):
                q.v = [v - np.array((x, 0, z)) for v in q.v]
    return run


def long_table():
    """The table alone: its benches are pieces of their own."""
    was, f.bench = f.bench, lambda *a, **k: None
    at_middle(lambda S: f.long_table(S, (0, 0)), .5, 2)()
    f.bench = was


HIGH = ('roof_mid', 'roof_mid2', 'roof_eave', 'roof_cap', 'hip_mid', 'hip_eave', 'hip_far_mid', 'hip_far_eave', 'chimney', 'upper_plain', 'upper_plain2',
        'upper_window', 'post_outer_upper', 'jetty', 'jetty_corner', 'balcony', 'lantern', 'sign')  # nothing lies under these
PIECES = {'plinth': plinth, 'plinth_corner': plinth_corner, 'post_outer': post_outer, 'post_outer_upper': post_outer_upper, 'wall_plain': wall_plain,
          'wall_plain2': wall_plain2, 'wall_plain3': wall_plain3, 'wall_window': wall_window, 'wall_door_closed': wall_door_closed, 'wall_door_open': wall_door_open,
          'upper_plain': upper_plain, 'upper_plain2': upper_plain2, 'upper_window': upper_window, 'interior_plain': interior_plain, 'interior_window': interior_window,
          'stub_plain': stub_plain, 'stub_door': stub_door, 'corner_in': corner_in, 'room_wall': room_wall, 'room_door': room_door, 'jetty': jetty,
          'jetty_corner': jetty_corner, 'balcony': balcony, 'porch_steps': porch_steps, 'porch_long': porch_long, 'lantern': lantern, 'sign': sign,
          'roof_mid': roof_mid, 'roof_mid2': roof_mid2, 'roof_eave': roof_eave, 'roof_cap': roof_cap, 'hip_mid': hip_mid, 'hip_eave': hip_eave,
          'hip_far_mid': hip_far_mid, 'hip_far_eave': hip_far_eave, 'chimney': chimney, 'floor_a': lambda: floor(0), 'floor_b': lambda: floor(1),
          'floor_c': lambda: floor(2), 'floor_d': lambda: floor(3), 'stairs': stairs, 'hearth': hearth, 'shelf': shelf, 'cask': cask, 'barrel': barrel,
          'crate': crate, 'bar_gate': bar_gate, 'candles': candles, 'carpet': carpet, 'booth': model('booth'), 'bar': model('bar_straight'), 'bar_corner': model('bar_corner'),
          'stool': model('stool'), 'table_round': model('table_round'), 'chair': model('chair'),
          'long_table': long_table, 'side_table': at_middle(lambda S: f.table(S, (0, 0), (2, 1)), 1, .5), 'bench': at_middle(lambda S: f.bench(S, (0, 0), (2, 1)), 1, .5),
          'small_table': at_middle(lambda S: f.small_table(S, (0, 0), '')), 'low_table': at_middle(lambda S: f.low_table(S, (0, 0))),
          'armchair': at_middle(lambda S: f.armchair(S, (0, 0), 'S')), 'settle': at_middle(lambda S: f.settle(S, (0, 0), (2, 1), 'S'), 1, .5), 'bookshelf': model('bookshelf')}
NOW = ['']


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    many = {}
    for n, (i, make) in enumerate(PIECES.items()):
        R.seed(n + 3)
        NOW[0] = 'in_' + i
        with part('in_' + i):
            make()
    for name, p in list(PARTS.items()):
        o = build(p)
        if o is None:
            continue
        i = name[3:]
        o.users_collection[0].name = 'piece_' + i
        o.users_collection[0]['high'] = 1 if i in HIGH else 0
        t = sum(len(q) - 2 for q in p.f)
        many[i] = t
    out = os.path.join(BUILD, 'kit', 'tavern_kit.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('KIT OK', len(PIECES), 'pieces;', ' '.join('%s %d' % q for q in many.items()), flush=True)


main()
