"""Own sheets of the fancy outfit: the damask (crimson, teal, and the soiled crimson of the hem band), all one motif at one size, and the shared
sheets in its palette.   blender -b --factory-startup --python outfits/fancy_tex.py -- <tex dir> <palette.json> [name ...]"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import texkit as T
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter

SIZE = 0.20        # metres a side: an ogee lattice of palmettes, half-dropped
_w = T.write


def write(d, name, col, nrm, occ, rough, metal):
    if name.startswith("leather"):
        rough = np.clip(rough * 0.5 + 0.44, 0, 0.95)          # the shared leather shines too much
    _w(d, name, col, nrm, occ, rough, metal)


T.write = write


def stroke(M, px, py, w, vein=0.0):
    """a line of changing half width (pixels) with an optional groove down its middle, added to the wrapping array M"""
    N = len(M); m0 = int(max(w)) + 3; X, Y = np.meshgrid(np.arange(int(px.min()) - m0, int(px.max()) + m0), np.arange(int(py.min()) - m0, int(py.max()) + m0)); d, i = cKDTree(np.column_stack([px, py])).query(np.column_stack([X.ravel(), Y.ravel()]))
    m = np.clip(w[i] - d + 0.5, 0, 1) * (1 - vein * np.clip(2.2 - d, 0, 1) * (w[i] > 6)); np.maximum.at(M, (Y % N, X % N), m.reshape(X.shape))


def damask_mask(N=1024):
    """ogee lattice of leafy vines with a layered palmette in every mesh; both halves mirrored"""
    M = np.zeros((N, N))

    def path(cx, s, x, y, ang, ln, curl, n=70):
        a = np.radians(ang + curl * np.linspace(0, 1, n)); q = ln / (n - 1); return (cx + s * (x + np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * q)]))) * N, (y + np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * q)])) * N
    t = np.linspace(0, 1, 70); petal = np.sin(np.pi * np.clip(t, 0.02, 0.985) ** 1.45) ** 0.62; leaf = np.sin(np.pi * np.clip(t, 0.02, 0.985) ** 0.75) ** 0.8; wisp = np.interp(t, [0, 0.75, 0.9, 1], [1, 0.75, 1.5, 1.2])
    for cx, y0 in ((0.25, 0.0), (0.75, 0.5)):
        put = lambda x, y, a, l, w, sh=petal, c=0.0, v=0.7: [stroke(M, *path(cx, s, x, y0 + y, a, l, c), w * N * sh, v) for s in (1, -1)]
        for k in range(5):
            put(0.004 * k, 0.345, 90 - 27 * k, 0.300 - 0.026 * k, 0.0270, c=-7.0 * k)
        yy, xx = np.mgrid[0:N, 0:N]; dx = (xx / N - cx + 0.5) % 1 - 0.5; dy = (yy / N - y0 - 0.352 + 0.5) % 1 - 0.5; M *= 1 - np.clip((0.172 - np.hypot(dx, dy)) * N * 0.4, 0, 1)       # the inner palmette has its own ground
        for k in range(4):
            put(0.003 * k, 0.345, 90 - 32 * k, 0.150 - 0.010 * k, 0.0190, c=-8.0 * k)
        put(0, 0.335, 90, 0.05, 0.016, leaf, v=0)
        put(0.012, 0.300, -20, 0.165, 0.0085, wisp, 300, 0); put(0.010, 0.285, -75, 0.120, 0.0075, wisp, -290, 0)                                      # volutes at its foot
        put(0, 0.285, -90, 0.115, 0.0060, 0 * t + 1, v=0); put(0.004, 0.185, 40, 0.095, 0.0150, leaf, 35); put(0.004, 0.215, -28, 0.070, 0.0115, leaf, -60)
        put(0, 0.700, 90, 0.105, 0.0170, petal); put(0.004, 0.700, 45, 0.085, 0.0125, petal, 30); put(0.004, 0.695, 5, 0.070, 0.0095, leaf, 60)
        y = np.linspace(0, 1, 300); x = 0.25 - 0.25 * np.cos(2 * np.pi * y)
        for s in (1, -1):
            if cx < 0.5:                                      # the vines are shared by neighbouring meshes: draw them once
                stroke(M, (cx + s * x) * N, y * N, np.full(300, 0.0082 * N))
                for q, b in ((0.10, 1), (0.17, -1), (0.25, 1), (0.33, -1), (0.42, 1), (0.60, 1), (0.68, -1), (0.76, 1), (0.84, -1), (0.92, 1)):
                    k = int(q * 299); an = np.degrees(np.arctan2(y[k + 1] - y[k], x[k + 1] - x[k])); stroke(M, *path(cx, s, x[k], y[k], an + b * 38, 0.108, -b * 62), 0.0195 * N * leaf, 0.7)
    return np.clip(gaussian_filter(M, 0.7, mode="wrap"), 0, 1)


def damask(d, name, ground, thread, seed, soil=None):
    N = 1024; m = damask_mask(N); big = T.fbm(N, N, 90, seed, 3); f = T.noise(N, N, 0.9, seed + 1); Y, X = np.mgrid[0:N, 0:N]
    tw = np.sin(2 * np.pi * Y / 4) * (1 - m) + np.sin(2 * np.pi * (X + Y) / 8) * m; g = np.array(ground); h = np.array(thread)
    lo = T.ramp(g * 0.55, g, np.minimum(g * 1.6, 1), 0.10 * big + 0.05 * f + 0.05 * tw); hi = T.ramp(h * 0.6, h, np.minimum(h * 1.4, 1), 0.12 * big + 0.07 * f + 0.07 * tw)
    q = (m * np.clip(0.80 + 0.10 * big, 0.55, 0.95))[..., None]; col = lo * (1 - q) + hi * q
    if soil is not None:
        q = np.clip(0.55 + 0.16 * T.fbm(N, N, 60, seed + 5, 4), 0.2, 0.85)[..., None]; col = col * (1 - q) + np.array(soil) * (0.85 + 0.15 * m[..., None]) * q
    write(d, name, np.clip(col, 0, 1), T.normal_map(0.10 * tw + 0.9 * gaussian_filter(m, 1.2, mode="wrap"), 0.9), np.ones((N, N)), np.clip(0.84 - 0.16 * m, 0, 1), np.zeros((N, N)))


def velvet(d, base):
    N = 1024; p = T.noise(N, N, 1.1, 60); c = T.fbm(N, N, 60, 61, 3); g = np.array(base); write(d, "velvet", T.ramp(g * 0.5, g, np.minimum(g * 1.8, 1), 0.10 * p + 0.06 * c), T.normal_map(0.05 * p + 0.10 * c, 1.2), np.ones((N, N)), np.full((N, N), 0.86), np.zeros((N, N)))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; d, want = a[0], a[2:]; pal = json.load(open(a[1])); T.set_palette(pal)
    J = {"dam_crim": lambda: damask(d, "dam_crim", (0.215, 0.050, 0.058), (0.315, 0.120, 0.105), 11), "dam_teal": lambda: damask(d, "dam_teal", (0.062, 0.130, 0.142), (0.130, 0.215, 0.200), 21),
         "dam_hem": lambda: damask(d, "dam_hem", (0.190, 0.065, 0.062), (0.27, 0.120, 0.10), 31, (0.175, 0.105, 0.085)),
         "trim": lambda: T.trim_sheet(d), "leather": lambda: T._leather(d, "leather", T.LEATHER, 240, 0.06), "leather_shoe": lambda: T._leather(d, "leather_shoe", np.array([0.300, 0.165, 0.115]), 250, 0.08), "leather2": lambda: T.leather2(d), "linen": lambda: T.linen(d), "velvet": lambda: velvet(d, pal["MAIN"]), "cloth_main": lambda: T.cloth_main(d),
         "metal": lambda: T.metal(d)}
    for n, f in J.items():
        if not want or n in want:
            f(); print("made", n, flush=True)
    if not want or "border" in want:                          # woven gold on brown, not on the outfit's crimson
        T.set_palette({**pal, "MAIN": [0.235, 0.150, 0.110], "SECOND": [0.20, 0.125, 0.095], "GOLD": [0.46, 0.36, 0.23]}); T.border(d); print("made border")
