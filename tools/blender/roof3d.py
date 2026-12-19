"""Kit v4 roofs (owner request 2026-12-19, docs/art/building_kit_v4.md): roof coverings modelled as real 3D pieces
instead of a painted voxel height field. Every slate (or tile, shake, thatch bundle, turf) is its own bevelled solid
with thickness, overlap and stagger, laid course by course on the roof planes of kit3_roofset's specs, with ridge and
hip caps, lead valleys, barge boards and fascias. Rendered smooth for now (the owner may voxelise later).

The roof planes come from the same specs kit3_style / kit3_roofset use (gable with ridge, hips and an optional flat
deck at zmax), so every piece id, anchor, step and calibration roof of the roofs_* sheets stays as it is: only the
covering changes. Each spec is the minimum of a few linear planes z = A x + B y + C inside its rect; a roof of
several specs is their maximum. A facet (one plane of one spec) covers a convex polygon of the plan.

    build(specs, bbox, cover) -> [Prism]      every solid of the covering inside bbox (+ margin), world units
    to_bmesh(prisms) -> bmesh                 bevelled, with a per-face "Col" (linear albedo)
    clip(bm, rects) -> bmesh                  the part over a union of plan rectangles (cut faces closed)

Patterns repeat every 1 unit along the ridge and 1 step of height (one cell), so a repeated cell piece tiles.
"""
import math

import bmesh
import numpy as np

import kit3_style as ST

EPS = 1e-6
D = "common"

# Coverings. e_n: courses per step of height (one cell of run at pitch 1); lk: length / exposure; w: slate width
# range (min, spread); th: thickness; gap: joint gap; tone: colour spread within the material (no wear: the owner
# asked for clean roofs, 2026-12-19). cap: ridge/hip cap kind.
COVERS = {
    # blue-grey slate, staggered, dark stone ridge cap, barge boards and fascia
    "slate": dict(unit="slab", mat=(D, "slate"), e_n=9, lk=2.3, w=(0.12, 0.10), th=0.032, gap=0.008, tone=0.26,
                  cap="stone", boards=True, body_t=0.10),
    # classic orange-red terracotta barrel tiles in straight columns (pan + round cover), round clay ridge tiles
    "clay": dict(unit="barrel", mat="#b4552f", e_n=7, lk=1.55, col_w=0.2, th=0.016, tone=0.16, cap="clay",
                 boards=True, body_t=0.10),
    # log cabin: long hand-split boards in courses, weight poles across them, a split-log ridge, log purlin ends
    "log": dict(unit="boards", mat="#8a6440", e_n=4, lk=2.2, w=(0.13, 0.09), th=0.034, gap=0.006, tone=0.22,
                cap="log", boards=False, poles=3, purlins=True, body_t=0.10),
    # hay / straw thatch: thick combed bundles, a rounded bolster ridge with liggers, no boards (rounded verges)
    "thatch": dict(unit="thatch", mat="#a8884f", e_n=6, lk=2.6, w=(0.07, 0.05), th=0.055, gap=0.0, tone=0.14,
                   cap="thatch", boards=False, body_t=0.22),
    # living roof: turf on boards, short meadow grass with a few wildflowers, a log at the eave, verge boards
    "living": dict(unit="turf", mat="#5b7a35", th=0.07, tone=0.18, cap="turf", boards=True, body_t=0.08),
}


class Prism:
    """A convex slab: origin o, frame rows R = (u, v, n), outline poly in (u, v), half thickness ht along n."""
    __slots__ = ("o", "R", "poly", "ht", "rgb", "tag")

    def __init__(self, o, R, poly, ht, rgb, tag=0):
        self.o, self.R, self.poly, self.ht, self.rgb, self.tag = np.asarray(o, float), np.asarray(R, float), poly, ht, rgb, tag


def hsh(*a):
    return float(ST.hsh(*a))


def albedo(mat, tone=0.0):
    """Linear albedo of a palette colour (sRGB hex) with a relative tone shift, as kit3 voxels get it."""
    if isinstance(mat, str):
        e = mat
    else:
        d, name = mat
        e = ST.PAL[d][name] if name in ST.PAL.get(d, {}) else ST.PAL["shared"][name]
    c = np.clip(ST.hexrgb(e) * (1.0 + tone), 0, 1)
    return np.power(c, 2.2).astype(np.float32)


# ---------------------------------------------------------------------------------------------------------------
# Planes and facets
# ---------------------------------------------------------------------------------------------------------------
def spec_planes(sp):
    """[(A, B, C, kind)] of a gable spec: z = A x + B y + C; the spec's height is their minimum in its rect."""
    sl, ze, hw, rc = sp["slope"], sp["zeave"], sp["hw"], sp["rc"]
    top = ze + hw * sl
    out = []
    if sp["ridge"] == "x":
        out.append((0.0, sl, top - sl * rc, "slope"))      # near plane (y < rc), rises toward the ridge
        out.append((0.0, -sl, top + sl * rc, "slope"))     # far plane
    else:
        out.append((sl, 0.0, top - sl * rc, "slope"))
        out.append((-sl, 0.0, top + sl * rc, "slope"))
    for (e0, sg, hz, hs) in sp.get("hips", []):
        k = sg * hs
        if sp["ridge"] == "x":
            out.append((k, 0.0, hz - e0 * k, "hip"))
        else:
            out.append((0.0, k, hz - e0 * k, "hip"))
    if "zmax" in sp:
        out.append((0.0, 0.0, sp["zmax"], "deck"))
    return out


