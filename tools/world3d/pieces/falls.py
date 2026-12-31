"""Waterfalls for the rivers (board S4-07): for each kind one cliff in the rock of the mountains, and the water that really comes down over it.

  python3 tools/world3d/pieces/falls.py [--only=wf_broad] [--fast] [--install]

Needs what rock_kit.py needs, whose ways it uses for the skin of the rock, for thinning out and for the sheet.

How a fall is made.
  1. The CLIFF is one wall with ledges, laid along the bend it stands in, with a bed for the river cut into its crest, and stones at its lip, on its
     ledges and at its foot (Lumps of rock_kit).
  2. The WATER is let go: thousands of small bodies of it that take up room run over the lip and fall; they hit the rock, slide on along it, leave it
     again, part round stones and strike the pool. The front of all that passed, as the camera sees it, is the sheet of the game. Each of its points knows
     how long ago the water there left the lip and from where across the river it came: what the shader lets drift along these speeds up as falling water
     does and goes where the water went. It also knows how thick the water is, how torn, how far off the rock.
  3. In the POOL the water that has struck drives outwards and down the river; how much foam lies where, and where it drifts, is counted on a grid.
  4. The rock is dark and wet where the water passes near, mossy beside that.
A piece: x to the right, y up from the face of the lower water, z towards the viewer and down the river.
"""
import json, math, os, struct, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rock_kit as R
from rock_kit import step, unit, waves

OUT = os.path.join(R.REPO, 'build', 'world3d', 'falls')
G = 6.8  # units a second a second: a little slower than life, as a larger fall looks
UNDER = -.75


class Wall(R.Lump):
    """The cliff. k: wide, high (the lip over the lower water), river (half its bed), shoulder (how far the rocks beside it rise over the lip),
    ledges [(how high, how far the wall stands out below it, how much its edge wanders)], bow (how far the ends come forward), lean."""

    def __init__(self, dice, **k):
        self.k = k
        self.table = self._table(dice)
        super().__init__(0, 0, k['high'], k['wide'], 1.6, dice, fine=k.get('fine', .80), grain=k.get('grain', .42), rib=k.get('rib', .62), rough=k.get('rough', 1.0), twist=0)

    def _table(self, dice):
        k, NX, NV = self.k, 360, 520
        q = np.random.default_rng([dice, 3])
        x = np.linspace(-.5, .5, NX) * k['wide']
        f = np.stack([x, x * 0, x * 0], -1)
        w = lambda size, i, m=7: waves(f, size, dice + i, m)
        H, river = k['high'], k['river']
        off = np.abs(x - k.get('mid', 0) - .10 * w(1.2, 1)) - river
        up = step(-.10, .42, off)  # out of its bed
        end = np.abs(x) / (k['wide'] / 2)
        crest = H - k.get('deep', .20) + .05 * w(.7, 2) + up * (k['deep'] if 'deep' in k else .20) + up * k['shoulder'] * (1 + .30 * w(1.7, 3) + .16 * w(.6, 4)) * step(1.02, .72, end)
        crest = crest - (H * k.get('sink', .30)) * step(.66, 1.0, end) ** 1.3
        s = np.linspace(UNDER, H + 3.4, 2600)
        out = np.zeros((NV, NX, 2))
        r = .16
        for i in range(NX):
            a = s - crest[i]
            y = crest[i] - r * np.logaddexp(0, -a / r)
            back = r * np.logaddexp(0, a / r)
            y = y - np.maximum(back - (.55 if up[i] > .5 else 1.35), 0) ** 1.3 * .75  # (behind, it goes down into the land and under the bed of the river)
            z = k['bow'] * max(abs(x[i]) - river * .7, 0) ** 1.35 - k['lean'] * y - back
            for j, (h, d, wander) in enumerate(k['ledges']):
                #  its edge runs in steps, as rock breaks, and each reaches out more here, less there
                n = np.floor(x[i] / .55 + .4 * math.sin(x[i] * 2.1 + j) + j * .37)
                lump = np.random.default_rng([dice, 40 + j, int(n + 500)]).uniform(-1, 1)
                hh = h + wander * (.60 * waves(np.array([[x[i], j * 9.0, 0]]), 2.6, dice + 60, 5)[0] + .35 * lump)
                dd = d * (1 + .45 * waves(np.array([[x[i], j * 7.0, 3.0]]), 1.9, dice + 61, 5)[0] + .25 * lump)
                z = z + max(dd, .02) * step(hh + .07, hh - .07, y)
            z = z + .10 * waves(np.stack([np.full_like(y, x[i]), y * 1.6, y * 0], -1), 1.5, dice + 80, 7)
            long = np.r_[0, np.cumsum(np.hypot(np.diff(y), np.diff(z)))]
            stop = np.searchsorted(s, crest[i] + 1.7)
            t = np.linspace(0, long[min(stop, len(long) - 1)], NV)
            out[:, i] = np.stack([np.interp(t, long, y), np.interp(t, long, z)], -1)
        self.reach = 1.7 + H - UNDER + sum(d for _, d, _ in k['ledges'])
        return ndimage.gaussian_filter(out, (1.2, 2.0, 0), mode='nearest')

    def at(self, u, v):
        c = [np.clip(v, 0, 1) * (self.table.shape[0] - 1), (np.asarray(u) + 1) / 2 * (self.table.shape[1] - 1)]
        y, z = [ndimage.map_coordinates(self.table[..., i], c, order=1, mode='nearest') for i in (0, 1)]
        return np.stack([np.asarray(u) * self.k['wide'] / 2, y, z], -1)

    def skin(self, u, v):
        e = 4e-3
        p = self.at(u, v)
        a = self.at(np.minimum(u + e, 1), v) - self.at(np.maximum(u - e, -1), v)
        b = self.at(u, np.minimum(v + e, 1)) - self.at(u, np.maximum(v - e, 0))
        return p, unit(np.cross(a, b))

    def grid(self, much):
        return np.meshgrid(np.linspace(-1, 1, max(int(self.k['wide'] * 1.15 / much), 24)), np.linspace(0, 1, max(int(self.reach / much), 16)))


