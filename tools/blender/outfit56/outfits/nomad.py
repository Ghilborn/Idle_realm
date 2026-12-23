"""Worked example: the female nomad outfit. Coin bodice with gauze sleeves (chest), hip scarf (waist), gored skirt (legs), laced
slippers (feet), coin circlet with veil (head).

  blender -b --factory-startup --python tools/blender/outfit56/outfits/nomad.py -- [--fast] [--nosolve] [--only=chest,legs]
"""
import os
import sys

os.environ["OUTFIT_TILTED"] = "1"          # its numbers were written on the leaning body; do not copy this line into a new outfit
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kit import *

ROW["silk"] = (0.62, 0.70, 0.08)       # a plain strip of the scarf sheet, for the knot's band


# ================================================================ LEGS
def legs():
    pc = Piece("f_legs_nomad")
    C = lambda *kv: (lambda z, xs=[k for k, _ in kv], ys=[v for _, v in kv]: np.interp(z, xs, ys))
    pch = lambda xs, ys: PchipInterpolator(xs, ys)
    # slit edges: closed at the hip, open below
    r_out = C((0.1, -66), (0.7, -63), (0.93, -53), (1.04, -46.5), (1.2, -46))
    r_in = C((0.1, -41), (0.7, -37), (0.93, -40), (1.04, -45.5), (1.2, -46))
    l_out = C((0.1, 64), (0.6, 62), (0.82, 50), (0.95, 43), (1.2, 42))
    l_in = C((0.1, 38), (0.6, 36), (0.82, 39), (0.95, 42), (1.2, 42.5))
    P = []
    P.append((panel("CB", C((0, 158), (0.6, 154), (1.2, 158)), C((0, 202), (0.6, 206), (1.2, 202)), lambda a: 0.16 + 0 * a, 0, -0.007, SKCELL["teal"]), None))
    P.append((panel("RB", r_out, C((0, -179.6), (0.7, -180.2), (1.0, -181.5), (1.2, -183)), lambda a: 0.135 + 0.012 * np.sin(a * 9), -1, 0.0, SKCELL["wine_a"]), "base"))
    P.append((panel("LB", l_out, C((0, 179.6), (0.7, 180.2), (1.0, 181.5), (1.2, 183)), lambda a: 0.135 + 0.012 * np.sin(a * 8 + 1), 1, 0.003, SKCELL["mix"]), "base"))
    P.append((panel("FT", C((0, -5), (1.2, -6)), l_in, lambda a: 0.128 + 0.01 * np.sin(a * 6), 1, 0.0, SKCELL["teal"], front="under"), "base"))
    P.append((panel("FR", r_in, C((0, 5), (1.2, 8)), lambda a: 0.150 + 0.014 * np.sin(a * 5 + 1), -1, 0.007, SKCELL["wine_c"], front="over"), "slit"))
    P.append((panel("OVR", lambda z: r_in(z) - 0.8, C((0, 9), (1.2, 10)), pch([0, 0.45, 1], [0.335, 0.40, 0.565]), -1, 0.015, SKCELL["plum"], rows=42, front="over"), "over"))
    P.append((panel("OVL", C((0, -1), (1.2, -2)), lambda z: l_in(z) + 1.0, pch([0, 0.4, 0.8, 1], [0.575, 0.665, 0.745, 0.80]), 1, 0.019, SKCELL["plum"], rows=36, front="over"), "over"))
    P.append((panel("OR", lambda z: r_out(z) + 0.8, C((0, -179.6), (0.7, -180.2), (1.0, -181.5), (1.2, -183)), pch([0, 0.10, 0.28, 0.52, 0.72, 1], [0.70, 0.60, 0.445, 0.60, 0.52, 0.42]), -1, 0.009, SKCELL["wine_b"], rows=42), "over"))
    P.append((panel("OL", lambda z: l_out(z) - 1.0, C((0, 179.6), (0.7, 180.2), (1.0, 181.5), (1.2, 183)), pch([0, 0.10, 0.30, 0.54, 0.74, 1], [0.80, 0.66, 0.450, 0.62, 0.52, 0.43]), 1, 0.013, SKCELL["wine_a"], rows=42), "over"))
    for c, kind in P:
        def trim(p, c=c, kind=kind):
            if kind == "over":
                edge_trim(p, c, "hem", 0.0125, 0.0045, coins=0.036)
                edge_trim(p, c, "e0" if c.name != "OVR" else "e0", 0.010, 0.004, coins=0.036 if c.name in ("OL",) else 0, span=(0, 0.93))
                if c.name == "OVL":
                    edge_trim(p, c, "e1", 0.010, 0.004, span=(0, 0.93))
            elif kind in ("base", "slit"):
                edge_trim(p, c, "hem", 0.0042, 0.0030, "rope")
                edge_trim(p, c, "e0", 0.0036, 0.0026, "rope", span=(0, 0.93))
                if c.name in ("FT",):
                    edge_trim(p, c, "e1", 0.0036, 0.0026, "rope", span=(0, 0.93))
        CLOTHS.append((pc, c, trim))
    shorts(pc, SKCELL["yoke"])
    # embroidered waistband
    nu = 150; th = np.arange(nu) / nu * 360 - 180; v = np.linspace(0, 1, 6)
    Vv, Tt = np.meshgrid(v, th, indexing="ij"); Z = 1.146 + 0.040 * Vv + 0.006 * np.cos(np.radians(Tt)) * -1
    R = hipR(Tt, Z) + 0.0115 - 0.003 * Vv
    UV = np.zeros((6, nu + 1, 2))
    wb = Cloth("waistband", pol(Tt, Z, R), UV, "skirt", hipW(Tt, Z), wrap=True, margin=0.004, weight_fix=0.7); wb.hidden = True

    def wtrim(p, c=wb):
        tiles, m = 11, 14
        for k in range(tiles):
            fu = (k + np.linspace(0, 1, m)) / tiles * nu; g = np.linspace(0, 5, 6); A, Bb = np.meshgrid(g, fu, indexing="ij")
            uv = np.dstack([0.7505 + 0.249 * (Bb / nu * tiles - k), 0.5015 + 0.122 * A / 5])
            p.cloth(Cloth("waistband", c.at(A, Bb), uv, "skirt", c.at(A, Bb, c.W)))
        n = c.normals(out_pol)
        for i in (0, -1):
            p.ribbon(c.P[i] + n[i] * 0.0005, n[i], c.W[i], 0.006, 0.004, "rope", closed=True, tag="waistband_rope")
    CLOTHS.append((pc, wb, wtrim))
    return pc


# ================================================================ WAIST
KNOT = -62.0


