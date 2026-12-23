"""Own sheets of plate tier 1: worn steel with brown grime, quilted blue gambeson, plain blue cloth, and the two skirts (ragged below, quilted above) with mud.
  blender -b --factory-startup --python-exit-code 1 --python outfits/plate_tier_1_tex.py -- "<tex dir>" "--palette=<json>"   """
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as K
from texkit import *

A = sys.argv[sys.argv.index("--") + 1:]; d = next(a for a in A if not a.startswith("--")); K.set_palette(json.load(open(next(a.split("=", 1)[1] for a in A if a.startswith("--palette=")), encoding="utf-8")))
BLUE, ST = K.BURG, K.STEEL; MUD = np.array([0.36, 0.305, 0.240]); RUST = np.array([0.23, 0.145, 0.095])


def steel():
    """0.5 m a side"""
    N = 2048; r = np.random.default_rng(611); big = fbm(N, N, 170, 612, 3); mid = fbm(N, N, 40, 613, 4); br = noise(N, N, 0.7, 614, 50) + 0.6 * noise(N, N, 44, 615, 0.7); s, q = Strokes(), Strokes()
    for i in range(170):                                           # fine nicks (s) and a few deep cuts with rust in them (q)
        deep = i % 9 == 0; a = r.normal(0.9, 0.35) * (1 if r.random() < 0.7 else -1); l = r.uniform(70, 150) if deep else r.uniform(10, 60); x, y = r.uniform(l, N - l, 2); k = np.linspace(-0.5, 0.5, 5)
        (q if deep else s).add(np.column_stack([x + np.cos(a) * l * k, y + np.sin(a) * l * k + r.normal(0, 2, 5)]), np.array([0.4, 1.0, 1.2, 0.8, 0.3]) * (r.uniform(2.6, 4.2) if deep else r.uniform(0.8, 1.7)))
    m, _ = s.raster(N, N); c, _ = q.raster(N, N); halo = np.clip(gaussian_filter(c, 9, mode="wrap") * 2.2, 0, 1); grime = sstep(0.4, 2.6, 0.75 * mid + 0.75 * big); pit = sstep(1.9, 2.8, mid - 0.4 * big)
    col = ramp(ST * 0.35, ST, np.minimum(ST * 1.45, 1), 0.10 * big + 0.05 * mid + 0.025 * br - 0.30 * m + 0.4 * np.roll(m, (2, 1), (0, 1)) * (1 - m)); col = lerp(col, RUST * 1.30, 0.16 * grime + 0.30 * halo * (1 - c)); col = lerp(col, RUST, np.clip(0.85 * c + 0.55 * pit, 0, 1))
    write(d, "steel", col, normal_map(0.22 * mid + 0.03 * br - 0.9 * gaussian_filter(m, 0.8, mode="wrap") - 2.4 * gaussian_filter(c, 1.2, mode="wrap") - 0.4 * pit, 1.0), np.ones((N, N)), np.clip(0.33 - 0.05 * big + 0.03 * br + 0.20 * grime + 0.3 * c + 0.2 * pit, 0.2, 0.8), np.clip(0.95 - 0.25 * grime - 0.6 * c, 0.2, 1))


def cloth(col, X, Y, f):
    tw = np.sin(2 * np.pi * (X + Y) / 8); return col * (1 + 0.10 * tw + 0.07 * f)[..., None], 0.10 * tw


def channels(X, Y, p, row, seed, n):
    """height 0..1 of stitched channels p px wide, with weaker cross seams every row px, shifted from channel to channel"""
    i = np.floor(X / p).astype(int); sh = np.random.default_rng(seed).uniform(0, 1, n)[i % n]; a = np.abs(np.sin(np.pi * X / p)) ** 0.55; b = np.abs(np.sin(np.pi * (Y / row + sh))) ** 0.35; stitch = (np.abs((X / p + 0.5) % 1 - 0.5) * p < 2.6) & (np.sin(2 * np.pi * Y / 14) > -0.2)
    return a * (0.72 + 0.28 * b), stitch


