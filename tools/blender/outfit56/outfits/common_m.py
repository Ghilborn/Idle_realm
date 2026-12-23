"""Male common medieval outfit (Male Common 1.png): oatmeal linen tunic with neck wrap and front lacing (chest),
leather belt with hanging tongue, twisted hemp rope, leather pouch and wooden spoon (waist),
coarse taupe-brown linen trousers (legs), short laced brown leather ankle boots (feet).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_m.py -- --fast
"""
import os
import sys

from functools import lru_cache
os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
import shapes as _S

_AT = {s: arm_tools(s) for s in (1, -1)}


@lru_cache(None)
def shell_r():
    raw = torso_shell(1.00, 1.58)
    T = np.arange(-180, 180, 3.0)
    Z = np.arange(1.00, 1.581, 0.01)
    zz, tt = np.meshgrid(Z, T, indexing="ij")
    R = raw(tt, zz)
    S = gaussian_filter(np.pad(R, ((0, 0), (14, 14)), mode="wrap"), (3.5, 4.5))[:, 14:-14]
    return ring_interp(np.maximum(S, R * 0.25 + S * 0.75), Z, T)


def garment_mesh(keep, cuts, smooth, fine=False, drop=None):
    """Extract a body region, cut clean, heavily smooth to remove muscle anatomy, and return V, N, F, W."""
    m = keep(body.V)
    T = body.T[m[body.T].any(1)]
    used = np.unique(T)
    ix = np.full(len(body.V), -1)
    ix[used] = np.arange(len(used))
    bm = _S._bm(body.V[used], ix[T])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    _S._cut(bm, cuts)
    if drop:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if drop(f.calc_center_median())], context="FACES")
    if fine:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    base = np.array([v.co for v in bm.verts])
    _S._smooth(bm, smooth)
    V, N, F = _S._out(bm)
    bm.free()
    return V, N, F, body.weights(base)


def clear_body(V, need):
    for _ in range(2):
        d, n, _q = B.signed(body.bvh, V)
        V = V + n * np.clip(need - d, 0.0, 0.04)[:, None]
    return V


def name(slot):
    return f"{SX}_{slot}_common"


# ================================================================ LEGS (relaxed loose medieval peasant trousers)
def legs():
    pc = Piece(name("legs"))
    re = run_extra(0.0075, need=0.0045, most=0.011)

    V, N, F, W = garment_mesh(
        lambda v: (v[:, 2] > 0.155) & (v[:, 2] < 1.16) & (body.arm_w < 0.02),
        cuts=[((0, 0, 1.135), (0, 0, 1)), ((0, 0, 0.172), (0, 0, -1))],
        smooth=22, fine=not FAST,
    )
    z = V[:, 2]
    sg = np.where(V[:, 0] >= 0, 1.0, -1.0)
    # Approximate leg axis (x, y) to compute radial trouser drape & eliminate quad/calf muscle-molding
    cx = sg * np.interp(z, [0.16, 0.53, 0.85, 1.14], [0.155, 0.132, 0.116, 0.105])
    cy_l = np.interp(z, [0.16, 0.53, 0.85, 1.14], [-0.025, -0.048, -0.055, -0.052])
    dx, dy = V[:, 0] - cx, V[:, 1] - cy_l
    r_leg = np.hypot(dx, dy)
    a = np.arctan2(dy, dx * sg)

    # Relaxed straight-baggy medieval trousers (generous thigh, knee, and calf ease; tapers cleanly into boot at z<0.23)
    loose = np.interp(z, [0.165, 0.205, 0.28, 0.42, 0.54, 0.72, 0.88, 1.02, 1.14],
                      [0.005, 0.009, 0.024, 0.028, 0.029, 0.026, 0.018, 0.010, 0.006])
    # Horizontal knee & boot-top fabric folds
    wrinkle = (0.0048 * np.sin(z * 56 + 1.8 * np.sin(2 * a) + 0.9 * np.cos(a)) * np.exp(-((z - 0.51) / 0.11) ** 2)
               + 0.0050 * np.sin(z * 66 + 1.6 * np.sin(a)) * np.exp(-((z - 0.28) / 0.085) ** 2)
               + 0.0024 * np.sin(5 * a + 7 * z) * sstep(0.20, 0.34, z))
    inner = np.clip(-N[:, 0] * sg, 0.0, 1.0)
    off = (loose + wrinkle) * (1.0 - 0.55 * inner * sstep(0.45, 0.85, z))
    room = (np.abs(V[:, 0]) - 0.005) / np.maximum(inner, 0.25) - 0.006
    off = np.where(inner > 0.25, np.minimum(off, np.maximum(room, 0.005)), off)
    off = np.maximum(re(V, N), np.maximum(off, 0.006))
    V = V + N * off[:, None]
    # Push out to a smooth minimum trouser radius in calf/knee/thigh so it hangs straight instead of hugging leg curves
    min_r = np.interp(z, [0.165, 0.21, 0.30, 0.52, 0.78, 0.95], [0.050, 0.060, 0.090, 0.098, 0.114, 0.114])
    mid_k = sstep(0.20, 0.30, z) * sstep(0.95, 0.82, z) * (1.0 - 0.65 * inner)
    r_new = np.where(r_leg < min_r, r_leg + (min_r - r_leg) * mid_k * 0.85, r_leg)
    scale_r = np.where(r_leg > 1e-4, r_new / r_leg, 1.0)
    V[:, 0] = cx + dx * scale_r
    V[:, 1] = cy_l + dy * scale_r
    V = clear_body(V, 0.009)

    LAYERS.append((V, F, W))
    add_round(pc, V, F, "cloth_main", W, leg_uv, 0.55, "trousers")

    # subtle stitched outer side seams along both trouser legs
    zs = np.linspace(1.06, 0.22, 48)
    for sg_i in (1, -1):
        seam_line(pc, V, F, W, zs, sg_i, "cord", 0.0042, lambda z: -0.045)

    return pc