def pz(p, x, y):
    return p[0] * x + p[1] * y + p[2]


def spec_h(sp, x, y):
    if not (sp["x0"] - EPS <= x <= sp["x1"] + EPS and sp["y0"] - EPS <= y <= sp["y1"] + EPS):
        return -np.inf
    return min(pz(p, x, y) for p in spec_planes(sp))


def roof_h(specs, x, y):
    return max(spec_h(sp, x, y) for sp in specs)


def clip_poly(poly, a, b, c, lab):
    """Keep a x + b y + c <= 0. poly: [((x, y), label of the edge starting here)]; new edges get `lab`."""
    out = []
    n = len(poly)
    for i in range(n):
        (P, lp), (Q, _lq) = poly[i], poly[(i + 1) % n]
        fp, fq = a * P[0] + b * P[1] + c, a * Q[0] + b * Q[1] + c
        if fp <= EPS:
            out.append((P, lp))
            if fq > EPS:
                t = fp / (fp - fq)
                out.append(((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])), lab))
        elif fq <= EPS:
            t = fp / (fp - fq)
            out.append(((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])), lp))
    # drop repeated points
    res = []
    for p in out:
        if not res or abs(res[-1][0][0] - p[0][0]) > 1e-7 or abs(res[-1][0][1] - p[0][1]) > 1e-7:
            res.append(p)
    if len(res) > 1 and abs(res[0][0][0] - res[-1][0][0]) < 1e-7 and abs(res[0][0][1] - res[-1][0][1]) < 1e-7:
        res.pop()
    return res if len(res) >= 3 else []


def rect_labelled(x0, x1, y0, y1, labs=("y0", "x1", "y1", "x0")):
    return [((x0, y0), labs[0]), ((x1, y0), labs[1]), ((x1, y1), labs[2]), ((x0, y1), labs[3])]


def clip_rect(poly, x0, x1, y0, y1, lab):
    for (a, b, c) in ((-1, 0, x0), (1, 0, -x1), (0, -1, y0), (0, 1, -y1)):
        poly = clip_poly(poly, a, b, c, lab)
        if not poly:
            return []
    return poly


def facets(sp, bbox, grow=0.0):
    """[(j, plane, poly)] of a spec: the convex polygon where plane j is the spec's surface, inside bbox."""
    pl = spec_planes(sp)
    out = []
    for j, p in enumerate(pl):
        poly = rect_labelled(sp["x0"] - grow, sp["x1"] + grow, sp["y0"] - grow, sp["y1"] + grow)
        for k, q in enumerate(pl):
            if k != j:
                poly = clip_poly(poly, p[0] - q[0], p[1] - q[1], p[2] - q[2], ("plane", k))
                if not poly:
                    break
        if poly:
            poly = clip_rect(poly, bbox[0], bbox[1], bbox[2], bbox[3], "bbox")
        if poly:
            out.append((j, p, poly))
    return out


def area(poly):
    s = 0.0
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i][0], poly[(i + 1) % len(poly)][0]
        s += x0 * y1 - x1 * y0
    return s / 2.0


# ---------------------------------------------------------------------------------------------------------------
# Frames
# ---------------------------------------------------------------------------------------------------------------
def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def plane_frame(p):
    """(u along the contour, v down the slope, n up out of the plane) of a sloped plane."""
    n = unit((-p[0], -p[1], 1.0))
    g = math.hypot(p[0], p[1])
    v = unit((-p[0] / g, -p[1] / g, -g))
    u = unit(np.cross(v, n))
    return u, v, n


def turned(u, v, n, tilt=0.0, yaw=0.0):
    if tilt:
        c, s = math.cos(tilt), math.sin(tilt)
        v, n = v * c + n * s, n * c - v * s
    if yaw:
        c, s = math.cos(yaw), math.sin(yaw)
        u, v = u * c + v * s, v * c - u * s
    return np.stack([u, v, n])


def to_uv(o, R, x, y):
    """(a, b) on the slab plane through o with rows R whose plan position is (x, y)."""
    M = np.array([[R[0][0], R[1][0]], [R[0][1], R[1][1]]])
    return np.linalg.solve(M, np.array([x - o[0], y - o[1]]))


# ---------------------------------------------------------------------------------------------------------------
# Slates
# ---------------------------------------------------------------------------------------------------------------
def row_bounds(row, seed, cv):
    """Joint positions of a course in one unit of run (periodic): sorted fractions in [0, 1)."""
    ws = []
    i = 0
    while sum(ws) < 1.0 - 1e-9:
        ws.append(cv["w"][0] + hsh(row, i, seed, 3) * cv["w"][1])
        i += 1
    s = sum(ws)
    ws = [w / s for w in ws]
    off = hsh(row, seed, 99)
    b = [off]
    for w in ws[:-1]:
        b.append(b[-1] + w)
    return b, ws


