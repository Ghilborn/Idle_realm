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
  COLOR.a layer 60: a twig of modelled leaves (UV in tr_sprigs, made by leaves_town.py: run that first). Also four corners in one point; the shader
  lays it by its normal and its turn. COLOR.rgb = light in the crown, hue, brightness. Layer 55: a ribbon round a twig that hangs (tr_strands, 16 columns): two corners in each of its
  points, NORMAL = the way it runs, UV2 = half its width, how far down (0 to 63) + its place in the beat. Layers 59, 58, 57, 53: bark of oak, pine, birch and willow (tr_bark)
  For the others UV2 = how far the corner flutters in the wind (units), and its place in the beat (0 to 1); on the card see the shader
Game axes: x along the street, y up, z towards the street.
"""
import functools
import json, math, multiprocessing, os, random, struct, sys, zlib
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # (one process a piece is faster)
import numpy as np
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.path.join(REPO, 'assets', 'world3d', 'pieces')
BARK, OAK_BARK, PINE_BARK, BIRCH_BARK, LEAVES, STRAND, WILLOW_BARK, SPRIG, TUFT, CLUMP, CARD = 13, 59, 58, 57, 56, 55, 53, 60, 61, 62, 63
CELLS = ('oak', 'linden', 'birch', 'apple', 'cypress', 'box', 'flower', 'birch_bark', 'oak+', 'linden+', 'birch+', 'apple+', 'cypress+', 'box+', 'flower+', 'oak2')
FINER = 1.6  # so much bigger are the cards of the middle level, and so much smaller the leaves on them
CAM = np.array([.6123724, .5, .6123724])  # from the ground to the camera (Iso3D.TILT)
RIGHT = np.array([.7071068, 0, -.7071068])
UP = np.cross(CAM, RIGHT)


LIGHTER = np.array([-.45, .78, .43])  # where most light comes from through the day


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


SPRIG_WIDE = .66  # how wide the picture of a twig is; its leaves are then .27 long: 26 pixels on a phone 1080 wide at the game's own zoom


def lies(normal):
    """How the shader lays a twig: turned towards the camera so far that it is never seen from its edge. Its face, right and up."""
    n = np.asarray(normal, float)
    d = n @ CAM
    n = unit(n - 2 * min(d, 0) * CAM + CAM * .62)
    right = unit(np.cross([0, 1, 0], n))
    return n, right, np.cross(n, right)


def sprig(s, c, size, normal, grow, tint, cell, q):
    """A picture of a twig that lies in the tree as it grows: it faces `normal`, its tip points along `grow`."""
    n, right, up = lies(normal)
    if cell in (11, 12):  # grass stands upright and faces the camera, however the tree is turned
        right, up = RIGHT, UP
    elif cell == 13:  # flat on the ground
        right, up = np.array([1., 0, 0]), np.array([0, 0, -1.])
    turn = math.atan2(-(grow @ right), grow @ up) / math.tau % 1
    corner = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float) * .98 + .01
    uv = np.stack([(cell % 4 + corner[:, 0]) / 4, (cell // 4 + 1 - corner[:, 1]) / 4], -1)
    s.add(np.tile(np.asarray(c, float), (4, 1)), np.tile(unit(normal), (4, 1)), uv, np.tile((size / 2, int(turn * 64) % 64 + q.uniform(.02, .98)), (4, 1)), np.tile(np.r_[tint, SPRIG], (4, 1)), [(0, 1, 2), (0, 2, 3)])


def spread(m, view=None):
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
    hang = np.flatnonzero(c[:, 3] == STRAND)
    if len(hang):
        side = unit(np.cross(n[hang], view if view is not None else CAM))
        p[hang] += side * (np.where(uv[hang, 0] * 16 % 1 < .5, -1, 1) * w[hang, 0])[:, None]
        n[hang] = unit(p[hang] * [1, 0, 1] + [0, .6, 0])
    for i in np.flatnonzero(c[:, 3] == SPRIG)[::4]:
        k = np.s_[i:i + 4]
        nn, right, up = lies(n[i])
        cell = int(uv[i, 0] * 4) + 4 * int(uv[i + 2, 1] * 4)
        if cell in (11, 12):
            nn, right, up = CAM, RIGHT, UP
        elif cell == 13:
            nn, right, up = np.array([0, 1., 0]), np.array([1., 0, 0]), np.array([0, 0, -1.])
        a = math.floor(w[i, 1]) / 64 * math.tau
        at = np.stack([uv[k, 0] * 4 % 1, 1 - uv[k, 1] * 4 % 1], -1) * 2 - 1
        ax, ay = math.cos(a) * right + math.sin(a) * up, -math.sin(a) * right + math.cos(a) * up
        p[k] += (at[:, :1] * ax + at[:, 1:] * ay - nn * (.22 if cell < 11 else 0) * np.maximum(at[:, 1:], 0)) * w[i, 0]
        n[k] = unit(nn + n[i] * .6)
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
    'birch': dict(cell='birch', tint=(.225, .290, .060), bark=None, leaf=.62, clump=4, uneven=.2, thick=.50, bend=.03, root=.25, hang=True,
                  rings=((4, .18, .60, .30), (4, .38, .60, .32), (4, .58, .46, .30), (3, .77, .28, .26), (1, .93, .04, .20))),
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
    return s


def trunk(s, stem, r0, near, q, open_, arms, tint=(.95, .95, .95), end=.46, power=1.0, reach_=1.0, tall_=1.0, layer=OAK_BARK, hollow=None):
    """The stem and its roots as one skin: ridges run down it, swing out over the ground and dive into it. hollow: (way, height, half width, half height), a rotted hole."""
    sides = (30 if near else 15) * (2 if hollow else 1)
    many = 6 if near else 5
    if not near:  # (its few corners can't follow long roots: they would stand off the ground)
        reach_, tall_ = reach_ * .66, tall_ * .8
    roots = [((i + q.uniform(-.28, .28)) * math.tau / many, q.uniform(2.2, 4.4) * reach_, q.uniform(.24, .40), q.uniform(1.2, 2.9) * tall_, q.uniform(-.35, .35)) for i in range(many)]  # way, reach, width, height on the stem, bend
    low = np.array([-.42, -.10, .05, .20, .45, .85, 1.4, 2.2, 3.2] if near else [-.42, .05, .35, .9, 1.9]) * r0
    top = stem[-1, 1]
    if hollow and near:  # (more rows: the hole has an edge)
        low = np.r_[low[:4], np.arange(.45, 3.3, .14)] * 1.0 * np.r_[np.ones(4), np.full(len(np.arange(.45, 3.3, .14)), r0)]
    y = np.r_[low, np.arange(low[-1] + r0 * .8, top * .78, r0 * .62), top * .85, top] if near else np.r_[low, stem[stem[:, 1] > low[-1] + r0 * .5][:, 1]]
    line = np.stack([np.interp(y, stem[:, 1], stem[:, 0]), y, np.interp(y, stem[:, 1], stem[:, 2])], 1)
    a = np.linspace(0, math.tau, sides + 1)[None]
    up = np.maximum(y, 0)[:, None] / r0
    deep = (y[:, None] / r0 + .30).clip(0)
    R = (1 + (end - 1) * np.clip(y / stem[-1, 1], 0, 1) ** power)[:, None] * (1 + .10 * np.exp(-up / .9)) * (1 + .055 * np.sin(a * 5 + y[:, None] * 2.2) + .05 * np.sin(a * 3 - y[:, None] * 1.3) + .03 * np.sin(a * 2 + y[:, None] * 4.1) + .03 * np.sin(a * 7 + 1) * np.sin(y[:, None] * 5 + a))
    core = 1.0 if end == .46 else (1 + (end - 1) * np.clip(y / stem[-1, 1], 0, 1) ** power)[:, None]  # (the oak's roots run up as ridges to its fork)
    for way, reach, wide, tall, bend in roots:
        out = np.clip(1 - (deep / (tall + .30)) ** .50, 0, 1)
        off = np.abs((a - way - bend * out ** 2 + math.pi) % math.tau - math.pi)
        ridge = np.exp(-(off / (wide * (.55 + .75 * (1 - out)))) ** 2)
        R = np.maximum(R, R * (1 - ridge) + (core + (reach - 1.0) * out ** 1.5) * ridge)
    for way, rad in arms if near else ():  # the skin swells round each limb before it leaves, and runs out below it
        ly = np.maximum.accumulate(way[:, 1])
        c = np.stack([np.interp(y, ly, way[:, 0]), np.interp(y, ly, way[:, 2])], 1) - line[:, [0, 2]]
        e = np.interp(y, ly, rad)
        d = np.linalg.norm(c, axis=1)
        T = R.mean(1) * r0
        go = np.clip((d / T - .15) / .5, 0, 1) * (1 - np.clip((d / T - 1.15) / .75, 0, 1)) * (y < ly[-1])
        k = int(np.argmax(go))
        if go[k] < .3:
            continue
        side = c[k] / d[k]
        toward = np.cos(a) * side[0] + np.sin(a) * side[1]
        across = -np.cos(a) * side[1] + np.sin(a) * side[0]
        reach = np.maximum(toward, 0) * d[:, None] + np.sqrt(np.maximum(e[:, None] ** 2 - (across * d[:, None]) ** 2, 0))
        below = np.exp(-np.clip(y[k] - y, 0, None) / (r0 * 1.1))[:, None] * (y < y[k])[:, None]  # its foot runs down the trunk
        want = np.where(y[:, None] < y[k], T[:, None] + (reach[k] * 1.05 - T[k]).clip(0) * below, T[:, None] + (reach * 1.05 - T[:, None]).clip(0) * go[:, None])
        near_it = np.clip((toward - .35) / .5, 0, 1)
        R = np.maximum(R, R + (want / r0 - R).clip(0, .85) * near_it)
    hole = None
    if hollow:
        way, mid, wide, high = hollow
        off = (a - way + math.pi) % math.tau - math.pi
        far = np.hypot(off / (wide * (1 + .22 * np.sin(y[:, None] * 5 + 1) - .30 * np.clip((y[:, None] - mid) / high, -1, 1))), (y[:, None] - mid) / high)
        hole = np.clip((1.0 - far) / .32, 0, 1)
        lip = np.exp(-((far - 1.12) / .16) ** 2)  # the bark has grown round over its edge
        R = R + .13 * lip - .62 * np.minimum(R, 1.3) * hole
    p = line[:, None] + np.stack([np.cos(a) * R, np.zeros_like(R), np.sin(a) * R], -1) * r0
    p[0, :, 1] -= .05
    du, dv = np.gradient(p, axis=1), np.gradient(p, axis=0)
    du[:, 0] = du[:, -1] = p[:, 1] - p[:, -2]
    nr = unit(np.cross(dv, du))
    if (nr[-1, 0] @ np.array([1, 0, 0])) < 0:
        nr = -nr
    long = np.r_[np.zeros((1, sides + 1)), np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=2), 0)]
    long += (long[-1:].mean() - long[-1:])  # (the bark meets itself at the top; at the foot it runs out along each root)
    turns = max(round(math.tau * r0 / 1.5 * 1.4), .5 if r0 > .08 else .25)
    if layer in (BIRCH_BARK, PINE_BARK):  # (small crisp marks, small plates)
        turns, long = 1, long * (1.6 if layer == BIRCH_BARK else 1.45)
    uv = np.stack([np.broadcast_to(a / math.tau * turns, R.shape), -long / 1.5], -1)
    f = []
    for i in range(len(y) - 1):
        for j in range(sides):
            k = i * (sides + 1) + j
            f += [(k, k + sides + 1, k + 1), (k + 1, k + sides + 1, k + sides + 2)]
    q3 = p.reshape(-1, 3)
    o = open_(q3) * np.clip(.45 + .55 * (R / R.max(1, keepdims=True)).reshape(-1) ** .7 + np.clip(q3[:, 1] / r0 - .8, 0, 1) * .4, 0, 1)  # dark in the folds between the roots
    if hole is not None:
        o = o * (1 - .93 * hole.reshape(-1))
    s.add(q3, nr.reshape(-1, 3), uv.reshape(-1, 2), (0, 0), np.c_[np.asarray(tint)[None] * o[:, None], np.full(len(q3), layer)], f)


def limb(a, b, q, n):
    """A big limb: it leaves the trunk steeply, swings out and rises again towards its end, with slow bends."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L, out = np.linalg.norm(b - a), unit((b - a) * [1, 0, 1])
    c1, c2 = a + (np.array([0, .30, 0]) + out * .16) * L, b - (np.array([0, .10, 0]) + out * .34) * L
    t = np.linspace(0, 1, n + 1)[:, None]
    side, k = np.cross(out, [0, 1, 0]), q.uniform(-1, 1)
    return a * (1 - t) ** 3 + c1 * 3 * t * (1 - t) ** 2 + c2 * 3 * t * t * (1 - t) + b * t ** 3 + side * np.sin(t * 5.2) * t * (1 - t) * L * .34 * k + np.array([0, 1, 0]) * np.sin(t * 7) * t * (1 - t) * L * .16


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


