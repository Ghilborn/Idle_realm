"""What makes a house of clay a house of the desert (S5-30): things that hang on, lean at or stand on the approved adobe houses, which stay as they are.
A box of lattice before an upper window, a shade of striped linen over a door or a stall, rugs and reed on the wall, a painted door, horns on the
corners of the roof, a crest over the door, a small dome, a lamp of pierced brass, and the walls and gate of a court.

  w3 blender tools/world3d/kit/desert_kit.py [-- --only=ds_dome,ds_vault]     writes build/world3d/kit/desert.blend
  then bake_piece.py on it, out to assets/world3d/kit

Materials, colours and ways of making are those of the adobe houses (adobe_house.py). Axes as there: x along the wall, h up, z out of it; for a wall
z = 0 is the border of its cell and FACE the wall's face; what stands on a roof or in a court has its middle at 0, 0 and stands on h = 0.
scripts/world3d/desert_shapes.gd puts them on, data/world3d/desert_shapes.json has the shares."""
import bpy, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'pieces')]
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import adobe_house as A
from adobe_house import (CLAY, CREAM, DAMP, EARTH, FACE, G, INDIGO, LOW, OCHRE, RUST, SAND, SPAN, WASH, clay, cloth, hsh, mix, pole, slope_normals, smooth, turned_clay, viga, wood)
from setkit import core
from setkit.core import BUILD, M, PARTS, add, build, glow, material, part

BLUE = np.array((.115, .235, .36))  # the wash of indigo round doors and niches
WHITE = np.array((1.06, 1.05, 1.02))


TURN = 0  # turned(): what is made now looks to this end of x instead of out of the wall


def turned(way, make):
    global TURN
    TURN = way
    make()
    TURN = 0


def surface(P, faces, uv, mat, col, nor):
    """adobe_house's, which takes the library's brass, iron and rope too."""
    if TURN:
        P, nor = (np.c_[np.asarray(q)[:, 2] * TURN, np.asarray(q)[:, 1], -np.asarray(q)[:, 0] * TURN] for q in (P, nor))
    if isinstance(mat, core.Surface):
        mat = material('ds_%s%s' % (mat.name, mat.key), mat.layer, mat.tint, rough=core.ROUGH.get(mat.name, .8))
    A.surface(P, faces, uv, mat, col, nor)


# ---- shared ---------------------------------------------------------------------------------------------------------------------------
def lathe(prof, x, z, n, mat, tones, y=0.0, dice=0.0, scale=.45, square=0.0, wobble=0.0):
    """Something round, or nearly square (`square`: the power of its corners), of any material. prof: radius and height from the foot."""
    p, k = np.array(prof, float), len(prof)
    t = np.gradient(p, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    P, N, C, uv = [], [], [], []
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for i in range(n + 1):
        a = math.tau * (i + (.5 if square else 0)) / n + (0 if square else dice)
        s, c = math.sin(a), math.cos(a)
        f, g = 1.0, np.array((s, c))
        if square:
            f = (abs(s) ** square + abs(c) ** square) ** (-1 / square)
            g = np.array((np.sign(s) * abs(s * f) ** (square - 1), np.sign(c) * abs(c * f) ** (square - 1)))
            g /= np.linalg.norm(g)
        w = 1 + wobble * (hsh(i % n, dice, 21) - .5)
        for j, (r, u) in enumerate(p):
            P.append((x + r * f * w * s, y + u, z + r * f * w * c)), N.append((g[0] * nn[j][0], nn[j][1], g[1] * nn[j][0]))
            C.append(np.ones(3) * np.asarray(tones[j])), uv.append((i / n * math.tau * p[:, 0].max() / scale, arc[j] / scale))
    surface(P, [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(n) for j in range(k - 1)], uv, mat, C, N)


def box(x0, x1, y0, y1, z0, z1, mat, tone=1.0, scale=1.6, sides='xXyYzZ', dice=0.0):
    """A board or a bar: only the sides that are asked for (capital = the far one)."""
    q = {'x': ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0), .82), 'X': ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0), .86),
         'y': ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0), .55), 'Y': ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0), 1.22),
         'z': ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1), .7), 'Z': ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1), 1.0)}
    long_x = abs(x1 - x0) >= abs(y1 - y0)
    for s in sides:
        *P, n, t = q[s]
        P = np.array(P)
        a, b = (P[:, 0], P[:, 1]) if s in 'zZ' else (P[:, 2], P[:, 1]) if s in 'xX' else (P[:, 0], P[:, 2])
        uv = np.c_[a, b] if (long_x or s in 'yY') else np.c_[b, a]
        surface(P, [(0, 1, 2, 3)], uv / scale + dice * .37, mat, np.full((4, 3), t * tone), np.tile(np.array(n, float), (4, 1)))


def flat_shape(outline, z, mat, tone, bulge=0.0, holes=(), span=SPAN, back=False):
    """A flat shape in the plane of the wall, its outline in (x, h); tone: one colour or a function of the corners."""
    pts = [tuple(p) for p in outline]
    rings, at = [list(range(len(pts)))], len(pts)
    for h in holes:
        pts += [tuple(p) for p in h]
        rings.append(list(range(at, at + len(h))))
        at += len(h)
    edges = [(r[i], r[(i + 1) % len(r)]) for r in rings for i in range(len(r))]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5)
    v = np.array([tuple(p) for p in v])
    f = [q for q in f if A.inside(v[list(q)].mean(0), outline) and not any(A.inside(v[list(q)].mean(0), h) for h in holes)]
    P = np.c_[v, np.full(len(v), z) if not callable(z) else z(v[:, 0], v[:, 1])]
    c = tone(v[:, 0], v[:, 1]) if callable(tone) else np.tile(np.asarray(tone, float) * np.ones(3), (len(v), 1))
    surface(P, f, v / span, mat, c, np.tile((0, 0, -1.0 if back else 1.0), (len(v), 1)))


def band_of(outline, z0, z1, mat, tone, inward=False, closed=True, span=SPAN):
    """The rim of such a shape, from z0 out to z1."""
    p = np.asarray(outline, float)
    n = len(p)
    for i in range(n if closed else n - 1):
        a, b = p[i], p[(i + 1) % n]
        d = b - a
        if np.hypot(*d) < 1e-6:
            continue
        o = np.array((d[1], -d[0])) / np.hypot(*d) * (-1 if inward else 1)
        P = np.array([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)])
        surface(P, [(0, 1, 2, 3)], np.c_[[0, np.hypot(*d), np.hypot(*d), 0], P[:, 2]] / span, mat, np.full((4, 3), 1.0) * tone * (1 + .18 * o[1]), np.tile((o[0], o[1], .15), (4, 1)))


