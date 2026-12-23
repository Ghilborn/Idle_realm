"""Male common 2 outfit (Male Common 2.png — Common Forester):
olive-green hooded cowl/mantle with jagged hem & bone toggle (back),
olive-green tunic with frayed hem & frayed over-sleeves + brown laced leather vest + riveted leather shoulder patches (chest),
double brown leather belt with canvas & leather pouches, wooden mug, rolled bedroll & tightly coiled rope (waist),
brown trousers with stitched leather knee patches (legs).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/common_2_m.py -- --fast
"""
import os
import sys

from functools import lru_cache
os.environ["OUTFIT_SEX"] = "m"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from gear import *
import shapes as _S

_AT = {s: arm_tools(s) for s in (1, -1)}
R = torso_shell(0.95, 1.56)


@lru_cache(None)
def shell_r():
    raw = torso_shell(1.00, 1.58)
    T = np.arange(-180, 180, 3.0)
    Z = np.arange(1.00, 1.581, 0.01)
    zz, tt = np.meshgrid(Z, T, indexing="ij")
    R0 = raw(tt, zz)
    S = gaussian_filter(np.pad(R0, ((0, 0), (14, 14)), mode="wrap"), (3.5, 4.5))[:, 14:-14]
    return ring_interp(np.maximum(S, R0 * 0.25 + S * 0.75), Z, T)


def garment_mesh(keep, cuts, smooth, fine=False, drop=None):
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
    return f"{SX}_{slot}_common_2"


def hide(c):
    c.hidden = True
    return c


# ================================================================ LEGS (relaxed loose brown forester trousers + leather knee patches)
def legs():
    pc = Piece(name("legs"))
    re = run_extra(0.0075, need=0.0045, most=0.011)

    V, N, F, W = garment_mesh(
        lambda v: (v[:, 2] > 0.115) & (v[:, 2] < 1.16) & (body.arm_w < 0.02),
        cuts=[((0, 0, 1.135), (0, 0, 1)), ((0, 0, 0.130), (0, 0, -1))],
        smooth=22, fine=not FAST,
    )
    z = V[:, 2]
    sg = np.where(V[:, 0] >= 0, 1.0, -1.0)
    cx = sg * np.interp(z, [0.13, 0.53, 0.85, 1.14], [0.155, 0.132, 0.116, 0.105])
    cy_l = np.interp(z, [0.13, 0.53, 0.85, 1.14], [-0.025, -0.048, -0.055, -0.052])
    dx, dy = V[:, 0] - cx, V[:, 1] - cy_l
    r_leg = np.hypot(dx, dy)
    a = np.arctan2(dy, dx * sg)

    loose = np.interp(z, [0.13, 0.20, 0.30, 0.44, 0.56, 0.74, 0.88, 1.02, 1.14],
                      [0.008, 0.014, 0.024, 0.028, 0.029, 0.026, 0.018, 0.010, 0.006])
    wrinkle = (0.0046 * np.sin(z * 56 + 1.8 * np.sin(2 * a) + 0.9 * np.cos(a)) * np.exp(-((z - 0.51) / 0.11) ** 2)
               + 0.0044 * np.sin(z * 66 + 1.6 * np.sin(a)) * np.exp(-((z - 0.25) / 0.09) ** 2)
               + 0.0024 * np.sin(5 * a + 7 * z) * sstep(0.16, 0.30, z))
    inner = np.clip(-N[:, 0] * sg, 0.0, 1.0)
    off = (loose + wrinkle) * (1.0 - 0.55 * inner * sstep(0.45, 0.85, z))
    room = (np.abs(V[:, 0]) - 0.005) / np.maximum(inner, 0.25) - 0.006
    off = np.where(inner > 0.25, np.minimum(off, np.maximum(room, 0.005)), off)
    off = np.maximum(re(V, N), np.maximum(off, 0.006))
    V = V + N * off[:, None]
    min_r = np.interp(z, [0.13, 0.22, 0.32, 0.52, 0.78, 0.95], [0.056, 0.072, 0.090, 0.098, 0.114, 0.114])
    mid_k = sstep(0.16, 0.28, z) * sstep(0.95, 0.82, z) * (1.0 - 0.65 * inner)
    r_new = np.where(r_leg < min_r, r_leg + (min_r - r_leg) * mid_k * 0.85, r_leg)
    scale_r = np.where(r_leg > 1e-4, r_new / r_leg, 1.0)
    V[:, 0] = cx + dx * scale_r
    V[:, 1] = cy_l + dy * scale_r
    V = clear_body(V, 0.009)

    LAYERS.append((V, F, W))
    add_round(pc, V, F, "cloth_main", W, leg_uv, 0.55, "trousers")

    zs = np.linspace(1.06, 0.18, 48)
    for sg_i in (1, -1):
        seam_line(pc, V, F, W, zs, sg_i, "cord", 0.0042, lambda z: -0.045)
        # soft leather knee patches seated cleanly outside the looser trousers
        lg = limb_grid(f"knee_base_{sg_i}", "leg", sg_i, 0.465, 0.595, 0.036, "leather", nv=12, nu=44)
        kp = panel_on(f"knee_patch_{sg_i}", lg, 0.08, 0.92, -0.115, 0.115, 0.0030, "leather", nv=10, nu=10)
        plate(pc, kp, 0.0024, "cord", 0.0038)

    return pc