def clipped(o, R, poly2d, ht, facet_hp, keep=0.12):
    """The (u, v) outline of a slab (origin o, rows R, outline poly2d, half thickness ht) cut by the facet's
    half-planes in plan, or None when too little is left."""
    corners = [o + aa * R[0] + bb_ * R[1] + ht * R[2] for (aa, bb_) in poly2d]
    cp = [((c[0], c[1]), 0) for c in corners]
    if area(cp) < 0:
        cp = cp[::-1]
    full = abs(area(cp))
    if full < 1e-9:
        return None
    for (a_, b_, c_, lab) in facet_hp:
        cp = clip_poly(cp, a_, b_, c_, lab)
        if not cp:
            return None
    if abs(area(cp)) < keep * full:
        return None
    return [tuple(to_uv(o + ht * R[2], R, q[0][0], q[0][1])) for q in cp]


def ngon(r, n=8, start=0.0, half=False):
    k = n // 2 + 1 if half else n
    span = math.pi if half else 2 * math.pi
    return [(r * math.cos(start + span * i / (k - 1 if half else n)), r * math.sin(start + span * i / (k - 1 if half else n)))
            for i in range(k)]


def rod(P0, P1, r, rgb, tag, out, n=8, half=False, up=None):
    """A log / pole / bolster from P0 to P1: an n-gon prism (half: the top half only, flat side down)."""
    P0, P1 = np.asarray(P0, float), np.asarray(P1, float)
    ax = unit(P1 - P0)
    upv = unit(up if up is not None else (0, 0, 1.0))
    a = unit(np.cross(upv, ax))
    if np.linalg.norm(np.cross(upv, ax)) < 1e-6:
        a = unit(np.cross((1.0, 0, 0), ax))
    b = unit(np.cross(ax, a))
    R = np.stack([a, b, ax])
    poly = ngon(r, n, 0.0, half)
    out.append(Prism((P0 + P1) / 2.0, R, poly, np.linalg.norm(P1 - P0) / 2.0, rgb, tag))


