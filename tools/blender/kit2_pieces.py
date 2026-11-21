"""Kit v2 voxel library (gate G3 mock-up stage; grows into the real piece builders).

Everything is built on a voxel grid of 0.045 units (3 sheet px at 1.5x art scale), painted with
primitives into numpy arrays, then meshed once (only exposed faces). Colours are not lit by Blender:
each material is a palette triple (lit, mid, shade) from docs/art/style_v2_palette.json and the face
direction picks the tone (-y lit, +z mid, everything else shade), with per-voxel jitter and a touch of
ambient occlusion. No outlines, no ground shadows. Windows are flagged "glow" so a separate overlay
pass can render them emissive for night.

Pieces: roofs() (tile / slate / thatch courses on gable, shed and cone heightfields, unions give
valleys and cross gables), fill_under() (walls up to the roof), plinth(), frame() (timber posts, rails,
braces, pegs), window(), door(), flower_box(), ivy(), shrub(), chimney(), plus box/cyl/blob primitives.
"""
import json
import math
import os

import numpy as np

V = 0.045
PALETTE = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "art", "style_v2_palette.json")


def hsh(a, b=0.0):
    return np.modf(np.sin(np.asarray(a) * 12.9898 + np.asarray(b) * 78.233) * 43758.5453)[0] % 1.0


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


class Scene:
    def __init__(self, x0, x1, y0, y1, z1, v=V):
        self.v = v
        self.org = np.array((round(x0 / v) * v, round(y0 / v) * v, 0.0), np.float32)
        self.n = (int(math.ceil((x1 - x0) / v)), int(math.ceil((y1 - y0) / v)), int(math.ceil(z1 / v)))
        self.occ = np.zeros(self.n, bool)
        self.mat = np.zeros(self.n, np.int16)
        self.jit = np.zeros(self.n, np.float32)
        self.glow = np.zeros(self.n, bool)
        self.tones = [np.zeros((3, 3), np.float32)]
        self.cache = {}
        self.pal = json.load(open(PALETTE))
        self.notop = None  # voxel z index whose +z faces are not drawn (wall top, covered by the roof piece's fill)
        self.hide = False  # with vao: drop faces that touch a neighbouring piece's voxels (corner posts)
        self.vao = None    # (occ_big, offset, radius): deterministic voxel AO that sees neighbouring pieces
        self.roofh = None  # 2D heightfield of all roofs (nx, ny), -inf where none

    # --- palette -------------------------------------------------------------------------------
    def m(self, district, slot, lift=0.0):
        key = (district, slot, lift)
        if key not in self.cache:
            t = np.stack([hexrgb(h) for h in self.pal[district][slot]])
            t = np.clip(t + lift, 0, 1)
            self.tones.append(t)
            self.cache[key] = len(self.tones) - 1
        return self.cache[key]

    def rgb(self, name, tri):
        key = ("raw", name)
        if key not in self.cache:
            self.tones.append(np.stack([hexrgb(h) for h in tri]))
            self.cache[key] = len(self.tones) - 1
        return self.cache[key]

    # --- regions -------------------------------------------------------------------------------
    def sub(self, x0, x1, y0, y1, z0, z1):
        v = self.v
        lo = np.array((x0, y0, z0), np.float32)
        hi = np.array((x1, y1, z1), np.float32)
        i0 = np.maximum(np.round((lo - self.org) / v).astype(int), 0)
        i1 = np.minimum(np.round((hi - self.org) / v).astype(int), self.n)
        i1 = np.maximum(i1, i0)
        sl = tuple(slice(int(a), int(b)) for a, b in zip(i0, i1))

        class Sub:
            pass

        s = Sub()
        s.sl = sl
        s.X = ((np.arange(i0[0], i1[0]) + 0.5) * v + self.org[0]).astype(np.float32)[:, None, None]
        s.Y = ((np.arange(i0[1], i1[1]) + 0.5) * v + self.org[1]).astype(np.float32)[None, :, None]
        s.Z = ((np.arange(i0[2], i1[2]) + 0.5) * v + self.org[2]).astype(np.float32)[None, None, :]
        s.shape = tuple(int(b - a) for a, b in zip(i0, i1))
        s.key = (np.floor(s.X / v) * 1.37 + np.floor(s.Y / v) * 3.11 + np.floor(s.Z / v) * 5.73)
        return s

    def put(self, sub, mask, mat, jamt=0.07, glow=None, jit=None):
        """Paint `mask` (shape sub.shape) with material id(s). Auto jitter +-jamt/2 per voxel."""
        if sub.shape[0] == 0 or sub.shape[1] == 0 or sub.shape[2] == 0:
            return
        mask = np.broadcast_to(mask, sub.shape)
        sl = sub.sl
        self.occ[sl] |= mask
        self.mat[sl][mask] = np.broadcast_to(mat, sub.shape)[mask]
        j = (hsh(sub.key) - 0.5) * jamt if jit is None else jit
        self.jit[sl][mask] = np.broadcast_to(j, sub.shape)[mask]
        g = self.glow[sl]
        g[mask] = False if glow is None else np.broadcast_to(glow, sub.shape)[mask]

    def erase(self, sub, mask):
        mask = np.broadcast_to(mask, sub.shape)
        self.occ[sub.sl][mask] = False
        self.glow[sub.sl][mask] = False

    def count(self):
        return int(self.occ.sum())

    # --- meshing -------------------------------------------------------------------------------
    def quads(self, occ, tone_of_face=True, colour_fn=None):
        v = self.v
        pad = np.pad(occ, 1)
        Q, CL = [], []
        for ax in range(3):
            for sg in (-1, 1):
                if ax == 2 and sg == -1:
                    continue
                nb = np.roll(pad, -sg, axis=ax)[1:-1, 1:-1, 1:-1]
                idx = np.argwhere(occ & ~nb)
                if ax == 2 and sg == 1 and self.notop is not None and len(idx):
                    idx = idx[idx[:, 2] != self.notop]
                if self.hide and self.vao is not None and len(idx) and not (ax == 2 and self.hide == "sides"):
                    big, off, _R = self.vao
                    q_ = idx + np.asarray(off)
                    q_[:, ax] += sg
                    okm = ~big[q_[:, 0], q_[:, 1], q_[:, 2]]
                    idx = idx[okm]
                if not len(idx):
                    continue
                c = (idx + 0.5) * v + self.org
                o = [0, 1, 2]
                o.remove(ax)
                a, b = o
                q = np.zeros((len(idx), 4, 3), np.float32)
                for k, (da, db) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
                    q[:, k] = c
                    q[:, k, ax] += sg * v / 2
                    q[:, k, a] += da * v / 2
                    q[:, k, b] += db * v / 2
                ti = 0 if (ax == 1 and sg == -1) else (1 if (ax == 2 and sg == 1) else 2)
                t = tuple(idx.T)
                m = self.mat[t]
                tone = np.stack(self.tones)[m, ti]
                cl = np.clip(tone * (1.0 + self.jit[t])[:, None], 0, 1)
                if self.vao is not None:
                    cl = np.clip(cl * self.vao_factor(idx, ax, sg)[:, None], 0, 1)
                if colour_fn:
                    cl = colour_fn(cl, idx)
                Q.append(q)
                CL.append(cl)
        return np.concatenate(Q), np.concatenate(CL)

    def vao_factor(self, idx, ax, sg):
        """Voxel ambient occlusion: occupied fraction of a box in front of the face (R voxels deep, +-R wide)
        in `occ_big` (this piece plus its standard neighbours). Same numbers in a piece and in a merged house."""
        big, off, R = self.vao
        key = id(big)
        if getattr(self, "_I_key", None) != key:
            P = np.pad(big.astype(np.int32), ((1, 0), (1, 0), (1, 0)))
            self._I = P.cumsum(0).cumsum(1).cumsum(2)
            self._I_key = key
        I = self._I
        c = idx + np.asarray(off)
        lo, hi = c - R, c + R + 1
        lo[:, ax] = c[:, ax] + 1 if sg > 0 else c[:, ax] - R
        hi[:, ax] = c[:, ax] + R + 1 if sg > 0 else c[:, ax]
        lo = np.clip(lo, 0, np.array(big.shape))
        hi = np.clip(hi, 0, np.array(big.shape))
        tot = np.zeros(len(idx), np.float32)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    pt = np.where(np.array([dx, dy, dz])[None, :] == 1, hi, lo)
                    sgn = (-1) ** (3 - dx - dy - dz)
                    tot += sgn * I[pt[:, 0], pt[:, 1], pt[:, 2]]
        vol = np.maximum(np.prod(hi - lo, axis=1), 1)
        frac = tot / (R * (2 * R + 1) ** 2)
        return (1.0 - 1.05 * np.clip(frac, 0, 0.6) ** 0.9).astype(np.float32)

    def build_mesh(self, name, bpy, occ=None, emit=0.0, ao=True, colour_fn=None):
        occ = self.occ if occ is None else occ
        q, cl = self.quads(occ, colour_fn=colour_fn)
        n = len(q)
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(4 * n)
        mesh.vertices.foreach_set("co", q.reshape(-1))
        mesh.loops.add(4 * n)
        mesh.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
        mesh.polygons.add(n)
        mesh.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * 4)
        mesh.update()
        ca = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        lc = np.repeat(np.power(cl, 2.2), 4, axis=0)
        ca.data.foreach_set("color", np.concatenate([lc, np.ones((4 * n, 1), np.float32)], 1).reshape(-1))
        ob = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Col"
        if ao and self.vao is None:
            ao_n = nt.nodes.new("ShaderNodeAmbientOcclusion")
            ao_n.inputs["Distance"].default_value = 0.22
            ao_n.samples = 4
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs["Factor"].default_value = 0.6
            nt.links.new(at.outputs["Color"], ao_n.inputs["Color"])
            nt.links.new(at.outputs["Color"], mix.inputs["A"])
            nt.links.new(ao_n.outputs["Color"], mix.inputs["B"])
            nt.links.new(mix.outputs["Result"], em.inputs["Color"])
        else:
            nt.links.new(at.outputs["Color"], em.inputs["Color"])
        em.inputs["Strength"].default_value = 1.0 + emit
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        ob.data.materials.append(mat)
        return ob