def quilt():
    """0.30 m a side: six channels of 5 cm"""
    N = 1536; Y, X = np.mgrid[0:N, 0:N]; h, st = channels(X, Y, N / 6, N / 2, 620, 6); big, mid = fbm(N, N, 120, 621, 4), fbm(N, N, 26, 622, 3); f = noise(N, N, 0.8, 623, 5); cr = fbm(N, N, 14, 624, 2)
    col = ramp(BLUE * 0.30, BLUE, np.minimum(BLUE * 1.55 + 0.03, 1), 1.05 * (h - 0.80) + 0.10 * big + 0.06 * mid); col = lerp(col, MUD * 0.9, 0.42 * sstep(1.0, 2.3, mid * 0.8 + big * 0.7)); col, w = cloth(col, X, Y, f); col = lerp(col, BLUE * 0.35, 0.8 * st)
    write(d, "quilt", col, normal_map(26 * gaussian_filter(h, 3, mode="wrap") + 1.6 * cr * h + 0.6 * w - 1.2 * st, 0.8), np.clip(0.45 + 0.6 * h, 0.3, 1), np.clip(0.88 - 0.03 * mid, 0.6, 1), np.zeros((N, N)))


def bluecloth():
    """0.5 m a side: trousers"""
    N = 2048; Y, X = np.mgrid[0:N, 0:N]; big, mid = fbm(N, N, 140, 631, 4), fbm(N, N, 30, 632, 3); f = noise(N, N, 0.8, 633, 5)
    col = ramp(BLUE * 0.35, BLUE * 0.92, np.minimum(BLUE * 1.5 + 0.02, 1), 0.14 * big + 0.09 * mid); col = lerp(col, MUD * 0.85, 0.50 * sstep(1.1, 2.2, 0.65 * mid + 0.8 * big)); col, w = cloth(col, X, Y, f)
    write(d, "bluecloth", col, normal_map(0.9 * w + 0.5 * mid + 1.2 * big, 1.0), np.ones((N, N)), np.clip(0.88 - 0.03 * mid, 0.6, 1), np.zeros((N, N)))


def skirts():
    """1 m along u; lower half: ragged skirt, z 0.62 .. 1.18; upper half: quilted skirt, z 0.86 .. 1.18. Mud climbs from the hems"""
    N = 2048; h = N // 2; C, Hn, O = np.zeros((N, N, 3)), np.zeros((N, N)), np.ones((N, N)); Y, X = np.mgrid[0:h, 0:N]
    for k in (0, 1):
        big, mid, fine = fbm(h, N, 80, 641 + k, 4), fbm(h, N, 24, 643 + k, 3), fbm(h, N, 6, 647 + k, 3); f = noise(h, N, 0.8, 645 + k, 5); z = (0.62 + 0.56 * Y / h) if k == 0 else (0.86 + 0.32 * Y / h)
        hem = np.interp(z, [0.66, 0.72, 0.80, 0.92, 1.0], [0.95, 0.62, 0.24, -0.35, -0.8]) if k == 0 else np.interp(z, [0.87, 0.92, 1.00, 1.10], [0.62, 0.20, -0.35, -0.8])
        mud = sstep(-0.15, 0.55, hem + 0.42 * big + 0.24 * mid + 0.08 * fine); q, st = channels(X, Y, N / 20, h * 10, 650, 20) if k else (np.full((h, N), 0.8), np.zeros((h, N), bool)); fade = np.interp(z, [0.66, 1.0], [0.22, 0.0]) if k == 0 else 0
        col = ramp(BLUE * 0.30, BLUE, np.minimum(BLUE * 1.6 + 0.03, 1), 1.05 * (q - 0.80) + 0.13 * big + 0.09 * mid + fade * 0.4); col = lerp(col, MUD * (0.80 + 0.12 * np.clip(mid, -1.5, 1.5))[..., None] * (0.6 + 0.4 * np.clip(q / 0.8, 0, 1.2))[..., None], 0.80 * mud); col, w = cloth(col, X, Y, f); col = lerp(col, BLUE * 0.35, 0.8 * st)
        s = slice(k * h, (k + 1) * h); C[s] = col; Hn[s] = (22 * gaussian_filter(q, 3, mode=("nearest", "wrap")) if k else 0) + 0.8 * w + 0.8 * mid + 0.25 * mud * fine - 1.2 * st; O[s] = np.clip(0.45 + 0.6 * q, 0.3, 1) if k else 1
    write(d, "skirts", C, normal_map(Hn, 0.8), O, np.full((N, N), 0.88), np.zeros((N, N)))


steel(); quilt(); bluecloth(); skirts(); print("TEX PASS own")
