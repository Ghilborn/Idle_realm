"""Door leaves and their frames (stages/stage_2.md, S2-30; GUIDE.md 5.3). S2-17 hangs and swings them.

  w3 blender tools/world3d/pieces/doors.py                    (or: blender -b --python tools/world3d/pieces/doors.py)
Then: "$BLENDER" -b build/world3d/pieces/doors.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces
and for the pictures of doors_look.gd: the same with build/world3d/pieces/doors_walls.blend and build/world3d/doors_walls

A leaf stands with its hinge on x = 0, its middle on z = 0 and its foot just over the floor, and runs to x = its width; a right-hand leaf
(dr_barn_r) runs the other way. A frame stands with the middle of its opening on x = 0, the wall's middle on z = 0. Front is south (z+), the
street or the public side; the leaf swings to the north, into the room, by a turn of + `opens` degrees about up (a right-hand leaf: -).
Both faces are finished. At most 300 triangles each.
"""
import bpy, json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from setkit.core import BUILD, M, PARTS, R, add, build, part, solid
from setkit.build import beam, flat, obox, stones, plaster, tube

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
ZUP = (0, 0, 1)
W, H = .98, 2.08  # a common leaf, in an opening of 1.0 x 2.1
FOOT = .025
OAK, RAIL, DARK, IRON = M.oak.tinted(1.0, .78, .56), M.oak.tinted(.64, .47, .33), M.oak.tinted(.60, .47, .37), M.iron.tinted(.62, .58, .55)
FRAME = M.beam


def boards(w, top, n, mat, thick=.05, foot=FOOT, x0=.008, bow=None, uneven=.022, crack=.004):
    """Upright boards of different widths and lengths, `crack` apart."""
    cuts = np.cumsum([0] + [R.uniform(.82, 1.18) for _ in range(n)])
    cuts = x0 + cuts / cuts[-1] * (w - x0)
    for a, b in zip(cuts, cuts[1:]):
        m = (a + b) / 2
        t = top - R.uniform(0, uneven) - (bow(m / w) if bow else 0)
        beam((m, foot + R.uniform(0, uneven), R.uniform(-.004, .004)), (m, t, R.uniform(-.004, .004)), b - a - crack, thick, mat, sag=0, up=ZUP)


def strap(y, long, z, mat=IRON, h=.055):
    """A strap hinge that ends in a point; z: which face."""
    s = 1 if z > 0 else -1
    a, b = z - .008 * s, z + .010 * s
    e = [(0, y - h / 2), (long * .82, y - h * .34), (long, y), (long * .82, y + h * .34), (0, y + h / 2)]
    front = [(x, q, b) for x, q in e]
    flat(front if s > 0 else front[::-1], mat)
    for (x0, y0), (x1, y1) in zip(e, e[1:]):
        q = [(x0, y0, a), (x1, y1, a), (x1, y1, b), (x0, y0, b)]
        flat(q if s > 0 else q[::-1], mat)


def pull(x, y, z, mat=IRON, r=.055):
    """A ring on a plate."""
    s = 1 if z > 0 else -1
    obox((x, y + .03, z + .004 * s), (.06, .13, .016), mat)
    tube([(x + math.sin(t) * r * .8, y - r * .75 + math.cos(t) * r, z + .026 * s) for t in (i * math.tau / 7 for i in range(8))], .009, mat, 3)


# ---- the leaves ------------------------------------------------------------------------------------------------------------
def plank():
    boards(W, H, 5, OAK)
    for y in (.34, 1.72):
        beam((.05, y, -.040), (W - .05, y + R.uniform(-.01, .01), -.040), .035, .13, RAIL, sag=0)
        strap(y, .74, .032)
    beam((.10, .42, -.040), (W - .12, 1.63, -.040), .032, .11, RAIL, sag=0)
    pull(W - .11, 1.04, .028)
    pull(W - .11, 1.04, -.028)


