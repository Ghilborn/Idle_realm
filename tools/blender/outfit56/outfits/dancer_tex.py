"""Sheets of the dancer (female): "dnctop" (strapless top, unrolled: u = angle, v = bottom to top edge), "dncscarf" (hip scarf: lower layer, upper layer with the lozenges,
edge braid, plain ribbon) and "dnclace" (scalloped lace, repeats along u; opaque, its holes are dark), "dncvelvet" (crushed velvet, seamless).

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/dancer_tex.py -- "<FOLDER>/source/tex"
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from scipy.interpolate import PchipInterpolator
from texkit import Strokes, fbm, leaf, lerp, noise, normal_map, plant, ramp, ring, scroll_band, sstep, write

GOLD = np.array([0.53, 0.405, 0.245]); WINE = np.array([0.345, 0.105, 0.135]); WINE2 = np.array([0.350, 0.088, 0.128]); TEAL = np.array([0.160, 0.225, 0.252]); GREY = np.array([0.46, 0.315, 0.285]); DUSTY = np.array([0.335, 0.225, 0.185])
MAUVE = np.array([0.355, 0.195, 0.195]); LACE = np.array([0.370, 0.185, 0.205]); TIE = np.array([0.315, 0.115, 0.145])
# shared with dancer.py: edges of the top (metres above the floor over |angle|), scallops of the lace, rows of the scarf sheet
_sym = lambda xs, ys: (lambda t, f=PchipInterpolator(xs, ys): f(np.abs(((np.asarray(t, float) + 180) % 360) - 180)))
TOP_LO = _sym([0, 30, 60, 90, 130, 180], [1.350, 1.338, 1.320, 1.306, 1.297, 1.295]); TOP_HI = _sym([0, 25, 45, 58, 74, 92, 115, 180], [1.519, 1.523, 1.530, 1.531, 1.506, 1.458, 1.436, 1.426])
SCAL = 0.034; LW = lambda L: 0.045 + 0.011 * np.abs(np.sin(np.pi * L / SCAL)) ** 0.7; LTOP, LH = 0.058, 0.068
SPLIT, SEND = 0.42, 0.90; EDGE = (0.905, 0.940); PLAIN = (0.948, 0.985)


def thread(col, g, f):
    return ramp(col * 0.30, col, np.minimum(col * 1.55, 1), (g - 0.55) * 1.7 + 0.06 * f)


def sew(C, H, R, M, s, col, amp=1.5, metal=0.40, a=1.0):
    """lay the strokes over the cloth, with a soft shadow round them"""
    m, g = s.raster(*H.shape); from_ = C * (1 - 0.30 * np.clip(__import__("scipy.ndimage", fromlist=["x"]).gaussian_filter(m, 4) - m, 0, 1))[..., None]; m = m * a
    return lerp(from_, thread(col, g, 0 * g), m), H * (1 - m) + amp * g * m, R * (1 - m) + (0.46 if metal else 0.8) * m, M * (1 - m) + metal * m


def flower(s, x, y, r, th, n=6, kx=1.0):
    for k in range(n):
        a = np.pi / 2 + k * 2 * np.pi / n; t = np.linspace(0.25, 1, 8); s.add(np.column_stack([x + kx * r * t * np.cos(a), y + r * t * np.sin(a)]), [th * 0.7, th * 1.9, th * 1.7, th * 0.4])
    ring(s, x, y, r * 0.17, th * 0.8)


def lozenge(s, x, y, a, b, th):
    s.add([[x - a, y], [x, y + b], [x + a, y], [x, y - b], [x - a, y], [x, y + b]], th)


def top(d):
    w, h = 4096, 704; Y, X = np.mgrid[0:h, 0:w]; th = X / w * 360 - 180; a = np.abs(th); lo, hi = TOP_LO(np.arange(w) / w * 360 - 180), TOP_HI(np.arange(w) / w * 360 - 180); tall = hi - lo; hb = (Y + 0.5) / h * tall[None]; ht = tall[None] - hb
    xa = np.arange(w) / w * 360 - 180; aa = np.abs(xa); lb = 0.036 + 0.026 * np.clip(1 - aa / 58, 0, 1) ** 1.1 + 0.010 * np.clip(1 - (180 - aa) / 34, 0, 1); ub = 0.038
    f = noise(h, w, 0.8, 11, 7); wv = np.sin(2 * np.pi * X / 8) * np.sin(2 * np.pi * Y / 8); big = fbm(h, w, 70, 12, 3); H = 0.10 * wv + 0.06 * f; R = np.full((h, w), 0.86); M = np.zeros((h, w)); t = 0.05 * f + 0.07 * wv + 0.07 * big
    tone = lambda c: ramp(c * 0.42, c, np.minimum(c * 1.7 + 0.02, 1), t); low = hb < lb[None]; upp = ht < ub; mid = ~low & ~upp; q = np.minimum(a, 180 - a); red = q < 36; strip = np.abs(q - 40) < 4.2
    # the red silk gathers a little above the lower band and toward the lacing
    ga = np.sin(2 * np.pi * (hb / 0.0085 + 0.7 * np.sin(th * 0.16) + 0.5 * big)) * np.exp(-np.maximum(hb - lb[None], 0) / 0.022) * sstep(38, 30, q); ga2 = np.sin(2 * np.pi * th / 1.5 + 2 * big) * np.exp(-(q / 9) ** 2) * mid
    C = tone(TEAL); C = np.where((red & mid)[..., None], ramp(WINE2 * 0.40, WINE2, np.minimum(WINE2 * 1.6 + 0.03, 1), 0.10 * big + 0.03 * f + 0.17 * ga + 0.10 * ga2), C); C = np.where((strip & mid)[..., None], tone(WINE * 0.92), C); C = np.where(upp[..., None], tone(WINE), C)
    R = np.where(red & mid, 0.58, R); H = H + (0.9 * ga + 0.6 * ga2) * (red & mid)
    px = lambda ang: (ang + 180) / 360 * w; zy = lambda ang, up: np.interp(ang, xa, tall) ** -1 * up * h; k = 4311.0
    s = Strokes()                                                                                     # muted damask on silk and on the blue sides
    for c in (0, 180, -180):
        for sg in (1, -1):
            z0 = np.interp(c + sg * 20, xa, lb, period=360) + 0.004; y0 = zy(((c + sg * 21 + 180) % 360) - 180, z0); plant(s, px(c + sg * 21), y0, 0.062 * k, sg, 6.5); plant(s, px(c + sg * 11.5), y0 + 40, 0.040 * k, -sg, 5.0)
    C, H, R, M = sew(C, H, R, M, s, GREY, 1.0, 0.0, 0.62)
    s = Strokes()
    for c in (52, 66, 80, 94, 108, 122):
        for sg in (1, -1):
            plant(s, px(sg * c), zy(sg * c, 0.040), 0.050 * k, 1 if c % 4 else -1, 5.0)
    C, H, R, M = sew(C, H, R, M, s, WINE * 1.05, 0.8, 0.0, 0.55); keep = low | upp; Cb = np.where(low[..., None], tone(TEAL), tone(WINE)); C = np.where(keep[..., None], Cb, C); H = np.where(keep, 0.10 * wv + 0.06 * f, H); R = np.where(keep, 0.86, R)
    s = Strokes(); xs = np.arange(-20, w + 20, 6.0); an = xs / w * 360 - 180; L_ = np.interp(an, xa, lb, period=360); T_ = np.interp(an, xa, tall, period=360); put = lambda up, wd: s.add(np.column_stack([xs, up / T_ * h]), wd)
    for up in (L_, L_ - 0.0045, T_ - ub, T_ - ub + 0.0045, T_ - 0.0045):                              # double cords along both borders
        put(up, 5.0)
    put(0 * L_ + 0.0050, 5.0)
    n = 44                                                                                            # flowers and small lozenges along the borders
    for i in range(n):
        x = (i + 0.5) * w / n; t_ = np.interp(x / w * 360 - 180, xa, tall); l_ = np.interp(x / w * 360 - 180, xa, lb); ky = h / t_; y = (t_ - ub / 2 - 0.0010) * ky
        (flower(s, x, y, 0.0105 * k, 5.0) if i % 2 == 0 else (lozenge(s, x, y, 0.0075 * k, 0.0070 * k, 4.5), ring(s, x, y, 0.0025 * k, 4.0)))
        y = (0.0075 + (l_ - 0.0095) / 2) * ky
        if abs(x / w * 360 - 180) > 7:
            (flower(s, x, y, 0.0100 * k, 5.0, 5) if i % 2 else (lozenge(s, x, y, 0.0085 * k, 0.0080 * k, 4.5), leaf(s, x, y - 24, np.pi / 2, 48, 8)))
    vx = np.arange(-20, w + 20, 5.0); s.add(np.column_stack([vx, (np.interp(vx / w * 360 - 180, xa, tall) - ub / 2 - 0.001 + 0.0055 * np.sin(vx / w * n * np.pi)) / np.interp(vx / w * 360 - 180, xa, tall) * h]), 3.4)
    for c in (180, -180, 0):                                                                          # upright spray in the point of the lower border
        x = px(c); l_ = np.interp(0 if c == 0 else 180, xa, lb); t_ = np.interp(0 if c == 0 else 180, xa, tall); s.add([[x, 0.006 / t_ * h], [x, l_ / t_ * h]], 6)
        for u in (0.2, 0.42, 0.62):
            for sg in (1, -1):
                leaf(s, x, (0.006 + u * l_) / t_ * h, np.pi / 2 - sg * 0.85, 0.017 * k * (1.1 - u), 9)
    for c in (0, 180, -180):                                                                          # zigzag braid on the strips between red and blue
        for sg in (1, -1):
            for off, zig in ((36.3, 0), (43.8, 0), (40, 1)):
                ang = c + sg * off; an1 = ((ang + 180) % 360) - 180; t_ = np.interp(an1, xa, tall); l_ = np.interp(an1, xa, lb); z = np.arange(l_ + 0.002, t_ - ub - 0.001, 0.0008); x = px(ang) + zig * 0.0052 * k * (2 * np.abs(((z / 0.011) % 1) - 0.5) - 0.5) * 2; s.add(np.column_stack([x, z / t_ * h]), 4.6 if zig else 4.2)
    C, H, R, M = sew(C, H, R, M, s, GOLD)
    for up, bw in ((hb, 0.0038), (ht, 0.0038)):
        e = up < bw; C = np.where(e[..., None], DUSTY * (0.9 + 0.25 * np.sin(2 * np.pi * (X + Y) / 14))[..., None], C)
    write(d, "dnctop", C, normal_map(H, 1.4), np.ones((h, w)), R, M)


def scarf(d):
    w, h = 4096, 1024; Y, X = np.mgrid[0:h, 0:w]; v = (Y + 0.5) / h; f = noise(h, w, 0.8, 21, 9); g2 = noise(h, w, 9, 22, 0.8); wv = np.sin(2 * np.pi * X / 8) * np.sin(2 * np.pi * Y / 8); big = fbm(h, w, 80, 23, 3); t = 0.07 * f + 0.05 * g2 + 0.08 * wv + 0.07 * big
    C = ramp(MAUVE * 0.45, MAUVE, np.minimum(MAUVE * 1.5 + 0.02, 1), t); H = 0.12 * wv + 0.08 * f; R = np.full((h, w), 0.88); M = np.zeros((h, w)); kx = 0.72; n = 20; p = w / n
    b0, b1 = SPLIT * h, SEND * h; s = Strokes(); yc = b0 + 0.60 * (b1 - b0)                            # muted woven pattern first
    for i in range(-1, 2 * n + 1):
        x = (i + 0.5) * p / 2
        flower(s, x, b0 + 0.13 * (b1 - b0), 26, 4.2, 6, kx); s.add([[x - p / 4, b0 + 0.27 * (b1 - b0)], [x, b0 + 0.21 * (b1 - b0)], [x + p / 4, b0 + 0.27 * (b1 - b0)]], 3.6)
        lozenge(s, x, 0.27 * h, 26, 34, 4.0); s.add([[x - p / 4, 0.36 * h], [x, 0.33 * h], [x + p / 4, 0.36 * h]], 3.6)
    scroll_band(s, 0, w, b0 + 0.90 * (b1 - b0) - 26, 16, w / 40, 3.4); C, H, R, M = sew(C, H, R, M, s, GOLD * 0.80, 1.0, 0.25, 0.75)
    s = Strokes(); dark = np.zeros((h, w), bool)
    for i in range(-1, n + 1):
        x = (i + 0.5) * p; dark |= np.abs(X - x) / (p * 0.47) + np.abs(Y - yc) / 112 < 1
    C = np.where(dark[..., None], C * np.array([0.55, 0.52, 0.55]), C)
    for i in range(-1, n + 1):
        x = (i + 0.5) * p; lozenge(s, x, yc, p * 0.47, 112, 5.6); lozenge(s, x, yc, p * 0.36, 86, 4.2); flower(s, x, yc, 56, 5.4, 8, kx)
        lozenge(s, x + p / 2, yc + 82, 13, 17, 4); lozenge(s, x + p / 2, yc - 82, 13, 17, 4); flower(s, x, 0.155 * h, 40, 5.0, 6, kx); lozenge(s, x + p / 2, 0.155 * h, 30, 40, 4.6)
    for y in (0.055 * h, 0.075 * h, b1 - 30, b1 - 14, b0 + 0.31 * (b1 - b0), 0.225 * h):
        s.add([[-10, y], [w + 10, y]], 4.6)
    C, H, R, M = sew(C, H, R, M, s, GOLD); e = (v > EDGE[0] - 0.003) & (v < EDGE[1] + 0.003); q = np.sin(2 * np.pi * (X / 32 + np.abs(v - sum(EDGE) / 2) * 34)); C = np.where(e[..., None], DUSTY * (0.95 + 0.38 * q + 0.08 * f)[..., None], C); H = np.where(e, 0.9 * q, H); R = np.where(e, 0.8, R); M = np.where(e, 0.12, M)
    e = v > PLAIN[0] - 0.004; C = np.where(e[..., None], TIE * (1 + 0.10 * f + 0.05 * big - 0.35 * (np.abs(v - sum(PLAIN) / 2) > 0.0145))[..., None], C); H = np.where(e, 0.10 * f, H); R = np.where(e, 0.70, R); M = np.where(e, 0, M)
    write(d, "dncscarf", C, normal_map(H, 1.4), np.ones((h, w)), R, M)


def velvet(d):
    """velvet crushed along its fall (v), quiet and dark, with soft sheen lines: 0.4 m a side"""
    n = 2048; pile = noise(n, n, 1.2, 41); lines = noise(n, n, 170, 42, 11) + 0.6 * noise(n, n, 90, 43, 26); big = fbm(n, n, 150, 44, 2); t = 0.10 * pile + 0.055 * lines + 0.03 * big + 0.05 * np.maximum(lines - 1.1, 0)
    write(d, "dncvelvet", ramp(np.array([0.120, 0.010, 0.040]), np.array([0.272, 0.022, 0.074]), np.array([0.500, 0.090, 0.160]), t), normal_map(0.05 * pile + 0.35 * lines, 1.6), np.ones((n, n)), np.clip(0.76 - 0.06 * lines, 0.5, 0.95), np.zeros((n, n)))


def lace(d):
    w, h = 2048, 1024; k = w / (4 * SCAL); s = Strokes(); x = np.arange(-60, w + 60, 6.0); edge = lambda m: (LTOP - LW(x / k)) * k + m
    for m, wd in ((14, 15), (46, 9), (72, 6)):
        s.add(np.column_stack([x, edge(m)]), wd)
    for i in range(-1, 5):
        cx = (i + 0.5) * w / 4
        for r in (0.0065, 0.0095, 0.0125):
            a = np.radians(np.linspace(178, 362, 30)); s.add(np.column_stack([cx + r * k * np.cos(a), 0.0215 * k + r * k * np.sin(a)]), 9)
        for a in np.radians(np.linspace(184, 356, 9)):
            s.add([[cx + 0.004 * k * np.cos(a), 0.0215 * k + 0.004 * k * np.sin(a)], [cx + 0.0125 * k * np.cos(a), 0.0215 * k + 0.0125 * k * np.sin(a)]], 6)
        flower(s, cx, 0.0275 * k, 0.0066 * k, 17, 6); flower(s, cx + w / 8, 0.0345 * k, 0.0062 * k, 16, 5); leaf(s, cx + 0.007 * k, 0.026 * k, 0.6, 0.009 * k, 17); leaf(s, cx - 0.007 * k, 0.026 * k, np.pi - 0.6, 0.009 * k, 17)
        for c in (0, w / 8):
            flower(s, cx + c, 0.052 * k, 0.0055 * k, 13, 6)
    p = w / 48; net = Strokes()
    for i in range(-30, 80):
        for g in (1, -1):
            yy = np.array([0.0, h]); net.add(np.column_stack([i * p + g * (yy - h / 2), yy]), 5.0)     # net ground, darker than the motifs
    f = noise(h, w, 1.0, 31); m, g = net.raster(h, w); C = lerp(np.broadcast_to(LACE * 0.40, (h, w, 3)), thread(LACE * 0.82, g, f), m); m2, g2 = s.raster(h, w); C = lerp(C, thread(LACE * 1.02, g2, f), m2); g = np.maximum(0.5 * g * m, g2 * m2); m = np.maximum(m, m2); C = C * (1 + 0.05 * fbm(h, w, 120, 32, 3))[..., None]
    write(d, "dnclace", C, normal_map(1.3 * g * m, 1.3), 0.75 + 0.25 * m, np.full((h, w), 0.86), np.zeros((h, w)))


# ================================================================ the body's skin without the painted bra straps, for as long as the top is worn
def bare_shoulders(folder):
    """copies of the female body's three sheets (same UVs) in which the bra's painted straps are skin; the body file is only read. Writes <folder>/body_bare_shoulders_{col,nrm,orm}.png and _mask.png (white = changed)"""
    import bpy
    from scipy.ndimage import distance_transform_edt, gaussian_filter
    from scipy.spatial import cKDTree
    from bodyfit import CFG, FORWARD, GLB
    os.makedirs(folder, exist_ok=True); bpy.ops.import_scene.gltf(filepath=GLB); ob = max((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices)); me = ob.data; me.calc_loop_triangles()
    nt = me.materials[0].node_tree; bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); up = lambda n, k: n.inputs[k].links[0].from_node
    im = {"col": up(bs, "Base Color").image, "nrm": up(up(bs, "Normal"), "Color").image, "orm": up(up(bs, "Roughness"), 0).image}
    def px(i):
        a = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(a); return a.reshape(i.size[1], i.size[0], 4)
    A = {k: px(i) for k, i in im.items()}; n = A["col"].shape[0]
    co = np.array([ob.matrix_world @ v.co for v in me.vertices]); co = co @ FORWARD[:3, :3].T + FORWARD[:3, 3]; uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * n - 0.5
    T = np.array([t.vertices[:] for t in me.loop_triangles]); L = np.array([t.loops[:] for t in me.loop_triangles]); keep = ((co[T][..., 2] > 1.36) & (co[T][..., 2] < 1.70) & (np.abs(co[T][..., 0]) < 0.26)).all(1); pos = np.full((n, n, 3), np.nan, np.float32)
    me.calc_tangents(); LN, LT, LB = (np.array([getattr(l, k)[:] for l in me.loops]) for k in ("normal", "tangent", "bitangent")); Rm = np.array(ob.matrix_world.to_3x3()); LN, LT, LB = LN @ Rm.T, LT @ Rm.T, LB @ Rm.T; nor, tan, bit = (np.zeros((n, n, 3), np.float32) for _ in range(3))
    for t, l in zip(T[keep], L[keep]):                              # where on the body each point of the sheet lies
        q = uv[l]; a, b = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int); a = np.clip(a, 0, n - 1); b = np.clip(b, 0, n - 1); X, Y = np.meshgrid(np.arange(a[0], b[0] + 1), np.arange(a[1], b[1] + 1)); d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
        if abs(d) < 1e-9:
            continue
        u = ((q[1, 1] - q[2, 1]) * (X - q[2, 0]) + (q[2, 0] - q[1, 0]) * (Y - q[2, 1])) / d; v = ((q[2, 1] - q[0, 1]) * (X - q[2, 0]) + (q[0, 0] - q[2, 0]) * (Y - q[2, 1])) / d; w = 1 - u - v; m = (u > -0.02) & (v > -0.02) & (w > -0.02); mix = lambda a0, a1, a2: (u[..., None] * a0 + v[..., None] * a1 + w[..., None] * a2)[m]; pos[Y[m], X[m]] = mix(*co[t])
        for G, S in ((nor, LN), (tan, LT), (bit, LB)):
            G[Y[m], X[m]] = mix(*S[l])
    on = np.isfinite(pos[..., 0]); yx = np.argwhere(on); P = pos[on]; C = A["col"][on][:, :3]; from_top = TOP_HI(np.degrees(np.arctan2(P[:, 0], -(P[:, 1] - 0.0)))) - 0.028
    white = (C.min(1) > 0.60 * C.max(1)) & (C.max(1) > 0.50) & (P[:, 2] < 1.67); rng = np.random.default_rng(3)
    bra = white; seed = P[bra]; seed = seed[rng.permutation(len(seed))[:60000]]; dist = cKDTree(seed).query(P)[0]; above = sstep(-0.010, 0.0, P[:, 2] - from_top); k = sstep(0.0075, 0.0045, dist) * above
    sk = np.flatnonzero(dist > 0.0085); sk = sk[rng.permutation(len(sk))[:120000]]; tree = cKDTree(P[sk]); do = np.flatnonzero(k > 0); print("strap texels", len(do), "skin samples", len(sk), "white", int(white.sum()))
    dd, ii = tree.query(P[do], k=160); w = 1 / (dd + 0.004) ** 3; w /= w.sum(1, keepdims=True); out = {}
    M = np.zeros((n, n), np.float32); M[tuple(yx[do].T)] = k[do]; grain = sum(gaussian_filter(rng.standard_normal((n, n)).astype(np.float32), s, mode="wrap") * s * g for s, g in ((1.2, 0.010), (6.0, 0.012), (22.0, 0.014)))
    for name, a in A.items():
        r = a.shape[0]; f = n // r; q = yx // f; a = a.copy(); y, x = q[do].T
        if name == "nrm":
            Ns = nor[on]; dn, jn = cKDTree(P[sk]).query(P[do], k=600); wn = np.exp(-(dn / 0.012) ** 2) + 1e-9; N = (Ns[sk][jn] * wn[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True)      # the straps are modelled a little proud too: light the strip as the smooth skin beside it
            nn = lambda G: (lambda g: g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9))(G[on][do]); new = np.column_stack([(N * nn(G)).sum(1) for G in (tan, bit, nor)]); new = (new / np.linalg.norm(new, axis=1, keepdims=True) * 0.5 + 0.5).astype(np.float32)
        else:
            new = (a[tuple(q[sk].T)][:, :3][ii] * w[..., None]).sum(1)
        if name == "col":
            new = np.clip(new * (1 + grain[tuple(yx[do].T)][:, None]), 0, 1)
        g = k[do][:, None]; a[y, x, :3] = a[y, x, :3] * (1 - g) + new * g
        cov = np.zeros((r, r), bool); cov[tuple(q.T)] = True; ch = np.zeros((r, r), bool); ch[y, x] = True; near = distance_transform_edt(~ch) < 12; di, (iy, ix) = distance_transform_edt(~cov, return_indices=True); g = near & ~cov & (di < 10) & ch[iy, ix]; a[g] = a[iy[g], ix[g]]      # the margin round the islands follows
        o = bpy.data.images.new("o_" + name, r, r, alpha=False, is_data=name != "col"); o.colorspace_settings.name = im[name].colorspace_settings.name; o.pixels.foreach_set(a.ravel()); o.filepath_raw = f"{folder}/body_bare_shoulders_{name}.png"; o.file_format = "PNG"; o.save()
    o = bpy.data.images.new("o_mask", n, n, alpha=False, is_data=True); o.pixels.foreach_set(np.dstack([M, M, M, np.ones_like(M)]).ravel()); o.filepath_raw = f"{folder}/body_bare_shoulders_mask.png"; o.file_format = "PNG"; o.save()


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1]; os.makedirs(out, exist_ok=True); only = sys.argv[sys.argv.index("--") + 2:]
    if "bare_shoulders" in only:                                    # dancer_tex.py -- "<FOLDER>/source/body" bare_shoulders
        bare_shoulders(out)
    for fn in (top, scarf, lace, velvet):
        if not only or fn.__name__ in only:
            fn(out)
    print("TEX PASS")
