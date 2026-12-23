"""Shared kit for outfits on the female or the male body (both 1.90 m, T-pose). An outfit script does

    import os; os.environ["OUTFIT_SEX"] = "m"     # only for the male body, before the next line

    from kit import *            # body, numpy as np, B = bodyfit, Cloth, Piece, surfaces, weights, helpers
    def legs(): pc = Piece("f_legs_<outfit>"); ...; CLOTHS.append((pc, cloth, trim_function)); return pc
    run("<outfit>", [("legs", legs), ...], ["trim", "skirt"], sheer=["gauze"])

Importing this loads the body GLB (about 4 s), so run it inside Blender. World space, metres, z up, she faces -y, her left is +x.
The body is turned upright for you to fit on (its file leans 6 degrees back) and the finished pieces are turned back when they are built:
work with level soles, belts and hems and cloth hanging straight down. Angles theta are degrees round the body axis: 0 front, +90 her left, 180 back. Command-line options after `--`:
--fast (draft: half resolution, about 80 s), --nosolve (shape only, about 15 s), --only=chest,legs.
--part=waist: shape every slot of --only (so its layers count) but solve and save just this one, to part_<slot>.blend; parallel.py runs
one process per slot this way and joins them.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from scipy.interpolate import PchipInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d, grey_closing

import bodyfit as B
from bodyfit import sstep, smooth_grid
from parts import Cloth, Piece, unit, ROW

CFG = B.CFG; SX = B.SEX; ART = CFG["art"]       # SX "f" or "m" starts every piece name: f"{SX}_legs_<outfit>"
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FAST = "--fast" in ARGV
ONLY = next((a.split("=")[1].split(",") for a in ARGV if a.startswith("--only=")), ["head", "neck", "chest", "hands", "ring", "legs", "feet", "waist", "back"])
RNG = np.random.default_rng(77)
UP = np.array([0, 0, 1.0]); DOWN = -UP
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


HEAD_Y = CFG["head_y"]        # the head turns round this line


body = B.Body()
NB = len(body.bones)
log("body", len(body.V), "verts")


def bone(**k):
    w = np.zeros(NB)
    for n, v in k.items():
        w[body.bi[n]] = v
    return w


def cy(z):
    """y of the body's middle line at height z"""
    return np.interp(z, *CFG["axis"])


def zn(z):
    """height on this body -> the height of the same landmark on the female body, which the skirt numbers below are written in"""
    return z if SX == "f" and not B.TILT else np.interp(z, [0, CFG["ankle"], CFG["knee"], CFG["hip"], 1.9], [0, 0.104, 0.594, 1.106, 1.9 + 1.106 - CFG["hip"]])


def pol(th, z, r, c=cy):
    a = np.radians(th)
    return np.stack([r * np.sin(a), c(z) - r * np.cos(a), np.broadcast_to(z, np.shape(r)) + 0.0 * r], -1)


def radial(th):
    a = np.radians(th)
    return np.stack([np.sin(a), -np.cos(a), 0 * a], -1)


def pipe(ph, e=0.05):
    """soft pipe folds: round outside, narrow valleys, -1..1"""
    s = np.sin(ph / 2)
    return 2 * (np.sqrt(s * s + e) - np.sqrt(e)) / (np.sqrt(1 + e) - np.sqrt(e)) - 1


def ring_interp(R, zs, ths):
    """interpolator (theta, z) on a closed ring grid"""
    t = np.concatenate([ths - 360, ths, ths + 360]); Q = np.concatenate([R, R, R], 1)
    f = RegularGridInterpolator((zs, t), Q, bounds_error=False, fill_value=None)

    def g(th, z):
        a, b = np.broadcast_arrays(np.asarray(z, float), ((np.asarray(th, float) + 180) % 360) - 180)
        return f(np.column_stack([a.ravel(), b.ravel()])).reshape(a.shape + Q.shape[2:])
    return g


def resample(path, n, *more):
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); s = np.linspace(0, L[-1], n)
    return [np.column_stack([np.interp(s, L, x[:, i]) for i in range(x.shape[1])]) for x in (path, *more)]