def panelled():
    fine, inner = M.table.tinted(.80, .56, .40), M.table.tinted(.92, .66, .47)
    for x in (.065, W / 2, W - .065):
        beam((x, FOOT, 0), (x, H, 0), .115 if x != W / 2 else .09, .058, fine, sag=0, up=ZUP)
    for y, h in ((FOOT + .10, .20), (.86, .13), (H - .065, .13)):
        beam((.12, y, 0), (W - .12, y, 0), .056, h, fine, sag=0)
    for x0, x1 in ((.12, W / 2 - .042), (W / 2 + .042, W - .12)):
        for y0, y1 in ((FOOT + .185, .81), (.91, H - .115)):
            q = lambda i, z: [(x0 + i, y0 + i, z), (x1 - i, y0 + i, z), (x1 - i, y1 - i, z), (x0 + i, y1 - i, z)]
            for s in (1, -1):  # a raised field with sloping sides
                a, b = q(0, .008 * s), q(.055, .024 * s)
                for i in range(4):
                    j = (i + 1) % 4
                    f = [a[i], a[j], b[j], b[i]]
                    flat(f if s > 0 else f[::-1], inner)
                flat(b if s > 0 else b[::-1], inner)
    for s in (1, -1):
        obox((W - .065, 1.02, .034 * s), (.05, .17, .012), M.brass)
        obox((W - .065, 1.05, .062 * s), (.045, .045, .05), M.brass, rz=45)
        obox((W / 2, FOOT + .10, .032 * s), (W - .10, .15, .010), M.brass.tinted(.8, .72, .6))


def iron():
    boards(W, H, 4, DARK.tinted(.52, .40, .31), thick=.064, crack=.002)
    bands = (.26, 1.06, 1.86)
    for y in bands:
        for s in (1, -1):
            obox((W / 2, y + R.uniform(-.006, .006), .038 * s), (W - .015, .095, .014), IRON)
    for s in (1, -1):
        obox((W - .035, 1.06, .036 * s), (.055, 2.0, .012), IRON)
        for y in bands:  # the heads of the nails
            for x in (.15, .43, .71):
                c, e = (x, y, .062 * s), .021
                p = [(x - e, y, .044 * s), (x, y - e, .044 * s), (x + e, y, .044 * s), (x, y + e, .044 * s)]
                for i in range(0, 4):
                    f = [p[i], p[(i + 1) % 4], c]
                    flat(f if s > 0 else f[::-1], IRON)
    obox((W - .13, 1.09, .046), (.13, .19, .022), IRON)
    pull(W - .13, 1.10, -.040)


def barn(way):
    """One wing of the double door. way: 1 the left one, -1 the right one (hinge on its right side)."""
    w, top = .99, 2.34
    before = PARTS['in_dr_barn_l' if way > 0 else 'in_dr_barn_r']
    boards(w, top, 5, M.planks_old.tinted(.92, .76, .60), uneven=.045, crack=.004)
    for y in (.30, 1.18, 2.08):
        beam((.03, y, .042), (w - .03, y, .042), .036, .15, RAIL, sag=0)
    beam((.10, .39, .040), (w - .09, 1.09, .040), .032, .12, RAIL, sag=0)
    beam((.10, 1.99, .040), (w - .09, 1.27, .040), .032, .12, RAIL, sag=0)
    for y in (.30, 2.08):
        strap(y, .80, -.032, h=.07)
        strap(y, .46, .064, h=.07)
    pull(w - .10, 1.18, .064)
    beam((w - .10, 1.00, -.050), (w - .10, 1.36, -.050), .035, .035, IRON, sag=0, up=ZUP)
    if way < 0:  # the mirror image: x changes its sign, the faces their direction
        for v in before.v:
            v[:, 0] *= -1
        k, uv = 0, []
        for i, f in enumerate(before.f):
            before.f[i] = f[::-1]
            uv += before.uv[k:k + len(f)][::-1]
            k += len(f)
        before.uv[:] = uv


