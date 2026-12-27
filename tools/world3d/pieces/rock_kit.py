"""Rock pieces of the mountains, version 6 (board S5-07): boulders, outcrops, buttresses, a peak, with their surface.

  python3 tools/world3d/pieces/rock_kit.py [--only=mk_buttress_a,mk_peak_a] [--grey] [--install]

Needs numpy, scipy, Pillow and bpy (only for its open sky light, for thinning meshes out and to read the owner's rock piles). The same seeds give the same rocks.
--grey: only build/world3d/rock_kit/<id>.glb and <id>_high.glb to look at the shapes. Without it the sheet of all pieces is made as well (all of
them always: they share it); --install writes to assets/world3d/pieces: <id>.glb, <id>_lo.glb, mk_rock_n.png, mk_rock_c.png, mk_grain.png, mk_kit.json.

How a rock is made.
  1. A LUMP is one broad, convex mass (dome): a rounded box that leans back, drawn in rows round it and columns up it.
  2. Its skin is broken into CELLS, four sizes of them, each irregular and longer than wide, standing with the grain: ribs with dark clefts between
     them, slabs, chips, crumbs. Every cell is a flat piece of its own: it stands a little out or back, is tilted its own way, and ends in a step.
  3. A PIECE is some lumps of different height that stand close together, the low ones before the high ones.
  4. The mesh for the game is that skin thinned out, without what the camera can never see; what is finer lies in the sheet: which way the skin
     looks (in the piece's own space), how open it lies, its colour. The sheet is worked out on the same rows and columns, so nothing is baked across.
Boulders start from the planes of single stones of the owner's ("Rock Pile.glb", "Rock Pile 2.glb").

A piece stands on y = 0 (it goes on below), x to the right, z towards the viewer. In the game it is turned 45 degrees, give or take 20, or mirrored; its
back is open.
"""
import functools, json, math, multiprocessing, os, struct, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.environ.get('ROCK_OUT') or os.path.join(REPO, 'build', 'world3d', 'rock_kit')
HOME = os.path.join(REPO, 'assets', 'world3d', 'pieces')
PILES = os.path.join(REPO, '3d assets', 'Google Colab Assets', 'Outputs', 'Mine')
UNDER = -.5  # so deep the rocks go into the ground
SHEET = 2048
DICE = int(os.environ.get('DICE', 0)) * 1000  # (to look at others)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def way(az, el=0.0):
    """A direction: az degrees to the right of the viewer, el degrees up."""
    a, e = np.radians(az), np.radians(el)
    return np.stack(np.broadcast_arrays(np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)), -1)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def waves(p, size, seed, many=9):
    """A slow swell through space, about -1 to 1, its waves `size` long."""
    q = np.random.default_rng([seed, 77])
    k = unit(q.normal(0, 1, (many, 3))) * (math.tau / size) * q.uniform(.6, 1.7, (many, 1))
    f, out = q.uniform(0, math.tau, many), 0
    for i in range(many):
        out = out + np.sin(p @ k[i] + f[i])
    return out * math.sqrt(2 / many) * .6


# ------------------------------------------------------------------------------------------------------------ the owner's stones

