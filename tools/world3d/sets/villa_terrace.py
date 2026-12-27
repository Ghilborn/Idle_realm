"""The villa on its terrace: pale limestone below, white plaster between dark timbers above, blue slates; a balustraded terrace towards the street
(S3-17; the recipe is GUIDE.md 7).

One bright place: the brass chandelier over a long table laid for ten. Emerald walls over ivory panels, a polished walnut floor, wine-red cloth.
Outside: lanterns on the piers of the steps, tall arched windows, red roses.
Front plan, 13 x 11, the street is below. Furniture along a wall stands in the wall's own row.

      0 1 2 3 4 5 6 7 8 9 0 1 2          UPSTAIRS   0 1 2 3 4 5 6 7 8 9 0 1 2
  0   S S S . d d d . l b F F h                     s s s . . w B n . B n w .    s the stair's opening   B bed   n night table with its lamp
  1   S . . . . . . . . . F F .                     s . . . . . B . . B . . .    w wardrobe   c chair, armchair   k books
  2   S . . . . . . . . h . . .                     s . . t . . . . . . . . .    t the reader's table and chair   K chest
  3   . . . c c . c c . h . t .                     . . . c . K . . c K . . c
  4   e . c T T T T T c . o t .                     k . . . . . . . . . . . .
  5   e . . c c . c c . . . . .                     k . . . . - / - - - / - -    the bedrooms' wall (it stands on the line), / their doors
  6   k . . . . . . . . . . . .                     k . . . . . . . . . . . .
  7   # # # # # # D # # # # # #                     # # # # #[u u u]# # # # #    u the seat in the bay over the door
  8   . . p . . . . . . . . . .      S stair   d sideboard   l floor light   b casks   F kitchen fire   h shelves   t kitchen table
  9   . . . . . . . . . o O o .      T the long table, c its chairs   e settle   k books   D house door   p bench   O garden table, o its chairs
 10   # # # # # # D # # # # # #      the balustrade, D the steps down to the street

THE HEIGHT. A set has one floor height in the game (SetNode.raised), so terrace, steps' top and rooms share h = 0 here, and the street lies at -RISE.
The json says "raised": RISE, and "steps" how high feet stand on the way up.

Much is the garden tavern's (stones, arches, shutters, leaves, roses, the --clean after a bake): it is read from that script, see tavern_() below.
Made with build_set.py villa_terrace --plan=front --bake --data, then this script with --clean, then Godot's import.
A sample: the back plan waits for the owner's yes.
"""
import math, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setkit import *  # noqa: E402,F403
import numpy as np
from setkit import core as core_  # noqa: E402
f, c, o = furniture, clutter, outside


def tavern_():
    """The garden tavern's own words, without its last lines (they would build the tavern)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tavern_garden.py')
    text = open(path, encoding='utf-8').read().split("\nif '--clean' in sys.argv")[0]
    text = text.replace("'tavern_garden'", "'villa_terrace'").replace("'tavern_garden_'", "'villa_terrace_'")  # (for clean(): whose light it mends)
    text = text.replace('BLUE.tinted(.24, .44, .80)', 'BLUE.tinted(.40, .07, .10)')  # (the straps of its shutters)
    m = types.ModuleType('garden')
    m.__file__ = path
    exec(compile(text, path, 'exec'), m.__dict__)
    return m


G = tavern_()
CLEAN = {0: ((.359, .406), (.594, .609), (.625, .719), (.688, .156), (.266, .25)), 23: ((0, 0), (0, .109), (0, .594), (.031, .219), (.109, .109), (.312, .078), (.562, .266)),
         25: ((.094, 0), (.422, .141), (.875, 0))}  # corners of clear squares in the pictures of plaster, mortar and marble


def clear(verts, faces, uvs, mat, smooth=False, twin='', plain=core_.add):
    """add() of the kit; but plaster, stone and paint come from the parts of their pictures that have no stains and no cracks: this house is well kept."""
    one = mat[0] if isinstance(mat, (list, np.ndarray)) else mat
    if one.get('layer') in CLEAN and len(uvs):
        q, w = np.array(uvs, float), .20 if one['layer'] != 25 else .11
        x, y = R.choice(CLEAN[one['layer']])
        for i, at in ((0, x), (1, y)):
            t = q[:, i] - q[:, i].min()
            t = t if t.max() <= w else w - np.abs(t % (2 * w) - w)  # (to and fro in the square)
            q[:, i] = at + .008 + t
        uvs = [tuple(v) for v in q]
    plain(verts, faces, uvs, mat, smooth, twin)


import setkit.build as build_  # noqa: E402
core_.add = build_.add = G.add = add = clear
W, D, H = 13, 11, 3.0        # H: a storey
HD = 8.0                     # the house's front wall; the terrace lies before it
RISE = .56                   # the terrace over the street: four steps
F = .30
MX = 6.5                     # the middle of the steps, the door and the bay
JET = .26                    # the upper storey stands out so far
EAVE, RIDGE = (5.52, HD + JET + .46), (9.75, 3.85)      # (h, z) of the big slope
BAY = (4.62, 8.38, 9.28)     # the bay over the door: from x to x, its face
BE, BR = 5.62, 8.12          # its eaves and its ridge
TX, TZ = 5.5, 4.5            # the long table's middle

LIME = M.plaster.tinted(.66, .68, .69)       # the villa's limestone, cooler than the tavern's
JOINT = M.plaster.tinted(.46, .44, .42)
WHITE = M.plaster.tinted(.92, .93, .94)
WINE = M.mortar.tinted(.62, .12, .16)
DARK = M.beam.tinted(.44, .36, .32)          # walnut timbers
WALNUT = M.table.tinted(.56, .42, .34)
IVORY = M.marble.tinted(1.0, .93, .78)       # (paint: the clear parts of the marble's picture)
GREEN = M.mortar.tinted(.12, .72, .50)      # the walls of the hall
GOLD = M.brass.tinted(1, .84, .48)
LINEN = M.marble.tinted(1, .98, .93)
PORCELAIN = M.marble.tinted(1, 1, 1)
VELVET = M.cloth.tinted(.62, .10, .14)
SLATES = [M.mortar.tinted(*t) for t in ((.17, .27, .52), (.21, .32, .58), (.15, .24, .45), (.24, .36, .62), (.21, .26, .50), (.13, .21, .40), (.27, .38, .60))]
LEAD = M.mortar.tinted(.50, .54, .62)
CHAND = (1.0, .60, .25)                      # the chandelier's light: more gold than the taverns' fires
G.LIME, G.JOINT, G.CREAM, G.BLUE, G.GREY = LIME, JOINT, WHITE, WINE, M.oak.tinted(.50, .44, .42)
shade, unit_, at5 = G.shade, G.unit_, G.at5
lime = lambda k=1.0: shade(LIME, k * .88, k * 1.10)
TO_CAM = np.array((.6124, .5, .6124))


def face(q, mat, out, uv=None):
    """A flat face that looks the way `out` points, however its corners were given."""
    q = [np.array(p, float) for p in q]
    n = sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1))
    if n @ np.array(out, float) < 0:
        q = q[::-1]
    flat(q, mat)


def put_(ax, at):
    """(along the wall, height, out of it) -> the place. 'z': a wall that looks south; 'x': one that looks east."""
    return (lambda u, y, d=0.0: (u, y, at + d)) if ax == 'z' else (lambda u, y, d=0.0: (at + d, y, u))


def bar(ax, at, u0, y0, u1, y1, d, mat, base=-.02):
    """A straight board on a wall, d thick. Where it is wide enough its seen edges are planed off: one piece of stored light in place of three."""
    put = put_(ax, at)
    foot = max(base, 0)
    k = (d - foot) * .48
    if min(u1 - u0, y1 - y0) < .03 and d < .07:  # (a glazing bar: nobody sees more of it than its face)
        return sheet([put(u0, y0, d), put(u1, y0, d), put(u1, y1, d), put(u0, y1, d)], [[0, 1, 2, 3]], mat, u1 - u0 > y1 - y0)
    if k > .42 * min(u1 - u0, y1 - y0):
        p, q = put(u0, y0, base), put(u1, y1, d)
        box(*[min(m, n) for m, n in zip(p, q)], *[max(m, n) for m, n in zip(p, q)], mat)
        return
    sheet([put(u0, y0, d), put(u1 - k, y0, d), put(u1 - k, y1 - k, d), put(u0, y1 - k, d), put(u1, y0, foot), put(u1, y1, foot), put(u0, y1, foot)], [[0, 1, 2, 3], [1, 4, 5, 2], [3, 2, 5, 6]], mat, u1 - u0 > y1 - y0)


def sheet(v, fs, mat, along=True):
    """Faces that belong together, the first of them looks at us; the grain runs along the first edge or up it."""
    v = np.array(v, float)
    a, b, c_ = v[fs[0][0]], v[fs[0][1]], v[fs[0][-1]]
    n = np.cross(b - a, c_ - a)
    r = unit_(b - a)
    t = unit_(np.cross(n, r))
    if n @ TO_CAM < 0:
        fs = [g[::-1] for g in fs]
    sp = getattr(mat, 'span', 2.0)
    ou, ov = R.random(), R.random()
    uv = [((q - a) @ r / sp + ou, (q - a) @ t / sp + ov) for q in v]
    uv = uv if along else [(y, x) for x, y in uv]
    add(v, fs, [uv[i] for g in fs for i in g], G.solid_(mat))


def hewn(p, q, w=.2, h=.2, mat=None, sag=.012, segs=None, up=None, chamfer=None):
    """beam() of the kit; but a timber that lies in a wall is only what one sees of it, its face and its two sloping edges."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    ax = 'x' if abs(d[0]) < .02 and p[0] > 8 and not abs(d[2]) < .02 > abs(d[1]) else 'z' if abs(d[2]) < .02 else ''
    if ax == 'x' and up is not None and tuple(up) == (0, 0, 1):
        ax = 'z'
    if not ax:
        return beam(p, q, w, h, mat, sag=sag, segs=segs, **({'up': up} if up else {}))
    out = np.array((1, 0, 0) if ax == 'x' else (0, 0, 1), float)
    wide, deep = (w, h) if up else (h, w)
    x = unit_(d)
    side = np.cross(out, x)
    n = segs or max(1, min(3, round(np.linalg.norm(d) / 1.6)))
    front, k = deep / 2, min(.034, wide * .28)
    v = []
    for i in range(n + 1):
        t = i / n
        m = p + d * t - np.array((0, 1, 0)) * sag * np.linalg.norm(d) / 2 * math.sin(math.pi * t) + side * (R.uniform(-.006, .006) if 0 < i < n else 0)
        f_ = 1 + (R.uniform(-.05, .05) if n > 1 else 0)
        v += [m - side * wide / 2 * f_ - out * .03, m - side * (wide / 2 * f_ - k) + out * front, m + side * (wide / 2 * f_ - k) + out * front, m + side * wide / 2 * f_ - out * .03]
    fs, uv, L, sp = [], [], np.linalg.norm(d), mat.span
    ou, ov = R.random(), R.random()
    for i in range(n):
        for j, (y0, y1) in enumerate(((-.07, 0), (0, wide), (wide, wide + .07))):
            fs.append([i * 4 + j, (i + 1) * 4 + j, (i + 1) * 4 + j + 1, i * 4 + j + 1])
            uv += [(i / n * L / sp + ou, y0 / sp + ov), ((i + 1) / n * L / sp + ou, y0 / sp + ov), ((i + 1) / n * L / sp + ou, y1 / sp + ov), (i / n * L / sp + ou, y1 / sp + ov)]
    add(v, fs, uv, G.solid_(mat))


def framed(ax, at, a, b, h0, h1, posts, wall, wood, post=.17, holes=(), thick=.16, proud=.05):
    """timber_wall() of the kit with hewn() for its timbers."""
    plaster(ax, at, a, b, h0, h1, wall, holes=holes)
    d = at + proud - thick / 2 + .02
    put = (lambda u, y: (u, y, d)) if ax == 'z' else (lambda u, y: (d, y, u))
    up = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    for u in posts:
        hewn(put(u, h0), put(u, h1), post, thick, wood, sag=0, up=up)
    hewn(put(a, h0 + .09), put(b, h0 + .09), thick, .18, wood, sag=0)
    hewn(put(a, h1 - .1), put(b, h1 - .1), thick + .06, .22, wood, sag=0)


# ---- stone ---------------------------------------------------------------------------------------------------------------------
def block(put, a0, a1, v0, v1, d, mat, cut=.022):
    """One dressed stone in a wall: its face and its bevels."""
    j = .007
    foot = [(a0 + j, v0 + j), (a1 - j, v0 + j), (a1 - j, v1 - j), (a0 + j, v1 - j)]
    r = lambda: R.uniform(.7, 1.5)
    k = min(cut, (a1 - a0) * .2, (v1 - v0) * .2)
    top = [(a0 + j, v0 + j + k * r()), (a1 - j - k * r(), v0 + j + k * r()), (a1 - j - k * r(), v1 - j - k * r()), (a0 + j, v1 - j - k * r())]
    v = [put(x, y, .001) for x, y in foot] + [put(x, y, d * R.uniform(.9, 1.08)) for x, y in top]
    ou, ov = R.random(), R.random()
    t = [(x / 3 + ou, y / 3 + ov) for x, y in foot + top]
    fs = [[4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(3)]  # (nobody ever sees the west side of one)
    a, b, c_ = (np.array(put(*q)) for q in ((0, 0, 0), (1, 0, 0), (0, 1, 0)))
    if np.cross(b - a, c_ - a) @ (np.array(put(0, 0, 1)) - a) < 0:
        fs = [g[::-1] for g in fs]
    add(v, fs, [t[i] for g in fs for i in g], G.solid_(mat), True)


def ashlar(ax, at, a, b, h0, h1, holes=(), long=.62, high=.30, d=.035, back=True, tone=(.88, 1.09)):
    """Dressed stones in level courses, cut to the openings. holes: (from, to, low, high)."""
    put = put_(ax, at)
    if back:
        plaster(ax, at - .004, a, b, h0, h1, JOINT, .0, holes=holes, step=3.0)
    n = max(1, round((h1 - h0) / high))
    for i in range(n):
        v0, v1 = h0 + (h1 - h0) * i / n, h0 + (h1 - h0) * (i + 1) / n
        gaps = sorted((p, q) for p, q, r, s in holes if r < v1 - .03 and s > v0 + .03)
        x, runs = a, []
        for p, q in gaps:
            runs.append((x, p))
            x = q
        runs.append((x, b))
        for p, q in runs:
            if q - p < .04:
                continue
            k = max(1, round((q - p) / long))
            cuts = [p] + [p + (q - p) * (j + (.5 if i % 2 and k > 1 else 0) + R.uniform(-.14, .14)) / k for j in range(1 - (i % 2 and k > 1), k)] + [q]
            for u0, u1 in zip(cuts, cuts[1:]):
                if u1 - u0 > .05:
                    block(put, u0, u1, v0, v1, d * R.uniform(.7, 1.25), shade(LIME, *tone))


def slab(x0, z0, x1, z1, h, thick, mat, bevel=.02):
    """A flat stone seen from above: its worn top, its south and east edges."""
    k = lambda: bevel * R.uniform(.7, 1.5)
    t = [(x0 + k(), z0 + k()), (x1 - k(), z0 + k()), (x1 - k(), z1 - k()), (x0 + k(), z1 - k())]
    b = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    y = h - bevel * .6
    v = [(x, h, z) for x, z in t] + [(x, y, z) for x, z in b] + [(x, h - thick, z) for x, z in b]
    fs = [[3, 2, 1, 0], [7, 6, 2, 3], [6, 5, 1, 2], [5, 4, 0, 1], [4, 7, 3, 0], [11, 10, 6, 7], [10, 9, 5, 6]]
    ou, ov = R.random(), R.random()
    add(v, fs, [((v[i][0] + v[i][1]) / 3 + ou, (v[i][2] + v[i][1]) / 3 + ov) for g in fs for i in g], G.solid_(mat), True)


def cap(x, z, h, r, mat=None):
    """The moulded top of a pier."""
    box(x - r - .05, h, z - r - .05, x + r + .05, h + .05, z + r + .05, mat or lime(1.04))
    box(x - r - .09, h + .05, z - r - .09, x + r + .09, h + .12, z + r + .09, mat or lime(1.08))


def pier(x, z, h0, h1, r=.17):
    n = max(1, round((h1 - h0) / .30))
    for i in range(n):
        a, b = h0 + (h1 - h0) * i / n, h0 + (h1 - h0) * (i + 1) / n
        box(x - r + R.uniform(-.004, .004), a + .005, z - r, x + r + R.uniform(-.004, .006), b - .005, z + r + R.uniform(-.004, .006), lime())
    cap(x, z, h1, r)


BAL = [(.060, 0), (.034, .055), (.066, .19), (.030, .36), (.056, .43)]


def balustrade(ax, at, a, b, h=0.0, high=.76, gap=.285):
    """Turned balusters between a plinth and a moulded rail."""
    put = put_(ax, at)
    n = max(1, round((b - a) / 1.15))
    for i in range(n):
        u0, u1 = a + (b - a) * i / n + .004, a + (b - a) * (i + 1) / n - .004
        for y0, y1, w in ((h, h + .13, .125), (h + high - .15, h + high - .07, .115), (h + high - .07, h + high, .155)):
            p, q = put(u0, y0, -w), put(u1, y1, w)
            box(p[0], p[1], p[2], q[0], q[1], q[2], lime(1.06 if y0 > .3 else 1.0))
    n = max(1, round((b - a) / gap))
    k = (high - .28) / BAL[-1][1]
    for i in range(n):
        x, y, z = put(a + (b - a) * (i + .5) / n, h + .13)
        lathe([(r * 1.06, q * k) for r, q in BAL], (x, y, z), lime(1.04), 6, 15, cap=False)


def urn(x, h, z, s=1.0, kind='rose'):
    lathe([(.13 * s, 0), (.12 * s, .04 * s), (.055 * s, .08 * s), (.06 * s, .13 * s), (.17 * s, .22 * s), (.20 * s, .34 * s), (.18 * s, .38 * s), (.235 * s, .43 * s), (.22 * s, .455 * s), (.16 * s, .43 * s), (0, .42 * s)], (x, h, z), lime(1.08), 10, cap=False)
    top = h + .44 * s
    if kind == 'rose':
        G.bush(x, top + .06 * s, z, .27 * s, 18, .9, (.15, .22), G.GREENS[:3])
        roses(x, top + .12 * s, z, .27 * s, 11)
    else:
        ball(x, top + .20 * s, z, .27 * s)


def ball(x, h, z, r, n=48):
    """Clipped box: small leaves close on a dark ball."""
    lathe([(0, -r * .86), (r * .62, -r * .60), (r * .86, 0), (r * .62, r * .60), (0, r * .86)], (x, h, z), M.leaves.tinted(.40, .60, .26), 9, cap=False)
    for i in range(n):
        a, e = i * 2.39996, math.asin(max(-1, min(1, 1 - 2 * (i + .5) / n)))
        d = np.array((math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e)))
        if d @ TO_CAM < -.15:
            continue
        G.leaf(np.array((x, h, z)) + d * r * R.uniform(.88, 1.0), d * .3 + (R.uniform(-1, 1), R.uniform(-.2, 1), R.uniform(-1, 1)), d + (0, .3, 0), r * R.uniform(.38, .54), R.choice([(.26, .50, .14), (.32, .58, .16), (.22, .44, .13), (.38, .64, .18)]), simple=True)


