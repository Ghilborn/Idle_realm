"""Street trees, hedges and bushes (stages/stage_2.md, S2-14; GUIDE.md 5.3). Stage 4 makes the forest with the same maker.

  python3 -I tools/world3d/pieces/trees_town.py [-- --only=tr_oak_a,tr_hedge]
  (or: blender -b --python tools/world3d/pieces/trees_town.py -- ...)

Needs numpy only. The same seed gives the same files. Writes
  assets/world3d/pieces/tr_leaves.png     leaf clumps, 4 x 2 cells: r, g = how the leaf is tilted, b = how light it is, a = its shape
  assets/world3d/pieces/tr_cards.png      every piece as the game's camera sees it, 4 x 4 cells: colour and shape
  assets/world3d/pieces/tr_cards_nrm.png  the same with the way each point faces (world x, y, z)
  assets/world3d/pieces/<id>.glb          three meshes: <id> (near), <id>_l1 (a quarter of it), <id>_l2 (two crossed cards, 8 triangles)
  data/world3d/pieces/trees_town.json     size, triangles, trunk and crown of each

What a corner of a mesh carries, read by shaders/world3d/leaf.gdshader:
  COLOR.a = layer. 62: a leaf clump (UV in tr_leaves), 63: the far card (UV in tr_cards), else a layer of the shared library (bark 13)
  COLOR.rgb = tint x how open the place is to the sky; for layer 62 its square root is stored (dark greens need the steps)
  UV2 = how far the corner flutters in the wind (units), and its place in the beat (0 to 1); on the card see the shader
Game axes: x along the street, y up, z towards the street.
"""
import json, math, multiprocessing, os, random, struct, sys, zlib
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # (one process a piece is faster)
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.path.join(REPO, 'assets', 'world3d', 'pieces')
BARK, LEAVES, CLUMP, CARD = 13, 56, 62, 63
CELLS = ('oak', 'linden', 'birch', 'apple', 'cypress', 'box', 'flower', 'birch_bark')
CAM = np.array([.6123724, .5, .6123724])  # from the ground to the camera (Iso3D.TILT)
RIGHT = np.array([.7071068, 0, -.7071068])
UP = np.cross(CAM, RIGHT)


LIGHTER = np.array([-.25, .93, -.25])  # where most light comes from through the day


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# --------------------------------------------------------------------------------------------------------------- pictures

def png(path, a):
    a = np.clip(a * 255 + .5, 0, 255).astype(np.uint8)
    h, w, n = a.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    part = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6 if n == 4 else 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(raw, 9)) + part(b'IEND', b''))


def half(a):
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def fill(rgb, a):
    """Colour under the see-through parts: the nearest leaf's, so that no edge gets a rim."""
    if a.shape[0] == 1:
        return rgb * 0 + rgb / np.maximum(a, 1e-4)[..., None] if a.max() > 0 else rgb
    low = fill(half(rgb), half(a))
    low = low.repeat(2, 0).repeat(2, 1)
    return np.where(a[..., None] > .02, rgb / np.maximum(a, 1e-4)[..., None], low)


WIDE = {  # half the width of a leaf along its length (0 = stalk, 1 = tip), for a leaf of length 1
    'oak': lambda t: .30 * np.sin(np.pi * np.clip(t, 0, 1) ** 1.25) ** .8 * (1 + .30 * np.cos(t * 27.0)),
    'linden': lambda t: .47 * np.clip(t * 9, 0, 1) ** .5 * np.clip(1 - t, 0, 1) ** .75 * (1 + .04 * np.cos(t * 60)),
    'birch': lambda t: .40 * np.clip(t * 5, 0, 1) ** .7 * np.clip(1 - t, 0, 1) ** .85 * (1 + .07 * np.cos(t * 55)),
    'apple': lambda t: .29 * np.sin(np.pi * np.clip(t, 0, 1) ** .9) ** .75,
    'box': lambda t: .33 * np.sin(np.pi * np.clip(t, 0, 1)) ** .6,
    'cypress': lambda t: .13 * np.sin(np.pi * np.clip(t, 0, 1) ** .8) ** .8 * (1 + .45 * np.cos(t * 42)),
}
#             leaves, length, spread of their feet, how wild
HEAP = {'oak': (90, .215, .31, .8), 'linden': (84, .20, .31, .8), 'birch': (84, .155, .34, .9), 'apple': (80, .19, .32, .8), 'box': (130, .125, .37, 1.1), 'cypress': (150, .29, .33, .30)}