class Solid:
    """What lies behind all of its planes: rows of nx, ny, nz, d (n . p <= d). `skin` = the plane is weathered rock, not a split."""

    def __init__(self, planes, skin=None):
        self.planes = np.asarray(planes, float).reshape(-1, 4)
        self.skin = np.ones(len(self.planes), bool) if skin is None else np.asarray(skin, bool)
        self._faces = None

    def cut(self, n, d, skin=True):
        use = [i for i, _ in self.faces]  # (planes that no longer touch it are dropped)
        return Solid(np.vstack([self.planes[use], [*n, d]]), np.append(self.skin[use], skin))

    @property
    def faces(self):
        """[(plane, corners)], each corner list anticlockwise from outside."""
        if self._faces is None:
            out = []
            for i, p in enumerate(self.planes):
                n = p[:3]
                a = unit(np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]))
                b = np.cross(n, a)
                poly = np.array([p[3] * n + 60 * (x * a + y * b) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
                for j, q in enumerate(self.planes):
                    if j == i:
                        continue
                    if n @ q[:3] > .99999:
                        if q[3] < p[3] - 1e-9 or (abs(q[3] - p[3]) <= 1e-9 and j < i):
                            poly = poly[:0]
                        if len(poly) == 0:
                            break
                        continue
                    s = poly @ q[:3] - q[3]
                    if (s <= 1e-9).all():
                        continue
                    if (s > -1e-9).all():
                        poly = poly[:0]
                        break
                    new = []
                    for k in range(len(poly)):
                        m = (k + 1) % len(poly)
                        if s[k] <= 0:
                            new.append(poly[k])
                        if (s[k] < 0) != (s[m] < 0) and s[k] != s[m]:
                            new.append(poly[k] + (poly[m] - poly[k]) * s[k] / (s[k] - s[m]))
                    poly = np.array(new)
                    if len(poly) < 3:
                        break
                if len(poly) >= 3:
                    keep = [k for k in range(len(poly)) if np.linalg.norm(poly[k] - poly[k - 1]) > 1e-4]
                    if len(keep) >= 3:
                        out.append((i, poly[keep]))
            self._faces = out
        return self._faces

    @property
    def points(self):
        return np.vstack([f for _, f in self.faces]) if self.faces else np.zeros((0, 3))


_piles = {}


def stone(pile, px, reach, many=11, seed=1):
    """The planes of one stone of the owner's: where it lies in the plan of the pile (x, y) and how far it reaches. Its faces are gathered by the
    way they look; each group gives a plane. Returned with the stone's middle on the ground at 0 and 1 unit wide."""
    if pile not in _piles:
        import bpy
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(PILES, pile))
        o = next(o for o in bpy.data.objects if o.type == 'MESH')
        v = np.array([o.matrix_world @ c.co for c in o.data.vertices])
        o.data.calc_loop_triangles()
        t = np.array([t.vertices[:] for t in o.data.loop_triangles])
        _piles[pile] = v[t]
    t = _piles[pile]
    mid = t.mean(1)
    near = np.hypot(mid[:, 0] - px[0], mid[:, 1] - px[1]) < reach
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(n, axis=1)
    n = n / np.maximum(area, 1e-12)[:, None]
    floor_ = np.quantile(mid[near][:, 2], .04)
    out = (mid - [px[0], px[1], floor_ + reach * .25])
    near &= (n * out).sum(1) > 0  # (only what looks away from its middle)
    near &= mid[:, 2] > floor_ + .10 * reach
    t, mid, n, area = t[near], mid[near], n[near], area[near]
    left, planes = area.copy(), []
    for _ in range(many):
        # the direction with most rock round it
        pick = np.random.default_rng(seed).choice(len(n), 300, p=left / left.sum())
        score = ((n[pick] @ n.T) > .93) @ left
        c = n[pick[score.argmax()]]
        for _ in range(4):
            g = (n @ c) > .92
            c = unit((n[g] * left[g, None]).sum(0) + c * 1e-9)
        g = (n @ c > .90) & (left > 0)
        if left[g].sum() < .008 * area.sum():
            break
        d = (mid @ c)[g]
        o = np.argsort(d)
        w = np.cumsum(left[g][o])
        planes.append([*c, d[o][np.searchsorted(w, w[-1] * .55)]])
        left[g] = 0
        if left.sum() <= 0:
            break
    planes = np.array(planes)
    wide = 2 * reach
    planes[:, 3] = (planes[:, 3] - planes[:, :3] @ np.array([px[0], px[1], floor_])) / wide
    p = np.c_[planes[:, 0], planes[:, 2], -planes[:, 1], planes[:, 3]]  # z up -> y up
    return p


def boulder(pile, at, reach, size, turn=0, tall=.72, many=12, seed=1, dome=(7, 6, 3)):
    """A boulder `size` wide from one of the owner's stones. His lie half in the floor of the pile and are flat below: here the stone is stretched to
    `tall` x size, and a loose dome of planes takes off what hangs over and what is too pointed."""
    p = stone(pile, at, reach, many)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    p[:, :3] = p[:, :3] @ np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    for k in range(len(p)):  # (what looked down now looks a little up: a boulder in the ground is widest at its foot)
        if p[k, 1] < .10:
            n = unit([p[k, 0], .10 * math.hypot(p[k, 0], p[k, 2]) + 1e-6, p[k, 2]])
            p[k] = [*n, min(max(p[k, 3], .36), .55)]
    top = Solid(np.vstack([p, [[*way(k), .55] for k in (0, 90, 180, 270)], [[0, 1, 0, 2], [0, -1, 0, 0]]])).points[:, 1].max()
    p[:, 1] /= tall / top
    p /= np.linalg.norm(p[:, :3], axis=1)[:, None]
    p[:, 3] *= size
    q = np.random.default_rng([seed, 3])
    r = np.array([.53, tall * 1.03, .53]) * size
    cap = []
    for el, n in zip((9, 36, 66), dome):
        a0 = q.uniform(0, 360)
        for i in range(n):
            d = way(a0 + (i + q.uniform(-.25, .25)) * 360 / n, el + q.uniform(-6, 6))
            cap.append([*d, np.linalg.norm(d * r) * q.uniform(.86, 1.06)])
    return Solid(np.vstack([p, cap, [0, -1, 0, .25]]), [True] * (len(p) + len(cap)) + [False])


# ------------------------------------------------------------------------------------------------------------------- lumps

class Lump:
    """One mass of rock. at(u, v): its smooth form, u -1 to 1 round it (0 = towards the viewer), v 0 to 1 from under the ground over the crest."""

    def __init__(self, x, z, h, w, d, dice, lean=(0, -.12), box=.66, top=.66, tilt=0.0, flare=.10, rib=1.0, fine=1.0, grain=1.0, tone=0.0, planes=None, ridge=1.3, twist=None, rough=1.0):
        self.x, self.z, self.h, self.w, self.d, self.dice = x, z, h, w, d, dice + DICE
        self.lean, self.box, self.top, self.tilt, self.flare, self.rib, self.fine, self.grain, self.tone, self.planes, self.ridge = lean, box, top, tilt, flare, rib, fine, grain, tone, planes, ridge
        self.rough = rough
        self.twist = math.radians(np.random.default_rng([self.dice, 5]).uniform(-28, 28) if twist is None else twist)
        f = np.linspace(0, math.pi / 2, 400)
        self.r = np.r_[1 + flare * .3, np.cos(f) ** box * (1 + flare * (1 - np.sin(f)) ** 2)]
        self.y = np.r_[UNDER / h, np.sin(f) ** top]
        self.y[1] = 0
        self.r[-1] = 0
        s = np.r_[0, np.cumsum(np.hypot(np.diff(self.r) * (w + d) / 4, np.diff(self.y) * h))]
        self.long = s[-1]
        self.s = s / s[-1]
        self.levels = self._cells()

    def at(self, u, v):
        v = np.clip(v, 0, 1)
        r, y = np.interp(v, self.s, self.r), np.interp(v, self.s, self.y)
        az = np.radians(128 + 52 * step(.60, .97, y)) * (.74 * u + .26 * u ** 3)
        sx, cz = np.sin(az), np.cos(az)
        if self.planes is not None:  # a stone of the owner's
            el = np.arctan2(np.maximum(y, 0) * self.h, np.maximum(r, 1e-4) * self.w * .5)
            dirs = np.stack([sx * np.cos(el), np.sin(el), cz * np.cos(el)], -1)
            c = np.maximum(dirs @ self.planes[:, :3].T, 1e-3)
            t = self.planes[:, 3] / c
            m = t.min(-1, keepdims=True)
            t = m[..., 0] - .085 * self.w * np.log(np.exp(-(t - m) / (.085 * self.w)).sum(-1))  # (its edges a little worn)
            p = dirs * t[..., None]
            p[..., 1] = np.where(y < 0, y * self.h, p[..., 1])
        else:
            #  its plan is a rounded diamond: one flank looks to the light, the other away from it, with a ridge between them
            bent = az - self.twist - .22 * np.sin(y * self.h * 1.1 + self.dice) - .10 * np.sin(y * self.h * 2.9 + self.dice * 2)  # (the ridge is no straight line)
            sx, cz = np.sqrt(np.sin(bent) ** 2 + .012), np.sqrt(np.cos(bent) ** 2 + .012)
            e = self.ridge
            k = r * .5 * ((sx ** e + cz ** e) ** (-1 / e))
            px, pz = np.sin(az) * k * self.w, np.cos(az) * k * self.d
            up = y * self.h
            up = up * (1 + self.tilt * px / self.w * step(.1, .8, y))
            pz = pz - .24 * self.d * step(.45, 1.0, y)  # (the crest lies back: where all columns meet nobody looks at it)
            k = np.maximum(y, 0) ** 1.25 * self.h
            p = np.stack([px + self.lean[0] * k, up, pz + self.lean[1] * k], -1)
            much = .055 * min(self.w, self.h)
            slow = p * [1, .55, 1] + [self.dice * 1.7 % 50, 0, 0]
            p = p + np.stack([waves(slow, 3.4, self.dice), .55 * waves(slow, 2.6, self.dice + 1), waves(slow, 3.4, self.dice + 2)], -1) * much * step(1.0, .8, v)[..., None] * step(-.02, .15, y)[..., None]
        return p + [self.x, 0, self.z]

    def skin(self, u, v):
        """Its smooth form with the way it looks there."""
        e = 2e-3
        p = self.at(u, v)
        a = self.at(u + e, v) - self.at(u - e, v)
        b = self.at(u, np.minimum(v + e, .9985)) - self.at(u, np.minimum(v, .9985) - e)
        n = unit(np.cross(a, b))
        o = step(.955, .99, v)[..., None]  # (at the crest, where all columns meet: straight up)
        return p, unit(n * (1 - o) + o * np.array([0, 1, 0]))

    def grid(self, much):
        """Rows and columns about `much` apart."""
        wide = (self.w + self.d) * 1.45
        nu, nv = max(int(wide / much), 24), max(int(self.long / much), 16)
        return np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv))

    def _cells(self):
        """The hearts of the cells of each size: [size, how much longer than wide, hearts, their own dice]."""
        u, v = self.grid(.09 * self.fine)
        p, n = self.skin(u, v)
        a = np.linalg.norm(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)), axis=-1).ravel()
        p, n = p.reshape(-1, 3), n.reshape(-1, 3)
        out = []
        for k, (size, tall) in enumerate(((1.15, 4.6), (.42, 3.9), (.165, 3.3), (.080, 2.2))):
            size *= self.fine
            tall = 1 + (tall - 1) * self.grain
            q = np.random.default_rng([self.dice, 20 + k])
            many = max(int(a.sum() / (size * size * tall * .80)), 5)
            i = q.choice(len(p), min(max(many * 24, 6000), 260000), p=a / a.sum())
            pts = (p[i] + q.normal(0, .03 * self.fine, (len(i), 3))) / [1, tall, 1]
            s = pts[q.choice(len(i), many, replace=False)]
            for _ in range(2 if k < 3 else 1):  # evened out a little
                _, w = cKDTree(s).query(pts)
                c = np.maximum(np.bincount(w, minlength=many), 1)
                s = s * .35 + .65 * np.stack([np.bincount(w, pts[:, j], many) / c for j in range(3)], -1)
            out.append((size, tall, s, q.random((many, 6))))
        return out

    def broken(self, u, v, levels=4):
        """How far the skin stands out from the smooth form, and what it is like: (form, normal, out, notes)."""
        p, n = self.skin(u, v)
        shape = u.shape
        P = p.reshape(-1, 3)
        out, notes = np.zeros(len(P)), {}
        for k in range(levels):
            size, tall, s, dice = self.levels[k]
            #  crooked borders: a slow bend and a fine one
            bend = np.stack([waves(P, size * 2.4, self.dice + 30 + k + j, 6) for j in (0, 40, 80)], -1) * size * (.06, .08, .10, .15)[k]
            if k < 3:
                bend += np.stack([waves(P, size * .38, self.dice + 50 + k + j, 8) for j in (0, 40, 80)], -1) * size * (.028, .035, .03)[k]
            q = (P + bend) / [1, tall, 1]
            d, i = cKDTree(s).query(q, k=2)
            a, b = i[:, 0], i[:, 1]
            edge = (d[:, 1] ** 2 - d[:, 0] ** 2) / np.maximum(2 * np.linalg.norm(s[a] - s[b], axis=1), 1e-6)  # how far to the border
            lo, hi = np.minimum(a, b), np.maximum(a, b)
            pair = (np.sin(lo * 12.9898 + hi * 78.233 + k * 3.1) * 43758.5453) % 1  # (each border its own dice)
            side = unit(np.cross([0, 1, 0], n.reshape(-1, 3)))

            def flat(c):
                """How far the flat face of cell c stands out at each point."""
                off = P - s[c] * [1, tall, 1]
                g = dice[c, :3] * 2 - 1
                if k == 0:  # (each rib looks a little to the left or to the right)
                    turn = np.where(dice[c, 5] < .5, -1, 1) * (.16 + .42 * dice[c, 0])
                    return self.rib * self.fine * (np.clip((off * side).sum(1) * turn + off[:, 1] * (dice[c, 1] - .35) * .10, -.24, .24) + (dice[c, 3] - .5) * .26)
                lean, stand = (.50, .46, .36)[k - 1], (.110, .036, .008)[k - 1] * self.fine
                tip = off[:, 0] * g[:, 0] * lean + off[:, 2] * g[:, 2] * lean + off[:, 1] * (g[:, 1] * .5 + .22) * lean / tall * 1.6
                return self.rough * (np.clip(tip, -size * .16, size * .16) + (dice[c, 3] - .5) * 2 * stand)
            wide = (.05, .016, .010, .008)[k] * max(self.fine, .5)  # (a step is no wall: it takes a finger's width)
            x = .5 * (1 - step(0, wide, edge))
            mine = flat(a)
            out += mine + (flat(b) - mine) * x
            if k == 0:  # clefts between them
                t = np.clip(edge / (size * .20), 0, 1)
                out += self.rib * self.fine * .15 * (np.sqrt(1 - (1 - t) ** 2) - 1) * (.25 + .75 * pair)
                notes['cleft'], notes['rib'] = (1 - step(0, .07 * self.fine, edge)) * (.35 + .65 * pair), dice[a, 4]
            else:
                deep = np.maximum(pair - (.45, .55, 1)[k - 1], 0) * 2
                crack = (1 - step(0, (.030, .016, .006)[k - 1] * self.fine, edge)) * deep
                out -= crack * (.07, .03, 0)[k - 1] * self.fine * self.rough
                notes['crack%d' % k], notes['cell%d' % k], notes['edge%d' % k] = crack, dice[a, 4], edge
        #  the crest: all columns meet in one place
        return p, n, out.reshape(shape), {a: b.reshape(shape) for a, b in notes.items()}

    def rock(self, u, v, levels=4):
        p, n, out, notes = self.broken(u, v, levels)
        return p + n * out[..., None], notes