def grille():
    for y in (.10, .72, 1.34, 2.02):
        obox((W / 2, y, 0), (W, .065, .022), IRON)
    for x in (.022, W - .022):
        obox((x, H / 2 + .012, 0), (.045, H - .03, .034), IRON)
    for i in range(6):
        x = .045 + (W - .09) * (i + 1) / 7
        tube([(x, FOOT, 0), (x + R.uniform(-.006, .006), 1.05, R.uniform(-.004, .004)), (x, H, 0)], .015, IRON, 6, smooth=False)
    obox((W - .12, 1.06, 0), (.17, .22, .070), IRON.tinted(.50, .45, .42))
    for s in (1, -1):
        obox((W - .12, 1.05, .037 * s), (.030, .055, .006), M.brass)


def curtain():
    """Hangs over its rod and is drawn aside, not swung: the game squeezes it towards x = 0."""
    n, rows = 18, (FOOT + .01, .75, 1.45, 2.075)
    cloth, hem = M.cloth.tinted(.62, .20, .14), M.cloth.tinted(.80, .58, .26)
    fold = lambda i, k: (.050 + .022 * (2 - min(k, 2)) / 2) * math.sin(i * math.pi / 1.5 + .5 * math.sin(i * .9)) * (1.0 - .35 * (k == 3))
    for s in (1, -1):
        v = [(W * i / n, y + (.012 * math.sin(i * 1.7) if k == 0 else 0), fold(i, k) + .006 * s) for k, y in enumerate(rows) for i in range(n + 1)]
        f = [[k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i] for k in range(3) for i in range(n)]
        if s < 0:
            f = [q[::-1] for q in f]
        add(v, f, [(v[q][0] * 1.4, v[q][1]) for g in f for q in g], solid(cloth), True)
    for s in (1, -1):  # a border along the foot
        v = [(W * i / n, y + .012 * math.sin(i * 1.7), fold(i, 0) + .010 * s) for y in (rows[0] + .05, rows[0] + .13) for i in range(0, n + 1)]
        f = [[i, i + 1, n + 2 + i, n + 1 + i] for i in range(n)]
        if s < 0:
            f = [q[::-1] for q in f]
        add(v, f, [(v[q][0], v[q][1]) for g in f for q in g], solid(hem), True)


BAR_W, BAR_H = .72, 1.12


def bar():
    """The barkeeper's door in the line of the counter: as high as the counter, its top cut to a shallow bow, daylight under it."""
    boards(BAR_W, BAR_H, 6, OAK, thick=.045, foot=.18, bow=lambda t: .10 * math.sin(math.pi * t), uneven=.010, crack=.006)
    for s in (1, -1):
        for y in (.32, .84):
            beam((.02, y, .040 * s), (BAR_W - .02, y, .040 * s), .035, .10, RAIL, sag=0)
            obox((.17, y, .064 * s), (.33, .05, .014), M.brass)
        beam((.08, .39, .036 * s), (BAR_W - .08, .77, .036 * s), .028, .09, RAIL, sag=0)
        tube([(BAR_W - .10, .66, .055 * s), (BAR_W - .10, .60, .105 * s), (BAR_W - .10, .54, .055 * s)], .013, M.brass, 4)


# ---- the frames --------------------------------------------------------------------------------------------------------------
def posts(half, high, w, deep, mat, lintel=None, over=.12, sill=None, segs=2):
    for s in (-1, 1):
        beam((s * (half + w / 2), 0, 0), (s * (half + w / 2), high + .01, 0), w, deep, mat, sag=0, segs=segs, up=ZUP)
    beam((-half - w - over, high + (lintel or w) / 2, 0), (half + w + over, high + (lintel or w) / 2, 0), deep + .03, lintel or w, mat, sag=.006, segs=3)
    if sill:
        beam((-half, .010, 0), (half, .010, 0), deep + .06, .030, sill, sag=0)


def frame_plank():
    posts(.5, 2.10, .15, .36, FRAME, .20, sill=M.rough_stone)


def frame_panelled():
    fine = M.table.tinted(.66, .46, .33)
    posts(.5, 2.10, .13, .34, fine, .14, over=.02, sill=M.rough_stone.tinted(.9, .86, .8), segs=1)
    for s in (1, -1):
        beam((-.72, 2.27, .17 * s), (.72, 2.27, .17 * s), .10, .07, fine, sag=0)
        for x in (-.565, .565):
            obox((x, .14, .17 * s), (.17, .28, .05), fine)
            obox((x, 2.13, .17 * s), (.17, .13, .05), fine)