def covering(sp, j, p, poly, cv, seed, tone_seed, tag, out):
    """Lay the covering's units course by course on one facet (plan polygon `poly` of plane p)."""
    g = math.hypot(p[0], p[1])
    if g < 1e-6:
        return
    if cv["unit"] == "turf":
        return turf(sp, j, p, poly, cv, seed, tone_seed, tag, out)
    u0, v0, n0 = plane_frame(p)
    K = math.sqrt(1 + g * g)
    dz = g / cv["e_n"]                   # rise per course: e_n courses per unit of run
    e = K / cv["e_n"]
    L = cv["lk"] * e
    th = cv["th"]
    tilt = math.atan2(th * 1.1, L)
    along_x = abs(u0[0]) > 0.5
    hp = poly_halfplanes(poly)
    xs = [q[0][0] for q in poly]
    ys = [q[0][1] for q in poly]
    zs = [pz(p, x, y) for x, y in zip(xs, ys)]
    zb = sp["zeave"]
    n0i = int(math.floor((min(zs) - zb) / dz)) - 1
    n1i = int(math.ceil((max(zs) - zb + L * g / K) / dz)) + 1
    t0, t1 = (min(xs), max(xs)) if along_x else (min(ys), max(ys))
    mat = cv["mat"]
    unit_kind = cv["unit"]

    def butt(ca, zbutt):
        if along_x:
            return np.array([ca, (zbutt - p[2] - p[0] * ca) / p[1], zbutt])
        return np.array([(zbutt - p[2] - p[1] * ca) / p[0], ca, zbutt])

    for n in range(n0i, n1i + 1):
        row = n % cv["e_n"]
        zbutt = zb + n * dz
        if unit_kind == "barrel":
            # straight columns: a slightly dished pan and a round cover over each joint
            cw = cv["col_w"]
            k0 = int(math.floor(t0 / cw)) - 1
            k1 = int(math.ceil(t1 / cw)) + 1
            for k in range(k0, k1 + 1):
                ca = (k + 0.5) * cw
                kk = k % int(round(1.0 / cw))
                tone = (hsh(row, kk, tone_seed, 1) - 0.5) * cv["tone"]
                rgb = albedo(mat, tone)
                pb = butt(ca, zbutt)
                R = turned(u0, v0, n0, tilt * 0.6, 0.0)
                o = pb - v0 * (L / 2.0) + n0 * (th * 0.8)
                hwid = cw * 0.36
                for (a0, a1, lift) in ((-hwid, -hwid / 3, 0.006), (-hwid / 3, hwid / 3, 0.0), (hwid / 3, hwid, 0.006)):
                    uv = clipped(o + n0 * lift, R, [(a0, -L / 2), (a1, -L / 2), (a1, L / 2), (a0, L / 2)], th / 2, hp)
                    if uv:
                        out.append(Prism(o + n0 * lift, R, uv, th / 2, rgb, tag))
                # the cover: a half-round tile over the joint between this column and the next, tapering up-slope
                cb = butt(ca + cw / 2.0, zbutt)
                rr = cw * 0.21
                Rc = turned(u0, v0, n0, tilt * 0.6, 0.0)
                oc = cb - v0 * (L / 2.0) + n0 * (th * 1.6)
                nseg = 6
                for q in range(nseg):
                    t_a = math.pi * q / nseg
                    t_b = math.pi * (q + 1) / nseg
                    tm = (t_a + t_b) / 2
                    nrm = math.cos(tm) * Rc[0] + math.sin(tm) * Rc[2]
                    tang = -math.sin(tm) * Rc[0] + math.cos(tm) * Rc[2]
                    Rq = np.stack([tang, Rc[1], nrm])
                    half = rr * math.sin((t_b - t_a) / 2) + 0.002
                    oq = oc + nrm * (rr - 0.005)
                    uv = clipped(oq, Rq, [(-half, -L / 2), (half, -L / 2), (half, L / 2), (-half, L / 2)], 0.005, hp, keep=0.3)
                    if uv:
                        out.append(Prism(oq, Rq, uv, 0.005, rgb * 1.04, tag))
            continue
        b, ws = row_bounds(row, seed, cv)
        for k0 in range(int(math.floor(t0)) - 1, int(math.ceil(t1)) + 1):
            for i, (bb, w) in enumerate(zip(b, ws)):
                a0 = k0 + bb
                a1 = a0 + w
                if a1 < t0 - 0.05 or a0 > t1 + 0.05:
                    continue
                ca = (a0 + a1) / 2.0
                pb = butt(ca, zbutt)
                yaw = (hsh(row, i, seed, 5) - 0.5) * math.radians(2.0)
                R = turned(u0, v0, n0, tilt, yaw)
                o = pb - v0 * (L / 2.0) + n0 * (th * 1.05)
                hwid = (w - cv["gap"]) / 2.0
                tone = (hsh(row, i, k0 % 7, tone_seed) - 0.5) * cv["tone"]
                if unit_kind == "slab":
                    uv = clipped(o, R, [(-hwid, -L / 2), (hwid, -L / 2), (hwid, L / 2), (-hwid, L / 2)], th / 2, hp)
                    if uv:
                        out.append(Prism(o, R, uv, th / 2.0, albedo(mat, tone), tag))
                    continue
                # split boards (log cabin) and straw bundles (thatch): strips of uneven thickness and length
                ns = 3 if unit_kind == "boards" else 4
                ns += int(hsh(row, i, 43) * 2)
                sw_ = 2 * hwid / ns
                for q in range(ns):
                    ua = -hwid + q * sw_
                    ub = ua + sw_ - (0.002 if unit_kind == "boards" else 0.0)
                    if unit_kind == "boards":
                        vbq = L / 2 - hsh(row, i, q, 47) * 0.02
                        tq = th * (0.75 + 0.35 * hsh(row, i, q, 53))
                        tn = tone + (hsh(row, i, q, 59) - 0.5) * 0.08
                    else:
                        vbq = L / 2 - hsh(row, i, q, 47) * 0.035
                        tq = th * (0.7 + 0.5 * hsh(row, i, q, 53))
                        tn = tone + (hsh(row, i, q, 59) - 0.5) * 0.16
                    oq = o + n0 * (tq - th) * 0.5
                    uv = clipped(oq, R, [(ua, -L / 2), (ub, -L / 2), (ub, vbq), (ua, vbq)], tq / 2, hp)
                    if uv:
                        out.append(Prism(oq, R, uv, tq / 2.0, albedo(mat, tn), tag))
        if unit_kind == "boards" and cv.get("poles") and row % cv["poles"] == 1:
            # weight pole lying across the boards along the contour, as far as the facet reaches
            zp = zbutt - dz * 0.4
            ts = np.linspace(t0 - 0.3, t1 + 0.3, 200)
            ok = [all(a_ * q[0] + b_ * q[1] + c_ <= -0.02 for (a_, b_, c_, _l) in hp) for q in (butt(t, zp) for t in ts)]
            if any(ok):
                idx = [i for i, v in enumerate(ok) if v]
                r = 0.035
                s0 = butt(ts[idx[0]], zp) + n0 * (th * 1.6 + r)
                s1 = butt(ts[idx[-1]], zp) + n0 * (th * 1.6 + r)
                rod(s0, s1, r, albedo("#6b4a2e", (hsh(n, 77) - 0.5) * 0.1), tag, out, n=8, up=n0)