def leaf_cell(kind, n):
    q = random.Random('leaf' + kind)
    out = np.zeros((n, n, 4))  # tilt x, tilt y, light, shape
    line = (np.arange(n) + .5) / n - .5
    count, size, spread, wild = HEAP[kind]
    for i in range(count):
        t = i / (count - 1)  # the last ones lie on top
        ang, r = q.uniform(0, math.tau), spread * math.sqrt(q.random()) * (1.0 - .45 * t)
        fx, fy = math.cos(ang) * r, math.sin(ang) * r
        L = size * q.uniform(.75, 1.15)
        if kind == 'cypress':
            fx *= .9
            fy = q.uniform(-.44, .12)
            way = math.pi / 2 - fx * 1.3 + q.gauss(0, wild)
        else:
            way = ang + q.gauss(0, wild)
        c, s = math.cos(way), math.sin(way)
        far = math.hypot(fx + c * L, fy + s * L)
        if max(abs(fx + c * L), abs(fy + s * L)) > .475 or (kind != 'cypress' and far > .47):
            continue
        m = L * 1.15  # (only the part of the picture that the leaf can reach)
        x0, x1, y0, y1 = (int(np.clip((k + .5) * n, 0, n)) for k in (fx - m, fx + m, -fy - m, -fy + m))
        x, y = np.meshgrid(line[x0:x1], -line[y0:y1])  # y up
        part = out[y0:y1, x0:x1]
        u, v = ((x - fx) * c + (y - fy) * s) / L, (-(x - fx) * s + (y - fy) * c) / L
        v = v - q.uniform(-.22, .22) * u * u
        w = WIDE[kind](np.clip(u, 0, 1))
        on = (u > 0) & (u < 1) & (np.abs(v) < w)
        stalk = (u > -.18) & (u <= .05) & (np.abs(v) < .018)
        tilt = np.array([q.gauss(0, .30), q.gauss(0, .30)])
        side = np.sign(v) * .22
        light = (.30 + .70 * t ** 1.3) * q.uniform(.84, 1.08)
        rib = np.exp(-(v / .022) ** 2) * .16 + np.exp(-(((u - np.abs(v) * .9) * 6.5) % 1 - .5) ** 2 / .012) * .05
        shade = light * (.80 + .24 * np.clip(u, 0, 1) + rib - .16 * np.clip(np.abs(v) / np.maximum(w, .02), 0, 1) ** 4)
        part[on, 0], part[on, 1] = (tilt[0] - s * side)[on], (tilt[1] + c * side)[on]
        part[on, 2], part[on, 3] = shade[on], 1
        part[stalk & (part[..., 3] == 0)] = (0, 0, light * .5, 1)
    return out


def flower_cell(n):
    q = random.Random('flowers')
    out = np.zeros((n, n, 4))
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n - .5, .5 - (y + .5) / n
    spots = [(-.27, .25), (.20, .30), (.02, .02), (-.30, -.17), (.30, -.05), (.10, -.31), (-.08, .33), (.33, .16), (-.14, -.34)]
    for i, (fx, fy) in enumerate(spots):
        r0 = q.uniform(.085, .125)
        dx, dy = x - fx - q.uniform(-.02, .02), y - fy
        r, a = np.hypot(dx, dy) / r0, np.arctan2(dy, dx) + q.uniform(0, 6)
        for ring, (reach, light) in enumerate(((1.0, .80), (.70, .95), (.40, 1.05))):
            edge = reach * (.80 + .20 * np.abs(np.cos(a * 2.5 + ring * 1.1)) ** .6)
            on = r < edge
            out[on] = np.stack([dx / r0 * .5, dy / r0 * .5, light * (.62 + .38 * r / edge), np.ones_like(r)], -1)[on]
        out[r < .13, 2] = .55
    return out


def birch_cell(n):
    """White bark with dark dashes: runs round the trunk without a seam; up and down it is laid there and back."""
    q = np.random.default_rng(4)
    y, x = np.mgrid[0:n, 0:n] / n
    out = np.zeros((n, n, 4))
    grain = sum(np.interp(y * f % 1, np.linspace(0, 1, 9), np.r_[(g := q.random(8)), g[0]]) / f ** .3 for f in (3, 7, 17)) / 2.1
    light = .72 + .25 * grain
    for i in range(46):
        cx, cy, w, h = q.random(), q.uniform(.02, .98), q.uniform(.03, .16), q.uniform(.003, .009)
        d = np.abs((x - cx + .5) % 1 - .5) / w
        light *= 1 - .75 * np.exp(-(d ** 4) - ((y - cy) / h) ** 2)
    for i in range(5):  # old scars
        cx, cy, w, h = q.random(), q.uniform(.1, .9), q.uniform(.08, .15), q.uniform(.03, .06)
        d = np.abs((x - cx + .5) % 1 - .5) / w
        light *= 1 - .85 * np.exp(-((d ** 2 + ((y - cy + d * d * .02) / h) ** 2) * (1.4 + grain)) ** 2)
    out[..., 2], out[..., 3] = light, 1
    return out