L = R.Lump


def stone(x, z, high, wide, deep, dice, **k):
    how = dict(lean=(0, -.10), fine=.50, rib=.55, grain=.45, box=.70, top=.80, flare=.06, tilt=.10)
    return L(x, z, high, wide, deep, dice, **{**how, **k})


def lifted(lump, y):
    """The same stone, y higher (it stands on a ledge or at the lip)."""
    was = lump.at
    lump.at = lambda u, v: was(u, v) + [0, y, 0]
    lump.levels = lump._cells()
    return lump


def kinds():
    """{kind: (triangles of its rock, the cliff, its stones, the water)}"""
    K = {}
    K['wf_broad'] = 3000, Wall(8101, wide=9.6, high=3.0, river=1.75, shoulder=.80, deep=.22, bow=.16, lean=.05, ledges=[(2.15, .08, .30), (1.05, .85, .40), (.30, .40, .25)]), [
        lifted(stone(.42, .02, .75, .66, .80, 8111, twist=20), 2.55),
        stone(-1.55, 1.95, 1.05, 1.15, 1.1, 8112, twist=-15), stone(1.95, 1.85, .80, 1.30, 1.0, 8113, twist=25), stone(.55, 2.35, .42, .80, .7, 8114),
        stone(-2.9, 2.2, .95, 1.3, 1.1, 8115, twist=10), stone(3.35, 2.2, 1.25, 1.3, 1.2, 8116, twist=-20), stone(-2.2, 2.75, .34, .62, .5, 8117),
    ], dict(half=1.62, speed=1.9)
    K['wf_low'] = 2200, Wall(8201, wide=8.6, high=1.6, river=1.80, shoulder=.55, deep=.20, bow=.12, lean=.08, ledges=[(.85, .70, .40), (.20, .35, .15)]), [
        lifted(stone(.38, .05, .36, .56, .60, 8211, twist=-10), 1.20), stone(.95, 1.10, .70, .72, .75, 8212, twist=15), stone(-1.7, 1.25, .70, 1.0, .9, 8213, twist=20),
        stone(2.1, 1.5, .62, 1.1, .9, 8214), stone(-.75, 2.0, .30, .55, .50, 8215), stone(2.9, 1.7, .9, 1.1, 1.0, 8216, twist=-15), stone(-2.9, 1.6, .85, 1.2, 1.0, 8217),
    ], dict(half=1.66, speed=2.1)
    K['wf_steps'] = 3600, Wall(8301, wide=9.4, high=4.6, river=1.35, shoulder=.75, deep=.24, bow=.10, lean=.03, ledges=[(3.25, 1.15, .30), (1.75, 1.25, .35), (.45, .80, .25)]), [
        lifted(stone(-.95, 1.05, .85, .85, .8, 8311, twist=10), 3.0), lifted(stone(.95, 2.25, .95, 1.0, .9, 8312, twist=-20), 1.45), lifted(stone(-1.35, 2.30, .60, .80, .7, 8313), 1.45),
        stone(-.55, 3.75, .75, 1.0, .9, 8314, twist=15), stone(1.75, 3.6, 1.0, 1.25, 1.1, 8315, twist=-10), stone(-2.3, 3.5, 1.1, 1.3, 1.1, 8316, twist=20), stone(.65, 4.2, .36, .66, .55, 8317), stone(3.0, 3.4, 1.2, 1.3, 1.1, 8318),
    ], dict(half=1.26, speed=2.1, deep=.34)
    K['wf_tall'] = 3600, Wall(8401, wide=8.8, high=5.6, river=1.72, shoulder=.90, deep=.34, bow=.17, lean=.05, ledges=[(4.6, .10, .30), (2.75, .35, .45), (1.35, .85, .40), (.45, .55, .25)]), [
        lifted(stone(-.72, .06, .56, .42, .55, 8411, twist=10), 5.05), stone(-1.95, 2.35, 1.35, 1.15, 1.1, 8412, twist=15), stone(1.75, 2.45, .95, 1.1, 1.0, 8413, twist=-15),
        stone(.25, 2.75, .48, .85, .7, 8414), stone(-3.0, 2.5, .9, 1.2, 1.0, 8415), stone(3.0, 2.6, 1.3, 1.3, 1.1, 8416, twist=10),
    ], dict(half=1.56, speed=2.5, deep=.40)
    K['wf_spring'] = 3800, Wall(8501, wide=8.6, high=4.0, river=.95, shoulder=2.3, deep=.26, bow=.20, lean=.06, sink=.10, ledges=[(2.55, .55, .35), (1.20, .95, .40), (.35, .50, .25)]), [
        lifted(stone(.10, -1.75, 2.5, 3.6, 3.2, 8511, twist=5, fine=.75, lean=(0, -.05)), 4.72), lifted(stone(.62, .75, .70, .75, .7, 8512, twist=20), 2.35),
        stone(-1.05, 2.45, 1.0, 1.1, 1.0, 8513, twist=-15), stone(1.35, 2.5, .85, 1.1, 1.0, 8514, twist=25), stone(.05, 3.0, .40, .75, .6, 8515), stone(-2.5, 2.4, 1.2, 1.3, 1.1, 8516), stone(2.7, 2.5, 1.0, 1.2, 1.0, 8517),
    ], dict(half=.84, speed=1.9, deep=.30)
    #  the same where more water comes: the source of a river that goes on over a second fall
    K['wf_burst'] = 3800, Wall(8521, wide=8.6, high=4.0, river=1.38, shoulder=2.3, deep=.34, bow=.20, lean=.06, sink=.10, ledges=[(2.55, .55, .35), (1.20, .95, .40), (.35, .50, .25)]), [
        lifted(stone(.10, -1.75, 2.5, 3.6, 3.2, 8511, twist=5, fine=.75, lean=(0, -.05)), 4.72), lifted(stone(.85, .70, .55, .60, .6, 8512, twist=20), 2.35),
        stone(-1.75, 2.45, 1.0, 1.1, 1.0, 8513, twist=-15), stone(1.75, 2.5, .85, 1.1, 1.0, 8514, twist=25), stone(.05, 3.0, .40, .75, .6, 8515), stone(-2.5, 2.4, 1.2, 1.3, 1.1, 8516), stone(2.7, 2.5, 1.0, 1.2, 1.0, 8517),
    ], dict(half=1.22, speed=2.4, deep=.38)
    return K