REDS = [(1, .10, .13), (1, .17, .17), (.90, .07, .14), (1, .55, .55)]


def rose(x, h, z, s, tint):
    """A full rose that looks up at the camera: a round of petals and its heart."""
    n = unit_(TO_CAM + np.array((R.uniform(-.35, .35), R.uniform(0, .4), R.uniform(-.35, .35))))
    a = unit_(np.cross(n, (R.uniform(-1, 1), .3, R.uniform(-1, 1))))
    b, p, t0 = np.cross(n, a), np.array((x, h, z), float), R.uniform(0, 1)
    for k, r, d, m, i in ((6, s, 0, 1.0, 0), (5, s * .56, s * .16, .62, .4)):
        q = [p + n * d + (a * math.cos(t0 + i + j * math.tau / k) + b * math.sin(t0 + i + j * math.tau / k)) * r * (1.0 if j % 2 else .86) for j in range(k)]
        face(q, M.canvas.tinted(*[v * m for v in tint]), n)


def roses(x, h, z, r, n, s=.050):
    for _ in range(n):
        a, q = R.uniform(0, 6.283), r * R.uniform(.35, 1.05)
        rose(x + math.cos(a) * q, h + R.uniform(-.02, .17) * r / .27, z + math.sin(a) * q, s * R.uniform(.85, 1.2), R.choice(REDS))


def climbing_rose(path, normal, n, wide=.24, bloom=.30, r=.045):
    G.climber(path, normal, n, wide, r, (.13, .21), start=.08)
    n0 = unit_(normal)
    side = unit_(np.cross((0, 1, 0), n0))
    for _ in range(round(n * bloom)):
        p, _d = G.along(path, .12 + .88 * R.random())
        p = p + side * R.gauss(0, wide * .7) + np.array((0, R.gauss(0, wide * .5), 0)) + n0 * R.uniform(.18, .27)
        rose(*p, .060 * R.uniform(.8, 1.2), R.choice(REDS))


# ---- slates --------------------------------------------------------------------------------------------------------------------
def slates(a0, a1, top, foot, name, axis='x', parts=2, wide=.44, step=.385, sag=.05, keep=None, bands=(), thick=.036):
    """A slope of slates, every one a piece of its own with an edge; the rows named in `bands` are cut round like scales.
    axis 'x': the ridge runs along x, the slope falls south; 'z': it falls east. keep(a, t) -> False leaves a slate out."""
    top, foot = np.array(top, float), np.array(foot, float)
    L = np.linalg.norm(foot - top)
    rows, n = round(L / step), round((a1 - a0) / wide)
    nrm = np.array((abs(foot[1] - top[1]), top[0] - foot[0])) / L
    w, mid, half = (a1 - a0) / n, (a0 + a1) / 2, (a1 - a0) / 2
    for r in range(rows):
        k = min(parts - 1, int((rows - 1 - r) * parts / rows))
        scale = (rows - 1 - r) in bands
        with part(name % k if '%' in name else name):
            for i in range(-1, n + 1):
                p0, p1 = a0 + (i + .5 * (r % 2)) * w, a0 + (i + 1 + .5 * (r % 2)) * w
                p0, p1 = max(p0, a0) + .006, min(p1, a1) - .006
                if p1 - p0 < .05 or keep and not keep((p0 + p1) / 2, (r + .5) / rows):
                    continue
                t0, t1 = max(0, (r - .42) / rows), (r + 1) / rows + (R.uniform(-.004, .026) / L if not scale else .012 / L)
                lift, tw = R.uniform(0, .012), R.uniform(-.008, .008)
                dip = lambda a: sag * (1 - ((a - mid) / half) ** 2)

                def at(a, t, up):
                    q = top + (foot - top) * t + nrm * up
                    return (a, q[0] - dip(a), q[1]) if axis == 'x' else (q[1], q[0] - dip(a), a)
                e, b = thick + lift, (p1 - p0)
                if scale and b > .3:
                    s = (t1 - t0) * .24
                    low = [(p0, t1 - s), (p0 + b * .27, t1), (p1 - b * .27, t1), (p1, t1 - s)]
                else:
                    low = [(p0, t1), (p1, t1)]
                ring = [at(p0, t0, .004), *[at(a, t, e + tw * (1 if a < (p0 + p1) / 2 else -1)) for a, t in low], at(p1, t0, .004)]
                under = [at(a, t + .030 / L, .002) for a, t in low]  # (a worn edge, not a sharp one: it shares its light with the face)
                m, ou, ov = G.solid_(R.choice(SLATES)), R.random(), R.random()
                v = ring + under
                k_ = len(low)
                fs = [list(range(k_ + 2))]
                fs += [[k_ + 2 + j, k_ + 3 + j, 2 + j, 1 + j] for j in range(k_ - 1)]
                uv = [((p0 if q in (0, 1) else p1) / 3 + ou, (0 if q in (0, k_ + 1) else .12) + ov) for q in range(k_ + 2)] + [(p0 / 3 + ou + .02 * (q % 4), ov + .2) for q in range(4 * (k_ - 1))]
                if axis == 'z':
                    fs = [g[::-1] for g in fs]
                    uv = uv[:k_ + 2][::-1] + uv[k_ + 2:]
                add(v, fs, uv, m)


def ridge_lead(p, q, r=.10, sag=.05, step=1.1):
    """Lead rolled over the ridge in lengths, a seam at each joint."""
    p, q = np.array(p, float), np.array(q, float)
    L = np.linalg.norm(q - p)
    n = max(1, round(L / step))
    dip = lambda t: np.array((0, sag * (1 - (2 * t - 1) ** 2), 0))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        beam(p + (q - p) * t0 - dip(t0), p + (q - p) * t1 - dip(t1), r * 2.1, r * 1.3, shade(LEAD, .9, 1.1), sag=0, chamfer=.05, segs=1)
        e = p + (q - p) * t0 - dip(t0)
        d = (q - p) / L * .035
        beam(e - d, e + d, r * 2.5, r * 1.6, LEAD.tinted(.62, .66, .74), sag=0, chamfer=.05, segs=1)


def finial(x, h, z, s=1.0):
    lathe([(.07 * s, 0), (.05 * s, .10 * s), (.02 * s, .16 * s), (.075 * s, .27 * s), (.03 * s, .38 * s), (.045 * s, .44 * s), (.0, .78 * s)], (x, h, z), GOLD, 8, cap=False)


def chimney(x0, z0, x1, z1, h0, h1):
    ashlar('z', z1, x0, x1, h0, h1, long=.46, high=.30, d=.035)
    ashlar('x', x1, z0, z1, h0, h1, long=.46, high=.30, d=.035)
    for i, r in enumerate((.06, .13, .05)):
        box(x0 - r, h1 + i * .10, z0 - r, x1 + r, h1 + .095 + i * .10, z1 + r, lime(1.05))
    n = 3
    for i in range(n):
        lathe([(.12, 0), (.095, .24), (.13, .30), (.09, .30), (.08, .20)], (x0 + (x1 - x0) * (i + .5) / n, h1 + .29, (z0 + z1) / 2), M.adobe.tinted(.74, .52, .44), 8, cap=False)


# ---- windows -------------------------------------------------------------------------------------------------------------------
def tall_window(ax, at, mid, low, w, h, rise=.22, level=.9, curtain=0.0, blinds=True):
    """An arched window in dressed stone: glass, white bars, wine-red shutters."""
    put, up = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    a, b, sp = mid - w / 2, mid + w / 2, low + h - rise
    out = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    arc = G.arch(ax, at - .015, mid, sp, w + .02, rise, 7, .22, .15, None)
    pane = [(a, low), (b, low)] + [(min(max(u, a), b), y) for u, y in arc[::-1]]
    face([put(u, y, .006) for u, y in pane], glow('B', level=level, shown=G.PANE_), out)
    if curtain:
        for s, u in ((1, a), (-1, b)):
            t = u + s * w * curtain * R.uniform(.85, 1.15)
            face([put(u, low, .012), put(t, low, .012), put(t - s * w * .05, sp + rise * .4, .012), put(u, sp, .012)], glow('B', level=round(level * .38, 2), shown=G.PANE_), out)
    for u0, u1 in ((a - .005, a + .05), (b - .05, b + .005), (mid - .026, mid + .026)):
        bar(ax, at, u0, low, u1, sp + (rise - .02 if u0 > a + .1 and u1 < b - .1 else 0), .055, IVORY, .014)
    for y, k in ((low + .025, .025), (low + (sp - low) * .36, .017), (low + (sp - low) * .70, .017), (sp, .024)):
        bar(ax, at, a, y - k, b, y + k, .05, IVORY, .014)
    y = low
    while y < sp - .06:  # the jambs' stones, long and short in turn
        q = min(R.uniform(.24, .32), sp - y)
        for s in (-1, 1):
            k = R.choice([.15, .23])
            u = mid + s * w / 2
            bar(ax, at, min(u, u + s * k), y + .005, max(u, u + s * k), y + q - .005, R.uniform(.062, .078), lime(1.06))
        y += q
    bar(ax, at, a - .22, low - .15, b + .22, low, .13, lime(1.08))
    if blinds:
        for s in (-1, 1):
            G.shutter(ax, at + .035, mid + s * (w / 2 + .19), s, low, sp - low, w * .40, R.uniform(.004, .02))


def upper_window(ax, at, mid, low, w, h, level=.8, curtain=.2, lights=2, boxed=False, frame=None):
    """A window between the timbers: white bars, a small moulded head; boxed: roses under it."""
    put = put_(ax, at)
    out = (0, 0, 1) if ax == 'z' else (1, 0, 0)
    DARK = frame or globals()['DARK']
    a, b = mid - w / 2, mid + w / 2
    face([put(a, low, .012), put(b, low, .012), put(b, low + h, .012), put(a, low + h, .012)], glow('B', level=level, shown=G.PANE_), out)
    if curtain:
        for s, u in ((1, a), (-1, b)):
            t = u + s * w * curtain * R.uniform(.8, 1.2)
            face([put(u, low, .018), put(t, low, .018), put(t, low + h, .018), put(u, low + h, .018)], glow('B', level=round(level * .38, 2), shown=G.PANE_), out)
    for u0, u1 in ((a - .085, a), (b, b + .085)):
        bar(ax, at, u0, low - .06, u1, low + h + .06, .10, DARK)
    bar(ax, at, a - .13, low - .12, b + .13, low - .02, .16, DARK), bar(ax, at, a - .13, low + h + .02, b + .13, low + h + .12, .15, DARK)
    for i in range(1, lights):
        u = a + w * i / lights
        bar(ax, at, u - .035, low, u + .035, low + h, .085, DARK)
    for i in range(lights):
        u = a + w * (i + .5) / lights
        bar(ax, at, u - .012, low, u + .012, low + h, .045, IVORY)
    for y in (.34, .67):
        bar(ax, at, a, low + h * y - .012, b, low + h * y + .012, .042, IVORY)
    if boxed:
        bar(ax, at, a - .06, low - .34, b + .06, low - .12, .30, WINE)
        for i in range(max(3, round(w / .20))):
            u = a + (i + .5) * w / max(3, round(w / .20))
            x, y, z = put(u, low - .08, .20)
            G.bush(x, y, z, .14, 7, 1.0, (.10, .15), G.GREENS[:4])
            roses(x, y + .10, z + (0 if ax == 'x' else .02), .13, 2, .062)


# ---- the ground floor's rooms --------------------------------------------------------------------------------------------------
def clip(poly, x0, z0, x1, z1):
    for ax, lim, s in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = (p[ax] - lim) * s, (q[ax] - lim) * s
            if a >= 0:
                out.append(p)
            if a * b < 0:
                t = a / (a - b)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def herringbone(x0, z0, x1, z1, h=0.0, mat=None, w=.215, k=4, border=.26):
    """Polished blocks laid as a herring's bones, a darker border round them."""
    mat = mat or WALNUT
    face([(x0, h - .012, z0), (x1, h - .012, z0), (x1, h - .012, z1), (x0, h - .012, z1)], mat.tinted(*[v * .52 for v in mat.tint]), (0, 1, 0))
    kinds = [mat.tinted(*[v * q for v in mat.tint]) for q in (.80, .90, 1.0, 1.10, 1.22)]
    a, b, e, g = x0 + border, z0 + border, x1 - border, z1 - border
    L, r2 = w * k, math.sqrt(.5)
    turn_ = lambda u, v: ((u - v) * r2 + (a + e) / 2, (u + v) * r2 + (b + g) / 2)
    n = int(max(e - a, g - b) / w * .95) + k
    j = .0035
    for i in range(-n, n):
        for m_ in range(-n, n):
            for kind in (0, 1):  # (i counts up the stairs of the pattern, m_ the rows of it)
                u, v = i * w + m_ * L, i * w - m_ * L
                q = [(u, v), (u + L, v), (u + L, v + w), (u, v + w)] if kind == 0 else [(u - w + w, v + w), (u + w, v + w), (u + w, v + w + L), (u, v + w + L)]
                s = [(q[0][0] + j, q[0][1] + j), (q[1][0] - j, q[1][1] + j), (q[2][0] - j, q[2][1] - j), (q[3][0] + j, q[3][1] - j)]
                p = clip([turn_(*t) for t in s], a, b, e, g)
                if not p:
                    continue
                ax = kind == 0
                m, sp, o1, o2 = R.choice(kinds), 1.6, R.random(), R.random()
                y = h + R.uniform(-.002, .003)
                inv = [((px - (a + e) / 2) * r2 + (pz - (b + g) / 2) * r2, -(px - (a + e) / 2) * r2 + (pz - (b + g) / 2) * r2) for px, pz in p]
                t = [((U if ax else V) / sp + o1, (V if ax else U) / sp + o2) for U, V in inv]
                vs = [(px, y, pz) for px, pz in p]
                nn = np.cross(np.array(vs[1]) - vs[0], np.array(vs[2]) - vs[0])
                if nn[1] < 0:
                    vs, t = vs[::-1], t[::-1]
                add(vs, [list(range(len(vs)))], t, G.solid_(m))
    rim = mat.tinted(*[v * .74 for v in mat.tint])
    for i in range(2):
        q, t = i * border / 2, border / 2 - .006
        planks(x0 + q, z0 + q, x1 - q, z0 + q + t, h, rim, .3, 'x', False, differ=.08), planks(x0 + q, z1 - q - t, x1 - q, z1 - q, h, rim, .3, 'x', False, differ=.08)
        planks(x0 + q, z0 + q + t, x0 + q + t, z1 - q - t, h, rim, .3, 'z', False, differ=.08), planks(x1 - q - t, z0 + q + t, x1 - q, z1 - q - t, h, rim, .3, 'z', False, differ=.08)