def crown_light(clouds, open_, k, flat):
    """How brightly a place p in the cloud (c, r) lies that looks along v: 0 to 1."""
    C = np.array([c for c, _ in clouds])
    mid, ext = (C.max(0) + C.min(0)) / 2, (C.max(0) - C.min(0)) / 2 + .7 * k

    def light_at(p, c, r, v):
        o = float(open_(p + v * .05)[0])
        cloud = np.clip((((p - c) / np.array([1, flat, 1]) / r) @ LIGHTER + .75) / 1.65, 0, 1)
        away = np.sort([np.linalg.norm((p - e) / np.array([1, flat, 1])) / u for e, u in clouds])
        gap = np.clip((away[1] - away[0]) / .42, 0, 1)  # dark where one cloud meets the next
        whole = np.clip(((p - mid) / ext) @ LIGHTER * .5 + .5, 0, 1)
        return float(np.clip((.55 * (o * 1.5 - .42) + .45 * whole) * (.0 + 1.22 * cloud ** 1.6) * (.46 + .54 * gap) * 1.42, .02, 1))
    return light_at


def foot(s, r0, seed, size, q2, fallen=14):
    """Dark earth, long grass between the roots and fallen leaves round them."""
    sprig(s, np.array([0, .03, 0]), r0 * 9.5, np.array([0, 1., 0]), np.array([1., 0, 0]), np.array([.5, .4, 1.0]), 13, q2)
    for i in range(44):  # long grass between the roots
        a = i * math.tau / 44 + q2.uniform(-.1, .1)
        r = r0 * (1.6 + 1.9 * q2.random() + .40 * math.cos(a * 6 + seed))
        tall = r0 * q2.uniform(.65, 1.15)
        sprig(s, np.array([math.cos(a) * r, tall * .30, math.sin(a) * r]), tall, unit(CAM + [q2.gauss(0, .15), 0, q2.gauss(0, .15)]), np.array([q2.gauss(0, .08), 1, q2.gauss(0, .08)]),
              np.array([q2.uniform(.45, .7), q2.uniform(.25, .55), q2.uniform(.85, 1.0)]), q2.choice((11, 12)), q2)
    for i in range(fallen):
        a, r = q2.uniform(0, math.tau), r0 * q2.uniform(1.5, 5.5)
        sprig(s, np.array([math.cos(a) * r, .035, math.sin(a) * r]), size * q2.uniform(.36, .46), unit([q2.gauss(0, .12), 1, q2.gauss(0, .12)]), unit([q2.gauss(0, 1), 0, q2.gauss(0, 1)]),
              np.array([q2.uniform(.10, .28), .15, q2.uniform(.5, .8)]), q2.choice((9, 10)), q2)


def at_height(line, y):
    return np.array([np.interp(y, line[:, 1], line[:, 0]), y, np.interp(y, line[:, 1], line[:, 2])])


STRAND_LONG = 2.56  # units: what one column of tr_strands shows, .32 wide


def ribbon(s, line, tint, column, q, wide=.32):
    """A twig that hangs along `line`, with the picture of one long twig; a short one gets the lower end of the picture. tint: k x 3 or one."""
    line = np.asarray(line, float)
    n = len(line)
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    scale = max(long[-1] / (STRAND_LONG * .985), 1)  # (a longer one is stretched)
    v = 1 - .008 - (long[-1] - long) / (STRAND_LONG * scale) * .985
    run = unit(np.gradient(line, axis=0))
    down, beat, flip = long / max(long[-1], 1e-6), q.uniform(.02, .98), q.random() < .5
    u = (column + np.array([.985, .015] if flip else [.015, .985])) / 16
    p = np.repeat(line, 2, 0)
    uv = np.stack([np.tile(u, n), np.repeat(v, 2)], -1)
    # (which corner goes left is read from u: a flipped picture is laid the other way round)
    w = np.stack([np.full(n * 2, wide / 2 * (-1 if False else 1)), np.floor(np.repeat(down, 2) * 63) + beat], -1)
    c = np.c_[np.broadcast_to(np.asarray(tint, float), (n, 3)).repeat(2, 0), np.full(n * 2, STRAND)]
    f = []
    for i in range(n - 1):
        k = i * 2
        f += [(k, k + 2, k + 1), (k + 1, k + 2, k + 3)]
    s.add(p, np.repeat(run, 2, 0), uv, w, c, f)


def grow(a, way, long, n, q, sink, wander):
    """A bough that starts along `way` and is drawn down more and more (sink) with small bends."""
    p, d, out = np.asarray(a, float), unit(way), []
    step, turn = long / n, np.array([q.gauss(0, 1), q.gauss(0, .5), q.gauss(0, 1)])
    out.append(p)
    for i in range(n):
        turn = turn * .55 + np.array([q.gauss(0, 1), q.gauss(0, .6), q.gauss(0, 1)]) * .6
        d = unit(d + np.array([0, -sink * step * (.4 + 1.2 * i / n), 0]) + turn * wander)
        p = p + d * step
        out.append(p)
    return np.array(out)


