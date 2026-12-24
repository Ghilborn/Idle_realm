"""Two sheets of the male tier 1 plate: quilt (seamless quilted blue cloth, 0.20 m a side) and tabard (blue cloth, muddy and worn toward v = 0).
  blender -b --factory-startup --python-exit-code 1 --python <this> -- <tex dir> --palette=<json>"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import texkit as T
from texkit import *
a = sys.argv[sys.argv.index("--") + 1:]; pal = json.load(open(a[1].split("=", 1)[1])); T.set_palette(pal); C = np.array(pal["MAIN"]); MUD = np.array([0.25, 0.20, 0.15])
N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N
u = xx * 4; k = np.floor(u).astype(int); du = np.abs((u % 1) - 0.5) * 2; v = yy * 2 + 0.5 * (k % 2); dv = np.abs((v % 1) - 0.5) * 2
puffy = (1 - du ** 4) ** 0.5 * (1 - 0.35 * dv ** 10); wr = fbm(N, N, 14, 901, 3); d = fbm(N, N, 90, 902, 4); w = np.sin(xx * N * np.pi / 6) ** 2 * np.sin(yy * N * np.pi / 6) ** 2
seam = np.maximum(sstep(0.93, 0.99, du), 0.30 * sstep(0.95, 0.99, dv)); col = C * (0.62 + 0.50 * puffy + 0.05 * wr + 0.07 * d + 0.12 * (w - 0.3))[..., None] * (1 - 0.45 * seam)[..., None]
write(a[0], "quilt", col, normal_map(9.0 * puffy + 0.5 * wr + 0.15 * w, 2.2), 0.55 + 0.45 * puffy, np.clip(0.86 - 0.04 * d, 0.6, 1), np.zeros((N, N)))
g = fbm(N, N, 46, 910, 5); f = fbm(N, N, 9, 911, 3); m = sstep(0.0, 1.1, g * 0.75 + 0.25 * f + np.interp(yy, [0, 0.12, 0.35, 0.65, 1], [1.5, 1.1, 0.1, -0.9, -1.6])); st = noise(N, N, 60, 912, 3)
col = lerp(C * (1 + 0.10 * d + 0.03 * st + 0.12 * (w - 0.3))[..., None], MUD * (1 + 0.16 * f)[..., None], m * 0.88)
write(a[0], "tabard", col, normal_map(0.5 * w + 0.5 * f + 0.5 * st, 1.2), np.ones((N, N)), np.clip(0.88 + 0.04 * m, 0, 1), np.zeros((N, N)))
write(a[0], "dark", np.full((N, N, 3), 0.012), normal_map(np.zeros((N, N)), 1.0), np.ones((N, N)), np.full((N, N), 0.9), np.zeros((N, N)))
print("TEX PASS")