def turf(sp, j, p, poly, cv, seed, tone_seed, tag, out):
    """Living roof: a turf mat on the plane, grass tufts of thin blades and a few wildflowers. The pattern repeats every
    unit in plan (hashes on the cell-relative position)."""
    u0, v0, n0 = plane_frame(p)
    R = np.stack([u0, v0, n0])
    hp = poly_halfplanes(poly)
    th = cv["th"]
    o = np.array([poly[0][0][0], poly[0][0][1], pz(p, *poly[0][0])])
    uv = [tuple(to_uv(o, R, q[0][0], q[0][1])) for q in poly]
    out.append(Prism(o + n0 * (th / 2), R, uv, th / 2, albedo("#4a3a26"), tag))       # soil mat
    out.append(Prism(o + n0 * (th + 0.006), R, uv, 0.006, albedo(cv["mat"], -0.1), tag))  # grass base
    xs = [q[0][0] for q in poly]
    ys = [q[0][1] for q in poly]
    step = 0.045
    grass = [albedo(cv["mat"], t) for t in (-0.15, 0.0, 0.12, 0.25)]
    flowers = [albedo("#e8cf4a"), albedo("#f2efe6"), albedo("#9b6cc4"), albedo("#d9608a")]
    for gx in np.arange(math.floor(min(xs) / step) * step, max(xs) + step, step):
        for gy in np.arange(math.floor(min(ys) / step) * step, max(ys) + step, step):
            cx_, cy_ = (gx % 1.0), (gy % 1.0)
            ix, iy = int(round(cx_ / step)), int(round(cy_ / step))
            jx = (hsh(ix, iy, 3) - 0.5) * step * 0.9
            jy = (hsh(ix, iy, 5) - 0.5) * step * 0.9
            x, y = gx + jx, gy + jy
            if any(a_ * x + b_ * y + c_ > -0.01 for (a_, b_, c_, _l) in hp):
                continue
            base = np.array([x, y, pz(p, x, y)]) + n0 * (th + 0.01)
            nb = 3 + int(hsh(ix, iy, 7) * 3)
            for q in range(nb):
                ang = hsh(ix, iy, q, 11) * 2 * math.pi
                lean = 0.25 + hsh(ix, iy, q, 13) * 0.45
                hgt = 0.035 + hsh(ix, iy, q, 17) * 0.04
                d = unit(n0 + lean * (math.cos(ang) * u0 + math.sin(ang) * v0))
                side = unit(np.cross(d, n0) if np.linalg.norm(np.cross(d, n0)) > 1e-6 else u0)
                Rb = np.stack([side, d, unit(np.cross(side, d))])
                ob = base + d * (hgt / 2)
                out.append(Prism(ob, Rb, [(-0.006, -hgt / 2), (0.006, -hgt / 2), (0.0015, hgt / 2), (-0.0015, hgt / 2)],
                                 0.0016, grass[int(hsh(ix, iy, q, 19) * 4) % 4], tag))
            if hsh(ix, iy, 23) > 0.955:          # a wildflower: a short stem and a small head
                hgt = 0.06 + hsh(ix, iy, 29) * 0.03
                top = base + n0 * hgt
                rod(base, top, 0.004, grass[1], tag, out, n=4)
                fc = flowers[int(hsh(ix, iy, 31) * 4) % 4]
                out.append(Prism(top + n0 * 0.006, R, ngon(0.013, 6), 0.007, fc, tag))


def poly_halfplanes(poly):
    """Half-planes (a, b, c, label) of a convex ccw polygon: a x + b y + c <= 0 inside."""
    hp = []
    m = len(poly)
    sgn = 1.0 if area(poly) > 0 else -1.0
    for i in range(m):
        (x0, y0), (x1, y1) = poly[i][0], poly[(i + 1) % m][0]
        # inside is to the left of the edge for ccw: (x1-x0)(y-y0) - (y1-y0)(x-x0) >= 0
        a, b = sgn * (y1 - y0), -sgn * (x1 - x0)
        c = -(a * x0 + b * y0)
        hp.append((a, b, c, poly[i][1]))
    return hp


# ---------------------------------------------------------------------------------------------------------------
# Trim: caps, valleys, boards, decks, the roof body
# ---------------------------------------------------------------------------------------------------------------
def strip(P0, P1, n, side, width, th, lift, rgb, seg, tag, out, inset=0.0):
    """Slab(s) lying on a plane with normal n along the segment P0-P1, reaching `width` to `side` (unit vector in the
    plane, perpendicular to the segment), split every `seg` units with a small joint."""
    P0, P1 = np.asarray(P0, float), np.asarray(P1, float)
    d = P1 - P0
    ln = np.linalg.norm(d)
    if ln < 1e-4:
        return
    u = d / ln
    v = unit(side)
    R = np.stack([u, v, unit(n)])
    k = max(1, int(round(ln / seg))) if seg else 1
    step = ln / k
    for i in range(k):
        a0 = i * step + (0.004 if seg else 0.0)
        a1 = (i + 1) * step - (0.004 if seg else 0.0)
        o = P0 + R[2] * lift
        poly = [(a0, -inset), (a1, -inset), (a1, width), (a0, width)]
        out.append(Prism(o, R, poly, th / 2.0, rgb, tag))


def edge_segments(poly):
    m = len(poly)
    for i in range(m):
        yield poly[i][0], poly[(i + 1) % m][0], poly[i][1]


def cap(P0, P1, p, q, pl, cv, tag, out):
    """Ridge / hip / deck-edge cap along the crease P0-P1 between planes p and q."""
    th = cv["th"]
    kind = cv["cap"]
    np_ = plane_frame(p)[2] if math.hypot(p[0], p[1]) > 1e-6 else np.array([0, 0, 1.0])
    nq = plane_frame(q)[2] if math.hypot(q[0], q[1]) > 1e-6 else np.array([0, 0, 1.0])
    up = unit(np_ + nq)
    if kind == "stone":
        capc = albedo((D, "stone_dark"), -0.42)
        for (pp, nn) in ((p, np_), (q, nq)):
            d = unit(P1 - P0)
            side = unit(np.cross(nn, d))
            tp = (P0 + P1) / 2.0 + side * 0.05
            if pz(pp, tp[0], tp[1]) > min(pz(r, tp[0], tp[1]) for r in pl) + 1e-4:
                side = -side
            strip(P0, P1, nn, side, 0.085, 0.024, th * 2.35, capc, 0.25, tag, out, inset=0.012)
        return
    ln = np.linalg.norm(P1 - P0)
    d = (P1 - P0) / max(ln, 1e-9)
    if kind == "clay":
        segl = 0.33
        k = max(1, int(round(ln / segl)))
        for i in range(k):
            a0, a1 = ln * i / k, ln * (i + 1) / k + 0.01
            tone = (hsh(i, 61) - 0.5) * cv["tone"]
            o = up * (th * 2.2)
            rod(P0 + d * a0 + o, P0 + d * a1 + o, 0.062, albedo(cv["mat"], tone - 0.05), tag, out, n=12, half=True, up=up)
        return
    if kind == "log":
        rod(P0 + up * (th * 1.8), P1 + up * (th * 1.8), 0.06, albedo("#6b4a2e"), tag, out, n=10, half=True, up=up)
        return
    if kind == "thatch":
        rod(P0 + up * 0.06, P1 + up * 0.06, 0.11, albedo(cv["mat"], -0.06), tag, out, n=12, up=up)
        side = unit(np.cross(up, d))
        for sg in (1, -1):                       # liggers: thin hazel rods along the bolster's flanks
            o = up * 0.1 + side * sg * 0.085
            rod(P0 + o, P1 + o, 0.009, albedo("#7a5b34"), tag, out, n=6)
        return
    if kind == "turf":
        rod(P0 + up * (th * 0.6), P1 + up * (th * 0.6), 0.07, albedo(cv["mat"], -0.05), tag, out, n=12, half=True, up=up)