# ------------------------------------------------------------------------------------------------------------------ meshes

def cells_of(nu, nv):
    i = np.arange(nu * nv).reshape(nv, nu)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    return np.stack([a, b, c, d], -1)


EYES = [way(a, 30) for a in (0, -20, 20)]


def seen(parts, low=-.12, eyes=EYES, pixel=.05):
    """For each part (nv, nu, 3): which of its points some eye can see (from a picture of all points, each eye its own)."""
    out = [np.zeros(p.shape[:2], bool) for p in parts]
    for e in eyes:
        right = unit(np.cross([0, 1, 0], e))
        up = np.cross(e, right)
        P = [np.stack([p @ right, p @ up, p @ e], -1) for p in parts]
        lo = np.min([p[..., :2].min((0, 1)) for p in P], 0)
        n = (np.max([p[..., :2].max((0, 1)) for p in P], 0) - lo) / pixel
        w, h = int(n[0]) + 3, int(n[1]) + 3
        buf = np.full(w * h, -1e9)
        at = [((p[..., 0] - lo[0]) / pixel + 1).astype(int) + w * ((p[..., 1] - lo[1]) / pixel + 1).astype(int) for p in P]
        for p, i, raw in zip(P, at, parts):
            np.maximum.at(buf, i[raw[..., 1] > -.05], p[..., 2][raw[..., 1] > -.05])
        near = ndimage.maximum_filter(ndimage.minimum_filter(buf.reshape(h, w), 1), 1).ravel()
        for k, (p, i) in enumerate(zip(P, at)):
            nrm = np.cross(np.gradient(parts[k], axis=1), np.gradient(parts[k], axis=0))
            out[k] |= (p[..., 2] > near[i] - .16) & (nrm @ e > -.02 * np.linalg.norm(nrm, axis=-1)) & (parts[k][..., 1] > low)
    return out