def spaced(path, step, *more, ends=0.5):
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); n = max(1, int(round(L[-1] / step)))
    s = (np.arange(n) + ends) / n * L[-1]
    return [np.column_stack([np.interp(s, L, x[:, i]) for i in range(x.shape[1])]) for x in (path, *more)]


# ================================================================ skirt and hip surfaces (shared by legs and waist)
TH = np.arange(-180, 180, 3.0)
HZ = np.arange(0.10, 1.261, 0.02); ZN = zn(HZ)
HBODY = body.shell(body.lower, cy, TH, HZ)
HBODY = np.where(np.isfinite(HBODY), HBODY, 0.1)
hsm = gaussian_filter(np.pad(HBODY, ((0, 0), (12, 12)), mode="wrap"), (0.8, 2.2))[:, 12:-12]
HBS = np.maximum(hsm, HBODY)                                     # bridged over creases, never inside the skin
HBS = gaussian_filter1d(HBS, 0.8, axis=1, mode="wrap") + 0.001
hipR = ring_interp(np.maximum(HBS, HBODY), HZ, TH)
_z, _t = np.meshgrid(HZ, TH, indexing="ij")
_rx = np.interp(ZN, [0.10, 0.6, 1.0, 1.15], [0.282, 0.222, 0.185, 0.15])[:, None]
_ryf = np.interp(ZN, [0.10, 0.6, 1.0, 1.15], [0.170, 0.122, 0.108, 0.10])[:, None]
_ryb = np.interp(ZN, [0.10, 0.6, 1.0, 1.15], [0.258, 0.185, 0.120, 0.07])[:, None]
_a = np.radians(_t); _ry = np.where(np.cos(_a) > 0, _ryf, _ryb)
ELL = 1 / np.sqrt((np.sin(_a) / _rx) ** 2 + (np.cos(_a) / _ry) ** 2)
SK = np.maximum(ELL, HBS + np.interp(ZN, [0.1, 0.5, 0.8, 0.95], [0.020, 0.018, 0.012, 0.0075])[:, None])
k = sstep(1.10, 0.98, ZN)[:, None]
SK = (HBS + 0.0075) * (1 - k) + SK * k
SK = gaussian_filter1d(gaussian_filter1d(SK, 1.0, axis=0), 1.2, axis=1, mode="wrap"); SK = np.maximum(SK, HBS + 0.0072)
# The front hangs like cloth from the front of the thighs: a flat fall straight down (y never comes back in toward the
# shins, and hardly goes out), not a cone round the body axis, which stands off the legs between the thighs.
_low = body.arm_w < 0.02
_yf = np.array([body.V[_low & (np.abs(body.V[:, 2] - z) < 0.012), 1].min() if 0.30 < zn(z) < 1.0 else np.nan for z in HZ])
_yf = np.where(np.isfinite(_yf), _yf, np.nanmax(_yf)); _yf = np.minimum.accumulate(_yf[::-1])[::-1]         # plumb from above
_yf = gaussian_filter1d(_yf, 2.0, mode="nearest") - 0.0065 - 0.020 * sstep(0.85, 0.10, ZN)
FRONT = lambda th: 1 - sstep(36, 60, np.abs(((np.asarray(th, float) + 180) % 360) - 180))
_c = np.maximum(np.cos(np.radians(TH)), 0.45)
_flat = (cy(HZ) - _yf)[:, None] / _c[None]
_wf = FRONT(TH)[None] * sstep(1.07, 0.95, ZN)[:, None]
SK = SK * (1 - _wf) + _flat * _wf
SK = gaussian_filter1d(gaussian_filter1d(SK, 0.8, axis=0, mode="nearest"), 0.8, axis=1, mode="wrap")
skirtR = ring_interp(SK, HZ, TH)

WZ = np.arange(0.84 if SX == "f" else 0.74, 1.281, 0.02)                                # smoothed skin weights over the hips
_wz, _wt = np.meshgrid(WZ, TH, indexing="ij")
_hw = body.weights(pol(_wt.ravel(), _wz.ravel(), hipR(_wt, _wz).ravel())).reshape(len(WZ), len(TH), NB)
_hw = gaussian_filter1d(gaussian_filter1d(_hw, 1.0, axis=0, mode="nearest"), 1.6, axis=1, mode="wrap")
hipW = ring_interp(_hw, WZ, TH)
log("hip shell")