def trim(specs, si, sp, fac, cv, bbox, tag, out):
    th = cv["th"]
    timber = albedo((D, "timber"), -0.02)
    lead = albedo(("shared", "lead"))
    body_rgb = {"thatch": albedo(cv["mat"], -0.22), "living": albedo("#4a3a26")}.get(
        next((k for k, v in COVERS.items() if v is cv), ""), timber * 0.7)
    pl = spec_planes(sp)
    done = set()
    for (j, p, poly) in fac:
        sloped = math.hypot(p[0], p[1]) > 1e-6
        u0, v0, n0 = plane_frame(p) if sloped else (np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, 1.0]))
        for (A, B, lab) in edge_segments(poly):
            P0 = np.array([A[0], A[1], pz(p, *A)])
            P1 = np.array([B[0], B[1], pz(p, *B)])
            if isinstance(lab, tuple) and lab[0] == "plane":
                k = lab[1]
                key = (min(j, k), max(j, k), round(A[0] + B[0], 2), round(A[1] + B[1], 2))
                if key in done:
                    continue
                done.add(key)
                cap(P0, P1, p, pl[k], pl, cv, tag, out)
            elif lab in ("x0", "x1", "y0", "y1") and sloped:
                outward = np.array({"x0": (-1, 0, 0), "x1": (1, 0, 0), "y0": (0, -1, 0), "y1": (0, 1, 0)}[lab], float)
                verge = lab in sp.get("verge", ())
                d = unit(P1 - P0)
                down = unit(np.cross(outward, d))
                if down[2] > 0:
                    down = -down
                if cv["cap"] == "turf" and not verge:
                    # the eave log that holds the turf, on short pegs
                    rod(P0 + n0 * 0.05 - outward * 0.01, P1 + n0 * 0.05 - outward * 0.01, 0.04, albedo("#6b4a2e"), tag, out,
                        n=8)
                    continue
                if cv.get("purlins") and verge:
                    # log cabin: purlin and plate log ends standing out past the verge, under the boards
                    for f in (0.02, 0.5, 0.98):
                        Pm = P0 + (P1 - P0) * f
                        Pm = Pm - np.array([0, 0, 0.13])
                        rod(Pm - outward * 0.3, Pm + outward * 0.22, 0.055, albedo("#7a5636", (hsh(f, 3) - 0.5) * 0.1),
                            tag, out, n=10)
                    continue
                if not cv.get("boards", True):
                    continue
                h = 0.13 if verge else 0.10
                o0 = P0 + outward * 0.012
                o1 = P1 + outward * 0.012
                strip(o0, o1, outward, down, h, 0.03, 0.0, timber, 0.0, tag, out, inset=-0.004)
        # roof body under the covering (its eave and verge edges show as the board backing)
        bt = cv.get("body_t", 0.10)
        if sloped:
            R = np.stack([u0, v0, n0])
            o = np.array([poly[0][0][0], poly[0][0][1], pz(p, *poly[0][0])])
            uv = [tuple(to_uv(o, R, q[0][0], q[0][1])) for q in poly]
            out.append(Prism(o - n0 * (bt / 2 + 0.002), R, uv,
                             bt / 2, body_rgb, tag))
        else:
            # flat deck: lead sheet with roll seams every half unit
            R = np.stack([np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0])])
            o = np.array([0.0, 0.0, p[2]])
            uv = [(q[0][0], q[0][1]) for q in poly]
            out.append(Prism(o + R[2] * 0.012, R, uv, 0.012, lead, tag))
            xs = [q[0][0] for q in poly]
            ys = [q[0][1] for q in poly]
            ax = 0 if sp["ridge"] == "x" else 1
            lo_, hi_ = (min(xs), max(xs)) if ax == 0 else (min(ys), max(ys))
            k = math.ceil(lo_ * 2)
            while k / 2.0 < hi_:
                c = k / 2.0
                seg = clip_poly([(q[0], 0) for q in poly], *((1, 0, -(c + 0.012)) if ax == 0 else (0, 1, -(c + 0.012))), 0)
                seg = clip_poly(seg, *((-1, 0, c - 0.012) if ax == 0 else (0, -1, c - 0.012)), 0) if seg else []
                if seg:
                    out.append(Prism(o + R[2] * 0.03, R, [(q[0][0], q[0][1]) for q in seg], 0.012, lead * 1.1, tag))
                k += 1


