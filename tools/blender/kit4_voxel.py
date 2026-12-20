"""Kit v4 voxelised (owner 2026-12-19: "you need to voxelize the kit first"): the 3D kit pieces' solids sampled onto the
kit v3 voxel lattice (kit3_pieces: 1/66 unit across, 1 sheet px high), so they render through the same voxel path
(kit3_pieces.Field, kit3_render.make_objects) and look like the game's other voxel art while keeping their depth.

    to_field(own_parts, ctx_parts, own_rects)   a kit3_pieces.Field: label 1 = the piece (voxel centres over the
                                                 piece's own plan rects), label 2 = context (unseen, casting shadows)

Each part is anything with .solids (kit4_solid.Solid or roof3d.Prism: a convex outline in (u, v) extruded +-ht along
the frame's third row), .sheets (kit4_solid.Sheet relief grids, marked as a shell) and .glow (window panes: glow
voxels). Colours are the solids' own (linear in, sRGB in the field) with a small per-voxel jitter like kit3's.
A part may also carry .points: [(pts, linear rgb)] surface samples of a mesh (kit4_walls.sign_part), set as voxels.
`clip_z`: optional [(a, b, c)] planes, keeping z <= a x + b y + c, for every part; a part's own `.clip_z` (in the
shifted frame) for that part only (a gable wall cut under its roof).
"""
import math

import numpy as np

import kit3_pieces as P

GV = P.GV


class Bag:
    """Solids (or roof3d prisms) as a part, with optional planes of its own."""

    def __init__(self, solids=(), sheets=(), glow=(), clip_z=None):
        self.solids, self.sheets, self.glow, self.clip_z = list(solids), list(sheets), list(glow), clip_z


class VScene:
    """The minimum kit3_pieces.Field reads of a scene: org, occ, mat, tones, jit, glow."""

    def __init__(self, org, occ, rgb, glow):
        self.org = org
        self.occ = occ
        cols = rgb[occ]
        q = np.clip(np.round(cols * 255), 0, 255).astype(np.int32)
        key = q[:, 0] * 65536 + q[:, 1] * 256 + q[:, 2]
        uk, inv = np.unique(key, return_inverse=True)
        pal = np.stack([(uk >> 16) & 255, (uk >> 8) & 255, uk & 255], 1).astype(np.float32) / 255.0
        self.tones = [np.stack([c, c, c]) for c in pal] or [np.zeros((3, 3))]
        self.mat = np.zeros(occ.shape, np.int32)
        self.mat[occ] = inv.reshape(-1)
        self.jit = np.zeros(occ.shape, np.float32)
        self.glow = glow


def _ccw(poly):
    pts = [(float(a), float(b)) for (a, b) in poly]
    s = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if s > 0 else pts[::-1]


def _solid_boxes(solids):
    out = []
    for s in solids:
        poly = _ccw(s.poly)
        if len(poly) < 3:
            continue
        R = np.asarray(s.R, float)
        o = np.asarray(s.o, float)
        corners = np.array([o + a * R[0] + b * R[1] + t * R[2] for (a, b) in poly for t in (-max(s.ht, 0.5 * GV), max(s.ht, 0.5 * GV))])
        out.append((s, poly, R, o, corners.min(0), corners.max(0)))
    return out


def _sheet_points(sh, n=3):
    P_ = np.asarray(sh.pts, float)
    ny, nx = P_.shape[:2]
    pts, cols = [], []
    for j in range(ny - 1):
        for i in range(nx - 1):
            q = P_[j:j + 2, i:i + 2]
            if not np.isfinite(q).all():
                continue
            c = sh.rgb if sh.cols is None else sh.cols[j, i]
            for a in np.linspace(0, 1, n):
                for b in np.linspace(0, 1, n):
                    pts.append((1 - a) * (1 - b) * q[0, 0] + a * (1 - b) * q[0, 1] + (1 - a) * b * q[1, 0] + a * b * q[1, 1])
                    cols.append(c[:3])
    return np.array(pts).reshape(-1, 3), np.array(cols, float).reshape(-1, 3)