def waist():
    pc = Piece("f_waist_nomad")
    S = lambda xs, ys: PchipInterpolator(xs, ys)
    ztop = S([0, 0.05, 0.17, 0.30, 0.43, 0.60, 0.78, 0.93, 1.0], [1.122, 1.128, 1.146, 1.163, 1.176, 1.174, 1.163, 1.140, 1.128])
    zbot = S([0, 0.05, 0.17, 0.30, 0.43, 0.60, 0.78, 0.93, 1.0], [1.088, 1.076, 1.036, 0.998, 0.972, 0.975, 1.000, 1.050, 1.085])
    nu, nv = (260, 44) if not FAST else (130, 24)
    s = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv); V, SS = np.meshgrid(v, s, indexing="ij")
    Tt = KNOT + 360 * SS; Z = zbot(s)[None] + (ztop(s) - zbot(s))[None] * V
    tight = sstep(0, 0.10, SS) * sstep(1, 0.90, SS)
    ph = 2 * np.pi * (V * 6.2 + 0.35 * np.sin(SS * 7) + 0.18 * np.sin(SS * 17 + V * 4))
    d = (0.0014 + 0.0036 * tight) * (1 + pipe(ph, 0.03)) * sstep(-0.02, 0.10, V) * sstep(1.05, 0.93, V)
    d += 0.0025 * tight * np.sin(SS * 23 + V * 9) * sstep(0, 0.2, V)
    lay = 0.0070 + 0.0095 * sstep(1.15, 1.02, Z)
    P = pol(Tt, Z, skirtR(Tt, Z) + lay + d)
    UV = np.dstack([0.04 + 0.94 * SS, 0.004 + 0.49 * V])
    W = hipW(Tt, Z); t = sstep(0.96, 1.05, Z)[..., None]
    side = sstep(-14, 14, ((Tt + 180) % 360) - 180) if False else None
    x = P[..., 0]; f = sstep(-0.05, 0.05, x)[..., None]
    W = W * t + (skirtW(Tt, Z, 1) * f + skirtW(Tt, Z, -1) * (1 - f)) * (1 - t)
    wrap = Cloth("scarf", P, UV, "scarf", W, margin=0.012, weight_fix=0.35)

    def trim(p, c=wrap):
        n = c.normals(out_pol); nv_, nu_ = c.P.shape[:2]
        fu = np.linspace(0.012, 0.988, 170 if not FAST else 80) * (nu_ - 1)
        for fv, wd, row in ((0.0, 0.0115, "braid"), (1.0, 0.006, "rope")):
            q = c.at(np.full(len(fu), fv * (nv_ - 1)), fu); o = c.at(np.full(len(fu), fv * (nv_ - 1)), fu, n); w = c.at(np.full(len(fu), fv * (nv_ - 1)), fu, c.W)
            p.ribbon(q + unit(o) * 0.0015, o, w, wd, 0.0045, row, tag="scarf_trim")
            if fv == 0:
                a, b, e = spaced(q, 0.0265, o, w)
                for g, h, k2 in zip(a, b, e):
                    hh = unit(np.array([h[0], h[1], 0.0])); p.coin(g + hh * 0.006 + DOWN * 0.004, hh, DOWN, 0.0118, k2, RNG)
        for fv, s0, s1 in ((0.36, 0.045, 0.955), (0.66, 0.06, 0.94)):          # upper coin rows, on their own trim
            fu = np.linspace(s0, s1, 160) * (nu_ - 1); fvv = np.full(160, fv * (nv_ - 1))
            q = c.at(fvv, fu); o = c.at(fvv, fu, n); w = c.at(fvv, fu, c.W)
            o = np.column_stack([gaussian_filter1d(o[:, i], 3) for i in range(3)]); q = q + unit(o) * 0.0045
            q = np.column_stack([gaussian_filter1d(q[:, i], 2) for i in range(3)])
            p.ribbon(q, o, w, 0.0075, 0.004, "braid", tag="scarf_row")
            a, b, e = spaced(q, 0.0262, o, w)
            for g, h, k2 in zip(a, b, e):
                hh = unit(np.array([h[0], h[1], 0.0])); p.coin(g + hh * 0.0055 + DOWN * 0.002, hh, DOWN, 0.0108, k2, RNG)
    CLOTHS.append((pc, wrap, trim))

    # ---- knot: a gathered lump and the band that ties it
    zk = 1.100; r0 = float(skirtR(KNOT, zk)) + 0.024; ck = pol(np.array(KNOT), np.array(zk), np.array(r0)); o = radial(KNOT); tg = np.cross(UP, o)
    wk = hipW(np.array(KNOT), np.array(zk))
    na, nb = 30, 40
    A, Bb = np.meshgrid(np.linspace(0, np.pi, na), np.linspace(0, 2 * np.pi, nb), indexing="ij")
    rr = 1 + 0.10 * pipe(9 * Bb + 3.0 * np.cos(A) + 0.6 * np.sin(3 * A), 0.03) * np.sin(A)
    Q = ck + (tg * (np.cos(A) * 0.034)[..., None] + (UP * (np.sin(A) * np.cos(Bb) * 0.030 * rr)[..., None]) + o * (np.sin(A) * np.sin(Bb) * 0.027 * rr)[..., None])
    kn = Cloth("knot", Q, np.dstack([0.05 + 0.10 * A / np.pi * 1.4, 0.56 + 0.12 * Bb / 6.283]), "scarf", np.broadcast_to(wk, (na, nb, NB)).copy())
    pc.cloth(kn)
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    for off, wd in ((-0.007, 0.017), (0.008, 0.016)):
        lp = ck + tg * (off + 0.006 * np.sin(a))[:, None] + UP * (np.cos(a) * 0.0335)[:, None] + o * (np.sin(a) * 0.0305)[:, None]
        pc.ribbon(lp, lp - ck - tg * ((lp - ck) @ tg)[:, None], np.broadcast_to(wk, (40, NB)), wd, 0.008, "silk", mat="scarf", closed=True, tag="knot_band")

    # ---- two hanging tails with tassels
    def tail(name, th0, th1, length, wmax, lay, vy, ph0, skew):
        nt, nw = (64, 26) if not FAST else (34, 14)
        tt = np.linspace(0, 1, nt); bb = np.linspace(-1, 1, nw); Tq, Bq = np.meshgrid(tt, bb, indexing="ij")
        L = length * (1 - skew * 0.5 * (1 + Bq) ** 1.3 * 0.55 - (1 - skew) * 0.18 * (1 - Bq) ** 1.3 * 0.55)
        Z = zk - 0.012 - Tq * L
        w = 0.018 + wmax * sstep(0, 0.42, Tq) * (1 - 0.18 * sstep(0.6, 1.0, Tq))
        thc = th0 + (th1 - th0) * Tq
        R = skirtR(thc, Z) + 0.020 + lay
        ths = thc + np.degrees(Bq * w / 2 / R)
        ff = pipe(2 * np.pi * (Bq * 1.7 + 0.25 * np.sin(Tq * 5 + ph0)) + ph0, 0.06)
        R = skirtR(ths, Z) + 2 * fold_amp(Z) * 0.9 + 0.014 * sstep(1.12, 1.0, Z) + 0.007 + lay + (0.004 + 0.009 * sstep(0.1, 0.8, Tq)) * (1 + ff)
        R = np.maximum(R, r0 - 0.030 * sstep(0.0, 0.25, Tq) - 0.2 * sstep(0.2, 0.5, Tq))
        P = pol(ths, Z, R)
        UV = np.dstack([0.02 + Tq * length * 1.55 + 0.30 * 0, vy + 0.245 * (0.5 + 0.49 * Bq)])
        UV[..., 0] = 0.985 - (1 - Tq) * length * 1.28
        Wt = skirtW(ths, np.maximum(Z, 0.80), -1); g = sstep(0.0, 0.18, Tq)[..., None]
        c = Cloth(name, P, UV, "scarf", wk * (1 - g) + Wt * g, margin=0.012, weight_fix=0.35, pin_curve=sstep(0, 0.2, tt))

        def trim(p, c=c):
            n = c.normals(out_pol)
            for q, oo, w_ in ((c.P[:, 0], n[:, 0], c.W[:, 0]), (c.P[:, -1], n[:, -1], c.W[:, -1]), (c.P[-1], n[-1], c.W[-1])):
                q, oo, w_ = resample(q, 46, oo, w_); p.ribbon(q, oo, w_, 0.0045, 0.003, "rope", tag="tail_edge")
            j = 0 if skew > 0.5 else -1
            p.tassel(c.P[-1, j] + unit(out_pol(c.P[-1, j])) * 0.002, DOWN, 0.078, 0.0105, c.W[-1, j], RNG, seg=18)
        CLOTHS.append((pc, c, trim))
    tail("tail_a", KNOT + 3, KNOT + 9, 0.40, 0.092, 0.009, 0.5, 0.4, 0.9)
    tail("tail_b", KNOT - 4, KNOT - 13, 0.36, 0.088, 0.000, 0.75, 2.1, 0.1)

    # ---- chains across the open slit, and bead drops on her left hip
    def swag(t0, z0, t1, z1, sag, R, r, lay):
        u = np.linspace(0, 1, 60); th = t0 + (t1 - t0) * u; z = z0 + (z1 - z0) * u - sag * (1 - (2 * u - 1) ** 2)
        rr = skirtR(th, z) + 2 * fold_amp(z) * 0.9 + 0.012 + lay
        P = pol(th, z, gaussian_filter1d(rr, 5, mode="nearest"))
        f = sstep(-22, 6, th)[:, None]
        W = skirtW(th, z, -1) * (1 - f) + (skirtW(th, z, 1) * 0.5 + skirtW(th, z, -1) * 0.5) * f
        g = Cloth("swag", np.stack([P, P + DOWN * 0.004]), np.zeros((2, 60, 2)), "trim", np.stack([W, W]), margin=0.016, weight_fix=0.6)
        CLOTHS.append((pc, g, lambda p, g=g: p.chain(g.P[0], radial(th), g.W[0], R, r)))
        g.hidden = True
    swag(KNOT + 6, 1.062, 12.0, 1.030, 0.060, 0.0046, 0.0011, 0.014)
    swag(KNOT + 7, 1.050, 26.0, 1.015, 0.110, 0.0088, 0.0014, 0.012)

    def drops(p):
        c = wrap; n = c.normals(out_pol); nv_, nu_ = c.P.shape[:2]
        for s0, ln in ((0.335, 5), (0.375, 6), (0.415, 5), (0.300, 4)):
            q = c.P[0, int(s0 * (nu_ - 1))]; oo = unit(out_pol(q)); th = KNOT + 360 * s0; z = q[2] - 0.026
            for i in range(ln):
                rad = 0.0036 if i % 2 else 0.0052
                pp = pol(np.array(th), np.array(z), skirtR(np.array(th), np.array(z)) + 2 * fold_amp(z) * 0.9 + 0.015 + 0.004)
                w = skirtW(np.array(th), np.array(max(z, 0.86)), 1)
                p.bead(pp, DOWN, rad, rad * (1.5 if i % 2 == 0 else 0.9), w, ["garnet", "plain", "amber"][i % 3], tag="drop"); z -= rad * 2.7
            p.tassel(pp + DOWN * 0.008, DOWN, 0.046, 0.0060, w, RNG, seg=12)
    pc.after = drops
    return pc


