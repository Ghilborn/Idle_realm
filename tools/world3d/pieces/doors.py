"""Door leaves and their frames (stages/stage_2.md, S2-30; GUIDE.md 5.3). S2-17 hangs and swings them.

  w3 blender tools/world3d/pieces/doors.py                    (or: blender -b --python tools/world3d/pieces/doors.py)
Then: "$BLENDER" -b build/world3d/pieces/doors.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces
and for the pictures of doors_look.gd: the same with build/world3d/pieces/doors_walls.blend and build/world3d/doors_walls

A leaf stands with its hinge on x = 0, its middle on z = 0 and its foot just over the floor, and runs to x = its width; a right-hand leaf
(dr_barn_r) runs the other way. A frame stands with the middle of its opening on x = 0, the wall's middle on z = 0. Front is south (z+), the
street or the public side; the leaf swings to the north, into the room, by a turn of + `opens` degrees about up (a right-hand leaf: -).
Both faces are finished. At most 700 triangles a leaf, 1600 a frame (every stone of an arch is a body).
"""
import bpy, json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from setkit.core import BUILD, M, PARTS, R, add, build, material, part, solid
from setkit.build import beam, flat, lathe, obox, plaster, stones, tube
from setkit.models import place, size

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
ZUP = (0, 0, 1)
W, H = .98, 2.09  # a common leaf, in an opening of 1.0 x 2.1
FOOT, T = .050, .040  # over the worn sill; half the thickness of a leaf
BROWN, LEDGE = M.oak.tinted(.56, .57, .64), M.oak.tinted(.33, .305, .325)
OLD, BRACE = M.beam.tinted(.98, 1.0, 1.0), M.beam.tinted(.60, .57, .56)
WALNUT, FIELD = M.table.tinted(.31, .295, .32), M.table.tinted(.43, .415, .445)
COUNTER, SUNK, TOP = M.beam.tinted(.80, .84, .90), M.beam.tinted(.54, .54, .57), M.table.tinted(.86, .73, .61)  # as the owner's bar
FRAME, PEG = M.beam.tinted(.74, .71, .69), M.beam.tinted(.30, .27, .26)
IRON, WORN = M.iron.tinted(.34, .33, .33), M.iron.tinted(.62, .60, .58)
STONES = [m.tinted(*(v * k for v in t)) for m, t in ((M.castle, (1.0, .96, .87)), (M.rough_stone, (1.06, 1.02, .95)), (M.fieldstone, (1.02, 1.03, 1.03))) for k in (.92, 1.08, 1.24)]
CORD = .30  # how high the arch of the stone frame rises over its springs
ROUND = (.25 + CORD ** 2) / (2 * CORD)
MID = 2.10 - ROUND


def shade(mat, k):
    return mat.tinted(*(v * k for v in mat.tint))


def inset(p, c):
    """The outline p (anticlockwise, convex) made smaller by c on every side."""
    p, out = [np.array(q, float) for q in p], []
    for i in range(len(p)):
        a, b, d = p[i - 1], p[i], p[(i + 1) % len(p)]
        u, w = (b - a) / np.linalg.norm(b - a), (d - b) / np.linalg.norm(d - b)
        n1, n2 = np.array((-u[1], u[0])), np.array((-w[1], w[0]))
        k = 1 + n1 @ n2
        out.append(b + (n1 + n2) * c / max(k, .35))
    return out


