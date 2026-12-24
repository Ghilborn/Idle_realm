"""Sheets of the male tier 2 plate: rusty (worn dark steel, rust in the hollows, 0.5 m), diamond (quilted blue, 0.20 m), torn (blue cloth, muddy toward v = 0).
  blender -b --factory-startup --python-exit-code 1 --python <this> -- <tex dir> --palette=<json>"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *
a = sys.argv[sys.argv.index("--") + 1:]; pal = json.load(open(a[1].split("=", 1)[1])); T.set_palette(pal); C, ST = np.array(pal["MAIN"]), np.array(pal["STEEL"]); MUD, RUST = np.array([0.22, 0.175, 0.13]), np.array([0.235, 0.135, 0.08])
N = 2048; r = np.random.default_rng(950); big = fbm(N, N, 140, 951, 3); mid = fbm(N, N, 30, 952, 4); br = noise(N, N, 0.7, 953, 40) + 0.6 * noise(N, N, 36, 954, 0.7); s = Strokes()
for i in range(130):
    l = r.uniform(10, 40) if i % 5 else r.uniform(60, 130); x, y, t = r.uniform(l + 4, N - l - 4), r.uniform(l + 4, N - l - 4), r.normal(0.9, 0.6); k = np.linspace(-0.5, 0.5, 5)
    s.add(np.column_stack([x + np.cos(t) * l * k, y + np.sin(t) * l * k]), np.array([0.3, 1.0, 1.2, 0.3]) * r.uniform(1.0, 2.4))
m, _ = s.raster(N, N); ru = sstep(0.7, 2.9, 0.75 * mid + 0.55 * big); t = 0.07 * big + 0.05 * mid + 0.045 * br - 0.45 * m + 0.5 * np.roll(m, (2, 1), (0, 1)) * (1 - m)
write(a[0], "rusty", lerp(ramp(ST * 0.30, ST, np.minimum(ST * 1.7, 1), t), RUST * (1 + 0.12 * mid)[..., None], 0.42 * ru), normal_map(0.28 * mid + 0.05 * br - 1.1 * gaussian_filter(m, 0.8, mode="wrap"), 1.0), np.ones((N, N)), np.clip(0.36 - 0.05 * big + 0.03 * br + 0.26 * ru, 0.22, 0.8), np.clip(0.95 - 0.5 * ru, 0, 1))
N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N; p, q = (xx + yy) * 3, (xx - yy) * 3; du, dv = np.abs((p % 1) - 0.5) * 2, np.abs((q % 1) - 0.5) * 2; puffy = np.sqrt(np.clip((1 - du ** 4) * (1 - dv ** 4), 0, 1)); seam = np.maximum(sstep(0.92, 0.98, du), sstep(0.92, 0.98, dv)); d = fbm(N, N, 90, 960, 4)
w = np.sin(xx * N * np.pi / 6.4) ** 2 * np.sin(yy * N * np.pi / 6.4) ** 2
write(a[0], "diamond", C * ((0.62 + 0.5 * puffy + 0.07 * d + 0.12 * (w - 0.3)) * (1 - 0.4 * seam))[..., None], normal_map(9.0 * puffy + 0.15 * w, 2.0), 0.55 + 0.45 * puffy, np.clip(0.86 - 0.04 * d, 0.6, 1), np.zeros((N, N)))
g = fbm(N, N, 40, 970, 5); f = fbm(N, N, 9, 971, 3); st = noise(N, N, 60, 972, 3); k = sstep(0.0, 1.2, 0.75 * g + 0.3 * f + np.interp(yy, [0, 0.12, 0.32, 0.6, 1], [1.7, 1.1, 0.0, -0.8, -1.2]))
write(a[0], "torn", lerp(C * (1 + 0.12 * d + 0.03 * st + 0.12 * (w - 0.3))[..., None], MUD * (1 + 0.16 * f)[..., None], k * 0.86), normal_map(0.5 * w + 0.5 * f + 0.5 * st, 1.2), np.ones((N, N)), np.clip(0.88 + 0.04 * k, 0, 1), np.zeros((N, N)))
write(a[0], "dark", np.full((N, N, 3), 0.012), normal_map(np.zeros((N, N)), 1.0), np.ones((N, N)), np.full((N, N), 0.9), np.zeros((N, N)))
print("TEX PASS")
