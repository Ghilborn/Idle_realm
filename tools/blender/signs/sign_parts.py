"""Shop signs (docs/art/shop_signs.md): geometry helpers. Every part is a smooth 3D mesh (curves with round bevels,
lathed solids, tubes along paths) carrying the kit v4 face attributes (Col, Fo, Fu, Fv, Em), so the one kit v4 shader
(`kit4_mat`) gives it wood grain, metal sheen, glass gloss or flat paint, as it does for walls and roofs.

Units are world units (1 = one map cell, the kit's walls are 2.45 high to the ground storey top).
A sign is built in its own frame: the wall face is the plane y = 0 with the street on -y, the bracket runs out along
-y, the board hangs in the plane x = 0 and shows its +x face to the game camera (which looks from +x, -y, +z).

    B = Build()                      one sign's mesh
    B.add(bm, mat)                   append a bmesh (world coords) with one material
    mat(hex, kind, grain, seed)      a material: colour, kit4 kind, grain direction (wood, straw), random seed
    shape(outlines, F, depth, bev)   a 2D outline (with holes) extruded along F's normal, round bevel
    tube(pts, r)                     a round (or square) bar along a path; radii per point allowed
    lathe(profile, c, axis)          a solid of revolution from (r, h) pairs
    sphere(c, r), torus(c, R, r, F)  balls, rings and chain links
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(HERE))
import kit4_mat as KM  # noqa: E402
import kit4_solid as KS  # noqa: E402

LAYERS = KS.LAYERS
K = dict(plain=KM.K_PLAIN, wood=KM.K_WOOD, stone=KM.K_STONE, plaster=KM.K_PLASTER, metal=KM.K_METAL,
         glass=KM.K_GLASS, marble=KM.K_MARBLE, straw=KM.K_STRAW, cloth=KM.K_CLOTH)


def lin(hx, tone=0.0):
    return KS.srgb_lin(hx, tone)


def mat(hx, kind="plain", grain=(0, 1, 0), seed=0.0, em=None):
    return dict(rgb=lin(hx), kind=K[kind] if isinstance(kind, str) else kind, grain=np.asarray(grain, float),
                seed=seed, em=em)


# a few shared materials ------------------------------------------------------------------------------------------
IRON = mat("#26231f", "metal", seed=1.0)
IRON_RUST = mat("#3a2a20", "metal", seed=2.0)
GOLD = mat("#c9962e", "metal", seed=3.0)
BRASS = mat("#a7823d", "metal", seed=4.0)
SILVER = mat("#b9bcc0", "metal", seed=5.0)
COPPER = mat("#9a5a35", "metal", seed=6.0)


# ------------------------------------------------------------------------------------------------------------------
# frames: an origin and three axes (U across, V up, N out of the face)
# ------------------------------------------------------------------------------------------------------------------
class F:
    def __init__(self, o, U, V):
        self.o = np.asarray(o, float)
        self.U = KS.unit(U)
        self.V = KS.unit(V)
        self.N = KS.unit(np.cross(self.U, self.V))

    def p(self, u, v, w=0.0):
        return self.o + u * self.U + v * self.V + w * self.N

    def moved(self, u=0.0, v=0.0, w=0.0):
        return F(self.p(u, v, w), self.U, self.V)

    def rot(self, ang):
        """Turned by ang (radians) about N."""
        c, s = math.cos(ang), math.sin(ang)
        return F(self.o, c * self.U + s * self.V, -s * self.U + c * self.V)

    def flip(self):
        """The same plane seen from the other side (U mirrored, N reversed)."""
        return F(self.o, -self.U, self.V)

    def m4(self):
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = self.U, self.V, self.N, self.o
        return M


def board_faces(c, w0=0.0):
    """The two faces of a board hanging in the plane x = c[0] (its centre c): +x face (U toward the wall, +y) and the
    -x face (mirrored), each offset by w0 off the centre plane."""
    c = np.asarray(c, float)
    return [F(c + (w0, 0, 0), (0, 1, 0), (0, 0, 1)), F(c - (w0, 0, 0), (0, -1, 0), (0, 0, 1))]


# ------------------------------------------------------------------------------------------------------------------
# 2D outlines
# ------------------------------------------------------------------------------------------------------------------
def ccw(poly):
    poly = [tuple(p) for p in poly]
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
            for i in range(len(poly)))
    return poly if a > 0 else poly[::-1]


def cr(pts, n=8, closed=True):
    """Catmull-Rom through control points: a smooth dense polyline."""
    P = [np.asarray(p, float) for p in pts]
    m = len(P)
    out = []
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0 = P[(i - 1) % m] if closed or i > 0 else P[0]
        p1, p2 = P[i], P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed or i + 2 < m else P[-1]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append(tuple(q))
    if not closed:
        out.append(tuple(P[-1]))
    return out


def ellipse(rx, ry, n=48, c=(0, 0), a0=0.0):
    return [(c[0] + rx * math.cos(a0 + 2 * math.pi * i / n), c[1] + ry * math.sin(a0 + 2 * math.pi * i / n))
            for i in range(n)]


def rrect(w, h, r, n=6, c=(0, 0)):
    out = []
    for (cx, cy, a0) in ((w / 2 - r, -h / 2 + r, -90), (w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                         (-w / 2 + r, -h / 2 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            out.append((c[0] + cx + r * math.cos(a), c[1] + cy + r * math.sin(a)))
    return out


def offset(poly, d):
    """Offset a closed outline by d (d > 0 outward), round joins. Uses shapely when it is installed (clean corners on
    any shape), else a mitred offset that is right for convex and gently curved outlines."""
    try:
        from shapely.geometry import Polygon
        g = Polygon(ccw(poly)).buffer(d, quad_segs=6, join_style="round")
        if g.geom_type == "MultiPolygon":
            g = max(g.geoms, key=lambda q: q.area)
        return ccw(list(g.exterior.coords)[:-1])
    except ImportError:
        pass
    P = np.array(ccw(poly), float)
    m = len(P)
    out = []
    for i in range(m):
        a, b, c = P[i - 1], P[i], P[(i + 1) % m]
        e0 = KS.unit(b - a)
        e1 = KS.unit(c - b)
        n0 = np.array([e0[1], -e0[0]])
        n1 = np.array([e1[1], -e1[0]])
        nn = n0 + n1
        ln = np.linalg.norm(nn)
        if ln < 1e-6:
            nn = n0
        else:
            nn = nn / ln
        k = 1.0 / max(np.dot(nn, n0), 0.35)
        out.append(tuple(b + nn * d * k))
    return out


def xf(poly, s=1.0, c=(0, 0), ang=0.0, sx=None, sy=None):
    sx = s if sx is None else sx
    sy = s if sy is None else sy
    ca, sa = math.cos(ang), math.sin(ang)
    return [(c[0] + ca * x * sx - sa * y * sy, c[1] + sa * x * sx + ca * y * sy) for (x, y) in poly]


def mirror_x(half):
    """A symmetric outline from its right half (points from the bottom centre round to the top centre, x >= 0)."""
    return list(half) + [(-x, y) for (x, y) in reversed(half[1:-1])]


# ------------------------------------------------------------------------------------------------------------------
# meshes
# ------------------------------------------------------------------------------------------------------------------
def _ob_to_bm(ob, M=None):
    dg = bpy.context.evaluated_depsgraph_get()
    eo = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(eo)
    bm = bmesh.new()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    data = ob.data
    bpy.data.objects.remove(ob)
    if isinstance(data, bpy.types.Curve):
        bpy.data.curves.remove(data)
    if M is not None:
        bmesh.ops.transform(bm, matrix=__import__("mathutils").Matrix(M.tolist()), verts=bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    return bm


def shape(outlines, fr, depth, bev=0.004, res=3, smooth=False):
    """Extrude 2D outlines (first = outer, others inside = holes) to depth along fr.N, the back at fr.o, round bevel."""
    cu = bpy.data.curves.new("_s", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    bev = min(bev, depth * 0.45)
    cu.extrude = max(depth / 2 - bev, 0.0002)
    cu.bevel_depth = bev
    cu.bevel_resolution = res
    for poly in outlines:
        sp = cu.splines.new("POLY")
        sp.points.add(len(poly) - 1)
        for i, (x, y) in enumerate(poly):
            sp.points[i].co = (x, y, 0.0, 1.0)
        sp.use_cyclic_u = True
        sp.use_smooth = smooth
    ob = bpy.data.objects.new("_s", cu)
    bpy.context.scene.collection.objects.link(ob)
    M = fr.moved(w=depth / 2).m4()
    return _ob_to_bm(ob, M)


def tube(pts, r, radii=None, square=False, caps=True, res=4, smooth_path=0, closed=False, tilt=None):
    """A bar along a 3D path (round, or square with res=0), radius per point optional."""
    if smooth_path:
        pts = cr3(pts, smooth_path, closed)
    cu = bpy.data.curves.new("_t", "CURVE")
    cu.dimensions = "3D"
    cu.fill_mode = "FULL"
    cu.bevel_depth = r
    cu.bevel_resolution = 0 if square else res
    cu.use_fill_caps = caps
    cu.twist_mode = "MINIMUM"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        if radii is not None:
            sp.points[i].radius = radii[i] / r if not callable(radii) else radii(i / max(len(pts) - 1, 1)) / r
        if square:
            sp.points[i].tilt = math.pi / 4 if tilt is None else tilt
    sp.use_cyclic_u = closed
    sp.use_smooth = True
    ob = bpy.data.objects.new("_t", cu)
    bpy.context.scene.collection.objects.link(ob)
    return _ob_to_bm(ob)


def cr3(pts, n=6, closed=False):
    P = [np.asarray(p, float) for p in pts]
    m = len(P)
    out = []
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0 = P[(i - 1) % m] if (closed or i > 0) else 2 * P[0] - P[1]
        p1, p2 = P[i], P[(i + 1) % m]
        p3 = P[(i + 2) % m] if (closed or i + 2 < m) else 2 * P[-1] - P[-2]
        for k in range(n):
            t = k / n
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                       + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
            out.append(tuple(q))
    if not closed:
        out.append(tuple(P[-1]))
    return out


def spiral(fr, r0, r1, turns, n=40, a0=0.0, sense=1):
    """A flat spiral in frame fr (from radius r0 outward to r1), as 3D points."""
    pts = []
    for i in range(n + 1):
        t = i / n
        a = a0 + sense * 2 * math.pi * turns * t
        r = r0 + (r1 - r0) * t
        pts.append(tuple(fr.p(r * math.cos(a), r * math.sin(a))))
    return pts


def lathe(profile, c, axis=(0, 0, 1), n=32, cap0=True, cap1=True, ref=(1, 0, 0), smooth=True):
    """Revolve (r, h) pairs about the axis through c."""
    c = np.asarray(c, float)
    ax = KS.unit(axis)
    a = np.cross(ax, ref)
    if np.linalg.norm(a) < 1e-6:
        a = np.cross(ax, (0, 1, 0))
    a = KS.unit(a)
    b = np.cross(ax, a)
    bm = bmesh.new()
    rings = []
    for (r, h) in profile:
        ring = []
        for k in range(n):
            t = 2 * math.pi * k / n
            ring.append(bm.verts.new(tuple(c + h * ax + r * (math.cos(t) * a + math.sin(t) * b))))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for k in range(n):
            f = bm.faces.new((rings[j][k], rings[j][(k + 1) % n], rings[j + 1][(k + 1) % n], rings[j + 1][k]))
            f.smooth = smooth
    if cap0 and profile[0][0] > 1e-5:
        bm.faces.new(rings[0][::-1])
    if cap1 and profile[-1][0] > 1e-5:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def sphere(c, r, n=16, sz=1.0):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n * 2, v_segments=n, radius=r)
    for v in bm.verts:
        v.co.z *= sz
        v.co += __import__("mathutils").Vector(c)
    for f in bm.faces:
        f.smooth = True
    return bm


def torus(fr, R, r, n=24, m=8, sx=1.0, sy=1.0):
    """A ring in frame fr's plane (radius R, bar r), stretched by sx, sy (chain links)."""
    bm = bmesh.new()
    rings = []
    for i in range(n):
        t = 2 * math.pi * i / n
        cdir = np.array([math.cos(t) * sx, math.sin(t) * sy])
        ctr = fr.p(R * cdir[0], R * cdir[1])
        out = KS.unit(fr.U * math.cos(t) * sy + fr.V * math.sin(t) * sx)
        ring = []
        for k in range(m):
            s = 2 * math.pi * k / m
            ring.append(bm.verts.new(tuple(ctr + r * (math.cos(s) * out + math.sin(s) * fr.N))))
        rings.append(ring)
    for i in range(n):
        for k in range(m):
            f = bm.faces.new((rings[i][k], rings[(i + 1) % n][k], rings[(i + 1) % n][(k + 1) % m], rings[i][(k + 1) % m]))
            f.smooth = True
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def solids(sl):
    """kit4_solid slabs and rods (already carrying their attributes) as a bmesh."""
    return KS.to_bmesh(sl)


