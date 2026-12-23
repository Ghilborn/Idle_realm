"""Male fisherman outfit (Male Fisherman.png + female fisher net style):
weathered brown oiled-leather fisherman's slouch / sou'wester hat with 6-panel stitched crown,
stitched rain-guard brim tilted back 10 deg, knotted rope band, barbed iron fishhooks, cork lure & chin cords (head);
draped knotted fishing net over left shoulder & back with cut-mesh frayed edge, taut chest rope sling,
hitched knots & hanging tails adapted from female fisher (back).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/fisherman_m.py -- --fast
"""
import os
import sys

os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
from mathutils.kdtree import KDTree


def name(slot):
    return f"{SX}_{slot}_fisherman"


# ================================================================ helpers (from fisher.py)
class Under:
    """a finished surface layer: project points onto it, pull cords taut, sample weights"""

    def __init__(s, V, F, W):
        s.V, s.F, s.W = V, F, W
        s.bvh = B.BVHTree.FromPolygons(V.tolist(), [tuple(int(i) for i in f) for f in F])
        s.kd = KDTree(len(V))
        for i, p in enumerate(V):
            s.kd.insert(Vector(p), i)
        s.kd.balance()

    def weights(s, P, soft=2.0):
        P = np.asarray(P, float)
        q = P.reshape(-1, 3)
        w = np.array([
            np.mean([s.W[i] for _c, i, _d in s.kd.find_n(Vector(p), 5)], 0)
            for p in q
        ]).reshape(P.shape[:-1] + (NB,))
        for a in range(P.ndim - 1):
            w = gaussian_filter1d(w, soft, axis=a, mode="nearest")
        return w / w.sum(-1, keepdims=True)

    def on(s, P, lift, exact=True):
        sh = np.shape(P)
        q = np.array(P, float).reshape(-1, 3)
        lift = np.broadcast_to(lift, sh[:-1]).ravel()
        exact = np.broadcast_to(exact, sh[:-1]).ravel()
        for _ in range(2):
            d, n, _q = B.signed(s.bvh, q, 0.25)
            m = lift - d
            q = q + n * np.where(exact, m, np.maximum(m, 0))[:, None]
        d, n, _q = B.signed(s.bvh, q, 0.25)
        return q.reshape(sh), n.reshape(sh)

    def hit(s, x, z, side):
        g = 1.0 if side == "f" else -1.0
        h = s.bvh.ray_cast(Vector((x, -g, z)), Vector((0, g, 0)), 2.0)[0]
        y = (h[1] - g * 0.004) if h is not None else -0.11 * g
        return np.array([x, y, z])

    def pts(s, L):
        return np.array([s.hit(p[0], p[1], p[2]) if isinstance(p[2], str) else p for p in L], float)

    def taut(s, P, lift, it=30, closed=False):
        P = np.array(P, float)
        for _ in range(it):
            Q = P.copy()
            if closed:
                Q = 0.5 * P + 0.25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
            else:
                Q[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:])
            P, n = s.on(Q, lift(Q) if callable(lift) else lift, exact=False)
        return P, n


def spline(K, n, closed=False):
    K = np.asarray(K, float)
    K = np.vstack([K, K[:1]]) if closed else K
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1).reshape(len(K) - 1, -1).max(1))])
    q = np.linspace(0, t[-1], n + 1)[:-1] if closed else np.linspace(0, t[-1], n)
    return PchipInterpolator(t, K, axis=0)(q)


def rope(pc, P, out, W, r=0.005, row="rope", mat="trim", closed=False, seg=7, **k):
    pc.ribbon(P, out, W, 2 * r, 2 * r, row, mat, seg=seg, closed=closed, tag="rope", **k)


def knot(pc, p, out, W, r=0.010, axis=None, row="rope", mat="trim"):
    """a hitch: three turns of cord round each other"""
    o = unit(np.asarray(out, float))
    ax = np.asarray(axis if axis is not None else DOWN, float)
    a = unit(ax - (ax @ o) * o)
    b = np.cross(o, a)
    t = np.arange(18) / 18 * 2 * np.pi
    for h, tilt in ((-0.55, 0.35), (0.0, -0.45), (0.55, 0.30)):
        q = (np.asarray(p) + a * h * r
             + b * (np.cos(t) * r)[:, None]
             + o * (np.sin(t) * r * 0.85)[:, None]
             + a * (np.cos(t) * r * tilt)[:, None])
        pc.ribbon(q, unit(q - p), W, r * 0.85, r * 0.85, row, mat, seg=6, closed=True, tag="knot")