LEGB = {1: ("LeftUpLeg", "LeftLeg"), -1: ("RightUpLeg", "RightLeg")}


def skirtW(th, z, side):
    """the skirt follows one leg (side +1 her left, -1 her right, 0 both): thigh from the hip down, part of the shin"""
    th = np.asarray(th, float); z = np.asarray(z, float); th, z = np.broadcast_arrays(th, z); zr = z
    r = skirtR(th, zr); z = zn(zr)                                # from here on: heights of the female body
    up = 0.97 * sstep(1.17, 0.95, z)
    # round the knee the cloth shares the bend by its ANGLE behind the joint: the wedge the calf swings through folds
    # evenly, instead of the calf cutting through cloth that still hangs from the thigh
    back = np.clip(-np.cos(np.radians(th)), 0, 1); d = np.maximum(cy(zr) + r * back - CFG["knee_y"], 0) * (back > 0)
    al = np.degrees(np.arctan2(z - 0.594, np.maximum(d, 0.045))); shin = (0.88 + 0.10 * sstep(0.1, 0.6, back)) * sstep(74, -74, al)
    if side == 0:                                                  # gusset: each edge goes with its own leg
        side = np.clip(r * np.sin(np.radians(th)) / 0.045, -1, 1) * np.interp(z, [0.15, 0.55, 0.8], [0.55, 0.85, 1.0])
    W = np.zeros(th.shape + (NB,)); W[..., body.bi["Hips"]] = 1 - up
    for s, share in ((1, (1 + side) / 2), (-1, (1 - side) / 2)):
        u, l = LEGB[s]
        W[..., body.bi[u]] += share * up * (1 - shin); W[..., body.bi[l]] += share * up * shin
    t = sstep(0.97, 1.09, z)[..., None]
    H = hipW(th, np.maximum(zr, WZ[1]))
    return W * (1 - t) + H * t


def fold_amp(z):
    return np.interp(zn(z), [0.10, 0.35, 0.65, 0.9, 1.03, 1.12], [0.024, 0.019, 0.0115, 0.0050, 0.0018, 0.0008])


def fold(th, z):
    """one fold field for every layer, so stacked layers nest instead of crossing"""
    a = np.radians(th)
    ph = 25 * a + 0.9 * np.sin(3 * a + 4.0 * z) + 0.7 * np.sin(5 * a - 3.1 * z + 1.0) + 0.35 * np.sin(z * 9 + 2 * a)
    big = np.sin(7 * a + 1.3 + 1.2 * np.sin(z * 2.2))
    return 0.78 * pipe(ph) + 0.30 * big


def skirt_point(th, z, lay):
    r = skirtR(th, z) + lay * (1 - 0.35 * FRONT(th) * sstep(0.85, 0.55, zn(z))) + fold_amp(z) * (1 - 0.55 * FRONT(th)) * (1.0 + fold(th, z)) * 0.9
    return pol(th, z, r)


def out_pol(P):
    """outward test direction for cloths round the body axis"""
    Q = np.array(P); Q[..., 1] -= cy(Q[..., 2]); Q[..., 2] = 0
    return Q


CLOTHS = []          # (Piece, Cloth, function that adds its trim after the solve, or None); solved in this order
LAYERS = []          # (V, F, W) of clothes worn underneath; a Cloth with on_layers = <metres> also clears these by that much
RUNF = []            # a few posed run frames (bone matrices, posed body BVH) for functions that search for a clear position


# corners of the 0.25 x 0.5 patches of texkit's "skirt" sheet (wine = MAIN, teal = SECOND, plum = BLEND, mix = SECOND to MAIN across)
SKCELL = {"wine_a": (0, 0), "wine_b": (0.25, 0), "teal": (0.5, 0), "mix": (0.75, 0), "plum": (0, 0.5), "wine_c": (0.25, 0.5),
          "yoke": (0.5, 0.5), "waistband": (0.75, 0.5)}