def leaf_picture():
    big, sheet = 1024, np.zeros((512, 1024, 4))
    for i, k in enumerate(CELLS):
        c = birch_cell(256).repeat(4, 0).repeat(4, 1) if k == 'birch_bark' else flower_cell(big) if k == 'flower' else leaf_cell(k, big)
        c[..., 0:2] = c[..., 0:2] * .5 + .5
        a = c[..., 3].copy()
        c[..., :3] *= a[..., None]
        for _ in range(2):
            c = half(c)
        a = c[..., 3]
        c = np.dstack([fill(c[..., :3], a), a])
        sheet[i // 4 * 256:i // 4 * 256 + 256, i % 4 * 256:i % 4 * 256 + 256] = c
    return sheet


# ------------------------------------------------------------------------------------------------------------------ meshes

class Shape:
    def __init__(self):
        self.p, self.n, self.uv, self.w, self.c, self.f = [], [], [], [], [], []
        self.count = 0

    def add(self, p, n, uv, w, c, f):
        """p, n: k x 3; uv, w: k x 2; c: k x 4 (tint and layer number); f: triangles, seen from outside against the clock."""
        k = len(p)
        self.p.append(np.asarray(p, float)); self.n.append(unit(n)); self.uv.append(np.asarray(uv, float))
        self.w.append(np.broadcast_to(np.asarray(w, float), (k, 2))); self.c.append(np.broadcast_to(np.asarray(c, float), (k, 4)))
        self.f.append(np.asarray(f, int) + self.count)
        self.count += k

    def done(self):
        return [np.concatenate(a) for a in (self.p, self.n, self.uv, self.w, self.c, self.f)]


def curve(a, b, up, bend, q, n):
    """From a to b, leaving a steeply (up) and wandering a little."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    m = (a + b) / 2 + np.array([q.gauss(0, bend), up, q.gauss(0, bend)]) * L
    t = np.linspace(0, 1, n + 1)[:, None]
    return (1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * b


def tube(s, line, r0, r1, sides, open_, tint, layer=BARK, power=1.0, root=0.0, cell=None):
    line = np.asarray(line, float)
    n = len(line)
    go = unit(np.gradient(line, axis=0))
    side = unit(np.cross(go, [.31, .05, .95]))
    other = np.cross(go, side)
    t = np.linspace(0, 1, n)
    r = r0 + (r1 - r0) * t ** power
    a = np.linspace(0, math.tau, sides + 1)
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    ring = np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * other[:, None]
    rr = np.repeat(r[:, None], sides + 1, 1)
    if root:  # the foot spreads into roots
        rr = rr * (1 + root * np.exp(-np.maximum(line[:, 1], 0) / .28)[:, None] * (.55 + .45 * np.cos(a * 5 + root * 9)))
    p = line[:, None] + ring * rr[..., None]
    if cell is None:
        uv = np.stack(np.broadcast_arrays(a[None] / math.tau * max(round(math.tau * r0 / 1.5 * 1.4), .5 if r0 > .08 else .25), -long[:, None] / 1.5), -1)
    else:  # a picture of its own: round once, up there and back
        v = np.abs((long / 1.3) % 2 - 1)
        uv = np.stack(np.broadcast_arrays(a[None] / math.tau, v[:, None]), -1)
        uv = place(cell, uv * .97 + .015)
    f = []
    for i in range(n - 1):
        for j in range(sides):
            k = i * (sides + 1) + j
            f += [(k, k + sides + 1, k + 1), (k + 1, k + sides + 1, k + sides + 2)]
    p = p.reshape(-1, 3)
    o = open_(p) if callable(open_) else np.full(len(p), open_)
    c = np.c_[np.asarray(tint)[None] * o[:, None], np.full(len(p), layer)]
    s.add(p, ring.reshape(-1, 3), uv.reshape(-1, 2), (0, 0), c, f)


def place(cell, uv):
    """0 to 1 in a cell of tr_leaves (v up) -> in the whole picture (v down)."""
    i = CELLS.index(cell)
    return np.stack([(i % 4 + uv[..., 0]) / 4, (i // 4 + 1 - uv[..., 1]) / 2], -1)


def quads(s, at, out, middle, size, n, cell, tint, open_, q, spread=.42, upright=False, loose=.75, lift=.35, flutter=.10, soft=.45, ball=None):
    """One clump: n bent leaves-pictures round `at`, looking along `out` more or less. `middle`: what the crown's roundness is felt from."""
    ph = q.random()
    tone = q.uniform(.86, 1.12)
    for i in range(n):
        off = np.array([q.gauss(0, 1), q.gauss(0, .8), q.gauss(0, 1)])
        c = at + off / max(np.linalg.norm(off), .4) * size * spread * q.uniform(.4, 1)
        face = unit(out + np.array([q.gauss(0, loose), q.gauss(0, loose) + lift, q.gauss(0, loose)]))
        if upright:
            b = unit(np.array([q.gauss(0, .16), 1, q.gauss(0, .16)]))
            a = unit(np.cross(b, face))
            face = np.cross(a, b)
        else:
            a = unit(np.cross(face, [q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1)]))
            b = np.cross(face, a)
        h = size * q.uniform(.82, 1.18) / 2
        corner = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], float)
        p = c + (corner[:, :1] * a + corner[:, 1:] * b) * h - face * np.array([.30, 0, .30, 0])[:, None] * h
        p[:, 1] += max(0, -.04 - p[:, 1].min())  # nothing under the ground
        uv = corner * .5 + .5
        if q.random() < .5:
            uv[:, 0] = 1 - uv[:, 0]
        nrm = unit(p - (at - out * size * .55)) * (1 - soft) + unit(p - middle) * soft + np.array([0, .10, 0])
        if ball is not None:  # each bough lighter on top, dark where it meets the next
            up = np.clip(((p - ball[0]) @ LIGHTER / ball[1] + .75) / 1.5, 0, 1)
            shade = .58 + .50 * up
        else:
            shade = 1
        col = np.c_[np.asarray(tint)[None] * (shade * open_(p) * tone * q.uniform(.93, 1.07))[:, None], np.full(4, CLUMP)]
        s.add(p, nrm, place(cell, uv), np.c_[np.full(4, flutter), np.full(4, (ph + i * .13) % 1)], col, [(0, 1, 2), (0, 2, 3)])


WAYS = unit(np.array([(math.cos(i * 2.39996) * math.sqrt(1 - h * h), h, math.sin(i * 2.39996) * math.sqrt(1 - h * h)) for i, h in enumerate(np.linspace(.08, .98, 26))]))