def slab(p, z0, z1, mat, c=.010, grain='h', back=True, front=True, edge=1.0):
    """An outline in the plane of the door, from z0 to z1, with worn edges c wide. back/front False: that side lies on something.
    grain: 'h' upright, 'x' across, or a direction (x, y); edge: how much darker or lighter the worn edges are."""
    p, q, m, sp = [np.array(v, float) for v in p], inset(p, c), solid(mat), mat.span
    n, ou, ov = len(p), R.random(), R.random()
    rings = ([(q, z0), (p, z0 + c)] if back else [(p, z0)]) + ([(p, z1 - c), (q, z1)] if front else [(p, z1)])
    v = [(x, y, z) for r, z in rings for x, y in r]
    f = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(len(rings) - 1) for i in range(n)]
    f += ([list(range(n))[::-1]] if back else []) + ([[(len(rings) - 1) * n + i for i in range(n)]] if front else [])
    gx, gy = {'h': (0, 1), 'x': (1, 0)}.get(grain, grain) if isinstance(grain, str) else grain
    def at(i, g):  # laid on each side of the block by itself, so that nothing is drawn out long
        q = np.array([v[j] for j in g])
        (x, y, z), (nx, ny, nz) = v[i], np.abs(np.cross(q, np.roll(q, -1, 0)).sum(0))
        if nz >= .6 * max(nx, ny):
            a, b = x * gx + y * gy, y * gx - x * gy
        elif nx > ny:
            a, b = (y, z) if abs(gy) > .5 else (z, y)
        else:
            a, b = (x, z) if abs(gx) > .5 else (z, x)
        return a / sp + ou, b / sp + ov
    if edge != 1.0:
        k = len(rings) - 1
        worn = [j for j in range(k) if (back and j == 0) or (front and j == k - 1)]
        e = solid(shade(mat, edge))
        m = [e if i // n in worn else m for i in range(k * n)] + [m] * (len(f) - k * n)
    add(v, f, [at(i, g) for g in f for i in g], m)


def stone(p, deep, mat=None, c=.022, chip=.045):
    """One dressed stone through the whole wall: corners knocked off, edges rounded, no two faces alike."""
    out = []
    for i in range(len(p)):
        a, b, d = (np.array(p[(i + k) % len(p)], float) for k in (-1, 0, 1))
        k = R.uniform(.35, 1.0) * chip if R.random() < .75 else .012
        la, ld = np.linalg.norm(a - b), np.linalg.norm(d - b)
        out += [b + (a - b) / la * min(k * R.uniform(.6, 1.4), la * .3), b + (d - b) / ld * min(k * R.uniform(.6, 1.4), ld * .3)]
    mat, n, v = mat or R.choice(STONES), len(out), []
    q = inset(out, c)
    for ring, z in ((q, -deep), (out, -deep + c), (out, deep - c), (q, deep)):
        if abs(z) == deep:  # each face leans a little its own way
            mx, my = out[0]
            lx, ly = R.uniform(-.045, .045), R.uniform(-.045, .045)
        v += [(x, y, z + ((x - mx) * lx + (y - my) * ly if abs(z) == deep else 0)) for x, y in ring]
    f = [[k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i] for k in range(3) for i in range(n)] + [list(range(n))[::-1], [3 * n + i for i in range(n)]]
    o, uv = (R.random(), R.random()), []
    for g in f:
        q = np.array([v[i] for i in g])
        nx, ny, nz = np.abs(np.cross(q, np.roll(q, -1, 0)).sum(0))
        for i in g:
            x, y, z = v[i]
            a, b = (x, y) if nz >= .6 * max(nx, ny) else (z, y) if nx > ny else (x, z)
            uv.append((a / mat.span + o[0], b / mat.span + o[1]))
    add(v, f, uv, solid(mat), True)


def core(w, top, foot=FOOT, dark=.22):
    """A dark tongue inside the boards: no light falls through between them."""
    obox((w / 2, (foot + top) / 2, 0), (w - .03, top - foot - .05, .022), M.oak.tinted(dark, dark, dark))


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def boards(w, n, mat, foot=FOOT, top=lambda x: H, x0=.004, thick=T, uneven=.0, c=.015):
    """Upright boards, each from foot to top and each of its own wood, with a groove where two meet."""
    cuts = np.cumsum([0] + [R.uniform(.80, 1.20) for _ in range(n)])
    cuts = x0 + cuts / cuts[-1] * (w - x0)
    tones = [.80, 1.10, .92, 1.0, .86, 1.05]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        d, t, z = R.uniform(0, uneven), R.uniform(0, uneven), R.uniform(-.004, .004)
        slab([(a + .002, foot + d), (b - .002, foot + d), (b - .002, top(b) - t), (a + .002, top(a) - t)], z - thick, z + thick, shade(mat, tones[i % 6]), c, edge=.42)
    return cuts


def nail(x, y, z, s, r=.017, h=.014, mat=WORN):
    e = [(x - r, y, z), (x, y - r, z), (x + r, y, z), (x, y + r, z)]
    m, tip, sp = solid(mat), (x, y, z + h * s), mat.span
    f = [[i, (i + 1) % 4, 4] if s > 0 else [(i + 1) % 4, i, 4] for i in range(4)]
    add(e + [tip], f, [((e + [tip])[i][0] / sp, (e + [tip])[i][1] / sp) for g in f for i in g], m)


def face(p, z, s, up, mat, c=.006, grain='x', edge=1.0):
    """A flat thing lying on the face at z (s: +1 south, -1 north), up thick."""
    slab(p, *((z - .003, z + up) if s > 0 else (z - up, z + .003)), mat, c, grain, back=s < 0, front=s > 0, edge=edge)


def strap(y, long, z, s, h=.095, x0=.0, nails=4):
    """A forged strap hinge: broad at the hinge, a spear at its end, raised, with nail heads; its knuckle stands at x = 0."""
    face([(x0, y - h / 2), (long * .80, y - h * .36), (long * .88, y - h * .46), (long, y), (long * .88, y + h * .46), (long * .80, y + h * .36), (x0, y + h / 2)], z, s, .018, IRON, .007)
    for i in range(nails):
        nail(x0 + .07 + (long * .90 - .07) * i / max(nails - 1, 1), y, z + .018 * s, s)


def ring(x, y, z, s, r=.068):
    """A ring handle 0.15 across on a round plate."""
    p = [(x + .046 * math.cos(t), y + .046 * math.sin(t)) for t in (i * math.tau / 8 + .39 for i in range(8))]
    face(p, z, s, .014, IRON, .006)
    tube([(x + math.sin(t) * r, y - r * .72 + math.cos(t) * r, z + (.030 + .012 * math.cos(t)) * s) for t in (i * math.tau / 10 for i in range(11))], .0115, WORN, 4)


def knuckles(ys, x=.0, z=.0, long=.12, r=.020):
    for y in ys:
        lathe([(r, 0), (r, long)], (x + .004, y - long / 2, z), IRON, 6)


def lay(points, mat, across=False):
    """One flat polygon with its grain upright or across, corners anticlockwise seen from the front."""
    o = (R.random(), R.random())
    add(points, [list(range(len(points)))], [((x if across else y) / mat.span + o[0], ((y if across else x) + z) / mat.span + o[1]) for x, y, z in points], solid(mat))


# ---- the leaves ------------------------------------------------------------------------------------------------------------
def plank():
    """Six oak boards on three ledges and a brace; outside two long straps and a ring."""
    core(W, H)
    cuts = boards(W, 6, BROWN)
    mids = [(a + b) / 2 for a, b in zip(cuts, cuts[1:])]
    for y in (.32, 1.80):
        strap(y, .80, T, 1)
        face(rect(.05, y - .075, W - .05, y + .075), -T, -1, .038, LEDGE, .010)
        for x in mids:
            nail(x, y + R.uniform(-.02, .02), -T - .038, -1, .012, .009)
    u = np.array((W - .20, 1.80 - .32 - .15))
    k = np.array((-u[1], u[0])) / np.linalg.norm(u) * .062
    a, b = np.array((.10, .395)), np.array((W - .10, 1.725))
    face([tuple(a - k), tuple(b - k), tuple(b + k), tuple(a + k)], -T, -1, .034, LEDGE, .010, grain=tuple(u / np.linalg.norm(u)))
    for x in mids[1:]:
        nail(x, 1.06, T, 1, .012, .009)
    ring(W - .155, 1.10, T, 1)
    ring(W - .155, 1.10, -T, -1)


def panel(x0, y0, x1, y1, s, mat, frame):
    """A raised field in a sunk panel with a sloping mould round it."""
    q = lambda i, z: [(x0 + i, y0 + i, z * s), (x1 - i, y0 + i, z * s), (x1 - i, y1 - i, z * s), (x0 + i, y1 - i, z * s)]
    for a, b, m in ((q(-.008, T - .002), q(.026, .012), frame), (q(.026, .012), q(.034, .010), frame), (q(.034, .010), q(.075, .028), mat)):
        for i in range(4):
            j = (i + 1) % 4
            f = [a[i], a[j], b[j], b[i]]
            lay(f if s > 0 else f[::-1], m, i % 2 == 0)
    f = q(.075, .028)
    lay(f if s > 0 else f[::-1], mat)


def panelled():
    """A joiner's door of walnut: stiles, rails, four raised fields, a turned knob over its lock plate."""
    st, mu, rails = .135, .105, ((FOOT, .30), (.92, 1.09), (H - .15, H))
    for x0, x1 in ((.004, st), (W - st, W)):
        slab(rect(x0, FOOT, x1, H), -T, T, shade(WALNUT, R.uniform(.92, 1.08)), .008)
    for y0, y1 in rails:
        slab(rect(st + .001, y0, W - st - .001, y1), -T, T, shade(WALNUT, R.uniform(.92, 1.08)), .008, 'x')
    for (_, a), (b, _) in zip(rails, rails[1:]):
        slab(rect(W / 2 - mu / 2, a + .001, W / 2 + mu / 2, b - .001), -T, T, WALNUT, .008)
        for x0, x1 in ((st, W / 2 - mu / 2), (W / 2 + mu / 2, W - st)):
            for s in (1, -1):
                panel(x0, a, x1, b, s, shade(FIELD, R.uniform(.9, 1.1)), WALNUT)
    old = M.brass.tinted(.80, .68, .52)
    for s in (1, -1):
        face(rect(W - .098, .90, W - .040, 1.14), T * s, s, .008, old, .004)
        lathe([(.022, 0), (.019, .034), (.044, .048), (.047, .070), (.024, .088)], (W - .069, 1.06, (T + .006) * s), old, 7, rx=90 * s)
        face(rect(W - .076, .945, W - .062, .985), (T + .007) * s, s, .003, M.iron.tinted(.05, .05, .05), .001)
    knuckles((.34, 1.06, 1.80), long=.13)


def crown(x):
    """The top of the iron-bound leaf under its arch."""
    return MID + math.sqrt(max((ROUND - .012) ** 2 - (x - .49) ** 2, 0))


def iron():
    """Thick dark boards under an arch, three broad iron bands, studs between them."""
    core(W, 1.86)
    boards(W, 5, M.oak.tinted(.225, .245, .28), top=crown)
    for y, h in ((.30, .105), (1.04, .115), (1.72, .105)):
        for s in (1, -1):
            face(rect(.0, y - h / 2, W - .008, y + h / 2), T * s, s, .018, IRON, .008)
            for i in range(5):
                nail(.09 + .20 * i, y, (T + .018) * s, s, .021, .019)
    for y in (.67, 1.38, 1.93):
        for i in range(5 if y < 1.9 else 3):
            nail(.09 + .20 * i + (.2 if y > 1.9 else 0), y, T, 1, .019, .016)
    face(rect(W - .305, .93, W - .125, 1.15), T + .017, 1, .016, IRON, .007)
    ring(W - .215, 1.08, T + .030, 1)
    ring(W - .215, 1.08, -T - .017, -1)


def barn(way):
    """One wing of the double door. way: 1 the left one, -1 the right one (hinge on its right side)."""
    w, top = .99, 2.34
    before = PARTS['in_dr_barn_l' if way > 0 else 'in_dr_barn_r']
    core(w, top)
    boards(w, 5, OLD, top=lambda x: top, uneven=.022, thick=.032, c=.012)
    z = .032
    for x0, x1 in ((.012, .150), (w - .146, w - .008)):  # a frame lies on the boards, with a brace in each half
        face(rect(x0, .10, x1, top - .05), z, 1, .042, shade(BRACE, R.uniform(.9, 1.1)), .010, 'h')
    for y0, y1 in ((.10, .27), (1.13, 1.30), (top - .22, top - .05)):
        face(rect(.151, y0, w - .147, y1), z, 1, .042, shade(BRACE, R.uniform(.9, 1.1)), .010)
    for y0, y1 in ((.27, 1.13), (top - .22, 1.30)):  # both braces run up or down to the middle of the hinge side
        a, b = np.array((.152, y0)), np.array((w - .148, y1))
        t = .125 if y1 > y0 else -.125
        p = [(a[0], a[1]), (a[0] + .10, a[1]), (b[0], b[1] - t), (b[0], b[1]), (b[0] - .10, b[1]), (a[0], a[1] + t)]
        face(p if y1 > y0 else p[::-1], z, 1, .034, shade(BRACE, .86), .009, grain=tuple((b - a) / np.linalg.norm(b - a)))
    for y in (.185, top - .135):
        strap(y, .80, z + .042, 1, h=.10, nails=3)
        face(rect(.03, y - .08, w - .03, y + .08), -z, -1, .036, BRACE, .010)
        strap(y, .52, -z - .036, -1, h=.09, nails=0)
    face(rect(.03, 1.13, w - .03, 1.30), -z, -1, .036, BRACE, .010)
    for x0, x1 in ((.03, .15), (w - .15, w - .03)):  # the inside is framed and braced as well
        face(rect(x0, .265, x1, 1.13), -z, -1, .034, shade(BRACE, .92), .009, 'h')
        face(rect(x0, 1.30, x1, top - .215), -z, -1, .034, shade(BRACE, .92), .009, 'h')
    for y0, y1 in ((.265, 1.13), (top - .215, 1.30)):
        t = .12 if y1 > y0 else -.12
        p = [(.15, y0), (.24, y0), (w - .15, y1 - t), (w - .15, y1), (w - .24, y1), (.15, y0 + t)]
        g = np.array((w - .3, y1 - y0))
        face(p if y1 > y0 else p[::-1], -z, -1, .028, shade(BRACE, .80), .008, grain=tuple(g / np.linalg.norm(g)))
    for s, d in ((1, z + .042), (-1, z + .036)):
        x = w - .078
        tube([(x, 1.06, d * s), (x, 1.10, (d + .036) * s), (x, 1.33, (d + .036) * s), (x, 1.37, d * s)], .014, IRON, 5)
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
    """Forged bars as thick as a thumb, riveted between flat bands, and a lock as big as a loaf."""
    ys = (FOOT + .07, .58, 1.06, 1.54, 2.01)
    for y in ys:
        for s in (1, -1):
            face(rect(.05, y - .050, W - .05, y + .050), .026 * s, s, .016, IRON, .006)
    for x in (.036, W - .036):
        slab(rect(x - .036 - .030 * (x > .5), FOOT, x + .036, H), -.040, .040, shade(IRON, 1.15), .010)
    xs = [.05 + (W - .10) * (i + 1) / 6 for i in range(5)]
    for x in xs:
        tube([(x, FOOT + .02, 0), (x, H - .02, 0)], .028, shade(WORN, .85), 5, smooth=True)
        for y in ys[1:4]:
            for s in (1, -1):
                nail(x, y, .042 * s, s, .020, .014)
    slab(rect(W - .36, .88, W - .04, 1.22), -.075, .075, shade(IRON, 1.3), .016, 'x')
    for s in (1, -1):
        face(rect(W - .335, .905, W - .065, 1.195), .073 * s, s, .010, shade(IRON, .8), .005)
        face([(W - .20 + .040 * math.cos(t), 1.06 + .040 * math.sin(t)) for t in (i * math.tau / 8 for i in range(8))], .082 * s, s, .010, WORN, .004)
        face(rect(W - .210, 1.015, W - .190, 1.070), .091 * s, s, .003, M.iron.tinted(.04, .04, .04), .001)
    knuckles((.40, 1.70), long=.16, r=.034)


RED, GOLD = M.cloth.tinted(.60, .175, .140), M.cloth.tinted(.62, .47, .26)
ROD, WIDE, FORE = 2.340, 1.28, .222  # the rod stands before the lintel, wider than the opening


def curtain():
    """Heavy cloth gathered at five rings, hanging in deep uneven folds. It is drawn aside, not swung: the game squeezes it towards x = 0."""
    folds, per = 5, 6
    n, rows = folds * per, (FOOT - .012, FOOT + .10, .85, 1.75, ROD - .050)
    cloth, hem = RED, GOLD
    wide = np.array([.80, 1.34, .86, 1.22, .78])
    start = np.concatenate([[0], np.cumsum(wide / wide.sum() * WIDE)])
    deep, sway = (.90, 1.25, .70, 1.15, .85), (.20, .75, -.60, .50, -.30)

    def at(i, k, s):
        j, t = min(i // per, folds - 1), i / per - min(i // per, folds - 1)
        low = 1 - k / 4  # 1 at the hem, 0 at the rings
        a = t * math.tau + sway[j] * low * math.sin(t * math.pi)
        d = (.034 + .070 * low ** .5) * deep[j] * (math.sin(a) + .28 * low * math.sin(2 * a + j))
        x = start[j] + (start[j + 1] - start[j]) * t + (.034 * low + .010) * math.sin(2 * a) * (0 < i < n) + .030 * (1 - low) ** 3 * math.sin(t * math.tau)
        x += .035 * low * math.sin(j * 1.9 + t * 1.5) * (0 < i < n)
        y = rows[k]
        if k == 4:  # held at the ring in the middle of each fold, sagging between them
            y -= .070 * (2 * abs(t - .5)) ** 1.5
        elif k < 2:
            y += .010 * math.cos(a) + .014 * math.sin(i * .37 + 1)
        plain, near = WIDE * i / n, min(1, min(i, n - i) / 4)  # quiet at both ends
        return min(max(plain + (x - plain) * near, .002), WIDE), y, d * (.55 + .45 * near) + .004 * s
    for s in (1, -1):
        v = [at(i, k, s) for k in range(5) for i in range(n + 1)]
        f = [[k * (n + 1) + i, k * (n + 1) + i + 1, (k + 1) * (n + 1) + i + 1, (k + 1) * (n + 1) + i] for k in range(4) for i in range(n)]
        dip = [np.clip(sum(v[k * (n + 1) + i + e][2] for k in range(1, 4) for e in (0, 1)) / 6 * s / .085, -1, 1) for i in range(n)]
        m = []
        for q, g in enumerate(f):  # deep in a fold it is darker, in nine steps
            key = (q < n, round((dip[q % n] + 1) * 4))
            c, k = hem if key[0] else cloth, .34 + .105 * key[1]
            m.append(material('curtain_%d_%d' % key, c.layer, tuple(t * k for t in c.tint)))
        f = f if s > 0 else [q[::-1] for q in f]
        add(v, f, [((q % (n + 1)) / n * 5.2, v[q][1] * 3.4) for g in f for q in g], m, True)
    for j in range(folds):
        x = (start[j] + start[j + 1]) / 2
        tube([(x, ROD - .020 + .046 * math.cos(t), .046 * math.sin(t)) for t in (i * math.tau / 7 for i in range(8))], .011, M.brass.tinted(.66, .55, .42), 3)


def drawn():
    """The curtain when it is open: gathered to a bundle at the side of its rod, held by a cord, falling wide below it."""
    folds, per, tie = 7, 4, 1.02
    n = folds * per
    # height, half the width, middle, how deep the folds are
    rows = ((FOOT - .010, .185, .190, .050), (FOOT + .095, .180, .186, .048), (.55, .150, .165, .040), (tie - .13, .098, .130, .022), (tie, .076, .118, .012),
            (tie + .16, .112, .135, .024), (1.62, .160, .175, .036), (ROD - .055, .180, .195, .030))
    v = []
    for k, (y, half, mid, deep) in enumerate(rows):
        for i in range(n):  # once round the bundle
            a = i / n * math.tau
            w = 1 + deep / half * math.sin(a * folds + .5 * math.sin(a * 2 + 1) + k * .16)
            v.append((mid + half * w * math.cos(a), y + (.016 * math.sin(a * 2 + .6) if k == 0 else 0), half * .60 * w * math.sin(a)))
    f = [[k * n + (i + 1) % n, k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n] for k in range(len(rows) - 1) for i in range(n)]
    m = []
    for q in range(len(f)):
        k, i = divmod(q, n)
        a = (i + .5) / n * math.tau
        g = round((math.sin(a * folds + .5 * math.sin(a * 2 + 1) + (k + .5) * .16) + 1) * 4)
        c, t = GOLD if k == 0 else RED, .40 + .090 * g
        m.append(material('drawn_%d_%d' % (k == 0, g), c.layer, tuple(t * u for u in c.tint)))
    add(v, f, [((q % n) / n * 4.2, v[q][1] * 3.4) for g in f for q in g], m, True)
    cord = [(.118 + .092 * math.cos(t), tie + .012 * math.cos(t), .062 * math.sin(t)) for t in (i * math.tau / 10 for i in range(11))]
    tube(cord, .018, GOLD, 4)
    tube([(.150, tie, .060), (.165, tie - .10, .085), (.160, tie - .24, .088)], [.012, .016, .026], GOLD, 5)
    for j in range(5):
        x = .045 + .072 * j
        tube([(x + .010 * math.sin(t), ROD - .020 + .046 * math.cos(t), .046 * math.sin(t)) for t in (i * math.tau / 6 for i in range(7))], .011, M.brass.tinted(.66, .55, .42), 3)


BAR_W, BAR_H, THICK = .72, 1.165, .058


def arched(x0, y0, x1, y1, s, frame, mat):
    """A sunk panel with a round head in the frame's face, as the counter has them."""
    r, mid, z, n = (x1 - x0) / 2, (x0 + x1) / 2, THICK - .002, 6
    arc = lambda c: [(mid + (r - c) * math.cos(t), y1 - r + (r - c) * math.sin(t)) for t in (math.pi * i / n for i in range(n + 1))]
    line = lambda c: [(x0 + c, y0 + c * 5), (x1 - c, y0 + c * 5)] + arc(c)  # (the foot slopes: a flat ledge would shine in the sun)
    put = lambda p, d, m: lay([(x, y, d * s) for x, y in (p if s > 0 else p[::-1])], m)
    head = arc(0)
    for i in range(n):  # the corners over the round head
        c = (x1, y1) if i < n / 2 else (x0, y1)
        put([head[i], c, head[i + 1]], z, frame)
    e = .009  # the plate reaches under the edges of the wood round it
    for a, b, c, d in ((x0 - e, y0 - e, x0, y1 + e), (x1, y0 - e, x1 + e, y1 + e), (x0, y1, x1, y1 + e), (x0, y0 - e, x1, y0)):
        put(rect(a, b, c, d), z, frame)
    for (c0, d0), (c1, d1), m in (((0, z), (.012, .012), shade(frame, .62)),):
        a, b = line(c0), line(c1)
        for i in range(len(a)):
            j = (i + 1) % len(a)
            q = [(*a[i], d0 * s), (*a[j], d0 * s), (*b[j], d1 * s), (*b[i], d1 * s)]
            lay(q if s > 0 else q[::-1], shade(m, .75) if i == 0 else m, i == 0)
    put(line(.012), .012, mat)
    rim = [(x, y, (THICK + .004) * s) for x, y in arc(-.002)]  # the carved rib round the head, on two small capitals
    tube([(x0, y1 - r - .02, (THICK + .004) * s)] + (rim[::-1]) + [(x1, y1 - r - .02, (THICK + .004) * s)], .014, shade(frame, 1.25), 3)
    for x in (x0, x1):
        obox((x, y1 - r - .03, THICK * s), (.040, .035, .034), shade(frame, 1.25))


def bar():
    """The barkeeper's half door: the counter's own panels under a piece of its worn top. It swings both ways."""
    st, mu, foot, low, high, lid = .078, .056, .070, .225, 1.010, BAR_H - .085
    for x0, x1 in ((.004, st), (BAR_W - st, BAR_W - .004)):
        slab(rect(x0, foot, x1, lid), -THICK, THICK, COUNTER, .008)
    slab(rect(st, foot, BAR_W - st, low), -THICK, THICK, shade(COUNTER, 1.1), .008, 'x')
    slab(rect(st, high, BAR_W - st, lid), -THICK, THICK, shade(COUNTER, .94), .008, 'x')
    slab(rect(BAR_W / 2 - mu / 2, low, BAR_W / 2 + mu / 2, high), -THICK, THICK, COUNTER, .008)
    for s in (1, -1):  # a base board like the counter's
        face(rect(.004, foot - .004, BAR_W - .004, .195), THICK * s, s, .022, shade(COUNTER, 1.2), .010)
    for x0, x1 in ((st, BAR_W / 2 - mu / 2), (BAR_W / 2 + mu / 2, BAR_W - st)):
        for s in (1, -1):
            arched(x0, low, x1, high, s, COUNTER, shade(SUNK, R.uniform(.92, 1.08)))
    slab(rect(.0, lid, BAR_W, BAR_H), -.170, .170, TOP, .012, 'x')
    knuckles((.30, .90), long=.12, r=.024)


# ---- the frames --------------------------------------------------------------------------------------------------------------
def slate(x0, z0, x1, z1, h, dip, mat, n=5, rough=.016, behind=True):
    """A heavy stone in the ground: upright sides, a round worn edge, trodden hollow in its middle. behind False: its back is never seen."""
    c, mid, half = .024, (x0 + x1) / 2, (x1 - x0) / 2
    xs = [(x0, 0), (x0, 1), (x0 + c, 2)] + [(x0 + (x1 - x0) * i / n, 2) for i in range(1, n)] + [(x1 - c, 2), (x1, 1), (x1, 0)]
    zs = ([(z0, 0), (z0, 1)] if behind else []) + [(z0 + c, 2), ((z0 + z1) / 2, 2), (z1 - c, 2), (z1, 1), (z1, 0)]
    front, back = [[R.uniform(-1, 1) * rough for _ in xs] for _ in range(2)]
    ends = [R.uniform(-1, 1) * rough for _ in range(4)]
    for e in (front, back):  # the edge wanders, but the three rows of the edge wander together
        e[0] = e[1] = e[2]
        e[-1] = e[-2] = e[-3]
    corner = {k: R.uniform(.015, .055) for k in ((0, 0), (0, 1), (1, 0), (1, 1))}
    v = []
    for z, up in zs:
        t = (z - z0) / (z1 - z0)
        for i, (x, side) in enumerate(xs):
            k = min(up, side)
            u = (x - x0) / (x1 - x0)
            y = (0, h - c * .8, h - dip * math.exp(-((x - mid) / half * 1.8) ** 2) * (1 if .1 < t < 1.1 else .6))[k]
            dz = front[i] * t + back[i] * (1 - t)
            dx = (ends[0] * t + ends[1] * (1 - t)) * (1 - u) + (ends[2] * t + ends[3] * (1 - t)) * u
            near = (0 if u < .5 else 1, 0 if t < .5 else 1)
            if i in (0, 1, 2, len(xs) - 3, len(xs) - 2, len(xs) - 1) and (t < .2 or t > .8):  # its corners are round
                q = corner[near] * .6
                dx += q if near[0] == 0 else -q
                dz += q if near[1] == 0 else -q
            v.append((x + dx, y, z + dz))
    k = len(xs)
    f = [[j * k + i, (j + 1) * k + i, (j + 1) * k + i + 1, j * k + i + 1] for j in range(len(zs) - 1) for i in range(k - 1)]
    o = (R.random(), R.random())
    add(v, f, [((v[q][0] + v[q][1] * .3) / mat.span + o[0], (v[q][2] - v[q][1]) / mat.span + o[1]) for g in f for q in g], solid(mat), True)


def step(half, deep=.21, out=.32):
    """The sill between the posts, and before it a step of two unequal stones."""
    slate(-half, -deep, half, deep, .042, .014, R.choice(STONES), 3, .006)
    j = R.choice((-1, 1)) * R.uniform(.10, .22)
    a, b = R.sample(STONES, 2)
    slate(-half - .20, deep + .006, j - .008, deep + out, .085, .016, a, 3, .018, False)
    slate(j + .008, deep + .006, half + .20, deep + out - .035, .076, .014, b, 3, .018, False)


def stops(half, high, mat):
    """The strips that the closed leaf strikes against, on the street side."""
    for s in (-1, 1):
        beam((s * (half - .010), .03, T + .030), (s * (half - .010), high, T + .030), .030, .040, mat, sag=0, segs=1, up=ZUP, ends=False)
    beam((-half, high - .010, T + .030), (half, high - .010, T + .030), .040, .030, mat, sag=0, segs=1, ends=False)


def timbers(half, high, w, deep, mat, lintel, over=.16):
    """Hewn posts on stone feet under a heavy lintel, pegged."""
    for s in (-1, 1):
        x = s * (half + w / 2)
        slab(rect(x - w / 2 - .025 * (s < 0) - .004, 0, x + w / 2 + .025 * (s > 0) + .004, .20 + R.uniform(-.02, .02)), -deep / 2 - .025, deep / 2 + .025, R.choice(STONES), .024, 'x')
        beam((x, .19, 0), (x, high + .01, 0), w, deep, shade(mat, R.uniform(.9, 1.06)), sag=0, segs=2, chamfer=.018, up=ZUP)
    e, y0, y1 = half + w + over, high, high + lintel
    p = [(-e + .05, y0 - .004), (-half, y0), (half, y0), (e - .05, y0 + .002), (e, y0 + .06), (e - .012, y1 - .01), (0, y1 + .022), (-e + .008, y1)]
    slab(p, -deep / 2 - .035, deep / 2 + .035, mat, .018, 'x')
    for s in (-1, 1):
        for q in (1, -1):
            for dx, dy in ((-.030, .07), (.030, lintel - .07)):
                face([(s * (half + w / 2) + dx + .016 * math.cos(t), high + dy + .016 * math.sin(t)) for t in (i * math.tau / 6 for i in range(6))], (deep / 2 + .034) * q, q, .012, PEG, .004)


def frame_plank():
    timbers(.5, 2.10, .17, .40, FRAME, .24)
    stops(.5, 2.10, shade(FRAME, .8))
    step(.5)


def frame_panelled():
    """A joiner's frame: moulded posts on plinths, a frieze and a cornice."""
    w, d = .150, .190
    for s in (-1, 1):
        a, b = sorted((s * .5, s * (.5 + w)))
        slab(rect(a, .27, b, 2.10), -d, d, WALNUT, .010)
        a1, b1 = sorted((s * (.5 + w - .062), s * (.5 + w + .012)))
        for q in (1, -1):
            face(rect(a1, .27, b1, 2.10), d * q, q, .026, shade(WALNUT, 1.25), .011, 'h')
        a, b = sorted((s * .492, s * (.5 + w + .030)))
        slab(rect(a, 0, b, .28), -d - .040, d + .040, shade(WALNUT, .9), .016, 'x')
    e = .5 + w
    slab(rect(-e, 2.10, e, 2.27), -d, d, WALNUT, .010, 'x')
    for q in (1, -1):
        face(rect(-e - .012, 2.10, e + .012, 2.155), d * q, q, .026, shade(WALNUT, 1.25), .011)
    slab(rect(-e - .035, 2.27, e + .035, 2.325), -d - .045, d + .045, shade(WALNUT, 1.15), .014, 'x')
    slab(rect(-e - .080, 2.325, e + .080, 2.385), -d - .090, d + .090, shade(WALNUT, 1.3), .020, 'x')
    stops(.5, 2.10, shade(WALNUT, .8))
    step(.5)


BED = M.mortar.tinted(.36, .33, .29)  # the mortar behind the stones


def jambs(high, deep=.20):
    """Corner stones on both sides of an opening, long and short in turn, but no two of one size."""
    for s in (-1, 1):
        y, i, long = 0, 0, s > 0
        obox((s * .600, high / 2, 0), (.15, high, deep * 2 - .07), BED)
        while y < high - .02:
            h = R.uniform(.34, .46) if R.random() < .35 else R.uniform(.20, .31)
            h = high - y if high - y - h < .19 else h
            w = R.uniform(.34, .47) if long else R.uniform(.19, .29)
            a, b = sorted((s * (.5 + R.uniform(-.002, .006)), s * (.5 + w)))
            t = R.uniform(-.010, .010)
            stone([(a, y + .005), (b, y + .005 + t * (y > 0)), (b, y + h - .005), (a, y + h - .005 + t)], deep + R.uniform(-.018, .026), chip=.050 if h > .3 else .036)
            y, i, long = y + h, i + 1, (not long) if R.random() < .85 else long


def frame_iron():
    """Dressed stone: long and short corner stones, an arch with a keystone that stands out, a hollow step."""
    spring = 2.10 - CORD
    jambs(spring)
    at = lambda r, a: (r * math.cos(a), MID + r * math.sin(a))
    low = math.asin((spring - MID) / ROUND)
    key, out = .17, ROUND + .27
    cuts = []
    for n in (3, 3):  # the stones of each side differ in width, but both sides weigh the same
        w = np.array([R.uniform(.88, 1.14) for _ in range(n)])
        cuts.append(low + np.concatenate([[0], np.cumsum(w / w.sum())]) * (math.pi / 2 - key - low))
    for side, c in zip((1, -1), cuts):
        put = lambda p: p if side > 0 else [(-x, y) for x, y in p][::-1]
        for i in range(3):
            a, b, o = c[i] + (.006 if i else 0), c[i + 1] - .006, out + R.uniform(-.012, .012)
            p = [at(ROUND, a), at(o, a), at(o + R.uniform(-.01, .01), (a + b) / 2), at(o, b), at(ROUND, b)]
            if i == 0:  # it sits level on the corner stones
                p = [(.5, spring + .005), (.5 + .26, spring + .005)] + p[2:]
            stone(put(p), .20 + R.uniform(-.008, .012), chip=.022)
            a, b = c[i], c[i + 1]
            for z in (.165, -.165):
                q = put([at(ROUND + .015, a), at(out - .05, a), at(out - .05, b), at(ROUND + .015, b)])
                lay([(x, y, z) for x, y in (q if z > 0 else q[::-1])], BED)
    e = math.pi / 2
    stone([at(ROUND - .035, e - key * .82), at(out + .085, e - key * 1.02), at(out + .085, e + key * 1.02), at(ROUND - .035, e + key * .82)], .255, STONES[4], chip=.03)
    step(.5)
    for y in (.30, 1.72):  # the pins it hangs on
        obox((-.505, y, 0), (.035, .16, .10), IRON)


def frame_barn():
    """Two trunks of posts and a lintel as thick as a man."""
    timbers(1.0, 2.40, .22, .44, FRAME, .30, over=.22)


def frame_grille():
    """The same corner stones under a flat arch of three: two leaning stones and a keystone. The iron sits in it."""
    jambs(2.10)
    obox((0, 2.27, 0), (1.36, .24, .32), BED)
    for s, w, h in ((-1, .80, 2.45), (1, .75, 2.43)):
        p = [(.105, 2.105), (w, 2.105), (w - .015, h), (.215, h + .015)]
        stone(p if s > 0 else [(-x, y) for x, y in p][::-1], .215 + R.uniform(-.01, .01), chip=.055)
    stone([(-.095, 2.085), (.095, 2.085), (.213, 2.50), (-.213, 2.50)], .262, STONES[4], chip=.03)
    slate(-.5, -.20, .5, .20, .038, .014, R.choice(STONES))
    slab(rect(-.5, 2.085, .5, 2.11), -.042, .042, IRON, .004, 'x')
    for y in (.40, 1.70):  # the pins it hangs on
        obox((-.505, y, 0), (.035, .20, .10), IRON)


def frame_curtain():
    """A plain hewn frame, before its lintel an iron rod on two hooks with turned ends."""
    timbers(.5, 2.10, .15, .30, FRAME, .31, over=.16)
    end = WIDE / 2 + .07
    tube([(-end, ROD, FORE), (0, ROD - .006, FORE), (end, ROD, FORE)], .017, WORN, 7)
    for s in (-1, 1):
        lathe([(.017, 0), (.036, .012), (.042, .036), (.030, .060), (.010, .072)], (s * end, ROD, FORE), WORN, 7, rz=-90 * s)
        x = s * (WIDE / 2 + .025)
        tube([(x, ROD + .04, .17), (x, ROD - .035, .195), (x, ROD - .030, FORE), (x, ROD + .015, FORE + .032)], .012, IRON, 5)
        face(rect(x - .025, ROD - .02, x + .025, ROD + .07), .184, 1, .012, IRON, .004)


def frame_bar():
    """Two square posts of the counter's own wood, no higher than its top."""
    for x in (-.43, .43):
        slab(rect(x - .055, .13, x + .055, BAR_H - .080), -.066, .066, COUNTER, .012)
        slab(rect(x - .068, 0, x + .068, .14), -.080, .080, shade(COUNTER, .85), .014, 'x')
        slab(rect(x - .068, BAR_H - .090, x + .068, BAR_H - .006), -.170, .170, TOP, .014, 'x')


# kind: leaves, frame, what the game must know.  hinges: where each leaf's x = 0 sits in the frame's space. opening: what one walks through.
# drawn: the mesh that takes the leaf's place once a curtain is open, at the same hinge, not squeezed.
# hole: what to cut out of the wall; the frame is larger than that everywhere, so the wall runs into it.
KINDS = {
    'plank': dict(leaves={'': plank}, frame=frame_plank, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], hole=[1.12, 2.2], moves='swing', opens=90, seconds=.55, light=.06),
    'panelled': dict(leaves={'': panelled}, frame=frame_panelled, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], hole=[1.12, 2.2], moves='swing', opens=90, seconds=.60, light=.02),
    'iron': dict(leaves={'': iron}, frame=frame_iron, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], hole=[1.12, 2.15], moves='swing', opens=90, seconds=.95, light=.0),
    'barn': dict(leaves={'_l': lambda: barn(1), '_r': lambda: barn(-1)}, frame=frame_barn, hinges=[[-.995, 0, 0], [.995, 0, 0]], opening=[2.0, 2.4], hole=[2.2, 2.5], moves='swing', opens=90, seconds=1.1, light=.10),
    'grille': dict(leaves={'': grille}, frame=frame_grille, hinges=[[-.49, 0, 0]], opening=[1.0, 2.1], hole=[1.12, 2.2], moves='swing', opens=90, seconds=.80, light=.85),
    'curtain': dict(leaves={'': curtain}, drawn=drawn, frame=frame_curtain, hinges=[[-WIDE / 2, 0, FORE]], opening=[1.0, 2.1], hole=[1.12, 2.18], moves='draw', opens=.24, seconds=.70, light=.20),
    'bar': dict(leaves={'': bar}, frame=frame_bar, hinges=[[-.36, 0, 0]], opening=[.75, 1.2], moves='swing', opens=85, seconds=.40, light=.55, both_ways=True),
}