def panelling(ax, a, b, h=0.0, at=F, high=.98, wood=None, line=GOLD, wide=.78):
    """Ivory panels to the height of a chair's back, a gilt line under the rail."""
    wood = wood or IVORY
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    face([put(a, h, .02), put(b, h, .02), put(b, h + high, .02), put(a, h + high, .02)], wood, out)
    bar(ax, at, a, h, b, h + .16, .055, shade(wood, .92, .98)), bar(ax, at, a, h + high, b, h + high + .07, .075, wood)
    bar(ax, at, a, h + high - .045, b, h + high - .02, .034, line)
    n = max(1, round((b - a) / wide))
    for i in range(n):
        u0, u1, y0, y1 = a + (b - a) * i / n + .07, a + (b - a) * (i + 1) / n - .07, h + .24, h + high - .13
        for q in ((u0, y0, u1, y0 + .035), (u0, y1 - .035, u1, y1), (u0, y0, u0 + .035, y1), (u1 - .035, y0, u1, y1)):
            bar(ax, at, *q, .042, shade(wood, .98, 1.02), .019)


def motifs(ax, a, b, h0, h1, holes=(), at=F, step=.60, mat=None, s=.062):
    """A small gilt lozenge again and again on the cloth of a wall, every second row between the others."""
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    y, j = h0 + .16, 0
    while y < h1 - .08:
        u = a + step * (.5 if j % 2 else 1.0)
        while u < b - .1:
            if not any(p - .08 < u < q + .08 and r - .08 < y < t + .08 for p, q, r, t in holes):
                face([put(u - s * .62, y, .024), put(u, y - s, .024), put(u + s * .62, y, .024), put(u, y + s, .024)], mat or GOLD.tinted(.62, .52, .26), out)
            u += step
        y, j = y + step * .62, j + 1


def cornice(ax, a, b, h, at=F, mat=None):
    for y0, y1, d, m in ((-.24, -.19, .05, GOLD), (-.19, -.09, .09, mat or IVORY), (-.09, 0, .16, mat or IVORY)):
        bar(ax, at, a, h + y0, b, h + y1, d, m)


def drape(ax, at, u0, u1, h0, h1, mat, tie=1, folds=5):
    """A curtain gathered by a cord: tie 1 keeps to its left side, -1 to its right."""
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    n = folds * 2
    w = u1 - u0
    rows = [(h1, 1.0), (h1 - (h1 - h0) * .30, .92), (h1 - (h1 - h0) * .58, .36), (h1 - (h1 - h0) * .64, .34), (h0, .62)]
    v = []
    for y, k in rows:
        for i in range(n + 1):
            u = u0 + w * k * i / n if tie > 0 else u1 - w * k * (1 - i / n)
            v.append(put(u, y + (0 if y == h1 else R.uniform(-.008, .008)), .055 + (.045 if i % 2 else 0) + (.02 if k < .4 else 0)))
    fs, uv = [], []
    for r in range(len(rows) - 1):
        for i in range(n):
            q = [(r + 1) * (n + 1) + i, (r + 1) * (n + 1) + i + 1, r * (n + 1) + i + 1, r * (n + 1) + i]
            fs.append(q if ax == 'z' else q[::-1])
            t = [(i * .17, (r + 1) * .8), (i * .17 + .17, (r + 1) * .8), (i * .17 + .17, r * .8), (i * .17, r * .8)]  # (a finer weave than sackcloth)
            uv += t if ax == 'z' else t[::-1]
    add(v, fs, uv, G.solid_(mat), True)
    u = u0 + w * .17 if tie > 0 else u1 - w * .17
    bar(ax, at, u - w * .19, h1 - (h1 - h0) * .635, u + w * .19, h1 - (h1 - h0) * .585, .135, GOLD)


def room_window(ax, mid, low, w, h, cloth=VELVET, at=F):
    """A tall window seen from the room: dark glass, white bars, curtains on a brass rod."""
    put, out = put_(ax, at), (0, 0, 1) if ax == 'z' else (1, 0, 0)
    a, b = mid - w / 2, mid + w / 2
    face([put(a, low, .02), put(b, low, .02), put(b, low + h, .02), put(a, low + h, .02)], M.window_dark, out)
    for u0, y0, u1, y1, d in ((a - .09, low - .05, a, low + h + .08, .07), (b, low - .05, b + .09, low + h + .08, .07), (a - .09, low + h, b + .09, low + h + .09, .07), (a - .14, low - .09, b + .14, low, .13)):
        bar(ax, at, u0, y0, u1, y1, d, IVORY)
    for i in range(1, 4):
        k = .022 if i == 2 else .012
        bar(ax, at, a + w * i / 4 - k, low, a + w * i / 4 + k, low + h, .05, IVORY)
    for y in (.27, .54, .80):
        bar(ax, at, a, low + h * y - .012, b, low + h * y + .012, .046, IVORY)
    y = low + h + .20
    p, q = put(a - .42, y, .13), put(b + .42, y, .13)
    tube([p, q], .018, GOLD, 5)
    for e in (p, q):
        lathe([(0, -.045), (.045, 0), (0, .045)], e, GOLD, 6, cap=False)
    drape(ax, at, a - .38, a + w * .24, low - .55 if low > .7 else .03, y - .01, cloth, 1)
    drape(ax, at, b - w * .24, b + .38, low - .55 if low > .7 else .03, y - .01, cloth, -1)


HOLES_N = [(4.55, 6.45, 1.05, 2.60)]
HOLES_W = [(4.55, 6.05, .95, 2.60)]


def rooms_below(S):
    with part('in_floor'):
        herringbone(F, F, 9.0, HD - F)
        stones((9.0, -.022, HD - F), (1, 0, 0), (0, 0, -1), W - F - 9.0, HD - 2 * F, M.plaster.tinted(.80, .50, .38), (.42, .42), .020, .024, skew=.03, mortar=JOINT.tinted(.46, .38, .33), tone=lambda u, v: at5(u, v, .84, 1.08))
        for i in range(2):  # the threshold, two worn stones that meet the terrace
            slab(6.0 + i * .50, HD - F - .03, 6.495 + i * .505, HD + .12, .018, .05, lime(1.06))
    with part('in_walls'):
        plaster('x', F, F, HD, .9, H, GREEN, .006, holes=[(q[0], q[1], q[2], q[3]) for q in HOLES_W])
        plaster('z', F, F, 9.0, .9, H, GREEN, .006, holes=[(q[0], q[1], q[2], q[3]) for q in HOLES_N])
        plaster('z', F, 9.0, W, 0, H, WHITE, .016)
        panelling('x', .3, HD), panelling('z', .3, 9.0)
        motifs('x', .3, HD, 1.05, 2.76, [(a - .4, b + .4, 0, 3) for a, b, _, _ in HOLES_W] + [(3.55, 4.15, 1.4, 2.7)])
        motifs('z', .3, 9.0, 1.05, 2.76, [(a - .4, b + .4, 0, 3) for a, b, _, _ in HOLES_N] + [(3.55, 4.20, 1.3, 2.6), (6.85, 7.5, 1.3, 2.6)])
        cornice('x', .3, HD, H), cornice('z', .3, 9.0, H)
        room_window('x', 5.3, 1.0, 1.36, 1.52), room_window('z', TX, 1.10, 1.76, 1.42)
        cornice('z', 9.0, W, H, mat=DARK)
        # the kitchen's low wall on the line x = 9, its frame, and the beam that carries the chandelier
        ashlar('x', 9.08, F, 4.62, 0, .92, long=.44, high=.23, d=.03)
        ashlar('z', 4.66, 8.92, 9.08, 0, .92, long=.44, high=.23, d=.02)
        face([(8.92, 0, F), (8.92, 0, 4.66), (8.92, .92, 4.66), (8.92, .92, F)], IVORY, (-1, 0, 0))
        beam((9.0, .96, F), (9.0, .96, 4.74), .30, .09, WALNUT, sag=0)
        for z in (F + .10, 2.45, 4.56):
            beam((9.0, 1.0, z), (9.0, H - .22, z), .16, .16, DARK, sag=0)
        beam((9.0, H - .12, F), (9.0, H - .12, 4.80), .19, .21, DARK, sag=.004)
        for z, s in ((2.45, 1), (2.45, -1), (4.56, -1)):
            beam((9.0, 2.26, z + s * .05), (9.0, 2.74, z + s * .50), .10, .11, DARK, sag=0)
        beam((F, H - .12, TZ), (9.05, H - .12, TZ), .19, .21, DARK, sag=.006, segs=5)
        beam((F + .02, 2.30, TZ), (.78, 2.76, TZ), .13, .13, DARK, sag=0)  # its bracket at the west wall
        obox((F + .05, 2.24, TZ), (.14, .16, .20), GOLD)
        lathe([(.0, 0), (.13, .02), (.16, .05), (.12, .08)], (TX, H - .30, TZ), GOLD, 10)


# ---- the stair -----------------------------------------------------------------------------------------------------------------
SX, SZ, GO, UP = 1.15, 1.15, .375, 3.0 / 16


def stair(S, high=H):
    """Sixteen steps round the back corner, flush on both walls: six up the west wall, three that turn, six along the north wall."""
    tread, white = WALNUT.tinted(.66, .50, .40), IVORY
    rug = VELVET
    with part('in_stair'):
        for i in range(6):  # the first flight goes north
            h, z = UP * (i + 1), SZ + GO * (6 - i)
            wide = .10 if i == 0 else 0
            box(F, h - .045, z - GO - .01, SX + .03 + wide, h, z + .03, tread, 'x')
            box(F, h - UP, z - GO, SX + wide, h - .045, z, white)
            face([(.44, h + .004, z - GO), (1.00, h + .004, z - GO), (1.00, h + .004, z + .034), (.44, h + .004, z + .034)], rug, (0, 1, 0))
            face([(.44, h - UP + .004, z + .036), (1.00, h - UP + .004, z + .036), (1.00, h + .004, z + .036), (.44, h + .004, z + .036)], rug, (0, 0, 1))
        t = .85 * math.tan(math.radians(30))
        P_, a, b = (SX, SZ), (F, SZ - t), (SX - t, F)
        for k, ring in enumerate((((F, SZ), a), (a, (F, F), b), (b, (SX, F)))):  # three that turn
            h = UP * (7 + k)
            q = [P_] + list(ring)
            face([(x, h, z) for x, z in q], tread, (0, 1, 0))
            u, v = P_, q[1]
            way = ((0, 0, 1), (.5, 0, .87), (.87, 0, .5))[k]
            face([(u[0], h - UP, u[1]), (v[0], h - UP, v[1]), (v[0], h, v[1]), (u[0], h, u[1])], white, way)
            m = lambda p, s: (P_[0] + (p[0] - P_[0]) * s, P_[1] + (p[1] - P_[1]) * s)
            strip = [m(q[1], .18), *[m(p, .82) for p in q[1:]], m(q[-1], .18)]
            face([(x, h + .004, z) for x, z in strip], rug, (0, 1, 0))
            e, g_ = m(q[1], .18), m(q[1], .82)
            off = np.array(way) * .004
            face([tuple(np.array(p) + off) for p in ((e[0], h - UP, e[1]), (g_[0], h - UP, g_[1]), (g_[0], h + .004, g_[1]), (e[0], h + .004, e[1]))], rug, way)
        for i in range(6):  # the second goes east
            h, x = UP * (10 + i) - .012, SX + GO * i
            box(x - .03, h - .045, F, x + GO + .01, h, SZ + .03, tread, 'z')
            face([(x, h - UP, F), (x, h - UP, SZ), (x, h - .045, SZ), (x, h - .045, F)], white, (-1, 0, 0))
            face([(x - .03, h + .004, .44), (x + GO, h + .004, .44), (x + GO, h + .004, 1.00), (x - .03, h + .004, 1.00)], rug, (0, 1, 0))
        # what carries them: panelled sides that look into the room
        for i in range(6):
            h, z = UP * (i + 1) - .045, SZ + GO * (6 - i)
            face([(SX, 0, z), (SX, 0, z - GO), (SX, h, z - GO), (SX, h, z)], white, (1, 0, 0))
            h2, x = UP * (10 + i) - .045, SX + GO * i
            face([(x, 0, SZ), (x + GO, 0, SZ), (x + GO, h2, SZ), (x, h2, SZ)], white, (0, 0, 1))
        face([(SX, 0, SZ), (SX, 0, F), (SX, UP * 9, F), (SX, UP * 9, SZ)], white, (1, 0, 0))
        x1 = SX + GO * 6
        face([(x1, 0, SZ), (x1, 0, F), (x1, H - .02, F), (x1, H - .02, SZ)], white, (1, 0, 0))
        # mouldings on them: a foot, a rail that climbs with the steps, uprights, a door to what is kept under the stair
        dim, rise_ = shade(IVORY, .82, .84), UP / GO
        for ax, at, u0, u1, y0 in (('x', SX, SZ + .04, SZ + GO * 6, None), ('z', SZ, SX, SX + GO * 6, UP * 9)):
            put = put_(ax, at)
            bar(ax, at, u0, .0, u1, .15, .035, dim)
            line = (lambda u: UP * .5 + (SZ + GO * 6 - u) * rise_ - .14) if ax == 'x' else (lambda u: y0 + (u - SX) * rise_ - .06)
            for drop, k, m in ((0, .075, dim), (-.075, .022, GOLD)):
                beam(put(u0, line(u0) + drop, .015), put(u1, line(u1) + drop, .015), .05, k, m, sag=0)
            n = 4
            for i in range(n + 1):
                u = u0 + .04 + (u1 - u0 - .08) * i / n
                if line(u) > .30 and not (ax == 'z' and 0 < i < n and i != 1):
                    bar(ax, at, u - .035, .15, u + .035, line(u) - .06, .03, dim)
        put = put_('z', SZ)
        for q, m, d in (((2.02, .02, 2.86, 1.92), dim, .045), ((2.08, .03, 2.80, 1.86), WALNUT, .06)):
            bar('z', SZ, *q, d, m)
        for y0, y1 in ((.16, .82), (.94, 1.72)):
            for u0, u1 in ((2.16, 2.40), (2.48, 2.72)):
                bar('z', SZ, u0, y0, u1, y1, .078, WALNUT.tinted(.74, .56, .45))
        lathe([(.014, 0), (.032, .02), (0, .05)], put(2.74, .98, .06), GOLD, 7, 0, 90, cap=False)
        rails(S, 0.0)
        # the head beam where the upper floor begins, on its post
        beam((x1 + .02, H - .35, F), (x1 + .02, H - .35, SZ + .08), .14, .19, DARK, sag=0)
        beam((x1 + .02, 0, SZ + .02), (x1 + .02, H - .26, SZ + .02), .13, .13, WALNUT, sag=0)


def newel(x, h, z, high, r=.055, ball_=True):
    box(x - r, h, z - r, x + r, h + high, z + r, WALNUT)
    box(x - r - .02, h + high, z - r - .02, x + r + .02, h + high + .035, z + r + .02, WALNUT)
    if ball_:
        lathe([(.02, 0), (.05, .045), (.05, .075), (.0, .125)], (x, h + high + .03, z), GOLD, 8, cap=False)