def pointed(w, foot, spring, top, n=6, grow=0.0):
    """The outline of an opening with a pointed, slightly swelling arch, anticlockwise from its lower left. grow: so much wider all round."""
    w, top, spring = w + grow, top + grow * 1.25, spring
    out = [(-w, foot - 0), (w, foot - 0)]
    for i in range(n + 1):
        t = i / n
        a = t * math.pi / 2
        x = w * (math.cos(a) ** .82) * (1 + .05 * math.sin(math.pi * t) * (1 - t))
        out.append((x, spring + (top - spring) * (math.sin(a) ** 1.25 * .82 + .18 * t ** 3)))
    return out + [(-x, y) for x, y in out[2:-1][::-1]]


BRASS = lambda f=1.0: M.brass.tinted(.80 * f, .60 * f, .33 * f)


# ---- on the wall ------------------------------------------------------------------------------------------------------------------------
def lattice(storey=1):
    """A bay of turned and crossed laths before an upper window: one sees out and not in. Its holes are real; at night the lamp behind shines through."""
    y = .71
    w, y0, y1, d = .47, y - .20, y + .78 + .20, .33
    z0, z1 = FACE - .01, FACE + d
    dark, mid = wood('beam', 1.0), wood('beam', 1.32)
    for x in (-.32, .32):  # it rests on two poles
        viga(x, y0 - .075, FACE - .05, z1 + .055, .046, x + 4, 1.05)
    box(-w - .03, w + .03, y0 - .035, y0 + .012, z0, z1 + .03, mid, 1.0, sides='xXyYZ')
    t = .026  # the frame
    for x in (-w, w - 2 * t):
        box(x, x + 2 * t, y0 + .012, y1, z1 - 2 * t, z1, dark, 1.05, sides='xXZz', dice=x)
        box(x, x + 2 * t, y0 + .012, y1, z0, z0 + 2 * t, dark, .9, sides='xXZ', dice=x + 1)
    rail = y0 + .30
    for a, b in ((rail - .03, rail + .03), (y1 - .06, y1)):
        box(-w, w, a, b, z1 - 2 * t, z1 + .008, mid, 1.0, sides='yYZ')
        for s in (-1, 1):
            x = s * w
            box(min(x, x - s * 2 * t), max(x, x - s * 2 * t), a, b, z0, z1 - .01, mid, .95, sides='xXyY')
    # the panels below the rail: boards with a row of small pointed arches cut into them
    flat_shape([(-w, y0 + .01), (w, y0 + .01), (w, rail), (-w, rail)], z1 - t, dark, .92, span=1.6)
    for i in range(5):
        x = -w + .10 + (2 * w - .20) * (i + .5) / 5
        a = [(x + p, q) for p, q in pointed(.062, y0 + .055, y0 + .17, y0 + .245, 3)]
        flat_shape(a, z1 - t + .003, dark, .30, span=1.6)
    for s in (-1, 1):
        P = np.array([(s * (w - t), y0 + .01, z0), (s * (w - t), y0 + .01, z1 - t), (s * (w - t), rail, z1 - t), (s * (w - t), rail, z0)])
        surface(P, [(0, 1, 2, 3)], P[:, [2, 1]] / 1.6, dark, np.full((4, 3), .80), np.tile((s, 0, 0.), (4, 1)))
    # the laths, crossed: the upright ones before the level ones
    h0, h1, b = rail + .03, y1 - .06, .0125
    n, m = 9, 9
    for i in range(1, n):
        x = -w + 2 * t + (2 * w - 4 * t) * i / n
        box(x - b, x + b, h0, h1, z1 - t - .012, z1 - t + .010, mid, .95 + .16 * hsh(i, 4), sides='xXZ', dice=i * .3)
    for j in range(1, m):
        q = h0 + (h1 - h0) * j / m
        box(-w + 2 * t, w - 2 * t, q - b, q + b, z1 - t - .020, z1 - t, dark, 1.05 + .16 * hsh(j, 5), sides='yYZ', dice=j * .3)
        for s in (-1, 1):
            x = s * (w - t)
            box(x - .008, x + .008, q - b, q + b, z0 + .02, z1 - 2 * t, dark, .95, sides='xXyY', dice=j * .2)
        for i in range(1, n):  # a turned knob where they cross, on every other one
            if (i + j) % 2 == 0:
                x = -w + 2 * t + (2 * w - 4 * t) * i / n
                r, z = .025, z1 - t + .006
                P = np.array([(x, q, z + .016), (x - r, q, z), (x, q - r, z), (x + r, q, z), (x, q + r, z)])
                surface(P, [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)], P[:, :2] / .5 + .47, mid, np.array([1.35, .9, .7, 1.0, 1.15])[:, None] * np.ones(3), np.array([(0, 0, 1), (-.7, 0, .7), (0, -.7, .7), (.7, 0, .7), (0, .7, .7)], float))
    for s in (-1, 1):
        for i in range(1, 4):
            z = z0 + .03 + (z1 - z0 - 2 * t - .03) * i / 4
            box(s * (w - t) - .009, s * (w - t) + .009, h0, h1, z - b, z + b, mid, .92, sides=('X' if s > 0 else 'x') + 'zZ', dice=i * .4)
    # a little roof of boards, its edge cut into points
    e, top = .075, y1 + .13
    x = np.linspace(-w - e, w + e, 12)
    for i in range(11):
        a, c = x[i] + .003, x[i + 1] - .003
        o = .012 * hsh(i, 8)
        P = np.array([(a, top, FACE - .01), (c, top, FACE - .01), (c, y1 + .012 + o * .3, z1 + e + o), (a, y1 + .012 + o * .3, z1 + e + o)])
        surface(P, [(0, 1, 2, 3)], np.c_[P[:, 2], P[:, 0]] / 1.6 + i * .31, dark, np.full((4, 3), 1.25 + .3 * hsh(i, 9)), np.tile((0, .95, .3), (4, 1)))
        q = np.array([(a, P[3][1], P[3][2]), (c, P[2][1], P[2][2]), (c, P[2][1] - .045, P[2][2] - .004), ((a + c) / 2, P[2][1] - .095, P[2][2] - .006), (a, P[3][1] - .045, P[3][2] - .004)])
        surface(q, [(0, 1, 2, 3, 4)], q[:, :2] / 1.6 + i * .17, mid, np.full((5, 3), .95 + .2 * hsh(i, 10)), np.tile((0, 0, 1.0), (5, 1)))
    for s in (-1, 1):
        P = np.array([(s * (w + e), y1 + .0, FACE), (s * (w + e), y1 + .0, z1 + e), (s * (w + e), top, FACE)])
        surface(P, [(0, 1, 2)], P[:, [2, 1]] / 1.6, mid, np.full((3, 3), .85), np.tile((s, 0, 0.), (3, 1)))
        for i in range(3):  # its points at the sides
            za, zb = FACE + (z1 + e - FACE) * i / 3, FACE + (z1 + e - FACE) * (i + 1) / 3 - .004
            q = np.array([(s * (w + e), y1 + .012, za), (s * (w + e), y1 + .012, zb), (s * (w + e), y1 - .035, zb), (s * (w + e), y1 - .085, (za + zb) / 2), (s * (w + e), y1 - .035, za)])
            surface(q, [(0, 1, 2, 3, 4)], q[:, [2, 1]] / 1.6, mid, np.full((5, 3), .88), np.tile((s, 0, 0.), (5, 1)))


