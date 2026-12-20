"""Roof 3D proof (kit v4 trial, owner request 2026-12-19): a slate gable roof modelled as real 3D pieces (every
slate a bevelled slab with thickness, tilt, stagger, chipped corners; a lead ridge roll; timber barge boards and
fascia), rendered three ways on the kit v3 camera and lights, so the depth can be judged before any piece is cut:

    current   today's roof: the kit v3 height field painted with courses (kit3_style.paint_roofs)
    smooth    the 3D model itself (meshes, bevelled edges)
    vox       the same 3D model voxelised on the kit lattice (KIT3_GV_DIV sets the density: 3 = kit v3, 6 = finer)

    python tools/blender/roof3d_proof.py -- <out_dir> --mode=current|smooth|vox [--cover=slate|shake] [--samples=32] [--seed=4]

Gable over a 3 x 2 cell house (ridge along x), common district dimensions; the walls and attic are plain plaster
proxies so only the roof differs. Writes <out_dir>/roof_<mode>[_gvN].png (scale 2.0 sheet pixels, ground shown).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import bpy  # noqa: E402
import kit3_roofset as RS  # noqa: E402
import kit3_pieces as P  # noqa: E402
import kit3_style as ST  # noqa: E402
import kit3_render as KR  # noqa: E402

GV = P.GV
D = "common"
ZE = RS.ZE                     # eave tip height
A0, A1, C0, C1 = 0.0, 3.0, 0.0, 2.0
E, OV, T = RS.E, RS.OV, RS.T   # eave overhang, verge overhang, roof thickness
RC = (C0 + C1) / 2.0
HW = (C1 - C0) / 2.0 + E
SL = 1.0
K = math.sqrt(1 + SL * SL)
XV0, XV1 = A0 - OV, A1 + OV    # verge to verge
WALL_TOP = ZE - 0.02


def hexlin(h):
    c = ST.hexrgb(h)
    return np.power(c, 2.2)


# ---------------------------------------------------------------------------------------------------------------
# The 3D model: convex prisms (origin, frame rows u/v/n, 2D outline in (u, v), half thickness, material, tone)
# ---------------------------------------------------------------------------------------------------------------
class Prism:
    __slots__ = ("o", "R", "poly", "ht", "mat", "tone", "bevel")

    def __init__(self, o, R, poly, ht, mat, tone, bevel=0.004):
        self.o, self.R, self.poly, self.ht = np.asarray(o, float), np.asarray(R, float), np.asarray(poly, float), ht
        self.mat, self.tone, self.bevel = mat, tone, bevel

    def corners(self):
        out = []
        for (u, v) in self.poly:
            for n in (-self.ht, self.ht):
                out.append(self.o + u * self.R[0] + v * self.R[1] + n * self.R[2])
        return np.array(out)


def rnd(*a):
    return float(ST.hsh(*a))


def slope_frame(side, yaw=0.0, tilt=0.0):
    """Rows: u along the ridge, v down the slope, n out of the roof. side -1: the near (-y) plane, +1 the far one."""
    v = np.array([0.0, side * 1.0, -SL]) / K          # down the slope, away from the ridge
    n = np.array([0.0, side * SL, 1.0]) / K
    u = np.array([1.0, 0.0, 0.0])
    if tilt:                                           # butt lifted: turn v toward n about u
        c, s = math.cos(tilt), math.sin(tilt)
        v, n = v * c + n * s, n * c - v * s
    if yaw:
        c, s = math.cos(yaw), math.sin(yaw)
        u, v = u * c + v * s, v * c - u * s
    return np.stack([u, v, n])


def surf(side, s, x):
    """Point on the deck surface s (slope distance from the ridge line) down the plane of `side`, at x."""
    a = s / K
    return np.array([x, RC + side * a, ZE + (HW - a) * SL])


COVERS = {
    # exposure per course (slope units), slate length / exposure, width range, thickness, joint gap, tone spread
    "slate": dict(e=K / 9.0, lk=2.3, w=(0.12, 0.10), th=0.028, gap=(0.007, 0.006), var=1.5, strips=0),
    "shake": dict(e=K / 8.0, lk=2.4, w=(0.08, 0.12), th=0.034, gap=(0.006, 0.010), var=1.3, strips=3),
}


def model(seed=4, cover="slate"):
    cv = COVERS[cover]
    slate = ST.M(D, "slate") if cover == "slate" else ST.M("slum", "shingle")
    fresh = ST.M("slum", "shingle_fresh")
    lead, tim = ST.M(D, "lead"), ST.M(D, "timber")
    deckm = ST.M(D, "deck")
    st = ST.STYLE[D]
    var = float(st.get("var", 0.22)) * cv["var"]
    out = []
    smax = HW * K
    e = cv["e"]
    L = cv["lk"] * e
    th = cv["th"]
    for side in (-1, 1):
        k = 0
        sb = smax + 0.03                # butt of the eave course just past the fascia
        while sb - L > -0.03:
            row = k
            x = XV0 - rnd(row, seed, side) * cv["w"][0] * 0.5
            j = 0
            while x < XV1:
                w = cv["w"][0] + rnd(row, j, seed, side + 5) * cv["w"][1]
                x0, x1 = max(x, XV0), min(x + w, XV1)
                gap = cv["gap"][0] + rnd(j, row, 7, side) * cv["gap"][1]
                if x1 - x0 > 0.03:
                    yaw = (rnd(row, j, 3, side) - 0.5) * math.radians(5.0)
                    lift = rnd(row, j, 11, side) * th * 0.35
                    drop = (rnd(row, j, 31, side) - 0.5) * e * 0.18     # uneven butt line
                    tilt = math.atan2(th * 1.15, L)
                    R = slope_frame(side, yaw, tilt)
                    cx = (x0 + x1) / 2.0
                    hw_ = (x1 - x0 - gap) / 2.0
                    vb = L / 2.0                     # butt edge at v = +L/2 (down slope)
                    r = rnd(row, j, 13, side)
                    c = 0.02 + rnd(j, row, 17, side) * 0.035
                    tone = (rnd(row, j, seed, 21) - 0.5) * var
                    tone += 0.16 if rnd(j, row, 23) > 0.95 else 0.0
                    tone -= 0.14 if rnd(j, row, 29) < 0.06 else 0.0
                    tone += 0.05 * (k < 2)            # weathered lighter eave courses
                    mat = slate
                    if cover == "shake" and rnd(j, row, 37, side) > 0.9:
                        mat = fresh
                    centre_s = sb - L / 2.0 + drop
                    base = surf(side, centre_s, cx)
                    nn = slope_frame(side)[2]
                    o = base + nn * (th * 1.0 + lift)
                    if cover == "slate":
                        poly = [(-hw_, -vb), (hw_, -vb), (hw_, vb), (-hw_, vb)]
                        if r < 0.22:                      # chipped butt corner
                            poly = [(-hw_, -vb), (hw_, -vb), (hw_, vb - c), (hw_ - c, vb), (-hw_, vb)]
                        elif r < 0.40:
                            poly = [(-hw_, -vb), (hw_, -vb), (hw_, vb), (-hw_ + c, vb), (-hw_, vb - c)]
                        elif r < 0.50:                    # both corners worn
                            cc = c * 0.6
                            poly = [(-hw_, -vb), (hw_, -vb), (hw_, vb - cc), (hw_ - cc, vb), (-hw_ + cc, vb), (-hw_, vb - cc)]
                        out.append(Prism(o, R, poly, th / 2.0, mat, tone, bevel=0.004))
                    else:
                        # a split cedar shake: strips of uneven thickness and length (grain ridges, ragged butt)
                        ns = cv["strips"] + int(rnd(j, row, 43) * 2)
                        sw_ = 2 * hw_ / ns
                        for q in range(ns):
                            ua = -hw_ + q * sw_
                            ub = ua + sw_ - (0.0 if q < ns - 1 else 0.0)
                            vbq = vb - rnd(j, row, q, 47) * 0.025
                            tq = th * (0.75 + 0.35 * rnd(j, row, q, 53))
                            oq = o + nn * (tq - th) * 0.5
                            out.append(Prism(oq, R, [(ua, -vb), (ub, -vb), (ub, vbq), (ua, vbq)], tq / 2.0, mat,
                                             tone + (rnd(j, row, q, 59) - 0.5) * 0.08, bevel=0.003))
                x += w
                j += 1
            sb -= e
            k += 1
        # deck under the slates (the eave soffit and verge undersides show it)
        R0 = slope_frame(side)
        mid_s = smax / 2.0
        o = surf(side, mid_s, (XV0 + XV1) / 2.0) - R0[2] * (T / 2.0 - 0.004)
        hl = (XV1 - XV0) / 2.0
        out.append(Prism(o, R0, [(-hl, -mid_s), (hl, -mid_s), (hl, mid_s), (-hl, mid_s)], T / 2.0 - 0.006, deckm, -0.05, 0.002))
        # fascia board along the eave
        fo = surf(side, smax, (XV0 + XV1) / 2.0) + np.array([0, side * 0.012, -0.07])
        Rf = np.stack([np.array([1.0, 0, 0]), np.array([0, 0, -1.0]), np.array([0, side * 1.0, 0])])
        out.append(Prism(fo, Rf, [(-hl, -0.06), (hl, -0.06), (hl, 0.06), (-hl, 0.06)], 0.016, tim, 0.0, 0.004))
    # lead ridge roll: a ring of thin facets round the ridge line (top half), joints every half cell
    rz = ZE + HW * SL + 0.012
    r = 0.036
    nseg = 10
    xs = np.arange(XV0 - 0.02, XV1 + 0.02, 0.5)
    for i0 in range(len(xs)):
        xa, xb = xs[i0], min(xs[i0] + 0.5, XV1 + 0.02)
        hl = (xb - xa) / 2.0 - 0.003
        for sgi in range(nseg):
            a0 = math.pi * sgi / nseg
            a1 = math.pi * (sgi + 1) / nseg
            am = (a0 + a1) / 2.0
            nrm = np.array([0.0, math.cos(am), math.sin(am)])
            tang = np.array([0.0, -math.sin(am), math.cos(am)])
            o = np.array([(xa + xb) / 2.0, RC, rz]) + nrm * (r - 0.008)
            half = r * math.sin((a1 - a0) / 2.0) + 0.004
            Rr = np.stack([np.array([1.0, 0, 0]), tang, nrm])
            out.append(Prism(o, Rr, [(-hl, -half), (hl, -half), (hl, half), (-hl, half)], 0.008, lead,
                             (rnd(i0, 41) - 0.5) * 0.08, 0.003))
    # barge boards on both verges, following the two slopes
    for xe, sgx in ((XV0, -1), (XV1, 1)):
        for side in (-1, 1):
            R0 = slope_frame(side)
            mid_s = smax / 2.0
            o = surf(side, mid_s, xe) - R0[2] * 0.05 + np.array([sgx * 0.012, 0, 0])
            Rb = np.stack([R0[1], -R0[2], np.array([1.0, 0, 0])])
            out.append(Prism(o, Rb, [(-mid_s, -0.065), (mid_s, -0.065), (mid_s, 0.065), (-mid_s, 0.065)], 0.02, tim,
                             -0.02, 0.004))
    return out


def attic_and_walls():
    """Plaster walls 3 x 2 under the eave and the gable triangle walls: the same proxy for every mode."""
    plas = ST.M(D, "plaster")
    S = ST.Vox(A0, A1, C0, C1, ZE + HW * SL + 0.05, z0=0.0)
    nx, ny, nz = S.n
    X = (S.org[0] + (np.arange(nx) + 0.5) * GV)[:, None, None]
    Y = (S.org[1] + (np.arange(ny) + 0.5) * GV)[None, :, None]
    Z = (S.org[2] + (np.arange(nz) + 0.5) * GV)[None, None, :]
    roof = ZE + (HW - np.abs(Y - RC)) * SL - T
    S.occ[...] = (Z < np.maximum(WALL_TOP, roof)) & (X >= A0) & (X <= A1) & (Y >= C0) & (Y <= C1)
    S.mat[S.occ] = plas
    S.jit[...] = np.where(S.occ, ((ST.hsh(np.floor(X / 0.05), np.floor(Z / 0.05) + 0 * Y, 3) - 0.5) * 0.04), 0)
    S.tones = ST.TONES
    return S


# ---------------------------------------------------------------------------------------------------------------
# Voxelise the prisms on the kit lattice
# ---------------------------------------------------------------------------------------------------------------
def voxelise(prisms):
    allc = np.concatenate([p.corners() for p in prisms])
    lo, hi = allc.min(0) - GV, allc.max(0) + GV
    S = ST.Vox(lo[0], hi[0], lo[1], hi[1], hi[2], z0=lo[2])
    for p in prisms:
        c = p.corners()
        i0 = np.clip(np.floor((c.min(0) - S.org) / GV).astype(int) - 1, 0, None)
        i1 = np.minimum(np.ceil((c.max(0) - S.org) / GV).astype(int) + 1, S.n)
        if np.any(i1 <= i0):
            continue
        ax = [S.org[a] + (np.arange(i0[a], i1[a]) + 0.5) * GV for a in range(3)]
        G = np.stack(np.meshgrid(*ax, indexing="ij"), -1) - p.o
        u, v, n = G @ p.R[0], G @ p.R[1], G @ p.R[2]
        inside = np.abs(n) <= p.ht + 1e-9
        poly = p.poly
        m = len(poly)
        for q in range(m):                       # convex outline, counter-clockwise in (u, v)
            (ua, va), (ub, vb) = poly[q], poly[(q + 1) % m]
            inside &= (ub - ua) * (v - va) - (vb - va) * (u - ua) >= -1e-9
        sl = tuple(slice(int(a), int(b)) for a, b in zip(i0, i1))
        S.occ[sl] |= inside
        S.mat[sl] = np.where(inside, p.mat, S.mat[sl])
        S.jit[sl] = np.where(inside, p.tone, S.jit[sl])
    seal(S)
    S.tones = ST.TONES
    return S


def seal(S):
    """Fill every column of the roof solid from its lowest to its highest voxel, each filled voxel taking the
    material of the nearest voxel above it. Thin tilted slabs at 1-2 voxels leave pinholes that show the dark
    underside; the camera never sees under a slate's butt at this size, so a solid stack keeps the depth (the
    butt steps) without the speckle."""
    occ = S.occ
    nz = occ.shape[2]
    any_ = occ.any(2)
    top = np.where(any_, nz - 1 - np.argmax(occ[:, :, ::-1], 2), -1)
    bot = np.where(any_, np.argmax(occ, 2), nz)
    zi = np.arange(nz)[None, None, :]
    fill = (zi >= bot[:, :, None]) & (zi <= top[:, :, None]) & ~occ
    mat, jit = S.mat, S.jit
    for z in range(nz - 2, -1, -1):
        f = fill[:, :, z]
        if f.any():
            mat[:, :, z] = np.where(f, mat[:, :, z + 1], mat[:, :, z])
            jit[:, :, z] = np.where(f, jit[:, :, z + 1] - 0.05, jit[:, :, z])
    S.occ = occ | fill


def poly_ccw(p):
    pts = p.poly
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if a > 0 else pts[::-1]


# ---------------------------------------------------------------------------------------------------------------
# Smooth: the prisms as bevelled meshes
# ---------------------------------------------------------------------------------------------------------------
def mesh_objects(prisms, label=1):
    verts, faces, cols = [], [], []
    tones = np.stack(ST.TONES)
    for p in prisms:
        poly = poly_ccw(p)
        m = len(poly)
        b = len(verts)
        for (u, v) in poly:
            verts.append(p.o + u * p.R[0] + v * p.R[1] - p.ht * p.R[2])
        for (u, v) in poly:
            verts.append(p.o + u * p.R[0] + v * p.R[1] + p.ht * p.R[2])
        alb = np.power(np.clip(tones[p.mat, 1] * (1 + p.tone), 0, 1), 2.2)
        fl = [list(range(b + m - 1, b - 1, -1)), list(range(b + m, b + 2 * m))]
        for q in range(m):
            fl.append([b + q, b + (q + 1) % m, b + m + (q + 1) % m, b + m + q])
        for f in fl:
            faces.append(f)
            cols.append(alb)
    me = bpy.data.meshes.new("roof3d")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    at = me.attributes.new("Col", "FLOAT_COLOR", "FACE")
    c = np.concatenate([np.array(cols, np.float32), np.ones((len(cols), 1), np.float32)], 1)
    at.data.foreach_set("color", c.reshape(-1))
    at = me.attributes.new("Em", "FLOAT_COLOR", "FACE")
    at.data.foreach_set("color", np.zeros_like(c).reshape(-1))
    me.materials.append(KR.SH["solid"])
    ob = bpy.data.objects.new("roof3d", me)
    bpy.context.scene.collection.objects.link(ob)
    bv = ob.modifiers.new("bev", "BEVEL")
    bv.width = 0.0035
    bv.segments = 2
    bv.limit_method = "ANGLE"
    ob.pass_index = label
    return [ob]


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    mode = o.get("mode", "vox")
    samples = int(o.get("samples", 32))
    seed = int(o.get("seed", 4))
    cover = o.get("cover", "slate")
    os.makedirs(out_dir, exist_ok=True)
    scene = KR.setup(samples)
    walls = attic_and_walls()
    parts = [(2, walls, 0.0, 0.0, 0.0)]
    objs = []
    if mode == "current":
        sp = RS.gable("x", A0, A1, C0, C1, seed=seed)
        R = ST.Vox(XV0 - 0.1, XV1 + 0.1, C0 - E - 0.1, C1 + E + 0.1, ZE + HW * SL + 0.3, z0=ZE - 0.3)
        ST.paint_roofs(R, [sp])
        R.tones = ST.TONES
        parts.append((1, R, 0.0, 0.0, 0.0))
    elif mode == "vox":
        parts.append((1, voxelise(model(seed, cover)), 0.0, 0.0, 0.0))
    F = P.Field(parts)
    o_, _nf = KR.make_objects(F)
    objs += o_
    if mode == "smooth":
        objs += mesh_objects(model(seed, cover))
    if mode == "r3":                       # the kit v4 modeller (roof3d.py) on the same gable
        import roof3d as R3
        sp = RS.gable("x", A0, A1, C0, C1, seed=seed)
        bm = R3.to_bmesh(R3.build([sp], (XV0, XV1, C0 - E, C1 + E), cover))
        me = bpy.data.meshes.new("r3")
        bm.to_mesh(me)
        bm.free()
        em = me.attributes.new("Em", "FLOAT_COLOR", "FACE")
        em.data.foreach_set("color", np.zeros(len(me.polygons) * 4, np.float32))
        me.materials.append(KR.SH["solid"])
        ob = bpy.data.objects.new("r3", me)
        ob.pass_index = 1
        bpy.context.scene.collection.objects.link(ob)
        objs.append(ob)
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render = False
    KR.RIG["bounce"].hide_render = True
    lo = np.array([XV0 - 0.15, C0 - E - 0.2, 0.0])
    hi = np.array([XV1 + 0.15, C1 + E + 0.2, ZE + HW * SL + 0.15])
    win = KR.win_of(KR.corners(lo, hi))
    KR.window(scene, win)
    tag = f"_gv{os.environ.get('KIT3_GV_DIV', '3')}" if mode == "vox" else ""
    tag += f"_{cover}" if mode != "current" else ""
    if mode == "r3" and "sl" in o:
        tag += "_sl" + o["sl"]
    path = os.path.join(out_dir, f"roof_{mode}{tag}.png")
    scene.cycles.seed = seed
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print(f"saved {path} {win[2]}x{win[3]}", flush=True)


if __name__ == "__main__":
    main()