def bmesh_of(p, uv, faces, name='m'):
    import bpy
    d = bpy.data.meshes.new(name)
    d.vertices.add(len(p))
    d.vertices.foreach_set('co', p.astype('f').ravel())
    d.loops.add(faces.size)
    d.loops.foreach_set('vertex_index', faces.astype('i').ravel())
    d.polygons.add(len(faces))
    d.polygons.foreach_set('loop_start', np.arange(0, faces.size, faces.shape[1], dtype='i'))
    d.update(calc_edges=True)
    if uv is not None:
        l = d.uv_layers.new(name='UVMap')
        l.data.foreach_set('uv', uv[faces.ravel()].astype('f').ravel())
    return d


def thinned(p, uv, faces, many):
    """A mesh thinned out to about `many` triangles: (points, uv, triangles)."""
    import bpy
    keep = np.unique(faces)
    new = np.full(len(p), -1)
    new[keep] = np.arange(len(keep))
    d = bmesh_of(p[keep], uv[keep], new[faces])
    o = bpy.data.objects.new('m', d)
    bpy.context.scene.collection.objects.link(o)
    tri = o.modifiers.new('t', 'TRIANGULATE')
    m = o.modifiers.new('d', 'DECIMATE')
    m.ratio = min(many / (len(faces) * 2), 1)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    v = np.zeros(len(e.vertices) * 3, 'f')
    e.vertices.foreach_get('co', v)
    e.calc_loop_triangles()
    t = np.zeros(len(e.loop_triangles) * 3, 'i')
    e.loop_triangles.foreach_get('loops', t)
    li = np.zeros(len(e.loops), 'i')
    e.loops.foreach_get('vertex_index', li)
    w = np.zeros(len(e.loops) * 2, 'f')
    e.uv_layers[0].data.foreach_get('uv', w)
    w = w.reshape(-1, 2)
    #  one uv a point (the rows and columns have no seam)
    ouv = np.zeros((len(v) // 3, 2), 'f')
    ouv[li] = w
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(d)
    return v.reshape(-1, 3), ouv, li[t].reshape(-1, 3)


def crest(p, uv, t, skin, at, rounds):
    """Where all columns of a lump meet, a flat triangle would draw its picture out like hair: there the crest gets a corner of its own for each triangle,
    and what reaches too far round is quartered. skin, at: many points of the lump with their places on its form."""
    p, uv, t = list(p), list(uv), [tuple(x) for x in t]
    tree = cKDTree(skin)
    for _ in range(rounds):
        new, half = [], {}

        def middle(a, b):
            key = (min(a, b), max(a, b))
            if key not in half:
                m = (p[a] + p[b]) / 2
                half[key] = len(p)
                p.append(m)
                uv.append(at[tree.query(m)[1]])
            return half[key]
        for a, b, c in t:
            low = [k for k in (a, b, c) if uv[k][1] < .985]
            us = [uv[k][0] for k in low]
            if len(low) > 1 and max(uv[k][1] for k in (a, b, c)) > .90 and max(us) - min(us) > .42 and max(us) - min(us) < 1.2:
                x, y, z = middle(a, b), middle(b, c), middle(c, a)
                new += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
            else:
                new.append((a, b, c))
        t = new
    out = []
    for tri in t:
        low = [uv[k][0] for k in tri if uv[k][1] < .985]
        if low and len(low) < 3:
            tri = list(tri)
            for j in range(3):
                if uv[tri[j]][1] >= .985:
                    p.append(p[tri[j]])
                    uv.append(np.array([np.mean(low), uv[tri[j]][1]]))
                    tri[j] = len(p) - 1
        out.append(tri)
    t = np.array(out)
    keep, back = np.unique(t, return_inverse=True)
    return np.array(p, 'f')[keep], np.array(uv, 'f')[keep], back.reshape(-1, 3)


def open_sky(parts, reach=2.6, samples=96):
    """How open to the sky each point of the parts lies, 0 to 1, among all of them and the ground (Blender's own light, onto the points)."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.samples = samples
    s.cycles.use_denoising = False
    w = bpy.data.worlds.new('w')
    s.world = w
    w.light_settings.distance = reach
    P = np.vstack([p.reshape(-1, 3) for p in parts])
    F, at = [], 0
    for p in parts:
        F.append(cells_of(p.shape[1], p.shape[0]) + at)
        at += p.shape[0] * p.shape[1]
    z = lambda p: np.stack([p[:, 0], -p[:, 2], p[:, 1]], -1)
    d = bmesh_of(z(P), None, np.vstack(F))
    c = d.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT')
    d.color_attributes.active_color = c
    d.polygons.foreach_set('use_smooth', np.ones(len(d.polygons), bool))
    d.materials.append(bpy.data.materials.new('m'))
    o = bpy.data.objects.new('m', d)
    s.collection.objects.link(o)
    g = bmesh_of(np.array([[-40, -40, 0], [40, -40, 0], [40, 40, 0], [-40, 40, 0]], float), None, np.array([[0, 1, 2, 3]]))
    s.collection.objects.link(bpy.data.objects.new('g', g))
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
    a = np.zeros(len(P) * 4, 'f')
    o.data.color_attributes['ao'].data.foreach_get('color', a)
    a = a.reshape(-1, 4)[:, 0]
    out, at = [], 0
    for p in parts:
        n = p.shape[0] * p.shape[1]
        out.append(a[at:at + n].reshape(p.shape[:2]))
        at += n
    return out


def glb(path, meshes):
    """{name: (points, uv, triangles)} -> one file. The normals are only good enough for shadows: the light goes by the sheet."""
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
    for name, (p, uv, t) in meshes.items():
        fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        n = np.stack([sum(np.bincount(t[:, k], fn[:, j], len(p)) for k in range(3)) for j in range(3)], -1)
        at = dict(POSITION=put(p.astype('<f4'), 'VEC3', 5126, 34962), NORMAL=put(unit(n).astype('<f4'), 'VEC3', 5126, 34962), TEXCOORD_0=put(uv.astype('<f4'), 'VEC2', 5126, 34962))
        big = len(p) > 65535
        nodes.append(dict(mesh=len(ms), name=name))
        ms.append(dict(name=name, primitives=[dict(attributes=at, indices=put(t.ravel().astype('<u4' if big else '<u2'), 'SCALAR', 5125 if big else 5123, 34963), mode=4)]))
    blob += b'\0' * (-len(blob) % 4)
    head = json.dumps(dict(asset=dict(version='2.0', generator='rock_kit.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))]), separators=(',', ':')).encode()
    head += b' ' * (-len(head) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)) + struct.pack('<I4s', len(head), b'JSON') + head + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


# --------------------------------------------------------------------------------------------------------------- the pieces

ONE, TWO = 'Rock Pile.glb', 'Rock Pile 2.glb'
L = Lump


def S(pile, at, reach, size, dice, x=0, z=0, turn=0, tall=.72, many=12, **k):
    """A lump from a stone of the owner's."""
    s = boulder(pile, at, reach, size, turn, tall, many, dice)
    how = dict(rib=.30, rough=.70, fine=.44 * size ** .5, grain=.45, box=.62, top=.75, flare=.0)
    return Lump(x, z, size * tall, size, size, dice, planes=s.planes[s.planes[:, 1] > -.5], **{**how, **k})


LOW = {'mk_peak_a': 3.0}  # (it always stands behind others: nobody sees it lower down)


@functools.lru_cache(1)
def pieces():
    """{piece: (triangles near, far, its lumps)}"""
    P = {}
    P['mk_buttress_a'] = 2200, 450, [
        L(.3, -2.0, 9.6, 6.4, 6.6, 3021, lean=(-.02, -.10), tilt=-.12, twist=12),
        L(-2.4, .0, 6.4, 3.8, 4.4, 3022, lean=(.07, -.16), tilt=.12, twist=-5),
        L(2.7, .0, 5.7, 3.6, 4.4, 3023, lean=(-.05, -.16), tilt=-.10, twist=10),
        L(-.2, 1.7, 4.6, 3.0, 3.6, 3024, lean=(.02, -.20), tilt=.1, twist=0),
        L(1.5, 2.9, 2.5, 2.2, 2.6, 3025, lean=(-.05, -.22), fine=.85, twist=8),
    ]
    P['mk_buttress_b'] = 2200, 450, [
        L(-.7, -1.8, 11.8, 5.8, 6.4, 7031, lean=(.03, -.09), tilt=.14, twist=-6),
        L(2.2, -.4, 8.0, 4.0, 4.8, 3032, lean=(-.06, -.12), tilt=-.14, twist=10),
        L(-2.4, .9, 5.0, 3.2, 3.8, 3033, lean=(.08, -.18), tilt=.1, twist=-10),
        L(.4, 1.5, 6.2, 3.2, 3.8, 3034, lean=(-.02, -.18), twist=6),
        L(3.0, 2.0, 3.0, 2.4, 2.8, 3035, lean=(-.10, -.2), fine=.85, twist=0),
    ]
    P['mk_peak_a'] = 2400, 560, [
        L(.3, -2.6, 16.8, 6.6, 7.2, 5051, lean=(.02, -.06), box=.86, top=.80, tilt=.2, fine=1.1, twist=8),
        L(-2.3, -1.6, 14.4, 4.2, 5.0, 5055, lean=(.05, -.06), box=.84, top=.8, tilt=.25, fine=1.05, twist=-4),
        L(2.7, -1.5, 13.2, 4.0, 5.0, 5056, lean=(-.02, -.07), box=.84, top=.8, tilt=-.25, fine=1.05, twist=12),
        L(-4.0, .1, 11.4, 4.4, 5.0, 5052, lean=(.06, -.09), box=.74, tilt=.18, fine=1.05, twist=-6),
        L(4.2, .0, 9.9, 4.2, 5.0, 5053, lean=(-.05, -.09), box=.74, tilt=-.18, fine=1.05, twist=10),
        L(.3, 1.3, 10.2, 4.2, 4.8, 5054, lean=(-.02, -.11), box=.7, fine=1.05, tilt=.1, twist=2),
    ]
    P['mk_outcrop_a'] = 1500, 300, [
        L(-.6, -.7, 3.9, 3.5, 3.8, 7061, lean=(.03, -.16), fine=.85, twist=5),
        L(1.5, -.2, 2.9, 2.7, 3.0, 7062, lean=(-.05, -.16), fine=.8, twist=12),
        L(.2, 1.4, 1.9, 2.2, 2.4, 7063, lean=(.02, -.2), fine=.7, twist=0),
        L(-2.0, .9, 1.5, 1.8, 2.0, 7064, lean=(.05, -.2), fine=.65, twist=-5),
    ]
    P['mk_boulder_a'] = 300, 60, [S(TWO, (.207, .064), .087, 2.2, 2071, tall=.74)]
    P['mk_boulder_b'] = 300, 60, [S(TWO, (.183, -.288), .106, 2.7, 2075, tall=.62)]
    P['mk_boulder_c'] = 240, 50, [S(TWO, (.067, -.04), .077, 1.4, 2076, tall=.7)]
    P['mk_boulder_d'] = 200, 40, [S(ONE, (-.404, .148), .067, 1.0, 4074, tall=.68)]
    many = ((TWO, (.183, -.288), .106), (TWO, (-.212, -.245), .082), (TWO, (.067, -.04), .077), (ONE, (-.404, .148), .067), (ONE, (-.356, -.238), .087))
    P['mk_rubble_a'] = 280, 60, [S(*many[k], w, 80 + k, x, z, turn=t, tall=h, many=8) for k, w, x, z, t, h in (
        (0, .62, -.75, .10, 0, .62), (1, .46, -.10, .32, 40, .6), (2, .34, .32, .02, 90, .6), (3, .52, .86, .22, 0, .62), (4, .28, .52, .55, 20, .6))]
    return P


@functools.lru_cache(8)
def shown(i):
    """The skins of a piece's lumps, coarse, their rows and columns, and what of them the camera can see."""
    forms, grids = [], []
    for l in pieces()[i][2]:
        u, v = l.grid(.045 * max(l.fine, .4))
        forms.append(l.rock(u, v, 3)[0])
        grids.append((u, v))
    return forms, grids, [ndimage.binary_dilation(s, iterations=2) for s in seen(forms, LOW.get(i, -.12))]


def l_big(p):
    return np.ptp(p[..., 1]) > 1.8  # (a small stone has no triangles to spare)


def meshes_of(i, place=None, thin=True):
    """{name: (points, uv, triangles)} of a piece, near and far. `place`: of each lump (u0, v0, u1, v1 of its form) -> its place on the sheet."""
    near, far, lumps = pieces()[i]
    forms, grids, vis = shown(i)
    big = []
    for p, s in zip(forms, vis):
        a = np.linalg.norm(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)), axis=-1)
        big.append(max(float((a * s).sum()), 1e-3) ** .8)
    out = {}
    for name, many in ((i, near), (i + '_lo', far)) if thin else ():
        got = []
        for k, (p, s, (u, v)) in enumerate(zip(forms, vis, grids)):
            if name != i:  # (from a coarser skin: its own torn border would hold up the thinning)
                j = max(int(.13 / .045), 1)
                rows, cols = [np.unique(np.r_[np.arange(0, m, j), m - 1]) for m in p.shape[:2]]
                s = ndimage.binary_closing(np.pad(ndimage.maximum_filter(s, 5), 9, 'edge'), iterations=8)[9:-9, 9:-9]
                p, s, u, v = [a[np.ix_(rows, cols)] for a in (p, s, u, v)]
            f = cells_of(p.shape[1], p.shape[0])
            f = f[s.ravel()[f].all(1)]
            uv = np.stack([u.ravel(), v.ravel()], -1)
            a, b, c = thinned(p.reshape(-1, 3), uv, f, many * (.95 if name == i else .79) * big[k] / sum(big))
            a, b, c = crest(a, b, c, p.reshape(-1, 3), uv, int(l_big(p)))
            got.append((a, b if place is None else place(k, b).astype('f'), c))
        at = np.cumsum([0] + [len(g[0]) for g in got])
        out[name] = np.vstack([g[0] for g in got]), np.vstack([g[1] for g in got]), np.vstack([g[2] + a for g, a in zip(got, at)])
    box = []
    for s, (u, v) in zip(vis, grids):
        box.append((float(u[s].min()), float(v[s].min()), float(u[s].max()), float(v[s].max())))
    return out, box


