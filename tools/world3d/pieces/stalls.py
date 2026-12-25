"""The market stalls (S2-11): the owner's empty stalls, what lies on them, and what stands round them, as separate pieces, so that one stall can be
empty, full or without a roof, and the hero's own flies two flags.

  python tools/world3d/pieces/market_paint.py          the picture of the wares, first
  w3 blender tools/world3d/pieces/stalls.py            writes build/world3d/pieces/stalls.blend and its lines in data/world3d/pieces/street.json
  then bake_piece.py on it, out to assets/world3d/pieces

  st_stall         the stall with the striped roof, empty         st_stall_open         the one without a roof, empty
  st_stall_goods   arms, armour and food for the first            st_stall_open_goods   the same for the second
  st_stall_stores  open barrels and crates round either           st_stall_flags        the hero's two flags, for the ridge of the first

Weapons, shields and armour are the heroes' own (armour_in.py says which tier): when their models change, run it first, then these.
Everything here is in the game's axes: x to the east, h up, z towards the street.
"""
import bpy, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import numpy as np
from mathutils import Matrix, Vector
import street
from street import old, barrel, box, c, dice, rod, surface, turned, disc
from setkit.core import BUILD, PARTS, R, add, build, material, part
from setkit import core, models
from market_paint import TILES, LAYER, OWN, WARES

TAU = math.tau


def stuff(tint=1.0):
    t = tint if isinstance(tint, tuple) else (round(tint, 2),) * 3
    return material('goods_%02x%02x%02x' % tuple(int(min(v, 2) * 127) for v in t), LAYER, t, 'models_big', 4, .6)


def rect(name):
    """A tile's place in the picture as u, v, width, height (v upwards), a little inside its edge."""
    x, y, w, h = TILES[name] if name in TILES else (*OWN[name][1:], 256, 256)
    e = 1.5
    return (x + e) / 1024, 1 - (y + h - e) / 1024, (w - 2 * e) / 1024, (h - 2 * e) / 1024


def turn(yaw=0, pitch=0, roll=0):
    """Degrees: roll round the length (z), then pitch (x), then yaw from above."""
    return np.array(Matrix.Rotation(math.radians(yaw), 3, 'Y') @ Matrix.Rotation(math.radians(pitch), 3, 'X') @ Matrix.Rotation(math.radians(roll), 3, 'Z'))


class Thing:
    """Points, faces and their place in a tile (0..1); put() sets it down."""
    def __init__(self):
        self.v, self.f, self.uv, self.n = [], [], [], 0

    def add(self, v, f, uv, tile):
        a, b, w, h = rect(tile) if tile else (0, 0, 1, 1)
        self.v.append(np.asarray(v, float))
        self.f += [[i + self.n for i in q] for q in f]
        self.uv += [(a + min(max(p, 0), 1) * w, b + min(max(q, 0), 1) * h) for p, q in uv]
        self.n += len(v)
        return self

    def both(self, v, f, uv, tile):
        """A thin thing, seen from both sides."""
        self.add(v, f, uv, tile)
        back, at = [], 0
        for q in f:
            back += uv[at:at + len(q)][::-1]
            at += len(q)
        return self.add(v, [q[::-1] for q in f], back, tile)

    def put(self, x, h, z, rot=None, size=1.0, tint=None, smooth=True):
        v = np.concatenate(self.v) * size
        if rot is not None:
            v = v @ np.asarray(rot).T
        add(v + np.array((x, h, z)), self.f, self.uv, stuff(tint if tint is not None else 1 + R.choice((-.12, -.06, 0, .05))), smooth)


def round_(t, prof, seg, tile, wob=None, sx=1.0, sz=1.0, u0=0.0, u1=1.0, whole=True):
    """A turned skin: prof = (radius, height, v). wob(a, k) -> how far out. Its seam has two rows of points."""
    v = []
    for k, (r, h, _) in enumerate(prof):
        for i in range(seg + 1):
            a = i / seg * TAU
            q = r * (wob(a, k) if wob else 1)
            v.append((math.cos(a) * q * sx, h, -math.sin(a) * q * sz))
    f, uv = [], []
    u = lambda i: u0 + (u1 - u0) * i / seg
    for k in range(len(prof) - 1):
        for i in range(seg):
            a, b = k * (seg + 1) + i, (k + 1) * (seg + 1) + i
            q = [(a, u(i), prof[k][2]), (a + 1, u(i + 1), prof[k][2]), (b + 1, u(i + 1), prof[k + 1][2]), (b, u(i), prof[k + 1][2])]
            if prof[k][0] < 1e-4:
                q = q[1:]
            elif prof[k + 1][0] < 1e-4:
                q = q[:3]
            f.append([p[0] for p in q])
            uv += [p[1:] for p in q]
    return t.add(v, f, uv, tile)