# ================================================================ HEAD (weathered fisherman's slouch / sou'wester hat)
def head():
    pc = Piece(name("head"))
    # Classic fisherman's sou'wester / bucket-slouch brim: tilted back 10 deg,
    # shorter front to show face, wider & longer rain-guard tail over sides and neck.
    brim_w = per([0, 45, 95, 145, 180], [0.074, 0.084, 0.096, 0.110, 0.120])
    c = hat(
        pc, z=1.818, crown=0.124, brim=brim_w,
        taper=0.84, flat=0.22, droop=0.72, curl=0.006, tilt=10.0,
        clear=0.018, wave=0.0085, thick=0.0048,
        mat="leather", band_row=None, ringed=False, edge="strap",
    )
    i_band = 13 if not FAST else 9
    nr, nu = c.P.shape[:2]
    w_hd = bone(Head=1.0)

    # 6-panel stitched leather crown seams running from the hatband up to the apex + crown button
    for k in range(6):
        j = int((k + 0.5) * nu / 6) % nu
        seam_p = c.P[i_band:nr - 1, j] + c.N[i_band:nr - 1, j] * 0.0012
        seam_n = c.N[i_band:nr - 1, j]
        pc.ribbon(seam_p, seam_n, w_hd, 0.0065, 0.0026, "strap", mat="trim", seg=5, flat=True, tag="crown_seam")
    apex = c.P[-1].mean(0)
    apex_n = unit(c.N[-1].mean(0))
    btn_prof = smooth_prof([(0.0, 0.001), (0.002, 0.011), (0.006, 0.010), (0.008, 0.001)], 8)
    lathe(pc, apex - apex_n * 0.001, apex_n, btn_prof, w_hd, "leather", seg=12, tag="crown_btn")

    # 2 concentric stitched leather reinforcement rings on the slouch brim (classic fisherman hat look)
    for bi in (max(2, i_band // 3), max(4, (2 * i_band) // 3)):
        pc.ribbon(c.P[bi] + c.N[bi] * 0.0010, c.N[bi], w_hd, 0.0055, 0.0020, "strap", mat="trim", seg=5, closed=True, flat=True, tag="brim_stitch")

    # Double rustic hemp rope hatband + knotted side tie with two short hanging tails
    for di, wd in ((0, 0.0135), (1, 0.0115)):
        q_rp = c.P[i_band + di] + c.N[i_band + di] * 0.0032
        pc.ribbon(q_rp, c.N[i_band + di], w_hd, wd, wd * 0.88, "rope", mat="trim", closed=True, tag="hat_rope")
    j_knot = int(0.76 * nu) % nu
    pk = c.P[i_band, j_knot] + c.N[i_band, j_knot] * 0.009
    nk = c.N[i_band, j_knot]
    sk = unit(np.cross(UP, nk))
    knot(pc, pk, nk, w_hd, 0.011, sk, row="rope", mat="trim")
    for sgn, ln in ((-1, 0.042), (1, 0.032)):
        u = np.linspace(0, 1, 7)[:, None]
        q_t = pk + sk * (sgn * 0.014 * u) + DOWN * (ln * u) + nk * (0.004 + 0.010 * u)
        rope(pc, q_t, nk, w_hd, 0.0036, row="rope", mat="trim", seg=5)

    # Proper J-shaped curved iron fishhooks tucked into front-left & front-right of the rope band
    for frac, side_s in ((0.40, -1), (0.60, 1)):
        j = int(frac * nu) % nu
        p0 = c.P[i_band + 1, j] + c.N[i_band + 1, j] * 0.009
        o0 = c.N[i_band + 1, j]
        s0 = unit(np.cross(UP, o0))
        a = np.linspace(0, np.pi * 1.15, 14)
        R_hk = 0.0105
        xs = np.concatenate([np.zeros(5), R_hk - R_hk * np.cos(a), [2 * R_hk * 0.96, 2 * R_hk * 0.88]])
        zs = np.concatenate([np.linspace(0.018, -0.012, 5), -0.012 - R_hk * np.sin(a), [-0.012 + 0.006, -0.012 + 0.012]])
        hk = p0 + s0 * (side_s * xs)[:, None] + UP * zs[:, None] + o0 * 0.004
        pc.ribbon(hk, o0, w_hd, 0.0030, 0.0030, "plain", mat="trim", seg=6, taper=[1] * 15 + [0.7, 0.2], tag="fishhook")
        pc.torus(p0 + UP * 0.020 + o0 * 0.004, s0, 0.0038, 0.0012, w_hd, seg=10, ring=5, tag="hook_eye")

    # Small wooden cork bobber/lure tucked into the front-right rope band
    j_bob = int(0.32 * nu) % nu
    pb = c.P[i_band, j_bob] + c.N[i_band, j_bob] * 0.012
    ob = c.N[i_band, j_bob]
    bob_prof = smooth_prof([(0.0, 0.001), (0.004, 0.009), (0.016, 0.010), (0.028, 0.008), (0.032, 0.001)], 10)
    lathe(pc, pb + UP * 0.018, DOWN + ob * 0.25, bob_prof, w_hd, "trim", seg=10, out=ob, tag="hat_bobber")

    # Two weathered leather chin cords hanging down beside the jaw/ears
    for sg in (1, -1):
        u = np.linspace(0, 1, 14)
        xs = sg * (0.104 + 0.010 * u)
        ys = -0.072 - 0.006 * np.sin(np.pi * u)
        zs = 1.798 - 0.195 * u
        L = np.column_stack([xs, ys, zs])
        f_neck = sstep(0.35, 0.90, u)[:, None]
        W_cord = w_hd * (1 - f_neck) + bone(Neck=0.6, Spine2=0.4) * f_neck
        pc.ribbon(L, np.array([sg, -0.3, 0.0]), W_cord, 0.0042, 0.0036, "cord", mat="trim", seg=5, tag="chin_cord")

    return pc


# ================================================================ BACK (draped fishing net adapted from female fisher)
def back():
    pc = Piece(name("back"))
    sk = Under(body.V, body.T, body.W)

    # Sample actual male left-shoulder top heights so the net drapes smoothly over shoulder & upper arm
    def sh_pt(x, y, z_fallback):
        h = body.ray(body.bvh, np.array([x, y, 1.78]), np.array([0.0, 0.0, -1.0]), 0.45)
        return (x, y, (z_fallback if h is None else float(h[2])) + 0.028)

    # Control-point pairs (inner/upper edge, outer/lower free edge) adapted from female fisher.py onto male torso/shoulder:
    # Starts on left chest -> fans wide over left shoulder & upper arm -> drapes diagonally across back to right hip.
    K = [
        ((0.115, 1.430, "f"), (0.175, 1.255, "f")),
        ((0.125, 1.470, "f"), (0.215, 1.355, "f")),
        (sh_pt(0.130, -0.078, 1.545), sh_pt(0.305, -0.078, 1.465)),
        (sh_pt(0.130, -0.022, 1.575), sh_pt(0.350, -0.022, 1.525)),
        (sh_pt(0.120,  0.035, 1.550), sh_pt(0.320,  0.032, 1.465)),
        ((0.095, 1.490, "b"), (0.215, 1.355, "b")),
        ((0.048, 1.415, "b"), (0.160, 1.275, "b")),
        ((-0.012, 1.335, "b"), (0.095, 1.210, "b")),
        ((-0.078, 1.255, "b"), (0.015, 1.178, "b")),
        ((-0.140, 1.205, "b"), (-0.072, 1.168, "b")),
        ((-0.172, -0.035, 1.192), (-0.164, -0.015, 1.168)),
    ]
    E = np.array([[sk.pts([a])[0], sk.pts([b])[0]] for a, b in K])
    n, m = (130, 34) if not FAST else (88, 22)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E.mean(1), axis=0), axis=1))])
    G = PchipInterpolator(t, E.reshape(len(E), 6), axis=0)(np.linspace(0, t[-1], n)).reshape(n, 2, 3)
    s = np.linspace(0, 1, m)[None, :, None]
    P = G[:, :1] * (1 - s) + G[:, 1:] * s

    lift_fn = lambda q: 0.034 + 0.016 * sstep(1.42, 1.16, q[..., 2])
    P, _n = sk.on(P, lift_fn(P), P[..., 0] < -0.10)
    for _ in range(12):
        P, _n = sk.on(P, lift_fn(P), False)
        Q = P.copy()
        Q[1:-1, 1:-1] = 0.4 * P[1:-1, 1:-1] + 0.15 * (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:])
        Q[1:-1, [0, -1]] = 0.5 * P[1:-1, [0, -1]] + 0.25 * (P[:-2, [0, -1]] + P[2:, [0, -1]])
        P = Q
    P, nn = sk.on(P, lift_fn(P), P[..., 0] < -0.13)
    W = sk.weights(P, 2.5)
    X = P.transpose(1, 0, 2)
    c = Cloth("net", X, np.zeros((m, n, 2)), "trim", W.transpose(1, 0, 2))
    c.N = nn.transpose(1, 0, 2)
    c.hidden = True

    # Fine knotted diamond fishing net
    net(pc, c, mesh=0.025, r=0.0019, knot=2.0, border=0.0, lift=0.0, slack=0.16, row="rope", mat="trim", seed=5)

    # Free outer edge rope + cut-mesh loose knotted ends hanging along the edge
    e, en, ew = P[:, -1], nn[:, -1], W[:, -1]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))])
    rng = np.random.default_rng(4)
    rope(pc, e, en, ew, 0.0021, row="rope", mat="trim", seg=5)
    step_fray = 0.024 if not FAST else 0.032
    for x in np.arange(0.01, L[-1] - 0.03, step_fray):
        i = int(np.argmin(np.abs(L - x)))
        d = unit(P[i, -1] - P[i, -4])
        d = unit(0.75 * d + 0.45 * DOWN * float(abs(en[i][2]) < 0.8))
        ln = rng.uniform(0.013, 0.028)
        q = e[i] + d * (np.linspace(0, 1, 5) * ln)[:, None]
        q, _x = sk.on(q, 0.014, False)
        rope(pc, q, en[i], ew[i], 0.0018, row="rope", mat="trim", seg=5)
        pc.bead(e[i], d, 0.0038, 0.0042, ew[i], "rope")
        pc.bead(q[-1], d, 0.0028, 0.0034, ew[i], "rope")

    # Continuous taut hemp rope sling looping across the front chest & along the top edge of the net
    fr = sk.pts([
        (-0.172, -0.075, 1.198),
        (-0.138, 1.210, "f"),
        (-0.062, 1.252, "f"),
        (0.015, 1.320, "f"),
        (0.072, 1.385, "f"),
        (0.115, 1.445, "f"),
    ])
    up = P[::3, 0]
    k = int(np.linalg.norm(up - fr[-1], axis=1).argmin())
    C = np.vstack([fr[:-1], up[max(k, 4):]])
    C = spline(C, 200, True)
    near = lambda q: 0.038 + 0.016 * sstep(1.42, 1.16, q[:, 2])
    C, cn = sk.on(C, near(C), C[:, 0] < -0.115)
    C, cn = sk.taut(C, near, 25, True)
    C, cn = sk.on(C, near(C), C[:, 0] < -0.13)
    wc = sk.weights(C, 2.0)
    rope(pc, C, cn, wc, 0.0056, row="rope", mat="trim", closed=True)

    # Two big hitched knots on the chest/shoulder sling + two hanging knotted rope tails
    i_sh = int(np.argmin(np.linalg.norm(C - P[8, 0], axis=1)))
    knot(pc, C[i_sh] + cn[i_sh] * 0.002, cn[i_sh], wc[i_sh], 0.013, C[(i_sh + 1) % 200] - C[i_sh], row="rope", mat="trim")
    f_idx = np.where(C[:, 1] < -0.06)[0]
    i_ch = int(f_idx[np.argmin(np.abs(C[f_idx, 0] - 0.045))])
    knot(pc, C[i_ch] + cn[i_ch] * 0.004, cn[i_ch], wc[i_ch], 0.013, C[(i_ch + 1) % 200] - C[i_ch], row="rope", mat="trim")
    for dx, ln in ((-0.007, 0.090), (0.011, 0.060)):
        u = np.linspace(0, 1, 9)[:, None]
        q = C[i_ch] + cn[i_ch] * 0.006 + np.array([dx, 0, 0]) * (0.6 + u) + DOWN * (0.008 + ln * u)
        q, _x = sk.on(q, 0.024, False)
        w = sk.weights(q, 1.5)
        rope(pc, q, cn[i_ch], w, 0.0044, row="rope", mat="trim")
        knot(pc, q[-1], cn[i_ch], w[-1], 0.0080, row="rope", mat="trim")

    return pc


run(
    "fisherman",
    [("head", head), ("back", back)],
    ["trim", "leather"],
)
