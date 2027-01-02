"""The bodies and fins of the fish as meshes: a body drawn round its outline, fins as thin sheets of rays. Units: 1 = the whole fish, tail and all.
Made with its nose to +z, its back to +y, as Godot has it. -> vertices, normals, uv, faces"""
import numpy as np
from scipy.interpolate import PchipInterpolator as Curve
from paint import BODY, W, H, FINS, smooth


class Shape:
    """top, bottom, wide: [(s, y)] from the snout (0) to the root of the tail (1), in lengths of the body; mid: how high its broadest line lies (share between bottom and top)"""

    def __init__(self, top, bottom, wide, mid=.5, square=.88, body=.84):
        self.top, self.bottom, self.wide = (Curve(*np.array(x, float).T) for x in (top, bottom, wide))
        self._mid, self.square, self.body = mid, square, body

    def mid(self, s):
        m = self._mid if np.isscalar(self._mid) else np.interp(s, *np.array(self._mid).T)
        return self.bottom(s) + (self.top(s) - self.bottom(s)) * m

    def at(self, s, th):
        """-> half breadth, height of a point of the skin"""
        m = self.mid(s)
        c, n = np.cos(th), np.sin(th)
        y = np.where(n > 0, m + (self.top(s) - m) * np.abs(n) ** .96, m - (m - self.bottom(s)) * np.abs(n) ** .96)
        return self.wide(s) * np.abs(c) ** self.square, y

    def round_mid(self):
        th = np.linspace(-np.pi / 2, np.pi / 2, 60)
        x, y = self.at(np.full(60, .42), th)
        return float(np.hypot(np.diff(x), np.diff(y)).sum())


class Mesh:
    def __init__(self):
        self.v, self.uv, self.f, self.kind = [], [], [], []
        self.n = 0

    def grid(self, p, uv, flip=False, kind=0.0, loop=False):
        """p: (a, b, 3), uv: (a, b, 2)"""
        a, b = p.shape[:2]
        i = np.arange(a * b).reshape(a, b) + self.n
        q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        if flip:
            q = q[:, ::-1]
        self.v.append(p.reshape(-1, 3))
        self.uv.append(uv.reshape(-1, 2))
        self.kind.append(np.full(a * b, kind) if np.isscalar(kind) else kind.reshape(-1))
        self.f.append(q)
        self.n += a * b

    def done(self):
        v, uv, f, k = np.concatenate(self.v), np.concatenate(self.uv), np.concatenate(self.f), np.concatenate(self.kind)
        area = np.linalg.norm(np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]]), axis=1)
        return v, uv, f[area > 1e-9], k


def fin_uv(name, a, r):
    c0, c1 = FINS[name]
    pad = 1.5
    return np.stack([(c0 + pad + a * (c1 - c0 - 2 * pad)) / W, 1 - (BODY + 2 + r * (H - BODY - 3)) / H], -1)


def build(fish, fine=True):
    sh = fish['shape']
    L = sh.body
    z_of = lambda s: .5 - s * L
    m = Mesh()
    if fine == 'show':
        ss = np.concatenate([.30 * (1 - np.cos(np.linspace(0, np.pi / 2, 7))), np.linspace(.30, 1, 11)[1:]])
        n = 9
    elif fine:
        ss = np.concatenate([.5 * (1 - np.cos(np.linspace(0, np.pi / 2, 20))) * .30 / .5, np.linspace(.30, 1, 30)[1:]])
        n = 17
    else:
        ss = np.array(fish.get('rings', [0, .045, .16, .32, .52, .76, 1.0]))
        n = 4
    th = np.linspace(-np.pi / 2, np.pi / 2, n)
    S, T = np.meshgrid(ss, th, indexing='ij')
    X, Y = sh.at(S, T)
    nose = S < ss[1] * .5  # (the first ring closes its snout)
    X, Y = np.where(nose, 0, X), np.where(nose, sh.mid(0.0), Y)
    X = np.where(S > 1 - 1e-6, X * .15, X)  # (and the last lies flat on the root of its tail)
    if 'bumps' in fish and fine:  # scutes: ridges of bone along its back and sides
        X, Y = fish['bumps'](S, T, X, Y)
    Y = Y * L
    X = X * L
    for side in (1, -1):
        uv = np.stack([S * (W - 2) / W + 1 / W, 1 - ((1 - (T / np.pi + .5)) * (BODY - 3) + 1.5) / H], -1)
        m.grid(np.stack([side * X, Y, z_of(S)], -1), uv, flip=side < 0, kind=0.0)
    for name, parts in fish['fins'].items():
        for part in parts if isinstance(parts, list) else [parts]:
            if fine or name != 'adipose':
                sheet(m, fish, name, part, fine)
    for b in fish.get('barbels', []) if fine else []:
        barbel(m, fish, b, fine)
    return m.done()