def shade(stripe, w=1.02):
    """Striped linen from the wall out over a door, laced to a rod that two struts hold up from the wall."""
    zb, zf, hb, hf, n, m = FACE + .015, FACE + 1.02, 2.27, 2.10, 9, 5

    def h(x, z):
        u, t = (np.asarray(x) / w + 1) / 2, (np.asarray(z) - zb) / (zf - zb)
        belly = np.sin(np.pi * np.clip(u, 0, 1)) * np.sin(np.pi * np.clip(t, 0, 1))
        return hb + (hf - hb) * t - .075 * belly - .035 * np.sin(np.pi * np.clip(u, 0, 1)) * t + .010 * np.sin(u * 21 + t * 3)
    for i in range(n):
        x0, x1 = -w + 2 * w * i / n, -w + 2 * w * (i + 1) / n
        x, z = np.array([(x, zb + (zf - zb) * j / m) for j in range(m + 1) for x in (x0, x1)]).T
        c = np.array(CREAM if i % 2 == 0 else stripe) * (.94 + .10 * hsh(i, 3))
        tone = np.outer(.88 + .12 * np.sin(np.pi * (z - zb) / (zf - zb)), c)
        cloth(np.c_[x, h(x, z), z], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(m)], tone, slope_normals(h, x, z))
        y0, y1, long = float(h(x0, zf)), float(h(x1, zf)), .13
        P = [(x0, y0, zf), (x1, y1, zf), (x1, y1 - long, zf + .03), ((x0 + x1) / 2, (y0 + y1) / 2 - long - .05, zf + .035), (x0, y0 - long, zf + .03)]
        cloth(P, [(0, 1, 2, 3, 4)], np.array([1, 1, .8, .78, .8])[:, None] * c * .95, np.tile((0, .25, .97), (5, 1)))
    pole((-w - .06, hb + .015, zb + .035), (w + .06, hb + .01, zb + .035), .026, 3), pole((-w - .09, hf - .02, zf), (w + .09, hf - .015, zf), .027, 5)
    for k, s in enumerate((-1, 1)):  # struts from the wall: nothing of it stands on the ground, where people walk
        pole((s * (w - .02), 1.24, FACE - .03), (s * (w + .01), hf + .015, zf - .02), .027, 8 + k)
        for q in (0, 1, 2):  # the cord round the joint
            lathe([(.034, 0), (.037, .012), (.034, .024)], s * w, zf - .045 - .012 * q, 6, M.rope.tinted(.75, .62, .42), (.8, 1.1, .8), hf - .075 + .026 * q, scale=.2)


def lean(n):
    """A lean-to of n cells: forked posts, a beam and a roof of reed (the second post of a single cell stands in the plan already)."""
    for i, x in enumerate((-.42, n - .58) if n > 1 else (-.42,)):
        pole((x, -.02, 1.0), (x + .02, 1.70, 1.0), .058, 51 + i)
    porch(n, at=(2.19, 1.76, 1.17), beam=(1.665, 1.0))


def porch(n, stripe=None, at=(2.30, 2.115, .80), beam=(2.06, .49)):
    """The roof of a porch n cells long on the posts that stand there already: reed over thin poles, or striped linen that sags between them.
    at: how high at the wall and at its edge, how far out; beam: how high and how far out the beam that carries it."""
    x0, x1, zb = -.56, n - .44, FACE - .01
    yb, yf, zf = at
    line = lambda z: yb + (yf - yb) * (z - zb) / (zf - zb)
    pole((x0 - .06, beam[0], beam[1]), (x1 + .07, beam[0] + .005, beam[1]), .050, 31)  # the beam on the posts
    pole((x0, yb - .075, zb + .05), (x1, yb - .075, zb + .05), .036, 33)
    if stripe is None:
        k = n * 4 + 1
        for i in range(k):
            x = x0 + .05 + (x1 - x0 - .1) * i / (k - 1) + .04 * (hsh(i, 5) - .5)
            pole((x, yb - .03, zb + .01), (x + .05 * (hsh(i, 7) - .5), yf - .03, zf + .05 + .10 * hsh(i, 8)), .024, 35 + i, .9 + .3 * hsh(i, 9), 4)
        m, q = n * 4, n * 4 + 1
        for r, (za, zc, up) in enumerate(((zb, zf * .58, .035), (zf * .45, zf - .02, .018))):
            x = np.linspace(x0 - .02, x1 + .02, q)
            P = [(a, line(za) + up + .018 * hsh(i, r, 31), za) for i, a in enumerate(x)] + [(a, line(zc) + up - .01 + .018 * hsh(i, r, 33), zc + .11 * hsh(i, r, 34)) for i, a in enumerate(x)]
            P += [(a, y - .055 - .03 * hsh(i, r, 36), z + .012) for i, (a, y, z) in enumerate(P[q:])]
            P = np.array(P)
            c = np.array([(.95, .85, .66)] * q + [(.80, .70, .52)] * q + [(.42, .35, .25)] * q) * (.85 + .3 * np.array([hsh(i % q, r, 35) for i in range(3 * q)]))[:, None]
            surface(P, [(b * q + i, b * q + i + 1, b * q + q + i + 1, b * q + q + i) for b in (0, 1) for i in range(m)], np.c_[P[:, 0], P[:, 2] + P[:, 1]] / .9, material('adobe_reed', M.straw.layer, (1, 1, 1)), c, np.r_[np.tile((0, 1.0, .15), (2 * q, 1)), np.tile((0, .3, .95), (q, 1))])
        return
    k, d = n * 4, 4
    h = lambda x, z: line(np.asarray(z)) - .055 * np.sin(np.pi * np.clip((np.asarray(z) - zb) / (zf - zb), 0, 1)) * np.sin(np.pi * ((np.asarray(x) + .5) % 1.0)) ** 2
    for i in range(k):
        a, b = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k
        x, z = np.array([(x, zb + (zf - zb) * j / d) for j in range(d + 1) for x in (a, b)]).T
        c = np.array(CREAM if i % 2 == 0 else stripe) * (.94 + .10 * hsh(i, 3))
        cloth(np.c_[x, h(x, z), z], [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(d)], np.outer(.90 + .10 * np.sin(np.pi * (z - zb) / (zf - zb)), c), slope_normals(h, x, z))
        ya, yb_ = float(h(a, zf)), float(h(b, zf))
        cloth([(a, ya, zf), (b, yb_, zf), (b, yb_ - .12, zf + .02), ((a + b) / 2, (ya + yb_) / 2 - .17, zf + .025), (a, ya - .12, zf + .02)], [(0, 1, 2, 3, 4)], np.array([1, 1, .8, .78, .8])[:, None] * c * .95, np.tile((0, .25, .97), (5, 1)))
    pole((x0 - .07, yf - .022, zf - .01), (x1 + .08, yf - .018, zf - .01), .026, 41)


