"""Kit v4 solids (docs/art/building_kit_v4.md): the bevelled convex slabs, logs and relief sheets every 3D kit piece
is built from, and their meshes with the face attributes kit4_mat reads (colour, frame, material kind).

    Solid(o, R, poly, ht, rgb, kind, seed)   slab: origin, rows R = (u long/grain axis, v, n), convex outline in (u, v),
                                             half thickness along n
    rod(P0, P1, r, rgb, kind, ...)           n-gon prism along P0-P1 (logs, poles, handrails)
    Sheet(points (ny, nx, 3), rgb, kind)     a displaced grid (stucco, plaster): one quad per cell, holes as nan
    to_mesh(solids, sheets, name, bevel)     a mesh object with Col / Fo / Fu / Fv / Em face attributes
    clip(bm, rects)                          the part over plan rectangles (cut faces closed and coloured)
"""
import math

import bmesh
import bpy
import numpy as np

import kit4_mat as KM


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def hsh(*a):
    s = 0.0
    for i, x in enumerate(a):
        s += float(x) * (12.9898, 78.233, 37.719, 4.581, 91.37, 17.11, 3.71)[i % 7]
    return math.modf(abs(math.sin(s) * 43758.5453))[0]


def srgb_lin(h, tone=0.0):
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
    return np.power(np.clip(c * (1.0 + tone), 0, 1), 2.2).astype(np.float32)


class Solid:
    __slots__ = ("o", "R", "poly", "ht", "rgb", "kind", "seed", "em", "bev", "hold")

    def __init__(self, o, R, poly, ht, rgb, kind=0, seed=0.0, em=None, bev=None, hold=False):
        self.o, self.R = np.asarray(o, float), np.asarray(R, float)
        self.poly, self.ht, self.rgb, self.kind, self.seed = poly, ht, rgb, kind, seed
        self.em, self.bev = em, bev
        self.hold = hold          # held out of the picture (transparent), still hiding what is behind it


def box(c, size, rgb, kind=0, seed=0.0, R=None, em=None, bev=None, poly=None):
    """Axis box (or a box in frame R) centred at c, size (su, sv, sn) along the frame rows."""
    R = np.eye(3) if R is None else np.asarray(R, float)
    su, sv, sn = size
    pl = poly if poly is not None else [(-su / 2, -sv / 2), (su / 2, -sv / 2), (su / 2, sv / 2), (-su / 2, sv / 2)]
    return Solid(c, R, pl, sn / 2, rgb, kind, seed, em, bev)


def frame_of(u, v):
    u, v = unit(u), unit(v)
    n = unit(np.cross(u, v))
    v = unit(np.cross(n, u))
    return np.stack([u, v, n])