def spindles(p, q, n, high=.80):
    """Turned spindles from p to q, whose heights are those of the steps' edge."""
    for i in range(n):
        x, h, z = np.array(p) + (np.array(q) - p) * (i + .5) / n
        lathe([(.022, 0), (.016, .12), (.028, .30), (.014, .55), (.018, high)], (x, h, z), IVORY, 5, cap=False)


def rails(S, h):
    x, z = SX + .0, SZ + .0
    hr = .86
    newel(x, UP * 0 + h, SZ + GO * 6 + .02, 1.12)
    newel(x, UP * 7 + h - .3, z, 1.35)
    for i in range(6):
        y = UP * (i + 1) + h
        spindles((x, y, SZ + GO * (6 - i)), (x, y, SZ + GO * (5 - i)), 2, hr - .10 + UP * .25)
        y2 = UP * (10 + i) + h
        spindles((SX + GO * i, y2, z), (SX + GO * (i + 1), y2, z), 2, hr - .10 + UP * .25)
    beam((x, h + UP * .6 + hr, SZ + GO * 6), (x, h + UP * 6.6 + hr, z), .07, .065, WALNUT, sag=0, chamfer=.02)
    beam((x, h + UP * 9.6 + hr, z), (SX + GO * 6, h + UP * 15.6 + hr, z), .07, .065, WALNUT, sag=0, chamfer=.02)


# ---- the hall ------------------------------------------------------------------------------------------------------------------
def chandelier(S, x, h, z, top):
    """Brass, two rings of candles on curved arms, strings of cut glass; it hangs on a chain from the beam."""
    k = 0
    lathe([(.0, -.20), (.035, -.17), (.02, -.13), (.085, -.06), (.10, .0), (.045, .07), (.03, .18), (.06, .24), (.025, .32), (.022, .46), (.05, .52), (.012, .60)], (x, h, z), GOLD, 9, cap=False)
    lathe([(0, -.28), (.032, -.235), (0, -.19)], (x, h, z), glow('C', CHAND, level=.6), 6, cap=False)
    y = h + .58
    while y < top:  # the chain
        a = math.radians(45 if k % 2 else -45)
        obox((x, y + .035, z), (.045, .085, .012), GOLD, 45 if k % 2 else -45)
        y, k = y + .062, k + 1
    for n, r, y0, first in ((8, .74, .06, .2), (5, .40, .30, .5)):
        for i in range(n):
            a = first + i * math.tau / n
            u = np.array((math.cos(a), 0, math.sin(a)))
            q = np.array((x, h, z))
            p = [q + u * .05 + (0, y0, 0), q + u * r * .38 + (0, y0 - .15, 0), q + u * r * .74 + (0, y0 - .14, 0), q + u * r + (0, y0 + .0, 0)]
            tube(p, [.017, .015, .014, .012], GOLD, 4)
            e = q + u * r + (0, y0, 0)
            lathe([(.015, -.02), (.055, .012), (.052, .020), (.022, .016)], e, GOLD, 7, cap=False)
            lathe([(.019, .01), (.018, .13)], e, M.wax, 5)
            lathe([(.006, 0), (.026, .035), (.017, .085), (.001, .15)], e + (0, .125, 0), glow('C', CHAND), 5, R.uniform(0, 90), cap=False)
            lathe([(0, -.115), (.020, -.075), (0, -.03)], e, glow('C', CHAND, level=.45), 4, cap=False)
            S.fx('candle', tuple(round(float(v), 3) for v in e + (0, .13, 0))) if n == 8 and i % 2 == 0 else None
        for i in range(n):  # glass between the arms
            a, b = first + i * math.tau / n, first + (i + 1) * math.tau / n
            for t in (.33, .67):
                w = a + (b - a) * t
                sagg = .15 * 4 * t * (1 - t)
                lathe([(0, -.024), (.017, 0), (0, .024)], (x + math.cos(w) * r * .93, h + y0 - .03 - sagg * .6, z + math.sin(w) * r * .93), glow('C', CHAND, level=.35), 4, cap=False)


def skirt(x0, z0, x1, z1, h, drop, mat):
    """The cloth's hanging sides, in soft folds, south and east (the others are never seen)."""
    for ax in ('z', 'x'):
        a, b = (x0, x1) if ax == 'z' else (z0, z1)
        n = round((b - a) / .13)
        at = z1 if ax == 'z' else x1
        v, fs, uv = [], [], []
        for y, k in ((h, 0.0), (h - drop * .4, .6), (h - drop, 1.0)):
            for i in range(n + 1):
                d = (.012 + .040 * k * (.5 + .5 * math.cos(i * math.pi + math.sin(i * .7)))) if 0 < i < n else .03 * k + .004
                u = a + (b - a) * i / n
                yy = y + (R.uniform(-.012, .012) if k == 1.0 else 0)
                v.append((u, yy, at + d) if ax == 'z' else (at + d, yy, u))
        for r in range(2):
            for i in range(n):
                q = [(r + 1) * (n + 1) + i, (r + 1) * (n + 1) + i + 1, r * (n + 1) + i + 1, r * (n + 1) + i]
                fs.append(q if ax == 'z' else q[::-1])
                t = [(i * .09, r * .2 + .2), (i * .09 + .09, r * .2 + .2), (i * .09 + .09, r * .2), (i * .09, r * .2)]
                uv += t if ax == 'z' else t[::-1]
        add(v, fs, uv, G.solid_(mat), True)


def goblet(x, h, z, s=1.0, wine=True):
    lathe([(.036 * s, 0), (.010 * s, .012 * s), (.009 * s, .075 * s), (.034 * s, .105 * s), (.040 * s, .15 * s), (.034 * s, .19 * s), (.028 * s, .165 * s), (0, .16 * s)], (x, h, z), GOLD if not wine else M.glass.tinted(.95, .95, .9), 7, cap=False)
    if wine:
        lathe([(.034 * s, .168 * s), (0, .168 * s)], (x, h + .004, z), M.glass.tinted(.75, .10, .12), 7, cap=False)


def candelabrum(S, x, h, z, turn=0.0, group='C'):
    lathe([(.085, 0), (.05, .03), (.02, .06), (.032, .14), (.016, .22), (.03, .30), (.012, .34)], (x, h, z), GOLD, 8, cap=False)
    for i, r in ((0, 0), (1, .13), (-1, .13)):
        p = np.array((x + math.cos(turn) * r * i, h + (.36 if i == 0 else .32), z + math.sin(turn) * r * i))
        if i:
            tube([(x, h + .22, z), (x + math.cos(turn) * r * .6 * i, h + .20, z + math.sin(turn) * r * .6 * i), tuple(p)], .010, GOLD, 4)
        lathe([(.010, -.01), (.032, .008), (.018, .014)], p, GOLD, 6, cap=False)
        lathe([(.015, .01), (.014, .13)], p, M.wax, 5)
        lathe([(.005, 0), (.021, .03), (.013, .075), (.001, .125)], p + (0, .125, 0), glow('C', CHAND), 4, R.uniform(0, 90), cap=False)


def hall(S):
    x0, x1, z0, z1, h = TX - 2.42, TX + 2.42, TZ - .56, TZ + .56, .785
    with part('in_furniture'):
        # the table: walnut legs under white linen
        for x in (x0 + .22, TX, x1 - .22):
            for z in (z0 + .16, z1 - .16):
                lathe([(.05, 0), (.075, .05), (.04, .12), (.065, .38), (.075, .62), (.06, .74)], (x, 0, z), WALNUT, 7, cap=False)
        face([(x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1)], LINEN, (0, 1, 0))
        skirt(x0, z0, x1, z1, h, .30, LINEN)
        for a, b, m, y in ((.17, .17, VELVET, .003), (.17, .145, GOLD.tinted(.9, .74, .40), .005), (-.145, -.17, GOLD.tinted(.9, .74, .40), .005)):
            q = (TZ - .17, TZ + .17) if m is VELVET else (TZ + min(a, b), TZ + max(a, b))
            face([(x0 - .01, h + y, q[0]), (x1 + .01, h + y, q[0]), (x1 + .01, h + y, q[1]), (x0 - .01, h + y, q[1])], m, (0, 1, 0))
        face([(x1 + .045, h, TZ - .17), (x1 + .045, h, TZ + .17), (x1 + .055, h - .36, TZ + .17), (x1 + .055, h - .36, TZ - .17)], VELVET, (1, 0, 0))
        S.piece('table', (3, 4), (5, 1))
        wood = (.62, .50, .44)
        for i in range(4):
            for s, cell in ((-1, ((3, 4, 6, 7)[i], 3)), (1, ((3, 4, 6, 7)[i], 5))):
                x = TX + (i - 1.5) * 1.16 + R.uniform(-.03, .03)
                z = TZ + s * (.84 + (.20 if (i, s) == (2, 1) else 0) + R.uniform(-.02, .05))
                a = R.uniform(-5, 5) + (16 if (i, s) == (2, 1) else 0)
                place('chair', x, 0, z, (0 if s < 0 else 180) + a, wood)
                obox((x, .485, z), (.37, .055, .35), VELVET, a)
                S.piece('chair', cell, (1, 1), 'S' if s < 0 else 'N', 'seat', at=(x, z))
        for s, cell in ((-1, (2, 4)), (1, (8, 4))):  # the host's and the hostess's
            x = TX + s * 2.98
            f._seat(f._turned(x, 0, TZ, 90 if s < 0 else -90), .66, .56, .70, 1.28, 4, WALNUT.tinted(.86, .66, .54))
            obox((x, .485, TZ), (.50, .07, .54), VELVET)
            obox((x + s * .33, .90, TZ), (.06, .46, .44), VELVET, rz=-s * 5)
            S.piece('chair', cell, (1, 1), 'E' if s < 0 else 'W', 'seat', at=(x, TZ))
    with part('in_laid'):
        spots = [(TX + (i - 1.5) * 1.16, TZ + s * .38, (0, s)) for i in range(4) for s in (-1, 1)] + [(TX + s * 2.18, TZ, (s, 0)) for s in (-1, 1)]
        for k, (x, z, (a, b)) in enumerate(spots):
            lathe([(.075, 0), (.135, .016), (.137, .022), (.08, .010), (0, .010)], (x, h + .001, z), PORCELAIN, 11, cap=False)
            lathe([(.137, .0225), (.124, .0195)], (x, h + .0015, z), GOLD, 11, cap=False)
            lathe([(.05, .012), (.088, .026), (.05, .018), (0, .018)], (x, h + .001, z), PORCELAIN.tinted(.96, .97, 1), 9, cap=False)
            r = (b, -a)  # to the right of who sits there
            obox((x, h + .036, z), (.10, .018, .10), VELVET if k % 2 else M.cloth.tinted(.16, .40, .30), 45 + R.uniform(-8, 8))
            for q, L in ((.18, .20), (.205, .19), (-.18, .19)):
                u, v, e, g = x + r[0] * q, z + r[1] * q, (.007 if a == 0 else L / 2), (L / 2 if a == 0 else .007)
                face([(u - e, h + .006, v - g), (u + e, h + .006, v - g), (u + e, h + .006, v + g), (u - e, h + .006, v + g)], M.iron.tinted(1.6, 1.6, 1.7), (0, 1, 0))
            goblet(x + r[0] * .19 - a * .19, h, z + r[1] * .19 - b * .15, 1.0)
        for x, t in ((TX - 1.40, .5), (TX + 1.40, .9)):
            candelabrum(S, x, h, TZ, t)
        place('platter_pig', TX, h, TZ, 90)
        place('plate_chicken', TX - .74, h, TZ + .02, 40), G.basket(TX + .76, h, TZ + .02, .17)
        for x in (TX - 1.95, TX + 1.92):
            lathe([(.05, 0), (.03, .03), (.05, .06), (.15, .10), (.155, .125), (.06, .09), (0, .09)], (x, h, TZ), GOLD, 9, cap=False)
            for i in range(7):
                a = i * .9
                q = .085 if i < 6 else 0
                lathe([(0, -.035), (.034, -.012), (.032, .018), (0, .034)], (x + math.cos(a) * q, h + (.14 if i < 6 else .185), TZ + math.sin(a) * q), M.canvas.tinted(*R.choice([(.95, .22, .10), (1, .62, .12), (.62, .72, .16), (.42, .10, .30)])), 6, cap=False)
        c.bottle(TX + .36, h, TZ - .22, 1.2), c.bottle(TX - .40, h, TZ + .20, 1.2)
        for x, z in ((TX - 1.05, TZ - .14), (TX + 1.08, TZ + .14)):
            G.loaf(x, h, z, .9)
    with part('in_chandelier'):
        chandelier(S, TX, 1.86, TZ, H - .24)
    lamp('C', (TX, 1.74, TZ), 250, CHAND, .30, always=True)
    lamp('C', (TX, 1.62, TZ), 80, CHAND, 1.3, 'AREA', to=(0, -1, 0), note=False)
    lamp('C', (TX, 2.32, TZ), 190, CHAND, .5, note=False)
    for x, z in ((2.6, 3.0), (2.9, 6.6), (7.7, 2.4), (8.0, 6.4)):  # what comes back from the walls and the cloth
        lamp('C', (x, 2.1, z), 26, CHAND, .9, note=False)
    with part('in_props'):
        rug_(TX, TZ + .02, 7.0, 3.0, .004, M.cloth.tinted(.62, .08, .12))
        S.piece('carpet', (2, 3), (7, 3))
        rug_(MX, 6.92, 1.9, .95, .004, M.cloth.tinted(.10, .36, .28))
        S.piece('carpet', (6, 6), (1, 1))
        sideboard(S)
    with part('in_furniture'):
        # the west wall: a settle under the window, books, the clock
        f._seat(f._turned(.70, 0, 5.0, 90), 1.72, .56, .66, 1.02, 9, WALNUT.tinted(.86, .66, .54))
        for z in (4.58, 5.42):
            obox((.72, .49, z), (.50, .09, .80), VELVET)
        obox((.62, .68, 4.40), (.13, .32, .36), M.cloth.tinted(.80, .62, .24), rz=14), obox((.62, .68, 5.58), (.13, .32, .36), M.cloth.tinted(.18, .42, .32), rz=14)
        S.piece('bench', (0, 4), (1, 2), 'E', 'seat', at=(.70, 5.0))
        f.bookshelf(S, (0, 6), 'E', along=.18)
        place('clock', F + .10, 1.62, 3.86, 'E', scale=1.12)
        place('floor_light', 8.45, 0, .82, 20)
        S.piece('candle_stand', (8, 0))
        place('portrait_man', 3.88, 1.42, F + .06, 'S', scale=1.12), place('portrait_woman', 7.18, 1.42, F + .06, 'S', scale=1.12)
        c.lantern(S, .56, 1.90, 6.50, 0, 1.1)
    with part('in_props'):  # a sconce lights the stair
        sconce(S, 2.45, 2.22, 34)
    for at, k in (((8.45, 1.72, .92), 40), ((.86, 2.02, 6.60), 44)):
        lamp('B', at, k, CANDLE, .12)
        S.fx('candle', (at[0], 1.80, at[2] - .08)) if at[0] > 1 else None


def rug_(x, z, w, d, h, field, edge=None, mark=None):
    """A woven rug: gilt edge, a dark band, a row of medallions, a fringe on its short ends."""
    edge, mark = edge or GOLD.tinted(.80, .64, .36), mark or field.tinted(*[min(1, v * 1.5 + .10) for v in field.tint])
    lie = lambda k, y, m: face([(x - w / 2 + k, y, z - d / 2 + k), (x + w / 2 - k, y, z - d / 2 + k), (x + w / 2 - k, y, z + d / 2 - k), (x - w / 2 + k, y, z + d / 2 - k)], m, (0, 1, 0))
    dark = field.tinted(*[v * .45 for v in field.tint])
    for k, y, m in ((0, .004, dark), (.05, .007, edge), (.08, .010, dark), (.20, .013, edge), (.225, .016, field)):
        lie(k, h + y, m)
    long, n = w > d, max(1, round((max(w, d) - .6) / .62))
    for i in range(n):
        u = (i - (n - 1) / 2) * (max(w, d) - .6) / n
        a, b = (x + u, z) if long else (x, z + u)
        for q, m in ((.21, edge), (.18, dark), (.12, mark), (.05, edge)):
            q = min(q, (min(w, d) - .5) * .5 * q / .21) if min(w, d) < .9 else q
            face([(a - q, h + .020 + (.21 - q) * .04, b), (a, h + .020 + (.21 - q) * .04, b - q * 1.25), (a + q, h + .020 + (.21 - q) * .04, b), (a, h + .020 + (.21 - q) * .04, b + q * 1.25)], m, (0, 1, 0))
    for q in (-1, 1):
        a = (x + q * (w / 2 + .03), z, .03, d / 2 - .02) if long else (x, z + q * (d / 2 + .03), w / 2 - .02, .03)
        face([(a[0] - a[2], h + .004, a[1] - a[3]), (a[0] + a[2], h + .004, a[1] - a[3]), (a[0] + a[2], h + .004, a[1] + a[3]), (a[0] - a[2], h + .004, a[1] + a[3])], M.canvas.tinted(.90, .78, .56), (0, 1, 0))