# =====================================================================================================
# Primitives
# =====================================================================================================
def box(S, x0, x1, y0, y1, z0, z1, mat, jamt=0.07, glow=None):
    s = S.sub(x0, x1, y0, y1, z0, z1)
    S.put(s, np.ones(s.shape, bool), mat, jamt, glow)
    return s


def cyl(S, cx, cy, r, z0, z1, mat, rfn=None, jamt=0.07):
    s = S.sub(cx - r - 0.05, cx + r + 0.05, cy - r - 0.05, cy + r + 0.05, z0, z1)
    rr = r if rfn is None else rfn(s.Z)
    S.put(s, np.hypot(s.X - cx, s.Y - cy) <= rr, mat, jamt)
    return s


def blob(S, cx, cy, cz, rx, ry, rz, mats, seed=0, rough=0.25, flowers=None, fprob=0.0):
    """Noisy ellipsoid (shrub / bush). mats: list of ids picked per voxel; flowers: (id list)."""
    s = S.sub(cx - rx * 1.2, cx + rx * 1.2, cy - ry * 1.2, cy + ry * 1.2, cz - rz * 1.2, cz + rz * 1.2)
    d = ((s.X - cx) / rx) ** 2 + ((s.Y - cy) / ry) ** 2 + ((s.Z - cz) / rz) ** 2
    nz = hsh(np.floor(s.X / 0.09) * 3.1 + np.floor(s.Y / 0.09) * 1.7 + np.floor(s.Z / 0.09) * 5.3, seed)
    mask = d <= (1.0 - rough * (nz - 0.3))
    pick = (hsh(s.key, seed + 3) * len(mats)).astype(int) % len(mats)
    mm = np.array(mats)[pick]
    if flowers is not None and fprob > 0:
        fl = (hsh(s.key, seed + 9) < fprob) & (s.Z > cz)
        fm = np.array(flowers)[(hsh(s.key, seed + 5) * len(flowers)).astype(int) % len(flowers)]
        mm = np.where(fl, fm, mm)
    S.put(s, mask, mm, 0.12)
    return s


# =====================================================================================================
# Face frames: work on the two visible wall faces, -y (lit) and +x (shaded)
# =====================================================================================================
def fsub(S, face, plane, u0, u1, z0, z1, d0, d1):
    """Region over a wall face. Returns (sub, U, D, Z): U along the face, D outward distance from `plane`."""
    ax = 1 if face in ("-y", "+y") else 0
    plane = float(S.org[ax] + round((plane - S.org[ax]) / S.v) * S.v)
    if face == "-y":
        s = S.sub(u0, u1, plane - d1, plane - d0, z0, z1)
        return s, s.X, plane - s.Y, s.Z
    if face == "+x":
        s = S.sub(plane + d0, plane + d1, u0, u1, z0, z1)
        return s, s.Y, s.X - plane, s.Z
    if face == "+y":
        s = S.sub(u0, u1, plane + d0, plane + d1, z0, z1)
        return s, s.X, s.Y - plane, s.Z
    s = S.sub(plane - d1, plane - d0, u0, u1, z0, z1)  # -x
    return s, s.Y, plane - s.X, s.Z