# ================================================================ CHEST
def chest():
    pc = Piece("f_chest_nomad")
    c_y = lambda z: np.interp(z, [0.1, 0.6, 1.1, 1.3, 1.5], [0.0, 0.02, 0.05, 0.08, 0.10])
    bodR = torso_shell()
    ztop = per([0, 8, 22, 38, 50, 62, 78, 95, 115, 140, 160, 180], [1.448, 1.456, 1.488, 1.516, 1.524, 1.506, 1.455, 1.436, 1.440, 1.462, 1.458, 1.452])
    zbot = per([0, 12, 40, 90, 140, 180], [1.308, 1.310, 1.318, 1.320, 1.322, 1.324])
    gap = lambda v: 3.2 + 5.2 * v ** 1.2                          # laced opening, degrees each side
    nu, nv = (300, 46) if not FAST else (150, 24)
    V, A = np.meshgrid(np.linspace(0, 1, nv), np.linspace(0, 1, nu), indexing="ij")
    Tt = gap(V) + (360 - 2 * gap(V)) * A; Z = zbot(Tt) + (ztop(Tt) - zbot(Tt)) * V
    P = pol(Tt, Z, bodR(Tt, Z) + 0.0065, c_y)
    UV = np.dstack([0.5 + Tt / 360, V * 820 / 1024 * 0.995])
    Wb = smooth_grid(body.weights(P.reshape(-1, 3), body.torso).reshape(nv, nu, NB), 3)
    arms = [body.bi[b] for b in ("LeftArm", "RightArm", "LeftForeArm", "RightForeArm")]
    bod = Cloth("bodice", P, UV, "bodice", Wb, margin=0.0035, weight_fix=0.6)
    # placket behind the laces
    n2 = 26
    V2, A2 = np.meshgrid(np.linspace(0, 1, 30), np.linspace(-1, 1, n2), indexing="ij"); T2 = A2 * 15; Z2 = zbot(T2) + 0.003 + (ztop(T2) - zbot(T2) - 0.010) * V2
    P2 = pol(T2, Z2, bodR(T2, Z2) + 0.0036, c_y)
    pla = Cloth("placket", P2, np.dstack([0.165 + 0.035 * A2, 0.38 + 0.30 * V2]), "bodice", smooth_grid(body.weights(P2.reshape(-1, 3)).reshape(30, n2, NB), 3), margin=0.0015, weight_fix=0.6)
    CLOTHS.append((pc, pla, None))

    def btrim(p, c=bod):
        n = c.normals(out_pol); nv_, nu_ = c.P.shape[:2]
        o0 = c.P[0], n[0], c.W[0]
        q, o, w = resample(o0[0], 220, o0[1], o0[2]); p.ribbon(q, o, w, 0.0125, 0.005, "braid", tag="hem_braid")
        a, b, e = spaced(q, 0.0245, o, w)
        for g, h, k2 in zip(a, b, e):
            hh = unit(np.array([h[0], h[1], 0.0])); p.coin(g + hh * 0.002 + DOWN * 0.005, hh, DOWN, 0.0108, k2, RNG)
        q, o, w = resample(c.P[-1], 220, n[-1], c.W[-1]); p.ribbon(q, o, w, 0.0105, 0.0055, "braid", tag="neck_braid")
        m = np.abs(q[:, 0]) < 0.133; m &= q[:, 1] < 0.06
        for sg in (1, -1):
            k = m & (q[:, 0] * sg > 0.018)
            low = resample(c.P[-1], 220, c.P[-1 - max(3, int(0.17 * nv_))])[1]
            a, b, e, lo_ = spaced(q[k], 0.0232, o[k], w[k], low[k])
            for g, h, k2, l_ in zip(a, b, e, lo_):
                dn = unit(l_ - g); ou = unit(np.cross(dn, np.cross(h, dn)))
                p.coin(g + ou * 0.0058 + dn * 0.002, ou, dn, 0.0105, k2, RNG)
        for j in (0, -1):                                          # front edges, eyelets, lacing
            p.ribbon(c.P[:, j] + n[:, j] * 0.0005, n[:, j], c.W[:, j], 0.0058, 0.0045, "rope", tag="front_edge")
        rows = np.linspace(0.10, 0.90, 6); ey = {}
        for j, off in ((0, 1.9), (-1, -1.9)):
            for i, r in enumerate(rows):
                fu = (off / 360 * nu_) if j == 0 else (nu_ - 1 + off / 360 * nu_); fv = r * (nv_ - 1)
                g = c.at([fv], [fu])[0]; oo = unit(c.at([fv], [fu], n)[0]); w = c.at([fv], [fu], c.W)[0]
                p.torus(g + oo * 0.0008, oo, 0.0040, 0.0013, w, seg=14, ring=6, tag="eyelet"); ey[(j, i)] = (g + oo * 0.0030, oo, w)

        def lace(a, b, lift):
            u = np.linspace(0, 1, 9)[:, None]; pts = a[0] * (1 - u) + b[0] * u + unit(a[1] + b[1]) * (lift * np.sin(np.pi * u))
            p.ribbon(pts, np.broadcast_to(unit(a[1] + b[1]), pts.shape), a[2] * (1 - u) + b[2] * u, 0.0040, 0.0034, "cord", seg=7, tag="lace")
        for i in range(5):
            lace(ey[(0, i)], ey[(-1, i + 1)], 0.0045); lace(ey[(-1, i)], ey[(0, i + 1)], 0.0020)
        lace(ey[(0, 5)], ey[(-1, 5)], 0.003); lace(ey[(0, 0)], ey[(-1, 0)], 0.0035)
        # bow
        g = 0.5 * (ey[(0, 0)][0] + ey[(-1, 0)][0]) + np.array([0, -0.0045, -0.001]); w = 0.5 * (ey[(0, 0)][2] + ey[(-1, 0)][2]); F = np.array([0, -1.0, 0])
        p.bead(g, np.array([1.0, 0, 0]), 0.0050, 0.0058, w, "cord", tag="bow")
        for sg in (1, -1):
            u = np.linspace(0, 1, 26)
            lp = np.column_stack([sg * 0.036 * np.sin(np.pi * u) ** 0.8 * (0.55 + 0.45 * u), -0.004 * np.sin(np.pi * u), 0.017 * np.sin(2 * np.pi * u) - 0.016 * np.sin(np.pi * u)])
            p.ribbon(g + lp, F, w, 0.0040, 0.0036, "cord", seg=7, tag="bow")
            u = np.linspace(0, 1, 18); ln = 0.098 if sg > 0 else 0.082
            e = np.column_stack([sg * (0.004 + 0.011 * np.sin(u * 2.4)), -0.003 - 0.004 * np.sin(np.pi * u) + 0.004 * u, -ln * u])
            wl = body.weights(g + e + np.array([0, 0.01, 0])); f = sstep(0, 0.4, u)[:, None]
            p.ribbon(g + e, F, w * (1 - f) + wl * f, 0.0038, 0.0034, "cord", seg=7, tag="bow")
            p.bead(g + e[-1] + DOWN * 0.004, DOWN, 0.0042, 0.0058, wl[-1], "plain", tag="bow")
        # lace ruffle standing in the neckline
        k = (np.abs(q[:, 0]) < 0.100) & (q[:, 1] < 0.0)
        for sg in (1, -1):
            kk = k & (q[:, 0] * sg > 0.012); a, b, e = resample(c.P[-1][(c.P[-1][:, 0] * sg > 0.012) & (np.abs(c.P[-1][:, 0]) < 0.098) & (c.P[-1][:, 1] < 0.02)], 90, *[x[-1][(c.P[-1][:, 0] * sg > 0.012) & (np.abs(c.P[-1][:, 0]) < 0.098) & (c.P[-1][:, 1] < 0.02)] for x in (n, c.W)])
            L = np.arange(90) / 89; wv = 0.0024 * np.sin(L * 2 * np.pi * 15)
            t = unit(np.gradient(a, axis=0)); up = unit(np.cross(b, t)); up *= np.sign(up[:, 2:3])
            rows_ = [a - up * 0.004 - b * 0.001, a + up * 0.0045 + b * (0.0010 + wv * 0.6)[:, None], a + up * 0.0105 + b * (0.0022 + wv)[:, None]]
            G = np.stack(rows_); uu = np.broadcast_to(0.505 + 0.24 * ((L * 1.0)), (3, 90)); vv = np.broadcast_to(0.76 + np.array([0, 0.03, 0.06])[:, None], (3, 90))
            p.cloth(Cloth("ruffle", G, np.dstack([uu, vv]), "trim", np.stack([e] * 3)))
    CLOTHS.append((pc, bod, btrim))

    full = body.bvh
    for sg in (1, -1):
        sleeve_side(pc, sg, bodR, c_y, ztop, full)
    return pc