# --------------------------------------------------------------------------------------------------------------- the water

class Rock:
    """The skins of all rocks as one thing to run against."""

    def __init__(self, parts):
        P, N = [], []
        for l in parts:
            u, v = l.grid(.028)
            p, _ = l.rock(u, v, 2 if l.fine > .6 else 1)
            n = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
            P.append(p.reshape(-1, 3)), N.append(n.reshape(-1, 3))
        P, N = np.vstack(P), np.vstack(N)
        ok = np.isfinite(N).all(1) & (P[:, 1] > UNDER)
        self.p, self.n = P[ok], N[ok]
        self.tree = cKDTree(self.p)

    def far(self, q, many=14):
        """How far off the rock each place is (less than 0: inside) and which way out."""
        d, i = self.tree.query(q, k=many)
        w = 1 / (d + .02) ** 2
        w /= w.sum(1, keepdims=True)
        n = unit((self.n[i] * w[..., None]).sum(1))
        return (((q[:, None] - self.p[i]) * n[:, None]).sum(-1) * w).sum(1), n


def run(rock, wall, how, T=5.2, settle=2.6, dt=1 / 110, size=.082):
    """Lets the river go over the lip as many small bodies of water that take up room, stick to each other a little and slide on the rock. What passes after
    `settle` seconds is noted: rows of [x, y, z, vx, vy, vz, age since the lip, where across the river it came from, how torn, how hard it has just struck]."""
    q = np.random.default_rng([wall.dice, 700])
    H, half, mid = wall.k['high'], how['half'], wall.k.get('mid', 0)
    deep = how.get('deep', .26)
    a_row = np.stack([g.ravel() for g in np.meshgrid(np.arange(-half + size / 2, half, size), np.arange(H - .02 - deep, H - .01, size))], -1)
    P, V, M = np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 4))  # M: age, lane, torn, struck
    seen_, ends, owe = [], [], 0.0
    for s in range(int(T / dt)):
        owe += how['speed'] * dt / size
        while owe >= 1:
            owe -= 1
            n = len(a_row)
            new = np.stack([a_row[:, 0] + mid, a_row[:, 1], np.full(n, -1.35 + owe * size)], -1) + q.normal(0, size * .12, (n, 3))
            shy = np.clip((half - np.abs(a_row[:, 0])) / .5, .35, 1)
            P, V = np.vstack([P, new]), np.vstack([V, np.stack([0 * shy, 0 * shy, how['speed'] * (.6 + .4 * shy)], -1)])
            M = np.vstack([M, np.stack([0 * shy, a_row[:, 0], 0 * shy, 0 * shy], -1)])
        V[:, 1] -= G * dt
        N = P + V * dt
        M[:, 3] = 0
        for _ in range(2):  # they push each other apart
            pair = cKDTree(N).query_pairs(size, output_type='ndarray')
            if len(pair):
                d = N[pair[:, 0]] - N[pair[:, 1]]
                l = np.maximum(np.linalg.norm(d, axis=1), 1e-6)
                c = d * ((size - l) / l * .5 * .55)[:, None]
                for j in range(3):
                    N[:, j] += np.bincount(pair[:, 0], c[:, j], len(N)) - np.bincount(pair[:, 1], c[:, j], len(N))
        f, n = rock.far(N, 6)
        keep = size * .5
        touch = f < keep
        N = np.where(touch[:, None], N + n * (keep - f)[:, None], N)
        W = (N - P) / dt
        into = np.maximum(-(V * n).sum(1), 0) * touch
        W = np.where(touch[:, None], W * (1 - 1.6 * dt), W)
        fast = np.linalg.norm(W, axis=1)
        W *= np.minimum(1, (np.linalg.norm(V, axis=1) + 1.2) / np.maximum(fast, 1e-6))[:, None]  # (none is shot out)
        if len(pair):  # neighbours take each other along
            dv = (W[pair[:, 0]] - W[pair[:, 1]]) * .035
            for j in range(3):
                W[:, j] += np.bincount(pair[:, 1], dv[:, j], len(N)) - np.bincount(pair[:, 0], dv[:, j], len(N))
        slow = touch & (np.linalg.norm(W, axis=1) < 1.0)
        W += (slow * 5.0 * dt)[:, None] * np.array([0, 0, 1.0])
        P, V = N, W
        M[:, 0] += dt * (P[:, 2] > -.05)
        M[:, 2] += np.where(into > .8, into, 0) * .30
        M[:, 3] = into
        out = P[:, 2] < -1.55
        gone = out | (P[:, 1] < .02) & (P[:, 2] > .1) | (np.abs(P[:, 0]) > wall.k['wide'] / 2) | (P[:, 1] < UNDER)
        if s * dt > settle:
            seen_.append(np.hstack([P, V, M]))
            ends.append(np.hstack([P, V, M])[gone & ~out & (np.abs(P[:, 0]) < wall.k['wide'] / 2)])
        P, V, M = P[~gone], V[~gone], M[~gone]
    return np.vstack(seen_), np.vstack(ends), len(seen_)


