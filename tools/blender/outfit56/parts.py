"""Mesh kit for the outfits: cloth grids, ribbons, coins, beads, chains, tassels, all as numpy arrays with
UVs into the shared sheets and skin weights, gathered into one mesh per outfit piece."""
import bpy
import numpy as np

from bodyfit import BACK, turn

# rows of the trim sheet (v0, v1) and metres-to-u: u = length / (width * AR) keeps the plait round
ROW = {"braid": (0.004, 0.121, 0.125), "rope": (0.1275, 0.185, 0.0625), "cord": (0.190, 0.2475, 0.0625),
       "tassel": (0.252, 0.373, 0.125), "strap": (0.376, 0.4365, 0.0625), "plain": (0.442, 0.496, 0.0625),
       # rows of the "border" sheet (mat="border"), for gear.hem_band and flat ribbons
       "b_vine": (0.003, 0.122, 0.125), "b_vine2": (0.128, 0.247, 0.125), "b_knot": (0.253, 0.372, 0.125), "b_knot2": (0.378, 0.497, 0.125),
       "b_lozenge": (0.503, 0.622, 0.125), "b_glyph": (0.628, 0.747, 0.125), "b_plain": (0.753, 0.872, 0.125), "b_stitch": (0.878, 0.997, 0.125)}
CELL = {"coin0": (0.0, 0.5), "coin1": (0.25, 0.5), "coin2": (0.5, 0.5), "medal": (0.75, 0.5),
        "amber": (0.0, 0.75), "link": (0.25, 0.75), "lace": (0.5, 0.75), "garnet": (0.75, 0.75)}


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Cloth:
    """grid of points P[v, u]; UV[v, u]; W[v, u, bones]. wrap = closed in u: then give UV one extra column (the seam)"""

    def __init__(self, name, P, UV, mat, W=None, wrap=False, margin=None, weight_fix=0.6, pin_curve=None, cut=None):
        self.name, self.P, self.UV, self.mat, self.W, self.wrap = name, np.asarray(P, float), UV, mat, W, wrap
        self.margin, self.weight_fix = margin, weight_fix
        self.pin_top = pin_curve is not None; self.pin_curve = pin_curve
        self.cut = cut; self.left = None

    def normals(self, out=None):
        P = self.P
        du = (np.roll(P, -1, 1) - np.roll(P, 1, 1)) if self.wrap else np.gradient(P, axis=1)
        dv = np.gradient(P, axis=0)
        n = unit(np.cross(du, dv))
        if out is not None and (n * out(P)).sum() < 0:
            n = -n
        return n

    def at(self, fv, fu, X=None):
        """bilinear sample at fractional grid coordinates"""
        X = self.P if X is None else X
        nv, nu = X.shape[:2]
        fv = np.clip(np.asarray(fv, float), 0, nv - 1.0001); fu = np.asarray(fu, float)
        fu = fu % nu if self.wrap else np.clip(fu, 0, nu - 1.0001)
        i = fv.astype(int); j = fu.astype(int); a = (fv - i)[..., None]; b = (fu - j)[..., None]
        j1 = (j + 1) % nu
        return (X[i, j] * (1 - a) + X[i + 1, j] * a) * (1 - b) + (X[i, j1] * (1 - a) + X[i + 1, j1] * a) * b