def hanging(bands, w=.78, long=1.22, high=1.98):
    """A woven rug on a rod, hung out on the wall."""
    z = FACE + .062
    f = lambda x, y: z + .016 * np.sin(np.asarray(x) * 11) * smooth(high, high - long, y) + .012
    y = np.cumsum([0] + [b[0] for b in bands])
    y = high - .02 - y / y[-1] * long
    xs = np.linspace(-w / 2, w / 2, 6)
    for i, (_, c, field) in enumerate(bands):
        P = np.array([(x, q, float(f(x, q))) for q in (y[i], y[i + 1]) for x in xs])
        if field:
            m, uv = material('adobe_kilim', M.carpet.layer, (1, 1, 1)), P[:, [1, 0]] / 1.5
        else:
            m, uv = material('adobe_weave', M.canvas.layer, (1, 1, 1)), P[:, [0, 1]] / .45
        s = .90 + .16 * np.sin(P[:, 0] * 11 + .9)
        surface(P, [(k, k + 1, k + 7, k + 6) for k in range(5)], uv, m, np.tile(c, (12, 1)) * (1 if field else 1.5) * s[:, None], np.c_[-.18 * np.cos(P[:, 0] * 11), np.zeros(12), np.ones(12)])
    n, P, fs = 11, [], []
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        q = high - .02 - long
        P += [(x - .036, q, float(f(x, q))), (x + .036, q, float(f(x, q))), (x + .02 * (hsh(i, 6) - .5), q - .10 - .02 * hsh(i, 7), float(f(x, q)) - .006)]
        fs.append((3 * i, 3 * i + 1, 3 * i + 2))
    P = np.array(P)
    surface(P, fs, P[:, :2], clay((1, 1, 1), .5), np.tile(CREAM * .85, (len(P), 1)), np.tile((0, 0, 1.0), (len(P), 1)))
    pole((-w / 2 - .09, high, z + .012), (w / 2 + .09, high + .006, z + .012), .021, 6, 1.1)
    for s in (-1, 1):
        pole((s * (w / 2 + .055), high - .025, FACE - .03), (s * (w / 2 + .055), high - .03, FACE + .11), .017, 9 + s, .85, 5)


def reed():
    """A blind of reed over a window, half rolled up."""
    y, w = .98 + .78 + .165, .36
    z = FACE + .085
    m = material('adobe_reed', M.straw.layer, (1, 1, 1))
    n, long = 9, .40
    P, C = [], []
    for j in range(n + 1):
        for x in (-w, 0, w):
            P.append((x, y - long * j / n, z + .012 * (j % 2) + .02 * math.sin(math.pi * j / n)))
            C.append(np.array((1.0, .88, .66)) * (1.02 if j % 2 else .66) * (.92 + .16 * hsh(j, x + 3)))
    P = np.array(P)
    surface(P, [(3 * j + k, 3 * j + k + 1, 3 * j + k + 4, 3 * j + k + 3) for j in range(n) for k in (0, 1)], np.c_[P[:, 1], P[:, 0]] / .6, m, C, np.tile((0, .1, 1.0), (len(P), 1)))
    a = np.linspace(0, math.tau, 9)
    r, c = .062, y - long - .03
    P = np.array([(x, c + r * math.cos(t), z + .03 + r * math.sin(t)) for x in (-w - .015, w + .015) for t in a])
    C = np.array([np.array((1.0, .88, .66)) * (.72 if k % 2 else 1.0) for _ in (0, 1) for k in range(9)])
    surface(P, [(k, k + 1, 10 + k, 9 + k) for k in range(8)], np.c_[np.tile(a * r, 2), P[:, 0]] / .6, m, C, np.tile(np.c_[np.zeros(9), np.cos(a), np.sin(a)], (2, 1)))
    for s in (0, 9):
        q = P[s:s + 8]
        surface(q, [tuple(range(8))], q[:, [2, 1]] / .3, m, np.full((8, 3), .62) * (1, .88, .66), np.tile((-1.0 if s == 0 else 1.0, 0, 0), (8, 1)))
    for x in (-.20, .20):  # its cords
        box(x - .007, x + .007, c - .06, y + .01, z + .020, z + .096, M.rope.tinted(.75, .62, .42), 1.0, .3, 'xXZ')
    pole((-w - .05, y + .012, z - .01), (w + .05, y + .012, z - .01), .017, 5, 1.1, 5)


