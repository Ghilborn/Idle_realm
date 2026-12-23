"""Sheets of the alchemist (long worn leather coat, apron, brass):
  blender -b --factory-startup --python-exit-code 1 --python .../alchemist_tex.py -- <tex dir> <palette.json> [sheet ...]
coat    u once round the body (0.5 = front), v = height 0.10 .. 1.70: black-brown, green above, red-brown scuffs toward the hem, seams drawn in
apron   u = angle -75 .. 75, v = height 0.60 .. 1.54: stained brown hide, red stain, small holes
atrim   rows as parts.ROW (strap stitched, braid plain leather, cord piping, plain brass, tassel cork), upper half = cells for vials, flask, mortar, lens
green brown sole trou scarfc brass   seamless tiles"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as T
from texkit import *

ARG = sys.argv[sys.argv.index("--") + 1:]
PAL = {k: np.array(v, float) for k, v in json.load(open(ARG[1], encoding="utf-8")).items()}
C = lambda k: PAL[k]


def tone(base, t, lo=0.38, hi=1.75):
    return ramp(base * lo, base, np.minimum(base * hi, 1), t)


def hide_(h, w, seed, crease=0.22):
    """calm leather: tone field t, height field and rubbed places 0..1"""
    big, mid, fine = fbm(h, w, 90, seed, 3), fbm(h, w, 20, seed + 1, 3), fbm(h, w, 5, seed + 2, 2); pore = np.abs(noise(h, w, 1.8, seed + 3))
    cr = np.exp(-(np.abs(noise(h, w, 30, seed + 4, 16)) / 0.045)) * sstep(0.2, 1.5, noise(h, w, 50, seed + 5))
    rub = sstep(0.3, 2.2, 0.9 * big + 0.6 * mid + 0.5 * fine)
    return 0.05 * big + 0.06 * mid + 0.035 * fine + 0.04 * (pore - 0.8) - crease * cr, 0.30 * np.minimum(pore, 1.5) + 0.35 * mid + 0.15 * fine - 1.0 * cr, rub, cr


def tile_(d, name, base, seed, worn=None, share=0.35, rough=0.62, N=1024, crease=0.22):
    t, h, rub, cr = hide_(N, N, seed, crease); col = tone(base, t)
    if worn is not None:
        col = lerp(col, worn * (1 + 0.6 * t[..., None]), share * rub)
    write(d, name, np.clip(col, 0, 1), normal_map(h, 1.0), np.clip(1 - 0.4 * cr, 0.4, 1), np.clip(rough + 0.10 * cr - 0.07 * rub, 0.3, 0.95), np.zeros((N, N)))


def green(d): tile_(d, "green", C("GREEN"), 11, C("GREENWORN"), 0.40, 0.64)
def brown(d): tile_(d, "brown", C("BROWN"), 31, C("SCUFF"), 0.30, 0.62)
def sole(d): tile_(d, "sole", C("SOLE"), 51, None, 0, 0.8)


def trou(d):
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; tw = np.sin(2 * np.pi * (X + Y) / 8); g, m = fbm(N, N, 80, 71, 3), fbm(N, N, 14, 72, 3)
    col = lerp(tone(C("TROUSERS"), 0.05 * g + 0.05 * m + 0.05 * tw), C("SCUFF") * 0.75, 0.22 * sstep(0.4, 2.4, g + 0.5 * m)); write(d, "trou", col, normal_map(0.14 * tw + 0.4 * m, 1.0), np.ones((N, N)), np.full((N, N), 0.86), np.zeros((N, N)))


def scarfc(d):
    N = 1024; Y, X = np.mgrid[0:N, 0:N]; tw = np.sin(2 * np.pi * X / 8) * np.sin(2 * np.pi * Y / 8); g, m = fbm(N, N, 80, 81, 3), fbm(N, N, 14, 82, 3)
    write(d, "scarfc", tone(C("SCARF"), 0.06 * g + 0.05 * m + 0.06 * tw), normal_map(0.2 * tw + 0.3 * m, 1.0), np.ones((N, N)), np.full((N, N), 0.9), np.zeros((N, N)))


def brass(d):
    N = 1024; g, m, f = fbm(N, N, 100, 91, 3), fbm(N, N, 22, 92, 3), fbm(N, N, 3, 93, 2); pat = sstep(0.0, 1.9, 0.7 * g + 0.7 * m + 0.25 * f); sc = np.exp(-(np.abs(noise(N, N, 60, 94, 5)) / 0.010)) * sstep(0.8, 1.8, noise(N, N, 40, 95))
    col = lerp(tone(C("BRASS"), 0.06 * m + 0.05 * f + 0.25 * sc, 0.4, 1.5), C("PATINA"), 0.18 + 0.55 * pat)
    write(d, "brass", col, normal_map(0.35 * m + 0.12 * f - 0.4 * sc, 0.9), np.clip(1 - 0.2 * pat, 0, 1), np.clip(0.40 + 0.22 * pat + 0.02 * f, 0.25, 0.8), np.clip(0.92 - 0.45 * pat, 0, 1))


def seam_(D, h, w, col, x, y0, y1, pal):
    """stitched seam: a groove and a row of stitches beside it at column x (wraps), between rows y0 and y1"""
    X = np.arange(w)[None]; Y = np.arange(h)[:, None]; dx = (X - x + w / 2) % w - w / 2; k = sstep(y0 - 6, y0 + 6, Y) * sstep(y1 + 6, y1 - 6, Y); g = np.exp(-(dx / 2.2) ** 2) * k
    st = (np.abs(np.abs(dx) - 11) < 1.7) * (np.sin(2 * np.pi * Y / 13) > -0.25) * k; ridge = np.exp(-((np.abs(dx) - 6) / 4.0) ** 2) * k
    col = lerp(col, col * 0.35, 0.85 * g); col = lerp(col, pal, 0.22 * ridge); return lerp(col, pal * 1.15, 0.75 * st), D - 2.2 * g + 1.0 * ridge + 0.9 * st


def coat(d):
    h, w = 2048, 2048; t, H, rub, cr = hide_(h, w, 101, 0.20); z = 0.10 + 1.60 * (np.arange(h)[:, None] + 0.5) / h; th = np.abs((np.arange(w)[None] + 0.5) / w - 0.5) * 360
    g, m, f = fbm(h, w, 70, 110, 3), fbm(h, w, 16, 111, 3), fbm(h, w, 4, 112, 2)
    gr = np.clip(0.60 * sstep(0.98, 1.42, z + 0.05 * g) * (1 - 0.55 * sstep(80, 130, th) * sstep(1.0, 1.2, z)) + 0.10 * g, 0, 0.9)
    col = tone(lerp(np.broadcast_to(C("COAT"), (h, w, 3)), np.broadcast_to(C("COATGREEN"), (h, w, 3)), gr), t)
    low = np.interp(z, [0.27, 0.42, 0.62, 0.90, 1.2], [1.0, 0.74, 0.36, 0.14, 0.10]); a = np.clip(low * (0.55 + 0.10 * g + 0.11 * m + 0.10 * f), 0, 0.80)
    col = lerp(col, C("HEM") * (1 + 0.8 * t[..., None]), a); col = lerp(col, C("SCUFF") * 1.1, 0.30 * np.exp(-((z - 0.275) / 0.012) ** 2) * np.ones((1, w)))
    px = lambda a: (a / 360 + 0.5) * w; py = lambda q: (q - 0.10) / 1.6 * h
    for a, z0, z1 in ((152, 0.2, 1.50), (-152, 0.2, 1.50), (101, 0.2, 1.42), (-101, 0.2, 1.42), (180, 0.66, 1.50)):
        col, H = seam_(H, h, w, col, px(a), py(z0), py(z1), C("SCUFF"))
    write(d, "coat", np.clip(col, 0, 1), normal_map(H, 1.0), np.clip(1 - 0.4 * cr, 0.4, 1), np.clip(0.55 + 0.10 * cr + 0.14 * a, 0.35, 0.95), np.zeros((h, w)))


def apron(d):
    h, w = 1536, 1536; t, H, rub, cr = hide_(h, w, 131, 0.20); z = 0.60 + 0.94 * (np.arange(h)[:, None] + 0.5) / h; th = ((np.arange(w)[None] + 0.5) / w - 0.5) * 150; g, m, f = fbm(h, w, 80, 140, 3), fbm(h, w, 18, 141, 3), fbm(h, w, 4, 142, 2)
    col = tone(C("APRON"), t); col = lerp(col, C("SCUFF") * (1 + 0.4 * t[..., None]), 0.40 * sstep(0.2, 2.2, 0.8 * g + 0.6 * m + 0.35 * f)); col = lerp(col, C("APRON") * 0.50, 0.55 * sstep(0.2, 2.4, -g - 0.5 * m))
    col = col * (1 - 0.20 * sstep(1.20, 1.00, z))[..., None]; red = 1.0 * np.exp(-((th + 33) / 17) ** 2 - ((z - 0.78) / 0.115) ** 2) + 0.85 * np.exp(-((th - 36) / 14) ** 2 - ((z - 0.83) / 0.13) ** 2) + 0.45 * np.exp(-((th - 12) / 30) ** 2 - ((z - 0.69) / 0.05) ** 2)
    a = np.clip(red * (0.74 + 0.10 * g + 0.10 * m), 0, 0.80); col = lerp(col, C("STAIN") * (1 + 0.5 * t[..., None]), a)
    hole = np.zeros((h, w)); rim = np.zeros((h, w)); wob = 0.25 * noise(h, w, 5, 143) + 0.15 * noise(h, w, 14, 144)
    for a0, z0, ra, rz in ((-21, 0.800, 1.7, 0.0065), (-17.5, 0.806, 1.3, 0.0045), (-20, 0.772, 0.7, 0.003), (25.5, 0.795, 1.0, 0.013), (24.0, 0.768, 1.3, 0.012), (22.5, 0.742, 1.9, 0.010), (25.2, 0.727, 1.1, 0.005), (4, 0.97, 0.9, 0.0035), (21, 0.713, 0.7, 0.003), (-10, 0.70, 0.8, 0.004)):
        q = np.hypot((th - a0) / ra, (z - z0) / rz) + wob; hole = np.maximum(hole, sstep(1.12, 0.92, q)); rim = np.maximum(rim, sstep(2.1, 1.1, q))
    col = lerp(col, C("SCUFF") * 0.95, 0.55 * rim); col = lerp(col, np.array([0.028, 0.026, 0.020]), hole)
    write(d, "apron", np.clip(col, 0, 1), normal_map(H + 1.2 * rim - 3.0 * hole, 1.0, False), np.clip(1 - 0.4 * cr - 0.5 * hole, 0.3, 1), np.clip(0.67 + 0.10 * cr + 0.10 * rim + 0.3 * hole, 0.35, 0.95), np.zeros((h, w)))


def atrim(d):
    N = 2048; col = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.full((N, N), 0.6); M = np.zeros((N, N)); t, hh, rub, cr = hide_(N, N, 161, 0.15); X = np.arange(N)[None]
    def row(v0, v1):
        a, b = int(v0 * N) - 4, int(v1 * N) + 4; a = max(a, 0); s = slice(a, b); y = np.clip(((np.arange(a, b) + 0.5) / N - v0) / (v1 - v0), 0, 1)[:, None]; return s, y
    for v0, v1, stitched, base in ((0.376, 0.4365, True, C("STRAP")), (0.004, 0.121, False, C("STRAP")), (0.1275, 0.185, True, C("BROWN") * 0.8)):
        s, y = row(v0, v1); e = np.minimum(y, 1 - y); c = tone(base, t[s] * 0.9); wear = sstep(0.13, 0.02, e + 0.03 * noise(N, N, 9, 170)[s]); c = lerp(c, C("SCUFF") * 1.1, 0.50 * wear); h = 0.5 * hh[s] + 3.0 * sstep(0.0, 0.10, e)
        if stitched:
            q = np.exp(-((e - 0.17) / 0.030) ** 2); st = (np.abs(e - 0.17) < 0.022) * (np.sin(2 * np.pi * X / 32) > -0.3); c = lerp(c, c * 0.45, 0.6 * q); c = lerp(c, C("THREAD"), 0.80 * st); h = h - 1.6 * q + 1.6 * st
        col[s] = c; H[s] = h; R[s] = 0.60
    s, y = row(0.190, 0.2475); c = tone(C("STRAP") * 1.12, 0.8 * t[s] + 0.12 * np.sin(2 * np.pi * X / 32)); col[s] = c; H[s] = 2 * np.sin(np.pi * y) + 0.3 * hh[s] + 0.4 * np.sin(2 * np.pi * X / 32)
    s, y = row(0.442, 0.496); g = fbm(N, N, 60, 171, 3)[s]; f = fbm(N, N, 6, 172, 2)[s]; col[s] = lerp(tone(C("BRASS"), 0.05 * g + 0.03 * f, 0.4, 1.5), C("PATINA"), 0.35 * sstep(0.2, 2.2, g)); R[s] = 0.40 + 0.03 * f; M[s] = 0.85
    s, y = row(0.252, 0.373); c = tone(C("CORK"), 0.16 * fbm(N, N, 6, 173, 2)[s]); col[s] = c; R[s] = 0.9
    y = (np.arange(512)[:, None] + 0.5) / 512; x = (np.arange(512)[None] + 0.5) / 512; one = np.ones((512, 512))
    n1, n2 = fbm(512, 512, 40, 180, 3), fbm(512, 512, 6, 181, 2)
    streak = lambda c0, w0: np.exp(-(((x - c0 + 0.5) % 1 - 0.5) / w0) ** 2)
    glint = 0.75 * streak(0.20, 0.018) + 0.40 * streak(0.27, 0.010) + 0.55 * streak(0.62, 0.016) + 0.30 * streak(0.88, 0.02); dark = 0.5 + 0.5 * np.cos(4 * np.pi * (x - 0.22))
    def cell(cx, cy, c, r, m=0.0, h=None):
        s = (slice(int(cy * N), int(cy * N) + 512), slice(int(cx * N), int(cx * N) + 512)); col[s] = np.clip(c, 0, 1); R[s] = r; M[s] = m; H[s] = 0 if h is None else h
    def vial(cx, cy, liquid, fill=0.52, cork=0.80):
        gl = C("GLASS")[None, None] * (0.62 + 0.5 * dark[..., None]) * one[..., None]; lq = liquid[None, None] * (0.60 + 0.65 * dark[..., None] + 0.25 * (y[..., None] / fill)) * one[..., None]
        c = lerp(lq, gl, sstep(fill - 0.006, fill + 0.006, y) * one); c = lerp(c, np.minimum(liquid * 1.9 + 0.08, 1), 0.6 * np.exp(-((y - fill) / 0.010) ** 2) * one); c = lerp(c, np.array([0.80, 0.84, 0.80]), glint * sstep(0.04, 0.10, y) * sstep(cork - 0.01, cork - 0.03, y))
        lip = np.exp(-((y - cork + 0.03) / 0.018) ** 2) * one; c = lerp(c, np.array([0.55, 0.59, 0.54]), 0.7 * lip); k = sstep(cork - 0.004, cork + 0.004, y) * one; c = lerp(c, tone(C("CORK"), 0.18 * n2), k); cell(cx, cy, c, 0.16 + 0.70 * k)
    vial(0.0, 0.5, C("LIQ_PALE")); vial(0.25, 0.5, C("LIQ_AMBER")); vial(0.5, 0.5, C("LIQ_RUST")); vial(0.75, 0.5, C("LIQ_GREEN")); vial(0.0, 0.75, C("LIQ_SAND")); vial(0.25, 0.75, C("GLASS") * 0.80, 0.30, 0.86)
    c = lerp(tone(C("MORTAR"), 0.10 * n1 + 0.10 * n2 + 0.10 * np.sin(2 * np.pi * y * 14 + 0.5 * n1)), C("MORTAR") * 0.30, sstep(0.72, 0.80, y) * one); cell(0.5, 0.75, c, 0.60, 0.15, 0.6 * n2)
    q = np.hypot(x - 0.5, y - 0.5) * 2; c = np.array([0.030, 0.036, 0.036])[None, None] * (1 + 1.6 * sstep(0.9, 0.2, q))[..., None]; c = lerp(c, np.array([0.45, 0.50, 0.50]), 0.55 * np.exp(-(((x - 0.36) / 0.10) ** 2 + ((y - 0.68) / 0.055) ** 2))); cell(0.75, 0.75, c, 0.10)
    write(d, "atrim", np.clip(col, 0, 1), normal_map(gaussian_filter(H, 0.7), 1.0), np.ones((N, N)), np.clip(R, 0.08, 0.95), M)


for f in (ARG[2:] or ["green", "brown", "sole", "trou", "scarfc", "brass", "apron", "atrim", "coat"]):
    globals()[f](ARG[0])
print("TEX PASS")