def sleeve_side(pc, sg, bodR, c_y, ztop, bvh):
    ARM = "Left" if sg > 0 else "Right"
    # ---- shoulder strap
    ns, nw = 46, 9
    psi = np.radians(np.linspace(1, 217, ns)); G = np.zeros((ns, nw, 3)); ctr = np.array([0, 0.115, 1.500])
    xs = np.interp(np.linspace(0, 1, ns), [0, 0.28, 0.45, 0.70, 1], [0.112, 0.121, 0.122, 0.114, 0.100])
    for i in range(ns):
        for j in range(nw):
            x = sg * (xs[i] + (j / (nw - 1) - 0.5) * 0.036); d = np.array([0, -np.cos(psi[i]), np.sin(psi[i])]); o = ctr + np.array([x, 0, 0])
            h = body.ray(bvh, o + d * 0.30, -d, 0.30); G[i, j] = h if h is not None else o + d * 0.1
    r = np.linalg.norm(G - np.array([0, 0, 0]) - (ctr + np.stack([G[..., 0], 0 * G[..., 0], 0 * G[..., 0]], -1)), axis=2)
    r2 = np.maximum(gaussian_filter(r, (1.5, 2.0), mode="nearest"), r); r2 = gaussian_filter(r2, (1.2, 1.0), mode="nearest")
    ths = np.degrees(np.arctan2(G[..., 0], -(G[..., 1] - c_y(G[..., 2])))); under = sstep(0.004, -0.004, G[..., 2] - ztop(ths) + 0.004)
    r2 = r2 + 0.0060 - 0.0042 * under                                # its ends tuck in behind the neckline
    d = np.stack([0 * psi, -np.cos(psi), np.sin(psi)], -1)[:, None]
    G2 = d * r2[..., None] + ctr; G2[..., 0] = G[..., 0]
    U = np.linspace(0, 1, ns)[:, None] * np.ones(nw); Vv = np.ones((ns, 1)) * np.linspace(0, 1, nw)
    st = Cloth("strap", G2, np.dstack([(0.02 if sg > 0 else 0.56) + 0.40 * U, 0.824 + 0.162 * (Vv if sg > 0 else 1 - Vv)]), "bodice",
               smooth_grid(body.weights(G2.reshape(-1, 3)).reshape(ns, nw, NB), 2), margin=0.003, weight_fix=0.7)
    ax_out = lambda P: P - ctr * np.array([0, 1, 1]) - np.stack([P[..., 0], 0 * P[..., 0], 0 * P[..., 0]], -1)

    def strim(p, c=st):
        n = c.normals(ax_out)
        for j in (0, -1):
            p.ribbon(c.P[:, j] + n[:, j] * 0.0004, n[:, j], c.W[:, j], 0.0058, 0.0040, "rope", tag="strap_edge", taper=[0.25, 0.5, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0.5, 0.25])
    CLOTHS.append((pc, st, strim))

    # ---- arm axis
    ay, az, armring, axis_out = arm_tools(sg, bvh)
    XB, XC = 0.385, 0.655
    nu = 96 if not FAST else 54
    ph = np.arange(nu) / nu * 360
    x0 = PchipInterpolator([0, 45, 90, 135, 180, 225, 270, 315, 360], [0.226, 0.196, 0.160, 0.170, 0.190, 0.170, 0.160, 0.196, 0.226])(ph)

    up = puff("sleeve_up", armring, ph, x0, XB, 34 if not FAST else 20, 0.0060, 0.024, 0.10, 0.80, 0.7 * sg, 0.0)
    lo = puff("sleeve_lo", armring, ph, np.full(nu, XB), XC, 44 if not FAST else 24, 0.0065, 0.036, 0.42, 0.0, 2.2 * sg, 0.3)
    fr = puff("cuff_frill", armring, ph, np.full(nu, XC), XC + 0.020, 5, 0.0065, 0.0, 0.0, 0.0, 1.0, 0.1)
    a = np.radians(ph); flare = np.linspace(0, 1, 5)[:, None] * (0.0060 + 0.0032 * np.sin(18 * a))[None]
    fr.P += np.stack([0 * flare, -flare * np.sin(a), flare * np.cos(a)], -1)

    def ringat(c, i, lift):
        n = c.normals(axis_out); return c.P[i] + n[i] * lift, n[i], c.W[i]

    def uptrim(p, c=up):
        q, o, w = ringat(c, 0, 0.0010); o2 = unit(axis_out(c.P[0]))
        p.ribbon(q, o2, w, 0.0105, 0.005, "braid", closed=True, tag="sleeve_neck")
        k = np.arange(nu); L = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1).cumsum(); nC = int(L[-1] / 0.0262)
        for i in range(nC):
            j = int(np.searchsorted(L, (i + 0.5) / nC * L[-1])) % nu; a_ = ph[j]
            if 130 < a_ < 230:                                     # none in the armpit
                continue
            sl = unit(np.array([sg * 0.8, 0, -0.55])) if (a_ < 45 or a_ > 315) else unit(np.array([sg * 0.18, 0, -1.0]))
            sl = unit(sl - (sl @ o2[j]) * o2[j] * 0.9)
            p.coin(q[j] + o2[j] * 0.0040, o2[j], sl, 0.0102, w[j], RNG)

    def lotrim(p, c=lo):
        q, o, w = ringat(c, 0, 0.0030); o2 = unit(axis_out(c.P[0]))
        q = np.column_stack([gaussian_filter1d(q[:, i], 3, mode="wrap") for i in range(3)]) + o2 * 0.0015
        p.ribbon(q, o2, w, 0.0160, 0.0050, "braid", closed=True, tag="arm_band")
        for i in range(12):
            j = int(i / 12 * nu); p.disc(q[j] + o2[j] * 0.0032, o2[j], np.array([sg * 1.0, 0, 0]), 0.0092, w[j], "link", thick=0.0020, tag="arm_band")
        q, o, w = ringat(c, -1, 0.0015); o2 = unit(axis_out(c.P[-1]))
        q = np.column_stack([gaussian_filter1d(q[:, i], 3, mode="wrap") for i in range(3)]) + o2 * 0.0015
        p.ribbon(q, o2, w, 0.0125, 0.0050, "braid", closed=True, tag="cuff")
        for a_ in (150, 185, 220):
            j = int(a_ / 360 * nu); p.coin(q[j] + o2[j] * 0.003, np.array([0, -1.0, 0]), DOWN, 0.0095, w[j], RNG)
    CLOTHS.append((pc, up, uptrim)); CLOTHS.append((pc, lo, lotrim)); CLOTHS.append((pc, fr, None))

    # ---- scarves tied to the arm band: one hangs, one swags to the back of the bodice
    band = body.weights(np.array([[sg * XB, ay(XB), az(XB) - 0.06]]))[0]

    def at_band(phi, lift):
        a_ = np.radians(phi); return np.array([sg * XB, ay(XB) - (0.056 + lift) * np.sin(a_), az(XB) + (0.056 + lift) * np.cos(a_)])
    nt, nw = (48, 18) if not FAST else (26, 10)
    T, Bq = np.meshgrid(np.linspace(0, 1, nt), np.linspace(-1, 1, nw), indexing="ij")
    s0 = at_band(218, 0.012); Ls = 0.36 * (1 - 0.30 * (1 + Bq * 1.0) / 2 * sstep(0, 1, T))
    wd = 0.014 + 0.100 * sstep(0, 0.6, T); ff = pipe(2 * np.pi * (Bq * 1.25 + 0.2 * np.sin(4 * T + sg)) + 0.6, 0.06)
    side = unit(np.array([sg * 0.90, 0.42, 0])); nor = unit(np.array([-sg * 0.42, 0.90, 0]))

    def hang(dx, dy, arm):
        P = s0 + side * (Bq * wd / 2)[..., None] + DOWN * (T * Ls)[..., None] + nor * (0.012 * T * ff + 0.004 * ff)[..., None]
        P = P + np.array([sg * dx, dy, 0]) * (T ** 0.8)[..., None]
        tip = (bone(Spine=0.5, Hips=0.5)) * (1 - arm) + arm * band; f = (sstep(0.0, 1.0, T))[..., None]
        return P, band * (1 - f) + tip * f
    best = (1e9,)
    for dx in (0.0, 0.05, 0.10):
        for dy in (0.03, 0.08, 0.13):
            for arm in (0.15, 0.35, 0.55, 0.75):
                P, W = hang(dx, dy, arm); sc = 0.4 * dy + 0.2 * dx
                for M, bv in RUNF:
                    X, _ = B.lbs(P[::3, ::3].reshape(-1, 3), W[::3, ::3].reshape(-1, NB), M); sc += np.clip(0.012 - B.signed(bv, X, 0.05)[0], 0, None).sum()
                if sc < best[0]:
                    best = (sc, dx, dy, arm)
    log("   hanging scarf", ARM, "score %.3f dx %.2f dy %.2f arm %.2f" % best); P, W = hang(*best[1:])
    dr = Cloth("drape", P, np.dstack([0.5 + Bq * 0.45, T * 1.6]), "gauze", W, margin=0.010, weight_fix=0.0, pin_curve=sstep(0, 0.25, np.linspace(0, 1, nt))); dr.sigma = 5.0
    e0 = pol(np.array(sg * 122.0), np.array(1.352), bodR(np.array(sg * 122.0), np.array(1.352)) + 0.014, c_y); s1 = at_band(236, 0.012)
    C = s1 * (1 - T[..., None]) + e0 * T[..., None] + DOWN * (0.085 * np.sin(np.pi * T))[..., None] + np.array([0, 0.030, 0]) * np.sin(np.pi * T)[..., None]
    wd = 0.016 + 0.075 * np.sin(np.pi * T) ** 0.8; ff = pipe(2 * np.pi * (Bq * 1.1 + 0.15 * np.sin(5 * T)) + 1.0, 0.06)
    P = C + unit(np.array([0, 0.45, 0.9])) * (Bq * wd / 2)[..., None] + np.array([0, 0.9, -0.45]) * (0.007 * np.sin(np.pi * T) * ff)[..., None]
    ew = body.weights(e0[None])[0]; f = sstep(0.0, 1.0, T)[..., None]
    sw = Cloth("swoop", P, np.dstack([0.5 + Bq * 0.4, T * 1.3 + 0.3]), "gauze", band * (1 - f) + ew * f, margin=0.006, weight_fix=0.0, pin_curve=sstep(0, 0.2, np.linspace(0, 1, nt)))

    def dtrim(p, c=dr):
        n = c.normals()
        for q, o, w in ((c.P[:, 0], n[:, 0], c.W[:, 0]), (c.P[:, -1], n[:, -1], c.W[:, -1]), (c.P[-1], n[-1], c.W[-1])):
            p.ribbon(q, o, w, 0.0030, 0.0022, "rope", seg=6, tag="drape_edge")

    def swtrim(p, c=sw):
        n = c.normals()
        for j in (0, -1):
            p.ribbon(c.P[:, j], n[:, j], c.W[:, j], 0.0030, 0.0022, "rope", seg=6, tag="drape_edge")
    CLOTHS.append((pc, dr, dtrim)); CLOTHS.append((pc, sw, swtrim))