def willow(seed, d, level):
    """A weeping willow: a thick twisted trunk on wide roots that parts into three, limbs that rise and arch over, thin boughs from them, and from
    every bough single long twigs that hang, some nearly to the ground, with air between them."""
    s, q, near = Shape(), random.Random(seed), level == 0
    h, wide, r0 = d['h'], d['wide'], d['trunk']
    tint = (.92, .92, .92)
    shade = lambda lo: (lambda p: lo * (.50 + .50 * np.clip(np.atleast_2d(p)[:, 1] / (r0 * .9), 0, 1)))
    a0 = d.get('lean', 0)
    way = lambda a: np.array([math.cos(a), 0, math.sin(a)])
    # the trunk leans one way, then back, and runs up into the crown; the second stem leaves it low down, the third a little higher
    t = np.linspace(0, 1, 15 if near else 7)[:, None]
    stem = np.array([0, -.12, 0]) * (1 - t) + np.array([0, h * .84, 0]) * t + way(a0) * h * (.060 * np.sin(t * 5.6) + .035 * t ** 1.5) + way(a0 + 1.6) * h * .045 * np.sin(t * 9 + 1) * t
    end_, taper = .06, .62
    thick = lambda y: r0 * (1 + (end_ - 1) * np.clip(y / stem[-1, 1], 0, 1) ** taper)
    leaders, lines, arms = [(stem[len(stem) // 4:], thick(h * .22))], [], []
    for i, (up, tilt, big) in enumerate(((.11, .50, .80), (.24, .62, .46))):
        out = way(a0 + math.pi + (.35 if i == 0 else -1.5) + q.uniform(-.2, .2))
        start = at_height(stem, h * up)
        line = grow(start, out * tilt + [0, 1, 0], h * (.72 - .12 * i), 11 if near else 5, q, -.12, .22)
        far = np.linalg.norm(line * [1, 0, 1], axis=1, keepdims=True) + 1e-6  # the stems stay under the middle of the crown
        line = line * [0, 1, 0] + line * [1, 0, 1] / far * np.tanh(far / (.46 * wide)) * .46 * wide
        w = r0 * big
        leaders.append((line, w))
        rad = w + (w * .07 - w) * np.linspace(0, 1, len(line)) ** .70
        lines.append((line, w, w * .07, 0))
        k = len(line) // 3 + 1  # (only its first part swells out of the trunk)
        if i == 0:
            arms.append((line[:k], rad[:k]))
    limbs = []
    for li, (line, w) in enumerate(leaders):
        most = 9 if li == 0 else 6
        for j in range(most):
            f = .24 + .74 * (j + .4) / most
            k = f * (len(line) - 1)
            at = line[int(k)] + (line[min(int(k) + 1, len(line) - 1)] - line[int(k)]) * (k - int(k))
            a = a0 + (0, math.pi, math.pi - 1.5)[li] + (j * 2.4 + q.uniform(-.4, .4) if j else q.uniform(-.7, .7))
            out = np.array([math.cos(a), 0, math.sin(a)])
            high = at[1] / h
            room = max(wide * (1.02 - .34 * np.clip(high - .45, 0, 1) / .55) - (at @ out) * .8, wide * .30)
            limb_ = grow(at, out * .85 + [0, .50 + .45 * high, 0], room * 1.30, 9 if near else 4, q, .95 / k_(wide), .07)
            wl = max(w * (.42 - .22 * f) * (1.12 - .55 * high), r0 * .055)
            limb_ = limb_[limb_[:, 1] > h * .30] if (limb_[:, 1] > h * .30).sum() > 3 else limb_[:4]
            limbs.append((limb_, wl))
            lines.append((limb_, wl, max(wl * .14, .012), 1))
    boughs = []
    for limb_, w in limbs + [(l[len(l) // 2:], w * .5) for l, w in leaders]:
        for j in range(5 if near else 2):
            f = .22 + .78 * (j + .5) / (5 if near else 2)
            i = min(int(f * (len(limb_) - 1)), len(limb_) - 2)
            go = unit(limb_[i + 1] - limb_[i])
            side = unit(np.cross(go, [0, 1, 0])) * (1 if j % 2 else -1)
            b = grow(limb_[i], go * .85 + side * q.uniform(.4, .8) + [0, q.uniform(.40, .7), 0], wide * q.uniform(.30, .50), 6 if near else 3, q, 1.5 / k_(wide), .06)
            b = b[:max(int((b[:, 1] > h * .27).sum()), 2)]
            boughs.append((b, w * .22))
            lines.append((b, max(w * .22, .018), max(w * .05, .009), 2))
    for line, r_a, r_b, order in lines:
        sides = (8, 6, 4)[order] if near else 3
        low = (.78, .66, .58)[order]
        tube(s, line, r_a, r_b, sides, shade(low), (tint, (.56, .56, .46), (.34, .40, .24))[order], WILLOW_BARK, power=(.70, .62, .8)[order])  # (young wood is olive)
    trunk(s, stem, r0, near, random.Random(seed + 7), shade(.86), arms, tint, end_, taper, 1.9, .85, WILLOW_BARK)
    if near:
        foot(s, r0 * .9, seed, .9, random.Random(seed + 2), 0)
    # the twigs that hang
    q2 = random.Random(seed + 3)
    spots = []
    many = d['strands'] if near else d['strands'] // 3
    knots = []  # where a tress of twigs hangs from its bough
    for order, line in [(2, b) for b, _ in boughs] + [(1, l[len(l) // 3:]) for l, _ in limbs] + [(0, l[len(l) // 2:]) for l, _ in leaders]:
        L = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        count = max(round(L / d.get('gap', .95)), 1)
        for i in range(count + 1):
            f = np.clip((i + q2.uniform(-.25, .25)) / count, .08, 1)
            k = f * (len(line) - 1)
            a, b = int(k), min(int(k) + 1, len(line) - 1)
            knots.append((line[a] + (line[b] - line[a]) * (k - a), unit(line[b] - line[max(a - (a == b), 0)] + [0, 1e-6, 0]), order))
    q2.shuffle(knots)
    each = many / len(knots)
    for at, go, order in knots:
        same = (q2.gauss(0, 1), q2.uniform(-.27, .17), q2.uniform(.62, 1.22), q2.gauss(0, .10), unit([q2.gauss(0, 1), 0, q2.gauss(0, 1)]))
        for i in range(int(each * q2.uniform(.35, 1.65) + q2.random())):
            back = q2.random() < .42  # the inner twigs of a tress hang a little behind it, in its shade
            spots.append((at + go * q2.gauss(0, .05) - unit(at * [1, 0, 1] + [1e-3, 0, 0]) * (.13 if back else 0), go, order, same[:2] + (same[2] * (.42 if back else 1.12),) + same[3:]))
    crown = np.array([0, h * .52, 0])
    for at, go, order, (turn_, longer, tone, hue, way_) in spots:
        flat = at * [1, 0, 1]
        rim = np.linalg.norm(flat) / wide
        out = unit(flat + [q2.gauss(0, .25), 0, q2.gauss(0, .25)])
        off = (math.atan2(flat[2], flat[0]) - math.pi / 4 + math.pi) % math.tau - math.pi
        high = at[1] / h  # tier over tier: a tress ends before the bough below it hides
        end = at[1] - h * (.27 + longer * .9 + q2.uniform(-.05, .05)) * (1 + .35 * np.clip(rim - .6, 0, .5) / .5)
        if high < .62:  # the lowest come far down
            end = min(end, h * (.27 - longer * .9 + q2.uniform(-.04, .04) + .20 * np.clip(1 - rim, 0, 1)))  # inside they are short, at the rim they come far down
        if abs(off) < .75 and rim > .10:  # a window onto the fork of the trunk
            if high < .52:
                continue
            end = max(end, h * (.50 if abs(off) < .5 else .38) + h * q2.uniform(-.06, .10))
        end = max(end, h * q2.uniform(.06, .13))
        if at[1] - end < .45:
            continue
        L = float(np.clip(at[1] - end, .45, STRAND_LONG * 1.35))
        L *= 1.04 - .46 * q2.random() ** 1.6  # ragged ends
        side = unit(np.cross(go, [0, 1, 0]) + [1e-3, 0, 0]) * (1 if turn_ > 0 else -1)
        d0 = unit(go * .75 + side * .30 + way_ * .25 + out * .50 + np.array([q2.gauss(0, .17), q2.uniform(.0, .30), q2.gauss(0, .17)]))
        pts, p, dd, u = [at], at, d0, 0
        for step in ((.12, .18, .34, .60, 1.0, 1.2, 1.2) if near else (.18, .45, 1.0, 1.2, 1.2)):  # over the edge of its bough, then straight down
            step = min(step, L - u)
            if step < .03:
                break
            dd = unit(dd + np.array([0, -2.9 * step ** .7 if u < 1.0 else -3, 0]) + np.array([q2.gauss(0, .06), 0, q2.gauss(0, .06)]))
            p, u = p + dd * step, u + step
            pts.append(p)
        pts = np.array(pts)
        if pts[-1][1] < .12:
            pts[:, 1] += np.linspace(0, 1, len(pts)) * (.12 - pts[-1][1])
        rel = (pts - crown) / np.array([wide, h * .45, wide])
        sun = np.clip(unit(rel) @ LIGHTER * .5 + .5, 0, 1)
        deep = np.clip(np.linalg.norm(rel, axis=1), 0, 1.1)
        light = np.clip((.10 + 1.06 * deep ** 2.4) * (.52 + .66 * sun) * (.56 + .62 * np.clip(pts[:, 1] / h, 0, 1) ** .8) * tone * q2.uniform(.86, 1.12) + .05, .03, 1)
        young = np.linspace(0, .10, len(pts))
        c = np.stack([light, np.clip(.30 + hue + q2.gauss(0, .06) + .30 * (light - .5) + young, 0, 1), np.full(len(pts), q2.uniform(.82, 1.0))], -1)
        ribbon(s, pts, c, q2.randrange(5), q2, .215 * q2.uniform(.86, 1.08) * (1 if near else 1.8))
    # young shoots that rise from the back of every bough and bend over: seen from above it is green, not bare
    q3 = random.Random(seed + 4)
    for line, thick_ in [(b, 1) for b, _ in boughs] + [(l, 1.5) for l, _ in limbs] + [(l[len(l) // 2:], 4) for l, _ in leaders]:
        long = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        count = max(int(long * thick_ / (d.get('shoots', .19) if near else .45)), 1)
        for i in range(count):
            k = (i + q3.random()) / count * (len(line) - 1)
            a, b = int(k), min(int(k) + 1, len(line) - 1)
            at, go = line[a] + (line[b] - line[a]) * (k - a), unit(line[b] - line[max(a - (a == b), 0)] + [0, 1e-6, 0])
            side = unit(np.cross(go, [0, 1, 0]) + [1e-3, 0, 0]) * (1 if i % 2 else -1)
            out = unit(at * [1, 0, 1] + [1e-3, 0, 0])
            L = q3.uniform(.55, 1.25)
            p, dd, pts = at, unit(go * .75 + side * q3.uniform(.05, .45) + out * .35 + [0, q3.uniform(.35, .75), 0]), [at]
            for step in (np.array([.13, .17, .28, .42]) if near else np.array([.4, .6])) * L:
                p = p + dd * step
                pts.append(p)
                dd = unit(dd + np.array([q3.gauss(0, .08), -3.4 * step ** .8 - .30, q3.gauss(0, .08)]))
            pts = np.array(pts)
            rel = (pts - crown) / np.array([wide, h * .45, wide])
            sun = np.clip(unit(rel) @ LIGHTER * .5 + .5, 0, 1)
            light = np.clip((.16 + 1.0 * np.clip(np.linalg.norm(rel, axis=1), 0, 1.1) ** 2.2) * (.55 + .62 * sun) * q3.uniform(.80, 1.15), .05, 1)
            c = np.stack([light, np.clip(.38 + q3.gauss(0, .10) + .30 * (light - .5), 0, 1), np.full(len(pts), q3.uniform(.86, 1.0))], -1)
            ribbon(s, pts, c, q3.randrange(5), q3, .215 * (1 if near else 1.8))
    return s


def crown_tone(pts, middle, half, q, tone=1.0, deep_=2.0):
    """How brightly the points of a twig lie in a crown of this middle and half size: dark inside and below, bright where the sun meets it."""
    rel = (pts - middle) / half
    sun = np.clip(unit(rel) @ LIGHTER * .5 + .5, 0, 1)
    deep = np.clip(np.linalg.norm(rel, axis=1), 0, 1.1)
    return np.clip((.14 + .98 * deep ** deep_) * (.50 + .66 * sun) * (.70 + .40 * np.clip(rel[:, 1] * .5 + .5, 0, 1)) * tone * q.uniform(.86, 1.12) + .04, .03, 1)


def twig_line(at, way, steps, sag, q, wander=.06):
    """A twig from `at` along `way`, drawn down by its leaves."""
    p, d, out = np.asarray(at, float), unit(way), [np.asarray(at, float)]
    for step in steps:
        p = p + d * step
        out.append(p)
        d = unit(d + np.array([q.gauss(0, wander), -sag * step ** .7 + q.gauss(0, wander * .5), q.gauss(0, wander)]))
    return np.array(out)


def soft(line, n, times):
    """The same line in n points, bent and not broken."""
    line = np.array([np.interp(np.linspace(0, len(line) - 1, n), np.arange(len(line)), line[:, k]) for k in range(3)]).T
    for _ in range(times):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    return line


def along_line(line, f):
    """Place and direction at the share f of a line."""
    k = f * (len(line) - 1)
    a, b = int(k), min(int(k) + 1, len(line) - 1)
    return line[a] + (line[b] - line[a]) * (k - a), unit(line[b] - line[max(a - (a == b), 0)] + [0, 1e-6, 0])


def birch(seed, d, level):
    """A slim white trunk seen all the way up, thin pale limbs that rise and bend over at their ends, and from them fine twigs that hang, with air between."""
    s, q, near = Shape(), random.Random(seed), level == 0
    h, wide, r0 = d['h'], d['wide'], d['trunk']
    way = lambda a: np.array([math.cos(a), 0, math.sin(a)])
    a0 = q.uniform(0, math.tau)
    t = np.linspace(0, 1, 19 if near else 7)[:, None]
    stem = np.array([0, -.12, 0]) * (1 - t) + np.array([0, h * .97, 0]) * t + way(a0) * h * .020 * np.sin(t * 5.5) + way(a0 + 1.7) * h * .013 * np.sin(t * 11 + 1) * t
    end_, taper = .07, .80
    thick = lambda y: r0 * (1 + (end_ - 1) * np.clip(y / stem[-1, 1], 0, 1) ** taper)
    many = d['limbs'] if near else d['limbs'] * 2 // 3
    lines, limbs, arms = [], [], []
    for i in range(many):
        f = (i + .5) / many
        a = a0 + i * 2.39996 + q.uniform(-.35, .35)
        off = (a - math.pi / 4 + math.pi) % math.tau - math.pi
        if f < .45 and abs(off) < .55:  # (none right before the trunk)
            a += math.copysign(.55, off) - off
        y = h * (d['bare'] + (.93 - d['bare']) * f ** .95) + q.uniform(-.16, .16) * (i > 1)
        L = wide * (1.62 * (1 - f) ** .60 * min(1, .58 + 1.9 * f) + .26) * q.uniform(.70, 1.12)
        up = 1.05 + 1.0 * f + q.uniform(-.15, .25)
        line = grow(at_height(stem, y), way(a) * .74 + [0, up, 0], L, 8 if near else 4, q, .78 / max(L, .8), .085)
        w = thick(y) * (.40 - .08 * f)
        limbs.append((line, L, f))
        lines.append((line, w, max(w * .16, .007), 1))
        if f < .5:
            arms.append((line[:3], np.array([w, w * .9, w * .8])))
    for j in range(3):  # its top ends in a few fine leaders
        line = grow(at_height(stem, h * (.84 + .035 * j)), way(a0 + 1 + j * 2.1) * .30 + [0, 1, 0], h * q.uniform(.12, .17), 5 if near else 3, q, .10, .05)
        limbs.append((line, h * .15, 1.0))
        lines.append((line, r0 * .13, .006, 1))
    boughs = [(line, L, f, 1) for line, L, f in limbs] + [(stem[len(stem) * 3 // 4:], h * .24, 1.0, 1)]
    for line, L, f in limbs:
        n = max(int(L * (4.0 if near else 1.8)), 2)
        for j in range(n):
            g = .28 + .66 * (j + q.uniform(.2, .8)) / n
            at, go = along_line(line, g)
            side = unit(np.cross(go, [0, 1, 0]) + [1e-3, 0, 0]) * (1 if j % 2 else -1)
            b = grow(at, go * .75 + side * q.uniform(.35, .85) + [0, q.uniform(.10, .50), 0], L * q.uniform(.24, .42) * (1.15 - .4 * g) + .12, 4 if near else 2, q, 1.7, .08)
            boughs.append((b, L * .3, f, 2))
            lines.append((b, max(r0 * .055, .010), .005, 2))
    dark = lambda lo: (lambda p: lo * (.26 + .74 * np.clip(np.atleast_2d(p)[:, 1] / (h * .13), 0, 1) ** 1.2))  # its foot is dark, cracked bark
    for line, ra, rb, order in lines:
        tube(s, line, ra, rb, (0, 5, 3)[order] if near else 3, dark((0, .80, .62)[order]), ((1, 1, 1), (.98, .96, .90), (.42, .31, .24))[order], BIRCH_BARK, power=.8)
    trunk(s, stem, r0, near, random.Random(seed + 7), dark(.98), arms, (1, 1, 1), end_, taper, 1.75, .85, BIRCH_BARK)
    k = np.clip((s.p[-1][:, 1] / h + .035 * np.sin(np.arctan2(s.p[-1][:, 2], s.p[-1][:, 0]) * 3 + seed) - .02) / .17, 0, 1)[:, None] ** .7
    s.c[-1] = np.c_[s.c[-1][:, :3] * (np.array([.66, .60, .54]) * (1 - k) + k), s.c[-1][:, 3:]]  # brown, cracked foot
    if near:
        foot(s, r0 * 1.1, seed, .9, random.Random(seed + 2), 0)
    q2 = random.Random(seed + 3)
    middle, half_ = np.array([0, h * .58, 0]), np.array([wide, h * .42, wide])
    for line, L, f, order in boughs:
        long = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        n = max(round(long * d['twigs'] * (1 if near else .95) * (1.0 if order == 2 else .62)), 1)
        tone, hue = q2.choice((.46, .80, 1.05, 1.30)) * q2.uniform(.9, 1.1), q2.gauss(0, .11)
        for j in range(n):
            g = np.clip((.16 if order == 2 else .34) + (1 - (.16 if order == 2 else .34)) * ((j + q2.random()) / n) ** .85, 0, 1)
            if j == n - 1:
                g = 1.0
            at, go = along_line(line, g)
            out = unit(at * [1, 0, 1] - at_height(stem, min(at[1], h * .95)) * [1, 0, 1] + [1e-3, 0, 0])
            side = unit(np.cross(go, [0, 1, 0]) + [1e-3, 0, 0]) * (1 if j % 2 else -1)
            twig = (.30 + 1.30 * q2.random() ** 1.9) * (1.12 - .62 * f) * d.get('hang', 1)
            if math.sin(at[1] * 2.6 + 1.3 * math.atan2(at[2], at[0]) + seed) * math.sin(at[1] * 1.1 + 2 * math.atan2(at[2], at[0])) > .20 and q2.random() < .90:  # a hole in the crown
                continue
            before = abs((math.atan2(at[2], at[0]) - math.pi / 4 + math.pi) % math.tau - math.pi) < .50 and np.hypot(at[0], at[2]) > .12 and at[1] < h * .80
            if before and q2.random() < .80:  # a window onto the white trunk
                continue
            steps = np.array((.10, .16, .28, .46) if near else (.30, .70)) * twig
            pts = twig_line(at, go * .8 + side * q2.uniform(.1, .7) + out * .25 + [0, q2.uniform(-.1, .45) + .5 * (f > .93), 0], steps, 2.9 if f < .93 else 1.5, q2)
            if pts[-1][1] < h * .15:
                continue
            light = crown_tone(pts, middle, half_, q2, tone, 2.5)
            c = np.stack([light, np.clip(.44 + hue + q2.gauss(0, .08) + .75 * (light - .5), 0, 1), np.full(len(pts), q2.uniform(.84, 1.0))], -1)
            ribbon(s, pts, c, 5 + q2.randrange(4), q2, .265 * q2.uniform(.86, 1.10) * (1 if near else 1.6))
    return s


def pine(seed, d, level):
    """A Scots pine: a trunk that goes from grey to fox red, bare red limbs, uneven boughs apart from each other, and on their branches twig after
    twig with needles all round."""
    s, q, near = Shape(), random.Random(seed), level == 0
    h, wide, r0 = d['h'], d['wide'], d['trunk']
    way = lambda a: np.array([math.cos(a), 0, math.sin(a)])
    a0 = q.uniform(0, math.tau)
    t = np.linspace(0, 1, 17 if near else 7)[:, None]
    stem = np.array([0, -.12, 0]) * (1 - t) + np.array([0, h * .96, 0]) * t + way(a0) * h * .044 * np.sin(t * 5.6) + way(a0 + 1.7) * h * .010 * np.sin(t * 12) * t
    end_, taper = .08, .95
    thick = lambda y: r0 * (1 + (end_ - 1) * np.clip(y / stem[-1, 1], 0, 1) ** taper)
    many = d['boughs'] if near else d['boughs'] * 3 // 4
    small = d['boughs'] // 4 if near else 0  # short ones between the tiers
    lines, brushes, arms = [], [], []
    for i in range(many + small):
        tier, tiers = i // 4, math.ceil(many / 4)
        if i >= many:
            tier = (i - many + .5) * tiers / small * .9
        f = (tier + .5 + (0 if tier else .15) + q.uniform(-.13, .13)) / tiers  # four boughs to a tier, clear air to the next
        a = a0 + tier * .62 + (i % 4) * math.tau / 4 + q.uniform(-.30, .30)
        off = (a - math.pi / 4 + math.pi) % math.tau - math.pi
        clear = .80 if f < .30 else .45 if f < .60 else 0  # (none right before the trunk: one sees its red skin)
        if abs(off) < clear:
            a += math.copysign(clear + q.uniform(0, .3), off) - off
        y = h * (d['bare'] + (.95 - d['bare']) * f)
        L = wide * (1.04 * (1 - f) ** .80 * min(1, .74 + 2.0 * f) + .015) * q.uniform(.74, 1.02) * (1 - .32 * abs(math.cos(a - math.pi / 4)) ** 1.5)  # (short towards the camera: the gaps stay open)
        if i >= many:
            L *= q.uniform(.40, .62)
        rise, dip, lift = -.10 + .62 * f + q.uniform(-.07, .09), q.uniform(-.02, .10), q.uniform(.04, .16)
        side = way(a + math.pi / 2)
        u = np.linspace(0, 1, 7 if near else 4)[:, None]
        crook = q.uniform(-.16, .16)
        at = at_height(stem, y)
        line = at + way(a) * L * u + side * L * crook * np.sin(u * 4.5) + np.array([0, 1, 0]) * L * (rise * u - dip * np.sin(u * math.pi) + lift * u ** 3)
        line[1:-1] += np.array([[q.gauss(0, .022), q.gauss(0, .030), q.gauss(0, .022)] for _ in range(len(line) - 2)]) * L
        w = min(thick(y) * q.uniform(.36, .52), L * .032)
        lines.append((line, w, w * .12, 1))
        if f < .6 and i < many:
            arms.append((line[:3], np.array([w, w * .9, w * .8])))
        bare = (.24 if f < .7 else .10) if i < many else .05  # so much of the limb shows its bark
        tone = q.uniform(.66, 1.25)
        n = max(int(L * (7.0 if near else 3.2)), 3)
        branches = [(line[int(len(line) * bare):], tone)]
        for j in range(n):
            g = bare + (1 - bare) * (j + q.uniform(.1, .8)) / n
            p, go = along_line(line, g)
            sd = unit(np.cross(go, [0, 1, 0]) + [1e-3, 0, 0]) * (1 if j % 2 else -1)
            b = grow(p, go * .72 + sd * q.uniform(.45, .95) + [0, q.uniform(-.08, .16), 0], (.10 + L * .42 * (1.10 - g)) * q.uniform(.65, 1.15), 4 if near else 2, q, -1.0, .11)
            lines.append((b, max(w * .30, .010), .006, 2))
            branches.append((b, tone * q.uniform(.85, 1.12)))
        brushes += [(b, tn, f, at, L) for b, tn in branches]
    brushes.append((np.array([at_height(stem, h * .86), at_height(stem, h * .92), stem[-1] - [0, h * .012, 0]]), 1.05, 1.0, at_height(stem, h * .8), .5))
    low = lambda lo: (lambda p: lo * (.50 + .50 * np.clip(np.atleast_2d(p)[:, 1] / (r0 * 1.3), 0, 1)))
    red = np.array([1.02, .82, .66])
    for line, ra, rb, order in lines:
        tube(s, line, ra, rb, (0, 6, 3)[order] if near else 3, (0, .92, .62)[order], (0, red * .86, red * .62)[order], PINE_BARK, power=.8)
    trunk(s, stem, r0, near, random.Random(seed + 7), low(1.0), arms, (1, 1, 1), end_, taper, .72, .70, PINE_BARK)
    k = np.clip((s.p[-1][:, 1] / h - .20) / .42, 0, 1)[:, None]  # grey plates below, fox red above
    s.c[-1] = np.c_[s.c[-1][:, :3] * (np.array([.98, .82, .72]) * (1 - k) + red * np.array([1.36, 1.26, 1.18]) * k), s.c[-1][:, 3:]]
    if near:
        foot(s, r0 * 1.05, seed, .6, random.Random(seed + 2), 0)
    q2 = random.Random(seed + 3)
    for line, tone, f, root, L in brushes:
        long = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        n = max(round(long * d['brush'] * (1.15 if 0 < f < .7 and L > .8 else 1) * (1 if near else .62) * (.55 if f == 1.0 else 1)), 2 if near else 1)
        for j in range(n + (3 if near else 1)):
            tip = j >= n
            p, go = along_line(line, 1.0 if tip else ((j + q2.random()) / n) ** .72)  # (more of them towards the end)
            v = unit(np.array([q2.gauss(0, 1), q2.gauss(.22, .38), q2.gauss(0, 1)]))
            v = unit(v - go * (v @ go) + [0, 1e-3, 0])  # round the branch, more above it than below
            big = q2.choice((.55, .66, .80, .95, 1.15)) * (.80 if f == 1.0 else 1)
            size = (.10 + .60 * big) * q2.uniform(.28, .46) * (1.0 + .12 * tip) * d.get('needles', 1)
            to = unit(go * (1.1 if tip else .85) + v * (.45 if tip else q2.uniform(.55, .95)) + [0, .22, 0])
            to = to - CAM * (to @ CAM) * (.72 if abs(to @ CAM) > .45 else .3)  # (none points straight at the camera: one sees its needles)
            pts = twig_line(p - go * .03, to, np.array((.45, .55) if near else (1.15,)) * size, -.25, q2, .05)
            reach = np.linalg.norm((pts - root) * [1, 0, 1], axis=1) / max(L, .3)
            sun = np.clip(unit(pts - stem.mean(0) * [1, 0, 1] - [0, h * .45, 0]) @ LIGHTER * .5 + .5, 0, 1)
            above = np.clip(.48 + .85 * v[1] + (.30 if tip else 0), .10, 1.2)
            light = np.clip((.16 + .80 * np.clip(reach, 0, 1.1) ** 1.3) * (.50 + .62 * sun) * above * tone * q2.choice((.62, .9, 1.0, 1.25)) + .07, .05, 1)
            c = np.stack([light, np.clip(.40 + q2.gauss(0, .09) + .35 * (light - .5), 0, 1), np.full(len(pts), q2.uniform(.82, 1.0))], -1)
            ribbon(s, pts, c, 9 + q2.randrange(4), q2, .178 * big * q2.uniform(.92, 1.10) * (1 if near else 1.55))
    return s


def spruce(seed, d, level):
    """A dark spruce, dense from the ground up: tier under tier of flat branches that sag and lift their tips again, each the picture of real twigs that
    Conifer3D has (pine_branch.png, two halves side by side). Drawn by shaders/world3d/pine.gdshader, not leaf.gdshader: COLOR.a over a half
    is a branch, else bark; COLOR.rgb = how open the place is to the sky; UV2.x = how far it swings."""
    s, q, near = Shape(), random.Random(seed), level == 0
    h, wide = d['h'], d['wide']
    way = lambda a: np.array([math.cos(a), 0, math.sin(a)])
    lean = way(q.uniform(0, math.tau)) * h * .012
    stem = np.array([[0, -.15, 0], [0, h * .3, 0] + lean, [0, h * .7, 0] - lean * .5, [0, h * .95, 0]])
    tube(s, stem, d['trunk'], .008, 6 if near else 3, .35, (1, 1, 1), 0)
    many = d['branches'] if near else d['far']
    rows = 2 if near else 1
    place_ = 0.0
    for i in range(many):
        f = ((i + .5) / many) ** .90  # 0 the skirt, 1 the crown: more of them where it is wide
        f = 1 - (1 - f) ** 1.30
        tier = round(f * d['tiers']) / d['tiers'] if f < .9 else f
        f = f * .35 + tier * .65  # gathered into tiers, but loosely
        place_ += 2.39996 + q.uniform(-.25, .25)
        a = place_
        y = h * (.045 + .925 * f) + q.uniform(-.05, .05)
        spread = wide * ((1 - f) ** .88 * (1.0 + .09 * math.sin(tier * 41 + seed)) + .06)
        inner = i % 4 == 3 and f < .8  # one in four is short and fills the heart
        L = spread * (q.uniform(.52, .68) if inner else q.uniform(.84, 1.13)) * (1 if near else 1.04)
        half_ = L * (.40 if L > .8 else .46) * (1 if near else 1.42) + .02
        rise = -.26 + .94 * f ** 1.6 + q.uniform(-.10, .10) + (.16 if inner else 0)
        out, side = way(a), way(a + math.pi / 2)
        roll = q.uniform(-.30, .30)
        side = unit(side + [0, roll, 0])
        u0 = .5 * q.randrange(2)
        root = at_height(stem, y) + out * .03
        p, n, uv, w, c = [], [], [], [], []
        tone = q.uniform(.82, 1.10)
        for k in range(rows + 1):
            t = k / rows
            mid = root + out * L * t * math.cos(rise) + np.array([0, L * (math.sin(rise) * t - .26 * t * (1 - t) * (1 - f) + .10 * t ** 3 * (1 - f)), 0])
            for e in (-1, 0, 1):
                p.append(mid + side * half_ * e - np.array([0, half_ * .34 * abs(e), 0]))
                n.append(unit(out * .55 + np.array([0, .9, 0]) + side * e * .38))
                uv.append((u0 + .5 * t, (e + 1) / 2))
                w.append((t * L * .5, 0))
                o = (.26 + .74 * t ** .8) * (.66 + .30 * f) * tone * (.72 if inner else 1)
                c.append((o, o, o, CARD))
        g = []
        for k in range(rows):
            for e in (0, 1):
                v = k * 3 + e
                g += [(v, v + 1, v + 4), (v, v + 4, v + 3)]
        s.add(p, n, uv, np.array(w), np.array(c), g)
    for j in range(5):  # the leader
        a = place_ + j * math.tau / 5
        out, side = way(a) * .22, way(a + math.pi / 2)
        b, t = np.array([0, h * .90, 0]), np.array([0, h * .125, 0])
        u0 = .5 * (j % 2)
        s.add([b - side * .11, b + side * .11, b + t + out * .1 + side * .11, b + t + out * .1 - side * .11], [way(a) * .6 + [0, .8, 0]] * 4, [(u0, 0), (u0, 1), (u0 + .5, 1), (u0 + .5, 0)], (.1, 0), (1, 1, 1, CARD), [(0, 1, 2), (0, 2, 3)])
    return s


def oak_twigs(s, clouds, seed, d, near, flat, light_at):
    """Leaves of the oak as single twigs: from the heart of every cloud to its skin and out over it, each with small lobed leaves."""
    q = random.Random(seed + 2)
    h = d['h']
    weight = sum(r ** 1.9 for _, r in clouds)
    total = d['twigs'] if near else d['twigs'] * 2 // 5
    for ci, (c, r) in enumerate(clouds):
        n = math.ceil(total * r ** 1.9 / weight)
        along = unit(c * [1, 0, 1] + [.01, 0, 0])
        for i in range(n):
            y = 1 - 1.66 * (i + .5) / n
            a = i * 2.39996 + ci
            w = np.array([math.cos(a) * math.sqrt(max(0, 1 - y * y)), y, math.sin(a) * math.sqrt(max(0, 1 - y * y))])
            bump = 1 + .17 * math.sin(a * 3 + ci) * math.sin(y * 5 + ci * 2) + .07 * math.sin(a * 7 + ci * 3)
            if math.sin(a * 2 + ci * 1.7) * math.sin(y * 7 + ci * 2.3) < -.12 and y < .92:  # (a gap in the cloud: one sees its twigs)
                continue
            deep = q.choices((q.uniform(.62, .84), q.uniform(.30, .60), q.uniform(.84, .96)), (.50, .26, .24))[0]
            v = unit(w * np.array([1, 1 / flat, 1]))
            p = c + (w + along * (w @ along) * .42) * np.array([1, flat, 1]) * r * bump * deep
            side = unit(np.cross(v, unit([q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1)])))
            L = q.uniform(.30, .72) * (r / .95) ** .4
            pts = twig_line(p, v * .62 + side * q.uniform(.4, 1.0) + [0, .22, 0] - CAM * .5 * (v @ CAM), np.array((.30, .34, .36) if near else (1.2,)) * L, .55, q, .08)
            light = np.array([light_at(e + v * .08, c, r, v) for e in pts]) * q.uniform(.88, 1.08) * (.06 + .94 * np.clip((deep - .34) / .50, 0, 1) ** 1.2)
            light = np.clip(1.45 * light ** 1.5 * (.16 + .84 * np.clip(y * .95 + .55, 0, 1) ** 1.3) + .03, .02, 1)
            tint = np.stack([light, np.clip(.46 + (ci * .618 % 1 - .5) * .40 + q.gauss(0, .15) + .42 * (light - .6), 0, 1), np.full(len(pts), q.choice((.70, .86, .95, 1.0)))], -1)
            ribbon(s, pts, tint, 13 + q.randrange(3), q, .222 * q.uniform(.84, 1.12) * (1 if near else 1.35))


def k_(wide):
    return wide / 2.7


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
            a = turn + (i + q.uniform(-.24, .24) * (1.5 if 'twigs' in d else 1)) * math.tau / slots
            off = (a - math.pi / 4 + math.pi) % math.tau - math.pi  # the camera looks from there: the low clouds leave the trunk in sight
            if up < .6 and abs(off) < .85:  # (none before the trunk)
                a += math.copysign(.85, off) - off
            R = far * wide * q.uniform(.86, 1.10)
            clouds.append((np.array([math.cos(a) * R, h * (up + q.uniform(-.035, .035)), math.sin(a) * R]), big * k * q.uniform(.70, 1.18) * (1 + .16 * math.cos(a - 2.33))))  # (fuller where the sun stands)
    flat = .72
    balls = [(c + np.array([0, .05, 0]), r * .80) for c, r in clouds]
    open_ = openness(balls, .85 / k)
    # wood
    q1 = random.Random(seed + 1)
    fork = h * .33
    wood = dict(tint=(.95, .95, .95), layer=OAK_BARK)
    bright = lambda lo: (lambda p: (lo + (1 - lo) * np.clip(1.15 - np.atleast_2d(p)[:, 1] / (fork * 1.25), 0, 1)) * (.50 + .50 * np.clip(np.atleast_2d(p)[:, 1] / (r0 * .9), 0, 1)))  # dark where it goes into the ground
    lean = np.array([q1.gauss(0, .10), 0, q1.gauss(0, .10)]) * h * .5
    fine, sprays = 'twigs' in d, []
    top = np.array([0, h * (.86 if fine else .60), 0]) + lean * .6
    n = (13 if fine else 9) if near else 4
    end_, taper = (.06, .95) if fine else (.46, 1.0)  # (its trunk runs up into the crown and thins out there)
    t = np.linspace(0, 1, n + 1)[:, None]
    stem = np.array([0, -.12, 0]) * (1 - t) + top * t + lean * np.sin(t * 2.6) * .35 + np.concatenate([np.sin(t * 9 + seed), t * 0, np.cos(t * 8 + seed)], 1) * r0 * .55 * t
    long = np.linspace(0, 1, n + 1)
    arms = []  # the limbs: line, radius at each point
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
        end = min((c for c, _ in g), key=lambda c: np.linalg.norm(c - sum(e for e, _ in g) / len(g))) * np.array([.94, .97, .94])  # it ends inside a cloud
        y = h * (.23 + .15 * ((i * 5) % ways) / (ways - 1))
        y -= r0 * 1.1  # (it begins deep in the trunk)
        a = np.array([np.interp(y, stem[:, 1], stem[:, 0]), y, np.interp(y, stem[:, 1], stem[:, 2])])
        line = limb(a, end, q1, 9 if near else 4)
        if fine and near:  # knees
            line[2:-1] += np.array([[q1.gauss(0, 1), q1.gauss(0, .7), q1.gauss(0, 1)] for _ in range(len(line) - 3)]) * r0 * .26
            line = soft(line, 17, 14)
        limbs.append((line, g))
        thick = r0 * q1.uniform(.46, .60)
        for j in range(3 if fine and near else 0):  # side branches, thin and in leaf
            at, go = along_line(line, .40 + .15 * j)
            side = unit(np.cross(go, [0, 1, 0]) + [1e-3, 0, 0]) * (1 if j % 2 else -1)
            b = grow(at, go * .7 + side * q1.uniform(.5, .9) + [0, .45, 0], h * q1.uniform(.13, .20), 5, q1, -.2, .16)
            tube(s, b, thick * (.24 - .05 * j), thick * .03, 4, .50, **wood)
            sprays.append((b[-1], .40 * k * q1.uniform(.8, 1.2)))
            sprays.append((along_line(line, .56 + .17 * j)[0] + CAM * .16 + [0, .06, 0], .40 * k * q1.uniform(.9, 1.2)))  # and leaves on the limb itself, on the side one sees
        inside = .78 * r0 * (1 + (end_ - 1) * (y / stem[-1, 1]) ** taper)  # it begins hidden in the trunk
        shade = bright(.70 if fine else .74)
        fold = lambda p, f=shade: f(p) * (.52 + .48 * np.clip((np.hypot(np.atleast_2d(p)[:, 0] - np.interp(np.atleast_2d(p)[:, 1], stem[:, 1], stem[:, 0]), np.atleast_2d(p)[:, 2] - np.interp(np.atleast_2d(p)[:, 1], stem[:, 1], stem[:, 2])) / r0 - .75) / .7, 0, 1))
        tube(s, line, min(thick * 1.45, inside), thick * (.07 if fine else .34), 7 if near else 4, fold, power=.75, **wood)
        arms.append((line, min(thick * 1.45, inside) + (thick * .34 - min(thick * 1.45, inside)) * np.linspace(0, 1, len(line)) ** .75))
    trunk(s, stem, r0, near, random.Random(seed + 7), bright(.74), arms, end=end_, power=taper, hollow=d.get('hollow'), reach_=d.get('roots', 1.0))
    limbs.append((stem[len(stem) // 2:], inner))
    for line, g in limbs:
        for c, r in g:
            a = line[max(1, len(line) // 3):][np.linalg.norm(line[max(1, len(line) // 3):] - c, axis=1).argmin()]
            if near:
                b = bough(a, c + (unit(c * [1, 0, 1] + [1e-3, 0, 0]) * r * .35 if fine else 0) - np.array([0, r * (.05 if fine else .22), 0]), q1, 4, .08, .09 if fine else .045)
                if fine:
                    b = soft(b, 11, 10)
                tube(s, b, r0 * (.24 if fine else .22), r0 * (.02 if fine else .05), 5 if fine else 4, .62, **wood)
                for j in range(9 if fine else 3):  # twigs into the cloud
                    e = c - [0, r * .2, 0] + unit([q1.gauss(0, 1), q1.uniform(-.2, .3), q1.gauss(0, 1)]) * r * (.98 if fine else .60) * np.array([1, flat, 1])
                    tube(s, [b[len(b) // 2], (b[len(b) // 2] + e) / 2 + [0, .05, 0], e], r0 * (.060 if fine else .075), r0 * .010, 3, .52 if fine else .62, **wood)
            else:
                tube(s, [a, c], r0 * .27, r0 * .10, 3, .62, **wood)
    # leaves: twigs of modelled leaves (leaves_town.py) round every cloud, single leaves where its outline shows
    q2 = random.Random(seed + 2)
    room = ((5980 if near else 1490) - sum(len(f) for f in s.f)) // 2
    room = int(room * .82) if near else room  # (more would only cover the gaps)
    size = SPRIG_WIDE if near else SPRIG_WIDE * 1.42
    loose = int(room * .17) if near else 0
    weight = sum(r ** 1.8 for _, r in clouds)
    light_at = crown_light(clouds, open_, k, flat)
    if near:
        foot(s, r0, seed, size, q2)
    if 'twigs' in d:
        oak_twigs(s, clouds + sprays, seed, d, near, flat, light_at)
        return s
    for kind, total in (('sprig', room - loose), ('leaf', loose)):
        left = total
        for ci, (c, r) in enumerate(clouds):
            many = min(left, math.ceil(total * r ** 1.8 / weight))
            left -= many
            along = unit(c * [1, 0, 1] + [.01, 0, 0])
            for i in range(many):
                y = 1 - 1.62 * (i + .5) / many if kind == 'sprig' else .35 - 1.0 * (i + .5) / many
                a = i * 2.39996 + ci
                w = np.array([math.cos(a) * math.sqrt(max(0, 1 - y * y)), y, math.sin(a) * math.sqrt(max(0, 1 - y * y))])
                bump = 1 + .16 * math.sin(a * 3 + ci) * math.sin(y * 5 + ci * 2)  # no smooth balls
                deep = q2.uniform(1.0, 1.13) if kind == 'leaf' else q2.choices((q2.uniform(.84, 1.04), q2.uniform(1.04, 1.16) / max(bump, 1), q2.uniform(.42, .78)), (.58, .17, .25))[0]
                if kind == 'leaf':
                    deep = min(deep, .97 / bump) * (.93 if y > .8 else 1)  # a single leaf still hangs on something
                elif y > .72:
                    deep = min(deep, .98)
                v = unit(w * np.array([1, 1 / flat, 1]))
                p = c + (w + along * (w @ along) * .42) * np.array([1, flat, 1]) * r * bump * deep - v * size * (.30 if kind == 'sprig' else 0)
                out = unit(p - np.array([0, h * .45, 0]))
                goes = unit(v * .9 + out * .7 + np.array([q2.gauss(0, .35), q2.gauss(-.28, .30), q2.gauss(0, .35)]))
                face = unit(v * .55 + np.array([0, .50, 0]) + np.array([q2.gauss(0, .62), q2.gauss(0, .40), q2.gauss(0, .62)]) + CAM * (.8 if y > .5 else 0))
                light = light_at(p + v * .1, c, r, v) * q2.uniform(.92, 1.06) * (.16 + .84 * np.clip((deep - .50) / .48, 0, 1) ** 1.2)
                tint = np.array([light if near else min(1, light * 1.30 + .05), np.clip(.5 + (ci * .618 % 1 - .5) * .22 + q2.gauss(0, .08) + .48 * (light - .62) + .30 * (deep - .95) + (0 if near else .16), 0, 1), q2.uniform(.86, 1.0)])
                if kind == 'leaf':
                    sprig(s, p, size * q2.uniform(.46, .58), face, goes, tint, q2.choice((3, 6)), q2)
                else:
                    sprig(s, p, size * q2.uniform(.88, 1.16), face, goes, tint, (q2.choice((0, 0, 0, 1, 2, 4, 4, 5)) if near else q2.choice((7, 8))), q2)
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


def palm(seed, d, level):
    """A date palm, after the owner's two grey models ("Palm Tree 1" and "Palm Tree 2"): a trunk rough with the feet of old leaves, long feathered leaves that rise, arch over and
    hang, the oldest dry against the trunk, and amber dates. Every leaflet is modelled; none is a picture."""
    s, q, near = Shape(), random.Random(seed), level == 0
    h, r0, long = d['h'], d['trunk'], d['leaf']
    PETAL = 54
    t = np.linspace(0, 1, 15 if near else 7)
    lean = np.array(d['lean'], float)
    stem = np.stack([lean[0] * t ** 2 + .05 * np.sin(t * 7), -.12 + (h + .12) * t, lean[1] * t ** 2 + .05 * np.sin(t * 5 + 1)], 1)
    dark = lambda p: .42 + .50 * np.clip(np.atleast_2d(p)[:, 1] / .5, 0, 1) - .30 * np.clip((np.atleast_2d(p)[:, 1] - h * .80) / (h * .2), 0, 1)
    tube(s, stem, r0 * 1.10, r0 * .86, 9 if near else 6, dark, (1.75, 1.60, 1.45), layer=BARK, power=.8, root=.34)
    at_ = lambda u: np.array([np.interp(u, t, stem[:, k]) for k in range(3)])
    top = at_(1.0)
    # the feet of old leaves, in spirals: each a wedge that stands off the trunk
    rows, each = (int(h / .115), 8) if near else (int(h / .30), 5)
    P, N, C, F = [], [], [], []
    for i in range(rows):
        u = (i + .5) / rows
        c, r = at_(u), r0 * (1.10 - .24 * u ** .8) * (1 + .34 * math.exp(-u * h / .28) * .5)
        for j in range(each):
            a = (j + .5 * (i % 2) + .10 * i) * math.tau / each + q.uniform(-.08, .08)
            o, e = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            wide, tall, off = math.pi * r / each * 1.02, h / rows * (1.55 if near else 1.35) * q.uniform(.85, 1.2), r * q.uniform(.20, .38) * (1 + .7 * u ** 4)
            b = c + o * r * .93
            k = len(P)
            P += [b - e * wide, b + e * wide, b + o * off + [0, tall, 0]]
            N += [unit(o - e * .7 + [0, -.1, 0]), unit(o + e * .7 + [0, -.1, 0]), unit(o + [0, .9, 0])]
            g = q.uniform(.75, 1.18) * float(dark(c)[0]) * 1.05
            C += [(.075 * g, .050 * g, .032 * g, PETAL)] * 2 + [(.330 * g, .250 * g, .165 * g, PETAL)]
            F.append((k, k + 2, k + 1))
    s.add(P, N, np.zeros((len(P), 2)), (0, 0), C, F)
    # the leaves
    count, pairs, steps = d['leaves'], (27 if near else 15), (7 if near else 4)
    P, N, C, F = [], [], [], []
    for i in range(count):
        old = (i + .5) / count  # 0: the youngest, upright in the middle; 1: the oldest, dry and hanging
        a = i * 2.39996 + q.uniform(-.12, .12)
        o = np.array([math.cos(a), 0, math.sin(a)])
        rise = 1.42 - 2.05 * old ** .95 + q.uniform(-.10, .10)
        L = long * (.62 + .48 * math.sin(math.pi * min(1, .12 + .80 * old)) ** .8) * q.uniform(.92, 1.08) * (.74 if old > .88 else 1)
        bend = (1.05 + .55 * math.sin(math.pi * old)) * q.uniform(.85, 1.15) if old < .85 else .55
        u = np.linspace(0, 1, 25)
        pitch = np.maximum(rise - bend * u ** 1.25, -1.45)
        twist = q.uniform(-.5, .5) * .5
        go = np.cos(pitch)[:, None] * o + np.sin(pitch)[:, None] * [0, 1, 0]
        run = top + [0, -.10 + .10 * (1 - old), 0] + o * r0 * .5 + np.concatenate([np.zeros((1, 3)), np.cumsum((go[1:] + go[:-1]) / 2 * L / 24, 0)])
        side0 = np.cross([0, 1, 0], o)
        dry = np.clip((old - .80) / .12, 0, 1)
        green = np.array([.085, .165, .034]) * (1 - old) + np.array([.120, .150, .040]) * old
        body = (green * (1 - dry) + np.array([.215, .130, .055]) * dry) * q.uniform(.88, 1.14)
        tip = np.array([.250, .310, .075]) * (1 - dry) + np.array([.330, .215, .100]) * dry
        lit = lambda x: np.clip(.34 + 1.05 * x, 0, 1) * (1 - .30 * old)
        # its rib
        k = len(P)
        for m in range(steps + 1):
            x = m / steps
            p, g = (np.array([np.interp(x, u, v[:, c]) for c in range(3)]) for v in (run, go))
            w = .034 * (1 - .82 * x) * (1 if near else 1.25)
            up = np.cross(g, side0) * -1
            up = up if up[1] > 0 or old > .8 else -up
            P += [p - side0 * w, p + side0 * w]
            N += [unit(up - side0 * .5), unit(up + side0 * .5)]
            rib = (np.array([.300, .270, .110]) * (1 - dry) + np.array([.30, .20, .10]) * dry) * lit(x)
            C += [(*rib, PETAL)] * 2
            if m:
                F += [(k + 2 * m - 2, k + 2 * m, k + 2 * m - 1), (k + 2 * m - 1, k + 2 * m, k + 2 * m + 1)]
        # its leaflets
        for m in range(pairs):
            x = .13 + .87 * (m + .5) / pairs
            p, g = (np.array([np.interp(x, u, v[:, c]) for c in range(3)]) for v in (run, go))
            up = unit(np.cross(side0, g))
            up = up if up[1] > 0 else -up
            for sgn in (-1, 1):
                l = L * .235 * math.sin(math.pi * (.13 + .80 * x)) ** .62 * q.uniform(.86, 1.12)
                f = .42 + .75 * x + q.uniform(-.09, .09)
                w = unit(side0 * sgn * math.cos(f) + g * math.sin(f) + up * (.42 - .30 * old + q.uniform(-.10, .10)) + up * twist * sgn * .4)
                fall = np.array([0, -1, 0]) * l * (.16 + .22 * old + .25 * dry)
                wide = L * (.0150 if near else .0235) * (1 - .35 * x)
                n = unit(up + w * .35 + np.array([0, .45, 0]) + o * .25)
                b0, b1, tone = p - g * wide, p + g * wide, q.uniform(.80, 1.18) * lit(x)
                c0, c1 = body * tone * .62, (body * .45 + tip * .55) * tone
                k = len(P)
                if near:
                    mid = p + w * l * .55 + fall * .30
                    P += [b0, b1, mid - g * wide * .95, mid + g * wide * .95, p + w * l + fall]
                    N += [n, n, n, n, unit(n + w * .5)]
                    C += [(*c0, PETAL)] * 2 + [(*(body * tone), PETAL)] * 2 + [(*c1, PETAL)]
                    F += [(k, k + 2, k + 1), (k + 1, k + 2, k + 3), (k + 2, k + 4, k + 3)]
                else:
                    P += [b0, b1, p + w * l * 1.02 + fall]
                    N += [n, n, unit(n + w * .5)]
                    C += [(*c0, PETAL)] * 2 + [(*c1, PETAL)]
                    F += [(k, k + 2, k + 1)]
    s.add(P, N, np.zeros((len(P), 2)), (0, 0), C, F)
    # its dates: strings that hang out of the crown, thick with fruit
    P, N, C, F = [], [], [], []
    for i in range(d['dates']):
        a = math.pi / 4 + (i - (d['dates'] - 1) / 2) * .95 + q.uniform(-.15, .15)  # (where the camera sees them)
        o = np.array([math.cos(a), 0, math.sin(a)])
        for j in range(22 if near else 7):
            u, b = q.random() ** .8, q.uniform(0, math.tau)
            c = top + o * (r0 + .16 + .16 * u) + [0, -.12 - .50 * u, 0] + np.array([math.cos(b), 0, math.sin(b)]) * (.045 + .075 * u) * q.uniform(.5, 1.2)
            r = q.uniform(.030, .042) * (1 if near else 1.9)
            k = len(P)
            P += [c + [r, 0, 0], c + [0, 0, r], c - [r, 0, 0], c - [0, 0, r], c + [0, r * 1.3, 0], c - [0, r * 1.3, 0]]
            N += [[1, 0, 0], [0, 0, 1], [-1, 0, 0], [0, 0, -1], [0, 1, 0], [0, -1, 0]]
            col = np.array([.400, .165, .030]) * q.uniform(.55, 1.1) * (.55 + .45 * u)
            C += [(*col, PETAL)] * 6
            for e in range(4):
                g = (e + 1) % 4
                F += [(k + e, k + 4, k + g), (k + e, k + g, k + 5)]
    if P:
        s.add(P, N, np.zeros((len(P), 2)), (0, 0), C, F)
    return s


OAKS = {  # clouds: rings of (how many, on how many places, height share, distance share, radius)
    'tr_oak_a': (84, dict(h=7.4, bare=2.2, wide=3.1, trunk=.36, leaf=.92, clouds=((6, 7, .59, .80, .84), (2, 2, .65, .16, .92), (5, 5, .72, .62, 1.04), (4, 4, .87, .34, 1.02), (1, 1, .99, .04, 1.0)))),
    'tr_oak_b': (46, dict(h=5.3, bare=1.7, wide=2.05, trunk=.22, leaf=.80, clouds=((5, 6, .59, .78, .90), (2, 2, .65, .16, .92), (4, 4, .72, .60, 1.10), (3, 3, .88, .32, 1.06), (1, 1, 1.0, .04, 1.0)))),
}


# the old one that stands alone deep in a wood (S4-01): hollow, its limbs as thick as other trees
GIANT = (91, dict(h=10.6, bare=3.0, wide=5.0, trunk=.98, leaf=.92, twigs=8600, roots=.80, hollow=(math.pi / 4 + .10, 1.30, .46, .78),
                  clouds=((8, 9, .50, .86, .50), (4, 6, .58, .50, .46), (8, 9, .68, .80, .54), (6, 7, .80, .54, .58), (4, 5, .91, .30, .56), (1, 1, 1.0, .04, .52))))


KINDS = {
    'tr_birch_a': (birch, 34, dict(h=8.0, wide=1.55, trunk=.128, bare=.27, limbs=34, twigs=8.6)),
    'tr_birch_b': (birch, 32, dict(h=5.9, wide=1.24, trunk=.098, bare=.27, limbs=24, twigs=8.4, hang=.85)),
    'tr_pine_a': (pine, 73, dict(h=8.0, wide=2.75, trunk=.158, bare=.23, boughs=36, brush=7.0)),
    'tr_pine_b': (pine, 72, dict(h=5.6, wide=2.0, trunk=.118, bare=.23, boughs=28, brush=7.2, needles=.88)),
    'tr_oak_a': (oak, 85, dict(OAKS['tr_oak_a'][1], trunk=.42, twigs=5000, clouds=((7, 8, .555, .84, .60), (3, 5, .65, .42, .52), (6, 7, .725, .74, .66), (4, 4, .855, .46, .74), (1, 1, .955, .06, .74)))),
    'tr_oak_b': (oak, 46, dict(OAKS['tr_oak_b'][1], trunk=.255, twigs=3100, clouds=((6, 7, .58, .82, .78), (2, 2, .65, .22, .84), (5, 5, .74, .62, .92), (3, 3, .88, .34, .94), (1, 1, 1.0, .05, .9)))),  # willow: which way it leans, how many twigs hang
    'tr_willow_a': (willow, 64, dict(h=7.3, wide=2.40, trunk=.285, lean=2.6, strands=1350)),
    'tr_willow_b': (willow, 68, dict(h=5.0, wide=1.8, trunk=.21, lean=5.6, strands=940)),
}


# young and old ones of the four kinds (S4-02). On the sheet of far cards they use the picture of the grown tree named last (its shadow is all that is seen of it).
AGES = {
    'tr_oak_young': (oak, 141, dict(h=3.1, bare=1.0, wide=1.10, trunk=.075, leaf=.80, twigs=1250, roots=.5,
                                    clouds=((4, 5, .52, .70, .74), (3, 4, .72, .58, .84), (1, 1, .95, .06, .90))), 'tr_oak_b'),
    'tr_oak_old': (oak, 97, dict(h=8.3, bare=2.4, wide=4.0, trunk=.64, leaf=.95, twigs=5350, roots=.85, hollow=(math.pi / 4 + .25, 1.05, .34, .60),
                                 clouds=((6, 9, .50, .88, .54), (3, 6, .60, .50, .48), (5, 8, .70, .80, .58), (4, 7, .83, .50, .62), (2, 4, .94, .22, .56))), 'tr_oak_a'),
    'tr_birch_young': (birch, 131, dict(h=3.5, wide=.74, trunk=.046, bare=.16, limbs=15, twigs=8.6, hang=.62), 'tr_birch_b'),
    'tr_birch_old': (birch, 136, dict(h=9.3, wide=2.05, trunk=.200, bare=.36, limbs=36, twigs=7.4, hang=1.30), 'tr_birch_a'),
    'tr_pine_young': (pine, 171, dict(h=2.7, wide=1.05, trunk=.050, bare=.07, boughs=17, brush=7.6, needles=.72), 'tr_pine_b'),
    'tr_pine_old': (pine, 176, dict(h=9.4, wide=3.15, trunk=.245, bare=.46, boughs=30, brush=6.8), 'tr_pine_a'),
    'tr_willow_young': (willow, 161, dict(h=2.8, wide=1.0, trunk=.072, lean=1.2, strands=330), 'tr_willow_b'),
    'tr_willow_old': (willow, 167, dict(h=7.4, wide=3.0, trunk=.450, lean=4.1, strands=1440), 'tr_willow_a'),
}


PALMS = {'tr_palm_a': (120, dict(h=4.7, trunk=.185, lean=(.25, -.15), leaf=2.35, leaves=34, dates=3)), 'tr_palm_b': (121, dict(h=3.5, trunk=.170, lean=(-.95, .55), leaf=2.15, leaves=30, dates=2))}


SPRUCES = {  # beside the others: they have their own picture and their own shader, and no place on the sheet of far cards (--only=tr_spruce_a makes one)
    'tr_spruce_a': (91, dict(h=7.0, wide=1.72, trunk=.13, branches=294, far=158, tiers=15)),
}


def spruces(names, where=None):
    for i in names:
        seed, d = SPRUCES[i]
        m = {i + ('_l%d' % k if k else ''): spruce(seed, d, k).done() for k in (0, 1)}
        glb(os.path.join(where or OUT, i + '.glb'), m)
        size = m[i][0].max(0) - m[i][0].min(0)
        print('PIECE', i, [round(float(v), 2) for v in size], [len(v[5]) for v in m.values()], flush=True)


def all_pieces():
    out = {}
    for i, (seed, d) in OAKS.items():
        out[i] = (lambda lv, s=seed, e=d: oak(s, e, lv), dict(kind='oak', trunk=d['trunk'], crown=[d['bare'], d['wide']]))
    for i, (make, seed, d) in KINDS.items():
        out[i] = (lambda lv, m=make, s=seed, e=d: m(s, e, lv), dict(kind=make.__name__, trunk=d['trunk'], crown=[d.get('bare', .3) * d['h'], d['wide']]))
    for j, f in enumerate(('straight', 'corner', 'end')):
        out['tr_hedge' + ('' if f == 'straight' else '_' + f)] = (lambda lv, f=f, j=j: hedge(f, 61 + j, lv), dict(kind='hedge'))
    out['tr_bush_hazel'] = (lambda lv: bush('hazel', 71, lv), dict(kind='bush'))
    out['tr_bush_rose'] = (lambda lv: bush('rose', 74, lv), dict(kind='bush'))
    seed, d = GIANT  # (last: the others keep their places on the sheet of far cards)
    out['tr_oak_giant'] = (lambda lv: oak(seed, d, lv), dict(kind='giant', trunk=d['trunk'], crown=[d['bare'], d['wide']]))
    for i, (seed, d) in PALMS.items():
        out[i] = (lambda lv, s=seed, e=d: palm(s, e, lv), dict(kind='palm', trunk=d['trunk'], crown=[d['h'], d['leaf']]))
    for i, (make, seed, d, card) in AGES.items():
        out[i] = (lambda lv, m=make, s=seed, e=d: m(s, e, lv), dict(kind=make.__name__, trunk=d['trunk'], crown=[d['bare'] * (1 if make is oak else d['h']) if 'bare' in d else .3 * d['h'], d['wide']], card=card))
    return out


# ------------------------------------------------------------------------------------------------------- the far card's picture

@functools.lru_cache(None)
def STRANDS_():
    a = np.asarray(Image.open(os.path.join(OUT, 'tr_strands.png')).convert('RGBA'), float) / 255
    a[..., :3] = np.where(a[..., :3] < .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
    return a


@functools.lru_cache(None)
def SPRIGS():
    a, b = (np.asarray(Image.open(os.path.join(OUT, f)).convert('RGBA'), float) / 255 for f in ('tr_sprigs.png', 'tr_sprigs_nrm.png'))
    a[..., :3] = np.where(a[..., :3] < .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
    return a, b


def BARK_AT(u, layer):
    """The bark of layer 59, 58 or 57 where the picture is laid."""
    b = BARKS()
    n = b.shape[1]
    return b[((3 if layer == WILLOW_BARK else OAK_BARK - layer) * n + 16 + (u[..., 1] % 1) * 480).astype(int), (u[..., 0] * n).astype(int) % n]


@functools.lru_cache(None)
def BARKS():
    a = [np.asarray(Image.open(os.path.join(OUT, f)).convert('RGB'), float) / 255 for f in ('tr_bark.png', 'tr_bark_nrm.png')]
    return np.where(a[0] < .04045, a[0] / 12.92, ((a[0] + .055) / 1.055) ** 2.4) * a[1][..., 2:]


def sprig_colour(leaf, tint):
    """The same as in leaf.gdshader: light in the crown, hue, brightness."""  # (without the green of the single tree)
    return leaf * (np.array([.62, .82, 1.30]) + np.array([.56, .20, -.38]) * tint[..., 1:2]) * tint[..., 2:3] * (.21 + 1.22 * np.maximum(tint[..., :1], 0) ** 1.4)


def looks(m, sheet, bark, n, side=False):
    """The piece as the game's camera sees it, without light: colour (linear), the way it faces, shape; and what part of the world the picture shows."""
    ahead = unit(CAM * [1, 0, 1])
    p, nr, uv, _, c, f = spread(m, ahead if side else None)
    X, Y, Z = (p @ RIGHT, p[:, 1], p @ ahead) if side else (p @ RIGHT, p @ UP, p @ CAM)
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
        if layer == SPRIG:
            s, e = (v[np.clip((u[..., 1] * v.shape[0]).astype(int), 0, v.shape[0] - 1), np.clip((u[..., 0] * v.shape[1]).astype(int), 0, v.shape[1] - 1)] for v in SPRIGS())
            on &= s[..., 3] > .45
            tint = sprig_colour(s[..., :3], tint)
            nn = nn + ((e[..., :1] * 2 - 1) * RIGHT + (e[..., 1:2] * 2 - 1) * UP) * .5
        elif layer == STRAND:
            s = STRANDS_()[np.clip((u[..., 1] * 1024).astype(int), 0, 1023), np.clip((u[..., 0] * 2048).astype(int), 0, 2047)]
            on &= s[..., 3] > .40
            tint = sprig_colour(s[..., :3], tint) * ((.66, .80, .62) if uv[t[0], 0] * 16 < 5 else 1)
        elif layer in (CLUMP, TUFT):
            s = sheet[np.clip((u[..., 1] * sh).astype(int), 0, sh - 1), np.clip((u[..., 0] * sw).astype(int), 0, sw - 1)]
            on &= s[..., 3] > .45
            tint = tint * s[..., 2:3]
            nn = nn + ((s[..., :1] * 2 - 1) * RIGHT + (s[..., 1:2] * 2 - 1) * UP) * .5
        else:
            tint = tint * (BARK_AT(u, layer) * ((.72, .86, 1.30) if layer == OAK_BARK else 1) if layer in (OAK_BARK, PINE_BARK, BIRCH_BARK, WILLOW_BARK) else np.array(bark[int(layer)]))
            if layer not in (OAK_BARK, PINE_BARK, BIRCH_BARK, WILLOW_BARK):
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
MEAN = {BARK: (.105, .075, .052), OAK_BARK: (.078, .062, .047), LEAVES: (.16, .20, .07), 54: (1, 1, 1)}


def main():
    args = dict((a[2:].split('=') + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--') and a != '--')
    os.makedirs(OUT, exist_ok=True)
    only = args.get('only', '').split(',') if 'only' in args else list(SPRUCES)
    spruces([i for i in SPRUCES if i in only], args.get('out'))
    if 'only' in args and not set(only) - set(SPRUCES):
        return
    names = [i for i in all_pieces() if 'only' not in args or i in args['only'].split(',')]
    places = [i for i in all_pieces() if i not in AGES]
    places += [i for i in AGES]
    at = lambda i: places.index(AGES[i][3] if i in AGES else i)
    work = lambda each: (s := leaf_picture(each), j := [(at(i), i, s) for i in names], list(each(one, j)))
    if 'bpy' in sys.modules:  # (Blender's own Python cannot start itself again)
        sheet, jobs, made = work(map)
    else:
        with multiprocessing.Pool() as pool:
            sheet, jobs, made = work(lambda f, x: pool.map(f, x, 1))
    png(os.path.join(OUT, 'tr_leaves.png'), sheet)
    path, N = os.path.join(REPO, 'data', 'world3d', 'pieces', 'trees_town.json'), 256
    if 'only' in args and 'add' in args:  # these take their places on the far cards and in the list, the others stay as they are
        for name, end in (('tr_cards.png', 0), ('tr_cards_nrm.png', 1)):
            old = np.array(Image.open(os.path.join(OUT, name)))
            for (k, i, _), m in zip(jobs, made):
                if i in AGES:
                    continue
                old[k // 4 * N:k // 4 * N + N, k % 4 * N:k % 4 * N + N] = np.clip(np.round(m[end] * 255), 0, 255).astype(np.uint8)
            Image.fromarray(old).save(os.path.join(OUT, name))
        rows = [r.rstrip(',') for r in open(path).read().splitlines()[1:-1] if r.split('"')[1] not in names]
        rows += ['\t%s: %s' % (json.dumps(i), json.dumps(m[2])) for (_, i, _), m in zip(jobs, made)]
        open(path, 'w', newline='\n').write('{\n' + ',\n'.join(rows) + '\n}\n')
    if 'only' in args:  # to try something: the far cards and the list stay as they are
        return
    colour, faces = np.zeros((4 * N, 4 * N, 4)), np.zeros((4 * N, 4 * N, 3)) + (.5, 1, .5)
    for (k, i, _), (c, n, _) in zip(jobs, made):
        if i in AGES:
            continue
        colour[k // 4 * N:k // 4 * N + N, k % 4 * N:k % 4 * N + N] = c
        faces[k // 4 * N:k // 4 * N + N, k % 4 * N:k % 4 * N + N] = n
    png(os.path.join(OUT, 'tr_cards.png'), colour)
    png(os.path.join(OUT, 'tr_cards_nrm.png'), faces)
    with open(os.path.join(REPO, 'data', 'world3d', 'pieces', 'trees_town.json'), 'w', newline='\n') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(i), json.dumps(m[2])) for (_, i, _), m in zip(jobs, made)) + '\n}\n')


if __name__ == '__main__':
    main()