def sconce(S, z, h, power):
    """Two candles on a brass arm at the west wall."""
    lathe([(.09, 0), (.07, .02), (0, .03)], (F, h - .04, z), GOLD, 9, 90, 90)
    for s in (-1, 1):
        tube([(F + .02, h - .06, z), (F + .12, h - .10, z + s * .07), (F + .15, h, z + s * .11)], .011, GOLD, 4)
        lathe([(.012, -.01), (.036, .008), (.018, .014)], (F + .15, h, z + s * .11), GOLD, 7, cap=False)
        c.candle(None, F + .15, h + .01, z + s * .11, 0, .13)
    lamp('B', (F + .30, h + .30, z), power, CANDLE, .07)
    S.fx('candle', (F + .15, h + .15, z + .11))


def sideboard(S):
    """A walnut sideboard under the window with silver, fruit and two candelabra."""
    a, b, z = 4.08, 6.92, F + .52
    box(a, .10, F + .02, b, .86, z, WALNUT)
    for x in (a + .06, TX - .5, TX + .5, b - .06):
        obox((x, .47, z + .02), (.09, .76, .05), WALNUT.tinted(.46, .34, .28))
        lathe([(.03, 0), (.045, .05), (.03, .10)], (x, 0, z - .06), WALNUT, 6)
    beam((a - .05, .90, F + .28), (b + .05, .90, F + .28), .60, .075, WALNUT.tinted(.74, .56, .45), sag=0)
    n = 4
    for i in range(n):
        u0, u1 = a + .13 + (b - a - .26) * i / n + .03, a + .13 + (b - a - .26) * (i + 1) / n - .03
        obox(((u0 + u1) / 2, .38, z + .012), (u1 - u0, .44, .03), WALNUT.tinted(.70, .52, .42)), obox(((u0 + u1) / 2, .73, z + .012), (u1 - u0, .16, .03), WALNUT.tinted(.70, .52, .42))
        for y in (.44, .73):
            obox(((u0 + u1) / 2, y, z + .035), (.05, .03, .03), GOLD)
    S.piece('shelf', (4, 0), (3, 1))
    top = .94
    for x, t in ((a + .30, .2), (b - .30, .2)):
        candelabrum(S, x, top, F + .26, t)
    lamp('C', (a + .30, top + .60, F + .42), 17, CHAND, .05, note=False), lamp('C', (b - .30, top + .60, F + .42), 17, CHAND, .05, note=False)
    lathe([(.10, 0), (.07, .02), (.17, .12), (.18, .16), (.13, .13), (0, .10)], (TX, top, F + .28), M.iron.tinted(1.7, 1.7, 1.8), 11, cap=False)  # a silver bowl of roses
    G.bush(TX, top + .20, F + .28, .17, 16, .9, (.09, .14), G.GREENS[:3])
    roses(TX, top + .27, F + .28, .17, 13, .058)
    for i, x in enumerate((TX - .62, TX - .48, TX + .55)):
        c.bottle(x, top, F + .24 + .05 * (i % 2), 1.15)
    for x in (TX + .72, TX + .84, TX + .78):
        goblet(x, top, F + .20 + .09 * (x > TX + .75), 1.0, False)
    S.prop_slot('shelf', (TX - .86, top, F + .30), .10)


def kitchen(S):
    with part('in_furniture'):
        S.piece('cooking_pot', (10, 0), (2, 2), 'S', 'workstation', use=(10, 2), craft='cooking')
        place('shelf_plain', 12.42, 1.50, F + .22, 'S', scale=.85)
        place('shelf_plain', 9.72, 1.56, F + .22, 'S', scale=.85)
        for x, y in ((12.06, 1.50), (9.38, 1.56)):
            y += size('shelf_plain')[1] * .85
            c.jars(x, y, F + .20, .30), c.bottle(x + .42, y, F + .20, 1.2), c.bottle(x + .54, y, F + .24, 1.0)
        for x in (9.36, 12.70):
            c.herbs(x, 2.60, F + .12, .9)
        S.piece('shelf', (12, 0))
        f.barrel(S, (9, 0), at=(9.52, .74), s=.96)
        worktable(S, 11.32, 3.95)
        place('stool', 10.45, 0, 4.45, 30, scale=(1, .72, 1))
        S.piece('stool', (10, 4), (1, 1), 'E', 'seat', at=(10.45, 4.45))
    with part('in_walls'):
        stone_flue()
    with part('in_props'):
        c.hearth_fire(None, 11.05, .10, .88, .20, 0, (0, 0, 1))
        LAMPS.pop()
        lamp('A', (11.05, .50, 1.10), 40, WARM, .14, always=True)
        lamp('A', (11.05, 1.0, 2.2), 34, WARM, .5, note=False)
        S.fx('flame', (11.05, .18, .92), .40), S.fx('embers', (11.05, .25, .92))
        f.sack(S, at=(12.45, 1.42), s=1.05, plan=False), f.sack(S, (12, 1), at=(12.40, .92), s=1.15)
        f.crate(S, (9, 1), at=(9.55, 1.62), s=.52, turn=6)
        G.basket(9.55, .53, 1.62, .19)
        h = .775
        X, Z = 11.32, 3.95
        for x, z, k in ((X - .10, Z + .62, 1.1), (X + .12, Z + .52, 1.0)):
            G.loaf(x, h, z, k)
        obox((X, h + .015, Z + .10), (.30, .03, .46), M.oak.tinted(1, .86, .70), 8)
        for i in range(5):
            lathe([(0, -.03), (.036, 0), (0, .04)], (X - .02 + .04 * (i % 2), h + .06, Z + i * .05), M.canvas.tinted(*((1, .55, .14) if i % 2 else (.80, .24, .12))), 5, cap=False)
        f.cooking_pot(S, None, h=h, at=(X, Z - .55), plan=False)
        S.prop_slot('table_top', (X - .14, h, Z - .16), .08)
        c.candle(S, X + .24, h, Z - .18, 12)
        cupboard(S)
        c.lantern(S, 9.0, 1.98, 3.55, 26, 1.0, hang=.44)


def worktable(S, x, z):
    """The cook's table, its length towards the fire."""
    pale = M.oak.tinted(.86, .70, .56)
    for i in range(4):
        beam((x - .30 + i * .20, .745, z - .88 + R.uniform(-.02, .02)), (x - .30 + i * .20, .745, z + .88 + R.uniform(-.02, .02)), .192, .06, pale, sag=.003)
    for a in (-1, 1):
        for b in (-1, 1):
            beam((x + a * .30, 0, z + b * .74), (x + a * .30, .72, z + b * .74), .085, .085, pale, sag=0)
        beam((x - .30, .20, z + a * .74), (x + .30, .20, z + a * .74), .05, .07, pale, sag=0)
    beam((x, .20, z - .74), (x, .20, z + .74), .16, .05, pale, sag=0)
    S.piece('table', (11, 3), (1, 2))


def cupboard(S):
    """Along the low wall: a cupboard with a rack of blue and white plates, copper pans on it."""
    x, a, b = 9.12, 2.06, 4.0
    box(x, .06, a, x + .42, .84, b, IVORY.tinted(.62, .74, .78))
    beam((x + .21, .87, a - .04), (x + .21, .87, b + .04), .48, .06, M.oak.tinted(.86, .70, .56), sag=0)
    for i in range(3):
        u0, u1 = a + (b - a) * i / 3 + .05, a + (b - a) * (i + 1) / 3 - .05
        obox((x + .43, .44, (u0 + u1) / 2), (.025, .62, u1 - u0), IVORY.tinted(.74, .87, .92))
        obox((x + .45, .48, u1 - .06), (.03, .05, .03), GOLD)
    for i in range(6):  # plates on their edge
        lathe([(.05, 0), (.135, .018), (.14, .026)], (x + .10, 1.045, a + .20 + i * .21), PORCELAIN if i % 2 else M.marble.tinted(.42, .60, 1), 10, 90, 74)
    for z, r in ((3.52, .13), (3.78, .10)):
        lathe([(r, 0), (r * 1.04, .02), (r * 1.04, .12), (r * .98, .12), (r * .96, .02), (0, .02)], (x + .22, .90, z), M.copper.tinted(1, .84, .70), 11, cap=False)
    S.piece('shelf', (9, 2), (1, 2), 'E')


def stone_flue():
    """The hearth and its hood up to the ceiling: the same limestone as the walls and the chimney over the roof."""
    x0, x1, z, m = 10.32, 11.78, 1.12, 11.05
    ashlar('z', z, x0, x1, 0, 1.30, [(m - .46, m + .46, .08, .98)], .44, .26, .035), ashlar('x', x1, F, z, 0, 1.30, long=.44, high=.26, d=.035)
    soot = M.mortar.tinted(.10, .08, .07)
    for q, n in (([(m - .47, 0, .52), (m + .47, 0, .52), (m + .47, 1.0, .52), (m - .47, 1.0, .52)], (0, 0, 1)), ([(m - .47, 0, z), (m - .47, 0, .52), (m - .47, 1.0, .52), (m - .47, 1.0, z)], (1, 0, 0)),
                 ([(m - .47, .08, z), (m + .47, .08, z), (m + .47, .08, .52), (m - .47, .08, .52)], (0, 1, 0))):
        face(q, soot, n)
    G.arch('z', z - .03, m, .80, .94, .16, 7, .22, .14, None)
    n = 3
    for i in range(n):  # the hearthstone
        slab(x0 - .04 + (x1 - x0 + .08) * i / n + .004, z - .04, x0 - .04 + (x1 - x0 + .08) * (i + 1) / n - .004, z + .40, .05, .07, lime(.98))
    beam((x0 - .10, 1.37, z - .30), (x1 + .10, 1.37, z - .30), .78, .13, WALNUT, sag=0)
    a, b, y, zz = x0 + .16, x1 - .16, H - .02, .92  # the hood draws in to the ceiling
    ashlar('z', zz, a, b, 1.44, y, long=.42, high=.27, d=.035), ashlar('x', b, F, zz, 1.44, y, long=.42, high=.27, d=.035)
    face([(a, y, F), (b, y, F), (b, y, zz), (a, y, zz)], lime(.8), (0, 1, 0))
    c.jars(x0 + .02, 1.435, 1.02, .30), c.jars(x1 - .34, 1.435, 1.02, .26)


# ---- the terrace ---------------------------------------------------------------------------------------------------------------
EDGE = 10.80                 # the balustrade's line; the wall under it ends at 11
STEP0, STEP1 = MX - .84, MX + .84
PIERS = [(.20, EDGE), (2.90, EDGE), (STEP0 - .20, EDGE), (STEP1 + .20, EDGE), (10.10, EDGE), (12.80, EDGE)]


def terrace(S):
    with part('base'):
        # what it stands on: one stone, one wall, from the back corner of the house to the street
        gate = [(STEP0 - .02, STEP1 + .02, -.7, .1)]
        ashlar('z', D - .04, 0, W, -RISE - .06, -.10, gate, .60, .28, .05)
        ashlar('x', W - .04, 0, D - .04, -RISE - .06, -.10, (), .60, .28, .05)
        # its moulded edge
        for a, b in ((-.02, STEP0), (STEP1, W + .03)):
            n = round((b - a) / .95)
            for i in range(n):
                slab(a + (b - a) * i / n + .004, D - .34, a + (b - a) * (i + 1) / n - .004, D + .06, .0, .10, lime(1.08))
        n = 11
        for i in range(n):
            z0, z1 = (D - .34) * i / n, (D - .34) * (i + 1) / n
            if z0 < HD - .4:
                slab(W - .30, z0 + .004, W + .06, z1 - .004, -.0, .10, lime(1.08))
            else:
                slab(W - .34, z0 + .004, W + .06, z1 - .004, .0, .10, lime(1.08))
        paving()
        steps_(S)
        for i, (x, z) in enumerate(PIERS):
            pier(x, z, 0, .78, .17)
        for a, b in zip(PIERS[:3], PIERS[1:3]):
            balustrade('z', EDGE, a[0] + .17, b[0] - .17)
        for a, b in zip(PIERS[3:], PIERS[4:]):
            balustrade('z', EDGE, a[0] + .17, b[0] - .17)
        balustrade('x', 12.80, HD + .28, EDGE - .17)
        pier(12.80, HD + .16, 0, .78, .15)
        balustrade('x', .20, HD + .1, EDGE - .17)
        for i in (0, 1, 4, 5):
            urn(*((PIERS[i][0], .90, PIERS[i][1])), .95, 'rose' if i in (0, 5) else 'box')
        for i in (2, 3):  # lanterns light the steps
            c.lantern(S, PIERS[i][0], .90, PIERS[i][1], 0, 1.35)
        lamp('B', (PIERS[2][0], 1.42, EDGE + .02), 34, CANDLE, .08), lamp('B', (PIERS[3][0], 1.42, EDGE + .02), 34, CANDLE, .08)
        lamp('B', (MX, .55, D + 1.1), 14, CANDLE, .3, note=False)
        green(S)
        garden_table(S)
        bench_(S)


def paving():
    """Pale and blue-grey flags, corner to corner, their two seen edges worn round."""
    x0, x1, z0, z1, n, m = .0, W - .34, HD, D - .34, 22, 5
    face([(x0, -.03, z0), (x1, -.03, z0), (x1, -.03, z1), (x0, -.03, z1)], JOINT.tinted(.38, .37, .35), (0, 1, 0))
    blue = M.mortar.tinted(.44, .54, .70)
    for i in range(n):
        for j in range(m):
            a, b, e, g = x0 + (x1 - x0) * i / n + .005, z0 + (z1 - z0) * j / m + .005, x0 + (x1 - x0) * (i + 1) / n - .005, z0 + (z1 - z0) * (j + 1) / m - .005
            y, k = R.uniform(-.006, .004), .016
            v = [(a, y, b), (e - k, y, b), (e - k, y, g - k), (a, y, g - k), (e, y - .02, b), (e, y - .02, g), (a, y - .02, g)]
            ou, ov = R.random(), R.random()
            add(v, [[3, 2, 1, 0], [2, 5, 4, 1], [6, 5, 2, 3]], [(v[q][0] / 3 + ou, v[q][2] / 3 + ov) for t in ([3, 2, 1, 0], [2, 5, 4, 1], [6, 5, 2, 3]) for q in t], G.solid_(shade(blue if (i + j) % 2 else LIME, .88, 1.08)))
    slab(STEP0 + .01, D - .34, MX - .004, D - .02, .0, .16, lime(1.06)), slab(MX + .004, D - .34, STEP1 - .01, D - .02, .0, .16, lime(1.06))


def steps_(S):
    """Three steps below the terrace's own edge, down to the street, between two low walls."""
    rise, go = RISE / 4, .27
    for i in range(3):
        h, z = -rise * (i + 1), D - .04 + go * i
        n = 3 if i % 2 else 2
        for k in range(n):
            a, b = STEP0 + (STEP1 - STEP0) * k / n, STEP0 + (STEP1 - STEP0) * (k + 1) / n
            slab(a + .004, z - .06, b - .004, z + go, h + R.uniform(-.004, .003), rise + .05, lime((1.08, 1.0, .94)[i]), .034)
    for s, x in ((-1, STEP0 - .16), (1, STEP1 + .16)):
        e = D - .04 + go * 3 + .02
        ashlar('x', x + .15, D, e, -RISE - .06, -.24, (), .40, .2, .02), ashlar('z', e, x - .15, x + .15, -RISE - .06, -.24, (), .5, .2, .02)
        slab(x - .19, D + .0, x + .19, e + .05, -.16, .09, lime(1.08), .02)
        ball(x, .06, e - .22, .20, 40)
        lathe([(.12, 0), (.15, .06), (.15, .10)], (x, -.16, e - .22), M.adobe.tinted(.80, .56, .46), 9)