def frame(S, face, plane, u0, u1, z0, z1, posts, rails, mat, peg=None, braces=(), th=3, depth=2, ztop=None):
    """Heavy timber frame on a wall face: posts at u positions, rails at z positions, diagonal braces
    [(ua, za, ub, zb)]. Bars are `th` voxels thick and stand `depth` voxels proud of the plane."""
    v = S.v
    t = th * v / 2
    s, U, D, Z = fsub(S, face, plane, u0 - t, u1 + t, z0, z1, -v, depth * v)
    zt = z1 if ztop is None else ztop
    m = np.zeros(s.shape, bool)
    for p in posts:
        m |= np.abs(U - p) <= t
    for r in rails:
        m |= np.abs(Z - r) <= t
    for (ua, za, ub, zb) in braces:
        L = math.hypot(ub - ua, zb - za)
        d = np.abs((U - ua) * (zb - za) - (Z - za) * (ub - ua)) / L
        tt = ((U - ua) * (ub - ua) + (Z - za) * (zb - za)) / (L * L)
        m |= (d <= t * 0.9) & (tt >= -0.02) & (tt <= 1.02)
    m &= (D > 0) & (Z <= zt)
    S.put(s, m, mat, 0.12)
    if peg is not None:
        pm = np.zeros(s.shape, bool)
        for p in posts:
            pm |= (np.abs(U - p) <= v * 0.6) & (np.abs(((Z - z0) % 0.45) - 0.22) <= v * 0.6)
        S.put(s, pm & m & (D > v * 1.0), peg, 0.05)


def window(S, face, plane, uc, zc, w, h, frame_mat, glass_mat, sill_mat=None, panes=(2, 3), arch=False,
           glow=True, shutter_mat=None, depth=2):
    v = S.v
    ft = 3 * v
    s, U, D, Z = fsub(S, face, plane, uc - w / 2 - ft - 2 * v, uc + w / 2 + ft + 2 * v, zc - h / 2 - ft - 3 * v,
                      zc + h / 2 + ft, -2 * v, (depth + 1) * v)
    du, dz = np.abs(U - uc), Z - zc
    inner = (du <= w / 2) & (np.abs(dz) <= h / 2)
    if arch:
        r = w / 2
        top = zc + h / 2 - r
        inner = (du <= r) & (Z >= zc - h / 2) & ((Z <= top) | (np.hypot(U - uc, Z - top) <= r))
    outer = (du <= w / 2 + ft) & (np.abs(dz) <= h / 2 + ft)
    if arch:
        r2 = w / 2 + ft
        top = zc + h / 2 - w / 2
        outer = (du <= r2) & (Z >= zc - h / 2 - ft) & ((Z <= top) | (np.hypot(U - uc, Z - top) <= r2))
    ring = outer & ~inner & (D > -v * 0.5)
    S.put(s, ring, frame_mat, 0.1)
    gl = inner & (D > -2 * v) & (D <= 0.5 * v)
    S.erase(s, inner & (D > 0.5 * v))
    S.put(s, gl, glass_mat, 0.1, glow=glow)
    mu = gl & (np.zeros(s.shape, bool) | (np.abs(U - uc) < v * 0.8) & (panes[0] > 1))
    for k in range(1, panes[1]):
        mu |= np.abs(Z - (zc - h / 2 + h * k / panes[1])) < v * 0.7
    for k in range(1, panes[0]):
        mu |= np.abs(U - (uc - w / 2 + w * k / panes[0])) < v * 0.7
    mu &= gl
    S.put(s, mu, frame_mat, 0.08, glow=False)
    if sill_mat is not None:
        sm = (du <= w / 2 + ft + 2 * v) & (Z >= zc - h / 2 - ft - 3 * v) & (Z < zc - h / 2 - ft) & (D > -v) & (D < 3 * v)
        S.put(s, sm, sill_mat, 0.1)
    if shutter_mat is not None:
        for sg in (-1, 1):
            sh = (np.abs(U - (uc + sg * (w / 2 + ft + 0.1))) <= 0.1) & (np.abs(dz) <= h / 2 + ft) & (D > 0) & (D < 2 * v)
            S.put(s, sh, shutter_mat, 0.1)


def door(S, face, plane, uc, w, h, plank_mat, frame_mat, iron_mat, z0=0.0, arch=False, step_mat=None, glow=False):
    v = S.v
    ft = 3 * v
    s, U, D, Z = fsub(S, face, plane, uc - w / 2 - ft, uc + w / 2 + ft, z0, z0 + h + ft + v, -2 * v, 3 * v)
    du = np.abs(U - uc)
    inner = (du <= w / 2) & (Z <= z0 + h)
    if arch:
        r = w / 2
        top = z0 + h - r
        inner = (du <= r) & ((Z <= top) | (np.hypot(U - uc, Z - top) <= r))
    outer = (du <= w / 2 + ft) & (Z <= z0 + h + ft)
    S.put(s, outer & ~inner & (D > -v * 0.5), frame_mat, 0.1)
    plank = inner & (D > -2 * v) & (D <= 0)
    S.erase(s, inner & (D > 0))
    stripe = np.floor((U - uc) / (2.5 * v))
    pm = plank_mat
    S.put(s, plank, pm, 0.16, jit=(hsh(stripe * 3.7) - 0.5) * 0.18 + (hsh(s.key) - 0.5) * 0.04)
    straps = plank & ((np.abs(Z - (z0 + h * 0.22)) < v * 1.2) | (np.abs(Z - (z0 + h * 0.72)) < v * 1.2))
    S.put(s, straps, iron_mat, 0.06)
    hnd = plank & (np.abs(U - (uc + w * 0.3)) < v * 1.2) & (np.abs(Z - (z0 + h * 0.48)) < v * 1.2)
    S.put(s, hnd, iron_mat, 0.0)
    if step_mat is not None:
        st = fsub(S, face, plane, uc - w / 2 - 3 * v, uc + w / 2 + 3 * v, z0, z0 + 3 * v, 2 * v, 9 * v)
        S.put(st[0], np.ones(st[0].shape, bool), step_mat, 0.1)