def painted():
    """The wash of indigo round a door, with a border of white points: it keeps the evil eye out and the flies."""
    a, b, foot, head, top = .50, .70, .30, 2.10, 2.30
    d = lambda x, y: FACE + .060 * (1 - smooth(-.10, .62, y)) + .030
    ring = [(-b, foot), (-a, foot), (-a, head), (a, head), (a, foot), (b, foot), (b, top - .07), (.30, top - .07), (.12, top - .035), (0, top + .02), (-.12, top - .035), (-.30, top - .07), (-b, top - .07)]
    pts = []  # (corners along its sides, that it lies on the swell of the wall)
    for i, p in enumerate(ring):
        q = ring[(i + 1) % len(ring)]
        k = max(1, round(math.dist(p, q) / .28))
        pts += [(p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k) for j in range(k)]
    blue = lambda x, y: BLUE * (.90 + .22 * np.array([hsh(round(u * 9), round(v * 9), 4) for u, v in zip(x, y)]))[:, None] * (1 - .35 * (1 - smooth(foot, foot + .35, y)))[:, None] + .10 * np.outer(1 - smooth(foot, foot + .4, y), EARTH)
    flat_shape(pts, d, clay((1, 1, 1), .55), blue)
    spots = [(s * (a + b) / 2, foot + .16 + .235 * i) for s in (-1, 1) for i in range(8)] + [(x, head + .062) for x in (-.36, -.18, 0, .18, .36)]
    for i, (x, y) in enumerate(spots):  # diamonds, each with a dot
        r = .056 if i % 2 == 0 else .036
        z = float(d(x, y)) + .004
        P = np.array([(x - r * .8, y, z), (x, y - r, z), (x + r * .8, y, z), (x, y + r, z)])
        surface(P, [(0, 1, 2, 3)], P[:, :2] / SPAN, clay((1, 1, 1), .5), np.tile(WHITE * (.80 + .1 * hsh(i, 3)), (4, 1)), np.tile((0, 0, 1.0), (4, 1)))
        if i % 2 == 0:
            P = np.array([(x - r * .32, y, z + .003), (x, y - r * .4, z + .003), (x + r * .32, y, z + .003), (x, y + r * .4, z + .003)])
            surface(P, [(0, 1, 2, 3)], P[:, :2] / SPAN, clay((1, 1, 1), .5), np.tile(RUST * 1.1, (4, 1)), np.tile((0, 0, 1.0), (4, 1)))


def niche():
    """A blind niche with a pointed arch, blue inside, and a lamp of clay on its sill."""
    y0, y1, y2 = 1.02, 1.52, 1.86
    inner, outer = pointed(.235, y0, y1, y2), pointed(.235, y0, y1, y2, grow=.085)
    outer[0], outer[1] = (outer[0][0], y0 - .02), (outer[1][0], y0 - .02)
    z = FACE + .072
    flat_shape(inner, FACE + .030, clay((1, 1, 1), .75), lambda x, y: BLUE * (.62 + .45 * smooth(y0, y2, y))[:, None])
    band_of(inner, z, FACE + .030, clay(shade=.7), WHITE * .74, inward=True)
    flat_shape(outer, z, clay(), WHITE * 1.02, holes=[inner])
    band_of(outer, FACE - .01, z, clay(), WHITE * .95)
    box(-.36, .36, y0 - .085, y0 - .01, FACE - .01, FACE + .155, clay(), 1.0, SPAN, 'xXyYZ')
    prof = [(.050, 0), (.075, .02), (.070, .05), (.045, .062), (.018, .064)]
    lathe(prof, 0, FACE + .095, 9, clay(CLAY, .6), (.8, 1.0, 1.1, .7, .3), y0 - .008)
    lathe([(.013, .062), (.017, .085), (.010, .115), (.0, .145)], 0, FACE + .095, 5, glow('B'), (1, 1, 1, 1), y0 - .008)


def lamp():
    """A lantern of pierced brass on an arm of iron."""
    iron = M.iron.tinted(.30, .27, .24)
    y, x, z = 2.02, 0.0, FACE + .30
    box(-.018, .018, y - .19, y + .10, FACE - .01, FACE + .016, iron, 1.0, .5, 'xXYyZ')
    box(-.011, .011, y - .012, y + .010, FACE, z + .05, iron, 1.0, .5, 'xXyYZ')
    P = np.array([(-.009, y - .17, FACE), (.009, y - .17, FACE), (.009, y - .01, z - .06), (-.009, y - .01, z - .06), (-.009, y - .145, FACE), (.009, y - .145, FACE)])
    surface(P, [(0, 1, 2, 3)], P[:, [2, 1]] / .5, iron, np.full((6, 3), .8), np.tile((0, -.7, .7), (6, 1)))
    box(-.005, .005, y - .085, y - .01, z - .005, z + .005, iron, 1.0, .5, 'xXzZ')
    y -= .09
    n = 8
    lathe([(.0, 0), (.020, -.010), (.032, -.035), (.075, -.085), (.092, -.095), (.090, -.110)], x, z, n, BRASS(1.1), (1.2, 1.1, 1.0, 1.0, 1.15, .7), y, scale=.5)
    lathe([(.084, -.110), (.108, -.165), (.108, -.215), (.080, -.275)], x, z, n, glow('B', level=.7), (1,) * 4, y, scale=.5)  # the light behind the brass
    for i in range(n):  # its ribs, and a belt with holes
        a, b = math.tau * i / n, math.tau * (i + 1) / n
        for (r0, y0), (r1, y1) in (((.090, -.105), (.114, -.165)), ((.114, -.165), (.114, -.215)), ((.114, -.215), (.085, -.280))):
            e = .20
            p = [(r0, y0, a - e * (b - a)), (r0, y0, a + e * (b - a)), (r1, y1, a + e * (b - a)), (r1, y1, a - e * (b - a))]
            P = np.array([(x + r * math.sin(t), y + h, z + r * math.cos(t)) for r, h, t in p])
            surface(P, [(0, 1, 2, 3)], P[:, :2] / .5, BRASS(), np.full((4, 3), 1.0), np.tile((math.sin(a), 0, math.cos(a)), (4, 1)))
    for h0, h1, r in ((-.182, -.198, .116), (-.108, -.120, .096)):
        lathe([(r, h1), (r, h0)], x, z, n, BRASS(1.15), (.8, 1.2), y, scale=.5)
    lathe([(.086, -.272), (.070, -.300), (.030, -.322), (.016, -.350), (.0, -.375)][::-1], x, z, n, BRASS(.95), (.7, .8, .9, 1.0, 1.1), y, scale=.5)


# ---- on the roof ------------------------------------------------------------------------------------------------------------------------
def horn():
    """The corner of a roof drawn up into a horn: broad at its foot, hollow in its curve, its tip whitewashed and a little bent by the hands that made it."""
    c = FACE - .15
    prof = [(.165, .52), (.190, .60), (.186, .645), (.158, .680), (.128, .760), (.104, .850), (.080, .950), (.055, 1.050), (.030, 1.130), (.0, 1.170)]
    tones = [mix(np.ones(3) * (.86 if j == 3 else 1.0), SAND, .40 * (1 - j / 9)) if j < 6 else WHITE for j in range(len(prof))]
    lathe(prof, c, c, 12, clay(), tones, square=3.4, scale=SPAN, wobble=.05, dice=3)