def green(S):
    """Roses and lavender at the wall's foot, box cones in white tubs beside the windows."""
    ground = -RISE - .02
    def bed(ax, a, b, off):
        u, last = a, None
        while u < b:
            kind = R.choice([k for k in ('lavender', 'rose', 'low', 'lavender') if k != last])
            last, w = kind, R.uniform(.40, .70)
            x, z = (u + w / 2, D + off) if ax == 'z' else (W + off, u + w / 2)
            if kind == 'lavender':
                for i in range(3):
                    d = (i - 1) * w * .3
                    G.lavender(x + (d if ax == 'z' else 0), ground, z + (0 if ax == 'z' else d), 5, R.uniform(.36, .48))
            else:
                G.bush(x, ground + .10, z, w * .46, 11 if kind == 'rose' else 8, .85, (.17, .25), G.GREENS[:4], .17 if ax == 'z' else None)
                if kind == 'rose':
                    roses(x, ground + .20, z + .06, w * .40, 7)
            u += w + R.uniform(.02, .22)
    bed('z', .3, STEP0 - .55, .20), bed('z', STEP1 + .55, W - .1, .20), bed('x', HD + .3, D - .4, .20)
    for x, z in ((4.35, 8.62), (8.65, 8.62)):
        planter(x, z)


def planter(x, z, s=.36):
    """A white wooden tub on feet with a clipped cone and a ball on top."""
    box(x - s / 2, .06, z - s / 2, x + s / 2, .42, z + s / 2, IVORY)
    for a, b in ((-1, 1), (1, 1), (1, -1)):
        box(x + a * s / 2 - .03, 0, z + b * s / 2 - .03, x + a * s / 2 + .03, .48, z + b * s / 2 + .03, IVORY)
        lathe([(0, -.03), (.035, 0), (0, .035)], (x + a * s / 2, .52, z + b * s / 2), GOLD, 6, cap=False)
    ball(x, .72, z, .27, 48), ball(x, 1.14, z, .20, 34), ball(x, 1.44, z, .13, 20)


def garden_table(S):
    """A small round table of iron and slate with three chairs, wine for two."""
    x, z, iron = 10.55, 9.45, M.iron.tinted(.62, .60, .60)
    lathe([(.44, .735), (.46, .75), (.44, .775), (0, .775)], (x, 0, z), LIME, 14, cap=False)
    lathe([(.035, 0), (.03, .74)], (x, 0, z), iron, 6)
    for a in (.4, 2.5, 4.6):
        tube([(x + math.cos(a) * .32, .0, z + math.sin(a) * .32), (x + math.cos(a) * .14, .10, z + math.sin(a) * .14), (x, .34, z)], .017, iron, 4)
    S.piece('round_table', (10, 9))
    S.prop_slot('table_top', (x, .78, z), .28)
    for dx, dz, turn, cell in ((-.80, .06, 90, (9, 9)), (.78, -.10, -90, (11, 9)), (.02, -.82, 0, (10, 8))):
        iron_chair(x + dx, z + dz, turn + R.uniform(-12, 12))
        S.piece('chair', cell, (1, 1), {90: 'E', -90: 'W', 0: 'S'}[turn], 'seat', at=(x + dx, z + dz))
    c.candle(S, x + .02, .78, z + .02, 9)
    for a in (.8, 3.4):
        goblet(x + math.cos(a) * .24, .776, z + math.sin(a) * .24)
    c.bottle(x - .10, .776, z - .20, 1.1)


def iron_chair(x, z, turn):
    p, iron = f._turned(x, 0, z, turn), M.iron.tinted(.62, .60, .60)
    q = [p(math.cos(a) * .20, .46, math.sin(a) * .20) for a in (i * math.tau / 10 for i in range(10))]
    face(q, VELVET, (0, 1, 0))
    tube(q + q[:1], .016, iron, 4)
    for u, v in ((-.15, .14), (.15, .14), (.15, -.14), (-.15, -.14)):
        tube([p(u * 1.25, 0, v * 1.25), p(u, .46, v)], .014, iron, 4)
    arc = [p(math.cos(a) * .20, .46 + .46 * math.sin(a), -.19 - .05 * math.sin(a)) for a in (i * math.pi / 6 for i in range(7))]
    tube(arc, .016, iron, 4)
    for u in (-.07, .07):
        tube([p(u, .46, -.19), p(u, .87, -.235)], .010, iron, 3)


def bench_(S):
    """A stone bench on two scrolls against the house, a cushion left on it."""
    x, z = 2.55, 8.60
    slab(x - .78, z - .22, x + .78, z + .22, .47, .09, lime(1.06), .02)
    for u in (-.55, .55):
        box(x + u - .09, 0, z - .17, x + u + .09, .38, z + .17, lime(.98))
    obox((x - .40, .52, z), (.46, .10, .36), VELVET, 5)
    S.piece('bench', (2, 8), (1, 1), 'S', 'seat', at=(x, z))


# ---- what is taken off when the house opens ------------------------------------------------------------------------------------
DOOR = (6.0, 7.0)
SOUTH = [(1.45, .55, .80, 1.95, .20), (3.45, .55, .80, 1.95, 0), (9.62, .55, .80, 1.95, .16), (11.62, .55, .80, 1.95, 0)]
EAST = [(1.9, .85, .72, 1.55, .25), (5.9, .55, .80, 1.95, 0)]


def front(S):
    holes = lambda ws: [(m - w / 2, m + w / 2, low, low + h) for m, low, w, h, _ in ws]
    with part('stub'):
        ashlar('z', HD, 0, DOOR[0], 0, .40, (), .60, .20, .035), ashlar('z', HD, DOOR[1], W, 0, .40, (), .60, .20, .035)
        ashlar('x', W, 0, HD, 0, .40, (), .60, .20, .035)
        for a, b in ((0, DOOR[0]), (DOOR[1], W)):
            n = round((b - a) / .95)
            for i in range(n):
                slab(a + (b - a) * i / n + .004, HD - F - .02, a + (b - a) * (i + 1) / n - .004, HD + .05, .47, .08, lime(1.08))
        for i in range(8):
            slab(W - F - .02, (HD - F) * i / 8 + .004, W + .05, (HD - F) * (i + 1) / 8 - .004, .47, .08, lime(1.08))
        for a, s in ((DOOR[0], 1), (DOOR[1], -1)):
            box(a - .02 if s > 0 else a - .005, -.02, HD - F, a + .005 if s > 0 else a + .02, .40, HD + .03, lime())
        for a, b in ((F, DOOR[0]), (DOOR[1], W - F)):  # (their inner faces look away; the light must not pass)
            face([(a, 0, HD - F), (b, 0, HD - F), (b, .40, HD - F), (a, .40, HD - F)], IVORY, (0, 0, -1))
    with part('front_wall'):
        top = H - .12
        ashlar('z', HD - .004, 0, W, .39, top, [(DOOR[0], DOOR[1], 0, 2.42)] + holes(SOUTH), .72, .32, .035)
        ashlar('x', W - .004, 0, HD, .39, top, holes(EAST), .72, .32, .035)
        # a plinth in front of the low wall that stays: that one is lit as a room is, and would show as a grey band
        ashlar('z', HD + .014, 0, W + .05, 0, .50, [(DOOR[0] - .29, DOOR[1] + .29, -.1, .6)], .72, .25, .048, tone=(.92, 1.10))
        ashlar('x', W + .014, 0, HD + .05, 0, .50, (), .72, .25, .048, tone=(.92, 1.10))
        for ax, at, a, b in (('z', HD, 0, W + .10), ('x', W, 0, HD + .10)):  # the string course under the jetty
            bar(ax, at, a, top, b, top + .05, .07, lime(1.08)), bar(ax, at, a, top + .05, b, top + .13, .13, lime(1.10))
        for i, (m, low, w, h, cu) in enumerate(SOUTH):
            tall_window('z', HD - .01, m, low, w, h, .22, (.85, 1.0, 1.0, .8)[i], cu)
        for i, (m, low, w, h, cu) in enumerate(EAST):
            tall_window('x', W - .01, m, low, w, h, .22, (.6, .75)[i], cu)
        for x, z, k in ((1.45, HD + .6, 8), (3.45, HD + .6, 9), (9.62, HD + .6, 9), (11.62, HD + .6, 8)):
            lamp('B', (x, 1.4, z), k, CANDLE, .35, note=False)
        for z in (1.9, 5.9):
            lamp('B', (W + .55, 1.4, z), 6, CANDLE, .35, note=False)
        porch(S)
        climbing_rose([(.42, 0, HD), (.40, 1.2, HD), (.55, 2.2, HD), (.95, 2.72, HD), (2.4, 2.80, HD)], (0, 0, 1), 58, .17, .5)
        climbing_rose([(W, -.0, 7.35), (W, 1.3, 7.42), (W, 2.3, 7.30), (W, 2.76, 6.6), (W, 2.72, 4.6)], (1, 0, 0), 64, .18, .5)
    with part('front_door'):
        door_leaves()


def door_leaves():
    """Two leaves of wine-red panels, a lit pane in each, brass knobs."""
    z = HD - .03
    for s in (-1, 1):
        a, b = (MX - .47, MX - .008) if s < 0 else (MX + .008, MX + .47)
        box(a, .02, z - .03, b, 2.06, z + .02, WINE)
        for y0, y1 in ((.14, .52), (.62, .98)):
            for q in ((a + .07, y0, b - .07, y0 + .03), (a + .07, y1 - .03, b - .07, y1), (a + .07, y0, a + .10, y1), (b - .10, y0, b - .07, y1)):
                bar('z', z, *q, .042, WINE.tinted(.78, .18, .20))
        face([(a + .09, 1.12, z + .024), (b - .09, 1.12, z + .024), (b - .09, 1.94, z + .024), (a + .09, 1.94, z + .024)], glow('B', level=.8, shown=G.PANE_), (0, 0, 1))
        for q in ((a + .06, 1.09, b - .06, 1.12), (a + .06, 1.94, b - .06, 1.97), (a + .06, 1.12, a + .09, 1.94), (b - .09, 1.12, b - .06, 1.94), ((a + b) / 2 - .01, 1.12, (a + b) / 2 + .01, 1.94), (a + .09, 1.52, b - .09, 1.54)):
            bar('z', z, *q, .045, WINE.tinted(.78, .18, .20))
        lathe([(.012, 0), (.03, .02), (.0, .05)], (MX + s * .075, 1.03, z + .02), GOLD, 7, 0, 90, cap=False)


COL = [(4.90, 9.02), (8.10, 9.02)]


def porch(S):
    """The door in its arch, two round columns that carry the bay, a lantern between them."""
    z = HD
    for s in (-1, 1):  # jambs
        y = .0
        while y < 2.05:
            q = min(R.uniform(.26, .34), 2.08 - y)
            k = R.choice([.18, .28])
            u = MX + s * .5
            bar('z', z, min(u, u + s * k), y + .005, max(u, u + s * k), y + q - .005, .085, lime(1.06))
            y += q
    arc = G.arch('z', z - .02, MX, 2.08, 1.02, .32, 9, .26, .20)
    face([(6.0, 2.06, z - .012), (7.0, 2.06, z - .012)] + [(min(max(u, 6.0), 7.0), y, z - .012) for u, y in arc[::-1]], glow('B', level=.85, shown=G.PANE_), (0, 0, 1))
    for a in (-.5, 0, .5):
        beam((MX + math.sin(a) * .06, 2.08, z + .01), (MX + math.sin(a) * .40, 2.08 + math.cos(a) * .30, z + .01), .025, .025, WINE, sag=0)
    bar('z', z, 5.99, 2.04, 7.01, 2.10, .05, WINE)
    for x, q in COL:
        box(x - .23, 0, q - .23, x + .23, .16, q + .23, lime(1.05))
        lathe([(.205, .16), (.21, .20), (.165, .25), (.175, .29), (.165, .34), (.172, 1.2), (.145, 2.34), (.165, 2.37), (.15, 2.40), (.20, 2.50)], (x, 0, q), lime(1.04), 12, cap=False)
        box(x - .23, 2.50, q - .23, x + .23, 2.62, q + .23, lime(1.08))
    a, b, e = BAY
    for y0, y1, d in ((2.62, 2.80, .0), (2.80, 2.90, .06), (2.90, 3.02, .12)):  # the architrave
        box(a + .06 - d, y0, 8.80, b - .06 + d, y1, 9.24 + d * .6, lime(1.07))
    for x0, x1 in ((a + .06, a + .46), (b - .46, b - .06)):
        for y0, y1, d in ((2.62, 2.80, .0), (2.80, 2.90, .06), (2.90, 3.02, .12)):
            box(x0 - d, y0, HD, x1 + d, y1, 8.80, lime(1.07))
    planks(a + .1, HD, b - .1, 9.2, 3.0, WHITE, .3, under=False)
    c.lantern(S, MX, 2.02, 8.62, 0, 1.3, hang=.42)
    lamp('B', (MX, 1.92, 8.66), 46, CANDLE, .10)
    for x in (5.42, 7.58):  # and one at each side of it
        tube([(x, 1.98, HD), (x, 2.10, HD + .10), (x, 2.05, HD + .20), (x, 1.96, HD + .20)], .014, M.iron.tinted(.42, .38, .34), 4)
        box(x - .06, 1.86, HD + .02, x + .06, 2.06, HD + .06, M.iron.tinted(.42, .38, .34))
        c.lantern(S, x, 1.52, HD + .20, 0, 1.15)
        lamp('B', (x, 1.50, HD + .34), 18, CANDLE, .08)


def upper(S):
    """White plaster between walnut timbers, standing out over the stone; the bay over the door."""
    zf, xf = HD + JET, W + JET
    top = EAVE[0] + (EAVE[1] - zf) * (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1]) - .10
    main = main_
    a, b, e = BAY
    with part('up_front'):
        low = H + .02
        wood = DARK
        # south, left and right of the bay
        for x0, x1, wins in ((0, a, (1.45, 3.45)), (b, xf, (9.62, 11.62))):
            posts = [x0 + .10, x1 - .10] + [m + s * .66 for m in wins for s in (-1, 1)]
            framed('z', zf, x0, x1, low, top, posts, WHITE, wood, post=.17, holes=[(m - .42, m + .42, 3.92, 5.02) for m in wins])
            for m in wins:
                for s in (-1, 1):  # curved braces under the sill
                    hewn((m + s * .60, low + .22, zf + .03), (m + s * .12, 3.74, zf + .03), .11, .12, wood, sag=.10, segs=3, up=(0, 0, 1))
                hewn((m - .62, 3.80, zf + .03), (m + .62, 3.80, zf + .03), .12, .12, wood, sag=0)
                upper_window('z', zf, m, 3.96, .80, 1.05, R.choice((.6, .75, .9)), R.choice((0, .22, .3)), boxed=m in (3.45, 9.62))
        # east, under the gable
        za, zb, r = 0, zf, RIDGE[1]
        framed('x', xf, 0, zf, low, 5.62, [.10, 1.35, 2.85, 4.10, 5.10, 6.50, zf - .10], WHITE, wood, post=.17, holes=[(1.70, 2.50, 3.96, 5.01), (5.40, 6.20, 3.96, 5.01)])
        for z0, z1 in ((2.95, 4.0), (4.20, 5.0), (.2, 1.25), (6.6, 8.0)):
            s = 1 if z0 < 4.1 and z0 > 1 or z0 > 6 else -1
            hewn((xf + .03, low + .22, z0 if s > 0 else z1), (xf + .03, 5.30, z1 if s > 0 else z0), .11, .12, wood, sag=.05, segs=3, up=(1, 0, 0))
        for m in (2.10, 5.80):
            upper_window('x', xf, m, 3.96, .80, 1.05, .7, .25, boxed=m > 3)
            hewn((xf + .03, 3.80, m - .62), (xf + .03, 3.80, m + .62), .12, .12, wood, sag=0)
        # the jetty's beam ends under both
        for i in range(7):
            x = .35 + i * .62
            if x < a - .2:
                beam((x, H - .02, HD - .05), (x, H - .02, zf + .10), .13, .15, wood, sag=0)
        for i in range(8):
            x = b + .30 + i * .62
            if x < W:
                beam((x, H - .02, HD - .05), (x, H - .02, zf + .10), .13, .15, wood, sag=0)
        for i in range(13):
            z = .35 + i * .62
            if z < HD:
                beam((W - .05, H - .02, z), (xf + .10, H - .02, z), .13, .15, wood, sag=0)
        # the gable: a collar, a king post, two struts, a round window
        g0 = 5.62
        slope_ = lambda z: main(z) - .12
        face([(xf, g0, zf), (xf, g0, 0), (xf, max(g0, RIDGE[0] - (RIDGE[1] - 0) * .871 - .12), 0), (xf, RIDGE[0] - .12, r), (xf, slope_(zf), zf)], WHITE, (1, 0, 0))
        hewn((xf + .04, g0 + .04, .02), (xf + .04, g0 + .04, zf + .10), .20, .24, wood, sag=0)
        hewn((xf + .04, 7.72, 1.72), (xf + .04, 7.72, 5.98), .15, .17, wood, sag=0)
        hewn((xf + .04, 7.72, r), (xf + .04, RIDGE[0] - .2, r), .15, .17, wood, sag=0, up=(1, 0, 0))
        for s in (-1, 1):
            hewn((xf + .04, g0 + .14, r + s * .72), (xf + .04, 7.64, r + s * .72), .15, .16, wood, sag=0, up=(1, 0, 0))
            hewn((xf + .04, g0 + .16, r + s * 3.3), (xf + .04, 7.64, r + s * .95), .13, .15, wood, sag=.05, segs=3, up=(1, 0, 0))
        upper_window('x', xf, r, 6.18, .90, 1.10, .45, .3)
        bay(S)
        # behind: what keeps the light in
        face([(0, H - .1, .02), (W, H - .1, .02), (W, 6.2, .02), (0, 6.2, .02)], WHITE, (0, 0, -1))
        face([(.02, H - .1, 0), (.02, H - .1, zf), (.02, main(zf) - .1, zf), (.02, RIDGE[0] - .1, r), (.02, 6.2, 0)], WHITE, (-1, 0, 0))