def flower_box(S, face, plane, uc, zc, w, box_mat, leaf_mats, flower_mats, seed=1):
    v = S.v
    s, U, D, Z = fsub(S, face, plane, uc - w / 2, uc + w / 2, zc, zc + 9 * v, 0, 5 * v)
    bx = (Z < zc + 3 * v) & (D > 0)
    S.put(s, bx, box_mat, 0.1)
    pk = (hsh(s.key, seed) * len(leaf_mats)).astype(int) % len(leaf_mats)
    lf = (Z >= zc + 3 * v) & (Z < zc + 3 * v + v * (2 + (hsh(np.floor(U / v), seed) * 3).astype(int))) & (D > v * 0.5)
    fl = lf & (Z >= zc + 3 * v + 2 * v) & (hsh(s.key, seed + 2) < 0.55)
    mm = np.where(fl, np.array(flower_mats)[(hsh(s.key, seed + 4) * len(flower_mats)).astype(int) % len(flower_mats)],
                  np.array(leaf_mats)[pk])
    S.put(s, lf, mm, 0.12)


def ivy(S, face, plane, u0, u1, zmax, leaf_mats, seed=1, strands=6, spread=0.18, z0=0.0, glowproof=True):
    """Ivy clinging to a wall face: a few strands growing up from the plinth, leafy clusters of 1-2 voxels."""
    v = S.v
    rs = np.random.RandomState(seed)
    s, U, D, Z = fsub(S, face, plane, u0, u1, z0, zmax, 0, 2 * v)
    m = np.zeros(s.shape, bool)
    for _ in range(strands):
        uc = rs.uniform(u0 + 0.1, u1 - 0.1)
        hh = rs.uniform(0.35, 0.6) * (zmax - z0)
        wob = np.sin((Z - z0) * rs.uniform(4, 9) + rs.uniform(0, 6)) * 0.07
        w = spread * (1 - (Z - z0) / hh).clip(0, 1) + 0.03
        m |= (np.abs(U - uc - wob) < w) & (Z < z0 + hh) & (hsh(s.key, seed) < 0.85)
    m &= D > 0
    # never over glass: skip voxels where the face already has glow glass
    ex = S.glow[s.sl]
    m &= ~(ex.any(axis=0 if face == "+x" else 1, keepdims=True))
    pk = (hsh(s.key, seed + 1) * len(leaf_mats)).astype(int) % len(leaf_mats)
    S.put(s, m, np.array(leaf_mats)[pk], 0.14)


def chimney(S, cx, cy, w, d, z0, z1, stone_mat, cap_mat, dark_mat):
    v = S.v
    s = S.sub(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z0, z1)
    row = np.floor(s.Z / (3 * v))
    S.put(s, np.ones(s.shape, bool), stone_mat, 0.12, jit=(hsh(np.floor((s.X + s.Y) / (4 * v)) * 1.7, row) - 0.5) * 0.2)
    c = S.sub(cx - w / 2 - 2 * v, cx + w / 2 + 2 * v, cy - d / 2 - 2 * v, cy + d / 2 + 2 * v, z1, z1 + 3 * v)
    S.put(c, np.ones(c.shape, bool), cap_mat, 0.08)
    hole = S.sub(cx - w / 2 + 3 * v, cx + w / 2 - 3 * v, cy - d / 2 + 3 * v, cy + d / 2 - 3 * v, z1 + 2 * v, z1 + 3 * v)
    S.put(hole, np.ones(hole.shape, bool), dark_mat, 0.0)


def plinth(S, x0, x1, y0, y1, h, mat_a, mat_b, moss, seed=3, mortar=None, bw=0.3):
    """Coursed block plinth with mortar shadow and moss at the base."""
    v = S.v
    s = S.sub(x0, x1, y0, y1, 0, h)
    row = np.floor(s.Z / (4 * v))
    u = s.X + s.Y + (row % 2) * bw * 0.43
    bid = np.floor(u / bw) + row * 11
    hv = hsh(bid * 1.3, seed)
    mm = np.where(hv > 0.5, mat_a, mat_b)
    mort = (((u / bw) % 1) < 0.1) | (((s.Z / (4 * v)) % 1) < 0.2)
    mm = np.where(mort, mat_b, mm)
    mos = (s.Z < 3 * v) & (hsh(s.key, seed + 2) < 0.28)
    mm = np.where(mos, moss, mm)
    S.put(s, np.ones(s.shape, bool), mm, 0.1, jit=(hsh(bid, seed + 1) - 0.5) * 0.16 + (hsh(s.key) - 0.5) * 0.05 - mort * 0.05)


def stone_block(S, x0, x1, y0, y1, z0, z1, mat_a, mat_b, rowh=0.16, blockw=0.32, seed=5, jit_amt=0.14, under=False, T=0.2):
    """Coursed ashlar / castle stone volume."""
    v = S.v
    s = S.sub(x0, x1, y0, y1, z0, z1)
    row = np.floor((s.Z - z0) / rowh)
    u = s.X + s.Y + (row % 2) * blockw / 2
    bid = np.floor(u / blockw) + row * 13
    mm = np.where(hsh(bid, seed) > 0.45, mat_a, mat_b)
    mort = (((u / blockw) % 1) < v * 1.1 / blockw) | ((((s.Z - z0) / rowh) % 1) < v * 1.1 / rowh)
    mm = np.where(mort, mat_b, mm)
    mk = np.ones(s.shape, bool)
    if under:
        hh = S.roofh[s.sl[0], s.sl[1]][:, :, None]
        mk = s.Z <= np.where(np.isfinite(hh), hh - T, z1)
    S.put(s, mk, mm, 0.07, jit=(hsh(bid, seed + 1) - 0.5) * jit_amt - mort * 0.07)
    return s


def plaster(S, x0, x1, y0, y1, z0, z1, mat, under=None, T=0.0, crack=None, seed=2):
    """Plaster volume; if `under` is given, only up to the roof underside (roofh - T)."""
    s = S.sub(x0, x1, y0, y1, z0, z1)
    mk = np.ones(s.shape, bool)
    if under is not None:
        ix = s.sl[0]
        iy = s.sl[1]
        hh = under[ix, iy][:, :, None]
        mk = s.Z <= (hh - T)
    nz = hsh(np.floor(s.X / 0.2) * 2.1 + np.floor(s.Z / 0.2) * 7.3 + np.floor(s.Y / 0.2) * 3.3, seed)
    mm = mat
    if crack is not None:
        c = (nz > 0.86) & (hsh(s.key, seed) < 0.35)
        mm = np.where(c, crack, mat)
    S.put(s, mk, mm, 0.05, jit=(nz - 0.5) * 0.06 + (hsh(s.key) - 0.5) * 0.04)
    return s