def crest():
    """The parapet rises to a point over the door, with a blind niche in it."""
    z0, z1 = FACE - .27, FACE + .015
    out = [(-.62, .30), (.62, .30), (.62, .52), (.60, .56), (.47, .565), (.455, .58), (.45, .72), (.43, .755), (.31, .765), (.295, .78), (.285, .90), (.20, .985), (.10, 1.07), (0, 1.17)]
    out = out + [(-x, y) for x, y in out[2:-1][::-1]]
    r = .035
    cen = np.array((0, .60))
    ins = np.array([(np.sign(p[0]) * max(abs(p[0]) - r, 0) if i > 1 else p[0] * (1 - r / .62), p[1] - r * (i > 1)) for i, p in enumerate(out)])
    hole, rim_ = pointed(.13, .50, .68, .86, 5), pointed(.13, .50, .68, .86, 5, grow=.05)
    tone = lambda x, y: mix(np.ones((len(x), 3)), SAND, .30 * np.array([hsh(round(u * 5), round(v * 5), 6) for u, v in zip(x, y)])) * (1 + .06 * smooth(.8, 1.1, y))[:, None]
    flat_shape(ins, z1, clay(), tone, holes=[rim_])
    flat_shape(hole, z1 - .05, clay((1, 1, 1), .75), lambda x, y: BLUE * (.60 + .5 * smooth(.5, .86, y))[:, None])
    band_of(hole, z1 + .012, z1 - .05, clay(shade=.7), WHITE * .72, inward=True)
    flat_shape(rim_, z1 + .012, clay(), WHITE, holes=[hole])
    band_of(rim_, z1 - .002, z1 + .012, clay(), WHITE)
    n = len(out)
    out = np.array(out)
    for i in range(1, n):  # its worn edge, and how thick it is
        a, b = i, (i + 1) % n
        d = out[b] - out[a]
        o = np.array((d[1], -d[0])) / max(np.hypot(*d), 1e-6)
        P = np.array([(*ins[a], z1), (*ins[b], z1), (*out[b], z1 - r), (*out[a], z1 - r), (*out[a], z0 + r), (*out[b], z0 + r), (*ins[b], z0), (*ins[a], z0)])
        N = np.array([(o[0] * .4, o[1] * .4, 1), (o[0] * .4, o[1] * .4, 1), (*o, .35), (*o, .35), (*o, -.35), (*o, -.35), (o[0] * .4, o[1] * .4, -1), (o[0] * .4, o[1] * .4, -1)])
        c = mix(np.ones((8, 3)) * (1 + .10 * o[1]), SAND, .25)
        surface(P, [(0, 1, 2, 3), (3, 2, 5, 4), (4, 5, 6, 7)], np.c_[P[:, 0] + P[:, 2], P[:, 1] + P[:, 2] * .5] / SPAN, clay(), c, N / np.linalg.norm(N, axis=1, keepdims=True))


GLASS = np.array(((1.0, .50, .14), (.10, .62, .60), (.95, .16, .10), (.16, .30, .95)))  # amber, turquoise, ruby, blue: the light through it (set_lit.gdshader, stained)


def dome(w=1.12):
    """A room with a dome on the roof: a square drum with worn edges, a ring of small windows, the dome washed white, eyes of coloured glass in it, lit from within all night."""
    h = .62
    prof = [(w + .05, 0), (w + .012, .10), (w, h - .16), (w + .035, h - .12), (w + .055, h - .05), (w + .035, h + .01), (w - .07, h + .045), (w - .30, h + .05)]
    lathe(prof, 0, 0, 28, clay(), [mix(np.ones(3), EARTH, k) * v for k, v in ((.45, .85), (.10, .97), (0, 1), (.0, .82), (0, 1.05), (.05, 1.1), (.2, .98), (.2, .9))], square=7.0, scale=SPAN, wobble=.012, dice=2)
    r0, y0 = w - .10, h + .04
    ring = [(r0 + .015, y0), (r0 + .02, y0 + .055), (r0 - .02, y0 + .085)]
    a = np.linspace(0, math.pi / 2, 9)
    body = [(r0 - .045, y0 + .09)] + [((r0 - .045) * math.cos(t) * (1 + .055 * math.sin(2 * t)), y0 + .10 + .98 * math.sin(t) ** 1.0) for t in a[1:-1]] + [(.03, y0 + 1.075)]
    tones = [(.78,) * 3, (1.08,) * 3, (.80,) * 3] + [mix(np.ones(3) * (.95 + .10 * i / 8), SAND, .34 * (1 - i / 5) if i < 5 else 0) for i in range(len(body))]
    lathe(ring + body, 0, 0, 28, clay(), tones, scale=SPAN, wobble=.012, dice=.1)
    top = y0 + 1.06
    lathe([(.085, 0), (.095, .03), (.045, .055), (.040, .085), (.078, .125), (.072, .175), (.030, .215), (.020, .27), (0, .33)], 0, 0, 10, clay(CLAY, .6), (.7, 1.0, .7, .85, 1.05, 1.15, .8, 1.0, 1.1), top)
    b = np.array(body)
    for row, (deg, n, r) in enumerate(((16, 12, .080), (36, 12, .066), (56, 8, .054))):  # eyes of glass, each in a raised ring
        t = math.radians(deg)
        q = np.array(((r0 - .045) * math.cos(t) * (1 + .055 * math.sin(2 * t)), y0 + .10 + .98 * math.sin(t)))
        up = np.array((-math.sin(t), math.cos(t) * .98))
        up /= np.hypot(*up)
        o2 = np.array((up[1], -up[0]))
        for i in range(n):
            g = math.tau * (i + .5 * (row % 2)) / n
            side = np.array((math.cos(g), 0, -math.sin(g)))
            to = lambda v: np.array((v[0] * math.sin(g), v[1], v[0] * math.cos(g)))
            c, u, o = to(q), to(up), to(o2)
            m = 6
            e = [math.tau * k / m for k in range(m)]
            I, O = np.array([c + (side * math.cos(k) + u * math.sin(k)) * r + o * .012 for k in e]), np.array([c + (side * math.cos(k) + u * math.sin(k)) * r * 1.55 - o * .004 for k in e])
            surface(I - o * .008, [tuple(range(m))], np.full((m, 2), .5), glow('B'), np.tile(GLASS[(i + row) % 4], (m, 1)), np.tile(o, (m, 1)))
            surface(np.r_[I, O], [(k, (k + 1) % m, m + (k + 1) % m, m + k) for k in range(m)], np.r_[I, O][:, :2] / SPAN, clay(), np.r_[np.full((m, 3), .75), np.full((m, 3), 1.08)], np.tile(o, (2 * m, 1)))
    for k in range(4):  # small pointed windows in the drum
        g = k * math.pi / 2
        rot = lambda P: np.c_[P[:, 0] * math.cos(g) + P[:, 2] * math.sin(g), P[:, 1], -P[:, 0] * math.sin(g) + P[:, 2] * math.cos(g)]
        for x in (-.52, 0, .52):
            o = np.array(pointed(.115, .12, .27, .43, 3))
            P = np.c_[o[:, 0] + x, o[:, 1], np.full(len(o), w + .010)]
            surface(rot(P), [tuple(range(len(o)))], o, glow('B'), np.tile(GLASS[0], (len(o), 1)), rot(np.tile((0, 0, 1.0), (len(o), 1))))
            O = np.array(pointed(.115, .12, .27, .43, 3, grow=.035))
            q, m = np.r_[np.c_[o[:, 0] + x, o[:, 1], np.full(len(o), w + .022)], np.c_[O[:, 0] + x, O[:, 1], np.full(len(o), w + .008)]], len(o)
            surface(rot(q), [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], q[:, :2] / SPAN, clay(), np.r_[np.full((m, 3), .80), np.full((m, 3), 1.05)] * BLUE * 2.2, rot(np.tile((0, 0, 1.0), (2 * m, 1))))


