"""Mesh helpers shared by fit_outfit.py, skin_outfit.py and the hair scripts (numpy only, no scipy)."""
import numpy as np
from mathutils.kdtree import KDTree


def getco(o):
    n = len(o.data.vertices); a = np.empty(n * 3); o.data.vertices.foreach_get("co", a); return a.reshape(n, 3)


def setco(o, a):
    o.data.vertices.foreach_set("co", np.ascontiguousarray(a).reshape(-1)); o.data.update()


def basis_co(o):
    """Rest coordinates (the Basis shape key when there are shape keys)."""
    sk = o.data.shape_keys
    if sk and "Basis" in sk.key_blocks:
        a = np.empty(len(o.data.vertices) * 3); sk.key_blocks["Basis"].data.foreach_get("co", a)
        return a.reshape(-1, 3)
    return getco(o)


def edges(o):
    me = o.data
    e = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def loose_labels(n, e):
    """Connected-component label per vertex (min-label propagation with pointer jumping)."""
    lab = np.arange(n)
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
        new = lab.copy()
        np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m)
        new = new[new]
        if np.array_equal(new, lab):
            return lab
        lab = new


def adjacency(o, co, link_r):
    """Mesh edges plus one link from every vertex of a small loose part (lace, buckle, stitch) to the
    nearest vertex of another part within link_r, so smoothing carries small parts with the cloth."""
    e = edges(o); n = len(co)
    lab = loose_labels(n, e)
    kd = KDTree(n)
    for i, c in enumerate(co):
        kd.insert(c, i)
    kd.balance()
    big = np.bincount(lab).argmax()
    extra = []
    for i in np.nonzero(lab != big)[0]:
        for (_, j, d) in kd.find_n(co[i], 8):
            if lab[j] != lab[i] and d < link_r:
                extra.append((i, j)); break
    if extra:
        e = np.vstack([e, np.array(extra, np.int64)])
    return e, lab


def spatial_neighbours(co, r, k=12):
    """For every vertex, up to k other vertices within r (any loose part, either side of a thick shell).
    Returns idx (N x k, -1 = none).  Smoothing over these moves both faces of a cloth shell, its seams and
    its small parts together, which mesh edges alone do not."""
    n = len(co)
    kd = KDTree(n)
    for i, c in enumerate(co):
        kd.insert(c, i)
    kd.balance()
    idx = np.full((n, k), -1, np.int64)
    for i, c in enumerate(co):
        hits = kd.find_n(c, k + 1)
        j = [h[1] for h in hits if h[1] != i and h[2] < r][:k]
        idx[i, :len(j)] = j
    return idx


def smooth_field(X, idx, iters, keep=0.5, pin=None):
    """Average a per-vertex field over spatial neighbours (idx from spatial_neighbours).
    pin(Xnew) may re-impose constraints after every pass and return the corrected field."""
    valid = idx >= 0
    cnt = valid.sum(1)[:, None].astype(float); cnt[cnt == 0] = 1
    safe = np.where(valid, idx, 0)
    for _ in range(iters):
        nb = (X[safe] * valid[..., None]).sum(1) / cnt
        has = valid.any(1)[:, None]
        Xn = np.where(has, keep * X + (1 - keep) * nb, X)
        X = pin(Xn) if pin else Xn
    return X


class GridField:
    """A smooth 3-D displacement field on a regular grid (cell h) around a point set.  Everything inside
    a cell moves alike, so both faces of a thick cloth shell, seams, laces and buckles move together and
    surface detail is kept (the field is much smoother than the detail)."""

    def __init__(self, co, h=0.01, pad=4):
        self.h = h
        self.o = co.min(0) - pad * h
        self.shape = tuple((np.ceil((co.max(0) + pad * h - self.o) / h) + 1).astype(int))
        self.G = np.zeros(self.shape + (3,))

    def _cell(self, p):
        f = (p - self.o) / self.h
        i = np.clip(np.floor(f).astype(int), 0, np.array(self.shape) - 2)
        return i, f - i

    def sample(self, p, G=None):
        G = self.G if G is None else G
        i, t = self._cell(p)
        out = np.zeros((len(p), 3))
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                    out += w[:, None] * G[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
        return out

    def splat(self, p, v):
        """average of the vectors v at points p per cell (trilinear weights)"""
        S = np.zeros(self.shape + (3,)); W = np.zeros(self.shape)
        i, t = self._cell(p)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                    ix = (i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
                    np.add.at(S, ix, w[:, None] * v); np.add.at(W, ix, w)
        return S / np.maximum(W, 1e-9)[..., None], W

    @staticmethod
    def blur(G, passes):
        for _ in range(passes):
            for ax in range(3):
                Gp = np.pad(G, [(1, 1) if a == ax else (0, 0) for a in range(3)] + [(0, 0)] * (G.ndim - 3), mode="edge")
                sl = lambda a, b: tuple(slice(a, b if b else None) if k == ax else slice(None) for k in range(G.ndim))
                G = 0.25 * Gp[sl(0, -2)] + 0.5 * Gp[sl(1, -1)] + 0.25 * Gp[sl(2, 0)]
        return G


def thickness_links(o, co, max_t=0.015):
    """Links across a thick cloth shell: from each vertex a ray goes inward (against its normal) through the
    cloth; the nearest vertex of the face it meets on the other side is linked to it.  Added to the mesh
    edges, these make smoothing move both faces of the shell together."""
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    for v, c in zip(bm.verts, co):
        v.co = Vector(c)
    bm.normal_update(); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    links = []
    for v in bm.verts:
        n = v.normal
        if n.length < 0.5:
            continue
        hit = bvh.ray_cast(v.co - n * 0.0003, -n, max_t)
        if hit[0] is None:
            continue
        f = bm.faces[hit[2]]
        if v in f.verts:
            continue
        j = min(f.verts, key=lambda w: (w.co - hit[0]).length_squared).index
        links.append((v.index, j))
    bm.free()
    return np.array(links, np.int64).reshape(-1, 2)