# ================================================================ CHEST (loose medieval tunic + baggy sleeves + skirt + neck wrap + lacing)
def chest():
    pc = Piece(name("chest"))

    # ---- subtle cream undershirt peeking behind the V-slit
    skin_layer(
        pc, "wool",
        lambda V: (V[:, 2] > 1.38) & (V[:, 2] < 1.59) & (np.abs(V[:, 0]) < 0.14) & (V[:, 1] < -0.02),
        cuts=[((0, 0, 1.572), (0, 0, 1)), ((0, 0, 1.395), (0, 0, -1))],
        lift=0.0045, smooth=6, fine=False, uv=torso_uv, period=1.0, under=False, tag="undershirt",
    )

    # ---- ONE unified loose medieval tunic (torso + baggy sleeves as one seamless mesh -> zero shoulder seam clipping)
    x_wrist = 0.674
    V, N, F, W = garment_mesh(
        lambda v: (v[:, 2] > 1.10) & (v[:, 2] < 1.65) & (np.abs(v[:, 0]) < x_wrist + 0.03),
        cuts=[
            ((0, 0, 1.132), (0, 0, -1)),
            ((0, -0.04, 1.602), (0, -0.08, 1)),
            ((x_wrist, 0, 0), (1, 0, 0)),
            ((-x_wrist, 0, 0), (-1, 0, 0)),
        ],
        smooth=18, fine=not FAST,
        drop=lambda c: (c.y < -0.06 and c.z > 1.425 and abs(c.x) < 0.042 * (c.z - 1.425) / (1.585 - 1.425)),
    )
    z = V[:, 2]
    ax = np.abs(V[:, 0])
    sg_v = np.where(V[:, 0] >= 0, 1, -1)
    arm_w_v = sum(W[:, body.bi[s + b]] for s in ("Left", "Right") for b in ("Arm", "ForeArm", "Hand"))
    arm_k = sstep(0.15, 0.55, arm_w_v)
    ay = np.where(sg_v > 0, _AT[1][0](ax), _AT[-1][0](ax))
    az = np.where(sg_v > 0, _AT[1][1](ax), _AT[-1][1](ax))
    low = np.clip(-(z - az) / 0.042, 0.0, 1.0)
    ph = np.arctan2(V[:, 1] - ay, z - az)
    ease = sstep(0.24, 0.33, ax) * sstep(0.678, 0.59, ax)
    fold_ = np.sin(ax * 76 + 1.6 * np.sin(ph + sg_v) + 1.8 * np.sin(ax * 22)) * (0.55 + 0.45 * np.sin(ph + ax * 12 + sg_v))
    sleeve_off = 0.0155 + ease * (0.014 + 0.025 * low + 0.0055 * fold_ * (0.5 + 0.5 * sstep(0.30, 0.44, ax)))
    torso_off = 0.0135
    V = V + N * (torso_off * (1.0 - arm_k) + sleeve_off * arm_k)[:, None]

    # Blend torso radially to smoothed hull shell_r (completely removes pec/six-pack/spine-hollow molding)
    th = angle_of(V)
    rad = np.radians(th)
    r = np.hypot(V[:, 0], V[:, 1] - cy(z))
    blouse = 0.016 * sstep(1.13, 1.21, z) * sstep(1.42, 1.25, z)
    pleat = (0.0038 * np.sin(rad * 12 + 1.4 * np.sin(rad * 3)) * sstep(1.44, 1.15, z)
             + 0.0028 * np.sin(rad * 7 + z * 34) * sstep(1.14, 1.22, z) * sstep(1.48, 1.30, z))
    want = shell_r()(th, np.clip(z, 1.00, 1.58)) + 0.0175 + blouse + pleat
    k_torso = (1.0 - arm_k) * sstep(1.565, 1.48, z)
    r2 = np.where(want > r, r + (want - r) * k_torso, r)
    V[:, 0] = np.where(r > 1e-4, V[:, 0] * (r2 / np.maximum(r, 1e-4)), V[:, 0])
    V[:, 1] = cy(z) + np.where(r > 1e-4, (V[:, 1] - cy(z)) * (r2 / np.maximum(r, 1e-4)), V[:, 1] - cy(z))
    V = clear_body(V, 0.011)
    add_round(pc, V, F, "linen", W, lambda q: np.where((np.abs(q[:, 0]) > 0.19)[:, None], arm_uv(q), torso_uv(q)),
              np.where(np.abs(V[:, 0]) > 0.19, 0.28, 1.0), "tunic_top")

    for sg in (1, -1):
        # neat hemmed cuff edge on the linen sleeve end
        cuff_hem = limb_grid(f"sleeve_hem_{sg}", "arm", sg, 0.658, 0.676, 0.013, "linen", nv=6, nu=44, margin=0.005)
        CLOTHS.append((pc, cuff_hem, lambda p, c=cuff_hem: p.ribbon(c.P[-1], outward(c)[-1], c.W[-1], 0.007, 0.0038, "plain", mat="linen", closed=True, tag="cuff_hem")))
        # pale cream undershirt cuff peeking ~2 cm past sleeve end
        cuff = limb_grid(f"undercuff_{sg}", "arm", sg, 0.660, 0.696, 0.0072, "wool", nv=8, nu=44, margin=0.004)
        CLOTHS.append((pc, cuff, None))

    # ---- tunic lower skirt (waist z=1.18 down to mid-upper thigh z=0.77, with neat short side vents at +-90 deg)
    nu = 120 if not FAST else 64
    nv = 40 if not FAST else 22

    def tunic_skirt(nm, th0, th1):
        V, A = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij")
        zbot = 0.768
        ztop = 1.180
        Z = zbot + (ztop - zbot) * V
        # crisp short side vent below z = 0.855 (keeps grey underwear hidden even when chest is worn alone)
        slit = 2.2 * sstep(0.858, 0.768, Z)
        a0 = th0 + slit
        a1 = th1 - slit
        T = a0 + (a1 - a0) * A

        r_base = skirtR(T, Z)
        flare = np.interp(Z, [0.768, 0.88, 1.00, 1.10, 1.18], [0.029, 0.026, 0.021, 0.015, 0.010])
        rad = np.radians(T)
        # natural vertical drapery folds gathered from the belt down to the hem
        folds = (0.0062 * sstep(1.16, 0.79, Z)
                 * (0.62 * np.sin(10 * rad + 0.5 * np.sin(3 * rad + 2.2 * Z))
                    + 0.38 * np.sin(16 * rad - 3.2 * Z)))
        P = pol(T, Z, r_base + flare + folds)
        W = skirtW(T, Z, 0)
        UV = np.dstack([np.radians(T) * 0.18 * tile("linen"), Z * tile("linen")])
        c = Cloth(nm, P, UV, "linen", W, margin=0.014, weight_fix=0.55, pin_curve=sstep(1.18, 1.05, Z[:, nu // 2]))
        c.on_layers = 0.010
        c.sigma = 4.0
        return c

    def hem_trim(p, c):
        # folded linen hem along bottom edge so the tunic hem has realistic medieval cloth thickness
        n = c.normals(out_pol)
        p.ribbon(c.P[0] + unit(n[0]) * 0.0008, n[0], c.W[0], 0.010, 0.0042, "plain", mat="linen", tag="tunic_hem")
        # subtle hem along the short side slits
        slit_rows = int(0.28 * c.P.shape[0])
        for j in (0, -1):
            p.ribbon(c.P[:slit_rows, j] + unit(n[:slit_rows, j]) * 0.0006, n[:slit_rows, j], c.W[:slit_rows, j], 0.007, 0.0035, "plain", mat="linen", tag="slit_hem")

    sk_f = tunic_skirt("tunic_skirt_f", -90.0, 90.0)
    sk_b = tunic_skirt("tunic_skirt_b", 90.0, 270.0)
    CLOTHS.append((pc, sk_f, lambda p, c=sk_f: hem_trim(p, c)))
    CLOTHS.append((pc, sk_b, lambda p, c=sk_b: hem_trim(p, c)))

    # ---- coiled neck wrap / scarf (light cream-oatmeal linen, seated snugly on collar all round, zero gap in back)
    s_nu = 128 if not FAST else 68
    s_nv = 32 if not FAST else 18
    a = np.arange(s_nu) / s_nu * 2 * np.pi
    SV, SA = np.meshgrid(np.linspace(0, 1, s_nv), a, indexing="ij")
    # Seated lower onto back collar/nape (z_lo=1.542) and front collarbone so there is zero gap from the side
    z_lo = 1.545 - 0.008 * np.cos(SA)
    z_hi = 1.630 - 0.006 * np.cos(SA)
    SZ = z_lo + (z_hi - z_lo) * SV
    # Snug in back (0.077), fuller in front (0.088), gently widening at base onto the shoulders
    r_neck = np.where(np.cos(SA) > 0, 0.088, 0.077) + 0.010 * (1.0 - SV) ** 1.4
    # 3 distinct overlapping soft linen coils
    roll = 0.0095 * np.sin(np.pi * SV) * (1.0 + 0.55 * pipe(2 * np.pi * (SV * 3.1 + 0.22 * np.sin(SA + 0.5)), 0.05))
    SR = r_neck + roll
    SP = np.stack([SR * np.sin(SA), -0.036 - SR * np.cos(SA), SZ], -1)
    for _ in range(3):
        d, n, _q = B.signed(body.bvh, SP.reshape(-1, 3))
        SP = SP + (n * np.clip(0.011 - d, 0, 0.03)[:, None]).reshape(SP.shape)
        SP = smooth_grid(SP, 2, wrap=True)
    SW = smooth_grid(body.weights(SP.reshape(-1, 3)).reshape(s_nv, s_nu, NB), 6, wrap=True)
    keep_neck = np.zeros(NB)
    keep_neck[[body.bi[b] for b in ("Neck", "Spine2", "Head")]] = 1.0
    SW = SW * keep_neck + 1e-6 * bone(Neck=0.6, Spine2=0.4)
    SW = SW / SW.sum(2, keepdims=True)
    SUV = np.dstack([np.broadcast_to(np.arange(s_nu + 1) / s_nu * 2.4, (s_nv, s_nu + 1)),
                     np.broadcast_to(np.linspace(0, 1, s_nv)[:, None] * 0.50, (s_nv, s_nu + 1))])
    scarf = Cloth("neck_scarf", SP, SUV, "wool", SW, wrap=True, margin=0.009, weight_fix=0.0)
    scarf.sigma = 4.0
    CLOTHS.append((pc, scarf, None))

    # ---- front neckline hemmed facing + criss-cross lacing + short hanging cord ends
    def laces(p):
        F_ = np.array([0.0, -1.0, 0.0])

        def on_chest(x, z, lift=0.022):
            th_c = np.degrees(np.arctan2(x, 0.16))
            r_c = float(shell_r()(th_c, np.clip(z, 1.00, 1.58))) + lift
            return np.array([x, float(cy(z)) - np.sqrt(max(r_c ** 2 - x ** 2, 0.002)), z])

        # stitched linen V-facing outlining the neck slit
        for sg in (1, -1):
            u = np.linspace(0, 1, 12)
            L_edge = np.array([on_chest(sg * (0.006 + 0.032 * t), 1.425 + 0.125 * t, 0.0185) for t in u])
            L_edge[:, 1] = gaussian_filter1d(L_edge[:, 1], 1.2, mode="nearest")
            p.ribbon(L_edge, F_, body.weights(L_edge), 0.010, 0.0038, "plain", mat="linen", tag="neck_facing")

        # 3 pairs of eyelets along the V-slit (z 1.465 to 1.525)
        zs = [1.525, 1.495, 1.465]
        hws = [0.028, 0.021, 0.014]
        pts_l = [on_chest(hw, z, 0.021) for hw, z in zip(hws, zs)]
        pts_r = [on_chest(-hw, z, 0.021) for hw, z in zip(hws, zs)]
        for pt in pts_l + pts_r:
            p.torus(pt, F_, 0.0032, 0.0010, body.weights(pt[None])[0], seg=10, ring=4, tag="eyelet")

        # criss-cross cords between eyelets
        pairs = [
            (pts_l[0], pts_r[1]), (pts_r[0], pts_l[1]),
            (pts_l[1], pts_r[2]), (pts_r[1], pts_l[2]),
            (pts_l[2], pts_r[2]),
        ]
        for a_, b_ in pairs:
            u = np.linspace(0, 1, 8)[:, None]
            L = a_ * (1 - u) + b_ * u + F_ * (0.0028 * np.sin(np.pi * u))
            p.ribbon(L, F_, body.weights(L), 0.0036, 0.0032, "cord", seg=6, tag="lace")

        # two short hanging cord ends from top/sides of the lacing
        for sg, ln in ((1, 0.088), (-1, 0.080)):
            u = np.linspace(0, 1, 12)
            L = np.array([on_chest(sg * (0.029 + 0.004 * np.sin(t * 2.5)), 1.525 - ln * t, 0.0225) for t in u])
            L[:, 1] = gaussian_filter1d(L[:, 1], 1.2, mode="nearest")
            w = body.weights(L)
            p.ribbon(L, F_, w, 0.0036, 0.0032, "cord", seg=6, tag="lace")
            p.bead(L[-1] + DOWN * 0.003, DOWN, 0.0044, 0.0058, w[-1], "cord", seg=8, rows=5, tag="lace_knot")

    pc.after = laces
    return pc


# ================================================================ WAIST (belt + rope + pouch + wooden spoon)
def waist():
    pc = Piece(name("waist"))

    # ---- worn brown leather belt at natural waist/upper hip (z = 1.125)
    # clear=0.044 keeps the hanging belt tongue cleanly in front of the tunic skirt from buckle to tip
    at = belt(
        pc, z=1.125, width=0.040, thick=0.0052, off=0.035,
        row="strap", mat="trim",
        buckle_th=-4.0, buckle_size=1.12,
        tongue=0.235, tongue_th=4.5,
        holes=5, keeper=True, tip=False, clear=0.050,
    )

    # ---- twisted hemp rope wrapped directly below the leather belt
    n_rope = 144 if not FAST else 90
    T = np.linspace(-180, 180, n_rope, endpoint=False)
    Z_rope = 1.094 - 0.006 * np.cos(np.radians(T - 20))
    r_rope = hipR(T, Z_rope) + 0.0365
    r_rope = gaussian_filter1d(r_rope, 2.0, mode="wrap")
    W_rope = hipW(T, np.clip(Z_rope, WZ[0], WZ[-1]))
    pc.ribbon(pol(T, Z_rope, r_rope), radial(T), W_rope, 0.0145, 0.0135, "rope", mat="straw", seg=8, closed=True, tag="rope_belt")

    # rope knot at front-left (theta = 20 deg) + two hanging knotted rope ends
    kn_th = 20.0
    kn_z = 1.088
    kn_r = float(hipR(np.array(kn_th), np.array(kn_z))) + 0.038
    kn_p = pol(np.array(kn_th), np.array(kn_z), np.array(kn_r))
    kn_o = radial(np.array(kn_th))
    kn_w = hipW(np.array(kn_th), np.array(kn_z))
    knot_prof = smooth_prof([(0.0, 0.001), (0.004, 0.011), (0.013, 0.015), (0.022, 0.011), (0.026, 0.001)], 10)
    lathe(pc, kn_p - kn_o * 0.008, kn_o, knot_prof, kn_w, "straw", seg=12, tag="rope_knot")

    for dth, length in ((-2.5, 0.175), (3.5, 0.145)):
        zz = np.linspace(kn_z - 0.005, kn_z - length, 18)
        tt = kn_th + dth + 1.5 * np.sin(np.linspace(0, 2.2, 18))
        rr = np.maximum(skirtR(tt, zz) + 0.044, kn_r - 0.002)
        rr = gaussian_filter1d(rr, 1.5, mode="nearest")
        qq = pol(tt, zz, rr)
        oo = radial(tt)
        k = sstep(kn_z, kn_z - 0.08, zz)[:, None]
        ww = kn_w * (1 - k) + skirtW(tt, zz, 1) * k
        pc.ribbon(qq, oo, ww, 0.011, 0.010, "rope", mat="straw", seg=7, tag="rope_tail")
        end_prof = smooth_prof([(0.0, 0.001), (0.003, 0.008), (0.009, 0.0095), (0.015, 0.007), (0.018, 0.001)], 8)
        lathe(pc, qq[-1], DOWN, end_prof, ww[-1], "straw", seg=10, tag="rope_knot")

    # ---- leather satchel pouch on his right hip (theta = -66 deg)
    p_th = -66.0
    bp, bo, bw = at(p_th, -0.022)
    pw = 0.55 * bw + 0.45 * skirtW(np.array(p_th), np.array(0.95), -1)
    pouch(pc, bp + bo * 0.004, bo, pw, width=0.105, height=0.118, depth=0.048, mat="leather", flap_mat="leather")
    s_vec = np.cross(UP, bo)
    r_loop = np.linspace(-1, 1, 8)
    for xoff in (-0.028, 0.028):
        q = at(p_th, 0.0)[0] + s_vec * xoff + UP * (-0.028 * r_loop)[:, None] + bo * (0.0055 + 0.002 * (1 - r_loop ** 2))[:, None]
        strap(pc, q, np.broadcast_to(bo, (8, 3)), np.broadcast_to(pw, (8, NB)), 0.013, 0.0032)
    tog_c = bp + bo * 0.056 + DOWN * 0.068
    pc.ribbon(
        np.array([tog_c - s_vec * 0.014, tog_c, tog_c + s_vec * 0.014]),
        bo, pw, 0.0075, 0.0075, "plain", mat="bone", seg=8, taper=[0.6, 1.0, 0.6], tag="toggle",
    )

    # ---- carved wooden spoon hanging on his left front (theta = 36 deg)
    sp_th = 36.0
    sp_p, sp_o, sp_bw = at(sp_th, 0.0)
    sp_w = 0.50 * sp_bw + 0.50 * skirtW(np.array(sp_th), np.array(0.94), 1)
    q_lp = sp_p + UP * (-0.028 * r_loop)[:, None] + sp_o * (0.006 + 0.002 * (1 - r_loop ** 2))[:, None]
    strap(pc, q_lp, np.broadcast_to(sp_o, (8, 3)), np.broadcast_to(sp_w, (8, NB)), 0.014, 0.0032)
    h_top = sp_p + sp_o * 0.012 + DOWN * 0.010
    h_pts = np.array([h_top + DOWN * t * 0.135 + sp_o * (0.010 * t) for t in np.linspace(0, 1, 10)])
    pc.ribbon(h_pts, sp_o, sp_w, 0.012, 0.007, "plain", mat="wood", seg=8, taper=[0.75, 0.85, 0.9, 1.0, 1.0, 0.95, 0.9, 0.85, 0.8, 0.75], tag="spoon_handle")
    bowl_top = h_pts[-1]
    bowl_prof = smooth_prof([
        (0.000, 0.004),
        (0.012, 0.014),
        (0.032, 0.022),
        (0.052, 0.019),
        (0.064, 0.009),
        (0.068, 0.001),
    ], 14)
    lathe(pc, bowl_top, DOWN, bowl_prof, sp_w, "wood", seg=16, squash=0.45, out=sp_o, tag="spoon_bowl")

    return pc


# ================================================================ FEET (short laced brown ankle boots)
def feet(sg):
    pc = Piece(name("feet") + (".L" if sg > 0 else ".R"))

    def boot_extra(V, N):
        # ankle leather creases + heel/sole clearance (eliminates Running/Walking LeftFoot heel/arch clipping)
        # + gentle top collar flare so trouser cuffs tuck cleanly inside
        crease = (
            0.0028 * sstep(0.08, 0.12, V[:, 2]) * sstep(0.195, 0.155, V[:, 2])
            * (1.0 + 0.75 * np.sin(V[:, 2] * 112 + 1.6 * np.sin(2 * np.arctan2(V[:, 1], V[:, 0] - sg * 0.156))))
        )
        heel_clear = 0.0075 * sstep(0.060, 0.012, V[:, 2]) * sstep(-0.14, -0.02, V[:, 1])
        toe_clear = 0.0040 * sstep(-0.15, -0.20, V[:, 1]) * sstep(0.08, 0.025, V[:, 2])
        collar_flare = 0.0048 * sstep(0.155, 0.195, V[:, 2])
        return crease + heel_clear + toe_clear + collar_flare

    boot(pc, sg, ztop=0.195, mat="leather", sole_mat="leather2", lift=0.0112, close=0.018, extra=boot_extra)

    # stitched leather top collar trim around the boot opening (z = 0.193)
    ring = leg_ring(sg)
    nu_c = 48
    ph = np.arange(nu_c) / nu_c * 360.0
    collar_pts = ring(np.full((1, nu_c), 0.193), ph[None], 0.0165)[0]
    collar_out = unit(np.column_stack([sg * np.sin(np.radians(ph)), -np.cos(np.radians(ph)), np.zeros(nu_c)]))
    pc.ribbon(collar_pts, collar_out, body.weights(collar_pts), 0.009, 0.0042, "strap", closed=True, flat=True, tag="boot_collar")

    # front criss-cross boot laces + eyelets over instep/ankle (z = 0.105 to 0.174)
    zs = [0.105, 0.128, 0.151, 0.174]
    ang = 17.0
    pts_a = [ring(np.array([[z]]), np.array([[ang]]), 0.0155)[0, 0] for z in zs]
    pts_b = [ring(np.array([[z]]), np.array([[-ang]]), 0.0155)[0, 0] for z in zs]
    fwd = np.array([0.0, -1.0, 0.15])
    for pt in pts_a + pts_b:
        pc.torus(pt, fwd, 0.0028, 0.0009, body.weights(pt[None])[0], seg=8, ring=4, tag="boot_eyelet")
    for i in range(len(zs) - 1):
        for p0, p1 in ((pts_a[i], pts_b[i + 1]), (pts_b[i], pts_a[i + 1])):
            u = np.linspace(0, 1, 6)[:, None]
            L = p0 * (1 - u) + p1 * u + unit(fwd) * (0.0024 * np.sin(np.pi * u))
            pc.ribbon(L, fwd, body.weights(L), 0.0038, 0.0032, "cord", seg=5, tag="boot_lace")
    top_mid = 0.5 * (pts_a[-1] + pts_b[-1]) + unit(fwd) * 0.0035
    w_top = body.weights(top_mid[None])[0]
    pc.bead(top_mid, fwd, 0.0052, 0.0052, w_top, "cord", seg=8, rows=5, tag="boot_knot")
    for sgn in (-1, 1):
        u = np.linspace(0, 1, 7)
        L = np.column_stack([
            top_mid[0] + sgn * (0.004 + 0.022 * u),
            top_mid[1] - 0.004 - 0.006 * np.sin(np.pi * u),
            top_mid[2] - 0.028 * u ** 1.3,
        ])
        pc.ribbon(L, fwd, np.broadcast_to(w_top, (7, NB)), 0.0034, 0.0030, "cord", seg=5, tag="boot_lace")

    return pc


run(
    "common",
    [("legs", legs), ("chest", chest), ("waist", waist), ("feet", feet)],
    ["trim", "linen", "cloth_main", "wool", "leather", "leather2", "wood", "bone", "straw"],
)