def main_(z):
    k = (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1])
    return RIDGE[0] - abs(z - RIDGE[1]) * k


def bay_(x):
    return BR - abs(x - MX) * (BR - BE) / (BAY[1] + .42 - MX)


def bay(S):
    """The room over the door looks out through three lights under a gable of its own."""
    a, b, e = BAY
    wood, low = DARK, H + .02
    top = bay_(b) - .24
    framed('z', e, a, b, low, top, (a + .09, b - .09, MX - 1.12, MX + 1.12), WHITE, wood, post=.17, holes=[(MX - .96, MX + .96, 3.82, 5.10)])
    for s in (-1, 1):
        hewn((MX + s * 1.72, low + .2, e + .03), (MX + s * 1.22, 5.3, e + .03), .11, .12, wood, sag=.05, segs=3, up=(0, 0, 1))
        for k in (.36, .80):
            hewn((MX + s * k, low + .2, e + .03), (MX + s * k, 3.68, e + .03), .11, .12, wood, sag=0, up=(0, 0, 1))
    hewn((a, 3.72, e + .03), (b, 3.72, e + .03), .13, .13, wood, sag=0)
    upper_window('z', e, MX, 3.86, 1.80, 1.20, 1.0, .16, 3, True)
    framed('x', b, HD + JET, e, low, top, (HD + JET + .10, e - .09), WHITE, wood)
    hewn((b + .03, 3.72, HD + JET), (b + .03, 3.72, e), .13, .13, wood, sag=0)
    hewn((b + .03, low + .2, HD + JET + .16), (b + .03, 3.66, e - .16), .11, .12, wood, sag=.04, up=(1, 0, 0))
    # its gable
    face([(a, top - .02, e), (b, top - .02, e), (MX, BR - .10, e)], WHITE, (0, 0, 1))
    hewn((a - .06, top, e + .04), (b + .06, top, e + .04), .20, .22, wood, sag=0)
    hewn((MX, 7.28, e + .03), (MX, BR - .22, e + .03), .13, .14, wood, sag=0, up=(0, 0, 1))
    for s in (-1, 1):
        hewn((MX + s * 1.45, top + .1, e + .03), (MX + s * .34, 7.0, e + .03), .12, .14, wood, sag=.05, segs=3, up=(0, 0, 1))
    n = 12  # a round window in a stone ring
    q = [(MX + math.cos(i * math.tau / n) * .26, 6.72 + math.sin(i * math.tau / n) * .26, e + .02) for i in range(n)]
    face(q, glow('B', level=.6, shown=G.PANE_), (0, 0, 1))
    for i in range(n):
        a0 = (i + .5) * math.tau / n
        p = lambda r: (MX + math.cos(a0) * r, 6.72 + math.sin(a0) * r, e + .05)
        beam(p(.26), p(.40), .12, .16, lime(1.06), sag=0, up=(-math.sin(a0), math.cos(a0), 0))
    bar('z', e, MX - .012, 6.46, MX + .012, 6.98, .045, IVORY), bar('z', e, MX - .26, 6.708, MX + .26, 6.732, .045, IVORY)
    lamp('B', (MX, 4.4, e + .6), 10, CANDLE, .4, note=False)


def carved(p, q, name=None, drop=.26, side=1):
    """A barge board with a scalloped lower edge along the end of a slope."""
    p, q = np.array(p, float), np.array(q, float)
    beam(p - (0, .08, 0), q - (0, .08, 0), .07, drop, WINE.tinted(.50, .10, .13), sag=0)
    beam(p - (0, .08 + drop * .56, 0), q - (0, .08 + drop * .56, 0), .10, .05, IVORY, sag=0)


def roof(S):
    zf, xf = HD + JET, W + JET
    main, a, b, e = main_, *BAY
    half = BAY[1] + .42 - MX
    k = (RIDGE[0] - EAVE[0]) / (EAVE[1] - RIDGE[1])
    meet = RIDGE[1] + (RIDGE[0] - BR) / k
    L = math.dist(RIDGE, EAVE)
    def keep(x, t):
        z, y = RIDGE[1] + t * (EAVE[1] - RIDGE[1]), RIDGE[0] + t * (EAVE[0] - RIDGE[0])
        if abs(x - MX) < half and y < bay_(x) - .10:
            return False
        return not any(abs(x - d) < .50 and 5.72 < z < 6.55 for d in DORMERS)
    slates(-.42, xf + .42, RIDGE, EAVE, 'roof_%d', keep=keep, bands=(3, 4, 5, 10, 11, 12))
    slates(meet - .5, e + .42, (BR, MX), (BE, MX + half), 'roof_%d', 'z', keep=lambda z, t: main(z) < bay_(MX + t * half) + .22, bands=(3, 4), sag=.03)
    with part('roof_0'):
        under = SLATES[5].tinted(.10, .14, .24)
        # boards under the slates, and what closes the eaves
        face([(-.38, main(z_) - .06, z_) for z_ in (RIDGE[1], EAVE[1] - .03)] + [(xf + .38, main(z_) - .06, z_) for z_ in (EAVE[1] - .03, RIDGE[1])], under, (0, 1, 1))
        for x0, x1 in ((-.38, a), (b, xf + .38)):
            beam((x0, EAVE[0] - .13, EAVE[1] - .08), (x1, EAVE[0] - .13, EAVE[1] - .08), .07, .15, IVORY, sag=0)
            n = round((x1 - x0) / .62)
            for i in range(n):  # carved brackets under the eaves
                x = x0 + (x1 - x0) * (i + .5) / n
                if x < xf and not b < x < MX + half + .12:
                    beam((x, EAVE[0] - .10 + .34, zf + .02), (x, EAVE[0] - .06, EAVE[1] - .10), .09, .13, DARK, sag=0)
        face([(MX, BR - .07, meet - .3), (MX, BR - .07, e + .38), (MX + half - .02, BE - .07, e + .38), (MX + half - .02, BE - .07, HD - .6)], under, (1, 1, 0))
        face([(MX, BR - .07, meet - .3), (MX, BR - .07, e + .38), (MX - half, BE - .07, e + .38), (MX - half, BE - .07, HD - .6)], under, (-1, 1, 0))
        beam((MX + half - .03, BE - .04, HD + JET + .1), (MX + half - .03, BE - .04, e + .40), .07, .15, IVORY, sag=0)
        for s in (-1, 1):
            carved((MX + s * (half + .02), BE - .06, e + .40), (MX, BR - .03, e + .40))
        for x, h in ((MX, BR - .26), (MX + 1.5, bay_(MX + 1.5) - .22), (MX - 1.5, bay_(MX - 1.5) - .22)):
            beam((x, h, e - .1), (x, h, e + .40), .12, .14, DARK, sag=0)
        ridge_lead((MX, BR + .05, meet - .15), (MX, BR + .05, e + .44), sag=.03)
        finial(MX, BR + .10, e + .40)
        for s in (1,):  # lead in the valley
            q0, q1 = np.array((MX, BR + .02, meet)), np.array((MX + half, BE + .02, RIDGE[1] + (RIDGE[0] - BE) / k))
            w = np.array((.13, 0, 0)), np.array((0, 0, .13))
            face([q0 + w[0], q1 + w[0], q1 + w[1] + (0, .0, 0), q0 + w[1]], LEAD.tinted(.34, .38, .46), (.5, 1, .5))
    with part('roof_1'):
        face([(-.38, main(-.04) - .06, -.04), (xf + .38, main(-.04) - .06, -.04), (xf + .38, RIDGE[0] - .02, RIDGE[1]), (-.38, RIDGE[0] - .02, RIDGE[1])], M.beam, (0, 1, -1))
        ridge_lead((-.44, RIDGE[0] + .05, RIDGE[1]), (xf + .44, RIDGE[0] + .05, RIDGE[1]), .11)
        for z1 in (EAVE[1], -.04):
            carved((xf + .40, main(z1) - .05, z1), (xf + .40, RIDGE[0] - .03, RIDGE[1]))
        for z in (RIDGE[1], 5.6, 7.3, 2.1):
            beam((xf - .1, main(z) - .24, z), (xf + .40, main(z) - .24, z), .12, .14, DARK, sag=0)
        finial(xf + .38, RIDGE[0] + .10, RIDGE[1], 1.15)
        finial(-.36, RIDGE[0] + .10, RIDGE[1], 1.15)
        for d in DORMERS:
            dormer(S, d)
        chimney(10.45, .62, 11.75, 1.42, 6.6, 10.45), chimney(1.10, .62, 2.40, 1.42, 6.6, 10.45)  # (the back slope lies at 6.94 behind them: their feet go into it)
    S.fx('chimney_smoke', (11.1, 11.0, 1.0))


DORMERS = (2.55, 10.62)


def dormer(S, x):
    """A lit window under a small pediment with slates of its own."""
    z, w = 6.52, .46
    b = main_(z)
    face([(x - w, b - .1, z), (x + w, b - .1, z), (x + w, b + .86, z), (x, b + 1.24, z), (x - w, b + .86, z)], IVORY, (0, 0, 1))
    face([(x + w, b - .1, z), (x + w, b + .86, z - .98), (x + w, b + .86, z)], IVORY, (1, 0, 0))
    upper_window('z', z, x, b + .14, .54, .62, .55, 0, 1, frame=IVORY)
    bar('z', z, x - .012, b + .14, x + .012, b + .76, .05, IVORY)
    bar('z', z, x - w - .05, b + .84, x + w + .05, b + .92, .10, IVORY)
    bar('z', z, x - w - .02, b - .06, x + w + .02, b + .02, .10, IVORY)
    lathe([(0, 0), (.055, .0), (.055, .03), (0, .03)], (x, b + 1.04, z + .01), GOLD, 8, 0, 90)
    r, hw = b + 1.36, w + .16
    slates(z - 1.35, z + .20, (r, x), (b + .86, x + hw), 'roof_1', 'z', parts=1, sag=0, wide=.36, step=.24, keep=lambda q, t: main_(q) < r - t * .5 + .16)
    with part('roof_1'):
        face([(x, r - .03, z + .18), (x, r - .03, z - 1.3), (x - hw, b + .83, z - .99), (x - hw, b + .83, z + .18)], SLATES[5], (-1, 1, 0))
        face([(x, r - .03, z + .18), (x, r - .03, z - 1.3), (x + hw, b + .83, z - .99), (x + hw, b + .83, z + .18)], SLATES[5], (1, 1, 0))
        ridge_lead((x, r + .02, z - 1.35), (x, r + .02, z + .22), .06, 0, .8)
        for s in (-1, 1):
            beam((x + s * (hw + .01), b + .84, z + .20), (x, r + .0, z + .20), .06, .11, IVORY, sag=0)


# ---- upstairs ------------------------------------------------------------------------------------------------------------------
def boards(z0, z1, x1, h, mat, start, wide=.29):
    """A floor of boards; every course is one strip with its dark joints in it, so that it takes one piece of the stored light and not twelve."""
    kinds = [mat.tinted(*[v * k for v in mat.tint]) for k in (.76, .87, .95, 1, 1.09)]
    dark, n = mat.tinted(*[v * .22 for v in mat.tint]), max(1, round((z1 - z0) / wide))
    face([(start((z0 + z1) / 2), h - .012, z0), (x1, h - .012, z0), (x1, h - .012, z1), (start((z0 + z1) / 2), h - .012, z1)], dark, (0, 1, 0))
    for i in range(n):
        a, b, x, y = z0 + (z1 - z0) * i / n + .005, z0 + (z1 - z0) * (i + 1) / n - .005, start((z0 + z1) / 2), h + R.uniform(-.003, .003)
        xs, L = [x], x + R.uniform(.5, 2.2)
        while L < x1 - .4:
            xs += [L - .005, L + .005]
            L += R.choice([1.5, 1.9, 2.4, 2.9])
        xs.append(x1)
        v = [(u, y, z) for u in xs for z in (a, b)]
        fs, uv, m = [], [], []
        for j in range(len(xs) - 1):
            fs.append([j * 2, j * 2 + 1, j * 2 + 3, j * 2 + 2])
            m.append(G.solid_(R.choice(kinds) if j % 2 == 0 else dark))
            o1, o2 = R.random(), R.random()
            uv += [(xs[j] / 1.6 + o1, o2), (xs[j] / 1.6 + o1, o2 + (b - a) / 1.6), (xs[j + 1] / 1.6 + o1, o2 + (b - a) / 1.6), (xs[j + 1] / 1.6 + o1, o2)]
        add(v, fs, uv, m)