# ------------------------------------------------------------------------------------------------------------------
# one sign = one mesh with kit4 attributes
# ------------------------------------------------------------------------------------------------------------------
class Build:
    def __init__(self):
        self.bm = bmesh.new()
        self.L = {k: self.bm.faces.layers.float_color.new(k) for k in LAYERS}
        self.tmp = bpy.data.meshes.new("_build_tmp")

    def add(self, bm, m=None):
        n0 = len(self.bm.faces)
        bm.to_mesh(self.tmp)
        self.bm.from_mesh(self.tmp)
        bm.free()
        if m is None:
            return
        self.bm.faces.ensure_lookup_table()
        fs = self.bm.faces[n0:]
        if not fs:
            return
        cs = np.array([f.calc_center_median() for f in fs])
        o = cs.mean(0)
        g = KS.unit(m["grain"])
        nrm = np.array([0.0, 0.0, 1.0]) if abs(g[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        v = KS.unit(np.cross(nrm, g))
        em = m["em"] if m["em"] is not None else (0, 0, 0)
        vals = {"Col": (*m["rgb"][:3], 1.0), "Fo": (*o, m["seed"]), "Fu": (*g, float(m["kind"])), "Fv": (*v, 0.0),
                "Em": (*em, 1.0)}
        for f in fs:
            for k in LAYERS:
                f[self.L[k]] = vals[k]

    def object(self, name, emission=0.0):
        bpy.data.meshes.remove(self.tmp)
        self.bm.normal_update()
        ob = KS.to_object(self.bm, name, emission=emission)
        self.bm.free()
        return ob