def openness(balls, thick):
    """How much sky a place sees through a crown made of balls (centre, radius): 0.25 deep inside to 1."""
    C, r = np.array([b[0] for b in balls]), np.array([b[1] for b in balls])

    def f(p):
        p = np.atleast_2d(np.asarray(p, float))
        m = C[None] - p[:, None]  # points x balls x 3
        along = np.einsum('pbk,wk->pbw', m, WAYS)
        d2 = (m ** 2).sum(-1)[..., None] - along ** 2
        h = np.sqrt(np.maximum(r[None, :, None] ** 2 - d2, 0))
        way = np.maximum(along + h, 0) - np.maximum(along - h, 0)
        return .34 + .66 * np.exp(-thick * way.sum(1)).mean(-1)
    return f


def far_apart(pts, n, q):
    """n of the points, spread evenly."""
    pts = np.asarray(pts)
    take = [q.randrange(len(pts))]
    d = np.linalg.norm(pts - pts[take[0]], axis=1)
    while len(take) < min(n, len(pts)):
        take.append(int(d.argmax()))
        d = np.minimum(d, np.linalg.norm(pts - pts[take[-1]], axis=1))
    return pts[take]


def crown_points(balls, n, q, under=-.35, inside=.80):
    pts = []
    for c, r in balls:
        for _ in range(500):
            d = unit([q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1)])
            if d[1] < under:
                continue
            p = c + d * r * q.uniform(.86, 1.0)
            if all(np.linalg.norm(p - k) > g * inside for k, g in balls if k is not c):
                pts.append(p)
    return far_apart(pts, n, q)


def nearest_ball(p, balls):
    return min(balls, key=lambda b: np.linalg.norm(p - b[0]) / b[1])


SPECIES = {
    # h: height, bare: where the crown begins, wide: its half width, trunk: its radius, balls: rings of (count, height share, distance share, size share)
    'oak': dict(cell='oak', tint=(.165, .235, .052), bark=(.80, .70, .60), leaf=.90, thick=.75, bend=.045, root=.9,
                rings=((6, .24, .74, .36), (5, .52, .50, .38), (3, .76, .24, .33))),
    'linden': dict(cell='linden', tint=(.155, .270, .058), bark=(.72, .66, .60), leaf=.80, thick=.80, bend=.02, root=.6,
                   rings=((5, .17, .62, .42), (5, .42, .56, .42), (4, .66, .38, .38), (1, .88, .03, .36))),
    'birch': dict(cell='birch', tint=(.225, .290, .060), bark=None, leaf=.70, thick=.70, bend=.03, root=.25,
                  rings=((4, .10, .50, .36), (4, .30, .54, .38), (4, .50, .44, .36), (3, .70, .28, .31), (1, .88, .05, .26))),
    'apple': dict(cell='apple', tint=(.150, .228, .076), bark=(.70, .62, .55), leaf=.62, thick=.95, bend=.06, root=.5,
                  rings=((5, .30, .66, .40), (4, .62, .38, .40), (1, .80, .02, .34))),
}
TREES = {
    'tr_oak_a': ('oak', 11, dict(h=7.4, bare=1.9, wide=3.0, trunk=.34)),
    'tr_oak_b': ('oak', 12, dict(h=5.3, bare=1.5, wide=2.0, trunk=.21)),
    'tr_linden_a': ('linden', 21, dict(h=7.8, bare=1.7, wide=2.15, trunk=.26)),
    'tr_linden_b': ('linden', 22, dict(h=5.6, bare=1.5, wide=1.55, trunk=.17)),
    'tr_birch_a': ('birch', 31, dict(h=7.6, bare=1.9, wide=1.60, trunk=.15)),
    'tr_birch_b': ('birch', 32, dict(h=5.6, bare=1.5, wide=1.20, trunk=.105)),
    'tr_apple_a': ('apple', 41, dict(h=3.9, bare=1.05, wide=1.75, trunk=.17)),
    'tr_apple_b': ('apple', 42, dict(h=3.0, bare=.85, wide=1.25, trunk=.12)),
}
LEVELS = (dict(tris=3500, sides=9, clump=8, grow=1.0, twigs=True), dict(tris=900, sides=5, clump=5, grow=1.62, twigs=False))


def balls_of(sp, d, q):
    out, tall = [], d['h'] - d['bare']
    for count, up, far, big in sp['rings']:
        turn = q.uniform(0, math.tau)
        for i in range(count):
            a = turn + (i + q.uniform(-.22, .22)) * math.tau / count
            r = big * d['wide'] * q.uniform(.86, 1.14)
            c = np.array([math.cos(a) * far * d['wide'], d['bare'] + tall * (up + q.uniform(-.05, .05)), math.sin(a) * far * d['wide']])
            c[1] = min(c[1], d['h'] - r * .92)
            out.append((c, r))
    return out


def fruit(s, p, r, tint, o):
    a = np.array([[1, 0, 0], [0, 0, 1], [-1, 0, 0], [0, 0, -1], [0, 1, 0], [0, -1, 0]], float)
    f = [(4, 1, 0), (4, 2, 1), (4, 3, 2), (4, 0, 3), (5, 0, 1), (5, 1, 2), (5, 2, 3), (5, 3, 0)]
    s.add(p + a * r, a, a[:, :2] * .1, (.03, .5), np.r_[np.asarray(tint) * o, 55], f)