def frame_iron():
    """Dressed stone, iron at the hinges."""
    stone = M.castle.tinted(.92, .88, .82)
    for s in (-1, 1):
        for i, (h, d) in enumerate(((.44, .06), (.38, 0), (.45, .07), (.40, .01), (.43, .05))):
            y = sum((.44, .38, .45, .40, .43)[:i])
            obox((s * (.61 + d / 2), y + h / 2, 0), (.22 + d, h - .012, .38 + R.uniform(-.015, .015)), stone)
    for i in range(5):  # a flat arch: a keystone and two beside it on each side
        x = (i - 2) * .30
        obox((x, 2.28 + (.03 if i == 2 else 0), 0), (.29, .36 + (.06 if i == 2 else 0), .39), stone, rz=-4 * (i - 2), taper=1.10)
    beam((-.5, .012, 0), (.5, .012, 0), .42, .034, stone, sag=0)
    for y in (.26, 1.86):
        obox((-.505, y, -.02), (.03, .15, .12), IRON)


def frame_barn():
    posts(1.0, 2.38, .20, .38, FRAME, .26, over=.22)
    for s in (-1, 1):
        beam((s * 1.12, 1.92, .0), (s * .72, 2.42, .0), .13, .14, FRAME, sag=0, up=ZUP)


def frame_grille():
    for x in (-.52, .52):
        obox((x, 1.05, 0), (.045, 2.12, .10), IRON)
        for y in (.30, 1.05, 1.80):
            obox((x * 1.09, y, 0), (.11, .07, .07), IRON)
    obox((0, 2.125, 0), (1.085, .045, .10), IRON)
    obox((0, .010, 0), (1.0, .020, .10), IRON)


def frame_curtain():
    posts(.5, 2.10, .12, .34, FRAME, .13, over=.04)
    tube([(-.5, 2.02, 0), (.5, 2.02, 0)], .018, M.brass.tinted(.8, .7, .55), 6)


def frame_bar():
    """Two posts with brass caps; the counter meets them on both sides."""
    for x in (-.43, .43):
        beam((x, 0, 0), (x, 1.24, 0), .11, .11, FRAME, sag=0, segs=1, up=ZUP)
        obox((x, 1.265, 0), (.15, .07, .15), M.brass, taper=.55)


# kind: leaves, frame, what the game must know.  hinges: where each leaf's x = 0 sits in the frame's space.
KINDS = {
    'plank': dict(leaves={'': plank}, frame=frame_plank, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], moves='swing', opens=90, seconds=.55, light=.06),
    'panelled': dict(leaves={'': panelled}, frame=frame_panelled, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], moves='swing', opens=90, seconds=.60, light=.02),
    'iron': dict(leaves={'': iron}, frame=frame_iron, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], moves='swing', opens=90, seconds=.95, light=.0),
    'barn': dict(leaves={'_l': lambda: barn(1), '_r': lambda: barn(-1)}, frame=frame_barn, hinges=[[-.995, 0, 0], [.995, 0, 0]], opening=[2.0, 2.38], moves='swing', opens=90, seconds=1.1, light=.10),
    'grille': dict(leaves={'': grille}, frame=frame_grille, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], moves='swing', opens=90, seconds=.80, light=.85),
    'curtain': dict(leaves={'': curtain}, frame=frame_curtain, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], moves='draw', opens=.24, seconds=.70, light=.20),
    'bar': dict(leaves={'': bar}, frame=frame_bar, hinges=[[-.36, 0, 0]], opening=[.75, 1.24], moves='swing', opens=85, seconds=.40, light=.55, both_ways=True),
}


