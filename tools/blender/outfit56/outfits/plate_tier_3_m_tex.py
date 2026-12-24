"""Sheets of the male tier 3 plate: drake (dark cracked steel, copper rust in the cracks, 0.5 m) and dark (the holes of the visor).
quilt and tabard come from plate_tier_1_m_tex.py with this outfit's palette.
  blender -b --factory-startup --python-exit-code 1 --python <this> -- <tex dir> --palette=<json>"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *
a = sys.argv[sys.argv.index("--") + 1:]; pal = json.load(open(a[1].split("=", 1)[1])); T.set_palette(pal); ST, CU = np.array(pal["STEEL"]), np.array(pal["GOLD"]) * 0.8
N = 2048; r = np.random.default_rng(730); big = fbm(N, N, 150, 731, 3); mid = fbm(N, N, 34, 732, 4); br = noise(N, N, 1.2, 733, 9); s = Strokes()
for i in range(230):                                               # cracks: wandering lines that thin out, mostly running up the plate
    x, y, t = r.uniform(120, N - 120), r.uniform(120, N - 120), r.normal(1.57, 0.55); n = int(r.integers(4, 9)); p = [(x, y)]
    for _ in range(n):
        t += r.normal(0, 0.45); l = r.uniform(7, 17); p.append((float(np.clip(p[-1][0] + np.cos(t) * l, 6, N - 6)), float(np.clip(p[-1][1] + np.sin(t) * l, 6, N - 6))))
    s.add(np.array(p), np.linspace(1, 0.2, n + 1) * r.uniform(1.4, 3.2))
m, _ = s.raster(N, N); soft = gaussian_filter(m, 5, mode="wrap"); t = 0.10 * big + 0.09 * mid + 0.02 * br - 0.7 * m + 0.35 * np.roll(m, (3, 2), (0, 1)) * (1 - m); ru = np.clip(sstep(1.0, 2.8, 0.8 * mid + 0.5 * big) * 0.5 + soft * 0.7, 0, 0.7)
write(a[0], "drake", lerp(ramp(ST * 0.28, ST, np.minimum(ST * 1.9, 1), t), CU * (1 + 0.12 * mid)[..., None], ru), normal_map(0.7 * mid + 0.03 * br - 2.4 * gaussian_filter(m, 0.9, mode="wrap"), 1.2), np.clip(1 - 0.4 * m, 0, 1), np.clip(0.38 - 0.05 * big + 0.02 * br + 0.25 * ru, 0.24, 0.8), np.clip(0.95 - 0.5 * ru, 0, 1))
Z = np.zeros((64, 64)); write(a[0], "dark", np.full((64, 64, 3), 0.012), normal_map(Z, 1.0), Z + 1, Z + 0.95, Z)
print("TEX PASS")

# "scale": 4 x 4 different plates, each filling one cell: u across it from ridge to ridge, v from its torn edge (0) up. Copper wear on ridges and edge.
N, C = 2048, 512; r = np.random.default_rng(77); yy, xx = np.mgrid[0:N, 0:N]; X, V = (xx % C) / C, (yy % C) / C; f1 = fbm(N, N, 60, 741, 4); f2 = fbm(N, N, 16, 742, 4); f3 = fbm(N, N, 130, 743, 3); s, tear = Strokes(), Strokes()
for a_ in range(4):
    for b_ in range(4):
        def line(S, x, y, t, n, l, w0, turn):
            p = [(x, y)]
            for _ in range(n):
                t += r.normal(0, turn); p.append((float(np.clip(p[-1][0] + np.cos(t) * l, 4, C - 4)), float(np.clip(p[-1][1] + np.sin(t) * l, 2, C - 4))))
            S.add(np.array(p) + [a_ * C, b_ * C], np.linspace(1, 0.15, n + 1) * w0)
        for _ in range(13):                                        # tears running up from the edge
            line(tear, r.uniform(14, C - 14), 3, r.normal(1.57, 0.22), int(r.integers(3, 7)), r.uniform(10, 26), r.uniform(3.0, 8.0), 0.22)
        for _ in range(9):                                         # cracks and wrinkles in the plate
            line(s, r.uniform(40, C - 40), r.uniform(60, C - 120), r.normal(1.3, 0.8), int(r.integers(4, 9)), r.uniform(12, 24), r.uniform(1.6, 3.6), 0.45)
m, _ = s.raster(N, N); q, _ = tear.raster(N, N); ex = np.minimum(X, 1 - X); wrinkle = 1 - np.abs(np.tanh(1.3 * f2))
rib = sstep(0.085 + 0.04 * f1, 0.010, ex); hem = sstep(0.12 + 0.05 * f1, 0.015, V); worn = np.clip(0.80 * rib * (0.75 + 0.35 * f2) + 0.85 * hem * (0.75 + 0.35 * f2) + 0.55 * gaussian_filter(q, 5) + 0.35 * gaussian_filter(m, 4), 0, 1); bright = np.clip(sstep(0.030, 0.004, ex) + sstep(0.050, 0.008, V), 0, 1)
deep = np.clip(0.45 * m + 0.8 * q, 0, 1); t = 0.10 * f1 + 0.05 * f2 + 0.07 * f3 + 0.10 * (wrinkle - 0.6) - 0.75 * deep + 0.30 * np.roll(deep, (4, 3), (0, 1)) * (1 - deep) + 0.10 * sstep(0.45, 0.1, ex); shade = 1 - 0.80 * sstep(0.38, 0.72, V); COP = np.array([0.25, 0.160, 0.110])
col = lerp(ramp(ST * 0.20, ST * 0.80, np.minimum(ST * 1.30, 1), t), COP * (0.85 + 0.25 * f2)[..., None], worn * 0.70); col = lerp(col, np.array([0.46, 0.35, 0.28]), 0.85 * bright * np.clip(0.8 + 0.4 * f2, 0, 1)); col = col * (1 - 0.65 * deep)[..., None] * shade[..., None]
write(a[0], "scale", col, normal_map(0.35 * f2 + 0.30 * wrinkle + 0.5 * f1 - 4.0 * gaussian_filter(deep, 1.0), 1.3), np.clip((1 - 0.5 * deep) * shade, 0, 1), np.clip(0.48 - 0.05 * f1 + 0.06 * f2 + 0.14 * worn - 0.10 * bright, 0.24, 0.8), np.clip(0.95 - 0.30 * worn, 0, 1))
print("TEX PASS scale")