# =====================================================================================================
# Roofs: heightfield specs -> courses of tile / slate / thatch
# =====================================================================================================
def gable(x0, x1, y0, y1, zeave, slope, ridge="x", T=0.2, style="tile", pal="common", seed=1, sag=0.0, **kw):
    d = dict(kind="gable", x0=x0, x1=x1, y0=y0, y1=y1, zeave=zeave, slope=slope, ridge=ridge, T=T, style=style,
             pal=pal, seed=seed, sag=sag)
    d.update(kw)
    return d


def shed(x0, x1, y0, y1, zlow, zhigh, high="+y", T=0.16, style="tile", pal="common", seed=1, **kw):
    d = dict(kind="shed", x0=x0, x1=x1, y0=y0, y1=y1, zlow=zlow, zhigh=zhigh, high=high, T=T, style=style, pal=pal,
             seed=seed)
    d.update(kw)
    return d


def cone(cx, cy, r, zbase, height, T=0.2, style="tile", pal="castle", seed=1, **kw):
    d = dict(kind="cone", cx=cx, cy=cy, r=r, zbase=zbase, height=height, T=T, style=style, pal=pal, seed=seed)
    d.update(kw)
    return d


def roofs(S, specs, accents=None):
    """Compute all roof heightfields over the whole grid, let the highest win per column (so overlapping
    gables form valleys and cross gables), and paint the winning courses. Sets S.roofh. Returns S.roofh."""
    v = S.v
    nx, ny, _ = S.n
    X = ((np.arange(nx) + 0.5) * v + S.org[0]).astype(np.float32)[:, None]
    Y = ((np.arange(ny) + 0.5) * v + S.org[1]).astype(np.float32)[None, :]
    hs, ss, ts, es, valid = [], [], [], [], []
    for sp in specs:
        k = sp["kind"]
        if k == "gable":
            inx = (X >= sp["x0"]) & (X <= sp["x1"])
            iny = (Y >= sp["y0"]) & (Y <= sp["y1"])
            if sp["ridge"] == "x":
                yr, hw = (sp["y0"] + sp["y1"]) / 2, (sp["y1"] - sp["y0"]) / 2
                if "rc" in sp:  # clipped footprint (kit pieces): the true ridge line and half span, not the clip centre
                    yr, hw = sp["rc"], sp["hwid"]
                a = np.abs(Y - yr) + 0 * X
                along = X + 0 * Y
                eave = hw - a
            else:
                xr, hw = (sp["x0"] + sp["x1"]) / 2, (sp["x1"] - sp["x0"]) / 2
                if "rc" in sp:
                    xr, hw = sp["rc"], sp["hwid"]
                a = np.abs(X - xr) + 0 * Y
                along = Y + 0 * X
                eave = hw - a
            ln = (sp["x1"] - sp["x0"]) if sp["ridge"] == "x" else (sp["y1"] - sp["y0"])
            lo = sp["x0"] if sp["ridge"] == "x" else sp["y0"]
            sagv = sp["sag"] * np.sin(np.clip((along - lo) / ln, 0, 1) * math.pi)
            h = sp["zeave"] + (hw - a) * sp["slope"] - sagv
            h = h + 0 * X + 0 * Y
            s = a * math.sqrt(1 + sp["slope"] ** 2)
            if sp.get("hip") is not None:  # hip end: (end eave coordinate along the ridge, inward sign)
                e0, sg = sp["hip"]
                dend = (along - e0) * sg
                he = sp["zeave"] + dend * sp["slope"]
                facet = he < h
                acr = (Y + 0 * X) if sp["ridge"] == "x" else (X + 0 * Y)
                h = np.minimum(h, he)
                s = np.where(facet, (hw - dend) * math.sqrt(1 + sp["slope"] ** 2), s)
                along = np.where(facet, acr + 50.0, along)   # courses on the end facet run across (offset: own pattern)
                a = np.where(facet, hw - dend, a)
            valid_ = inx & iny
            ts.append(along + 0 * a)
            ss.append(s)
            es.append(a * 0 + (hw - a) / max(hw, 1e-3))  # 0 at ridge... reuse below
            es[-1] = hw - (hw - a)  # = a: distance from ridge
            sp["_hw"] = hw
            hs.append(np.where(valid_, h, -np.inf))
            valid.append(valid_)
        elif k == "shed":
            inx = (X >= sp["x0"]) & (X <= sp["x1"])
            iny = (Y >= sp["y0"]) & (Y <= sp["y1"])
            valid_ = inx & iny
            if sp["high"] in ("+y", "-y"):
                f = (Y - sp["y0"]) / (sp["y1"] - sp["y0"]) + 0 * X
                if sp["high"] == "-y":
                    f = 1 - f
                along = X + 0 * Y
                dist = (1 - f) * abs(sp["y1"] - sp["y0"])
                ln = sp["y1"] - sp["y0"]
            else:
                f = (X - sp["x0"]) / (sp["x1"] - sp["x0"]) + 0 * Y
                if sp["high"] == "-x":
                    f = 1 - f
                along = Y + 0 * X
                dist = (1 - f) * abs(sp["x1"] - sp["x0"])
                ln = sp["x1"] - sp["x0"]
            h = sp["zlow"] + f * (sp["zhigh"] - sp["zlow"])
            slope = (sp["zhigh"] - sp["zlow"]) / abs(ln)
            hs.append(np.where(valid_, h, -np.inf))
            ss.append(dist * math.sqrt(1 + slope ** 2))
            ts.append(along)
            es.append(dist)
            sp["_hw"] = abs(ln)
            valid.append(valid_)
        else:  # cone
            rad = np.hypot(X - sp["cx"], Y - sp["cy"])
            valid_ = rad <= sp["r"]
            h = sp["zbase"] + (1 - rad / sp["r"]) * sp["height"]
            hs.append(np.where(valid_, h, -np.inf))
            ss.append((sp["r"] - rad) * math.sqrt(1 + (sp["height"] / sp["r"]) ** 2))
            ts.append(np.arctan2(Y - sp["cy"], X - sp["cx"]) + 0 * rad)
            es.append(sp["r"] - rad)  # distance up from the eave
            sp["_hw"] = sp["r"]
            valid.append(valid_)
    H = np.stack(hs)
    owner = H.argmax(0)
    top = H.max(0)
    S.roofh = top.copy()
    S.plan = []
    for i, sp in enumerate(specs):
        own = (owner == i) & np.isfinite(top)
        mat2d, jit2d, dh = _courses(S, sp, ss[i], ts[i], es[i], own, X + 0 * Y, Y + 0 * X)
        h = hs[i] + dh
        S.roofh = np.where(own, h, S.roofh)
        S.plan.append((sp, own, h, mat2d, jit2d))
    _fill_crease_pits(S, owner, np.isfinite(top))
    return S.roofh


