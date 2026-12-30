"""Parts the tiered weapons share, laid out in the steps of a reference sheet (measure.py). Use: from kit import *

    w = Sheet("mace_t2", step=0.00076, grip=934)      # metres to a step, the row the hand closes on; down=True: drawn point down
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from forge import *  # noqa: E402,F403


class Sheet(Weapon):
    def __init__(self, name, step, grip, down=False, seed=1):
        super().__init__(name, seed)
        self.s, self.g, self.k = step, grip, 1 if down else -1
        self.t = int(name[-1])
        self.gold = {2: "brass", 3: "gold", 4: "godgold"}.get(self.t, "brass")
        self.ground = {2: "bronze", 3: "gold_dark", 4: "godgold_dark"}.get(self.t, "bronze")
        self.stone = "star" if self.t == 4 else "sapphire"
        self.steel = {1: "rust_iron", 2: "steel", 3: "damascus", 4: "godsteel"}[self.t]

    def Z(self, row):
        return (row - self.g) * self.k * self.s

    def X(self, d):
        return d * self.s

    def P(self, *pts):
        return [(self.X(x), self.Z(y)) for x, y in pts]

    def turned(self, rows, mat, **kw):
        """rows: [(row, radius)]"""
        self.lathe([(self.Z(y), self.X(r)) for y, r in rows], mat, **kw)

    def plate(self, outline, half, lines=(), rim=3.0, wide=2.4, ground=None, gold=None):
        self.engraved(self.P(*outline), half, [self.P(*ln) for ln in lines], rim=self.X(rim), wide=self.X(wide), gold=gold or self.gold, ground=ground or self.ground)

    def curl(self, x, y, r, a0=0.0, hand=1, turns=1.25):
        """A scroll in sheet steps, for `plate` lines."""
        return [(a, b) for a, b in scroll(x, y, r, turns, a0, hand)]

    def jewel(self, x, y, a, b, base, high=None, bezel=True):
        self.kite(self.X(x), self.Z(y), self.X(a), self.X(b), base, high or self.X(a) * 0.45, self.stone, bezel=self.gold if bezel else None)

    def studs(self, y, r, a, b, n=4, mat=None, turn=0.0):
        """Oval stones round a collar of radius r (steps)."""
        for q in range(n):
            t = turn + q * TAU / n
            self.gem((self.X(r) * math.cos(t), self.X(r) * math.sin(t), self.Z(y)), self.X(a), mat or self.stone, tall=b / a, seg=6)

    def ring(self, y, r, half=6, mat=None, squash=1.0):
        self.turned([(y - half, r - 3), (y - half + 2, r), (y + half - 2, r), (y + half, r - 3)], mat or self.gold, squash=squash)

    def haft(self, y0, y1, r, mat, r1=None, squash=1.0, seg=10):
        n = max(2, int(abs(self.Z(y0) - self.Z(y1)) / 0.18) + 1)
        self.turned([(y0 + (y1 - y0) * k, r + ((r1 or r) - r) * k) for k in np.linspace(0, 1, n)], mat, seg=seg, squash=squash)

    def plait(self, y0, y1, r, mat, ground, strands=4, turns=1.1, wide=2.4, squash=1.0):
        """Crossing strands round a grip, pictured on a plain core."""
        self.haft(y0, y1, r, ground, squash=squash, seg=12)
        self.fine = True
        n = int(24 * max(1, turns))
        for q in range(strands):
            for hand in (1, -1):
                a = np.linspace(0, TAU * turns, n) * hand + q * TAU / strands
                rr = self.X(r) * (1.02 + 0.03 * np.cos(np.linspace(0, TAU * strands * turns, n) + (0 if hand > 0 else math.pi)))
                self.tube(np.c_[rr * np.cos(a), rr * squash * np.sin(a), np.linspace(self.Z(y0), self.Z(y1), n)], [(0, self.X(wide)), (0.5, self.X(wide)), (1, self.X(wide))], mat, n=n, seg=5)
        self.fine = False

    def bound(self, y0, y1, r, mat, turns, squash=1.0, wide=0.94):
        """A leather strip wound tight, pictured on a plain core."""
        self.haft(y0, y1, r, mat, squash=squash, seg=12)
        self.fine = True
        self.wrap(*sorted((self.Z(y0), self.Z(y1))), self.X(r) * 1.01, mat, turns, thick=self.X(r) * 0.09, wide=wide, squash=squash, seg=14)
        self.fine = False

    def rags(self, y0, y1, r, turns, mat="cloth", squash=0.9, wide=0.62):
        self.wrap(*sorted((self.Z(y0), self.Z(y1))), self.X(r), mat, turns, thick=self.X(r) * 0.10, wide=wide, wobble=self.X(0.8), squash=squash)

    def rope(self, y0, y1, r, turns, thick=3.6, mat="cord", x=0.0, squash=1.0):
        n = int(turns * 9)
        a = np.linspace(0, TAU * turns, n)
        self.tube(np.c_[self.X(x) + self.X(r) * np.cos(a), self.X(r) * squash * np.sin(a), np.linspace(self.Z(y0), self.Z(y1), n)], [(0, self.X(thick)), (0.5, self.X(thick)), (1, self.X(thick))], mat, n=n, seg=5)

    def cross(self, y0, y1, r, depth, thick=4.0, mat="cord", x=0.0):
        """A lashing crossed in front and behind."""
        for s in (1, -1):
            for h in (1, -1):
                self.cord([(self.X(x - h * r), 0, self.Z(y0)), (self.X(x - h * r * 0.5), s * depth * (1 + 0.07 * h), self.Z(y0 + (y1 - y0) * 0.27)), (self.X(x + h * r * 0.5), s * depth * (1 + 0.07 * h), self.Z(y0 + (y1 - y0) * 0.73)),
                           (self.X(x + h * r), 0, self.Z(y1))], self.X(thick), mat, n=16)

    def tail(self, x, y, length, side=1, r=None, thick=3.4, mat="string"):
        """A loose end of cord hanging close."""
        r = r or x
        self.cord([(self.X(x), 0, self.Z(y)), (self.X(x + side * length * 0.30), 0, self.Z(y + length * 0.35)), (self.X(x + side * length * 0.22), 0, self.Z(y + length))], self.X(thick), mat, n=12)

    def stick(self, pts, mat="old_wood", seg=7, knots=(), n=None):
        """A raw branch: pts [(x, row, radius)], knots [(x, row, dx, drow, radius)] stubs."""
        p = [(self.X(x), 0.0, self.Z(y)) for x, y, _ in pts]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array(p), axis=0), axis=1))]
        self.tube(p, [(a / d[-1], self.X(r)) for a, (_, _, r) in zip(d, pts)], mat, n=n or len(pts) * 3, seg=seg, flat=True)
        for x, y, dx, dy, r in knots:
            self.tube([(self.X(x), 0, self.Z(y)), (self.X(x + dx), 0, self.Z(y + dy))], [(0, self.X(r)), (1, self.X(r * 0.55))], mat, n=2, seg=6, flat=True)

    def ball(self, x, y, r, mat, seg=12, n=7, squash=1.0):
        self.lathe([(self.Z(y) + self.X(r) * math.cos(a), max(1e-4, self.X(r) * math.sin(a))) for a in np.linspace(0, math.pi, n)], mat, seg=seg, squash=squash, at=(self.X(x), 0, 0))

    def bough(self, pts, r0, r1, mat, y=0.0, seg=6, n=None):
        """A horn, antler or tendril in the picture's plane: pts [(x, row)] or [(x, row, depth)], thinning from r0 to r1."""
        p = [(self.X(q[0]), y + (self.X(q[2]) if len(q) > 2 else 0), self.Z(q[1])) for q in pts]
        self.tube(p, [(0, self.X(r0)), (0.6, self.X(r0 * 0.7 + r1 * 0.3)), (1, self.X(r1))], mat, n=n or len(pts) * 3, seg=seg)

    def helix(self, y0, y1, r, thick, mat, turns, phase=0.0, thorns=0, seg=6):
        """A vine wound up a shaft, with thorns standing out."""
        n = int(turns * 9) + 2
        a = phase + np.linspace(0, TAU * turns, n)
        z = np.array([self.Z(v) for v in np.linspace(y0, y1, n)])
        p = np.c_[self.X(r) * np.cos(a), self.X(r) * np.sin(a), z]
        self.tube(p, [(0, self.X(thick * 0.5)), (0.12, self.X(thick)), (0.88, self.X(thick)), (1, self.X(thick * 0.4))], mat, n=n * 2, seg=seg)
        for k in range(thorns):
            q = a[0] + TAU * turns * (k + 0.5) / thorns
            zz = np.interp(q, a, z)
            d = np.array((math.cos(q), math.sin(q), 0.75))
            self.cone((self.X(r) * math.cos(q), self.X(r) * math.sin(q), zz), d, self.X(thick * 0.8), self.X(thick * 3.6), mat, seg=4)

    def patch(self, rows, mat, y, thick=0.0008, cols=9, off=0.0, **kw):
        """A shaped sheet facing front, cut into a grid so that it bends with the warp: rows [(row, half width)] or [(row, left, right)]."""
        for s in self.faces:
            R = []
            for q in rows:
                a, b = (-q[1], q[1]) if len(q) == 2 else q[1:]
                xs = np.linspace(self.X(a + off), self.X(b + off), cols)
                R.append([(x, s * y, self.Z(q[0])) for x in xs] + [(x, s * (y - thick), self.Z(q[0])) for x in xs[::-1]])
            self.rings(R, mat, **kw)

    def ribbon(self, path, wide, mat, y, thick=0.0008, n=14):
        """A band painted along path [(x, row)], half widths [(share, w)], on the front."""
        p = spline([(self.X(x), self.Z(v)) for x, v in path], n)
        t = np.gradient(p, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        for s in self.faces:
            R = []
            for k in range(n):
                h = max(self.X(0.3), self.X(float(curve(wide, k / (n - 1)))))
                q = np.array([-t[k][1], t[k][0]]) * h
                a, b = p[k] + q, p[k] - q
                R.append([(a[0], s * y, a[1]), (b[0], s * y, b[1]), (b[0], s * (y - thick), b[1]), (a[0], s * (y - thick), a[1])])
            self.rings(R, mat)

    def cut(self, x, rows, cap, mat, shut=(), **kw):
        """A part traced from the picture itself (paint.trace) once the picture is known. x, rows: the box; cap: half depth in steps, or cap(row); mat: a name, or mat(x, row)."""
        self.cuts = getattr(self, "cuts", []) + [(x, rows, cap, mat, shut, kw)]

    def cut_all(self):
        from paint import trace
        for x, rows, cap, mat, shut, kw in getattr(self, "cuts", []):
            spots = sorted((self.Z(r), r) for r in np.linspace(rows[0] - 20, rows[1] + 20, 400))
            row = lambda z: float(np.interp(z, *zip(*spots)))  # noqa: E731
            V, F, _ = trace(self.picture, self.s, (self.X(x[0]), self.X(x[1])), sorted((self.Z(rows[0]), self.Z(rows[1])), reverse=True), (lambda z: cap(row(z))) if callable(cap) else (lambda z: cap),
                            [(self.X(a), self.Z(b)) for a, b in shut],
                            **{k: [self.P(*p) for p in v] if k in ("solid", "drop", "must") else v for k, v in kw.items()})
            if hasattr(self, "flat"):
                for p in V:
                    f = self.flat(p[0] / self.s, row(p[2]))
                    if f:
                        p[1] = np.clip(p[1], -f * self.s, f * self.s)
            c = V[F].mean(1)
            names = [mat(p[0] / self.s, row(p[2])) if callable(mat) else mat for p in c]
            for m in sorted(set(names)):
                f = F[[n == m for n in names]]
                used, back = np.unique(f, return_inverse=True)
                self.mesh(V[used], back.reshape(-1, 3), m, deep=0.0)

    def place(self, M):
        """Turn and move all that is made so far (4 x 4)."""
        from mathutils import Matrix
        for o in self.parts + self.fines:
            mid = o.data.attributes.get("mid")
            if mid:
                for v, d in zip(o.data.vertices, mid.data):
                    d.value = float(np.asarray(M)[0] @ np.array([d.value, 0, v.co.z, 1]))
            o.data.transform(Matrix(np.asarray(M, float).tolist()))

    def runes(self, places, size, depth, wide=2.0, mat="rune"):
        """Glyphs at [(x, row)], standing off at depth y; size (half width, half height)."""
        for k, (x, y) in enumerate(places):
            self.strokes([[(self.X(x + size[0] * a), self.Z(y) + self.X(size[1] * b)) for a, b in ln] for ln in GLYPHS[(k * 3 + int(abs(x)) % 5) % len(GLYPHS)]], depth, self.X(wide), mat, thick=0.0026)

    def vines(self, y0, y1, r, mat=None, turns=0.75, squash=1.0, wide=2.1, pairs=2):
        self.fine = True
        n = int(26 * max(1, turns))
        for hand in (1, -1):
            for q in range(pairs):
                a = np.linspace(0, TAU * turns, n) * hand + q * TAU / pairs - math.pi / 2
                self.tube(np.c_[self.X(r) * np.cos(a), self.X(r) * squash * np.sin(a), np.linspace(self.Z(y0), self.Z(y1), n)], [(0, self.X(wide)), (0.5, self.X(wide)), (1, self.X(wide))], mat or self.gold, n=n, seg=5)
        self.fine = False


def oval(x, y, a, b=None):
    return [(x + a * math.cos(q * TAU / 24), y + (b or a) * math.sin(q * TAU / 24)) for q in range(24)]


class Long(Sheet):
    """A full-length weapon: spots = [(row, z), ...] keeps the head and the fittings in shape and stretches the plain shaft."""
    def __init__(self, name, step, spots, seed=1):
        super().__init__(name, step, 0, seed=seed)
        self.spots = sorted(spots)

    def Z(self, row):
        r, z = zip(*self.spots)
        if row < r[0]:
            return z[0] + (r[0] - row) * self.s
        if row > r[-1]:
            return z[-1] - (row - r[-1]) * self.s
        return float(np.interp(row, r, z))


GLYPHS = [[[(-1, -1), (-1, 1), (1, 0.2)], [(-1, 0), (1, -1)]], [[(-1, 1), (0, 0), (1, 1)], [(0, 0), (0, -1)]], [[(-1, -1), (-1, 1), (1, 1), (1, -1)]], [[(-1, 0.6), (1, 0.6)], [(0, 1), (0, -1), (1, -1)]],
          [[(-1, -1), (0, 1), (1, -1)], [(-0.6, -0.2), (0.6, -0.2)]], [[(1, 1), (-1, 0.3), (1, -0.3), (-1, -1)]], [[(-1, 1), (1, -1)], [(1, 1), (-1, -1)]]]


def mirror(lines):
    return [ln for a in lines for ln in (a, [(-x, y) for x, y in a])]


def run(tiers, file=None, middles=None, unit=2000, flip=False, glow="blue", trim=2, ink=0.23, picture=None, skip=("string",), halo=1.0):
    """tiers: {"1": maker, ...}; arguments: <out dir> <tier>. file, middles, unit: the picture the surface is taken from (paint.Picture)."""
    a = sys.argv[sys.argv.index("--") + 1:]
    w = tiers[a[1]]()
    if picture:
        w.picture = picture(w)
    elif file:
        from paint import Picture
        rows = np.linspace(-200, 1400, 3201)
        zs = np.array([w.Z(r) for r in rows])
        if hasattr(w, "spots"):  # a shaft made much longer than it is drawn repeats the drawing, to and fro, instead of stretching it
            for (r0, z0), (r1, z1) in zip(w.spots, w.spots[1:]):
                n = int(abs(z1 - z0) / ((r1 - r0) * w.s) / 2) * 2 + 1
                if n > 1:
                    t = np.linspace(0, 1, 40 * n + 1)
                    keep = (rows <= r0) | (rows >= r1)
                    tri = 1 - np.abs((t * n) % 2 - 1)
                    rows = np.r_[rows[keep], r0 + (r1 - r0) * tri]
                    zs = np.r_[zs[keep], z0 + (z1 - z0) * t]
        o = np.argsort(zs)
        w.picture = Picture(file, middles[w.t - 1], unit, w.s, lambda z: float(np.interp(z, zs[o], rows[o])), flip=flip, glow=glow if w.t == 4 else None, trim=trim, ink=ink, skip=skip, halo=halo, gain=0.88 if w.t == 4 else 1.0)
    w.picture.touch = getattr(w, "touch", None)
    w.picture.sharp = getattr(w, "sharp", 1)
    w.cut_all()
    w.finish(a[0])
