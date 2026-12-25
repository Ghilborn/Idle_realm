"""Street trees, hedges and bushes (stages/stage_2.md, S2-14; GUIDE.md 5.3). Stage 4 makes the forest with the same maker.

  python3 -I tools/world3d/pieces/trees_town.py [-- --only=tr_oak_a,tr_hedge]
  (or: blender -b --python tools/world3d/pieces/trees_town.py -- ...)

Needs numpy only. The same seed gives the same files. Writes
  assets/world3d/pieces/tr_leaves.png     leaf clumps, 4 x 4 cells (the lower half: smaller leaves for the bigger cards of the middle level): r, g = how the leaf is tilted, b = how light it is, a = its shape
  assets/world3d/pieces/tr_cards.png      every piece as the game's camera sees it, 4 x 4 cells: colour and shape
  assets/world3d/pieces/tr_cards_nrm.png  the same with the way each point faces (world x, y, z)
  assets/world3d/pieces/<id>.glb          three meshes: <id> (near), <id>_l1 (a quarter of it), <id>_l2 (two crossed cards, 8 triangles)
  data/world3d/pieces/trees_town.json     size, triangles, trunk and crown of each

What a corner of a mesh carries, read by shaders/world3d/leaf.gdshader:
  COLOR.a = layer. 62: a leaf clump (UV in tr_leaves), 63: the far card (UV in tr_cards), else a layer of the shared library (bark 13)
  COLOR.rgb = tint x how open the place is to the sky; for layer 62 its square root is stored (dark greens need the steps)
  COLOR.a layer 61: a tuft. Its four corners lie in one point and the shader spreads them towards the camera (which never turns), so that no
  leaf is ever seen from its edge. UV2 = half its width (units); whole part: its turn (0 to 63), rest: its place in the beat
  For the others UV2 = how far the corner flutters in the wind (units), and its place in the beat (0 to 1); on the card see the shader
Game axes: x along the street, y up, z towards the street.
"""
import json, math, multiprocessing, os, random, struct, sys, zlib
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # (one process a piece is faster)
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.path.join(REPO, 'assets', 'world3d', 'pieces')
BARK, LEAVES, TUFT, CLUMP, CARD = 13, 56, 61, 62, 63
CELLS = ('oak', 'linden', 'birch', 'apple', 'cypress', 'box', 'flower', 'birch_bark', 'oak+', 'linden+', 'birch+', 'apple+', 'cypress+', 'box+', 'flower+', 'oak2')
FINER = 1.6  # so much bigger are the cards of the middle level, and so much smaller the leaves on them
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
HEAP = {'oak': (90, .225, .31, .8), 'linden': (100, .19, .32, .8), 'birch': (0, .115, 0, 0), 'apple': (80, .19, .32, .8), 'box': (130, .125, .37, 1.1), 'cypress': (150, .29, .33, .30)}


def leaf_cell(kind, n):
    q = random.Random('leaf' + kind)
    fine, kind = kind.endswith('+'), kind.strip('+')
    out = np.zeros((n, n, 4))  # tilt x, tilt y, light, shape
    line = (np.arange(n) + .5) / n - .5
    count, size, spread, wild = HEAP[kind]
    if fine:
        count, size, spread = int(count * FINER ** 2), size / FINER, spread + (.10 if kind != 'cypress' else .04)
    hang = []
    if kind == 'birch':  # thin twigs that hang down, small leaves along them on both sides
        size, twigs = size / (1.25 if fine else 1), 22 if fine else 13
        for k in range(twigs):
            x0, y0, long, sway = -.40 + .80 * ((k * 7) % twigs + q.uniform(.1, .9)) / twigs, q.uniform(.12, .47), q.uniform(.25, .92), q.uniform(-.12, .12)
            steps = int(long / size * 2.3)
            for j in range(steps):
                u = (j + .5) / steps
                hang.append((x0 + sway * u * u, y0 - long * u, -math.pi / 2 + (1 if j % 2 else -1) * q.uniform(.55, 1.35) * (1.1 - .5 * u), size * q.uniform(.65, 1.1) * (1.1 - .35 * u), k / (twigs - 1)))
        count = len(hang)
    for i in range(count):
        t = i / (count - 1)  # the last ones lie on top
        ang, r = q.uniform(0, math.tau), spread * math.sqrt(q.random()) * (1.0 - .45 * t)
        fx, fy = math.cos(ang) * r, math.sin(ang) * r
        L = size * q.uniform(.75, 1.15)
        if kind == 'cypress':
            fx *= .9
            fy = q.uniform(-.44, .40 - size)
            way = math.pi / 2 - fx * 1.3 + q.gauss(0, wild)
        else:
            way = ang + q.gauss(0, wild)
        if hang:
            fx, fy, way, L, t = hang[i]
        c, s = math.cos(way), math.sin(way)
        far = math.hypot(fx + c * L, fy + s * L)
        if max(abs(fx + c * L), abs(fy + s * L), abs(fx), abs(fy)) > .485 or (kind not in ('cypress', 'birch') and far > .47):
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