def _fill_crease_pits(S, owner, fin, passes=2):
    """G5 fix: where two roof planes meet (valley crease, owner changes), course jitter left 1-2 voxel pits that the
    voxel AO turned into dark specks. Raise each crease column to the lowest of its 4 neighbours."""
    if len(S.plan) < 2:
        return
    P = np.pad(owner, 1, mode="edge")
    F = np.pad(fin, 1)
    crease = np.zeros(owner.shape, bool)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        o2 = P[1 + dx:P.shape[0] - 1 + dx, 1 + dy:P.shape[1] - 1 + dy]
        f2 = F[1 + dx:F.shape[0] - 1 + dx, 1 + dy:F.shape[1] - 1 + dy]
        crease |= (o2 != owner) & f2
    crease &= fin
    crease = crease | (np.pad(crease, 1)[2:, 1:-1] | np.pad(crease, 1)[:-2, 1:-1] | np.pad(crease, 1)[1:-1, 2:]
                       | np.pad(crease, 1)[1:-1, :-2]) & fin
    R = S.roofh
    for _ in range(passes):
        H = np.pad(np.where(fin, R, np.inf), 1, constant_values=np.inf)
        nmin = np.minimum.reduce([H[2:, 1:-1], H[:-2, 1:-1], H[1:-1, 2:], H[1:-1, :-2]])
        R = np.where(crease & np.isfinite(nmin) & (nmin > R), nmin, R)
    S.roofh = R
    S.plan = [(sp, own, np.where(own, R, h), m2, j2) for (sp, own, h, m2, j2) in S.plan]


def paint_roofs(S):
    """Paint the slabs planned by roofs(); call after walls, so the roof wins where they overlap."""
    v = S.v
    zs = ((np.arange(S.n[2]) + 0.5) * v)[None, None, :]
    for sp, own, h, mat2d, jit2d in S.plan:
        if not own.any():
            continue
        ix0, ix1 = np.where(own.any(1))[0][[0, -1]]
        iy0, iy1 = np.where(own.any(0))[0][[0, -1]]
        sl = (slice(ix0, ix1 + 1), slice(iy0, iy1 + 1))
        hh = np.where(own[sl], h[sl], -9)
        mask = (zs <= hh[:, :, None]) & (zs > hh[:, :, None] - sp["T"])
        S.occ[sl[0], sl[1], :] |= mask
        mm = np.broadcast_to(mat2d[sl][:, :, None], mask.shape)
        jj = np.broadcast_to(jit2d[sl][:, :, None], mask.shape)
        S.mat[sl[0], sl[1], :][mask] = mm[mask]
        S.jit[sl[0], sl[1], :][mask] = jj[mask]
        S.glow[sl[0], sl[1], :][mask] = False


def moss_mat(S, base_id, k=0.5):
    """Dull olive / grey-green: the base tone blended k into an olive, so moss never pops."""
    key = ("moss", base_id, k)
    if key not in S.cache:
        olive = np.stack([hexrgb(h) for h in ("#76805a", "#5f6a48", "#4d573b")])
        S.tones.append(S.tones[base_id] * (1 - k) + olive * k)
        S.cache[key] = len(S.tones) - 1
    return S.cache[key]