def tree(kind, seed, d, level):
    sp, lv, s = SPECIES[kind], LEVELS[level], Shape()
    q = random.Random(seed)
    balls = balls_of(sp, d, q)
    open_ = openness(balls, sp['thick'] / d['wide'] * 2.2)
    dark = lambda p: np.minimum(open_(p), .95) * .9
    bark = dict(tint=sp['bark'] or (.80, .77, .70), layer=BARK if sp['bark'] else CLUMP, cell=None if sp['bark'] else 'birch_bark')
    lean = np.array([q.gauss(0, sp['bend']), 0, q.gauss(0, sp['bend'])]) * d['h'] * .5
    top = np.array([0, d['bare'] + (d['h'] - d['bare']) * (.62 if kind != 'birch' else .86), 0]) + lean * .5
    q2 = random.Random(seed + 500)
    n = 9 if level == 0 else 4
    t = np.linspace(0, 1, n + 1)[:, None]
    trunk = np.array([0, -.15, 0]) * (1 - t) + top * t + np.sin(t * math.pi) * lean + np.sin(t * 7 + seed) * np.array([.05, 0, .04]) * d['trunk'] * 4 * t
    tube(s, trunk, d['trunk'], d['trunk'] * .28, lv['sides'], dark, power=.8, root=sp['root'], **bark)
    on_trunk = lambda y: trunk[np.abs(trunk[:, 1] - y).argmin()]
    limbs = []
    for c, r in balls:  # a limb to the middle of every ball
        y0 = max(d['bare'] * .82, c[1] - np.hypot(c[0], c[2]) * (.75 if kind != 'birch' else 1.1) - .3)
        a = on_trunk(min(y0, top[1] - .1))
        thick = d['trunk'] * (.44 if kind != 'birch' else .30) * (r / d['wide'] / .43) ** .5
        line = curve(a, c, .16, .06, q2, 4 if level == 0 else 2)
        limbs.append((line, thick))
        tube(s, line, thick, thick * .42, 6 if level == 0 else 4, dark, **bark)
    room = lv['tris'] - sum(len(f) for f in s.f)
    apples = kind == 'apple'
    if apples:
        room -= 8 * (34 if level == 0 else 9)
    if lv['twigs']:
        room -= int(lv['tris'] * .20)
    many = int(room * .985 / 2 / lv['clump'])
    pts = crown_points(balls, many, random.Random(seed + 900), under=-.30 if kind != 'birch' else -.6)
    if lv['twigs']:  # branches to the tufts, thinner twigs from them
        left = int(lv['tris'] * .20)
        q3 = random.Random(seed + 700)
        for (c, r), (line, thick) in zip(balls, limbs):
            own = [p for p in pts if nearest_ball(p, balls)[0] is c]
            q3.shuffle(own)
            for i, p in enumerate(own[:7]):
                sides, seg = (4, 3) if i < 3 else (3, 2)
                if left < sides * seg * 2:
                    break
                left -= sides * seg * 2
                w = thick * (.40 if i < 3 else .22)
                tube(s, curve(line[-2 if i % 2 else -3], p, .10, .10, q3, seg), w, w * .35, sides, dark, **bark)
    q4 = random.Random(seed + 300)
    size = sp['leaf'] * (d['wide'] / {'oak': 3.0, 'linden': 2.15, 'birch': 1.6, 'apple': 1.75}[kind]) ** .5 * lv['grow']
    for p in pts:
        c, r = nearest_ball(p, balls)
        out = unit(p - c)
        middle = np.array([c[0] * .4, c[1] - r * .5, c[2] * .4])
        quads(s, p - out * size * .10, out, middle, size, lv['clump'], sp['cell'], sp['tint'], open_, q4, flutter=.05 * lv['grow'], ball=(c, r))
    if apples:
        q5 = random.Random(seed + 40)
        for p in far_apart([p for p in crown_points(balls, 160, q5, under=-.5) if p[1] < d['h'] * .86], 34 if level == 0 else 9, q5):
            c, r = nearest_ball(p, balls)
            fruit(s, p + unit(p - c) * size * .16, .062 if level == 0 else .09, (.62, .085, .035) if q5.random() < .8 else (.62, .30, .05), .55 + .45 * open_(p)[0])
    return s


def cypress(seed, h, wide, trunk, level):
    s, q, lv = Shape(), random.Random(seed), LEVELS[level]
    form = lambda t: wide * (np.clip(t * 6 + .35, 0, 1) ** .8) * np.clip(1 - np.clip((t - .30) / .72, 0, 1) ** 1.9, .03, 1)
    low = .28
    balls = [(np.array([0, low + (h - low) * t, 0]), float(form(t)) * .92 + .02) for t in np.linspace(.03, .95, 15)]
    open_ = openness(balls, .9 / wide)
    tube(s, [(0, -.12, 0), (0, .4, 0), (.02, h * .5, 0), (0, h * .93, .02)], trunk, .02, 7 if level == 0 else 4, lambda p: open_(p) * .8, (.70, .60, .52), root=.6)
    if level == 0:  # a dark heart, so that no light shows through the thin column
        pass
    n = 4 if level == 0 else 3
    many = int((lv['tris'] * (.80 if level == 0 else .92) - sum(len(f) for f in s.f)) / 2 / n)
    pts = []
    for i in range(6000):
        t, a = q.uniform(0, 1) ** .85, q.uniform(0, math.tau)
        lump = 1 + .13 * math.sin(a * 3 + t * 9 + seed) + .08 * math.sin(a * 5 - t * 23)
        r = float(form(t)) * lump
        pts.append((math.cos(a) * r, low + (h - low) * t, math.sin(a) * r))
    pts = far_apart(pts[:2600], many, q)
    size = .52 * (wide / .62) ** .5 * (1 if level == 0 else 1.7)
    for p in pts:
        out = unit([p[0], .12, p[2]])
        t = (p[1] - low) / (h - low)
        k = size * (1 - .45 * t)
        quads(s, p - out * k * .22 - np.array([0, k * .12 + max(0, p[1] + k * .4 - h), 0]), out, np.array([0, p[1] - wide * .8, 0]), k, n, 'cypress', (.082, .140, .050), open_, q,
              spread=.22, upright=True, loose=.38, lift=0, flutter=.02, soft=.55)
    return s


