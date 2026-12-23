"""Plate tier 1, female: closed helmet, breastplate and backplate over a quilted blue gambeson with mail at neck and upper arms, pauldrons, elbow cops; belt with fauld,
tassets, pouch and chains; gauntlets over leather gloves; ragged and quilted skirt over padded trousers with thigh plates and knee cops; greaves and sabatons."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from gear import *
from scipy.ndimage import map_coordinates, maximum_filter
from scipy.spatial import ConvexHull

TILE.update(steel=0.5, quilt=0.30, bluecloth=0.5, skirts=1.0)
B1 = lambda sg, n: bone(**{SIDE[sg] + n: 1.0})
TORSO = bone(Spine1=0.45, Spine2=0.55)
peak = lambda q, p=1.25: (1 - abs(2 * q - 1)) ** p                 # 0 at the sides, 1 in the middle
J = lambda sg, n: body_joint(SIDE[sg] + n)


# ---------------------------------------------------------------- small tools
def drape(pc, O, D, far=0.2):
    """first point of everything already in pc met from outside, looking from O + D*far back toward O: points, normals (nan where missed)"""
    if getattr(pc, "_bn", -1) != len(pc.f):
        pc._bv = BVHTree.FromPolygons(np.vstack(pc.v).tolist(), [tuple(f) for f in pc.f]); pc._bn = len(pc.f)
    P = np.full((len(O), 3), np.nan)
    for i, (o, d) in enumerate(zip(O, D)):
        h = pc._bv.ray_cast(Vector(o + d * far), Vector(-d), far)
        if h[0] is not None:
            P[i] = h[0]
    ok = np.isfinite(P[:, 0]); t = np.arange(len(P)); r = np.where(ok, np.einsum("ij,ij->i", np.where(np.isfinite(P), P, 0) - O, D), 0); r = np.interp(t, t[ok], r[ok])
    return r


def laid(pc, O, D, far=0.2, sm=2.0, wrap=False):
    """a line lying on what is there, bridging the hollows"""
    r = drape(pc, O, D, far); md = "wrap" if wrap else "nearest"; r = gaussian_filter1d(np.maximum(gaussian_filter1d(r, sm, mode=md), r), sm * 0.6, mode=md); return O + D * r[:, None]


def lstrap(pc, P, O, W, width=0.022, thick=0.0040, at=None, holes=(), rivet=(), tip=None, closed=False, mat="leather"):
    """plain leather strap (no cracked trim row); at: buckles at these shares of its length; rivet: rivets there; tip: "a", "b" or "ab" = pointed ends"""
    n = len(P); O = np.broadcast_to(np.asarray(O, float), P.shape); W = np.broadcast_to(W, (n, NB)) if np.ndim(W) == 1 else W
    q, o, w = (P, O, W) if closed else resample(P, max(14, n), O, W); o = unit(o); k = 24; tp = np.ones(k + 1)
    if tip and "a" in tip:
        tp[:3] = 0.35, 0.8, 1
    if tip and "b" in tip:
        tp[-3:] = 1, 0.8, 0.35
    pc.ribbon(q + o * thick * 0.4, o, w, width, thick, "strap", mat=mat, flat=True, closed=closed, tag="strap", taper=None if closed else tp); m = len(q)
    for a in at or ():
        i = int(np.clip(a, 0.04, 0.96) * (m - 1)); buckle(pc, q[i] + o[i] * thick, o[i], q[min(i + 1, m - 1)] - q[max(i - 1, 0)], w[i], width * 1.02)
    for a in rivet:
        i = int(np.clip(a, 0.02, 0.98) * (m - 1)); rivets(pc, [q[i] + o[i] * thick * 0.8], [o[i]], [w[i]], 0.0036)
    for a in holes:
        i = int(a * (m - 1)); pc.torus(q[i] + o[i] * thick * 0.85, o[i], 0.0028, 0.0009, w[i], seg=8, ring=4, tag="eyelet")


def edge_rib(pc, res, sel, width, height, mat="leather", row="strap", n=110, lift=0.0008, part=None):
    """trim along the open edges of a skin_layer whose middle point passes sel"""
    V, N, F, W = res
    for l in loops(F):
        if len(l) > 12 and sel(V[l].mean(0)):
            q = np.column_stack([gaussian_filter1d(V[l][:, i], 2.0, mode="wrap") for i in range(3)]); q, o, w = resample(np.vstack([q, q[:1]]), n if not FAST else n * 2 // 3, np.vstack([N[l], N[l][:1]]), np.vstack([W[l], W[l][:1]]))
            if part is not None:                                   # only the stretch of the loop that passes part(point)
                k = np.array([bool(part(x)) for x in q[:-1]]); i = int(np.flatnonzero(~k & np.roll(k, -1))[0]) + 1; k = np.roll(k, -i); m = int(np.argmin(k)) if not k.all() else len(k); q, o, w = (np.roll(x[:-1], -i, 0)[:m] for x in (q, o, w)); pc.ribbon(q + unit(o) * lift, unit(o), w, width, height, row, mat=mat, flat=True, tag="edge"); continue
            pc.ribbon(q[:-1] + unit(o[:-1]) * lift, unit(o[:-1]), w[:-1], width, height, row, mat=mat, closed=True, flat=True, tag="edge")


def dark_uv():
    """the darkest patch of the liner leather, for painted holes"""
    im = bpy.data.images.load(f"{ART}/plate_tier_1/source/tex/leather2_col.png"); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); g = gaussian_filter(a.reshape(h, w, 4)[..., :3].mean(2), 4); y, x = np.unravel_index(g.argmin(), g.shape); return np.array([[(x + 0.5) / w, (y + 0.5) / h]])


DARK = dark_uv()


def dot(pc, p, o, r, w):
    """a dark round hole: a flat disc painted with that spot"""
    s = unit(np.cross(o, UP)); t = np.cross(o, s); a = np.arange(12) / 12 * 2 * np.pi; V = np.vstack([p, p + (s[None] * np.cos(a)[:, None] + t[None] * np.sin(a)[:, None]) * r]); pc.add(V, [(0, 1 + i, 1 + (i + 1) % 12) for i in range(12)], np.repeat(DARK, 13, 0), "leather2", w, tag="hole")


def ap(pc, c, v0, v1, l, r, lift, w, **k):
    return armor_plate(pc, c, v0, v1, l, r, lift, "steel", weights=w, **k)


def trunk_angle(V):
    """angle round a middle line that lies in the middle of the waist, so the channels stay even over the small of the back"""
    return np.arctan2(V[:, 0], -(V[:, 1] - cy(V[:, 2]) + 0.045 * sstep(1.46, 1.32, V[:, 2])))


quilt_uv = lambda V: np.column_stack([trunk_angle(V) / (2 * np.pi) + 0.5, V[:, 2]])
neck_uv = lambda V: np.column_stack([(np.arctan2(V[:, 0], -(V[:, 1] + 0.035)) / (2 * np.pi) + 0.5) * 0.48, V[:, 2] - 0.7 * np.maximum(-V[:, 1] - 0.09, 0) * 0])


# ================================================================ chest
def shell_plate():
    """a smooth, all-convex shell round the trunk for the two body plates: bridges the bust and part of the small of the back"""
    zs, th = np.arange(1.16, 1.581, 0.01), np.arange(-180, 180, 3.0); T, Z = np.meshgrid(th, zs); R = torso_shell(1.16, 1.58)(T, Z); an = np.radians(th); d = np.column_stack([np.sin(an), np.cos(an)]); H = R.copy()
    for i in range(len(zs)):                                       # across: the hull of every section, as support lines -> radius
        hu = ConvexHull(R[i][:, None] * d); n, c = hu.equations[:, :2], -hu.equations[:, 2]; g = d @ n.T; H[i] = np.min(np.where(g > 1e-6, c[None] / np.maximum(g, 1e-6), 9.0), 1)
    R1 = R + (H - R) * 0.92; E = R1.copy(); lo, hi = np.searchsorted(zs, 1.235), np.searchsorted(zs, 1.47)
    for j in range(len(th)):                                       # up and down: part of the way to the hull of the profile
        pts = np.column_stack([zs[lo:hi], R1[lo:hi, j]]); keep = []
        for p in pts:
            while len(keep) > 1 and (keep[-1][1] - keep[-2][1]) * (p[0] - keep[-2][0]) <= (p[1] - keep[-2][1]) * (keep[-1][0] - keep[-2][0]):
                keep.pop()
            keep.append(p)
        keep = np.array(keep); e = np.interp(zs[lo:hi], keep[:, 0], keep[:, 1]); k = 0.30 + 0.35 * sstep(100, 140, abs(th[j])); E[lo:hi, j] += (e - R1[lo:hi, j]) * k
    E = np.maximum(gaussian_filter(E, (1.6, 1.6), mode=("nearest", "wrap")), R + 0.001); return ring_interp(E, zs, th)


PLATE_TOP = {1: per([0, 20, 38, 52, 60, 68, 76, 84, 95], [1.487, 1.500, 1.532, 1.553, 1.549, 1.512, 1.462, 1.425, 1.408]), -1: per([0, 22, 40, 53, 61, 70, 80, 89], [1.492, 1.505, 1.535, 1.553, 1.545, 1.495, 1.440, 1.410])}


def ride(pc):
    """what lies well under the breastplate or backplate moves with the plate, not with the skin, or the shoulder blades push it through"""
    for i in range(len(pc.v)):
        if pc.tag[i][0] in ("gambeson", "mail collar"):
            V = pc.v[i]; th = angle_of(V); top = np.where(np.abs(th) < 91, PLATE_TOP[1](th), PLATE_TOP[-1](th - 180)); k = sstep(0.030, 0.075, top - V[:, 2]) * sstep(1.295, 1.345, V[:, 2]) * sstep(0.0, -0.03, np.abs(V[:, 0]) - 0.165); pc.w[i] = pc.w[i] * (1 - k[:, None]) + TORSO * k[:, None]


def chest():
    pc = Piece("f_chest_plate_tier_1"); R = shell_plate(); BP = {}
    # --- quilted gambeson: body, then the sleeves as their own layer
    def puff_(V, N):                                               # the channels stand out where no plate lies on them
        a = trunk_angle(V); return 0.0035 * np.abs(np.sin(9 * a)) ** 0.7 * sstep(1.30, 1.25, V[:, 2]) * sstep(1.125, 1.15, V[:, 2]) + 0.0055 * np.exp(-((np.abs(V[:, 0]) - 0.139) ** 2 + (V[:, 1] - 0.035) ** 2 + (V[:, 2] - 1.485) ** 2) / (2 * 0.028 ** 2))      # shoulder blades: room for the walk
    body_ = skin_layer(pc, "quilt", lambda V: (np.abs(V[:, 0]) < 0.24) & (V[:, 2] > 1.08) & (V[:, 2] < 1.68), [((0, 0, 1.122), (0, 0, -1)), ((0.172, 0, 0), (1, 0, 0)), ((-0.172, 0, 0), (-1, 0, 0)), ((0, -0.03, 1.612), (0, -0.25, 0.97))],
                       lift=0.0085, smooth=5, extra=puff_, uv=quilt_uv, period=1.0, tag="gambeson")
    edge_rib(pc, body_, lambda c: abs(c[0]) > 0.1, 0.0085, 0.0045); edge_rib(pc, body_, lambda c: abs(c[0]) < 0.05 and c[2] < 1.3, 0.011, 0.0050, "linen")
    mc = skin_layer(pc, "mail", lambda V: (np.abs(V[:, 0]) < 0.15) & (V[:, 2] > 1.42) & (V[:, 2] < 1.70) & (body.arm_w < 0.3), [((0, -0.03, 1.640), (0, -0.22, 0.975)), ((0, -0.16, 1.462), (0, 0.587, -0.81)), ((0.108, 0, 0), (1, 0, 0)), ((-0.108, 0, 0), (-1, 0, 0))],
                    lift=0.0135, smooth=6, uv=neck_uv, period=0.48, tag="mail collar")
    edge_rib(pc, mc, lambda c: c[2] > 1.59, 0.013, 0.0055); edge_rib(pc, mc, lambda c: c[2] < 1.59, 0.007, 0.0040, part=lambda x: x[1] > -0.035 and x[2] > 1.55)
    ride(pc)
    # --- closing of the gambeson: strips down the middle, two buckled straps
    fp = lambda th, z, far=0.10: laid(pc, pol(np.asarray(th, float), np.asarray(z, float), 0 * np.asarray(z, float) + 0.05), radial(np.asarray(th, float)), 0.20)
    zz = np.linspace(1.305, 1.128, 24); W0 = body.weights(pol(0 * zz, zz, 0 * zz + 0.13)); Pm = fp(0 * zz, zz)
    for s in (1, -1):
        lstrap(pc, Pm + [s * 0.0065, 0, 0], [0, -1.0, 0], W0, 0.0105, 0.0035)
    for z in (1.243, 1.203):
        t = np.linspace(-21, 21, 21); P = fp(t, 0 * t + z); w = body.weights(P.mean(0)[None])[0]; lstrap(pc, P + radial(t) * 0.0045, radial(t), w, 0.0185, 0.0040, at=(0.46,), rivet=(0.13, 0.87), tip="ab")
    # --- breastplate and backplate, rigid with the chest
    fr = torso_grid("breast", R, per([0, 14, 34, 60, 95], [1.292, 1.276, 1.250, 1.238, 1.236]), PLATE_TOP[1], 0.0165, "steel", -91, 91, nv=60, nu=100)
    ap(pc, fr, 0.0, 1.0, 0.0, 1.0, 0.0, TORSO, ridge=0.010, flare=0.004, lip=0.003, nv=36, nu=49, rim=0.0075, stud=0.055, name="breast")
    bk = torso_grid("backp", R, lambda t: per([0, 40, 88], [1.262, 1.246, 1.238])(t - 180), lambda t: PLATE_TOP[-1](t - 180), 0.0160, "steel", 92, 268, nv=60, nu=100)
    ap(pc, bk, 0.0, 1.0, 0.0, 1.0, 0.0, TORSO, ridge=0.004, flare=0.005, lip=0.002, nv=36, nu=49, rim=0.0075, stud=0.060, name="back")
    # --- straps: over the shoulders, across the back to the ring, round the sides
    for s in (1, -1):
        psi = np.radians(np.linspace(-24, 168, 44)); u = np.linspace(0, 1, 44); x = np.interp(u, [0, 0.45, 1], [0.079, 0.101, 0.076]); O = np.column_stack([s * x, 0 * x - 0.040, 0 * x + 1.500]); D = np.column_stack([0 * x, -np.cos(psi), np.sin(psi)])
        P = laid(pc, O, D, 0.145, 1.6); k = np.clip(np.abs(2 * u - 1) * 1.5 - 0.2, 0, 1)[:, None]; W = TORSO * k + body.weights(P) * (1 - k); lstrap(pc, P + D * 0.0005, D, W, 0.027, 0.0050, at=(0.17,), rivet=(0.96,), holes=(0.08, 0.05), tip="a")
        q = np.linspace(0, 1, 26); O = np.column_stack([s * (0.079 + (0.017 - 0.079) * q), 0 * q - 0.02, 1.528 + (1.437 - 1.528) * q]); D = np.broadcast_to([0, 1.0, 0], O.shape).copy(); P = laid(pc, O, D, 0.2, 1.5); lstrap(pc, P, D, TORSO, 0.025, 0.0045, rivet=(0.90,))
        t = np.linspace(176, 70, 52); z = np.interp(t, [108, 176], [1.283, 1.414]); z = gaussian_filter1d(z, 2.0, mode="nearest"); D = radial(s * t); P = laid(pc, pol(s * t, z, 0 * z + 0.02), D, 0.22, 1.5); lstrap(pc, P, D, TORSO, 0.025, 0.0045, at=(0.86,), rivet=(0.06,), holes=(0.93,), tip="b")
    D = np.array([[0, 1.0, 0]]); r = drape(pc, np.array([[0.012, -0.02, 1.425]]), D, 0.2)[0]; pc.torus([0, -0.02 + r + 0.004, 1.425], D[0], 0.0215, 0.0032, TORSO, seg=26, ring=8, tag="ring")
    # --- sleeves
    def loose(V, N):
        x = np.abs(V[:, 0]); a = np.arctan2(V[:, 1] + 0.025, V[:, 2] - 1.51); up = sstep(-0.9, 0.3, N[:, 2]); e = np.exp(-((x - 0.42) / 0.085) ** 2)
        return (0.0030 + 0.0030 * np.abs(np.sin(3 * a)) ** 0.7 + 0.0026 * e * (1 + 0.8 * np.sin(x * 2 * np.pi / 0.036 + 1.5 * np.sin(a) + a))) * (1 - 0.75 * (1 - up) * sstep(0.36, 0.24, x)) * sstep(0.68, 0.52, x)
    for s in (1, -1):
        far = lambda V: (V[:, 0] * s > 0.13) & (V[:, 0] * s < 0.73) & (body.arm_w > 0.2)
        sl = skin_layer(pc, "quilt", far, [((s * 0.160, 0, 0), (-s, 0, 0)), ((s * 0.688, 0, 0), (s, 0, 0))], lift=0.0072, smooth=5, extra=loose, uv=arm_uv, period=0.28, tag="sleeve"); edge_rib(pc, sl, lambda c: abs(c[0]) > 0.6, 0.010, 0.0045, "linen", n=50)
        ms = skin_layer(pc, "mail", far, [((s * 0.163, 0, 0), (-s, 0, 0)), ((s * 0.322, 0, 0), (s, 0, 0))], lift=0.0125, smooth=6, uv=arm_uv, period=0.28, tag="mail sleeve")
        shoulder(pc, s); elbow(pc, s)
    return pc


def arm_strap(pc, s, x, a0, a1, w, width, far=0.055, slant=0.0, n=44, **k):
    """strap round the arm at x, from angle a0 to a1 (0 top, 90 front, 180 under, 270 back), lying on what is there"""
    ay, az, _r, _o = arm_tools(s); a = np.radians(np.linspace(a0, a1, n)); X = x + slant * np.cos(a); O = np.column_stack([s * X, ay(X), az(X)]); D = np.column_stack([0 * a, -np.sin(a), np.cos(a)]); P = laid(pc, O, D, 0.04 + far, 2.0); lstrap(pc, P, D, w, width, 0.0042, **k)


def shoulder(pc, s):
    c = limb_grid("pauldron", "arm", s, 0.352, 0.128, 0.0, "steel", nv=26, nu=64); w = B1(s, "Arm"); v = lambda x: (0.352 - x) / 0.224; a, b = -98 / 360, 98 / 360
    arm_strap(pc, s, 0.316, 40, 320, w, 0.024, at=(0.28,), rivet=(0.45,))
    for i, (x0, x1, l) in enumerate(((0.350, 0.300, 0.0165), (0.322, 0.272, 0.0190), (0.294, 0.244, 0.0215))):
        ap(pc, c, lambda q: v(x0 - 0.012 * (1 - peak(q))), lambda q: v(x1), a * 0.80, b * 0.80, l, w, tilt=0.0035, nv=8, nu=25, rim=0.005, name=f"arm lame {i}")
        for q in (0.10, 0.90):
            f = v(x0 - 0.014) * (len(c.P) - 1); u = (a * 0.80 + (b - a) * 0.80 * q) * c.P.shape[1]; n = unit(c.at(f, u, outward(c))); rivets(pc, [c.at(f, u) + n * (l + 0.0035)], [n], [w], 0.0036)
    ap(pc, c, lambda q: v(0.268 - 0.026 * (1 - peak(q, 0.9))), 1.0, lambda t: a * (1 - 0.34 * t ** 3), lambda t: b * (1 - 0.34 * t ** 3), 0.0235, w, bulge=0.010, lip=0.013, nv=18, nu=29, rim=0.007, stud=0.075, name="shoulder cop")


def elbow(pc, s):
    c = limb_grid("elbow", "arm", s, 0.362, 0.525, 0.0, "steel", nv=26, nu=64); v = lambda x: (x - 0.362) / 0.163; m = 270 / 360; up, dn = B1(s, "Arm"), B1(s, "ForeArm"); hw = 88 / 360
    arm_strap(pc, s, 0.425, -40, 220, up, 0.020, slant=0.0, rivet=(0.5,))
    ap(pc, c, lambda q: v(0.452), lambda q: v(0.490 + 0.016 * peak(q)), m - hw * 0.84, m + hw * 0.84, 0.0200, dn, bulge=0.004, nv=9, nu=23, rim=0.0055, stud=0.045, name="elbow low")
    ap(pc, c, lambda q: v(0.392 - 0.018 * peak(q)), lambda q: v(0.436), m - hw * 0.84, m + hw * 0.84, 0.0190, up, bulge=0.003, nv=9, nu=23, rim=0.0055, stud=0.045, name="elbow up")
    ap(pc, c, lambda q: v(0.410 - 0.012 * peak(q)), lambda q: v(0.472 + 0.012 * peak(q)), lambda t: m - hw * (1 - 0.28 * abs(2 * t - 1) ** 2), lambda t: m + hw * (1 - 0.28 * abs(2 * t - 1) ** 2), 0.0235, up, bulge=0.020, ridge=0.005, nv=17, nu=25, rim=0.005, name="elbow cop")


def box_pouch(pc, p, out, w, width=0.080, height=0.125, depth=0.040):
    """a stiff square belt pouch, p = the top middle of its back; flap over the front, closing strap with a buckle"""
    o = unit(np.array([out[0], out[1], 0.0])); s = np.cross(UP, o); nu = 40; a = np.arange(nu) / nu * 2 * np.pi; sq = lambda x: np.sign(x) * np.abs(x) ** 0.32; t = np.array([0, 0.015, 0.05, 0.3, 0.6, 0.95, 0.985, 1.0]); k = np.array([0.02, 0.90, 1, 1.02, 1.03, 1, 0.92, 0.02])
    Q = p + (s[None] * (sq(np.cos(a)) * width / 2)[:, None] + o[None] * (sq(np.sin(a)) * depth / 2)[:, None])[None] * k[:, None, None] + o * depth / 2 + DOWN * (t * height)[:, None, None]; add_rings(pc, Q, "leather", w, "pouch")
    for z in (0.05, 0.95):                                         # seams along the box
        q = p + (s[None] * (sq(np.cos(a)) * width / 2)[:, None] + o[None] * (sq(np.sin(a)) * depth / 2)[:, None]) + o * depth / 2 + DOWN * z * height; pc.ribbon(q, unit(q - (p + o * depth / 2 + DOWN * z * height)), w, 0.004, 0.003, "strap", mat="leather2", closed=True, tag="seam")
    T, X = np.meshgrid(np.linspace(0, 1, 16), np.linspace(-1, 1, 15), indexing="ij"); arc = T * (depth + 0.080); over = np.minimum(arc, depth + 0.004); down = np.maximum(arc - depth - 0.004, 0); drop = down * (1 - 0.10 * np.abs(X) ** 4 * T); r = 0.004 * np.sin(np.pi * np.clip(arc / depth, 0, 1))
    P = p + s * (X * width * 0.53)[..., None] + o * (over + 0.0015 + 0.0015 * T)[..., None] + UP * (0.0035 + r - drop)[..., None]; f = Cloth("flap", P, np.dstack([X * width, arc * 2]), "leather", np.broadcast_to(w, P.shape[:2] + (NB,)).copy()); N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); f.N = N if (N * (o + UP)).sum() > 0 else -N; plate(pc, f, 0.0032)
    e = np.concatenate([P[:, 0], P[-1, 1:], P[-2::-1, -1]]); en = np.concatenate([f.N[:, 0], f.N[-1, 1:], f.N[-2::-1, -1]]); pc.ribbon(e + unit(en) * 0.0006, en, w, 0.0055, 0.0032, "strap", mat="leather2", flat=True, tag="flap_edge")
    zz = np.linspace(-0.030, -0.100, 12); q = p + o * (depth + 0.0072) + UP * zz[:, None]; lstrap(pc, q, o, w, 0.017, 0.0040, at=(0.50,), rivet=(0.08,), tip="b")


# ================================================================ waist
def waist():
    pc = Piece("f_waist_plate_tier_1"); H = bone(Hips=1.0); arch = lambda q: 0.17 * max(0.0, 1 - abs(2 * q - 1) / 0.24) ** 0.8 - 0.05 * np.exp(-((abs(2 * q - 1) - 0.30) / 0.10) ** 2)
    # --- hoops: the back half slides under the front one at the sides
    for z0, off, a, b, sh, nm in ((1.045, 0.0175, 86, 274, lambda q: 0.6 * arch(q), "back hoop"), (1.045, 0.0205, -96, 96, arch, "front hoop")):
        c = torso_grid(nm, hipR, lambda t: 0 * t + z0, lambda t: 0 * t + 1.165, lambda t, z: off - 0.0055 * sstep(1.09, 1.16, z), "steel", a, b, nv=20, nu=80); lames(pc, c, 3, 0.0, 1.0, 0.0, 1.0, 0.30, lift=0.0, step=0.0050, shape=sh, weights=H, mat="steel", nu=41, nv=8, rim=0.0055, name=nm)
        for t in ((112, 150, 210, 248) if a > 0 else (-84, -45, 45, 84)):
            q = pol(np.array([t]), np.array([1.063]), np.array([float(hipR(t, 1.063)) + off + 0.0055]))[0]; rivets(pc, [q], [radial(np.array([t]))[0]], [H], 0.0040)
    at = belt(pc, z=1.170, width=0.044, thick=0.0060, off=0.0200, buckle_th=-5, buckle_size=1.05, tongue=0.0, holes=4, mat="leather", keeper=False)
    # --- tassets: five plates on each thigh, the lowest pointed
    for s in (1, -1):
        z0, z1, n = 0.775, 1.072, 5; c = skirt_grid("tasset", lambda v: s * (17 - 3 * (1 - v)), lambda v: s * (80 + 9 * (1 - v)), z0, z1, 0.0270, "steel", s, nv=30, nu=40); cusp = lambda q: 0.030 * np.exp(-((q - 0.45) / 0.07) ** 2) - 0.026 * np.sin(np.pi * min(q / 0.45, (1 - q) / 0.55, 1.0) ** 1.0) ** 2
        Hh = 0.90 / n
        if LEGS:                                                   # clear of the skirts under them
            c.P = over(c.P, 0.0065, 3.0)
        for k in reversed(range(n)):
            t1 = 1.0 - k * Hh; t0 = t1 - Hh * (1.45 if k < n - 1 else 1.0); w = c.W[int(np.clip((t0 + t1) / 2, 0, 1) * (len(c.P) - 1))].mean(0)
            lo = (lambda q: t0 + cusp(q)) if k < n - 1 else (lambda q: 0.10 - 0.10 * peak(q, 1.1)); ap(pc, c, lo, lambda q: min(1.0, t1 + (cusp(q) if k else 0)), 0.0, 1.0, 0.0, w, tilt=0.0055, nv=10, nu=25, rim=0.0055, name=f"tasset {k}")
            for q in (0.08, 0.92):
                f, u = (max(t0, 0.08) + 0.035) * (len(c.P) - 1), q * 39; nn = unit(c.at(f, u, outward(c))); rivets(pc, [c.at(f, u) + nn * 0.0055], [nn], [w], 0.0042)
        for u, e in ((0.13, 0), (0.86, 1)):                        # hanging straps from the hoop to the top plate
            q = np.linspace(0, 1, 16); zz = 1.100 - 0.110 * q; th = s * (17 + 63 * u); O = pol(0 * zz + th, zz, 0 * zz + 0.05); D = radial(0 * zz + th); P = laid(pc, O, D, 0.28, 1.5); k = sstep(0.35, 0.75, q)[:, None]; wt = c.W[int(0.9 * (len(c.P) - 1))].mean(0); lstrap(pc, P, D, H * (1 - k) + wt * k, 0.020, 0.0042, at=(0.52,), rivet=(0.10,), tip="b")
    # --- loose end of the belt over the middle, metal tip
    zz = np.linspace(1.186, 0.905, 30); th = 0 * zz + 8.0; O = pol(th, zz, 0 * zz + 0.04); D = radial(th); r = drape(pc, O, D, 0.3); r = np.maximum(r + 0.04, skirtR(th, zz) + 0.024); r = gaussian_filter1d(np.maximum.accumulate(r), 2.0, mode="nearest"); P = pol(th, zz, r); k = sstep(1.13, 1.00, zz)[:, None]; W = H * (1 - k) + skirtW(th, zz, 0) * k
    lstrap(pc, P, D, W, 0.034, 0.0048, holes=(0.42, 0.53, 0.64, 0.75), tip="b"); pc.ribbon(P[-6:] + D[-6:] * 0.0022, D[-6:], W[-6:], 0.036, 0.0060, "plain", mat="steel", flat=True, tag="tip", taper=[1, 1, 1, 0.85, 0.4])
    t = np.linspace(-4, 16, 18); P = np.array([at(x, -0.006 * i / 17)[0] for i, x in enumerate(t)]); lstrap(pc, P + radial(t) * 0.002, radial(t), H, 0.036, 0.0045, holes=(0.35, 0.62), tip="b")
    # --- rings on leather loops, dark chains between front and back ring
    ends = {}
    for t in (32, 148, -32, -148):
        p, o, w = at(t); zz = np.linspace(1.196, 1.128, 14); P = laid(pc, pol(0 * zz + t, zz, 0 * zz + 0.05), radial(0 * zz + t), 0.25, 1.5); lstrap(pc, P, radial(0 * zz + t), H, 0.024, 0.0050, rivet=(0.80,)); r = laid(pc, pol(np.array([t, t, t]), np.array([1.112, 1.10, 1.085]), np.full(3, 0.05)), radial(np.full(3, float(t))), 0.25, 0.8); q = P[-1] + DOWN * 0.017; q[:2] = r[np.argmax(np.hypot(r[:, 0], r[:, 1] - cy(1.1))), :2]; q = q + o * 0.0045; pc.torus(q, o, 0.0195, 0.0030, H, seg=24, ring=8, tag="ring"); ends[t] = q
    pc.trim = "trim2"
    for s in (1, -1):
        m = 60; u = np.linspace(0, 1, m); th = s * (32 + 116 * u); za, zb = ends[s * 32][2] - 0.022, ends[s * 148][2] - 0.022; zz = za + (zb - za) * u - 0.095 * 4 * u * (1 - u) * (1 + 0.25 * np.sin(np.pi * u)); r = laid(pc, pol(th, zz, 0 * zz + 0.05), radial(th), 0.30, 2.0); O = radial(th); P = r + O * 0.0070; P[0], P[-1] = ends[s * 32] + DOWN * 0.021, ends[s * 148] + DOWN * 0.021
        P = np.column_stack([gaussian_filter1d(P[:, i], 1.2, mode="nearest") for i in range(3)]); k = (sstep(1.09, 1.02, zz) * sstep(0.0, 0.30, u) * sstep(1.0, 0.70, u))[:, None]; k = 0.6 * k; W = H * (1 - k) + skirtW(th, np.minimum(zz, 1.00), s) * k; pc.chain(P, O, W, 0.0098, 0.0029)
    pc.trim = "trim"
    p, o, w = at(-93, -0.030); box_pouch(pc, p + o * 0.022, o, H)
    for d in (-9, 9):
        t = -93 + d; zz = np.linspace(1.197, 1.128, 12); P = laid(pc, pol(0 * zz + t, zz, 0 * zz + 0.05), radial(0 * zz + t), 0.26, 2.0); lstrap(pc, P, radial(0 * zz + t), H, 0.017, 0.0042)
    return pc


# ================================================================ hands
def hands(s):
    pc = Piece("f_hands_plate_tier_1" + (".L" if s > 0 else ".R")); fore, hand = B1(s, "ForeArm"), B1(s, "Hand")
    skin_layer(pc, "leather", lambda V: V[:, 0] * s > 0.60, [((s * 0.618, 0, 0), (-s, 0, 0))], lift=0.0042, smooth=2, tag="glove")
    c = limb_grid("cuff", "arm", s, 0.512, 0.706, 0.0, "steel", nv=26, nu=64); v = lambda x: (x - 0.512) / 0.194
    inner = ap(pc, c, v(0.516), v(0.690), 82 / 360, 278 / 360, 0.0125, fore, flare=0.012, lip=0.002, nv=20, nu=25, rim=0.0055, name="cuff under")
    outer = ap(pc, c, lambda q: v(0.514), lambda q: v(0.694 + 0.008 * peak(q)), -100 / 360, 100 / 360, 0.0160, fore, flare=0.014, lip=0.0025, ridge=0.003, nv=20, nu=29, rim=0.0060, name="cuff")
    for x in np.linspace(0.535, 0.680, 5):                         # row of rivets along both seams
        for a in (-93, 93):
            f, u = v(x) * (len(c.P) - 1), a / 360 * c.P.shape[1]; n = unit(c.at(f, u, outward(c))); fl = 0.014 * (1 - v(x)) ** 3; rivets(pc, [c.at(f, u) + n * (0.0172 + fl)], [n], [fore], 0.0034)
    for x, wd in ((0.566, 0.020), (0.630, 0.018)):
        arm_strap(pc, s, x, 88, 272, fore, wd, at=(0.25,), rivet=(0.06, 0.94))
    # --- plates on the back of the hand: a grid rayed on the hand itself, without the thumb
    kn = J(s, "HandMiddle1"); wr = J(s, "Hand"); nx, na = 14, 21; xs = np.linspace(kn[0] * s + 0.012, wr[0] * s - 0.016, nx); an = np.radians(np.linspace(-68, 62, na)); R = np.full((nx, na), np.nan); C = np.array([wr + (kn - wr) * ((x - wr[0] * s) / (kn[0] * s - wr[0] * s)) for x in xs]); C[:, 0] = s * xs; C[:, 2] -= 0.018
    for i in range(nx):
        for j, a in enumerate(an):
            d = np.array([0, -np.sin(a), np.cos(a)]); h = body.ray(body.bvh, C[i] + d * 0.075, -d, 0.075); R[i, j] = np.nan if h is None else (h - C[i]) @ d
    R = np.where(np.isfinite(R), R, np.nanmedian(R)); R = np.maximum(gaussian_filter(np.minimum(R, np.median(R, 0)[None] + 0.012), (2.0, 2.0), mode="nearest"), np.minimum(R, np.median(R, 0)[None] + 0.012)); R = gaussian_filter(R, 1.0, mode="nearest"); D = np.stack([0 * an, -np.sin(an), np.cos(an)], -1); P = C[:, None] + D[None] * R[..., None]
    g = Cloth("handback", P, np.dstack([np.broadcast_to(an * 0.05, R.shape), np.broadcast_to(xs[:, None], R.shape)]) * 2, "steel", np.broadcast_to(hand, (nx, na, NB)).copy())
    ap(pc, g, 0.16, 1.0, lambda t: 0.10 * (1 - t), lambda t: 1 - 0.10 * (1 - t), 0.0085, hand, ridge=0.002, nv=12, nu=19, rim=0.0045, thick=0.003, name="hand plate")
    ap(pc, g, lambda q: 0.0 + 0.05 * abs(2 * q - 1), 0.30, 0.02, 0.98, 0.0120, hand, bulge=0.003, nv=8, nu=19, rim=0.0045, thick=0.003, name="knuckle plate")
    for q in (0.08, 0.92):
        for f in (0.12, 0.42, 0.62, 0.82):
            fv, fu = f * (nx - 1), (0.5 + (q - 0.5) * 0.92) * (na - 1); n = unit(g.at(fv, fu, outward(g))); rivets(pc, [g.at(fv, fu) + n * (0.0125 if f < 0.3 else 0.0092)], [n], [hand], 0.0028)
    return pc


# ================================================================ legs
def legs():
    pc = Piece("f_legs_plate_tier_1"); ex = run_extra(0.006)
    def folds(V, N):                                               # loose padded cloth: creases above and behind the knee, thin under the greaves
        z = V[:, 2]; bk = np.clip(N[:, 1], 0, 1); a = np.arctan2(V[:, 1] + 0.05, np.abs(V[:, 0]) - 0.12); k = sstep(0.84, 0.74, z) * sstep(0.50, 0.56, z)
        return ex(V, N) + 0.008 * np.exp(-((np.abs(V[:, 0]) - 0.019) ** 2 + (V[:, 1] + 0.0871) ** 2 + (V[:, 2] - 0.8846) ** 2) / (2 * 0.022 ** 2)) + k * bk * (0.0030 + 0.0045 * (0.5 + 0.5 * np.sin(z * 2 * np.pi / 0.058 + 1.3 * np.sin(a * 1.5) + a))) - 0.0022 * sstep(0.52, 0.47, z)
    tr = skin_layer(pc, "bluecloth", lambda V: (V[:, 2] > 0.10) & (V[:, 2] < 1.22) & (body.arm_w < 0.02), [((0, 0, 1.150), (0, 0, 1)), ((0, 0, 0.150), (0, 0, -1))], lift=0.006, smooth=4, extra=folds, uv=leg_uv, tag="trousers", smooth_where=lambda V: 1 - 0.9 * np.exp(-((np.abs(V[:, 0]) - 0.019) ** 2 + (V[:, 1] + 0.0871) ** 2 + (V[:, 2] - 0.8846) ** 2) / (2 * 0.030 ** 2))); edge_rib(pc, tr, lambda c: c[2] < 0.3, 0.012, 0.0040, "linen", n=60)
    for s in (1, -1):
        thigh_knee(pc, s)
    # --- ragged skirt and the shorter quilted one over it: a half for each leg, open in front, slit behind
    def sheet(c, k):
        z0, h = ((0.62, 0.56), (0.86, 0.32))[k]; c.UV = np.dstack([np.radians(c.th) * 0.20 + 0.5 * (k == 1), 0.5 * k + 0.5 * np.clip((c.z - z0) / h, 0.004, 0.99)]); return c
    LEGS.append(pc)
    for k in (0, 1):                                               # laid by hand over the plates and cloths under them: all follow the same thigh, so no solving is needed
        for s in (1, -1):
            if k == 0:
                c = panel("rag" + str(s), lambda z: s * np.interp(z, [0.66, 0.90, 1.05], [13.0, 7.0, 3.5]), lambda z: s * (180 - 0.8 * sstep(0.95, 0.70, z)), lambda a: 0.742 + 0.010 * np.sin(9 * a + s) - 0.014 * sstep(0.25, 0.0, a), s, 0.004, (0, 0), rows=60, ztop=1.110, mat="skirts", seg=8)
                c.P = over(c.P, 0.0080, 2.0); sheet(c, 0); pc.cloth(c); ragged_hem(pc, c, "hem", depth=0.058, step=0.009, tear=0.052, seed=5 + s)
            else:
                c = panel("quilted" + str(s), lambda z: s * np.interp(z, [0.88, 1.05], [12.0, 6.0]), lambda z: s * (180 + 0 * z), lambda a: 0.893 + 0 * a, s, 0.0110, (0, 0), rows=44, ztop=1.137, mat="skirts", seg=8); c.P = over(c.P, 0.0045, 2.0); sheet(c, 1); pc.cloth(c)
                for w in ("hem", "e0", "top"):
                    e, n, W_, *_ = edge_of(c, w); e, n, W_ = resample(e, 26 if w == "e0" else 90, n, W_); pc.ribbon(e + unit(n) * 0.0008, unit(n), W_, 0.0115 if w != "top" else 0.013, 0.0055, "strap", mat="linen", flat=True, tag="binding")
    return pc


def leg_strap(pc, s, z, a0, a1, w, width, n=44, far=0.05, **k):
    """strap round one leg (0 front, 90 outside, 180 back, 270 inside), lying on what is there"""
    c = LEGC[s](z); a = np.radians(np.linspace(a0, a1, n)); D = np.column_stack([s * np.sin(a), -np.cos(a), 0 * a]); O = np.broadcast_to([c[0], c[1], z], D.shape); P = laid(pc, O + D * 0.03, D, 0.03 + far, 2.0); lstrap(pc, P, D, w, width, 0.0042, **k)


def leg_mid(s):
    r = leg_ring(s); zs = np.arange(0.15, 0.88, 0.04); ph = np.arange(0, 360, 30.0); Z, PH = np.meshgrid(zs, ph, indexing="ij"); C = r(Z, PH, 0.0).mean(1); return lambda z: np.array([np.interp(z, zs, C[:, 0]), np.interp(z, zs, C[:, 1])])


LEGS = []


def over(P, gap, soft):
    """push a grid round the hips out until it lies gap over everything in the legs piece"""
    L = LEGS[0]
    if getattr(L, "_bn", -1) != len(L.f):
        L._bv = BVHTree.FromPolygons(np.vstack(L.v).tolist(), [tuple(f) for f in L.f]); L._bn = len(L.f)
    sh = P.shape[:2]; Q = P.reshape(-1, 3); a = angle_of(Q); D = radial(a); O = pol(a, Q[:, 2], 0 * a); r0 = np.hypot(Q[:, 0], Q[:, 1] - cy(Q[:, 2])); r = np.zeros(len(Q))
    for i in range(len(Q)):
        h = L._bv.ray_cast(Vector(O[i] + D[i] * 0.4), Vector(-D[i]), 0.4); r[i] = 0 if h[0] is None else (np.array(h[0]) - O[i]) @ D[i]
    nd = np.maximum((r + gap - r0).reshape(sh), 0); nd = np.maximum(gaussian_filter(nd, soft, mode="nearest"), nd); nd = gaussian_filter(nd, soft * 0.6, mode="nearest"); return pol(a, Q[:, 2], r0 + nd.ravel()).reshape(P.shape)


LEGC = {s: leg_mid(s) for s in (1, -1)}


def thigh_knee(pc, s):
    c = limb_grid("thigh", "leg", s, 0.455, 0.865, 0.0, "steel", nv=44, nu=64); v = lambda z: (z - 0.455) / 0.41; up, dn = B1(s, "UpLeg"), B1(s, "Leg"); d = 1 / 360; kz = CFG["knee"]
    leg_strap(pc, s, 0.722, 80, 285, up, 0.026, at=(0.14,), tip=None); leg_strap(pc, s, kz + 0.030, 84, 276, up, 0.025, at=(0.16,))
    ap(pc, c, lambda q: v(0.455 + 0.050 * (1 - peak(q, 1.0))), lambda q: v(0.560), -84 * d, 88 * d, 0.0175, dn, ridge=0.009, nv=12, nu=25, rim=0.0055, name="knee low")
    ap(pc, c, lambda q: v(0.628 + 0.012 * peak(q)), lambda q: v(0.690 + 0.014 * peak(q)), -80 * d, 92 * d, 0.0125, up, ridge=0.006, tilt=0.003, nv=9, nu=25, rim=0.0050, name="knee lame 1")
    ap(pc, c, lambda q: v(0.660 + 0.013 * peak(q)), lambda q: v(0.722 + 0.014 * peak(q)), -80 * d, 94 * d, 0.0140, up, ridge=0.006, tilt=0.003, nv=9, nu=25, rim=0.0050, name="knee lame 2")
    ap(pc, c, lambda q: v(0.692 + 0.014 * peak(q)), lambda q: v(0.850 - 0.020 * abs(2 * q - 1)), -76 * d, 98 * d, 0.0145, up, ridge=0.004, tilt=0.003, nv=17, nu=25, rim=0.0060, name="thigh plate")
    hw = lambda t: 1 - 0.20 * abs(2 * t - 1) ** 2; k = ap(pc, c, lambda q: v(kz - 0.050 - 0.034 * peak(q, 1.1)), lambda q: v(kz + 0.052 + 0.016 * peak(q)), lambda t: -84 * d * hw(t), lambda t: 90 * d * hw(t), 0.0215, up, bulge=0.018, ridge=0.010, nv=21, nu=29, rim=0.0060, name="knee cop")
    n = outward(c)
    for a in (-74, 80):
        for z in (kz - 0.032, kz + 0.034):
            f, u = v(z) * (len(c.P) - 1), a * d * c.P.shape[1]; o = unit(c.at(f, u, n)); rivets(pc, [c.at(f, u) + o * 0.0255], [o], [up], 0.0038)
    # --- slim fan plate standing beside the knee
    f, u = v(kz + 0.004) * (len(c.P) - 1), 97 * d * c.P.shape[1]; p, o = c.at(f, u), unit(c.at(f, u, n)); fw = unit(np.cross(UP, o)); g = np.linspace(-1, 1, 11); A_, B_ = np.meshgrid(g, g, indexing="ij"); P = p + o * 0.0225 + UP * (A_ * 0.062)[..., None] + fw * (B_ * 0.040)[..., None] + o * (0.016 * np.abs(A_) ** 1.5)[..., None]
    q = Cloth("fan", P, np.dstack([B_ * 0.08, A_ * 0.12]), "steel", np.broadcast_to(up, P.shape[:2] + (NB,)).copy()); rd = lambda x: 0.48 * np.sqrt(max(1 - (2 * x - 1) ** 2, 0.03)); ap(pc, q, lambda x: 0.5 - rd(x), lambda x: 0.5 + rd(x), 0.03, 0.97, 0.0, up, ridge=0.005, nv=11, nu=13, rim=0.005, name="knee fan"); rivets(pc, [p + o * 0.030], [o], [up], 0.0055)


# ================================================================ feet
def feet(s):
    pc = Piece("f_feet_plate_tier_1" + (".L" if s > 0 else ".R")); w = B1(s, "Leg"); boot(pc, s, 0.165)
    for k in (-1, -2):                                             # the shared boot stops at the floor, where the ball of the foot lies: drop the sole a little, or toes show through it
        pc.v[k] = pc.v[k] - np.array([0, 0, 0.0045]) * sstep(0.012, 0.002, pc.v[k][:, 2])[:, None]
    sabaton(pc, s, n=4, lift=0.0125, ridge=0.006, toe=0.44)
    c = limb_grid("greave", "leg", s, 0.098, 0.515, 0.0, "steel", nv=40, nu=64); v = lambda z: (z - 0.098) / 0.417; d = 1 / 360
    ap(pc, c, lambda q: v(0.102 + 0.018 * peak(q, 1.0)), lambda q: v(0.488 - 0.004 * peak(q)), 84 * d, 276 * d, 0.0085, w, flare=0.012, lip=0.005, nv=27, nu=27, rim=0.0065, name="calf plate")
    ap(pc, c, lambda q: v(0.100 + 0.034 * peak(q, 1.0)), lambda q: v(0.486 + 0.022 * peak(q, 1.1)), -98 * d, 98 * d, 0.0118, w, ridge=0.007, flare=0.014, lip=0.002, nv=29, nu=29, rim=0.0065, name="shin plate")
    leg_strap(pc, s, 0.432, 78, 282, w, 0.026, at=(0.08, 0.92)); leg_strap(pc, s, 0.190, 78, 282, w, 0.024, at=(0.09, 0.91))
    n = outward(c); f, u = v(0.470) * (len(c.P) - 1), 0.5 * c.P.shape[1]; o = unit(c.at(f, u, n)); rivets(pc, [c.at(f, u) + o * 0.0125], [o], [w], 0.0040)
    return pc


# ================================================================ head
_f = (body.V[:, 2] > 1.70) & (body.V[:, 2] < 1.88) & (np.abs(body.V[:, 0]) < 0.12); HSKIN = body.W[_f].mean(0); HSKIN = HSKIN / HSKIN.sum()      # a close helmet goes exactly with the skin of the head, which is not all Head


def slim(pc, zs, sx, front, back, zmap, gap=0.0022, w=None):
    """draw a finished helmet in to the skull, all its layers together, so that its design stays: width times sx(z), front and back of the head's middle times front(z), back(z) (each a list
    over the heights zs), heights by zmap (old, new). Afterwards nothing is nearer the skin than gap: where it is, everything at that spot moves out by the same soft amount"""
    f = lambda k, z: gaussian_filter1d(np.interp(_z, zs, k), 12, mode="nearest")[np.clip(((z - _z[0]) / 0.001).astype(int), 0, len(_z) - 1)]; _z = np.arange(1.55, 1.99, 0.001); V = np.vstack(pc.v); y0 = HEAD_Y
    x, y, z = V.T; t = sstep(0.05, -0.05, y - y0); V = np.column_stack([x * f(sx, z), y0 + (y - y0) * (f(back, z) * (1 - t) + f(front, z) * t), np.interp(z, *zmap)])
    r = unit(np.column_stack([V[:, 0], V[:, 1] - y0, 0.8 * np.maximum(V[:, 2] - (HTOP - 0.05), 0) + 1e-6])); a = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - y0))) % 360; most = 0
    for _ in range(5):
        d, n, _x = B.signed(body.bvh, V, 0.03); e = np.where(V[:, 2] > 1.655, np.maximum(gap - d, 0), 0)
        if e.max() < 0.0003:
            break
        G = np.zeros((100, 120)); np.maximum.at(G, (np.clip(((V[:, 2] - 1.58) / 0.004).round().astype(int), 0, 99), (a / 3).round().astype(int) % 120), e); G = np.maximum(maximum_filter(G, 3, mode=("nearest", "wrap")), gaussian_filter(G, 2.5, mode=("nearest", "wrap")) * 1.8); G = gaussian_filter(G, 1.0, mode=("nearest", "wrap"))
        q = map_coordinates(np.hstack([G, G[:, :1]]), [np.clip((V[:, 2] - 1.58) / 0.004, 0, 99), a / 3], order=1, mode="nearest"); V = V + r * q[:, None]; most = most + G.max()
    d = B.signed(body.bvh, V, 0.03)[0]; i = int(np.argmin(np.where(V[:, 2] > 1.655, d, 1))); pc.w = [np.broadcast_to(HSKIN, x.shape).copy() for x in pc.w]; log("slim: head weights", HSKIN[HSKIN > 0.004].round(3)); log("slim: least gap to the skin %.1f mm at %s, pushed %.1f mm" % (1000 * d[i], V[i].round(3), 1000 * most)); k = 0
    for i, v in enumerate(pc.v):
        pc.v[i] = V[k:k + len(v)]; k += len(v)


def face_liner(pc, mat, w, z0=1.665, z1=1.83, half=80, off=0.0035):
    """dark sheet close before the face, so that no skin shows through the slit"""
    zz, th = np.linspace(z0, z1, 30), np.linspace(-half, half, 45); T, Z = np.meshgrid(th, zz); R = gaussian_filter(headR(T, Z), 1.2, mode="nearest"); a = np.radians(T); P = np.stack([R * np.sin(a), HEAD_Y - R * np.cos(a), Z], -1)
    for _ in range(3):
        d, n, _x = B.signed(body.bvh, P.reshape(-1, 3), 0.03); e = np.maximum(off - d, 0).reshape(T.shape); P[..., 0] += np.sin(a) * e; P[..., 1] -= np.cos(a) * e
    pc.cloth(Cloth("liner", P, np.dstack([T / 360 * 0.6, Z]) * tile(mat), mat, np.broadcast_to(w, T.shape + (NB,)).copy()))


def head():
    pc = Piece("f_head_plate_tier_1"); W = bone(Head=1.0); shape = dict(tail=0.022, pinch=0.013, top=0.018)
    # --- collar plate round the chin, under the visor
    b = helm_grid("bevor", per([0, 45, 90, 180], [1.600, 1.607, 1.611, 1.612]), 0.0185, prow=0.020, nv=40, **shape); vb = lambda z: b.v(0, z); ap(pc, b, 0.0, vb(1.690), 0.5 - 100 / 360, 0.5 + 100 / 360, 0.0, W, flare=0.012, ridge=0.004, nv=13, nu=33, rim=0.0065, name="chin plate")
    c, o = visor_helmet(pc, slit=1.782, gap=0.015, chin=1.640, half=84, lift=0.0165, prow=0.024, crest=0.0, holes=(0, 0), hole_side=(), stud=0.0, neck=1.612, visor_shape=lambda q: 0.16 * abs(2 * q - 1) ** 1.1, liner=None, **shape)
    n = outward(c); a, bb = c.P.shape[:2]; F = lambda th, z: (c.v(th, z) * (a - 1), (0.5 + th / 360) * bb); on = lambda th, z, l: (c.at(*F(th, z)) + unit(c.at(*F(th, z), n)) * l, unit(c.at(*F(th, z), n)))
    # --- brow plate, pointed over the forehead, and the ridges of the crown
    v0 = lambda th, z: c.v(th, z); k = 74 / 360; ap(pc, c, lambda q: v0((2 * q - 1) * 74, 1.7915) + 0.002, lambda q: v0((2 * q - 1) * 74, 1.822 + 0.056 * peak(q, 1.0)), 0.5 - k, 0.5 + k, 0.0045, W, ridge=0.003, nv=13, nu=33, rim=0.0045, name="brow plate")
    HT = 1.0
    for th in (24, 50, 156, 130):
        for s in (1, -1):
            lo = 0.40 + 0.10 * (th == 24) if th < 90 else 0.30; vv = np.linspace(lo, 0.93, 26) * (a - 1); uu = np.full(26, (0.5 + s * th / 360) * bb); P, N = c.at(vv, uu), unit(c.at(vv, uu, n)); pc.ribbon(P + N * 0.0004, N, W, 0.0060, 0.0040, "plain", mat="steel", taper=[0.4, 1, 1, 0.6], tag="flute")
    comb(pc, c, 0.007, 0.024, v0=0.45, v1=0.28); comb(pc, c, 0.013, 0.0110, v0=0.47, v1=0.30)
    # --- breathing holes, open on her right side, small prick marks on her left
    ao, bo = o.P.shape[:2]
    for i in range(4):
        for j in range(3):
            for s, r in ((-1, 0.0046), (1, 0.0017)):
                fv, fu = (0.33 + 0.16 * i + 0.03 * j) * (ao - 1), (0.5 + s * (0.085 + 0.060 * j)) * (bo - 1); p, q = o.at(fv, fu), unit(o.at(fv, fu, o.N)); dot(pc, p + q * 0.0007, q, r, W)
                if s < 0:
                    pc.torus(p + q * 0.0002, q, r + 0.0004, 0.0009, W, seg=14, ring=4, tag="hole")
    # --- rivets round the neck, the buckled strap at the back, pivots
    for th in (112, 135, 158, -158, -135, -112):
        p, q = on(th, 1.640, 0.0012); rivets(pc, [p], [q], [W], 0.0042)
    t = np.linspace(155, 205, 24); P, N = zip(*[on(x if x <= 180 else x - 360, 1.690, 0.0010) for x in t]); lstrap(pc, np.array(P), np.array(N), W, 0.022, 0.0045, at=(0.42,), rivet=(0.10, 0.90), tip="ab")
    # --- round 2: all of it drawn in to the skull, narrow at the jaw, chin drawn back under the nose
    slim(pc, [1.593, 1.640, 1.700, 1.760, 1.840, 1.935], [0.72, 0.73, 0.80, 0.82, 0.83, 0.83], [0.70, 0.74, 0.80, 0.83, 0.84, 0.84], [0.76, 0.78, 0.83, 0.84, 0.84, 0.84], ([1.593, 1.640, 1.782, 1.918, 1.935], [1.627, 1.655, 1.786, 1.907, 1.920]))
    face_liner(pc, "leather2", HSKIN)
    q = skin_layer(pc, "leather2", lambda V: (V[:, 2] > 1.58) & (V[:, 2] < 1.74) & (np.abs(V[:, 0]) < 0.075), [((0, 0.085, 1.612), (0, 0.223, -0.975)), ((0, 0, 1.715), (0, 0, 1))], lift=0.0026, smooth=5, tag="lining"); edge_rib(pc, q, lambda c: c[2] < 1.66, 0.0055, 0.0040, "leather2"); return pc      # nothing bare between the smaller helmet and the mail


run("plate_tier_1", [("legs", legs), ("chest", chest), ("waist", waist), ("hands", hands), ("feet", feet), ("head", head)], ["steel", "mail", "quilt", "bluecloth", "skirts", "leather", "leather2", "linen", "trim", "trim2"])