def valleys(specs, bbox, cv, tags, out):
    """Lead strips along the creases between specs (cross gables, dormers): sampled on a fine grid, a line per pair of
    facets, a wing on each plane over the slates' cut edges."""
    lead = {"thatch": albedo(cv["mat"], -0.12), "turf": albedo(cv.get("mat", "#5b7a35"), -0.08),
            "log": albedo("#7a5636")}.get(cv["cap"], albedo(("shared", "lead")))
    st = 0.02
    xs = np.arange(bbox[0], bbox[1], st)
    ys = np.arange(bbox[2], bbox[3], st)
    if len(specs) < 2:
        return
    PL = [spec_planes(sp) for sp in specs]
    who = np.full((len(xs), len(ys), 2), -1, int)
    H = np.full((len(xs), len(ys)), -np.inf)
    for si, sp in enumerate(specs):
        X, Y = xs[:, None], ys[None, :]
        inr = (X >= sp["x0"]) & (X <= sp["x1"]) & (Y >= sp["y0"]) & (Y <= sp["y1"])
        hp = np.stack([p[0] * X + p[1] * Y + p[2] + 0 * X * Y for p in PL[si]])
        h = np.where(inr, hp.min(0), -np.inf)
        j = hp.argmin(0)
        better = h > H + 1e-9
        H = np.where(better, h, H)
        who[..., 0] = np.where(better, si, who[..., 0])
        who[..., 1] = np.where(better, j, who[..., 1])
    pts = {}
    for dx, dy in ((1, 0), (0, 1)):
        a = who[:len(xs) - dx, :len(ys) - dy]
        b = who[dx:, dy:]
        m = (a[..., 0] != b[..., 0]) & (a[..., 0] >= 0) & (b[..., 0] >= 0)
        for (i, jj) in zip(*np.nonzero(m)):
            ka, kb = tuple(a[i, jj]), tuple(b[i, jj])
            xq, yq = xs[i] + dx * st / 2, ys[jj] + dy * st / 2
            if abs(pz(PL[ka[0]][ka[1]], xq, yq) - pz(PL[kb[0]][kb[1]], xq, yq)) > 0.03:
                continue                              # a step (dormer cheek), not a crease
            key = (min(ka, kb), max(ka, kb))
            pts.setdefault(key, []).append((xs[i] + dx * st / 2, ys[jj] + dy * st / 2))
    for (fa, fb), P in pts.items():
        if len(P) < 4:
            continue
        pa, pb = PL[fa[0]][fa[1]], PL[fb[0]][fb[1]]
        P = np.array(P)
        c = P.mean(0)
        uu, ss, vt = np.linalg.svd(P - c)
        d = vt[0]
        t = (P - c) @ d
        A2 = c + d * t.min()
        B2 = c + d * t.max()
        P0 = np.array([A2[0], A2[1], pz(pa, *A2)])
        P1 = np.array([B2[0], B2[1], pz(pa, *B2)])
        tag = tags.get(fa[0], 0) if tags.get(fa[0], 0) else tags.get(fb[0], 0)
        for pp in (pa, pb):
            nn = plane_frame(pp)[2] if math.hypot(pp[0], pp[1]) > 1e-6 else np.array([0, 0, 1.0])
            dd = unit(P1 - P0)
            side = unit(np.cross(nn, dd))
            for sg in (1, -1):
                tp = (P0 + P1) / 2 + side * sg * 0.05
                if abs(roof_h(specs, tp[0], tp[1]) - pz(pp, tp[0], tp[1])) < 1e-3:
                    strip(P0, P1, nn, side * sg, 0.07, 0.012, cv["th"] * 2.2, lead, 0.0, tag, out, inset=0.0)
                    break


def split_rect(poly, r):
    """(inside part, [outside parts]) of a convex labelled polygon against a plan rect."""
    inside = clip_rect(poly, r[0], r[1], r[2], r[3], "split")
    outs = []
    rest = poly
    for (a, b, c) in ((1, 0, -r[0]), (-1, 0, r[1]), (0, 1, -r[2]), (0, -1, r[3])):
        if not rest:
            break
        o = clip_poly(rest, a, b, c, "split")          # the part beyond this side of the rect
        if o:
            outs.append(o)
        rest = clip_poly(rest, -a, -b, -c, "split")
    return inside, outs


def refine(specs, si, fac):
    """Cut each facet of spec si where another spec's roof lies above it (the back of a dormer inside the main roof,
    a cross gable meeting the main roof in a valley): inside that spec's rect, keep only where this plane is higher
    than its plane active there. Edges made here are labelled ("spec", k)."""
    out = []
    for (j, p, poly) in fac:
        parts = [poly]
        for k, sk in enumerate(specs):
            if k == si:
                continue
            r = (sk["x0"], sk["x1"], sk["y0"], sk["y1"])
            nxt = []
            for q in parts:
                ins, outs = split_rect(q, r)
                nxt += outs
                if ins:
                    cxy = np.mean([v[0] for v in ins], 0)
                    pk = spec_planes(sk)
                    l = int(np.argmin([pz(pl_, cxy[0], cxy[1]) for pl_ in pk]))
                    pl_ = pk[l]
                    ins = clip_poly(ins, pl_[0] - p[0], pl_[1] - p[1], pl_[2] - p[2], ("spec", k))
                    if ins:
                        nxt.append(ins)
            parts = nxt
        out += [(j, p, q) for q in parts if abs(area(q)) > 1e-6]
    return out