UP, OUT_ = np.array([0, .8660254, -.5]), np.array([0, .5, .8660254])  # as the camera sees a fall that comes towards it


def streams(vx, vy, some, age, lane, fine, lip):
    """Two fields to draw moving water by: seconds, which grow along the way it runs just as it runs, and the breadth across that way, one to a unit.
    They come as near to that everywhere as one smooth sheet can (least squares)."""
    from scipy.sparse import coo_matrix, vstack
    from scipy.sparse.linalg import spsolve
    ny, nx = vx.shape
    w = np.clip(some / np.quantile(some[some > 1e-3], .5), .004, 1)
    vy = np.where(vy > -.45, -.45 + .15 * np.minimum(vy + .45, .6), vy)  # (what is thrown up comes down again: no whirls)
    sp = np.maximum(np.hypot(vx, vy), .35)
    i = np.arange(nx * ny).reshape(ny, nx)
    a = i[:-1, :-1].ravel()
    rows = np.arange(len(a))
    n = nx * ny
    Dx = coo_matrix((np.r_[np.full(len(a), -.5), np.full(len(a), .5), np.full(len(a), -.5), np.full(len(a), .5)] / fine, (np.tile(rows, 4), np.r_[a, a + 1, a + nx, a + nx + 1])), (len(a), n)).tocsr()
    Dy = coo_matrix((np.r_[np.full(len(a), -.5), np.full(len(a), -.5), np.full(len(a), .5), np.full(len(a), .5)] / fine, (np.tile(rows, 4), np.r_[a, a + 1, a + nx, a + nx + 1])), (len(a), n)).tocsr()
    cut = lambda m: m[:-1, :-1].ravel()
    ux, uy, W, S = cut(vx / sp), cut(vy / sp), cut(w) ** .5, cut(sp)
    along = Dx.multiply(ux[:, None]).tocsr() + Dy.multiply(uy[:, None]).tocsr()
    cross = Dx.multiply(-uy[:, None]).tocsr() + Dy.multiply(ux[:, None]).tocsr()  # (to the right of water that falls)
    out = []
    even = lambda a: ndimage.gaussian_filter(a, 1.6, mode='nearest')  # (what flips from point to point the sums do not see)
    from scipy.sparse import diags, identity
    lap = Dx.T @ Dx + Dy.T @ Dy
    for ka, kc, want_a, want_c, start in ((1.0, .10, 1 / S, 0 * S, age), (1.0, .55, 0 * S, 1 + 0 * S, lane)):
        M, b = 0, 0
        for D, k, want in ((along, ka, want_a), (cross, kc, want_c)):
            Q = diags((W * k) ** 2)
            M, b = M + D.T @ Q @ D, b + D.T @ (Q @ want)
        hold = diags(1e-4 * w.ravel() + (.5 * lip.ravel() if want_a[0] else 0))  # (all of it leaves the lip at 0)
        start = np.where(lip, 0, start) if want_a[0] else start
        out.append(even(spsolve((M + hold + 1.2e-2 * lap + 1e-9 * identity(n)).tocsc(), b + hold @ start.ravel()).reshape(ny, nx)))
    return out