# ---- walls for the pictures (never in the game) ----------------------------------------------------------------------------------
def sides(half, high, a, b, top):
    """The three fields of a wall round its hole: (from x, foot, to x, head)."""
    return (a, 0, -half, high), (half, 0, b, high), (a, high, b, top)


def tone(u, v):
    return .72 + .36 * ((math.sin(u * 91.7 + v * 47.3) * 4375.5) % 1)


def masonry(fields, z, mat, size_=(.42, .24), depth=.05, end=None):
    """Real stones on both faces of the wall."""
    for x0, y0, x1, y1 in fields:
        for s in (1, -1):
            stones((x0 if s > 0 else x1, y0, z * s), (s, 0, 0), (0, 1, 0), x1 - x0, y1 - y0, mat, size_, depth, .020, skew=.02, tone=tone)
    if end:
        stones((end[0], 0, z), (0, 0, -1), (0, 1, 0), 2 * z, end[1], mat, (.3, size_[1]), depth * .6, .020, skew=.02, tone=tone)


def wall_timber(half, high):
    """Plaster between posts on a stone footing, both faces, with a hole for the frame."""
    a, b, top = -half - .85, half + .85, 2.95
    k = PARTS['in_' + _wall[0]]
    for turn in (1, -1):
        n = len(k.v)
        plaster('z', .09, a, b, .0, top, M.plaster, holes=((-half, half, .0, high),))
        if turn < 0:
            for v in k.v[n:]:
                v[:, 0] *= -1
                v[:, 2] *= -1
    masonry([(a, 0, -half, .46), (half, 0, b, .46)], .10, M.fieldstone.tinted(.92, .90, .87), (.36, .22), .045, end=(b, .46))
    for x in (a, b):
        beam((x, .44, 0), (x, top, 0), .20, .28, FRAME, sag=0, up=ZUP)
    beam((a - .12, top - .05, 0), (b + .12, top - .05, 0), .30, .22, FRAME, sag=.004)
    for x0, x1 in ((a, -half - .02), (half + .02, b)):
        beam((x0, .51, 0), (x1, .51, 0), .27, .11, FRAME, sag=0)
        beam((x0, 1.52, 0), (x1, 1.52, 0), .24, .13, FRAME, sag=0)