def sheet(m, fish, name, p, fine):
    """A fin. tail: outline by angle; dorsal, anal: on the ridge from s0 to s1, height by curve, swept back; pec, pel: a fan from the flank"""
    sh = fish['shape']
    L = sh.body
    z_of = lambda s: .5 - s * L
    na, nr = (max(p.get('rough', 5) * 2 - 1, 5), 2) if fine == 'show' else (p.get('fine', 19), 7) if fine else (min(p.get('rough', 5), {'dorsal': 6, 'pec': 3, 'pel': 2}.get(name, 4)), 1)
    if name == 'tail':
        na, nr = (na, nr) if fine is True else (13, 4) if fine else (5, 2)
        a = np.linspace(0, 1, na)
        r = np.linspace(0, 1, nr + 1)
        A, R = np.meshgrid(a, r, indexing='ij')
        s0 = p.get('root', .965)
        top, bot = sh.top(1.0) * L, sh.bottom(1.0) * L
        y0 = bot + (top - bot) * (1 - A)
        reach = Curve(*np.array(p['edge'], float).T)  # a (0 = the upper tip) -> [how far back], and how high
        rise = Curve(*np.array(p['high'], float).T)
        z1, y1 = reach(A), rise(A)
        bend = R ** p.get('bend', .8)
        zz = z_of(s0) + (-.5 + 0.0 - z_of(s0)) * R * z1
        yy = y0 * (1 - bend) + y1 * bend
        xx = np.zeros_like(zz)
        m.grid(np.stack([xx, yy, zz], -1), fin_uv('tail', A, R), kind=1.0)
        return
    a = np.linspace(0, 1, na)
    r = np.linspace(0, 1, nr + 1)
    A, R = np.meshgrid(a, r, indexing='ij')
    if name in ('dorsal', 'dorsal2', 'anal', 'adipose'):
        up = -1 if name == 'anal' else 1
        s = p['s0'] + (p['s1'] - p['s0']) * A
        ridge = sh.top if up > 0 else sh.bottom
        high = Curve(*np.array(p['high'], float).T)(A)
        sweep = p.get('sweep', .35)
        y = ridge(s) * L - up * .006 + up * high * R
        z = z_of(s) - high * R * (sweep + p.get('lean', 0.0) * A) - p.get('trail', 0) * R * A
        x = np.zeros_like(y)
        m.grid(np.stack([x, y, z], -1), fin_uv('dorsal2' if name == 'adipose' else name, A, R), kind=1.0)
        return
    # a fan on each flank: at (s, th), its rays from `way0` to `way1` (degrees back from straight down the body's side), standing off by `out`
    x0, y0 = sh.at(np.array(p['s']), np.array(p['th']))
    length = Curve(*np.array(p['long'], float).T)(A)
    ang = np.radians(p['way0'] + (p['way1'] - p['way0']) * A)
    root = p.get('root', .03)
    out = np.radians(p.get('out', 40))
    for side in (1, -1):
        d = np.stack([np.sin(out) * np.ones_like(ang), -np.sin(ang) * np.cos(out), -np.cos(ang) * np.cos(out)], -1)
        base = np.stack([np.full_like(A, float(x0) * L * .93), float(y0) * L - root * (A - .5) * np.sin(np.radians(p.get('tilt', 60))), z_of(p['s']) - root * (A - .5) * np.cos(np.radians(p.get('tilt', 60)))], -1)
        curl = np.stack([-.10 * R ** 2 * length, np.zeros_like(A), np.zeros_like(A)], -1)
        q = base + d * (length * R)[..., None] + curl
        q[..., 0] *= side
        m.grid(q, fin_uv(name, A, R), flip=side < 0, kind=2.0 + .0 * A)


def barbel(m, fish, b, fine):
    """a thin soft feeler: s, th on the skin, long, down and back"""
    sh = fish['shape']
    L = sh.body
    x0, y0 = sh.at(np.array(b['s']), np.array(b['th']))
    n = 7 if fine else 2
    k = 6 if fine else 3
    t = np.linspace(0, 1, n)
    for side in (1, -1):
        way = np.array([side * b.get('out', .5), -b.get('down', .8), -b.get('back', .4)])
        way = way / np.linalg.norm(way)
        path = np.array([side * x0 * L * .9, y0 * L, .5 - b['s'] * L]) + way * (t * b['long'])[:, None] + np.array([0, .25, -.55]) * (t ** 2 * b['long'] * .5)[:, None]
        rad = b.get('thick', .006) * (1 - .8 * t)
        ang = np.linspace(0, 2 * np.pi, k + 1)
        p = path[:, None] + rad[:, None, None] * np.stack([np.cos(ang), np.zeros(k + 1), np.sin(ang)], -1)[None]
        uv = np.broadcast_to(np.array([b['s'] * .9 + .01, 1 - (BODY * (.5 - b['th'] / np.pi)) / H]), p.shape[:2] + (2,))
        m.grid(p, uv, kind=0.0)