def sheet(rock, wall, how, fine=.045, mesh=.160):
    """The front of the water, seen from the camera, as a grid of (x, up the picture)."""
    A, ends, frames = run(rock, wall, how)
    A = A[~((A[:, 1] > wall.k['high'] + .10) & (A[:, 2] < .5))]  # (what leaps up before the lip)
    X = np.stack([A[:, 0], A[:, :3] @ UP, A[:, :3] @ OUT_], -1)
    lo, hi = X.min(0) - .3, X.max(0) + .3
    nx, ny = int((hi[0] - lo[0]) / fine) + 1, int((hi[1] - lo[1]) / fine) + 1
    c = ((X[:, :2] - lo[:2]) / fine).astype(int)
    k = c[:, 1] * nx + c[:, 0]
    much = np.bincount(k, minlength=nx * ny)
    #  its front: what lies among the foremost there
    top = np.full(nx * ny, -1e9)
    np.maximum.at(top, k, X[:, 2])
    top = ndimage.percentile_filter(np.where(much > 0, top, -9).reshape(ny, nx), 60, 5).ravel()
    fore = X[:, 2] > top[k] - .28
    f = lambda a, s: ndimage.gaussian_filter(a, s)
    n = np.bincount(k[fore], minlength=nx * ny).reshape(ny, nx).astype(float)
    S = 1.5
    base = f(n, S)

    def mean(a):
        return f(np.bincount(k[fore], a[fore], nx * ny).reshape(ny, nx), S) / np.maximum(base, 1e-6)
    maps = dict(depth=mean(X[:, 2]) + .03, t=mean(A[:, 6]), lane=mean(A[:, 7]), torn=mean(A[:, 8]), speed=mean(np.linalg.norm(A[:, 3:6], axis=1)))
    vx, vy = f(mean(A[:, 3]), 2.6), f(mean(A[:, 3:6] @ UP), 2.6)
    lip = (np.abs(maps['depth'] * OUT_[2] + (lo[1] + np.arange(ny)[:, None] * fine) * UP[2]) < .12) & (base > .1)
    maps['t'], maps['lane'] = streams(vx, vy, base, maps['t'], maps['lane'], fine, lip)
    thick = f(much.reshape(ny, nx).astype(float), 1.2) / frames * .082 ** 3 / fine ** 2  # units of water one looks through
    d, _ = rock.far((lo[0] + (np.arange(nx * ny) % nx + .5) * fine)[:, None] * [1, 0, 0] + (lo[1] + (np.arange(nx * ny) // nx + .5) * fine)[:, None] * UP + maps['depth'].ravel()[:, None] * OUT_, 6)
    j = max(int(round(mesh / fine)), 1)
    take = lambda a: a[::j, ::j]
    gx, gy = np.meshgrid(lo[0] + (np.arange(0, nx, j) + .5) * fine, lo[1] + (np.arange(0, ny, j) + .5) * fine)
    p = gx[..., None] * np.array([1, 0, 0]) + gy[..., None] * UP + take(maps['depth'])[..., None] * OUT_
    return dict(p=p, lane=take(maps['lane']), t=take(maps['t']), torn=take(maps['torn']), speed=take(maps['speed']), thick=take(thick), some=take(base) > .02 * frames ** .5 * .2,
                off=np.clip(take(d.reshape(ny, nx)), 0, 1.5), ends=ends, all=A, maps=dict(maps, thick=thick, lo=lo, fine=fine))


def pool(sh, how, wall, size=(7.0, 7.4), grid=.27):
    """Foam in the lower water: what has struck drives out and down the river and thins out."""
    end = sh['ends'][:, :3]
    q = np.random.default_rng([wall.dice, 900])
    n = 60000
    i = q.integers(0, len(end), n)
    p = end[i][:, [0, 2]] + q.normal(0, .12, (n, 2))
    a = q.uniform(0, math.tau, n)
    v = np.stack([np.cos(a), np.sin(a) * .8 + .35], -1) * q.uniform(.4, 2.3, n)[:, None]
    lo = np.array([-size[0] / 2, end[:, 2].min() - 1.0])
    nx, nz = int(size[0] / grid) + 1, int(size[1] / grid) + 1
    much, mv, boil = np.zeros((nz, nx)), np.zeros((nz, nx, 2)), np.zeros((nz, nx))
    dt = .04
    for s in range(120):
        w = math.exp(-s * dt / 1.5)
        c = ((p - lo) / grid).round().astype(int)
        inn = (c >= 0).all(1) & (c[:, 0] < nx) & (c[:, 1] < nz)
        k = c[inn, 1] * nx + c[inn, 0]
        much += np.bincount(k, minlength=nx * nz).reshape(nz, nx) * w
        for j in range(2):
            mv[..., j] += np.bincount(k, v[inn, j], nx * nz).reshape(nz, nx) * w
        if s < 5:
            boil += np.bincount(k, minlength=nx * nz).reshape(nz, nx)
        wall_x = np.abs(p[:, 0]) - (how['half'] + .75)  # the banks turn it down the river
        v = v * (1 - 2.0 * dt) + np.array([0, .95]) * 2.0 * dt - np.stack([np.sign(p[:, 0]) * np.maximum(wall_x, 0) * 3 * dt, 0 * a], -1)
        p = p + v * dt + q.normal(0, .015, p.shape)
    mv /= np.maximum(much, 1e-6)[..., None]
    f = lambda a, s: ndimage.gaussian_filter(a, s)
    much, boil = f(much, 1.0), f(boil, .9)
    x, z = np.meshgrid(lo[0] + np.arange(nx) * grid, lo[1] + np.arange(nz) * grid)
    return dict(x=x, z=z, foam=np.clip(much / np.quantile(much, .97), 0, 1), boil=np.clip(boil / np.quantile(boil, .985), 0, 1), way=np.stack([f(mv[..., j], 1.2) for j in range(2)], -1))


def strikes(sh, wall, many=26):
    """Places where spray flies up: [x, y, z, how much], most of them where the water meets the pool."""
    q = np.random.default_rng([wall.dice, 950])
    E, A = sh['ends'], sh['all']
    lo, hi = np.quantile(E[:, 0], [.04, .96])
    zlo, zhi = np.quantile(E[:, 2], [.03, .97])
    E, A = E[(E[:, 0] > lo) & (E[:, 0] < hi) & (E[:, 2] > zlo) & (E[:, 2] < zhi)], A[(A[:, 0] > lo) & (A[:, 0] < hi)]
    out = [[*E[i, :2] * [1, 0] + [0, .03], E[i, 2], 1.0] for i in q.choice(len(E), many * 2 // 3, replace=False)]
    hard = A[(A[:, 9] > 1.4) & (A[:, 1] > .35)]
    if len(hard):
        for i in q.choice(len(hard), many // 3, p=hard[:, 9] / hard[:, 9].sum()):
            out.append([*hard[i, :3], min(hard[i, 9] / 4, 1) * .7])
    return [[round(float(a), 3) for a in r] for r in out]


# ----------------------------------------------------------------------------------------------------------------- files

def write(path, meshes):
    """{name: dict(p, n, uv, uv2, color, t)} -> one glb."""
    blob, views, acc, ms, nodes = b'', [], [], [], []

    def put(a, kind, comp, target):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target))
        r = dict(bufferView=len(views) - 1, componentType=comp, count=a.size if kind == 'SCALAR' else len(a), type=kind)
        if kind == 'VEC3':
            r.update(min=[float(v) for v in a.min(0)], max=[float(v) for v in a.max(0)])
        acc.append(r)
        blob += a.tobytes()
        return len(acc) - 1
    for name, m in meshes.items():
        at = {}
        for k, key, kind in (('p', 'POSITION', 'VEC3'), ('n', 'NORMAL', 'VEC3'), ('uv', 'TEXCOORD_0', 'VEC2'), ('uv2', 'TEXCOORD_1', 'VEC2'), ('color', 'COLOR_0', 'VEC4')):
            if k in m:
                at[key] = put(np.ascontiguousarray(m[k]).astype('<f4'), kind, 5126, 34962)
        nodes.append(dict(mesh=len(ms), name=name))
        ms.append(dict(name=name, primitives=[dict(attributes=at, indices=put(m['t'].ravel().astype('<u4'), 'SCALAR', 5125, 34963), mode=4)]))
    blob += b'\0' * (-len(blob) % 4)
    head = json.dumps(dict(asset=dict(version='2.0', generator='falls.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])).encode()
    head += b' ' * (-len(head) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)) + struct.pack('<I4s', len(head), b'JSON') + head + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def normals(p, t):
    fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    return unit(np.stack([sum(np.bincount(t[:, k], fn[:, j], len(p)) for k in range(3)) for j in range(3)], -1))


def water_mesh(sh, how):
    p, (ny, nx) = sh['p'], sh['t'].shape
    out = p @ OUT_
    leaps = ndimage.maximum_filter(np.where(sh['thick'] > .003, out, -9), 3) - ndimage.minimum_filter(np.where(sh['thick'] > .003, out, 9), 3)  # (a sheet drawn from water in front to water far behind it is none)
    color = np.stack([np.clip(sh['torn'] / 3, 0, 1), np.clip(sh['thick'] / .5, 0, 1), step(-1.15, -.75, p[..., 2]) * step(1.5, .75, leaps), np.clip(sh['off'], 0, 1)], -1)
    f = R.cells_of(nx, ny)
    f = f[ndimage.binary_dilation(sh['thick'] > .003).ravel()[f].all(1)]
    jump = np.ptp((p.reshape(-1, 3) @ OUT_)[f], axis=1)
    f = f[jump < 2.4]
    tri = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
    keep, back = np.unique(tri, return_inverse=True)
    tri = back.reshape(-1, 3)
    P = p.reshape(-1, 3)[keep]
    take = lambda a: a.reshape(-1, *a.shape[2:])[keep]
    return dict(p=P, n=normals(P, tri), uv=np.stack([take(sh['lane']), take(sh['t'])], -1), uv2=np.stack([take(sh['off']), take(sh['speed'])], -1), color=take(color), t=tri)


def pool_mesh(po):
    nz, nx = po['x'].shape
    f = R.cells_of(nx, nz)
    some = po['foam'].ravel() > .03
    f = f[some[f].any(1)]
    f = f[:, ::-1]
    tri = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
    keep, back = np.unique(tri, return_inverse=True)
    x, z = po['x'].ravel()[keep], po['z'].ravel()[keep]
    P = np.stack([x, np.zeros_like(x), z], -1)
    c = np.stack([po['foam'].ravel()[keep], po['boil'].ravel()[keep], step(.03, .12, po['foam'].ravel()[keep]), np.ones(len(keep))], -1)
    return dict(p=P, n=np.tile([0., 1, 0], (len(P), 1)), uv=np.stack([x, z], -1), uv2=po['way'].reshape(-1, 2)[keep], color=c, t=back.reshape(-1, 3))


# ----------------------------------------------------------------------------------------------------------------- the rock

def rock_mesh(parts, many, place=None):
    forms, grids = [], []
    for l in parts:
        u, v = l.grid(.045 if isinstance(l, Wall) else .04)
        forms.append(l.rock(u, v, 3)[0])
        grids.append((u, v))
    vis = [ndimage.binary_dilation(s, iterations=2) for s in R.seen(forms, -.30, eyes=[R.way(a, 30) for a in (0, -35, 35)])]
    big = [max(float((np.linalg.norm(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)), axis=-1) * s).sum()), 1e-3) ** .8 for p, s in zip(forms, vis)]
    got, box = [], []
    for k, (p, s, (u, v)) in enumerate(zip(forms, vis, grids)):
        f = R.cells_of(p.shape[1], p.shape[0])
        f = f[s.ravel()[f].all(1)]
        uv = np.stack([u.ravel(), v.ravel()], -1)
        a, b, c = R.thinned(p.reshape(-1, 3), uv, f, many * big[k] / sum(big))
        if not isinstance(parts[k], Wall):
            a, b, c = R.crest(a, b, c, p.reshape(-1, 3), uv, 0)
        got.append((a, b, c))
        box.append((float(u[s].min()), float(v[s].min()), float(u[s].max()), float(v[s].max())))
    return forms, got, box


def wetness(p, X):
    """How wet the rock is at places p: from the threads of water."""
    pts = X
    d, _ = cKDTree(pts).query(p.reshape(-1, 3))
    return d.reshape(p.shape[:-1])


def made(name, fast=False):
    many, wall, stones, how = kinds()[name]
    parts = [wall] + stones
    rock = Rock(parts)
    sh = sheet(rock, wall, how)
    po = pool(sh, how, wall)
    print(name, 'falls for', np.round(np.median(sh['ends'][:, 6]), 2), 's', flush=True)
    return many, parts, how, sh, po


def sent(name):
    many, _, how, sh, po = made(name)
    sh.pop('maps')
    sh['all'] = sh['all'][::7].astype('f4')
    return many, None, how, sh, po


def main():
    args = dict((a[2:].split('=') + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--'))
    to = R.HOME if 'install' in args else OUT
    os.makedirs(to, exist_ok=True)
    names = [n for n in kinds() if 'only' not in args or n in args['only'].split(',')]
    info, rows, all_ = {}, [], {}
    import multiprocessing
    pool_ = multiprocessing.get_context('spawn').Pool(min(4, len(names)))
    for name, one in zip(names, pool_.map(sent, names, 1)):
        many, parts, how, sh, po = one
        parts = [kinds()[name][1]] + kinds()[name][2]
        forms, got, box = rock_mesh(parts, many)
        all_[name] = parts, how, sh, po, forms, got
        for k, (l, b) in enumerate(zip(parts, box)):
            u, v = np.meshgrid(np.linspace(b[0], b[2], 60), np.linspace(b[1], b[3], 60))
            p = l.at(u, v)
            w = np.quantile(np.linalg.norm(np.diff(p, axis=1), axis=-1).sum(1), .80)
            h = np.median(np.linalg.norm(np.diff(p, axis=0), axis=-1).sum(0))
            rows.append(((name, k), b, w * 62, h * 62))
        #  how far the rock reaches towards the viewer, over the breadth of the piece in 16 parts (nobody walks there)
        R_ = np.vstack([p.reshape(-1, 3) for p in forms])
        R_ = R_[R_[:, 1] > .30]
        part = np.clip(((R_[:, 0] / parts[0].k['wide'] + .5) * 16).astype(int), 0, 15)
        reach = [round(float(np.quantile(R_[part == i, 2], .985)), 2) for i in range(16)]
        info[name] = dict(reach=reach, high=parts[0].k['high'], half=how['half'], wide=parts[0].k['wide'], strikes=strikes(sh, parts[0]), foot=[round(float(x), 2) for x in np.median(sh['ends'][:, :3], 0)])
    if 'fast' in args:
        R.SHEET = 1024
    else:
        R.SHEET = 2048
    chart = R.charts(rows)
    A = np.zeros((R.SHEET, R.SHEET, 4)); A[:] = .5, .5, 1, .6
    B = np.zeros((R.SHEET, R.SHEET, 4)); B[:] = .22, .21, .20, 0
    for name, (parts, how, sh, po, forms, got) in all_.items():
        coarse = []
        for l in parts:
            u, v = l.grid(.06)
            coarse.append(l.rock(u, v, 3)[0])
        light = R.open_sky(coarse, samples=32 if 'fast' in args else 96)
        meshes, at = [], 0
        for k, l in enumerate(parts):
            b, (x, y, w, h) = chart[name, k]
            a, c = R.paint(l, chart[name, k], ndimage.gaussian_filter(light[k], .7), l.dice)
            uu = b[0] + (np.arange(w) + .5 - R.EDGE) / (w - 2 * R.EDGE) * (b[2] - b[0])
            vv = b[3] - (np.arange(h) + .5 - R.EDGE) / (h - 2 * R.EDGE) * (b[3] - b[1])
            u, v = np.meshgrid(np.clip(uu, -1, 1), np.clip(vv, 0, .9995))
            p = l.at(u, v)
            d = wetness(p, sh['all'][::14, :3]) + .10 * waves(p.reshape(-1, 3), .5, l.dice + 400).reshape(d_shape(p)) + .06 * waves(p.reshape(-1, 3), .16, l.dice + 401).reshape(d_shape(p))
            wet = np.maximum(step(.75, .22, d), step(.42, .10, p[..., 1] + .07 * waves(p.reshape(-1, 3), .4, l.dice + 402).reshape(d_shape(p))))
            green = step(1.5, .55, d) * step(.12, .45, d)
            #  moss thrives in the spray beside it: more of what is there already
            grown = np.clip(c[..., 3] * (1 + 1.2 * green), 0, 1) * (1 - .85 * step(.30, .10, d))
            bare = c[..., :3]
            lush = np.array([.050, .085, .018]) * (.55 + .9 * np.clip(bare.mean(-1, keepdims=True) / .12, 0, 1.4))
            more = np.clip(green * step(.10, .45, a[..., 1] * 2 - 1 + .25 * waves(p.reshape(-1, 3), .35, l.dice + 403).reshape(d_shape(p))) * .85, 0, 1)
            bare = bare * (1 - more[..., None]) + lush * more[..., None]
            bare = bare * (1 - .52 * wet[..., None]) * (np.array([.92, .98, 1.0]) * wet[..., None] + 1 - wet[..., None])
            A[y:y + h, x:x + w], B[y:y + h, x:x + w] = a, np.concatenate([bare, (np.maximum(grown, more) * .5 * (1 - wet) + wet)[..., None] if False else np.clip(wet, 0, 1)[..., None]], -1)
            q, uv, t = got[k]
            meshes.append((q, R.on_sheet(chart[name, k], uv), t + at))
            at += len(q)
        P, UV, T = [np.vstack([m[i] for m in meshes]) for i in range(3)]
        write(os.path.join(to, name + '.glb'), {name: dict(p=P, n=normals(P, T), uv=UV, t=T)})
        wm, pm = water_mesh(sh, how), pool_mesh(po)
        write(os.path.join(to, name + '_water.glb'), {name + '_water': wm})
        write(os.path.join(to, name + '_pool.glb'), {name + '_pool': pm})
        info[name]['triangles'] = [len(T), len(wm['t']), len(pm['t'])]
        print(name, info[name]['triangles'], flush=True)
    from PIL import Image
    rgb = np.clip(B[..., :3], 0, 1)
    B[..., :3] = np.where(rgb < .0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - .055)
    for n, a in (('wf_rock_n', A), ('wf_rock_c', B)):
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(os.path.join(to, n + '.png'))
    with open(os.path.join(to, 'wf_kit.json'), 'w') as f:
        json.dump(info, f, indent='\t')


def d_shape(p):
    return p.shape[:-1]


if __name__ == '__main__':
    main()