# ---- food ------------------------------------------------------------------------------------------------------------------------
def stem(t, h, r, long, lean=.3, tile='leaf'):
    v = [(math.cos(a) * r, h, -math.sin(a) * r) for a in (0, TAU / 3, 2 * TAU / 3)] + [(lean * long, h + long, 0)]
    return t.add(v, [[0, 1, 3], [1, 2, 3], [2, 0, 3]], [(.4, .1), (.5, .1), (.45, .6)] * 3, tile)


def apple(tile='apple'):
    t = round_(Thing(), [(0, .004, 0), (.028, 0, .08), (.047, .026, .35), (.049, .052, .62), (.032, .078, .88), (0, .066, 1)], 8, tile)
    return stem(t, .066, .005, .030)


def onion():
    return round_(Thing(), [(0, 0, 0), (.026, .004, .08), (.050, .030, .35), (.042, .062, .68), (.014, .084, .88), (.006, .118, 1), (0, .120, 1)], 9, 'onion')


def potato():
    j = [R.uniform(.88, 1.12) for _ in range(8)]
    return round_(Thing(), [(0, -.058, 0), (.030, -.044, .15), (.041, -.010, .4), (.038, .026, .7), (.022, .052, .9), (0, .060, 1)], 8, 'potato', lambda a, k: j[int(a / TAU * 8) % 8], sz=.82)


def cabbage():
    t = round_(Thing(), [(0, .004, 0), (.075, .022, .25), (.105, .080, .55), (.088, .140, .8), (.040, .172, .95), (0, .176, 1)], 9, 'cabbage', lambda a, k: 1 + .035 * math.cos(a * 4 + k))
    for i in range(5):  # the open leaves outside
        a, w, up = i * TAU / 5 + R.uniform(-.2, .2), .54, R.uniform(.9, 1.1)
        v, uv, f = [], [], []
        for k, (r, h) in enumerate(((.050, .006), (.112, .040), (.136, .100), (.162, .134))):
            for s in (-1, 0, 1):
                b = a + s * w * (.7, 1.25, 1.2, .72)[k]
                q = r + (.010 * math.cos(s * 9 + i) if k == 3 else 0) - .010 * (s == 0)
                v.append((math.cos(b) * q, h * up - .012 * abs(s) * k, -math.sin(b) * q))
        for k in range(3):
            for s in range(2):
                q = [(k, s), (k, s + 1), (k + 1, s + 1), (k + 1, s)]
                f.append([y * 3 + x for y, x in q])
                uv += [((i % 4 + x / 2 * .96 + .02) / 4, y / 3) for y, x in q]
        t.both(v, f, uv, 'cabbage')
    return t


def leaves(t, h, n, long, wide, out=.6, tile='leaf'):
    for i in range(n):
        a = i * TAU / n + .4
        d, s = np.array((math.cos(a), 0, math.sin(a))), np.array((-math.sin(a), 0, math.cos(a)))
        up = np.array((0, 1., 0))
        p = [up * h, up * (h + long * .55) + d * long * .22 * out, up * (h + long * .9) + d * long * out]
        v = [p[0] - s * wide * .15, p[0] + s * wide * .15, p[1] - s * wide * .5, p[1] + s * wide * .5, p[2]]
        t.both(v, [[0, 1, 3, 2], [2, 3, 4]], [(.42, 0), (.58, 0), (1, .5), (0, .5), (0, .5), (1, .5), (.5, 1)], tile)
    return t


def carrot():
    k = R.uniform(.9, 1.15)  # the tip at 0, the crown up
    t = round_(Thing(), [(0, 0, 0), (.010, .035, .2), (.018, .100 * k, .6), (.025, .165 * k, .93), (.012, .176 * k, 1), (0, .174 * k, 1)], 6, 'carrot')
    return leaves(t, .172 * k, 3, .085, .030, .35)


def pumpkin():
    prof = [(0, .020, 0), (.085, 0, .06), (.165, .045, .3), (.182, .105, .52), (.150, .170, .78), (.060, .196, .95), (0, .176, 1)]
    return stem(round_(Thing(), prof, 18, 'pumpkin', lambda a, k: 1 - .055 * (0.5 + .5 * math.cos(a * 9))), .172, .020, .075, .5, 'sausage')


def loaf(long=.30, wide=.085):
    """Lies along x with the cut side up."""
    n, t = 7, Thing()
    prof = [(math.sin(math.pi * (.04 + .92 * k / n)) ** .42 * wide if 0 < k < n else 0, (k / n - .5) * long, k / n) for k in range(n + 1)]
    round_(t, prof, 10, 'bread', u0=0, u1=1)
    v = np.concatenate(t.v)
    # round it: cos -> across (z), sin -> up; the picture's top (u = .25) is up
    t.v = [np.stack([v[:, 1], np.maximum(-v[:, 2], -wide * .45) + wide * .45, -v[:, 0]], axis=1) @ np.diag((1, 1, 1.0))]
    return t