def _courses(S, sp, s, t, e, own, X, Y):
    """Per-column material id, jitter and height offset for the covering style."""
    v = S.v
    P = sp["pal"]
    style = sp["style"]
    sd = sp["seed"]
    mat = np.zeros(s.shape, np.int16)
    jit = np.zeros(s.shape, np.float32)
    dh = np.zeros(s.shape, np.float32)
    north = (Y > (sp.get("y0", 0) + sp.get("y1", 0)) / 2) if sp["kind"] == "gable" else (Y > 0)
    if style in ("tile", "slate"):
        if style == "tile":
            ch, tw = 0.18, sp.get("tw", 0.26)
            sl_ = sp.get("slots", ("roof_light", "roof_mid", "roof_dark"))
            lt, md, dk = S.m(P, sl_[0]), S.m(P, sl_[1]), S.m(P, sl_[2])
        else:
            ch, tw = 0.13, sp.get("tw", 0.2)
            lt, md, dk = S.m(P, "roof_light"), S.m(P, "roof_mid"), S.m(P, "roof_dark")
        row = np.floor(s / ch)
        u = t + (row % 2) * tw / 2
        if sp["kind"] == "cone":
            n = np.maximum(6, np.round(2 * math.pi * (sp["r"] - row * ch * 0.7) / tw))
            u = (t + math.pi) / (2 * math.pi) * n + (row % 2) * 0.5
            tid = np.floor(u)
            fu = u % 1
            ue = fu
        else:
            tid = np.floor(u / tw)
            if sp.get("period"):  # tile pattern repeats every `period` tiles (kit pieces: slices one tile long)
                tid = tid % sp["period"]
            ue = (u / tw) % 1
        hv = hsh(tid * 1.7 + row * 0.37 + sd, row * 0.11 + sd)
        pick = np.where(hv < 0.2, dk, np.where(hv > 0.78, lt, md))
        if style == "slate":
            pick = np.where(hv > 0.9, lt, np.where(hv < 0.1, dk, md))
        mos = north & (hsh(tid * 2.3, row * 0.9 + sd) < 0.09) & (style == "tile")
        edge = (ue < (0.16 if style == "tile" else 0.1)) | (((s / ch) % 1) < 0.2)
        pick = np.where(edge, S.m(P, "roof_dark") if style == "slate" else dk, pick)
        mat = pick.astype(np.int16)
        jit = ((hsh(tid * 1.1, row + sd) - 0.5) * 0.1 + np.where(edge, -0.06, 0.0)).astype(np.float32)
        if style == "tile":
            dh = np.where(hsh(tid * 3.1, row * 0.7 + sd) > 0.82, -v, 0.0) + np.where(((s / ch) % 1) > 0.55, v * 0.0, 0.0)
        # ridge cap
        rcap = s < 0.05 + v
        if style == "slate":
            mat = np.where(rcap, S.m("wealthy", "plinth_dark"), mat)
        else:
            mat = np.where(rcap, lt, mat)
        dh = dh + np.where(rcap & (sp["kind"] != "cone"), v, 0.0)
    elif style == "thatch":
        tp = sp.get("thatch_pal", "village")
        sl_ = sp.get("thatch_slots", ("thatch", "roof_dark", "roof_light"))
        th, ldk, lt = S.m(tp, sl_[0]), S.m(tp, sl_[1]), S.m(tp, sl_[2])
        kind = sp["kind"]
        hw = sp["_hw"]
        per = bool(sp.get("period"))
        t0 = t
        if per:  # kit slices: every pattern repeats every tile along the ridge (t period 1)
            t = np.mod(t, 1.0)
        if kind == "gable":
            toe = hw - e
            vg = np.minimum(X - sp["x0"], sp["x1"] - X) if sp["ridge"] == "x" else np.minimum(Y - sp["y0"], sp["y1"] - Y)
        elif kind == "shed":
            toe = hw - e
            vg = np.minimum(X - sp["x0"], sp["x1"] - X) if sp["high"] in ("+y", "-y") else np.minimum(Y - sp["y0"], sp["y1"] - Y)
        else:
            toe, vg = e, e + 9.0
        # geometry: a smooth, thick mass; rounded eaves and verges, gentle undulation, sag, rolled ridge
        r = sp.get("round", 0.2)
        d = np.clip(r - np.minimum(toe, vg), 0, r)
        drop = r - np.sqrt(np.maximum(r * r - d * d, 0))
        und = (0.02 * np.sin(t * 2.7 + sd) + 0.012 * np.sin(t * 5.3 + s * 1.7 + sd * 2)) if not per else (0.02 * np.sin(t * 6.2832 + sd) + 0.012 * np.sin(t * 12.566 + s * 1.7 + sd * 2))
        ms = sp.get("mid", 0.03) * np.sin(np.pi * np.clip(toe / max(hw, 1e-3), 0, 1))
        dips = sp.get("dips", 0.0) * np.maximum(0, np.sin(t * (1.3 if not per else 6.2832) + sd) * np.sin(s * 2.1 + sd * 1.7))
        dh = -drop + und - ms - dips
        rs = sp.get("ridge_style", "wrap")
        # straw strokes along the fall line: 1-voxel columns, varied length, slight lateral wander
        wob = v * 1.2 * np.sin(s * 2.0 + hsh(np.floor(t / 0.5), sd) * 6.28)
        id_ = np.floor((t + wob) / v)
        slen = (5 + 12 * hsh(id_ * 3.1, sd)) * v * 1.5
        seg = np.floor((s + hsh(id_, sd) * 0.6) / slen)
        val = hsh(id_ * 1.7 + sd, seg * 0.9)
        wm = S.m(tp, sp["warm_slot"]) if sp.get("warm_slot") else th
        pick = np.where(val > 0.82, lt, np.where(val > 0.45, wm, th))
        gap = (hsh(id_ * 0.37, sd + 5) > 0.86) & (hsh(id_, np.floor(s / 0.9) + sd) > 0.25)
        pick = np.where(gap | (val < 0.1), ldk, pick)
        # very shallow ridging along the strokes so the light catches them
        rib = np.floor(id_ / (2 + (hsh(np.floor(id_ / 6), sd) > 0.5))) % 2
        dh = dh + rib * v
        # eave / verge: packed straw ends, a band ~3.5 voxels deep with a dotted end-grain texture
        edge_d = np.minimum(toe, vg)
        band = edge_d < 0.16
        dots = hsh(np.floor(t / v) * 1.3, np.floor(edge_d / v) * 2.7 + sd)
        pick = np.where(band, np.where(dots > 0.55, lt, np.where(dots < 0.25, ldk, th)), pick)
        if kind != "cone":
            if rs == "block":
                br = s < 0.22
                dh = dh + np.where(br, 0.15, 0.0)
                rp = np.where(hsh(id_ * 1.3, 4) > 0.5, lt, wm)
                pick = np.where(br, rp, pick)
                x1 = (((t + s * 2.5) / (0.34 if not per else 0.3333)) % 1) < 0.09
                x2 = (((t - s * 2.5) / (0.34 if not per else 0.3333)) % 1) < 0.09
                low = np.abs(s - 0.21) < v * 0.7
                pick = np.where(br & (x1 | x2 | low), ldk, pick)
            else:
                w = sp.get("roll", 0.14)
                roll = np.where(s < w, 0.13 * np.sqrt(np.clip(1 - (s / w) ** 2, 0, 1)), 0.0)
                dh = dh + roll
                wrap = (s < w) & (((t / (0.12 if not per else 0.125)) % 1) < 0.18)
                pick = np.where(s < w, np.where(wrap, ldk, np.where(hsh(id_, 2) > 0.5, lt, wm)), pick)
        if sp.get("fresh_slot"):  # a repair: only a slightly fresher straw tone
            fr = S.m(tp, sp["fresh_slot"])
            zone = hsh(np.floor(t / 0.8) * 2.9, np.floor(s / 0.8) + sd * 5) > 0.86
            pick = np.where(zone & (val > 0.3) & (edge_d > 0.16), fr, pick)
        mat = pick.astype(np.int16)
        jit = ((hsh(id_, seg) - 0.5) * 0.08).astype(np.float32)
    return mat, jit, dh


def fill_under(S, x0, x1, y0, y1, z0, ztop, mat, T=0.2, seed=2, crack=None, mask2d=None, margin=0.0):
    """Plaster volume to just under the roofs (or `ztop` where there is none)."""
    s = S.sub(x0, x1, y0, y1, z0, ztop)
    hh = S.roofh[s.sl[0], s.sl[1]][:, :, None]
    lim = np.where(np.isfinite(hh), hh - T - margin, ztop)
    mk = s.Z <= np.minimum(lim, ztop)
    if mask2d is not None:
        mk &= mask2d(s)
    nz = hsh(np.floor(s.X / 0.2) * 2.1 + np.floor(s.Z / 0.2) * 7.3 + np.floor(s.Y / 0.2) * 3.3, seed)
    mm = mat
    if crack is not None:
        c = (nz > 0.84) & (hsh(s.key, seed) < 0.4)
        mm = np.where(c, crack, mat)
    S.put(s, mk, mm, 0.05, jit=(nz - 0.5) * 0.06 + (hsh(s.key) - 0.5) * 0.04)
    return s


GLOW_AMBER = np.array((0.97, 0.62, 0.26), np.float32)   # capped: panes read amber at emission strength 1 (G5 fix)
GLOW_HOT = np.array((0.99, 0.74, 0.38), np.float32)


def glow_colour(cl, idx):
    """Night pane colour: amber, a little hotter on some voxels; never near white (render with emit=0)."""
    k = hsh(idx[:, 0] * 1.37 + idx[:, 1] * 3.11 + idx[:, 2] * 5.73, 7.0)[:, None].astype(np.float32)
    return GLOW_AMBER * (1 - k * 0.5) + GLOW_HOT * (k * 0.5)


GLOW_MAGIC = np.array((0.70, 0.46, 0.97), np.float32)