# ---- walls for the pictures (never in the game) ----------------------------------------------------------------------------------
def wall_timber(half, high):
    """A piece of plaster wall between posts, both faces, with an opening for the frame."""
    a, b, top = -half - .75, half + .75, 2.95
    for z, turn in ((.09, 1), (-.09, -1)):
        k = PARTS['in_' + _wall[0]]
        n = len(k.v)
        plaster('z', .09, a, b, .0, top, M.plaster, holes=((-half, half, .0, high),))
        if turn < 0:
            for v in k.v[n:]:
                v[:, 0] *= -1
                v[:, 2] *= -1
    for x in (a, b):
        beam((x, 0, 0), (x, top, 0), .18, .26, FRAME, sag=0, up=ZUP)
    beam((a, top - .05, 0), (b, top - .05, 0), .28, .20, FRAME, sag=.004)
    for x0, x1 in ((a, -half - .1), (half + .1, b)):
        beam((x0, 1.25, 0), (x1, 1.25, 0), .24, .13, FRAME, sag=0)
        beam((x0 + .06, .12, 0), (x1 - .02, 1.18, 0), .23, .12, FRAME, sag=.01, up=ZUP)


def wall_stone(half, high):
    a, b, top = -half - .75, half + .75, 2.95
    hole = lambda u, v: abs(u + a) < half + (.10 if half < .7 and high > 2.13 else .03) and v < high + (.10 if high > 2.13 else .02)
    for s in (1, -1):
        stones((a * s, 0, .11 * s), (s, 0, 0), (0, 1, 0), b - a, top, M.fieldstone, hole=hole)
    obox(((a + b) / 2, top + .03, 0), (b - a + .06, .10, .34), M.rough_stone)
    for x in (a, b):
        obox((x, top / 2, 0), (.03, top, .24), M.fieldstone)


def counter(half, high):
    """The bar on both sides of its door."""
    for s in (-1, 1):
        obox((s * (half + .60), .53, 0), (.95, 1.06, .44), RAIL)
        beam((s * (half + .10), 1.10, .04), (s * (half + 1.12), 1.10, .04), .62, .07, M.table, sag=0)
        for x in (.32, .62, .92):
            obox((s * (half + x), .55, .23), (.24, .72, .03), OAK)


_wall = ['']


def save(name):
    out = os.path.join(BUILD, 'pieces', name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


def clean():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    PARTS.clear()


def pieces():
    sizes = {}
    for name, p in list(PARTS.items()):
        o = build(p)
        o.users_collection[0].name = 'piece_' + name[3:]
        n = sum(len(f) - 2 for f in p.f)
        sizes[name[3:]] = ([round(max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box), 2) for k in (0, 2, 1)], n)
    return sizes


def main():
    clean()
    about = {}
    for k, d in KINDS.items():
        for end, make in {**d['leaves'], '_frame': d['frame']}.items():
            R.seed('dr_' + k + end)
            with part('in_dr_' + k + end):
                make()
    sizes = pieces()
    for k, d in KINDS.items():
        leaves = ['dr_' + k + e for e in d['leaves']]
        about[k] = {'leaves': leaves, 'frame': 'dr_%s_frame' % k, 'size': sizes[leaves[0]][0], **{q: v for q, v in d.items() if q not in ('leaves', 'frame')}, 'array': 'library'}
    over = {i: n for i, (_, n) in sizes.items() if n > 300}
    print('DOORS', {i: n for i, (_, n) in sizes.items()}, 'TOO MANY %s' % over if over else 'OK', flush=True)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'doors.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in about.items()) + '\n}\n')
    save('doors.blend')
    clean()
    for k, d in KINDS.items():
        half, high = d['opening'][0] / 2 + {'iron': .20, 'barn': .10, 'grille': .01, 'bar': .12}.get(k, .07), d['opening'][1] + {'iron': .16, 'grille': .02}.get(k, .06)
        for kind, make in (('timber', wall_timber), ('stone', wall_stone)):
            _wall[0] = 'wall_%s_%s' % (kind, k)
            R.seed(_wall[0])
            with part('in_' + _wall[0]):
                (counter if k == 'bar' else make)(half, high)
    pieces()
    save('doors_walls.blend')


main()