def flower_cell(n, fine=False):
    q = random.Random('flowers')
    out = np.zeros((n, n, 4))
    y, x = np.mgrid[0:n, 0:n]
    x, y = (x + .5) / n - .5, .5 - (y + .5) / n
    spots = [(-.24, .24), (.23, .27), (.02, -.04), (-.29, -.21), (.30, -.18), (.03, -.36)]
    if fine:
        spots = [(-.40 + .20 * (i % 5) + q.uniform(-.05, .05), -.38 + .19 * (i // 5) + q.uniform(-.05, .05)) for i in range(25) if q.random() < .7]
    for fx, fy in spots:  # open wild roses: five petals with a notch, dark between them, a bright middle
        r0 = q.uniform(.105, .150) / (FINER if fine else 1)
        dx, dy = x - fx, y - fy
        r, a = np.hypot(dx, dy) / r0, np.arctan2(dy, dx) * 5 / math.tau + q.uniform(0, 5)
        k = np.abs((a % 1) - .5) * 2  # 0 = middle of a petal, 1 = between two
        edge = (1 - k ** 4 * .42) * (1 - .10 * np.exp(-(k / .16) ** 2))
        on = r < edge
        light = (.50 + .50 * np.clip(r / edge, 0, 1) ** .8) * (1 - .55 * k ** 6) * q.uniform(.85, 1.05)
        light = np.where(r < .24, 1.0, np.where(r < .32, .34, light))
        out[on] = np.stack([dx / r0 * .5, dy / r0 * .5, light, np.ones_like(r)], -1)[on]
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


def spray_cell(kind, n):
    """Leaves in rosettes at the ends of small twigs, each leaf with its own light and a shadow on what lies under it."""
    q = random.Random('spray' + kind)
    fine = kind.endswith('+')
    rosettes, L0, reach = (34, .100, .40) if fine else (19, .138, .37)
    out = np.zeros((n, n, 4))
    line = (np.arange(n) + .5) / n - .5
    spots, arms = [], [(q.uniform(-.3, .3) + i * math.tau / 5, q.uniform(.75, 1.12)) for i in range(5)]  # five twigs of different length: no round blob
    while len(spots) < rosettes:
        a = q.uniform(0, math.tau)
        to, long = min(arms, key=lambda m: abs((a - m[0] + math.pi) % math.tau - math.pi))
        r = reach * math.sqrt(q.random()) * long * (.52 + .48 * math.exp(-((((a - to + math.pi) % math.tau - math.pi) / .33) ** 2)))
        p = (math.cos(a) * r, math.sin(a) * r)
        if all(math.hypot(p[0] - k[0], p[1] - k[1]) > reach * (.17 if fine else .23) for k in spots):
            spots.append(p)
    spots.sort(key=lambda k: -math.hypot(*k) + q.uniform(-.16, .16))  # the middle lies on top
    jobs = []
    for i, (x, y) in enumerate(spots):
        for j in range(q.choice((5, 6, 6, 7))):
            jobs.append((x, y, i / (rosettes - 1), j, q.uniform(0, math.tau)))
    turn = {}
    for x0, y0, t, j, a0 in jobs:
        a = turn.setdefault((x0, y0), a0) + j * 2.4 + q.gauss(0, .25)
        L = L0 * q.uniform(.78, 1.12)
        c, s = math.cos(a), math.sin(a)
        fx, fy = x0 + c * L * .10, y0 + s * L * .10
        if max(abs(fx + c * L), abs(fy + s * L)) > .49:
            continue
        m = L * 1.25
        i0, i1, j0, j1 = (int(np.clip((k + .5) * n, 0, n)) for k in (fx - m, fx + m, -fy - m, -fy + m))
        x, y = np.meshgrid(line[i0:i1], -line[j0:j1])
        part = out[j0:j1, i0:i1]
        u, v = ((x - fx) * c + (y - fy) * s) / L, (-(x - fx) * s + (y - fy) * c) / L
        v = v - q.uniform(-.18, .18) * u * u
        w = .27 * np.sin(np.pi * np.clip(u, 0, 1) ** 1.35) ** .75 * (1 + .36 * np.cos(np.clip(u, 0, 1) * 25.0))
        on = (u > 0) & (u < 1) & (np.abs(v) < w)
        near = (u > -.06) & (u < 1.08) & (np.abs(v) < w + .085)
        part[near, 2] *= .52  # its shadow
        tilt = (q.gauss(0, .42) + c * .22, q.gauss(0, .42) + s * .22)
        side = np.sign(v) * .26
        light = (.38 + .62 * t) * q.uniform(.62, 1.18)
        rib = np.exp(-(v / .026) ** 2) * .22 + np.exp(-(((u - np.abs(v) * 1.1) * 5.5) % 1 - .5) ** 2 / .012) * .07
        shade = np.clip(light * (.70 + .30 * u + rib), 0, 1)
        part[on, 0], part[on, 1], part[on, 2], part[on, 3] = (tilt[0] - s * side)[on], (tilt[1] + c * side)[on], shade[on], 1
    return out


def leaf_cells(k):
    """One cell of tr_leaves, 256 x 256: drawn four times as large, then made small."""
    big = 1024
    c = birch_cell(256).repeat(4, 0).repeat(4, 1) if k == 'birch_bark' else flower_cell(big, '+' in k) if 'flower' in k else spray_cell(k, big) if 'oak' in k else leaf_cell(k, big)
    c[..., 0:2] = c[..., 0:2] * .5 + .5
    c[..., :3] *= c[..., 3:]
    c = half(half(c))
    return np.dstack([fill(c[..., :3], c[..., 3]), c[..., 3]])


def leaf_picture(each=map):
    sheet = np.zeros((1024, 1024, 4))
    for i, c in enumerate(each(leaf_cells, CELLS)):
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
    return np.stack([(i % 4 + uv[..., 0]) / 4, (i // 4 + 1 - uv[..., 1]) / 4], -1)


def quads(s, at, out, middle, size, n, cell, tint, open_, q, spread=.42, upright=False, loose=.75, lift=.35, flutter=.10, soft=.45, ball=None, form=(1, 1), bend=.30):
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
        p = c + (corner[:, :1] * a * form[0] + corner[:, 1:] * b * form[1]) * h - face * np.array([bend, 0, bend, 0])[:, None] * h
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


def tuft(s, c, size, normal, colour, cell, q, turn=None):
    """One picture of leaves that always looks at the camera. turn: 0 to 63, how it lies; None = anyhow."""
    corner = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float) * .98 + .01
    w = ((q.randrange(64) if turn is None else turn % 64) + q.uniform(.02, .98))
    s.add(np.tile(np.asarray(c, float), (4, 1)), np.tile(normal, (4, 1)), place(cell, corner), np.tile((size / 2, w), (4, 1)), np.tile(np.r_[colour, TUFT], (4, 1)), [(0, 1, 2), (0, 2, 3)])


def spread(m):
    """What the shader does with the tufts of a mesh (a piece that is not turned)."""
    p, n, uv, w, c, f = m
    p, n, on = p.copy(), n.copy(), c[:, 3] == TUFT
    if on.any():
        a = np.floor(w[on, 1]) / 64 * math.tau
        at = np.stack([uv[on, 0] * 4 % 1, 1 - uv[on, 1] * 4 % 1], -1) * 2 - 1
        ax, ay = np.cos(a)[:, None] * RIGHT + np.sin(a)[:, None] * UP, -np.sin(a)[:, None] * RIGHT + np.cos(a)[:, None] * UP
        off = at[:, :1] * ax + at[:, 1:] * ay
        p[on] += off * w[on, :1]
        n[on] = unit(n[on] + off * .5)
    return [p, n, uv, w, c, f]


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
    'oak': dict(cell='oak', tint=(.165, .235, .052), bark=(.80, .70, .60), leaf=.84, clump=6, uneven=.28, thick=.75, bend=.045, root=.9,
                rings=((7, .22, .76, .32), (6, .50, .56, .33), (4, .72, .30, .31), (1, .84, .05, .27))),
    'linden': dict(cell='linden', tint=(.170, .300, .062), bark=(.72, .66, .60), leaf=.76, clump=6, uneven=.08, thick=.85, bend=.015, root=.6,
                   rings=((7, .20, .60, .40), (7, .42, .60, .40), (5, .63, .36, .38), (1, .76, .0, .42))),
    'birch': dict(cell='birch', tint=(.225, .290, .060), bark=None, leaf=.62, clump=4, uneven=.2, thick=.50, bend=.03, root=.25, hang=True,
                  rings=((4, .18, .60, .30), (4, .38, .60, .32), (4, .58, .46, .30), (3, .77, .28, .26), (1, .93, .04, .20))),
    'apple': dict(cell='apple', tint=(.150, .228, .076), bark=(.70, .62, .55), leaf=.55, clump=6, uneven=.14, thick=.95, bend=.06, root=.5,
                  rings=((5, .30, .66, .40), (4, .62, .38, .40), (1, .80, .02, .34))),
}
TREES = {
    'tr_linden_a': ('linden', 21, dict(h=7.0, bare=1.7, wide=2.45, trunk=.27)),
    'tr_linden_b': ('linden', 22, dict(h=5.0, bare=1.5, wide=1.70, trunk=.17)),
    'tr_birch_a': ('birch', 31, dict(h=8.0, bare=2.7, wide=1.45, trunk=.15)),
    'tr_birch_b': ('birch', 32, dict(h=5.9, bare=2.1, wide=1.10, trunk=.105)),
    'tr_apple_a': ('apple', 41, dict(h=3.9, bare=1.05, wide=1.75, trunk=.17)),
    'tr_apple_b': ('apple', 42, dict(h=3.0, bare=.85, wide=1.25, trunk=.12)),
}
# in: how far a tuft is drawn back into its bough, so that the bigger cards of the middle level end at the same outline
LEVELS = (dict(tris=3500, sides=9, grow=1.0, back=.10, fine='', bend=.30, loose=.75, twigs=True), dict(tris=900, sides=5, grow=FINER, back=.22, fine='+', bend=.05, loose=.40, twigs=False))


def balls_of(sp, d, q):
    out, tall = [], d['h'] - d['bare']
    for count, up, far, big in sp['rings']:
        turn = q.uniform(0, math.tau)
        for i in range(count):
            a = turn + (i + q.uniform(-.22, .22)) * math.tau / count
            r = big * d['wide'] * (1 + q.uniform(-1, 1) * sp['uneven'])
            c = np.array([math.cos(a) * far * d['wide'], d['bare'] + tall * (up + q.uniform(-.05, .05)), math.sin(a) * far * d['wide']])
            c[1] = min(c[1], d['h'] - r * .92)
            out.append((c, r))
    return out


def fruit(s, p, r, tint, o):
    """A ball of 20 triangles."""
    g = (1 + 5 ** .5) / 2
    a = unit(np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float))
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    tone = (.62 + .38 * a[:, 1:2]) * (.75 + .25 * a[:, :1])
    s.add(p + a * r, a, a[:, :2] * .1, (.03, .5), np.c_[np.asarray(tint)[None] * o * tone, np.full(12, 55)], f)


def tree(kind, seed, d, level):
    sp, lv, s = SPECIES[kind], LEVELS[level], Shape()
    q = random.Random(seed)
    balls = balls_of(sp, d, q)
    open_ = openness(balls, sp['thick'] / d['wide'] * 2.2)
    under = d['bare'] + .25
    dark = lambda p: np.minimum(open_(p), .95) * .9 * (.20 + .80 * np.clip((under * .78 - np.atleast_2d(p)[:, 1]) / (under * .66), 0, 1) ** 1.3)
    deep = lambda p: np.minimum(open_(p), .95) * .45
    bark = dict(tint=sp['bark'] or (.80, .77, .70), layer=BARK if sp['bark'] else CLUMP, cell=None if sp['bark'] else 'birch_bark')
    limb = dict(tint=sp['bark'] or (.62, .54, .46), layer=BARK)
    lean = np.array([q.gauss(0, sp['bend']), 0, q.gauss(0, sp['bend'])]) * d['h'] * .5
    top = np.array([0, d['bare'] + (d['h'] - d['bare']) * (.62 if kind != 'birch' else .50), 0]) + lean * .5
    q2 = random.Random(seed + 500)
    n = 12 if level == 0 else 6
    t = np.linspace(0, 1, n + 1)[:, None]
    trunk = np.array([0, -.15, 0]) * (1 - t) + top * t + np.sin(t * math.pi) * lean + np.sin(t * 7 + seed) * np.array([.05, 0, .04]) * d['trunk'] * 4 * t
    tube(s, trunk, d['trunk'], d['trunk'] * .28, lv['sides'], dark, power=.8, root=sp['root'], **bark)
    on_trunk = lambda y: trunk[np.abs(trunk[:, 1] - y).argmin()]
    limbs = []
    for c, r in balls:  # a limb to the middle of every ball
        y0 = max(d['bare'] * .82, c[1] - np.hypot(c[0], c[2]) * (.75 if kind != 'birch' else 1.1) - .3)
        a = on_trunk(min(y0, top[1] - .1))
        thick = d['trunk'] * (.44 if kind != 'birch' else .30) * (r / d['wide'] / .43) ** .5
        line = curve(a, c - unit(c - a) * r * .35, .16, .06, q2, 3 if level == 0 else 2)
        limbs.append((line, thick))
        tube(s, line, thick, thick * .42, 5 if level == 0 else 3, deep, **limb)
    room = lv['tris'] - sum(len(f) for f in s.f)
    apples = kind == 'apple'
    if apples:
        room -= 8 * (20 * 20 // 8 if level == 0 else 15)
    if lv['twigs']:
        room -= int(lv['tris'] * .11)
    clump = sp['clump'] if level == 0 else 3
    many = int(room * .985 / 2 / clump)
    pts = crown_points(balls, many, random.Random(seed + 900), under=-.30 if kind != 'birch' else -.6)
    if lv['twigs']:  # branches to the tufts, thinner twigs from them
        left = int(lv['tris'] * .11)
        q3 = random.Random(seed + 700)
        for (c, r), (line, thick) in zip(balls, limbs):
            own = [p for p in pts if nearest_ball(p, balls)[0] is c]
            q3.shuffle(own)
            for i, p in enumerate(own[:4]):
                sides, seg = (4, 3) if i < 1 else (3, 2)
                if left < sides * seg * 2:
                    break
                left -= sides * seg * 2
                w = thick * (.40 if i < 3 else .22)
                tube(s, curve(line[-1 if i % 2 else -2], p, .10, .10, q3, seg), w, w * .35, sides, deep, **limb)
    q4 = random.Random(seed + 300)
    size = sp['leaf'] * (d['wide'] / {'oak': 3.0, 'linden': 2.45, 'birch': 1.45, 'apple': 1.75}[kind]) ** .5 * lv['grow']
    for p in pts:
        c, r = nearest_ball(p, balls)
        out = unit(p - c)
        middle = np.array([c[0] * .4, c[1] - r * .5, c[2] * .4])
        quads(s, p - out * size * lv['back'], out, middle, size, clump, sp['cell'] + lv['fine'], sp['tint'], open_, q4, flutter=.05 * lv['grow'], ball=(c, r), bend=lv['bend'],
              **(dict(upright=True, form=(.85, 1.55 if level == 0 else 1.12), loose=.55, spread=.55) if 'hang' in sp else dict(loose=lv['loose'])))
    if apples:
        q5 = random.Random(seed + 40)
        for p in far_apart([p for p in crown_points(balls, 160, q5, under=-.5) if d['bare'] + .35 < p[1] < d['h'] * .86], 20 if level == 0 else 6, q5):
            c, r = nearest_ball(p, balls)
            fruit(s, p + unit(p - c) * size * .24, (.080 if level == 0 else .10) * q5.uniform(.85, 1.1), (.85, .075, .035) if q5.random() < .8 else (.85, .38, .06), .55 + .45 * open_(p)[0])
    return s


def bough(a, b, q, n, rise=.12, crook=.10):
    """A limb from a to b that goes in elbows, not in a bow."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L, go = np.linalg.norm(b - a), unit(b - a)
    side = unit(np.cross(go, [.1, 1, .2]))
    up = np.cross(side, go)
    t = np.linspace(0, 1, n + 1)
    p = a + (b - a) * t[:, None] + np.array([0, 1, 0]) * (np.sin(t * math.pi) * rise * L)[:, None]
    sign = q.choice((-1, 1))
    for i in range(1, n):
        p[i] += (side * sign * q.uniform(.5, 1.2) + up * q.uniform(-.8, .8)) * crook * L * (1 if i < n else 0)
        sign = -sign
    return p


OAK_DARK, OAK_LIGHT = np.array([.068, .142, .046]), np.array([.228, .352, .080])


def oak(seed, d, level):
    """Trunk with roots, five or six crooked limbs, a branch to each cloud of leaves; between the clouds one sees into the tree."""
    s, q, near = Shape(), random.Random(seed), level == 0
    h, wide, r0 = d['h'], d['wide'], d['trunk']
    k = wide / 3.1
    clouds = []  # middle, radius
    turn = q.uniform(0, math.tau)
    for count, slots, up, far, big in d['clouds']:
        turn += 1.1
        gaps = q.sample(range(slots), slots - count)
        for i in range(slots):
            if i in gaps:
                continue
            a = turn + (i + q.uniform(-.24, .24)) * math.tau / slots
            off = (a - math.pi / 4 + math.pi) % math.tau - math.pi  # the camera looks from there: the low clouds leave the trunk in sight
            if up < .5 and abs(off) < .66:
                a += math.copysign(.66, off) - off
            R = far * wide * q.uniform(.86, 1.10)
            clouds.append((np.array([math.cos(a) * R, h * (up + q.uniform(-.035, .035)), math.sin(a) * R]), big * k * q.uniform(.68, 1.28)))
    flat = .66
    balls = [(c + np.array([0, .05, 0]), r * .80) for c, r in clouds]
    open_ = openness(balls, .85 / k)
    # wood
    q1 = random.Random(seed + 1)
    fork = h * .33
    wood = dict(tint=(.78, .82, .80))
    bright = lambda lo: (lambda p: lo + (1 - lo) * np.clip(1.15 - np.atleast_2d(p)[:, 1] / (fork * 1.25), 0, 1))
    lean = np.array([q1.gauss(0, .10), 0, q1.gauss(0, .10)]) * h * .5
    top = np.array([0, h * .66, 0]) + lean * .6
    n = 9 if near else 4
    t = np.linspace(0, 1, n + 1)[:, None]
    stem = np.array([0, -.12, 0]) * (1 - t) + top * t + lean * np.sin(t * 2.6) * .35 + np.concatenate([np.sin(t * 9 + seed), t * 0, np.cos(t * 8 + seed)], 1) * r0 * .55 * t
    long = np.linspace(0, 1, n + 1)
    tube(s, stem, r0 * 1.02, r0 * .20, 10 if near else 6, bright(.46), power=.9, root=.75, **wood)
    for i in range(6 if near else 4):
        a = i * math.tau / (6 if near else 4) + q1.uniform(-.3, .3)
        w, reach = np.array([math.cos(a), 0, math.sin(a)]), r0 * q1.uniform(2.5, 3.6)
        bow = np.array([-w[2], 0, w[0]]) * q1.uniform(-.5, .5) * r0
        line = [w * r0 * .50 + [0, r0 * 1.45, 0], w * r0 * 1.30 + [0, r0 * .62, 0], w * reach * .68 + bow + [0, r0 * .14, 0], w * reach + bow * 1.6 + [0, -r0 * .40, 0]]
        tube(s, line, r0 * .54, r0 * .22, 5 if near else 3, .92, **wood)
    outer = [c for c in clouds if np.hypot(c[0][0], c[0][2]) > wide * .45]
    inner = [c for c in clouds if np.hypot(c[0][0], c[0][2]) <= wide * .45]
    ways = 6 if near or True else 5
    groups = [[] for _ in range(ways)]
    first = q1.uniform(0, math.tau)
    for c in outer:
        a = (math.atan2(c[0][2], c[0][0]) - first) % math.tau
        groups[int(a / math.tau * ways) % ways].append(c)
    limbs = []
    for i, g in enumerate(groups):
        if not g:
            continue
        end = sum(c for c, _ in g) / len(g) * np.array([.80, .93, .80])
        y = h * (.23 + .15 * ((i * 5) % ways) / (ways - 1))
        a = stem[np.abs(stem[:, 1] - y).argmin()] * .6 + np.array([0, y * .4, 0])
        line = bough(a, end, q1, 8 if near else 3, .10, .055)
        limbs.append((line, g))
        thick = r0 * q1.uniform(.46, .60)
        tube(s, line, thick, thick * .36, 7 if near else 4, bright(.52), **wood)
    limbs.append((stem[len(stem) // 2:], inner))
    for line, g in limbs:
        for c, r in g:
            a = line[max(1, len(line) // 3):][np.linalg.norm(line[max(1, len(line) // 3):] - c, axis=1).argmin()]
            if near:
                b = bough(a, c - np.array([0, r * .22, 0]), q1, 4, .08, .045)
                tube(s, b, r0 * .29, r0 * .09, 4, .34, **wood)
                for j in range(3):  # twigs into the cloud
                    e = c - [0, r * .2, 0] + unit([q1.gauss(0, 1), q1.uniform(-.2, .3), q1.gauss(0, 1)]) * r * .60 * np.array([1, flat, 1])
                    tube(s, [b[2], (b[2] + e) / 2 + [0, .05, 0], e], r0 * .085, r0 * .03, 3, .30, **wood)
            else:
                tube(s, [a, c], r0 * .27, r0 * .10, 3, .34, **wood)
    # leaves: clouds of puffs of tufts
    q2 = random.Random(seed + 2)
    room = (5980 if near else 1490) - sum(len(f) for f in s.f)
    weight = sum(r ** 2 for _, r in clouds)
    each = 7 if near else 4
    C = np.array([c for c, _ in clouds])
    mid, ext = (C.max(0) + C.min(0)) / 2, (C.max(0) - C.min(0)) / 2 + .7 * k
    size = d['leaf'] * (.84 if near else 1.13)
    left = room // 2
    for ci, (c, r) in enumerate(clouds):
        many = min(left, int(room / 2 * r ** 2 / weight))
        left -= many
        puffs = max(3, round(many / each))
        dirs = []
        for i in range(puffs):  # evenly over the cloud, few underneath
            y = 1 - 1.42 * (i + .5) / puffs
            a = i * 2.39996 + ci
            dirs.append(np.array([math.cos(a) * math.sqrt(max(0, 1 - y * y)), y, math.sin(a) * math.sqrt(max(0, 1 - y * y))]))
        hue = (ci * .618 % 1 - .5) * .10
        along = unit(c * [1, 0, 1] + [.01, 0, 0])  # a cloud is longer the way its branch grows
        for i, w in enumerate(dirs):
            stray = near and q2.random() < .22  # some twigs reach further than the rest: no smooth balls
            pr = r * (q2.uniform(.18, .26) if stray else q2.uniform(.28, .46)) * (1 if near else .85)
            pc = c + (w + along * (w @ along) * .48) * np.array([1, flat, 1]) * r * (q2.uniform(1.0, 1.22) if stray else q2.uniform(.55, .90)) * (1 if near else .94)
            for j in range(many // puffs + (1 if i < many % puffs else 0)):
                v = unit([q2.gauss(0, 1), q2.gauss(.25, .9), q2.gauss(0, 1)])
                p = pc + v * pr * q2.uniform(.5, 1.0)
                o = float(open_(p + v * .05)[0])
                cloud = np.clip((((p - c) / np.array([1, flat, 1]) / r) @ LIGHTER + .55) / 1.5, 0, 1)
                puff = np.clip((v @ LIGHTER + .8) / 1.7, 0, 1)
                whole = np.clip(((p - mid) / ext) @ LIGHTER * .5 + .5, 0, 1)  # a puff is as bright as its place in the crown says, then as its cloud says
                light = np.clip((.30 * (o * 1.15 - .16) + .70 * whole ** 1.15) * (.13 + 1.08 * cloud ** 1.15) * (.66 + .40 * puff) * q2.uniform(.94, 1.06) * 1.12, .03, 1)
                colour = (OAK_DARK + (OAK_LIGHT - OAK_DARK) * light ** .85) * (.62 + .50 * light)
                colour = colour * np.array([1 + hue, 1, 1 - hue])
                normal = unit(v * .32 + w * .42 + unit((p - np.array([0, h * .5, 0])) * [1, 1.2, 1]) * .72 + [0, .12, 0])
                tuft(s, p, size * (q2.uniform(.75, .95) if stray else q2.uniform(.88, 1.25)), normal, colour, ('oak+' if not near else 'oak' if q2.random() < .5 else 'oak2'), q2)
    return s


def cypress(seed, h, wide, trunk, level, belly=.30, sharp=1.9, lumps=.13, tint=(.105, .172, .062)):
    """belly: at which height it is widest; sharp: how the top draws in; lumps: how uneven its outline is."""
    s, q, lv = Shape(), random.Random(seed), LEVELS[level]
    form = lambda t: wide * (np.clip(t * 6 + .35, 0, 1) ** .8) * np.clip(1 - np.clip((t - belly) / (1.02 - belly), 0, 1) ** sharp, .03, 1)
    low = .28
    balls = [(np.array([0, low + (h - low) * t, 0]), float(form(t)) * .92 + .02) for t in np.linspace(.03, .95, 15)]
    open_ = openness(balls, .9 / wide)
    tube(s, [(0, -.12, 0), (0, .4, 0), (.02, h * .5, 0), (0, h * .93, .02)], trunk, .02, 7 if level == 0 else 4, lambda p: open_(p) * .8, (.70, .60, .52), root=.6)
    n = 4 if level == 0 else 3
    many = int((lv['tris'] * (.80 if level == 0 else .92) - sum(len(f) for f in s.f)) / 2 / n)
    pts = []
    for i in range(6000):
        t, a = q.uniform(0, 1) ** .85, q.uniform(0, math.tau)
        lump = 1 + lumps * math.sin(a * 3 + t * 9 + seed) + lumps * .6 * math.sin(a * 5 - t * 23)
        r = float(form(t)) * lump
        pts.append((math.cos(a) * r, low + (h - low) * t, math.sin(a) * r))
    pts = far_apart(pts[:2600], many, q)
    size = .52 * (wide / .62) ** .5 * lv['grow']
    for p in pts:
        out = unit([p[0], .12, p[2]])
        t = (p[1] - low) / (h - low)
        k = size * (1 - .45 * t)
        thin = 1 - .62 * max(0, t - .55) / .45  # the top ends in a point
        k *= 1 - .25 * max(0, t - .7) / .3
        quads(s, p - out * k * (.22 if level == 0 else .34) - np.array([0, k * .12 + max(0, p[1] + k * .4 - h), 0]), out, np.array([0, p[1] - wide * .8, 0]), k, n, 'cypress' + lv['fine'], tint, open_, q,
              spread=.22 * thin, upright=True, loose=.38, lift=0, flutter=.02, soft=.55, form=(thin, 1.05), bend=lv['bend'])
    quads(s, np.array([0, h - .06, 0]), np.array([0, .2, .98]), np.array([0, h - 1, 0]), .34 * lv['grow'], 3, 'cypress' + lv['fine'], tint, open_, q, spread=.05, upright=True, lift=0, flutter=.02, form=(.32, 1.3), loose=1.0)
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
    many = (75 if level == 0 else 24) * (1.15 if form == 'corner' else 1)
    chosen = far_apart(pts[:, :3], int(many), q)
    size = .36 if level == 0 else .36 * FINER
    for p in chosen:
        k = pts[np.linalg.norm(pts[:, :3] - p, axis=1).argmin()]
        out = unit(k[3:])
        quads(s, p - out * (.07 if level == 0 else .15), out, p - out * .9, size, 4, 'box' + LEVELS[level]['fine'], (.110, .175, .046), open_, q, spread=.40, loose=.42, lift=.05, flutter=.018, soft=.6)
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
    room = (1100 if level == 0 else 270) - sum(len(f) for f in s.f) - (120 if kind == 'rose' and level == 0 else 40 if kind == 'rose' else 0)
    size *= lv['grow']
    for p in crown_points(balls, int(room / 2 / n), q, under=-.5):
        c, r = nearest_ball(p, balls)
        quads(s, p - unit(p - c) * size * (.16 if level == 0 else .36), unit(p - c), np.array([0, .1, 0]), size, n, cell + lv['fine'], tint, open_, q, flutter=.03, ball=(c, r))
    if kind == 'rose':
        for p in crown_points(balls, 60 if level == 0 else 20, q, under=.0):
            c, r = nearest_ball(p, balls)
            quads(s, p + unit(p - c) * .06, unit(p - c), np.array([0, .1, 0]), .42 if level == 0 else .54, 1, 'flower' + lv['fine'], (.72, .17, .24), lambda k: .6 + .4 * open_(k), q, spread=.05, loose=.15, flutter=.03)
    return s


OAKS = {  # clouds: rings of (how many, on how many places, height share, distance share, radius)
    'tr_oak_a': (11, dict(h=7.4, bare=2.2, wide=3.1, trunk=.36, leaf=.92, clouds=((7, 9, .475, .86, .66), (8, 9, .60, .68, .80), (6, 7, .75, .44, .80), (3, 3, .87, .17, .70)))),
    'tr_oak_b': (15, dict(h=5.3, bare=1.7, wide=2.05, trunk=.22, leaf=.80, clouds=((5, 7, .46, .84, .80), (6, 7, .62, .64, .86), (4, 4, .77, .38, .84), (1, 1, .89, .06, .84)))),
}


def all_pieces():
    out = {}
    for i, (seed, d) in OAKS.items():
        out[i] = (lambda lv, s=seed, e=d: oak(s, e, lv), dict(kind='oak', trunk=d['trunk'], crown=[d['bare'], d['wide']]))
    for i, (kind, seed, d) in TREES.items():
        out[i] = (lambda lv, k=kind, s=seed, e=d: tree(k, s, e, lv), dict(kind=kind, trunk=d['trunk'], crown=[d['bare'], d['wide']]))
    out['tr_cypress_a'] = (lambda lv: cypress(51, 6.8, .66, .10, lv, .26, 1.45), dict(kind='cypress', trunk=.10, crown=[.3, .66]))
    out['tr_cypress_b'] = (lambda lv: cypress(57, 4.3, .74, .09, lv, .16, 1.15, .20, (.128, .185, .060)), dict(kind='cypress', trunk=.09, crown=[.3, .74]))
    for j, f in enumerate(('straight', 'corner', 'end')):
        out['tr_hedge' + ('' if f == 'straight' else '_' + f)] = (lambda lv, f=f, j=j: hedge(f, 61 + j, lv), dict(kind='hedge'))
    out['tr_bush_hazel'] = (lambda lv: bush('hazel', 71, lv), dict(kind='bush'))
    out['tr_bush_rose'] = (lambda lv: bush('rose', 74, lv), dict(kind='bush'))
    return out


# ------------------------------------------------------------------------------------------------------- the far card's picture

def looks(m, sheet, bark, n):
    """The piece as the game's camera sees it, without light: colour (linear), the way it faces, shape; and what part of the world the picture shows."""
    p, nr, uv, _, c, f = spread(m)
    X, Y, Z = p @ RIGHT, p @ UP, p @ CAM
    x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max()
    low = y0
    wide = max(x1 - x0, y1 - y0) * 1.03
    x0, y0 = (x0 + x1 - wide) / 2, low - wide * .015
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
        if layer in (CLUMP, TUFT):
            s = sheet[np.clip((u[..., 1] * sh).astype(int), 0, sh - 1), np.clip((u[..., 0] * sw).astype(int), 0, sw - 1)]
            on &= s[..., 3] > .45
            tint = tint * s[..., 2:3]
            nn = nn + ((s[..., :1] * 2 - 1) * RIGHT + (s[..., 1:2] * 2 - 1) * UP) * .5
        else:
            tint = tint * np.array(bark[int(layer)])
            tint = tint * (.92 + .42 * np.sin(u[..., :1] * 34 + 2.2 * np.sin(u[..., 1:2] * 7)))  # the streaks of the bark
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
        rgb = np.where((c[:, 3:] == CLUMP) | (c[:, 3:] == TUFT), np.sqrt(np.maximum(c[:, :3], 0)), c[:, :3])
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
    names = [i for i in all_pieces() if 'only' not in args or i in args['only'].split(',')]
    places = list(all_pieces())
    work = lambda each: (s := leaf_picture(each), j := [(places.index(i), i, s) for i in names], list(each(one, j)))
    if 'bpy' in sys.modules:  # (Blender's own Python cannot start itself again)
        sheet, jobs, made = work(map)
    else:
        with multiprocessing.Pool() as pool:
            sheet, jobs, made = work(lambda f, x: pool.map(f, x, 1))
    png(os.path.join(OUT, 'tr_leaves.png'), sheet)
    if 'only' in args:  # to try something: the far cards and the list stay as they are
        return
    N = 256
    colour, faces = np.zeros((4 * N, 4 * N, 4)), np.zeros((4 * N, 4 * N, 3)) + (.5, 1, .5)
    for (k, i, _), (c, n, _) in zip(jobs, made):
        colour[k // 4 * N:k // 4 * N + N, k % 4 * N:k % 4 * N + N] = c
        faces[k // 4 * N:k // 4 * N + N, k % 4 * N:k % 4 * N + N] = n
    png(os.path.join(OUT, 'tr_cards.png'), colour)
    png(os.path.join(OUT, 'tr_cards_nrm.png'), faces)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'trees_town.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(i), json.dumps(m[2])) for (_, i, _), m in zip(jobs, made)) + '\n}\n')


if __name__ == '__main__':
    main()