# ================================================================ HEAD
def head():
    pc = Piece("f_head_nomad")
    hy = 0.14; wh = bone(Head=1.0)

    zb = lambda th: 1.838 - 0.017 * (1 - np.cos(np.radians(th))) + 0.0 * th
    n = 120; th = np.arange(n) / n * 360
    P = np.array([on_head(t, zb(t), 0.0030) for t in th]); P = np.column_stack([gaussian_filter1d(P[:, i], 1.5, mode="wrap") for i in range(3)])
    # ---- veil: gathered under the band from ear to ear, falling behind the neck
    nu, nv = (90, 46) if not FAST else (50, 24)
    ang = np.linspace(108, 252, nu); top = np.array([on_head(t, zb(t) - 0.002, 0.0045) for t in ang])
    v = np.linspace(0, 1, nv); G = np.zeros((nv, nu, 3)); U = np.linspace(-1, 1, nu)
    zend = 1.535 + 0.035 * np.abs(U) ** 1.5
    for j in range(nu):
        o = radial(ang[j]); z = top[j, 2] + (zend[j] - top[j, 2]) * v
        x = top[j, 0] * (1 - 0.03 * v) ; y0 = top[j, 1] + o[1] * 0.012 * sstep(0, 0.3, v)
        y = np.zeros(nv)
        for i in range(nv):
            q = body.ray(body.bvh, np.array([x[i], 0.45, z[i]]), np.array([0, -1.0, 0]), 0.45)
            need = q[1] + 0.012 if (q is not None and q[1] > 0.10) else -1
            y[i] = max(y0[i] + 0.012 * v[i], need)
        G[:, j] = np.column_stack([x, y, z])
    lim = G[..., 1].copy(); G[..., 1] = np.maximum(gaussian_filter(lim, (3, 4), mode="nearest"), lim); G[..., 1] = gaussian_filter(G[..., 1], (1.5, 2), mode="nearest") + 0.001
    Vv, Uu = np.meshgrid(v, U, indexing="ij"); amp = 0.0015 + 0.0085 * sstep(0, 0.6, Vv)
    f = pipe(2 * np.pi * (Uu * 4.2 + 0.25 * np.sin(Vv * 3 + 2 * Uu)), 0.06)
    A = np.radians(ang)[None]; G += np.stack([np.sin(A) * 0.6, -np.cos(A), 0 * A], -1) * (amp * (1 + f))[..., None]
    G[..., 0] += 0.003 * np.sin(Vv * 6 + Uu * 5) * Vv
    f = (sstep(0.52, 1.0, Vv) * 0.72)[..., None]
    W = wh * (1 - f) + bone(Neck=0.35, Spine2=0.65) * f
    vl = Cloth("veil", G, np.dstack([0.5 + 0.49 * Uu, 0.99 - 0.98 * Vv]), "veil", W, margin=0.006, weight_fix=0.25, pin_curve=sstep(0.02, 0.25, v))

    def vtrim(p, c=vl):
        n_ = c.normals(lambda P: P - np.array([0, 0.05, 0]) * 1.0)
        for q, o, w in ((c.P[:, 0], n_[:, 0], c.W[:, 0]), (c.P[:, -1], n_[:, -1], c.W[:, -1]), (c.P[-1], n_[-1], c.W[-1])):
            p.ribbon(q, o, w, 0.0048, 0.0032, "rope", tag="veil_edge")
    CLOTHS.append((pc, vl, vtrim))
    # ---- circlet
    o = radial(th)
    pc.ribbon(P, o, np.broadcast_to(wh, (n, NB)), 0.0062, 0.0036, "rope", closed=True, tag="circlet")
    m = 26
    for i in range(m):
        t = (i + 0.0) / m * 360
        if i == 0:
            continue
        q = on_head(t, zb(t), 0.0062); d = radial(t)
        pc.disc(q, d, UP, 0.0082 if i % 2 else 0.0064, wh, "link", thick=0.0022, tag="circlet")
        if i % 2 == 0:
            pc.bead(q + d * 0.0010, d, 0.0024, 0.0020, wh, "amber", tag="circlet")
    c = on_head(0, zb(0) - 0.001, 0.0070); F = np.array([0, -1.0, 0.10])
    pc.disc(c, F, UP, 0.0165, wh, "medal", thick=0.0032, seg=28, tag="medallion")
    pc.torus(c + unit(F) * 0.0012, F, 0.0155, 0.0013, wh, seg=28, ring=6, row="rope", tag="medallion")
    pc.bead(c + unit(F) * 0.0018, F, 0.0062, 0.0042, wh, "amber", seg=16, rows=8, tag="medallion")
    pc.torus(c + unit(F) * 0.0016, F, 0.0066, 0.0010, wh, seg=20, ring=6, row="rope", tag="medallion")
    for i, t in enumerate(np.arange(-84, 85, 12.0)):               # drops over the brow
        long_ = i % 2 == 0; top_ = on_head(t, zb(t) - 0.0075, 0.0058); d = radial(t)
        if abs(t) < 1:
            top_ = c + DOWN * 0.0165
        z = top_[2]; ln = (0.0085 if abs(t) > 1 else 0.0070)
        def hang(dz, lift=0.0050):
            q = on_head(t, z - dz, lift); return q
        pc.torus(hang(0.0025), np.cross(d, UP), 0.0021, 0.0006, wh, seg=8, ring=4, tag="drop")
        pc.bead(hang(0.0058), DOWN, 0.0019, 0.0019, wh, "plain", seg=7, rows=4, tag="drop")
        if long_ or abs(t) < 1:
            s = 1.35 if abs(t) < 1 else 1.0
            pc.bead(hang(0.0082 + 0.0062 * s, 0.0062), UP, 0.0038 * s, 0.0068 * s, wh, "amber", seg=12, rows=8, drop=0.75, tag="drop")
            pc.bead(hang(0.0082 + 0.0135 * s, 0.0062), DOWN, 0.0014, 0.0014, wh, "plain", seg=6, rows=4, tag="drop")
        else:
            pc.disc(hang(0.0150, 0.0050), d, UP, 0.0072, wh, f"coin{i % 3}", tag="drop")
    # ---- link chain over the crown
    hc = np.array([0, hy, 1.790]); a0, a1 = np.radians(31), np.radians(172); pts = []
    for a in np.linspace(a0, a1, 60):
        d = np.array([0, -np.cos(a), np.sin(a)]); h = body.ray(body.headm, hc + d * 0.3, -d, 0.3); pts.append(np.concatenate([h + d * 0.0034, d]))
    pts = np.array(pts); q, d = spaced(pts[:, :3], 0.0118, pts[:, 3:])
    for i, (a, b) in enumerate(zip(q, d)):
        t = np.cross(b, [1.0, 0, 0])
        pc.disc(a, b, t, 0.0061 if i % 2 == 0 else 0.0042, wh, "link", thick=0.0019, tag="crown")
        if i % 2:
            pc.bead(a + b * 0.0010, b, 0.0021, 0.0019, wh, "amber" if i % 4 == 1 else "plain", tag="crown")
    r = pts[:, :3] - pts[:, 3:] * 0.0012; pc.ribbon(r, pts[:, 3:], np.broadcast_to(wh, (len(r), NB)), 0.0028, 0.0018, "rope", seg=6, tag="crown")
    return pc