def rounded(p, size, r):
    """The way a box with round edges faces at p."""
    k = np.maximum(np.asarray(size) / 2 - r, 0)
    return p - np.clip(p, -k, k)


def hedge(form, seed, level):
    """One cell long. straight: along x; corner: from the west (-x) round to the street side (+z); end: from the west, its round end to the east."""
    s, q = Shape(), random.Random(seed)
    H, D = 1.15, .62
    boxes = {'straight': [((-.5, .5), (-D / 2, D / 2))], 'corner': [((-.5, D / 2), (-D / 2, D / 2)), ((-D / 2, D / 2), (-D / 2, .5))], 'end': [((-.5, .34), (-D / 2, D / 2))]}[form]
    ends = {'straight': (), 'corner': (), 'end': ('x1',)}[form]
    inside = lambda x, z, g: any(a[0] - g < x < a[1] + g and b[0] - g < z < b[1] + g for a, b in boxes)
    open_ = lambda p: np.clip(.30 + .75 * np.clip(np.atleast_2d(p)[:, 1] / H, 0, 1) ** .8, 0, 1)
    dark, core = (.30, .33, .26), []
    step = 2 if level == 0 else 1
    for (x0, x1), (z0, z1) in boxes:  # the dark heart
        m = .10
        a0, a1, b0, b1 = x0 + (m if form != 'straight' and x0 > -.49 else 0), x1 - (m if x1 < .49 else 0), z0 + (m if z0 > -.49 else 0), z1 - (m if z1 < .49 else 0)
        for (o, u, v, n) in (((a0, 0, b1), (a1 - a0, 0, 0), (0, H - m, 0), (0, 0, 1)), ((a1, 0, b0), (a0 - a1, 0, 0), (0, H - m, 0), (0, 0, -1)),
                             ((a1, 0, b1), (0, 0, b0 - b1), (0, H - m, 0), (1, 0, 0)), ((a0, 0, b0), (0, 0, b1 - b0), (0, H - m, 0), (-1, 0, 0)),
                             ((a0, H - m, b1), (a1 - a0, 0, 0), (0, 0, b0 - b1), (0, 1, 0))):
            o, u, v = (np.array(k, float) for k in (o, u, v))
            p = np.array([o, o + u, o + u + v, o + v])
            uv = np.array([(0, 0), (np.linalg.norm(u), 0), (np.linalg.norm(u), np.linalg.norm(v)), (0, np.linalg.norm(v))]) / 1.5
            s.add(p, np.tile(np.array(n, float), (4, 1)), uv, (0, 0), np.c_[np.array(dark)[None] * open_(p)[:, None] * .6, np.full(4, LEAVES)], [(0, 1, 2), (0, 2, 3)])
    pts = []
    while len(pts) < 2600:  # a clipped face, a little uneven
        x, y, z = q.uniform(-.5, .5), q.uniform(.02, H), q.uniform(-.5, .5)
        if not inside(x, z, 0):
            continue
        gaps = {'top': H - y}
        for n, (dx, dz) in {'x1': (1, 0), 'x0': (-1, 0), 'z1': (0, 1), 'z0': (0, -1)}.items():
            for g in np.arange(0, .12, .02):
                if abs(x + dx * g) < .5 and abs(z + dz * g) < .5 and not inside(x + dx * g, z + dz * g, 0):
                    gaps[n] = g
                    break
        near = lambda k: float(gaps.get(k, 1) < .11)
        n = np.array([near('x1') - near('x0'), near('top'), near('z1') - near('z0')])
        if not n.any():
            continue
        pts.append((x, y, z, *n))
    pts = np.array(pts)
    many = (75 if level == 0 else 17) * (1.15 if form == 'corner' else 1)
    chosen = far_apart(pts[:, :3], int(many), q)
    size = .36 if level == 0 else .66
    for p in chosen:
        k = pts[np.linalg.norm(pts[:, :3] - p, axis=1).argmin()]
        out = unit(k[3:])
        quads(s, p - out * .07, out, p - out * .9, size, 4 if level == 0 else 4, 'box', (.110, .175, .046), open_, q, spread=.40, loose=.42, lift=.05, flutter=.018, soft=.6)
    return s