def ngon(r, n, half=False, rx=None):
    rx = r if rx is None else rx
    if half:
        return [(rx * math.cos(math.pi * i / n), r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return [(rx * math.cos(2 * math.pi * (i + 0.5) / n), r * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]


def rod(P0, P1, r, rgb, kind=1, seed=0.0, n=12, up=(0, 0, 1.0), half=False, rx=None):
    """A prism along P0-P1: its outline (an n-gon of radius r) lies in the plane across the axis. For wood the grain
    axis (u of the shader frame) is the rod's axis: the solid's frame rows are (a, b, axis) with the outline in (a, b),
    so the shader is told the axis through the 'grain' override below."""
    P0, P1 = np.asarray(P0, float), np.asarray(P1, float)
    ax = unit(P1 - P0)
    upv = unit(up)
    a = np.cross(upv, ax)
    if np.linalg.norm(a) < 1e-6:
        a = np.cross((1.0, 0, 0), ax)
    a = unit(a)
    b = unit(np.cross(ax, a))
    R = np.stack([a, b, ax])
    return Solid((P0 + P1) / 2.0, R, ngon(r, n, half, rx), np.linalg.norm(P1 - P0) / 2.0, rgb, kind, seed)


class Sheet:
    """A relief surface on a grid: pts (ny, nx, 3) world points (nan = hole), one colour, a kind and a frame."""

    def __init__(self, pts, rgb, kind=3, seed=0.0, u=(1, 0, 0), v=(0, 0, 1), cols=None):
        self.pts, self.rgb, self.kind, self.seed = pts, rgb, kind, seed
        self.u, self.v = np.asarray(u, float), np.asarray(v, float)
        self.cols = cols


def _poly_ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return list(poly) if a > 0 else list(poly)[::-1]


LAYERS = ("Col", "Fo", "Fu", "Fv", "Em")


def to_bmesh(solids=(), sheets=(), bevel=0.004, offset=(0, 0, 0)):
    bm = bmesh.new()
    L = {k: bm.faces.layers.float_color.new(k) for k in LAYERS}
    off = np.asarray(offset, float)
    groups = {}
    for s in solids:
        groups.setdefault(s.bev if s.bev is not None else bevel, []).append(s)
    for bv, group in sorted(groups.items(), key=lambda kv: -kv[0]):
        new_edges = []
        for s in group:
            poly = _poly_ccw(s.poly)
            if len(poly) < 3:
                continue
            R = s.R
            o = s.o + off
            lo = [bm.verts.new(tuple(o + a * R[0] + b * R[1] - s.ht * R[2])) for (a, b) in poly]
            hi = [bm.verts.new(tuple(o + a * R[0] + b * R[1] + s.ht * R[2])) for (a, b) in poly]
            m = len(poly)
            fs = [bm.faces.new(lo[::-1]), bm.faces.new(hi)]
            for q in range(m):
                fs.append(bm.faces.new((lo[q], lo[(q + 1) % m], hi[(q + 1) % m], hi[q])))
            # shader frame: u = the grain / long axis. Rods (outline across the axis) have their axis in R[2].
            long_n = s.ht * 2 > max(np.ptp([p[0] for p in poly]), np.ptp([p[1] for p in poly]))
            gu, gv = (R[2], R[0]) if long_n else (R[0], R[1])
            vals = {"Col": (*s.rgb[:3], 1.0), "Fo": (*o, s.seed), "Fu": (*gu, float(s.kind)), "Fv": (*gv, 1.0 if s.hold else 0.0),
                    "Em": (*(s.em if s.em is not None else (0, 0, 0)), 1.0)}
            for f in fs:
                for k in LAYERS:
                    f[L[k]] = vals[k]
            if bv > 0:
                for f in fs:
                    new_edges.extend(f.edges)
        if bv > 0 and new_edges:
            es = list({e for e in new_edges if e.is_valid and e.calc_length() > bv * 2.5})
            bmesh.ops.bevel(bm, geom=es, offset=bv, segments=3 if bv >= 0.02 else 2, profile=0.5, affect="EDGES",
                            clamp_overlap=True)
    for sh in sheets:
        P = sh.pts + off
        ny, nx = P.shape[:2]
        vid = np.full((ny, nx), -1, int)
        vs = []
        for j in range(ny):
            for i in range(nx):
                if np.isfinite(P[j, i]).all():
                    vid[j, i] = len(vs)
                    vs.append(bm.verts.new(tuple(P[j, i])))
        o = np.nanmean(P.reshape(-1, 3), 0)
        for j in range(ny - 1):
            for i in range(nx - 1):
                ids = (vid[j, i], vid[j, i + 1], vid[j + 1, i + 1], vid[j + 1, i])
                if min(ids) < 0:
                    continue
                f = bm.faces.new([vs[k] for k in ids])
                c = sh.rgb if sh.cols is None else sh.cols[j, i]
                f[L["Col"]] = (*c[:3], 1.0)
                f[L["Fo"]] = (*o, sh.seed)
                f[L["Fu"]] = (*sh.u, float(sh.kind))
                f[L["Fv"]] = (*sh.v, 0.0)
                f[L["Em"]] = (0, 0, 0, 1.0)
    bm.normal_update()
    return bm


def clip(bm, rects):
    """A new bmesh: the part of bm over the union of plan rectangles (x0, x1, y0, y1); cut faces closed and given the
    attributes of a neighbouring face (slightly darker)."""
    out = bmesh.new()
    tmp = bpy.data.meshes.new("_clip_tmp")
    for r in rects:
        b = bm.copy()
        for (co, no) in (((r[0], 0, 0), (-1, 0, 0)), ((r[1], 0, 0), (1, 0, 0)), ((0, r[2], 0), (0, -1, 0)),
                         ((0, r[3], 0), (0, 1, 0))):
            geom = list(b.verts) + list(b.edges) + list(b.faces)
            res = bmesh.ops.bisect_plane(b, geom=geom, dist=1e-7, plane_co=co, plane_no=no, clear_outer=True)
            cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                r2 = bmesh.ops.holes_fill(b, edges=[e for e in cut if e.is_valid and e.is_boundary], sides=0)
                lay = {k: b.faces.layers.float_color.get(k) for k in LAYERS}
                for f in r2.get("faces", []):
                    nb = [g for e in f.edges for g in e.link_faces if g is not f]
                    if nb:
                        for k, l in lay.items():
                            if l is not None:
                                c = nb[0][l]
                                f[l] = (c[0] * 0.85, c[1] * 0.85, c[2] * 0.85, c[3]) if k == "Col" else tuple(c)
                    # a cut face: the material leaves it out of the picture (Fv alpha 1 = holdout), so where it would
                    # show, the neighbouring piece that has the real surface there shows instead (it rendered black:
                    # the rest of the model, unseen, stands against it and lets no light in)
                    lv = lay.get("Fv")
                    if lv is not None:
                        c = f[lv]
                        f[lv] = (c[0], c[1], c[2], 1.0)
        b.to_mesh(tmp)
        out.from_mesh(tmp)
        b.free()
    bpy.data.meshes.remove(tmp)
    return out


def to_object(bm, name, label=1, visible=True, glow=False, emission=0.0):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    if len(me.polygons) == 0:
        bpy.data.meshes.remove(me)
        return None
    me.materials.append(KM.get("kit4", emission))
    ob = bpy.data.objects.new(name, me)
    ob.pass_index = label
    ob["glow"] = glow
    ob.visible_camera = visible
    bpy.context.scene.collection.objects.link(ob)
    return ob