# ================================================================ FEET
def foot(sg):
    pc = Piece("f_feet_nomad." + ("L" if sg > 0 else "R")); P_ = "Left" if sg > 0 else "Right"
    m = body.mask([P_ + "Foot", P_ + "ToeBase"]) > 0.5; fv = body.V[m]
    d = np.array([sg * 0.106, -0.994, 0.0]); d /= np.linalg.norm(d); sd = np.array([-d[1], d[0], 0.0]) * sg            # sd = outer side
    low = fv[fv[:, 2] < 0.05]; o0 = np.array([sg * 0.156, -0.03, 0.0]); s = (low - o0) @ d; lat = (low - o0) @ sd
    # centre line follows the middle of the foot
    ss = np.linspace(s.min(), s.max(), 14); mid = np.array([(lat[np.abs(s - q) < 0.012].min() + lat[np.abs(s - q) < 0.012].max()) / 2 if (np.abs(s - q) < 0.012).any() else np.nan for q in ss])
    mid = gaussian_filter1d(np.where(np.isfinite(mid), mid, np.nanmean(mid)), 1.5)
    zc = 0.030; A0, A1 = s.min() + 0.034, s.max() - 0.034
    ns, nh = (74, 26) if not FAST else (40, 16)
    cap = 0.17; tt = np.linspace(0, 1, ns)
    phi = np.linspace(0, np.pi, 2 * nh)
    Rr = np.full((ns, 4 * nh), np.nan); full = np.linspace(-np.pi, np.pi, 4 * nh); Org = np.zeros((ns, 3)); Tl = np.zeros(ns)
    for i, t in enumerate(tt):
        if t < cap:
            q = A0; Tl[i] = -(1 - t / cap) * np.pi / 2
        elif t > 1 - cap:
            q = A1; Tl[i] = (t - 1 + cap) / cap * np.pi / 2
        else:
            q = A0 + (A1 - A0) * (t - cap) / (1 - 2 * cap)
        Org[i] = o0 + d * q + sd * np.interp(q, ss, mid) + UP * zc
        for j, a in enumerate(full):
            dr = (sd * np.sin(a) - UP * np.cos(a)) * np.cos(Tl[i]) + d * np.sin(Tl[i])
            h = body.ray(body.foot[sg], Org[i] + dr * 0.16, -dr, 0.16)
            if h is not None:
                Rr[i, j] = (h - Org[i]) @ dr
    for i in range(ns):
        k = np.isfinite(Rr[i]); Rr[i, ~k] = np.interp(np.flatnonzero(~k), np.flatnonzero(k), Rr[i, k]) if k.any() else 0.03
    for i, t in enumerate(tt):                                      # one radius at the poles
        k = sstep(0, 1, max(1 - t / 0.13, (t - 0.86) / 0.14, 0)); Rr[i] = Rr[i] * (1 - k) + (Rr[i].mean() + 0.002) * k
    pad = np.pad(Rr, ((0, 0), (12, 12)), mode="wrap")
    toe = sstep(0.55, 0.72, tt)[:, None]                            # close the gaps between the toes
    cl = grey_closing(pad, size=(13, 13)); pad = np.maximum(pad, cl * toe + pad * (1 - toe))
    Rc = np.maximum(gaussian_filter(pad, (1.6, 2.0), mode="nearest"), pad * 1.0)[:, 12:-12]; Rc = gaussian_filter(np.pad(Rc, ((0, 0), (12, 12)), mode="wrap"), (1.1, 1.5), mode="nearest")[:, 12:-12]
    # opening: how far up the sides the leather reaches (radians from the sole)
    vamp = 0.735
    cutf = PchipInterpolator([0, 0.10, 0.22, 0.38, 0.52, 0.64, vamp - 0.03, vamp, 1], [2.45, 2.42, 2.12, 1.78, 1.72, 1.95, 2.55, np.pi, np.pi])(tt)
    halves = []
    for half in (1, -1):
        w = np.linspace(0, 1, nh); PH = cutf[:, None] * w[None] * half
        R = np.array([np.interp(PH[i], full, Rc[i]) for i in range(ns)]) + 0.0040
        dr = ((sd * np.sin(PH)[..., None] - UP * np.cos(PH)[..., None]) * np.cos(Tl)[:, None, None] + d * np.sin(Tl)[:, None, None])
        Q = Org[:, None] + dr * R[..., None]
        for _ in range(4):
            dd, _n, _q = B.signed(body.bvh, Q.reshape(-1, 3)); Q = Q + (_n * np.clip(0.0044 - dd, 0, 0.02)[:, None]).reshape(Q.shape)
            Q[1:-1] = 0.5 * Q[1:-1] + 0.25 * (Q[2:] + Q[:-2])
        dd, _n, _q = B.signed(body.bvh, Q.reshape(-1, 3)); Q = Q + (_n * np.clip(0.0034 - dd, 0, 0.02)[:, None]).reshape(Q.shape)
        Q[..., 2] = np.maximum(Q[..., 2], 0.0005)
        u = (tt - 0.0); vv = np.where(half > 0, np.abs(PH) / (2 * np.pi), 1 - np.abs(PH) / (2 * np.pi))
        W = smooth_grid(body.weights(Q.reshape(-1, 3)).reshape(ns, nh, NB), 3)
        halves.append(Cloth("slipper" + ("o" if half > 0 else "i"), Q, np.dstack([np.broadcast_to(u[:, None], vv.shape), vv]), "slipper", W))
    ho, hi = halves
    hi.P[:, 0] = ho.P[:, 0]; hi.W[:, 0] = ho.W[:, 0]
    top = tt >= vamp; mm = 0.5 * (ho.P[top, -1] + hi.P[top, -1]); ho.P[top, -1] = mm; hi.P[top, -1] = mm; mw = 0.5 * (ho.W[top, -1] + hi.W[top, -1]); ho.W[top, -1] = mw; hi.W[top, -1] = mw
    for h in halves:
        pc.cloth(h)
    # binding round the opening
    k = np.flatnonzero(~top); loop = np.vstack([ho.P[k, -1], ho.P[k[-1] + 1, -1][None], hi.P[k[::-1], -1]]); lw = np.vstack([ho.W[k, -1], ho.W[k[-1] + 1, -1][None], hi.W[k[::-1], -1]])
    # the heel columns meet at the pole of the cap: drop the first couple of rows so the loop runs round the heel
    cenl = loop.mean(0); oo = unit(np.column_stack([loop[:, 0] - cenl[0], loop[:, 1] - cenl[1], np.full(len(loop), 0.02)]))
    loop = np.column_stack([gaussian_filter1d(loop[:, i], 1.0, mode="wrap") for i in range(3)])
    pc.ribbon(loop, oo, lw, 0.0052, 0.0040, "strap", closed=True, tag="binding")
    # sole
    allp = np.vstack([ho.P.reshape(-1, 3), hi.P.reshape(-1, 3)]); lowp = allp[allp[:, 2] < 0.013][:, :2]
    al = (lowp - o0[:2]) @ d[:2]; la_ = (lowp - o0[:2]) @ sd[:2]; e0, e1 = al.min(), al.max(); g = np.cos(np.linspace(np.pi, 0, 33)) * 0.5 + 0.5; st = e0 + (e1 - e0) * g
    hi_ = np.array([la_[np.abs(al - q) < 0.013].max() for q in st]); lo_ = np.array([la_[np.abs(al - q) < 0.013].min() for q in st])
    hi_, lo_ = gaussian_filter1d(hi_, 1.0, mode="nearest"), gaussian_filter1d(lo_, 1.0, mode="nearest"); hi_[0] = lo_[0] = 0.5 * (hi_[0] + lo_[0]); hi_[-1] = lo_[-1] = 0.5 * (hi_[-1] + lo_[-1])
    al2 = np.concatenate([st, st[-2:0:-1]]); lt2 = np.concatenate([hi_, lo_[-2:0:-1]])
    ol = o0[:2] + d[:2] * al2[:, None] + sd[:2] * lt2[:, None]; cs = ol.mean(0)
    ringz = lambda z, k_: np.column_stack([cs + (ol - cs) * k_, np.full(64, z)])
    V = np.vstack([ringz(0.0085, 0.985), ringz(0.0060, 1.004), ringz(-0.0018, 1.004), ringz(-0.0036, 0.985), ringz(-0.0036, 0.5), [np.append(cs, -0.0036)]])
    F = [(r * 64 + j, r * 64 + (j + 1) % 64, (r + 1) * 64 + (j + 1) % 64, (r + 1) * 64 + j) for r in range(4) for j in range(64)] + [(4 * 64 + j, 4 * 64 + (j + 1) % 64, 320) for j in range(64)]
    uv = np.column_stack([0.1 + 0.8 * ((V[:, :2] - cs) @ d[:2] / 0.26 + 0.5), 0.045 + 0.04 * ((V[:, :2] - cs) @ sd[:2] / 0.05)])
    Wsole = body.weights(np.column_stack([V[:, :2], np.maximum(V[:, 2], 0.008)])); pc.add(V, F, uv, "slipper", Wsole, tag="sole")

    # ---- crossed ankle straps
    la = lambda z: np.array([sg * np.interp(z, [0.05, 0.104, 0.3], [0.158, 0.156, 0.142]), np.interp(z, [0.05, 0.104, 0.3], [-0.036, -0.012, -0.012]), z])

    def on_leg(t, z, lift):
        c = la(z); a = np.radians(t); dd = np.array([sg * np.sin(a), -np.cos(a), 0.0]); r = []
        h = body.ray(body.bvh, c + dd * 0.14, -dd, 0.14)
        return (c if h is None else h) + dd * lift, dd
    kt = [-84, -62, -30, 0, 34, 80, 130, 180, 230, 280, 326, 360, 390, 422, 444]
    kz = [0.034, 0.050, 0.072, 0.088, 0.104, 0.117, 0.124, 0.127, 0.124, 0.117, 0.104, 0.088, 0.072, 0.050, 0.034]
    tq = np.linspace(-84, 444, 150); zq = PchipInterpolator(kt, kz)(tq)
    pts = [on_leg(t, z, 0.0) for t, z in zip(tq, zq)]; Q = np.array([p[0] for p in pts]); O = np.array([p[1] for p in pts])
    Q = np.column_stack([gaussian_filter1d(Q[:, i], 2.2, mode="nearest") for i in range(3)])
    dd, N, _ = B.signed(body.bvh, Q); O2 = unit(np.column_stack([gaussian_filter1d(N[:, i], 3, mode="nearest") for i in range(3)]))
    lift = 0.0032 + 0.0026 * sstep(200, 330, tq)
    Q = Q + O2 * np.maximum(lift - dd, 0)[:, None]
    pc.ribbon(Q, O2, body.weights(Q), 0.0095, 0.0028, "strap", flat=True, tag="strap", scale=1.0)
    # little tie on the outside
    g, od = on_leg(86, 0.118, 0.0075); wg = body.weights(g[None])[0]; fwd = np.cross(UP, od)
    pc.bead(g, fwd, 0.0050, 0.0062, wg, "strap", tag="tie")
    for s2 in (1, -1):
        u = np.linspace(0, 1, 18); lp = g + fwd * (s2 * 0.021 * np.sin(np.pi * u) ** 0.9 * (0.6 + 0.4 * u))[:, None] + UP * (0.0095 * np.sin(2 * np.pi * u) - 0.004 * np.sin(np.pi * u))[:, None] + od * (0.003 * np.sin(np.pi * u))[:, None]
        pc.ribbon(lp, od, np.broadcast_to(wg, (18, NB)), 0.0042, 0.0020, "strap", seg=6, tag="tie")
        u = np.linspace(0, 1, 9); lp = g + fwd * (s2 * (0.004 + 0.010 * u))[:, None] + DOWN * (0.030 * u)[:, None] + od * (0.003 * np.sin(np.pi * u))[:, None]
        pc.ribbon(lp, od, body.weights(lp), 0.0042, 0.0020, "strap", seg=6, tag="tie")

    # ---- anklet
    ta = np.arange(60) * 6.0
    for z, wd, row, lf in ((0.178, 0.0085, "braid", 0.0042), (0.169, 0.0052, "rope", 0.0045), (0.1865, 0.0052, "rope", 0.0045)):
        Q = np.array([on_leg(t, z, lf)[0] for t in ta]); Q = np.column_stack([gaussian_filter1d(Q[:, i], 1.0, mode="wrap") for i in range(3)])
        O = np.array([on_leg(t, z, lf)[1] for t in ta]); w = body.weights(Q); pc.ribbon(Q, O, w, wd, 0.0040, row, closed=True, tag="anklet")
        if row == "braid":
            for i in range(14):
                j = int(i / 14 * 60); q, o = Q[j], O[j]; low_, _ = on_leg(ta[j], 0.150, 0.0065)
                dn = unit(low_ - (q + o * 0.003 + DOWN * 0.012)); p0 = q + o * 0.0030 + DOWN * 0.0115
                pc.coin(p0, o, dn, 0.0088, w[j], RNG)
                pc.bead(q + o * 0.0024, o, 0.0024, 0.0020, w[j], "amber" if i % 2 else "plain", tag="anklet")
    return pc


run("nomad", [("legs", legs), ("waist", waist), ("chest", chest), ("head", head), ("feet", foot)],
    ["trim", "bodice", "gauze", "skirt", "scarf", "veil", "slipper"], sheer=["gauze", "veil"])