def fish():
    """Lies on its side, the head to +x."""
    t, rows = Thing(), [(-.150, .013, .008), (-.105, .022, .014), (-.040, .045, .026), (.030, .054, .031), (.085, .046, .029), (.125, .030, .021), (.150, .010, .009)]
    seg, v, f, uv = 8, [], [], []
    at = lambda x: (x + .165) / .330
    for x, high, thick in rows:
        for i in range(seg):
            a = i * TAU / seg
            v.append((x, thick + math.sin(a) * thick, -math.cos(a) * high))
    for k in range(len(rows) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            q = [(k, i), (k + 1, i), (k + 1, j), (k, j)]
            f.append([p * seg + m for p, m in q])
            uv += [(at(rows[p][0]), .5 + .46 * math.cos(m * TAU / seg)) for p, m in q]
    f += [[(len(rows) - 1) * seg + i for i in range(seg)]]
    uv += [(.98, .45)] * seg
    t.add(v, f, uv, 'fish')
    flat = lambda pts, tex: t.both([(x, .010, z) for x, z in pts], [list(range(len(pts)))], tex, 'fish')
    flat([(-.140, .012), (-.140, -.012), (-.205, -.062), (-.182, 0), (-.205, .062)], [(.05, .40), (.05, .62), (.0, .97), (.02, .7), (.0, .80)])
    v = [(-.02, .030, -.046), (.055, .034, -.050), (.030, .030, -.074), (-.03, .024, -.064)]
    t.both(v, [[0, 1, 2, 3]], [(.35, .9), (.55, .9), (.5, .99), (.33, .97)], 'fish')
    return t


def sausages(n=3, r=.125):
    """A string of them, laid in a bow."""
    t, seg = Thing(), 7
    for i in range(n):
        a0, a1 = math.pi * (i + .02) / n, math.pi * (i + .98) / n
        v, f, uv = [], [], []
        m = 6
        for k in range(m + 1):
            a = a0 + (a1 - a0) * k / m
            w = (.004, .019, .023, .024, .023, .019, .004)[k]
            for j in range(seg):
                b = j * TAU / seg
                q = r + math.cos(b) * w
                v.append((math.cos(a) * q, .026 + math.sin(b) * w, -math.sin(a) * q))
        for k in range(m):
            for j in range(seg):
                q = [(k, j), (k + 1, j), (k + 1, (j + 1) % seg), (k, (j + 1) % seg)]
                f.append([p * seg + s for p, s in q])
                uv += [(p / m, (s if s or j < seg - 1 else seg) / seg) for p, s in q]
        t.add(v, f, uv, 'sausage')
    return t


def cheese_wheel(cut=.17):
    """A wheel with a wedge out of it; the wedge's sides show the inside."""
    t, r, h, n = Thing(), .135, .085, 14
    a = [TAU * (cut + (1 - cut) * i / n) for i in range(n + 1)]
    rim = lambda q, y: [(math.cos(b) * q, y, -math.sin(b) * q) for b in a]
    v = rim(r * .95, 0) + rim(r, h * .18) + rim(r, h * .82) + rim(r * .94, h) + [(0, h, 0)]
    f, uv, m = [], [], n + 1
    for k in range(3):
        for i in range(n):
            f.append([k * m + i, k * m + i + 1, (k + 1) * m + i + 1, (k + 1) * m + i])
            uv += [(i / n, k / 3 * .5), ((i + 1) / n, k / 3 * .5), ((i + 1) / n, (k + 1) / 3 * .5), (i / n, (k + 1) / 3 * .5)]
    for i in range(n):
        f.append([3 * m + i, 3 * m + i + 1, 4 * m])
        uv += [(.5 + .5 * math.cos(a[i]), .5 + .5 * math.sin(a[i])), (.5 + .5 * math.cos(a[i + 1]), .5 + .5 * math.sin(a[i + 1])), (.5, .5)]
    t.add(v, f, uv, 'rind')
    for i, way in ((0, 1), (n, -1)):
        x, z = math.cos(a[i]), -math.sin(a[i])
        q = [(0, 0, 0), (x * r * .97, 0, z * r * .97), (x * r * .97, h, z * r * .97), (0, h, 0)]
        t.add(q, [[0, 1, 2, 3][::way]], [(0, 0), (.62, 0), (.62, .85), (0, .85)][::way], 'cheese')
    return t


def wedge():
    t, r, h, w = Thing(), .13, .080, .48
    p = [(0, 0)] + [(math.cos(b) * r, -math.sin(b) * r) for b in (-w, 0, w)]
    v = [(x, 0, z) for x, z in p] + [(x, h, z) for x, z in p]
    t.add([v[i] for i in (0, 1, 5, 4)], [[0, 1, 2, 3]], [(0, 0), (.6, 0), (.6, .85), (0, .85)], 'cheese')
    t.add([v[i] for i in (3, 0, 4, 7)], [[0, 1, 2, 3]], [(1, 0), (.4, 0), (.4, .85), (1, .85)], 'cheese')
    t.add([v[i] for i in (1, 2, 6, 5)], [[0, 1, 2, 3]], [(0, 0), (.2, 0), (.2, .5), (0, .5)], 'rind')
    t.add([v[i] for i in (2, 3, 7, 6)], [[0, 1, 2, 3]], [(.2, 0), (.4, 0), (.4, .5), (.2, .5)], 'rind')
    return t.add([v[i] for i in (4, 5, 6, 7)], [[0, 1, 2, 3]], [(.5, .5), (.9, .2), (1, .5), (.9, .8)], 'rind')


# ---- what food lies in -------------------------------------------------------------------------------------------------------------
def slab(t, x, h, z, sx, sy, sz, tile='plank', long='x'):
    """A board: middle, size; the grain along `long`."""
    a = np.array([(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float) * (sx / 2, sy / 2, sz / 2) + (x, h, z)
    o = R.random() * .5
    for q, (p, w) in (((1, 5, 7, 3), (0, 1)), ((4, 0, 2, 6), (0, 1)), ((5, 4, 6, 7), (2, 1)), ((0, 1, 3, 2), (2, 1)), ((3, 7, 6, 2), (0, 2)), ((4, 5, 1, 0), (0, 2))):
        s = [a[i] - (x, h, z) for i in q]
        g = (lambda e: (e[w], e[p])) if long == 'xyz'[p] else (lambda e: (e[p], e[w]))
        t.add([a[i] for i in q], [[0, 1, 2, 3]], [(o + .25 + g(e)[0] * .8, .5 + g(e)[1] * 1.2) for e in s], tile)
    return t


def tray(w=.44, d=.32, h=.055):
    t, b = Thing(), .016
    slab(t, 0, b / 2, 0, w, b, d)
    for s in (-1, 1):
        slab(t, 0, h / 2, s * (d - b) / 2, w, h, b)
        slab(t, s * (w - b) / 2, h / 2, 0, b, h, d - 2 * b, long='z')
    return t


def basket(r=.16, h=.12):
    t = round_(Thing(), [(0, .005, 0), (r * .80, 0, 0), (r * .93, h * .5, .5), (r, h, 1), (r * 1.05, h * 1.05, .9), (r * .94, h * 1.05, .7), (r * .86, h * .5, .2), (0, h * .45, 0)], 14, 'wicker')
    return t


def cloth_on(w, d, drop=.0):
    """A cloth lying on a table, with small folds; drop: how far it hangs over the front."""
    t, n, m = Thing(), 9, 7
    rows = [(-d / 2 + d * k / (m - 1), .006) for k in range(m)] + ([(d / 2 + .012, -drop * .45), (d / 2 + .016, -drop)] if drop else [])
    long, v, f, uv = [0], [], [], []
    for (z0, h0), (z1, h1) in zip(rows, rows[1:]):
        long.append(long[-1] + math.hypot(z1 - z0, h1 - h0))
    for k, (z, h) in enumerate(rows):
        for i in range(n):
            x = (i / (n - 1) - .5) * w
            fold = .010 * max(0, math.sin(i * 2.3 + k * .9)) if k < m else 0
            v.append((x, h + fold, z + (.014 * math.sin(i * 2.1) if k >= m else 0)))
    for k in range(len(rows) - 1):
        for i in range(n - 1):
            q = [(k + 1, i), (k + 1, i + 1), (k, i + 1), (k, i)]
            f.append([a * n + b for a, b in q])
            uv += [(b / (n - 1), 1 - long[a] / long[-1]) for a, b in q]
    return t.add(v, f, uv, 'cloth')


# ---- the owner's things ----------------------------------------------------------------------------------------------------------
_arms = {}


def arm(name):
    """The heroes' armour, an empty skin, or a weapon with its length up as in the hand and its flat side to z (armour_in.py)."""
    if name not in _arms:
        with bpy.data.libraries.load(os.path.join(HERE, '..', 'models_light', 'goods.blend')) as (_, here):
            here.objects = [name]
        me, t = here.objects[0].data, Thing()
        (x, y, w), k = WARES[name], 1 / 1024
        a, b, w = x * k, 1 - (y + w) * k, w * k
        t.v = [np.array([(p.co.x, p.co.z, -p.co.y) for p in me.vertices])]
        t.f = [list(p.vertices) for p in me.polygons]
        t.uv = [(a + d.uv[0] * w, b + d.uv[1] * w) for d in me.uv_layers[0].data]
        if name == 'spear':  # its shaft would be thinner than a pixel
            t.v[0] = t.v[0] * (1.7, 1, 1.7)
        _arms[name] = t
    return _arms[name]


def ware(name, x, h, z, yaw=0, size=1.0):
    arm(name).put(x, h, z, turn(yaw), size, 1.0)


def on_stand(name, x, h, z, up, yaw=0, size=1.0, foot=.16):
    """Armour on a wooden post with a crossed foot; up: how high its lower edge hangs."""
    t = Thing()
    slab(t, 0, .018, 0, foot * 2, .036, .05)
    slab(t, 0, .018, 0, .05, .036, foot * 2, long='z')
    slab(t, 0, up / 2 + .1, 0, .045, up + .2, .045, long='y')
    round_(t, [(0, up + .02, .5), (.11 * size, up + .02, .2), (.10 * size, up + .06, .3), (0, up + .06, .5)], 9, 'dark')
    t.put(x, h, z, turn(yaw), 1, 1.0, smooth=False)
    ware(name, x, h + up, z, yaw, size)


LIE = np.array(((1., 0, 0), (0, 0, 1.), (0, -1., 0)))  # the flat side up, the point away from the street


def lie(name, x, h, z, yaw=0, size=1.0, lean=0):
    t = arm(name)
    rot = turn(yaw) @ turn(0, lean) @ LIE
    low = (np.concatenate(t.v) @ rot.T)[:, 1].min() * size
    t.put(x, h - low, z, rot, size, 1.0)


def stand(name, x, h, z, yaw=0, pitch=0, roll=0, size=1.0):
    arm(name).put(x, h, z, turn(yaw, pitch, roll), size, 1.0)


def own(name, x, h, z, yaw=0, size=1.0, over=None):
    """One of the owner's small models from the copy of its picture in our tile."""
    _, v, f, uv, _, array = models._load(name)
    about = json.load(open(os.path.join(street.REPO, 'assets/world3d/library', array + '.json')))[name]['uv']
    t = Thing()
    a, b, w = OWN[name][1] / 1024, 1 - (OWN[name][2] + 256) / 1024, 256 / 1024
    t.v, t.f = [v], f
    t.uv = [(a + (p - about[0]) / about[2] * w, b + (q - about[1]) / about[2] * w) for p, q in uv]
    if over is not None:  # only what is higher than that, without the two crumbs that hang beside it
        keep, at, n = [], [], 0
        v = v.copy()
        v[:, 1] = np.maximum(v[:, 1], over[0])
        for q in f:
            if max(v[i][1] for i in q) > over[0] and -.35 < v[q[0]][2] < .5:
                keep.append(q), at.extend(t.uv[n:n + len(q)])
            n += len(q)
        t.f, t.uv = keep, at
        t.v = [v - np.array(over[1])]
    t.put(x, h, z, turn(yaw), size, 1.0)


# ---- heaps ------------------------------------------------------------------------------------------------------------------------
def heap(make, spots, h, tumble=360, size=1.0):
    """make() at each (x, z, up), turned at random."""
    for x, z, up in spots:
        make().put(x, h + up, z, turn(R.uniform(0, 360), R.uniform(-tumble, tumble) * .5, R.uniform(-tumble, tumble) * .5), size * R.uniform(.93, 1.07))


def ring(cx, cz, r, n, up=0.0, off=0.0):
    return [(cx + math.cos(off + i * TAU / n) * r, cz + math.sin(off + i * TAU / n) * r, up) for i in range(n)]


def lid(x, h, z, r, tile='grain', sx=None, up=.0):
    """What fills a barrel or crate under the heap: round (r), or a rectangle r by sx, risen by up in the middle."""
    if sx is None:
        round_(Thing(), [(r, 0, .5), (r * .6, up * .75, .5), (0, up, .5)], 12, tile).put(x, h, z)
        v = [(x, 0, 0)]
    else:
        Thing().add([(-r, 0, sx), (r, 0, sx), (r, 0, -sx), (-r, 0, -sx)], [[0, 1, 2, 3]], [(0, 0), (1, 0), (1, 1), (0, 1)], tile).put(x, h, z)


def flat_fill(x, h, z, r, tile):
    """The same with the picture laid flat over it."""
    n = 12
    v = [(0, .05, 0)] + [(math.cos(i * TAU / n) * r, 0, -math.sin(i * TAU / n) * r) for i in range(n)] + [(math.cos(i * TAU / n) * r * .6, .035, -math.sin(i * TAU / n) * r * .6) for i in range(n)]
    at = lambda i: (.5 + v[i][0] / r * .5, .5 - v[i][2] / r * .5)
    f = [[0, 1 + n + i, 1 + n + (i + 1) % n] for i in range(n)] + [[1 + i, 1 + (i + 1) % n, 1 + n + (i + 1) % n, 1 + n + i] for i in range(n)]
    Thing().add(v, f, [at(i) for q in f for i in q], tile).put(x, h, z)


# ---- round the stall: barrels and crates of the street's kind, open --------------------------------------------------------------------
# (x, z, height): the barrels' and crates' places, shared by the wood (library) and the food (models_big)
BARRELS = {'arms': (1.58, -.42, .60), 'apples': (1.62, .12, .52), 'grain': (1.30, 1.42, .46), 'potatoes': (-1.55, .30, .50), 'green': (-1.62, -.24, .56)}
CRATES = {'cabbage': (-.62, 1.66, .24, .54, .40, 8), 'carrot': (.02, 1.72, .20, .50, .36, -5), 'onion': (.63, 1.66, .20, .46, .36, 6), 'pumpkin': (1.60, .78, .26, .54, .46, 82)}


def open_barrel(x, y, h, r=.215):
    """The street's barrel without its lid."""
    seg, tones = 14, [dice(.16) for _ in range(14)]
    rad = lambda u: r * (.90 + .16 * math.sin(math.pi * (.08 + u * .92)))
    turned([(rad(u), u * h) for u in (0, .12, .30, .55, .78, 1)], x, y, lambda i, k: surface('barrel', tones[k]), seg)
    for u in (.12, .32, .74, .93):
        a, b = u - .034, u + .034
        turned([(rad(a), a * h), (rad(a) + .010, a * h), (rad(b) + .010, b * h), (rad(b), b * h)], x, y, lambda i, k: surface('iron', .35 if i == 2 else .1), seg)
    turned([(rad(1), h), (rad(1) - .026, h), (rad(1) - .032, h - .09)], x, y, lambda i, k: surface('barrel', tones[k] + (.14 if i == 0 else -.25)), seg)


def open_crate(x, y, h, w, d, yaw):
    """The street's crate without its lid: boards round it, a floor, corner posts."""
    a = math.radians(yaw)
    rot = np.array([(math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1)])
    items, t, q = [], .020, .040
    put = lambda u, v, k, s, col, tone, bev=.008: items.append(box((x + u * rot[0][0] + v * rot[1][0], y + u * rot[0][1] + v * rot[1][1], k), s, c(col, tone), street.WOOD, bev=bev, R=rot))
    n = 2 if h < .23 else 3
    for i in range(n):
        k, high = h * (i + .5) / n, h / n - .008
        for s in (-1, 1):
            put(0, s * (d - t) / 2, k, (w, t, high), 'plank', .14 + dice(.16))
            put(s * (w - t) / 2, 0, k, (t, d - 2 * t, high), 'plank', .14 + dice(.16))
    put(0, 0, .03, (w - 2 * t, d - 2 * t, .03), 'plank', -.2)
    for u in (-1, 1):
        for v in (-1, 1):
            put(u * (w / 2 - t - q / 2 + .024), v * (d / 2 + .004), h / 2 + .004, (q, .020, h + .008), 'woodd', .22 + dice(.08), .006)
            put(u * (w / 2 + .004), v * (d / 2 - q / 2), h / 2 + .004, (.020, q, h + .008), 'woodd', .22 + dice(.08), .006)
    old.solids(items, bevel=.008, near=.004)


def stores():
    for x, z, h in BARRELS.values():
        open_barrel(x, -z, h)
    for x, z, h, w, d, yaw in CRATES.values():
        open_crate(x, -z, h, w, d, yaw)


def in_crate(name, spots):
    x, z, h, w, d, yaw = CRATES[name]
    a = math.radians(yaw)
    return [(x + u * w * math.cos(a) + v * d * math.sin(a), z - u * w * math.sin(a) + v * d * math.cos(a), up) for u, v, up in spots]


def food_round():
    """The food in the barrels and crates of stores()."""
    x, z, h = BARRELS['apples']
    lid(x, h - .07, z, .185, 'dark')
    heap(apple, ring(x, z, .135, 8, -.045) + ring(x, z, .062, 4, .005, .4) + [(x, z, .040)], h, 26)
    x, z, h = BARRELS['green']
    lid(x, h - .07, z, .185, 'dark')
    heap(lambda: apple('apple_g'), ring(x, z, .135, 8, -.045, .3) + ring(x, z, .062, 4, .005) + [(x, z, .040)], h, 26)
    x, z, h = BARRELS['potatoes']
    lid(x, h - .07, z, .185, 'dark')
    heap(potato, ring(x, z, .125, 7, -.010) + ring(x, z, .060, 4, .040, .4), h, 180)
    x, z, h = BARRELS['grain']
    flat_fill(x, h - .055, z, .190, 'grain')
    x, z, h, w, d, yaw = CRATES['cabbage']
    heap(cabbage, in_crate('cabbage', [(-.29, -.22, 0), (.02, -.24, .005), (.31, -.20, 0), (-.27, .24, .01), (.05, .22, 0), (.32, .25, .005), (-.10, 0, .10), (.17, .02, .10)]), h - .115, 30, .86)
    x, z, h, w, d, yaw = CRATES['carrot']
    lid(x, h - .06, z, w * .45, 'dark', d * .42)
    for k in range(17):
        row, i = divmod(k, 9)
        u = (-.40 + i * .10) if row == 0 else (-.34 + i * .096)
        (px, pz, _), = in_crate('carrot', [(u, .36 - .04 * row, 0)])
        carrot().put(px, h - .035 + row * .035, pz, turn(yaw + R.uniform(-9, 9), 96 + R.uniform(-5, 5) + 180, 0), 1.12)
    x, z, h, w, d, yaw = CRATES['onion']
    lid(x, h - .055, z, w * .45, 'dark', d * .42)
    heap(onion, in_crate('onion', [(u, v, 0) for u in (-.33, -.11, .11, .33) for v in (-.28, .02, .30)] + [(-.2, -.12, .05), (.04, -.1, .055), (.24, .12, .05), (-.08, .16, .05)]), h - .055, 70)
    x, z, h, w, d, yaw = CRATES['pumpkin']
    heap(pumpkin, in_crate('pumpkin', [(-.22, .06, 0), (.24, -.08, .01)]) , h - .09, 24, .86)
    heap(pumpkin, in_crate('pumpkin', [(.03, .02, .115)]), h - .06, 24, .70)
    # arms in the tall barrel
    x, z, h = BARRELS['arms']
    lid(x, h - .06, z, .185, 'dark')
    for name, dx, dz, yaw, pitch, roll, up, size in (('spear', -.07, -.07, 30, -5, 4, 1.10, .82), ('bardiche', .06, -.08, 60, -4, -7, .72, .92), ('sword', -.09, .07, 40, 4, 188, .72, .92), ('battle_axe', .07, .08, 35, 6, -9, .42, 1.0)):
        stand(name, x + dx, up, z + dz, yaw, pitch, roll, size)
        if name == 'spear':  # its thin shaft falls apart in the light model
            slab(Thing(), 0, -.05, 0, .026, 1.85, .026, long='y').put(x + dx, up, z + dz, turn(yaw, pitch, roll), 1, 1.25, smooth=False)


# ---- on the tables -----------------------------------------------------------------------------------------------------------------
def bread_basket(x, h, z, yaw=0):
    basket(.165, .11).put(x, h, z, turn(yaw), 1, 1.0)
    for dx, dz, up, a, p in ((-.05, -.05, .05, 20, 0), (.05, .05, .055, 14, 0), (.01, -.01, .125, 75, 0)):
        loaf(.27, .066).put(x + dx, h + up, z + dz, turn(yaw + a, 0, R.uniform(-8, 8)))


def fish_tray(x, h, z, yaw=0):
    tray(.48, .34).put(x, h, z, turn(yaw), 1, 1.0, smooth=False)
    r = turn(yaw)
    for i, dz in enumerate((-.105, -.005, .100)):
        p = r @ np.array(((.016, -.012, .02)[i], .018, dz))
        fish().put(x + p[0], h + p[1], z + p[2], turn(yaw + R.uniform(-6, 6)), 1.08)
    p = r @ np.array((.0, .070, .045))
    fish().put(x + p[0], h + p[1], z + p[2], turn(yaw + 17, 4), 1.05)


def cheese_board(x, h, z, yaw=0):
    round_(Thing(), [(0, 0, .5), (.19, 0, .2), (.19, .020, .3), (0, .020, .5)], 14, 'plank').put(x, h, z, None, 1, 1.0, smooth=False)
    cheese_wheel().put(x - .035, h + .020, z - .02, turn(yaw - 30), 1, 1.0)
    wedge().put(x + .055, h + .020, z + .075, turn(yaw - 20), .92, 1.0)


def arms_laid(x, h, z, bow=False):
    """The cloth with arms side by side, x, z its middle."""
    cloth_on(1.04, .62).put(x, h, z, None, 1, 1.0)
    h += .012
    lie('sword', x + .20, h, z + .20, 88, .92)
    lie('battle_axe', x + .16, h, z + .02, 92, .92)
    lie('mace', x + .12, h, z - .17, 86, .86)
    lie('dagger', x + .42, h, z + .13, 62, .95)


def beside():
    """What stands on the ground round either stall."""
    food_round()
    on_stand('suit', -1.50, 0, .92, .42, 38, 1.0, .20)
    stand('plate_shield', 1.375, .47, -1.02, 90, -9, 0, .92)


def goods_roof():
    """For the owner's stall with the striped roof: its table is .575 high, from x -.9 to 1.05 and z .50 to 1.38."""
    h = .578
    on_stand('bust', -.62, h, .69, .05, 42, .82, .12)
    ware('helm', -.22, h, .68, 36, .92)
    arms_laid(-.36, h, 1.09)
    bread_basket(.16, h, .74, 10)
    own('plate_pork', .55, h, .70, 30, 1.0)
    cheese_board(.90, h, .72, 25)
    fish_tray(.43, h, 1.13, 4)
    tray(.30, .30, .045).put(.88, h, 1.13, turn(-3), 1, 1.0, smooth=False)
    for r, dz in ((.125, .07), (.075, .07), (.030, .06)):
        sausages(3 if r > .1 else 2 if r > .05 else 1, r).put(.88, h + .018, 1.13 + dz, None, 1.0)
    beside()


def goods_open():
    """For the stall without a roof: table .562 high, x -.88 to 1.0, z .5 to 1.2; counter .682, z -.05 to .40; the owner's crates on shelves behind."""
    h, k = .565, .685
    on_stand('bust', -.72, k, .16, .05, 42, .88, .12)
    ware('helm', -.28, k, .16, 36, 1.0)
    basket(.15, .10).put(.16, k, .17, None, 1, 1.0)
    heap(potato, ring(.16, .17, .075, 4, .06) + [(.16, .17, .105)], k, 180)
    own('platter_pig', .72, k, .17, 8, 1.0)
    arms_laid(-.36, h, .86)
    bread_basket(.36, h, .66, 10)
    cheese_board(.76, h, .67, 25)
    fish_tray(.40, h, 1.0, 4)
    tray(.28, .28, .045).put(.83, h, 1.03, turn(-3), 1, 1.0, smooth=False)
    for r, dz in ((.118, .06), (.068, .06)):
        sausages(3 if r > .1 else 2, r).put(.83, h + .018, 1.03 + dz, None, 1.0)
    # food in the crates on the owner's shelves
    for i, (x, z) in enumerate(((-.86, -1.09), (-.76, -1.09), (-.66, -1.09))):
        loaf(.23, .055).put(x, 1.10, z, turn(90 + R.uniform(-8, 8), 0, 0))
    heap(onion, [(-.35, -1.13, 0), (-.25, -1.12, 0), (-.34, -1.03, 0), (-.25, -1.02, .01), (-.30, -1.07, .05)], 1.09, 50)
    heap(apple, ring(.24, -1.01, .055, 4) + [(.24, -1.01, .045)], 1.19, 25)
    heap(potato, [(.60, -1.14, 0), (.71, -1.13, 0), (.60, -1.04, 0), (.71, -1.04, 0), (.66, -1.09, .05)], 1.24, 180)
    heap(cabbage, [(-.80, -.73, 0), (-.64, -.73, 0)], .88, 20, .72)
    for i in range(7):
        carrot().put(-.43 + i * .055, .885, -.645, turn(R.uniform(-9, 9), 276 + R.uniform(-4, 4), 0), .95)
    heap(lambda: apple('apple_g'), ring(.72, -.73, .055, 4) + [(.72, -.73, .045)], .92, 25)
    beside()


def flags():
    """The hero's: the owner's market flag, cut off a little above the ridge, at both ends of it."""
    for x, z in ((-1.17, -.42), (1.17, -.42)):
        old_flag(x, z)


def old_flag(x, z):
    _, v, f, _, _, _ = models._load('flag_market')
    pole = v[(v[:, 1] < 1.2) & (v[:, 1] > .5)].mean(0)
    own('flag_market', x, 2.40, z, 0, .52, (1.30, (pole[0], 1.30, pole[2])))


PIECES = {'st_stall_goods': goods_roof, 'st_stall_open_goods': goods_open, 'st_stall_stores': stores, 'st_stall_flags': flags}
OWN_STALLS = {'st_stall': 'stall_c', 'st_stall_open': 'stall_b'}


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    about = {}
    for i, m in OWN_STALLS.items():
        R.seed(i)
        with part('in_' + i):
            models.place(m, 0, 0, 0)
        print('WRONG WAY', i, round(street.both_sides(PARTS['in_%s_b' % i]), 2), flush=True)
    old.SCULPTED[0] = True
    for i, make in PIECES.items():
        R.seed('w' + i[-6:])
        with part('in_' + i):
            make()
        if 'goods' in i:  # the camera never turns, and a stall always faces the street: the far sides of small things go
            rest = dict(PARTS)
            PARTS.clear()
            PARTS['in_' + i] = rest['in_' + i]
            core.trim_unseen(-.22)
            rest.update(PARTS)
            PARTS.update(rest)
    for name, p in list(PARTS.items()):
        if not p.f:
            continue
        i = name[3:-2] if name[3:-2] in OWN_STALLS else name[3:]
        o = build(p)
        if o is None:
            continue
        o.users_collection[0].name = 'piece_' + i
        o.users_collection[0]['high'] = i != 'st_stall_stores'
        size = [max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box) for k in (0, 2, 1)]
        about[i] = {'size': [round(s, 2) for s in size], 'array': 'library' if i == 'st_stall_stores' else 'models_big'}
        print('PIECE_', i, about[i]['size'], sum(len(f) - 2 for f in p.f), flush=True)
    street.keep_about(about)
    out = os.path.join(BUILD, 'pieces', 'stalls.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


if __name__ == '__main__':
    main()