def glow_colour_for(S):
    """glow_colour, but voxels whose material is in S.magic_mats glow violet (alchemist bottles, mage lamps)."""
    mm = getattr(S, "magic_mats", None)
    if not mm:
        return glow_colour

    def f(cl, idx):
        out = glow_colour(cl, idx)
        mk = np.isin(S.mat[tuple(idx.T)], list(mm))
        out[mk] = GLOW_MAGIC
        return out
    return f


# =====================================================================================================
# Street-variety helpers (shared by kit2_families pieces and kit2_street_mockup): stamping, board cladding,
# open shop bay, jetty joist ends, arched passage
# =====================================================================================================
def stamp(S, L, x, y, z=0.0):
    """Copy local piece scene L (same voxel size, shared tones) into S with L's origin at (x, y, z)."""
    v = S.v
    off = np.round((np.asarray(L.org, np.float64) + np.array((x, y, z)) - np.asarray(S.org, np.float64)) / v).astype(int)
    ds, ss = [], []
    for a in range(3):
        d0, d1 = int(off[a]), int(off[a]) + L.occ.shape[a]
        c0, c1 = max(d0, 0), min(d1, S.n[a])
        if c1 <= c0:
            return
        ds.append(slice(c0, c1))
        ss.append(slice(c0 - d0, c1 - d0))
    ds, ss = tuple(ds), tuple(ss)
    m = L.occ[ss]
    S.occ[ds] |= m
    S.mat[ds][m] = L.mat[ss][m]
    S.jit[ds][m] = L.jit[ss][m]
    S.glow[ds][m] = L.glow[ss][m]
    mm = getattr(L, "magic_mats", None)
    if mm:
        S.magic_mats = set(getattr(S, "magic_mats", set())) | set(mm)


def whole(S):
    """A sub over the whole grid."""
    return S.sub(float(S.org[0]), float(S.org[0]) + S.n[0] * S.v, float(S.org[1]), float(S.org[1]) + S.n[1] * S.v,
                 0.0, S.n[2] * S.v)


def boards(S, s, mask, pal, width=0.2, seed=3):
    """Vertical board cladding (slum set) over `mask` in sub s: boards of the set's own wall tone (2 tones),
    dark timber joints, per-board tone jitter."""
    u = s.X + s.Y
    bid = np.floor(u / width)
    joint = ((u / width) % 1) < 0.16
    mm = np.where(joint, S.m(pal, "timber"), np.where(hsh(bid, seed) > 0.5, S.m(pal, "wall"), S.m(pal, "wall", -0.05)))
    S.put(s, mask, mm, 0.06, jit=(hsh(bid * 1.7, np.floor(s.Z / 0.9)) - 0.5) * 0.12 - joint * 0.05)


def shop_bay(S, face, plane, uc, w, z0, z1, dark, counter, flap, goods, depth=0.7, seed=1):
    """Open shop-front bay in a wall: opening (erased `depth` in), dark interior back that glows at night,
    counter board out over the sill, goods on it, the lower shutter let down as a flap."""
    v = S.v
    s, U, D, Z = fsub(S, face, plane, uc - w / 2, uc + w / 2, z0, z1, -depth, 3 * v)
    S.erase(s, np.ones(s.shape, bool))
    s, U, D, Z = fsub(S, face, plane, uc - w / 2, uc + w / 2, z0, z1, -depth - 2 * v, -depth)
    S.put(s, np.ones(s.shape, bool), dark, 0.05, glow=np.broadcast_to(Z > z0 + 2 * v, s.shape))
    s, U, D, Z = fsub(S, face, plane, uc - w / 2 - 0.06, uc + w / 2 + 0.06, z0 - 0.07, z0, -depth, 0.2)
    S.put(s, np.ones(s.shape, bool), counter, 0.08)
    s, U, D, Z = fsub(S, face, plane, uc - w / 2, uc + w / 2, z0 - 0.5, z0 - 0.07, 0.12, 0.17)
    S.put(s, np.ones(s.shape, bool), flap, 0.12)
    for k, gu in enumerate(np.linspace(uc - w / 2 + 0.16, uc + w / 2 - 0.16, 3)):
        s, U, D, Z = fsub(S, face, plane, gu - 0.12, gu + 0.12, z0, z0 + 0.16, -0.35, 0.12)
        hv = hsh(s.key, k + 3 + seed)
        S.put(s, (np.hypot((U - gu) / 0.12, (Z - z0) / 0.16) < 1.0) & (hv < 0.9), np.where(hv > 0.5, goods[0], goods[1]), 0.12)


def joists(S, face, plane, u0, u1, ztop, depth, mat, pitch=0.32, h=0.16, w=0.1):
    """Jetty joist ends: square beam ends poking `depth` out of a face under an overhang (top at ztop)."""
    for u in np.arange(u0 + pitch / 2, u1 - w / 2, pitch):
        s, U, D, Z = fsub(S, face, plane, u - w / 2, u + w / 2, ztop - h, ztop, 0.0, depth)
        S.put(s, np.ones(s.shape, bool), mat, 0.1, jit=np.where(D > depth - 2 * S.v, 0.06, 0.0) + (hsh(s.key) - 0.5) * 0.06)


def arch_passage(S, face, plane, uc, w, h, depth, ring_mat, ring=0.14, soffit=True):
    """Arched passage straight through a wall or wing (front face at `plane`, back face `depth` behind it):
    erases the opening, voussoir ring proud on both faces, stone soffit inside."""
    v = S.v
    r = w / 2
    sp = h - r
    s, U, D, Z = fsub(S, face, plane, uc - r - ring - v, uc + r + ring + v, 0.0, h + ring + v, -depth - 3 * v, 3 * v)
    du = np.abs(U - uc)
    inner = (du <= r) & ((Z <= sp) | (np.hypot(U - uc, Z - sp) <= r))
    outer = (du <= r + ring) & ((Z <= sp) | (np.hypot(U - uc, Z - sp) <= r + ring))
    shell = (du <= r + 2 * v) & ((Z <= sp) | (np.hypot(U - uc, Z - sp) <= r + 2 * v)) & ~inner
    had = S.occ[s.sl].copy()
    S.erase(s, inner & (D > -depth - 3 * v))
    faces = ((D > -2 * v) & (D <= 2 * v)) | ((D >= -depth - 2 * v) & (D < -depth + 2 * v))
    vs = np.floor(np.arctan2(Z - sp, U - uc) / 0.35)
    S.put(s, outer & ~inner & faces & (Z > 0.0), ring_mat, 0.1, jit=(hsh(vs, 7) - 0.5) * 0.12)
    if soffit:
        S.put(s, shell & had & (D > -depth) & (D <= 0), ring_mat, 0.08)