def upstairs(S):
    U = H
    fl = U + .02
    zf = HD + JET
    a, b, e = BAY
    walls = 1.06
    with part('up_in_room'):
        oak = M.oak.tinted(.80, .60, .46)
        boards(F, SZ + .02, W + JET - F, fl, oak, lambda z: 3.42), boards(SZ + .02, 3.42, W + JET - F, fl, oak, lambda z: SX + .02)
        boards(3.42, zf - .05, W + JET - F, fl, oak, lambda z: F), boards(zf - .05, e - .10, b - .10, fl, oak, lambda z: a + .10)
        # the dark below the stair's opening, and the last steps
        w, y0, pit = F - .04, -.04, IVORY.tinted(.16, .13, .11)
        for q, n in (([(w, y0, 3.42), (SX, y0, 3.42), (SX, y0, w), (w, y0, w)], (0, 1, 0)), ([(SX, y0, SZ), (3.42, y0, SZ), (3.42, y0, w), (SX, y0, w)], (0, 1, 0)),
                     ([(w, y0, w), (3.42, y0, w), (3.42, U - .005, w), (w, U - .005, w)], (0, 0, 1)), ([(w, y0, w), (w, y0, 3.42), (w, U - .005, 3.42), (w, U - .005, w)], (1, 0, 0))):
            face(q, pit, n)
        for i in range(2, 6):
            h, x = UP * (10 + i), SX + GO * i
            box(x - .03, h - .045, F, x + GO + .01, h, SZ, WALNUT.tinted(.66, .50, .40), 'z')
            face([(x - .03, h + .004, .44), (x + GO, h + .004, .44), (x + GO, h + .004, 1.00), (x - .03, h + .004, 1.00)], VELVET, (0, 1, 0))
        # the back walls: books and green, a rose room, a blue room
        top = U + 2.62
        rose, sky_ = M.mortar.tinted(1, .42, .42), M.mortar.tinted(.36, .66, 1)
        plaster('x', F, F, zf, U, top, GREEN, .006, holes=[(4.6, 5.8, U + 9, U + 10)]), plaster('z', F, F, 5.0, U, top, GREEN, .006)
        plaster('z', F, 5.0, 9.0, U, top, rose, .006), plaster('z', F, 9.0, W + JET, U, top, sky_, .006)
        panelling('x', .3, zf, U, high=.80), panelling('z', .3, 5.0, U, high=.80), panelling('z', 5.0, 9.0, U, high=.80), panelling('z', 9.0, W + JET, U, high=.80)
        motifs('z', 5.0, 9.0, U + .9, top - .2, [(5.9, 7.9, U, U + 2.0)], mat=M.mortar.tinted(1, .70, .66), step=.56), motifs('z', 9.0, W + .1, U + .9, top - .2, [(10.0, 12.0, U, U + 2.0)], mat=M.mortar.tinted(.70, .90, 1), step=.56)
        cornice('x', .3, zf, top), cornice('z', .3, W + JET, top)
        room_window('x', 6.95, U + .98, 1.0, 1.30)
        # walls between the rooms, cut at breast height as the whole house is
        cap_ = lambda p, q: beam(p, q, .20, .08, WALNUT, sag=0)
        doors = (6.55, 10.55)
        for x, m, m2 in ((5.0, rose, GREEN), (9.0, sky_, rose)):
            face([(x + .08, U, F), (x + .08, U, 5.08), (x + .08, U + walls, 5.08), (x + .08, U + walls, F)], m, (1, 0, 0))
            bar('x', x + .08, F, U, 5.08, U + .13, .03, IVORY)
            face([(x - .08, U, F), (x - .08, U, 5.08), (x - .08, U + walls, 5.08), (x - .08, U + walls, F)], m2, (-1, 0, 0))
            cap_((x, U + walls + .03, F), (x, U + walls + .03, 5.12))
        u = 4.92
        for d in doors + (None,):
            v = d if d else W + JET - .06
            face([(u, U, 5.06), (v, U, 5.06), (v, U + walls, 5.06), (u, U + walls, 5.06)], GREEN, (0, 0, 1))
            panelling('z', u, v, U, 5.06, .80)
            cap_((u - .04, U + walls + .03, 5.0), (v, U + walls + .03, 5.0))
            u = d + .92 if d else 0
        for d in doors:
            for x in (d, d + .92):
                beam((x, U, 5.0), (x, U + 2.08, 5.0), .11, .16, IVORY, sag=0)
            beam((d - .10, U + 2.12, 5.0), (d + 1.02, U + 2.12, 5.0), .20, .12, IVORY, sag=0)
        beam((W + JET - .10, U + .10, F), (W + JET - .10, U + .10, zf), .20, .22, WALNUT, sag=0)
        beam((0, U + .10, zf - .08), (a, U + .10, zf - .08), .18, .22, WALNUT, sag=0), beam((b, U + .10, zf - .08), (W + JET, U + .10, zf - .08), .18, .22, WALNUT, sag=0)
        beam((a, U + .10, e - .08), (b, U + .10, e - .08), .18, .22, WALNUT, sag=0), beam((b - .06, U + .10, zf - .1), (b - .06, U + .10, e), .16, .22, WALNUT, sag=0), beam((a + .06, U + .10, zf - .1), (a + .06, U + .10, e), .16, .22, WALNUT, sag=0)
        # the rail round the stair
        for p, q in (((SX, 3.44), (SX, SZ)), ((SX, SZ), (3.42, SZ)), ((F, 3.44), (SX, 3.44))):
            n = round(math.dist(p, q) / .19)
            spindles((p[0], fl, p[1]), (q[0], fl, q[1]), n, .86)
            beam((p[0], fl + .90, p[1]), (q[0], fl + .90, q[1]), .075, .07, WALNUT, sag=0)
        for x, z in ((SX, 3.44), (SX, SZ), (3.42, SZ)):
            newel(x, fl, z, 1.02)
        for x, t in ((doors[0], 58), (doors[1], 40)):  # the bedrooms' doors stand open
            door_leaf(x + .06, fl + .01, 4.98, .80, 2.0, IVORY, open_=-t)
    with part('up_in_furniture'):
        for x, t, cell in ((6.98, (1.0, .62, .58), (6, 0)), (10.98, (.62, .78, 1.0), (10, 0))):
            place('bed', x + .02, fl, 1.36, 'S', t, scale=.98)
            S.piece('bed', cell, (1, 2), 'S', 'bed', floor=1, at=(x + .02, 1.0))
        night_table(S, 7.98, fl, .62, (7, 0)), night_table(S, 11.98, fl, .62, (11, 0))
        wardrobe(S, 5.62, fl, (5, 0)), wardrobe(S, 9.62, fl, (9, 0))
        f.chest(S, (5, 3), 'E', fl, 1, (.12, -.1))
        for x, z, turn, cell, face_ in ((8.42, 3.45, -80, (8, 3), 'W'), (12.35, 3.45, -80, (12, 3), 'W')):
            place('chair', x, fl, z, turn, (.70, .56, .48))
            obox((x, fl + .485, z), (.36, .055, .34), VELVET if x < 9 else M.cloth.tinted(.24, .36, .60), turn)
            S.piece('chair', cell, (1, 1), face_, 'seat', floor=1, at=(x, z))
        place('portrait_man', 12.52, U + 1.10, F + .06, 'S')
        place('portrait_woman', 6.98, U + 1.56, F + .06, 'S')
        # the library: two cases of books, a desk with a chair, an armchair by the light
        for i, z in enumerate((4, 5)):
            f.bookshelf(S, (0, z), 'E', fl, 1, along=.02 * i)
        f.small_table(S, (3, 2), '', fl, 1, WALNUT, off=(.35, .10))
        place('chair', 3.86, fl, 3.32, 182, (.62, .50, .44))
        S.piece('chair', (3, 3), (1, 1), 'N', 'seat', floor=1, at=(3.86, 3.32))
        f._seat(f._turned(2.55, fl, 6.3, 65), .66, .58, .68, 1.10, 4, WALNUT.tinted(.86, .66, .54))
        obox((2.56, fl + .49, 6.3), (.52, .08, .54), M.cloth.tinted(.18, .42, .32), 65)
        S.piece('chair', (2, 6), (1, 1), 'E', 'seat', floor=1, at=(2.55, 6.3))
        lathe([(.17, 0), (.15, .03), (.035, .06), (.03, .56), (.20, .60), (.21, .625), (0, .625)], (2.35, fl, 7.30), WALNUT, 10, cap=False)  # a small round table with a lamp
        lathe([(.07, 0), (.03, .03), (.055, .14), (.02, .22)], (2.35, fl + .625, 7.30), GOLD, 7, cap=False)
        lathe([(.17, .19), (.11, .40)], (2.35, fl + .625, 7.30), glow('B', level=.7, shown=(.30, .22, .16)), 9, cap=False)
        S.piece('table', (2, 7), (1, 1), floor=1)
        place('tapestry', 3.98, U + .98, F + .05, 'S')
        lamp('B', (MX, U + 1.5, 8.2), 26, CANDLE, .3, note=False)
        # a settle on the gallery and a blue vase on a pillar at its end
        f._seat(f._turned(8.55, fl, 5.42, 0), 1.60, .50, .64, 1.00, 9, WALNUT.tinted(.86, .66, .54))
        obox((8.55, fl + .49, 5.44), (1.46, .08, .46), M.cloth.tinted(.18, .42, .32))
        S.piece('bench', (8, 5), (2, 1), 'S', 'seat', floor=1, at=(8.55, 5.42))
        pier(12.52, 5.62, fl, fl + .72, .15)
        lathe([(.07, 0), (.05, .04), (.13, .16), (.15, .28), (.08, .40), (.06, .46), (.10, .52)], (12.52, fl + .84, 5.62), M.marble.tinted(.30, .50, 1), 11)
        # the bay's seat
        box(a + .16, U, 8.82, b - .16, U + .42, e - .10, IVORY)
        obox((MX, U + .47, 9.0), (3.30, .10, .38), VELVET)
        for u, t in ((-1.4, (.80, .62, .24)), (-.2, (.18, .42, .32)), (1.35, (.80, .62, .24))):
            obox((MX + u, U + .64, 9.06), (.38, .30, .13), M.cloth.tinted(*t), ry=R.uniform(-9, 9))
        S.piece('bench', (5, 7), (3, 1), 'N', 'seat', floor=1, at=(MX, 8.9))
        for x, z, w, d, t in ((7.0, 3.05, 2.6, 1.6, (.80, .22, .28)), (11.0, 3.05, 2.6, 1.6, (.16, .30, .70)), (3.0, 5.7, 2.2, 2.6, (.10, .40, .30)), (8.6, 6.55, 6.6, 1.25, (.62, .08, .12))):
            rug_(x, z, w, d, fl + .008, M.cloth.tinted(*t))
        for cell, size in (((6, 2), (2, 2)), ((10, 2), (2, 2)), ((2, 5), (2, 2)), ((6, 6), (6, 1))):
            S.piece('carpet', cell, size, floor=1)
        obox((3.72, fl + .80, 2.62), (.34, .03, .26), M.canvas.tinted(1, .95, .8), 12), obox((3.98, fl + .81, 2.52), (.20, .06, .26), VELVET, -14)
        c.candle(None, 4.08, fl + .775, 2.78, 0)
        lamp('B', (4.0, fl + 1.12, 2.86), 40, CANDLE, .05)
        S.fx('candle', (4.08, fl + .9, 2.78))
        lamp('B', (2.55, fl + 1.25, 7.20), 70, CANDLE, .14)
        o.wall_lamp(S, 'x', F, 4.05 - .3, U + 1.45, 14)
        lamp('B', (1.6, U + 1.9, 5.2), 34, CANDLE, .4, note=False)
        for x in (5.75, 9.75, 12.7):  # three lamps along the gallery, on the posts of its wall
            lantern_(S, x, U + walls + .10, 5.02, 40)
    for r, cells in (('bedroom', (5, 0, 8, 4)), ('bedroom', (9, 0, 12, 4))):
        S.room(r, cells, floor=1)
    S.room('library', 'auto', floor=1)
    S.room_door((6, 5), (6, 4), floor=1), S.room_door((10, 5), (10, 4), floor=1)
    S.floors[1]['solid'] = ['#' * 13] + ['#...........#'] * 6 + ['#' * 13] + ['             '] * 3


def lantern_(S, x, h, z, power):
    """A brass lamp with a glass globe, standing on a wall."""
    lathe([(.07, 0), (.03, .03), (.05, .09), (.02, .13)], (x, h, z), GOLD, 7, cap=False)
    lathe([(.03, .12), (.075, .18), (.08, .25), (.045, .32), (0, .33)], (x, h, z), glow('B', level=.8, shown=(.36, .28, .20)), 8, cap=False)
    lamp('B', (x, h + .45, z + .12), power, CANDLE, .12)


def night_table(S, x, h, z, cell):
    box(x - .24, h + .08, z - .20, x + .24, h + .58, z + .20, WALNUT)
    beam((x - .28, h + .60, z), (x + .28, h + .60, z), .46, .05, WALNUT.tinted(.74, .56, .45), sag=0)
    obox((x, h + .42, z + .21), (.38, .18, .03), WALNUT.tinted(.70, .52, .42)), obox((x, h + .42, z + .235), (.05, .03, .03), GOLD)
    lathe([(.06, 0), (.03, .03), (.05, .12), (.02, .20)], (x - .02, h + .625, z), GOLD, 7, cap=False)  # a lamp with a shade of silk
    lathe([(.15, .17), (.10, .36)], (x - .02, h + .625, z), glow('B', level=.7, shown=(.30, .22, .16)), 9, cap=False)
    lamp('B', (x - .02, h + 1.12, z + .30), 56, CANDLE, .12)
    S.piece('table', cell, (1, 1), floor=1)


def wardrobe(S, x, h, cell):
    w, d, y = .92, .50, 1.92
    z0 = F + .02
    box(x - w / 2, h + .08, z0, x + w / 2, h + y, z0 + d, WALNUT)
    for s in (-1, 1):
        u = x + s * w / 4
        obox((u, h + 1.28, z0 + d + .012), (w / 2 - .08, 1.05, .03), WALNUT.tinted(.70, .52, .42)), obox((u, h + .42, z0 + d + .012), (w / 2 - .08, .48, .03), WALNUT.tinted(.70, .52, .42))
        obox((x + s * .045, h + .98, z0 + d + .035), (.02, .12, .03), GOLD)
        face([(x + w / 2 + .004, h + .3, z0 + .1), (x + w / 2 + .004, h + .3, z0 + d - .08), (x + w / 2 + .004, h + 1.75, z0 + d - .08), (x + w / 2 + .004, h + 1.75, z0 + .1)], WALNUT.tinted(.70, .52, .42), (1, 0, 0)) if s > 0 else None
    beam((x - w / 2 - .06, h + y + .05, z0 + d / 2), (x + w / 2 + .06, h + y + .05, z0 + d / 2), d + .12, .11, WALNUT.tinted(.46, .34, .28), sag=0)
    S.piece('wardrobe', cell, floor=1)


# ---- the preview ---------------------------------------------------------------------------------------------------------------
def preview_props(S):
    """The game's moving fire and smoke, so the quick pictures are not of an empty house."""
    with part('in_preview'):
        c.painted_fire(11.05, .18, .98, .55)
    with part('roof_preview'):
        c.painted_smoke(11.1, 10.95, 1.0, 5.0)


def lift(S, by):
    """Only for the quick pictures, whose ground lies at -0.10: the whole house as high over it as the game will have it."""
    import bpy
    for p in PARTS.values():
        p.v = [v + (0, by, 0) for v in p.v]
    for ob in bpy.context.scene.objects:
        if ob.type == 'LIGHT':
            ob.location.z += by
    for s in S.spills:
        s['at'][1] += by
    S.focal, S.view = [S.focal[0], S.focal[1] + by, S.focal[2]], [S.view[0], S.view[1] + by, S.view[2]]
    S.info['storey'] += by
    bpy.context.scene['storey'] = S.info['storey']


def make(plan, preview):
    S = Set('villa_terrace', W, D, 2, seed=41, storey=H, height=10.8, types=['villa'], plan=plan, res=1536)
    S.info['since'] = 9     # stays out of the towns of today until the owner has said yes to it
    S.info['waits'] = True   # no town of any layout takes it before the owner's yes (look at it in the game with --samples=1)
    S.info['raised'] = RISE  # how high its floor lies over the street (see the top of this script)
    S.info['steps'] = [[-.10, .56], [.04, .42], [.18, .42], [.28, .28], [.45, .28], [.55, .14], [.72, .14], [.82, .0]]  # out from the edge, height: for feet (steps_)
    S.info['steps_wide'] = .84
    S.focal, S.view = [TX, 1.74, TZ], [6.3, .8, 5.0]
    S.skins = {'plaster': {}}
    S.wall(0, 7, W - 1, 7)
    S.solid[7][6] = '.'
    S.set_door(6, 10, (6, 9))
    flight = [(0, 2), (0, 1), (0, 0), (1, 0), (2, 0)]
    S.solid[3][0] = '.'  # (the stair begins and ends in the walls' own row: one steps onto it from the room cells foot_in and landing_in)
    S.stairs(flight, (0, 3), (3, 0), 'N', 'E')
    S.floors[0]['stairs'].update(foot_in=[1, 3], landing_in=[3, 1])
    S.room('kitchen', (9, 1, 11, 6))
    S.room('living_room', [[x, z] for z in range(D - 1) for x in range(W) if S.solid[z][x] == '.' and (x, z) != (0, 3) and not (x > 8 and z < 7)], public=True)
    for z in (5, 6):
        S.room_door((8, z), (9, z))
    upto = os.environ.get('W3_UPTO', 'z')
    for k, step in zip('abcdefghijk', (rooms_below, stair, hall, kitchen, terrace, front, upper, roof, upstairs)):
        if k <= upto:
            step(S)
    if preview:
        preview_props(S)
    S.spill((MX, .5, D + .3), 5.5)
    for at in ((3.4, .8, 9.2), (9.6, .8, 9.2)):
        S.spill(at, 4.5 if at[0] < W else 3.6, power=1.0 if at[0] < W else .7)
    sun()
    if preview:
        lift(S, RISE - .10)
    return S


if '--clean' in sys.argv:
    G.clean()
else:
    run(make)
