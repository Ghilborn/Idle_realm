"""Own sheets of the female cleric (original art): redcloth (tile, dusty dark red weave), robe (the skirt's sheet, mud at the hem), tabard (front strip with
the suns, back strip plain, both with gold borders), goldband (worn gold cloth band), fit (rope, leather, bronze, wooden beads, medallion in the layout of the
"trim" sheet, so every fitting builder can use it with piece.trim = "fit").

  blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/cleric_tex.py -- "<FOLDER>/source/tex" "<palette.json>"
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *

out, pal = sys.argv[sys.argv.index("--") + 1:][:2]; pal = json.load(open(pal, encoding="utf-8")); T.set_palette(pal); os.makedirs(out, exist_ok=True)
RED, SLATE, GCLOTH, LEA = (np.array(pal[k]) for k in ("MAIN", "SECOND", "GOLD", "LEATHER"))
MUD = np.array([0.255, 0.190, 0.125]); MUD_HI = np.array([0.43, 0.345, 0.235]); DUST = np.array([0.47, 0.335, 0.255])


def threads(h, w, p, seed):
    """plain weave with slubs: height 0..1 and tone about 0"""
    Y, X = np.mgrid[0:h, 0:w]; a = np.sin(X * np.pi / p) ** 2; b = np.sin(Y * np.pi / p) ** 2; ov = (X // p + Y // p) % 2
    th = np.where(ov > 0, a * (0.6 + 0.4 * b), b * (0.6 + 0.4 * a)); sl = noise(h, w, 0.8, seed, 40) * (ov == 0) + noise(h, w, 40, seed + 1, 0.8) * (ov > 0); return th, sl


def cloth(base, h, w, p, seed, big):
    th, sl = threads(h, w, p, seed); d = fbm(h, w, big, seed + 2, 4)
    return base * (1 + 0.34 * (th - 0.5) + 0.040 * sl + 0.080 * d)[..., None], th + 0.12 * sl


def dust(col, h, w, s, seed, cover, amount):
    n = fbm(h, w, s, seed, 5) + 0.35 * noise(h, w, 1.2, seed + 9); k = sstep(cover, cover + 1.3, n) * amount; return lerp(col, DUST * (0.92 + 0.08 * noise(h, w, 1.0, seed + 11))[..., None], k)


def redcloth():
    N = 1024; c, hh = cloth(RED, N, N, 4, 700, 120); c = dust(c, N, N, 34, 710, 0.8, 0.24)
    write(out, "redcloth", c, normal_map(hh, 1.1), np.clip(0.78 + 0.25 * hh, 0, 1), np.full((N, N), 0.90), np.zeros((N, N)))


ZR = (0.10, 1.24)                                                  # heights the robe sheet covers


def robe():
    w, h = 2048, 1536; c, hh = cloth(RED, h, w, 5, 720, 130); z = (ZR[0] + (ZR[1] - ZR[0]) * (np.arange(h) + 0.5) / h)[:, None]; st = noise(h, w, 170, 730, 14)
    c = c * (1 + 0.06 * st)[..., None]; c = dust(c, h, w, 80, 731, 1.1, 0.25); a, b = fbm(h, w, 75, 735, 5), fbm(h, w, 24, 736, 4)
    edge = z - 0.335 - 0.060 * a - 0.020 * b - 0.03 * st; k = sstep(0.055, -0.075, edge) * np.clip(0.86 + 0.10 * b, 0.6, 1); m = ramp(MUD * 0.55, MUD, MUD_HI, 0.55 * fbm(h, w, 46, 738, 5) + 0.12 * noise(h, w, 1.0, 739)); c = lerp(c, m * (1 + 0.30 * (hh - 0.5))[..., None], k)
    X = (np.arange(w) + 0.5)[None] / w; r = np.zeros((h, w))       # worn holes low on the skirt: dark, with pale frayed rims
    for th, zz, sx, sz in ((62, 0.355, 0.010, 0.030), (74, 0.41, 0.011, 0.036), (78, 0.33, 0.006, 0.016), (-118, 0.36, 0.009, 0.026), (140, 0.34, 0.010, 0.030), (-28, 0.30, 0.008, 0.018)):
        u = (th + 180) / 360; dx = (X - u) * 1.6 + 0.10 * (z - zz) + 0.0022 * noise(h, w, 5, 745); r = np.maximum(r, np.exp(-((dx / sx) ** 2 + ((z - zz) / sz) ** 2) * 1.2))
    c = lerp(c, MUD_HI * 1.05, sstep(0.14, 0.30, r) * (1 - sstep(0.34, 0.42, r)) * 0.6); hole = sstep(0.36, 0.46, r); c = lerp(c, np.array([0.045, 0.030, 0.025]), hole)
    write(out, "robe", c, normal_map(hh - 1.5 * hole + 0.10 * a * k, 1.1), np.clip(0.78 + 0.25 * hh, 0, 1) * (1 - 0.5 * hole), np.clip(0.90 + 0.04 * k, 0, 1), np.zeros((h, w)))


# ---------------------------------------------------------------- the tabard: x -1..1 over each strip (0.28 m), height z 0.34..1.56
ZT = (0.34, 1.56); HW = 0.14


def tabard():
    w, h = 1024, 2048; s = w // 2; sx, sy = s / (2 * HW), h / (ZT[1] - ZT[0]); st = Strokes(); q = lambda x, z: [s / 2 + x * sx, (z - ZT[0]) * sy]
    A = lambda pts, wd: st.add([q(x, z) for x, z in pts], np.asarray(wd, float) * sx)

    def circ(x, z, r, wd, a0=0, a1=360):
        a = np.radians(np.linspace(a0, a1, 64)); A(np.column_stack([x + r * np.cos(a), z + r * np.sin(a)]), wd)

    def ray(x, z, a, r0, r1, wd, wavy=0.0):
        t = np.linspace(0, 1, 16); d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]]); A(np.array([x, z]) + d * (r0 + (r1 - r0) * t)[:, None] + n * (wavy * np.sin(t * 2 * np.pi))[:, None], [wd, wd * 0.72, wd * 0.36, wd * 0.07])

    def sun(x, z, r, long, diag, short, wd, wavy=0.0, n=16):
        for i in range(n):
            l = long if i % (n // 4) == 0 else (diag if i % (n // 8) == 0 else short); ray(x, z, np.pi / 2 + 2 * np.pi * i / n, r, l, wd * (1.15 if i % (n // 4) == 0 else 0.85), wavy)
    sun(0, 1.335, 0.054, 0.108, 0.096, 0.080, 0.0065, 0.0035); circ(0, 1.335, 0.052, 0.0038); circ(0, 1.335, 0.043, 0.0022)
    z = 0.925; sun(0, z, 0.060, 0.112, 0.086, 0.080, 0.0062); circ(0, z, 0.058, 0.0032); circ(0, z, 0.050, 0.0020); circ(0, z, 0.0085, 0.0085); circ(0, z, 0.023, 0.0016)
    for i in range(8):
        a = np.pi / 4 * i; A([(0.023 * np.cos(a), z + 0.023 * np.sin(a)), (0.050 * np.cos(a), z + 0.050 * np.sin(a))], 0.0014); b = a + np.pi / 8; A([(0.050 * np.cos(a), z + 0.050 * np.sin(a)), (0.030 * np.cos(b), z + 0.030 * np.sin(b)), (0.050 * np.cos(a + np.pi / 4), z + 0.050 * np.sin(a + np.pi / 4))], 0.0014)
    z = 0.728; sun(0, z, 0.034, 0.082, 0.056, 0.052, 0.0055); circ(0, z, 0.033, 0.0028); a = np.radians(np.linspace(62, 298, 40)); A(np.column_stack([0.021 * np.cos(a) + 0.002, z + 0.021 * np.sin(a)]), [0.001, 0.007, 0.010, 0.007, 0.001])
    z = 0.560; sun(0, z, 0.031, 0.072, 0.052, 0.046, 0.0055); circ(0, z, 0.030, 0.0034)
    for k in (-1, 1):                                               # corner wheels and vines
        x, zz = k * 0.072, 0.470; circ(x, zz, 0.021, 0.0026); circ(x, zz, 0.004, 0.003)
        for i in range(6):
            a = np.pi / 6 + i * np.pi / 3; A([(x, zz), (x + 0.018 * np.cos(a), zz + 0.018 * np.sin(a))], 0.0017)
        t = np.linspace(0, 1, 30); A(np.column_stack([k * (0.092 - 0.008 * np.sin(t * 6.0)), 0.492 + 0.085 * t]), [0.0024, 0.0022, 0.0008])
        sp = lambda cx, cz, r, a0, tr, hd: A(T.spiral(cx, cz, r, a0, tr, hd), [0.0022, 0.0020, 0.0012])
        sp(k * 0.078, 0.519, 0.012, np.pi / 2 - k * np.pi / 2 + np.pi, 1.3, k); sp(k * 0.081, 0.548, 0.008, np.pi / 2 - k * np.pi / 2 + np.pi, 1.2, -k); A(np.column_stack([k * (0.050 - 0.050 * t), 0.458 - 0.006 * np.sin(t * 7)]), [0.0024, 0.0020, 0.0024]); sp(k * 0.040, 0.468, 0.009, -np.pi / 2, 1.2, -k)
    in_ = 0.098                                                     # fine lines inside the gold border
    A([(-in_, 0.432), (in_, 0.432)], 0.0018)
    for k in (-1, 1):
        A([(k * in_, 0.432), (k * in_, 1.60)], 0.0016)
    t = np.linspace(-1, 1, 30)
    for z0, wd in ((1.466, 0.0026), (1.482, 0.0016)):
        A(np.column_stack([t * 0.12, z0 + 0.012 * t ** 2]), wd)
    m, g = st.raster(h, s); m = np.hstack([m, np.zeros((h, s))]); g = np.hstack([g, np.zeros((h, s))])
    Y = (ZT[0] + (np.arange(h) + 0.5) / sy)[:, None] * np.ones(w); X = np.abs(np.tile((np.arange(s) + 0.5) / s * 2 - 1, 2))[None] * HW * np.ones((h, 1))
    c, hh = cloth(SLATE, h, w, 4, 760, 120); th = np.array(np.clip(0.80 + 0.14 * fbm(h, w, 6, 770, 3) + 0.10 * fbm(h, w, 60, 771, 3), 0.25, 1)); c = lerp(c, ramp(GCLOTH * 0.5, GCLOTH * 1.12, GCLOTH * 1.7, (g - 0.55) * 1.1 + 0.05 * noise(h, w, 1.2, 772)), m * th)
    gc, gh = cloth(GCLOTH, h, w, 5, 780, 60); gc = lerp(gc, GCLOTH * 0.40, np.clip(0.30 * (fbm(h, w, 26, 785, 5) - 0.3), 0, 0.55)); gc = lerp(gc, np.minimum(GCLOTH * 1.5, 1), np.clip(0.20 * (fbm(h, w, 9, 787, 4) - 0.6), 0, 0.4)); low = Y - 0.445
    band = np.maximum(sstep(HW - 0.0325, HW - 0.0315, X), sstep(0.0005, -0.0005, low)); line = np.minimum(np.abs(X - (HW - 0.032)), np.where(X < HW - 0.030, np.abs(low), 9)); line = np.minimum(line, np.where((Y > 0.42), np.abs(X - (HW - 0.0265)), 9)); seam = np.exp(-(line / 0.0012) ** 2)
    c = lerp(c, gc, band); c = c * (1 - 0.62 * seam)[..., None]; hh = hh * (1 - band) + gh * band
    c = lerp(c, np.array([0.33, 0.28, 0.22]) * (0.9 + 0.2 * hh)[..., None], 0.26 * sstep(0.7, 2.2, fbm(h, w, 46, 790, 5)))              # dust, and mud low down
    k = sstep(0.30, -0.02, Y - 0.40) * sstep(0.0, 1.5, fbm(h, w, 40, 792, 5) + 1.1 * sstep(0.12, 0.0, Y - 0.40)) * 0.72; k[:, s:] *= 1.15; c = lerp(c, ramp(MUD * 0.6, MUD, MUD_HI, 0.5 * fbm(h, w, 25, 794, 4)), np.clip(k, 0, 0.85))
    write(out, "tabard", c, normal_map(hh + 1.0 * g * m - 1.2 * seam, 1.1), np.clip(0.78 + 0.25 * hh, 0, 1), np.clip(0.88 - 0.18 * m * th, 0, 1), 0.12 * m * th)


def goldband():
    h, w = 256, 2048; c, hh = cloth(GCLOTH, h, w, 5, 800, 60); c = lerp(c, GCLOTH * 0.36, np.clip(0.34 * (fbm(h, w, 24, 805, 5) - 0.2), 0, 0.65)); c = lerp(c, np.minimum(GCLOTH * 1.6, 1), np.clip(0.24 * (fbm(h, w, 8, 807, 4) - 0.5), 0, 0.45)); y = ((np.arange(h) + 0.5) / h)[:, None] * np.ones(w)
    s = np.exp(-((y - 0.90) / 0.014) ** 2) + np.exp(-((y - 0.985) / 0.018) ** 2) + 0.7 * np.exp(-((y - 0.10) / 0.012) ** 2) * ((np.arange(w) % 32) < 21); c = c * (1 - 0.65 * np.clip(s, 0, 1))[..., None]
    write(out, "goldband", c, normal_map(hh - 1.2 * s, 1.3), np.clip(0.78 + 0.25 * hh, 0, 1), np.full((h, w), 0.82), np.full((h, w), 0.05))


def fit():
    N = 2048; H, R, M, O, C = np.zeros((N, N)), np.full((N, N), 0.8), np.zeros((N, N)), np.ones((N, N)), np.zeros((N, N, 3)); BR, HEMP, WD = np.array([0.315, 0.262, 0.185]), np.array([0.350, 0.272, 0.182]), np.array([0.40, 0.205, 0.110])

    def put(y, x, hh, col, rough, metal):
        a, b = hh.shape; H[y:y + a, x:x + b] = hh; C[y:y + a, x:x + b] = col; R[y:y + a, x:x + b] = rough; M[y:y + a, x:x + b] = metal; O[y:y + a, x:x + b] = np.clip(1 + 1.6 * (hh - gaussian_filter(hh, max(4, a / 40))), 0.5, 1)

    def bronze(y, x, hh, wear):
        cav = hh - gaussian_filter(hh, max(hh.shape[0], 64) / 36); t = 3.0 * cav + 0.13 * wear - 0.05; put(y, x, hh, ramp(BR * 0.24, BR, np.minimum(BR * 2.0, 1), t), np.clip(0.44 - 0.14 * t + 0.05 * wear, 0.26, 0.75), 0.9)
    b, f = braid(256, N, 3, 256.0); put(0, 0, b * (0.85 + 0.15 * f), ramp(GCLOTH * 0.3, GCLOTH, GCLOTH * 1.7, (b * (0.8 + 0.2 * f) - 0.6) * 1.8), 0.8, 0.05)
    b, f = rope(128, N, 64); put(256, 0, b * (0.75 + 0.25 * f), ramp(HEMP * 0.26, HEMP, HEMP * 1.75, (b * (0.72 + 0.28 * f) - 0.60) * 1.9 + 0.07 * noise(128, N, 6, 810)), 0.92, 0)
    b, f = rope(128, N, 48); put(384, 0, b * 0.8, ramp(LEA * 0.3, LEA * 0.95, LEA * 1.8, (b - 0.62) * 1.6), 0.7, 0)
    X = np.arange(N)[None] + 4 * np.sin(np.linspace(0, 5, 256))[:, None]; th = (0.5 + 0.5 * np.sin(X * 2 * np.pi / 16)) ** 0.7; put(512, 0, th * 0.8, ramp(HEMP * 0.26, HEMP, HEMP * 1.75, (th - 0.6) * 1.4 + 0.20 * noise(256, N, 60, 815, 5)), 0.92, 0)
    g = fbm(128, N, 9, 820, 4); y = np.abs((np.arange(128) + 0.5) / 64 - 1)[:, None] * np.ones(N); e = sstep(0.84, 1.0, y); gr = np.exp(-((y - 0.74) / 0.045) ** 2); put(768, 0, 0.5 + 0.03 * g - 0.4 * e - 0.25 * gr, ramp(LEA * 0.35, LEA, LEA * 1.9, 0.11 * g + 0.10 * fbm(128, N, 40, 822, 4) + 0.35 * np.exp(-((y - 0.92) / 0.05) ** 2) - 0.45 * gr - 0.5 * e), 0.60, 0)
    w5 = fbm(128, N, 16, 825, 5); bronze(896, 0, 0.5 + 0.05 * w5, 1.4 * w5)
    for i in range(3):
        a, wr = coin(512, i, 830 + i); bronze(1024, 512 * i, a, wr)
    x, y, r, a = polar(512); hh = 0.55 * np.exp(-((r - 0.94) / 0.045) ** 2) + 0.42 * np.exp(-((r - 0.78) / 0.030) ** 2) + 0.22 * sstep(0.80, 0.84, r) * sstep(0.92, 0.88, r) * (0.5 + 0.5 * np.cos(a * 34))        # the sun medallion: a cross with spread arms, vines between
    for u, v in ((x, y), (y, x)):
        d = np.maximum(np.abs(u) - (0.075 + 0.10 * np.clip(np.abs(v) - 0.12, 0, 1) ** 1.2 + 0.055 * sstep(0.52, 0.60, np.abs(v))), np.abs(v) - 0.68); hh = np.maximum(hh, 0.80 * sstep(0.02, -0.02, d) - 0.22 * np.exp(-((d + 0.045) / 0.014) ** 2))
    hh = np.maximum(hh, 0.95 * np.sqrt(np.clip(1 - (r / 0.13) ** 2, 0, 1)))
    for k in range(4):
        for da, rr, s in ((0, 0.42, 0.10), (0.33, 0.58, 0.07), (-0.33, 0.58, 0.07), (0, 0.63, 0.06)):
            t = np.pi / 4 + k * np.pi / 2 + da; d = np.hypot(x - rr * np.cos(t), y - rr * np.sin(t)); hh = np.maximum(hh, 0.45 * np.exp(-((d - s * 0.75) / 0.018) ** 2) + 0.35 * np.sqrt(np.clip(1 - (d / (s * 0.45)) ** 2, 0, 1)))
    bronze(1024, 1536, gaussian_filter(hh, 1.6), fbm(512, 512, 34, 835))
    gl = fbm(512, 512, 40, 840, 4); gx = noise(512, 512, 50, 841, 3); put(1536, 0, np.full((512, 512), 0.5), ramp(WD * 0.35, WD, WD * 1.7, 0.20 * gl + 0.16 * gx), 0.36, 0)       # wooden bead
    Yy, Xx = np.mgrid[0:512, 0:512] / 256.0 - 1; ar = np.minimum(0.86 - np.abs(Xx), np.where(Yy > 0.2, 0.86 - np.hypot(Xx, Yy - 0.02) * 0.98, 0.95 + Yy)); hh = 0.5 * sstep(0.0, 0.05, ar) - 0.35 * sstep(0.12, 0.16, ar)          # reliquary front: arched frame, a cross standing in it
    cr = np.maximum(sstep(0.085, 0.065, np.abs(Xx)) * sstep(0.62, 0.60, np.abs(Yy + 0.05)), sstep(0.07, 0.05, np.abs(Yy - 0.24)) * sstep(0.32, 0.30, np.abs(Xx))); cr = np.maximum(cr, sstep(0.30, 0.28, np.abs(Xx)) * sstep(0.06, 0.04, np.abs(Yy + 0.62))); cr = np.maximum(cr, np.exp(-((np.hypot(Xx, Yy - 0.24) - 0.17) / 0.03) ** 2))
    bronze(1536, 512, gaussian_filter(np.maximum(hh, 0.55 * cr), 1.6), fbm(512, 512, 34, 845))
    pg = np.sin(Yy * 110 + 2.0 * np.sin(Xx * 3) + 1.2 * noise(512, 512, 3, 850, 90)) * 0.5 + 0.5; P = np.array([0.52, 0.42, 0.28]); put(1536, 1024, 0.5 * pg, ramp(P * 0.35, P, P * 1.35, 0.8 * (pg - 0.62) + 0.14 * fbm(512, 512, 50, 852, 4)), 0.9, 0)      # page edges, lines along u
    g = fbm(512, 512, 8, 855, 4); put(1536, 1536, 0.5 + 0.04 * g, ramp(LEA * 0.35, LEA, LEA * 1.9, 0.12 * g + 0.14 * fbm(512, 512, 60, 856, 4)), 0.62, 0)
    n = normal_map(H, 12.0); n[0:896] = normal_map(H[0:896], 20.0); write(out, "fit", C, n, O, np.clip(R, 0.05, 1), M)


only = sys.argv[sys.argv.index("--") + 3:]
for f in (redcloth, robe, tabard, goldband, fit):
    if not only or f.__name__ in only:
        f()
T.leather(out) if not only else None; T.leather2(out) if not only else None; T.paper(out) if not only else None
print("TEX PASS")