def bush(kind, seed, level):
    s, q, lv = Shape(), random.Random(seed), LEVELS[level]
    if kind == 'hazel':
        balls = [(np.array([math.cos(a) * .34, .42 + .08 * i, math.sin(a) * .34]), .36) for i, a in enumerate((.3, 2.3, 4.4))] + [(np.array([.03, .78, 0]), .36)]
        cell, tint, size = 'linden', (.170, .255, .054), .46
    else:
        balls = [(np.array([math.cos(a) * .36, .32, math.sin(a) * .36]), .34) for a in (.9, 2.2, 3.7, 5.3)] + [(np.array([0, .56, 0]), .34)]
        cell, tint, size = 'apple', (.125, .200, .054), .40
    open_ = openness(balls, 1.5)
    for i in range(6 if level == 0 else 3):
        a = i * 1.05 + .4
        tube(s, curve((math.cos(a) * .06, -.05, math.sin(a) * .06), balls[i % len(balls)][0] + [0, .1, 0], .1, .1, q, 2), .025, .010, 3, .5, (.62, .52, .44))
    n = 6 if level == 0 else 4
    room = (1100 if level == 0 else 270) - sum(len(f) for f in s.f) - (120 if kind == 'rose' and level == 0 else 24 if kind == 'rose' else 0)
    size *= 1 if level == 0 else 1.6
    for p in crown_points(balls, int(room / 2 / n), q, under=-.5):
        c, r = nearest_ball(p, balls)
        quads(s, p - unit(p - c) * size * .16, unit(p - c), np.array([0, .1, 0]), size, n, cell, tint, open_, q, flutter=.03, ball=(c, r))
    if kind == 'rose':
        for p in crown_points(balls, 30 if level == 0 else 6, q, under=.0):
            c, r = nearest_ball(p, balls)
            quads(s, p + unit(p - c) * .06, unit(p - c), np.array([0, .1, 0]), .36 if level == 0 else .60, 1, 'flower', (.80, .26, .30), lambda k: .6 + .4 * open_(k), q, spread=.05, loose=.15, flutter=.03)
    return s


def all_pieces():
    out = {}
    for i, (kind, seed, d) in TREES.items():
        out[i] = (lambda lv, k=kind, s=seed, e=d: tree(k, s, e, lv), dict(kind=kind, trunk=d['trunk'], crown=[d['bare'], d['wide']]))
    out['tr_cypress_a'] = (lambda lv: cypress(51, 6.6, .66, .10, lv), dict(kind='cypress', trunk=.10, crown=[.3, .66]))
    out['tr_cypress_b'] = (lambda lv: cypress(52, 4.6, .50, .08, lv), dict(kind='cypress', trunk=.08, crown=[.3, .50]))
    for j, f in enumerate(('straight', 'corner', 'end')):
        out['tr_hedge' + ('' if f == 'straight' else '_' + f)] = (lambda lv, f=f, j=j: hedge(f, 61 + j, lv), dict(kind='hedge'))
    out['tr_bush_hazel'] = (lambda lv: bush('hazel', 71, lv), dict(kind='bush'))
    out['tr_bush_rose'] = (lambda lv: bush('rose', 74, lv), dict(kind='bush'))
    return out


# ------------------------------------------------------------------------------------------------------- the far card's picture

def looks(m, sheet, bark, n):
    """The piece as the game's camera sees it, without light: colour (linear), the way it faces, shape; and what part of the world the picture shows."""
    p, nr, uv, _, c, f = m
    X, Y, Z = p @ RIGHT, p @ UP, p @ CAM
    x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max()
    low = y0
    wide = max(x1 - x0, y1 - y0) * 1.03
    x0, y0 = (x0 + x1 - wide) / 2, (y0 + y1 - wide) / 2
    x, y = (X - x0) / wide * n, (1 - (Y - y0) / wide) * n
    depth, col, face, a = np.full((n, n), -1e9), np.zeros((n, n, 3)), np.zeros((n, n, 3)), np.zeros((n, n))
    sh, sw = sheet.shape[:2]
    for t in f:
        tx, ty = x[t], y[t]
        area = (tx[1] - tx[0]) * (ty[2] - ty[0]) - (tx[2] - tx[0]) * (ty[1] - ty[0])
        if abs(area) < 1e-6:
            continue
        i0, i1, j0, j1 = max(int(tx.min()), 0), min(int(tx.max()) + 2, n), max(int(ty.min()), 0), min(int(ty.max()) + 2, n)
        if i0 >= i1 or j0 >= j1:
            continue
        gx, gy = np.meshgrid(np.arange(i0, i1) + .5, np.arange(j0, j1) + .5)
        w1 = ((gx - tx[0]) * (ty[2] - ty[0]) - (tx[2] - tx[0]) * (gy - ty[0])) / area
        w2 = ((tx[1] - tx[0]) * (gy - ty[0]) - (gx - tx[0]) * (ty[1] - ty[0])) / area
        w = np.stack([1 - w1 - w2, w1, w2], -1)
        z = w @ Z[t]
        box = np.s_[j0:j1, i0:i1]
        on = (w > -1e-6).all(-1) & (z > depth[box])
        if not on.any():
            continue
        layer, tint, u, nn = c[t[0], 3], w @ c[t, :3], w @ uv[t], w @ nr[t]
        if layer == CLUMP:
            s = sheet[np.clip((u[..., 1] * sh).astype(int), 0, sh - 1), np.clip((u[..., 0] * sw).astype(int), 0, sw - 1)]
            on &= s[..., 3] > .45
            tint = tint * s[..., 2:3]
            nn = nn + ((s[..., :1] * 2 - 1) * RIGHT + (s[..., 1:2] * 2 - 1) * UP) * .5
        else:
            tint = tint * np.array(bark[int(layer)])
        depth[box][on] = z[on]
        col[box][on], face[box][on], a[box][on] = tint[on], unit(nn)[on], 1
    return col, face, a, (x0, y0, wide, low)


