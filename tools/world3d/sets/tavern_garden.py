"""The garden tavern: an L of cream plaster under clay tiles, a vine terrace in its arm, a guest room at its east end (S3-14; the recipe is GUIDE.md 7).

One bright place: the domed bread oven at the end of the way in from the street door. Copper lamps over the bar and small
iron lanterns on cords over the terrace stay weaker. Blue paint (shutters, dado, cloths) and green vines run through both.
Front plan, 22 x 13, the street is below. Furniture along a wall stands in the wall's own row. More than half the seats are outside.

      0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
  0   B B B V V p s s s s s . K K k o . E E n e .     B booths tight into two corners   V bread oven, p the stew on its hearth (the stone reaches into that cell)
  1   B B B V V p b . . . . / . . . . # E E . e .     s back bar   b bar: it turns to the back wall   K casks, o the store's crates
  2   . . . . . . b b b b b / o . . . # w . . t .     / the barkeeper's swinging door, and behind the bar the door of the store
  3   . . . . . . . o o o o # # # k . | . r r . .     o stools   # the store's low wall under its frame (it stands on the line, not in a cell)
  4   n n . . . . . . . . . . . . . . D . . . c .     k the desk where one asks for a room, D the guest room's door, E e its beds, w wardrobe, t chest, r rug
  5   t t . . . c . # # # # A A # # # # b # # # #     A the arch to the terrace, two cells wide   b washstand   n two benches at a table under the window
  6   n n . . c T c # . . . . . . c . . . n n . #
  7   . . . . . c . # . m M m . c T c . . . . . #     T round tables, c their chairs (stools at two of those outside), n a bench under the guest room's window
  8   . . . . . c . # . m M m . . c . . . . c . #     M the long table, m its benches with a free row on both long sides, h a stool at its head
  9   . . . . c T c # . m M m . . . . . . c T c #
 10   B B . . . c . # . m M m . c T c . . . c . #     no chair north of the near table: that row is the way round to the chairs by the vines
 11   B B . . . . . # . . h . . . c . . . . . . #
 12   B B # D # # # # # # # # # # # # # # # # # #     D street door; east of it the planted wall of the terrace

Made with build_set.py tavern_garden --plan=front --bake --data, then this script with --clean (see clean() below), then Godot's import.
Approved by the owner on 2026-12-27 at 17 x 13; the guest room and the longer terrace are of 2026-12-29 (the owner: taverns are the inns; "Yes garden tavern with long terrace approved.").
"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
import numpy as np
from setkit import core as core_  # noqa: E402
from setkit import models as models_  # noqa: E402

models_.LESS.update(lantern_wall=.3, stool=.55, chair=.55, table_round=.6, bed=.6, chest=.6)  # (seen small)
f, c, o = furniture, clutter, outside

W, D, H = 22, 13, 3.2
TX = 17                     # where the approved house ended: the guest room is east of it, and the terrace runs on before its window (the owner, 2026-12-29: taverns are the inns)


def _three(self):
    """pick() of the kit with three shades instead of eight: a part may hold 256 materials at most (Godot's limit for a mesh), and here every
    stone, leaf and board has a tint of its own already."""
    k = R.randrange(3)
    lum = (.94, 1.0, 1.05)[k]
    t = tuple(min(v * lum, 1.0) for v in self.tint)
    return core_.material('%s%s.%d' % (self.name, self.key, k), self.layer, t, rough=core_.ROUGH.get(self.name, .8))


core_.Surface.pick = _three  # (in this process only)
F = .30                     # inner face of the drawn walls
WX, NZ = 8.0, 6.0           # outer faces of the two walls that look onto the terrace
OX = 4.26                   # the oven's middle: beside the corner booth, straight ahead for who comes in
MAIN = ((7.35, 2.35), (3.02, 6.62))   # (h, z) of the big slope's ridge and eave
WING = ((6.55, 3.85), (3.02, 8.62))   # (h, x) of the west wing's: lower, across

CREAM = M.plaster.tinted(1, .97, .90)
LIME = M.plaster.tinted(.80, .76, .69)      # pale limestone: a picture without joints
JOINT = M.plaster.tinted(.52, .47, .40)
BLUE = M.mortar.tinted(.20, .49, 1)
PANE_ = (.24, .215, .19)                   # lit glass as the kit's PANE
PALE = M.oak.tinted(.86, .80, .74)          # honey oak
GREY = M.oak.tinted(.62, .66, .74)          # weathered
TILE = M.clay
CLOTH_B, CLOTH_W = M.cloth.tinted(.14, .34, .88), M.cloth.tinted(1, .97, .88)
GREENS = [(.36, .66, .12), (.44, .78, .14), (.28, .54, .11), (.56, .86, .18), (.40, .70, .16), (.66, .90, .20)]
step5 = lambda a, b: a + (b - a) * R.randrange(5) / 4
at5 = lambda u, v, a, b: a + (b - a) * (int(abs(math.sin(u * 12.99 + v * 78.23)) * 43758.5) % 5) / 4  # (stones() asks once per colour)
shade = lambda m, a, b: (lambda k: m.tinted(*[v * k for v in m.tint]))(step5(a, b))  # (in five steps: every new tint is a material)
unit_ = lambda v: np.array(v, float) / max(1e-9, np.linalg.norm(v))
CAM = np.array((.6124, .5, .6124))


# ---- what the kit has not: leaves with a shape, vines, clay tiles, arches, shutters -------------------------------------------
def leaf(p, tip, n, s, tint=None, simple=False):
    """One leaf at p: tip = the way its point looks, n = the way its face looks. A vine leaf has three points and a fold."""
    n = unit_(n)
    if n @ CAM < .25:
        n = unit_(n + CAM * (.5 - n @ CAM))
    t = unit_(np.array(tip) - n * (np.array(tip) @ n))
    r = np.cross(t, n)
    p = np.array(p, float)
    q = lambda a, b, d=0: p + (r * a + t * b - n * d) * s
    m = M.mortar.tinted(*(tint or R.choice(GREENS))).pick()
    u, v = R.random(), R.random()
    if simple:
        add([q(0, 0), q(.30, .45, .10), q(0, 1), q(-.30, .45, .10)], [[0, 1, 2, 3]], [(u, v), (u + .05, v + .05), (u, v + .1), (u - .05, v + .05)], m)
        return
    pts = [q(0, 0), q(0, 1.0, .10), q(.24, .58, .02), q(.56, .46, .16), q(-.24, .58, .02), q(-.56, .46, .16)]
    uv = [(u, v), (u, v + .1), (u + .03, v + .06), (u + .06, v + .05), (u - .03, v + .06), (u - .06, v + .05)]
    fs = [[0, 3, 2, 1], [0, 1, 4, 5]]
    add(pts, fs, [uv[i] for g in fs for i in g], m)


def along(path, t):
    """The place at t (0 to 1) on a line of points, and its direction."""
    q = np.array(path, float)
    L = np.linalg.norm(np.diff(q, axis=0), axis=1)
    way = t * L.sum()
    for i, l in enumerate(L):
        if way <= l or i == len(L) - 1:
            return q[i] + (q[i + 1] - q[i]) * min(1, way / l), (q[i + 1] - q[i]) / l
        way -= l


def mixed(*a, **k):
    leaf(*a, simple=R.random() < .66, **k)


def climber(path, normal, n, wide=.34, r=.045, size=(.18, .28), start=0.0, wood=True):
    """A vine up a wall: its stem, and leaves that lie over each other with their points down, in thick and thin places."""
    n0 = unit_(normal)
    side = unit_(np.cross((0, 1, 0), n0))
    if wood:
        k = 9
        tube([along(path, i / k)[0] + side * R.uniform(-.05, .05) + n0 * .05 for i in range(k + 1)], [r * (1 - .7 * i / k) for i in range(k + 1)], M.bark.tinted(.80, .72, .62), 4)
    a, b = R.uniform(0, 6), R.uniform(0, 6)
    for _ in range(n):
        t = start + (1 - start) * R.random() ** .85
        p, d = along(path, t)
        w = wide * (.55 + .45 * math.sin(t * 9 + a) * math.sin(t * 5 + b)) * (1 - .35 * t)
        s = R.uniform(*size)
        p = p + side * R.gauss(0, w) + np.array((0, R.gauss(0, w * .6), 0)) + n0 * R.uniform(.07, .20)
        mixed(p, np.array((0, -1, 0)) + side * R.uniform(-.8, .8) + n0 * .2, n0 + np.array((0, R.uniform(.1, .8), 0)) + side * R.uniform(-.45, .45), s)


def garland(p, q, n, drops=4, thick=.19, size=(.20, .30), grapes_=2, hang=(.30, .75)):
    """A vine along a rail from p to q: leaves on its top and sides, strands that hang, grapes under it."""
    p, q = np.array(p, float), np.array(q, float)
    d = unit_(q - p)
    side = unit_(np.cross(d, (0, 1, 0)))
    a = R.uniform(0, 6)
    tube([p + (q - p) * i / 6 + np.array((0, .07 + .03 * math.sin(i * 2.1 + a), 0)) + side * .05 * math.sin(i * 1.7 + a) for i in range(7)], .028, M.bark.tinted(.80, .72, .62), 4)
    for _ in range(n):
        t = R.random()
        k = .55 + .45 * math.sin(t * np.linalg.norm(q - p) * 1.9 + a)
        w = R.uniform(-.35, math.pi + .35)
        out = side * math.cos(w) + np.array((0, math.sin(w), 0))
        mixed(p + (q - p) * t + out * thick * R.uniform(.6, 1.15) * (.65 + .6 * k) + np.array((0, .05, 0)), np.array((0, -.8, 0)) + side * math.cos(w) + d * R.uniform(-.7, .7),
             out + np.array((0, .5, 0)) + d * R.uniform(-.4, .4), R.uniform(*size) * (.8 + .3 * k))
    for i in range(drops):
        t, L = (i + R.uniform(.2, .8)) / drops, R.uniform(*hang)
        at = p + (q - p) * t + side * R.uniform(-.12, .12)
        sway = d * R.uniform(-.15, .15)
        tube([at, at + sway * .4 - np.array((0, L * .5, 0)), at + sway - np.array((0, L, 0))], .008, M.bark.tinted(.6, .7, .4), 3)
        for j in range(max(2, round(L / .11))):
            u = (j + .6) / max(2, round(L / .11))
            mixed(at + sway * u - np.array((0, L * u, 0)), np.array((0, -1, 0)) + d * (.8 if j % 2 else -.8) + side * R.uniform(-.3, .3), CAM + np.array((R.uniform(-.3, .3), .2, R.uniform(-.3, .3))), R.uniform(.15, .23) * (1.1 - .4 * u))
    for i in range(grapes_):
        t = (i + R.uniform(.25, .75)) / grapes_
        grapes(*(p + (q - p) * t + side * R.uniform(.02, .10) - np.array((0, .30, 0))))


def grapes(x, h, z, s=1.0):
    """A bunch: berries in three rings that taper to one."""
    tint = R.choice([(.15, .07, .20), (.20, .08, .18), (.12, .08, .22)])
    for y, r, n in ((.16, .050, 3), (.08, .030, 2), (.0, .0, 1)):
        for i in range(n):
            a = i * 6.283 / n + y * 20
            lathe([(.0, -.046 * s), (.046 * s, 0), (.0, .046 * s)], (x + math.cos(a) * r * s, h + y * s, z + math.sin(a) * r * s), M.canvas.tinted(*tint), 4, cap=False)


def bush(x, h, z, r, n=26, high=.8, size=(.10, .17), tints=GREENS, deep=None):
    for _ in range(n):
        d = unit_((R.gauss(0, 1), abs(R.gauss(.25, .8)), R.gauss(0, 1)))
        k = R.uniform(.55, 1)
        leaf(np.array((x, h, z)) + d * (r, r * high, deep or r) * k, d + np.array((0, .5, 0)) + np.array([R.uniform(-.5, .5) for _ in range(3)]), d * .6 + np.array((0, .6, 0)), R.uniform(*size), R.choice(tints), simple=True)


def blossom(x, h, z, s, tint):
    """Four petals that look up at the camera."""
    n = unit_(CAM + np.array((R.uniform(-.3, .3), R.uniform(0, .5), R.uniform(-.3, .3))))
    a = unit_(np.cross(n, (R.uniform(-1, 1), .3, R.uniform(-1, 1))))
    b = np.cross(n, a)
    p = np.array((x, h, z), float)
    q = [p + (a * math.cos(k * math.pi / 4) + b * math.sin(k * math.pi / 4)) * s * (.50 if k % 2 else 1.05) for k in range(8)]
    add(q, [list(range(8))], [(.1 + .015 * math.cos(k), .1 + .015 * math.sin(k)) for k in range(8)], M.canvas.tinted(*tint).pick())


def lavender(x, h, z, n=9, high=.36):
    for i in range(n):
        a, lean, y = R.uniform(0, 6.283), R.uniform(.03, .20), high * R.uniform(.75, 1.15)
        foot, top = np.array((x + math.cos(a) * .05, h, z + math.sin(a) * .05)), np.array((x + math.cos(a) * lean, h + y, z + math.sin(a) * lean))
        r = np.array((.7071, 0, -.7071))
        mid = foot + (top - foot) * .58
        hip = mid + (top - mid) * .3
        add([foot - r * .016, foot + r * .016, mid + r * .009, mid - r * .009, hip + r * .040, top, hip - r * .040], [[0, 1, 2, 3], [3, 2, 4, 5, 6]],
            [(0, 0), (.02, 0), (.015, .1), (.005, .1), (0, 0), (.01, 0), (.02, .02), (0, .1), (-.02, .02)],
            [M.canvas.tinted(.34, .46, .24).pick(), M.canvas.tinted(*R.choice([(.62, .44, 1), (.74, .52, 1), (.52, .40, .92)])).pick()])


def pot(x, h, z, s=1.0, kind='bush'):
    """A clay pot with a lip and what grows in it."""
    clay = M.adobe.tinted(*R.choice([(1, .82, .70), (.90, .72, .62), (1, .90, .78)]))
    lathe([(.15 * s, 0), (.20 * s, .22 * s), (.215 * s, .29 * s), (.245 * s, .29 * s), (.245 * s, .35 * s), (.20 * s, .35 * s), (.19 * s, .31 * s), (0, .31 * s)], (x, h, z), clay, 9, cap=False)
    if kind == 'bush':
        bush(x, h + .36 * s, z, .27 * s, 23, .95)
        for _ in range(9):
            a, q = R.uniform(0, 6.283), R.uniform(.06, .25) * s
            blossom(x + math.cos(a) * q, h + (.50 + R.uniform(0, .16)) * s, z + math.sin(a) * q, .055, R.choice([(.80, .14, .12), (.86, .20, .16)]))
    elif kind == 'lavender':
        for _ in range(3):
            lavender(x + R.uniform(-.08, .08) * s, h + .30 * s, z + R.uniform(-.08, .08) * s, 9, .42 * s)


def small_tree(x, h, z, s=1.0, n=120, fruit=9):
    """A little orange tree in a big pot."""
    lathe([(.24 * s, 0), (.31 * s, .30 * s), (.33 * s, .42 * s), (.37 * s, .42 * s), (.37 * s, .50 * s), (.31 * s, .50 * s), (.30 * s, .45 * s), (0, .45 * s)], (x, h, z), M.adobe.tinted(1, .85, .72), 11, cap=False)
    crown = np.array((x + .05, h + 1.75 * s, z - .03))
    tube([(x, h + .4 * s, z), (x + .04, h + .85 * s, z + .02), (x + .01, h + 1.15 * s, z), (x + .05, h + 1.5 * s, z - .03)], [.05 * s, .042 * s, .038 * s, .02 * s], M.bark, 6)
    for a in (.4, 2.4, 4.4):
        tube([(x + .02, h + 1.15 * s, z), tuple(crown + np.array((math.cos(a) * .34, .02, math.sin(a) * .34)) * s)], .018 * s, M.bark, 4)
    lumps = [crown + np.array((math.cos(k * 1.05) * .30, R.uniform(-.10, .22), math.sin(k * 1.05) * .30)) * s for k in range(6)] + [crown + np.array((0, .30 * s, 0))]
    for i in range(n):
        q = lumps[i % 7]
        d = unit_((R.gauss(0, 1), R.gauss(.2, 1), R.gauss(0, 1)))
        leaf(q + d * .27 * s * R.uniform(.6, 1), d + np.array((0, -.3, 0)) + np.array([R.uniform(-.5, .5) for _ in range(3)]), d + np.array((0, .4, 0)), R.uniform(.13, .19) * s, R.choice(GREENS[:3]), simple=True)
    for i in range(fruit):
        d = unit_((R.gauss(.4, .8), R.gauss(0, .7), R.gauss(.4, .8)))
        q = lumps[i % 7] + d * .29 * s
        lathe([(0, -.05), (.048, -.015), (.044, .025), (0, .05)], q, M.canvas.tinted(1, .42, .05), 6, cap=False)


CLAYS = ((1, .84, .70), (.93, .74, .60), (.86, .66, .53), (1, .90, .76), (.78, .60, .49), (.96, .77, .60), (.88, .72, .60))


def barrel_tiles(a0, a1, top, foot, name, axis='x', parts=3, row=.50, wide=.445, sag=.06, keep=None, stop=None, verge=False):
    """A slope of hollow clay tiles laid as on the sandstone houses (kit/sand_house.py, tiles()): pans side by side, a half-round cover over every
    joint, wider at its lower end, each row over the one below. Axis 'x' falls south, 'z' falls east.
    stop(a): how far down the slope the column at a goes (a valley); verge: covers laid down along the edge at a1."""
    top, foot = np.array(top, float), np.array(foot, float)
    L = np.linalg.norm(foot - top)
    rows, n = max(1, round(L / row)), round((a1 - a0) / wide)
    nrm = np.array((abs(foot[1] - top[1]), top[0] - foot[0])) / L
    w, mid, half = (a1 - a0) / n, (a0 + a1) / 2, (a1 - a0) / 2
    r = w * .355
    clay = M.clay_tile
    shades = [clay.tinted(*t) for t in CLAYS]
    pan, hollow, lip = clay.tinted(.60, .47, .38), clay.tinted(.20, .15, .12), clay.tinted(.98, .82, .68)

    def at(a, t, up):
        q = top + (foot - top) * t + nrm * up
        h = q[0] - sag * (1 - ((min(max(a, a0), a1) - mid) / half) ** 2)
        return (a, h, q[1]) if axis == 'x' else (q[1], h, a)

    def put(v, faces, uv, m, smooth=False):
        if axis != 'x':
            k, t = 0, []
            for g in faces:
                t += uv[k:k + len(g)][::-1]
                k += len(g)
            faces, uv = [g[::-1] for g in faces], t
        add(v, faces, uv, m, smooth)

    def picture():  # one tile of the clay tiles' picture: its shade under the row above lies where ours does
        i, j = R.randrange(7), R.randrange(5)
        return .134 + i / 7 + .016, 1 / 7 - .032, 1 - (.168 + .2 * j) - .012, 1 - (.368 + .2 * j) + .014

    def cover(a, t0, t1, r0, r1, up0, up1, skew, m, seg=4, out=0.0):
        """r0, up0 at its upper end, r1, up1 at its lower; out: how far its side hangs down over a gable's edge."""
        ring = [math.pi * (1 - k / seg) for k in range(seg + 1)]
        v = [at(a + sk + r_ * math.cos(g), t, up + r_ * math.sin(g) - (out if k == seg else 0)) for t, r_, up, sk in ((t0, r0, up0, -skew), (t1, r1, up1, skew)) for k, g in enumerate(ring)]
        u, du, v0, v1 = picture()
        fs = [[seg + 1 + k, seg + 2 + k, k + 1, k] for k in range(seg)]
        us = [u + du * (1 - math.cos(math.pi * k / seg)) / 2 for k in range(seg + 1)]
        put(v, fs, [q for k in range(seg) for q in ((us[k], v1), (us[k + 1], v1), (us[k + 1], v0), (us[k], v0))], solid_(m), True)

    def mouth(a, t, r_, up, seg):
        """The open end of a tile at the eave: its rim and the dark in it."""
        ring = [math.pi * (1 - k / seg) for k in range(seg + 1)]
        v = [at(a + q * math.cos(g), t, up + q * math.sin(g)) for q in (r_, r_ * .74) for g in ring]
        u, du, v0, v1 = picture()
        m = seg + 1
        put(v, [[m + k, m + 1 + k, k + 1, k] for k in range(seg)] + [list(range(2 * m - 1, m - 1, -1))],
            [(u + (k + e) * .01, v1 + f_ * .01) for k in range(seg) for e, f_ in ((0, 0), (1, 0), (1, 1), (0, 1))] + [(u, v1)] * m, [solid_(lip)] * seg + [solid_(hollow)])

    drift = [R.uniform(-.010, .010) for _ in range(n)]
    for k in range(rows):
        with part(name % min(parts - 1, int((rows - 1 - k) * parts / rows)) if '%' in name else name):
            last, run_ = k == rows - 1, []

            def lay_pans():
                if run_:
                    b0, b1, t = a0 + run_[0][0] * w, a0 + (run_[-1][0] + 1) * w, run_[0][1]
                    u, du, v0, v1 = picture()
                    v = [at(b0, t, .034), at(b1, t, .034), at(b1, k / rows - .01, .006), at(b0, k / rows - .01, .006)]
                    put(v, [[0, 1, 2, 3]], [(u, v1), (u + du, v1), (u + du, v0), (u, v0)], solid_(pan))
                    if last:
                        put([at(b0, t, -.03), at(b1, t, -.03), at(b1, t, .034), at(b0, t, .034)], [[0, 1, 2, 3]], [(u, v1), (u + du, v1), (u + du, v1 + .02), (u, v1 + .02)], solid_(shades[4]))
                run_.clear()
            for i in range(n):
                a, end = a0 + (i + .5) * w, stop(a0 + (i + .5) * w) if stop else 1.0
                t0, t1 = k / rows, min((k + 1) / rows, end)
                if t1 - t0 < .18 / rows or (keep and not keep(a, (k + .5) / rows)):
                    lay_pans()
                    continue
                if run_ and (len(run_) == 9 or abs(run_[0][1] - t1) > 1e-6):
                    lay_pans()
                run_.append((i, t1 + (.05 / L if last else 0)))
                cut_ = t1 < (k + 1) / rows - 1e-6
                t1 += 0 if cut_ else (R.uniform(.05, .11) if last else R.uniform(.035, .075)) / L
                up, seg = .030 + R.uniform(0, .020), 5 if last else 4
                r1 = r * R.uniform(.96, 1.05)
                cover(a + drift[i], t0 - .02 / L, t1, r * .80, r1, .004, up, R.uniform(-.010, .010), R.choice(shades), seg)
                if last and not cut_:
                    mouth(a + drift[i], t1, r1, up, seg)
            lay_pans()
            if verge:
                t1 = (k + 1) / rows + (.09 if last else .06) / L
                cover(a1 - .05, k / rows - .02 / L, t1, r * .95, r * 1.18, .05, .085, 0, R.choice(shades), 5, .10)
                if last:
                    mouth(a1 - .05, t1, r * 1.18, .085, 5)


solid_ = lambda s: s.pick() if hasattr(s, 'pick') else s


def ridge_tiles(p, q, r=.17, sag=.06, step=.45):
    """Half-round tiles along the top, each a little over the next."""
    p, q = np.array(p, float), np.array(q, float)
    L = np.linalg.norm(q - p)
    d = (q - p) / L
    side = unit_(np.cross((0, 1, 0), d))
    n = round(L / step)
    for i in range(n):
        t0, t1 = i / n, (i + 1.10) / n
        dip = lambda t: sag * (1 - (2 * min(t, 1) - 1) ** 2)
        rr = r * R.uniform(.94, 1.06)
        v = []
        for t, k in ((t0, .88), (t1, 1.12)):
            at = p + (q - p) * t - np.array((0, dip(t), 0))
            v += [at + side * math.cos(w) * rr * k + np.array((0, math.sin(w) * rr * k * .9, 0)) for w in (-.25, .55, 1.25, 1.89, 2.59, 3.39)]
        m = solid_(TILE.tinted(*R.choice(CLAYS)))
        fs = [[k, k + 1, 7 + k, 6 + k] for k in range(5)] + [[11, 10, 9, 8, 7, 6]]
        ou = R.random()
        uv = [w for k in range(5) for w in ((k * .06 + ou, 0), (k * .06 + .06 + ou, 0), (k * .06 + .06 + ou, .02), (k * .06 + ou, .02))] + [(ou + .03 * k, .3) for k in range(6)]
        c0 = np.cross(v[1] - v[0], v[6] - v[0])
        if c0 @ (side * math.cos(.15) + np.array((0, math.sin(.15), 0))) < 0:  # (so that it looks outwards whichever way it runs)
            fs = [g[::-1] for g in fs]
            uv = [w for k in range(5) for w in uv[k * 4:k * 4 + 4][::-1]] + uv[20:][::-1]
        add(v, fs, uv, m, True)


def arch(ax, at, mid, spring, w, rise, n=9, long=.26, deep=.16, mat=None):
    """Wedge stones over an opening, in a wall that looks south ('z') or east ('x'). Returns the arc's inner points, left to right."""
    rr = (w * w / 4 + rise * rise) / (2 * rise)
    cy, half = spring + rise - rr, math.asin(min(1, w / 2 / rr))
    put = (lambda u, y, d: (u, y, at + d)) if ax == 'z' else (lambda u, y, d: (at + d, y, u))
    for i in range(n):
        a = -half + (i + .5) * 2 * half / n
        s, k = math.sin(a), math.cos(a)
        tall = long * (1.22 if i == n // 2 else R.uniform(.92, 1.08))
        t = (k, -s)
        up = put(t[0], t[1], 0)
        up = (up[0], up[1], 0) if ax == 'z' else (0, up[1], up[2])
        beam(put(mid + s * rr, cy + k * rr, deep / 2 - .02), put(mid + s * (rr + tall), cy + k * (rr + tall), deep / 2 - .02), deep, 2 * half * (rr + tall / 2) / n - .014, mat or shade(LIME, .86, 1.12), sag=0, up=up)
    return [(mid + math.sin(-half + i * half / 5) * rr, cy + math.cos(-half + i * half / 5) * rr) for i in range(11)]


def shutter(ax, at, u, s, low, h, w=.40, ajar=0.0):
    """A blue shutter folded back beside a window; s: -1 left of u, 1 right of it."""
    put = (lambda a, b, d: (a, b, at + d)) if ax == 'z' else (lambda a, b, d: (at + d, b, a))
    up = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    for i in range(3):
        k = u + s * (i + .5) * w / 3
        beam(put(k, low - .02, .05 + i * ajar), put(k, low + h + .02 - R.uniform(0, .012), .05 + i * ajar), w / 3 - .010, .035, shade(BLUE, .86, 1.12), sag=0, up=up)
    for y in (low + .16, low + h - .16):
        beam(put(u + s * .02, y, .08), put(u + s * (w - .02), y, .08 + 2 * ajar), .025, .075, BLUE.tinted(.24, .44, .80), sag=0)


def sash(ax, at, mid, low, w, h, lit='B', bars=(2, 3), level=1.0, curtain=0.0):
    """window() of the kit with fewer edges: what shows its size from the street are the bars."""
    put = (lambda a, b, d: (a, b, at + d)) if ax == 'z' else (lambda a, b, d: (at + d, b, a))
    wood, a, b = M.oak.tinted(.70, .56, .44), mid - w / 2, mid + w / 2

    def bar(u0, y0, u1, y1, deep):
        p, q = put(u0, y0, 0), put(u1, y1, deep)
        box(*[min(m, n) for m, n in zip(p, q)], *[max(m, n) for m, n in zip(p, q)], wood)

    def pane(u0, u1, d, mat):
        q = [put(u0, low, d), put(u1, low, d), put(u1, low + h, d), put(u0, low + h, d)]
        flat(q if ax == 'z' else q[::-1], mat)
    pane(a, b, .015, glow(lit, level=level, shown=PANE_) if lit else M.window_dark)
    if curtain:
        for s, u in ((1, a), (-1, b)):
            t = u + s * w * curtain * R.uniform(.8, 1.2)
            pane(min(u, t), max(u, t), .022, glow(lit, level=round(level * .38, 2), shown=PANE_) if lit else CLOTH_B)
    bar(a - .10, low - .08, a, low + h + .08, .095), bar(b, low - .08, b + .10, low + h + .08, .095)
    bar(a, low + h, b, low + h + .10, .095), bar(a, low - .10, b, low, .11)
    for i in range(1, bars[0]):
        bar(a + w * i / bars[0] - .018, low, a + w * i / bars[0] + .018, low + h, .055)
    for i in range(1, bars[1]):
        bar(a, low + h * i / bars[1] - .016, b, low + h * i / bars[1] + .016, .050)


def win(ax, at, mid, low, w, h, level=.8, curtain=0.0, blinds=True, lit='B', box=False):
    """A window in a stone frame with blue shutters; box: flowers under it."""
    put = (lambda a, b, d: (a, b, at + d)) if ax == 'z' else (lambda a, b, d: (at + d, b, a))
    sash(ax, at, mid, low, w, h, lit, (2, 3), level, curtain)
    lime = lambda: shade(LIME, .88, 1.1)
    beam(put(mid - w / 2 - .20, low - .16, .08), put(mid + w / 2 + .20, low - .16, .08), .26, .13, lime(), sag=0)
    beam(put(mid - w / 2 - .22, low + h + .20, .04), put(mid + w / 2 + .22, low + h + .20, .04), .17, .21, lime(), sag=0)
    if blinds:
        for s in (-1, 1):
            shutter(ax, at, mid + s * (w / 2 + .11), s, low, h, w * .46, R.uniform(.004, .03))
    if box:
        for b in range(2):
            beam(put(mid - w / 2 - .05, low - .20 + b * .10, .20 + b * .115), put(mid + w / 2 + .05, low - .20 + b * .10, .20 + b * .115), .04 if b else .24, .20 if b else .05, GREY, sag=0)
        k = max(4, round(w / .16))
        for i in range(k):
            u = mid - w / 2 + (i + .5) * w / k
            x, y, z = put(u, low - .02, .22)
            bush(x, y, z, .13, 8, 1.0, (.09, .14))
            for _ in range(3):
                blossom(x + R.uniform(-.10, .10), y + R.uniform(.06, .17), z + R.uniform(-.02, .10), .050, R.choice([(.84, .16, .14), (.90, .62, .60), (.95, .90, .84)]))


def quoins(x, z, h0, h1, ax='both'):
    """Dressed stones at a corner that looks south-east, long and short in turn."""
    y, i = h0, 0
    while y < h1 - .1:
        h = min(R.uniform(.24, .33), h1 - y)
        a, b = (.46, .27) if i % 2 else (.27, .46)
        box(x - a, y + .008, z - b, x + .035, y + h - .008, z + .035, shade(LIME, .88, 1.12))
        y, i = y + h, i + 1


def rubble(origin, right, up, w, h, size=(.40, .21), depth=.05, **k):
    stones(origin, right, up, w, h, LIME, size, depth, mortar=JOINT, tone=lambda u, v: at5(u, v, .72, 1.06), **k)


def round_set(S, cell, off=(0, 0), chairs='NESW', kind='table_round', out=.92, tint=None, scale=1.0, stools=False):
    """round_table() of the kit with painted chairs."""
    x, z = cell[0] + .5 + off[0], cell[1] + .5 + off[1]
    place(kind, x, 0, z, R.uniform(0, 360), scale=scale)
    S.piece('round_table', cell)
    S.prop_slot('table_top', (x, .81 if kind == 'table_round' else .92, z), .42)
    for q in chairs:
        d, back = f.STEP[q], {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}[q]
        if stools:
            p = x + d[0] * out * .96 + R.uniform(-.06, .06), z + d[1] * out * .96 + R.uniform(-.06, .06)
            place('stool', p[0], 0, p[1], R.uniform(0, 360), scale=(1, .66, 1))
            S.piece('stool', (cell[0] + d[0], cell[1] + d[1]), (1, 1), back, 'seat', at=p)
            continue
        k = out * R.uniform(.97, 1.10)
        p = x + d[0] * k + R.uniform(-.05, .05), z + d[1] * k + R.uniform(-.05, .05)
        place('chair', p[0], 0, p[1], f.FACING[back] + R.uniform(-16, 16), tint)
        if tint:  # a blue cushion
            obox((p[0], .485, p[1]), (.36, .05, .34), CLOTH_B, f.FACING[back] + R.uniform(-8, 8))
        S.piece('taproom_chair', (cell[0] + d[0], cell[1] + d[1]), (1, 1), back, 'seat', at=p)
    return x, z


def loaf(x, h, z, s=1.0, ry=None):
    lathe([(0, -.15 * s), (.065 * s, -.12 * s), (.085 * s, 0), (.065 * s, .12 * s), (0, .15 * s)], (x, h + .055 * s, z), M.table.tinted(1, .80, .52), 7, R.uniform(0, 180) if ry is None else ry, 90, squash=.8, cap=False)


def basket(x, h, z, r=.20, bread=True):
    lathe([(r * .75, 0), (r, .16), (r * 1.06, .18), (r * .92, .17), (r * .7, .05), (0, .05)], (x, h, z), M.straw.tinted(.80, .62, .42), 10, cap=False)
    if bread:
        for i in range(4):
            loaf(x + math.cos(i * 1.6) * r * .4, h + .10 + .04 * (i % 2), z + math.sin(i * 1.6) * r * .4, .85)


def rug_blue(x, z, w, d):
    """A woven rug: cream edge, blue field, a row of diamonds."""
    lie = lambda q, h, m: flat([(a, h, b) for a, b in q], m)
    sq = lambda k: [(x - w / 2 + k, z + d / 2 - k), (x + w / 2 - k, z + d / 2 - k), (x + w / 2 - k, z - d / 2 + k), (x - w / 2 + k, z - d / 2 + k)]
    lie(sq(0), .030, M.cloth.tinted(.08, .20, .50)), lie(sq(.10), .034, CLOTH_W.tinted(.86, .78, .62)), lie(sq(.17), .038, CLOTH_B)
    n = max(2, round(max(w, d) / .62))
    for i in range(n):
        u = (i - (n - 1) / 2) * .60
        a, b = (x, z + u) if d > w else (x + u, z)
        for k, m in ((.20, CLOTH_W.tinted(.80, .72, .56)), (.135, M.cloth.tinted(.50, .16, .10)), (.055, CLOTH_W.tinted(.80, .72, .56))):
            lie([(a - k, b + k), (a + k, b + k), (a + k, b - k), (a - k, b - k)], .042 + (.27 - k) * .05, m)
    long_, n = (w if d > w else d), round((w if d > w else d) / .09)
    for s_ in (-1, 1):  # the fringe, one comb for each end
        teeth = [(-long_ / 2, 0)] + [((i + .5) * .09 - long_ / 2 + e, y) for i in range(n) for e, y in ((-.02, .012), (-.02, .05), (.02, .05), (.02, .012))] + [(long_ / 2, 0)]
        q = [(x + u, .028, z + s_ * (d / 2 + y)) if d > w else (x + s_ * (w / 2 + y), .028, z + u) for u, y in teeth]
        flat(q if (s_ > 0) == (d > w) else q[::-1], M.canvas.tinted(.9, .82, .66))


def runner(x0, z0, x1, z1, h, stripes='x'):
    """A blue cloth with white stripes laid over a table."""
    k = 9
    for i in range(k):
        m = CLOTH_W if i in (1, 4, 7) else CLOTH_B
        if stripes == 'x':
            a, b = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k
            flat([(a, h, z1), (b, h, z1), (b, h, z0), (a, h, z0)], m)
        else:
            a, b = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
            flat([(x0, h, b), (x1, h, b), (x1, h, a), (x0, h, a)], m)


# ---- what the game has already ------------------------------------------------------------------------------------------------
_glb = {}


def _read(name):
    """A finished piece of the game (assets/world3d/pieces): corners, triangles, places in its picture, layer and tint of each triangle."""
    if name not in _glb:
        import json, struct
        b = open(os.path.join(core_.ROOT, 'assets', 'world3d', 'pieces', name + '.glb'), 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        d, raw = json.loads(b[20:20 + n]), b[28 + n:]

        def get(i):
            a = d['accessors'][i]
            t, k = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
            v = d['bufferViews'][a['bufferView']]
            at, step = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride', 0) or np.dtype(t).itemsize * k
            q = np.stack([np.frombuffer(raw, t, k, at + step * i_) for i_ in range(a['count'])]).astype(float)
            return q / np.iinfo(t).max if a.get('normalized') else q
        V, F, T, C, m = [], [], [], [], 0
        for q in (q for me in d['meshes'] for q in me['primitives']):
            p, c_, t, i = (get(j) for j in (q['attributes']['POSITION'], q['attributes']['COLOR_0'], q['attributes']['TEXCOORD_0'], q['indices']))
            i = i.astype(int).reshape(-1, 3)
            V.append(p), F.append(i + m), C.append(c_[i[:, 0]]), T.append(t[i] * (1, -1) + (0, 1))
            m += len(p)
        V, F, T, C = np.concatenate(V), np.concatenate(F), np.concatenate(T), np.concatenate(C)
        _, first, back = np.unique(V.round(4), axis=0, return_index=True, return_inverse=True)
        F = back.ravel()[F]
        whose = np.arange(len(first))  # which corners hang together: one board, one hoop
        for _ in range(60):
            low = np.minimum.reduce([whose[F[:, k]] for k in range(3)])
            was = whose.copy()
            for k in range(3):
                np.minimum.at(whose, F[:, k], low)
            if (was == whose).all():
                break
        _glb[name] = V[first], F, T, (C[:, 3] * 64).astype(int), C[:, :3], whose[F[:, 0]]
    return _glb[name]


OF_THE_STREET = {18: ('iron', 1.5), 28: ('oak', 1.0)}  # its house layers -> what a room has


def bring(name, x, h, z, turn=0, scale=1.0, wear=None, tint=(1, 1, 1), tones=(.78, .90, 1.0, 1.08), rx=0, low=None, least=0):
    """A piece the game has already, cut into this set. wear: the surface it gets where its own picture (models_fine) cannot be used in a set:
    then every board keeps its shape, and the grain runs along it. low: nothing that stands higher (a bench without its back); least: nothing
    smaller (the potatoes in a crate, 500 specks in the stored light)."""
    v, F, T, layer, col, whose = _read(name)
    if low or least:
        gone = np.zeros(len(v), bool)
        for k in np.unique(whose):
            i = np.unique(F[whose == k])
            gone[i] = (low and v[i, 1].max() > low) or np.ptp(v[i], axis=0).max() < least
        ok = ~gone[F[:, 0]]
        F, T, layer, col, whose = F[ok], T[ok], layer[ok], col[ok], whose[ok]
    p = v * scale @ turned(turn, rx).T + np.array((x, h, z))
    mats, uv, made = [], [], {}
    for k in np.unique(whose):
        i = np.unique(F[whose == k])
        q = v[i] - v[i].mean(0)
        made[k] = np.linalg.eigh(q.T @ q)[1][:, ::-1], R.random(), R.random(), R.choice(tones)
    for f_, t, l, c_, k in zip(F, T, layer, col, whose):
        axes, ou, ov, tone = made[k]
        if wear:
            s = wear.tinted(*[a * b * tone for a, b in zip(wear.tint, tint)])
            n = np.cross(v[f_[1]] - v[f_[0]], v[f_[2]] - v[f_[0]])
            side = axes[:, 1] if abs(n @ axes[:, 2]) >= abs(n @ axes[:, 1]) else axes[:, 2]
            uv += [(v[j] @ axes[:, 0] * scale / s.span + ou, v[j] @ side * scale / s.span + ov) for j in f_]
        else:
            name_, up = OF_THE_STREET.get(l, (None, 1))
            g = [round(min(1.6, a * b * up) * 12) / 12 for a, b in zip(c_, tint)]
            s = M_of(l).tinted(*g) if not name_ else getattr(M, name_).tinted(*g)
            uv += [tuple(q) for q in t]
        mats.append(core_.material('%s%s.w' % (s.name, s.key), s.layer, s.tint, rough=core_.ROUGH.get(s.name, .8)))
    add(p, [list(f_) for f_ in F], uv, mats, True)


def M_of(layer):
    return next(getattr(M, n) for n, v in core_.LAYERS.items() if v['layer'] == layer and 'drawn' not in v)


def barrel(S, cell=None, at=None, h=0.0, s=1.0, floor=0, plan=True, lying=None, tag='barrel'):
    """The kit's word for a barrel (its casks on cradles use it too), here with the street's barrel of single staves."""
    x, z = at if at else (cell[0] + .5, cell[1] + .5)
    ry, rx = {None: (R.uniform(0, 360), 0), 'S': (0, 90), 'E': (90, 90)}[lying]
    bring('st_barrel' if s > .7 else 'st_barrel_lo', x, h, z, ry, s * 1.35, tint=(1.75, 1.6, 1.45), rx=rx)
    if plan and cell:
        S.piece(tag, cell, floor=floor)


furniture.barrel = barrel  # (in this process only)


# ---- the taproom ---------------------------------------------------------------------------------------------------------------
def floors_and_walls(S):
    with part('in_floor'):
        clay = M.adobe.tinted(.80, .70, .62)
        for q in ((F, F, 7.70, D - F), (7.70, F, 12.0, NZ - F), (12.0, 3.0, TX - F, NZ - F)):
            stones((q[0], -.02, q[3]), (1, 0, 0), (0, 0, -1), q[2] - q[0], q[3] - q[1], clay, (.52, .50), .022, .030, skew=.05, mortar=M.dirt.tinted(.42, .37, .33), tone=lambda u, v: at5(u, v, .84, 1.06))
        planks(12.0, F, TX - F, 3.0, 0, M.oak.tinted(.62, .54, .46), .26)
        planks(TX - F, F, W - F, NZ - F, 0, M.oak.tinted(.86, .68, .52), .28)  # the guest room's
        for x0, x1, z0, z1 in ((3.0, 4.0, D - F, D), (11.0, 13.0, NZ - F, NZ)):  # thresholds, worn in the middle
            box(x0, -.05, z0, x1, .012, z1 + .02, LIME)
    with part('in_walls'):
        plaster('x', F, 0, D, 0, H, CREAM, .022)
        plaster('z', F, 0, W, 0, H, CREAM, .022)
        for p, q in (((F + .02, H - .06, 0), (F + .02, H - .06, D)), ((0, H - .06, F + .02), (W, H - .06, F + .02))):
            beam(p, q, .30, .20, PALE.tinted(.60, .52, .46), sag=.01)
        for z in (3.02, 9.98):
            beam((F + .03, 0, z), (F + .03, H - .1, z), .16, .20, PALE.tinted(.60, .52, .46), sag=.006, up=(1, 0, 0))
        dado('x', 0, D)
        dado('z', 5.95, 11.95)
        dado('z', 0, OX - 1.36)
        win('x', F, 5.6, 1.42, .95, 1.10, lit=None)
        win('x', F, 8.55, 1.42, .80, 1.10, lit=None)


def dado(ax, a, b, h=1.02, F=F):
    """Blue boards to elbow height with a rail on them."""
    put = (lambda u, y, d: (u, y, F + d)) if ax == 'z' else (lambda u, y, d: (F + d, y, u))
    up = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    n = round((b - a) / .235)
    for i in range(n):
        u = a + (b - a) * (i + .5) / n
        beam(put(u, 0, .035), put(u, h, .035), (b - a) / n - .012, .035, shade(BLUE, .84, 1.10), sag=0, up=up)
    beam(put(a, h + .03, .06), put(b, h + .03, .06), .12, .07, BLUE.tinted(.24, .44, .80), sag=.002)
    beam(put(a, .07, .06), put(b, .07, .06), .05, .14, BLUE.tinted(.22, .40, .74), sag=0)


def oven(S):
    lime = lambda k=1.0: shade(LIME, k * .90, k * 1.10)
    x0, x1, zf, top = OX - 1.32, OX + 1.32, 1.84, .84
    with part('in_walls'):
        hole = lambda u, v: abs(u - 1.32) < .62 and v < .60 - .28 * (abs(u - 1.32) / .62) ** 2
        stones((x0, 0, zf), (1, 0, 0), (0, 1, 0), x1 - x0, top, LIME, (.34, .20), .055, mortar=JOINT, tone=lambda u, v: at5(u, v, .70, 1.04), hole=hole)
        stones((x1, 0, zf), (0, 0, -1), (0, 1, 0), zf - F, top, LIME, (.34, .20), .055, mortar=JOINT, tone=lambda u, v: at5(u, v, .70, 1.04))
        flat([(OX - .75, 0, zf - .35), (OX + .75, 0, zf - .35), (OX + .75, .75, zf - .35), (OX - .75, .75, zf - .35)], M.beam.tinted(.22, .18, .16))
        flat([(OX - .75, .01, zf), (OX + .75, .01, zf), (OX + .75, .01, zf - .4), (OX - .75, .01, zf - .4)], M.mortar.tinted(.4, .34, .3))
        arch('z', zf - .02, OX, .30, 1.26, .34, 9, .17, .12, lime(.95))
        n = 5
        for i in range(n):  # the hearth's slabs
            a, b = x0 - .10 + (x1 - x0 + .20) * i / n, x0 - .10 + (x1 - x0 + .20) * (i + 1) / n
            beam((a + .006, top + .05, zf + .02 + R.uniform(-.015, .015)), (b - .006, top + .05, zf + .02 + R.uniform(-.015, .015)), .44, .11, lime(1.08), sag=0, chamfer=.03)
        flat([(x0 - .06, top + .09, zf - .1), (x1 + .06, top + .09, zf - .1), (x1 + .06, top + .09, F), (x0 - .06, top + .09, F)], lime(.9))
        # the dome, limewashed, black with soot over its mouth
        cz, h0, rx, rz, ry = .88, top + .08, 1.18, .80, 1.10
        seg, rings = 18, 7
        v = [(OX + math.cos(a) * math.cos(e) * rx * k, h0 + math.sin(e) * ry * k, cz + math.sin(a) * math.cos(e) * rz * k)
             for e in (i * math.pi / 2 / rings for i in range(rings + 1)) for a in (j * math.tau / seg for j in range(seg)) for k in (R.uniform(.985, 1.015),)]
        fs, uv, mats = [], [], []
        for i in range(rings):
            for j in range(seg):
                q = [i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j][::-1]
                mid = sum(np.array(v[t]) for t in q) / 4
                black = max(0, 1 - math.hypot((mid[0] - OX) / .62, (mid[1] - h0 - .98) / .46)) if mid[2] > cz else 0
                g = round((1 - .72 * black) * 12) / 12
                fs.append(q), mats.append(solid_(CREAM.tinted(round(1 * g, 2), round(.95 * g, 2), round(.86 * g, 2))))
                uv += [(math.atan2(v[t][2] - cz, v[t][0] - OX) * .3, v[t][1] / 3) for t in q]
        add(v, fs, uv, mats, True)
        # its mouth: a ring of bricks on two jambs
        m0, w, sp = zf - .20, .98, top + .10 + .30
        brick = lambda: shade(M.adobe.tinted(.86, .60, .48), .72, 1.08)
        for i in range(11):
            a = math.pi * (i + .5) / 11
            p = lambda r_: (OX - math.cos(a) * r_, sp + math.sin(a) * r_, m0 + .14)
            beam(p(w / 2), p(w / 2 + .21), .40, math.pi * (w / 2 + .1) / 11 - .012, brick(), sag=0, up=(math.sin(a), math.cos(a), 0))
        for s in (-1, 1):
            for i in range(3):
                obox((OX + s * (w / 2 + .105), top + .10 + .05 + i * .10, m0 + .14), (.21, .088, .40), brick())
        inner = [(OX - math.cos(a) * w / 2 * 1.04, sp + math.sin(a) * w / 2 * 1.04, m0 - .04) for a in (math.pi * i / 10 for i in range(11))]
        flat([(OX + w / 2, top + .1, m0 - .04)] + inner[::-1] + [(OX - w / 2, top + .1, m0 - .04)], glow('A', level=.35, shown=(.23, .075, .022)))
        # the flue: a plastered hood up to the ceiling
        a, b = [(OX - .74, 1.72, .98), (OX + .74, 1.72, .98), (OX + .46, H + .02, .74), (OX - .46, H + .02, .74)], [(OX + .74, 1.72, .98), (OX + .74, 1.72, F), (OX + .46, H + .02, F), (OX + .46, H + .02, .74)]
        flat(a, CREAM), flat(b, CREAM)
        beam((OX - .74, 2.10, 1.00), (OX + .74, 2.10, 1.00), .24, .12, PALE.tinted(.66, .56, .48), sag=.01)
    with part('in_props'):
        c.logs_pile(OX - .56, .02, zf - .30, 1.12, .44, .34, 'x', .070)
        c.hearth_fire(S, OX, top + .11, zf - .06, .20, 0, (0, 0, 1))
        LAMPS.pop()  # (only its logs and embers)
        for at, k, size, note in (((OX, top + .50, zf + .22), 24, .12, False), ((OX, 1.55, zf + 1.35), 120, .5, True), ((OX + .2, 1.9, zf + 3.1), 170, .8, False)):
            lamp('A', at, k * 1.8, WARM, size, always=True, note=note)
        lamp('A', (OX, top + .45, zf + .42), 340, WARM, .6, 'AREA', to=(0, .16, 1), note=False)
        for x, z, s in ((x0 + .16, 1.55, 1.15), (x0 + .42, 1.72, 1.1), (x0 + .20, 1.80, 1.0), (x1 - .14, 1.10, 1.1)):
            bring('bread', x, top + .10, z, R.uniform(0, 180), s)
        bring('basket', x1 - .12, top + .10, .72, 20, 1.25)
        for i, x in enumerate((OX - .52, OX - .18, OX + .22, OX + .55)):  # on the hood's shelf
            c.jars(x - .05, 2.16, 1.02, .08) if i != 1 else basket(x, 2.16, 1.0, .11, False)
        # the baker's peel and rake lean beside it
        for k, (x, w) in enumerate(((x0 - .13, .30), (x1 + .16, .22))):
            beam((x, .02, 1.95 - k * .1), (x + .03, 1.85, .52), .035, .035, PALE, sag=0)
            obox((x + .035, 2.02, .42), (w, .42, .03), PALE.tinted(.95, .82, .68), rx=-38)
    S.piece('oven', (3, 0), (2, 2), 'S', 'workstation', use=(4, 2), craft='baking')
    S.prop_slot('mantel', (OX + .05, 2.17, 1.02), .4)


def stew(S):
    """The stew: the owner's pot on its three legs, small, over embers on the shoulder of the oven's hearth."""
    x, z = OX + 1.04, 1.63
    with part('in_furniture'):
        place('st_cooking_pot', x, .93, z, 20, scale=.54)
        rock((x, .97, z), (.22, .06, .22), glow('B', level=.35, shown=(.22, .08, .03)), 0)
    S.piece('cooking_pot', (5, 0), (1, 2), 'S', 'workstation', use=(5, 2), craft='cooking', at=(x, z))
    lamp('B', (x, 1.60, z + .30), 12, WARM, .15, note=False)
    S.fx('steam', (x, 1.42, z))


def bar(S):
    with part('in_furniture'):
        f.bar_counter(S, (6, 2), 5, 'S', corner='W', use=(8, 3), staff=(8, 1), back=.34)
        f.bar_gate(S, 11.02, 11.90, 2.72)
        for i, x in enumerate((7, 8, 9, 10)):
            f.stool(S, (x, 3), off=(R.uniform(-.12, .12), -.05 + (.24 if i == 1 else 0)))
    with part('in_shelves'):  # a painted dresser: cupboards below, open boards with bottles and plates above
        X0, X1, dark = 6.92, 11.80, BLUE.tinted(.26, .47, .84)
        n = 4
        box(X0, 0, .32, X1, .86, .74, BLUE)
        beam((X0 - .05, .90, .55), (X1 + .05, .90, .55), .52, .07, M.table.tinted(1, .84, .70), sag=0)
        for i in range(n):
            a, b = X0 + (X1 - X0) * i / n, X0 + (X1 - X0) * (i + 1) / n
            obox(((a + b) / 2, .44, .755), (b - a - .14, .62, .03), BLUE.tinted(.36, .62, 1))
            obox(((a + b) / 2 + .18, .48, .785), (.04, .04, .04), M.brass)
        for i in range(n + 1):
            x = X0 + (X1 - X0) * i / n
            beam((x, .9, .47), (x, 2.60, .47), .34, .075, dark, sag=0)
        for y in (1.38, 1.80, 2.22):
            beam((X0, y, .47), (X1, y, .47), .33, .045, BLUE, sag=.003)
        beam((X0 - .08, 2.64, .50), (X1 + .08, 2.64, .50), .46, .13, dark, sag=.004)
        for i in range(n):
            a, b = X0 + (X1 - X0) * i / n + .06, X0 + (X1 - X0) * (i + 1) / n - .06
            for k, y in enumerate((.94, 1.405, 1.825, 2.245)):
                if (i + k) % 4 == 2:  # a row of plates on their edge
                    for j in range(4):
                        lathe([(.05, 0), (.15, .02), (.155, .028)], (a + .14 + j * .245, y + .16, .44), M.canvas.tinted(*(((1, .98, .92), (.50, .72, 1))[j % 2])), 11, 0, 78)
                else:
                    c.bottles(a, y, .50, b - a, gap=.14, s=1.22, lit=.6)
            for y in (1.30, 1.72, 2.14):
                lamp('B', ((a + b) / 2, y, .37), 4.5, CANDLE, .05, note=False)
        S.piece('shelf', (6, 0), (6, 1))
    with part('in_beams'):  # copper lamps over the counter, on a rail that two joists carry
        for x in (6.25, 9.1, 11.95):
            beam((x, 2.95, F), (x, 2.95, 2.62), .13, .16, PALE.tinted(.60, .52, .46), sag=0)
        beam((6.0, 2.86, 2.50), (12.05, 2.86, 2.50), .13, .14, PALE.tinted(.60, .52, .46), sag=.008)
        for x, y in ((7.35, 2.02), (8.75, 2.10), (10.2, 2.0)):
            tube([(x, y + .28, 2.5), (x, 2.82, 2.5)], .010, M.iron, 3)
            lathe([(.21, 0), (.195, .04), (.11, .14), (.045, .20), (.04, .29), (0, .30)], (x, y, 2.5), M.copper.tinted(1, .86, .74), 14, cap=False)
            lathe([(0, -.13), (.075, -.085), (.095, -.01), (.06, .06)], (x, y - .035, 2.5), glow('B', shown=(.42, .30, .20)), 8)
            lamp('B', (x, y - .24, 2.55), 58, CANDLE, .10)
        for x in (12.35, 12.75):
            c.herbs(x, 2.80, .78, 1.1)


def store(S):
    """The store: a low wall of limestone, blue frame above it; every cask, box and sack is in here."""
    wood = PALE.tinted(.60, .52, .46)
    with part('in_walls'):
        rubble((12.0, 0, 3.10), (1, 0, 0), (0, 1, 0), 4.70, .92, depth=.04)
        beam((11.9, .97, 3.0), (TX - F + .02, .97, 3.0), .34, .10, M.table.tinted(.85, .72, .60))
        rubble((12.10, 0, 3.0), (0, 0, -1), (0, 1, 0), 1.02, .92, depth=.03)
        beam((12.0, .97, 3.1), (12.0, .97, 1.98), .26, .09, M.table.tinted(.85, .72, .60))
        for x, z in ((12.0, 3.0), (14.35, 3.0), (TX - F - .06, 3.0)):
            beam((x, 1.0, z), (x, 2.76, z), .16, .16, wood, sag=0)
        for z in (1.96, 1.04):
            beam((12.0, 0, z), (12.0, 2.70, z), .13, .15, wood, sag=0)
        beam((11.88, 2.80, 3.0), (TX - F, 2.80, 3.0), .18, .19, wood)
        beam((12.0, 2.78, F), (12.0, 2.78, 3.08), .17, .18, wood)
        for x, s in ((12.0, 1), (14.35, -1), (14.35, 1), (TX - F - .06, -1)):
            beam((x + s * .04, 2.28, 3.0), (x + s * .48, 2.74, 3.0), .10, .11, wood, sag=0)
        f.plank_door(S, 12.06, 1.10, 1.90)
    with part('in_props'):
        f.keg(S, (12, 0)), craft.mark(S, 'ageing', 'keg'), f.keg(S, (13, 0), two=False), craft.station_quern(S, 13.62, 2.50, 'N')
        f.barrel(S, (14, 0), at=(14.45, .72), s=1.0)
        f.barrel(S, at=(14.44, .72), h=.85, s=.62, plan=False)
        # (the guest room's wall hides what stands east of here: the third barrel, the sacks and the loaves are gone)
        goods, linen = dict(wear=M.oak, tint=(.86, .78, .70)), dict(wear=M.canvas, tint=(.86, .74, .58))
        bring('st_crates_lo', 15.42, 0, .92, 0, .96, least=.13, **goods)
        bring('st_crate', 12.52, 0, 2.46, 5, 1.12, **goods)
        bring('st_sack_lo', 12.50, .50, 2.46, 200, .92, **linen)
        S.piece('crate', (15, 0)), S.piece('crate', (12, 2))
        c.lantern(S, 14.35, 1.95, 1.75, 52, 1.1, hang=.60)
        beam((14.35, 2.72, F), (14.35, 2.72, 3.0), .12, .14, wood, sag=0)
        for i, x in enumerate((12.8, 13.35, 15.0, 15.6)):  # strings of garlic and onions
            for j in range(5):
                lathe([(0, -.035), (.042, 0), (0, .045)], (x + R.uniform(-.03, .03), 2.62 - j * .07, 3.12 + R.uniform(-.02, .03)), M.canvas.tinted(*((1, .95, .85) if i % 2 else (.80, .42, .16))), 5, cap=False)


BOOTHS = [((0, 0), 'S', (-.02, .21)), ((0, 10), 'E', (.20, .02))]  # (the third stood where the guest room's door is now)
ROUND_IN = [((5, 6), (-.02, .02)), ((5, 9), (.05, .02))]
ROUND_OUT = [((14, 7), (.05, -.02), 'NESW'), ((14, 10), (-.06, .02), 'ESW'), ((19, 9), (.04, .10), 'NESW')]
# every table's light: x, h, z, power, candles, radius of what stands on it, cups
TOPS = [(1.48, .79, 1.21, 20, 2, .5, 4), (1.20, .79, 11.52, 30, 2, .5, 4)]
TOPS += [(cl[0] + .5 + q[0], .81, cl[1] + .5 + q[1], w, 2, .40, 4) for (cl, q), w in zip(ROUND_IN, (18, 32))]
TOPS += [(.76, .785, 5.51, 9, 1, .16, 2), (1.62, .785, 5.51, 12, 1, .16, 2)]
TOPS_OUT = [(cl[0] + .5 + q[0], .81, cl[1] + .5 + q[1], w, 2, .40, 4) for (cl, q, _), w in zip(ROUND_OUT, (16, 16, 16))]
TOPS_OUT += [(10.50, .785, z, 13, 1, .26, 3) for z in (7.65, 9.0, 10.35)]


def candles(S, tops, plain=False):
    for x, h, z, power, n, _, _ in tops:
        if plain:
            for k in range(n):
                q = (x + R.uniform(-.10, .10) * k, h, z + R.uniform(-.10, .10) * k)
                y = R.uniform(.08, .13)
                box(q[0] - .024, h, q[2] - .024, q[0] + .024, h + y, q[2] + .024, M.wax)
                lathe([(.018, 0), (.020, .03), (.0, .10)], (q[0], h + y, q[2]), glow('B'), 4, cap=False)
            lamp('B', (x, h + .28, z), power, CANDLE, .04)
            S.fx('candle', (x, h + .12, z))
            continue
        c.candle(S, x + R.uniform(-.05, .05), h, z + R.uniform(-.05, .05), power)
        for k in range(n - 1):
            a = R.uniform(0, 6.3)
            c.candle(None, x + math.cos(a) * .14, h, z + math.sin(a) * .14, 0, R.uniform(.05, .10))


def seats(S):
    with part('in_furniture'):
        for cell, way, off in BOOTHS:
            f.booth(S, cell, way, off=off)
        for cell, off in ROUND_IN:
            round_set(S, cell, off)
        # under the window: a narrow table with its end on the wall between two benches, so that one steps to them from the room
        for z, way in ((4.64, 'S'), (6.38, 'N')):
            bring('st_bench_lo', 1.16, 0, z, 0 if way == 'S' else 180, 1.08, M.oak, (.90, .82, .74), low=.55)
            S.piece('bench', (0, int(z)), (2, 1), way, 'seat')
        for i in range(3):
            beam((.36, .755, 5.32 + i * .19), (2.02 + R.uniform(-.03, .03), .755, 5.32 + i * .19), .182, .055, M.table.tinted(.86, .74, .62), sag=.004, segs=3)
        for x in (.62, 1.78):
            beam((x, 0, 5.51), (x, .72, 5.51), .40, .08, PALE.tinted(.6, .52, .46), sag=0, up=(0, 0, 1))
        beam((.62, .30, 5.51), (1.78, .30, 5.51), .05, .09, PALE.tinted(.6, .52, .46), sag=0)
        S.piece('table', (0, 5), (2, 1))
        for x in (.80, 1.55):
            S.prop_slot('table_top', (x, .785, 5.51), .18)
    with part('in_props'):
        for x, z in ((.78, 4.64), (1.52, 4.64), (.78, 6.38), (1.52, 6.38)):  # cushions
            obox((x, .50, z), (.62, .07, .34), R.choice([CLOTH_B, CLOTH_B.tinted(.38, .58, .95)]), R.uniform(-3, 3))
        runner(.86, 5.23, 1.50, 5.79, .790, 'x')
        candles(S, TOPS)
        rug_blue(3.3, 9.2, 1.3, 2.7)
        rug_blue(4.0, 3.75, 2.5, 1.45)
        S.piece('carpet', (3, 8), (1, 3)), S.piece('carpet', (3, 3), (2, 2))
        for x in (7.1, 9.6):
            c.candle(S, x, 1.165, 2.38, 6)
        for z, h in ((3.02, 1.72), (9.98, 1.72)):
            o.wall_lamp(S, 'x', F + .06, z, h, 15)
        o.wall_lamp(S, 'z', F, 1.72, 1.85, 9)
        o.wall_lamp(S, 'z', F, 16.2, 2.0, 16)
        pot(.66, 0, 9.55, 1.05, 'bush'), pot(.62, 0, 8.05, .85, 'lavender'), pot(.70, 0, 7.45, .62, 'bush')
        climber([(F, .4, 9.50), (F, 1.6, 9.62), (F, 2.55, 9.55), (F, 2.86, 8.6), (F, 2.74, 7.2)], (1, 0, 0), 56, .15, .035, start=.15)
        climber([(F, 2.5, 9.6), (F, 2.86, 10.6), (F, 2.70, 11.9)], (1, 0, 0), 22, .13, .02, start=.1)
        for z, k in ((5.35, 'lavender'), (5.85, 'bush'), (8.55, 'lavender')):
            pot(F + .16, 1.33, z, .42, k)
    with part('in_furniture'):
        place('clock', F + .10, 1.72, 7.35, 'E')
        place('portrait_woman', F + .06, 1.55, 1.45, 'E')
        place('shelf_herbs', .62, 1.70, 10.95, 'E')


# ---- the terrace ---------------------------------------------------------------------------------------------------------------
POSTS = [(8.2, 12.76), (12.7, 12.76), (17.2, 12.76), (21.74, 12.76), (21.74, 9.4), (21.74, 6.1), (8.2, 6.2)]
TOP = 2.72


def guest_room(S):
    """The room for the night, east of the store: its door beside a desk where the keys hang. Two beds at the back wall, blue boards round it."""
    wood, high = PALE.tinted(.60, .52, .46), 2.34
    door = (4.02, 4.96)
    LIGHTER = (1.5, 1.42, 1.34)
    with part('in_walls'):
        plaster('x', TX, F, NZ - F, 0, high, CREAM, .016, holes=((*door, 0, 2.08),))
        for a, b_ in ((F, door[0] - .06), (door[1] + .06, NZ - F)):
            dado('x', a, b_, F=TX)
        dado('z', TX + .06, W - F)
        beam((TX - .10, high + .05, F), (TX - .10, high + .05, NZ - .28), .34, .15, wood, sag=.004)
        for z in (F + .1, 2.30, NZ - .36):
            beam((TX + .02, 0, z), (TX + .02, high, z), .15, .13, wood, sag=0, up=(1, 0, 0))
        for z in door:
            beam((TX - .08, 0, z), (TX - .08, 2.10, z), .32, .12, wood, sag=0, up=(1, 0, 0))
        beam((TX - .08, 2.14, door[0] - .1), (TX - .08, 2.14, door[1] + .1), .34, .14, wood, sag=0)
        box(TX - .24, 0, NZ - F - .02, TX + .02, high, NZ - .02, CREAM)      # the wall's end at the front
    f.plank_door(S, TX - .02, door[0] + .04, door[1] - .04, part_name='in_room_door')
    with part('in_furniture'):
        def own(i, x, z, way='S', cell=None, size=(1, 1), h=0.0, tag=None, scale=1.0, tint=None):
            place('home_' + i, x, h, z, way, tint, scale)
            if cell:
                S.piece(tag or i, cell, size, way, at=(x, z))
        for cell, size, x, tint, by in (((17, 0), (2, 2), 18.62, (.62, .84, 1.30), (1.30, 1.12, 1.34)), ((20, 0), (1, 2), 20.96, (.62, .84, 1.30), (.90, 1.0, 1.26))):
            place('bed', x, 0, 1.42, 'S', tint, np.array(by))
            S.piece('bed', cell, size, 'S', 'bed', at=(x, 1.42))
        own('nightstand', 19.94, .66, 'S', (19, 0))
        own('wardrobe', 17.42, 2.95, 'E', (17, 2), tint=LIGHTER)
        own('washstand', 17.54, 5.36, 'E')
        S.piece('washstand', (17, 5), (1, 1), 'E', at=(17.54, 5.36))
        f.chest(S, (20, 2), 'S', 0, 0, (.42, .20))
        own('armchair', 20.75, 4.70, 'W', (20, 4), tag='chair')
        # where one asks for a room: a desk against the store's wall, the keys above it
        own('desk', 14.55, 3.52, 'S', (14, 3))
        place('home_key_board', 15.62, 0, 3.42, 'S')
        place('tapestry', 19.95, 1.15, F + .07, 'S', scale=.95)
        place('portrait_woman', TX + .06, 1.62, 1.72, 'E', scale=.8)
    with part('in_props'):
        rug_blue(18.95, 3.35, 2.5, 1.5)
        S.piece('carpet', (18, 3), (2, 1))
        c.candle(S, 19.94, .60, .66, 34)
        c.candle(S, 14.25, .80, 3.50, 16)
        o.wall_lamp(S, 'x', TX + .04, 3.72, 1.62, 30)
        o.wall_lamp(S, 'z', F, 17.5, 1.75, 26)


def terrace(S):
    lime = lambda k=1.0: shade(LIME, k * .86, k * 1.12)
    with part('base'):
        planks(WX, NZ, W - .4, 12.6, 0, GREY, .30, 'x', differ=.12)
        # the planted wall round it
        for q in (((WX, -.1, 13.0), (1, 0, 0), W - WX), ((W, -.1, 13.0), (0, 0, -1), 7.0)):
            rubble(q[0], q[1], (0, 1, 0), q[2], .50, (.52, .26))
        flat([(WX, .36, 13), (W, .36, 13), (W, .36, 12.55), (WX, .36, 12.55)], M.dirt.tinted(.26, .22, .20))
        flat([(W - .45, .36, 12.55), (W, .36, 12.55), (W, .36, 6), (W - .45, .36, 6)], M.dirt.tinted(.26, .22, .20))
        for ax, a, b in (('z', WX + .02, W), ('x', NZ, 12.86)):
            u = a
            while u < b - .05:
                L = min(R.uniform(.42, .72), b - u)
                for at in ((12.93, 12.60) if ax == 'z' else (W - .07, W - .40)):
                    if L > .2 and not (at < 12.9 and ax == 'z' and u > W - .5):
                        p, q = ((u + .008, .425, at), (u + L - .008, .425, at)) if ax == 'z' else ((at, .425, u + .008), (at, .425, u + L - .008))
                        obox(tuple((np.array(p) + q) / 2), (L - .016, .10, .17) if ax == 'z' else (.17, .10, L - .016), lime(1.05), R.uniform(-1.5, 1.5))
                u += L
        plants(S)
        frame(S)
        # tables
        for (cell, off, seats_), low in zip(ROUND_OUT, (True, False, True)):
            round_set(S, cell, off, seats_, tint=None if low else (.86, .94, 1.0), stools=low)
        long_table(S, 10.5, 7.0)
        runner(10.18, 6.98, 10.82, 11.0, .786)
        candles(S, TOPS_OUT, True)
        for x, z in ((14.36, 7.30), (19.40, 9.72), (10.58, 8.10), (10.45, 9.60)):  # jugs with something from the garden
            h = .81 if x > 12 else .787
            bring('flowers' if z == 8.1 else 'jug', x, h, z, R.uniform(0, 360), 1.05)
        small_tree(8.52, 0, 12.08, 1.0, 100, 6)
        # under the guest room's window
        bring('st_bench_lo', 19.4, 0, NZ + .36, 0, 1.12, M.oak, (.80, .72, .64))
        S.piece('bench', (18, 6), (2, 1), 'S', 'seat', at=(19.4, NZ + .36))
        pot(17.75, 0, NZ + .40, 1.05, 'lavender'), pot(21.0, 0, NZ + .42, 1.1, 'bush')


def long_table(S, x, z0):
    """The kit's long table (four cells, north to south); its four benches are the street's bench without its back."""
    kept, f.bench = f.bench, lambda S_, cell, size, facing, h=0.0, floor=0, off=(0, 0), **_: (
        bring('st_bench_lo', x + (-.80 if facing == 'E' else .80), 0, cell[1] + 1.0 + R.uniform(-.03, .03), 90 if facing == 'E' else 270, 1.24, M.oak, (.92, .84, .76), low=.55),
        S_.piece('bench', cell, size, facing, 'seat', at=(x + (-.80 if facing == 'E' else .80), cell[1] + 1.0)))
    try:
        f.long_table(S, (int(x), int(z0)), (1, 4), out=.80)
    finally:
        f.bench = kept
    place('stool', x + .04, 0, z0 + 4.52, 30, scale=(1, .66, 1))
    S.piece('stool', (int(x), int(z0) + 4), (1, 1), 'N', 'seat', at=(x + .04, z0 + 4.52))


def lamp_iron(S, x, h, z, power, s=1.0, hang=.1, note=False):
    k, iron = .085 * s, M.iron.tinted(.42, .38, .34)
    box(x - k * 1.15, h, z - k * 1.15, x + k * 1.15, h + .025 * s, z + k * 1.15, iron)
    box(x - k * .85, h + .025 * s, z - k * .85, x + k * .85, h + .235 * s, z + k * .85, glow('B', shown=PANE_))
    for a, b in ((-1, 1), (1, 1), (1, -1)):
        beam((x + a * k, h, z + b * k), (x + a * k, h + .24 * s, z + b * k), .020, .020, iron, ends=False)
    lathe([(k * 1.75, 0), (.012, .13 * s)], (x, h + .235 * s, z), iron, 4, 45, smooth=False)
    tube([(x, h + .35 * s, z), (x, h + .35 * s + hang, z)], .009, iron, 3)
    if power:
        lamp('B', (x, h - .14, z), power, CANDLE, .08, note=note)


def frame(S):
    """Posts and rails that carry the vines, cords with lanterns across the terrace."""
    wood = GREY.tinted(.55, .54, .56)
    for i, (x, z) in enumerate(POSTS):
        foot = .36 if i < 6 else 0
        beam((x, foot, z), (x + R.uniform(-.02, .02), TOP, z + R.uniform(-.02, .02)), .15, .15, wood, sag=0)
    beam((8.1, TOP + .06, 12.76), (W + .05, TOP + .06, 12.76), .13, .15, wood, sag=.012, segs=3)
    beam((W - .26, TOP + .06, 13.05), (W - .26, TOP + .06, 6.05), .13, .15, wood, sag=.012, segs=3)
    for (x, z), ways in ((POSTS[0], ((1, 0),)), (POSTS[1], ((-1, 0), (1, 0))), (POSTS[2], ((-1, 0), (1, 0))), (POSTS[3], ((-1, 0),)), (POSTS[4], ((0, 1),)), (POSTS[5], ((0, 1),))):
        for a, b in ways:
            beam((x + a * .05, TOP - .52, z + b * .05), (x + a * .52, TOP - .01, z + b * .52), .09, .10, wood, sag=0)
    garland((8.2, TOP + .10, 12.76), (12.7, TOP + .10, 12.76), 74, 5, grapes_=2)
    garland((12.7, TOP + .10, 12.76), (17.2, TOP + .10, 12.76), 70, 5, grapes_=1)
    garland((17.2, TOP + .10, 12.76), (W - .2, TOP + .10, 12.76), 70, 5, grapes_=2)
    garland((W - .26, TOP + .10, 12.8), (W - .26, TOP + .10, 9.4), 56, 4, grapes_=2)
    garland((W - .26, TOP + .10, 9.4), (W - .26, TOP + .10, 6.1), 52, 4, grapes_=1)
    for i, (x, z) in enumerate(POSTS[:6]):  # each vine climbs its post from the earth
        turn = R.uniform(0, 6)
        q = [(x + math.cos(turn + k * 1.0) * .11, .36 + k * (TOP - .3) / 8, z + math.sin(turn + k * 1.0) * .11) for k in range(9)]
        tube(q, [.045 - .002 * k for k in range(9)], M.bark.tinted(.80, .72, .62), 5)
        for _ in range((16, 18, 18, 24, 16, 12)[i]):
            k = R.random() ** .7
            p, _d = along(q, k)
            a = R.uniform(-1.9, .4)  # (the side one sees)
            out = np.array((math.cos(a + 1.5), 0, math.sin(a + 1.5)))
            leaf(p + out * R.uniform(.08, .20), np.array((0, -1, 0)) + out * .4 + np.array((R.uniform(-.5, .5), 0, R.uniform(-.5, .5))), out + np.array((0, .5, 0)), R.uniform(.18, .27))
    for x, z, d in ((10.4, 12.76, .16), (15.0, 12.76, .22), (19.5, 12.76, .16), (W - .26, 11.1, .14), (W - .26, 7.8, .20)):  # lanterns under the rails
        lamp_iron(S, x, TOP - .42 - d, z, 20, 1.1, d)
    for at in ((10.4, 3.5, 13.8), (14.8, 3.5, 14.0), (19.4, 3.5, 13.9), (W + 1, 3.6, 10.8), (W + 1, 3.5, 7.8), (12.6, 4.2, 10.4)):  # what the lit terrace throws back into its leaves
        lamp('B', at, 20 if at[1] < 4 else 10, CANDLE, .4, note=False)
    # cords
    top = lambda i: (POSTS[i][0], TOP - .05, POSTS[i][1])
    for a, b, n, sag, first in ((6, 2, 5, .55, True), (0, (16.3, TOP - .05, NZ + .06), 5, .62, False), (2, 5, 4, .45, False)):
        p, q = np.array(top(a)), np.array(top(b) if isinstance(b, int) else b)
        k = 9
        line = [p + (q - p) * i / k - np.array((0, sag * 4 * (i / k) * (1 - i / k), 0)) for i in range(k + 1)]
        tube(line, .012, M.rope.tinted(.55, .46, .36), 3)
        for i in range(n):
            t = (i + .65 + R.uniform(-.12, .12)) / (n + .3)
            x, h, z = p + (q - p) * t - np.array((0, sag * 4 * t * (1 - t), 0))
            s = R.uniform(.92, 1.12)
            lamp_iron(S, x, h - .37 * s - .08, z, 26, s, .08, i == 0 and first)


def plants(S):
    """What grows on the terrace's wall: no two yards of it alike."""
    def row(ax, a, b):
        u, last = a, None
        while u < b:
            kind = R.choice([k for k in ('lavender', 'lavender', 'bush', 'white', 'red', 'low') if k != last])
            last, w = kind, R.uniform(.38, .75)
            x, z = (u + w / 2, 12.77) if ax == 'z' else (W - .23, u + w / 2)
            dx, dz = (w / 2, .13) if ax == 'z' else (.13, w / 2)
            spot = lambda: (x + R.uniform(-dx, dx), z + R.uniform(-dz, dz))
            if kind == 'lavender':
                for _ in range(round(w / .15)):
                    p = spot()
                    lavender(p[0], .37, p[1], 6, R.uniform(.34, .46))
            else:
                for _ in range(round(w / .19)):
                    p = spot()
                    bush(p[0], .40, p[1], .19, 8, 1.0 if kind != 'low' else .7, (.18, .27), GREENS if kind != 'white' else [(.56, .74, .40), (.48, .68, .34)])
                if kind in ('white', 'red'):
                    for _ in range(round(w / .075)):
                        p = spot()
                        blossom(p[0], .40 + R.uniform(.12, .24), p[1], .080, (1, .97, .90) if kind == 'white' else R.choice([(1, .55, .62), (1, .70, .74)]))
            u += w + R.uniform(-.04, .10)
    row('z', 8.55, W - .4)
    row('x', 6.45, 12.5)


# ---- what is taken off when the house opens ------------------------------------------------------------------------------------
def coping(ax, at, a, b):
    """Flat stones on the low wall that stays, each a little askew."""
    n = max(1, round((b - a) / .95))
    for i in range(n):
        u, L = a + (b - a) * (i + .5) / n, (b - a) / n - .016
        obox((u, .40, at - .15) if ax == 'z' else (at - .15, .40, u), (L, .10, .36) if ax == 'z' else (.36, .10, L), shade(LIME, .90, 1.16), R.uniform(-.8, .8))


def front(S):
    lime = lambda k=1.0: shade(LIME, k * .86, k * 1.12)
    door = (3.0, 4.0)
    walls = (('z', D, 0, door[0]), ('z', D, door[1], WX), ('x', WX, NZ, D), ('z', NZ, WX, 11.0), ('z', NZ, 13.0, W), ('x', W, 0, NZ))
    with part('stub'):
        for ax, at, a, b in walls:
            if ax == 'z':
                rubble((a, -.1, at), (1, 0, 0), (0, 1, 0), b - a, .48, (.56, .27))
                coping('z', at, a, b)
            else:
                rubble((at, -.1, b), (0, 0, -1), (0, 1, 0), b - a, .48, (.56, .27))
                coping('x', at, a, b)
    with part('stub'):
        for x, z in ((3.0, D), (11.0, NZ)):
            box(x - .20, -.1, z - .33, x + .01, .46, z + .03, lime(.96))
        for x, z in ((WX, D), (W, NZ)):
            box(x - .42, .30, z - .42, x + .03, .47, z + .03, lime(1.04))
    with part('front_wall'):
        for ax, at, a, b in walls:
            if ax == 'z':
                rubble((a, .38, at - .01), (1, 0, 0), (0, 1, 0), b - a, .56, (.56, .29), .055)
            else:
                rubble((at - .01, .38, b), (0, 0, -1), (0, 1, 0), b - a, .56, (.56, .29), .055)
        plaster('z', D - .03, 0, WX, .9, H + .1, CREAM, .020, holes=((door[0], door[1], .9, 2.32),))
        plaster('x', WX - .03, NZ, D, .9, H + .1, CREAM, .020)
        plaster('z', NZ - .03, WX, W, .9, H + .1, CREAM, .020)
        plaster('x', W - .03, 0, NZ, .9, H + .1, CREAM, .020)
        for x, z in ((WX, D), (W, NZ)):
            quoins(x, z, .92, H)
        # windows
        win('z', D - .03, 1.35, 1.30, .85, 1.05, .75, .28, box=True)
        win('z', D - .03, 6.10, 1.30, .85, 1.05, 1.0, box=True)
        win('x', WX - .03, 7.75, 1.30, .85, 1.05, .85, .2)
        win('x', WX - .03, 10.65, 1.30, .85, 1.05, 1.0)
        win('z', NZ - .03, 9.55, 1.30, .80, 1.05, .9)
        win('z', NZ - .03, 14.85, 1.30, .85, 1.05, .8, .3)
        win('x', W - .03, 3.4, 1.35, .80, 1.0, .55, .4)
        win('z', NZ - .03, 19.4, 1.30, .85, 1.05, .8, .3, box=True)
        for at, k in (((1.35, 1.4, D + .55), 7), ((6.1, 1.4, D + .55), 9), ((WX + .55, 1.4, 7.75), 6), ((WX + .55, 1.4, 10.65), 7), ((9.55, 1.4, NZ + .55), 6), ((14.85, 1.4, NZ + .55), 6), ((19.4, 1.4, NZ + .55), 6), ((W + .55, 1.4, 3.4), 5)):
            lamp('B', at, k, CANDLE, .35, note=False)
        # the arch to the terrace: glazed doors, shut only for the look of the closed house
        z, sp, ri = NZ, 1.92, .42
        arc = arch('z', NZ - .05, 12.0, sp, 2.0, ri, 13, .27, .20)
        for s in (-1, 1):
            y = 0.0
            while y < sp - .05:
                h = min(R.uniform(.24, .34), sp - y)
                w = R.choice([.20, .30])
                box(12 + s * 1.0 - (w if s < 0 else 0), y + .006, NZ - .1, 12 + s * 1.0 + (w if s > 0 else 0), y + h - .006, NZ + .11, lime())
                y += h
        flat([(11, 0, NZ - .005), (13, 0, NZ - .005)] + [(u, y, NZ - .005) for u, y in arc[::-1]], glow('B', level=.85, shown=(.24, .205, .165)))
        wood = BLUE
        for x in (11.05, 11.95, 12.05, 12.95):
            beam((x, 0, NZ + .03), (x, sp + (.05 if abs(x - 12) > .5 else ri - .03), NZ + .03), .10, .065, wood, sag=0, up=(0, 0, 1))
        for x0, x1 in ((11.05, 11.95), (12.05, 12.95)):
            box(x0, .02, NZ, x1, .52, NZ + .045, wood)
            for y in (.52, 1.0, 1.46, sp):
                beam((x0, y, NZ + .03), (x1, y, NZ + .03), .06, .05 if y not in (.52, sp) else .068, wood, sag=0)
            beam(((x0 + x1) / 2, .5, NZ + .03), ((x0 + x1) / 2, sp + .25, NZ + .03), .04, .04, wood, sag=0, up=(0, 0, 1))
        lamp('B', (12.0, 1.2, NZ + .8), 24, CANDLE, .5, note=False)
        # vines: one old stem by the arch, one up the corner of the street front, one on the terrace's west wall
        climber([(13.55, 0, NZ), (13.62, 1.2, NZ), (13.40, 2.3, NZ), (12.6, 2.88, NZ), (11.2, 2.92, NZ), (9.6, 2.86, NZ), (8.5, 2.70, NZ)], (0, 0, 1), 112, .20, .06, start=.12)
        climber([(13.60, 1.6, NZ), (14.3, 2.72, NZ), (15.6, 2.86, NZ), (16.6, 2.62, NZ)], (0, 0, 1), 42, .17, .035, start=.1)
        climber([(WX, 0, 9.15), (WX, 1.3, 9.05), (WX, 2.45, 9.3), (WX, 2.85, 10.4), (WX, 2.72, 12.2)], (1, 0, 0), 74, .22, .055, start=.12)
        climber([(WX, 1.7, 9.05), (WX, 2.62, 8.3), (WX, 2.84, 7.0)], (1, 0, 0), 32, .18, .03, start=.15)
        climber([(7.55, 0, D), (7.50, 1.5, D), (7.25, 2.7, D), (6.4, 3.05, D), (5.0, 3.1, D)], (0, 0, 1), 62, .20, .05, start=.12)
        climber([(7.35, 2.6, D), (7.1, 3.5, D), (6.3, 4.1, D)], (0, 0, 1), 26, .20, .03, start=.1)
        climber([(W, 0, 5.05), (W, 1.2, 5.12), (W, 2.3, 4.95), (W, 2.75, 4.2), (W, 2.9, 2.6)], (1, 0, 0), 52, .19, .05, start=.12)
        climber([(W, 2.4, 5.0), (W, 3.3, 5.05), (W, 3.9, 4.4)], (1, 0, 0), 18, .17, .025, start=.1)
        for x, h, z in ((13.1, 2.45, NZ + .16), (10.6, 2.52, NZ + .16), (9.0, 2.35, NZ + .16), (WX + .16, 2.35, 10.0), (5.9, 2.68, D + .16)):
            grapes(x, h, z)
        street_door(S)


def street_door(S):
    lime = lambda k=1.0: shade(LIME, k * .86, k * 1.12)
    for s in (-1, 1):
        y = 0.0
        while y < 1.98:
            h = min(R.uniform(.24, .34), 2.0 - y)
            w = R.choice([.20, .32])
            box(3.5 + s * .5 - (w if s < 0 else 0), y + .006, D - .1, 3.5 + s * .5 + (w if s > 0 else 0), y + h - .006, D + .09, lime())
            y += h
    arc = arch('z', D - .05, 3.5, 2.0, 1.0, .30, 9, .27, .18)
    flat([(3.0, 2.0, D - .012)] + [(4.0, 2.0, D - .012)] + [(u, y, D - .012) for u, y in arc[::-1]], glow('B', level=.6, shown=PANE_))
    beam((2.98, 2.02, D), (4.02, 2.02, D), .12, .09, BLUE, sag=0)
    for x in (3.33, 3.67):
        beam((x, 2.02, D + .01), (x, 2.28, D + .01), .04, .035, BLUE, sag=0, up=(0, 0, 1))
    c.lantern(S, 2.42, 1.66, D + .30, 60, 1.2, hang=.35)
    c.lantern(S, 4.58, 1.66, D + .30, 42, 1.2, hang=.35, note=False)
    for x in (2.42, 4.58):
        beam((x, 2.45, D - .02), (x, 2.45, D + .38), .045, .05, M.iron, sag=0)
    # the sign: a bunch of grapes over a loaf, no letters
    sx = 5.05
    beam((sx, 3.02, D), (sx, 3.02, D + 1.05), .055, .065, M.iron)
    beam((sx, 2.50, D + .02), (sx, 2.98, D + .55), .04, .05, M.iron)
    for z in (D + .30, D + .90):
        tube([(sx, 2.99, z), (sx, 2.84, z)], .010, M.iron, 3)
    obox((sx, 2.48, D + .60), (.06, .70, .78), BLUE)
    for y in (2.14, 2.82):
        obox((sx + .01, y, D + .60), (.09, .07, .86), PALE)
    for i, (y, n) in enumerate(((2.66, 4), (2.57, 3), (2.48, 2), (2.39, 1))):
        for k in range(n):
            lathe([(0, -.05), (.05, 0), (0, .05)], (sx + .055, y, D + .60 + (k - (n - 1) / 2) * .10), M.canvas.tinted(1, .80, .30), 6, cap=False)
    lamp('B', (5.7, 2.6, D + .85), 9, CANDLE, .1, note=False)
    S.sign([sx, 2.4, D + .58])
    with part('front_door'):
        door_leaf(3.02, .03, D - .02, .96, 1.97, BLUE)




def outside_(S):
    with part('base'):
        o.steps(2.72, 4.28, D, .05, 1, .50, LIME)
        bring('st_bench_lo', 6.15, -.09, D + .40, 0, 1.12, M.oak, (.80, .72, .64))
        pot(2.05, -.09, D + .40, 1.1, 'lavender'), pot(4.95, -.09, D + .36, .95, 'bush')
        pot(.45, -.09, D + .42, 1.25, 'bush')


def above(S):
    main = lambda z: MAIN[0][0] - (z - MAIN[0][1]) * (MAIN[0][0] - MAIN[1][0]) / (MAIN[1][1] - MAIN[0][1])
    wing = lambda x: WING[0][0] - abs(x - WING[0][1]) * (WING[0][0] - WING[1][0]) / (WING[1][1] - WING[0][1])
    wood = PALE.tinted(.58, .50, .44)
    rx, rh = WING[0][1], WING[0][0]
    west = rx - (WING[1][1] - rx)
    meet = MAIN[0][1] + (MAIN[0][0] - rh) / ((MAIN[0][0] - MAIN[1][0]) / (MAIN[1][1] - MAIN[0][1]))
    with part('front_wall'):
        # the street gable
        g = D - .02
        flat([(0, H, g), (WX, H, g), (WX, wing(WX) - .1, g), (rx, rh - .1, g), (0, wing(0) - .1, g)], CREAM)
        window_loft(rx, 3.95, g)
        for s in (-1, 1):  # barge boards
            e = WING[1][1] if s > 0 else west
            beam((e, WING[1][0] - .06, D + .40), (rx, rh + .02, D + .40), .068, .24, BLUE.tinted(.26, .47, .84), sag=.02)
        for x, h in ((rx, rh - .16), (rx + 2.6, wing(rx + 2.6) - .14), (rx - 2.6, wing(rx - 2.6) - .14), (WX - .15, wing(WX - .15) - .16), (.15, wing(.15) - .16)):
            beam((x, h, D - .1), (x, h, D + .44), .14, .16, wood, sag=0)
        # the east gable
        e = W - .02
        flat([(e, H, NZ), (e, H, 0), (e, 4.9, 0), (e, MAIN[0][0] - .1, MAIN[0][1]), (e, main(NZ) - .1, NZ)], CREAM)
        sash('x', e, 2.35, 4.25, .62, .85, level=.45, curtain=.3)
        for s in (-1, 1):
            shutter('x', e, 2.35 + s * .42, s, 4.25, .85, .30, .012)
        beam((e + .02, 4.02, 1.75), (e + .02, 4.02, 2.95), .22, .12, LIME, sag=0)
        for a, b in (((MAIN[1][0] - .06, MAIN[1][1]), (MAIN[0][0] + .02, MAIN[0][1])), ((4.7, -.30), (MAIN[0][0] + .02, MAIN[0][1]))):
            beam((W + .40, a[0], a[1]), (W + .40, b[0], b[1]), .08, .24, BLUE.tinted(.26, .47, .84), sag=.02)
        for z in (MAIN[0][1], 4.4, 5.9, .3):
            h = (main(z) if z > 2 else 5.15) - .16
            beam((W - .1, h, z), (W + .44, h, z), .14, .16, wood, sag=0)
        # behind: what keeps the light in
        flat([(W, H - .1, .02), (0, H - .1, .02), (0, 5.0, .02), (W, 5.0, .02)], CREAM)
        flat([(.02, H - .1, 0), (.02, H - .1, D), (.02, wing(0) - .1, D), (.02, wing(0) - .1, 2.6), (.02, 5.0, 0)], CREAM)
        # rafter ends under the eaves that look at the terrace
        for i in range(14):
            x = 9.0 + i * .95
            beam((x, main(NZ + .22) - .13, NZ + .22), (x, main(6.56) - .13, 6.56), .10, .12, wood, sag=0)
        for i in range(7):
            z = 7.0 + i * .92
            beam((WX + .22, wing(WX + .22) - .13, z), (8.56, wing(8.56) - .13, z), .10, .12, wood, sag=0)
        dormer(S, 13.3, main)
    z_of = lambda t: MAIN[0][1] + t * (MAIN[1][1] - MAIN[0][1])
    x_of = lambda t: rx + t * (WING[1][1] - rx)

    def hidden(p):
        """Behind the wing's roof for the camera (which never turns): no tile is laid there."""
        for k in range(1, 40):
            q = np.array(p) + CAM * k * .25
            if meet < q[2] < D + .3 and west + .3 < q[0] < WING[1][1] - .3 and q[1] < wing(q[0]) - .12 and q[1] > main(q[2]) + .05:
                return True
        return False
    into = .17  # how far the tiles of both slopes run into each other in the valley
    barrel_tiles(-.36, W + .36, MAIN[0], MAIN[1], 'roof_%d', verge=True,
                 keep=lambda x, t: not (abs(x - 13.3) < .60 and .37 < t < .60) and not hidden((x, main(z_of(t)) + .1, z_of(t))),
                 stop=lambda x: 1.0 if x > WING[1][1] or x < west else min(1, (MAIN[0][1] + (MAIN[0][0] - wing(x)) / ((MAIN[0][0] - MAIN[1][0]) / (MAIN[1][1] - MAIN[0][1])) + into - MAIN[0][1]) / (MAIN[1][1] - MAIN[0][1])))
    barrel_tiles(meet - .2, D + .36, WING[0], WING[1], 'roof_%d', axis='z', verge=True,
                 stop=lambda z: min(1, max(0, ((rh - main(z)) / ((WING[0][0] - WING[1][0]) / (WING[1][1] - WING[0][1])) + into) / (WING[1][1] - rx))) if main(z) > WING[1][0] else 1.0)
    with part('roof_1'):  # the gutter in the valley, under the ends of the tiles; the boards under all of them
        up_m, up_w = ((q[0][0] - q[1][0]) / (q[1][1] - q[0][1]) for q in (MAIN, WING))
        p, q = [np.array((x, wing(x), MAIN[0][1] + (MAIN[0][0] - wing(x)) / up_m)) for x in (rx + .6, WING[1][1])]
        for way in (np.array((0, up_m, -1)) * .45, np.array((-1, up_w, 0)) * .45):
            g = [p, q, q + way, p + way]
            flat(g if way[2] else g[::-1], M.clay_tile.tinted(.42, .33, .27))
        flat([(-.3, main(6.5) - .10, 6.5), (W + .3, main(6.5) - .10, 6.5), (W + .3, MAIN[0][0] - .10, MAIN[0][1]), (-.3, MAIN[0][0] - .10, MAIN[0][1])], M.beam.tinted(.5, .42, .38))
        flat([(8.5, wing(8.5) - .10, D + .3), (8.5, wing(8.5) - .10, meet), (rx, rh - .10, meet), (rx, rh - .10, D + .3)], M.beam.tinted(.5, .42, .38))
        flat([(rx, rh - .1, D + .3), (rx, rh - .1, meet), (west, WING[1][0] - .1, meet), (west, WING[1][0] - .1, D + .3)], M.beam)
    with part('roof_2'):
        flat([(W + .3, 4.6, -.35), (-.35, 4.6, -.35), (-.35, MAIN[0][0], MAIN[0][1]), (W + .3, MAIN[0][0], MAIN[0][1])], M.beam)
        ridge_tiles((-.38, MAIN[0][0] + .07, MAIN[0][1]), (W + .42, MAIN[0][0] + .07, MAIN[0][1]))
        ridge_tiles((rx, rh + .07, meet - .1), (rx, rh + .07, D + .42), sag=.05)
        rubble((OX - .62, 6.8, 1.55), (1, 0, 0), (0, 1, 0), 1.24, 2.1, (.42, .24))
        rubble((OX + .62, 6.8, 1.55), (0, 0, -1), (0, 1, 0), 1.10, 2.1, (.42, .24))
        for i, r_ in enumerate((.09, .02)):
            box(OX - .62 - r_, 8.90 + i * .12, .45 - r_, OX + .62 + r_, 9.02 + i * .12, 1.55 + r_, LIME)
        for s in (-.30, .30):
            lathe([(.15, 0), (.12, .30), (.155, .36), (.11, .36), (.10, .22)], (OX + s, 9.14, 1.0), TILE.tinted(.85, .66, .54), 9, cap=False)
    S.fx('chimney_smoke', (OX - .30, 9.55, 1.0))


def window_loft(x, y, z):
    """The loft's shuttered door under the ridge, a beam with a pulley over it."""
    sash('z', z, x, y, .80, 1.15, level=.6, curtain=.25)
    for s in (-1, 1):
        shutter('z', z, x + s * .50, s, y, 1.15, .38, .02)
    beam((x - .72, y - .16, z + .12), (x + .72, y - .16, z + .12), .30, .12, LIME, sag=0)
    arch('z', z - .02, x, y + 1.18, .96, .20, 7, .20, .12)
    beam((x, 5.98, z - .1), (x, 5.98, z + .62), .13, .15, PALE.tinted(.58, .50, .44), sag=0)
    lathe([(.03, -.035), (.09, -.03), (.06, 0), (.09, .03), (.03, .035)], (x, 5.80, z + .50), PALE, 8, 90, 90)
    for i in range(5):
        u = x - .44 + i * .22
        bush(u, y - .05, z + .16, .12, 7, 1, (.08, .13))
        for _ in range(3):
            blossom(u + R.uniform(-.1, .1), y + R.uniform(.0, .12), z + .20 + R.uniform(0, .08), .05, R.choice([(.84, .16, .14), (.95, .90, .84)]))


def dormer(S, x, main):
    z, w = 4.95, .58
    b = main(z)
    flat([(x - w, b, z), (x + w, b, z), (x + w, b + .95, z), (x, b + 1.42, z), (x - w, b + .95, z)], CREAM)
    flat([(x + w, b, z), (x + w, b + .95, z - .92), (x + w, b + .95, z)], CREAM)
    sash('z', z, x, b + .24, .58, .62, bars=(2, 2), level=.6)
    for s in (-1, 1):
        shutter('z', z, x + s * .36, s, b + .24, .62, .18, 0)
    barrel_tiles(z - 1.45, z + .26, (b + 1.50, x), (b + .84, x + .80), 'roof_1', axis='z', parts=1, row=.36, wide=.30, sag=0, verge=True)
    with part('roof_1'):
        ridge_tiles((x, b + 1.55, z - 1.45), (x, b + 1.55, z + .32), .12, 0, .36)
        flat([(x, b + 1.42, z + .2), (x, b + 1.42, z - 1.4), (x - .78, b + .80, z - .9), (x - .78, b + .80, z + .2)], M.beam)
    beam((x + .80, b + .82, z + .27), (x, b + 1.50, z + .27), .06, .14, BLUE.tinted(.26, .47, .84), sag=0)
    beam((x - .80, b + .82, z + .27), (x, b + 1.50, z + .27), .06, .14, BLUE.tinted(.26, .47, .84), sag=0)


# ---- the preview ---------------------------------------------------------------------------------------------------------------
def preview_props(S):
    """What the game puts on the slots later, and its moving flame and smoke, so the quick pictures are not of a closed tavern."""
    with part('in_preview'):
        c.painted_fire(OX, .95, 1.86, .62)
        for i, (x, h, z, _, _, r, n) in enumerate(TOPS + TOPS_OUT):
            for j in range(n):
                a = j * 6.283 / n + R.uniform(-.4, .4)
                place(R.choice(['mug_full', 'mug_empty']), x + math.cos(a) * r, h, z + math.sin(a) * r * .8, R.uniform(0, 360))
            if n > 2:
                place(('plate_chicken', 'plate_pork', 'plate')[i % 3], x + .20, h, z - .18, R.uniform(0, 360))
        for x in (6.9, 7.8, 8.4, 9.5, 10.5):
            place(R.choice(['mug_full', 'mug_empty', 'mug_full']), x, 1.165, 2.55 + R.uniform(-.15, .15), R.uniform(0, 360))
        place('bottle_wicker', 8.1, 1.165, 2.4, 30)
    with part('roof_preview'):
        c.painted_smoke(OX - .3, 9.5, 1.0, 6.0)


def make(plan, preview):
    S = Set('tavern_garden', W, D, 1, seed=23, storey=H, height=8.6, types=['tavern'], plan=plan, res=1536)
    S.info['since'] = 9  # a new set stays out of the towns of today until the owner has said yes to it (stage_3.md); written every time
    S.focal = [OX, 1.2, 2.0]
    S.view = [10.2, .8, 6.6]
    S.skins = {'plaster': {}}
    for z in range(5, 13):
        S.solid[z][7] = '#'
    for x in range(8, W):
        S.solid[5][x] = '.' if x in (11, 12) else '#'
    for z in (1, 2):
        S.solid[z][16] = '#'
    S.set_door(3, 12, (3, 11))
    S.room('taproom', public=True)
    S.room('kitchen', [[x, 1] for x in range(7, 12)])  # behind the bar: patrons stay out
    S.room('storeroom', (12, 1, 15, 2))
    S.room_door((11, 2), (11, 1))
    S.room_door((11, 1), (12, 1))
    S.room('guest_room', (17, 1, 20, 4))
    S.room_door((16, 4), (17, 4))
    upto = os.environ.get('W3_UPTO', 'z')
    for k, step in zip('abcdefghijk', (floors_and_walls, oven, stew, bar, store, seats, terrace, front, outside_, above, guest_room)):
        if k <= upto:
            step(S)
    if preview:
        preview_props(S)
    S.spill((3.5, .5, D + .2), 5.5)
    for at in ((1.35, .9, D + .5), (6.1, .9, D + .5), (12.0, .8, NZ + 1.0), (14.4, .8, 10.6), (19.4, .8, 9.6), (9.6, .8, 9.6)):
        S.spill(at, 4.5, power=1.0)
    sun()
    return S



def clean(plan='front', reach_=5.2):
    """After a bake: tools/world3d/sets/tavern_garden.py --clean   (with the Python that has bpy; then import again)

    bake_set.py bakes the outside first and the room after it, and the room's 4 pixel margin runs over the edges of the outside's islands, which
    lie 3 pixels away: small things (roof tiles, leaves) get slivers of firelight. This gives those pixels the light of their own island again."""
    sys.argv = sys.argv[:1]
    import json
    from PIL import Image
    import room_sun
    base = os.path.join(core_.ROOT, 'assets', 'world3d', 'sets', 'tavern_garden', 'tavern_garden_' + plan)
    parts = room_sun.models(base + '.glb')
    size = Image.open(base + '_a.png').size[0]
    near = np.full((2, size, size), 99.0)  # how far each pixel is from an island of the outside (0) and of the room (1)
    whose = np.full((size, size), -1)
    for i, (name, (_, _, uv)) in enumerate(sorted(parts.items())):
        room = int(name.startswith(('in_', 'stub')))
        for t in uv * size - .5:
            lo, hi = np.floor(t.min(0) - reach_).astype(int).clip(0), np.ceil(t.max(0) + reach_).astype(int).clip(0, size - 1)
            x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
            q = np.stack([x, y], -1).astype(float)
            d, turn = np.full(x.shape, 99.0), []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                e = t[b] - t[a]
                k = np.clip(((q - t[a]) @ e) / max(e @ e, 1e-9), 0, 1)
                d = np.minimum(d, np.linalg.norm(q - t[a] - k[..., None] * e, axis=-1))
                turn.append(e[0] * (q[..., 1] - t[a][1]) - e[1] * (q[..., 0] - t[a][0]))
            turn = np.array(turn)
            d[(turn >= 0).all(0) | (turn <= 0).all(0)] = 0
            at = (room, slice(lo[1], hi[1] + 1), slice(lo[0], hi[0] + 1))
            better = d < near[at]
            near[at][better] = d[better]
            if not room:
                whose[at[1:]][better] = i
    own = (near[0] <= near[1]) & (near[0] < 2.5)
    bad = own & (near[1] < reach_)
    print('CLEAN %d of %d pixels of the outside lie in the margin of the room' % (bad.sum(), own.sum()), flush=True)
    for f_ in 'abm':
        pic = np.array(Image.open('%s_%s.png' % (base, f_)).convert('RGB')).astype(float)
        good, todo = own & ~bad, bad.copy()
        if f_ == 'a':
            pic[own, 0] = 0  # no fire of the oven gets out of the closed house
        for _ in range(4):
            sum_, n = np.zeros_like(pic), np.zeros((size, size))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    g = np.roll(good, (dy, dx), (0, 1)) & (np.roll(whose, (dy, dx), (0, 1)) == whose)
                    sum_ += np.roll(pic, (dy, dx), (0, 1)) * g[..., None]
                    n += g
            hit = todo & (n > 0)
            pic[hit] = sum_[hit] / n[hit][:, None]
            good |= hit
            todo &= ~hit
        for i in range(len(parts)):  # islands that lie wholly in it: the part's usual light
            rest, clear = todo & (whose == i), own & ~bad & (whose == i)
            if rest.any() and clear.any():
                pic[rest] = np.minimum(pic[rest], np.median(pic[clear], axis=0))
        Image.fromarray((pic + .5).astype(np.uint8)).save('%s_%s.png' % (base, f_))


if '--clean' in sys.argv:
    clean()
else:
    run(make)