def wall_stone(half, high):
    a, b, top = -half - .85, half + .85, 2.95
    masonry(sides(half, high, a, b, top), .11, M.fieldstone.tinted(.90, .88, .85), end=(b, top))
    x = a - .03
    while x < b:
        w = R.uniform(.45, .7)
        w = b + .05 - x if b - x - w < .3 else w
        slab(rect(x + .004, top, min(x + w, b + .05) - .004, top + R.uniform(.09, .12)), -.20, .20, R.choice(STONES), .016, 'x')
        x += w


BACK = -.20  # the door stands near the counter's front


def counter(half, high):
    """The tavern's own counter on both sides of its door."""
    w, _, deep = size('bar_straight')
    for s in (-1, 1):
        place('bar_straight', s * (half + .11 + w / 2), 0, BACK)
        for i in range(3):
            x = sorted((s * (half + .10), s * (half + .13 + w)))
            beam((x[0], 1.125, BACK + deep / 2 + .12 - (i + .5) * .29), (x[1], 1.125, BACK + deep / 2 + .12 - (i + .5) * .29), .284, .075, M.table.tinted(*((1.0, .84, .7), (.92, .78, .66), (1.06, .9, .74))[i]), sag=0)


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
        w = o.modifiers.new('flat', 'WEIGHTED_NORMAL')  # a flat face stays flat, only its worn edge turns the light
        w.mode, w.weight, w.keep_sharp = 'FACE_AREA', 100, True
        n = sum(len(f) - 2 for f in p.f)
        sizes[name[3:]] = ([round(max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box), 2) for k in (0, 2, 1)], n)
    return sizes