def cards(where, cell, count=4):
    """Two crossed cards: the first looks at the camera, the second is seen by the sun. Never turned with the piece (the shader sees to it)."""
    x0, y0, wide, low = where
    s = Shape()
    i, j = cell % count, cell // count
    tall = 1 / math.cos(math.radians(30))
    ahead = max(0, -low * 2) * np.array([.7071068, 0, .7071068])  # so far to the front that nothing of the picture is under the ground
    lift = max(0, -low) * tall
    for way, second in ((RIGHT, 0), (np.array([.7071068, 0, .7071068]), 1)):
        p, uv, f = [], [], []
        for k in range(3):
            for v in (0, 1):
                e = way * (x0 + wide * k / 2) + np.array([0, (y0 + wide * v) * tall + lift, 0]) + ahead
                p.append(e)
                uv.append(((i + k / 2) / count, (j + 1 - v) / count))
        for k in range(2):
            f += [(k * 2, k * 2 + 2, k * 2 + 1), (k * 2 + 1, k * 2 + 2, k * 2 + 3)]
        s.add(p, np.tile([0, 1., 0], (6, 1)), uv, (max(0, -low * 2), second), (1, 1, 1, CARD), f)
    return s


# --------------------------------------------------------------------------------------------------------------------- files

def glb(path, meshes):
    blob, views, access, nodes, out = b'', [], [], [], []

    def put(a, kind, comp, norm=False, target=34962, ends=False):
        nonlocal blob
        d = a.tobytes()
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d), 'target': target})
        blob += d + b'\0' * (-len(d) % 4)
        x = {'bufferView': len(views) - 1, 'componentType': comp, 'count': len(a), 'type': kind}
        if norm:
            x['normalized'] = True
        if ends:
            x['min'], x['max'] = [float(v) for v in a.min(0)], [float(v) for v in a.max(0)]
        access.append(x)
        return len(access) - 1
    for name, (p, n, uv, w, c, f) in meshes.items():
        rgb = np.where(c[:, 3:] == CLUMP, np.sqrt(np.maximum(c[:, :3], 0)), c[:, :3])
        col = np.clip(np.c_[rgb, (c[:, 3:] + .5) / 64] * 65535 + .5, 0, 65535).astype('<u2')
        at = {'POSITION': put(p.astype('<f4'), 'VEC3', 5126, ends=True), 'NORMAL': put(n.astype('<f4'), 'VEC3', 5126), 'TEXCOORD_0': put(uv.astype('<f4'), 'VEC2', 5126),
              'TEXCOORD_1': put(w.astype('<f4'), 'VEC2', 5126), 'COLOR_0': put(col, 'VEC4', 5123, True)}
        out.append({'name': name, 'primitives': [{'attributes': at, 'indices': put(f.astype('<u2').reshape(-1), 'SCALAR', 5123, target=34963)}]})
        nodes.append({'name': name, 'mesh': len(out) - 1})
    j = json.dumps({'asset': {'version': '2.0', 'generator': 'trees_town.py'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': out,
                    'accessors': access, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as h:
        h.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blob)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def srgb(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)


def one(job):
    """One piece: its file, its picture for the far card, what the json says of it."""
    k, i, sheet = job
    make, info = all_pieces()[i]
    N = 256
    near = make(0).done()
    c, n, a, where = looks(near, sheet, MEAN, N * 3)
    c, n, a = ((v.reshape(N, 3, N, 3, -1).mean((1, 3))) for v in (c, n, a))
    a = a[..., 0]
    levels = [near, make(1).done(), cards(where, k).done()]
    glb(os.path.join(OUT, i + '.glb'), {i: levels[0], i + '_l1': levels[1], i + '_l2': levels[2]})
    size = near[0].max(0) - near[0].min(0)
    about = {'size': [round(float(v), 2) for v in size], 'array': 'leaf', 'lod': [len(m[5]) for m in levels], **info}
    print('PIECE', i, about['size'], about['lod'], flush=True)
    return np.dstack([srgb(fill(c, a)), a]), unit(fill(n, a)) * .5 + .5, about


# the mean colours of the library's layers used here: bark, leaves, wax
MEAN = {BARK: (.105, .075, .052), LEAVES: (.16, .20, .07), 55: (.80, .74, .62)}


def main():
    args = dict((a[2:].split('=') + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--') and a != '--')
    os.makedirs(OUT, exist_ok=True)
    sheet = leaf_picture()
    names = list(all_pieces())
    jobs = [(k, i, sheet) for k, i in enumerate(names) if 'only' not in args or i in args['only'].split(',')]
    if 'bpy' in sys.modules:  # (Blender's own Python cannot start itself again)
        made = list(map(one, jobs))
    else:
        with multiprocessing.Pool() as pool:
            made = pool.map(one, jobs, 1)
    if 'only' in args:  # to try something: the pictures and the list stay as they are
        return
    N = 256
    colour, faces = np.zeros((4 * N, 4 * N, 4)), np.zeros((4 * N, 4 * N, 3)) + (.5, 1, .5)
    for (k, i, _), (c, n, _) in zip(jobs, made):
        colour[k // 4 * N:k // 4 * N + N, k % 4 * N:k % 4 * N + N] = c
        faces[k // 4 * N:k // 4 * N + N, k % 4 * N:k % 4 * N + N] = n
    png(os.path.join(OUT, 'tr_leaves.png'), sheet)
    png(os.path.join(OUT, 'tr_cards.png'), colour)
    png(os.path.join(OUT, 'tr_cards_nrm.png'), faces)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'trees_town.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(i), json.dumps(m[2])) for (_, i, _), m in zip(jobs, made)) + '\n}\n')


if __name__ == '__main__':
    main()