def voxelise(parts, offset=(0.0, 0.0, 0.0), clip_z=None, seed=1.0, crop=None):
    """(org, occ, rgb_linear, glow) on the GV lattice for the union of the parts' solids, sheets and panes."""
    off = np.asarray(offset, float)
    items = []                       # (solid, poly, R, o, lo, hi, glow)
    shells = []
    for p in parts:
        pc = getattr(p, "clip_z", None) or []
        for (s, poly, R, o, lo, hi) in _solid_boxes([s for s in getattr(p, "solids", []) if not getattr(s, "hold", False)]):
            items.append((s, poly, R, o + off, lo + off, hi + off, False, pc))
        for (s, poly, R, o, lo, hi) in _solid_boxes(getattr(p, "glow", [])):
            items.append((s, poly, R, o + off, lo + off, hi + off, True, pc))
        for (pts, cols) in getattr(p, "points", []):     # (a mesh's surface sampled: shop signs)
            pts = np.asarray(pts, float) + off
            cols = np.asarray(cols, float)
            for (a, b, c) in pc:
                k = pts[:, 2] <= a * pts[:, 0] + b * pts[:, 1] + c
                pts, cols = pts[k], cols[k]
            if len(pts):
                shells.append((pts, cols))
        for sh in getattr(p, "sheets", []):
            pts, cols = _sheet_points(sh)
            if len(pts):
                pts = pts + off
                for (a, b, c) in pc:
                    k = pts[:, 2] <= a * pts[:, 0] + b * pts[:, 1] + c
                    pts, cols = pts[k], cols[k]
                if len(pts):
                    shells.append((pts, cols))
    if not items and not shells:
        return None
    if crop is not None:      # (x0, x1, y0, y1) in the shifted frame: only what stands there (a whole house's gable walls
        # behind a piece would make a lattice of billions of voxels)
        x0, x1, y0, y1 = crop
        items = [it for it in items if it[4][0] <= x1 and it[5][0] >= x0 and it[4][1] <= y1 and it[5][1] >= y0]
        shells = [(pt[(pt[:, 0] >= x0) & (pt[:, 0] <= x1) & (pt[:, 1] >= y0) & (pt[:, 1] <= y1)],
                   cl[(pt[:, 0] >= x0) & (pt[:, 0] <= x1) & (pt[:, 1] >= y0) & (pt[:, 1] <= y1)]) for (pt, cl) in shells]
        shells = [sh for sh in shells if len(sh[0])]
        if not items and not shells:
            return None
    lo = np.min([it[4] for it in items] + [s[0].min(0) for s in shells], 0)
    hi = np.max([it[5] for it in items] + [s[0].max(0) for s in shells], 0)
    if crop is not None:
        lo[0], hi[0] = max(lo[0], crop[0]), min(hi[0], crop[1])
        lo[1], hi[1] = max(lo[1], crop[2]), min(hi[1], crop[3])
    i0 = np.floor(lo / GV).astype(int) - 1
    i1 = np.ceil(hi / GV).astype(int) + 1
    n = i1 - i0
    occ = np.zeros(n, bool)
    rgb = np.zeros(tuple(n) + (3,), np.float32)
    glow = np.zeros(n, bool)
    for (s, poly, R, o, slo, shi, g, pc) in items:
        a0 = np.maximum(np.floor(slo / GV).astype(int) - i0, 0)
        a1 = np.minimum(np.ceil(shi / GV).astype(int) - i0 + 1, n)
        if (a1 <= a0).any():
            continue
        ax = [(np.arange(a0[k], a1[k]) + i0[k] + 0.5) * GV for k in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij")
        C = np.stack([X, Y, Z], -1) - o
        u, v, w = C @ R[0], C @ R[1], C @ R[2]
        inside = np.abs(w) <= max(s.ht, 0.5 * GV) + 1e-9      # (a thin pane or board still fills one voxel)
        m = len(poly)
        for k in range(m):
            (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % m]
            inside &= (x1 - x0) * (v - y0) - (y1 - y0) * (u - x0) >= -1e-9
        for (a, b, c) in pc:                     # (the part's own planes: a gable wall under its roof)
            inside &= Z <= a * X + b * Y + c
        if not inside.any():
            continue
        sl = tuple(slice(int(a0[k]), int(a1[k])) for k in range(3))
        occ[sl] |= inside
        rgb[sl][inside] = np.asarray(s.rgb[:3], np.float32)
        if g:
            glow[sl] |= inside
    for (pts, cols) in shells:
        ii = np.floor(pts / GV).astype(int) - i0
        ok = ((ii >= 0) & (ii < n)).all(1)
        ii, cols = ii[ok], cols[ok]
        occ[ii[:, 0], ii[:, 1], ii[:, 2]] = True
        rgb[ii[:, 0], ii[:, 1], ii[:, 2]] = cols
    if clip_z:
        ax = [(np.arange(n[k]) + i0[k] + 0.5) * GV for k in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij")
        for (a, b, c) in clip_z:
            occ &= Z <= a * X + b * Y + c
    carves = [f for p in parts for f in (getattr(p, "carve", None) or [])]
    if carves:       # (a part's carve functions, in the shifted frame: f(X, Y, Z) -> mask of voxels cut away: arches)
        ax = [(np.arange(n[k]) + i0[k] + 0.5) * GV for k in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij")
        for f in carves:
            m = f(X - off[0], Y - off[1], Z - off[2])
            occ &= ~m
            glow &= ~m
    # a per-voxel tone jitter (kit3 voxels have one), in blocks of two voxels so it reads as texture, not noise
    idx = np.indices(n)
    h = P.hsh((idx[0] + i0[0]) // 2, (idx[1] + i0[1]) // 2, (idx[2] + i0[2]) // 2, seed).astype(np.float32)
    rgb *= (1.0 + (h - 0.5) * 0.10)[..., None]
    org = i0 * GV
    return org, occ, rgb, glow


def _split(vox, rects):
    """(inside the rects, outside) voxel masks by voxel centre in plan."""
    org, occ, rgb, glow = vox
    n = occ.shape
    X = org[0] + (np.arange(n[0]) + 0.5) * GV
    Y = org[1] + (np.arange(n[1]) + 0.5) * GV
    XX, YY = np.meshgrid(X, Y, indexing="ij")
    m = np.zeros(XX.shape, bool)
    for (x0, x1, y0, y1) in rects:
        m |= (XX >= x0) & (XX < x1) & (YY >= y0) & (YY < y1)
    return m[:, :, None]


def to_field(own_parts, ctx_parts, own_rects, offset=(0.0, 0.0, 0.0), clip_z=None, seed=1.0, crop=None):
    """A kit3_pieces.Field of the piece (label 1) and its context (label 2). own_rects and crop are in the shifted frame."""
    vox = voxelise(list(own_parts) + list(ctx_parts), offset, clip_z, seed, crop)
    if vox is None:
        return None
    org, occ, rgb, glow = vox
    own_m = _split(vox, own_rects)
    # only what the piece itself is made of shows: the context's solids inside the own rects stay context
    vo = voxelise(list(own_parts), offset, clip_z, seed, crop)
    if vo is None:
        return None
    oorg, oocc, orgb, oglow = vo
    # place the piece's voxels on the joint grid
    d = np.round((oorg - org) / GV).astype(int)
    mine = np.zeros(occ.shape, bool)
    sl = tuple(slice(d[k], d[k] + oocc.shape[k]) for k in range(3))
    mine[sl] = oocc
    rgb_m = rgb.copy()
    rgb_m[sl][oocc] = orgb[oocc]
    own = mine & own_m
    ctx = occ & ~own
    parts = []
    if ctx.any():
        parts.append((2, VScene(org, ctx, srgb(rgb), glow & ctx), 0.0, 0.0, 0.0))
    if own.any():
        g = np.zeros(occ.shape, bool)
        g[sl] = oglow
        parts.append((1, VScene(org, own, srgb(rgb_m), g & own), 0.0, 0.0, 0.0))
    if not parts:
        return None
    return P.Field(parts, [])


def srgb(rgb_lin):
    return np.power(np.clip(rgb_lin, 0, 1), 1 / 2.2)


def cut_object(F, name="vox_cut"):
    """The faces where the piece (label 1) meets its context (label 2), held out (transparent): without them the
    camera saw through the invisible context into the piece's own back faces, a dark band at every cut end."""
    import bpy
    own = F.lab == 1
    ctx = F.lab == 2
    quads = []
    vs = F.vs
    for (ax, sg) in P.DIRS:
        nb = np.zeros_like(ctx)
        src = [slice(None)] * 3
        dst = [slice(None)] * 3
        if sg > 0:
            dst[ax], src[ax] = slice(0, -1), slice(1, None)
        else:
            dst[ax], src[ax] = slice(1, None), slice(0, -1)
        nb[tuple(dst)] = ctx[tuple(src)]
        idx = np.argwhere(own & nb)
        if not len(idx):
            continue
        c = (F.o + (idx + 0.5) * vs).astype(np.float32)
        o = [0, 1, 2]
        o.remove(ax)
        a, b = o
        q = np.repeat(c[:, None, :], 4, axis=1)
        q[:, :, ax] += sg * vs[ax] / 2
        for k, (da, db) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            q[:, k, a] += da * vs[a] / 2
            q[:, k, b] += db * vs[b] / 2
        quads.append(q)
    if not quads:
        return None
    q = np.concatenate(quads)
    n = len(q)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(4 * n)
    mesh.vertices.foreach_set("co", q.reshape(-1))
    mesh.loops.add(4 * n)
    mesh.loops.foreach_set("vertex_index", np.arange(4 * n, dtype=np.int32))
    mesh.polygons.add(n)
    mesh.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * 4)
    mesh.update()
    m = bpy.data.materials.get("k4_holdout")
    if m is None:
        m = bpy.data.materials.new("k4_holdout")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        h = nt.nodes.new("ShaderNodeHoldout")
        nt.links.new(h.outputs["Holdout"], out.inputs["Surface"])
    mesh.materials.append(m)
    ob = bpy.data.objects.new(name, mesh)
    ob.pass_index = 1
    ob["glow"] = False
    bpy.context.scene.collection.objects.link(ob)
    return ob


def hold_object(parts, own_rects, offset):
    """The held-out solids of the parts (a hatch's shaft: transparent, still hiding what is behind it), smooth (it
    draws nothing), clipped to the piece's rects (in the parts' own frame) and moved by offset; None if there are none."""
    import bmesh
    import kit4_solid as KS
    hs = [s for p in parts for s in getattr(p, "solids", []) if getattr(s, "hold", False)]
    if not hs:
        return None
    bm = KS.to_bmesh(hs, [])
    c = KS.clip(bm, own_rects)
    bm.free()
    bmesh.ops.translate(c, verts=list(c.verts), vec=tuple(offset))
    ob = KS.to_object(c, "k4v_hold", 1, True)
    c.free()
    return ob