def build(specs, bbox, cover="slate", seed=4, tone_seed=4, tags=None):
    """Every solid of the covering over bbox (x0, x1, y0, y1), padded. tags: spec index -> tag (dormer: own)."""
    cv = COVERS[cover]
    tags = tags or {}
    pad = 0.6
    bb = (bbox[0] - pad, bbox[1] + pad, bbox[2] - pad, bbox[3] + pad)
    out = []
    for si, sp in enumerate(specs):
        tag = tags.get(si, 0)
        fac = refine(specs, si, facets(sp, bb))
        fac_grow = refine(specs, si, facets(sp, bb, grow=0.015))   # slates run a little past the eave and verge
        for (j, p, poly) in fac_grow:
            others = [s for k, s in enumerate(specs) if k != si]
            mine = []
            covering(sp, j, p, poly, cv, seed, tone_seed, tag, mine)
            for pr in mine:                           # drop slates that lie under another roof (valleys, dormers)
                if abs(area([(q, 0) for q in pr.poly])) > 0.3:
                    out.append(pr)                    # a whole-facet mat (turf, soil): the facet is already cut
                    continue
                c = pr.o
                if others and max(spec_h(s, c[0], c[1]) for s in others) > pz(p, c[0], c[1]) + 0.02:
                    continue
                out.append(pr)
        trim(specs, si, sp, fac, cv, bb, tag, out)
    valleys(specs, bb, cv, tags, out)
    return out


# ---------------------------------------------------------------------------------------------------------------
# Meshes
# ---------------------------------------------------------------------------------------------------------------
def ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    return list(poly) if a > 0 else list(poly)[::-1]


def to_bmesh(prisms, offset=(0.0, 0.0, 0.0), bevel=0.0035):
    bm = bmesh.new()
    col = bm.faces.layers.float_color.new("Col")
    off = np.asarray(offset, float)
    for pr in prisms:
        poly = ccw(pr.poly)
        if len(poly) < 3:
            continue
        lo = [bm.verts.new(tuple(pr.o + off + a * pr.R[0] + b * pr.R[1] - pr.ht * pr.R[2])) for (a, b) in poly]
        hi = [bm.verts.new(tuple(pr.o + off + a * pr.R[0] + b * pr.R[1] + pr.ht * pr.R[2])) for (a, b) in poly]
        m = len(poly)
        fs = [bm.faces.new(lo[::-1]), bm.faces.new(hi)]
        for q in range(m):
            fs.append(bm.faces.new((lo[q], lo[(q + 1) % m], hi[(q + 1) % m], hi[q])))
        c = (float(pr.rgb[0]), float(pr.rgb[1]), float(pr.rgb[2]), 1.0)
        for f in fs:
            f[col] = c
    bm.normal_update()
    if bevel > 0:
        edges = [e for e in bm.edges if e.calc_length() > bevel * 4]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def clip(bm, rects):
    """A new bmesh: the part of bm over the union of plan rectangles (x0, x1, y0, y1), cut faces closed."""
    out = bmesh.new()
    me_tmp = None
    import bpy
    for r in rects:
        b = bm.copy()
        for (co, no) in (((r[0], 0, 0), (-1, 0, 0)), ((r[1], 0, 0), (1, 0, 0)), ((0, r[2], 0), (0, -1, 0)),
                         ((0, r[3], 0), (0, 1, 0))):
            geom = list(b.verts) + list(b.edges) + list(b.faces)
            res = bmesh.ops.bisect_plane(b, geom=geom, dist=1e-7, plane_co=co, plane_no=no, clear_outer=True)
            cut = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if cut:
                res2 = bmesh.ops.holes_fill(b, edges=[e for e in cut if e.is_valid and e.is_boundary], sides=0)
                col = b.faces.layers.float_color.get("Col")
                for f in res2.get("faces", []):
                    nb = [g for e in f.edges for g in e.link_faces if g is not f]
                    if nb and col is not None:
                        c = nb[0][col]
                        f[col] = (c[0] * 0.8, c[1] * 0.8, c[2] * 0.8, 1.0)
        if me_tmp is None:
            me_tmp = bpy.data.meshes.new("_clip_tmp")
        b.to_mesh(me_tmp)
        out.from_mesh(me_tmp)
        b.free()
    if me_tmp is not None:
        bpy.data.meshes.remove(me_tmp)
    return out


def rect_sub(r, e):
    """r minus e as a list of rects."""
    x0, x1, y0, y1 = r
    ex0, ex1, ey0, ey1 = max(e[0], x0), min(e[1], x1), max(e[2], y0), min(e[3], y1)
    if ex0 >= ex1 or ey0 >= ey1:
        return [r]
    out = []
    if ey0 > y0:
        out.append((x0, x1, y0, ey0))
    if ey1 < y1:
        out.append((x0, x1, ey1, y1))
    if ex0 > x0:
        out.append((x0, ex0, ey0, ey1))
    if ex1 < x1:
        out.append((ex1, x1, ey0, ey1))
    return out


def rects_sub(rs, e):
    return [q for r in rs for q in rect_sub(r, e)]