def main():
    clean()
    about = {}
    for k, d in KINDS.items():
        for end, make in {**d['leaves'], '_frame': d['frame'], **({'_drawn': d['drawn']} if 'drawn' in d else {})}.items():
            R.seed('dr_' + k + end)
            with part('in_dr_' + k + end):
                make()
    sizes = pieces()
    for k, d in KINDS.items():
        leaves = ['dr_' + k + e for e in d['leaves']]
        about[k] = {'leaves': leaves, 'frame': 'dr_%s_frame' % k, 'size': sizes[leaves[0]][0], **{q: v for q, v in d.items() if q not in ('leaves', 'frame', 'drawn')}, **({'drawn': 'dr_%s_drawn' % k} if 'drawn' in d else {}), 'array': 'library'}
    over = {i: n for i, (_, n) in sizes.items() if n > (1600 if i.endswith('_frame') else 700)}
    print('DOORS', {i: n for i, (_, n) in sizes.items()}, 'TOO MANY %s' % over if over else 'OK', flush=True)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'doors.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in about.items()) + '\n}\n')
    save('doors.blend')
    clean()
    for k, d in KINDS.items():
        half, high = [v / (2 - i) for i, v in enumerate(d.get('hole', (.75, 1.2)))]
        for kind, make in (('timber', wall_timber), ('stone', wall_stone)):
            _wall[0] = 'wall_%s_%s' % (kind, k)
            R.seed(_wall[0])
            with part('in_' + _wall[0]):
                (counter if k == 'bar' else make)(half, high)
    pieces()
    save('doors_walls.blend')


if __name__ == '__main__':
    main()