def vault(l=1.52, w=.98):
    """A long room under a barrel of clay: plain walls, a ledge, the vault with two rows of glass eyes, its ends closed by a wall that rises over it."""
    h, rise = .58, .80
    side = [(w + .05, 0), (w + .01, .10), (w, h - .14), (w + .045, h - .09), (w + .055, h - .02), (w + .02, h + .03), (w - .09, h + .05)]
    arc_ = [((w - .09) * math.cos(t), h + .05 + rise * math.sin(t)) for t in np.linspace(0, math.pi, 13)[1:-1]]
    prof = np.array(side + arc_ + [(-a, b) for a, b in side[::-1]])
    t = np.gradient(prof, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]
    xs, k = np.linspace(-l + .12, l - .12, 6), len(prof)
    P, N, C, uv = [], [], [], []
    for i, x in enumerate(xs):
        for j, (o, u) in enumerate(prof):
            d = .022 * (hsh(i, j, 31) - .5)
            P.append((x, u + d * (u > h), o)), N.append((0, nn[j][1], nn[j][0])), uv.append((x / SPAN, arc[j] / SPAN))
            c = mix(np.ones(3) * (.80 if j in (2, k - 3) else 1.06 if u > h + .5 else 1.0), SAND, .32 * hsh(i, j, 32))
            C.append(mix(c, EARTH, .55 * max(0, 1 - u / .16)))
    surface(P, [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(5) for j in range(k - 1)], uv, clay(), C, N)
    top = [((w + .03) * math.cos(a), h + .10 + (rise + .10) * math.sin(a) + .06 * math.sin(a) ** 6) for a in np.linspace(0, math.pi, 13)]
    out = [(-w - .07, 0), (w + .07, 0), (w + .03, h)] + top + [(-w - .03, h)]
    win = pointed(.17, .34, .62, .92, 5)
    ring = pointed(.17, .34, .62, .92, 5, grow=.06)
    for s in (-1, 1):  # (made in the plane of a wall and turned to the ends)
        turned(s, lambda: (flat_shape(out, l, clay(), lambda x, y: mix(mix(np.ones((len(x), 3)), SAND, .3 * np.array([hsh(round(a * 4), round(b * 4), 33) for a, b in zip(x, y)])), EARTH, .55 * np.clip(1 - y / .16, 0, 1)), holes=[ring]),
                           band_of(out, l - .16, l, clay(), WHITE), flat_shape(ring, l + .014, clay((1, 1, 1), .55), BLUE * 1.1, holes=[win]), band_of(ring, l - .01, l + .014, clay(), BLUE),
                           flat_shape(win, l - .05, glow('B'), GLASS[0]), band_of(win, l + .014, l - .05, clay(shade=.7), WHITE * .7, inward=True)))
        turned(s, lambda: flat_shape(out, l - .16, clay(), WHITE * .92, back=True))
    for deg in (38, 142):
        a = math.radians(deg)
        c0, o = np.array((0, h + .05 + rise * math.sin(a), (w - .09) * math.cos(a))), np.array((0, math.sin(a) / rise, math.cos(a) / (w - .09)))
        o /= np.linalg.norm(o)
        u = np.array((0, o[2], -o[1]))
        for i, x in enumerate((-.95, -.32, .32, .95)):
            e = [math.tau * q / 6 for q in range(6)]
            I = np.array([c0 + (x, 0, 0) + (np.array((1, 0, 0)) * math.cos(q) + u * math.sin(q)) * .062 + o * .016 for q in e])
            O = np.array([c0 + (x, 0, 0) + (np.array((1, 0, 0)) * math.cos(q) + u * math.sin(q)) * .098 - o * .006 for q in e])
            surface(I - o * .008, [tuple(range(6))], np.full((6, 2), .5), glow('B'), np.tile(GLASS[(i + 1) % 4], (6, 1)), np.tile(o, (6, 1)))
            surface(np.r_[I, O], [(q, (q + 1) % 6, 6 + (q + 1) % 6, 6 + q) for q in range(6)], np.r_[I, O][:, :2] / SPAN, clay(), np.r_[np.full((6, 3), .75), np.full((6, 3), 1.08)], np.tile(o, (12, 1)))


# ---- a court ------------------------------------------------------------------------------------------------------------------------------
COURT = 1.18