def panel(name, e0, e1, hem, side, lay, cell, rows=54, seg=6.5, ztop=1.16, front=None, mat="skirt"):
    """One skirt gore between the edge angles e0(z), e1(z) (degrees); hem(a) = height of the lower edge across it, a 0..1.
    side: +1 follows her left leg, -1 her right, 0 = gusset (each edge with its own leg). lay: metres outside the base layer.
    cell: (u, v) of its 0.25 x 0.5 patch on the sheet. front: "under" / "over" for gores whose middle lies within 36 degrees
    of the front: they hang plumb and the solver may not push them out."""
    w = abs(e1(0.3) - e0(0.3)) / 360 * 25
    nu = max(10, int(w * (seg if not FAST else 4))); nv = rows if not FAST else 32
    a = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv)
    V, A = np.meshgrid(v, a, indexing="ij")
    zh = np.broadcast_to(hem(a), a.shape); Z = zh[None] + (ztop - zh[None]) * V
    Tt = e0(Z) + (e1(Z) - e0(Z)) * A
    P = skirt_point(Tt, Z, lay * ((0.80 if front == "over" else 0.45) + (0.20 if front == "over" else 0.55) * sstep(0.98, 0.72, Z)) * sstep(1.17, 1.05, Z))
    cx, cyy = cell
    UV = np.dstack([cx + 0.25 * (0.02 + 0.96 * A), cyy + 0.5 * (0.01 + 0.98 * (Z - 0.10) / 1.08)])
    c = Cloth(name, P, UV, mat, skirtW(Tt, Z, side), weight_fix=0.55, pin_curve=sstep(1.17, 1.02, Z[:, nu // 2]))
    c.th, c.z = Tt, Z
    if front:                          # keep the fall: weights may follow the leg, the shape stays
        c.max_off, c.sigma, c.margin = 0.0015, 6.0, 0.004
    return c


def edge_trim(pc, c, which, width=0.0105, height=0.004, row="braid", coins=0.0, rng=RNG, coin_r=0.0095, span=(0, 1)):
    n = c.normals(out_pol)
    if which == "hem":
        p, o, w = c.P[0], n[0], c.W[0]
    elif which == "e0":
        p, o, w = c.P[:, 0], n[:, 0], c.W[:, 0]
    else:
        p, o, w = c.P[:, -1], n[:, -1], c.W[:, -1]
    i0, i1 = int(span[0] * (len(p) - 1)), int(span[1] * (len(p) - 1)) + 1
    p, o, w = p[i0:i1], o[i0:i1], w[i0:i1]
    m = max(12, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / (0.010 if not FAST else 0.02)))
    p, o, w = resample(p + unit(o) * height * 0.30, m, o, w)
    pc.ribbon(p, o, w, width, height, row, tag="trim_" + c.name)
    if coins:
        q, qo, qw = spaced(p, coins, o, w)
        for a, b, d in zip(q, qo, qw):
            h = unit(np.array([b[0], b[1], 0.0]))
            pc.coin(a + h * 0.0035 + DOWN * width * 0.35, h, DOWN + h * 0.05, coin_r, d, rng)


def shorts(pc, cell, mat="skirt", z0=0.945, z1=1.165):
    """fitted shorts: the skin lifted 5 mm. Put them under every open skirt, so nothing shows through at full stride"""
    import bmesh
    bm = bmesh.new()
    for v in body.V:
        bm.verts.new(v)
    bm.verts.ensure_lookup_table()
    cz = body.V[body.T][:, :, 2]; arm = body.arm_w[body.T].max(1)
    for t in body.T[(cz.max(1) > 0.92) & (cz.min(1) < 1.18) & (arm < 0.02)]:
        try:
            bm.faces.new([bm.verts[i] for i in t])
        except ValueError:
            pass
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    for z, s in ((z1, 1), (z0, -1)):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, s), clear_outer=True)
    for _ in range(5):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    V = np.array([v.co + v.normal * 0.0052 for v in bm.verts]); bm.verts.index_update()
    F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    a = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - 0.05)))
    UV = np.column_stack([cell[0] + 0.25 * (0.02 + 0.96 * np.abs(a) / 180), cell[1] + 0.5 * (0.1 + (V[:, 2] - 0.9) * 0.9)])
    pc.add(V, F, UV, mat, body.weights(V), tag="shorts")