class Piece:
    """one outfit slot: collects parts, builds one skinned mesh"""

    def __init__(self, name):
        self.name = name; self.v, self.f, self.uv, self.m, self.w, self.sm = [], [], [], [], [], []
        self.n = 0; self.mats = []; self.tag = []
        self.trim = "trim"                                      # sheet used wherever "trim" is asked for: set it to "trim2" for fittings in a second metal

    def add(self, V, F, UV, mat, W, smooth=True, tag=""):
        V = np.asarray(V, float); W = np.asarray(W, float); mat = self.trim if mat == "trim" else mat
        if len(UV) != len(V):                                   # one extra row would shift the texture of every later part
            raise ValueError(f"{self.name} {tag}: {len(UV)} UVs for {len(V)} points")
        if W.ndim == 1:
            W = np.broadcast_to(W, (len(V), len(W)))
        if mat not in self.mats:
            self.mats.append(mat)
        self.v.append(V); self.uv.append(np.asarray(UV, float)); self.w.append(W)
        k = self.mats.index(mat)
        for q in F:
            self.f.append(tuple(int(i) + self.n for i in q)); self.m.append(k); self.sm.append(smooth)
        self.tag.append((tag, self.n, len(V))); self.n += len(V)

    def cloth(self, c, flip=False):
        P, W, wrap, cut = c.P, c.W, c.wrap, c.cut
        if wrap and c.UV.shape[1] == P.shape[1] + 1:            # closed tube: repeat the first column, so the texture has a seam
            P, W, wrap = np.concatenate([P, P[:, :1]], 1), np.concatenate([W, W[:, :1]], 1), False
        nv, nu = P.shape[:2]
        F = []
        for i in range(nv - 1):
            for j in range(nu if wrap else nu - 1):
                if cut is not None and cut[i, j]:
                    continue
                k = (j + 1) % nu
                q = (i * nu + j, i * nu + k, (i + 1) * nu + k, (i + 1) * nu + j)
                F.append(q[::-1] if flip else q)
        self.add(P.reshape(-1, 3), F, c.UV.reshape(-1, 2), c.mat, W.reshape(nv * nu, -1), tag=c.name)

    # ---------------------------------------------------------------- ribbons
    def ribbon(self, path, out, W, width, height, row="braid", mat="trim", seg=8, closed=False, tag="ribbon", scale=1.0, taper=None, flat=False):
        """cross-section: ellipse width x height lying on the cloth, visible side toward `out`"""
        p = np.asarray(path, float); n = len(p); W = np.asarray(W, float)
        if W.ndim == 1:
            W = np.broadcast_to(W, (n, len(W)))
        if closed:
            t = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0))
        else:
            t = unit(np.gradient(p, axis=0))
        o = np.asarray(out, float); o = np.broadcast_to(o, p.shape); o = unit(o - (o * t).sum(1, keepdims=True) * t); b = np.cross(t, o)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        v0, v1, ar = ROW[row]
        if closed:                      # repeat the first ring so the UV can run on; whole number of tiles
            tot = L[-1] + np.linalg.norm(p[0] - p[-1])
            rep = max(1, round(tot / (width / ar * 0.125) / scale)) * 0.125
            p, o, b, W = (np.concatenate([x, x[:1]]) for x in (p, o, b, W)); L = np.append(L, tot) / tot * rep; n += 1
        else:
            L = L / (width / ar) / scale
        a = np.arange(seg) / seg * 2 * np.pi
        tp = np.ones(n) if taper is None else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)
        ca, sa = np.cos(a), np.sin(a)
        if flat:
            ca = np.sign(ca) * np.abs(ca) ** 0.45; sa = np.sign(sa) * np.abs(sa) ** 0.7
        V = p[:, None] + b[:, None] * (ca[None, :, None] * width / 2 * tp[:, None, None]) + o[:, None] * (sa[None, :, None] * height / 2 * tp[:, None, None])
        vv = v0 + (v1 - v0) * (0.5 + 0.5 * ca)
        UV = np.dstack([np.broadcast_to(L[:, None], (n, seg)), np.broadcast_to(vv[None], (n, seg))])
        F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]
        if not closed:
            F.append(tuple(range(seg))[::-1]); F.append(tuple((n - 1) * seg + j for j in range(seg)))
        self.add(V.reshape(-1, 3), F, UV.reshape(-1, 2), mat, np.repeat(W, seg, axis=0), tag=tag)

    # ---------------------------------------------------------------- small metal
    def disc(self, c, out, up, r, W, cell="coin0", thick=0.0011, seg=16, tag="coin"):
        """struck coin with a raised rim; `out` faces the viewer, `up` toward its ring"""
        o = unit(out); u = unit(np.asarray(up) - (np.asarray(up) @ o) * o); s = np.cross(u, o)
        a = np.arange(seg) / seg * 2 * np.pi
        prof = [(0.80, 0.30), (0.88, 0.62), (0.97, 0.62), (1.0, 0.20), (1.0, -0.20), (0.96, -0.5)]
        V = [np.asarray(c) + o * thick * 0.34]; q = [(0, 0)]
        for pr, h in prof:
            for t in a:
                V.append(np.asarray(c) + (s * np.cos(t) + u * np.sin(t)) * r * pr + o * thick * h); q.append((np.cos(t) * pr, np.sin(t) * pr))
        V.append(np.asarray(c) - o * thick * 0.5); q.append((0, 0))
        x0, y0 = CELL[cell]; q = np.array(q)
        UV = np.column_stack([x0 + 0.125 + q[:, 0] * 0.1235, y0 + 0.125 + q[:, 1] * 0.1235])
        F = [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)]
        for k in range(len(prof) - 1):
            b = 1 + k * seg
            F += [(b + j, b + seg + j, b + seg + (j + 1) % seg, b + (j + 1) % seg) for j in range(seg)]
        b = 1 + (len(prof) - 1) * seg; e = len(V) - 1
        F += [(b + j, e, b + (j + 1) % seg) for j in range(seg)]
        self.add(np.array(V), F, UV, "trim", W, tag=tag)

    def torus(self, c, axis, R, r, W, seg=12, ring=6, row="plain", stretch=None, tag="link"):
        o = unit(axis); h = np.array([1.0, 0, 0]) if abs(o[0]) < 0.8 else np.array([0, 0, 1.0])
        if stretch is not None:
            h = np.asarray(stretch[0], float)
        a1 = unit(h - (h @ o) * o); a2 = np.cross(o, a1); sx = 1.0 if stretch is None else stretch[1]
        A = np.arange(seg) / seg * 2 * np.pi; B = np.arange(ring) / ring * 2 * np.pi
        V, UV = [], []; v0, v1, _ = ROW[row]
        for i, a in enumerate(A):
            d = a1 * np.cos(a) + a2 * np.sin(a)
            for j, b in enumerate(B):
                p = d * (R + r * np.cos(b)) + o * r * np.sin(b)
                p = p + a1 * (p @ a1) * (sx - 1)
                V.append(np.asarray(c) + p); UV.append((i / seg * 0.2, v0 + (v1 - v0) * (0.5 + 0.5 * np.cos(b))))
        F = [(i * ring + j, ((i + 1) % seg) * ring + j, ((i + 1) % seg) * ring + (j + 1) % ring, i * ring + (j + 1) % ring) for i in range(seg) for j in range(ring)]
        self.add(np.array(V), F, UV, "trim", W, tag=tag)

    def bead(self, c, axis, r, h, W, cell="plain", seg=8, rows=5, tag="bead", drop=0.0):
        """ellipsoid bead, axis half-height h; drop > 0 makes a teardrop (point toward +axis)"""
        o = unit(axis); x = np.array([1.0, 0, 0]) if abs(o[0]) < 0.8 else np.array([0, 1.0, 0])
        a1 = unit(np.cross(o, x)); a2 = np.cross(o, a1)
        V, UV = [], []
        for i in range(rows + 1):
            t = np.pi * i / rows; z = np.cos(t); rr = np.sin(t) * (1 - drop * (0.5 + 0.5 * z) ** 1.5)
            for j in range(seg):
                a = j / seg * 2 * np.pi
                V.append(np.asarray(c) + o * z * h + (a1 * np.cos(a) + a2 * np.sin(a)) * rr * r)
                if cell in CELL:
                    x0, y0 = CELL[cell]; UV.append((x0 + 0.125 + 0.11 * np.cos(a) * np.sin(t), y0 + 0.125 - 0.11 * z))
                else:
                    v0, v1, _ = ROW[cell]; UV.append((j / seg * 0.15, v0 + (v1 - v0) * i / rows))
        F = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(rows) for j in range(seg)]
        self.add(np.array(V), F, UV, "trim", W, tag=tag)

    def coin(self, p, out, down, r, W, rng, tag="coin", ring=True):
        """coin hanging from point p on a small ring"""
        o = unit(out); d = unit(np.asarray(down) - 0.0 * o)
        s = np.cross(d, o); k = rng.normal(0, 0.10); d2 = unit(d + s * k); o2 = unit(o + s * rng.normal(0, 0.16) + d * rng.normal(0.04, 0.08))
        if ring:
            self.torus(p + d2 * r * 0.16, s, r * 0.24, r * 0.07, W, seg=8, ring=4, tag=tag)
        self.disc(p + d2 * (r * 1.28), o2, -d2, r, W, f"coin{rng.integers(0, 3)}", tag=tag)

    def tassel(self, p, down, L, r, W, rng, tag="tassel", seg=14):
        d = unit(down); x = np.array([1.0, 0, 0]) if abs(d[0]) < 0.8 else np.array([0, 1.0, 0]); a1 = unit(np.cross(d, x)); a2 = np.cross(d, a1)
        self.bead(p + d * r * 0.55, d, r * 0.62, r * 0.62, W, "plain", tag=tag)
        self.bead(p + d * r * 1.55, d, r * 0.80, r * 0.75, W, "rope", tag=tag)
        rows = [(1.95, 0.62), (2.25, 0.86), (3.0, 1.0), (4.2, 1.10), (5.6, 1.22), (L / r, 1.34)]
        V, UV = [], []; v0, v1, _ = ROW["tassel"]
        for i, (h, rr) in enumerate(rows):
            for j in range(seg + 1):
                a = j / seg * 2 * np.pi; w = 1 + 0.10 * np.sin(a * 5 + 1.7) * i / 5 + 0.05 * np.sin(a * 9)
                e = (0.35 * r * np.sin(a * 7)) if i == len(rows) - 1 else 0
                V.append(p + d * (h * r + e) + (a1 * np.cos(a) + a2 * np.sin(a)) * rr * w * r); UV.append((j / seg * 0.16, v1 - (v1 - v0) * i / (len(rows) - 1)))
        F = [(i * (seg + 1) + j, i * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j) for i in range(len(rows) - 1) for j in range(seg)]
        self.add(np.array(V), F, UV, "trim", W, tag=tag)
        self.torus(p + d * r * 2.15, d, r * 0.82, r * 0.13, W, seg=12, ring=5, row="rope", tag=tag)

    def chain(self, path, out, W, R, r, tag="chain", flat=False):
        """interlinked rings along a path; every other link stands on edge"""
        p = np.asarray(path, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        step = R * 1.62; n = max(2, int(L[-1] / step))
        s = np.linspace(R * 0.8, L[-1] - R * 0.8, n)
        c = np.column_stack([np.interp(s, L, p[:, i]) for i in range(3)]); t = unit(np.gradient(c, axis=0))
        o = np.column_stack([np.interp(s, L, np.asarray(out, float)[:, i]) for i in range(3)])
        w = np.column_stack([np.interp(s, L, np.asarray(W)[:, i]) for i in range(np.asarray(W).shape[1])])
        for i in range(n):
            oo = unit(o[i] - (o[i] @ t[i]) * t[i]); side = np.cross(t[i], oo)
            ax = unit(oo * (0.93 if i % 2 == 0 else 0.45) + side * (0.36 if i % 2 == 0 else 0.90))
            self.torus(c[i], ax, R, r, w[i], seg=12, ring=5, stretch=(t[i], 1.12), tag=tag)

    # ---------------------------------------------------------------- build
    def build(self, body, mats, coll):
        V = turn(BACK, np.vstack(self.v)); UV = np.vstack(self.uv); W = np.vstack(self.w)
        idx = np.argsort(-W, axis=1)[:, :4]                     # four influences, normalised
        K = np.zeros_like(W); np.put_along_axis(K, idx, np.take_along_axis(W, idx, 1), 1); K[K < 0.004] = 0
        K /= K.sum(1, keepdims=True)
        me = bpy.data.meshes.new(self.name); me.from_pydata(V.tolist(), [], self.f); me.update()
        for m in self.mats:
            me.materials.append(mats[m])
        me.polygons.foreach_set("material_index", self.m); me.polygons.foreach_set("use_smooth", self.sm)
        nf = len(me.polygons); me.validate(clean_customdata=False)
        if len(me.polygons) != nf:
            print(f"   {self.name}: {nf - len(me.polygons)} degenerate faces dropped")
        uvl = me.uv_layers.new(name="UVMap"); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
        uvl.data.foreach_set("uv", UV[li].astype(np.float32).ravel())
        ob = bpy.data.objects.new(self.name, me); coll.objects.link(ob)
        for i, b in enumerate(body.bones):
            if K[:, i].max() > 0:
                g = ob.vertex_groups.new(name=b); nz = np.nonzero(K[:, i])[0]
                for v in nz:
                    g.add([int(v)], float(K[v, i]), "REPLACE")
        ob.parent = body.rig
        md = ob.modifiers.new("Armature", "ARMATURE"); md.object = body.rig
        return ob