def court(long=1.0):
    """A cell of the wall round a court: thick, leaning in a little, its top worn round. long .5: what is left of it at the house."""
    prof = [(.185, 0), (.165, .10), (.150, .32), (.130, COURT - .16), (.150, COURT - .13), (.152, COURT - .07), (.120, COURT - .015), (.050, COURT + .012)]
    both = [(o, h) for o, h in prof] + [(-o, h) for o, h in prof[::-1]]
    p = np.array(both)
    t = np.gradient(p, axis=0)
    nn = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1, keepdims=True)
    xs = [-.5, -.17, .17, .5] if long == 1 else [-.5, -.25, 0]
    last = len(xs) - 1
    P, N, C, k = [], [], [], len(both)
    arc = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    uv = []
    for i, x in enumerate(xs):
        for j, (o, h) in enumerate(both):
            d = 0 if i in (0, last) else .020 * (hsh(i, j // 3, 14) - .5)
            P.append((x, h + (d * .8 if h > .9 else 0), o + d * np.sign(o))), N.append((0, nn[j][1], nn[j][0]))
            c = mix(np.ones(3) * (.86 if abs(h - COURT + .16) < .01 else 1.06 if h > COURT - .1 else 1.0), SAND, .10 + .30 * hsh(i % 3, j, 15))
            C.append(mix(c, EARTH, .9 * max(0, 1 - h / .42) ** 1.2)), uv.append((x / SPAN, arc[j] / SPAN))
    surface(P, [(k * i + j, k * i + k + j, k * i + k + j + 1, k * i + j + 1) for i in range(last) for j in range(k - 1)], uv, clay(), C, N)


def court_pier(high=COURT + .16):
    """Where two walls of a court meet or one ends."""
    prof = [(.225, 0), (.205, .10), (.190, .34), (.172, high - .15), (.200, high - .11), (.200, high - .05), (.120, high), (0, high + .02)]
    lathe(prof, 0, 0, 12, clay(), [mix(np.ones(3) * v, EARTH, k) for v, k in ((.9, .9), (.95, .6), (1, .15), (.95, 0), (.86, 0), (1.06, 0), (1.1, 0), (1.08, 0))], square=4.5, scale=SPAN, wobble=.03, dice=5)


def court_gate():
    """The way in: two piers and a pointed arch between them, washed white, with a band of indigo and a crest; its leaves stand open. Two cells wide."""
    w, spring, top, th = .56, 1.28, 1.98, .19
    head = 2.36
    hole = pointed(w, 0, spring, top, 7)
    arch = hole[2:]
    out = [(-1.0, 0), (-w, 0)] + arch[::-1] + [(w, 0), (1.0, 0), (1.0, 1.50), (.985, 1.56), (.86, 1.60), (.84, 1.72), (.80, 1.86), (.66, 1.90), (.64, 2.04), (.58, 2.12), (.40, 2.17), (.22, head - .06), (0, head + .06)]
    out += [(-x, y) for x, y in out[-12:-1][::-1]]
    band = pointed(w, 0, spring, top, 7, grow=.10)
    ring = [(-w - .10, .34), (-w, .34)] + arch[::-1] + [(w, .34), (w + .10, .34)] + band[2:]
    wash = lambda x, y: mix(mix(np.ones((len(x), 3)), SAND, .28 * np.array([hsh(round(u * 4), round(v * 4), 16) for u, v in zip(x, y)])), EARTH, np.clip(.9 * (1 - smooth(0, .46, y)), 0, 1))
    for s in (1, -1):
        flat_shape(out, s * th, clay(), wash, back=s < 0)
        flat_shape(ring, s * (th + .008), clay((1, 1, 1), .55), lambda x, y: BLUE * (.9 + .2 * smooth(.4, 2, y))[:, None], back=s < 0)
    band_of(out[len(arch) + 3:] + [out[0]], -th, th, clay(), WHITE * .98, closed=False)
    inner = [(-w, 0)] + arch[::-1] + [(w, 0)]
    band_of(inner, -th, th, clay(), np.array((.80, .76, .70)), closed=False)
    P = np.array([(-w, .02, -th - .05), (w, .02, -th - .05), (w, .02, th + .05), (-w, .02, th + .05)])
    surface(P, [(0, 1, 2, 3)], P[:, [0, 2]] / SPAN, clay(), np.tile(SAND * .72, (4, 1)), np.tile((0, 1.0, 0), (4, 1)))
    for s in (-1, 1):  # the leaves, swung in, of planks with nails
        for i in range(4):
            a = -th - .02 - .128 * i
            h = spring + (.06 + .125 * i) * .9
            x = s * (w - .035)
            box(min(x, x + s * .032), max(x, x + s * .032), .06, h, a - .122, a, wood('beam', 1.15 + .25 * hsh(i, s)), 1.0, sides='xXzZY', dice=i * .3 + s)
        for y in (.42, 1.12):
            x = s * (w - .047)
            box(min(x, x + s * .015), max(x, x + s * .015), y, y + .085, -th - .52, -th - .03, wood('beam', .85), 1.0, sides='xXyY', dice=y)


PIECES = {'ds_lattice': lattice, 'ds_shade_a': lambda: shade(RUST), 'ds_shade_b': lambda: shade(INDIGO), 'ds_shade_c': lambda: shade(OCHRE),
          'ds_rug_a': lambda: hanging(A.RUGS['a']), 'ds_rug_b': lambda: hanging(A.RUGS['b']), 'ds_reed': reed, 'ds_painted': painted, 'ds_niche': niche, 'ds_lamp': lamp,
          **{'ds_porch%d_%s' % (n, k): (lambda n=n, c=c: porch(n, c)) for n in (2, 3, 4) for k, c in (('r', None), ('a', RUST), ('b', INDIGO), ('c', OCHRE))},
          **{'ds_lean%d' % n: (lambda n=n: lean(n)) for n in (1, 2, 3)}, 'ds_horn': horn, 'ds_crest': crest, 'ds_dome': dome, 'ds_vault': vault,
          'ds_court': court, 'ds_court_pier': court_pier, 'ds_court_gate': court_gate, 'ds_court_end': lambda: court(.5)}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = [n for a in argv if a.startswith('--only=') for n in a[7:].split(',')]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    from desert_wares import WARES  # (it is made of this file's own ways of making)
    for name, make in {**PIECES, **WARES}.items():
        if only and name not in only:
            continue
        with part('in_' + name):
            make()
    for name, p in list(PARTS.items()):
        if p.f:
            o = build(p)
            o.users_collection[0].name = 'piece_' + name[3:]
            size = [max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box) for k in (0, 2, 1)]
            print('PIECE_', name[3:], [round(s, 2) for s in size], sum(len(f) - 2 for f in p.f), flush=True)
    out = os.path.join(BUILD, 'kit', 'desert.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == '__main__':
    main()