def torso_shell(z0=1.28, z1=1.58):
    """radius(theta, z) of cloth lying on the torso between z0 and z1: bridges the cleavage and the hollows. For a long jerkin or
    cuirass ask for z0 = 1.10"""
    c_y = cy
    zs = np.arange(z0, z1 + 0.001, 0.01); th = np.arange(-180, 180, 3.0)
    R = body.shell(body.torso, c_y, th, zs)
    # cloth bridges the cleavage and the hollows: convex hull of each section, faded in over the front
    H = R.copy(); an = np.radians(th)
    from scipy.spatial import ConvexHull
    for i in range(len(zs)):
        xy = np.column_stack([R[i] * np.sin(an), R[i] * np.cos(an)]); hu = xy[ConvexHull(xy).vertices]; m = len(hu)
        for j, a in enumerate(an):
            d = np.array([np.sin(a), np.cos(a)]); best = R[i, j]
            for q in range(m):
                p0, p1 = hu[q], hu[(q + 1) % m]; e = p1 - p0; den = d[0] * e[1] - d[1] * e[0]
                if abs(den) > 1e-12:
                    t = (p0[0] * e[1] - p0[1] * e[0]) / den; s = (p0[0] * d[1] - p0[1] * d[0]) / den
                    if t > 0 and -1e-6 <= s <= 1 + 1e-6:
                        best = max(best, t)
            H[i, j] = best
    fr = np.exp(-(th / 34.0) ** 4)[None]; low = sstep(1.42, 1.35, zs)[:, None]
    mix = np.maximum(0.62 * fr, 0.9 * low); mix = np.maximum(mix, 0.55 * sstep(120, 150, np.abs(th))[None])
    S = R * (1 - mix) + H * mix
    S = np.maximum(gaussian_filter(np.pad(S, ((0, 0), (12, 12)), mode="wrap"), (1.1, 1.1))[:, 12:-12], R)
    S = gaussian_filter1d(S, 0.7, axis=1, mode="wrap")
    return ring_interp(S, zs, th)


per = lambda xs, ys: (lambda t: PchipInterpolator(xs, ys)(np.abs(((np.asarray(t) + 180) % 360) - 180)))   # left-right symmetric curve over |theta|


def arm_tools(sg, bvh=None):
    """sg +1 her left arm, -1 her right: ay(x), az(x) = middle of the arm at distance x from the midline (0.18..0.70);
    armring(X, PH, off) = points round it; axis_out(P) = outward direction"""
    bvh = bvh or body.bvh
    m = (body.arm_w > 0.5) & (body.V[:, 0] * sg > 0.17); vx = body.V[m] * np.array([sg, 1, 1])
    gx = np.array([x for x in np.arange(0.18, 0.71, 0.02) if (np.abs(vx[:, 0] - x) < 0.008).any()]); cen = np.array([vx[np.abs(vx[:, 0] - x) < 0.008].min(0) + vx[np.abs(vx[:, 0] - x) < 0.008].max(0) for x in gx]) / 2
    ay = lambda x: np.interp(x, gx, gaussian_filter1d(cen[:, 1], 1.5)); az = lambda x: np.interp(x, gx, gaussian_filter1d(cen[:, 2], 1.5))

    def armring(X, PH, off, reach=0.20):
        """points round the arm: X distance from the midline, PH angle (0 top, 90 front, 180 under, 270 back)"""
        r = np.full(X.shape, np.nan)
        for idx in np.ndindex(X.shape):
            x, a = X[idx], np.radians(PH[idx]); d = np.array([0, -np.sin(a), np.cos(a)]); o = np.array([sg * x, ay(x), az(x)])
            rc = reach if abs(((PH[idx] + 180) % 360) - 180) < 120 else 0.12
            h = body.ray(bvh, o + d * rc, -d, rc)
            if h is not None:
                r[idx] = (h - o) @ d
        r = np.where(np.isfinite(r), r, 0.045)
        rs = np.maximum(gaussian_filter(np.pad(r, ((0, 0), (8, 8)), mode="wrap"), (1.2, 2.0))[:, 8:-8], r)
        a = np.radians(PH); rr = rs + off
        return np.stack([sg * X, ay(X) - rr * np.sin(a), az(X) + rr * np.cos(a)], -1)

    def axis_out(P):
        x = np.abs(P[..., 0]); return np.stack([0 * x, P[..., 1] - ay(x), P[..., 2] - az(x)], -1)
    return ay, az, armring, axis_out