# ================================================================ CHEST (loose olive-green forester tunic + baggy sleeves + frayed over-sleeves & hem)
def chest():
    pc = Piece(name("chest"))

    # ---- ONE unified loose olive tunic (torso + baggy sleeves as one seamless mesh)
    x_wrist = 0.676
    V, N, F, W = garment_mesh(
        lambda v: (v[:, 2] > 1.10) & (v[:, 2] < 1.65) & (np.abs(v[:, 0]) < x_wrist + 0.03),
        cuts=[
            ((0, 0, 1.132), (0, 0, -1)),
            ((0, -0.04, 1.598), (0, -0.08, 1)),
            ((x_wrist, 0, 0), (1, 0, 0)),
            ((-x_wrist, 0, 0), (-1, 0, 0)),
        ],
        smooth=18, fine=not FAST,
    )
    z = V[:, 2]
    ax = np.abs(V[:, 0])
    sg_v = np.where(V[:, 0] >= 0, 1, -1)
    arm_k = sstep(0.165, 0.255, ax)
    ay = np.where(sg_v > 0, _AT[1][0](ax), _AT[-1][0](ax))
    az = np.where(sg_v > 0, _AT[1][1](ax), _AT[-1][1](ax))
    low = np.clip(-(z - az) / 0.042, 0.0, 1.0)
    ph = np.arctan2(V[:, 1] - ay, z - az)
    ease = sstep(0.185, 0.28, ax) * sstep(0.678, 0.59, ax)
    fold_ = np.sin(ax * 74 + 1.6 * np.sin(ph + sg_v) + 1.8 * np.sin(ax * 22)) * (0.55 + 0.45 * np.sin(ph + ax * 12 + sg_v))
    sleeve_off = 0.0160 + ease * (0.014 + 0.025 * low + 0.0055 * fold_ * (0.5 + 0.5 * sstep(0.30, 0.44, ax)))
    torso_off = 0.0135
    V = V + N * (torso_off * (1.0 - arm_k) + sleeve_off * arm_k)[:, None]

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
    add_round(pc, V, F, "wool", W, lambda q: np.where((np.abs(q[:, 0]) > 0.19)[:, None], arm_uv(q), torso_uv(q)),
              np.where(np.abs(V[:, 0]) > 0.19, 0.28, 1.0), "tunic_top")

    for sg in (1, -1):
        cuff = limb_grid(f"sleeve_cuff_{sg}", "arm", sg, 0.660, 0.678, 0.013, "wool", nv=6, nu=44, margin=0.005)
        CLOTHS.append((pc, cuff, lambda p, c=cuff: p.ribbon(c.P[-1], outward(c)[-1], c.W[-1], 0.007, 0.0036, "plain", mat="wool", closed=True, tag="cuff_hem")))
        ov = limb_grid(f"oversleeve_{sg}", "arm", sg, 0.285, 0.365, 0.025, "wool", nv=8, nu=48, margin=0.006)
        CLOTHS.append((pc, ov, lambda p, c=ov, s=sg: ragged_hem(p, c, "top", depth=0.022, step=0.008, tear=0.040, seed=31 + s)))

    # ---- olive tunic lower skirt (continuous from waist z=1.18 down to z=0.79 + frayed hem)
    nu = 120 if not FAST else 64
    nv = 40 if not FAST else 22

    def tunic_skirt(nm, th0, th1):
        V, A = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij")
        zbot = 0.790
        ztop = 1.180
        Z = zbot + (ztop - zbot) * V
        slit = 2.0 * sstep(0.865, 0.790, Z)
        T = (th0 + slit) + ((th1 - slit) - (th0 + slit)) * A
        r_base = skirtR(T, Z)
        flare = np.interp(Z, [0.790, 0.88, 1.00, 1.10, 1.18], [0.028, 0.025, 0.020, 0.014, 0.009])
        rad = np.radians(T)
        folds = (0.0060 * sstep(1.16, 0.80, Z)
                 * (0.62 * np.sin(10 * rad + 0.5 * np.sin(3 * rad + 2.2 * Z))
                    + 0.38 * np.sin(16 * rad - 3.0 * Z)))
        P = pol(T, Z, r_base + flare + folds)
        W = skirtW(T, Z, 0)
        UV = np.dstack([np.radians(T) * 0.18 * tile("wool"), Z * tile("wool")])
        c = Cloth(nm, P, UV, "wool", W, margin=0.014, weight_fix=0.55, pin_curve=sstep(1.18, 1.05, Z[:, nu // 2]))
        c.on_layers = 0.010
        c.sigma = 4.0
        return c

    sk_f = tunic_skirt("tunic_skirt_f", -90.0, 90.0)
    sk_b = tunic_skirt("tunic_skirt_b", 90.0, 270.0)
    CLOTHS.append((pc, sk_f, lambda p, c=sk_f: ragged_hem(p, c, "hem", depth=0.028, step=0.010, tear=0.065, seed=11)))
    CLOTHS.append((pc, sk_b, lambda p, c=sk_b: ragged_hem(p, c, "hem", depth=0.028, step=0.010, tear=0.065, seed=17)))

    return pc


# ================================================================ BACK (olive hooded cowl / mantle with jagged hem & bone toggle)
def back():
    pc = Piece(name("back"))

    # ---- olive mantle over shoulders with jagged forester hem (clears looser green tunic)
    m = short_cape("mantle", length=0.225, th0=0.0, th1=360.0, lift=0.030, over=0.014, mat="wool",
                   folds=12, fold=0.007, flare=0.14)
    CLOTHS.append((pc, m, lambda p, c=m: ragged_hem(p, c, "hem", depth=0.060, step=0.011, tear=0.068, seed=23)))

    # ---- thick hood pushed back on the shoulders (with stitched cord edging)
    cowl(pc, back=0.22, side=0.105, front=0.055, thick=0.044, lift=0.035, wrinkles=3, mat="wool", edge="cord", edge_w=0.007)

    # ---- curved pale bone/antler toggle clasp + leather cord loop at front throat
    h = body.ray(body.bvh, np.array([-0.020, -0.35, 1.495]), np.array([0.0, 1.0, 0.0]), 0.6)
    p_clasp = np.array([-0.020, (-0.12 if h is None else h[1]) - 0.033, 1.495])
    w_clasp = bone(Spine2=1.0)
    spike(pc, p_clasp + np.array([-0.022, 0.0, 0.015]), np.array([0.75, -0.22, -0.62]), w_clasp,
          length=0.074, r=0.0072, bend=0.22, toward=DOWN, mat="bone", collar=False, blunt=0.18)
    u = np.linspace(0, 1, 8)[:, None]
    lp = p_clasp + np.array([-0.034, 0.004, 0.019]) * (1 - u) + np.array([0.012, -0.002, -0.008]) * u
    pc.ribbon(lp, np.array([0.0, -1.0, 0.0]), w_clasp, 0.0055, 0.0045, "cord", seg=6, tag="toggle_cord")

    return pc


# ================================================================ WAIST (double belt + pouches + mug + bedroll + tightly coiled rope)
def waist():
    pc = Piece(name("waist"))

    # ---- upper brown leather belt with brass buckle (z = 1.135)
    at_up = belt(
        pc, z=1.135, width=0.038, thick=0.0052, off=0.035,
        row="strap", mat="trim",
        buckle_th=-4.0, buckle_size=1.15,
        tongue=0.0, holes=5, keeper=True, tip=False,
    )

    # ---- lower brown leather belt with brass buckle & hanging tongue (z = 1.080)
    at_lo = belt(
        pc, z=1.080, width=0.034, thick=0.0050, off=0.036,
        row="strap", mat="trim",
        buckle_th=2.0, buckle_size=1.12,
        tongue=0.22, tongue_th=10.0,
        holes=5, keeper=True, tip=True, clear=0.050,
    )

    r_loop = np.linspace(-1, 1, 8)

    def add_belt_loops(at_fn, th, xoffs, w, wd=0.013):
        p0, o0, _ = at_fn(th, 0.0)
        sv = np.cross(UP, o0)
        for xo in xoffs:
            q = p0 + sv * xo + UP * (-0.028 * r_loop)[:, None] + o0 * (0.006 + 0.002 * (1 - r_loop ** 2))[:, None]
            strap(pc, q, np.broadcast_to(o0, (8, 3)), np.broadcast_to(w, (8, NB)), wd, 0.0032)

    # ---- tan canvas utility pouch on right hip (theta = -74 deg)
    p1_th = -74.0
    p1, o1, bw1 = at_lo(p1_th, -0.016)
    w1 = 0.55 * bw1 + 0.45 * skirtW(np.array(p1_th), np.array(0.93), -1)
    pouch(pc, p1 + o1 * 0.005, o1, w1, width=0.112, height=0.132, depth=0.056, mat="linen", flap_mat="linen")
    add_belt_loops(at_lo, p1_th, (-0.030, 0.030), w1)

    # ---- small brown leather pouch on front-right (theta = -36 deg)
    p2_th = -36.0
    p2, o2, bw2 = at_lo(p2_th, -0.014)
    w2 = 0.55 * bw2 + 0.45 * skirtW(np.array(p2_th), np.array(0.95), -1)
    pouch(pc, p2 + o2 * 0.005, o2, w2, width=0.070, height=0.084, depth=0.040, mat="leather2", flap_mat="leather")
    add_belt_loops(at_lo, p2_th, (-0.018, 0.018), w2, wd=0.011)

    # ---- carved wooden mug with brass band on left hip (theta = 68 deg)
    mg_th = 68.0
    mg_p, mg_o, mg_bw = at_lo(mg_th, -0.012)
    mg_w = 0.55 * mg_bw + 0.45 * skirtW(np.array(mg_th), np.array(0.94), 1)
    add_belt_loops(at_lo, mg_th, (0.0,), mg_w, wd=0.014)
    mg_c = mg_p + mg_o * 0.048 + DOWN * 0.010
    mug_ax = unit(DOWN + mg_o * 0.18)
    mug_prof = [
        (0.000, 0.036), (0.004, 0.038), (0.045, 0.036), (0.088, 0.033), (0.092, 0.028),
        (0.092, 0.001),
    ]
    lathe(pc, mg_c, mug_ax, mug_prof, mg_w, "wood", seg=18, out=mg_o, tag="mug")
    lathe(pc, mg_c, mug_ax, [(0.000, 0.031), (0.055, 0.028), (0.060, 0.001)], mg_w, "wood", seg=16, out=mg_o, tag="mug_in")
    # subtle brass hoop band around the wooden mug
    mg_s = unit(np.cross(mug_ax, mg_o))
    mg_n = unit(np.cross(mg_s, mug_ax))
    aa = np.arange(20) / 20 * 2 * np.pi
    ring_d = mg_s * np.cos(aa)[:, None] + mg_n * np.sin(aa)[:, None]
    pc.ribbon(mg_c + mug_ax * 0.024 + ring_d * 0.0385, ring_d, mg_w, 0.008, 0.0025, "plain", closed=True, flat=True, tag="mug_band")
    ht = np.linspace(0, np.pi, 10)
    h_pts = mg_c + mug_ax * (0.020 + 0.055 * np.linspace(0, 1, 10))[:, None] + mg_o * (0.035 + 0.022 * np.sin(ht))[:, None]
    pc.ribbon(h_pts, mg_o, mg_w, 0.011, 0.007, "plain", mat="wood", seg=6, tag="mug_handle")

    # ---- rolled tan canvas bedroll on left-back hip (theta = 115 deg, horizontal tangent to hip)
    br_th = 115.0
    br_p, br_o, br_bw = at_lo(br_th, -0.068)
    br_w = 0.65 * br_bw + 0.35 * skirtW(np.array(br_th), np.array(0.94), 1)
    br_axis = unit(np.cross(UP, br_o))
    br_c = br_p + br_o * 0.052
    scroll(pc, br_c, br_axis, br_w, length=0.205, r=0.046, mat="linen", ties=2, tie="strap", tie_w=0.018)
    for s_off in (-0.058, 0.058):
        top_pt = at_lo(br_th, 0.0)[0] + br_axis * s_off
        bot_pt = br_c + br_axis * s_off + UP * 0.042
        u = np.linspace(0, 1, 7)[:, None]
        q = top_pt * (1 - u) + bot_pt * u + br_o * (0.006 * np.sin(np.pi * u))
        strap(pc, q, np.broadcast_to(br_o, (7, 3)), np.broadcast_to(br_w, (7, NB)), 0.014, 0.0032)

    # ---- tightly bundled coiled hemp rope hanging on right-back hip (theta = -118 deg)
    rp_th = -118.0
    rp_p, rp_o, rp_bw = at_lo(rp_th, -0.015)
    rp_w = 0.55 * rp_bw + 0.45 * skirtW(np.array(rp_th), np.array(0.90), -1)
    add_belt_loops(at_lo, rp_th, (0.0,), rp_w, wd=0.016)
    rp_s = unit(np.cross(UP, rp_o))
    rp_c = rp_p + rp_o * 0.032 + DOWN * 0.115
    a_lp = np.linspace(0, 2 * np.pi, 32, endpoint=False)
    for k_i in range(6):
        dk = (k_i - 2.5) * 0.0078
        # narrow, pinched-at-top teardrop bundle like a real coiled rope
        rx = 0.025 + 0.003 * (k_i % 2)
        rz = 0.110 + 0.004 * (k_i % 2)
        pinch = 0.55 + 0.45 * sstep(0.95, -0.35, np.sin(a_lp))
        pts_lp = (rp_c + rp_o * (dk * 0.75) + rp_s * (np.cos(a_lp) * rx * pinch + dk * 0.35)[:, None]
                  + UP * (np.sin(a_lp) * rz)[:, None])
        pc.ribbon(pts_lp, rp_o, rp_w, 0.0115, 0.0105, "rope", mat="straw", seg=7, closed=True, tag="coiled_rope")
    # horizontal leather binding wrap pinching the top of the rope bundle
    bind_a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    bind_d = rp_s * np.cos(bind_a)[:, None] * 0.024 + rp_o * np.sin(bind_a)[:, None] * 0.026
    pc.ribbon(rp_c + UP * 0.068 + bind_d, unit(bind_d), rp_w, 0.014, 0.004, "strap", closed=True, flat=True, tag="rope_tie")

    return pc


run(
    "common_2",
    [("legs", legs), ("chest", chest), ("back", back), ("waist", waist)],
    ["trim", "wool", "cloth_main", "linen", "leather", "leather2", "wood", "bone", "straw"],
)