def high_of(i):
    """The finest skin as one mesh, to look at."""
    got = []
    for l in pieces()[i][2]:
        u, v = l.grid(.022 * max(l.fine, .45))
        p, _ = l.rock(u, v, 4)
        f = cells_of(p.shape[1], p.shape[0])
        got.append((p.reshape(-1, 3), np.zeros((p.size // 3, 2)), np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])))
    at = np.cumsum([0] + [len(g[0]) for g in got])
    return np.vstack([g[0] for g in got]), np.vstack([g[1] for g in got]), np.vstack([g[2] + a for g, a in zip(got, at)])


# --------------------------------------------------------------------------------------------------------------- the sheet

LIMITS = dict(mk_peak=[2500, 600], mk_buttress=[2200, 450], mk_outcrop=[1500, 300], mk_boulder=[300, 60], mk_rubble=[300, 60])  # triangles, near and far
FINE = dict(mk_peak=40, mk_buttress=62, mk_outcrop=70, mk_boulder=72, mk_rubble=66)  # how fine each kind lies on the sheet, against the others


def sized(i):
    """[((piece, lump), its part of the form, width, height)] with the size it would like on the sheet."""
    rows = []
    _, box = meshes_of(i, thin=False)
    for k, (l, b) in enumerate(zip(pieces()[i][2], box)):
        u, v = np.meshgrid(np.linspace(b[0], b[2], 60), np.linspace(b[1], b[3], 60))
        p = l.at(u, v)
        w = np.quantile(np.linalg.norm(np.diff(p, axis=1), axis=-1).sum(1), .80)
        h = np.median(np.linalg.norm(np.diff(p, axis=0), axis=-1).sum(0))
        fine = FINE[i[:i.rindex('_')]]
        rows.append(((i, k), b, w * fine, h * fine))
    return rows


def charts(rows):
    """{(piece, lump): (its part of the form u0, v0, u1, v1, its place on the sheet x, y, w, h)}. All of them as large as the sheet lets them be."""
    rows.sort(key=lambda r: -r[3])
    best, lo, hi = None, .2, 4.0
    for _ in range(24):
        much = (lo + hi) / 2
        got, shelves, y = {}, [], 0
        ok = True
        for key, b, w, h in rows:
            w, h = int(w * much) + 8, int(h * much) + 8
            if w > SHEET:
                ok = False
                break
            for s in shelves:  # [y, height, x used, [columns under a lower one: x, y, w, h left]]
                if s[1] >= h and s[2] + w <= SHEET:
                    got[key] = (b, (s[2], s[0], w, h))
                    s[3].append([s[2], s[0] + h, w, s[1] - h])
                    s[2] += w
                    break
                gap = next((g for g in s[3] if g[2] >= w and g[3] >= h), None)
                if gap:
                    got[key] = (b, (gap[0], gap[1], w, h))
                    s[3].append([gap[0] + w, gap[1], gap[2] - w, h])
                    gap[1] += h
                    gap[3] -= h
                    break
            else:
                if y + h > SHEET:
                    ok = False
                    break
                shelves.append([y, h, w, []])
                got[key] = (b, (0, y, w, h))
                y += h
        if ok:
            best, lo, scale = got, much, much
        else:
            hi = much
    print('SHEET %.0f pixels a unit on a buttress, %.0f %% filled' % (scale * FINE['mk_buttress'], 100 * sum(c[1][2] * c[1][3] for c in best.values()) / SHEET ** 2), flush=True)
    return best


EDGE = 4  # pixels round each part of the sheet


def on_sheet(chart, uv):
    (u0, v0, u1, v1), (x, y, w, h) = chart
    a = (uv[:, 0] - u0) / (u1 - u0) * (w - 2 * EDGE) + x + EDGE
    b = (v1 - uv[:, 1]) / (v1 - v0) * (h - 2 * EDGE) + y + EDGE
    return np.stack([a, b], -1) / SHEET


def paint(l, chart, open_, seed):
    """The part of the sheet that belongs to a lump: (which way it looks and how open, colour). open_: a grid of openness over the whole form."""
    (u0, v0, u1, v1), (x, y, w, h) = chart
    uu = u0 + (np.arange(w) + .5 - EDGE) / (w - 2 * EDGE) * (u1 - u0)
    vv = v1 - (np.arange(h) + .5 - EDGE) / (h - 2 * EDGE) * (v1 - v0)
    u, v = np.meshgrid(np.clip(uu, -1, 1), np.clip(vv, 0, .9995))
    form, n0, out, notes = l.broken(u, v)
    p = form + n0 * out[..., None]
    q = np.random.default_rng([seed, 9])
    soft = lambda a, s: ndimage.gaussian_filter(a, s, mode='nearest')
    speck = soft(q.normal(0, 1, (h, w)), .8) * 2.8  # (about -1 to 1)
    speck2 = soft(q.normal(0, 1, (h, w)), 2.2) * 7.5
    pit = p + n0 * ((speck * .0022 + speck2 * .003) * l.fine ** .5 + .5 * (out - soft(out, 3)))[..., None]
    n = unit(np.cross(np.gradient(pit, axis=1), -np.gradient(pit, axis=0)))
    n = np.where(np.isfinite(n), n, n0)
    o = step(.965, .99, v)[..., None]
    n = unit(n * (1 - o) + n0 * o)
    ao = ndimage.map_coordinates(open_, [np.clip(v, 0, 1) * (open_.shape[0] - 1), (u + 1) / 2 * (open_.shape[1] - 1)], order=1, mode='nearest')
    #  what stands out and what lies back, seen at two sizes
    c1, c2 = out - soft(out, 4), out - soft(out, 13)
    f = l.fine ** .5
    worn = np.clip(c1 / (.016 * f), 0, 1) * .6 + np.clip(c2 / (.045 * f), 0, 1) * .4
    hollow = np.clip(-c1 / (.016 * f), 0, 1) * .55 + np.clip(-c2 / (.05 * f), 0, 1) * .45
    dark = 1 - np.maximum.reduce([.85 * notes['crack1'], .72 * notes['crack2'], .30 * notes['crack3'], .60 * notes['cleft']])
    for k, a, r in ((1, .35, .014), (2, .22, .009)):
        dark = dark * (1 - a * (1 - step(0, r * f, notes['edge%d' % k])))
    P = p.reshape(-1, 3)
    swell = lambda size, k: waves(P, size, l.dice + 200 + k).reshape(h, w)
    s1, s2, s3, s4 = swell(2.6, 1), swell(.8, 2), swell(.30, 3), swell(.11, 4)
    tone = 1 + .17 * (notes['rib'] - .5) + .30 * (notes['cell1'] - .5) + .24 * (notes['cell2'] - .5) + .12 * (notes['cell3'] - .5) + .07 * s2 + .06 * s4 + .055 * speck + .045 * speck2 + l.tone
    tone *= dark * (1 - .50 * hollow) * (1 + .42 * worn) * (.62 + .38 * step(.05, .75, ao))
    warm = np.clip(.5 + .30 * s1 + .22 * s2 + .5 * (notes['cell1'] - .5) + .3 * worn - .3 * hollow, 0, 1)[..., None]
    alb = (np.array([.190, .190, .190]) * (1 - warm) + np.array([.262, .240, .214]) * warm) * tone[..., None]
    #  lichen: ochre here and there, a few pale spots
    rust = step(.62, 1.15, s2 * .6 + s3 * .7 + .25 * speck2 + .25 * worn) * .60 * step(.3, .8, ao)
    alb = alb * (1 - rust[..., None]) + rust[..., None] * np.array([.36, .235, .095]) * tone[..., None]
    pale = step(.85, 1.25, swell(.55, 5) * .7 + s4 * .7 + .3 * speck2) * .45
    alb = alb * (1 - pale[..., None]) + pale[..., None] * np.array([.42, .41, .37]) * tone[..., None]
    #  water has run down from the crest
    run = step(.45, .95, waves(P * [1, .10, 1], .55, l.dice + 300).reshape(h, w) + .3 * s1) * step(.45, .1, n0[..., 1])
    alb *= (1 - .28 * run)[..., None]
    #  moss, where it can lie: on the crest and on steps, and in what lies back
    lie = soft(n[..., 1], 2.0) * .55 + n0[..., 1] * .60
    grown = step(.74, .95, lie * .62 + .22 * s2 + .20 * s3 + .05 * speck2 + .14 * s1 - .20 * worn) + .8 * step(.62, 1.0, hollow * .75 + .22 * s1 + .22 * s2 + .15 * s3) * step(.08, .35, n0[..., 1] + .2 * s2)
    grown = np.clip(grown, 0, 1) * (step(-.3, .5, s1 + 1.0 * n0[..., 1]))
    tuft = np.clip(.5 + .28 * speck + .32 * speck2 + .15 * s4, 0, 1.4)[..., None]
    green = np.array([.040, .055, .016]) * (1 - tuft) + np.array([.165, .180, .048]) * tuft
    rim = step(.02, .3, grown) * (1 - step(.3, .8, grown))
    alb = alb * (1 - .45 * rim[..., None])
    alb = alb * (1 - grown[..., None]) + green * grown[..., None] * (.6 + .4 * ao)[..., None]
    n = unit(n * (1 - .45 * grown[..., None]) + .45 * grown[..., None] * unit(n0 + .5 * np.stack([speck, speck2 * .3, speck2], -1)))
    keen = lambda a, k: a + k * (a - np.stack([soft(a[..., j], 1.1) for j in range(3)], -1))  # (it is seen a little enlarged)
    n, alb = unit(keen(n, .7)), np.clip(keen(alb, .9), .012, .8)
    ao = np.clip(ao * (1 - .45 * hollow) * (1 - .5 * notes['crack1']) * (1 - .35 * notes['crack2']), 0, 1)
    #  towards the crest the columns crowd together: there each row is smoothed along itself, or its finest marks would lie like hair
    a, b = [np.median(np.linalg.norm(np.gradient(form, axis=k), axis=-1), axis=1) for k in (1, 0)]
    crowd = np.clip(b / np.maximum(a, 1e-5), 0, w / 6)
    for row in np.flatnonzero(crowd > 1.25):
        for m in (n, alb, ao, grown):
            m[row] = ndimage.gaussian_filter1d(m[row], .55 * crowd[row], axis=0, mode='nearest')
    n = unit(n)
    return np.concatenate([n * .5 + .5, ao[..., None]], -1), np.concatenate([alb, grown[..., None]], -1)


def grain():
    """The finest grain, laid over all rocks as the camera sees it (it repeats): how it leans across and up, tone. 1024 pixels = 5 units."""
    N, wide = 1024, 5.0
    q = np.random.default_rng(66)
    y, x = np.mgrid[0:N, 0:N] * (wide / N)
    H, tone = np.zeros((N, N)), np.zeros((N, N))
    f = np.fft.fftfreq(N) * N

    def cloud(lo, hi, seed):  # noise that repeats, with waves between lo and hi to the sheet
        a = np.fft.fft2(np.random.default_rng(seed).normal(0, 1, (N, N)))
        a = np.fft.ifft2(a * np.exp(-((np.log(np.maximum(np.hypot(f[None], f[:, None]), .5)) - math.log(math.sqrt(lo * hi))) / math.log(hi / lo)) ** 2 * 2)).real
        return a / a.std()
    patch = cloud(4, 12, 9)  # (in some places it is broken small, in others it is nearly whole)
    for k, (size, tall, high, line, much) in enumerate(((.24, 4.0, .012, .011, .80), (.110, 3.0, .006, .008, .55), (.050, 1.8, .004, .006, .30))):
        many = int(wide * wide / (size * size * tall))
        box = np.array([wide, wide / tall])
        s = q.random((many, 2)) * box
        pt = np.stack([x + cloud(20, 90, 11 + k) * size * .10, (y + cloud(20, 90, 21 + k) * size * .10) / tall], -1).reshape(-1, 2) % box
        d, i = cKDTree(s, boxsize=box).query(pt, k=2)
        a, b = i[:, 0], i[:, 1]
        apart = (s[a] - s[b] + box / 2) % box - box / 2
        e = ((d[:, 1] ** 2 - d[:, 0] ** 2) / np.maximum(2 * np.linalg.norm(apart, axis=1), 1e-6)).reshape(N, N)
        pair = ((np.sin(np.minimum(a, b) * 12.9898 + np.maximum(a, b) * 78.233) * 43758.5453) % 1).reshape(N, N)
        some = step(.45, .75, pair + .16 * patch)
        dice = q.random((many, 4))
        off = (pt - s[a] + box / 2) % box - box / 2
        crack = (1 - step(0, line, e)) * some
        H += ((dice[a, 0] - .5) * high * 1.4 + (off * (dice[a, 1:3] - .5) * [1, 1 / tall]).sum(1) * .55).reshape(N, N) * (.5 + .5 * some) - high * crack
        tone += (dice[a, 3].reshape(N, N) - .5) * (.26, .20, .12)[k] - much * crack + .16 * step(line * 3.2, line, e) * some * (1 - (1 - step(0, line, e)))
    H += cloud(90, 330, 3) * .0011
    tone += cloud(130, 420, 4) * .10 + cloud(10, 40, 5) * .06
    px = wide / N
    gx, gy = [(np.roll(H, -1, a) - np.roll(H, 1, a)) / (2 * px) for a in (1, 0)]
    return np.clip(np.stack([.5 - gx * .5, .5 + gy * .5, .5 + (tone - np.median(tone)) * .55], -1), 0, 1)


def painted(job):
    """All parts of the sheet that belong to a piece."""
    i, chart = job
    parts = []
    lumps = pieces()[i][2]
    for l in lumps:
        u, v = l.grid(.06 * max(l.fine, .4))
        parts.append(l.rock(u, v, 3)[0])
    light = open_sky(parts)
    return [(chart[i, k][1], *(a.astype('f4') for a in paint(l, chart[i, k], ndimage.gaussian_filter(a, .7), l.dice))) for k, (l, a) in enumerate(zip(lumps, light))]


def sheets(all_):
    """The two pictures all pieces share."""
    A = np.zeros((SHEET, SHEET, 4))
    A[:] = .5, .5, 1, .6
    B = np.zeros((SHEET, SHEET, 4))
    B[:] = .22, .21, .20, 0
    for got in all_:
        for (x, y, w, h), a, b in got:
            A[y:y + h, x:x + w], B[y:y + h, x:x + w] = a, b
    rgb = np.clip(B[..., :3], 0, 1)
    B[..., :3] = np.where(rgb < .0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - .055)
    return A, B


def made(job):
    i, chart = job
    return meshes_of(i, lambda k, uv: on_sheet(chart[i, k], uv))[0]


def grey(i):
    m, _ = meshes_of(i)
    glb(os.path.join(OUT, i + '.glb'), m)
    glb(os.path.join(OUT, i + '_high.glb'), {i + '_high': high_of(i)})
    print('PIECE', i, [len(a[2]) for a in m.values()], np.round(np.ptp(m[i][0], 0), 2), flush=True)


def main():
    args = dict((a[2:].split('=') + ['1'])[:2] for a in sys.argv[1:] if a.startswith('--') and a != '--')
    os.makedirs(OUT, exist_ok=True)
    names = ['mk_peak_a', 'mk_buttress_b', 'mk_buttress_a', 'mk_outcrop_a', 'mk_boulder_a', 'mk_boulder_b', 'mk_boulder_c', 'mk_boulder_d', 'mk_rubble_a']
    pool = multiprocessing.get_context('spawn').Pool(4)
    if 'grey' in args:
        pool.map(grey, [i for i in names if 'only' not in args or i in args['only'].split(',')], 1)
        return
    from PIL import Image
    to = HOME if 'install' in args else OUT
    chart = charts([r for rows in pool.map(sized, names, 1) for r in rows])
    kit = {}
    for i, m in zip(names, pool.map(made, [(i, chart) for i in names], 1)):
        glb(os.path.join(to, i + '.glb'), {i: m[i]})
        glb(os.path.join(to, i + '_lo.glb'), {i: m[i + '_lo']})
        p = m[i][0]
        limit = LIMITS[i[:i.rindex('_')]]
        kit[i] = dict(near=len(m[i][2]), far=len(m[i + '_lo'][2]), limit=limit, low=[round(float(x), 2) for x in p.min(0)], high=[round(float(x), 2) for x in p.max(0)])
        print('PIECE', i, kit[i], flush=True)
    with open(os.path.join(to, 'mk_kit.json'), 'w') as f:
        f.write('{\n' + ',\n'.join('\t%s: %s' % (json.dumps(k), json.dumps(v)) for k, v in sorted(kit.items())) + '\n}\n')
    if 'meshes' in args:
        return
    A, B = sheets(pool.map(painted, [(i, chart) for i in names], 1))
    for name, a in (('mk_rock_n', A), ('mk_rock_c', B), ('mk_grain', grain())):
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(os.path.join(to, name + '.png'), optimize=True)


if __name__ == '__main__':
    main()