def puff(name, armring, ph, xa, xb, nv, base, bulge, sagb, armpit, seed, v0, mat="gauze"):
    """gathered sleeve tube from xa[phi] to xb: base = clearance, bulge = fullness, sagb = sag under the arm, armpit 0..1 = less cloth
    there (needed: with the arm down it is pressed into the ribs)"""
    nu = len(ph)
    t = np.linspace(0, 1, nv); T, PHI = np.meshgrid(t, ph, indexing="ij"); X = xa[None] + (xb - xa[None]) * T
    a = np.radians(PHI); under = 0.5 - 0.5 * np.cos(a); env = np.sin(np.pi * np.clip(T, 0, 1)) ** 0.75
    f1 = pipe(10 * a + 1.1 * np.sin(T * 3.4 + 2 * a + seed) + 0.7 * np.sin(3 * a + seed), 0.05); f2 = np.sin(25 * a + seed)
    off = base + bulge * env * (1 + sagb * under - 0.15 * (1 - under)) * (1 - armpit * under * (1 - T) ** 0.8)
    off = off + env * 0.0062 * f1 * (1 - 0.6 * armpit * under * (1 - T)) + (1 - env) * 0.0022 * f2 + env * 0.004 * np.sin(2.6 * 2 * np.pi * T + 3 * a + seed)
    P = armring(X, PHI, off)
    P[..., 2] -= 0.012 * env * sagb * under
    uu = np.arange(nu + 1) / nu * 3.0; UV = np.dstack([np.broadcast_to(uu, (nv, nu + 1)), np.broadcast_to((v0 + t * (xb - 0.17) * 6)[:, None], (nv, nu + 1))])
    W = body.weights(P.reshape(-1, 3)).reshape(nv, nu, NB); W = smooth_grid(W, 6, wrap=True)
    return Cloth(name, P, UV, mat, W, wrap=True, margin=0.0045, weight_fix=0.4)


def on_head(th, z, lift):
    """point on the skull at angle theta and height z, lifted"""
    d = radial(th); c = np.array([0, HEAD_Y, z]); h = body.ray(body.headm, c + d * 0.3, -d, 0.3)
    return h + d * lift


