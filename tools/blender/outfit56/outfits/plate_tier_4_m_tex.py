"""Sheets of the male tier 4 plate: scale (dark plates, copper on ridges and edges, few tears, bright scratches) and tabard (worn brown leather of the torn skirt).
drake, dark and quilt come from plate_tier_3_m_tex.py and plate_tier_1_m_tex.py with this outfit's palette: run those first.
  blender -b --factory-startup --python-exit-code 1 --python <this> -- <tex dir> --palette=<json>"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *
a = sys.argv[sys.argv.index("--") + 1:]; pal = json.load(open(a[1].split("=", 1)[1])); T.set_palette(pal); ST = np.array(pal["STEEL"])
N = 1024; big = fbm(N, N, 120, 951, 4); mid = fbm(N, N, 26, 952, 4); fine = fbm(N, N, 6, 953, 3); yy = np.mgrid[0:N, 0:N][0] / N; r = np.random.default_rng(954); s = Strokes()
for i in range(110):                                               # creases and scuffs
    x, y, t = r.uniform(20, N - 20), r.uniform(20, N - 20), r.uniform(0, 3.1); p = [(x, y)]
    for _ in range(int(r.integers(3, 8))):
        t += r.normal(0, 0.4); p.append((float(np.clip(p[-1][0] + np.cos(t) * 14, 3, N - 3)), float(np.clip(p[-1][1] + np.sin(t) * 14, 3, N - 3))))
    s.add(np.array(p), np.linspace(1, 0.2, len(p)) * r.uniform(1.2, 2.8))
m, _ = s.raster(N, N); B0 = np.array([0.135, 0.103, 0.082]); worn = np.clip(0.42 + 0.20 * big + 0.16 * mid + 0.35 * np.clip(0.35 - yy, 0, 1), 0, 1)
col = lerp(B0 * 0.72, np.array([0.205, 0.155, 0.118]), worn) * (1 + 0.07 * fine)[..., None] * (1 - 0.35 * m)[..., None] * (1 + 0.25 * np.roll(m, (2, 2), (0, 1)) * (1 - m))[..., None]
write(a[0], "tabard", col, normal_map(0.6 * mid + 0.25 * fine - 1.6 * gaussian_filter(m, 1.0), 1.3), np.clip(1 - 0.3 * m, 0, 1), np.clip(0.80 - 0.05 * mid, 0.6, 1), np.zeros((N, N)))

# "scale": 4 x 4 different plates, each filling one cell: u across it from ridge to ridge, v from its torn edge (0) up. Copper wear on ridges and edge.
N, C = 2048, 512; r = np.random.default_rng(77); yy, xx = np.mgrid[0:N, 0:N]; X, V = (xx % C) / C, (yy % C) / C; f1 = fbm(N, N, 60, 741, 4); f2 = fbm(N, N, 16, 742, 4); f3 = fbm(N, N, 130, 743, 3); s, tear, scr = Strokes(), Strokes(), Strokes()
for a_ in range(4):
    for b_ in range(4):
        def line(S, x, y, t, n, l, w0, turn):
            p = [(x, y)]
            for _ in range(n):
                t += r.normal(0, turn); p.append((float(np.clip(p[-1][0] + np.cos(t) * l, 4, C - 4)), float(np.clip(p[-1][1] + np.sin(t) * l, 2, C - 4))))
            S.add(np.array(p) + [a_ * C, b_ * C], np.linspace(1, 0.15, n + 1) * w0)
        for _ in range(3):                                         # a few short tears in the edge
            line(tear, r.uniform(14, C - 14), 3, r.normal(1.57, 0.22), int(r.integers(2, 4)), r.uniform(8, 16), r.uniform(2.5, 5.0), 0.22)
        for _ in range(5):                                         # cracks and wrinkles in the plate
            line(s, r.uniform(40, C - 40), r.uniform(60, C - 120), r.normal(1.3, 0.8), int(r.integers(4, 9)), r.uniform(12, 24), r.uniform(1.2, 2.4), 0.45)
        for _ in range(9):                                         # bright scratches
            line(scr, r.uniform(30, C - 30), r.uniform(40, C - 160), r.normal(1.2, 0.5), int(r.integers(2, 5)), r.uniform(18, 40), r.uniform(1.0, 2.2), 0.12)
m, _ = s.raster(N, N); q, _ = tear.raster(N, N); sc, _ = scr.raster(N, N); ex = np.minimum(X, 1 - X); wrinkle = 1 - np.abs(np.tanh(1.3 * f2))
rib = sstep(0.085 + 0.04 * f1, 0.010, ex); hem = sstep(0.12 + 0.05 * f1, 0.015, V); worn = np.clip(0.80 * rib * (0.75 + 0.35 * f2) + 0.85 * hem * (0.75 + 0.35 * f2) + 0.55 * gaussian_filter(q, 5) + 0.35 * gaussian_filter(m, 4), 0, 1); bright = np.clip(sstep(0.030, 0.004, ex) + sstep(0.050, 0.008, V), 0, 1)
deep = np.clip(0.45 * m + 0.8 * q, 0, 1); t = 0.10 * f1 + 0.05 * f2 + 0.07 * f3 + 0.10 * (wrinkle - 0.6) - 0.75 * deep + 0.30 * np.roll(deep, (4, 3), (0, 1)) * (1 - deep) + 0.10 * sstep(0.45, 0.1, ex); shade = (1 - 0.86 * sstep(0.24, 0.62, V)) * (1 + 0.40 * sstep(0.34, 0.06, V)); COP = np.array([0.185, 0.124, 0.088])
col = lerp(ramp(ST * 0.24, ST * 0.80, np.minimum(ST * 1.25, 1), t), COP * (0.85 + 0.25 * f2)[..., None], worn * 0.62); col = lerp(col, np.array([0.37, 0.275, 0.205]), 0.90 * bright * np.clip(0.8 + 0.4 * f2, 0, 1)); col = col * (1 - 0.45 * deep)[..., None] * shade[..., None]
col = lerp(col, np.array([0.36, 0.35, 0.33]), 0.55 * sc)
write(a[0], "scale", col, normal_map(0.35 * f2 + 0.30 * wrinkle + 0.5 * f1 - 4.0 * gaussian_filter(deep, 1.0), 1.3), np.clip((1 - 0.5 * deep) * shade, 0, 1), np.clip(0.48 - 0.05 * f1 + 0.06 * f2 + 0.14 * worn - 0.10 * bright, 0.24, 0.8), np.clip(0.95 - 0.30 * worn, 0, 1))
print("TEX PASS scale")