def materials(outfit, names, sheer, d):
    out = {}
    for n in names:
        m = bpy.data.materials.new(outfit + "_" + n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        m.use_backface_culling = False
        def tex(s, cs):
            i = bpy.data.images.load(f"{d}/{n}_{s}.png"); i.colorspace_settings.name = cs; i.name = f"{outfit}_{n}_{s}"
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = i; return t
        c = tex("col", "sRGB"); nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
        o = tex("orm", "Non-Color"); s = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(o.outputs["Color"], s.inputs["Color"])
        nt.links.new(s.outputs["Green"], b.inputs["Roughness"]); nt.links.new(s.outputs["Blue"], b.inputs["Metallic"])
        q = tex("nrm", "Non-Color"); nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(q.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
        if n in sheer:
            nt.links.new(c.outputs["Alpha"], b.inputs["Alpha"])
            if hasattr(m, "surface_render_method"):
                m.surface_render_method = "DITHERED"
        out[n] = m
    return out


def prepare():
    """poses for functions that search on the run frames (RUNF)"""
    for c, st in (("Run_03", 3.0), ("Running", 3.0)):
        for _, _, M in body.frames({c: st}):
            RUNF.append((M, body._bvh(B.lbs(body.V, body.W, M)[0], body.T)))
    body.rig.data.pose_position = "REST"


def run(outfit, slots, textures, sheer=(), tex_dir=None):
    """slots: list of (slot, function), slot one of head, neck, chest (the shirt), back (cape, cowl), waist, hands, ring (finger), legs, feet; the functions
    of hands, ring and feet take the side (+1 her left, -1 her right) and are called twice. Shapes everything, solves clipping on the run and walk clips, adds the trims, builds
    the meshes and saves the blend in "3d assets/56 outfits/working/<sex>/<outfit>/source/", with its textures in tex/ beside it."""
    root = f"{ART}/{outfit}/source"; os.makedirs(root, exist_ok=True); tex_dir = tex_dir or root + "/tex"
    missing = [f"{n}_{s}.png" for n in textures for s in ("col", "nrm", "orm") if not os.path.exists(f"{tex_dir}/{n}_{s}.png")]
    if missing:
        raise SystemExit(f"FAIL textures missing in {tex_dir}: {missing[:6]} (run texkit.py first)")
    prepare(); pcs = []
    for n, fn in slots:
        if n in ONLY:
            for s in ((1, -1) if n in ("feet", "hands", "ring") else (None,)):
                q = fn(s) if s else fn()
                if q is not None:                                  # a ring worn on one hand only: return None for the other
                    q.slot = n; pcs.append(q)
            log("shaped", n)
    part = next((a.split("=")[1] for a in ARGV if a.startswith("--part=")), None)
    if part:
        if part == "back":                                         # a cape hangs over sleeves and robes of other slots: here they count as they were shaped
            for p, c, _ in CLOTHS:
                if p.slot != part and getattr(c, "is_layer", False):
                    a, b = c.P.shape[:2]; LAYERS.append((c.P.reshape(-1, 3), [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b if c.wrap else b - 1)], c.W.reshape(-1, NB)))
        pcs = [p for p in pcs if p.slot == part]; CLOTHS[:] = [x for x in CLOTHS if x[0].slot == part]
    if "--nosolve" not in ARGV and CLOTHS:
        clips = {"Run_03": 1.0, "Running": 1.0, "Walking": 3.0} if not FAST else {"Run_03": 2.0, "Running": 2.0, "Walking": 6.0}
        fr = body.frames(clips); bv = [body._bvh(B.lbs(body.V, body.W, M)[0], body.T) for _, _, M in fr]
        rest = np.broadcast_to(np.eye(4), (NB, 4, 4)); fr.append(("rest", 0, rest)); bv.append(body.bvh)
        log("posed", len(fr), "frames")
        cs = [c for _, c, _ in CLOTHS]; B.solve_clip(body, [c for c in cs if not getattr(c, "on_layers", None)], fr, bv, rounds=8 if not FAST else 5, log=log)
        over = [c for c in cs if getattr(c, "on_layers", None)]
        if over:                                                   # second pass: outer clothes against the body AND the clothes under them
            for c in cs:
                if getattr(c, "is_layer", False):
                    a, b = c.P.shape[:2]; F = [(i * b + j, i * b + (j + 1) % b, (i + 1) * b + (j + 1) % b, (i + 1) * b + j) for i in range(a - 1) for j in range(b if c.wrap else b - 1)]; LAYERS.append((c.P.reshape(-1, 3), F, c.W.reshape(-1, NB)))
            bl = []
            for _c, _f, M in fr:
                Vs, Fs, k = [B.lbs(body.V, body.W, M)[0]], [tuple(int(i) for i in t) for t in body.T], len(body.V)
                for V, F, W in LAYERS:
                    Vs.append(B.lbs(V, W, M)[0]); Fs += [tuple(int(i) + k for i in f) for f in F]; k += len(V)
                bl.append(B.BVHTree.FromPolygons(np.vstack(Vs).tolist(), Fs))
            log("posed", len(LAYERS), "layers under", len(over), "outer clothes")
            for c in over:
                c.margin = c.on_layers
            B.solve_clip(body, over, fr, bl, rounds=8 if not FAST else 5, log=log)
    for p, c, trim in CLOTHS:
        if not getattr(c, "hidden", False):
            p.cloth(c)
        if trim:
            trim(p)
    for p in pcs:
        if hasattr(p, "after"):
            p.after(p)
    body.rig.data.pose_position = "REST"; bpy.context.view_layer.update()
    mats = materials(outfit, textures, sheer, tex_dir); coll = bpy.data.collections.new(outfit + "_outfit"); bpy.context.scene.collection.children.link(coll)
    body.obj.name = "body_" + SX; body.rig.name = "rig_" + SX
    for p in pcs:
        o = p.build(body, mats, coll); o["slot"] = p.slot
        tri = sum(len(f.vertices) - 2 for f in o.data.polygons); log("built", o.name, len(o.data.vertices), "verts", tri, "tris")
    body.rig.data.pose_position = "POSE"
    out = root + "/" + (f"outfit_{outfit}_rigged.blend" if not FAST else "fast.blend")
    if part:
        out = root + f"/part_{part}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); log("saved", out)

